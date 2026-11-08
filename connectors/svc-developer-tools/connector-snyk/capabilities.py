"""Snyk connector capability declarations.

Auth: API token (FlowAPIKey). Credentials shape: ``{"api_token": "<token>"}``.

Snyk tokens are account-level (or service account); the API does not
expose token scopes to capability-level declarations. ``required_scopes``
is left empty — capability deny / parameter allowlist is the
permissioning lever.

The REST API requires a pinned ``version`` query param; the adapter
sends ``2024-10-15`` on every request.
"""


def _org_id_prop():
    return {
        "type": "string",
        "format": "uuid",
        "description": "Snyk organization UUID",
        "x-enum-from": "snyk.list_orgs",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].attributes.name",
    }


def _project_id_prop(description="Snyk project UUID"):
    return {
        "type": "string",
        "format": "uuid",
        "description": description,
        "x-enum-from": "snyk.list_projects",
        "x-enum-from-args": {"org_id": "$param:org_id"},
        "x-enum-depends-on": ["org_id"],
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].attributes.name",
    }


_LIMIT_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 100,
}


def _cap(capability_id, description, properties=None, required=(), destructive=False):
    cap = {
        "capability_id": capability_id,
        "provider": "snyk",
        "description": description,
        "parameter_schema": {"type": "object", "properties": properties or {}},
        "required_scopes": [],
    }
    if required:
        cap["parameter_schema"]["required"] = list(required)
    if destructive:
        cap["destructive"] = True
    return cap


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _bool(description, **extra):
    return {"type": "boolean", "description": description, **extra}


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _str_list(description, **extra):
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": description,
        **extra,
    }


def _enum_ref(capability_id, description, value_path, label_path, depends_on=()):
    prop = {
        "type": "string",
        "description": description,
        "x-enum-from": capability_id,
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
    }
    if depends_on:
        prop["x-enum-from-args"] = {k: f"$param:{k}" for k in depends_on}
        prop["x-enum-depends-on"] = list(depends_on)
    return prop


def _org():
    return _org_id_prop()


def _project(description="Snyk project UUID, from snyk.list_projects."):
    return _project_id_prop(description)


def _group():
    return _enum_ref(
        "snyk.list_groups",
        "Snyk group UUID, from snyk.list_groups.",
        "$.data[*].id",
        "$.data[*].attributes.name",
    )


def _tenant():
    return _enum_ref(
        "snyk.list_tenants",
        "Snyk tenant UUID, from snyk.list_tenants.",
        "$.data[*].id",
        "$.data[*].attributes.name",
    )


def _org_scoped(capability_id, description, label_path="$.data[*].attributes.name"):
    return _enum_ref(
        capability_id, description, "$.data[*].id", label_path, ("org_id",)
    )


def _group_scoped(capability_id, description, label_path="$.data[*].attributes.name"):
    return _enum_ref(
        capability_id, description, "$.data[*].id", label_path, ("group_id",)
    )


def _paging(minimum=10, step=10):
    limit = {
        "type": "integer",
        "minimum": minimum,
        "maximum": 100,
        "default": 100,
        "description": f"Page size, {minimum} to 100.",
    }
    if step > 1:
        limit["multipleOf"] = step
        limit["description"] = f"Page size, {minimum} to 100 in steps of {step}."
    return {
        "limit": limit,
        "starting_after": _str("Cursor from a previous response's next_cursor."),
    }


def _v1_paging():
    return {
        "page": _int("Page number, starting at 1.", minimum=1),
        "per_page": _int("Results per page.", minimum=1, maximum=1000),
    }


def _ids(description, max_items=100):
    return {
        "type": "array",
        "items": {"type": "string", "format": "uuid"},
        "minItems": 1,
        "maxItems": max_items,
        "description": description,
    }


_SEVERITY = ["critical", "high", "medium", "low"]
_ISSUE_TYPES = ["package_vulnerability", "license", "cloud", "code", "custom", "config"]
_ENVIRONMENTS = [
    "frontend",
    "backend",
    "internal",
    "external",
    "mobile",
    "saas",
    "onprem",
    "hosted",
    "distributed",
]
_LIFECYCLES = ["production", "development", "sandbox"]
_TARGET_SOURCE_TYPES = [
    "bitbucket-server",
    "gitlab",
    "github-enterprise",
    "bitbucket-cloud",
    "bitbucket-connect-app",
    "azure-repos",
    "github",
    "github-cloud-app",
    "github-server-app",
    "cli",
    "docker-hub",
    "in-memory-fs",
    "acr",
    "ecr",
    "gcr",
    "artifactory-cr",
    "harbor-cr",
    "quay-cr",
    "github-cr",
    "nexus-cr",
    "nexus-private-repo",
    "digitalocean-cr",
    "gitlab-cr",
    "google-artifact-cr",
    "heroku",
    "kubernetes",
    "api",
    "aws-lambda",
    "azure-functions",
    "cloud-foundry",
    "pivotal",
    "ibm-cloud",
    "terraform-cloud",
]
_INVENTORY_META_FIELDS = [
    "count",
    "created_at",
    "last_seen_at",
    "updated_at",
    "risk_score",
    "issues",
    "labels",
    "tags",
    "built_at",
    "all",
]


def _enum_list(values, description):
    return {
        "type": "array",
        "items": {"type": "string", "enum": values},
        "description": description,
    }


def _issue_filters():
    return {
        "scan_item.id": _str(
            "Project or environment UUID to filter by, from snyk.list_projects."
        ),
        "scan_item.type": {
            "type": "string",
            "enum": ["project", "environment"],
            "description": "Type of scan item given in scan_item.id.",
        },
        "type": {
            "type": "string",
            "enum": _ISSUE_TYPES,
            "description": "Issue type to filter by.",
        },
        "effective_severity_level": {
            "type": "string",
            "enum": _SEVERITY + ["info"],
            "description": "Severity to filter by.",
        },
        "status": {
            "type": "string",
            "enum": ["open", "resolved"],
            "description": "Issue status to filter by.",
        },
        "ignored": _bool("Only ignored issues when true, only unignored when false."),
        "created_after": _str(
            "Only issues created after this time.", format="date-time"
        ),
        "created_before": _str(
            "Only issues created before this time.", format="date-time"
        ),
        "updated_after": _str(
            "Only issues updated after this time.", format="date-time"
        ),
        "updated_before": _str(
            "Only issues updated before this time.", format="date-time"
        ),
        "include_code_flows": _bool("Include Snyk Code data flow details."),
    }


def _aggregated_issue_filters():
    return {
        "type": "object",
        "description": "Filters for the aggregated issue list.",
        "properties": {
            "severities": {
                "type": "array",
                "items": {"type": "string", "enum": _SEVERITY},
            },
            "exploitMaturity": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "mature",
                        "proof-of-concept",
                        "no-known-exploit",
                        "no-data",
                    ],
                },
            },
            "types": {
                "type": "array",
                "items": {"type": "string", "enum": ["vuln", "license"]},
            },
            "ignored": {"type": "boolean"},
            "patched": {"type": "boolean"},
            "priority": {
                "type": "object",
                "properties": {
                    "score": {
                        "type": "object",
                        "properties": {
                            "min": {"type": "number"},
                            "max": {"type": "number"},
                        },
                    }
                },
            },
        },
    }


def _membership_filters():
    return {
        "email": _str("Filter by member email."),
        "user_id": _str("Filter by user UUID.", format="uuid"),
        "username": _str("Filter by username."),
        "role_name": _str("Filter by role name, for example admin or collaborator."),
        "sort_by": {
            "type": "string",
            "enum": ["username", "user_display_name", "email", "login_method", "role"],
            "description": "Field to sort members by.",
        },
        "sort_order": {
            "type": "string",
            "enum": ["ASC", "DESC"],
            "description": "Sort direction.",
        },
    }


def _audit_filters():
    return {
        "from": _str(
            "Start of the search window. Defaults to the start of today.",
            format="date-time",
        ),
        "to": _str("End of the search window. Defaults to now.", format="date-time"),
        "size": _int("Number of events per page, 1 to 100.", minimum=1, maximum=100),
        "sort_order": {
            "type": "string",
            "enum": ["ASC", "DESC"],
            "description": "Sort events by time.",
        },
        "user_id": _str("Only events by this user UUID.", format="uuid"),
        "events": _str_list("Only these event names, for example org.project.add."),
        "exclude_events": _str_list("Event names to leave out."),
        "cursor": _str("Cursor from a previous response's next_cursor."),
    }


def _export_props(group=False):
    range_prop = {
        "type": "object",
        "properties": {
            "from": {"type": "string", "format": "date-time"},
            "to": {"type": "string", "format": "date-time"},
        },
    }
    props = {
        "dataset": {
            "type": "string",
            "enum": ["issues", "usage"],
            "description": "Dataset to export.",
        },
        "columns": _str_list(
            "Columns to include. Leave empty for the dataset defaults."
        ),
        "formats": {
            "type": "array",
            "items": {"type": "string", "enum": ["csv"]},
            "description": "Output formats. Only csv is supported.",
        },
        "filters": {
            "type": "object",
            "description": "Export filters such as introduced or updated date ranges.",
            "properties": {
                "introduced": range_prop,
                "updated": range_prop,
                "event": range_prop,
                "event_type": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["new", "persisting", "fixed"]},
                },
                "cve": {"type": "array", "items": {"type": "string"}},
                "nvd_severity": {"type": "array", "items": {"type": "string"}},
                "effective_severity": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
                    },
                },
                "issue_status": {"type": "array", "items": {"type": "string"}},
                "issue_type": {"type": "array", "items": {"type": "string"}},
                "project_type": {"type": "array", "items": {"type": "string"}},
                "project_origin": {"type": "array", "items": {"type": "string"}},
                "project_tags": {"type": "array", "items": {"type": "string"}},
                "empty_project_tags": {
                    "type": "string",
                    "enum": ["include", "exclude", "only"],
                },
                "project_target_display_name": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "project_target_ref": {"type": "array", "items": {"type": "string"}},
                "git_repo": {"type": "array", "items": {"type": "string"}},
                "git_branch": {"type": "array", "items": {"type": "string"}},
                "reachability": {"type": "array", "items": {"type": "string"}},
                "sdlc_stage": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["IDE", "CLI", "MCP", "OTHER"]},
                },
                "test_user_email": {"type": "array", "items": {"type": "string"}},
                "environment": {"type": "array", "items": {"type": "string"}},
                "lifecycle": {"type": "array", "items": {"type": "string"}},
                "product_name": {"type": "array", "items": {"type": "string"}},
                "is_suppressed": {"type": "boolean"},
            },
        },
        "url_expiration_seconds": _int(
            "Lifetime of the download links in seconds, up to 3600.",
            minimum=1,
            maximum=3600,
        ),
        "include_deleted": _bool("Include deleted projects."),
        "include_deactivated": _bool("Include deactivated projects."),
    }
    if group:
        props["filters"]["properties"]["orgs"] = {
            "type": "array",
            "items": {"type": "string", "format": "uuid"},
            "description": "Org UUIDs to include, from snyk.list_group_orgs.",
        }
    return props


def _service_account_create_props():
    return {
        "name": _str("Display name for the service account."),
        "role_id": _str(
            "Role UUID to grant, from snyk.list_group_roles.", format="uuid"
        ),
        "auth_type": {
            "type": "string",
            "enum": [
                "api_key",
                "oauth_client_secret",
                "oauth_private_key_jwt",
                "access_token",
            ],
            "description": "How the service account authenticates.",
        },
        "jwks_url": _str("JWKS URL. Required when auth_type is oauth_private_key_jwt."),
        "access_token_ttl_seconds": _int(
            "OAuth access token lifetime in seconds.", minimum=3600, maximum=86400
        ),
        "access_token_expires_at": _str(
            "Expiry for access_token auth type.", format="date-time"
        ),
    }


def _iac_props():
    return {
        "custom_rules_enabled": _bool("Turn IaC custom rules on or off."),
        "oci_registry_url": _str(
            "OCI registry URL that holds the custom rules bundle."
        ),
        "oci_registry_tag": _str("Tag of the custom rules bundle in the OCI registry."),
    }


def _slack_props():
    return {
        "bot_id": _str("Slack app bot UUID shown in the Snyk Slack app settings."),
        "severity_threshold": {
            "type": "string",
            "enum": ["low", "medium", "high", "critical"],
            "description": "Minimum severity that triggers a message.",
        },
        "target_channel_id": _str("Slack channel ID, from snyk.list_slack_channels."),
    }


def _notification_settings():
    toggle = {"type": "object", "properties": {"enabled": {"type": "boolean"}}}
    return {
        "type": "object",
        "description": "Notification settings keyed by notification type.",
        "properties": {
            "new-issues-remediations": {
                "type": "object",
                "properties": {
                    "enabled": {"type": "boolean"},
                    "issueSeverity": {"type": "string", "enum": ["all", "high"]},
                    "issueType": {
                        "type": "string",
                        "enum": ["all", "vuln", "license", "none"],
                    },
                },
            },
            "project-imported": toggle,
            "test-limit": toggle,
            "weekly-report": toggle,
            "request-updates": toggle,
            "pending-requests": toggle,
        },
    }


def _pr_settings(include_integration_fields):
    props = {
        "autoDepUpgradeEnabled": {"type": "boolean"},
        "autoDepUpgradeIgnoredDependencies": {
            "type": "array",
            "items": {"type": "string"},
        },
        "autoDepUpgradeMinAge": {"type": "number"},
        "autoDepUpgradeLimit": {"type": "number"},
        "pullRequestFailOnAnyVulns": {"type": "boolean"},
        "pullRequestFailOnlyForHighSeverity": {"type": "boolean"},
        "pullRequestTestEnabled": {"type": "boolean"},
        "pullRequestAssignment": {"type": "object"},
    }
    if include_integration_fields:
        props.update(
            {
                "pullRequestTestCodeEnabled": {"type": "boolean"},
                "pullRequestTestCodeSeverity": {"type": "string"},
                "pullRequestTestSecretsEnabled": {"type": "boolean"},
                "pullRequestTestSecretsSeverity": {"type": "string"},
                "dockerfileSCMEnabled": {"type": "boolean"},
                "autoRemediationPrs": {
                    "type": "object",
                    "properties": {
                        "backlogPrsEnabled": {"type": "boolean"},
                        "backlogPrStrategy": {
                            "type": "string",
                            "enum": ["vuln", "dependency"],
                        },
                        "freshPrsEnabled": {"type": "boolean"},
                        "usePatchRemediation": {"type": "boolean"},
                    },
                },
                "manualRemediationPrs": {
                    "type": "object",
                    "properties": {"usePatchRemediation": {"type": "boolean"}},
                },
            }
        )
    else:
        props["autoRemediationPrs"] = {
            "type": "object",
            "properties": {
                "freshPrsEnabled": {"type": "boolean"},
                "backlogPrsEnabled": {"type": "boolean"},
                "usePatchRemediation": {"type": "boolean"},
            },
        }
    return {
        "type": "object",
        "description": "Settings to change. Omitted keys keep their current value.",
        "properties": props,
    }


def _reporting_filters(extra=None, only=None):
    props = {
        "orgs": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Org UUIDs to report on, from snyk.list_orgs.",
        },
        "severity": {"type": "array", "items": {"type": "string", "enum": _SEVERITY}},
        "types": {
            "type": "array",
            "items": {"type": "string", "enum": ["vuln", "license", "configuration"]},
        },
        "languages": {"type": "array", "items": {"type": "string"}},
        "projects": {"type": "array", "items": {"type": "string"}},
        "ignored": {"type": "boolean"},
        "patched": {"type": "boolean"},
        "fixable": {"type": "boolean"},
        "isUpgradable": {"type": "boolean"},
        "isPatchable": {"type": "boolean"},
        "isPinnable": {"type": "boolean"},
        "priorityScore": {
            "type": "object",
            "properties": {"min": {"type": "number"}, "max": {"type": "number"}},
        },
    }
    if only:
        props = {k: v for k, v in props.items() if k in only}
    props.update(extra or {})
    return {
        "type": "object",
        "description": "Report filters. orgs is required.",
        "properties": props,
        "required": ["orgs"],
    }


_PROJECT_COUNT_FILTERS = ("orgs", "languages", "projects")


def _reporting_window():
    return {
        "from": _str("Start date, YYYY-MM-DD.", format="date"),
        "to": _str("End date, YYYY-MM-DD.", format="date"),
    }


def _reporting_group_by(values):
    return {
        "group_by": {
            "type": "string",
            "enum": values,
            "description": "Field to group the counts by.",
        }
    }


def _reporting_sort():
    return {
        "sort_by": {
            "type": "string",
            "enum": [
                "severity",
                "issueTitle",
                "projectName",
                "isFixed",
                "isPatched",
                "isIgnored",
                "introducedDate",
                "isUpgradable",
                "isPatchable",
                "priorityScore",
            ],
            "description": "Field to sort issues by.",
        },
        "order": {
            "type": "string",
            "enum": ["asc", "desc"],
            "description": "Sort direction.",
        },
    }


def _dependency_filters(with_status):
    props = {
        "languages": {"type": "array", "items": {"type": "string"}},
        "projects": {"type": "array", "items": {"type": "string"}},
        "dependencies": {"type": "array", "items": {"type": "string"}},
        "licenses": {"type": "array", "items": {"type": "string"}},
        "severity": {"type": "array", "items": {"type": "string", "enum": _SEVERITY}},
    }
    if with_status:
        props["depStatus"] = {"type": "string", "enum": ["deprecated", "notDeprecated"]}
    return {
        "type": "object",
        "description": "Filters by language, project, dependency, license or severity.",
        "properties": props,
    }


def _versioning_schema():
    return {
        "type": "object",
        "description": "How image tags are versioned: semver, custom regex or single selection.",
        "properties": {
            "type": {
                "type": "string",
                "enum": ["semver", "custom", "single-selection"],
            },
            "expression": {"type": "string"},
            "label": {"type": "string"},
            "is_selected": {"type": "boolean"},
        },
        "required": ["type"],
    }


def _snapshot_id(description="Snapshot UUID, from snyk.list_project_snapshots."):
    return _enum_ref(
        "snyk.list_project_snapshots",
        description,
        "$.snapshots[*].id",
        "$.snapshots[*].created",
        ("org_id", "project_id"),
    )


def _webhook_id():
    return _enum_ref(
        "snyk.list_webhooks",
        "Webhook UUID, from snyk.list_webhooks.",
        "$.webhooks[*].id",
        "$.webhooks[*].url",
        ("org_id",),
    )


def _v1_issue_id(
    description="Issue ID such as SNYK-JS-LODASH-567746, from snyk.list_project_issues.",
):
    return _str(description)


def _ignore_entry():
    return {
        "type": "object",
        "properties": {
            "ignorePath": {"type": "string"},
            "reason": {"type": "string"},
            "reasonType": {
                "type": "string",
                "enum": ["not-vulnerable", "wont-fix", "temporary-ignore"],
            },
            "disregardIfFixable": {"type": "boolean"},
            "expires": {"type": "string", "format": "date-time"},
        },
        "required": ["disregardIfFixable"],
    }


def _dep_graph():
    return {
        "type": "object",
        "description": "Snyk dep graph JSON with schemaVersion, pkgManager, pkgs and graph.",
        "properties": {
            "schemaVersion": {"type": "string"},
            "pkgManager": {"type": "object"},
            "pkgs": {"type": "array", "items": {"type": "object"}},
            "graph": {"type": "object"},
        },
        "required": ["schemaVersion", "pkgManager", "pkgs", "graph"],
    }


_INTEGRATION_TYPES = [
    "acr",
    "artifactory-cr",
    "azure-repos",
    "bitbucket-cloud",
    "bitbucket-connect-app",
    "bitbucket-server",
    "digitalocean-cr",
    "docker-hub",
    "ecr",
    "gcr",
    "github",
    "github-cloud-app",
    "github-cr",
    "github-enterprise",
    "github-server-app",
    "gitlab",
    "gitlab-cr",
    "google-artifact-cr",
    "harbor-cr",
    "nexus-cr",
    "quay-cr",
]


CAPABILITIES = [
    # --- Identity / verify -------------------------------------------------
    {
        "capability_id": "snyk.get_self",
        "provider": "snyk",
        "description": "Identify the calling user / service account. Used by verify.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    # --- Orgs --------------------------------------------------------------
    {
        "capability_id": "snyk.list_orgs",
        "provider": "snyk",
        "description": "List Snyk orgs the token can see. Resolver source for org_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT_PROP,
                "starting_after": {"type": "string"},
                "group_id": _str(
                    "Only orgs in this group UUID, from snyk.list_groups.",
                    format="uuid",
                ),
                "is_personal": _bool(
                    "Only personal orgs when true, only non personal when false."
                ),
                "slug": _str("Only the org with this exact slug."),
                "name": _str("Only orgs whose name contains this text."),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "snyk.get_org",
        "provider": "snyk",
        "description": "Detail on a single Snyk org (settings, group membership).",
        "parameter_schema": {
            "type": "object",
            "properties": {"org_id": _org_id_prop()},
            "required": ["org_id"],
        },
        "required_scopes": [],
    },
    # --- Projects ----------------------------------------------------------
    {
        "capability_id": "snyk.list_projects",
        "provider": "snyk",
        "description": (
            "List monitored projects in an org (repos / package manifests). "
            "Resolver source for project_id."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "names": {
                    "type": "string",
                    "description": "Comma-separated name filter",
                },
                "origins": {
                    "type": "string",
                    "description": "Comma-separated SCM origins (github, gitlab, cli...)",
                },
                "types": {
                    "type": "string",
                    "description": "Comma-separated project types (npm, maven, docker...)",
                },
                "target_id": _str(
                    "Only projects of these target UUIDs, comma separated, from snyk.list_targets."
                ),
                "target_reference": _str(
                    "Only projects with this target reference, such as a branch."
                ),
                "target_file": _str("Only projects with this manifest path."),
                "target_runtime": _str("Only projects with this runtime."),
                "ids": _str("Only these project UUIDs, comma separated."),
                "names_start_with": _str(
                    "Only projects whose names start with these prefixes, comma separated."
                ),
                "tags": _str(
                    "Only projects with these key:value tags, comma separated."
                ),
                "business_criticality": _enum_list(
                    _SEVERITY, "Only projects with these business criticalities."
                ),
                "environment": _enum_list(
                    _ENVIRONMENTS, "Only projects with these environments."
                ),
                "lifecycle": _enum_list(
                    _LIFECYCLES, "Only projects with these lifecycle stages."
                ),
                "cli_monitored_before": _str(
                    "Only CLI projects monitored before this time.", format="date-time"
                ),
                "cli_monitored_after": _str(
                    "Only CLI projects monitored after this time.", format="date-time"
                ),
                "importing_user_public_id": _str(
                    "Only projects imported by these user UUIDs, comma separated."
                ),
                "limit": _LIMIT_PROP,
                "starting_after": {"type": "string"},
            },
            "required": ["org_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "snyk.get_project",
        "provider": "snyk",
        "description": "Detail on a project — settings, latest scan, target.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "project_id": _project_id_prop(),
                "expand": {
                    "type": "string",
                    "enum": ["target"],
                    "description": "Expand the target relationship in the response.",
                },
                "meta.latest_issue_counts": _bool("Include the latest issue counts."),
                "meta.latest_dependency_total": _bool(
                    "Include the latest dependency total."
                ),
            },
            "required": ["org_id", "project_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "snyk.delete_project",
        "provider": "snyk",
        "description": (
            "Stop monitoring a project (destructive). Operators may forbid "
            "this in policy."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "project_id": _project_id_prop(),
            },
            "required": ["org_id", "project_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # --- Issues ------------------------------------------------------------
    {
        "capability_id": "snyk.list_issues",
        "provider": "snyk",
        "description": (
            "List vulnerabilities and license issues for the org, optionally "
            "filtered to a project. Core capability."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "scan_item.id": _project_id_prop("Filter to a single project"),
                "scan_item.type": {
                    "type": "string",
                    "enum": ["project"],
                    "default": "project",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "package_vulnerability",
                        "license",
                        "cloud",
                        "code",
                    ],
                },
                "effective_severity_level": {
                    "type": "string",
                    "enum": ["critical", "high", "medium", "low", "info"],
                },
                "status": {"type": "string", "enum": ["open", "resolved"]},
                "ignored": {"type": "boolean"},
                "created_after": _str(
                    "Only issues created after this time.", format="date-time"
                ),
                "created_before": _str(
                    "Only issues created before this time.", format="date-time"
                ),
                "updated_after": _str(
                    "Only issues updated after this time.", format="date-time"
                ),
                "updated_before": _str(
                    "Only issues updated before this time.", format="date-time"
                ),
                "include_code_flows": _bool("Include Snyk Code data flow details."),
                "limit": _LIMIT_PROP,
                "starting_after": {"type": "string"},
            },
            "required": ["org_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "snyk.get_issue",
        "provider": "snyk",
        "description": "Detail on one issue — CVE/CWE metadata, remediation, coordinates.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "issue_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "Snyk issue UUID",
                },
                "include_code_flows": _bool("Include Snyk Code data flow details."),
            },
            "required": ["org_id", "issue_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "snyk.list_project_issues",
        "provider": "snyk",
        "description": (
            "v1-compat aggregated issues view for a project. Useful when "
            "callers already have a project handle."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "project_id": _project_id_prop(),
                "filters": {
                    "type": "object",
                    "properties": {
                        "severities": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["critical", "high", "medium", "low"],
                            },
                        },
                        "types": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["vuln", "license"],
                            },
                        },
                        "ignored": {"type": "boolean"},
                        "patched": {"type": "boolean"},
                    },
                },
                "includeDescription": {"type": "boolean", "default": False},
                "includeIntroducedThrough": {
                    "type": "boolean",
                    "default": False,
                },
            },
            "required": ["org_id", "project_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "snyk.list_dep_graph",
        "provider": "snyk",
        "description": (
            "Read the dependency graph for a project (full transitive tree). "
            "Source for 'where does X come from' answers."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "project_id": _project_id_prop(),
            },
            "required": ["org_id", "project_id"],
        },
        "required_scopes": [],
    },
    # --- Ignores -----------------------------------------------------------
    {
        "capability_id": "snyk.list_ignores",
        "provider": "snyk",
        "description": "List active ignores on a project (snoozes, accepted risk).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "project_id": _project_id_prop(),
            },
            "required": ["org_id", "project_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "snyk.add_ignore",
        "provider": "snyk",
        "description": "Ignore an issue on a project (snooze or accept).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "project_id": _project_id_prop(),
                "issue_id": {"type": "string"},
                "reason": {"type": "string", "maxLength": 1000},
                "reasonType": {
                    "type": "string",
                    "enum": [
                        "not-vulnerable",
                        "wont-fix",
                        "temporary-ignore",
                    ],
                },
                "disregardIfFixable": {"type": "boolean", "default": False},
                "expires": {"type": "string", "format": "date-time"},
            },
            "required": ["org_id", "project_id", "issue_id", "reasonType"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "snyk.delete_ignore",
        "provider": "snyk",
        "description": "Remove an ignore on an issue (re-surface it).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "project_id": _project_id_prop(),
                "issue_id": {"type": "string"},
            },
            "required": [
                "org_id",
                "project_id",
                "issue_id",
            ],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # --- Targets -----------------------------------------------------------
    {
        "capability_id": "snyk.list_targets",
        "provider": "snyk",
        "description": "List SCM targets (repos) attached to an org.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": _org_id_prop(),
                "is_private": _bool(
                    "Only private targets when true, only public when false."
                ),
                "exclude_empty": _bool("Leave out targets with no projects."),
                "url": _str("Only the target with this remote URL."),
                "source_types": _enum_list(
                    _TARGET_SOURCE_TYPES, "Only targets from these origins."
                ),
                "display_name": _str(
                    "Only targets whose display name starts with this text."
                ),
                "created_gte": _str(
                    "Only targets created at or after this time.", format="date-time"
                ),
                "limit": _LIMIT_PROP,
                "starting_after": {"type": "string"},
            },
            "required": ["org_id"],
        },
        "required_scopes": [],
    },
    # --- Targets -------------------------------------------------------------
    _cap(
        "snyk.get_target",
        "Get one SCM or CLI target in an org.",
        {
            "org_id": _org(),
            "target_id": _org_scoped(
                "snyk.list_targets",
                "Target UUID, from snyk.list_targets.",
                "$.data[*].attributes.displayName",
            ),
        },
        ["org_id", "target_id"],
    ),
    _cap(
        "snyk.delete_target",
        "Delete a target and every project under it.",
        {
            "org_id": _org(),
            "target_id": _org_scoped(
                "snyk.list_targets",
                "Target UUID, from snyk.list_targets.",
                "$.data[*].attributes.displayName",
            ),
        },
        ["org_id", "target_id"],
        destructive=True,
    ),
    # --- Orgs, groups, tenants ---------------------------------------------
    _cap(
        "snyk.update_org",
        "Rename an org.",
        {"org_id": _org(), "name": _str("New org name.", maxLength=60)},
        ["org_id", "name"],
        destructive=True,
    ),
    _cap(
        "snyk.list_groups",
        "List groups the token can see (beta API). Resolver source for group_id.",
        _paging(),
    ),
    _cap(
        "snyk.get_group",
        "Get one group (beta API).",
        {"group_id": _group()},
        ["group_id"],
    ),
    _cap(
        "snyk.list_group_orgs",
        "List the orgs inside a group.",
        {
            "group_id": _group(),
            "name": _str("Filter by org name substring."),
            "slug": _str("Filter by exact org slug."),
            **_paging(),
        },
        ["group_id"],
    ),
    _cap(
        "snyk.list_tenants",
        "List tenants the token can see. Resolver source for tenant_id.",
        {"name": _str("Filter by tenant name."), **_paging()},
    ),
    _cap(
        "snyk.get_tenant",
        "Get one tenant.",
        {"tenant_id": _tenant()},
        ["tenant_id"],
    ),
    _cap(
        "snyk.update_tenant",
        "Rename a tenant.",
        {"tenant_id": _tenant(), "name": _str("New tenant name.")},
        ["tenant_id", "name"],
        destructive=True,
    ),
    # --- Memberships and invites -------------------------------------------
    _cap(
        "snyk.list_org_memberships",
        "List users who are members of an org, with their roles.",
        {"org_id": _org(), **_membership_filters(), **_paging()},
        ["org_id"],
    ),
    _cap(
        "snyk.create_org_membership",
        "Add an existing user to an org with a role.",
        {
            "org_id": _org(),
            "user_id": _str("User UUID, from snyk.list_group_members.", format="uuid"),
            "role_id": _str(
                "Org role UUID, from snyk.list_group_roles.", format="uuid"
            ),
        },
        ["org_id", "user_id", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.update_org_membership",
        "Change the role of an org membership.",
        {
            "org_id": _org(),
            "membership_id": _org_scoped(
                "snyk.list_org_memberships",
                "Membership UUID, from snyk.list_org_memberships.",
                "$.data[*].id",
            ),
            "role_id": _str(
                "Org role UUID, from snyk.list_group_roles.", format="uuid"
            ),
        },
        ["org_id", "membership_id", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_org_membership",
        "Remove a user from an org.",
        {
            "org_id": _org(),
            "membership_id": _org_scoped(
                "snyk.list_org_memberships",
                "Membership UUID, from snyk.list_org_memberships.",
                "$.data[*].id",
            ),
        },
        ["org_id", "membership_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_memberships",
        "List users who are members of a group, with their roles.",
        {
            "group_id": _group(),
            **_membership_filters(),
            "include_group_membership_count": _bool(
                "Include how many orgs each member belongs to."
            ),
            **_paging(),
        },
        ["group_id"],
    ),
    _cap(
        "snyk.create_group_membership",
        "Add an existing user to a group with a role.",
        {
            "group_id": _group(),
            "user_id": _str("User UUID, from snyk.list_group_members.", format="uuid"),
            "role_id": _str(
                "Group role UUID, from snyk.list_group_roles.", format="uuid"
            ),
        },
        ["group_id", "user_id", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.update_group_membership",
        "Change the role of a group membership.",
        {
            "group_id": _group(),
            "membership_id": _group_scoped(
                "snyk.list_group_memberships",
                "Membership UUID, from snyk.list_group_memberships.",
                "$.data[*].id",
            ),
            "role_id": _str(
                "Group role UUID, from snyk.list_group_roles.", format="uuid"
            ),
        },
        ["group_id", "membership_id", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_group_membership",
        "Remove a user from a group.",
        {
            "group_id": _group(),
            "membership_id": _group_scoped(
                "snyk.list_group_memberships",
                "Membership UUID, from snyk.list_group_memberships.",
                "$.data[*].id",
            ),
            "cascade": _bool("Also remove the user from every org in the group."),
        },
        ["group_id", "membership_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_user_org_memberships",
        "List the org memberships one user holds inside a group.",
        {
            "group_id": _group(),
            "user_id": _str(
                "User UUID, from snyk.list_group_memberships.", format="uuid"
            ),
            "org_name": _str("Filter by org name."),
            "role_name": _str("Filter by role name."),
            **_paging(),
        },
        ["group_id", "user_id"],
    ),
    _cap(
        "snyk.list_org_invites",
        "List pending invitations to an org.",
        {"org_id": _org(), **_paging()},
        ["org_id"],
    ),
    _cap(
        "snyk.create_org_invite",
        "Email an invitation to join an org with a role.",
        {
            "org_id": _org(),
            "email": _str("Email address to invite.", format="email"),
            "role_id": _str(
                "Org role UUID, from snyk.list_group_roles.", format="uuid"
            ),
        },
        ["org_id", "email", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_org_invite",
        "Cancel a pending org invitation.",
        {
            "org_id": _org(),
            "invite_id": _org_scoped(
                "snyk.list_org_invites",
                "Invite UUID, from snyk.list_org_invites.",
                "$.data[*].attributes.email",
            ),
        },
        ["org_id", "invite_id"],
        destructive=True,
    ),
    # --- Projects ------------------------------------------------------------
    _cap(
        "snyk.update_project",
        "Change project attributes, tags, test frequency or owner.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "business_criticality": {
                "type": "array",
                "items": {"type": "string", "enum": _SEVERITY},
                "description": "Business criticality values. Replaces the current list.",
            },
            "environment": {
                "type": "array",
                "items": {"type": "string", "enum": _ENVIRONMENTS},
                "description": "Environment values. Replaces the current list.",
            },
            "lifecycle": {
                "type": "array",
                "items": {"type": "string", "enum": _LIFECYCLES},
                "description": "Lifecycle values. Replaces the current list.",
            },
            "tags": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "key": {"type": "string"},
                        "value": {"type": "string"},
                    },
                    "required": ["key", "value"],
                },
                "description": "Key and value tags. Replaces the current tags.",
            },
            "test_frequency": {
                "type": "string",
                "enum": ["daily", "weekly", "never"],
                "description": "How often Snyk retests the project.",
            },
            "owner_id": _str(
                "User UUID of the new owner, from snyk.list_org_memberships.",
                format="uuid",
            ),
            "expand": {
                "type": "string",
                "enum": ["target"],
                "description": "Expand the target relationship in the response.",
            },
        },
        ["org_id", "project_id"],
        destructive=True,
    ),
    _cap(
        "snyk.bulk_delete_projects",
        "Delete up to 100 projects in one call.",
        {
            "org_id": _org(),
            "project_ids": _ids("Project UUIDs to delete, from snyk.list_projects."),
            "exclude_from_future_scans": _bool(
                "Stop the deleted projects being imported again by later scans."
            ),
        },
        ["org_id", "project_ids"],
        destructive=True,
    ),
    _cap(
        "snyk.get_project_sbom",
        "Get a CycloneDX or SPDX SBOM document for a project.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "format": {
                "type": "string",
                "enum": [
                    "cyclonedx1.6+json",
                    "cyclonedx1.5+json",
                    "cyclonedx1.4+json",
                    "spdx2.3+json",
                ],
                "description": "SBOM format. Defaults to the Snyk JSON:API form.",
            },
            "exclude": {
                "type": "array",
                "items": {"type": "string", "enum": ["licenses"]},
                "description": "Sections to leave out of the SBOM.",
            },
            "go_module_level": _bool("List Go modules instead of Go packages."),
        },
        ["org_id", "project_id"],
    ),
    # --- Issues (group and package) ----------------------------------------
    _cap(
        "snyk.list_group_issues",
        "List issues across every org in a group.",
        {"group_id": _group(), **_issue_filters(), **_paging()},
        ["group_id"],
    ),
    _cap(
        "snyk.get_group_issue",
        "Get one issue by UUID at group level.",
        {
            "group_id": _group(),
            "issue_id": _str("Issue UUID, from snyk.list_group_issues.", format="uuid"),
            "include_code_flows": _bool("Include Snyk Code data flow details."),
        },
        ["group_id", "issue_id"],
    ),
    _cap(
        "snyk.list_package_issues",
        "List known vulnerabilities for one package URL (purl).",
        {
            "org_id": _org(),
            "purl": _str("Package URL, for example pkg:npm/lodash@4.17.15."),
            "offset": _int("Number of results to skip.", minimum=0),
            "limit": _int(
                "Maximum results to return, up to 1000.", minimum=1, maximum=1000
            ),
        },
        ["org_id", "purl"],
    ),
    _cap(
        "snyk.list_issues_for_packages",
        "List known vulnerabilities for up to 1000 package URLs at once.",
        {
            "org_id": _org(),
            "purls": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 1000,
                "description": "Package URLs, for example pkg:pypi/django@3.2.0.",
            },
        },
        ["org_id", "purls"],
    ),
    # --- Collections ---------------------------------------------------------
    _cap(
        "snyk.list_collections",
        "List project collections in an org.",
        {
            "org_id": _org(),
            "name": _str("Filter by collection name substring."),
            "is_generated": _bool("Only generated collections when true."),
            "sort": {
                "type": "string",
                "enum": ["name", "projectsCount", "issues"],
                "description": "Field to sort by.",
            },
            "direction": {
                "type": "string",
                "enum": ["ASC", "DESC"],
                "description": "Sort direction.",
            },
            **_paging(),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.get_collection",
        "Get one project collection.",
        {
            "org_id": _org(),
            "collection_id": _org_scoped(
                "snyk.list_collections", "Collection UUID, from snyk.list_collections."
            ),
        },
        ["org_id", "collection_id"],
    ),
    _cap(
        "snyk.create_collection",
        "Create a project collection.",
        {"org_id": _org(), "name": _str("Collection name.", maxLength=255)},
        ["org_id", "name"],
        destructive=True,
    ),
    _cap(
        "snyk.update_collection",
        "Rename a project collection.",
        {
            "org_id": _org(),
            "collection_id": _org_scoped(
                "snyk.list_collections", "Collection UUID, from snyk.list_collections."
            ),
            "name": _str("New collection name.", maxLength=255),
        },
        ["org_id", "collection_id", "name"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_collection",
        "Delete a project collection. The projects stay.",
        {
            "org_id": _org(),
            "collection_id": _org_scoped(
                "snyk.list_collections", "Collection UUID, from snyk.list_collections."
            ),
        },
        ["org_id", "collection_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_collection_projects",
        "List the projects in a collection.",
        {
            "org_id": _org(),
            "collection_id": _org_scoped(
                "snyk.list_collections", "Collection UUID, from snyk.list_collections."
            ),
            "target_id": _str(
                "Only projects of this target UUID, from snyk.list_targets.",
                format="uuid",
            ),
            **_paging(),
        },
        ["org_id", "collection_id"],
    ),
    _cap(
        "snyk.add_collection_projects",
        "Add projects to a collection.",
        {
            "org_id": _org(),
            "collection_id": _org_scoped(
                "snyk.list_collections", "Collection UUID, from snyk.list_collections."
            ),
            "project_ids": _ids("Project UUIDs to add, from snyk.list_projects."),
        },
        ["org_id", "collection_id", "project_ids"],
        destructive=True,
    ),
    _cap(
        "snyk.remove_collection_projects",
        "Remove projects from a collection.",
        {
            "org_id": _org(),
            "collection_id": _org_scoped(
                "snyk.list_collections", "Collection UUID, from snyk.list_collections."
            ),
            "project_ids": _ids(
                "Project UUIDs to remove, from snyk.list_collection_projects."
            ),
        },
        ["org_id", "collection_id", "project_ids"],
        destructive=True,
    ),
    # --- Container images ----------------------------------------------------
    _cap(
        "snyk.list_container_images",
        "List container images Snyk has scanned in an org.",
        {
            "org_id": _org(),
            "image_ids": _str_list("Image IDs, for example sha256 digests."),
            "platform": _str("Platform filter, for example linux/amd64."),
            "names": _str_list("Image names to match."),
            **_paging(),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.get_container_image",
        "Get one container image.",
        {
            "org_id": _org(),
            "image_id": _org_scoped(
                "snyk.list_container_images",
                "Image ID, from snyk.list_container_images.",
                "$.data[*].id",
            ),
        },
        ["org_id", "image_id"],
    ),
    _cap(
        "snyk.list_container_image_target_refs",
        "List the target references that point at a container image.",
        {
            "org_id": _org(),
            "image_id": _org_scoped(
                "snyk.list_container_images",
                "Image ID, from snyk.list_container_images.",
                "$.data[*].id",
            ),
            **_paging(),
        },
        ["org_id", "image_id"],
    ),
    # --- Policies ------------------------------------------------------------
    _cap(
        "snyk.list_policies",
        "List org ignore policies.",
        {
            "org_id": _org(),
            "search": _str("Search text matched against policy names."),
            "order_by": {
                "type": "string",
                "enum": ["created", "updated", "expires"],
                "description": "Field to sort by.",
            },
            "order_direction": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort direction.",
            },
            "review": {
                "type": "string",
                "enum": ["pending", "approved", "rejected", "not-required"],
                "description": "Filter by review state.",
            },
            "expires_before": _str(
                "Only policies expiring before this time.", format="date-time"
            ),
            "expires_after": _str(
                "Only policies expiring after this time.", format="date-time"
            ),
            "expires_never": _bool("Only policies with no expiry."),
            **_paging(),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.get_policy",
        "Get one org ignore policy.",
        {
            "org_id": _org(),
            "policy_id": _org_scoped(
                "snyk.list_policies", "Policy UUID, from snyk.list_policies."
            ),
        },
        ["org_id", "policy_id"],
    ),
    _cap(
        "snyk.create_policy",
        "Create an ignore policy for a finding across the org.",
        {
            "org_id": _org(),
            "name": _str("Policy name.", maxLength=255),
            "finding_key": _str(
                "Finding key the policy ignores, from issue attributes.key."
            ),
            "ignore_type": {
                "type": "string",
                "enum": ["wont-fix", "not-vulnerable", "temporary-ignore"],
                "description": "Why the finding is ignored.",
            },
            "reason": _str("Free text reason.", maxLength=1000),
            "expires": _str("When the ignore stops applying.", format="date-time"),
        },
        ["org_id", "name", "finding_key", "ignore_type"],
        destructive=True,
    ),
    _cap(
        "snyk.update_policy",
        "Change an ignore policy's name, action, condition or review state.",
        {
            "org_id": _org(),
            "policy_id": _org_scoped(
                "snyk.list_policies", "Policy UUID, from snyk.list_policies."
            ),
            "name": _str("New policy name.", maxLength=255),
            "finding_key": _str("New finding key, from issue attributes.key."),
            "ignore_type": {
                "type": "string",
                "enum": ["wont-fix", "not-vulnerable", "temporary-ignore"],
                "description": "Why the finding is ignored. Required when changing the action.",
            },
            "reason": _str("Free text reason.", maxLength=1000),
            "expires": _str("When the ignore stops applying.", format="date-time"),
            "review": {
                "type": "string",
                "enum": ["pending", "approved", "rejected"],
                "description": "New review state.",
            },
        },
        ["org_id", "policy_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_policy",
        "Delete an ignore policy so its findings surface again.",
        {
            "org_id": _org(),
            "policy_id": _org_scoped(
                "snyk.list_policies", "Policy UUID, from snyk.list_policies."
            ),
        },
        ["org_id", "policy_id"],
        destructive=True,
    ),
    # --- Audit logs ----------------------------------------------------------
    _cap(
        "snyk.list_org_audit_logs",
        "Search the audit log of an org.",
        {
            "org_id": _org(),
            "project_id": _str(
                "Only events for this project UUID, from snyk.list_projects.",
                format="uuid",
            ),
            **_audit_filters(),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.list_group_audit_logs",
        "Search the audit log of a group.",
        {"group_id": _group(), **_audit_filters()},
        ["group_id"],
    ),
    # --- Exports -------------------------------------------------------------
    _cap(
        "snyk.create_org_export",
        "Start a CSV export job of org issues or usage.",
        {"org_id": _org(), **_export_props()},
        ["org_id", "dataset"],
        destructive=True,
    ),
    _cap(
        "snyk.get_org_export_status",
        "Check the status of an org export job.",
        {
            "org_id": _org(),
            "export_id": _str("Export job ID, from snyk.create_org_export."),
        },
        ["org_id", "export_id"],
    ),
    _cap(
        "snyk.get_org_export",
        "Get the download links of a finished org export.",
        {
            "org_id": _org(),
            "export_id": _str("Export job ID, from snyk.create_org_export."),
        },
        ["org_id", "export_id"],
    ),
    _cap(
        "snyk.create_group_export",
        "Start a CSV export job of group issues or usage.",
        {"group_id": _group(), **_export_props(group=True)},
        ["group_id", "dataset"],
        destructive=True,
    ),
    _cap(
        "snyk.get_group_export_status",
        "Check the status of a group export job.",
        {
            "group_id": _group(),
            "export_id": _str("Export job ID, from snyk.create_group_export."),
        },
        ["group_id", "export_id"],
    ),
    _cap(
        "snyk.get_group_export",
        "Get the download links of a finished group export.",
        {
            "group_id": _group(),
            "export_id": _str("Export job ID, from snyk.create_group_export."),
        },
        ["group_id", "export_id"],
    ),
    # --- Service accounts ----------------------------------------------------
    _cap(
        "snyk.list_org_service_accounts",
        "List service accounts in an org. Credentials are removed.",
        {"org_id": _org(), **_paging()},
        ["org_id"],
    ),
    _cap(
        "snyk.get_org_service_account",
        "Get one org service account. Credentials are removed.",
        {
            "org_id": _org(),
            "service_account_id": _org_scoped(
                "snyk.list_org_service_accounts",
                "Service account UUID, from snyk.list_org_service_accounts.",
            ),
        },
        ["org_id", "service_account_id"],
    ),
    _cap(
        "snyk.create_org_service_account",
        "Create an org service account. The generated credential is not returned.",
        {"org_id": _org(), **_service_account_create_props()},
        ["org_id", "name", "role_id", "auth_type"],
        destructive=True,
    ),
    _cap(
        "snyk.update_org_service_account",
        "Rename an org service account.",
        {
            "org_id": _org(),
            "service_account_id": _org_scoped(
                "snyk.list_org_service_accounts",
                "Service account UUID, from snyk.list_org_service_accounts.",
            ),
            "name": _str("New service account name."),
        },
        ["org_id", "service_account_id", "name"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_org_service_account",
        "Delete an org service account and revoke its credentials.",
        {
            "org_id": _org(),
            "service_account_id": _org_scoped(
                "snyk.list_org_service_accounts",
                "Service account UUID, from snyk.list_org_service_accounts.",
            ),
        },
        ["org_id", "service_account_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_service_accounts",
        "List service accounts in a group. Credentials are removed.",
        {"group_id": _group(), **_paging()},
        ["group_id"],
    ),
    _cap(
        "snyk.get_group_service_account",
        "Get one group service account. Credentials are removed.",
        {
            "group_id": _group(),
            "service_account_id": _group_scoped(
                "snyk.list_group_service_accounts",
                "Service account UUID, from snyk.list_group_service_accounts.",
            ),
        },
        ["group_id", "service_account_id"],
    ),
    _cap(
        "snyk.create_group_service_account",
        "Create a group service account. The generated credential is not returned.",
        {"group_id": _group(), **_service_account_create_props()},
        ["group_id", "name", "role_id", "auth_type"],
        destructive=True,
    ),
    _cap(
        "snyk.update_group_service_account",
        "Rename a group service account.",
        {
            "group_id": _group(),
            "service_account_id": _group_scoped(
                "snyk.list_group_service_accounts",
                "Service account UUID, from snyk.list_group_service_accounts.",
            ),
            "name": _str("New service account name."),
        },
        ["group_id", "service_account_id", "name"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_group_service_account",
        "Delete a group service account and revoke its credentials.",
        {
            "group_id": _group(),
            "service_account_id": _group_scoped(
                "snyk.list_group_service_accounts",
                "Service account UUID, from snyk.list_group_service_accounts.",
            ),
        },
        ["group_id", "service_account_id"],
        destructive=True,
    ),
    # --- Settings ------------------------------------------------------------
    _cap(
        "snyk.get_org_iac_settings",
        "Get the Infrastructure as Code settings of an org.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.update_org_iac_settings",
        "Change the Infrastructure as Code custom rules settings of an org.",
        {
            "org_id": _org(),
            **_iac_props(),
            "inherit_from_parent": {
                "type": "string",
                "enum": ["group"],
                "description": "Set to group to inherit custom rules from the group.",
            },
        },
        ["org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.get_group_iac_settings",
        "Get the Infrastructure as Code settings of a group.",
        {"group_id": _group()},
        ["group_id"],
    ),
    _cap(
        "snyk.update_group_iac_settings",
        "Change the Infrastructure as Code custom rules settings of a group.",
        {"group_id": _group(), **_iac_props()},
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "snyk.get_org_sast_settings",
        "Get whether Snyk Code (SAST) is on for an org.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.update_org_sast_settings",
        "Turn Snyk Code (SAST) on or off for an org.",
        {
            "org_id": _org(),
            "sast_enabled": _bool("True turns Snyk Code on, false turns it off."),
        },
        ["org_id", "sast_enabled"],
        destructive=True,
    ),
    _cap(
        "snyk.get_pr_template",
        "Get the group pull request template used for fix PRs.",
        {"group_id": _group()},
        ["group_id"],
    ),
    _cap(
        "snyk.set_pr_template",
        "Create or replace the group pull request template used for fix PRs.",
        {
            "group_id": _group(),
            "title": _str("PR title template."),
            "description": _str("PR body template."),
            "commit_message": _str("Commit message template."),
        },
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_pr_template",
        "Delete the group pull request template.",
        {"group_id": _group()},
        ["group_id"],
        destructive=True,
    ),
    # --- Custom base images ------------------------------------------------
    _cap(
        "snyk.list_custom_base_images",
        "List custom base images used for container upgrade advice.",
        {
            "org_id": _str("Filter by org UUID, from snyk.list_orgs.", format="uuid"),
            "group_id": _str(
                "Filter by group UUID, from snyk.list_groups.", format="uuid"
            ),
            "project_id": _str(
                "Filter by container project UUID, from snyk.list_projects.",
                format="uuid",
            ),
            "repository": _str("Filter by image repository."),
            "tag": _str("Filter by image tag."),
            "include_in_recommendations": _bool(
                "Filter by whether the image is recommended."
            ),
            "sort_by": {
                "type": "string",
                "enum": ["repository", "tag", "version"],
                "description": "Field to sort by.",
            },
            "sort_direction": {
                "type": "string",
                "enum": ["ASC", "DESC"],
                "description": "Sort direction.",
            },
            **_paging(),
        },
    ),
    _cap(
        "snyk.get_custom_base_image",
        "Get one custom base image.",
        {
            "custom_base_image_id": _enum_ref(
                "snyk.list_custom_base_images",
                "Custom base image UUID, from snyk.list_custom_base_images.",
                "$.data[*].id",
                "$.data[*].attributes.repository",
            )
        },
        ["custom_base_image_id"],
    ),
    _cap(
        "snyk.create_custom_base_image",
        "Register a container project as a custom base image.",
        {
            "project_id": _str(
                "Container project UUID, from snyk.list_projects.", format="uuid"
            ),
            "include_in_recommendations": _bool("Offer this image in upgrade advice."),
            "versioning_schema": _versioning_schema(),
        },
        ["project_id", "include_in_recommendations"],
        destructive=True,
    ),
    _cap(
        "snyk.update_custom_base_image",
        "Change a custom base image's recommendation flag or versioning schema.",
        {
            "custom_base_image_id": _enum_ref(
                "snyk.list_custom_base_images",
                "Custom base image UUID, from snyk.list_custom_base_images.",
                "$.data[*].id",
                "$.data[*].attributes.repository",
            ),
            "include_in_recommendations": _bool("Offer this image in upgrade advice."),
            "versioning_schema": _versioning_schema(),
        },
        ["custom_base_image_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_custom_base_image",
        "Remove a custom base image.",
        {
            "custom_base_image_id": _enum_ref(
                "snyk.list_custom_base_images",
                "Custom base image UUID, from snyk.list_custom_base_images.",
                "$.data[*].id",
                "$.data[*].attributes.repository",
            )
        },
        ["custom_base_image_id"],
        destructive=True,
    ),
    # --- Self: tokens and app authorizations -------------------------------
    _cap(
        "snyk.list_personal_access_tokens",
        "List the caller's personal access tokens. Token values are never returned.",
        _paging(),
    ),
    _cap(
        "snyk.delete_personal_access_token",
        "Revoke one of the caller's personal access tokens.",
        {
            "token_id": _enum_ref(
                "snyk.list_personal_access_tokens",
                "Token UUID, from snyk.list_personal_access_tokens.",
                "$.data[*].id",
                "$.data[*].attributes.name",
            )
        },
        ["token_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_self_apps",
        "List OAuth apps the caller has authorized.",
        _paging(),
    ),
    _cap(
        "snyk.revoke_self_app",
        "Revoke the caller's authorization of an OAuth app.",
        {
            "app_id": _enum_ref(
                "snyk.list_self_apps",
                "App UUID, from snyk.list_self_apps.",
                "$.data[*].id",
                "$.data[*].attributes.name",
            )
        },
        ["app_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_self_app_sessions",
        "List the caller's active sessions for an authorized OAuth app.",
        {
            "app_id": _enum_ref(
                "snyk.list_self_apps",
                "App UUID, from snyk.list_self_apps.",
                "$.data[*].id",
                "$.data[*].attributes.name",
            ),
            **_paging(),
        },
        ["app_id"],
    ),
    _cap(
        "snyk.revoke_self_app_session",
        "Revoke one of the caller's OAuth app sessions.",
        {
            "app_id": _enum_ref(
                "snyk.list_self_apps",
                "App UUID, from snyk.list_self_apps.",
                "$.data[*].id",
                "$.data[*].attributes.name",
            ),
            "session_id": _str(
                "Session UUID, from snyk.list_self_app_sessions.", format="uuid"
            ),
        },
        ["app_id", "session_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_self_app_installs",
        "List OAuth app installs owned by the caller.",
        _paging(),
    ),
    _cap(
        "snyk.delete_self_app_install",
        "Remove one of the caller's OAuth app installs.",
        {
            "install_id": _enum_ref(
                "snyk.list_self_app_installs",
                "Install UUID, from snyk.list_self_app_installs.",
                "$.data[*].id",
                "$.data[*].id",
            )
        },
        ["install_id"],
        destructive=True,
    ),
    # --- Slack notifications -------------------------------------------------
    _cap(
        "snyk.get_slack_settings",
        "Get the default Slack notification settings of an org.",
        {"org_id": _org(), "bot_id": _slack_props()["bot_id"]},
        ["org_id", "bot_id"],
    ),
    _cap(
        "snyk.create_slack_settings",
        "Set the default Slack channel and severity for org notifications.",
        {"org_id": _org(), **_slack_props()},
        ["org_id", "bot_id", "severity_threshold", "target_channel_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_slack_settings",
        "Remove the default Slack notification settings of an org.",
        {"org_id": _org(), "bot_id": _slack_props()["bot_id"]},
        ["org_id", "bot_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_slack_project_settings",
        "List per project Slack notification overrides in an org.",
        {"org_id": _org(), "bot_id": _slack_props()["bot_id"], **_paging()},
        ["org_id", "bot_id"],
    ),
    _cap(
        "snyk.create_slack_project_settings",
        "Add a Slack notification override for one project.",
        {"org_id": _org(), "project_id": _project(), **_slack_props()},
        ["org_id", "bot_id", "project_id", "severity_threshold", "target_channel_id"],
        destructive=True,
    ),
    _cap(
        "snyk.update_slack_project_settings",
        "Change a project's Slack notification override.",
        {
            "org_id": _org(),
            "project_id": _project(),
            **_slack_props(),
            "is_active": _bool("Turn the override on or off."),
        },
        ["org_id", "bot_id", "project_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_slack_project_settings",
        "Remove a project's Slack notification override.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "bot_id": _slack_props()["bot_id"],
        },
        ["org_id", "bot_id", "project_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_slack_channels",
        "List Slack channels the Snyk Slack app can post to.",
        {
            "org_id": _org(),
            "slack_tenant_id": _str(
                "Slack workspace ID shown in the Snyk Slack app settings."
            ),
            **_paging(),
        },
        ["org_id", "slack_tenant_id"],
    ),
    _cap(
        "snyk.get_slack_channel",
        "Get a Slack channel name by ID.",
        {
            "org_id": _org(),
            "slack_tenant_id": _str(
                "Slack workspace ID shown in the Snyk Slack app settings."
            ),
            "channel_id": _str("Slack channel ID, from snyk.list_slack_channels."),
        },
        ["org_id", "slack_tenant_id", "channel_id"],
    ),
    # --- v1: users and notification settings ---------------------------------
    _cap(
        "snyk.get_user",
        "Get a user's public profile by user UUID.",
        {"user_id": _str("User UUID, from snyk.list_org_members or snyk.get_self.")},
        ["user_id"],
    ),
    _cap(
        "snyk.get_user_notification_settings",
        "Get the caller's notification settings for an org or one of its projects.",
        {
            "org_id": _org(),
            "project_id": _project(
                "Project UUID for project level settings, from snyk.list_projects."
            ),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.update_user_notification_settings",
        "Change the caller's notification settings for an org or one of its projects.",
        {
            "org_id": _org(),
            "project_id": _project(
                "Project UUID for project level settings, from snyk.list_projects."
            ),
            "settings": {
                **_notification_settings(),
                "description": "Settings by notification type. With project_id, only new-issues-remediations.",
            },
        },
        ["org_id", "settings"],
        destructive=True,
    ),
    _cap(
        "snyk.get_org_notification_settings",
        "Get the default notification settings of an org.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.update_org_notification_settings",
        "Change the default notification settings of an org.",
        {"org_id": _org(), "settings": _notification_settings()},
        ["org_id", "settings"],
        destructive=True,
    ),
    # --- v1: groups ------------------------------------------------------------
    _cap(
        "snyk.get_group_settings",
        "Get group settings such as access requests and session length.",
        {"group_id": _group()},
        ["group_id"],
    ),
    _cap(
        "snyk.update_group_settings",
        "Change group access request and session length settings.",
        {
            "group_id": _group(),
            "request_access_enabled": _bool(
                "Let users request access to orgs in the group."
            ),
            "session_length": _int("Session length in minutes.", minimum=1),
        },
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_members",
        "List every member of a group with their org roles.",
        {"group_id": _group()},
        ["group_id"],
    ),
    _cap(
        "snyk.add_group_org_member",
        "Add a group member to an org in that group.",
        {
            "group_id": _group(),
            "org_id": _org(),
            "user_id": _str("User UUID, from snyk.list_group_members."),
            "role": {
                "type": "string",
                "enum": ["admin", "collaborator"],
                "description": "Role in the org.",
            },
        },
        ["group_id", "org_id", "user_id", "role"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_tags",
        "List the project tags used across a group.",
        {"group_id": _group(), **_v1_paging()},
        ["group_id"],
    ),
    _cap(
        "snyk.delete_group_tag",
        "Delete a tag from a group.",
        {
            "group_id": _group(),
            "key": _str("Tag key, from snyk.list_group_tags."),
            "value": _str("Tag value, from snyk.list_group_tags."),
            "force": _bool("Also remove the tag from every project that has it."),
        },
        ["group_id", "key", "value"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_roles",
        "List the roles defined in a group. Source for role IDs.",
        {"group_id": _group()},
        ["group_id"],
    ),
    # --- v1: orgs --------------------------------------------------------------
    _cap(
        "snyk.create_org",
        "Create an org, optionally in a group and copied from a source org.",
        {
            "name": _str("Org name.", maxLength=60),
            "group_id": _str(
                "Group UUID to create the org in, from snyk.list_groups.", format="uuid"
            ),
            "source_org_id": _str(
                "Org UUID to copy settings from, from snyk.list_orgs.", format="uuid"
            ),
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_org",
        "Delete an org with all of its projects.",
        {"org_id": _org()},
        ["org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_org_members",
        "List members of an org with their roles.",
        {
            "org_id": _org(),
            "include_group_admins": _bool("Include group admins in the list."),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.get_org_settings",
        "Get org settings such as access requests.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.update_org_settings",
        "Turn org access requests on or off.",
        {
            "org_id": _org(),
            "request_access_enabled": _bool("Let users request access to the org."),
        },
        ["org_id", "request_access_enabled"],
        destructive=True,
    ),
    _cap(
        "snyk.update_org_member_role",
        "Change an org member's role.",
        {
            "org_id": _org(),
            "user_id": _str("User UUID, from snyk.list_org_members."),
            "role_id": _str("Role UUID, from snyk.list_group_roles."),
        },
        ["org_id", "user_id", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.remove_org_member",
        "Remove a member from an org.",
        {"org_id": _org(), "user_id": _str("User UUID, from snyk.list_org_members.")},
        ["org_id", "user_id"],
        destructive=True,
    ),
    _cap(
        "snyk.provision_org_user",
        "Pre-provision an SSO user into an org before first login.",
        {
            "org_id": _org(),
            "email": _str("Email of the user to provision.", format="email"),
            "role_id": _str("Role UUID, from snyk.list_group_roles."),
            "role": {
                "type": "string",
                "enum": ["ADMIN", "COLLABORATOR", "RESTRICTED_COLLABORATOR"],
                "description": "Legacy role name. Use role_id where possible.",
            },
        },
        ["org_id", "email"],
        destructive=True,
    ),
    _cap(
        "snyk.list_org_provisions",
        "List pending user provisions in an org.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.delete_org_provision",
        "Cancel a pending user provision.",
        {
            "org_id": _org(),
            "email": _str(
                "Email of the pending provision, from snyk.list_org_provisions."
            ),
        },
        ["org_id", "email"],
        destructive=True,
    ),
    _cap(
        "snyk.list_entitlements",
        "List the feature entitlements of an org.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.get_entitlement",
        "Get one entitlement value of an org.",
        {
            "org_id": _org(),
            "entitlement_key": {
                "type": "string",
                "enum": [
                    "licenses",
                    "reports",
                    "fullVulnDB",
                    "api",
                    "dockerFileFix",
                    "infrastructureAsCode",
                    "snykCode",
                    "snykContainer",
                ],
                "description": "Entitlement name, as listed by snyk.list_entitlements.",
            },
        },
        ["org_id", "entitlement_key"],
    ),
    # --- v1: integrations and imports ------------------------------------------
    _cap(
        "snyk.list_integrations",
        "List the SCM and registry integrations of an org, keyed by type.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.get_integration_by_type",
        "Get the integration ID of one integration type in an org.",
        {
            "org_id": _org(),
            "integration_type": {
                "type": "string",
                "enum": _INTEGRATION_TYPES,
                "description": "Integration type.",
            },
        },
        ["org_id", "integration_type"],
    ),
    _cap(
        "snyk.get_integration_settings",
        "Get the PR and upgrade settings of an integration.",
        {
            "org_id": _org(),
            "integration_id": _str("Integration UUID, from snyk.list_integrations."),
        },
        ["org_id", "integration_id"],
    ),
    _cap(
        "snyk.update_integration_settings",
        "Change the PR and upgrade settings of an integration.",
        {
            "org_id": _org(),
            "integration_id": _str("Integration UUID, from snyk.list_integrations."),
            "settings": _pr_settings(True),
        },
        ["org_id", "integration_id", "settings"],
        destructive=True,
    ),
    _cap(
        "snyk.import_targets",
        "Import a repo, image or app through an integration. Returns an import job ID.",
        {
            "org_id": _org(),
            "integration_id": _str("Integration UUID, from snyk.list_integrations."),
            "target": {
                "type": "object",
                "description": "What to import. The shape depends on the integration type.",
                "properties": {
                    "owner": {"type": "string"},
                    "name": {"type": "string"},
                    "branch": {"type": "string"},
                    "id": {"type": "number"},
                    "projectKey": {"type": "string"},
                    "repoSlug": {"type": "string"},
                    "appId": {"type": "string"},
                    "slugId": {"type": "string"},
                    "functionId": {"type": "string"},
                },
            },
            "files": _str_list("Manifest paths to import. Leave empty to detect them."),
            "exclusion_globs": _str("Comma separated globs of folders to skip."),
        },
        ["org_id", "integration_id", "target"],
        destructive=True,
    ),
    _cap(
        "snyk.get_import_job",
        "Get the status and logs of an import job.",
        {
            "org_id": _org(),
            "integration_id": _str("Integration UUID, from snyk.list_integrations."),
            "job_id": _str("Import job ID, from snyk.import_targets."),
        },
        ["org_id", "integration_id", "job_id"],
    ),
    # --- v1: project lifecycle, tags, settings ---------------------------------
    _cap(
        "snyk.activate_project",
        "Reactivate a deactivated project so it is tested again.",
        {"org_id": _org(), "project_id": _project()},
        ["org_id", "project_id"],
        destructive=True,
    ),
    _cap(
        "snyk.deactivate_project",
        "Deactivate a project so it stops being tested.",
        {"org_id": _org(), "project_id": _project()},
        ["org_id", "project_id"],
        destructive=True,
    ),
    _cap(
        "snyk.move_project",
        "Move a project to another org in the same group.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "target_org_id": _str(
                "Destination org UUID, from snyk.list_orgs.", format="uuid"
            ),
        },
        ["org_id", "project_id", "target_org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.add_project_tag",
        "Add a key and value tag to a project.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "key": _str("Tag key.", maxLength=30),
            "value": _str("Tag value.", maxLength=256),
        },
        ["org_id", "project_id", "key", "value"],
        destructive=True,
    ),
    _cap(
        "snyk.remove_project_tag",
        "Remove a key and value tag from a project.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "key": _str("Tag key, from the project's tags."),
            "value": _str("Tag value, from the project's tags."),
        },
        ["org_id", "project_id", "key", "value"],
        destructive=True,
    ),
    _cap(
        "snyk.apply_project_attributes",
        "Set criticality, environment and lifecycle attributes on a project.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "criticality": {
                "type": "array",
                "items": {"type": "string", "enum": _SEVERITY},
                "description": "Business criticality values.",
            },
            "environment": {
                "type": "array",
                "items": {"type": "string", "enum": _ENVIRONMENTS},
                "description": "Environment values.",
            },
            "lifecycle": {
                "type": "array",
                "items": {"type": "string", "enum": _LIFECYCLES},
                "description": "Lifecycle values.",
            },
        },
        ["org_id", "project_id"],
        destructive=True,
    ),
    _cap(
        "snyk.get_project_settings",
        "Get the PR and upgrade settings of a project.",
        {"org_id": _org(), "project_id": _project()},
        ["org_id", "project_id"],
    ),
    _cap(
        "snyk.update_project_settings",
        "Change the PR and upgrade settings of a project.",
        {"org_id": _org(), "project_id": _project(), "settings": _pr_settings(False)},
        ["org_id", "project_id", "settings"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_project_settings",
        "Reset a project's settings so it inherits from its integration.",
        {"org_id": _org(), "project_id": _project()},
        ["org_id", "project_id"],
        destructive=True,
    ),
    # --- v1: project history, paths, ignores, jira -----------------------------
    _cap(
        "snyk.list_project_snapshots",
        "List the test snapshots of a project, newest first.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "image_id": _str("Only snapshots of this container image ID."),
            **_v1_paging(),
        },
        ["org_id", "project_id"],
    ),
    _cap(
        "snyk.list_snapshot_issues",
        "List the aggregated issues found in one project snapshot.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "snapshot_id": _snapshot_id(),
            "filters": _aggregated_issue_filters(),
            "includeDescription": _bool("Include issue descriptions."),
            "includeIntroducedThrough": _bool("Include introduced through paths."),
        },
        ["org_id", "project_id", "snapshot_id"],
    ),
    _cap(
        "snyk.list_issue_paths",
        "List the dependency paths that introduce an issue in a project.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "issue_id": _v1_issue_id(),
            "snapshot_id": _snapshot_id(
                "Snapshot UUID. Defaults to the latest, from snyk.list_project_snapshots."
            ),
            **_v1_paging(),
        },
        ["org_id", "project_id", "issue_id"],
    ),
    _cap(
        "snyk.get_ignore",
        "Get the ignore rules set on one issue in a project.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "issue_id": _v1_issue_id("Issue ID, from snyk.list_ignores."),
        },
        ["org_id", "project_id", "issue_id"],
    ),
    _cap(
        "snyk.replace_ignores",
        "Replace every ignore rule on one issue in a project.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "issue_id": _v1_issue_id(),
            "ignores": {
                "type": "array",
                "items": _ignore_entry(),
                "minItems": 1,
                "description": "Ignore rules that replace the current ones.",
            },
        },
        ["org_id", "project_id", "issue_id", "ignores"],
        destructive=True,
    ),
    _cap(
        "snyk.list_jira_issues",
        "List Jira tickets linked to issues in a project.",
        {"org_id": _org(), "project_id": _project()},
        ["org_id", "project_id"],
    ),
    _cap(
        "snyk.create_jira_issue",
        "Open a Jira ticket for a Snyk issue through the org Jira integration.",
        {
            "org_id": _org(),
            "project_id": _project(),
            "issue_id": _v1_issue_id(),
            "jira_project_id": _str("Jira project ID from your Jira instance."),
            "issue_type_id": _str("Jira issue type ID from your Jira instance."),
            "summary": _str("Ticket summary line.", maxLength=255),
        },
        [
            "org_id",
            "project_id",
            "issue_id",
            "jira_project_id",
            "issue_type_id",
            "summary",
        ],
        destructive=True,
    ),
    # --- v1: dependencies and licenses -----------------------------------------
    _cap(
        "snyk.list_dependencies",
        "List the dependencies used across an org's projects.",
        {
            "org_id": _org(),
            "filters": _dependency_filters(True),
            "sort_by": {
                "type": "string",
                "enum": [
                    "projects",
                    "dependency",
                    "severity",
                    "dependenciesWithIssues",
                ],
                "description": "Field to sort by.",
            },
            "order": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort direction.",
            },
            **_v1_paging(),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.list_licenses",
        "List the licenses found across an org's dependencies.",
        {
            "org_id": _org(),
            "filters": _dependency_filters(False),
            "sort_by": {
                "type": "string",
                "enum": ["license", "dependencies", "projects", "severity"],
                "description": "Field to sort by.",
            },
            "order": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort direction.",
            },
        },
        ["org_id"],
    ),
    # --- v1: test and monitor --------------------------------------------------
    _cap(
        "snyk.test_public_package",
        "Test one public package version for known vulnerabilities.",
        {
            "ecosystem": {
                "type": "string",
                "enum": ["npm", "pip", "rubygems", "maven", "gradle", "sbt"],
                "description": "Package ecosystem.",
            },
            "group": _str("Group or groupId. Required for maven, gradle and sbt."),
            "name": _str("Package, gem or artifact name."),
            "version": _str("Package version."),
            "org_id": _str(
                "Org UUID whose settings and quota apply, from snyk.list_orgs.",
                format="uuid",
            ),
            "repository": _str(
                "Custom Maven repository URL. Maven, gradle and sbt only."
            ),
        },
        ["ecosystem", "name", "version"],
    ),
    _cap(
        "snyk.test_manifest",
        "Test manifest and lockfile contents for vulnerabilities without saving a project.",
        {
            "package_manager": {
                "type": "string",
                "enum": [
                    "npm",
                    "yarn",
                    "maven",
                    "gradle",
                    "sbt",
                    "pip",
                    "rubygems",
                    "composer",
                    "golangdep",
                    "govendor",
                ],
                "description": "Package manager of the manifest.",
            },
            "target_contents": _str(
                "Main manifest file contents, for example package.json."
            ),
            "additional_contents": _str_list(
                "Extra file contents such as the lockfile."
            ),
            "encoding": {
                "type": "string",
                "enum": ["plain", "base64"],
                "default": "plain",
                "description": "Encoding of the file contents.",
            },
            "org_id": _str(
                "Org UUID whose settings and quota apply, from snyk.list_orgs.",
                format="uuid",
            ),
            "repository": _str(
                "Custom Maven repository URL. Maven, gradle and sbt only."
            ),
        },
        ["package_manager", "target_contents"],
    ),
    _cap(
        "snyk.test_dep_graph",
        "Test a Snyk dep graph for vulnerabilities without saving a project.",
        {
            "dep_graph": _dep_graph(),
            "org_id": _str(
                "Org UUID whose settings and quota apply, from snyk.list_orgs.",
                format="uuid",
            ),
        },
        ["dep_graph"],
    ),
    _cap(
        "snyk.monitor_dep_graph",
        "Upload a dep graph as a monitored project snapshot.",
        {
            "dep_graph": _dep_graph(),
            "org_id": _str(
                "Org UUID to monitor the project in, from snyk.list_orgs.",
                format="uuid",
            ),
            "target_framework": _str(
                "Target framework for NuGet projects, for example net6.0."
            ),
            "prune_dep_graph": _bool("Prune repeated subtrees before saving."),
        },
        ["dep_graph"],
        destructive=True,
    ),
    # --- v1: reporting ---------------------------------------------------------
    _cap(
        "snyk.list_reporting_latest_issues",
        "Reporting API: list the latest issues across orgs.",
        {
            "filters": _reporting_filters(),
            **_reporting_group_by(["issue"]),
            **_reporting_sort(),
            **_v1_paging(),
        },
        ["filters"],
    ),
    _cap(
        "snyk.list_reporting_issues",
        "Reporting API: list issues seen in a date range across orgs.",
        {
            "filters": _reporting_filters(),
            **_reporting_window(),
            **_reporting_group_by(["issue"]),
            **_reporting_sort(),
            **_v1_paging(),
        },
        ["filters", "from", "to"],
    ),
    _cap(
        "snyk.get_reporting_latest_issue_counts",
        "Reporting API: get current issue counts across orgs.",
        {
            "filters": _reporting_filters(),
            **_reporting_group_by(["severity", "fixable", "project"]),
        },
        ["filters"],
    ),
    _cap(
        "snyk.get_reporting_issue_counts",
        "Reporting API: get daily issue counts for a date range.",
        {
            "filters": _reporting_filters(),
            **_reporting_window(),
            **_reporting_group_by(["severity", "fixable", "project"]),
        },
        ["filters", "from", "to"],
    ),
    _cap(
        "snyk.get_reporting_latest_project_counts",
        "Reporting API: get current project counts across orgs.",
        {"filters": _reporting_filters(only=_PROJECT_COUNT_FILTERS)},
        ["filters"],
    ),
    _cap(
        "snyk.get_reporting_project_counts",
        "Reporting API: get daily project counts for a date range.",
        {
            "filters": _reporting_filters(only=_PROJECT_COUNT_FILTERS),
            **_reporting_window(),
        },
        ["filters", "from", "to"],
    ),
    _cap(
        "snyk.get_reporting_test_counts",
        "Reporting API: get test counts for a date range.",
        {
            "filters": _reporting_filters(
                {
                    "isPrivate": {"type": "boolean"},
                    "issuesPrevented": {"type": "boolean"},
                },
                only=("orgs", "projects"),
            ),
            **_reporting_window(),
            **_reporting_group_by(["isPrivate", "issuesPrevented"]),
        },
        ["filters", "from", "to"],
    ),
    # --- v1: webhooks ----------------------------------------------------------
    _cap(
        "snyk.list_webhooks",
        "List the webhooks of an org. Signing secrets are removed.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.get_webhook",
        "Get one org webhook. The signing secret is removed.",
        {"org_id": _org(), "webhook_id": _webhook_id()},
        ["org_id", "webhook_id"],
    ),
    _cap(
        "snyk.create_webhook",
        "Create an org webhook that posts project events to an HTTPS URL.",
        {
            "org_id": _org(),
            "url": _str("HTTPS URL that receives the events.", format="uri"),
            "secret": _str(
                "Shared secret used to sign each payload. Pick a random string."
            ),
        },
        ["org_id", "url", "secret"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_webhook",
        "Delete an org webhook.",
        {"org_id": _org(), "webhook_id": _webhook_id()},
        ["org_id", "webhook_id"],
        destructive=True,
    ),
    _cap(
        "snyk.ping_webhook",
        "Send a test ping event to an org webhook.",
        {"org_id": _org(), "webhook_id": _webhook_id()},
        ["org_id", "webhook_id"],
        destructive=True,
    ),
]


def _rule_extension(kind):
    return _group_scoped(
        f"snyk.list_{kind}_rule_extensions",
        f"Rule extension UUID, from snyk.list_{kind}_rule_extensions.",
        "$.data[*].attributes.description",
    )


_SANITIZER_TYPES = ["flows_through", "if_true", "if_false", "any_usage"]


def _sast_rule_props():
    return {
        "fully_qualified_name": _str(
            "Fully qualified name of the sanitizer function, for example lib.escape."
        ),
        "rule_keys": _str_list("SAST rule keys the sanitizer applies to."),
        "sanitizer_type": {
            "type": "string",
            "enum": _SANITIZER_TYPES,
            "description": "How the sanitizer clears tainted data.",
        },
        "description": _str("Free text description."),
        "status": {
            "type": "string",
            "enum": ["published", "draft"],
            "description": "Publish now or keep as a draft.",
        },
    }


def _secrets_rule_props():
    return {
        "regex_pattern": _str("Regular expression that matches the secret."),
        "description": _str("Free text description."),
        "status": {
            "type": "string",
            "enum": ["published", "draft"],
            "description": "Publish now or keep as a draft.",
        },
    }


def _org_app():
    return _org_scoped("snyk.list_org_apps", "App UUID, from snyk.list_org_apps.")


def _app_install(level):
    return _enum_ref(
        f"snyk.list_{level}_app_installs",
        f"Install UUID, from snyk.list_{level}_app_installs.",
        "$.data[*].id",
        "$.data[*].attributes.client_id",
        (f"{level}_id",),
    )


_ECOSYSTEM_PROP = {
    "type": "string",
    "enum": ["Dotnet", "Golang"],
    "description": "Package ecosystem the settings apply to.",
}


def _ecosystem_integrations():
    return {
        "type": "array",
        "description": "Integrations to use for the ecosystem. Replaces the current list.",
        "items": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "format": "uuid"},
                "integration_type": {"type": "string"},
                "urls": {"type": "array", "items": {"type": "string", "format": "uri"}},
            },
            "required": ["integration_type"],
        },
    }


def _install_id():
    return _str(
        "Snyk Broker app install UUID, from snyk.list_org_app_installs.", format="uuid"
    )


def _deployment():
    return _enum_ref(
        "snyk.list_install_broker_deployments",
        "Broker deployment UUID, from snyk.list_install_broker_deployments.",
        "$.data[*].id",
        "$.data[*].id",
        ("tenant_id", "install_id"),
    )


def _deployment_path():
    return {
        "tenant_id": _tenant(),
        "install_id": _install_id(),
        "deployment_id": _deployment(),
    }


def _connection():
    return _enum_ref(
        "snyk.list_broker_connections",
        "Broker connection UUID, from snyk.list_broker_connections.",
        "$.data[*].id",
        "$.data[*].attributes.name",
        ("tenant_id", "install_id", "deployment_id"),
    )


def _broker_credential():
    return _enum_ref(
        "snyk.list_broker_credentials",
        "Deployment credential UUID, from snyk.list_broker_credentials.",
        "$.data[*].id",
        "$.data[*].attributes.environment_variable_name",
        ("tenant_id", "install_id", "deployment_id"),
    )


_BROKER_CONNECTION_TYPES = [
    "acr",
    "apprisk",
    "artifactory",
    "artifactory-cr",
    "azure-repos",
    "bitbucket-server",
    "digitalocean-cr",
    "docker-hub",
    "ecr",
    "gcr",
    "github",
    "github-cloud-app",
    "github-cr",
    "github-enterprise",
    "github-server-app",
    "gitlab",
    "gitlab-cr",
    "google-artifact-cr",
    "harbor-cr",
    "jira",
    "nexus",
    "nexus-cr",
    "quay-cr",
    "workload",
]


def _connection_props():
    return {
        "name": _str("Connection name."),
        "connection_type": {
            "type": "string",
            "enum": _BROKER_CONNECTION_TYPES,
            "description": "Integration type the connection serves.",
        },
        "configuration": {
            "type": "object",
            "description": "Required values for the type. Tokens are credential UUIDs.",
        },
        "identifier": _str(
            "Broker identifier UUID, if you already have one.", format="uuid"
        ),
    }


def _deployment_props():
    return {
        "broker_app_installed_in_org_id": _enum_ref(
            "snyk.list_orgs",
            "Org UUID where the Broker app is installed, from snyk.list_orgs.",
            "$.data[*].id",
            "$.data[*].attributes.name",
        ),
        "metadata": {
            "type": "object",
            "description": "Free form key and value labels for the deployment.",
        },
    }


def _broker_credential_item():
    return {
        "environment_variable_name": _str(
            "Environment variable on the Broker client that holds the secret."
        ),
        "type": _str("Integration type the credential is for, for example github."),
        "comment": _str("Free text note."),
    }


def _container_integration():
    return _str(
        "Container registry integration UUID, from snyk.list_integrations.",
        format="uuid",
    )


def _import_policy():
    return {
        "type": "object",
        "description": "Import policy with name, import_policy, delete_images and schedule.",
        "properties": {
            "name": {"type": "string"},
            "delete_images": {"type": "boolean"},
            "schedule_frequency_hours": {"type": "integer", "minimum": 2},
            "import_policy": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "type": {"type": "string"},
                    "policy": {"type": "object"},
                    "sub_policies": {"type": "array", "items": {"type": "object"}},
                },
                "required": ["name", "type"],
            },
        },
        "required": ["name", "import_policy"],
    }


def _v1_integration_props():
    return {
        "integration_type": {
            "type": "string",
            "enum": _INTEGRATION_TYPES,
            "description": "Integration type.",
        },
        "integration_credentials": {
            "type": "object",
            "description": "Registry or SCM credentials, such as token or username and password.",
            "properties": {
                "username": {"type": "string"},
                "password": {"type": "string"},
                "token": {"type": "string"},
                "url": {"type": "string"},
                "registryBase": {"type": "string"},
                "region": {"type": "string"},
                "roleArn": {"type": "string"},
            },
        },
        "broker_enabled": _bool("Route the integration through Snyk Broker."),
    }


CAPABILITIES += [
    # --- SAST and secrets rule extensions -----------------------------------
    _cap(
        "snyk.list_sast_rule_extensions",
        "List SAST sanitizer rule extensions in a group.",
        {"group_id": _group(), **_paging(minimum=1, step=1)},
        ["group_id"],
    ),
    _cap(
        "snyk.get_sast_rule_extension",
        "Get one SAST rule extension.",
        {"group_id": _group(), "rule_extension_id": _rule_extension("sast")},
        ["group_id", "rule_extension_id"],
    ),
    _cap(
        "snyk.create_sast_rule_extension",
        "Create a SAST sanitizer rule extension, or copy an existing one.",
        {
            "group_id": _group(),
            **_sast_rule_props(),
            "copy_from": _str(
                "Rule extension UUID to copy instead, from snyk.list_sast_rule_extensions.",
                format="uuid",
            ),
        },
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "snyk.update_sast_rule_extension",
        "Change a SAST rule extension's signature, rules, description or status.",
        {
            "group_id": _group(),
            "rule_extension_id": _rule_extension("sast"),
            **_sast_rule_props(),
        },
        ["group_id", "rule_extension_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_sast_rule_extension",
        "Delete a SAST rule extension.",
        {"group_id": _group(), "rule_extension_id": _rule_extension("sast")},
        ["group_id", "rule_extension_id"],
        destructive=True,
    ),
    _cap(
        "snyk.create_sast_rule_extension_test",
        "Start an impact test of a SAST sanitizer against one project.",
        {
            "group_id": _group(),
            "org_id": _org(),
            "project_id": _project(),
            "fully_qualified_name": _str(
                "Fully qualified name of the sanitizer function to test."
            ),
            "rule_keys": _str_list("SAST rule keys to test the sanitizer with."),
            "sanitizer_type": {
                "type": "string",
                "enum": _SANITIZER_TYPES,
                "description": "How the sanitizer clears tainted data.",
            },
        },
        [
            "group_id",
            "org_id",
            "project_id",
            "fully_qualified_name",
            "rule_keys",
            "sanitizer_type",
        ],
    ),
    _cap(
        "snyk.get_sast_rule_extension_test",
        "Get the status of a SAST rule extension impact test.",
        {
            "group_id": _group(),
            "test_id": _str(
                "Test UUID, from snyk.create_sast_rule_extension_test.", format="uuid"
            ),
        },
        ["group_id", "test_id"],
    ),
    _cap(
        "snyk.get_sast_rule_extension_test_results",
        "Get the findings a SAST rule extension impact test adds or removes.",
        {
            "group_id": _group(),
            "test_id": _str(
                "Test UUID, from snyk.create_sast_rule_extension_test.", format="uuid"
            ),
        },
        ["group_id", "test_id"],
    ),
    _cap(
        "snyk.list_secrets_rule_extensions",
        "List custom secrets detection rules in a group.",
        {"group_id": _group(), **_paging(minimum=1, step=1)},
        ["group_id"],
    ),
    _cap(
        "snyk.get_secrets_rule_extension",
        "Get one secrets rule extension.",
        {"group_id": _group(), "rule_extension_id": _rule_extension("secrets")},
        ["group_id", "rule_extension_id"],
    ),
    _cap(
        "snyk.create_secrets_rule_extension",
        "Create a custom secrets regex rule, or copy an existing one.",
        {
            "group_id": _group(),
            **_secrets_rule_props(),
            "copy_from": _str(
                "Rule extension UUID to copy instead, from snyk.list_secrets_rule_extensions.",
                format="uuid",
            ),
        },
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "snyk.update_secrets_rule_extension",
        "Change a secrets rule extension's pattern, description or status.",
        {
            "group_id": _group(),
            "rule_extension_id": _rule_extension("secrets"),
            **_secrets_rule_props(),
        },
        ["group_id", "rule_extension_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_secrets_rule_extension",
        "Delete a secrets rule extension.",
        {"group_id": _group(), "rule_extension_id": _rule_extension("secrets")},
        ["group_id", "rule_extension_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_rule_extension_assignments",
        "List which orgs and groups each rule extension is assigned to.",
        {
            "group_id": _group(),
            "rule_extension_ids": _ids("Only these rule extension UUIDs."),
            "org_id": _str(
                "Only assignments to this org UUID, from snyk.list_orgs.", format="uuid"
            ),
            "scope_group_id": _str(
                "Only assignments to this group UUID, from snyk.list_groups.",
                format="uuid",
            ),
            **_paging(minimum=1, step=1),
        },
        ["group_id"],
    ),
    _cap(
        "snyk.create_rule_extension_assignments",
        "Assign rule extensions to orgs or groups.",
        {
            "group_id": _group(),
            "assignments": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "description": "Rule extension and scope pairs to create.",
                "items": {
                    "type": "object",
                    "properties": {
                        "rule_extension_id": {"type": "string", "format": "uuid"},
                        "scope_type": {"type": "string", "enum": ["group", "org"]},
                        "scope_id": {"type": "string", "format": "uuid"},
                    },
                    "required": ["rule_extension_id", "scope_type", "scope_id"],
                },
            },
        },
        ["group_id", "assignments"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_rule_extension_assignments",
        "Remove rule extension assignments by ID or by rule extension.",
        {
            "group_id": _group(),
            "assignment_ids": _ids(
                "Assignment UUIDs, from snyk.list_rule_extension_assignments."
            ),
            "rule_extension_id": _str(
                "Remove every assignment of this rule extension UUID.", format="uuid"
            ),
        },
        ["group_id"],
        destructive=True,
    ),
    # --- Snyk Apps: org creations and installs -----------------------------
    _cap(
        "snyk.list_org_apps",
        "List Snyk Apps created by an org. Client secrets are removed.",
        {"org_id": _org(), **_paging()},
        ["org_id"],
    ),
    _cap(
        "snyk.get_org_app",
        "Get one Snyk App created by an org. The client secret is removed.",
        {"org_id": _org(), "app_id": _org_app()},
        ["org_id", "app_id"],
    ),
    _cap(
        "snyk.create_org_app",
        "Create a Snyk App in an org. The generated client secret is not returned.",
        {
            "org_id": _org(),
            "name": _str("App name shown to users."),
            "context": {
                "type": "string",
                "enum": ["tenant", "user"],
                "description": "Whether the app acts for an org or tenant, or for a user.",
            },
            "redirect_uris": {
                "type": "array",
                "items": {"type": "string", "format": "uri"},
                "minItems": 1,
                "description": "Allowed OAuth redirect URIs.",
            },
            "scopes": _str_list("OAuth scopes the app requests, for example org.read."),
            "access_token_ttl_seconds": _int(
                "Access token lifetime in seconds.", minimum=3600, maximum=86400
            ),
        },
        ["org_id", "name", "context", "redirect_uris", "scopes"],
        destructive=True,
    ),
    _cap(
        "snyk.update_org_app",
        "Change a Snyk App's name, redirect URIs or token lifetime.",
        {
            "org_id": _org(),
            "app_id": _org_app(),
            "name": _str("New app name."),
            "redirect_uris": {
                "type": "array",
                "items": {"type": "string", "format": "uri"},
                "description": "New list of allowed OAuth redirect URIs.",
            },
            "access_token_ttl_seconds": _int(
                "Access token lifetime in seconds.", minimum=3600, maximum=86400
            ),
        },
        ["org_id", "app_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_org_app",
        "Delete a Snyk App and revoke its installs.",
        {"org_id": _org(), "app_id": _org_app()},
        ["org_id", "app_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_org_app_installs",
        "List Snyk Apps installed in an org. Client secrets are removed.",
        {
            "org_id": _org(),
            "expand": {
                "type": "array",
                "items": {"type": "string", "enum": ["app"]},
                "description": "Set to [app] to include app details.",
            },
            **_paging(),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.install_org_app",
        "Install a Snyk App in an org. The install client secret is not returned.",
        {
            "org_id": _org(),
            "app_id": _str("App UUID to install, from the app's owner.", format="uuid"),
        },
        ["org_id", "app_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_org_app_install",
        "Uninstall a Snyk App from an org.",
        {"org_id": _org(), "install_id": _app_install("org")},
        ["org_id", "install_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_app_installs",
        "List Snyk Apps installed in a group. Client secrets are removed.",
        {
            "group_id": _group(),
            "expand": {
                "type": "array",
                "items": {"type": "string", "enum": ["app"]},
                "description": "Set to [app] to include app details.",
            },
            **_paging(),
        },
        ["group_id"],
    ),
    _cap(
        "snyk.install_group_app",
        "Install a Snyk App in a group. The install client secret is not returned.",
        {
            "group_id": _group(),
            "app_id": _str("App UUID to install, from the app's owner.", format="uuid"),
        },
        ["group_id", "app_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_group_app_install",
        "Uninstall a Snyk App from a group.",
        {"group_id": _group(), "install_id": _app_install("group")},
        ["group_id", "install_id"],
        destructive=True,
    ),
    # --- Open source broker and private registry settings ------------------
    _cap(
        "snyk.get_org_opensource_broker",
        "Check whether open source scans go through Snyk Broker for an org.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.enable_org_opensource_broker",
        "Route an org's open source scans through Snyk Broker.",
        {"org_id": _org()},
        ["org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_org_opensource_broker",
        "Remove an org's open source broker setting.",
        {"org_id": _org()},
        ["org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.get_group_opensource_broker",
        "Check whether open source scans go through Snyk Broker for a group.",
        {"group_id": _group()},
        ["group_id"],
    ),
    _cap(
        "snyk.enable_group_opensource_broker",
        "Route a group's open source scans through Snyk Broker.",
        {"group_id": _group()},
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_group_opensource_broker",
        "Remove a group's open source broker setting.",
        {"group_id": _group()},
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "snyk.get_org_ecosystem_broker_settings",
        "Get the brokered integrations an org uses for one ecosystem.",
        {"org_id": _org(), "ecosystem": _ECOSYSTEM_PROP},
        ["org_id", "ecosystem"],
    ),
    _cap(
        "snyk.update_org_ecosystem_broker_settings",
        "Set the brokered integrations an org uses for one ecosystem.",
        {
            "org_id": _org(),
            "ecosystem": _ECOSYSTEM_PROP,
            "integrations": _ecosystem_integrations(),
        },
        ["org_id", "ecosystem", "integrations"],
        destructive=True,
    ),
    _cap(
        "snyk.get_org_private_registry_settings",
        "Get the private registries an org uses for one ecosystem.",
        {"org_id": _org(), "ecosystem": _ECOSYSTEM_PROP},
        ["org_id", "ecosystem"],
    ),
    _cap(
        "snyk.update_org_private_registry_settings",
        "Set the private registries an org uses for one ecosystem.",
        {
            "org_id": _org(),
            "ecosystem": _ECOSYSTEM_PROP,
            "integrations": _ecosystem_integrations(),
        },
        ["org_id", "ecosystem", "integrations"],
        destructive=True,
    ),
    # --- Universal Broker ----------------------------------------------------
    _cap(
        "snyk.list_broker_deployments",
        "List every Universal Broker deployment in a tenant.",
        {"tenant_id": _tenant(), **_paging(minimum=1, step=1)},
        ["tenant_id"],
    ),
    _cap(
        "snyk.list_install_broker_deployments",
        "List the Universal Broker deployments of one Broker app install.",
        {
            "tenant_id": _tenant(),
            "install_id": _install_id(),
            **_paging(minimum=1, step=1),
        },
        ["tenant_id", "install_id"],
    ),
    _cap(
        "snyk.create_broker_deployment",
        "Create a Universal Broker deployment.",
        {"tenant_id": _tenant(), "install_id": _install_id(), **_deployment_props()},
        ["tenant_id", "install_id", "broker_app_installed_in_org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.update_broker_deployment",
        "Change a Universal Broker deployment's metadata.",
        {**_deployment_path(), **_deployment_props()},
        ["tenant_id", "install_id", "deployment_id", "broker_app_installed_in_org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_broker_deployment",
        "Delete a Universal Broker deployment.",
        _deployment_path(),
        ["tenant_id", "install_id", "deployment_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_broker_connections",
        "List the connections of a Broker deployment. Encrypted secrets are removed.",
        {**_deployment_path(), **_paging(minimum=1, step=1)},
        ["tenant_id", "install_id", "deployment_id"],
    ),
    _cap(
        "snyk.get_broker_connection",
        "Get one Broker connection. Encrypted secrets are removed.",
        {**_deployment_path(), "connection_id": _connection()},
        ["tenant_id", "install_id", "deployment_id", "connection_id"],
    ),
    _cap(
        "snyk.create_broker_connection",
        "Create a Broker connection on a deployment.",
        {**_deployment_path(), **_connection_props()},
        ["tenant_id", "install_id", "deployment_id", "name", "connection_type"],
        destructive=True,
    ),
    _cap(
        "snyk.update_broker_connection",
        "Replace a Broker connection's name and configuration.",
        {**_deployment_path(), "connection_id": _connection(), **_connection_props()},
        [
            "tenant_id",
            "install_id",
            "deployment_id",
            "connection_id",
            "name",
            "connection_type",
        ],
        destructive=True,
    ),
    _cap(
        "snyk.delete_broker_connection",
        "Delete one Broker connection.",
        {**_deployment_path(), "connection_id": _connection()},
        ["tenant_id", "install_id", "deployment_id", "connection_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_broker_connections",
        "Delete every connection on a Broker deployment.",
        _deployment_path(),
        ["tenant_id", "install_id", "deployment_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_org_broker_connections",
        "List the Broker connections available to an org.",
        {"org_id": _org(), **_paging(minimum=1, step=1)},
        ["org_id"],
    ),
    _cap(
        "snyk.list_broker_connection_integrations",
        "List the org integrations that use a Broker connection.",
        {
            "tenant_id": _tenant(),
            "connection_id": _str(
                "Broker connection UUID, from snyk.list_broker_connections.",
                format="uuid",
            ),
            **_paging(minimum=1, step=1),
        },
        ["tenant_id", "connection_id"],
    ),
    _cap(
        "snyk.create_broker_connection_integration",
        "Attach an org integration to a Broker connection.",
        {
            "tenant_id": _tenant(),
            "connection_id": _str(
                "Broker connection UUID, from snyk.list_broker_connections.",
                format="uuid",
            ),
            "org_id": _org(),
            "integration_type": _str("Integration type, for example github."),
            "integration_id": _str(
                "Integration UUID, from snyk.list_integrations.", format="uuid"
            ),
        },
        ["tenant_id", "connection_id", "org_id", "integration_type"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_broker_connection_integration",
        "Detach an org integration from a Broker connection.",
        {
            "tenant_id": _tenant(),
            "connection_id": _str(
                "Broker connection UUID, from snyk.list_broker_connections.",
                format="uuid",
            ),
            "org_id": _org(),
            "integration_id": _str(
                "Integration UUID, from snyk.list_broker_connection_integrations.",
                format="uuid",
            ),
        },
        ["tenant_id", "connection_id", "org_id", "integration_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_broker_bulk_migration_orgs",
        "List orgs whose classic Broker integrations can move to a connection.",
        {
            **_deployment_path(),
            "connection_id": _connection(),
            **_paging(minimum=1, step=1),
        },
        ["tenant_id", "install_id", "deployment_id", "connection_id"],
    ),
    _cap(
        "snyk.start_broker_bulk_migration",
        "Move classic Broker integrations onto a Universal Broker connection.",
        {**_deployment_path(), "connection_id": _connection()},
        ["tenant_id", "install_id", "deployment_id", "connection_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_deployment_broker_contexts",
        "List the Broker contexts of a deployment.",
        {**_deployment_path(), **_paging(minimum=1, step=1)},
        ["tenant_id", "install_id", "deployment_id"],
    ),
    _cap(
        "snyk.list_connection_broker_contexts",
        "List the Broker contexts of a connection.",
        {
            "tenant_id": _tenant(),
            "install_id": _install_id(),
            "connection_id": _str(
                "Broker connection UUID, from snyk.list_broker_connections.",
                format="uuid",
            ),
            **_paging(minimum=1, step=1),
        },
        ["tenant_id", "install_id", "connection_id"],
    ),
    _cap(
        "snyk.get_broker_context",
        "Get one Broker context.",
        {
            "tenant_id": _tenant(),
            "install_id": _install_id(),
            "context_id": _str(
                "Broker context UUID, from snyk.list_deployment_broker_contexts.",
                format="uuid",
            ),
        },
        ["tenant_id", "install_id", "context_id"],
    ),
    _cap(
        "snyk.create_broker_context",
        "Create a Broker context for a connection on a deployment.",
        {
            **_deployment_path(),
            "connection_id": _connection(),
            "context": {
                "type": "object",
                "description": "Context key and value pairs the connection uses.",
            },
        },
        ["tenant_id", "install_id", "deployment_id", "connection_id", "context"],
        destructive=True,
    ),
    _cap(
        "snyk.update_broker_context",
        "Replace the key and value pairs of a Broker context.",
        {
            "tenant_id": _tenant(),
            "install_id": _install_id(),
            "context_id": _str(
                "Broker context UUID, from snyk.list_deployment_broker_contexts.",
                format="uuid",
            ),
            "context": {
                "type": "object",
                "description": "New context key and value pairs.",
            },
        },
        ["tenant_id", "install_id", "context_id", "context"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_broker_context",
        "Delete a Broker context.",
        {
            "tenant_id": _tenant(),
            "install_id": _install_id(),
            "context_id": _str(
                "Broker context UUID, from snyk.list_deployment_broker_contexts.",
                format="uuid",
            ),
        },
        ["tenant_id", "install_id", "context_id"],
        destructive=True,
    ),
    _cap(
        "snyk.update_broker_context_integration",
        "Apply a Broker context to an org integration.",
        {
            "tenant_id": _tenant(),
            "install_id": _install_id(),
            "context_id": _str(
                "Broker context UUID, from snyk.list_deployment_broker_contexts.",
                format="uuid",
            ),
            "integration_id": _str(
                "Integration UUID, from snyk.list_integrations.", format="uuid"
            ),
            "org_id": _org(),
        },
        ["tenant_id", "install_id", "context_id", "integration_id", "org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_broker_context_integration",
        "Stop applying a Broker context to an integration.",
        {
            "tenant_id": _tenant(),
            "install_id": _install_id(),
            "context_id": _str(
                "Broker context UUID, from snyk.list_deployment_broker_contexts.",
                format="uuid",
            ),
            "integration_id": _str(
                "Integration UUID, from snyk.get_broker_context.", format="uuid"
            ),
        },
        ["tenant_id", "install_id", "context_id", "integration_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_broker_credentials",
        "List the credential references of a Broker deployment.",
        {**_deployment_path(), **_paging(minimum=1, step=1)},
        ["tenant_id", "install_id", "deployment_id"],
    ),
    _cap(
        "snyk.get_broker_credential",
        "Get one Broker deployment credential reference.",
        {**_deployment_path(), "credential_id": _broker_credential()},
        ["tenant_id", "install_id", "deployment_id", "credential_id"],
    ),
    _cap(
        "snyk.create_broker_credentials",
        "Register environment variable credential references on a deployment.",
        {
            **_deployment_path(),
            "credentials": {
                "type": "array",
                "minItems": 1,
                "maxItems": 100,
                "description": "Credential references to create.",
                "items": {
                    "type": "object",
                    "properties": {
                        "environment_variable_name": {"type": "string"},
                        "type": {"type": "string"},
                        "comment": {"type": "string"},
                    },
                    "required": ["environment_variable_name", "type"],
                },
            },
        },
        ["tenant_id", "install_id", "deployment_id", "credentials"],
        destructive=True,
    ),
    _cap(
        "snyk.update_broker_credential",
        "Change a Broker credential reference.",
        {
            **_deployment_path(),
            "credential_id": _broker_credential(),
            **_broker_credential_item(),
        },
        [
            "tenant_id",
            "install_id",
            "deployment_id",
            "credential_id",
            "environment_variable_name",
            "type",
        ],
        destructive=True,
    ),
    _cap(
        "snyk.delete_broker_credential",
        "Delete a Broker credential reference.",
        {**_deployment_path(), "credential_id": _broker_credential()},
        ["tenant_id", "install_id", "deployment_id", "credential_id"],
        destructive=True,
    ),
    # --- Container registry import policy -----------------------------------
    _cap(
        "snyk.get_container_import_policy",
        "Get the automatic import policy of a container registry integration.",
        {"org_id": _org(), "integration_id": _container_integration()},
        ["org_id", "integration_id"],
    ),
    _cap(
        "snyk.create_container_import_policy",
        "Create the automatic import policy of a container registry integration.",
        {
            "org_id": _org(),
            "integration_id": _container_integration(),
            "policy": _import_policy(),
        },
        ["org_id", "integration_id", "policy"],
        destructive=True,
    ),
    _cap(
        "snyk.update_container_import_policy",
        "Replace the automatic import policy of a container registry integration.",
        {
            "org_id": _org(),
            "integration_id": _container_integration(),
            "policy": _import_policy(),
        },
        ["org_id", "integration_id", "policy"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_container_import_policy",
        "Delete the automatic import policy of a container registry integration.",
        {"org_id": _org(), "integration_id": _container_integration()},
        ["org_id", "integration_id"],
        destructive=True,
    ),
    _cap(
        "snyk.create_container_import_dry_run",
        "Preview which images an import policy would import or delete.",
        {
            "org_id": _org(),
            "integration_id": _container_integration(),
            "policy": _import_policy(),
        },
        ["org_id", "integration_id", "policy"],
    ),
    _cap(
        "snyk.get_container_import_dry_run",
        "Get the status and result of an import policy dry run.",
        {
            "org_id": _org(),
            "integration_id": _container_integration(),
            "job_id": _str(
                "Dry run job UUID, from snyk.create_container_import_dry_run.",
                format="uuid",
            ),
        },
        ["org_id", "integration_id", "job_id"],
    ),
    # --- v1: integration credentials ---------------------------------------
    _cap(
        "snyk.add_integration",
        "Connect an SCM or container registry integration to an org. Broker tokens are removed.",
        {"org_id": _org(), **_v1_integration_props()},
        ["org_id", "integration_type"],
        destructive=True,
    ),
    _cap(
        "snyk.update_integration",
        "Change an integration's credentials or Broker setting. Broker tokens are removed.",
        {
            "org_id": _org(),
            "integration_id": _str("Integration UUID, from snyk.list_integrations."),
            **_v1_integration_props(),
        },
        ["org_id", "integration_id", "integration_type"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_integration_credentials",
        "Remove the stored credentials of an integration.",
        {
            "org_id": _org(),
            "integration_id": _str("Integration UUID, from snyk.list_integrations."),
        },
        ["org_id", "integration_id"],
        destructive=True,
    ),
    _cap(
        "snyk.switch_integration_broker_token",
        "Promote an integration's provisional Broker token and retire the old one.",
        {
            "org_id": _org(),
            "integration_id": _str("Integration UUID, from snyk.list_integrations."),
        },
        ["org_id", "integration_id"],
        destructive=True,
    ),
    _cap(
        "snyk.clone_integration",
        "Copy an integration, with settings and credentials, to another org.",
        {
            "org_id": _org(),
            "integration_id": _str("Integration UUID, from snyk.list_integrations."),
            "destination_org_id": _str(
                "Org UUID to copy into, from snyk.list_orgs.", format="uuid"
            ),
        },
        ["org_id", "integration_id", "destination_org_id"],
        destructive=True,
    ),
]


def _tenant_role():
    return _enum_ref(
        "snyk.list_tenant_roles",
        "Tenant role UUID, from snyk.list_tenant_roles.",
        "$.data[*].id",
        "$.data[*].attributes.name",
        ("tenant_id",),
    )


def _sso_connection():
    return _group_scoped(
        "snyk.list_group_sso_connections",
        "SSO connection UUID, from snyk.list_group_sso_connections.",
    )


def _group_policy():
    return _group_scoped(
        "snyk.list_group_policies", "Policy UUID, from snyk.list_group_policies."
    )


_PACKAGE_ECOSYSTEMS = ["npm", "pypi", "maven", "nuget", "golang"]
_LANGUAGES = ["javascript", "python", "dotnet", "php", "golang", "java"]
_CLOUD_KINDS = ["aws", "google", "azure", "scm", "tfc", "cli"]


def _cloud_environment():
    return _org_scoped(
        "snyk.list_cloud_environments",
        "Cloud environment UUID, from snyk.list_cloud_environments.",
    )


def _cloud_options(description):
    return {
        "type": "object",
        "description": description,
        "properties": {
            "role_arn": {"type": "string"},
            "identity_provider": {"type": "string", "format": "uri"},
            "project_id": {"type": "string"},
            "service_account_email": {"type": "string", "format": "email"},
            "application_id": {"type": "string"},
            "subscription_id": {"type": "string"},
            "tenant_id": {"type": "string"},
        },
    }


def _test_id(source="snyk.get_test_job"):
    return _str(f"Test UUID, from {source}.", format="uuid")


def _asset_change_props():
    return {
        "class": {
            "type": "object",
            "description": "Asset class with rank, display_name and locked.",
            "properties": {
                "rank": {"type": "integer", "enum": [1, 2, 3, 4]},
                "display_name": {"type": "string", "enum": ["A", "B", "C", "D"]},
                "locked": {"type": "boolean"},
            },
        },
        "add_labels": _str_list("Labels to add."),
        "remove_labels": _str_list("Labels to remove."),
        "add_tags": {
            "type": "object",
            "description": "Tags to add as key and value pairs.",
            "additionalProperties": {"type": "string"},
        },
        "remove_tags": _str_list("Tag keys to remove."),
    }


def _group_asset():
    return _str("Asset UUID, from snyk.search_group_assets.", format="uuid")


def _aliases(with_id):
    props = {
        "url": {"type": "string"},
        "new_url": {"type": "string"},
    }
    required = ["url", "new_url"]
    if with_id:
        props["id"] = {"type": "string", "format": "uuid"}
        required.append("id")
    return {
        "type": "array",
        "minItems": 1,
        "maxItems": 100,
        "description": "Repository URL and alias URL pairs"
        + (", with the asset UUID." if with_id else "."),
        "items": {"type": "object", "properties": props, "required": required},
    }


def _scope_id(scope):
    return {"org": _org, "group": _group, "tenant": _tenant}[scope]()


_INVENTORY_TYPES = ["container_images", "sboms", "repositories"]


def _inventory_fields():
    return {
        "type": "object",
        "description": "Sparse fields per asset type, for example {repositories: name,url}.",
        "additionalProperties": {"type": "string"},
    }


def _inventory_asset(scope):
    return _enum_ref(
        f"snyk.list_{scope}_inventory_assets",
        f"Asset UUID, from snyk.list_{scope}_inventory_assets.",
        "$.data[*].id",
        "$.data[*].attributes.name",
        (f"{scope}_id",),
    )


def _inventory_caps(scope):
    sid = f"{scope}_id"
    where = {"org": "an org", "group": "a group", "tenant": "a tenant"}[scope]
    base = {sid: _scope_id(scope)}
    asset = {**base, "asset_id": _inventory_asset(scope)}
    return [
        _cap(
            f"snyk.list_{scope}_inventory_assets",
            f"List or filter the asset inventory of {where}.",
            {
                **base,
                "filter": _str("RSQL filter, for example type==repositories."),
                "sort": _str(
                    "Sort fields, comma separated. Prefix with - for descending."
                ),
                "fields": _inventory_fields(),
                "meta_count": {
                    "type": "string",
                    "enum": ["with", "only"],
                    "description": "Include a total count, or return only the count.",
                },
                **_paging(step=1),
            },
            [sid],
        ),
        _cap(
            f"snyk.update_{scope}_inventory_assets",
            f"Change labels, tags or class of many assets in {where}.",
            {
                **base,
                "assets": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Assets to change, each with asset_id, asset_type and changes.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "asset_id": {"type": "string", "format": "uuid"},
                            "asset_type": {"type": "string", "enum": _INVENTORY_TYPES},
                            **_asset_change_props(),
                        },
                        "required": ["asset_id", "asset_type"],
                    },
                },
            },
            [sid, "assets"],
            destructive=True,
        ),
        _cap(
            f"snyk.list_{scope}_inventory_filters",
            f"List the fields the asset inventory of {where} can filter on.",
            {
                **base,
                "asset_types": _str("Asset types, comma separated, for example sboms."),
                **_paging(step=1),
            },
            [sid],
        ),
        _cap(
            f"snyk.list_{scope}_inventory_filter_values",
            "Suggest values for one inventory filter field.",
            {
                **base,
                "filter_id": _str(
                    f"Filter field UUID, from snyk.list_{scope}_inventory_filters.",
                    format="uuid",
                ),
                "q": _str("Search text to narrow the values."),
                "keys_only": _bool("Return only the keys of object values."),
                "key": _str("Return only the values of this object key."),
                **_paging(step=1),
            },
            [sid, "filter_id"],
        ),
        _cap(
            f"snyk.list_{scope}_inventory_group_fields",
            f"List the fields the asset inventory of {where} can group by.",
            {
                **base,
                "asset_types": _str("Asset types, comma separated, for example sboms."),
                **_paging(step=1),
            },
            [sid],
        ),
        _cap(
            f"snyk.list_{scope}_inventory_group_values",
            "Aggregate inventory assets by one group field.",
            {
                **base,
                "group_field_id": _str(
                    f"Group field UUID, from snyk.list_{scope}_inventory_group_fields.",
                    format="uuid",
                ),
                "asset_types": _str("Asset types, comma separated, for example sboms."),
                "filter": _str("RSQL filter for the assets to aggregate."),
                "sort": _str(
                    "Sort fields, comma separated. Prefix with - for descending."
                ),
                "meta_fields": _enum_list(
                    _INVENTORY_META_FIELDS, "Meta fields to include per group value."
                ),
                "aggregate": {
                    "type": "object",
                    "description": "Aggregate function per meta field, for example {risk_score: max}.",
                    "additionalProperties": {"type": "string"},
                },
                **_paging(step=1),
            },
            [sid, "group_field_id"],
        ),
        _cap(
            f"snyk.lookup_{scope}_inventory_asset",
            "Find one inventory asset by natural key or alias.",
            {
                **base,
                "type": {
                    "type": "string",
                    "enum": _INVENTORY_TYPES,
                    "description": "Asset type to search.",
                },
                "key": _str("Natural key or alias, such as a repository URL."),
                "fields": _inventory_fields(),
            },
            [sid, "type", "key"],
        ),
        _cap(
            f"snyk.create_{scope}_inventory_search",
            f"Start an asynchronous search of the asset inventory of {where}.",
            {
                **base,
                "filter": _str("RSQL filter, for example type==repositories."),
                "sort": _str(
                    "Sort fields, comma separated. Prefix with - for descending."
                ),
                "limit": _int(
                    "Maximum number of results, 10 to 100.", minimum=10, maximum=100
                ),
                "meta_count": {
                    "type": "string",
                    "enum": ["with", "only"],
                    "description": "Include a total count, or return only the count.",
                },
            },
            [sid],
        ),
        _cap(
            f"snyk.get_{scope}_inventory_search_results",
            "Get the results of an asynchronous inventory search.",
            {
                **base,
                "search_id": _str(
                    f"Search UUID, from snyk.create_{scope}_inventory_search.",
                    format="uuid",
                ),
                "sort": _str(
                    "Sort fields, comma separated. Prefix with - for descending."
                ),
                "fields": _inventory_fields(),
                **_paging(step=1),
            },
            [sid, "search_id"],
        ),
        _cap(
            f"snyk.get_{scope}_inventory_asset",
            "Get one inventory asset.",
            {**asset, "fields": _inventory_fields()},
            [sid, "asset_id"],
        ),
        _cap(
            f"snyk.update_{scope}_inventory_asset",
            "Change the labels, tags or class of one inventory asset.",
            {
                **asset,
                "asset_type": {
                    "type": "string",
                    "enum": _INVENTORY_TYPES,
                    "description": "Type of the asset, from its type field.",
                },
                **_asset_change_props(),
            },
            [sid, "asset_id", "asset_type"],
            destructive=True,
        ),
        _cap(
            f"snyk.list_{scope}_inventory_asset_projects",
            "List the projects linked to an inventory asset.",
            {
                **asset,
                "canonical": {
                    "type": "string",
                    "enum": ["with", "only", "none"],
                    "description": "Include, limit to, or leave out canonical projects.",
                },
                "target_id": _str(
                    "Only projects of this target UUID, from snyk.list_targets.",
                    format="uuid",
                ),
                "sort": {
                    "type": "string",
                    "enum": [
                        "snapshot_created_at",
                        "-snapshot_created_at",
                        "issues",
                        "-issues",
                    ],
                    "description": "Sort order.",
                },
                **_paging(step=1),
            },
            [sid, "asset_id"],
        ),
        _cap(
            f"snyk.list_{scope}_inventory_asset_targets",
            "List the targets linked to an inventory asset.",
            {**asset, **_paging(step=1)},
            [sid, "asset_id"],
        ),
    ]


CAPABILITIES += [
    # --- Beta: access requests, users, SSO ----------------------------------
    _cap(
        "snyk.list_self_access_requests",
        "List the caller's pending org access requests.",
        {
            "org_ids": _ids("Only requests for these org UUIDs, from snyk.list_orgs."),
            **_paging(),
        },
    ),
    _cap(
        "snyk.get_org_user",
        "Get one user of an org.",
        {
            "org_id": _org(),
            "user_id": _str(
                "User UUID, from snyk.list_org_memberships.", format="uuid"
            ),
        },
        ["org_id", "user_id"],
    ),
    _cap(
        "snyk.update_group_user_role",
        "Change a user's role in a group.",
        {
            "group_id": _group(),
            "user_id": _str(
                "User UUID, from snyk.list_group_memberships.", format="uuid"
            ),
            "role": _str("Role name, from snyk.list_group_roles."),
        },
        ["group_id", "user_id", "role"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_sso_connections",
        "List the SSO connections of a group.",
        {"group_id": _group(), **_paging()},
        ["group_id"],
    ),
    _cap(
        "snyk.list_group_sso_connection_users",
        "List the users who sign in through a group SSO connection.",
        {"group_id": _group(), "sso_id": _sso_connection(), **_paging()},
        ["group_id", "sso_id"],
    ),
    _cap(
        "snyk.delete_group_sso_connection_user",
        "Remove a user from a group SSO connection.",
        {
            "group_id": _group(),
            "sso_id": _sso_connection(),
            "user_id": _str(
                "User UUID, from snyk.list_group_sso_connection_users.", format="uuid"
            ),
        },
        ["group_id", "sso_id", "user_id"],
        destructive=True,
    ),
    # --- Beta: tenant roles and memberships ---------------------------------
    _cap(
        "snyk.list_tenant_roles",
        "List the roles of a tenant.",
        {
            "tenant_id": _tenant(),
            "name": _str("Filter by role name."),
            "custom": _bool("Only custom roles when true, only built in when false."),
            "assignable_by_me": _bool("Only roles the caller can assign."),
            "expand_permissions": _bool("Include every permission of each role."),
            **_paging(),
        },
        ["tenant_id"],
    ),
    _cap(
        "snyk.get_tenant_role",
        "Get one tenant role.",
        {
            "tenant_id": _tenant(),
            "role_id": _tenant_role(),
            "has_users_assigned": _bool("Include the memberships that use the role."),
        },
        ["tenant_id", "role_id"],
    ),
    _cap(
        "snyk.create_tenant_role",
        "Create a custom tenant role.",
        {
            "tenant_id": _tenant(),
            "name": _str("Role name."),
            "description": _str("Role description."),
            "permissions": _str_list("Permission names, for example tenant.read."),
        },
        ["tenant_id", "name", "description", "permissions"],
        destructive=True,
    ),
    _cap(
        "snyk.update_tenant_role",
        "Change a custom tenant role's name, description or permissions.",
        {
            "tenant_id": _tenant(),
            "role_id": _tenant_role(),
            "name": _str("New role name."),
            "description": _str("New role description."),
            "permissions": _str_list("New full list of permission names."),
            "force": _bool("Apply even when users hold the role."),
        },
        ["tenant_id", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_tenant_role",
        "Delete a custom tenant role.",
        {"tenant_id": _tenant(), "role_id": _tenant_role()},
        ["tenant_id", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_tenant_memberships",
        "List the members of a tenant.",
        {
            "tenant_id": _tenant(),
            "sort_by": {
                "type": "string",
                "enum": [
                    "username",
                    "user_display_name",
                    "email",
                    "login_method",
                    "role_name",
                ],
                "description": "Field to sort members by.",
            },
            "sort_order": {
                "type": "string",
                "enum": ["ASC", "DESC"],
                "description": "Sort direction.",
            },
            "email": _str("Filter by member email."),
            "user_id": _str("Filter by user UUID.", format="uuid"),
            "name": _str("Filter by member name."),
            "username": _str("Filter by username."),
            "connection_type": _str("Filter by login connection type."),
            "role_name": _str("Filter by role name."),
            "account_type": {
                "type": "string",
                "enum": ["user", "service"],
                "description": "Users or service accounts. Defaults to user.",
            },
            **_paging(),
        },
        ["tenant_id"],
    ),
    _cap(
        "snyk.update_tenant_membership",
        "Give a tenant member a different role.",
        {
            "tenant_id": _tenant(),
            "membership_id": _enum_ref(
                "snyk.list_tenant_memberships",
                "Membership UUID, from snyk.list_tenant_memberships.",
                "$.data[*].id",
                "$.data[*].id",
                ("tenant_id",),
            ),
            "role_id": _tenant_role(),
        },
        ["tenant_id", "membership_id", "role_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_tenant_membership",
        "Remove a user from a tenant.",
        {
            "tenant_id": _tenant(),
            "membership_id": _enum_ref(
                "snyk.list_tenant_memberships",
                "Membership UUID, from snyk.list_tenant_memberships.",
                "$.data[*].id",
                "$.data[*].id",
                ("tenant_id",),
            ),
        },
        ["tenant_id", "membership_id"],
        destructive=True,
    ),
    # --- Beta: group policies and policy events -----------------------------
    _cap(
        "snyk.list_group_policies",
        "List the group level ignore, annotation and severity policies.",
        {"group_id": _group(), **_paging()},
        ["group_id"],
    ),
    _cap(
        "snyk.create_group_policy",
        "Create a group level policy that ignores, annotates or re-rates findings.",
        {
            "group_id": _group(),
            "name": _str("Policy name."),
            "action_type": {
                "type": "string",
                "enum": ["ignore", "annotation", "severity-override"],
                "description": "What the policy does to matching findings.",
            },
            "action": {
                "type": "object",
                "description": "Action data: ignore_type, value or severity, plus reason.",
                "properties": {
                    "ignore_type": {
                        "type": "string",
                        "enum": ["wont-fix", "not-vulnerable", "temporary-ignore"],
                    },
                    "value": {"type": "string"},
                    "severity": {
                        "type": "string",
                        "enum": ["low", "medium", "high", "critical"],
                    },
                    "reason": {"type": "string"},
                },
            },
            "conditions": {
                "type": "array",
                "minItems": 1,
                "description": "Conditions joined with and, each a field, operator and value list.",
                "items": {
                    "type": "object",
                    "properties": {
                        "field": {"type": "string", "enum": ["exploit-maturity"]},
                        "operator": {
                            "type": "string",
                            "enum": ["includes", "not-includes"],
                        },
                        "value": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["field", "operator", "value"],
                },
            },
        },
        ["group_id", "name", "action_type", "action", "conditions"],
        destructive=True,
    ),
    _cap(
        "snyk.update_group_policy",
        "Change a group level policy.",
        {
            "group_id": _group(),
            "policy_id": _group_policy(),
            "name": _str("New policy name."),
            "action_type": {
                "type": "string",
                "enum": ["ignore", "annotation", "severity-override"],
                "description": "New action type. Send action with it.",
            },
            "action": {
                "type": "object",
                "description": "New action data: ignore_type, value or severity, plus reason.",
            },
            "conditions": {
                "type": "array",
                "minItems": 1,
                "description": "New conditions, each a field, operator and value list.",
                "items": {"type": "object"},
            },
        },
        ["group_id", "policy_id"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_group_policy",
        "Delete a group level policy.",
        {"group_id": _group(), "policy_id": _group_policy()},
        ["group_id", "policy_id"],
        destructive=True,
    ),
    _cap(
        "snyk.list_policy_events",
        "List the change history of an org policy.",
        {
            "org_id": _org(),
            "policy_id": _org_scoped(
                "snyk.list_policies", "Policy UUID, from snyk.list_policies."
            ),
            **_paging(),
        },
        ["org_id", "policy_id"],
    ),
    # --- Beta: packages, language and open source settings ------------------
    _cap(
        "snyk.get_package",
        "Get package metadata from Snyk's package database.",
        {
            "org_id": _org(),
            "ecosystem": {
                "type": "string",
                "enum": _PACKAGE_ECOSYSTEMS,
                "description": "Package ecosystem.",
            },
            "package_name": _str("Package name, for example lodash."),
        },
        ["org_id", "ecosystem", "package_name"],
    ),
    _cap(
        "snyk.get_package_version",
        "Get metadata for one version of a package.",
        {
            "org_id": _org(),
            "ecosystem": {
                "type": "string",
                "enum": _PACKAGE_ECOSYSTEMS,
                "description": "Package ecosystem.",
            },
            "package_name": _str("Package name, for example lodash."),
            "package_version": _str("Package version, for example 4.17.21."),
        },
        ["org_id", "ecosystem", "package_name", "package_version"],
    ),
    _cap(
        "snyk.list_org_language_settings",
        "List the open source language settings of an org.",
        {"org_id": _org(), **_paging()},
        ["org_id"],
    ),
    _cap(
        "snyk.update_org_language_settings",
        "Change the package manager settings of one language in an org.",
        {
            "org_id": _org(),
            "language": {
                "type": "string",
                "enum": _LANGUAGES,
                "description": "Language to change.",
            },
            "package_managers": {
                "type": "object",
                "description": "Settings per package manager, for example {npm: {...}}.",
            },
        },
        ["org_id", "language", "package_managers"],
        destructive=True,
    ),
    _cap(
        "snyk.get_org_opensource_settings",
        "Get the open source settings of an org, such as reachability.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.get_org_secrets_settings",
        "Check whether Snyk Secrets scanning is on for an org.",
        {"org_id": _org()},
        ["org_id"],
    ),
    _cap(
        "snyk.update_org_secrets_settings",
        "Turn Snyk Secrets scanning on or off for an org.",
        {"org_id": _org(), "secrets_enabled": _bool("Scan for secrets when true.")},
        ["org_id", "secrets_enabled"],
        destructive=True,
    ),
    _cap(
        "snyk.list_risk_db_models",
        "List AI models in Snyk's risk database.",
        {
            "tenant_id": _tenant(),
            "provider": _str_list("Only models from these provider slugs."),
            "has_risk_assessment": _bool("Only models with risk scores when true."),
            "risk_assessment_complete": _bool("Only fully assessed models when true."),
            "last_updated_after": _str(
                "Only models updated after this time.", format="date-time"
            ),
            "model_name": _str("Only the model with this name or alias."),
            **_paging(),
        },
        ["tenant_id"],
    ),
    _cap(
        "snyk.get_risk_db_model",
        "Get one AI model from Snyk's risk database.",
        {
            "tenant_id": _tenant(),
            "model_id": _enum_ref(
                "snyk.list_risk_db_models",
                "Model UUID, from snyk.list_risk_db_models.",
                "$.data[*].id",
                "$.data[*].attributes.name",
                ("tenant_id",),
            ),
        },
        ["tenant_id", "model_id"],
    ),
    # --- Beta: AI-BOM -------------------------------------------------------
    _cap(
        "snyk.create_ai_bom",
        "Start an AI-BOM job for a code bundle, an upload or an SCM target.",
        {
            "org_id": _org(),
            "bundle_id": _str("Code bundle ID from a Snyk CLI upload."),
            "upload_revision_id": _str("Upload revision UUID.", format="uuid"),
            "target_id": _str("Target UUID, from snyk.list_targets.", format="uuid"),
            "target_version": _str("Branch or commit of the target."),
            "enriched": _bool("Run slower enrichment steps."),
        },
        ["org_id"],
        destructive=True,
    ),
    _cap(
        "snyk.upload_ai_bom",
        "Start an AI-BOM job for uploaded code and store it under a repo name.",
        {
            "org_id": _org(),
            "repo_name": _str("Repository name to file the AI-BOM under."),
            "bundle_id": _str("Code bundle ID from a Snyk CLI upload."),
            "upload_revision_id": _str("Upload revision UUID.", format="uuid"),
            "enriched": _bool("Run slower enrichment steps."),
        },
        ["org_id", "repo_name"],
        destructive=True,
    ),
    _cap(
        "snyk.get_ai_bom_job",
        "Get the status of an AI-BOM job.",
        {
            "org_id": _org(),
            "job_id": _str("Job UUID, from snyk.create_ai_bom.", format="uuid"),
        },
        ["org_id", "job_id"],
    ),
    _cap(
        "snyk.get_ai_bom",
        "Get a finished AI-BOM.",
        {
            "org_id": _org(),
            "ai_bom_id": _str("AI-BOM UUID, from snyk.get_ai_bom_job.", format="uuid"),
        },
        ["org_id", "ai_bom_id"],
    ),
    # --- Beta: cloud --------------------------------------------------------
    _cap(
        "snyk.list_cloud_environments",
        "List the cloud environments of an org.",
        {
            "org_id": _org(),
            "name": _str("Names to match, comma separated."),
            "kind": {
                "type": "string",
                "enum": _CLOUD_KINDS,
                "description": "Only environments of this kind.",
            },
            "status": {
                "type": "string",
                "enum": ["queued", "in_progress", "success", "error", "null"],
                "description": "Only environments whose latest scan has this status.",
            },
            "environment_ids": _ids("Only these environment UUIDs."),
            "project_id": _str(
                "Only the environment of this project UUID.", format="uuid"
            ),
            "created_after": _str("Created after this time.", format="date-time"),
            "created_before": _str("Created before this time.", format="date-time"),
            "updated_after": _str("Updated after this time.", format="date-time"),
            "updated_before": _str("Updated before this time.", format="date-time"),
            **_paging(),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.create_cloud_environment",
        "Connect an AWS, Google Cloud or Azure environment to an org.",
        {
            "org_id": _org(),
            "kind": {
                "type": "string",
                "enum": _CLOUD_KINDS,
                "description": "Cloud provider kind.",
            },
            "name": _str("Environment name."),
            "options": _cloud_options(
                "Provider options: role_arn, Google identity details or Azure IDs."
            ),
        },
        ["org_id", "kind", "options"],
        destructive=True,
    ),
    _cap(
        "snyk.update_cloud_environment",
        "Change a cloud environment's name or provider options.",
        {
            "org_id": _org(),
            "environment_id": _cloud_environment(),
            "name": _str("New environment name."),
            "options": _cloud_options("Provider options, same shape as on create."),
        },
        ["org_id", "environment_id", "options"],
        destructive=True,
    ),
    _cap(
        "snyk.delete_cloud_environment",
        "Disconnect and delete a cloud environment.",
        {"org_id": _org(), "environment_id": _cloud_environment()},
        ["org_id", "environment_id"],
        destructive=True,
    ),
    _cap(
        "snyk.generate_cloud_permissions",
        "Generate the IaC template that grants Snyk read access to a cloud account.",
        {
            "org_id": _org(),
            "platform": {
                "type": "string",
                "enum": ["aws", "azure", "google"],
                "description": "Cloud platform.",
            },
            "template_type": {
                "type": "string",
                "enum": ["cf", "tf", "bash"],
                "description": "Template format: CloudFormation, Terraform or bash.",
            },
            "options": _cloud_options("Azure only: subscription_id and tenant_id."),
        },
        ["org_id", "platform", "template_type"],
    ),
    _cap(
        "snyk.list_cloud_resources",
        "List cloud resources found in an org's environments.",
        {
            "org_id": _org(),
            "environment_id": _str("Environment UUIDs, comma separated."),
            "resource_type": _str("Resource types, comma separated."),
            "resource_id": _str("Resource IDs, comma separated."),
            "native_id": _str("Native IDs such as AWS ARNs, comma separated."),
            "platform": _str("Platforms, comma separated, for example aws."),
            "name": _str("Resource names, comma separated."),
            "kind": _str("Resource kinds, comma separated, for example cloud."),
            "location": _str("Locations such as AWS regions, comma separated."),
            "removed": _bool("Only removed resources when true."),
            **_paging(),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.list_cloud_scans",
        "List cloud environment scans in an org.",
        {"org_id": _org(), **_paging()},
        ["org_id"],
    ),
    _cap(
        "snyk.create_cloud_scan",
        "Start a scan of a cloud environment.",
        {"org_id": _org(), "environment_id": _cloud_environment()},
        ["org_id", "environment_id"],
        destructive=True,
    ),
    _cap(
        "snyk.get_cloud_scan",
        "Get one cloud scan.",
        {
            "org_id": _org(),
            "scan_id": _org_scoped(
                "snyk.list_cloud_scans",
                "Scan UUID, from snyk.list_cloud_scans.",
                "$.data[*].id",
            ),
        },
        ["org_id", "scan_id"],
    ),
    # --- Beta: tests, findings and SBOM tests -------------------------------
    _cap(
        "snyk.create_test",
        "Start a unified Snyk test of resources. With monitor set it records projects.",
        {
            "org_id": _org(),
            "resources": {
                "type": "array",
                "minItems": 1,
                "description": "Resources to test, each {type: base, resource: {...}}.",
                "items": {"type": "object"},
            },
            "config": {
                "type": "object",
                "description": "Test config such as local_policy, scan_config and monitor.",
            },
        },
        ["org_id", "resources"],
        destructive=True,
    ),
    _cap(
        "snyk.get_test_job",
        "Get the status of a test job and the ID of its test.",
        {
            "org_id": _org(),
            "job_id": _str("Test job UUID, from snyk.create_test.", format="uuid"),
        },
        ["org_id", "job_id"],
    ),
    _cap(
        "snyk.get_test",
        "Get a test with its components and outcome.",
        {"org_id": _org(), "test_id": _test_id()},
        ["org_id", "test_id"],
    ),
    _cap(
        "snyk.list_test_findings",
        "List the findings of a test.",
        {"org_id": _org(), "test_id": _test_id(), **_paging(minimum=1, step=1)},
        ["org_id", "test_id"],
    ),
    _cap(
        "snyk.list_test_component_findings",
        "List the findings of one component of a test.",
        {
            "org_id": _org(),
            "test_id": _test_id(),
            "component_id": _str("Component ID, from snyk.get_test components."),
            **_paging(minimum=1, step=1),
        },
        ["org_id", "test_id", "component_id"],
    ),
    _cap(
        "snyk.create_findings_document",
        "Start a job that renders a test's findings as a document, such as SARIF.",
        {
            "org_id": _org(),
            "test_id": _test_id(),
            "component_id": _str("Only this component, from snyk.get_test components."),
            "format": {
                "type": "string",
                "enum": ["sarif", "cyclonedx", "snyk_schema"],
                "description": "Document format.",
            },
        },
        ["org_id", "test_id", "format"],
        destructive=True,
    ),
    _cap(
        "snyk.get_findings_document_job",
        "Get the status of a findings document job.",
        {
            "org_id": _org(),
            "job_id": _str(
                "Document job UUID, from snyk.create_findings_document.", format="uuid"
            ),
        },
        ["org_id", "job_id"],
    ),
    _cap(
        "snyk.create_sbom_test",
        "Start a vulnerability test of a CycloneDX or SPDX SBOM.",
        {
            "org_id": _org(),
            "sbom": {"type": "object", "description": "SBOM document as JSON."},
            "format": _str("SBOM format, for example cyclonedx1.4+json."),
        },
        ["org_id", "sbom"],
    ),
    _cap(
        "snyk.get_sbom_test",
        "Get the status of an SBOM test.",
        {
            "org_id": _org(),
            "job_id": _str(
                "SBOM test UUID, from snyk.create_sbom_test.", format="uuid"
            ),
        },
        ["org_id", "job_id"],
    ),
    _cap(
        "snyk.get_sbom_test_results",
        "Get the vulnerabilities found by an SBOM test.",
        {
            "org_id": _org(),
            "job_id": _str(
                "SBOM test UUID, from snyk.create_sbom_test.", format="uuid"
            ),
            **_paging(),
        },
        ["org_id", "job_id"],
    ),
    # --- Beta: group assets and repository aliases --------------------------
    _cap(
        "snyk.search_group_assets",
        "Search the repositories, images and packages of a group.",
        {
            "group_id": _group(),
            "query": {
                "type": "object",
                "description": "Search query tree of attribute, operator and values.",
            },
        },
        ["group_id"],
    ),
    _cap(
        "snyk.get_group_asset",
        "Get one group asset.",
        {"group_id": _group(), "asset_id": _group_asset()},
        ["group_id", "asset_id"],
    ),
    _cap(
        "snyk.update_group_asset",
        "Change the labels, tags or class of a group asset.",
        {
            "group_id": _group(),
            "asset_id": _group_asset(),
            "asset_type": {
                "type": "string",
                "enum": ["repository", "image", "package"],
                "description": "Type of the asset, from its type field.",
            },
            **_asset_change_props(),
        },
        ["group_id", "asset_id", "asset_type"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_asset_related_assets",
        "List the assets related to a group asset.",
        {
            "group_id": _group(),
            "asset_id": _group_asset(),
            "type": {
                "type": "string",
                "enum": ["repository", "package", "image"],
                "description": "Only related assets of this type.",
            },
            **_paging(step=1),
        },
        ["group_id", "asset_id"],
    ),
    _cap(
        "snyk.list_group_asset_projects",
        "List the projects linked to a group asset.",
        {"group_id": _group(), "asset_id": _group_asset(), **_paging(step=1)},
        ["group_id", "asset_id"],
    ),
    _cap(
        "snyk.list_org_repository_aliases",
        "List repository URL aliases in an org.",
        {
            "org_id": _org(),
            "url": _str("Only aliases of this repository URL."),
            **_paging(step=1),
        },
        ["org_id"],
    ),
    _cap(
        "snyk.add_org_repository_aliases",
        "Add alias URLs to repository assets in an org.",
        {"org_id": _org(), "aliases": _aliases(False)},
        ["org_id", "aliases"],
        destructive=True,
    ),
    _cap(
        "snyk.remove_org_repository_aliases",
        "Remove alias URLs from repository assets in an org.",
        {"org_id": _org(), "aliases": _aliases(True)},
        ["org_id", "aliases"],
        destructive=True,
    ),
    _cap(
        "snyk.list_group_repository_aliases",
        "List repository URL aliases in a group.",
        {
            "group_id": _group(),
            "url": _str("Only aliases of this repository URL."),
            **_paging(step=1),
        },
        ["group_id"],
    ),
    _cap(
        "snyk.add_group_repository_aliases",
        "Add alias URLs to repository assets in a group.",
        {"group_id": _group(), "aliases": _aliases(False)},
        ["group_id", "aliases"],
        destructive=True,
    ),
    _cap(
        "snyk.remove_group_repository_aliases",
        "Remove alias URLs from repository assets in a group.",
        {"group_id": _group(), "aliases": _aliases(True)},
        ["group_id", "aliases"],
        destructive=True,
    ),
    # --- Beta: asset inventory ----------------------------------------------
    *_inventory_caps("org"),
    *_inventory_caps("group"),
    *_inventory_caps("tenant"),
]
