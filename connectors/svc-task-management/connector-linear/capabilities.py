"""Linear connector capability declarations."""


def _team_id_prop():
    return {
        "type": "string",
        "description": "Linear team ID",
        "x-enum-from": "linear.list_teams",
        "x-enum-value-path": "$.teams[*].id",
        "x-enum-label-path": "$.teams[*].name",
    }


def _project_id_prop():
    return {
        "type": "string",
        "description": "Linear project ID",
        "x-enum-from": "linear.list_projects",
        "x-enum-value-path": "$.projects[*].id",
        "x-enum-label-path": "$.projects[*].name",
    }


def _state_id_prop():
    return {
        "type": "string",
        "description": "Linear workflow state ID (per-team). Get one from linear.list_workflow_states.",
        "x-enum-from": "linear.list_workflow_states",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.workflow_states[*].id",
        "x-enum-label-path": "$.workflow_states[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _assignee_id_prop():
    return {
        "type": "string",
        "description": "Linear user ID",
        "x-enum-from": "linear.list_users",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].name",
    }


def _label_id_prop():
    return {
        "type": "string",
        "description": "Linear issue label ID",
        "x-enum-from": "linear.list_labels",
        "x-enum-value-path": "$.labels[*].id",
        "x-enum-label-path": "$.labels[*].name",
    }


def _cycle_id_prop():
    return {
        "type": "string",
        "description": "Linear cycle ID (per-team)",
        "x-enum-from": "linear.list_cycles",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.cycles[*].id",
        "x-enum-label-path": "$.cycles[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _document_id_prop():
    return {
        "type": "string",
        "description": "Linear document ID from linear.list_documents",
        "x-enum-from": "linear.list_documents",
        "x-enum-value-path": "$.documents[*].id",
        "x-enum-label-path": "$.documents[*].title",
    }


def _initiative_id_prop():
    return {
        "type": "string",
        "description": "Linear initiative ID from linear.list_initiatives",
        "x-enum-from": "linear.list_initiatives",
        "x-enum-value-path": "$.initiatives[*].id",
        "x-enum-label-path": "$.initiatives[*].name",
    }


def _project_label_id_prop():
    return {
        "type": "string",
        "description": "Linear project label ID from linear.list_project_labels",
        "x-enum-from": "linear.list_project_labels",
        "x-enum-value-path": "$.project_labels[*].id",
        "x-enum-label-path": "$.project_labels[*].name",
    }


def _project_status_id_prop():
    return {
        "type": "string",
        "description": "Linear project status ID from linear.list_project_statuses",
        "x-enum-from": "linear.list_project_statuses",
        "x-enum-value-path": "$.project_statuses[*].id",
        "x-enum-label-path": "$.project_statuses[*].name",
    }


def _milestone_id_prop():
    return {
        "type": "string",
        "description": "Project milestone ID from linear.list_project_milestones",
        "x-enum-from": "linear.list_project_milestones",
        "x-enum-from-args": {"project_id": "$param:project_id"},
        "x-enum-value-path": "$.milestones[*].id",
        "x-enum-label-path": "$.milestones[*].name",
        "x-enum-depends-on": ["project_id"],
    }


def _str(description):
    return {"type": "string", "description": description}


def _bool(description):
    return {"type": "boolean", "description": description}


def _int(description, minimum=None, maximum=None):
    prop = {"type": "integer", "description": description}
    if minimum is not None:
        prop["minimum"] = minimum
    if maximum is not None:
        prop["maximum"] = maximum
    return prop


def _num(description):
    return {"type": "number", "description": description}


def _enum(description, values):
    return {"type": "string", "enum": list(values), "description": description}


def _page_props(maximum=250, default=50):
    return {
        "first": {
            "type": "integer",
            "minimum": 1,
            "maximum": maximum,
            "default": default,
            "description": "Maximum number of results to return",
        },
        "after": _str("Cursor from page_info.endCursor of a previous call"),
    }


def _issue_ref(description="Issue UUID or identifier such as ENG-123"):
    return _str(description)


def _cap(
    capability_id,
    description,
    properties=None,
    required=None,
    scope="read",
    destructive=None,
):
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "linear",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if scope != "read" if destructive is None else destructive:
        cap["destructive"] = True
    return cap


_PRIORITY_DESCRIPTION = (
    "Priority: 0 none, 1 urgent, 2 high, 3 normal (Medium in Linear), 4 low"
)
_HEALTH_VALUES = ("onTrack", "atRisk", "offTrack")
_WORKFLOW_STATE_TYPES = (
    "triage",
    "backlog",
    "unstarted",
    "started",
    "completed",
    "canceled",
)
_PROJECT_STATUS_TYPES = (
    "backlog",
    "planned",
    "started",
    "paused",
    "completed",
    "canceled",
)
_INITIATIVE_STATUSES = ("Proposed", "Planned", "Active", "Completed", "Canceled")
_ISSUE_RELATION_TYPES = ("blocks", "duplicate", "related", "similar")


_SCOPE_OPTIONS = [
    {
        "scope": "read",
        "label": "Read teams, projects, issues, users, workflow states, labels, cycles, milestones, documents, initiatives, updates, comments, attachments, search, notifications, views, favorites, templates, customers, releases, schedules, triage, Git automation, email intake, links, integrations, agents, quotas",
        "capabilities": [
            "linear.viewer",
            "linear.list_teams",
            "linear.list_projects",
            "linear.get_project",
            "linear.list_issues",
            "linear.get_issue",
            "linear.list_workflow_states",
            "linear.list_labels",
            "linear.list_users",
            "linear.get_user",
            "linear.list_cycles",
            "linear.list_project_milestones",
            "linear.list_documents",
            "linear.list_comments",
            "linear.list_attachments",
            "linear.search_issues",
        ],
        "default": True,
    },
    {
        "scope": "write",
        "label": "Create, update, archive and delete issues, projects, teams, cycles, labels, states, documents, initiatives, comments, reactions, attachments, notifications, views, favorites, templates, emojis, customers, releases, triage, Git automation, email intake, links, integration settings, agent skills",
        "capabilities": [
            "linear.create_project",
            "linear.update_project",
            "linear.archive_project",
            "linear.create_issue",
            "linear.update_issue",
            "linear.archive_issue",
            "linear.create_label",
            "linear.add_label_to_issue",
            "linear.remove_label_from_issue",
            "linear.subscribe_issue",
            "linear.unsubscribe_issue",
            "linear.create_comment",
            "linear.update_comment",
            "linear.delete_comment",
            "linear.create_attachment",
            "linear.delete_attachment",
        ],
        "default": False,
    },
    {
        "scope": "timeSchedule:write",
        "label": "Create, update and delete on-call time schedules",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "admin",
        "label": "Workspace admin: webhooks, audit log, invites, member roles and suspension, workspace settings, CSV export, sessions, integration removal",
        "capabilities": [],
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "linear.viewer",
        "provider": "linear",
        "description": "Authenticated user (verify probe)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "linear.list_teams",
        "provider": "linear",
        "description": "List teams in the workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                },
                "after": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Alias for first",
                },
            },
        },
        "required_scopes": ["read"],
    },
    # Projects
    {
        "capability_id": "linear.list_projects",
        "provider": "linear",
        "description": "List projects, optionally scoped to a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                },
                "after": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.get_project",
        "provider": "linear",
        "description": "Project detail",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": _project_id_prop()},
            "required": ["project_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.create_project",
        "provider": "linear",
        "description": "Create a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "team_ids": {"type": "array", "items": _team_id_prop()},
                "description": {"type": "string"},
                "lead_id": _assignee_id_prop(),
                "state": _str(
                    "Status type such as started or completed; prefer status_id"
                ),
                "target_date": {"type": "string"},
                "status_id": _project_status_id_prop(),
                "start_date": _str("Planned start date, YYYY-MM-DD"),
                "priority": _int(_PRIORITY_DESCRIPTION, 0, 4),
                "label_ids": {"type": "array", "items": _project_label_id_prop()},
                "member_ids": {"type": "array", "items": _assignee_id_prop()},
                "content": _str("Project overview in Markdown"),
                "icon": _str("Project icon name or emoji"),
                "color": _str("Project color as a hex code"),
            },
            "required": ["name", "team_ids"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.update_project",
        "provider": "linear",
        "description": "Update a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "name": {"type": "string"},
                "description": {"type": "string"},
                "state": _str(
                    "Status type such as started or completed; prefer status_id"
                ),
                "lead_id": _assignee_id_prop(),
                "target_date": {"type": "string"},
                "status_id": _project_status_id_prop(),
                "start_date": _str("Planned start date, YYYY-MM-DD"),
                "priority": _int(_PRIORITY_DESCRIPTION, 0, 4),
                "label_ids": {"type": "array", "items": _project_label_id_prop()},
                "member_ids": {"type": "array", "items": _assignee_id_prop()},
                "content": _str("Project overview in Markdown"),
                "icon": _str("Project icon name or emoji"),
                "color": _str("Project color as a hex code"),
            },
            "required": ["project_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.archive_project",
        "provider": "linear",
        "description": "Archive a project. Uses Linear's deprecated projectArchive; prefer delete_project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
            },
            "required": ["project_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # Issues
    {
        "capability_id": "linear.list_issues",
        "provider": "linear",
        "description": "Filter by team_id, project_id, state_id, assignee_id",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "project_id": _project_id_prop(),
                "state_id": _state_id_prop(),
                "assignee_id": _assignee_id_prop(),
                "cycle_id": _cycle_id_prop(),
                "label_id": _label_id_prop(),
                "parent_id": _str("Only sub-issues of this parent issue UUID"),
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "after": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.get_issue",
        "provider": "linear",
        "description": "Detail by UUID or identifier (ENG-123), includes comments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id_or_identifier": {
                    "type": "string",
                    "description": "Issue UUID or identifier (e.g. ENG-123)",
                },
                "issue_id": {
                    "type": "string",
                    "description": "Alias for id_or_identifier",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.list_workflow_states",
        "provider": "linear",
        "description": "Workflow states for a team — source for state_id",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                **_page_props(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Alias for first",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["read"],
    },
    # Labels
    {
        "capability_id": "linear.list_labels",
        "provider": "linear",
        "description": "List labels (workspace-wide or team-scoped)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                **_page_props(),
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.create_label",
        "provider": "linear",
        "description": "Create an issue label",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "team_id": _team_id_prop(),
                "color": {"type": "string"},
                "description": {"type": "string"},
                "parent_id": {
                    **_label_id_prop(),
                    "description": "Label group to nest this label under",
                },
                "is_group": _bool("Create the label as a group for other labels"),
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # Users
    {
        "capability_id": "linear.list_users",
        "provider": "linear",
        "description": "List workspace users (optionally include disabled/archived)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_archived": _bool(
                    "Also return suspended and removed users; by default only active users"
                ),
                "include_disabled": {
                    "type": "boolean",
                    "description": "Alias for include_archived",
                },
                **_page_props(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Alias for first",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.get_user",
        "provider": "linear",
        "description": "Get a user by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _assignee_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    # Cycles / milestones / documents
    {
        "capability_id": "linear.list_cycles",
        "provider": "linear",
        "description": "List cycles for a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                **_page_props(),
            },
            "required": ["team_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.list_project_milestones",
        "provider": "linear",
        "description": "List milestones for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                **_page_props(),
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.list_documents",
        "provider": "linear",
        "description": "List documents (project or workspace)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                **_page_props(),
            },
        },
        "required_scopes": ["read"],
    },
    # Comments
    {
        "capability_id": "linear.list_comments",
        "provider": "linear",
        "description": "List comments on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                **_page_props(),
            },
            "required": ["issue_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.search_issues",
        "provider": "linear",
        "description": "Free-text search across title + description, optional team scope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "term": {"type": "string", "description": "Alias for query"},
                "team_id": _team_id_prop(),
                "after": _str("Cursor from page_info.endCursor of a previous call"),
                "include_archived": _bool("Include archived issues in results"),
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.create_issue",
        "provider": "linear",
        "description": "Create issue: title, description (Markdown), project, assignee, state, priority (0-4), labels, due_date",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "team_id": _team_id_prop(),
                "description": {"type": "string"},
                "project_id": _project_id_prop(),
                "assignee_id": _assignee_id_prop(),
                "state_id": _state_id_prop(),
                "priority": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 4,
                    "description": "0=None, 1=Urgent, 2=High, 3=Medium, 4=Low",
                },
                "label_ids": {"type": "array", "items": _label_id_prop()},
                "due_date": {"type": "string"},
                "parent_id": {"type": "string"},
                "cycle_id": _cycle_id_prop(),
                "estimate": _int("Estimate points, using the team's estimate scale"),
                "project_milestone_id": _milestone_id_prop(),
            },
            "required": ["title", "team_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.update_issue",
        "provider": "linear",
        "description": "Update title/description/state/assignee/project/priority/labels/due_date",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                "title": {"type": "string"},
                "description": {"type": "string"},
                "state_id": _state_id_prop(),
                "assignee_id": _assignee_id_prop(),
                "project_id": _project_id_prop(),
                "priority": {"type": "integer", "minimum": 0, "maximum": 4},
                "label_ids": {"type": "array", "items": _label_id_prop()},
                "due_date": {"type": "string"},
                "team_id": _team_id_prop(),
                "cycle_id": _cycle_id_prop(),
                "parent_id": _str("Parent issue UUID; makes this issue a sub-issue"),
                "estimate": _int("Estimate points, using the team's estimate scale"),
                "project_milestone_id": _milestone_id_prop(),
                "added_label_ids": {
                    "type": "array",
                    "items": _label_id_prop(),
                    "description": "Labels to add without replacing existing ones",
                },
                "removed_label_ids": {
                    "type": "array",
                    "items": _label_id_prop(),
                    "description": "Labels to remove from the issue",
                },
            },
            "required": ["issue_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.archive_issue",
        "provider": "linear",
        "description": "Archive an issue (Linear has no hard delete via the standard write path)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
            },
            "required": ["issue_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.add_label_to_issue",
        "provider": "linear",
        "description": "Attach a label to an issue (additive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                "label_id": _label_id_prop(),
            },
            "required": ["issue_id", "label_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.remove_label_from_issue",
        "provider": "linear",
        "description": "Detach a label from an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                "label_id": _label_id_prop(),
            },
            "required": ["issue_id", "label_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.subscribe_issue",
        "provider": "linear",
        "description": "Subscribe to issue updates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
            },
            "required": ["issue_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.unsubscribe_issue",
        "provider": "linear",
        "description": "Unsubscribe from issue updates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
            },
            "required": ["issue_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.create_comment",
        "provider": "linear",
        "description": "Add a comment (Markdown supported)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                "body": {"type": "string"},
                "parent_id": _str("Comment ID to reply to, from linear.list_comments"),
            },
            "required": ["issue_id", "body"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.update_comment",
        "provider": "linear",
        "description": "Edit a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["comment_id", "body"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.delete_comment",
        "provider": "linear",
        "description": "Delete a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {"type": "string"},
            },
            "required": ["comment_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # Attachments
    {
        "capability_id": "linear.list_attachments",
        "provider": "linear",
        "description": "List attachments on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id": {"type": "string"}, **_page_props()},
            "required": ["issue_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "linear.create_attachment",
        "provider": "linear",
        "description": "Attach a URL+title to an issue (Linear's 'link as attachment' model)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                "url": {"type": "string"},
                "title": {"type": "string"},
                "subtitle": {"type": "string"},
                "icon_url": {"type": "string"},
                "metadata": {"type": "object"},
            },
            "required": ["issue_id", "url", "title"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    {
        "capability_id": "linear.delete_attachment",
        "provider": "linear",
        "description": "Delete an attachment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_id": {"type": "string"},
            },
            "required": ["attachment_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
]
_STATE_REF = _str("Workflow state ID from linear.list_workflow_states")
_CYCLE_REF = _str("Cycle ID from linear.list_cycles")
_COMMENT_REF = _str("Comment ID from linear.list_comments or linear.get_issue")
_RELATION_REF = _str("Issue relation ID from linear.list_issue_relations")
_MEMBERSHIP_REF = _str("Team membership ID from linear.list_team_memberships")
_PROJECT_UPDATE_REF = _str("Project update ID from linear.list_project_updates")
_INITIATIVE_UPDATE_REF = _str(
    "Initiative update ID from linear.list_initiative_updates"
)
_ISSUE_UUIDS = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "maxItems": 50,
    "description": "Issue UUIDs from linear.list_issues; identifiers are not accepted",
}
_BATCH_ISSUE_ITEM = {
    "type": "object",
    "properties": {
        "title": _str("Issue title"),
        "team_id": _team_id_prop(),
        "description": _str("Issue description in Markdown"),
        "project_id": _project_id_prop(),
        "assignee_id": _assignee_id_prop(),
        "state_id": _STATE_REF,
        "priority": _int(_PRIORITY_DESCRIPTION, 0, 4),
        "label_ids": {"type": "array", "items": _label_id_prop()},
        "due_date": _str("Due date, YYYY-MM-DD"),
        "parent_id": _str("Parent issue UUID to create this as a sub-issue"),
        "cycle_id": _CYCLE_REF,
        "estimate": _int("Estimate points, using the team's estimate scale"),
    },
    "required": ["title", "team_id"],
}
_TEAM_PROPS = {
    "name": _str("Team name"),
    "key": _str("Short team key used in issue identifiers, such as ENG"),
    "description": _str("Team description"),
    "timezone": _str("IANA timezone for the team, such as Europe/Copenhagen"),
    "color": _str("Team color as a hex code"),
    "icon": _str("Team icon name"),
    "cycles_enabled": _bool("Turn cycles on for the team"),
    "cycle_duration": _int("Cycle length in weeks", 1, 8),
    "cycle_start_day": _num("Day cycles start, 0 Sunday to 6 Saturday"),
    "triage_enabled": _bool("Turn the triage inbox on for the team"),
    "parent_id": {
        **_team_id_prop(),
        "description": "Parent team ID to nest this team under",
    },
}
_LABEL_PROPS = {
    "name": _str("Label name"),
    "color": _str("Label color as a hex code"),
    "description": _str("Label description"),
    "is_group": _bool("Make the label a group for other labels"),
}
_DOCUMENT_PROPS = {
    "title": _str("Document title"),
    "content": _str("Document body in Markdown"),
    "icon": _str("Document icon name or emoji"),
    "color": _str("Icon color as a hex code"),
    "project_id": _project_id_prop(),
    "issue_id": _issue_ref("Issue UUID to attach the document to"),
}
_INITIATIVE_PROPS = {
    "name": _str("Initiative name"),
    "description": _str("Short initiative summary"),
    "content": _str("Initiative overview in Markdown"),
    "owner_id": _assignee_id_prop(),
    "status": _enum("Initiative status", _INITIATIVE_STATUSES),
    "target_date": _str("Target date, YYYY-MM-DD"),
    "priority": _int(_PRIORITY_DESCRIPTION, 0, 4),
    "color": _str("Initiative color as a hex code"),
    "icon": _str("Initiative icon name or emoji"),
}
_PROJECT_STATUS_PROPS = {
    "name": _str("Status name"),
    "type": _enum("Status category", _PROJECT_STATUS_TYPES),
    "color": _str("Status color as a hex code"),
    "position": _num("Sort position among statuses"),
    "description": _str("Status description"),
    "indefinite": _bool("Projects in this status have no target date"),
}
_MILESTONE_PROPS = {
    "name": _str("Milestone name"),
    "description": _str("Milestone description in Markdown"),
    "target_date": _str("Target date, YYYY-MM-DD"),
    "sort_order": _num("Sort position within the project"),
}
_SEARCH_PROPS = {
    "query": _str("Text to search for"),
    "team_id": _team_id_prop(),
    "include_archived": _bool("Include archived results"),
    **_page_props(100, 25),
}

CAPABILITIES += [
    # Issues
    _cap(
        "linear.unarchive_issue",
        "Restore an archived or trashed issue",
        {"issue_id": _issue_ref()},
        ["issue_id"],
        "write",
    ),
    _cap(
        "linear.delete_issue",
        "Move an issue to the trash (admins can delete permanently)",
        {
            "issue_id": _issue_ref(),
            "permanently_delete": _bool(
                "Skip the 30 day trash period; admins only and cannot be undone"
            ),
        },
        ["issue_id"],
        "write",
    ),
    _cap(
        "linear.batch_create_issues",
        "Create up to 50 issues atomically",
        {
            "issues": {
                "type": "array",
                "items": _BATCH_ISSUE_ITEM,
                "minItems": 1,
                "maxItems": 50,
                "description": "Issues to create; each needs a title and team_id",
            }
        },
        ["issues"],
        "write",
    ),
    _cap(
        "linear.batch_update_issues",
        "Apply the same field changes to up to 50 issues",
        {
            "issue_ids": _ISSUE_UUIDS,
            "state_id": _STATE_REF,
            "assignee_id": _assignee_id_prop(),
            "project_id": _project_id_prop(),
            "cycle_id": _CYCLE_REF,
            "priority": _int(_PRIORITY_DESCRIPTION, 0, 4),
            "estimate": _int("Estimate points, using the team's estimate scale"),
            "due_date": _str("Due date, YYYY-MM-DD"),
            "added_label_ids": {
                "type": "array",
                "items": _label_id_prop(),
                "description": "Labels to add to every issue",
            },
            "removed_label_ids": {
                "type": "array",
                "items": _label_id_prop(),
                "description": "Labels to remove from every issue",
            },
            "project_milestone_id": _str(
                "Milestone ID from linear.list_project_milestones"
            ),
        },
        ["issue_ids"],
        "write",
    ),
    _cap(
        "linear.set_issue_reminder",
        "Schedule a reminder notification for an issue",
        {
            "issue_id": _issue_ref(),
            "reminder_at": _str("When to send the reminder, ISO 8601 date-time"),
        },
        ["issue_id", "reminder_at"],
        "write",
    ),
    _cap(
        "linear.find_issue_by_branch",
        "Find the issue linked to a Git branch name",
        {"branch_name": _str("Git branch name, such as eng-123-fix-login")},
        ["branch_name"],
    ),
    _cap("linear.list_issue_priorities", "List issue priority values and labels"),
    _cap(
        "linear.list_issue_history",
        "List the change history of an issue",
        {"issue_id": _issue_ref(), **_page_props()},
        ["issue_id"],
    ),
    _cap(
        "linear.list_sub_issues",
        "List sub-issues of an issue",
        {"issue_id": _issue_ref(), **_page_props()},
        ["issue_id"],
    ),
    _cap(
        "linear.list_issue_relations",
        "List blocking, duplicate and related links of an issue",
        {
            "issue_id": _issue_ref(),
            "first": _page_props()["first"],
        },
        ["issue_id"],
    ),
    _cap(
        "linear.get_issue_relation",
        "Get an issue relation with its type and both linked issues",
        {"relation_id": _RELATION_REF},
        ["relation_id"],
    ),
    _cap(
        "linear.create_issue_relation",
        "Link two issues as blocking, duplicate, related or similar",
        {
            "issue_id": _issue_ref("Source issue UUID or identifier"),
            "related_issue_id": _issue_ref("Target issue UUID or identifier"),
            "type": _enum(
                "blocks means issue_id blocks related_issue_id", _ISSUE_RELATION_TYPES
            ),
        },
        ["issue_id", "related_issue_id", "type"],
        "write",
    ),
    _cap(
        "linear.update_issue_relation",
        "Change the type or issues of an issue relation",
        {
            "relation_id": _RELATION_REF,
            "type": _enum("New relation type", _ISSUE_RELATION_TYPES),
            "issue_id": _issue_ref("New source issue UUID or identifier"),
            "related_issue_id": _issue_ref("New target issue UUID or identifier"),
        },
        ["relation_id"],
        "write",
    ),
    _cap(
        "linear.delete_issue_relation",
        "Remove a link between two issues",
        {"relation_id": _RELATION_REF},
        ["relation_id"],
        "write",
    ),
    # Comments and reactions
    _cap(
        "linear.get_comment",
        "Get a comment with its reactions",
        {"comment_id": _COMMENT_REF},
        ["comment_id"],
    ),
    _cap(
        "linear.resolve_comment",
        "Mark a comment thread as resolved",
        {
            "comment_id": _str(
                "Root comment ID of the thread, from linear.list_comments"
            ),
            "resolving_comment_id": _str("Reply that resolved the thread, if any"),
        },
        ["comment_id"],
        "write",
    ),
    _cap(
        "linear.unresolve_comment",
        "Reopen a resolved comment thread",
        {
            "comment_id": _str(
                "Root comment ID of the thread, from linear.list_comments"
            )
        },
        ["comment_id"],
        "write",
    ),
    _cap(
        "linear.create_reaction",
        "Add an emoji reaction to an issue, comment or update",
        {
            "emoji": _str("Emoji name such as thumbsup, or the emoji character"),
            "issue_id": _issue_ref("Issue UUID to react to"),
            "comment_id": _COMMENT_REF,
            "project_update_id": _PROJECT_UPDATE_REF,
            "initiative_update_id": _INITIATIVE_UPDATE_REF,
        },
        ["emoji"],
        "write",
    ),
    _cap(
        "linear.delete_reaction",
        "Remove a reaction",
        {"reaction_id": _str("Reaction ID from linear.get_comment")},
        ["reaction_id"],
        "write",
    ),
    # Issue labels
    _cap(
        "linear.get_label",
        "Get an issue label",
        {"label_id": _label_id_prop()},
        ["label_id"],
    ),
    _cap(
        "linear.update_label",
        "Rename, recolor or regroup an issue label",
        {
            "label_id": _label_id_prop(),
            **_LABEL_PROPS,
            "parent_id": {
                **_label_id_prop(),
                "description": "Label group to move this label into",
            },
        },
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.delete_label",
        "Delete an issue label",
        {"label_id": _label_id_prop()},
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.retire_label",
        "Retire a label so it can no longer be applied",
        {"label_id": _label_id_prop()},
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.restore_label",
        "Restore a retired label",
        {"label_id": _label_id_prop()},
        ["label_id"],
        "write",
    ),
    # Workflow states
    _cap(
        "linear.get_workflow_state",
        "Get a workflow state with its type, color, position and team",
        {"state_id": _STATE_REF},
        ["state_id"],
    ),
    _cap(
        "linear.create_workflow_state",
        "Add a workflow state to a team",
        {
            "team_id": _team_id_prop(),
            "name": _str("State name, such as In Review"),
            "type": _enum("State category", _WORKFLOW_STATE_TYPES),
            "color": _str("State color as a hex code"),
            "description": _str("State description"),
            "position": _num("Sort position within its category"),
        },
        ["team_id", "name", "type", "color"],
        "write",
    ),
    _cap(
        "linear.update_workflow_state",
        "Rename, recolor or reorder a workflow state",
        {
            "state_id": _STATE_REF,
            "name": _str("New state name"),
            "color": _str("New color as a hex code"),
            "description": _str("New description"),
            "position": _num("New sort position within its category"),
        },
        ["state_id"],
        "write",
    ),
    _cap(
        "linear.archive_workflow_state",
        "Archive a workflow state with no active issues",
        {"state_id": _STATE_REF},
        ["state_id"],
        "write",
    ),
    # Teams
    _cap(
        "linear.get_team",
        "Get team settings",
        {"team_id": _team_id_prop()},
        ["team_id"],
    ),
    _cap(
        "linear.create_team",
        "Create a team; the caller becomes its owner",
        {
            **_TEAM_PROPS,
            "copy_settings_from_team_id": {
                **_team_id_prop(),
                "description": "Existing team whose settings are copied",
            },
        },
        ["name"],
        "write",
    ),
    _cap(
        "linear.update_team",
        "Update team settings",
        {
            "team_id": _team_id_prop(),
            **_TEAM_PROPS,
            "private": _bool("Make the team private to its members"),
        },
        ["team_id"],
        "write",
    ),
    _cap(
        "linear.delete_team",
        "Archive a team and schedule its data for deletion",
        {"team_id": _team_id_prop()},
        ["team_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_team",
        "Restore an archived team and cancel its deletion",
        {"team_id": _str("Archived team ID")},
        ["team_id"],
        "write",
    ),
    _cap(
        "linear.list_team_memberships",
        "List members of a team",
        {"team_id": _team_id_prop(), **_page_props()},
        ["team_id"],
    ),
    _cap(
        "linear.add_team_member",
        "Add a user to a team",
        {
            "team_id": _team_id_prop(),
            "user_id": _assignee_id_prop(),
        },
        ["team_id", "user_id"],
        "write",
    ),
    _cap(
        "linear.update_team_membership",
        "Move a team membership in the member's sidebar order",
        {
            "membership_id": _MEMBERSHIP_REF,
            "sort_order": _num("Sort position of the team in the user's sidebar"),
        },
        ["membership_id"],
        "write",
    ),
    _cap(
        "linear.remove_team_member",
        "Remove a user from a team",
        {
            "membership_id": _MEMBERSHIP_REF,
            "also_leave_parent_teams": _bool("Also remove the user from parent teams"),
        },
        ["membership_id"],
        "write",
    ),
    # Cycles
    _cap(
        "linear.get_cycle",
        "Get a cycle with its dates, progress and whether it is active, past or future",
        {"cycle_id": _CYCLE_REF},
        ["cycle_id"],
    ),
    _cap(
        "linear.update_cycle",
        "Rename or reschedule a cycle",
        {
            "cycle_id": _CYCLE_REF,
            "name": _str("Cycle name"),
            "description": _str("Cycle description"),
            "starts_at": _str("Start, ISO 8601 date-time"),
            "ends_at": _str("End, ISO 8601 date-time"),
            "completed_at": _str("Completion time, ISO 8601 date-time"),
        },
        ["cycle_id"],
        "write",
    ),
    _cap(
        "linear.archive_cycle",
        "Archive a cycle; its issues are taken out of the cycle first",
        {"cycle_id": _CYCLE_REF},
        ["cycle_id"],
        "write",
    ),
    _cap(
        "linear.shift_cycles",
        "Shift this cycle and all later cycles by a number of days",
        {
            "cycle_id": _CYCLE_REF,
            "days_to_shift": _num("Days to move the cycles; negative moves earlier"),
        },
        ["cycle_id", "days_to_shift"],
        "write",
    ),
    _cap(
        "linear.start_upcoming_cycle",
        "Start the upcoming cycle today and close the current one",
        {"cycle_id": _str("Upcoming cycle ID from linear.list_cycles")},
        ["cycle_id"],
        "write",
    ),
    # Projects
    _cap(
        "linear.delete_project",
        "Move a project to the trash",
        {"project_id": _project_id_prop()},
        ["project_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_project",
        "Restore a trashed or archived project",
        {"project_id": _str("Archived project ID")},
        ["project_id"],
        "write",
    ),
    _cap(
        "linear.add_project_label",
        "Attach an existing project label to a project; other labels stay",
        {"project_id": _project_id_prop(), "label_id": _project_label_id_prop()},
        ["project_id", "label_id"],
        "write",
    ),
    _cap(
        "linear.remove_project_label",
        "Detach a project label from a project; the label itself is kept",
        {"project_id": _project_id_prop(), "label_id": _project_label_id_prop()},
        ["project_id", "label_id"],
        "write",
    ),
    _cap(
        "linear.search_projects",
        "Full-text search across projects",
        _SEARCH_PROPS,
        ["query"],
    ),
    # Project labels
    _cap(
        "linear.list_project_labels",
        "Labels used to group projects, with group parent and retired state",
        _page_props(),
    ),
    _cap(
        "linear.get_project_label",
        "Get a project label with its color, group parent and retired state",
        {"label_id": _project_label_id_prop()},
        ["label_id"],
    ),
    _cap(
        "linear.create_project_label",
        "Create a label that can be attached to projects, optionally inside a group",
        {
            **_LABEL_PROPS,
            "parent_id": {
                **_project_label_id_prop(),
                "description": "Label group to nest this label under",
            },
        },
        ["name"],
        "write",
    ),
    _cap(
        "linear.update_project_label",
        "Rename, recolor or regroup a project label",
        {
            "label_id": _project_label_id_prop(),
            **_LABEL_PROPS,
            "parent_id": {
                **_project_label_id_prop(),
                "description": "Label group to move this label into",
            },
        },
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.delete_project_label",
        "Delete a project label from the workspace, not just from one project",
        {"label_id": _project_label_id_prop()},
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.retire_project_label",
        "Retire a project label so it can no longer be applied",
        {"label_id": _project_label_id_prop()},
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.restore_project_label",
        "Restore a retired project label",
        {"label_id": _project_label_id_prop()},
        ["label_id"],
        "write",
    ),
    # Project milestones
    _cap(
        "linear.get_project_milestone",
        "Get a project milestone with its target date, progress and status",
        {"project_id": _project_id_prop(), "milestone_id": _milestone_id_prop()},
        ["milestone_id"],
    ),
    _cap(
        "linear.create_project_milestone",
        "Add a milestone to a project",
        {"project_id": _project_id_prop(), **_MILESTONE_PROPS},
        ["project_id", "name"],
        "write",
    ),
    _cap(
        "linear.update_project_milestone",
        "Update or move a project milestone",
        {
            "project_id": _project_id_prop(),
            "milestone_id": _milestone_id_prop(),
            **_MILESTONE_PROPS,
        },
        ["milestone_id"],
        "write",
    ),
    _cap(
        "linear.delete_project_milestone",
        "Delete a project milestone; its issues stay in the project",
        {"project_id": _project_id_prop(), "milestone_id": _milestone_id_prop()},
        ["milestone_id"],
        "write",
    ),
    # Project updates
    _cap(
        "linear.list_project_updates",
        "List project status updates, optionally for one project",
        {"project_id": _project_id_prop(), **_page_props(100, 25)},
    ),
    _cap(
        "linear.get_project_update",
        "Get a project status update",
        {"update_id": _PROJECT_UPDATE_REF},
        ["update_id"],
    ),
    _cap(
        "linear.create_project_update",
        "Post a status update on a project",
        {
            "project_id": _project_id_prop(),
            "body": _str("Update text in Markdown"),
            "health": _enum("Project health", _HEALTH_VALUES),
        },
        ["project_id", "body"],
        "write",
    ),
    _cap(
        "linear.update_project_update",
        "Edit a project status update",
        {
            "update_id": _PROJECT_UPDATE_REF,
            "body": _str("New update text in Markdown"),
            "health": _enum("Project health", _HEALTH_VALUES),
        },
        ["update_id"],
        "write",
    ),
    _cap(
        "linear.archive_project_update",
        "Archive a project status update",
        {"update_id": _PROJECT_UPDATE_REF},
        ["update_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_project_update",
        "Restore an archived project status update",
        {"update_id": _PROJECT_UPDATE_REF},
        ["update_id"],
        "write",
    ),
    # Project relations
    _cap(
        "linear.list_project_relations",
        "List project dependencies, optionally for one project",
        {"project_id": _project_id_prop(), **_page_props()},
    ),
    _cap(
        "linear.delete_project_relation",
        "Remove a dependency between projects",
        {"relation_id": _str("Project relation ID from linear.list_project_relations")},
        ["relation_id"],
        "write",
    ),
    # Project statuses
    _cap(
        "linear.list_project_statuses",
        "Workspace project statuses with type and order; source for status_id",
        _page_props(),
    ),
    _cap(
        "linear.get_project_status",
        "Get a project status with its type, color and position",
        {"status_id": _project_status_id_prop()},
        ["status_id"],
    ),
    _cap(
        "linear.create_project_status",
        "Create a custom project status",
        _PROJECT_STATUS_PROPS,
        ["name", "type", "color", "position"],
        "write",
    ),
    _cap(
        "linear.update_project_status",
        "Rename, recolor, reorder or retype a project status",
        {"status_id": _project_status_id_prop(), **_PROJECT_STATUS_PROPS},
        ["status_id"],
        "write",
    ),
    _cap(
        "linear.archive_project_status",
        "Archive a project status with no active projects",
        {"status_id": _project_status_id_prop()},
        ["status_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_project_status",
        "Restore an archived project status",
        {"status_id": _str("Archived project status ID")},
        ["status_id"],
        "write",
    ),
    # Documents
    _cap(
        "linear.get_document",
        "Get a document with its Markdown content",
        {"document_id": _document_id_prop()},
        ["document_id"],
    ),
    _cap(
        "linear.create_document",
        "Create a document, optionally inside a project or on an issue",
        _DOCUMENT_PROPS,
        ["title"],
        "write",
    ),
    _cap(
        "linear.update_document",
        "Edit a document's title, content, icon, project or issue",
        {"document_id": _document_id_prop(), **_DOCUMENT_PROPS},
        ["document_id"],
        "write",
    ),
    _cap(
        "linear.delete_document",
        "Move a document to the trash",
        {"document_id": _document_id_prop()},
        ["document_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_document",
        "Restore a trashed document",
        {"document_id": _str("Trashed document ID")},
        ["document_id"],
        "write",
    ),
    _cap(
        "linear.search_documents",
        "Full-text search across documents",
        _SEARCH_PROPS,
        ["query"],
    ),
    # Initiatives
    _cap(
        "linear.list_initiatives",
        "List initiatives, optionally by status",
        {
            "status": _enum("Only initiatives in this status", _INITIATIVE_STATUSES),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_initiative",
        "Get an initiative with its status, health, owner and target date",
        {"initiative_id": _initiative_id_prop()},
        ["initiative_id"],
    ),
    _cap(
        "linear.create_initiative",
        "Create an initiative to group projects toward a goal",
        _INITIATIVE_PROPS,
        ["name"],
        "write",
    ),
    _cap(
        "linear.update_initiative",
        "Change an initiative's name, owner, status, dates or content",
        {"initiative_id": _initiative_id_prop(), **_INITIATIVE_PROPS},
        ["initiative_id"],
        "write",
    ),
    _cap(
        "linear.archive_initiative",
        "Archive an initiative; restore it with unarchive_initiative",
        {"initiative_id": _initiative_id_prop()},
        ["initiative_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_initiative",
        "Restore an archived initiative",
        {"initiative_id": _str("Archived initiative ID")},
        ["initiative_id"],
        "write",
    ),
    _cap(
        "linear.delete_initiative",
        "Move an initiative to the trash",
        {"initiative_id": _initiative_id_prop()},
        ["initiative_id"],
        "write",
    ),
    _cap(
        "linear.list_initiative_projects",
        "Projects linked to an initiative, with status, lead and dates",
        {"initiative_id": _initiative_id_prop(), **_page_props()},
        ["initiative_id"],
    ),
    _cap(
        "linear.add_project_to_initiative",
        "Link a project to an initiative so it counts toward it",
        {"initiative_id": _initiative_id_prop(), "project_id": _project_id_prop()},
        ["initiative_id", "project_id"],
        "write",
    ),
    _cap(
        "linear.remove_project_from_initiative",
        "Unlink a project from an initiative; both stay otherwise unchanged",
        {"initiative_id": _initiative_id_prop(), "project_id": _project_id_prop()},
        ["initiative_id", "project_id"],
        "write",
    ),
    # Initiative updates
    _cap(
        "linear.list_initiative_updates",
        "List initiative status updates, optionally for one initiative",
        {"initiative_id": _initiative_id_prop(), **_page_props(100, 25)},
    ),
    _cap(
        "linear.get_initiative_update",
        "Get an initiative status update",
        {"update_id": _INITIATIVE_UPDATE_REF},
        ["update_id"],
    ),
    _cap(
        "linear.create_initiative_update",
        "Post a status update on an initiative",
        {
            "initiative_id": _initiative_id_prop(),
            "body": _str("Update text in Markdown"),
            "health": _enum("Initiative health", _HEALTH_VALUES),
        },
        ["initiative_id", "body"],
        "write",
    ),
    _cap(
        "linear.update_initiative_update",
        "Edit an initiative status update",
        {
            "update_id": _INITIATIVE_UPDATE_REF,
            "body": _str("New update text in Markdown"),
            "health": _enum("Initiative health", _HEALTH_VALUES),
        },
        ["update_id"],
        "write",
    ),
    _cap(
        "linear.archive_initiative_update",
        "Archive an initiative status update",
        {"update_id": _INITIATIVE_UPDATE_REF},
        ["update_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_initiative_update",
        "Restore an archived initiative status update",
        {"update_id": _INITIATIVE_UPDATE_REF},
        ["update_id"],
        "write",
    ),
    # Attachments
    _cap(
        "linear.get_attachment",
        "Get an attachment with its URL, source type, metadata and issue",
        {"attachment_id": _str("Attachment ID from linear.list_attachments")},
        ["attachment_id"],
    ),
    _cap(
        "linear.update_attachment",
        "Edit an attachment's title, subtitle, icon or metadata",
        {
            "attachment_id": _str("Attachment ID from linear.list_attachments"),
            "title": _str("Attachment title"),
            "subtitle": _str("Attachment subtitle"),
            "icon_url": _str("URL of an icon image for the attachment"),
            "metadata": {
                "type": "object",
                "description": "Custom key value metadata stored on the attachment",
            },
        },
        ["attachment_id", "title"],
        "write",
    ),
    _cap(
        "linear.list_attachments_for_url",
        "Find attachments that point at a URL",
        {"url": _str("Exact URL the attachments link to"), **_page_props()},
        ["url"],
    ),
    _cap(
        "linear.link_url_to_issue",
        "Link a URL to an issue, unfurled by a matching integration",
        {
            "issue_id": _issue_ref(),
            "url": _str("URL to link, such as a GitHub PR or Slack message"),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "url"],
        "write",
    ),
    # Workspace
    _cap("linear.get_organization", "Get workspace details and settings"),
    _cap(
        "linear.get_rate_limit_status",
        "Show remaining API rate limit for this credential",
    ),
    _cap(
        "linear.semantic_search",
        "Natural language search across issues, projects, initiatives, documents",
        {
            "query": _str("What to search for, in plain language"),
            "types": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["issue", "project", "initiative", "document"],
                },
                "description": "Limit results to these entity types",
            },
            "max_results": _int("Maximum number of results", 1, 100),
            "include_archived": _bool("Include archived entities"),
        },
        ["query"],
    ),
]


def _custom_view_id_prop():
    return {
        "type": "string",
        "description": "Custom view ID from linear.list_custom_views",
        "x-enum-from": "linear.list_custom_views",
        "x-enum-value-path": "$.custom_views[*].id",
        "x-enum-label-path": "$.custom_views[*].name",
    }


def _initiative_label_id_prop():
    return {
        "type": "string",
        "description": "Initiative label ID from linear.list_initiative_labels",
        "x-enum-from": "linear.list_initiative_labels",
        "x-enum-value-path": "$.initiative_labels[*].id",
        "x-enum-label-path": "$.initiative_labels[*].name",
    }


def _template_id_prop():
    return {
        "type": "string",
        "description": "Template ID from linear.list_templates",
        "x-enum-from": "linear.list_templates",
        "x-enum-value-path": "$.templates[*].id",
        "x-enum-label-path": "$.templates[*].name",
    }


def _webhook_id_prop():
    return {
        "type": "string",
        "description": "Webhook ID from linear.list_webhooks",
        "x-enum-from": "linear.list_webhooks",
        "x-enum-value-path": "$.webhooks[*].id",
        "x-enum-label-path": "$.webhooks[*].label",
    }


def _datetime(description):
    return {"type": "string", "format": "date-time", "description": description}


def _filter_object(description):
    return {"type": "object", "description": description}


_NOTIFICATION_REF = _str("Notification ID from linear.list_notifications")
_SUBSCRIPTION_REF = _str(
    "Notification subscription ID from linear.list_notification_subscriptions"
)
_FAVORITE_REF = _str("Favorite ID from linear.list_favorites")
_EMOJI_REF = _str("Custom emoji ID from linear.list_emojis")
_INITIATIVE_RELATION_REF = _str(
    "Initiative relation ID from linear.list_initiative_relations"
)
_INVITE_REF = _str("Invite ID from linear.list_organization_invites")
_TEMPLATE_TYPES = ("issue", "project", "document")
_USER_ROLES = ("admin", "user", "guest")
_EXTERNAL_SYNC_SERVICES = ("github", "jira", "slack")
_CONTEXT_VIEW_TYPES = (
    "activeCycle",
    "activeIssues",
    "backlog",
    "triage",
    "upcomingCycle",
)
_NOTIFICATION_TARGET_PROPS = {
    "notification_id": _NOTIFICATION_REF,
    "issue_id": _issue_ref("Issue UUID whose notifications to act on"),
    "project_id": _project_id_prop(),
    "initiative_id": _initiative_id_prop(),
    "project_update_id": _PROJECT_UPDATE_REF,
    "initiative_update_id": _INITIATIVE_UPDATE_REF,
}
_CUSTOM_VIEW_PROPS = {
    "name": _str("View name"),
    "description": _str("View description"),
    "icon": _str("View icon name or emoji"),
    "color": _str("Icon color as a hex code"),
    "team_id": _team_id_prop(),
    "project_id": _project_id_prop(),
    "initiative_id": _initiative_id_prop(),
    "owner_id": _assignee_id_prop(),
    "shared": _bool("Share the view with the whole workspace"),
    "filter_data": _filter_object("Linear IssueFilter object that picks the issues"),
    "project_filter_data": _filter_object(
        "Linear ProjectFilter object for a project view"
    ),
}
_FAVORITE_TARGET_PROPS = {
    "issue_id": _issue_ref("Issue UUID to favorite"),
    "project_id": _project_id_prop(),
    "cycle_id": _CYCLE_REF,
    "custom_view_id": _custom_view_id_prop(),
    "document_id": _document_id_prop(),
    "label_id": _label_id_prop(),
    "project_label_id": _project_label_id_prop(),
    "user_id": _assignee_id_prop(),
    "folder_name": _str("Name of a new sidebar folder to create instead of a link"),
}
_TEMPLATE_PROPS = {
    "name": _str("Template name"),
    "description": _str("Template description"),
    "team_id": _team_id_prop(),
    "template_data": _filter_object(
        "Pre-filled fields for the entity, such as title, description and labelIds"
    ),
    "icon": _str("Template icon name or emoji"),
    "color": _str("Icon color as a hex code"),
    "sort_order": _num("Sort position among templates"),
}
_INITIATIVE_LABEL_PROPS = {
    "name": _str("Label name"),
    "color": _str("Label color as a hex code"),
    "description": _str("Label description"),
    "is_group": _bool("Make the label a group for other labels"),
    "parent_id": {
        **_initiative_label_id_prop(),
        "description": "Parent label group ID from linear.list_initiative_labels",
    },
}
_WEBHOOK_RESOURCE_TYPES = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "description": "Resource types to deliver, such as Issue, Comment or Project",
}

CAPABILITIES += [
    # Notifications
    _cap(
        "linear.list_notifications",
        "List the viewer's notifications, newest first",
        {
            "type": _str("Only this notification type, such as issueAssignedToYou"),
            "include_archived": _bool("Include archived notifications"),
            **_page_props(100, 50),
        },
    ),
    _cap(
        "linear.list_inbox_notifications",
        "List notifications as shown in the viewer's inbox",
        {
            "unread_only": _bool("Return only unread notifications"),
            **_page_props(100, 50),
        },
    ),
    _cap(
        "linear.get_notification",
        "Get a notification with its type, read state and linked entity",
        {"notification_id": _NOTIFICATION_REF},
        ["notification_id"],
    ),
    _cap(
        "linear.update_notification",
        "Mark one notification read or snooze it",
        {
            "notification_id": _NOTIFICATION_REF,
            "read_at": _datetime("Time the notification was read, ISO 8601"),
            "snoozed_until_at": _datetime("Snooze until this time, ISO 8601"),
        },
        ["notification_id"],
        "write",
    ),
    _cap(
        "linear.archive_notification",
        "Archive a notification out of the inbox; undo with unarchive_notification",
        {"notification_id": _NOTIFICATION_REF},
        ["notification_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_notification",
        "Restore an archived notification",
        {"notification_id": _NOTIFICATION_REF},
        ["notification_id"],
        "write",
    ),
    _cap(
        "linear.archive_notifications",
        "Archive all notifications for one issue, project, initiative or update",
        dict(_NOTIFICATION_TARGET_PROPS),
        None,
        "write",
    ),
    _cap(
        "linear.mark_notifications_read",
        "Mark all notifications for one entity as read",
        {
            **_NOTIFICATION_TARGET_PROPS,
            "read_at": _datetime("Read time, ISO 8601; defaults to now"),
        },
        None,
        "write",
    ),
    _cap(
        "linear.mark_notifications_unread",
        "Mark all notifications for one entity as unread",
        dict(_NOTIFICATION_TARGET_PROPS),
        None,
        "write",
    ),
    _cap(
        "linear.snooze_notifications",
        "Snooze all notifications for one entity until a time",
        {
            **_NOTIFICATION_TARGET_PROPS,
            "snoozed_until_at": _datetime("Snooze until this time, ISO 8601"),
        },
        ["snoozed_until_at"],
        "write",
    ),
    _cap(
        "linear.unsnooze_notifications",
        "Wake all snoozed notifications for one entity now",
        dict(_NOTIFICATION_TARGET_PROPS),
        None,
        "write",
    ),
    # Notification subscriptions
    _cap(
        "linear.list_notification_subscriptions",
        "List what the viewer is subscribed to for notifications",
        {
            "include_archived": _bool("Include archived subscriptions"),
            **_page_props(100, 50),
        },
    ),
    _cap(
        "linear.get_notification_subscription",
        "Get what a notification subscription follows, such as a team, project or label",
        {"subscription_id": _SUBSCRIPTION_REF},
        ["subscription_id"],
    ),
    _cap(
        "linear.create_notification_subscription",
        "Subscribe to notifications for a team, project, cycle, label, view or more",
        {
            "team_id": _team_id_prop(),
            "project_id": _project_id_prop(),
            "cycle_id": _CYCLE_REF,
            "label_id": _label_id_prop(),
            "custom_view_id": _custom_view_id_prop(),
            "initiative_id": _initiative_id_prop(),
            "user_id": _assignee_id_prop(),
            "context_view_type": _enum(
                "Team view to follow, used with team_id", _CONTEXT_VIEW_TYPES
            ),
            "notification_subscription_types": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Event types to deliver; omit for Linear's default set",
            },
            "active": _bool("Deliver notifications from this subscription"),
            "include_sub_initiative_updates": _bool(
                "Also notify on updates of sub-initiatives"
            ),
        },
        None,
        "write",
    ),
    _cap(
        "linear.update_notification_subscription",
        "Pause, resume or change event types of a notification subscription",
        {
            "subscription_id": _SUBSCRIPTION_REF,
            "active": _bool("Deliver notifications from this subscription"),
            "notification_subscription_types": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Event types to deliver, replacing the current set",
            },
            "include_sub_initiative_updates": _bool(
                "Also notify on updates of sub-initiatives"
            ),
        },
        ["subscription_id"],
        "write",
    ),
    # Custom views
    _cap(
        "linear.list_custom_views",
        "List saved custom views",
        {
            "team_id": _team_id_prop(),
            "shared": _bool("Only shared views, or only personal views when false"),
            "include_archived": _bool("Include archived views"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_custom_view",
        "Get a custom view and its filters",
        {"view_id": _custom_view_id_prop()},
        ["view_id"],
    ),
    _cap(
        "linear.list_custom_view_issues",
        "List the issues a custom view matches",
        {"view_id": _custom_view_id_prop(), **_page_props()},
        ["view_id"],
    ),
    _cap(
        "linear.custom_view_has_subscribers",
        "Check whether anyone is subscribed to a custom view",
        {"view_id": _custom_view_id_prop()},
        ["view_id"],
    ),
    _cap(
        "linear.create_custom_view",
        "Save a custom view of issues or projects",
        dict(_CUSTOM_VIEW_PROPS),
        ["name"],
        "write",
    ),
    _cap(
        "linear.update_custom_view",
        "Edit a custom view",
        {
            "view_id": _custom_view_id_prop(),
            **{
                k: v
                for k, v in _CUSTOM_VIEW_PROPS.items()
                if k not in ("project_id", "initiative_id")
            },
        },
        ["view_id"],
        "write",
    ),
    _cap(
        "linear.delete_custom_view",
        "Delete a saved custom view for everyone it is shared with",
        {"view_id": _custom_view_id_prop()},
        ["view_id"],
        "write",
    ),
    # Favorites
    _cap(
        "linear.list_favorites",
        "List the viewer's sidebar favorites",
        _page_props(),
    ),
    _cap(
        "linear.get_favorite",
        "Get a favorite and its children",
        {"favorite_id": _FAVORITE_REF},
        ["favorite_id"],
    ),
    _cap(
        "linear.create_favorite",
        "Add an issue, project, view or other entity to the sidebar favorites",
        {
            **_FAVORITE_TARGET_PROPS,
            "parent_id": _str("Favorite folder ID from linear.list_favorites"),
            "sort_order": _num("Sort position among favorites"),
        },
        None,
        "write",
    ),
    _cap(
        "linear.update_favorite",
        "Rename a favorite folder or move a favorite",
        {
            "favorite_id": _FAVORITE_REF,
            "folder_name": _str("New folder name, for folder favorites"),
            "parent_id": _str("Favorite folder ID from linear.list_favorites"),
            "sort_order": _num("Sort position among favorites"),
        },
        ["favorite_id"],
        "write",
    ),
    _cap(
        "linear.delete_favorite",
        "Remove a favorite from the sidebar",
        {"favorite_id": _FAVORITE_REF},
        ["favorite_id"],
        "write",
    ),
    # Templates
    _cap(
        "linear.list_templates",
        "List issue, project and document templates",
        {
            "type": _enum("Only templates of this type", _TEMPLATE_TYPES),
            "team_id": _team_id_prop(),
        },
    ),
    _cap(
        "linear.get_template",
        "Get a template and its pre-filled data",
        {"template_id": _template_id_prop()},
        ["template_id"],
    ),
    _cap(
        "linear.create_template",
        "Create an issue, project or document template",
        {"type": _enum("Template type", _TEMPLATE_TYPES), **_TEMPLATE_PROPS},
        ["type", "name", "template_data"],
        "write",
    ),
    _cap(
        "linear.update_template",
        "Edit a template",
        {"template_id": _template_id_prop(), **_TEMPLATE_PROPS},
        ["template_id"],
        "write",
    ),
    _cap(
        "linear.delete_template",
        "Delete an issue, project or document template",
        {"template_id": _template_id_prop()},
        ["template_id"],
        "write",
    ),
    # Emojis
    _cap(
        "linear.list_emojis",
        "List the workspace's custom emojis",
        {"name": _str("Only emojis with this exact name"), **_page_props()},
    ),
    _cap(
        "linear.get_emoji",
        "Get a custom emoji",
        {"emoji_id": _EMOJI_REF},
        ["emoji_id"],
    ),
    _cap(
        "linear.create_emoji",
        "Add a custom emoji from an image URL",
        {
            "name": _str("Emoji short name, used as :name:"),
            "url": _str("Public URL of the emoji image"),
        },
        ["name", "url"],
        "write",
    ),
    _cap(
        "linear.delete_emoji",
        "Delete a custom emoji",
        {"emoji_id": _EMOJI_REF},
        ["emoji_id"],
        "write",
    ),
    # Initiative labels
    _cap(
        "linear.list_initiative_labels",
        "Labels used to group initiatives, with group parent and retired state",
        {
            "include_archived": _bool("Include archived labels"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_initiative_label",
        "Get an initiative label with its color, group parent and retired state",
        {"label_id": _initiative_label_id_prop()},
        ["label_id"],
    ),
    _cap(
        "linear.create_initiative_label",
        "Create a label that can be attached to initiatives, optionally in a group",
        dict(_INITIATIVE_LABEL_PROPS),
        ["name"],
        "write",
    ),
    _cap(
        "linear.update_initiative_label",
        "Edit an initiative label",
        {"label_id": _initiative_label_id_prop(), **_INITIATIVE_LABEL_PROPS},
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.delete_initiative_label",
        "Delete an initiative label from the workspace, not just from one initiative",
        {"label_id": _initiative_label_id_prop()},
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.retire_initiative_label",
        "Retire an initiative label so it cannot be applied",
        {"label_id": _initiative_label_id_prop()},
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.restore_initiative_label",
        "Restore a retired initiative label",
        {"label_id": _initiative_label_id_prop()},
        ["label_id"],
        "write",
    ),
    _cap(
        "linear.add_initiative_label",
        "Apply a label to an initiative",
        {
            "initiative_id": _initiative_id_prop(),
            "label_id": _initiative_label_id_prop(),
        },
        ["initiative_id", "label_id"],
        "write",
    ),
    _cap(
        "linear.remove_initiative_label",
        "Detach a label from an initiative; the label itself is kept",
        {
            "initiative_id": _initiative_id_prop(),
            "label_id": _initiative_label_id_prop(),
        },
        ["initiative_id", "label_id"],
        "write",
    ),
    # Initiative relations
    _cap(
        "linear.list_initiative_relations",
        "List parent and child links between initiatives",
        {
            "include_archived": _bool("Include archived relations"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_initiative_relation",
        "Get a dependency between two initiatives and who created it",
        {"relation_id": _INITIATIVE_RELATION_REF},
        ["relation_id"],
    ),
    _cap(
        "linear.create_initiative_relation",
        "Nest one initiative under another",
        {
            "initiative_id": {
                **_initiative_id_prop(),
                "description": "Parent initiative ID from linear.list_initiatives",
            },
            "related_initiative_id": {
                **_initiative_id_prop(),
                "description": "Child initiative ID from linear.list_initiatives",
            },
            "sort_order": _num("Sort position among the parent's children"),
        },
        ["initiative_id", "related_initiative_id"],
        "write",
    ),
    _cap(
        "linear.update_initiative_relation",
        "Reorder a child initiative under its parent",
        {
            "relation_id": _INITIATIVE_RELATION_REF,
            "sort_order": _num("Sort position among the parent's children"),
        },
        ["relation_id", "sort_order"],
        "write",
    ),
    _cap(
        "linear.delete_initiative_relation",
        "Unlink a child initiative from its parent",
        {"relation_id": _INITIATIVE_RELATION_REF},
        ["relation_id"],
        "write",
    ),
    # Initiative extras
    _cap(
        "linear.get_initiative_project_link",
        "Get the link between an initiative and one of its projects, with sort order",
        {"link_id": _str("Link ID from linear.add_project_to_initiative")},
        ["link_id"],
    ),
    _cap(
        "linear.reorder_initiative_project",
        "Change where a project sorts inside an initiative",
        {
            "link_id": _str("Link ID from linear.add_project_to_initiative"),
            "sort_order": _num("New sort position"),
        },
        ["link_id", "sort_order"],
        "write",
    ),
    _cap(
        "linear.remind_initiative_update",
        "Send a reminder to post an initiative update",
        {
            "initiative_id": _initiative_id_prop(),
            "user_id": {
                **_assignee_id_prop(),
                "description": "User to remind; defaults to the initiative owner",
            },
        },
        ["initiative_id"],
        "write",
    ),
    _cap(
        "linear.remind_project_update",
        "Send a reminder to post a project update",
        {
            "project_id": _project_id_prop(),
            "user_id": {
                **_assignee_id_prop(),
                "description": "User to remind; defaults to the project lead",
            },
        },
        ["project_id"],
        "write",
    ),
    # Issue extras
    _cap(
        "linear.share_issue",
        "Share an issue with a user who cannot otherwise see it",
        {"issue_id": _issue_ref(), "user_id": _assignee_id_prop()},
        ["issue_id", "user_id"],
        "write",
    ),
    _cap(
        "linear.unshare_issue",
        "Stop sharing an issue with a user",
        {"issue_id": _issue_ref(), "user_id": _assignee_id_prop()},
        ["issue_id", "user_id"],
        "write",
    ),
    _cap(
        "linear.disable_issue_sync",
        "Stop syncing an issue with the external item behind an attachment",
        {"attachment_id": _str("Synced attachment ID from linear.list_attachments")},
        ["attachment_id"],
        "write",
    ),
    _cap(
        "linear.disable_project_sync",
        "Stop syncing a project with GitHub, Jira or Slack",
        {
            "project_id": _project_id_prop(),
            "sync_source": _enum(
                "Service to stop syncing with", _EXTERNAL_SYNC_SERVICES
            ),
        },
        ["project_id", "sync_source"],
        "write",
    ),
    _cap(
        "linear.find_issues_by_figma_file",
        "Find issues linked to a Figma file",
        {
            "file_key": _str("Figma file key from the figma.com/file/<key> URL"),
            **_page_props(),
        },
        ["file_key"],
    ),
    # Comments (workspace)
    _cap(
        "linear.list_all_comments",
        "List comments across the workspace, filtered by author or parent entity",
        {
            "user_id": _assignee_id_prop(),
            "issue_id": _issue_ref("Only comments on this issue UUID"),
            "project_update_id": _PROJECT_UPDATE_REF,
            "initiative_update_id": _INITIATIVE_UPDATE_REF,
            "document_id": _document_id_prop(),
            "body_contains": _str("Only comments whose text contains this"),
            "include_archived": _bool("Include archived comments"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.create_update_comment",
        "Comment on a project update or an initiative update",
        {
            "project_update_id": _PROJECT_UPDATE_REF,
            "initiative_update_id": _INITIATIVE_UPDATE_REF,
            "body": _str("Comment text in Markdown"),
            "parent_id": _str("Comment ID to reply to, from linear.list_all_comments"),
        },
        ["body"],
        "write",
    ),
    _cap(
        "linear.create_document_comment",
        "Add a comment, or a reply with parent_id, to a document",
        {
            "document_id": _document_id_prop(),
            "body": _str("Comment text in Markdown"),
            "parent_id": _str("Comment ID to reply to, from linear.list_all_comments"),
            "quoted_text": _str("Document text the comment refers to"),
        },
        ["document_id", "body"],
        "write",
    ),
    # Teams (extra)
    _cap(
        "linear.list_administrable_teams",
        "List teams whose settings the viewer can change",
        _page_props(),
    ),
    _cap(
        "linear.delete_team_cycles",
        "Delete all cycles of a team and turn cycles off",
        {"team_id": _team_id_prop()},
        ["team_id"],
        "write",
    ),
    # Documents (extra)
    _cap(
        "linear.get_document_history",
        "Get the content history snapshots of a document",
        {"document_id": _document_id_prop()},
        ["document_id"],
    ),
    # User settings
    _cap(
        "linear.get_user_settings",
        "Get the viewer's notification and email preferences",
    ),
    _cap(
        "linear.update_user_settings",
        "Change the viewer's email subscription preferences",
        {
            "subscribed_to_changelog": _bool("Receive changelog emails"),
            "subscribed_to_dpa": _bool("Receive DPA update emails"),
            "subscribed_to_invite_accepted": _bool(
                "Receive an email when an invite is accepted"
            ),
            "subscribed_to_privacy_legal_updates": _bool(
                "Receive privacy and legal update emails"
            ),
        },
        None,
        "write",
    ),
    _cap(
        "linear.update_user",
        "Update a user's profile; changing other users needs admin rights",
        {
            "user_id": _assignee_id_prop(),
            "name": _str("Full name"),
            "display_name": _str("Display name shown in mentions"),
            "description": _str("Short bio"),
            "title": _str("Job title"),
            "timezone": _str("IANA timezone, such as Europe/Copenhagen"),
            "status_emoji": _str("Status emoji"),
            "status_label": _str("Status text"),
            "status_until_at": _datetime("When the status clears, ISO 8601"),
            "avatar_url": _str("Public URL of an avatar image"),
        },
        ["user_id"],
        "write",
    ),
    # Webhooks
    _cap(
        "linear.list_webhooks",
        "Webhooks with their URL, resource types, teams and enabled state",
        {"include_archived": _bool("Include archived webhooks"), **_page_props()},
        None,
        "admin",
        False,
    ),
    _cap(
        "linear.get_webhook",
        "Get a webhook and its recent delivery failures",
        {"webhook_id": _webhook_id_prop()},
        ["webhook_id"],
        "admin",
        False,
    ),
    _cap(
        "linear.create_webhook",
        "Create a webhook for one team or all public teams",
        {
            "url": _str("HTTPS URL that receives the webhook POSTs"),
            "resource_types": _WEBHOOK_RESOURCE_TYPES,
            "team_id": _team_id_prop(),
            "all_public_teams": _bool("Deliver events from every public team"),
            "label": _str("Label shown in Linear settings"),
            "enabled": _bool("Start delivering right away; defaults to true"),
            "secret": _str("Signing secret you choose for Linear-Signature checks"),
        },
        ["url", "resource_types"],
        "admin",
    ),
    _cap(
        "linear.update_webhook",
        "Edit a webhook's URL, events, label, secret or enabled state",
        {
            "webhook_id": _webhook_id_prop(),
            "url": _str("HTTPS URL that receives the webhook POSTs"),
            "resource_types": {
                **_WEBHOOK_RESOURCE_TYPES,
                "description": "Resource types to deliver, replacing the current set",
            },
            "label": _str("Label shown in Linear settings"),
            "enabled": _bool("Deliver events"),
            "secret": _str("New signing secret you choose"),
        },
        ["webhook_id"],
        "admin",
    ),
    _cap(
        "linear.delete_webhook",
        "Delete a webhook so Linear stops sending events to its URL",
        {"webhook_id": _webhook_id_prop()},
        ["webhook_id"],
        "admin",
    ),
    # Audit log
    _cap(
        "linear.list_audit_entries",
        "List workspace audit log entries, newest first",
        {
            "type": _str("Only this entry type, from linear.list_audit_entry_types"),
            "actor_id": _assignee_id_prop(),
            "created_after": _datetime("Only entries created after this time"),
            "created_before": _datetime("Only entries created before this time"),
            **_page_props(),
        },
        None,
        "admin",
        False,
    ),
    _cap(
        "linear.list_audit_entry_types",
        "List audit log entry types and what they mean",
        None,
        None,
        "admin",
        False,
    ),
    # Invites and members
    _cap(
        "linear.list_organization_invites",
        "List pending and accepted workspace invites",
        _page_props(),
        None,
        "admin",
        False,
    ),
    _cap(
        "linear.get_organization_invite",
        "Get a workspace invite with its email, role, inviter and expiry",
        {"invite_id": _INVITE_REF},
        ["invite_id"],
        "admin",
        False,
    ),
    _cap(
        "linear.create_organization_invite",
        "Invite someone to the workspace by email",
        {
            "email": _str("Email address to invite"),
            "role": _enum("Role the invitee gets; defaults to user", _USER_ROLES),
            "team_ids": {
                "type": "array",
                "items": _team_id_prop(),
                "description": "Teams to add the invitee to",
            },
        },
        ["email"],
        "admin",
    ),
    _cap(
        "linear.update_organization_invite",
        "Change which teams an invitee joins",
        {
            "invite_id": _INVITE_REF,
            "team_ids": {
                "type": "array",
                "items": _team_id_prop(),
                "description": "Teams to add the invitee to, replacing the current set",
            },
        },
        ["invite_id", "team_ids"],
        "admin",
    ),
    _cap(
        "linear.delete_organization_invite",
        "Revoke a workspace invite",
        {"invite_id": _INVITE_REF},
        ["invite_id"],
        "admin",
    ),
    _cap(
        "linear.resend_organization_invite",
        "Email a pending invite again",
        {"invite_id": _INVITE_REF},
        ["invite_id"],
        "admin",
    ),
    _cap(
        "linear.change_user_role",
        "Change a member's workspace role",
        {"user_id": _assignee_id_prop(), "role": _enum("New role", _USER_ROLES)},
        ["user_id", "role"],
        "admin",
    ),
    _cap(
        "linear.suspend_user",
        "Suspend a member so they can no longer sign in",
        {"user_id": _assignee_id_prop()},
        ["user_id"],
        "admin",
    ),
    _cap(
        "linear.unsuspend_user",
        "Reactivate a suspended member",
        {"user_id": _assignee_id_prop()},
        ["user_id"],
        "admin",
    ),
]


def _customer_id_prop(description="Customer ID from linear.list_customers"):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "linear.list_customers",
        "x-enum-value-path": "$.customers[*].id",
        "x-enum-label-path": "$.customers[*].name",
    }


def _customer_status_id_prop():
    return {
        "type": "string",
        "description": "Customer status ID from linear.list_customer_statuses",
        "x-enum-from": "linear.list_customer_statuses",
        "x-enum-value-path": "$.customer_statuses[*].id",
        "x-enum-label-path": "$.customer_statuses[*].displayName",
    }


def _customer_tier_id_prop():
    return {
        "type": "string",
        "description": "Customer tier ID from linear.list_customer_tiers",
        "x-enum-from": "linear.list_customer_tiers",
        "x-enum-value-path": "$.customer_tiers[*].id",
        "x-enum-label-path": "$.customer_tiers[*].displayName",
    }


def _str_list(description):
    return {"type": "array", "items": {"type": "string"}, "description": description}


_CUSTOMER_NEED_REF = _str("Customer need ID from linear.list_customer_needs")
_ATTACHMENT_REF = _str("Attachment ID from linear.list_attachments")
_CUSTOMER_PROPS = {
    "name": _str("Customer organization name"),
    "domains": _str_list("Email domains that identify the customer, such as acme.com"),
    "owner_id": _assignee_id_prop(),
    "status_id": _customer_status_id_prop(),
    "tier_id": _customer_tier_id_prop(),
    "revenue": _int("Annual revenue in dollars", 0),
    "size": _int("Number of employees or seats", 0),
    "logo_url": _str("Public URL of the customer's logo"),
    "slack_channel_id": _str("Slack channel ID to link to the customer"),
}
_CUSTOMER_EDIT_PROPS = {
    **_CUSTOMER_PROPS,
    "external_ids": _str_list("Customer IDs in external systems such as a CRM"),
    "main_source_id": _str("Primary external ID; must be one of external_ids"),
}
_CUSTOMER_NEED_PROPS = {
    "customer_id": _customer_id_prop(),
    "customer_external_id": _str(
        "Customer ID in an external system, instead of customer_id"
    ),
    "issue_id": _issue_ref(
        "Issue UUID or identifier such as ENG-123 the request is about"
    ),
    "body": _str("Request text in Markdown"),
    "priority": _int("1 marks the request important, 0 not important", 0, 1),
    "attachment_url": _str("URL to attach as the source of the request"),
}
_CUSTOMER_STATUS_PROPS = {
    "name": _str("Internal name"),
    "display_name": _str("Name shown in the Linear UI"),
    "description": _str("What this entry means"),
    "color": _str("Color as a hex code, such as #ff0000"),
    "position": _num("Sort position; lower values come first"),
}

CAPABILITIES += [
    # Customers
    _cap(
        "linear.list_customers",
        "List customers, optionally filtered by name, domain, status, tier or owner",
        {
            "name_contains": _str("Only customers whose name contains this text"),
            "domain": _str("Only customers with this email domain"),
            "status_id": _customer_status_id_prop(),
            "tier_id": _customer_tier_id_prop(),
            "owner_id": _assignee_id_prop(),
            "include_archived": _bool("Include archived customers"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_customer",
        "Get a customer and its requests",
        {
            "customer_id": _customer_id_prop(
                "Customer ID or slug from linear.list_customers"
            )
        },
        ["customer_id"],
    ),
    _cap(
        "linear.create_customer",
        "Create a customer record with domains, owner, status and tier",
        _CUSTOMER_EDIT_PROPS,
        ["name"],
        "write",
    ),
    _cap(
        "linear.update_customer",
        "Change a customer's name, domains, owner, status, tier or revenue",
        {"customer_id": _customer_id_prop(), **_CUSTOMER_EDIT_PROPS},
        ["customer_id"],
        "write",
    ),
    _cap(
        "linear.upsert_customer",
        "Create a customer, or update the one matching customer_id or external_id",
        {
            "customer_id": _str("UUID of the customer to match or create"),
            "external_id": _str("Customer ID in an external system to match on"),
            "tier_name": _str(
                "Tier name to assign; created if missing. Not with tier_id"
            ),
            **_CUSTOMER_PROPS,
        },
        None,
        "write",
    ),
    _cap(
        "linear.merge_customers",
        "Move all requests from one customer to another and delete the source",
        {
            "source_customer_id": _customer_id_prop(
                "Customer to merge away and delete"
            ),
            "target_customer_id": _customer_id_prop("Customer that keeps the requests"),
        },
        ["source_customer_id", "target_customer_id"],
        "write",
    ),
    _cap(
        "linear.unsync_customer",
        "Stop syncing a customer from its data source integration",
        {"customer_id": _customer_id_prop()},
        ["customer_id"],
        "write",
    ),
    _cap(
        "linear.delete_customer",
        "Delete a customer record from the workspace; find IDs with list_customers",
        {"customer_id": _customer_id_prop()},
        ["customer_id"],
        "write",
    ),
    # Customer needs
    _cap(
        "linear.list_customer_needs",
        "List customer requests, optionally for one customer, issue or project",
        {
            "customer_id": _customer_id_prop(),
            "issue_id": _str("Issue UUID from linear.list_issues"),
            "project_id": _project_id_prop(),
            "important_only": _bool("Only requests marked important"),
            "include_archived": _bool("Include archived requests"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_customer_need",
        "Get one customer request",
        {"need_id": _CUSTOMER_NEED_REF},
        ["need_id"],
    ),
    _cap(
        "linear.create_customer_need",
        "Record a customer request on an issue",
        {
            **_CUSTOMER_NEED_PROPS,
            "attachment_id": _ATTACHMENT_REF,
            "comment_id": _COMMENT_REF,
        },
        None,
        "write",
    ),
    _cap(
        "linear.create_customer_need_from_attachment",
        "Turn an issue attachment, such as a support ticket, into a customer request",
        {"attachment_id": _ATTACHMENT_REF},
        ["attachment_id"],
        "write",
    ),
    _cap(
        "linear.update_customer_need",
        "Edit a customer request or move it to another customer or issue",
        {
            "need_id": _CUSTOMER_NEED_REF,
            **_CUSTOMER_NEED_PROPS,
            "apply_priority_to_related_needs": _bool(
                "Also set this priority on the customer's other requests here"
            ),
            "clear_attachment": _bool("Remove the request's source attachment"),
        },
        ["need_id"],
        "write",
    ),
    _cap(
        "linear.archive_customer_need",
        "Archive a customer request",
        {"need_id": _CUSTOMER_NEED_REF},
        ["need_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_customer_need",
        "Restore an archived customer request",
        {"need_id": _CUSTOMER_NEED_REF},
        ["need_id"],
        "write",
    ),
    _cap(
        "linear.delete_customer_need",
        "Delete a customer request",
        {
            "need_id": _CUSTOMER_NEED_REF,
            "keep_attachment": _bool("Keep the source attachment on the issue"),
        },
        ["need_id"],
        "write",
    ),
    # Customer statuses
    _cap(
        "linear.list_customer_statuses",
        "List the workspace's customer statuses",
        {"include_archived": _bool("Include archived statuses"), **_page_props()},
    ),
    _cap(
        "linear.get_customer_status",
        "Get a customer status with its display name, color and position",
        {"status_id": _customer_status_id_prop()},
        ["status_id"],
    ),
    _cap(
        "linear.create_customer_status",
        "Create a customer status; name or display_name is required",
        _CUSTOMER_STATUS_PROPS,
        ["color"],
        "write",
    ),
    _cap(
        "linear.update_customer_status",
        "Rename, recolor or reorder a customer status",
        {"status_id": _customer_status_id_prop(), **_CUSTOMER_STATUS_PROPS},
        ["status_id"],
        "write",
    ),
    _cap(
        "linear.delete_customer_status",
        "Delete a customer status; the last one cannot be deleted",
        {"status_id": _customer_status_id_prop()},
        ["status_id"],
        "write",
    ),
    # Customer tiers
    _cap(
        "linear.list_customer_tiers",
        "List the workspace's customer tiers",
        {"include_archived": _bool("Include archived tiers"), **_page_props()},
    ),
    _cap(
        "linear.get_customer_tier",
        "Get a customer tier with its display name, color and position",
        {"tier_id": _customer_tier_id_prop()},
        ["tier_id"],
    ),
    _cap(
        "linear.create_customer_tier",
        "Create a customer tier; name or display_name is required",
        _CUSTOMER_STATUS_PROPS,
        ["color"],
        "write",
    ),
    _cap(
        "linear.update_customer_tier",
        "Rename, recolor or reorder a customer tier",
        {"tier_id": _customer_tier_id_prop(), **_CUSTOMER_STATUS_PROPS},
        ["tier_id"],
        "write",
    ),
    _cap(
        "linear.delete_customer_tier",
        "Delete a customer tier that no customer uses",
        {"tier_id": _customer_tier_id_prop()},
        ["tier_id"],
        "write",
    ),
]


def _release_pipeline_id_prop(
    description="Release pipeline ID from linear.list_release_pipelines",
):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "linear.list_release_pipelines",
        "x-enum-value-path": "$.release_pipelines[*].id",
        "x-enum-label-path": "$.release_pipelines[*].name",
    }


def _release_stage_id_prop():
    return {
        "type": "string",
        "description": "Release stage ID from linear.list_release_stages",
        "x-enum-from": "linear.list_release_stages",
        "x-enum-value-path": "$.release_stages[*].id",
        "x-enum-label-path": "$.release_stages[*].name",
    }


def _release_id_prop(description="Release ID from linear.list_releases"):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "linear.list_releases",
        "x-enum-value-path": "$.releases[*].id",
        "x-enum-label-path": "$.releases[*].name",
    }


def _object(description, properties, required):
    return {
        "type": "object",
        "description": description,
        "properties": properties,
        "required": list(required),
    }


def _object_list(description, properties, required):
    return {
        "type": "array",
        "description": description,
        "items": {
            "type": "object",
            "properties": properties,
            "required": list(required),
        },
    }


_RELEASE_PIPELINE_TYPES = ("continuous", "scheduled")
_RELEASE_STAGE_TYPES = ("planned", "started", "completed", "canceled")
_RELEASE_NOTE_REF = _str("Release note ID or slug from linear.list_release_notes")
_RELEASE_PIPELINE_PROPS = {
    "name": _str("Pipeline name"),
    "type": _enum(
        "continuous makes a release per deploy; scheduled groups work into versions",
        _RELEASE_PIPELINE_TYPES,
    ),
    "slug_id": _str("URL slug; generated when left out"),
    "team_ids": {
        "type": "array",
        "items": _team_id_prop(),
        "description": "Teams the pipeline belongs to",
    },
    "is_production": _bool("Pipeline deploys to production; defaults to true"),
    "include_path_patterns": _str_list(
        "Glob patterns; only commits touching these paths count"
    ),
    "auto_generate_release_notes": _bool(
        "Write release notes when a release completes"
    ),
    "rollover_issues_on_completion": _bool(
        "Move open issues to the next release when one completes"
    ),
}
_RELEASE_STAGE_PROPS = {
    "name": _str("Stage name"),
    "color": _str("Stage color as a hex code"),
    "position": _num("Sort position in the pipeline; lower comes first"),
    "frozen": _bool("Freeze the stage so automation skips it; started stages only"),
}
_RELEASE_PROPS = {
    "name": _str("Release name"),
    "version": _str("Version, such as v1.2.3; unique within the pipeline"),
    "description": _str("Release description in Markdown"),
    "commit_sha": _str("Git commit SHA of the release"),
    "stage_id": _release_stage_id_prop(),
    "start_date": _str("Planned start date, YYYY-MM-DD"),
    "target_date": _str("Planned completion date, YYYY-MM-DD"),
    "started_at": _datetime("When the release started, ISO 8601, in the past"),
    "completed_at": _datetime("When the release completed, ISO 8601, in the past"),
}
_RELEASE_FILTER_PROPS = {
    "pipeline_id": _release_pipeline_id_prop(),
    "stage_id": _release_stage_id_prop(),
    "stage_type": _enum("Only releases in a stage of this type", _RELEASE_STAGE_TYPES),
    "has_release_notes": _bool("Only releases with (true) or without (false) notes"),
}
_RELEASE_CONTENT_PROPS = {
    "release_notes": _object(
        "Release notes for this release",
        {"content": _str("Notes in Markdown"), "title": _str("Notes title")},
        ["content"],
    ),
    "links": _object_list(
        "External links to attach",
        {"url": _str("Link URL"), "label": _str("Link label")},
        ["url"],
    ),
    "documents": _object_list(
        "Documents to attach; one with the same title is updated",
        {
            "title": _str("Document title"),
            "content": _str("Document body in Markdown"),
        },
        ["title", "content"],
    ),
}
_RELEASE_NOTE_PROPS = {
    "title": _str("Release note title"),
    "content": _str("Release note body in Markdown"),
    "release_ids": {
        "type": "array",
        "items": _release_id_prop(),
        "description": "Releases the note covers; not with a range",
    },
    "range_from_release_id": _release_id_prop("Oldest release of a covered range"),
    "range_to_release_id": _release_id_prop("Newest release of a covered range"),
}
_ISSUE_REFERENCE_ITEM = {
    "identifier": _str("Issue identifier, such as ENG-123"),
    "commit_sha": _str("Commit SHA where the reference was found"),
}

CAPABILITIES += [
    # Release pipelines
    _cap(
        "linear.list_release_pipelines",
        "List release pipelines, optionally for one team",
        {
            "team_id": _team_id_prop(),
            "type": _enum("Only pipelines of this type", _RELEASE_PIPELINE_TYPES),
            "is_production": _bool("Only production (true) or other pipelines"),
            "include_archived": _bool("Include archived pipelines"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_release_pipeline",
        "Get a release pipeline and its stages",
        {
            "pipeline_id": _release_pipeline_id_prop(
                "Pipeline ID or slug from linear.list_release_pipelines"
            )
        },
        ["pipeline_id"],
    ),
    _cap(
        "linear.create_release_pipeline",
        "Create a release pipeline with default stages",
        _RELEASE_PIPELINE_PROPS,
        ["name"],
        "write",
    ),
    _cap(
        "linear.update_release_pipeline",
        "Change a release pipeline's name, teams, path patterns or completion rules",
        {"pipeline_id": _release_pipeline_id_prop(), **_RELEASE_PIPELINE_PROPS},
        ["pipeline_id"],
        "write",
    ),
    _cap(
        "linear.archive_release_pipeline",
        "Archive a release pipeline; restore it with unarchive_release_pipeline",
        {"pipeline_id": _release_pipeline_id_prop()},
        ["pipeline_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_release_pipeline",
        "Restore an archived or deleted release pipeline",
        {"pipeline_id": _release_pipeline_id_prop()},
        ["pipeline_id"],
        "write",
    ),
    _cap(
        "linear.delete_release_pipeline",
        "Move a release pipeline to the trash",
        {"pipeline_id": _release_pipeline_id_prop()},
        ["pipeline_id"],
        "write",
    ),
    # Release stages
    _cap(
        "linear.list_release_stages",
        "List release stages, optionally for one pipeline",
        {
            "pipeline_id": _release_pipeline_id_prop(),
            "type": _enum("Only stages of this type", _RELEASE_STAGE_TYPES),
            "include_archived": _bool("Include archived stages"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_release_stage",
        "Get a release stage with its type, color, position and pipeline",
        {"stage_id": _release_stage_id_prop()},
        ["stage_id"],
    ),
    _cap(
        "linear.create_release_stage",
        "Add a stage to a release pipeline",
        {
            "pipeline_id": _release_pipeline_id_prop(),
            "type": _enum("Stage lifecycle type", _RELEASE_STAGE_TYPES),
            **_RELEASE_STAGE_PROPS,
        },
        ["pipeline_id", "name", "color", "position", "type"],
        "write",
    ),
    _cap(
        "linear.update_release_stage",
        "Update a started release stage",
        {"stage_id": _release_stage_id_prop(), **_RELEASE_STAGE_PROPS},
        ["stage_id"],
        "write",
    ),
    _cap(
        "linear.archive_release_stage",
        "Archive a started release stage",
        {"stage_id": _release_stage_id_prop()},
        ["stage_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_release_stage",
        "Restore an archived release stage",
        {"stage_id": _release_stage_id_prop()},
        ["stage_id"],
        "write",
    ),
    # Releases
    _cap(
        "linear.list_releases",
        "List releases, optionally by pipeline or stage",
        {
            **_RELEASE_FILTER_PROPS,
            "include_archived": _bool("Include archived releases"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.search_releases",
        "Search releases by name, version or commit",
        {
            "query": _str("Text to match against name, version and commit SHA"),
            **_RELEASE_FILTER_PROPS,
            "first": _int("Maximum number of results to return", 1, 100),
        },
    ),
    _cap(
        "linear.get_release",
        "Get a release with its progress, notes and links",
        {
            "release_id": _release_id_prop(
                "Release ID or slug from linear.list_releases"
            )
        },
        ["release_id"],
    ),
    _cap(
        "linear.list_release_issues",
        "Issues shipped in a release, with state, assignee and priority",
        {
            "release_id": _release_id_prop(),
            "include_archived": _bool("Include archived issues"),
            **_page_props(),
        },
        ["release_id"],
    ),
    _cap(
        "linear.create_release",
        "Create a release in a pipeline",
        {"pipeline_id": _release_pipeline_id_prop(), **_RELEASE_PROPS},
        ["pipeline_id", "name"],
        "write",
    ),
    _cap(
        "linear.update_release",
        "Update a release, including moving it to another stage",
        {"release_id": _release_id_prop(), **_RELEASE_PROPS},
        ["release_id"],
        "write",
    ),
    _cap(
        "linear.update_release_by_pipeline",
        "Update a pipeline's release by version, or its latest started one",
        {
            "pipeline_id": _release_pipeline_id_prop(),
            "version": _str("Version to update; defaults to the latest started one"),
            "stage": _str("Stage name to move the release to"),
            "name": _str("New release name"),
            "description": _str("New description in Markdown"),
            **_RELEASE_CONTENT_PROPS,
        },
        ["pipeline_id"],
        "write",
    ),
    _cap(
        "linear.complete_release",
        "Mark a pipeline's release completed, by version or the latest started",
        {
            "pipeline_id": _release_pipeline_id_prop(),
            "version": _str("Version to complete; defaults to the latest started one"),
            "commit_sha": _str("Commit SHA to store on the completed release"),
            "name": _str("Release name to set"),
            "description": _str("Release description in Markdown"),
            **_RELEASE_CONTENT_PROPS,
        },
        ["pipeline_id"],
        "write",
    ),
    _cap(
        "linear.sync_release",
        "Create or update a release from a commit and link the issues it references",
        {
            "pipeline_id": _release_pipeline_id_prop(),
            "commit_sha": _str("Commit SHA of the release"),
            "version": _str("Release version"),
            "name": _str("Release name"),
            "description": _str("Release description in Markdown"),
            "preserve_stored_commit_sha": _bool(
                "Keep a scheduled release's stored commit SHA"
            ),
            "issue_references": _object_list(
                "Issues referenced in commits",
                _ISSUE_REFERENCE_ITEM,
                ["identifier", "commit_sha"],
            ),
            "reverted_issue_references": _object_list(
                "Reverted issues to remove from the release",
                _ISSUE_REFERENCE_ITEM,
                ["identifier", "commit_sha"],
            ),
            "pull_request_references": _object_list(
                "Pull requests whose linked issues join the release",
                {
                    "repository_owner": _str("Repository owner or organization"),
                    "repository_name": _str("Repository name"),
                    "number": _int("Pull request number", 1),
                },
                ["repository_owner", "repository_name", "number"],
            ),
            "repository": _object(
                "Source repository of the commit",
                {
                    "owner": _str("Repository owner or organization"),
                    "name": _str("Repository name"),
                    "provider": _str("Hosting provider, such as github or gitlab"),
                    "url": _str("Repository base URL"),
                },
                ["owner", "name", "provider", "url"],
            ),
            **_RELEASE_CONTENT_PROPS,
        },
        ["pipeline_id", "commit_sha"],
        "write",
    ),
    _cap(
        "linear.archive_release",
        "Archive a release; restore it with unarchive_release",
        {"release_id": _release_id_prop()},
        ["release_id"],
        "write",
    ),
    _cap(
        "linear.unarchive_release",
        "Restore an archived or deleted release",
        {"release_id": _release_id_prop()},
        ["release_id"],
        "write",
    ),
    _cap(
        "linear.delete_release",
        "Move a release to the trash",
        {"release_id": _release_id_prop()},
        ["release_id"],
        "write",
    ),
    # Release notes
    _cap(
        "linear.list_release_notes",
        "List release notes, optionally for one pipeline or release",
        {
            "pipeline_id": _release_pipeline_id_prop(),
            "release_id": _release_id_prop(),
            "include_archived": _bool("Include archived release notes"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_release_note",
        "Get a release note with its content",
        {"release_note_id": _RELEASE_NOTE_REF},
        ["release_note_id"],
    ),
    _cap(
        "linear.create_release_note",
        "Write a release note covering a set or range of releases",
        {"pipeline_id": _release_pipeline_id_prop(), **_RELEASE_NOTE_PROPS},
        ["pipeline_id"],
        "write",
    ),
    _cap(
        "linear.update_release_note",
        "Edit a release note or the releases it covers",
        {"release_note_id": _RELEASE_NOTE_REF, **_RELEASE_NOTE_PROPS},
        ["release_note_id"],
        "write",
    ),
    _cap(
        "linear.delete_release_note",
        "Delete a release note; the releases it covered are kept",
        {"release_note_id": _RELEASE_NOTE_REF},
        ["release_note_id"],
        "write",
    ),
    # Issues in releases
    _cap(
        "linear.list_issue_releases",
        "List the releases an issue ships in",
        {
            "issue_id": _issue_ref(),
            "include_archived": _bool("Include archived releases"),
            **_page_props(),
        },
        ["issue_id"],
    ),
    _cap(
        "linear.list_issue_release_links",
        "List every issue to release link in the workspace",
        {"include_archived": _bool("Include archived links"), **_page_props()},
    ),
    _cap(
        "linear.get_issue_release_link",
        "Get the link between an issue and a release",
        {"link_id": _str("Link ID from linear.list_issue_release_links")},
        ["link_id"],
    ),
    _cap(
        "linear.add_issue_to_release",
        "Mark an issue as shipped in a release",
        {"issue_id": _issue_ref(), "release_id": _release_id_prop()},
        ["issue_id", "release_id"],
        "write",
    ),
    _cap(
        "linear.remove_issue_from_release",
        "Remove an issue from a release, by link_id or by issue and release",
        {
            "link_id": _str("Link ID from linear.list_issue_release_links"),
            "issue_id": _issue_ref(),
            "release_id": _release_id_prop(),
        },
        None,
        "write",
    ),
]


def _time_schedule_id_prop():
    return {
        "type": "string",
        "description": "Time schedule ID from linear.list_time_schedules",
        "x-enum-from": "linear.list_time_schedules",
        "x-enum-value-path": "$.time_schedules[*].id",
        "x-enum-label-path": "$.time_schedules[*].name",
    }


def _email_intake_id_prop():
    return {
        "type": "string",
        "description": "Intake address ID from linear.list_email_intake_addresses",
        "x-enum-from": "linear.list_email_intake_addresses",
        "x-enum-value-path": "$.email_intake_addresses[*].id",
        "x-enum-label-path": "$.email_intake_addresses[*].emailAddress",
    }


_TIME_SCHEDULE_SCOPE = "timeSchedule:write"
_TRIAGE_REF = _str("Triage responsibility ID from linear.list_triage_responsibilities")
_GIT_AUTOMATION_REF = _str("Git automation ID from linear.list_git_automations")
_GIT_TARGET_BRANCH_REF = _str(
    "Target branch ID from targetBranch in linear.list_git_automations"
)
_EXTERNAL_LINK_REF = _str("External link ID from linear.list_external_links")
_GIT_EVENTS = ("start", "draft", "review", "mergeable", "merge")
_TIME_SCHEDULE_ENTRIES = _object_list(
    "On-call shifts; each needs user_id or user_email",
    {
        "starts_at": _datetime("Shift start, ISO 8601"),
        "ends_at": _datetime("Shift end, ISO 8601"),
        "user_id": _assignee_id_prop(),
        "user_email": _str("Email or name when the person is not a Linear user"),
    },
    ["starts_at", "ends_at"],
)
_TIME_SCHEDULE_PROPS = {
    "name": _str("Schedule name"),
    "entries": _TIME_SCHEDULE_ENTRIES,
    "external_id": _str("ID of the schedule in an external on-call tool"),
    "external_url": _str("URL of the schedule in an external on-call tool"),
}
_TRIAGE_PROPS = {
    "action": _enum(
        "assign gives new triage issues to the person on duty; notify only alerts",
        ("assign", "notify"),
    ),
    "user_ids": {
        "type": "array",
        "items": _assignee_id_prop(),
        "description": "People who take turns on triage",
    },
    "time_schedule_id": _time_schedule_id_prop(),
}
_GIT_AUTOMATION_PROPS = {
    "event": _enum("Git event that triggers the rule", _GIT_EVENTS),
    "state_id": _STATE_REF,
    "target_branch_id": _GIT_TARGET_BRANCH_REF,
}
_GIT_TARGET_BRANCH_PROPS = {
    "branch_pattern": _str("Target branch name or pattern, such as main"),
    "is_regex": _bool("Treat branch_pattern as a regular expression"),
}
_EMAIL_INTAKE_PROPS = {
    "team_id": _team_id_prop(),
    "template_id": _template_id_prop(),
    "sender_name": _str("Sender name on outgoing replies"),
    "forwarding_email_address": _str(
        "Address that forwards mail to the intake address"
    ),
    "replies_enabled": _bool("Email replies back to the sender"),
    "use_user_names_in_replies": _bool("Show the commenter's name in replies"),
    "reopen_on_reply": _bool("Reopen done or canceled issues when the sender replies"),
    "customer_requests_enabled": _bool("Turn incoming emails into customer requests"),
    "issue_created_auto_reply_enabled": _bool(
        "Send an auto-reply when the issue is made"
    ),
    "issue_created_auto_reply": _str("Custom auto-reply text for a new issue"),
    "issue_completed_auto_reply_enabled": _bool("Send an auto-reply when it is done"),
    "issue_completed_auto_reply": _str("Custom auto-reply text for a done issue"),
    "issue_canceled_auto_reply_enabled": _bool(
        "Send an auto-reply when it is canceled"
    ),
    "issue_canceled_auto_reply": _str("Custom auto-reply text for a canceled issue"),
}
_EXTERNAL_LINK_PARENT_PROPS = {
    "project_id": _project_id_prop(),
    "initiative_id": _initiative_id_prop(),
    "release_id": _release_id_prop(),
}

CAPABILITIES += [
    # Time schedules
    _cap(
        "linear.list_time_schedules",
        "List on-call time schedules",
        {"include_archived": _bool("Include archived schedules"), **_page_props()},
    ),
    _cap(
        "linear.get_time_schedule",
        "Get a time schedule and its shifts",
        {"schedule_id": _time_schedule_id_prop()},
        ["schedule_id"],
    ),
    _cap(
        "linear.create_time_schedule",
        "Create an on-call time schedule",
        _TIME_SCHEDULE_PROPS,
        ["name", "entries"],
        _TIME_SCHEDULE_SCOPE,
    ),
    _cap(
        "linear.update_time_schedule",
        "Update a time schedule; entries replace the current shifts",
        {"schedule_id": _time_schedule_id_prop(), **_TIME_SCHEDULE_PROPS},
        ["schedule_id"],
        _TIME_SCHEDULE_SCOPE,
    ),
    _cap(
        "linear.upsert_external_time_schedule",
        "Create or update the schedule synced from an external on-call tool",
        _TIME_SCHEDULE_PROPS,
        ["external_id"],
        _TIME_SCHEDULE_SCOPE,
    ),
    _cap(
        "linear.refresh_time_schedule",
        "Pull fresh shifts for a schedule from its integration",
        {"schedule_id": _time_schedule_id_prop()},
        ["schedule_id"],
        _TIME_SCHEDULE_SCOPE,
    ),
    _cap(
        "linear.delete_time_schedule",
        "Delete an on-call time schedule and all of its shift entries",
        {"schedule_id": _time_schedule_id_prop()},
        ["schedule_id"],
        _TIME_SCHEDULE_SCOPE,
    ),
    # Triage responsibilities
    _cap(
        "linear.list_triage_responsibilities",
        "List who is responsible for triage in each team",
        {"include_archived": _bool("Include archived entries"), **_page_props()},
    ),
    _cap(
        "linear.get_triage_responsibility",
        "Get one triage responsibility and who is on duty",
        {"responsibility_id": _TRIAGE_REF},
        ["responsibility_id"],
    ),
    _cap(
        "linear.create_triage_responsibility",
        "Set up triage duty for a team from people or a time schedule",
        {"team_id": _team_id_prop(), **_TRIAGE_PROPS},
        ["team_id", "action"],
        "write",
    ),
    _cap(
        "linear.update_triage_responsibility",
        "Change a team's triage duty",
        {"responsibility_id": _TRIAGE_REF, **_TRIAGE_PROPS},
        ["responsibility_id"],
        "write",
    ),
    _cap(
        "linear.delete_triage_responsibility",
        "Remove a team's triage duty",
        {"responsibility_id": _TRIAGE_REF},
        ["responsibility_id"],
        "write",
    ),
    # Git automation
    _cap(
        "linear.list_git_automations",
        "List a team's Git automation rules and their target branches",
        {
            "team_id": _team_id_prop(),
            "include_archived": _bool("Include archived rules"),
            **_page_props(),
        },
        ["team_id"],
    ),
    _cap(
        "linear.create_git_automation",
        "Move a team's issues to a state when a Git event happens",
        {"team_id": _team_id_prop(), **_GIT_AUTOMATION_PROPS},
        ["team_id", "event"],
        "write",
    ),
    _cap(
        "linear.update_git_automation",
        "Change a Git automation rule",
        {"automation_id": _GIT_AUTOMATION_REF, **_GIT_AUTOMATION_PROPS},
        ["automation_id"],
        "write",
    ),
    _cap(
        "linear.delete_git_automation",
        "Delete a Git automation rule",
        {"automation_id": _GIT_AUTOMATION_REF},
        ["automation_id"],
        "write",
    ),
    _cap(
        "linear.create_git_target_branch",
        "Add a target branch that Git automation rules can be scoped to",
        {"team_id": _team_id_prop(), **_GIT_TARGET_BRANCH_PROPS},
        ["team_id", "branch_pattern"],
        "write",
    ),
    _cap(
        "linear.update_git_target_branch",
        "Change a Git target branch pattern",
        {"target_branch_id": _GIT_TARGET_BRANCH_REF, **_GIT_TARGET_BRANCH_PROPS},
        ["target_branch_id"],
        "write",
    ),
    _cap(
        "linear.delete_git_target_branch",
        "Delete a Git target branch and its automation rules",
        {"target_branch_id": _GIT_TARGET_BRANCH_REF},
        ["target_branch_id"],
        "write",
    ),
    # Email intake
    _cap(
        "linear.list_email_intake_addresses",
        "List email addresses that turn incoming mail into issues",
        {"include_archived": _bool("Include archived addresses"), **_page_props()},
    ),
    _cap(
        "linear.get_email_intake_address",
        "Get an email intake address with its routing and auto-reply settings",
        {"intake_address_id": _email_intake_id_prop()},
        ["intake_address_id"],
    ),
    _cap(
        "linear.create_email_intake_address",
        "Create an email address that files issues for a team or template",
        {
            "type": _enum(
                "Address type; defaults to team or template", ("team", "template")
            ),
            **_EMAIL_INTAKE_PROPS,
        },
        None,
        "write",
    ),
    _cap(
        "linear.update_email_intake_address",
        "Change an email intake address's settings",
        {
            "intake_address_id": _email_intake_id_prop(),
            "enabled": _bool("Accept incoming mail"),
            **_EMAIL_INTAKE_PROPS,
        },
        ["intake_address_id"],
        "write",
    ),
    _cap(
        "linear.rotate_email_intake_address",
        "Replace an intake address with a new one; the old address stops working",
        {"intake_address_id": _email_intake_id_prop()},
        ["intake_address_id"],
        "write",
    ),
    _cap(
        "linear.refresh_email_intake_domain",
        "Check the custom sending domain's verification status now",
        {"intake_address_id": _email_intake_id_prop()},
        ["intake_address_id"],
        "write",
    ),
    _cap(
        "linear.delete_email_intake_address",
        "Delete an email intake address so mail to it no longer creates issues",
        {"intake_address_id": _email_intake_id_prop()},
        ["intake_address_id"],
        "write",
    ),
    # External links
    _cap(
        "linear.list_external_links",
        "List resource links on one project, initiative or release",
        {
            **_EXTERNAL_LINK_PARENT_PROPS,
            "include_archived": _bool("Include archived links"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_external_link",
        "Get one resource link",
        {"link_id": _EXTERNAL_LINK_REF},
        ["link_id"],
    ),
    _cap(
        "linear.create_external_link",
        "Add a resource link to one project, initiative or release",
        {
            "url": _str("Link URL"),
            "label": _str("Link label"),
            "sort_order": _num("Sort position among the resources"),
            **_EXTERNAL_LINK_PARENT_PROPS,
        },
        ["url", "label"],
        "write",
    ),
    _cap(
        "linear.update_external_link",
        "Edit a resource link",
        {
            "link_id": _EXTERNAL_LINK_REF,
            "url": _str("Link URL"),
            "label": _str("Link label"),
            "sort_order": _num("Sort position among the resources"),
        },
        ["link_id"],
        "write",
    ),
    _cap(
        "linear.delete_external_link",
        "Delete a resource link",
        {"link_id": _EXTERNAL_LINK_REF},
        ["link_id"],
        "write",
    ),
    # Team memberships and SLAs
    _cap(
        "linear.list_all_team_memberships",
        "List team memberships across every team in the workspace",
        {"include_archived": _bool("Include archived memberships"), **_page_props()},
    ),
    _cap(
        "linear.list_sla_configurations",
        "List the SLA rules that can apply to a team's issues",
        {"team_id": _team_id_prop()},
        ["team_id"],
    ),
]


_PROJECT_RELATION_REF = _str("Project relation ID from linear.list_project_relations")
_PROJECT_RELATION_PROPS = {
    "type": _str("Relation type, as in type values from linear.list_project_relations"),
    "anchor_type": _str(
        "Where the relation attaches on this project, as in anchorType values"
    ),
    "related_anchor_type": _str(
        "Where it attaches on the related project, as in relatedAnchorType values"
    ),
    "project_milestone_id": _str("Milestone of this project to anchor on"),
    "related_project_milestone_id": _str("Milestone of the related project"),
}
_NOTIFICATION_CATEGORIES = (
    "appsAndIntegrations",
    "assignments",
    "billing",
    "commentsAndReplies",
    "customers",
    "documentChanges",
    "feed",
    "loops",
    "mentions",
    "postsAndUpdates",
    "reactions",
    "reminders",
    "reviews",
    "statusChanges",
    "subscriptions",
    "system",
    "triage",
)

CAPABILITIES += [
    # Attachment links
    _cap(
        "linear.link_github_pr_to_issue",
        "Link a GitHub pull request to an issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "url": _str("GitHub pull request URL"),
            "link_kind": _enum(
                "closes completes the issue on merge; links only references it",
                ("closes", "contributes", "links"),
            ),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "url"],
        "write",
    ),
    _cap(
        "linear.link_github_issue_to_issue",
        "Link a GitHub issue to a Linear issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "url": _str("GitHub issue URL"),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "url"],
        "write",
    ),
    _cap(
        "linear.link_gitlab_mr_to_issue",
        "Link a GitLab merge request to an issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "url": _str("GitLab merge request URL"),
            "project_path": _str(
                "GitLab project path with namespace, such as acme/web"
            ),
            "number": _int("Merge request number", 1),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "url", "project_path", "number"],
        "write",
    ),
    _cap(
        "linear.link_jira_issue_to_issue",
        "Link a Jira issue to a Linear issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "jira_issue_id": _str("Jira issue ID or key, such as PROJ-12"),
            "url": _str("Jira issue URL"),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "jira_issue_id"],
        "write",
    ),
    _cap(
        "linear.link_slack_message_to_issue",
        "Link a Slack message to an issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "url": _str("Slack message permalink"),
            "sync_to_comment_thread": _bool(
                "Mirror the Slack thread into an issue comment thread"
            ),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "url"],
        "write",
    ),
    _cap(
        "linear.link_discord_message_to_issue",
        "Link a Discord message to an issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "url": _str("Discord message URL"),
            "channel_id": _str("Discord channel ID of the message"),
            "message_id": _str("Discord message ID"),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "url", "channel_id", "message_id"],
        "write",
    ),
    _cap(
        "linear.link_front_conversation_to_issue",
        "Link a Front conversation to an issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "conversation_id": _str("Front conversation ID"),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "conversation_id"],
        "write",
    ),
    _cap(
        "linear.link_intercom_conversation_to_issue",
        "Link an Intercom conversation to an issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "conversation_id": _str("Intercom conversation ID"),
            "part_id": _str("Intercom conversation part ID to link to"),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "conversation_id"],
        "write",
    ),
    _cap(
        "linear.link_zendesk_ticket_to_issue",
        "Link a Zendesk ticket to an issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "ticket_id": _str("Zendesk ticket ID"),
            "url": _str("Zendesk ticket URL"),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "ticket_id"],
        "write",
    ),
    _cap(
        "linear.link_salesforce_case_to_issue",
        "Link a Salesforce case to an issue; the workspace needs that integration",
        {
            "issue_id": _issue_ref(),
            "url": _str("Salesforce case URL"),
            "title": _str("Title to show instead of the unfurled one"),
        },
        ["issue_id", "url"],
        "write",
    ),
    _cap(
        "linear.sync_attachment_to_slack",
        "Start syncing a linked Slack message thread with the issue's comments",
        {"attachment_id": _ATTACHMENT_REF},
        ["attachment_id"],
        "write",
    ),
    _cap(
        "linear.list_all_attachments",
        "List attachments across the workspace",
        {
            "title_contains": _str("Only attachments whose title contains this text"),
            "url_contains": _str("Only attachments whose URL contains this text"),
            "source_type": _str("Only this source, such as github, slack or zendesk"),
            "creator_id": _assignee_id_prop(),
            "include_archived": _bool("Include archived attachments"),
            **_page_props(),
        },
    ),
    # Project relations (extra)
    _cap(
        "linear.get_project_relation",
        "Get one project dependency",
        {"relation_id": _PROJECT_RELATION_REF},
        ["relation_id"],
    ),
    _cap(
        "linear.create_project_relation",
        "Add a dependency between two projects or their milestones",
        {
            "project_id": _project_id_prop(),
            "related_project_id": _project_id_prop(),
            **_PROJECT_RELATION_PROPS,
        },
        [
            "project_id",
            "related_project_id",
            "type",
            "anchor_type",
            "related_anchor_type",
        ],
        "write",
    ),
    _cap(
        "linear.update_project_relation",
        "Change a project dependency",
        {
            "relation_id": _PROJECT_RELATION_REF,
            "project_id": _project_id_prop(),
            "related_project_id": _project_id_prop(),
            **_PROJECT_RELATION_PROPS,
        },
        ["relation_id"],
        "write",
    ),
    # External users, notification channels, invites
    _cap(
        "linear.list_external_users",
        "List people from integrations who act in Linear without an account",
        {"include_archived": _bool("Include archived external users"), **_page_props()},
    ),
    _cap(
        "linear.get_external_user",
        "Get a user from a connected tool, such as Slack, with name and email",
        {"external_user_id": _str("External user ID from linear.list_external_users")},
        ["external_user_id"],
    ),
    _cap(
        "linear.set_notification_channel",
        "Turn one notification category on or off for one delivery channel",
        {
            "category": _enum("Notification category", _NOTIFICATION_CATEGORIES),
            "channel": _enum(
                "Delivery channel", ("desktop", "email", "mobile", "slack")
            ),
            "subscribe": _bool("true to receive, false to mute"),
        },
        ["category", "channel", "subscribe"],
        "write",
    ),
    _cap(
        "linear.resend_organization_invite_by_email",
        "Email a pending invite again, found by the invitee's address",
        {"email": _str("Email address the invite was sent to")},
        ["email"],
        "admin",
    ),
]


def _integration_id_prop():
    return {
        "type": "string",
        "description": "Integration ID from linear.list_integrations",
        "x-enum-from": "linear.list_integrations",
        "x-enum-value-path": "$.integrations[*].id",
        "x-enum-label-path": "$.integrations[*].service",
    }


def _agent_skill_id_prop():
    return {
        "type": "string",
        "description": "Agent skill ID from linear.list_agent_skills",
        "x-enum-from": "linear.list_agent_skills",
        "x-enum-value-path": "$.agent_skills[*].id",
        "x-enum-label-path": "$.agent_skills[*].title",
    }


def _agent_session_id_prop():
    return {
        "type": "string",
        "description": "Agent session ID from linear.list_agent_sessions",
        "x-enum-from": "linear.list_agent_sessions",
        "x-enum-value-path": "$.agent_sessions[*].id",
        "x-enum-label-path": "$.agent_sessions[*].summary",
    }


_WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
_SECURITY_ROLES = ("owner", "admin", "user", "guest")
_SECURITY_ROLE_SETTINGS = (
    ("admin_management_role", "Minimum role to grant or revoke admin"),
    ("agent_guidance_role", "Minimum role to manage agent guidance"),
    ("api_settings_role", "Minimum role to manage API settings"),
    ("automation_management_role", "Minimum role to manage workspace loops"),
    ("import_role", "Minimum role to import data"),
    ("integration_creation_role", "Minimum role to install integrations"),
    ("invitations_role", "Minimum role to invite members"),
    ("label_management_role", "Minimum role to manage workspace labels"),
    ("personal_api_keys_role", "Minimum role to create personal API keys"),
    ("pinned_view_management_role", "Minimum role to pin views on workspace pages"),
    ("team_creation_role", "Minimum role to create teams"),
    ("template_management_role", "Minimum role to manage workspace templates"),
    (
        "workspace_initiatives_role",
        "Minimum role to create initiatives without a lead team",
    ),
)
_INTEGRATION_TEMPLATE_REF = _str(
    "Integration template link ID from linear.list_integration_templates"
)
_INTEGRATION_SETTINGS_REF = _str(
    "Settings ID from integrationsSettings on a team, project or initiative"
)
_SESSION_REF = _str("Session ID from linear.list_user_sessions")
_INTEGRATION_SETTINGS_FLAG_PROPS = {
    "slack_issue_added_to_triage": _bool("Post to Slack when an issue enters triage"),
    "slack_issue_added_to_view": _bool("Post to Slack when an issue joins the view"),
    "slack_issue_new_comment": _bool("Post to Slack on new issue comments"),
    "slack_issue_sla_breached": _bool("Post to Slack when an SLA is breached"),
    "slack_issue_sla_high_risk": _bool("Post to Slack when an SLA is at high risk"),
    "slack_issue_status_changed_all": _bool("Post to Slack on any issue status change"),
    "slack_issue_status_changed_done": _bool("Post to Slack when an issue is done"),
    "slack_project_comment_created": _bool("Post to Slack on new project comments"),
    "slack_project_update_created": _bool("Post project updates to Slack"),
    "slack_project_update_created_to_team": _bool(
        "Post project updates to team Slack channels"
    ),
    "slack_project_update_created_to_workspace": _bool(
        "Post project updates to the workspace Slack channel"
    ),
    "slack_initiative_comment_created": _bool(
        "Post to Slack on new initiative comments"
    ),
    "slack_initiative_update_created": _bool("Post initiative updates to Slack"),
    "microsoft_teams_project_update_created": _bool(
        "Post project updates to Microsoft Teams"
    ),
}
_AGENT_SKILL_PROPS = {
    "title": _str("Skill title"),
    "body": _str("Skill instructions in Markdown"),
    "icon": _str("Skill icon name or emoji"),
    "color": _str("Icon color as a hex code"),
    "team_id": _team_id_prop(),
}

CAPABILITIES += [
    # Workspace admin
    _cap(
        "linear.update_organization",
        "Change workspace settings such as name, URL key and Git branch format",
        {
            "name": _str("Workspace name"),
            "url_key": _str("Workspace URL key; changing it changes every Linear URL"),
            "logo_url": _str("Public URL of the workspace logo"),
            "git_branch_format": _str(
                "Branch name format, such as {username}/{issueIdentifier}"
            ),
            "git_linkback_messages_enabled": _bool(
                "Post Linear links back on private repo pull requests"
            ),
            "git_public_linkback_messages_enabled": _bool(
                "Post Linear links back on public repo pull requests"
            ),
            "fiscal_year_start_month": _num(
                "Fiscal year start month, numbered as in linear.get_organization"
            ),
            "roadmap_enabled": _bool("Turn on the roadmap"),
            "feed_enabled": _bool("Turn on the updates feed"),
            "project_update_reminder_frequency_in_weeks": _int(
                "Weeks between project update reminders", 0
            ),
            "project_update_reminders_day": _enum(
                "Weekday project update reminders go out", _WEEKDAYS
            ),
            "project_update_reminders_hour": _int(
                "Hour of day project update reminders go out, 0 to 23", 0, 23
            ),
            "oauth_app_review": _bool("Require admin approval for new OAuth apps"),
            "restrict_agent_invocation_to_members": _bool(
                "Let only full members, not guests, invoke agents"
            ),
            "ai_discussion_summaries_enabled": _bool(
                "Turn on AI summaries of issue discussions"
            ),
            "ai_thread_summaries_enabled": _bool(
                "Turn on AI summaries of resolved comment threads"
            ),
            "allowed_file_upload_content_types": _str_list(
                "MIME types members may upload, such as image/png"
            ),
            "default_feed_summary_schedule": _enum(
                "How often feed summaries are generated by default",
                ("daily", "weekly", "never"),
            ),
            "git_linkback_descriptions_enabled": _bool(
                "Include issue descriptions in Git linkback messages"
            ),
            "hipaa_compliance_enabled": _bool("Turn on HIPAA compliance mode"),
            "pull_request_issue_mode": _enum(
                "How Linear links issues to pull requests that have none",
                ("off", "suggest", "autoOnMerge"),
            ),
            "pull_request_tour_enabled": _bool(
                "Generate AI guides for new pull requests"
            ),
            "reduced_personal_information": _bool(
                "Share less customer data in support attachments"
            ),
            "slack_project_channel_integration_id": _integration_id_prop(),
            "slack_project_channel_prefix": _enum(
                "Prefix for auto-created Slack project channels",
                ("p-", "proj-", "project-"),
            ),
            "suggested_branch_name_enabled": _bool(
                "Include a suggested Git branch name in copy and coding prompts"
            ),
            "auth_settings": {
                "type": "object",
                "description": "Sign-in rules for the workspace",
                "properties": {
                    "allowed_auth_services": _str_list(
                        "Allowed sign-in methods, such as google; empty allows all"
                    ),
                    "disable_auth_service_bypass": _bool(
                        "Stop admins and owners from bypassing sign-in rules"
                    ),
                    "hide_non_primary_organizations": _bool(
                        "Hide other workspaces at signup for matching email domains"
                    ),
                },
            },
            "security_settings": {
                "type": "object",
                "description": "Minimum role needed for each workspace action",
                "properties": {
                    name: _enum(description, _SECURITY_ROLES)
                    for name, description in _SECURITY_ROLE_SETTINGS
                },
            },
        },
        None,
        "admin",
    ),
    _cap(
        "linear.export_workspace_csv",
        "Email the caller a CSV export of the workspace's issues",
        {
            "include_private_team_ids": {
                "type": "array",
                "items": _team_id_prop(),
                "description": "Private teams to include in the export",
            },
            "include_restricted_team_ids": {
                "type": "array",
                "items": _team_id_prop(),
                "description": "Restricted teams to include in the export",
            },
        },
        None,
        "admin",
    ),
    _cap(
        "linear.list_sessions",
        "List the viewer's active sign-in sessions",
    ),
    _cap(
        "linear.list_user_sessions",
        "List a member's active sign-in sessions",
        {"user_id": _assignee_id_prop()},
        ["user_id"],
        "admin",
        False,
    ),
    _cap(
        "linear.revoke_user_session",
        "Sign a member out of one session",
        {"user_id": _assignee_id_prop(), "session_id": _SESSION_REF},
        ["user_id", "session_id"],
        "admin",
    ),
    _cap(
        "linear.revoke_all_user_sessions",
        "Sign a member out of every session",
        {"user_id": _assignee_id_prop()},
        ["user_id"],
        "admin",
    ),
    _cap(
        "linear.list_quotas",
        "List the workspace's resource quotas and limits",
        {
            "scope": _enum(
                "Only quotas of this scope",
                ("workspace", "team", "project", "initiative"),
            ),
            **_page_props(),
        },
    ),
    _cap(
        "linear.list_usage_alerts",
        "List usage-based billing alerts",
        {"include_archived": _bool("Include resolved alerts"), **_page_props()},
    ),
    _cap(
        "linear.get_usage_alert",
        "Get one usage-based billing alert",
        {"alert_id": _str("Alert ID from linear.list_usage_alerts")},
        ["alert_id"],
    ),
    # Integrations
    _cap(
        "linear.list_integrations",
        "List installed integrations",
        {
            "service": _str(
                "Only this service, such as github or slack; pages ahead until one matches"
            ),
            "include_archived": _bool("Include archived integrations"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_integration",
        "Get one installed integration",
        {"integration_id": _integration_id_prop()},
        ["integration_id"],
    ),
    _cap(
        "linear.check_integration_scopes",
        "Check whether an integration was granted the given scopes",
        {
            "integration_id": _integration_id_prop(),
            "scopes": _str_list("Scopes of the external service to check for"),
        },
        ["integration_id", "scopes"],
    ),
    _cap(
        "linear.archive_integration",
        "Archive an installed integration",
        {"integration_id": _integration_id_prop()},
        ["integration_id"],
        "admin",
    ),
    _cap(
        "linear.delete_integration",
        "Uninstall an integration",
        {
            "integration_id": _integration_id_prop(),
            "skip_installation_deletion": _bool(
                "Leave the app installed on the external service"
            ),
        },
        ["integration_id"],
        "admin",
    ),
    _cap(
        "linear.list_integration_templates",
        "List templates linked to integrations, such as Slack channel templates",
        {"include_archived": _bool("Include archived links"), **_page_props()},
    ),
    _cap(
        "linear.get_integration_template",
        "Get one integration template link",
        {"integration_template_id": _INTEGRATION_TEMPLATE_REF},
        ["integration_template_id"],
    ),
    _cap(
        "linear.create_integration_template",
        "Link a template to an integration, optionally for one external entity",
        {
            "integration_id": _integration_id_prop(),
            "template_id": _template_id_prop(),
            "foreign_entity_id": _str(
                "ID in the external service, such as a channel ID"
            ),
        },
        ["integration_id", "template_id"],
        "write",
    ),
    _cap(
        "linear.delete_integration_template",
        "Unlink a template from an integration",
        {"integration_template_id": _INTEGRATION_TEMPLATE_REF},
        ["integration_template_id"],
        "write",
    ),
    _cap(
        "linear.list_templates_for_integration",
        "List templates tied to an integration type",
        {"integration_type": _str("Integration service, such as slack or intercom")},
        ["integration_type"],
    ),
    _cap(
        "linear.get_integration_settings",
        "Get Slack and Teams notification settings by ID",
        {"settings_id": _INTEGRATION_SETTINGS_REF},
        ["settings_id"],
    ),
    _cap(
        "linear.create_integration_settings",
        "Set Slack and Teams notifications for one team, project, initiative or view",
        {
            "team_id": _team_id_prop(),
            "project_id": _project_id_prop(),
            "initiative_id": _initiative_id_prop(),
            "custom_view_id": _custom_view_id_prop(),
            "context_view_type": _enum(
                "Team view the settings belong to", _CONTEXT_VIEW_TYPES
            ),
            **_INTEGRATION_SETTINGS_FLAG_PROPS,
        },
        None,
        "write",
    ),
    _cap(
        "linear.update_integration_settings",
        "Change Slack and Teams notification settings",
        {"settings_id": _INTEGRATION_SETTINGS_REF, **_INTEGRATION_SETTINGS_FLAG_PROPS},
        ["settings_id"],
        "write",
    ),
    # Agent skills, sessions and activities
    _cap(
        "linear.list_agent_skills",
        "List agent skills, optionally by owner, team or sharing",
        {
            "owner_id": _assignee_id_prop(),
            "team_id": _team_id_prop(),
            "shared": _bool("Only shared (true) or private (false) skills"),
            "include_archived": _bool("Include archived skills"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_agent_skill",
        "Get one agent skill with its instructions",
        {"skill_id": _agent_skill_id_prop()},
        ["skill_id"],
    ),
    _cap(
        "linear.create_agent_skill",
        "Create a reusable agent skill with a title, Markdown body and optional team",
        _AGENT_SKILL_PROPS,
        ["body"],
        "write",
    ),
    _cap(
        "linear.update_agent_skill",
        "Change an agent skill's title, body, icon, color or team",
        {"skill_id": _agent_skill_id_prop(), **_AGENT_SKILL_PROPS},
        ["skill_id"],
        "write",
    ),
    _cap(
        "linear.delete_agent_skill",
        "Delete an agent skill for everyone it is shared with",
        {"skill_id": _agent_skill_id_prop()},
        ["skill_id"],
        "write",
    ),
    _cap(
        "linear.list_agent_sessions",
        "Agent sessions with status, summary, issue and the app user that ran them",
        {"include_archived": _bool("Include archived sessions"), **_page_props()},
    ),
    _cap(
        "linear.get_agent_session",
        "Get an agent session with its plan",
        {"session_id": _agent_session_id_prop()},
        ["session_id"],
    ),
    _cap(
        "linear.list_agent_activities",
        "List agent activities, optionally for one session",
        {
            "session_id": _agent_session_id_prop(),
            "type": _str("Only this content type, such as thought, action or response"),
            "include_archived": _bool("Include archived activities"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.get_agent_activity",
        "Get one agent activity: its signal and content, such as an action or reply",
        {"activity_id": _str("Activity ID from linear.list_agent_activities")},
        ["activity_id"],
    ),
]


CAPABILITIES += [
    # Workspace-wide lists and account extras
    _cap(
        "linear.list_all_issue_relations",
        "List issue relations across the whole workspace",
        {"include_archived": _bool("Include archived relations"), **_page_props()},
    ),
    _cap(
        "linear.list_all_workflow_states",
        "List workflow states across all teams",
        {
            "team_id": _team_id_prop(),
            "type": _enum("Only states of this type", _WORKFLOW_STATE_TYPES),
            "include_archived": _bool("Include archived states"),
            **_page_props(),
        },
    ),
    _cap(
        "linear.update_inbox_notification",
        "Mark an inbox notification stack read or snooze it",
        {
            "notification_id": _NOTIFICATION_REF,
            "read": _bool("True marks the stack read, false marks it unread"),
            "snoozed_until_at": _datetime("Snooze the stack until this time, ISO 8601"),
            "unsnooze": _bool("Clear the snooze on the stack"),
        },
        ["notification_id"],
        "write",
    ),
    _cap(
        "linear.get_dependency_package_metadata",
        "Look up registry license, publish date and downloads for package versions",
        {
            "packages": {
                "type": "array",
                "minItems": 1,
                "maxItems": 500,
                "description": "Package versions to look up, up to 500",
                "items": {
                    "type": "object",
                    "properties": {
                        "ecosystem": _enum(
                            "Package registry, defaults to npm", ("npm",)
                        ),
                        "name": _str("Package name, such as react"),
                        "version": _str("Package version, such as 18.3.1"),
                    },
                    "required": ["name", "version"],
                },
            }
        },
        ["packages"],
    ),
    _cap(
        "linear.disconnect_external_user",
        "Disconnect a linked external account, such as Jira, from the viewer",
        {
            "service": _str("External service to disconnect, such as jira"),
            "integration_id": _integration_id_prop(),
        },
        ["service"],
        "write",
    ),
    _cap(
        "linear.request_integration",
        "Ask Linear to build an integration that is not available yet",
        {
            "name": _str("Name of the integration you want"),
            "email": _str("Email Linear can reach you at about the request"),
        },
        ["name"],
        "write",
    ),
]


CAPABILITIES += [
    # Integration maintenance
    _cap(
        "linear.list_archived_integrations",
        "List GitHub integrations archived in the last 30 days",
    ),
    _cap(
        "linear.refresh_github_import",
        "Refresh the repository data of a GitHub import integration",
        {"integration_id": _integration_id_prop()},
        ["integration_id"],
        "admin",
    ),
    _cap(
        "linear.remove_github_code_access",
        "Remove code access from a GitHub integration, keeping the basic app",
        {"integration_id": _integration_id_prop()},
        ["integration_id"],
        "admin",
    ),
    _cap(
        "linear.test_gitlab_connection",
        "Test a self-hosted GitLab connection and clear its auth errors on success",
        {"integration_id": _integration_id_prop()},
        ["integration_id"],
        "admin",
    ),
    _cap(
        "linear.set_gitlab_token_rotation",
        "Turn automatic GitLab token rotation on or off",
        {
            "integration_id": _integration_id_prop(),
            "enabled": _bool("True turns automatic rotation on"),
        },
        ["integration_id", "enabled"],
        "admin",
    ),
    _cap(
        "linear.rotate_gitlab_token",
        "Rotate the GitLab token now, revoking the previous one",
        {"integration_id": _integration_id_prop()},
        ["integration_id"],
        "admin",
    ),
    _cap(
        "linear.refresh_slack_team_name",
        "Refresh the Slack workspace name stored on a Slack or Asks integration",
        {"integration_id": _integration_id_prop()},
        ["integration_id"],
        "admin",
    ),
    _cap(
        "linear.refresh_google_sheets",
        "Push fresh data to a Google Sheets export integration now",
        {
            "integration_id": _integration_id_prop(),
            "export_type": _str("Export to refresh, as named on the integration"),
        },
        ["integration_id"],
        "admin",
    ),
    _cap(
        "linear.disconnect_intercom",
        "Remove the workspace's Intercom integration; needs admin",
        None,
        None,
        "admin",
    ),
    _cap(
        "linear.unlink_user_identity_provider",
        "Unlink a guest from their identity provider when SCIM is on",
        {"user_id": _assignee_id_prop()},
        ["user_id"],
        "admin",
    ),
]


_SCOPE_BY_NAME = {option["scope"]: option for option in _SCOPE_OPTIONS}
for _capability in CAPABILITIES:
    _listed = _SCOPE_BY_NAME[_capability["required_scopes"][0]]["capabilities"]
    if _capability["capability_id"] not in _listed:
        _listed.append(_capability["capability_id"])
