"""GitLab capability declarations for the REST API v4 and GraphQL surface
reachable with a user, project, or group access token or an OAuth token.

GitLab uses OAuth 2.0. The scope names follow GitLab's documented API scopes
(``api``, ``read_api``, ``read_user``).

Destructive capabilities (writes/deletes) include a ``confirm`` boolean in
their parameter schema and are gated by the SDK servicer — calls without
``confirm=True`` return ``CONFIRMATION_REQUIRED``.

Selector parameters (``project_id``, MR ``iid``, etc.) carry ``x-enum-from``
annotations pointing at the corresponding list capability so resolvers can
populate dropdowns.
"""


def _project_id_prop():
    return {
        "oneOf": [{"type": "string"}, {"type": "integer"}],
        "description": "Numeric ID or URL-encoded 'group/project' path",
        "x-enum-from": "gitlab.list_projects",
    }


def _group_id_prop():
    return {
        "oneOf": [{"type": "string"}, {"type": "integer"}],
        "description": "Numeric group ID or URL-encoded full path, from list_groups.",
        "x-enum-from": "gitlab.list_groups",
    }


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _bool(description):
    return {"type": "boolean", "description": description}


def _str_list(description):
    return {"type": "array", "items": {"type": "string"}, "description": description}


def _int_list(description):
    return {"type": "array", "items": {"type": "integer"}, "description": description}


def _labels_prop(description):
    return {
        "oneOf": [
            {"type": "string"},
            {"type": "array", "items": {"type": "string"}},
        ],
        "description": description,
    }


def _paging():
    return {
        "per_page": _int("Results per page, from 1 to 100.", minimum=1, maximum=100),
        "page": _int("Page number to fetch, starting at 1.", minimum=1),
    }


def _project(**properties):
    return {"project_id": _project_id_prop(), **properties}


def _group(**properties):
    return {"group_id": _group_id_prop(), **properties}


def _access_level(description):
    return _int(description, enum=[0, 5, 10, 15, 20, 30, 40, 50, 60])


def _mr_iid():
    return _int(
        "Merge request IID, from list_merge_requests.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_merge_requests"},
    )


def _issue_iid():
    return _int(
        "Issue IID, from list_issues.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_issues"},
    )


def _cap(
    capability_id,
    description,
    properties,
    required=(),
    scope="read_api",
    destructive=False,
):
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "gitlab",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _register_scope_options(capabilities):
    by_scope = {option["scope"]: option["capabilities"] for option in _SCOPE_OPTIONS}
    for cap in capabilities:
        capability_id = cap["capability_id"]
        by_scope["api"].append(capability_id)
        if cap["required_scopes"] == ["read_api"]:
            by_scope["read_api"].append(capability_id)


_SCOPE_OPTIONS = [
    {
        "scope": "api",
        "label": "Full read & write API access (projects, groups, MRs, issues, CI/CD, settings)",
        "capabilities": [
            "gitlab.list_projects",
            "gitlab.get_project",
            "gitlab.list_branches",
            "gitlab.get_file_contents",
            "gitlab.create_or_update_file",
            "gitlab.delete_file",
            "gitlab.list_merge_requests",
            "gitlab.get_merge_request",
            "gitlab.get_merge_request_changes",
            "gitlab.create_merge_request_note",
            "gitlab.merge_merge_request",
            "gitlab.approve_merge_request",
            "gitlab.unapprove_merge_request",
            "gitlab.list_issues",
            "gitlab.get_issue",
            "gitlab.create_issue",
            "gitlab.create_issue_note",
            "gitlab.list_commits",
            "gitlab.get_commit",
            "gitlab.list_tags",
            "gitlab.list_pipelines",
            "gitlab.get_pipeline",
            "gitlab.create_pipeline",
            "gitlab.cancel_pipeline",
            "gitlab.retry_pipeline",
            "gitlab.list_pipeline_jobs",
            "gitlab.get_job",
            "gitlab.get_job_trace",
            "gitlab.retry_job",
            "gitlab.play_job",
            "gitlab.cancel_job",
            "gitlab.list_releases",
            "gitlab.get_release",
            "gitlab.create_release",
            "gitlab.search_global",
            "gitlab.search_project",
            "gitlab.list_snippets",
            "gitlab.get_snippet",
            "gitlab.create_snippet",
            "gitlab.delete_snippet",
        ],
        "default": True,
    },
    {
        "scope": "read_api",
        "label": "Read-only API access (projects, groups, MRs, issues, CI/CD, search)",
        "capabilities": [
            "gitlab.list_projects",
            "gitlab.get_project",
            "gitlab.list_branches",
            "gitlab.get_file_contents",
            "gitlab.list_merge_requests",
            "gitlab.get_merge_request",
            "gitlab.get_merge_request_changes",
            "gitlab.list_issues",
            "gitlab.get_issue",
            "gitlab.list_commits",
            "gitlab.get_commit",
            "gitlab.list_tags",
            "gitlab.list_pipelines",
            "gitlab.get_pipeline",
            "gitlab.list_pipeline_jobs",
            "gitlab.get_job",
            "gitlab.get_job_trace",
            "gitlab.list_releases",
            "gitlab.get_release",
            "gitlab.search_global",
            "gitlab.search_project",
            "gitlab.list_snippets",
            "gitlab.get_snippet",
        ],
        "default": False,
    },
    {
        "scope": "read_user",
        "label": "Read authenticated user profile",
        "capabilities": ["gitlab.get_current_user"],
        "default": True,
    },
]


CAPABILITIES = [
    # --- Projects ---
    {
        "capability_id": "gitlab.list_projects",
        "provider": "gitlab",
        "description": "List GitLab projects accessible to the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "membership": {"type": "boolean"},
                "owned": {"type": "boolean"},
                "search": {"type": "string"},
                "visibility": {
                    "type": "string",
                    "enum": ["public", "internal", "private"],
                },
                "order_by": {
                    "type": "string",
                    "enum": [
                        "id",
                        "name",
                        "path",
                        "created_at",
                        "updated_at",
                        "last_activity_at",
                    ],
                },
                "sort": {"type": "string", "enum": ["asc", "desc"]},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
        },
        "required_scopes": ["read_api"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gitlab.get_project",
        "provider": "gitlab",
        "description": "Get a single GitLab project by numeric ID or URL-encoded path",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.list_branches",
        "provider": "gitlab",
        "description": "List branches in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "search": {"type": "string"},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_file_contents",
        "provider": "gitlab",
        "description": "Fetch the contents of a single file from a project's repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "file_path": {"type": "string"},
                "ref": {"type": "string"},
            },
            "required": ["project_id", "file_path", "ref"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.create_or_update_file",
        "provider": "gitlab",
        "description": "Create or update a file in the repository via the Files API",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "file_path": {"type": "string"},
                "branch": {"type": "string"},
                "content": {"type": "string"},
                "commit_message": {"type": "string"},
                "encoding": {"type": "string", "enum": ["text", "base64"]},
                "author_email": {"type": "string"},
                "author_name": {"type": "string"},
                "start_branch": {"type": "string"},
            },
            "required": [
                "project_id",
                "file_path",
                "branch",
                "content",
                "commit_message",
            ],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
    {
        "capability_id": "gitlab.delete_file",
        "provider": "gitlab",
        "description": "Delete a file from a repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "file_path": {"type": "string"},
                "branch": {"type": "string"},
                "commit_message": {"type": "string"},
                "start_branch": {"type": "string"},
            },
            "required": [
                "project_id",
                "file_path",
                "branch",
                "commit_message",
            ],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
    # --- Merge requests ---
    {
        "capability_id": "gitlab.list_merge_requests",
        "provider": "gitlab",
        "description": "List merge requests in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "state": {
                    "type": "string",
                    "enum": ["opened", "closed", "locked", "merged", "all"],
                },
                "scope": {
                    "type": "string",
                    "enum": ["created_by_me", "assigned_to_me", "all"],
                },
                "target_branch": {"type": "string"},
                "source_branch": {"type": "string"},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_merge_request",
        "provider": "gitlab",
        "description": "Get a merge request by IID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "iid": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_merge_requests",
                },
            },
            "required": ["project_id", "iid"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_merge_request_changes",
        "provider": "gitlab",
        "description": "Get the diff/changes for a merge request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "iid": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_merge_requests",
                },
                "access_raw_diffs": {"type": "boolean"},
            },
            "required": ["project_id", "iid"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.create_merge_request_note",
        "provider": "gitlab",
        "description": "Add a note (comment) to a merge request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "iid": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_merge_requests",
                },
                "body": {"type": "string"},
            },
            "required": ["project_id", "iid", "body"],
        },
        "required_scopes": ["api"],
    },
    {
        "capability_id": "gitlab.merge_merge_request",
        "provider": "gitlab",
        "description": "Merge a merge request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "iid": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_merge_requests",
                },
                "merge_commit_message": {"type": "string"},
                "squash": {"type": "boolean"},
                "should_remove_source_branch": {"type": "boolean"},
                "sha": {"type": "string"},
            },
            "required": ["project_id", "iid"],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
    {
        "capability_id": "gitlab.approve_merge_request",
        "provider": "gitlab",
        "description": "Approve a merge request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "iid": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_merge_requests",
                },
                "sha": {"type": "string"},
            },
            "required": ["project_id", "iid"],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
    {
        "capability_id": "gitlab.unapprove_merge_request",
        "provider": "gitlab",
        "description": "Revoke an approval on a merge request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "iid": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_merge_requests",
                },
            },
            "required": ["project_id", "iid"],
        },
        "required_scopes": ["api"],
    },
    # --- Issues ---
    {
        "capability_id": "gitlab.list_issues",
        "provider": "gitlab",
        "description": "List issues in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "state": {"type": "string", "enum": ["opened", "closed", "all"]},
                "labels": {
                    "oneOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}},
                    ]
                },
                "assignee_username": {"type": "string"},
                "search": {"type": "string"},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_issue",
        "provider": "gitlab",
        "description": "Get an issue by IID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "iid": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_issues",
                },
            },
            "required": ["project_id", "iid"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.create_issue",
        "provider": "gitlab",
        "description": "Create a new issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "title": {"type": "string"},
                "description": {"type": "string"},
                "labels": {
                    "oneOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}},
                    ]
                },
                "assignee_ids": {"type": "array", "items": {"type": "integer"}},
            },
            "required": ["project_id", "title"],
        },
        "required_scopes": ["api"],
    },
    {
        "capability_id": "gitlab.create_issue_note",
        "provider": "gitlab",
        "description": "Add a note (comment) to an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "iid": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_issues",
                },
                "body": {"type": "string"},
            },
            "required": ["project_id", "iid", "body"],
        },
        "required_scopes": ["api"],
    },
    # --- User ---
    {
        "capability_id": "gitlab.get_current_user",
        "provider": "gitlab",
        "description": "Get profile information for the authenticated user",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read_user"],
    },
    # --- Commits ---
    {
        "capability_id": "gitlab.list_commits",
        "provider": "gitlab",
        "description": "List commits on a branch or ref",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "ref_name": {"type": "string"},
                "since": {"type": "string"},
                "until": {"type": "string"},
                "path": {"type": "string"},
                "author": {"type": "string"},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_commit",
        "provider": "gitlab",
        "description": "Get a commit by SHA, optionally with stats",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "sha": {"type": "string"},
                "stats": {"type": "boolean"},
            },
            "required": ["project_id", "sha"],
        },
        "required_scopes": ["read_api"],
    },
    # --- Tags ---
    {
        "capability_id": "gitlab.list_tags",
        "provider": "gitlab",
        "description": "List repository tags",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "search": {"type": "string"},
                "order_by": {
                    "type": "string",
                    "enum": ["name", "updated", "version"],
                },
                "sort": {"type": "string", "enum": ["asc", "desc"]},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read_api"],
    },
    # --- Pipelines ---
    {
        "capability_id": "gitlab.list_pipelines",
        "provider": "gitlab",
        "description": "List CI pipelines for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "ref": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": [
                        "created",
                        "waiting_for_resource",
                        "preparing",
                        "pending",
                        "running",
                        "success",
                        "failed",
                        "canceled",
                        "skipped",
                        "manual",
                        "scheduled",
                    ],
                },
                "scope": {
                    "type": "string",
                    "enum": ["running", "pending", "finished", "branches", "tags"],
                },
                "source": {"type": "string"},
                "sha": {"type": "string"},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_pipeline",
        "provider": "gitlab",
        "description": "Get a pipeline by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "pipeline_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipelines",
                },
            },
            "required": ["project_id", "pipeline_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.create_pipeline",
        "provider": "gitlab",
        "description": "Trigger a new pipeline for a ref",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "ref": {"type": "string"},
                "variables": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "key": {"type": "string"},
                            "value": {"type": "string"},
                            "variable_type": {
                                "type": "string",
                                "enum": ["env_var", "file"],
                            },
                        },
                        "required": ["key", "value"],
                    },
                },
            },
            "required": ["project_id", "ref"],
        },
        "required_scopes": ["api"],
    },
    {
        "capability_id": "gitlab.cancel_pipeline",
        "provider": "gitlab",
        "description": "Cancel a running pipeline",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "pipeline_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipelines",
                },
            },
            "required": ["project_id", "pipeline_id"],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
    {
        "capability_id": "gitlab.retry_pipeline",
        "provider": "gitlab",
        "description": "Retry failed jobs in a pipeline",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "pipeline_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipelines",
                },
            },
            "required": ["project_id", "pipeline_id"],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
    # --- Jobs ---
    {
        "capability_id": "gitlab.list_pipeline_jobs",
        "provider": "gitlab",
        "description": "List jobs for a pipeline",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "pipeline_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipelines",
                },
                "scope": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "created",
                            "pending",
                            "running",
                            "failed",
                            "success",
                            "canceled",
                            "skipped",
                            "manual",
                        ],
                    },
                },
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id", "pipeline_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_job",
        "provider": "gitlab",
        "description": "Get a CI job by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "job_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipeline_jobs",
                },
            },
            "required": ["project_id", "job_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_job_trace",
        "provider": "gitlab",
        "description": "Fetch the log/trace for a job as plain text",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "job_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipeline_jobs",
                },
            },
            "required": ["project_id", "job_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.retry_job",
        "provider": "gitlab",
        "description": "Retry a single CI job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "job_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipeline_jobs",
                },
            },
            "required": ["project_id", "job_id"],
        },
        "required_scopes": ["api"],
    },
    {
        "capability_id": "gitlab.play_job",
        "provider": "gitlab",
        "description": "Play a manual CI job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "job_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipeline_jobs",
                },
                "job_variables_attributes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "key": {"type": "string"},
                            "value": {"type": "string"},
                        },
                        "required": ["key", "value"],
                    },
                },
            },
            "required": ["project_id", "job_id"],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
    {
        "capability_id": "gitlab.cancel_job",
        "provider": "gitlab",
        "description": "Cancel a running CI job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "job_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_pipeline_jobs",
                },
            },
            "required": ["project_id", "job_id"],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
    # --- Releases ---
    {
        "capability_id": "gitlab.list_releases",
        "provider": "gitlab",
        "description": "List releases in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "order_by": {
                    "type": "string",
                    "enum": ["released_at", "created_at"],
                },
                "sort": {"type": "string", "enum": ["asc", "desc"]},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_release",
        "provider": "gitlab",
        "description": "Get a single release by tag name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "tag_name": {
                    "type": "string",
                    "x-enum-from": "gitlab.list_releases",
                },
            },
            "required": ["project_id", "tag_name"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.create_release",
        "provider": "gitlab",
        "description": "Create a new release from a tag or ref",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "tag_name": {"type": "string"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "ref": {"type": "string"},
                "milestones": {"type": "array", "items": {"type": "string"}},
                "released_at": {"type": "string"},
                "assets": {"type": "object"},
            },
            "required": ["project_id", "tag_name"],
        },
        "required_scopes": ["api"],
    },
    # --- Search ---
    {
        "capability_id": "gitlab.search_global",
        "provider": "gitlab",
        "description": "Global search across projects/issues/MRs/etc.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "string",
                    "enum": [
                        "projects",
                        "issues",
                        "merge_requests",
                        "milestones",
                        "snippet_titles",
                        "users",
                    ],
                },
                "search": {"type": "string"},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["scope", "search"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.search_project",
        "provider": "gitlab",
        "description": "Project-scoped search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "scope": {
                    "type": "string",
                    "enum": [
                        "issues",
                        "merge_requests",
                        "milestones",
                        "blobs",
                        "commits",
                        "notes",
                        "wiki_blobs",
                        "users",
                    ],
                },
                "search": {"type": "string"},
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
            "required": ["project_id", "scope", "search"],
        },
        "required_scopes": ["read_api"],
    },
    # --- Snippets ---
    {
        "capability_id": "gitlab.list_snippets",
        "provider": "gitlab",
        "description": "List the authenticated user's snippets",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
                "page": {"type": "integer", "minimum": 1},
            },
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.get_snippet",
        "provider": "gitlab",
        "description": "Get a snippet by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "snippet_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_snippets",
                },
            },
            "required": ["snippet_id"],
        },
        "required_scopes": ["read_api"],
    },
    {
        "capability_id": "gitlab.create_snippet",
        "provider": "gitlab",
        "description": "Create a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "files": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "file_path": {"type": "string"},
                            "content": {"type": "string"},
                        },
                        "required": ["file_path", "content"],
                    },
                },
                "description": {"type": "string"},
                "visibility": {
                    "type": "string",
                    "enum": ["private", "internal", "public"],
                },
            },
            "required": ["title", "files"],
        },
        "required_scopes": ["api"],
    },
    {
        "capability_id": "gitlab.delete_snippet",
        "provider": "gitlab",
        "description": "Delete a snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "snippet_id": {
                    "type": "integer",
                    "minimum": 1,
                    "x-enum-from": "gitlab.list_snippets",
                },
            },
            "required": ["snippet_id"],
        },
        "required_scopes": ["api"],
        "destructive": True,
    },
]


_REF_CAPABILITIES = [
    _cap(
        "gitlab.get_branch",
        "Get a single branch with its latest commit",
        _project(branch=_str("Branch name, from list_branches.")),
        ["project_id", "branch"],
    ),
    _cap(
        "gitlab.create_branch",
        "Create a branch from an existing branch, tag, or commit SHA",
        _project(
            branch=_str("Name for the new branch."),
            ref=_str("Branch, tag, or commit SHA to branch from."),
        ),
        ["project_id", "branch", "ref"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_branch",
        "Delete a branch from the repository; the default branch cannot be deleted",
        _project(branch=_str("Branch name to delete, from list_branches.")),
        ["project_id", "branch"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_merged_branches",
        "Delete every branch already merged into the default branch",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_protected_branches",
        "List protected branches and their access rules",
        _project(search=_str("Only return names containing this text."), **_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_protected_branch",
        "Get the protection rules for one branch or wildcard",
        _project(
            name=_str(
                "Protected branch name or wildcard, from list_protected_branches."
            )
        ),
        ["project_id", "name"],
    ),
    _cap(
        "gitlab.protect_branch",
        "Protect a branch or wildcard pattern",
        _project(
            name=_str("Branch name or wildcard such as release/*."),
            push_access_level=_access_level("Role allowed to push: 0, 30, 40, or 60."),
            merge_access_level=_access_level(
                "Role allowed to merge: 0, 30, 40, or 60."
            ),
            unprotect_access_level=_access_level(
                "Role allowed to unprotect: 40 or 60."
            ),
            allow_force_push=_bool("Allow force pushes for users who can push."),
            code_owner_approval_required=_bool("Require code owner approval to push."),
        ),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_protected_branch",
        "Change force push or code owner settings of a protected branch",
        _project(
            name=_str("Protected branch name, from list_protected_branches."),
            allow_force_push=_bool("Allow force pushes for users who can push."),
            code_owner_approval_required=_bool("Require code owner approval to push."),
        ),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unprotect_branch",
        "Remove protection from a branch",
        _project(name=_str("Protected branch name, from list_protected_branches.")),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_tag",
        "Get a single repository tag",
        _project(tag_name=_str("Tag name, from list_tags.")),
        ["project_id", "tag_name"],
    ),
    _cap(
        "gitlab.create_tag",
        "Create a tag pointing at a branch, tag, or commit",
        _project(
            tag_name=_str("Name for the new tag."),
            ref=_str("Branch, tag, or commit SHA the tag points at."),
            message=_str(
                "Message for an annotated tag. Leave empty for a lightweight tag."
            ),
        ),
        ["project_id", "tag_name", "ref"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_tag",
        "Delete a repository tag",
        _project(tag_name=_str("Tag name to delete, from list_tags.")),
        ["project_id", "tag_name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_protected_tags",
        "List protected tags and who may create them",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_protected_tag",
        "Get the protection rule for one tag or wildcard",
        _project(
            name=_str("Protected tag name or wildcard, from list_protected_tags.")
        ),
        ["project_id", "name"],
    ),
    _cap(
        "gitlab.protect_tag",
        "Protect a tag or wildcard pattern",
        _project(
            name=_str("Tag name or wildcard such as v*."),
            create_access_level=_access_level(
                "Role allowed to create: 0, 30, 40, or 60."
            ),
        ),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unprotect_tag",
        "Remove protection from a tag",
        _project(name=_str("Protected tag name, from list_protected_tags.")),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
]


def _sha(description="Commit SHA, from list_commits."):
    return _str(description)


_REPOSITORY_CAPABILITIES = [
    _cap(
        "gitlab.list_repository_tree",
        "List files and directories in a repository path",
        _project(
            path=_str("Directory path inside the repository. Defaults to the root."),
            ref=_str("Branch, tag, or commit SHA. Defaults to the default branch."),
            recursive=_bool("Include entries from all subdirectories."),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.compare_refs",
        "Compare two branches, tags, or commits and return commits and diffs",
        _project(
            **{
                "from": _str("Base branch, tag, or commit SHA."),
                "to": _str("Head branch, tag, or commit SHA."),
            },
            straight=_bool(
                "Compare from and to directly instead of from the merge base."
            ),
            from_project_id=_int("Project ID to compare from, for forks.", minimum=1),
        ),
        ["project_id", "from", "to"],
    ),
    _cap(
        "gitlab.list_contributors",
        "List repository contributors with commit counts",
        _project(
            order_by=_str("Field to sort by.", enum=["name", "email", "commits"]),
            sort=_str("Sort direction.", enum=["asc", "desc"]),
            ref=_str("Branch or tag to count from. Defaults to the default branch."),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_merge_base",
        "Find the common ancestor commit of two or more refs",
        _project(refs=_str_list("Two or more branch names, tags, or commit SHAs.")),
        ["project_id", "refs"],
    ),
    _cap(
        "gitlab.get_raw_file",
        "Fetch a repository file as raw text",
        _project(
            file_path=_str(
                "Path of the file in the repository, from list_repository_tree."
            ),
            ref=_str("Branch, tag, or commit SHA. Defaults to the default branch."),
            lfs=_bool("Return the LFS object content instead of the pointer file."),
        ),
        ["project_id", "file_path"],
    ),
    _cap(
        "gitlab.get_file_blame",
        "Show which commit last changed each line of a file",
        _project(
            file_path=_str(
                "Path of the file in the repository, from list_repository_tree."
            ),
            ref=_str("Branch, tag, or commit SHA to blame at."),
            range_start=_int("First line to include, starting at 1.", minimum=1),
            range_end=_int("Last line to include.", minimum=1),
        ),
        ["project_id", "file_path", "ref"],
    ),
    _cap(
        "gitlab.get_blob",
        "Get a git blob by SHA as base64 content",
        _project(sha=_str("Blob SHA, from list_repository_tree entry id.")),
        ["project_id", "sha"],
    ),
    _cap(
        "gitlab.create_commit",
        "Create a commit that adds, updates, moves, or deletes several files",
        _project(
            branch=_str("Branch to commit to. Created from start_branch if missing."),
            commit_message=_str("Commit message."),
            actions={
                "type": "array",
                "description": "File changes to apply in this commit.",
                "items": {
                    "type": "object",
                    "properties": {
                        "action": _str(
                            "Change to make.",
                            enum=["create", "delete", "move", "update", "chmod"],
                        ),
                        "file_path": _str("Path of the file to change."),
                        "previous_path": _str("Original path, for move actions."),
                        "content": _str("New file content, for create and update."),
                        "encoding": _str("Content encoding.", enum=["text", "base64"]),
                        "last_commit_id": _str("Last known commit of the file."),
                        "execute_filemode": _bool("Set the executable bit, for chmod."),
                    },
                    "required": ["action", "file_path"],
                },
            },
            start_branch=_str("Branch to start from when branch does not exist yet."),
            start_sha=_str("Commit SHA to start from when branch does not exist yet."),
            author_email=_str("Commit author email. Defaults to the token user."),
            author_name=_str("Commit author name. Defaults to the token user."),
            force=_bool(
                "Overwrite the branch with a new commit based on start_branch."
            ),
        ),
        ["project_id", "branch", "commit_message", "actions"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.cherry_pick_commit",
        "Cherry-pick a commit onto a branch",
        _project(
            sha=_sha(),
            branch=_str("Target branch, from list_branches."),
            dry_run=_bool("Check for conflicts without committing."),
            message=_str("Custom commit message for the new commit."),
        ),
        ["project_id", "sha", "branch"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.revert_commit",
        "Revert a commit on a branch",
        _project(
            sha=_sha(),
            branch=_str("Target branch, from list_branches."),
            dry_run=_bool("Check for conflicts without committing."),
        ),
        ["project_id", "sha", "branch"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_commit_diff",
        "Get the file diffs introduced by a commit",
        _project(
            sha=_sha(),
            unidiff=_bool("Return diffs in unified diff format."),
            **_paging(),
        ),
        ["project_id", "sha"],
    ),
    _cap(
        "gitlab.list_commit_comments",
        "List comments left on a commit, with author, file path, and line",
        _project(sha=_sha(), **_paging()),
        ["project_id", "sha"],
    ),
    _cap(
        "gitlab.create_commit_comment",
        "Comment on a commit, optionally on a specific line",
        _project(
            sha=_sha(),
            note=_str("Comment text in Markdown."),
            path=_str("File path to comment on, relative to the repository root."),
            line=_int("Line number to comment on. Requires path.", minimum=1),
            line_type=_str(
                "Which side of the diff the line is on.", enum=["new", "old"]
            ),
        ),
        ["project_id", "sha", "note"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_commit_refs",
        "List branches and tags that contain a commit",
        _project(
            sha=_sha(),
            type=_str("Kind of ref to return.", enum=["branch", "tag", "all"]),
            **_paging(),
        ),
        ["project_id", "sha"],
    ),
    _cap(
        "gitlab.list_commit_statuses",
        "List CI and external statuses reported for a commit",
        _project(
            sha=_sha(),
            ref=_str("Only statuses for this branch or tag."),
            stage=_str("Only statuses for this CI stage."),
            name=_str("Only statuses with this job or context name."),
            pipeline_id=_int(
                "Only statuses from this pipeline, from list_pipelines.", minimum=1
            ),
            all=_bool("Include statuses from every pipeline, not only the latest."),
            **_paging(),
        ),
        ["project_id", "sha"],
    ),
    _cap(
        "gitlab.set_commit_status",
        "Report an external build status for a commit",
        _project(
            sha=_sha(),
            state=_str(
                "Status to set.",
                enum=["pending", "running", "success", "failed", "canceled", "skipped"],
            ),
            ref=_str("Branch or tag the status applies to."),
            name=_str("Context name that identifies this status. Defaults to default."),
            target_url=_str("Link shown with the status, such as a build page URL."),
            description=_str("Short description shown with the status."),
            coverage={"type": "number", "description": "Total code coverage percent."},
            pipeline_id=_int(
                "Pipeline to attach the status to, from list_pipelines.", minimum=1
            ),
        ),
        ["project_id", "sha", "state"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_commit_merge_requests",
        "List merge requests that introduced a commit",
        _project(sha=_sha(), **_paging()),
        ["project_id", "sha"],
    ),
    _cap(
        "gitlab.get_commit_signature",
        "Get the GPG, SSH, or X.509 signature of a commit",
        _project(sha=_sha()),
        ["project_id", "sha"],
    ),
]


def _mr_filters():
    return {
        "state": _str(
            "Only merge requests in this state.",
            enum=["opened", "closed", "locked", "merged", "all"],
        ),
        "scope": _str(
            "Whose merge requests to return.",
            enum=["created_by_me", "assigned_to_me", "all"],
        ),
        "labels": _labels_prop("Only merge requests with all of these labels."),
        "milestone": _str("Only merge requests in the milestone with this title."),
        "author_username": _str("Only merge requests opened by this username."),
        "assignee_username": _str("Only merge requests assigned to this username."),
        "reviewer_username": _str(
            "Only merge requests with this username as reviewer."
        ),
        "search": _str("Only merge requests whose title or description contains this."),
        "source_branch": _str("Only merge requests from this source branch."),
        "target_branch": _str("Only merge requests into this target branch."),
        "created_after": _str("Only merge requests created after this ISO 8601 time."),
        "created_before": _str(
            "Only merge requests created before this ISO 8601 time."
        ),
        "updated_after": _str("Only merge requests updated after this ISO 8601 time."),
        "updated_before": _str(
            "Only merge requests updated before this ISO 8601 time."
        ),
        "order_by": _str(
            "Field to sort by.",
            enum=["created_at", "updated_at", "merged_at", "title"],
        ),
        "sort": _str("Sort direction.", enum=["asc", "desc"]),
        **_paging(),
    }


def _note_sorting():
    return {
        "sort": _str("Sort direction.", enum=["asc", "desc"]),
        "order_by": _str("Field to sort by.", enum=["created_at", "updated_at"]),
        **_paging(),
    }


def _duration(description):
    return _str(description + " Use GitLab durations such as 3h30m or 1d.")


def _noteable_capabilities(kind, label, iid_prop):
    note_id = _int(f"Note ID, from list_{kind}_notes.", minimum=1)
    discussion_id = _str(f"Discussion ID, from list_{kind}_discussions.")
    return [
        _cap(
            f"gitlab.list_{kind}_notes",
            f"List comments and system notes on {label}",
            _project(iid=iid_prop(), **_note_sorting()),
            ["project_id", "iid"],
        ),
        _cap(
            f"gitlab.get_{kind}_note",
            f"Get a single comment on {label}",
            _project(iid=iid_prop(), note_id=note_id),
            ["project_id", "iid", "note_id"],
        ),
        _cap(
            f"gitlab.update_{kind}_note",
            f"Edit the text of a comment on {label}",
            _project(
                iid=iid_prop(),
                note_id=note_id,
                body=_str("New comment text in Markdown."),
            ),
            ["project_id", "iid", "note_id", "body"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{kind}_note",
            f"Delete a comment on {label}",
            _project(iid=iid_prop(), note_id=note_id),
            ["project_id", "iid", "note_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.list_{kind}_discussions",
            f"List discussion threads on {label}",
            _project(iid=iid_prop(), **_paging()),
            ["project_id", "iid"],
        ),
        _cap(
            f"gitlab.create_{kind}_discussion",
            f"Start a new discussion thread on {label}",
            _project(
                iid=iid_prop(),
                body=_str("First comment of the thread in Markdown."),
                internal=_bool("Make the thread visible only to project members."),
                **(
                    {
                        "commit_id": _str("Commit SHA to start the thread on."),
                        "position": {
                            "type": "object",
                            "description": "Diff position object for a line comment.",
                        },
                    }
                    if kind == "merge_request"
                    else {}
                ),
            ),
            ["project_id", "iid", "body"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.reply_to_{kind}_discussion",
            f"Reply to a discussion thread on {label}",
            _project(
                iid=iid_prop(),
                discussion_id=discussion_id,
                body=_str("Reply text in Markdown."),
            ),
            ["project_id", "iid", "discussion_id", "body"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.get_{kind}_time_stats",
            f"Get the time estimate and time spent on {label}",
            _project(iid=iid_prop()),
            ["project_id", "iid"],
        ),
        _cap(
            f"gitlab.set_{kind}_time_estimate",
            f"Replace the time estimate on {label}; total time spent is unchanged",
            _project(iid=iid_prop(), duration=_duration("Estimated effort.")),
            ["project_id", "iid", "duration"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.add_{kind}_spent_time",
            f"Log time spent on {label}",
            _project(
                iid=iid_prop(),
                duration=_duration("Time spent."),
                summary=_str("Short note describing the work."),
            ),
            ["project_id", "iid", "duration"],
            scope="api",
            destructive=True,
        ),
    ]


_MERGE_REQUEST_CAPABILITIES = [
    _cap(
        "gitlab.list_all_merge_requests",
        "List merge requests across every project the user can see",
        _mr_filters(),
    ),
    _cap(
        "gitlab.create_merge_request",
        "Open a new merge request",
        _project(
            source_branch=_str("Branch with the changes, from list_branches."),
            target_branch=_str("Branch to merge into, from list_branches."),
            title=_str("Merge request title. Prefix with Draft: to open as a draft."),
            description=_str("Merge request description in Markdown."),
            assignee_ids=_int_list("User IDs to assign, from list_project_members."),
            reviewer_ids=_int_list("User IDs to request review from."),
            labels=_labels_prop("Labels to apply, from list_labels."),
            milestone_id=_int("Milestone ID, from list_milestones.", minimum=1),
            remove_source_branch=_bool("Delete the source branch after merge."),
            squash=_bool("Squash commits when merging."),
            allow_collaboration=_bool(
                "Let members of the target project push to the fork."
            ),
            target_project_id=_int(
                "Target project ID when merging from a fork.", minimum=1
            ),
        ),
        ["project_id", "source_branch", "target_branch", "title"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_merge_request",
        "Edit, close, or reopen a merge request",
        _project(
            iid=_mr_iid(),
            title=_str("New title."),
            description=_str("New description in Markdown."),
            state_event=_str(
                "Close or reopen the merge request.", enum=["close", "reopen"]
            ),
            target_branch=_str("New target branch, from list_branches."),
            assignee_ids=_int_list(
                "User IDs to assign. Pass an empty list to unassign."
            ),
            reviewer_ids=_int_list("User IDs to request review from."),
            labels=_labels_prop("Replace all labels with these."),
            add_labels=_labels_prop("Labels to add."),
            remove_labels=_labels_prop("Labels to remove."),
            milestone_id=_int(
                "Milestone ID, from list_milestones. Use 0 to unset.", minimum=0
            ),
            remove_source_branch=_bool("Delete the source branch after merge."),
            squash=_bool("Squash commits when merging."),
            discussion_locked=_bool("Lock discussions so only members can comment."),
            allow_collaboration=_bool(
                "Let members of the target project push to the fork."
            ),
        ),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_merge_request",
        "Permanently delete a merge request. Requires owner or admin rights.",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_merge_request_commits",
        "List the commits a merge request would merge, newest first",
        _project(iid=_mr_iid(), **_paging()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.list_merge_request_diffs",
        "List file diffs of a merge request, page by page",
        _project(
            iid=_mr_iid(),
            unidiff=_bool("Return diffs in unified diff format."),
            **_paging(),
        ),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.list_merge_request_pipelines",
        "List pipelines that ran for a merge request",
        _project(iid=_mr_iid(), **_paging()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.create_merge_request_pipeline",
        "Run a new merge request pipeline",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_merge_request_approvals",
        "Get approval status and approvers of a merge request",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.get_merge_request_approval_state",
        "Get each approval rule of a merge request and whether it is met",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.rebase_merge_request",
        "Rebase the source branch onto the target branch",
        _project(
            iid=_mr_iid(), skip_ci=_bool("Do not start a pipeline for the rebase.")
        ),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.cancel_merge_request_auto_merge",
        "Cancel a pending merge when the pipeline succeeds",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_merge_request_participants",
        "List users who took part in a merge request",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.list_merge_request_reviewers",
        "List reviewers of a merge request and their review state",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.list_merge_request_closes_issues",
        "List issues that merging this merge request will close",
        _project(iid=_mr_iid(), **_paging()),
        ["project_id", "iid"],
    ),
    *_noteable_capabilities("merge_request", "a merge request", _mr_iid),
    _cap(
        "gitlab.resolve_merge_request_discussion",
        "Resolve or unresolve a merge request discussion thread",
        _project(
            iid=_mr_iid(),
            discussion_id=_str("Discussion ID, from list_merge_request_discussions."),
            resolved=_bool("True to resolve the thread, false to reopen it."),
        ),
        ["project_id", "iid", "discussion_id", "resolved"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_merge_request_draft_notes",
        "List your unpublished review comments on a merge request",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.create_merge_request_draft_note",
        "Add an unpublished review comment to a merge request",
        _project(
            iid=_mr_iid(),
            note=_str("Comment text in Markdown."),
            commit_id=_str("Commit SHA the comment applies to."),
            in_reply_to_discussion_id=_str(
                "Discussion ID to reply to, from list_merge_request_discussions."
            ),
            resolve_discussion=_bool("Resolve the replied discussion when published."),
            position={
                "type": "object",
                "description": "Diff position object for a line comment.",
            },
        ),
        ["project_id", "iid", "note"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_merge_request_draft_note",
        "Delete an unpublished review comment",
        _project(
            iid=_mr_iid(),
            draft_note_id=_int(
                "Draft note ID, from list_merge_request_draft_notes.", minimum=1
            ),
        ),
        ["project_id", "iid", "draft_note_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.publish_merge_request_draft_notes",
        "Publish all of your pending review comments on a merge request",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
]


def _issue_filters():
    return {
        "state": _str("Only issues in this state.", enum=["opened", "closed", "all"]),
        "scope": _str(
            "Whose issues to return.",
            enum=["created_by_me", "assigned_to_me", "all"],
        ),
        "labels": _labels_prop("Only issues with all of these labels."),
        "milestone": _str("Only issues in the milestone with this title."),
        "author_username": _str("Only issues opened by this username."),
        "assignee_username": _str("Only issues assigned to this username."),
        "search": _str("Only issues whose title or description contains this text."),
        "confidential": _bool("Only confidential or only public issues."),
        "issue_type": _str(
            "Only issues of this type.", enum=["issue", "incident", "test_case", "task"]
        ),
        "created_after": _str("Only issues created after this ISO 8601 time."),
        "created_before": _str("Only issues created before this ISO 8601 time."),
        "updated_after": _str("Only issues updated after this ISO 8601 time."),
        "updated_before": _str("Only issues updated before this ISO 8601 time."),
        "due_date": _str(
            "Only issues due in this window.",
            enum=["0", "any", "today", "tomorrow", "overdue", "week", "month"],
        ),
        "order_by": _str(
            "Field to sort by.",
            enum=["created_at", "updated_at", "priority", "due_date", "title"],
        ),
        "sort": _str("Sort direction.", enum=["asc", "desc"]),
        **_paging(),
    }


_ISSUE_CAPABILITIES = [
    _cap(
        "gitlab.list_all_issues",
        "List issues across every project the user can see",
        _issue_filters(),
    ),
    _cap(
        "gitlab.update_issue",
        "Edit, close, or reopen an issue",
        _project(
            iid=_issue_iid(),
            title=_str("New title."),
            description=_str("New description in Markdown."),
            state_event=_str("Close or reopen the issue.", enum=["close", "reopen"]),
            labels=_labels_prop("Replace all labels with these."),
            add_labels=_labels_prop("Labels to add."),
            remove_labels=_labels_prop("Labels to remove."),
            assignee_ids=_int_list(
                "User IDs to assign. Pass an empty list to unassign."
            ),
            milestone_id=_int(
                "Milestone ID, from list_milestones. Use 0 to unset.", minimum=0
            ),
            due_date=_str("Due date as YYYY-MM-DD."),
            confidential=_bool("Make the issue visible only to project members."),
            discussion_locked=_bool("Lock discussions so only members can comment."),
            weight=_int("Issue weight. Premium tiers only.", minimum=0),
            issue_type=_str(
                "Issue type.", enum=["issue", "incident", "test_case", "task"]
            ),
        ),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_issue",
        "Permanently delete an issue. Requires owner or admin rights.",
        _project(iid=_issue_iid()),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.move_issue",
        "Move an issue to another project",
        _project(
            iid=_issue_iid(),
            to_project_id=_int(
                "Destination project ID, from list_projects.", minimum=1
            ),
        ),
        ["project_id", "iid", "to_project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.clone_issue",
        "Copy an issue into another project",
        _project(
            iid=_issue_iid(),
            to_project_id=_int(
                "Destination project ID, from list_projects.", minimum=1
            ),
            with_notes=_bool("Copy comments and system notes too."),
        ),
        ["project_id", "iid", "to_project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_issues_statistics",
        "Count open, closed, and total issues in a project",
        _project(
            labels=_labels_prop("Only count issues with all of these labels."),
            milestone=_str("Only count issues in the milestone with this title."),
            assignee_username=_str("Only count issues assigned to this username."),
            author_username=_str("Only count issues opened by this username."),
            search=_str("Only count issues whose title or description contains this."),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_issue_participants",
        "List users who took part in an issue",
        _project(iid=_issue_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.list_issue_related_merge_requests",
        "List merge requests that mention an issue",
        _project(iid=_issue_iid(), **_paging()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.list_issue_closed_by",
        "List merge requests that will close an issue when merged",
        _project(iid=_issue_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.list_issue_links",
        "List issues linked to an issue",
        _project(iid=_issue_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.create_issue_link",
        "Link an issue to another issue",
        _project(
            iid=_issue_iid(),
            target_project_id={
                "oneOf": [{"type": "string"}, {"type": "integer"}],
                "description": "Project ID or path of the target issue, from list_projects.",
            },
            target_issue_iid=_int(
                "IID of the issue to link to, from list_issues.", minimum=1
            ),
            link_type=_str(
                "Relationship from this issue to the target.",
                enum=["relates_to", "blocks", "is_blocked_by"],
            ),
        ),
        ["project_id", "iid", "target_project_id", "target_issue_iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_issue_link",
        "Remove a link between two issues",
        _project(
            iid=_issue_iid(),
            issue_link_id=_int("Link ID, from list_issue_links.", minimum=1),
        ),
        ["project_id", "iid", "issue_link_id"],
        scope="api",
        destructive=True,
    ),
    *_noteable_capabilities("issue", "an issue", _issue_iid),
]


def _member_access_level(description):
    return _int(description, enum=[5, 10, 15, 20, 30, 40, 50])


def _event_filters():
    return {
        "action": _str(
            "Only events of this action.",
            enum=[
                "approved",
                "closed",
                "commented",
                "created",
                "destroyed",
                "expired",
                "joined",
                "left",
                "merged",
                "pushed",
                "reopened",
                "updated",
            ],
        ),
        "target_type": _str(
            "Only events on this kind of object.",
            enum=[
                "epic",
                "issue",
                "merge_request",
                "milestone",
                "note",
                "project",
                "snippet",
                "user",
            ],
        ),
        "before": _str("Only events before this date, as YYYY-MM-DD."),
        "after": _str("Only events after this date, as YYYY-MM-DD."),
        "sort": _str("Sort by creation date.", enum=["asc", "desc"]),
        **_paging(),
    }


def _group_settings():
    return {
        "description": _str("Group description."),
        "visibility": _str("Group visibility.", enum=["private", "internal", "public"]),
        "project_creation_level": _str(
            "Who can create projects.", enum=["noone", "maintainer", "developer"]
        ),
        "subgroup_creation_level": _str(
            "Who can create subgroups.", enum=["owner", "maintainer"]
        ),
        "request_access_enabled": _bool("Let users request to join the group."),
        "share_with_group_lock": _bool(
            "Stop projects from being shared with other groups."
        ),
        "lfs_enabled": _bool("Enable Git LFS for projects in the group."),
        "default_branch": _str("Default branch name for new projects."),
    }


def _member_capabilities(kind, scope_props, owner):
    member_list = f"gitlab.list_{kind}_members"
    user_id = _int(
        f"User ID of the member, from list_{kind}_members.",
        minimum=1,
        **{"x-enum-from": member_list},
    )
    required = ["group_id"] if kind == "group" else ["project_id"]
    return [
        _cap(
            member_list,
            f"List members of a {owner} and their roles",
            scope_props(
                query=_str("Only members whose name or username contains this text."),
                user_ids=_int_list("Only these user IDs."),
                include_inherited=_bool(
                    "Include members inherited from parent groups."
                ),
                **_paging(),
            ),
            required,
        ),
        _cap(
            f"gitlab.add_{kind}_member",
            f"Add a user to a {owner} with a role",
            scope_props(
                user_id=_int("User ID to add, from list_users.", minimum=1),
                access_level=_member_access_level(
                    "Role: 10 guest, 20 reporter, 30 developer, 40 maintainer, 50 owner."
                ),
                expires_at=_str("Membership end date as YYYY-MM-DD."),
            ),
            required + ["user_id", "access_level"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.update_{kind}_member",
            f"Change the role or expiry of a {owner} member",
            scope_props(
                user_id=user_id,
                access_level=_member_access_level(
                    "Role: 10 guest, 20 reporter, 30 developer, 40 maintainer, 50 owner."
                ),
                expires_at=_str("Membership end date as YYYY-MM-DD."),
            ),
            required + ["user_id", "access_level"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.remove_{kind}_member",
            f"Revoke a user's direct membership of a {owner}; inherited access stays",
            scope_props(user_id=user_id),
            required + ["user_id"],
            scope="api",
            destructive=True,
        ),
    ]


_GROUP_CAPABILITIES = [
    _cap(
        "gitlab.list_groups",
        "List groups visible to the authenticated user",
        {
            "search": _str("Only groups whose name or path contains this text."),
            "owned": _bool("Only groups the user owns."),
            "min_access_level": _member_access_level(
                "Only groups where the user has this role."
            ),
            "top_level_only": _bool("Only top level groups, no subgroups."),
            "all_available": _bool(
                "Include every group the user can see, not only memberships."
            ),
            "order_by": _str(
                "Field to sort by.", enum=["name", "path", "id", "similarity"]
            ),
            "sort": _str("Sort direction.", enum=["asc", "desc"]),
            **_paging(),
        },
    ),
    _cap(
        "gitlab.get_group",
        "Get a group by ID or full path",
        _group(),
        ["group_id"],
    ),
    _cap(
        "gitlab.create_group",
        "Create a group or subgroup",
        {
            "name": _str("Display name of the group."),
            "path": _str("URL path of the group."),
            "parent_id": _int(
                "Parent group ID for a subgroup, from list_groups.", minimum=1
            ),
            **_group_settings(),
        },
        ["name", "path"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_group",
        "Change the name, path, or settings of a group",
        _group(
            name=_str("New display name."),
            path=_str("New URL path."),
            **_group_settings(),
        ),
        ["group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_group",
        "Delete a group and every project in it",
        _group(),
        ["group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_subgroups",
        "List the direct subgroups of a group",
        _group(
            search=_str("Only subgroups whose name or path contains this text."),
            owned=_bool("Only subgroups the user owns."),
            min_access_level=_member_access_level(
                "Only subgroups where the user has this role."
            ),
            order_by=_str("Field to sort by.", enum=["name", "path", "id"]),
            sort=_str("Sort direction.", enum=["asc", "desc"]),
            **_paging(),
        ),
        ["group_id"],
    ),
    _cap(
        "gitlab.list_group_projects",
        "List projects owned by a group, optionally including subgroups",
        _group(
            search=_str("Only projects whose name contains this text."),
            archived=_bool("Only archived or only active projects."),
            visibility=_str(
                "Only projects with this visibility.",
                enum=["private", "internal", "public"],
            ),
            include_subgroups=_bool("Include projects in subgroups."),
            owned=_bool("Only projects the user owns."),
            starred=_bool("Only projects the user starred."),
            order_by=_str(
                "Field to sort by.",
                enum=[
                    "id",
                    "name",
                    "path",
                    "created_at",
                    "updated_at",
                    "last_activity_at",
                ],
            ),
            sort=_str("Sort direction.", enum=["asc", "desc"]),
            **_paging(),
        ),
        ["group_id"],
    ),
    _cap(
        "gitlab.list_group_issues",
        "List issues in every project of a group",
        _group(**_issue_filters()),
        ["group_id"],
    ),
    _cap(
        "gitlab.list_group_merge_requests",
        "List merge requests in every project of a group",
        _group(**_mr_filters()),
        ["group_id"],
    ),
    _cap(
        "gitlab.search_group",
        "Search inside one group",
        _group(
            scope=_str(
                "Kind of result to search for.",
                enum=[
                    "projects",
                    "issues",
                    "merge_requests",
                    "milestones",
                    "users",
                    "blobs",
                    "commits",
                    "notes",
                    "wiki_blobs",
                ],
            ),
            search=_str("Text to search for."),
            **_paging(),
        ),
        ["group_id", "scope", "search"],
    ),
    *_member_capabilities("group", _group, "group"),
    *_member_capabilities("project", _project, "project"),
    _cap(
        "gitlab.list_users",
        "Find users by name, username, or email",
        {
            "search": _str("Name, username, or public email to search for."),
            "username": _str("Exact username to look up."),
            "active": _bool("Only active users."),
            "blocked": _bool("Only blocked users."),
            "humans": _bool("Leave out bot and service accounts."),
            **_paging(),
        },
    ),
    _cap(
        "gitlab.get_user",
        "Get a user's public profile",
        {
            "user_id": _int(
                "User ID, from list_users.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_users"},
            )
        },
        ["user_id"],
    ),
    _cap(
        "gitlab.list_user_projects",
        "List projects owned by a user",
        {
            "user_id": {
                "oneOf": [{"type": "string"}, {"type": "integer"}],
                "description": "User ID or username, from list_users.",
            },
            "search": _str("Only projects whose name contains this text."),
            "owned": _bool("Only projects the user owns."),
            "membership": _bool("Only projects the user is a member of."),
            "archived": _bool("Only archived or only active projects."),
            "visibility": _str(
                "Only projects with this visibility.",
                enum=["private", "internal", "public"],
            ),
            "order_by": _str(
                "Field to sort by.",
                enum=[
                    "id",
                    "name",
                    "path",
                    "created_at",
                    "updated_at",
                    "last_activity_at",
                ],
            ),
            "sort": _str("Sort direction.", enum=["asc", "desc"]),
            **_paging(),
        },
        ["user_id"],
    ),
    _cap(
        "gitlab.list_namespaces",
        "List user and group namespaces you can create projects in",
        {
            "search": _str("Only namespaces whose name or path contains this text."),
            "owned_only": _bool("Only namespaces the user owns."),
            "top_level_only": _bool("Only top level namespaces."),
            **_paging(),
        },
    ),
    _cap(
        "gitlab.get_namespace",
        "Get a namespace by ID or full path",
        {
            "namespace_id": {
                "oneOf": [{"type": "string"}, {"type": "integer"}],
                "description": "Namespace ID or full path, from list_namespaces.",
                "x-enum-from": "gitlab.list_namespaces",
            }
        },
        ["namespace_id"],
    ),
    _cap(
        "gitlab.list_events",
        "List recent activity of the authenticated user",
        _event_filters(),
    ),
    _cap(
        "gitlab.list_project_events",
        "List recent activity in a project",
        _project(**_event_filters()),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_user_events",
        "List recent public activity of a user",
        {
            "user_id": {
                "oneOf": [{"type": "string"}, {"type": "integer"}],
                "description": "User ID or username, from list_users.",
            },
            **_event_filters(),
        },
        ["user_id"],
    ),
]


def _label_capabilities(prefix, owner, scope_props, required):
    label_id = _str(
        f"Label ID or name, from list_{prefix}labels.",
        **{"x-enum-from": f"gitlab.list_{prefix}labels"},
    )
    color = _str("Color as #RRGGBB or a CSS color name.")
    return [
        _cap(
            f"gitlab.list_{prefix}labels",
            f"List labels defined in a {owner}",
            scope_props(
                search=_str("Only labels whose name contains this text."),
                with_counts=_bool(
                    "Include open and closed issue and merge request counts."
                ),
                include_ancestor_groups=_bool("Include labels from parent groups."),
                **_paging(),
            ),
            required,
        ),
        _cap(
            f"gitlab.get_{prefix}label",
            f"Get a {owner} label with its color, description, and open issue counts",
            scope_props(label_id=label_id),
            required + ["label_id"],
        ),
        _cap(
            f"gitlab.create_{prefix}label",
            f"Add a label with a name and color to a {owner}",
            scope_props(
                name=_str("Label name. Use key::value for a scoped label."),
                color=color,
                description=_str("Label description."),
                priority=_int("Priority, lower numbers rank higher.", minimum=0),
            ),
            required + ["name", "color"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.update_{prefix}label",
            f"Rename or recolor a label in a {owner}",
            scope_props(
                label_id=label_id,
                new_name=_str("New label name."),
                color=color,
                description=_str("New label description."),
                priority=_int("Priority, lower numbers rank higher.", minimum=0),
            ),
            required + ["label_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{prefix}label",
            f"Delete a {owner} label and remove it from its issues and merge requests",
            scope_props(label_id=label_id),
            required + ["label_id"],
            scope="api",
            destructive=True,
        ),
    ]


def _milestone_capabilities(prefix, owner, scope_props, required):
    milestone_id = _int(
        f"Milestone ID, from list_{prefix}milestones.",
        minimum=1,
        **{"x-enum-from": f"gitlab.list_{prefix}milestones"},
    )
    dates = {
        "start_date": _str("Start date as YYYY-MM-DD."),
        "due_date": _str("Due date as YYYY-MM-DD."),
    }
    return [
        _cap(
            f"gitlab.list_{prefix}milestones",
            f"List {owner} milestones with their dates and state, filtered by title or state",
            scope_props(
                state=_str("Only milestones in this state.", enum=["active", "closed"]),
                title=_str("Only the milestone with this exact title."),
                search=_str(
                    "Only milestones whose title or description contains this."
                ),
                iids=_int_list("Only milestones with these IIDs."),
                include_ancestors=_bool("Include milestones from parent groups."),
                **_paging(),
            ),
            required,
        ),
        _cap(
            f"gitlab.get_{prefix}milestone",
            f"Get a {owner} milestone with its start date, due date, and state",
            scope_props(milestone_id=milestone_id),
            required + ["milestone_id"],
        ),
        _cap(
            f"gitlab.create_{prefix}milestone",
            f"Add a milestone with optional start and due dates to a {owner}",
            scope_props(
                title=_str("Milestone title."),
                description=_str("Milestone description."),
                **dates,
            ),
            required + ["title"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.update_{prefix}milestone",
            f"Edit, close, or reopen a milestone of a {owner}",
            scope_props(
                milestone_id=milestone_id,
                title=_str("New title."),
                description=_str("New description."),
                state_event=_str(
                    "Close or reopen the milestone.", enum=["close", "activate"]
                ),
                **dates,
            ),
            required + ["milestone_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{prefix}milestone",
            f"Delete a {owner} milestone; its issues and merge requests lose the milestone",
            scope_props(milestone_id=milestone_id),
            required + ["milestone_id"],
            scope="api",
            destructive=True,
        ),
    ]


_LABEL_MILESTONE_CAPABILITIES = [
    *_label_capabilities("", "project", _project, ["project_id"]),
    *_label_capabilities("group_", "group", _group, ["group_id"]),
    *_milestone_capabilities("", "project", _project, ["project_id"]),
    *_milestone_capabilities("group_", "group", _group, ["group_id"]),
    _cap(
        "gitlab.list_milestone_issues",
        "List issues assigned to a project milestone",
        _project(
            milestone_id=_int(
                "Milestone ID, from list_milestones.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_milestones"},
            ),
            **_paging(),
        ),
        ["project_id", "milestone_id"],
    ),
    _cap(
        "gitlab.list_milestone_merge_requests",
        "List merge requests assigned to a project milestone",
        _project(
            milestone_id=_int(
                "Milestone ID, from list_milestones.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_milestones"},
            ),
            **_paging(),
        ),
        ["project_id", "milestone_id"],
    ),
]


def _feature_access(description):
    return _str(description, enum=["disabled", "private", "enabled"])


def _project_settings():
    return {
        "description": _str("Project description."),
        "visibility": _str(
            "Project visibility.", enum=["private", "internal", "public"]
        ),
        "default_branch": _str("Default branch name."),
        "topics": _str_list("Topics to tag the project with."),
        "issues_access_level": _feature_access("Who can use issues."),
        "merge_requests_access_level": _feature_access("Who can use merge requests."),
        "wiki_access_level": _feature_access("Who can use the wiki."),
        "builds_access_level": _feature_access("Who can use CI/CD."),
        "snippets_access_level": _feature_access("Who can use project snippets."),
        "lfs_enabled": _bool("Enable Git LFS."),
        "request_access_enabled": _bool("Let users request to join the project."),
    }


_PROJECT_CAPABILITIES = [
    _cap(
        "gitlab.create_project",
        "Create a project in your namespace or a group",
        {
            "name": _str("Project name. Defaults to path when left empty."),
            "path": _str("URL path of the project. Defaults to name when left empty."),
            "namespace_id": _int(
                "Group or user namespace ID, from list_namespaces.", minimum=1
            ),
            "initialize_with_readme": _bool("Create an initial commit with a README."),
            **_project_settings(),
        },
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_project",
        "Change project settings such as name, visibility, and merge rules",
        _project(
            name=_str("New project name."),
            path=_str("New URL path."),
            **_project_settings(),
            merge_method=_str(
                "How merge requests merge.", enum=["merge", "rebase_merge", "ff"]
            ),
            squash_option=_str(
                "Squash policy.", enum=["never", "always", "default_on", "default_off"]
            ),
            only_allow_merge_if_pipeline_succeeds=_bool(
                "Block merges until the pipeline passes."
            ),
            only_allow_merge_if_all_discussions_are_resolved=_bool(
                "Block merges until every thread is resolved."
            ),
            remove_source_branch_after_merge=_bool(
                "Delete source branches after merge by default."
            ),
            ci_config_path=_str("Path of the CI configuration file."),
        ),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_project",
        "Delete a project and all of its data",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.fork_project",
        "Fork a project into a namespace",
        _project(
            namespace_id=_int(
                "Namespace ID to fork into, from list_namespaces.", minimum=1
            ),
            namespace_path=_str("Namespace path to fork into, from list_namespaces."),
            name=_str("Name of the fork."),
            path=_str("URL path of the fork."),
            description=_str("Description of the fork."),
            visibility=_str(
                "Visibility of the fork.", enum=["private", "internal", "public"]
            ),
            branches=_str("Only fork these branches, separated by commas."),
        ),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_project_forks",
        "List projects forked from this project that the token can see",
        _project(
            search=_str("Only forks whose name contains this text."),
            owned=_bool("Only forks the user owns."),
            visibility=_str(
                "Only forks with this visibility.",
                enum=["private", "internal", "public"],
            ),
            order_by=_str(
                "Field to sort by.",
                enum=[
                    "id",
                    "name",
                    "path",
                    "created_at",
                    "updated_at",
                    "last_activity_at",
                ],
            ),
            sort=_str("Sort direction.", enum=["asc", "desc"]),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.star_project",
        "Add a project to the starred list of the token's user",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unstar_project",
        "Remove your star from a project",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.archive_project",
        "Archive a project so it becomes read-only",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unarchive_project",
        "Unarchive a project so it accepts changes again",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_project_starrers",
        "List users who starred a project",
        _project(search=_str("Only users whose name contains this text."), **_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.transfer_project",
        "Move a project to another namespace",
        _project(
            namespace={
                "oneOf": [{"type": "string"}, {"type": "integer"}],
                "description": "Destination namespace ID or path, from list_namespaces.",
            }
        ),
        ["project_id", "namespace"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_project_languages",
        "Get the percentage of each programming language in a project",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.share_project_with_group",
        "Give every member of a group access to a project",
        _project(
            group_id=_int("Group ID to share with, from list_groups.", minimum=1),
            group_access=_int(
                "Role for the group: 10, 20, 30, 40, or 50.", enum=[10, 20, 30, 40, 50]
            ),
            expires_at=_str("Share end date as YYYY-MM-DD."),
        ),
        ["project_id", "group_id", "group_access"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unshare_project_with_group",
        "Stop sharing a project with a group",
        _project(group_id=_int("Group ID the project is shared with.", minimum=1)),
        ["project_id", "group_id"],
        scope="api",
        destructive=True,
    ),
]


def _hook_settings():
    events = {
        "push_events": "pushes",
        "tag_push_events": "tag pushes",
        "issues_events": "issue changes",
        "confidential_issues_events": "confidential issue changes",
        "merge_requests_events": "merge request changes",
        "note_events": "new comments",
        "confidential_note_events": "comments on confidential issues",
        "job_events": "CI job status changes",
        "pipeline_events": "pipeline status changes",
        "wiki_page_events": "wiki page changes",
        "deployment_events": "deployments",
        "releases_events": "releases",
    }
    props = {
        key: _bool(f"Send the webhook on {label}.") for key, label in events.items()
    }
    props.update(
        {
            "name": _str("Display name of the webhook."),
            "description": _str("Description of the webhook."),
            "token": _str("Secret sent in the X-Gitlab-Token header. Never returned."),
            "push_events_branch_filter": _str(
                "Only send push events for matching branches."
            ),
            "branch_filter_strategy": _str(
                "How to match the branch filter.",
                enum=["wildcard", "regex", "all_branches"],
            ),
            "enable_ssl_verification": _bool("Verify the TLS certificate of the URL."),
        }
    )
    return props


def _hook_id():
    return _int(
        "Webhook ID, from list_project_hooks.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_project_hooks"},
    )


def _variable_capabilities(prefix, owner, scope_props, required):
    key = _str(
        f"Variable key, from list_{prefix}_variables.",
        **{"x-enum-from": f"gitlab.list_{prefix}_variables"},
    )
    settings = {
        "variable_type": _str("Variable type.", enum=["env_var", "file"]),
        "protected": _bool("Only expose the variable to protected branches and tags."),
        "masked": _bool("Mask the value in job logs."),
        "raw": _bool("Do not expand variable references inside the value."),
        "environment_scope": _str(
            "Environments the variable applies to, such as * or prod."
        ),
        "description": _str("Description of the variable."),
    }
    return [
        _cap(
            f"gitlab.list_{prefix}_variables",
            f"List CI/CD variables of a {owner}. Values are never returned.",
            scope_props(**_paging()),
            required,
        ),
        _cap(
            f"gitlab.get_{prefix}_variable",
            f"Get the settings of one CI/CD variable of a {owner}. The value is withheld.",
            scope_props(
                key=key,
                environment_scope=_str("Environment scope to pick when keys repeat."),
            ),
            required + ["key"],
        ),
        _cap(
            f"gitlab.create_{prefix}_variable",
            f"Create a CI/CD variable in a {owner}",
            scope_props(
                key=_str("Variable key. Letters, digits, and underscores only."),
                value=_str("Variable value."),
                masked_and_hidden=_bool(
                    "Mask the value and hide it in the UI for good."
                ),
                **settings,
            ),
            required + ["key", "value"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.update_{prefix}_variable",
            f"Change the value or settings of a CI/CD variable in a {owner}",
            scope_props(
                key=key,
                value=_str("New variable value."),
                filter_environment_scope=_str(
                    "Environment scope to pick when keys repeat."
                ),
                **settings,
            ),
            required + ["key"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{prefix}_variable",
            f"Delete a CI/CD variable from a {owner}",
            scope_props(
                key=key,
                environment_scope=_str("Environment scope to pick when keys repeat."),
            ),
            required + ["key"],
            scope="api",
            destructive=True,
        ),
    ]


def _token_capabilities(prefix, owner, scope_props, required):
    return [
        _cap(
            f"gitlab.list_{prefix}_access_tokens",
            f"List access tokens of a {owner}. Token secrets are never returned.",
            scope_props(
                state=_str(
                    "Only active or only inactive tokens.", enum=["active", "inactive"]
                ),
                **_paging(),
            ),
            required,
        ),
        _cap(
            f"gitlab.revoke_{prefix}_access_token",
            f"Revoke a {owner} bot token at once; calls that use it start failing",
            scope_props(
                token_id=_int(
                    f"Token ID, from list_{prefix}_access_tokens.",
                    minimum=1,
                    **{"x-enum-from": f"gitlab.list_{prefix}_access_tokens"},
                )
            ),
            required + ["token_id"],
            scope="api",
            destructive=True,
        ),
    ]


_SETTINGS_CAPABILITIES = [
    _cap(
        "gitlab.list_project_hooks",
        "List webhooks configured on a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_project_hook",
        "Get one project webhook",
        _project(hook_id=_hook_id()),
        ["project_id", "hook_id"],
    ),
    _cap(
        "gitlab.create_project_hook",
        "Add a webhook to a project",
        _project(
            url=_str("HTTPS endpoint that receives the events."), **_hook_settings()
        ),
        ["project_id", "url"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_project_hook",
        "Change the URL or events of a project webhook",
        _project(
            hook_id=_hook_id(),
            url=_str("HTTPS endpoint that receives the events."),
            **_hook_settings(),
        ),
        ["project_id", "hook_id", "url"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_project_hook",
        "Remove a webhook from a project",
        _project(hook_id=_hook_id()),
        ["project_id", "hook_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.test_project_hook",
        "Send a test event to a project webhook",
        _project(
            hook_id=_hook_id(),
            trigger=_str(
                "Event to simulate.",
                enum=[
                    "push_events",
                    "tag_push_events",
                    "issues_events",
                    "confidential_issues_events",
                    "note_events",
                    "merge_requests_events",
                    "job_events",
                    "pipeline_events",
                    "wiki_page_events",
                    "releases_events",
                ],
            ),
        ),
        ["project_id", "hook_id", "trigger"],
        scope="api",
        destructive=True,
    ),
    *_variable_capabilities("project", "project", _project, ["project_id"]),
    *_variable_capabilities("group", "group", _group, ["group_id"]),
    _cap(
        "gitlab.list_deploy_keys",
        "List SSH deploy keys enabled on a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.create_deploy_key",
        "Add an SSH deploy key to a project",
        _project(
            title=_str("Name of the deploy key."),
            key=_str("Public SSH key, such as ssh-ed25519 AAAA..."),
            can_push=_bool("Allow the key to push to the repository."),
            expires_at=_str("Expiry time in ISO 8601 format."),
        ),
        ["project_id", "title", "key"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_deploy_key",
        "Remove a deploy key from a project",
        _project(
            key_id=_int(
                "Deploy key ID, from list_deploy_keys.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_deploy_keys"},
            )
        ),
        ["project_id", "key_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.enable_deploy_key",
        "Enable an existing deploy key from another project on this project",
        _project(
            key_id=_int("Deploy key ID from another project you maintain.", minimum=1)
        ),
        ["project_id", "key_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_deploy_tokens",
        "List deploy tokens of a project. Token secrets are never returned.",
        _project(
            active=_bool("Only tokens that are not revoked or expired."), **_paging()
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.revoke_deploy_token",
        "Revoke a deploy token of a project",
        _project(
            token_id=_int(
                "Deploy token ID, from list_deploy_tokens.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_deploy_tokens"},
            )
        ),
        ["project_id", "token_id"],
        scope="api",
        destructive=True,
    ),
    *_token_capabilities("project", "project", _project, ["project_id"]),
    *_token_capabilities("group", "group", _group, ["group_id"]),
]

_JOB_STATES = [
    "created",
    "pending",
    "running",
    "failed",
    "success",
    "canceled",
    "skipped",
    "waiting_for_resource",
    "manual",
]


def _pipeline_id(description="Pipeline ID, from list_pipelines."):
    return _int(description, minimum=1, **{"x-enum-from": "gitlab.list_pipelines"})


def _schedule_id():
    return _int(
        "Schedule ID, from list_pipeline_schedules.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_pipeline_schedules"},
    )


def _environment_id():
    return _int(
        "Environment ID, from list_environments.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_environments"},
    )


def _deployment_id():
    return _int(
        "Deployment ID, from list_deployments.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_deployments"},
    )


def _runner_filters():
    return {
        "type": _str(
            "Only runners of this type.",
            enum=["instance_type", "group_type", "project_type"],
        ),
        "status": _str(
            "Only runners with this status.",
            enum=["online", "offline", "stale", "never_contacted"],
        ),
        "paused": _bool("Only paused or only active runners."),
        "tag_list": _str("Only runners with all of these tags, separated by commas."),
        **_paging(),
    }


_DEPLOYMENT_STATES = ["created", "running", "success", "failed", "canceled", "blocked"]


_CICD_CAPABILITIES = [
    _cap(
        "gitlab.list_project_jobs",
        "List CI jobs across all pipelines of a project",
        _project(
            scope={
                "type": "array",
                "items": {"type": "string", "enum": _JOB_STATES},
                "description": "Only jobs in these states.",
            },
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.erase_job",
        "Erase the log and artifacts of a finished CI job",
        _project(
            job_id=_int(
                "Job ID, from list_project_jobs.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_project_jobs"},
            )
        ),
        ["project_id", "job_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_pipeline_bridges",
        "List trigger jobs of a pipeline and their downstream pipelines",
        _project(
            pipeline_id=_pipeline_id(),
            scope={
                "type": "array",
                "items": {"type": "string", "enum": _JOB_STATES},
                "description": "Only bridge jobs in these states.",
            },
            **_paging(),
        ),
        ["project_id", "pipeline_id"],
    ),
    _cap(
        "gitlab.delete_pipeline",
        "Delete a pipeline with its jobs, logs, and artifacts",
        _project(pipeline_id=_pipeline_id()),
        ["project_id", "pipeline_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_latest_pipeline",
        "Get the latest pipeline for a branch or tag",
        _project(ref=_str("Branch or tag. Defaults to the default branch.")),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_pipeline_variables",
        "List variables a pipeline was started with. Values are withheld.",
        _project(pipeline_id=_pipeline_id()),
        ["project_id", "pipeline_id"],
    ),
    _cap(
        "gitlab.get_pipeline_test_report_summary",
        "Get pass, fail, and skip counts of a pipeline's test reports",
        _project(pipeline_id=_pipeline_id()),
        ["project_id", "pipeline_id"],
    ),
    _cap(
        "gitlab.list_pipeline_schedules",
        "List scheduled pipelines of a project",
        _project(
            scope=_str(
                "Only active or only inactive schedules.", enum=["active", "inactive"]
            ),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_pipeline_schedule",
        "Get one pipeline schedule with its last pipeline",
        _project(schedule_id=_schedule_id()),
        ["project_id", "schedule_id"],
    ),
    _cap(
        "gitlab.create_pipeline_schedule",
        "Schedule pipelines to run on a cron timetable",
        _project(
            description=_str("Description of the schedule."),
            ref=_str("Branch or tag to run, from list_branches."),
            cron=_str("Cron expression such as 0 3 * * 1."),
            cron_timezone=_str("Time zone name such as UTC or Europe/Berlin."),
            active=_bool("Start the schedule active. Defaults to true."),
        ),
        ["project_id", "description", "ref", "cron"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_pipeline_schedule",
        "Change the timetable, ref, or state of a pipeline schedule",
        _project(
            schedule_id=_schedule_id(),
            description=_str("New description."),
            ref=_str("New branch or tag, from list_branches."),
            cron=_str("New cron expression."),
            cron_timezone=_str("New time zone name."),
            active=_bool("Turn the schedule on or off."),
        ),
        ["project_id", "schedule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_pipeline_schedule",
        "Delete a pipeline schedule so it no longer starts pipelines",
        _project(schedule_id=_schedule_id()),
        ["project_id", "schedule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.play_pipeline_schedule",
        "Run a scheduled pipeline right now",
        _project(schedule_id=_schedule_id()),
        ["project_id", "schedule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_pipeline_triggers",
        "List pipeline trigger tokens of a project. Token secrets are never returned.",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.delete_pipeline_trigger",
        "Delete a pipeline trigger token",
        _project(
            trigger_id=_int(
                "Trigger ID, from list_pipeline_triggers.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_pipeline_triggers"},
            )
        ),
        ["project_id", "trigger_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.lint_ci_config",
        "Validate CI/CD YAML, either given content or the project's own file",
        _project(
            content=_str(
                "CI/CD YAML to check. Leave empty to check the project's file."
            ),
            dry_run=_bool("Simulate pipeline creation for a deeper check."),
            include_jobs=_bool("Return the list of jobs the config would create."),
            ref=_str("Branch or tag used for a dry run with content."),
            content_ref=_str("Commit, branch, or tag to read the project's file from."),
            dry_run_ref=_str("Branch or tag used for a dry run of the project's file."),
        ),
        ["project_id"],
        scope="api",
    ),
    _cap(
        "gitlab.list_environments",
        "List deployment environments of a project",
        _project(
            name=_str("Only the environment with this exact name."),
            search=_str("Only environments whose name contains this text."),
            states=_str(
                "Only environments in this state.",
                enum=["available", "stopping", "stopped"],
            ),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_environment",
        "Get one environment with its last deployment",
        _project(environment_id=_environment_id()),
        ["project_id", "environment_id"],
    ),
    _cap(
        "gitlab.create_environment",
        "Create a deployment environment",
        _project(
            name=_str("Environment name such as production."),
            external_url=_str("URL where the environment is reachable."),
            tier=_str(
                "Environment tier.",
                enum=["production", "staging", "testing", "development", "other"],
            ),
            description=_str("Description of the environment."),
        ),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_environment",
        "Change the URL, tier, or description of an environment",
        _project(
            environment_id=_environment_id(),
            external_url=_str("New URL where the environment is reachable."),
            tier=_str(
                "New environment tier.",
                enum=["production", "staging", "testing", "development", "other"],
            ),
            description=_str("New description."),
        ),
        ["project_id", "environment_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.stop_environment",
        "Stop an environment and run its stop job",
        _project(
            environment_id=_environment_id(),
            force=_bool("Stop without running the on_stop job."),
        ),
        ["project_id", "environment_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_environment",
        "Delete a stopped environment",
        _project(environment_id=_environment_id()),
        ["project_id", "environment_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_deployments",
        "List deployments of a project",
        _project(
            environment=_str("Only deployments to this environment name."),
            status=_str("Only deployments with this status.", enum=_DEPLOYMENT_STATES),
            order_by=_str(
                "Field to sort by.",
                enum=["id", "iid", "created_at", "updated_at", "finished_at", "ref"],
            ),
            sort=_str("Sort direction.", enum=["asc", "desc"]),
            updated_after=_str("Only deployments updated after this ISO 8601 time."),
            updated_before=_str("Only deployments updated before this ISO 8601 time."),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_deployment",
        "Get a deployment with its status, environment, commit, and job",
        _project(deployment_id=_deployment_id()),
        ["project_id", "deployment_id"],
    ),
    _cap(
        "gitlab.create_deployment",
        "Record a deployment made outside GitLab CI",
        _project(
            environment=_str("Environment name, from list_environments."),
            sha=_str("Commit SHA that was deployed."),
            ref=_str("Branch or tag that was deployed."),
            tag=_bool("True when ref is a tag."),
            status=_str(
                "Deployment status.", enum=["running", "success", "failed", "canceled"]
            ),
        ),
        ["project_id", "environment", "sha", "ref", "status"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_deployment",
        "Change the status of a deployment recorded outside GitLab CI",
        _project(
            deployment_id=_deployment_id(),
            status=_str(
                "New status.", enum=["running", "success", "failed", "canceled"]
            ),
        ),
        ["project_id", "deployment_id", "status"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_project_runners",
        "List CI runners available to a project",
        _project(**_runner_filters()),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_runners",
        "List CI runners the authenticated user owns",
        _runner_filters(),
    ),
    _cap(
        "gitlab.get_runner",
        "Get details of one CI runner",
        {
            "runner_id": _int(
                "Runner ID, from list_runners.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_runners"},
            )
        },
        ["runner_id"],
    ),
]


def _release_tag():
    return _str(
        "Release tag name, from list_releases.",
        **{"x-enum-from": "gitlab.list_releases"},
    )


def _release_link_settings():
    return {
        "direct_asset_path": _str(
            "Path for a permanent link, such as /binaries/app.zip."
        ),
        "link_type": _str(
            "Kind of asset.", enum=["other", "runbook", "image", "package"]
        ),
    }


def _release_link_id():
    return _int(
        "Link ID, from list_release_links.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_release_links"},
    )


def _snippet_files(description):
    return {
        "type": "array",
        "description": description,
        "items": {
            "type": "object",
            "properties": {
                "action": _str(
                    "Change to make, for updates.",
                    enum=["create", "update", "delete", "move"],
                ),
                "file_path": _str("File name inside the snippet."),
                "previous_path": _str("Old file name, for move actions."),
                "content": _str("File content."),
            },
            "required": ["file_path"],
        },
    }


def _snippet_visibility():
    return _str("Who can see the snippet.", enum=["private", "internal", "public"])


def _personal_snippet_id():
    return _int(
        "Snippet ID, from list_snippets.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_snippets"},
    )


def _wiki_slug():
    return _str(
        "Page slug, from list_wiki_pages.", **{"x-enum-from": "gitlab.list_wiki_pages"}
    )


def _wiki_format():
    return _str("Content format.", enum=["markdown", "rdoc", "asciidoc", "org"])


def _project_snippet_id():
    return _int(
        "Snippet ID, from list_project_snippets.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_project_snippets"},
    )


_CONTENT_CAPABILITIES = [
    _cap(
        "gitlab.update_release",
        "Edit the name, notes, milestones, or date of a release",
        _project(
            tag_name=_release_tag(),
            name=_str("New release name."),
            description=_str("New release notes in Markdown."),
            milestones=_str_list(
                "Milestone titles to attach. An empty list removes them all."
            ),
            released_at=_str("Release date in ISO 8601 format."),
        ),
        ["project_id", "tag_name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_release",
        "Delete a release. The tag stays.",
        _project(tag_name=_release_tag()),
        ["project_id", "tag_name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_release_links",
        "List asset links of a release",
        _project(tag_name=_release_tag(), **_paging()),
        ["project_id", "tag_name"],
    ),
    _cap(
        "gitlab.create_release_link",
        "Attach an asset link to a release",
        _project(
            tag_name=_release_tag(),
            name=_str("Link name shown on the release."),
            url=_str("URL of the asset."),
            **_release_link_settings(),
        ),
        ["project_id", "tag_name", "name", "url"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_release_link",
        "Change an asset link of a release",
        _project(
            tag_name=_release_tag(),
            link_id=_release_link_id(),
            name=_str("New link name."),
            url=_str("New asset URL."),
            **_release_link_settings(),
        ),
        ["project_id", "tag_name", "link_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_release_link",
        "Remove an asset link from a release",
        _project(tag_name=_release_tag(), link_id=_release_link_id()),
        ["project_id", "tag_name", "link_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_group_releases",
        "List releases across the projects of a group",
        _group(
            sort=_str("Sort by release date.", enum=["asc", "desc"]),
            simple=_bool("Return fewer fields per release."),
            **_paging(),
        ),
        ["group_id"],
    ),
    _cap(
        "gitlab.list_wiki_pages",
        "List pages of a project wiki",
        _project(with_content=_bool("Include the content of each page.")),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_wiki_page",
        "Get one wiki page with its content",
        _project(
            slug=_wiki_slug(),
            version=_str("Page version SHA. Defaults to the latest."),
            render_html=_bool("Return content rendered as HTML."),
        ),
        ["project_id", "slug"],
    ),
    _cap(
        "gitlab.create_wiki_page",
        "Add a page to a project wiki in Markdown or another supported format",
        _project(
            title=_str("Page title. Use slashes to nest pages, such as guides/setup."),
            content=_str("Page content."),
            format=_wiki_format(),
        ),
        ["project_id", "title", "content"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_wiki_page",
        "Edit the title or content of a wiki page",
        _project(
            slug=_wiki_slug(),
            title=_str("New page title."),
            content=_str("New page content."),
            format=_wiki_format(),
        ),
        ["project_id", "slug"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_wiki_page",
        "Remove a page from a project wiki by its slug",
        _project(slug=_wiki_slug()),
        ["project_id", "slug"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_snippet",
        "Edit a personal snippet or its files",
        {
            "snippet_id": _personal_snippet_id(),
            "title": _str("New title."),
            "description": _str("New description."),
            "visibility": _snippet_visibility(),
            "files": _snippet_files("File changes, each with an action."),
        },
        ["snippet_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_snippet_file",
        "Fetch one file of a personal snippet as raw text",
        {
            "snippet_id": _personal_snippet_id(),
            "file_path": _str("File name inside the snippet, from get_snippet."),
            "ref": _str("Snippet revision. Defaults to HEAD."),
        },
        ["snippet_id", "file_path"],
    ),
    _cap(
        "gitlab.list_public_snippets",
        "List public snippets on the instance",
        {
            "created_after": _str("Only snippets created after this ISO 8601 time."),
            "created_before": _str("Only snippets created before this ISO 8601 time."),
            **_paging(),
        },
    ),
    _cap(
        "gitlab.list_project_snippets",
        "List code snippets stored in a project, without their file contents",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_project_snippet",
        "Get a project snippet with its files and visibility",
        _project(snippet_id=_project_snippet_id()),
        ["project_id", "snippet_id"],
    ),
    _cap(
        "gitlab.create_project_snippet",
        "Store a code snippet in a project with chosen visibility",
        _project(
            title=_str("Snippet title."),
            files=_snippet_files(
                "Files of the snippet, each with file_path and content."
            ),
            description=_str("Snippet description."),
            visibility=_snippet_visibility(),
        ),
        ["project_id", "title", "files"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_project_snippet",
        "Edit a project snippet or its files",
        _project(
            snippet_id=_project_snippet_id(),
            title=_str("New title."),
            description=_str("New description."),
            visibility=_snippet_visibility(),
            files=_snippet_files("File changes, each with an action."),
        ),
        ["project_id", "snippet_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_project_snippet",
        "Delete a project snippet and its comments",
        _project(snippet_id=_project_snippet_id()),
        ["project_id", "snippet_id"],
        scope="api",
        destructive=True,
    ),
]


def _awardable(**properties):
    return _project(
        target_type=_str(
            "Kind of item the reaction is on.",
            enum=["issues", "merge_requests", "snippets"],
        ),
        iid=_int("Issue or merge request IID, or project snippet ID.", minimum=1),
        **properties,
    )


_ACCOUNT_CAPABILITIES = [
    _cap(
        "gitlab.list_todos",
        "List to-do items of the authenticated user",
        {
            "action": _str(
                "Only to-dos created by this action.",
                enum=[
                    "assigned",
                    "mentioned",
                    "build_failed",
                    "marked",
                    "approval_required",
                    "unmergeable",
                    "directly_addressed",
                    "merge_train_removed",
                    "review_requested",
                ],
            ),
            "author_id": _int("Only to-dos created by this user ID.", minimum=1),
            "project_id": _int(
                "Only to-dos in this project ID, from list_projects.", minimum=1
            ),
            "group_id": _int(
                "Only to-dos in this group ID, from list_groups.", minimum=1
            ),
            "state": _str(
                "Only pending or only done to-dos.", enum=["pending", "done"]
            ),
            "type": _str(
                "Only to-dos on this kind of item.",
                enum=[
                    "Issue",
                    "MergeRequest",
                    "Commit",
                    "Epic",
                    "DesignManagement::Design",
                ],
            ),
            **_paging(),
        },
    ),
    _cap(
        "gitlab.create_todo",
        "Add an issue or merge request to your to-do list",
        _project(
            target_type=_str("Kind of item.", enum=["issues", "merge_requests"]),
            iid=_int(
                "Issue or merge request IID, from list_issues or list_merge_requests.",
                minimum=1,
            ),
        ),
        ["project_id", "target_type", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.mark_todo_done",
        "Mark one to-do item as done",
        {
            "todo_id": _int(
                "To-do ID, from list_todos.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_todos"},
            )
        },
        ["todo_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.mark_all_todos_done",
        "Mark every pending to-do item as done",
        {},
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_award_emoji",
        "List emoji reactions on an issue, merge request, or snippet",
        _awardable(**_paging()),
        ["project_id", "target_type", "iid"],
    ),
    _cap(
        "gitlab.create_award_emoji",
        "Add an emoji reaction to an issue, merge request, or snippet",
        _awardable(name=_str("Emoji name without colons, such as thumbsup.")),
        ["project_id", "target_type", "iid", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_award_emoji",
        "Remove one of your emoji reactions",
        _awardable(award_id=_int("Reaction ID, from list_award_emoji.", minimum=1)),
        ["project_id", "target_type", "iid", "award_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.render_markdown",
        "Render GitLab Flavored Markdown to HTML",
        {
            "text": _str("Markdown text to render."),
            "gfm": _bool("Render GitLab Flavored Markdown instead of plain Markdown."),
            "project": _str("Project path used to resolve references such as #123."),
        },
        ["text"],
        scope="api",
    ),
    _cap(
        "gitlab.get_metadata",
        "Get the GitLab version and edition of the instance",
        {},
    ),
    _cap(
        "gitlab.get_user_status",
        "Get the status message of the authenticated user",
        {},
    ),
    _cap(
        "gitlab.set_user_status",
        "Set or clear the status message of the authenticated user",
        {
            "emoji": _str("Emoji name without colons, such as coffee."),
            "message": _str(
                "Status message. Leave both fields empty to clear the status."
            ),
            "availability": _str(
                "Availability shown next to the name.", enum=["not_set", "busy"]
            ),
            "clear_status_after": _str(
                "When to clear the status.",
                enum=[
                    "30_minutes",
                    "3_hours",
                    "8_hours",
                    "1_day",
                    "3_days",
                    "7_days",
                    "30_days",
                ],
            ),
        },
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_my_ssh_keys",
        "List public SSH keys of the authenticated user",
        _paging(),
    ),
    _cap(
        "gitlab.list_topics",
        "List project topics on the instance",
        {"search": _str("Only topics whose name contains this text."), **_paging()},
    ),
]


def _approval_rule_id(source):
    return _int(
        f"Approval rule ID, from {source}.",
        minimum=1,
        **{"x-enum-from": f"gitlab.{source}"},
    )


def _approval_rule_settings():
    return {
        "approvals_required": _int("Number of approvals the rule needs.", minimum=0),
        "user_ids": _int_list("User IDs that can approve, from list_users."),
        "group_ids": _int_list(
            "Group IDs whose members can approve, from list_groups."
        ),
        "usernames": _str_list("Usernames that can approve."),
    }


def _noteable_extra_capabilities(kind, label, iid_prop, event_types):
    return [
        _cap(
            f"gitlab.subscribe_{kind}",
            f"Subscribe to notifications for {label}",
            _project(iid=iid_prop()),
            ["project_id", "iid"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.unsubscribe_{kind}",
            f"Stop notifications for {label}",
            _project(iid=iid_prop()),
            ["project_id", "iid"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.list_{kind}_resource_events",
            f"List label, state, or milestone change events of {label}",
            _project(
                iid=iid_prop(),
                event_type=_str("Kind of change event to list.", enum=event_types),
                **_paging(),
            ),
            ["project_id", "iid", "event_type"],
        ),
        _cap(
            f"gitlab.reset_{kind}_time_estimate",
            f"Clear the time estimate of {label}",
            _project(iid=iid_prop()),
            ["project_id", "iid"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.reset_{kind}_spent_time",
            f"Clear all time logged on {label}",
            _project(iid=iid_prop()),
            ["project_id", "iid"],
            scope="api",
            destructive=True,
        ),
    ]


def _project_label_id():
    return _str(
        "Label ID or name, from list_labels.",
        **{"x-enum-from": "gitlab.list_labels"},
    )


_COLLABORATION_CAPABILITIES = [
    *_noteable_extra_capabilities(
        "issue",
        "an issue",
        _issue_iid,
        ["label", "state", "milestone", "iteration", "weight"],
    ),
    *_noteable_extra_capabilities(
        "merge_request",
        "a merge request",
        _mr_iid,
        ["label", "state", "milestone"],
    ),
    _cap(
        "gitlab.subscribe_label",
        "Subscribe to issues and merge requests that get a label",
        _project(label_id=_project_label_id()),
        ["project_id", "label_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unsubscribe_label",
        "Stop notifications for a label",
        _project(label_id=_project_label_id()),
        ["project_id", "label_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_merge_request_context_commits",
        "List extra commits added as review context to a merge request",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.add_merge_request_context_commits",
        "Add commits from outside the branch as review context",
        _project(iid=_mr_iid(), commits=_str_list("Commit SHAs, from list_commits.")),
        ["project_id", "iid", "commits"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.remove_merge_request_context_commits",
        "Detach extra commits shown for review; the branch history is unchanged",
        _project(
            iid=_mr_iid(),
            commits=_str_list("Commit SHAs, from list_merge_request_context_commits."),
        ),
        ["project_id", "iid", "commits"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_merge_request_versions",
        "List diff versions pushed to a merge request",
        _project(iid=_mr_iid(), **_paging()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.get_merge_request_version",
        "Get one diff version of a merge request with its diffs",
        _project(
            iid=_mr_iid(),
            version_id=_int(
                "Version ID, from list_merge_request_versions.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_merge_request_versions"},
            ),
        ),
        ["project_id", "iid", "version_id"],
    ),
    _cap(
        "gitlab.list_merge_request_dependencies",
        "List merge requests that must merge before this one",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.create_merge_request_dependency",
        "Make a merge request wait for another merge request",
        _project(
            iid=_mr_iid(),
            blocking_merge_request_id=_int(
                "Global ID of the blocking merge request, from get_merge_request.",
                minimum=1,
            ),
        ),
        ["project_id", "iid", "blocking_merge_request_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_merge_request_dependency",
        "Remove a blocking merge request dependency",
        _project(
            iid=_mr_iid(),
            block_id=_int(
                "Dependency ID, from list_merge_request_dependencies.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_merge_request_dependencies"},
            ),
        ),
        ["project_id", "iid", "block_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.reset_merge_request_approvals",
        "Clear all approvals of a merge request. Bot tokens only.",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_project_approval_settings",
        "Get the merge request approval settings of a project",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.update_project_approval_settings",
        "Change the merge request approval settings of a project",
        _project(
            reset_approvals_on_push=_bool(
                "Remove approvals when new commits are pushed."
            ),
            disable_overriding_approvers_per_merge_request=_bool(
                "Stop authors from changing approval rules on a merge request."
            ),
            merge_requests_author_approval=_bool("Let authors approve their own work."),
            merge_requests_disable_committers_approval=_bool(
                "Stop committers from approving merge requests they added commits to."
            ),
            require_reauthentication_to_approve=_bool(
                "Ask approvers to enter their password again."
            ),
            selective_code_owner_removals=_bool(
                "Remove only code owner approvals whose files changed."
            ),
        ),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_project_approval_rules",
        "List merge request approval rules of a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_project_approval_rule",
        "Get one merge request approval rule of a project",
        _project(approval_rule_id=_approval_rule_id("list_project_approval_rules")),
        ["project_id", "approval_rule_id"],
    ),
    _cap(
        "gitlab.create_project_approval_rule",
        "Create a merge request approval rule for a project",
        _project(
            name=_str("Rule name shown on merge requests."),
            rule_type=_str(
                "Rule type. Defaults to regular.",
                enum=["regular", "any_approver"],
            ),
            applies_to_all_protected_branches=_bool(
                "Apply the rule to every protected branch."
            ),
            protected_branch_ids=_int_list(
                "Protected branch IDs, from list_protected_branches."
            ),
            **_approval_rule_settings(),
        ),
        ["project_id", "name", "approvals_required"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_project_approval_rule",
        "Change a merge request approval rule of a project",
        _project(
            approval_rule_id=_approval_rule_id("list_project_approval_rules"),
            name=_str("New rule name."),
            applies_to_all_protected_branches=_bool(
                "Apply the rule to every protected branch."
            ),
            protected_branch_ids=_int_list(
                "Protected branch IDs, from list_protected_branches."
            ),
            remove_hidden_groups=_bool("Remove groups the user cannot see."),
            **_approval_rule_settings(),
        ),
        ["project_id", "approval_rule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_project_approval_rule",
        "Delete a merge request approval rule of a project",
        _project(approval_rule_id=_approval_rule_id("list_project_approval_rules")),
        ["project_id", "approval_rule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_merge_request_approval_rules",
        "List who must approve this merge request and how many approvals each rule needs",
        _project(iid=_mr_iid(), **_paging()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.create_merge_request_approval_rule",
        "Add an approval rule to one merge request",
        _project(
            iid=_mr_iid(),
            name=_str("Rule name."),
            approval_project_rule_id=_int(
                "Project rule to copy, from list_project_approval_rules.", minimum=1
            ),
            **_approval_rule_settings(),
        ),
        ["project_id", "iid", "name", "approvals_required"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_merge_request_approval_rule",
        "Change an approval rule of one merge request",
        _project(
            iid=_mr_iid(),
            approval_rule_id=_approval_rule_id("list_merge_request_approval_rules"),
            name=_str("New rule name."),
            remove_hidden_groups=_bool("Remove groups the user cannot see."),
            **_approval_rule_settings(),
        ),
        ["project_id", "iid", "approval_rule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_merge_request_approval_rule",
        "Remove an approval rule from one merge request",
        _project(
            iid=_mr_iid(),
            approval_rule_id=_approval_rule_id("list_merge_request_approval_rules"),
        ),
        ["project_id", "iid", "approval_rule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_commit_discussions",
        "List discussion threads on a commit",
        _project(sha=_sha(), **_paging()),
        ["project_id", "sha"],
    ),
    _cap(
        "gitlab.create_commit_discussion",
        "Start a discussion thread on a commit",
        _project(
            sha=_sha(),
            body=_str("First comment of the thread in Markdown."),
            position={
                "type": "object",
                "description": "Diff position object for a line comment.",
            },
        ),
        ["project_id", "sha", "body"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_project_snippet_notes",
        "List comments on a project snippet",
        _project(snippet_id=_project_snippet_id(), **_note_sorting()),
        ["project_id", "snippet_id"],
    ),
    _cap(
        "gitlab.create_project_snippet_note",
        "Comment on a project snippet",
        _project(
            snippet_id=_project_snippet_id(),
            body=_str("Comment text in Markdown."),
        ),
        ["project_id", "snippet_id", "body"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_project_snippet_note",
        "Edit a comment on a project snippet",
        _project(
            snippet_id=_project_snippet_id(),
            note_id=_int("Note ID, from list_project_snippet_notes.", minimum=1),
            body=_str("New comment text in Markdown."),
        ),
        ["project_id", "snippet_id", "note_id", "body"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_project_snippet_note",
        "Delete a comment on a project snippet",
        _project(
            snippet_id=_project_snippet_id(),
            note_id=_int("Note ID, from list_project_snippet_notes.", minimum=1),
        ),
        ["project_id", "snippet_id", "note_id"],
        scope="api",
        destructive=True,
    ),
]


def _board_capabilities(prefix, owner, scope_props, required):
    board_id = _int(
        f"Board ID, from list_{prefix}boards.",
        minimum=1,
        **{"x-enum-from": f"gitlab.list_{prefix}boards"},
    )
    list_id = _int(
        f"Board list ID, from list_{prefix}board_lists.",
        minimum=1,
        **{"x-enum-from": f"gitlab.list_{prefix}board_lists"},
    )
    return [
        _cap(
            f"gitlab.list_{prefix}boards",
            f"List issue boards of a {owner}",
            scope_props(**_paging()),
            required,
        ),
        _cap(
            f"gitlab.get_{prefix}board",
            f"Get one issue board of a {owner} with its lists",
            scope_props(board_id=board_id),
            required + ["board_id"],
        ),
        _cap(
            f"gitlab.create_{prefix}board",
            f"Create an issue board in a {owner}",
            scope_props(name=_str("Board name.")),
            required + ["name"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.update_{prefix}board",
            f"Rename an issue board or change its scope in a {owner}",
            scope_props(
                board_id=board_id,
                name=_str("New board name."),
                assignee_id=_int(
                    "Only show issues assigned to this user ID.", minimum=0
                ),
                milestone_id=_int("Only show issues in this milestone ID.", minimum=0),
                labels=_labels_prop("Only show issues with these labels."),
                weight=_int("Only show issues with this weight.", minimum=0),
                hide_backlog_list=_bool("Hide the Open list."),
                hide_closed_list=_bool("Hide the Closed list."),
            ),
            required + ["board_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{prefix}board",
            f"Delete an issue board of a {owner}",
            scope_props(board_id=board_id),
            required + ["board_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.list_{prefix}board_lists",
            f"List the columns of an issue board in a {owner}",
            scope_props(board_id=board_id, **_paging()),
            required + ["board_id"],
        ),
        _cap(
            f"gitlab.create_{prefix}board_list",
            f"Add a column to an issue board in a {owner}",
            scope_props(
                board_id=board_id,
                label_id=_int(
                    "Label ID for a label column, from list_labels.", minimum=1
                ),
                assignee_id=_int("User ID for an assignee column.", minimum=1),
                milestone_id=_int("Milestone ID for a milestone column.", minimum=1),
                iteration_id=_int("Iteration ID for an iteration column.", minimum=1),
            ),
            required + ["board_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.update_{prefix}board_list",
            f"Move a column of an issue board in a {owner}",
            scope_props(
                board_id=board_id,
                list_id=list_id,
                position=_int("New zero-based position of the column.", minimum=0),
            ),
            required + ["board_id", "list_id", "position"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{prefix}board_list",
            f"Remove a column from an issue board in a {owner}",
            scope_props(board_id=board_id, list_id=list_id),
            required + ["board_id", "list_id"],
            scope="api",
            destructive=True,
        ),
    ]


def _iteration_filters():
    return {
        "state": _str(
            "Only iterations in this state.",
            enum=["opened", "upcoming", "current", "closed", "all"],
        ),
        "search": _str("Only iterations whose title contains this text."),
        "include_ancestors": _bool("Include iterations from parent groups."),
        **_paging(),
    }


def _group_wiki_slug():
    return _str(
        "Page slug, from list_group_wiki_pages.",
        **{"x-enum-from": "gitlab.list_group_wiki_pages"},
    )


_PLANNING_CAPABILITIES = [
    *_board_capabilities("", "project", _project, ["project_id"]),
    *_board_capabilities("group_", "group", _group, ["group_id"]),
    _cap(
        "gitlab.list_iterations",
        "List iterations available to a project",
        _project(**_iteration_filters()),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_group_iterations",
        "List sprints of a group, filtered by state or search text",
        _group(**_iteration_filters()),
        ["group_id"],
    ),
    _cap(
        "gitlab.list_group_wiki_pages",
        "List page titles and slugs in a group wiki, optionally with content",
        _group(with_content=_bool("Include the content of each page.")),
        ["group_id"],
    ),
    _cap(
        "gitlab.get_group_wiki_page",
        "Get one group wiki page with its content",
        _group(
            slug=_group_wiki_slug(),
            version=_str("Page version SHA. Defaults to the latest."),
            render_html=_bool("Return content rendered as HTML."),
        ),
        ["group_id", "slug"],
    ),
    _cap(
        "gitlab.create_group_wiki_page",
        "Add a page to a group wiki in Markdown or another supported format",
        _group(
            title=_str("Page title. Use slashes to nest pages, such as guides/setup."),
            content=_str("Page content."),
            format=_wiki_format(),
        ),
        ["group_id", "title", "content"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_group_wiki_page",
        "Edit the title or content of a group wiki page",
        _group(
            slug=_group_wiki_slug(),
            title=_str("New page title."),
            content=_str("New page content."),
            format=_wiki_format(),
        ),
        ["group_id", "slug"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_group_wiki_page",
        "Remove a page from a group wiki by its slug",
        _group(slug=_group_wiki_slug()),
        ["group_id", "slug"],
        scope="api",
        destructive=True,
    ),
]


def _group_hook_id():
    return _int(
        "Webhook ID, from list_group_hooks.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_group_hooks"},
    )


def _group_hook_settings():
    props = _hook_settings()
    props.update(
        {
            "subgroup_events": _bool("Send the webhook on subgroup changes."),
            "member_events": _bool("Send the webhook on membership changes."),
            "project_events": _bool("Send the webhook on project changes."),
        }
    )
    return props


def _push_rule_settings():
    return {
        "commit_message_regex": _str("Commit messages must match this regex."),
        "commit_message_negative_regex": _str(
            "Commit messages must not match this regex."
        ),
        "branch_name_regex": _str("Branch names must match this regex."),
        "author_email_regex": _str("Author emails must match this regex."),
        "file_name_regex": _str("Reject files whose names match this regex."),
        "max_file_size": _int(
            "Largest allowed file in MB. 0 means no limit.", minimum=0
        ),
        "deny_delete_tag": _bool("Stop users from deleting tags with git push."),
        "member_check": _bool("Only allow commits from existing GitLab users."),
        "prevent_secrets": _bool("Reject files that are likely to contain secrets."),
        "commit_committer_check": _bool(
            "Only accept commits from the pusher's emails."
        ),
        "commit_committer_name_check": _bool(
            "Only accept commits whose committer name matches the pusher."
        ),
        "reject_unsigned_commits": _bool("Reject commits that are not signed."),
        "reject_non_dco_commits": _bool("Reject commits without a DCO sign-off."),
    }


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


def _notification_settings():
    props = {
        "level": _str(
            "Notification level. Event flags apply only to custom.",
            enum=["disabled", "participating", "watch", "global", "mention", "custom"],
        ),
    }
    for event in _NOTIFICATION_EVENTS:
        label = event.replace("_", " ")
        props[event] = _bool(f"Notify on the {label} event at the custom level.")
    return props


def _owner_access_capabilities(prefix, owner, scope_props, required):
    badge_id = _int(
        f"Badge ID, from list_{prefix}badges.",
        minimum=1,
        **{"x-enum-from": f"gitlab.list_{prefix}badges"},
    )
    badge_urls = {
        "link_url": _str(
            "URL the badge links to. Supports %{project_path} placeholders."
        ),
        "image_url": _str("URL of the badge image. Supports placeholders."),
        "name": _str("Badge name."),
    }
    email = _str(
        f"Invited email address, from list_{prefix}invitations.",
        **{"x-enum-from": f"gitlab.list_{prefix}invitations"},
    )
    requester = _int(
        f"User ID of the requester, from list_{prefix}access_requests.",
        minimum=1,
        **{"x-enum-from": f"gitlab.list_{prefix}access_requests"},
    )
    return [
        _cap(
            f"gitlab.list_{prefix}badges",
            f"List badges shown on a {owner}",
            scope_props(name=_str("Only badges with this name."), **_paging()),
            required,
        ),
        _cap(
            f"gitlab.get_{prefix}badge",
            f"Get a {owner} badge with its link and rendered image URLs",
            scope_props(badge_id=badge_id),
            required + ["badge_id"],
        ),
        _cap(
            f"gitlab.create_{prefix}badge",
            f"Add a badge to a {owner}",
            scope_props(**badge_urls),
            required + ["link_url", "image_url"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.update_{prefix}badge",
            f"Change the link or image of a badge on a {owner}",
            scope_props(badge_id=badge_id, **badge_urls),
            required + ["badge_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{prefix}badge",
            f"Remove a badge from a {owner}",
            scope_props(badge_id=badge_id),
            required + ["badge_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.get_{prefix}push_rules",
            f"Get the rules that reject pushes to a {owner}, or null when none are set",
            scope_props(),
            required,
        ),
        _cap(
            f"gitlab.set_{prefix}push_rules",
            f"Create or change the push rules of a {owner}",
            scope_props(**_push_rule_settings()),
            required,
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{prefix}push_rules",
            f"Remove all push rules from a {owner}",
            scope_props(),
            required,
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.list_{prefix}invitations",
            f"List pending email invitations to a {owner}",
            scope_props(
                query=_str("Only invitations to emails containing this text."),
                **_paging(),
            ),
            required,
        ),
        _cap(
            f"gitlab.invite_to_{prefix.rstrip('_')}",
            f"Invite people to a {owner} by email or user ID",
            scope_props(
                email=_str("Email addresses to invite, separated by commas."),
                user_id=_str("User IDs to invite, separated by commas."),
                access_level=_member_access_level("Role to grant."),
                expires_at=_str("Membership end date as YYYY-MM-DD."),
            ),
            required + ["access_level"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.update_{prefix}invitation",
            f"Change the role or expiry of a pending invitation to a {owner}",
            scope_props(
                email=email,
                access_level=_member_access_level("New role."),
                expires_at=_str("New membership end date as YYYY-MM-DD."),
            ),
            required + ["email"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.delete_{prefix}invitation",
            f"Cancel a pending invitation to a {owner}",
            scope_props(email=email),
            required + ["email"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.list_{prefix}access_requests",
            f"List pending requests to join a {owner}",
            scope_props(**_paging()),
            required,
        ),
        _cap(
            f"gitlab.request_{prefix}access",
            f"Ask to join a {owner} as the authenticated user",
            scope_props(),
            required,
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.approve_{prefix}access_request",
            f"Approve a request to join a {owner}",
            scope_props(
                user_id=requester,
                access_level=_member_access_level(
                    "Role to grant. Defaults to Developer."
                ),
            ),
            required + ["user_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.deny_{prefix}access_request",
            f"Deny a request to join a {owner}",
            scope_props(user_id=requester),
            required + ["user_id"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.get_{prefix}notification_settings",
            f"Get your notification settings for a {owner}",
            scope_props(),
            required,
        ),
        _cap(
            f"gitlab.update_{prefix}notification_settings",
            f"Change your notification settings for a {owner}",
            scope_props(**_notification_settings()),
            required,
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.list_{prefix}audit_events",
            f"List who changed {owner} settings and when; needs Premium or Ultimate",
            scope_props(
                created_after=_str("Only events after this ISO 8601 time."),
                created_before=_str("Only events before this ISO 8601 time."),
                **_paging(),
            ),
            required,
        ),
    ]


_GOVERNANCE_CAPABILITIES = [
    *_owner_access_capabilities("project_", "project", _project, ["project_id"]),
    *_owner_access_capabilities("group_", "group", _group, ["group_id"]),
    _cap(
        "gitlab.get_notification_settings",
        "Get your global notification settings",
        {},
    ),
    _cap(
        "gitlab.update_notification_settings",
        "Change your global notification settings",
        {
            "notification_email": _str("Verified email that receives notifications."),
            **_notification_settings(),
        },
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_group_hooks",
        "List webhooks of a group",
        _group(**_paging()),
        ["group_id"],
    ),
    _cap(
        "gitlab.get_group_hook",
        "Get one webhook of a group",
        _group(hook_id=_group_hook_id()),
        ["group_id", "hook_id"],
    ),
    _cap(
        "gitlab.create_group_hook",
        "Add a webhook to a group",
        _group(url=_str("URL that receives webhook events."), **_group_hook_settings()),
        ["group_id", "url"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_group_hook",
        "Change a webhook of a group",
        _group(
            hook_id=_group_hook_id(),
            url=_str("URL that receives webhook events."),
            **_group_hook_settings(),
        ),
        ["group_id", "hook_id", "url"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_group_hook",
        "Remove a webhook from a group",
        _group(hook_id=_group_hook_id()),
        ["group_id", "hook_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.test_group_hook",
        "Send a test event to a group webhook",
        _group(
            hook_id=_group_hook_id(),
            trigger=_str(
                "Event to simulate.",
                enum=[
                    "push_events",
                    "tag_push_events",
                    "issues_events",
                    "confidential_issues_events",
                    "note_events",
                    "merge_requests_events",
                    "job_events",
                    "pipeline_events",
                    "wiki_page_events",
                    "releases_events",
                ],
            ),
        ),
        ["group_id", "hook_id", "trigger"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.share_group_with_group",
        "Give another group access to a group",
        _group(
            shared_with_group_id=_int(
                "ID of the group to share with, from list_groups.", minimum=1
            ),
            group_access=_member_access_level("Role the invited group gets."),
            expires_at=_str("Share end date as YYYY-MM-DD."),
        ),
        ["group_id", "shared_with_group_id", "group_access"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unshare_group_with_group",
        "Remove another group's access to a group",
        _group(
            shared_with_group_id=_int(
                "ID of the group to stop sharing with, from get_group.", minimum=1
            )
        ),
        ["group_id", "shared_with_group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.transfer_group",
        "Move a group under another group or to the top level",
        _group(
            new_parent_group_id=_int(
                "New parent group ID, from list_groups. Omit to make it top level.",
                minimum=1,
            )
        ),
        ["group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.restore_group",
        "Restore a group that is scheduled for deletion",
        _group(),
        ["group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.restore_project",
        "Restore a project that is scheduled for deletion",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_group_shared_projects",
        "List projects from elsewhere that were shared with a group",
        _group(
            search=_str("Only projects whose name contains this text."),
            archived=_bool("Only archived or only active projects."),
            **_paging(),
        ),
        ["group_id"],
    ),
]


def _job_id():
    return _int(
        "Job ID, from list_project_jobs or list_pipeline_jobs.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_project_jobs"},
    )


def _protected_environment_name():
    return _str(
        "Environment name, from list_protected_environments.",
        **{"x-enum-from": "gitlab.list_protected_environments"},
    )


def _deploy_access_levels(description):
    return {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "access_level": _int("Role that may deploy.", enum=[30, 40, 60]),
                "user_id": _int("User who may deploy.", minimum=1),
                "group_id": _int("Group whose members may deploy.", minimum=1),
            },
        },
        "description": description,
    }


def _freeze_period_id():
    return _int(
        "Freeze period ID, from list_freeze_periods.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_freeze_periods"},
    )


def _resource_group_key():
    return _str(
        "Resource group key, from list_resource_groups.",
        **{"x-enum-from": "gitlab.list_resource_groups"},
    )


def _feature_flag_name():
    return _str(
        "Feature flag name, from list_feature_flags.",
        **{"x-enum-from": "gitlab.list_feature_flags"},
    )


def _feature_flag_strategies():
    return {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "id": _int("Strategy ID, set only when updating.", minimum=1),
                "name": _str(
                    "Strategy type.",
                    enum=[
                        "default",
                        "gradualRolloutUserId",
                        "userWithId",
                        "gitlabUserList",
                        "flexibleRollout",
                    ],
                ),
                "parameters": {
                    "type": "object",
                    "description": "Strategy parameters, such as percentage.",
                },
                "user_list_id": _int("User list ID for gitlabUserList.", minimum=1),
                "scopes": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Environment scopes, each with environment_scope.",
                },
                "_destroy": _bool("Remove this strategy when updating."),
            },
        },
        "description": "Rollout strategies of the flag.",
    }


def _user_list_iid():
    return _int(
        "User list IID, from list_feature_flag_user_lists.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_feature_flag_user_lists"},
    )


def _status_check_id():
    return _int(
        "Status check ID, from list_status_checks.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_status_checks"},
    )


_DELIVERY_CAPABILITIES = [
    _cap(
        "gitlab.update_pipeline_metadata",
        "Rename a pipeline",
        _project(pipeline_id=_pipeline_id(), name=_str("New pipeline name.")),
        ["project_id", "pipeline_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_pipeline_test_report",
        "Get the full test report of a pipeline with each test case",
        _project(pipeline_id=_pipeline_id()),
        ["project_id", "pipeline_id"],
    ),
    _cap(
        "gitlab.take_pipeline_schedule_ownership",
        "Become the owner of a pipeline schedule",
        _project(schedule_id=_schedule_id()),
        ["project_id", "schedule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.create_pipeline_schedule_variable",
        "Add a variable to a pipeline schedule. The value is never returned.",
        _project(
            schedule_id=_schedule_id(),
            key=_str("Variable name."),
            value=_str("Variable value."),
            variable_type=_str("Variable type.", enum=["env_var", "file"]),
        ),
        ["project_id", "schedule_id", "key", "value"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_pipeline_schedule_variable",
        "Change a variable of a pipeline schedule",
        _project(
            schedule_id=_schedule_id(),
            key=_str("Variable name, from get_pipeline_schedule."),
            value=_str("New variable value."),
            variable_type=_str("Variable type.", enum=["env_var", "file"]),
        ),
        ["project_id", "schedule_id", "key", "value"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_pipeline_schedule_variable",
        "Remove a variable from a pipeline schedule",
        _project(
            schedule_id=_schedule_id(),
            key=_str("Variable name, from get_pipeline_schedule."),
        ),
        ["project_id", "schedule_id", "key"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_job_artifact_file",
        "Read one text file from the artifacts of a job",
        _project(
            job_id=_job_id(),
            artifact_path=_str("Path of the file inside the artifacts archive."),
        ),
        ["project_id", "job_id", "artifact_path"],
    ),
    _cap(
        "gitlab.keep_job_artifacts",
        "Keep the artifacts of a job so they do not expire",
        _project(job_id=_job_id()),
        ["project_id", "job_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_job_artifacts",
        "Delete a job's artifacts and free their storage; the job log is kept",
        _project(job_id=_job_id()),
        ["project_id", "job_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_project_artifacts",
        "Delete every deletable job artifact in a project",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_protected_environments",
        "List protected environments of a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_protected_environment",
        "Get who may deploy to a protected environment",
        _project(name=_protected_environment_name()),
        ["project_id", "name"],
    ),
    _cap(
        "gitlab.protect_environment",
        "Limit who may deploy to an environment",
        _project(
            name=_str("Environment name, from list_environments."),
            deploy_access_levels=_deploy_access_levels("Who may deploy."),
            required_approval_count=_int(
                "Approvals needed before deploying.", minimum=0
            ),
        ),
        ["project_id", "name", "deploy_access_levels"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_protected_environment",
        "Change who may deploy to a protected environment",
        _project(
            name=_protected_environment_name(),
            deploy_access_levels=_deploy_access_levels(
                "Deployers to add, or existing entries with id and _destroy."
            ),
            required_approval_count=_int(
                "Approvals needed before deploying.", minimum=0
            ),
        ),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unprotect_environment",
        "Remove deployment protection from an environment",
        _project(name=_protected_environment_name()),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_freeze_periods",
        "List deploy freeze periods of a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_freeze_period",
        "Get one deploy freeze period",
        _project(freeze_period_id=_freeze_period_id()),
        ["project_id", "freeze_period_id"],
    ),
    _cap(
        "gitlab.create_freeze_period",
        "Add a deploy freeze period to a project",
        _project(
            freeze_start=_str("Start of the freeze as a cron expression."),
            freeze_end=_str("End of the freeze as a cron expression."),
            cron_timezone=_str("Time zone for the cron expressions, such as UTC."),
        ),
        ["project_id", "freeze_start", "freeze_end"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_freeze_period",
        "Change a deploy freeze period",
        _project(
            freeze_period_id=_freeze_period_id(),
            freeze_start=_str("New start as a cron expression."),
            freeze_end=_str("New end as a cron expression."),
            cron_timezone=_str("Time zone for the cron expressions, such as UTC."),
        ),
        ["project_id", "freeze_period_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_freeze_period",
        "Remove a deploy freeze period",
        _project(freeze_period_id=_freeze_period_id()),
        ["project_id", "freeze_period_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_resource_groups",
        "List CI resource groups that limit concurrent jobs",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_resource_group",
        "Get one CI resource group",
        _project(key=_resource_group_key()),
        ["project_id", "key"],
    ),
    _cap(
        "gitlab.list_resource_group_upcoming_jobs",
        "List jobs waiting for a CI resource group",
        _project(key=_resource_group_key(), **_paging()),
        ["project_id", "key"],
    ),
    _cap(
        "gitlab.update_resource_group",
        "Change the order in which a resource group runs jobs",
        _project(
            key=_resource_group_key(),
            process_mode=_str(
                "Job ordering.",
                enum=[
                    "unordered",
                    "oldest_first",
                    "newest_first",
                    "newest_ready_first",
                ],
            ),
        ),
        ["project_id", "key", "process_mode"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_job_token_scope",
        "Get whether the CI job token access allowlist is enforced",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.update_job_token_scope",
        "Turn the CI job token access allowlist on or off",
        _project(enabled=_bool("Only allow listed projects and groups to use tokens.")),
        ["project_id", "enabled"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_job_token_allowlist",
        "List projects whose CI job tokens can access this project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.add_job_token_allowlist_project",
        "Let CI job tokens from another project access this project",
        _project(
            target_project_id=_int(
                "Project ID to allow, from list_projects.", minimum=1
            )
        ),
        ["project_id", "target_project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.remove_job_token_allowlist_project",
        "Stop CI job tokens from another project accessing this project",
        _project(
            target_project_id=_int(
                "Project ID to remove, from list_job_token_allowlist.", minimum=1
            )
        ),
        ["project_id", "target_project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_job_token_group_allowlist",
        "List groups whose CI job tokens can access this project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.add_job_token_allowlist_group",
        "Let CI job tokens from a group access this project",
        _project(
            target_group_id=_int("Group ID to allow, from list_groups.", minimum=1)
        ),
        ["project_id", "target_group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.remove_job_token_allowlist_group",
        "Stop CI job tokens from a group accessing this project",
        _project(
            target_group_id=_int(
                "Group ID to remove, from list_job_token_group_allowlist.", minimum=1
            )
        ),
        ["project_id", "target_group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_merge_trains",
        "List merge trains of a project",
        _project(
            scope=_str(
                "Only active or only finished trains.", enum=["active", "complete"]
            ),
            sort=_str("Sort direction by creation time.", enum=["asc", "desc"]),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_merge_request_merge_train",
        "Get the merge train status of a merge request",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.add_merge_request_to_merge_train",
        "Queue a merge request to merge after its train pipeline passes",
        _project(
            iid=_mr_iid(),
            when_pipeline_succeeds=_bool("Wait for the pipeline before joining."),
            sha=_str("Head SHA the merge request must still have."),
            squash=_bool("Squash commits when merging."),
        ),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_feature_flags",
        "List feature flags of a project",
        _project(
            scope=_str(
                "Only enabled or only disabled flags.", enum=["enabled", "disabled"]
            ),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_feature_flag",
        "Get one feature flag with its strategies",
        _project(feature_flag_name=_feature_flag_name()),
        ["project_id", "feature_flag_name"],
    ),
    _cap(
        "gitlab.create_feature_flag",
        "Add a feature flag with rollout strategies for chosen environments",
        _project(
            name=_str("Flag name."),
            description=_str("Flag description."),
            active=_bool("Turn the flag on."),
            strategies=_feature_flag_strategies(),
        ),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_feature_flag",
        "Change a feature flag or its strategies",
        _project(
            feature_flag_name=_feature_flag_name(),
            name=_str("New flag name."),
            description=_str("New flag description."),
            active=_bool("Turn the flag on or off."),
            strategies=_feature_flag_strategies(),
        ),
        ["project_id", "feature_flag_name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_feature_flag",
        "Delete a feature flag together with all its strategies",
        _project(feature_flag_name=_feature_flag_name()),
        ["project_id", "feature_flag_name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_feature_flag_user_lists",
        "List user lists used by feature flags",
        _project(search=_str("Only lists whose name contains this text."), **_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_feature_flag_user_list",
        "Get a named list of user IDs used to target feature flags",
        _project(iid=_user_list_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.create_feature_flag_user_list",
        "Add a named list of user IDs to target feature flags at",
        _project(
            name=_str("List name."),
            user_xids=_str("User IDs from your app, separated by commas."),
        ),
        ["project_id", "name", "user_xids"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_feature_flag_user_list",
        "Rename a feature flag user list or replace its users",
        _project(
            iid=_user_list_iid(),
            name=_str("New list name."),
            user_xids=_str("New user IDs from your app, separated by commas."),
        ),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_feature_flag_user_list",
        "Delete a named list of user IDs used for feature flag targeting",
        _project(iid=_user_list_iid()),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_status_checks",
        "List external status checks of a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.create_status_check",
        "Add an external status check to a project",
        _project(
            name=_str("Check name."),
            external_url=_str("URL that receives merge request data."),
            protected_branch_ids=_int_list(
                "Protected branch IDs the check runs on, from list_protected_branches."
            ),
            shared_secret=_str("HMAC secret used to sign requests. Never returned."),
        ),
        ["project_id", "name", "external_url"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_status_check",
        "Change an external status check",
        _project(
            check_id=_status_check_id(),
            name=_str("New check name."),
            external_url=_str("New URL that receives merge request data."),
            protected_branch_ids=_int_list(
                "Protected branch IDs the check runs on, from list_protected_branches."
            ),
            shared_secret=_str("New HMAC secret. Never returned."),
        ),
        ["project_id", "check_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_status_check",
        "Remove an external status check",
        _project(check_id=_status_check_id()),
        ["project_id", "check_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_merge_request_status_checks",
        "List external status check results of a merge request",
        _project(iid=_mr_iid()),
        ["project_id", "iid"],
    ),
    _cap(
        "gitlab.retry_merge_request_status_check",
        "Retry a failed external status check on a merge request",
        _project(iid=_mr_iid(), check_id=_status_check_id()),
        ["project_id", "iid", "check_id"],
        scope="api",
        destructive=True,
    ),
]


def _registry_repository_id():
    return _int(
        "Registry repository ID, from list_registry_repositories.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_registry_repositories"},
    )


def _registry_tag_name():
    return _str(
        "Image tag, from list_registry_tags.",
        **{"x-enum-from": "gitlab.list_registry_tags"},
    )


def _package_id():
    return _int(
        "Package ID, from list_packages.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_packages"},
    )


_PACKAGE_TYPES = [
    "conan",
    "maven",
    "npm",
    "pypi",
    "composer",
    "nuget",
    "helm",
    "terraform_module",
    "golang",
    "generic",
    "debian",
    "rpm",
    "ml_model",
]


def _package_filters():
    return {
        "package_type": _str("Only packages of this type.", enum=_PACKAGE_TYPES),
        "package_name": _str("Only packages whose name contains this text."),
        "package_version": _str("Only packages with this exact version."),
        "include_versionless": _bool("Include packages without a version."),
        "status": _str(
            "Only packages with this status.",
            enum=["default", "hidden", "processing", "error", "pending_destruction"],
        ),
        "order_by": _str(
            "Field to sort by.",
            enum=["created_at", "name", "version", "type"],
        ),
        "sort": _str("Sort direction.", enum=["asc", "desc"]),
        **_paging(),
    }


_REGISTRY_CAPABILITIES = [
    _cap(
        "gitlab.list_registry_repositories",
        "List container image repositories of a project",
        _project(
            tags=_bool("Include the tags of each repository."),
            tags_count=_bool("Include the number of tags of each repository."),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_group_registry_repositories",
        "List container image repositories across a group",
        _group(**_paging()),
        ["group_id"],
    ),
    _cap(
        "gitlab.get_registry_repository",
        "Get one container image repository with its size",
        {
            "repository_id": _registry_repository_id(),
            "tags": _bool("Include the tags of the repository."),
            "tags_count": _bool("Include the number of tags."),
            "size": _bool("Include the storage size in bytes."),
        },
        ["repository_id"],
    ),
    _cap(
        "gitlab.delete_registry_repository",
        "Delete a container image repository and all its tags",
        _project(repository_id=_registry_repository_id()),
        ["project_id", "repository_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_registry_tags",
        "List tags of a container image repository",
        _project(repository_id=_registry_repository_id(), **_paging()),
        ["project_id", "repository_id"],
    ),
    _cap(
        "gitlab.get_registry_tag",
        "Get the digest, size, and creation time of an image tag",
        _project(
            repository_id=_registry_repository_id(), tag_name=_registry_tag_name()
        ),
        ["project_id", "repository_id", "tag_name"],
    ),
    _cap(
        "gitlab.delete_registry_tag",
        "Delete one container image tag",
        _project(
            repository_id=_registry_repository_id(), tag_name=_registry_tag_name()
        ),
        ["project_id", "repository_id", "tag_name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_registry_tags_in_bulk",
        "Delete image tags that match a regex in the background",
        _project(
            repository_id=_registry_repository_id(),
            name_regex_delete=_str("Delete tags whose names match this regex."),
            name_regex_keep=_str("Keep tags whose names match this regex."),
            keep_n=_int("Keep this many of the newest matching tags.", minimum=0),
            older_than=_str("Only delete tags older than this, such as 7d or 1month."),
        ),
        ["project_id", "repository_id", "name_regex_delete"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_packages",
        "List packages published to a project",
        _project(**_package_filters()),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_group_packages",
        "List packages published to projects in a group",
        _group(
            exclude_subgroups=_bool("Leave out packages from subgroups."),
            **_package_filters(),
        ),
        ["group_id"],
    ),
    _cap(
        "gitlab.get_package",
        "Get one package with its version and links",
        _project(package_id=_package_id()),
        ["project_id", "package_id"],
    ),
    _cap(
        "gitlab.delete_package",
        "Delete a package and all its files",
        _project(package_id=_package_id()),
        ["project_id", "package_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_package_files",
        "List files of a package with sizes and checksums",
        _project(package_id=_package_id(), **_paging()),
        ["project_id", "package_id"],
    ),
    _cap(
        "gitlab.delete_package_file",
        "Delete a single file of a package version; the package stays",
        _project(
            package_id=_package_id(),
            package_file_id=_int(
                "Package file ID, from list_package_files.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_package_files"},
            ),
        ),
        ["project_id", "package_id", "package_file_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_package_pipelines",
        "List pipelines that published a package",
        _project(package_id=_package_id(), **_paging()),
        ["project_id", "package_id"],
    ),
]


def _remote_mirror_id():
    return _int(
        "Mirror ID, from list_remote_mirrors.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_remote_mirrors"},
    )


def _remote_mirror_settings():
    return {
        "enabled": _bool("Turn mirroring on."),
        "only_protected_branches": _bool("Mirror only protected branches."),
        "keep_divergent_refs": _bool("Skip refs that diverged on the remote."),
        "mirror_branch_regex": _str("Mirror only branches matching this regex."),
        "auth_method": _str(
            "How to sign in to the remote.", enum=["password", "ssh_public_key"]
        ),
    }


def _pages_domain():
    return _str(
        "Custom domain, from list_pages_domains.",
        **{"x-enum-from": "gitlab.list_pages_domains"},
    )


def _pages_domain_settings():
    return {
        "auto_ssl_enabled": _bool(
            "Get a certificate from Let's Encrypt automatically."
        ),
        "certificate": _str("PEM certificate chain for the domain."),
        "key": _str("PEM private key for the certificate. Never returned."),
        "user_provided_certificate": _bool("Use the uploaded certificate."),
    }


def _integration_slug():
    return _str(
        "Integration slug, from list_integrations, such as slack or jira.",
        **{"x-enum-from": "gitlab.list_integrations"},
    )


_TEMPLATE_TYPES = [
    "dockerfiles",
    "gitignores",
    "gitlab_ci_ymls",
    "licenses",
    "issues",
    "merge_requests",
]


def _dora_params():
    return {
        "metric": _str(
            "DORA metric to fetch.",
            enum=[
                "deployment_frequency",
                "lead_time_for_changes",
                "time_to_restore_service",
                "change_failure_rate",
            ],
        ),
        "start_date": _str("First day to include as YYYY-MM-DD."),
        "end_date": _str("Last day to include as YYYY-MM-DD."),
        "interval": _str("Bucket size.", enum=["all", "monthly", "daily"]),
        "environment_tiers": _str_list(
            "Environment tiers to include, such as production."
        ),
    }


def _user_id():
    return _int(
        "User ID, from list_users.", minimum=1, **{"x-enum-from": "gitlab.list_users"}
    )


_PROJECT_EXTRA_CAPABILITIES = [
    _cap(
        "gitlab.get_project_fetch_statistics",
        "Get how often a project was cloned or fetched in the last 30 days",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_remote_mirrors",
        "List push mirrors of a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_remote_mirror",
        "Get one push mirror with its last update status",
        _project(mirror_id=_remote_mirror_id()),
        ["project_id", "mirror_id"],
    ),
    _cap(
        "gitlab.create_remote_mirror",
        "Add a push mirror to a project",
        _project(
            url=_str("Remote repository URL. Credentials in it are masked on return."),
            **_remote_mirror_settings(),
        ),
        ["project_id", "url"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_remote_mirror",
        "Change a push mirror",
        _project(mirror_id=_remote_mirror_id(), **_remote_mirror_settings()),
        ["project_id", "mirror_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_remote_mirror",
        "Remove a push mirror",
        _project(mirror_id=_remote_mirror_id()),
        ["project_id", "mirror_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.sync_remote_mirror",
        "Push to a mirror now",
        _project(mirror_id=_remote_mirror_id()),
        ["project_id", "mirror_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_pull_mirror",
        "Get the pull mirror status of a project",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.configure_pull_mirror",
        "Set or change the upstream a project pulls from; the password is never returned",
        _project(
            url=_str("Upstream repository URL to pull from."),
            enabled=_bool("Turn pull mirroring on."),
            auth_user=_str("Username for the upstream repository."),
            auth_password=_str("Password or token for the upstream. Never returned."),
            mirror_trigger_builds=_bool("Run pipelines for mirrored updates."),
            only_mirror_protected_branches=_bool("Mirror only protected branches."),
            mirror_overwrites_diverged_branches=_bool(
                "Overwrite local branches that diverged from the upstream."
            ),
            mirror_branch_regex=_str("Mirror only branches matching this regex."),
        ),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.start_pull_mirror",
        "Pull from the upstream mirror now",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_pages_settings",
        "Get the GitLab Pages URL and deployments of a project",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.unpublish_pages",
        "Take a GitLab Pages site offline",
        _project(),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_pages_domains",
        "List custom GitLab Pages domains of a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_my_pages_domains",
        "List custom GitLab Pages domains across your projects",
        _paging(),
    ),
    _cap(
        "gitlab.get_pages_domain",
        "Get one custom GitLab Pages domain with its verification status",
        _project(domain=_pages_domain()),
        ["project_id", "domain"],
    ),
    _cap(
        "gitlab.create_pages_domain",
        "Add a custom domain to GitLab Pages",
        _project(
            domain=_str("Domain name, such as docs.example.com."),
            **_pages_domain_settings(),
        ),
        ["project_id", "domain"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_pages_domain",
        "Change the certificate settings of a custom Pages domain",
        _project(domain=_pages_domain(), **_pages_domain_settings()),
        ["project_id", "domain"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.verify_pages_domain",
        "Check the DNS verification record of a custom Pages domain",
        _project(domain=_pages_domain()),
        ["project_id", "domain"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_pages_domain",
        "Remove a custom domain from GitLab Pages",
        _project(domain=_pages_domain()),
        ["project_id", "domain"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_integrations",
        "List active integrations of a project",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_integration",
        "Get the settings of one project integration. Secrets are withheld.",
        _project(slug=_integration_slug()),
        ["project_id", "slug"],
    ),
    _cap(
        "gitlab.disable_integration",
        "Turn off and remove the settings of a project integration",
        _project(slug=_integration_slug()),
        ["project_id", "slug"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_error_tracking_settings",
        "Get the error tracking settings of a project",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.update_error_tracking_settings",
        "Turn error tracking on or off for a project",
        _project(
            active=_bool("Turn error tracking on."),
            integrated=_bool("Use the GitLab integrated error tracker."),
        ),
        ["project_id", "active"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_project_templates",
        "List file, issue, or merge request templates available to a project",
        _project(type=_str("Kind of template.", enum=_TEMPLATE_TYPES), **_paging()),
        ["project_id", "type"],
    ),
    _cap(
        "gitlab.get_project_template",
        "Get the content of one template available to a project",
        _project(
            type=_str("Kind of template.", enum=_TEMPLATE_TYPES),
            name=_str("Template key, from list_project_templates."),
            source_template_project_id=_int(
                "Project the template comes from, when names clash.", minimum=1
            ),
            project=_str("Project name used to fill license templates."),
            fullname=_str("Copyright holder used to fill license templates."),
        ),
        ["project_id", "type", "name"],
    ),
    _cap(
        "gitlab.get_project_dora_metrics",
        "Get deployment frequency, lead time, restore time, or change failure rate",
        _project(**_dora_params()),
        ["project_id", "metric"],
    ),
    _cap(
        "gitlab.get_group_dora_metrics",
        "Get DORA metrics across a group",
        _group(**_dora_params()),
        ["group_id", "metric"],
    ),
    _cap(
        "gitlab.list_project_dependencies",
        "List dependencies found by dependency scanning in a project",
        _project(
            package_manager=_str_list(
                "Only these package managers, such as npm or pip."
            ),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_my_emails",
        "List email addresses of the authenticated user",
        _paging(),
    ),
    _cap(
        "gitlab.list_my_gpg_keys",
        "List GPG keys of the authenticated user",
        _paging(),
    ),
    _cap(
        "gitlab.follow_user",
        "Follow another user",
        {"user_id": _user_id()},
        ["user_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unfollow_user",
        "Stop following a user",
        {"user_id": _user_id()},
        ["user_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_user_followers",
        "List users who follow a user",
        {"user_id": _user_id(), **_paging()},
        ["user_id"],
    ),
    _cap(
        "gitlab.list_user_following",
        "List users a user follows",
        {"user_id": _user_id(), **_paging()},
        ["user_id"],
    ),
    _cap(
        "gitlab.check_namespace_exists",
        "Check whether a group or user path is taken and get suggestions",
        {
            "namespace": _str("Path to check, such as my-team."),
            "parent_id": _int(
                "Parent group ID to check under, from list_groups.", minimum=1
            ),
        },
        ["namespace"],
    ),
]


def _runner_id():
    return _int(
        "Runner ID, from list_runners.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_runners"},
    )


def _secure_file_id():
    return _int(
        "Secure file ID, from list_secure_files.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_secure_files"},
    )


def _cluster_agent_id():
    return _int(
        "Agent ID, from list_cluster_agents.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_cluster_agents"},
    )


def _deploy_key_id():
    return _int(
        "Deploy key ID, from list_deploy_keys.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_deploy_keys"},
    )


def _deployment_approval(**properties):
    return _project(
        deployment_id=_deployment_id(),
        comment=_str("Comment to show with the decision."),
        represented_as=_str("Name of the approval rule group you act for."),
        **properties,
    )


_RUNNER_DEPLOY_CAPABILITIES = [
    _cap(
        "gitlab.update_runner",
        "Change the settings of a CI runner",
        {
            "runner_id": _runner_id(),
            "description": _str("New runner description."),
            "paused": _bool("Pause the runner so it takes no new jobs."),
            "tag_list": _str_list("Tags the runner picks jobs for."),
            "run_untagged": _bool("Let the runner pick jobs without tags."),
            "locked": _bool("Lock the runner to its current projects."),
            "access_level": _str(
                "Which refs the runner serves.",
                enum=["not_protected", "ref_protected"],
            ),
            "maximum_timeout": _int("Longest job run time in seconds.", minimum=600),
            "maintenance_note": _str("Free text note for maintainers."),
        },
        ["runner_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_runner",
        "Delete a CI runner",
        {"runner_id": _runner_id()},
        ["runner_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_runner_jobs",
        "List jobs a CI runner ran or is running",
        {
            "runner_id": _runner_id(),
            "status": _str(
                "Only jobs with this status.",
                enum=["running", "success", "failed", "canceled"],
            ),
            "order_by": _str("Field to sort by.", enum=["id"]),
            "sort": _str("Sort direction.", enum=["asc", "desc"]),
            **_paging(),
        },
        ["runner_id"],
    ),
    _cap(
        "gitlab.list_runner_managers",
        "List the machines registered under a CI runner",
        {"runner_id": _runner_id()},
        ["runner_id"],
    ),
    _cap(
        "gitlab.list_group_runners",
        "List CI runners available to a group",
        _group(**_runner_filters()),
        ["group_id"],
    ),
    _cap(
        "gitlab.enable_project_runner",
        "Assign an existing project runner to another project",
        _project(runner_id=_runner_id()),
        ["project_id", "runner_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.disable_project_runner",
        "Unassign a project runner from a project",
        _project(runner_id=_runner_id()),
        ["project_id", "runner_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_deployment",
        "Delete a deployment record that is not running",
        _project(deployment_id=_deployment_id()),
        ["project_id", "deployment_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.approve_deployment",
        "Approve a deployment waiting on a protected environment",
        _deployment_approval(),
        ["project_id", "deployment_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.reject_deployment",
        "Reject a deployment waiting on a protected environment",
        _deployment_approval(),
        ["project_id", "deployment_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_deployment_merge_requests",
        "List merge requests shipped by a deployment",
        _project(
            deployment_id=_deployment_id(),
            state=_str(
                "Only merge requests in this state.",
                enum=["opened", "closed", "locked", "merged"],
            ),
            **_paging(),
        ),
        ["project_id", "deployment_id"],
    ),
    _cap(
        "gitlab.stop_stale_environments",
        "Stop review environments not updated since a date",
        _project(
            before=_str("Stop environments last updated before this ISO 8601 time.")
        ),
        ["project_id", "before"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_stopped_environments",
        "Schedule deletion of stopped review app environments",
        _project(
            before=_str("Only environments stopped before this ISO 8601 time."),
            limit=_int(
                "Most environments to delete, up to 1000.", minimum=1, maximum=1000
            ),
            dry_run=_bool(
                "Only report what would be deleted. GitLab defaults to true."
            ),
        ),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_deploy_key",
        "Get one deploy key of a project",
        _project(key_id=_deploy_key_id()),
        ["project_id", "key_id"],
    ),
    _cap(
        "gitlab.update_deploy_key",
        "Rename a deploy key or change its push access",
        _project(
            key_id=_deploy_key_id(),
            title=_str("New name of the deploy key."),
            can_push=_bool("Allow the key to push to the repository."),
        ),
        ["project_id", "key_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_user_deploy_keys",
        "List deploy keys a user added to projects",
        {
            "user_id": _str("User ID or username, from list_users."),
            **_paging(),
        },
        ["user_id"],
    ),
    _cap(
        "gitlab.list_secure_files",
        "List CI secure files of a project. File contents are not returned.",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_secure_file",
        "Get details of one CI secure file",
        _project(secure_file_id=_secure_file_id()),
        ["project_id", "secure_file_id"],
    ),
    _cap(
        "gitlab.delete_secure_file",
        "Delete a CI secure file",
        _project(secure_file_id=_secure_file_id()),
        ["project_id", "secure_file_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_cluster_agents",
        "List Kubernetes agents registered to a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_cluster_agent",
        "Get one Kubernetes agent",
        _project(agent_id=_cluster_agent_id()),
        ["project_id", "agent_id"],
    ),
    _cap(
        "gitlab.register_cluster_agent",
        "Register a Kubernetes agent. Create its token in GitLab afterwards.",
        _project(
            name=_str("Agent name, matching its config folder in the repository.")
        ),
        ["project_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_cluster_agent",
        "Delete a Kubernetes agent and revoke its tokens",
        _project(agent_id=_cluster_agent_id()),
        ["project_id", "agent_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_cluster_agent_tokens",
        "List tokens of a Kubernetes agent. Token secrets are never returned.",
        _project(agent_id=_cluster_agent_id(), **_paging()),
        ["project_id", "agent_id"],
    ),
    _cap(
        "gitlab.revoke_cluster_agent_token",
        "Revoke a token of a Kubernetes agent",
        _project(
            agent_id=_cluster_agent_id(),
            token_id=_int(
                "Token ID, from list_cluster_agent_tokens.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_cluster_agent_tokens"},
            ),
        ),
        ["project_id", "agent_id", "token_id"],
        scope="api",
        destructive=True,
    ),
]


def _draft_note_id():
    return _int(
        "Draft note ID, from list_merge_request_draft_notes.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_merge_request_draft_notes"},
    )


def _note_awardable(**properties):
    return _awardable(
        note_id=_int(
            "Comment ID, from list_issue_notes or list_merge_request_notes.", minimum=1
        ),
        **properties,
    )


_REVIEW_EXTRA_CAPABILITIES = [
    _cap(
        "gitlab.get_merge_request_draft_note",
        "Get one of your unpublished review comments",
        _project(iid=_mr_iid(), draft_note_id=_draft_note_id()),
        ["project_id", "iid", "draft_note_id"],
    ),
    _cap(
        "gitlab.update_merge_request_draft_note",
        "Edit one of your unpublished review comments",
        _project(
            iid=_mr_iid(),
            draft_note_id=_draft_note_id(),
            note=_str("New comment text in Markdown."),
            position={
                "type": "object",
                "description": "New diff position object for a line comment.",
            },
        ),
        ["project_id", "iid", "draft_note_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.publish_merge_request_draft_note",
        "Publish one unpublished review comment",
        _project(iid=_mr_iid(), draft_note_id=_draft_note_id()),
        ["project_id", "iid", "draft_note_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_note_award_emoji",
        "List emoji reactions on a comment",
        _note_awardable(**_paging()),
        ["project_id", "target_type", "iid", "note_id"],
    ),
    _cap(
        "gitlab.create_note_award_emoji",
        "Add an emoji reaction to a comment",
        _note_awardable(name=_str("Emoji name without colons, such as thumbsup.")),
        ["project_id", "target_type", "iid", "note_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_note_award_emoji",
        "Remove one of your emoji reactions from a comment",
        _note_awardable(
            award_id=_int(
                "Reaction ID, from list_note_award_emoji.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_note_award_emoji"},
            )
        ),
        ["project_id", "target_type", "iid", "note_id", "award_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_project_snippet_discussions",
        "List comment threads on a project snippet",
        _project(snippet_id=_project_snippet_id(), **_paging()),
        ["project_id", "snippet_id"],
    ),
    _cap(
        "gitlab.create_project_snippet_discussion",
        "Start a comment thread on a project snippet",
        _project(
            snippet_id=_project_snippet_id(), body=_str("Comment text in Markdown.")
        ),
        ["project_id", "snippet_id", "body"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.reorder_issue",
        "Move an issue before or after another issue in manual sort order",
        _project(
            iid=_issue_iid(),
            move_after_id=_int(
                "Global ID of the issue to place this one after.", minimum=1
            ),
            move_before_id=_int(
                "Global ID of the issue to place this one before.", minimum=1
            ),
        ),
        ["project_id", "iid"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.promote_project_label",
        "Promote a project label to a label of its parent group",
        _project(
            label_id=_str(
                "Label ID or name, from list_labels.",
                **{"x-enum-from": "gitlab.list_labels"},
            )
        ),
        ["project_id", "label_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.promote_project_milestone",
        "Promote a project milestone to a milestone of its parent group",
        _project(
            milestone_id=_int(
                "Milestone ID, from list_milestones.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_milestones"},
            )
        ),
        ["project_id", "milestone_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.collect_release_evidence",
        "Collect a new evidence snapshot for a release",
        _project(tag_name=_release_tag()),
        ["project_id", "tag_name"],
        scope="api",
        destructive=True,
    ),
]


def _group_integration_slug():
    return _str(
        "Integration slug, from list_group_integrations, such as slack or jira.",
        **{"x-enum-from": "gitlab.list_group_integrations"},
    )


_BRANCH_FILTERS = ["all", "default", "protected", "default_and_protected"]

_CHAT_EVENTS = [
    "push_events",
    "issues_events",
    "confidential_issues_events",
    "merge_requests_events",
    "tag_push_events",
    "note_events",
    "confidential_note_events",
    "pipeline_events",
    "wiki_page_events",
]

_CHAT_INTEGRATIONS = [
    ("slack", "Slack notifications", True),
    ("mattermost", "Mattermost notifications", True),
    ("discord", "Discord notifications", False),
    ("microsoft_teams", "Microsoft Teams notifications", False),
    ("google_chat", "Google Chat notifications", False),
    ("webex_teams", "Webex Teams notifications", False),
]


def _inherit_prop():
    return {"use_inherited_settings": _bool("Use the settings of the parent group.")}


def _chat_integration_props(has_channel):
    props = {
        "webhook": _str("Incoming webhook URL from the chat app. Never returned."),
        "notify_only_broken_pipelines": _bool("Only notify about failed pipelines."),
        "branches_to_be_notified": _str(
            "Branches to send notifications for.", enum=_BRANCH_FILTERS
        ),
        **{
            event: _bool(
                f"Notify on {event.replace('_events', '').replace('_', ' ')} events."
            )
            for event in _CHAT_EVENTS
        },
        **_inherit_prop(),
    }
    if has_channel:
        props["username"] = _str("Name the bot posts as.")
        props["channel"] = _str("Default channel to post to, without the # sign.")
    return props


def _jira_integration_props():
    return {
        "url": _str("Jira web URL, such as https://example.atlassian.net."),
        "api_url": _str("Jira API URL if it differs from the web URL."),
        "jira_auth_type": _int(
            "Auth method: 0 for basic, 1 for a personal access token.", enum=[0, 1]
        ),
        "username": _str("Jira user email or username for basic auth."),
        "password": _str("Jira API token or password. Never returned."),
        "project_keys": _str_list("Jira project keys to link, such as PROJ."),
        "jira_issue_prefix": _str("Prefix that marks Jira issue keys in GitLab text."),
        "jira_issue_regex": _str("Regex that matches Jira issue keys."),
        "jira_issue_transition_automatic": _bool(
            "Move Jira issues to done automatically."
        ),
        "jira_issue_transition_id": _str(
            "Jira transition IDs to apply, separated by commas."
        ),
        "commit_events": _bool("Link Jira issues mentioned in commits."),
        "merge_requests_events": _bool("Link Jira issues mentioned in merge requests."),
        "comment_on_event_enabled": _bool(
            "Post a Jira comment when an issue is mentioned."
        ),
        "issues_enabled": _bool("Show Jira issues inside GitLab."),
        **_inherit_prop(),
    }


def _emails_on_push_props():
    return {
        "recipients": _str("Email addresses, separated by spaces or commas."),
        "disable_diffs": _bool("Leave code diffs out of the emails."),
        "send_from_committer_email": _bool("Send from the committer address."),
        "branches_to_be_notified": _str(
            "Branches to email about.", enum=_BRANCH_FILTERS
        ),
        "push_events": _bool("Email on pushes."),
        "tag_push_events": _bool("Email on tag pushes."),
        **_inherit_prop(),
    }


def _pipelines_email_props():
    return {
        "recipients": _str("Email addresses, separated by commas."),
        "notify_only_broken_pipelines": _bool("Only email about failed pipelines."),
        "branches_to_be_notified": _str(
            "Branches to email about.", enum=_BRANCH_FILTERS
        ),
        "pipeline_events": _bool("Email on pipeline events."),
        **_inherit_prop(),
    }


def _integration_setup_capabilities(prefix, owner, scope_props, required):
    caps = []
    for name, label, has_channel in _CHAT_INTEGRATIONS:
        caps.append(
            _cap(
                f"gitlab.set_{prefix}{name}_integration",
                f"Turn on or update {label} for a {owner}",
                scope_props(**_chat_integration_props(has_channel)),
                required + ["webhook"],
                scope="api",
                destructive=True,
            )
        )
    caps += [
        _cap(
            f"gitlab.set_{prefix}jira_integration",
            f"Turn on or update the Jira integration for a {owner}",
            scope_props(**_jira_integration_props()),
            required + ["url", "password"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.set_{prefix}emails_on_push_integration",
            f"Turn on or update push emails for a {owner}",
            scope_props(**_emails_on_push_props()),
            required + ["recipients"],
            scope="api",
            destructive=True,
        ),
        _cap(
            f"gitlab.set_{prefix}pipelines_email_integration",
            f"Turn on or update pipeline status emails for a {owner}",
            scope_props(**_pipelines_email_props()),
            required + ["recipients"],
            scope="api",
            destructive=True,
        ),
    ]
    return caps


_INTEGRATION_EXTRA_CAPABILITIES = [
    _cap(
        "gitlab.list_group_integrations",
        "List active integrations of a group",
        _group(),
        ["group_id"],
    ),
    _cap(
        "gitlab.get_group_integration",
        "Get the settings of one group integration. Secrets are withheld.",
        _group(slug=_group_integration_slug()),
        ["group_id", "slug"],
    ),
    _cap(
        "gitlab.disable_group_integration",
        "Turn off and remove the settings of a group integration",
        _group(slug=_group_integration_slug()),
        ["group_id", "slug"],
        scope="api",
        destructive=True,
    ),
    *_integration_setup_capabilities("", "project", _project, ["project_id"]),
    *_integration_setup_capabilities("group_", "group", _group, ["group_id"]),
]


def _group_protected_branch_name():
    return _str(
        "Protected branch name, from list_group_protected_branches.",
        **{"x-enum-from": "gitlab.list_group_protected_branches"},
    )


def _group_protected_environment_name():
    return _str(
        "Environment tier, from list_group_protected_environments.",
        **{"x-enum-from": "gitlab.list_group_protected_environments"},
    )


_PROTECTION_ROLES = ["maintainer", "owner", "admin"]
_PACKAGE_DELETE_ROLES = ["owner", "admin"]

_PROTECTED_PACKAGE_TYPES = [
    "conan",
    "generic",
    "helm",
    "maven",
    "npm",
    "nuget",
    "pypi",
    "terraform_module",
]


def _package_rule_id():
    return _int(
        "Rule ID, from list_package_protection_rules.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_package_protection_rules"},
    )


def _container_rule_id():
    return _int(
        "Rule ID, from list_container_protection_rules.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_container_protection_rules"},
    )


def _package_rule_settings():
    return {
        "package_name_pattern": _str("Package name or wildcard such as @scope/*."),
        "package_type": _str("Package format.", enum=_PROTECTED_PACKAGE_TYPES),
        "minimum_access_level_for_push": _str(
            "Lowest role that may publish.", enum=_PROTECTION_ROLES
        ),
        "minimum_access_level_for_delete": _str(
            "Lowest role that may delete.", enum=_PACKAGE_DELETE_ROLES
        ),
    }


def _container_rule_settings():
    return {
        "repository_path_pattern": _str(
            "Image path or wildcard, such as group/project/app*."
        ),
        "minimum_access_level_for_push": _str(
            "Lowest role that may push.", enum=_PROTECTION_ROLES
        ),
        "minimum_access_level_for_delete": _str(
            "Lowest role that may delete.", enum=_PROTECTION_ROLES
        ),
    }


def _personal_token_id():
    return _int(
        "Token ID, from list_personal_access_tokens.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_personal_access_tokens"},
    )


_MEMBER_ROLE_PERMISSIONS = [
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
]


def _billable_user_id():
    return _int(
        "User ID, from list_billable_members.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_billable_members"},
    )


_GOVERNANCE_EXTRA_CAPABILITIES = [
    _cap(
        "gitlab.list_group_protected_branches",
        "List branch protections set at group level",
        _group(
            search=_str("Only branches whose name contains this text."), **_paging()
        ),
        ["group_id"],
    ),
    _cap(
        "gitlab.get_group_protected_branch",
        "Get one group level branch protection",
        _group(name=_group_protected_branch_name()),
        ["group_id", "name"],
    ),
    _cap(
        "gitlab.protect_group_branch",
        "Protect a branch name or wildcard across all projects of a group",
        _group(
            name=_str("Branch name or wildcard such as release/*."),
            push_access_level=_access_level("Role allowed to push: 0, 30, 40, or 60."),
            merge_access_level=_access_level(
                "Role allowed to merge: 0, 30, 40, or 60."
            ),
            unprotect_access_level=_access_level(
                "Role allowed to unprotect: 40 or 60."
            ),
            allow_force_push=_bool("Allow force pushes for users who can push."),
        ),
        ["group_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_group_protected_branch",
        "Change force push settings of a group level branch protection",
        _group(
            name=_group_protected_branch_name(),
            allow_force_push=_bool("Allow force pushes for users who can push."),
        ),
        ["group_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unprotect_group_branch",
        "Remove a group level branch protection",
        _group(name=_group_protected_branch_name()),
        ["group_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_group_protected_environments",
        "List environment tiers protected at group level",
        _group(**_paging()),
        ["group_id"],
    ),
    _cap(
        "gitlab.get_group_protected_environment",
        "Get one group level environment protection",
        _group(name=_group_protected_environment_name()),
        ["group_id", "name"],
    ),
    _cap(
        "gitlab.protect_group_environment",
        "Limit who may deploy to an environment tier in every project of a group",
        _group(
            name=_str(
                "Environment tier to protect.",
                enum=["production", "staging", "testing", "development", "other"],
            ),
            deploy_access_levels=_deploy_access_levels("Who may deploy."),
            required_approval_count=_int(
                "Approvals needed before deploying.", minimum=0
            ),
        ),
        ["group_id", "name", "deploy_access_levels"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_group_protected_environment",
        "Change who may deploy to a group level protected environment",
        _group(
            name=_group_protected_environment_name(),
            deploy_access_levels=_deploy_access_levels(
                "Deployers to add, or existing entries with id and _destroy."
            ),
            required_approval_count=_int(
                "Approvals needed before deploying.", minimum=0
            ),
        ),
        ["group_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.unprotect_group_environment",
        "Remove a group level environment protection",
        _group(name=_group_protected_environment_name()),
        ["group_id", "name"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_package_protection_rules",
        "List package protection rules of a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.create_package_protection_rule",
        "Limit who may publish or delete matching packages; set at least one role",
        _project(**_package_rule_settings()),
        ["project_id", "package_name_pattern", "package_type"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_package_protection_rule",
        "Change a package protection rule",
        _project(package_rule_id=_package_rule_id(), **_package_rule_settings()),
        ["project_id", "package_rule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_package_protection_rule",
        "Delete a package protection rule so matching packages are unprotected",
        _project(package_rule_id=_package_rule_id()),
        ["project_id", "package_rule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_container_protection_rules",
        "List container image protection rules of a project",
        _project(**_paging()),
        ["project_id"],
    ),
    _cap(
        "gitlab.create_container_protection_rule",
        "Limit who may push or delete matching images; set at least one role",
        _project(**_container_rule_settings()),
        ["project_id", "repository_path_pattern"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_container_protection_rule",
        "Change a container image protection rule",
        _project(container_rule_id=_container_rule_id(), **_container_rule_settings()),
        ["project_id", "container_rule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_container_protection_rule",
        "Delete a container image protection rule",
        _project(container_rule_id=_container_rule_id()),
        ["project_id", "container_rule_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_current_token",
        "Get the name, scopes, and expiry of the token this connection uses",
        {},
    ),
    _cap(
        "gitlab.list_personal_access_tokens",
        "List your personal access tokens. Token secrets are never returned.",
        {
            "state": _str(
                "Only active or only inactive tokens.", enum=["active", "inactive"]
            ),
            "revoked": _bool("Only revoked or only unrevoked tokens."),
            "search": _str("Only tokens whose name contains this text."),
            **_paging(),
        },
    ),
    _cap(
        "gitlab.get_personal_access_token",
        "Get one of your personal access tokens. The secret is never returned.",
        {"token_id": _personal_token_id()},
        ["token_id"],
    ),
    _cap(
        "gitlab.revoke_personal_access_token",
        "Revoke one of your personal access tokens",
        {"token_id": _personal_token_id()},
        ["token_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_project_access_token",
        "Get one access token of a project. The secret is never returned.",
        _project(
            token_id=_int(
                "Token ID, from list_project_access_tokens.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_project_access_tokens"},
            )
        ),
        ["project_id", "token_id"],
    ),
    _cap(
        "gitlab.get_group_access_token",
        "Get one access token of a group. The secret is never returned.",
        _group(
            token_id=_int(
                "Token ID, from list_group_access_tokens.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_group_access_tokens"},
            )
        ),
        ["group_id", "token_id"],
    ),
    _cap(
        "gitlab.list_member_roles",
        "List custom member roles of a top level group",
        _group(),
        ["group_id"],
    ),
    _cap(
        "gitlab.create_member_role",
        "Create a custom member role in a top level group",
        _group(
            name=_str("Role name."),
            description=_str("What the role is for."),
            base_access_level=_int(
                "Base role: 10 guest, 15 planner, 20 reporter, 30 developer, 40 maintainer, 50 owner.",
                enum=[10, 15, 20, 30, 40, 50],
            ),
            permissions={
                "type": "array",
                "items": {"type": "string", "enum": _MEMBER_ROLE_PERMISSIONS},
                "description": "Extra permissions the role grants.",
            },
        ),
        ["group_id", "name", "base_access_level"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_member_role",
        "Delete a custom member role",
        _group(
            member_role_id=_int(
                "Role ID, from list_member_roles.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_member_roles"},
            )
        ),
        ["group_id", "member_role_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_billable_members",
        "List users who count toward the seat total of a top level group",
        _group(
            search=_str("Only users whose name, username, or email contains this."),
            sort=_str(
                "Sort order.",
                enum=[
                    "access_level_asc",
                    "access_level_desc",
                    "last_joined",
                    "name_asc",
                    "name_desc",
                    "oldest_joined",
                    "oldest_sign_in",
                    "recent_sign_in",
                    "last_activity_on_asc",
                    "last_activity_on_desc",
                ],
            ),
            **_paging(),
        ),
        ["group_id"],
    ),
    _cap(
        "gitlab.list_billable_member_memberships",
        "List the projects and subgroups that make a user billable",
        _group(user_id=_billable_user_id(), **_paging()),
        ["group_id", "user_id"],
    ),
    _cap(
        "gitlab.remove_billable_member",
        "Remove a user from a top level group and all of its projects and subgroups",
        _group(user_id=_billable_user_id()),
        ["group_id", "user_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_pending_members",
        "List members waiting for a seat in a top level group",
        _group(**_paging()),
        ["group_id"],
    ),
    _cap(
        "gitlab.approve_pending_member",
        "Approve one member waiting for a seat",
        _group(
            member_id=_int(
                "Member ID, from list_pending_members.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_pending_members"},
            )
        ),
        ["group_id", "member_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.approve_all_pending_members",
        "Approve every member waiting for a seat in a top level group",
        _group(),
        ["group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_project_member",
        "Get the role of one member of a project",
        _project(
            user_id=_int(
                "User ID of the member, from list_project_members.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_project_members"},
            ),
            include_inherited=_bool("Look in parent groups too."),
        ),
        ["project_id", "user_id"],
    ),
    _cap(
        "gitlab.get_group_member",
        "Get the role of one member of a group",
        _group(
            user_id=_int(
                "User ID of the member, from list_group_members.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_group_members"},
            ),
            include_inherited=_bool("Look in parent groups too."),
        ),
        ["group_id", "user_id"],
    ),
    _cap(
        "gitlab.list_project_users",
        "List users who can be mentioned or assigned in a project",
        _project(
            search=_str("Only users whose name or username contains this."), **_paging()
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_project_groups",
        "List the ancestor groups of a project and groups it is shared with",
        _project(
            search=_str("Only groups whose name contains this text."),
            with_shared=_bool("Include groups the project is shared with."),
            shared_min_access_level=_member_access_level(
                "Only shared groups with at least this role."
            ),
            **_paging(),
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_project_transfer_locations",
        "List namespaces a project can be moved to",
        _project(
            search=_str("Only groups whose name contains this text."), **_paging()
        ),
        ["project_id"],
    ),
    _cap(
        "gitlab.list_descendant_groups",
        "List all subgroups of a group at every depth",
        _group(
            search=_str("Only groups whose name or path contains this text."),
            owned=_bool("Only groups the user owns."),
            min_access_level=_member_access_level(
                "Only groups where the user has this role."
            ),
            order_by=_str("Field to sort by.", enum=["name", "path", "id"]),
            sort=_str("Sort direction.", enum=["asc", "desc"]),
            **_paging(),
        ),
        ["group_id"],
    ),
    _cap(
        "gitlab.purge_dependency_proxy_cache",
        "Delete every cached image in the dependency proxy of a group",
        _group(),
        ["group_id"],
        scope="api",
        destructive=True,
    ),
]


def _changelog_props():
    return {
        "version": _str("Version to write notes for, such as 1.2.0."),
        "from": _str("Start of the commit range, as a SHA or tag."),
        "to": _str("End of the commit range, as a SHA or tag."),
        "date": _str("Release date and time in ISO 8601 format."),
        "trailer": _str("Git trailer that marks commits for the changelog."),
        "config_file": _str("Path of the changelog config file in the repository."),
    }


def _key_id(list_cap):
    return _int(
        f"Key ID, from {list_cap}.",
        minimum=1,
        **{"x-enum-from": f"gitlab.{list_cap}"},
    )


_REPOSITORY_EXTRA_CAPABILITIES = [
    _cap(
        "gitlab.get_changelog",
        "Generate changelog text for a version without committing it",
        _project(**_changelog_props()),
        ["project_id", "version"],
    ),
    _cap(
        "gitlab.generate_changelog",
        "Write changelog notes for a version and commit them to a branch",
        _project(
            branch=_str("Branch to commit to. Defaults to the default branch."),
            file=_str("Changelog file to update. Defaults to CHANGELOG.md."),
            message=_str("Commit message."),
            **_changelog_props(),
        ),
        ["project_id", "version"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_submodule",
        "Point a submodule at a new commit",
        _project(
            submodule=_str("Submodule path in the repository, such as lib/vendor."),
            branch=_str("Branch to commit the change to."),
            commit_sha=_str("Full commit SHA the submodule should point at."),
            commit_message=_str("Commit message."),
        ),
        ["project_id", "submodule", "branch", "commit_sha"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.start_housekeeping",
        "Start repository housekeeping such as garbage collection",
        _project(
            task=_str(
                "eager repacks fully, prune removes unreachable objects.",
                enum=["eager", "prune"],
            )
        ),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.schedule_project_export",
        "Start an export of a project. Download the file from GitLab when done.",
        _project(description=_str("Project description to use in the export.")),
        ["project_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_project_export_status",
        "Get the status of the latest project export",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.get_project_import_status",
        "Check whether a project import has finished and see any error",
        _project(),
        ["project_id"],
    ),
    _cap(
        "gitlab.import_project_from_url",
        "Import a project from an export file at a URL",
        {
            "url": _str("HTTPS URL of the export archive, such as a presigned link."),
            "path": _str("Path for the new project."),
            "name": _str("Name for the new project. Defaults to the path."),
            "namespace": _str("Group ID or path to import into, from list_namespaces."),
            "overwrite": _bool("Replace a project that already has this path."),
        },
        ["url", "path"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.schedule_group_export",
        "Start an export of a group. Download the file from GitLab when done.",
        _group(),
        ["group_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.get_my_counts",
        "Get counts of your open assigned issues, merge requests, and to-dos",
        {},
    ),
    _cap(
        "gitlab.get_my_preferences",
        "Get your diff and CI preferences",
        {},
    ),
    _cap(
        "gitlab.update_my_preferences",
        "Change your diff and CI preferences",
        {
            "view_diffs_file_by_file": _bool("Show one file per page in diffs."),
            "show_whitespace_in_diffs": _bool("Show whitespace changes in diffs."),
            "pass_user_identities_to_ci_jwt": _bool(
                "Pass your external identities to CI JWTs."
            ),
        },
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.add_my_ssh_key",
        "Add a public SSH key to your account",
        {
            "title": _str("Name of the key."),
            "key": _str("Public SSH key, such as ssh-ed25519 AAAA..."),
            "expires_at": _str("Expiry time in ISO 8601 format."),
            "usage_type": _str(
                "What the key may do.", enum=["auth", "signing", "auth_and_signing"]
            ),
        },
        ["title", "key"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_my_ssh_key",
        "Remove a public SSH key from your account",
        {"key_id": _key_id("list_my_ssh_keys")},
        ["key_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.add_my_gpg_key",
        "Add a public GPG key to your account",
        {"key": _str("ASCII armored public GPG key.")},
        ["key"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_my_gpg_key",
        "Remove a GPG key from your account",
        {"key_id": _key_id("list_my_gpg_keys")},
        ["key_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.add_my_email",
        "Add a secondary email address to your account. GitLab sends a confirmation.",
        {"email": _str("Email address to add.")},
        ["email"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_my_email",
        "Remove a secondary email address from your account",
        {
            "email_id": _int(
                "Email ID, from list_my_emails.",
                minimum=1,
                **{"x-enum-from": "gitlab.list_my_emails"},
            )
        },
        ["email_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_user_ssh_keys",
        "List public SSH keys of a user",
        {"user_id": _str("User ID or username, from list_users."), **_paging()},
        ["user_id"],
    ),
    _cap(
        "gitlab.list_user_gpg_keys",
        "List public GPG keys of a user",
        {"user_id": _user_id(), **_paging()},
        ["user_id"],
    ),
]


def _epic_board_id():
    return _int(
        "Epic board ID, from list_epic_boards.",
        minimum=1,
        **{"x-enum-from": "gitlab.list_epic_boards"},
    )


def _namespace_props():
    return {
        "namespace_type": _str(
            "Whether the path is a project or a group.", enum=["project", "group"]
        ),
        "namespace_path": _str("Full path of the project or group, such as team/app."),
    }


def _cursor_paging():
    return {
        "first": _int("Results to return, from 1 to 100.", minimum=1, maximum=100),
        "after": _str("Cursor from next_cursor of the previous page."),
    }


def _work_item_id():
    return {
        "oneOf": [{"type": "string"}, {"type": "integer"}],
        "description": "Work item global ID, from list_work_items.",
        "x-enum-from": "gitlab.list_work_items",
    }


def _vulnerability_id():
    return {
        "oneOf": [{"type": "string"}, {"type": "integer"}],
        "description": "Vulnerability global ID, from list_vulnerabilities.",
        "x-enum-from": "gitlab.list_vulnerabilities",
    }


def _enum_list(description, values):
    return {
        "type": "array",
        "items": {"type": "string", "enum": values},
        "description": description,
    }


_WORK_ITEM_TYPES = [
    "EPIC",
    "ISSUE",
    "TASK",
    "INCIDENT",
    "OBJECTIVE",
    "KEY_RESULT",
    "REQUIREMENT",
    "TEST_CASE",
    "TICKET",
]

_VULNERABILITY_STATES = ["DETECTED", "CONFIRMED", "RESOLVED", "DISMISSED"]

_VULNERABILITY_SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO", "UNKNOWN"]

_VULNERABILITY_REPORT_TYPES = [
    "SAST",
    "DAST",
    "DEPENDENCY_SCANNING",
    "CONTAINER_SCANNING",
    "SECRET_DETECTION",
    "COVERAGE_FUZZING",
    "API_FUZZING",
    "CLUSTER_IMAGE_SCANNING",
    "CONTAINER_SCANNING_FOR_REGISTRY",
    "SARIF",
    "GENERIC",
]

_GRAPHQL_CAPABILITIES = [
    _cap(
        "gitlab.list_epic_boards",
        "List epic boards of a group",
        _group(**_paging()),
        ["group_id"],
    ),
    _cap(
        "gitlab.get_epic_board",
        "Get one epic board of a group",
        _group(board_id=_epic_board_id()),
        ["group_id", "board_id"],
    ),
    _cap(
        "gitlab.list_epic_board_lists",
        "List the columns of an epic board",
        _group(board_id=_epic_board_id(), **_paging()),
        ["group_id", "board_id"],
    ),
    _cap(
        "gitlab.list_work_item_types",
        "List work item types available in a project or group",
        _namespace_props(),
        ["namespace_type", "namespace_path"],
    ),
    _cap(
        "gitlab.list_work_items",
        "List work items such as epics, issues, tasks, and objectives",
        {
            **_namespace_props(),
            "types": _enum_list("Only work items of these types.", _WORK_ITEM_TYPES),
            "state": _str(
                "Only open or only closed work items.", enum=["opened", "closed"]
            ),
            "search": _str("Only work items whose title or description contains this."),
            **_cursor_paging(),
        },
        ["namespace_type", "namespace_path"],
    ),
    _cap(
        "gitlab.get_work_item",
        "Get one work item with its description, assignees, labels, and children",
        {
            **_namespace_props(),
            "iid": _int("Work item IID, from list_work_items.", minimum=1),
        },
        ["namespace_type", "namespace_path", "iid"],
    ),
    _cap(
        "gitlab.create_work_item",
        "Create a work item such as an epic, task, or objective",
        {
            "namespace_path": _str(
                "Full path of the project or group, such as team/app."
            ),
            "work_item_type_id": _str(
                "Work item type global ID, from list_work_item_types.",
                **{"x-enum-from": "gitlab.list_work_item_types"},
            ),
            "title": _str("Work item title."),
            "description": _str("Description in Markdown."),
            "confidential": _bool("Hide the work item from users without access."),
        },
        ["namespace_path", "work_item_type_id", "title"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.update_work_item",
        "Edit, close, or reopen a work item",
        {
            "work_item_id": _work_item_id(),
            "title": _str("New title."),
            "description": _str("New description in Markdown."),
            "state_event": _str(
                "Close or reopen the work item.", enum=["close", "reopen"]
            ),
            "confidential": _bool("Hide the work item from users without access."),
        },
        ["work_item_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_work_item",
        "Delete a work item and its comments; this cannot be undone",
        {"work_item_id": _work_item_id()},
        ["work_item_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_work_item_notes",
        "List comment threads on a work item",
        {"work_item_id": _work_item_id(), **_cursor_paging()},
        ["work_item_id"],
    ),
    _cap(
        "gitlab.create_work_item_note",
        "Comment on a work item",
        {
            "work_item_id": _work_item_id(),
            "body": _str("Comment text in Markdown."),
            "internal": _bool("Show the comment only to project members."),
        },
        ["work_item_id", "body"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_incident_timeline_events",
        "List timeline entries of an incident with their time, note, and tags",
        {
            "project_path": _str("Full path of the project, such as team/app."),
            "incident_iid": _int("Incident IID, from list_issues.", minimum=1),
        },
        ["project_path", "incident_iid"],
    ),
    _cap(
        "gitlab.create_incident_timeline_event",
        "Add an event to the timeline of an incident",
        {
            "project_path": _str("Full path of the project, such as team/app."),
            "incident_iid": _int("Incident IID, from list_issues.", minimum=1),
            "note": _str("What happened, in Markdown."),
            "occurred_at": _str("When it happened, in ISO 8601 format."),
            "tag_names": _str_list(
                "Timeline tags, such as Start time or Impact detected."
            ),
        },
        ["project_path", "incident_iid", "note", "occurred_at"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.delete_incident_timeline_event",
        "Remove an entry from an incident timeline; the incident stays",
        {
            "timeline_event_id": {
                "oneOf": [{"type": "string"}, {"type": "integer"}],
                "description": "Timeline event global ID, from list_incident_timeline_events.",
                "x-enum-from": "gitlab.list_incident_timeline_events",
            }
        },
        ["timeline_event_id"],
        scope="api",
        destructive=True,
    ),
    _cap(
        "gitlab.list_vulnerabilities",
        "List security vulnerabilities found in a project or group",
        {
            **_namespace_props(),
            "states": _enum_list(
                "Only vulnerabilities in these states.", _VULNERABILITY_STATES
            ),
            "severities": _enum_list(
                "Only vulnerabilities with these severities.", _VULNERABILITY_SEVERITIES
            ),
            "report_types": _enum_list(
                "Only findings from these scanners.", _VULNERABILITY_REPORT_TYPES
            ),
            **_cursor_paging(),
        },
        ["namespace_type", "namespace_path"],
    ),
    _cap(
        "gitlab.get_vulnerability",
        "Get one vulnerability with its description, solution, and identifiers",
        {"vulnerability_id": _vulnerability_id()},
        ["vulnerability_id"],
    ),
    _cap(
        "gitlab.set_vulnerability_state",
        "Confirm, resolve, dismiss, or reopen a vulnerability",
        {
            "vulnerability_id": _vulnerability_id(),
            "state": _str(
                "New state.",
                enum=["confirm", "resolve", "dismiss", "revert_to_detected"],
            ),
            "comment": _str("Why the state changed."),
            "dismissal_reason": _str(
                "Why it is dismissed. Only used with dismiss.",
                enum=[
                    "ACCEPTABLE_RISK",
                    "FALSE_POSITIVE",
                    "MITIGATING_CONTROL",
                    "USED_IN_TESTS",
                    "NOT_APPLICABLE",
                ],
            ),
        },
        ["vulnerability_id", "state"],
        scope="api",
        destructive=True,
    ),
]


_EXTENDED = [
    *_REF_CAPABILITIES,
    *_REPOSITORY_CAPABILITIES,
    *_MERGE_REQUEST_CAPABILITIES,
    *_ISSUE_CAPABILITIES,
    *_GROUP_CAPABILITIES,
    *_LABEL_MILESTONE_CAPABILITIES,
    *_PROJECT_CAPABILITIES,
    *_SETTINGS_CAPABILITIES,
    *_CICD_CAPABILITIES,
    *_CONTENT_CAPABILITIES,
    *_ACCOUNT_CAPABILITIES,
    *_COLLABORATION_CAPABILITIES,
    *_PLANNING_CAPABILITIES,
    *_GOVERNANCE_CAPABILITIES,
    *_DELIVERY_CAPABILITIES,
    *_REGISTRY_CAPABILITIES,
    *_PROJECT_EXTRA_CAPABILITIES,
    *_RUNNER_DEPLOY_CAPABILITIES,
    *_REVIEW_EXTRA_CAPABILITIES,
    *_INTEGRATION_EXTRA_CAPABILITIES,
    *_GOVERNANCE_EXTRA_CAPABILITIES,
    *_REPOSITORY_EXTRA_CAPABILITIES,
    *_GRAPHQL_CAPABILITIES,
]
CAPABILITIES.extend(_EXTENDED)
_register_scope_options(_EXTENDED)
