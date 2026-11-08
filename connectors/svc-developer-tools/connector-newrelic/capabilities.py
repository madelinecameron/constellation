"""New Relic capability declarations for NerdGraph."""

READ = "nerdgraph:read"
WRITE = "nerdgraph:write"


def _cap(capability_id, description, properties=None, required=(), write=False):
    cap = {
        "capability_id": capability_id,
        "provider": "newrelic",
        "description": description,
        "parameter_schema": {"type": "object", "properties": properties or {}},
        "required_scopes": [WRITE if write else READ],
    }
    if required:
        cap["parameter_schema"]["required"] = list(required)
    if write:
        cap["destructive"] = True
    return cap


def _ref(schema_type, description, source, value_path, label_path=None):
    prop = {
        "type": schema_type,
        "description": description,
        "x-enum-from": source,
        "x-enum-value-path": value_path,
    }
    if label_path:
        prop["x-enum-label-path"] = label_path
    return prop


def _s(description, **extra):
    return {"type": "string", "description": description, **extra}


def _i(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _b(description, **extra):
    return {"type": "boolean", "description": description, **extra}


def _arr(description, items=None, **extra):
    return {
        "type": "array",
        "description": description,
        "items": items or {"type": "string"},
        **extra,
    }


def _obj(description, properties=None, **extra):
    prop = {"type": "object", "description": description, **extra}
    if properties:
        prop["properties"] = properties
    return prop


ACCOUNT_ID = _ref(
    "integer",
    "New Relic account ID, from newrelic.accounts.list",
    "newrelic.accounts.list",
    "$.accounts[*].id",
    "$.accounts[*].name",
)
CURSOR = _s("Pagination cursor from the previous response's next_cursor")
ENTITY_GUID = _s("Entity GUID, from newrelic.entities.search")
TAGS = _obj(
    "Tags as an object of tag key to a list of values",
    additionalProperties={"type": "array", "items": {"type": "string"}},
)


CAPABILITIES = [
    # --- Identity / Verify ---
    {
        "capability_id": "newrelic.get_user",
        "provider": "newrelic",
        "description": "Get the authenticated user via NerdGraph actor { user { id email } }",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["nerdgraph:read"],
    },
    # --- NRQL ---
    {
        "capability_id": "newrelic.nrql.query",
        "provider": "newrelic",
        "description": "Execute an NRQL query against a New Relic account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "integer",
                    "description": "New Relic account ID",
                },
                "query": {
                    "type": "string",
                    "description": "NRQL query string (e.g. SELECT count(*) FROM Transaction SINCE 1 hour ago)",
                },
            },
            "required": ["account_id", "query"],
        },
        "required_scopes": ["nerdgraph:read"],
        "scope_options": [
            {
                "scope": "nerdgraph:read",
                "label": "Read NerdGraph data (queries, entities)",
                "capabilities": [
                    "newrelic.nrql.query",
                    "newrelic.entities.search",
                    "newrelic.entities.get",
                    "newrelic.entities.get_golden_metrics",
                    "newrelic.dashboards.list",
                    "newrelic.dashboards.get",
                    "newrelic.alerts.list_policies",
                    "newrelic.alerts.list_conditions",
                ],
                "default": True,
            },
        ],
    },
    # --- Entities ---
    {
        "capability_id": "newrelic.entities.search",
        "provider": "newrelic",
        "description": "Search for entities (applications, hosts, services) by query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Entity search query (e.g. domain = 'APM' AND type = 'APPLICATION')",
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from previous response",
                },
            },
            "required": ["query"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    {
        "capability_id": "newrelic.entities.get",
        "provider": "newrelic",
        "description": "Get detailed information about an entity by its GUID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guid": {"type": "string", "description": "Entity GUID"},
            },
            "required": ["guid"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    {
        "capability_id": "newrelic.entities.get_golden_metrics",
        "provider": "newrelic",
        "description": "Get golden metrics (key performance indicators) for an entity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guid": {"type": "string", "description": "Entity GUID"},
            },
            "required": ["guid"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    # --- Dashboards ---
    {
        "capability_id": "newrelic.dashboards.list",
        "provider": "newrelic",
        "description": "List dashboards in a New Relic account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "integer",
                    "description": "New Relic account ID",
                },
                "filter": {
                    "type": "string",
                    "description": "Optional name filter (partial match)",
                },
                "cursor": {"type": "string", "description": "Pagination cursor"},
            },
            "required": ["account_id"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    {
        "capability_id": "newrelic.dashboards.get",
        "provider": "newrelic",
        "description": "Get full dashboard details including pages and widgets",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guid": {"type": "string", "description": "Dashboard entity GUID"},
            },
            "required": ["guid"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    {
        "capability_id": "newrelic.dashboards.create",
        "provider": "newrelic",
        "destructive": True,
        "description": "Create a new dashboard with pages and widgets",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "integer",
                    "description": "New Relic account ID",
                },
                "name": {"type": "string", "description": "Dashboard name"},
                "description": {
                    "type": "string",
                    "description": "Dashboard description",
                },
                "permissions": {
                    "type": "string",
                    "description": "Access permissions",
                    "enum": ["PRIVATE", "PUBLIC_READ_ONLY", "PUBLIC_READ_WRITE"],
                    "default": "PUBLIC_READ_WRITE",
                },
                "pages": {
                    "type": "array",
                    "description": "Dashboard pages, each with name and widgets array",
                    "items": {"type": "object"},
                },
            },
            "required": ["account_id", "name", "pages"],
        },
        "required_scopes": ["nerdgraph:write"],
        "scope_options": [
            {
                "scope": "nerdgraph:write",
                "label": "Write NerdGraph data (dashboards, alerts, deployments)",
                "capabilities": [
                    "newrelic.dashboards.create",
                    "newrelic.dashboards.delete",
                    "newrelic.alerts.create_condition",
                    "newrelic.deployments.create_marker",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "newrelic.dashboards.delete",
        "provider": "newrelic",
        "destructive": True,
        "description": "Delete a dashboard by GUID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guid": {"type": "string", "description": "Dashboard entity GUID"},
            },
            "required": ["guid"],
        },
        "required_scopes": ["nerdgraph:write"],
    },
    # --- Alerts ---
    {
        "capability_id": "newrelic.alerts.list_policies",
        "provider": "newrelic",
        "description": "List alert policies in a New Relic account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "integer",
                    "description": "New Relic account ID",
                },
                "cursor": {"type": "string", "description": "Pagination cursor"},
            },
            "required": ["account_id"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    {
        "capability_id": "newrelic.alerts.list_conditions",
        "provider": "newrelic",
        "description": "List NRQL alert conditions for a policy",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "integer",
                    "description": "New Relic account ID",
                },
                "policy_id": {"type": "string", "description": "Alert policy ID"},
                "cursor": {"type": "string", "description": "Pagination cursor"},
            },
            "required": ["account_id", "policy_id"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    {
        "capability_id": "newrelic.alerts.create_condition",
        "provider": "newrelic",
        "destructive": True,
        "description": "Create an NRQL-based alert condition",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "integer",
                    "description": "New Relic account ID",
                },
                "policy_id": {"type": "string", "description": "Alert policy ID"},
                "name": {"type": "string", "description": "Condition name"},
                "description": {
                    "type": "string",
                    "description": "Condition description",
                },
                "nrql_query": {
                    "type": "string",
                    "description": "NRQL query for the condition",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Whether condition is enabled",
                    "default": True,
                },
                "terms": {
                    "type": "array",
                    "description": "Alert threshold terms",
                    "items": {
                        "type": "object",
                        "properties": {
                            "threshold": {"type": "number"},
                            "thresholdDuration": {"type": "integer"},
                            "thresholdOccurrences": {"type": "string"},
                            "operator": {"type": "string"},
                            "priority": {"type": "string"},
                        },
                    },
                },
            },
            "required": ["account_id", "policy_id", "name", "nrql_query", "terms"],
        },
        "required_scopes": ["nerdgraph:write"],
    },
    # --- Alerts (extended) ---
    {
        "capability_id": "newrelic.alerts.create_policy",
        "provider": "newrelic",
        "description": "Create an alert policy. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "integer",
                    "description": "New Relic account ID",
                },
                "name": {"type": "string", "description": "Policy name"},
                "incident_preference": {
                    "type": "string",
                    "enum": [
                        "PER_POLICY",
                        "PER_CONDITION",
                        "PER_CONDITION_AND_TARGET",
                    ],
                    "default": "PER_POLICY",
                    "description": "How incidents are grouped under this policy",
                },
            },
            "required": ["account_id", "name"],
        },
        "required_scopes": ["nerdgraph:write"],
    },
    {
        "capability_id": "newrelic.alerts.delete_policy",
        "provider": "newrelic",
        "description": "Delete an alert policy. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "integer"},
                "policy_id": {
                    "type": "string",
                    "description": "Alert policy ID",
                    "x-enum-from": "newrelic.alerts.list_policies",
                },
            },
            "required": ["account_id", "policy_id"],
        },
        "required_scopes": ["nerdgraph:write"],
    },
    {
        "capability_id": "newrelic.alerts.delete_condition",
        "provider": "newrelic",
        "description": "Delete an alert condition. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "integer"},
                "condition_id": {
                    "type": "string",
                    "description": "Alert condition ID",
                },
            },
            "required": ["account_id", "condition_id"],
        },
        "required_scopes": ["nerdgraph:write"],
    },
    # --- Synthetics ---
    {
        "capability_id": "newrelic.synthetics.list_monitors",
        "provider": "newrelic",
        "description": "List Synthetics monitors via entities search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "integer"},
                "cursor": {"type": "string"},
            },
            "required": ["account_id"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    {
        "capability_id": "newrelic.synthetics.get_monitor",
        "provider": "newrelic",
        "description": "Get a Synthetics monitor by entity GUID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guid": {"type": "string", "description": "Synthetics monitor GUID"},
            },
            "required": ["guid"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    # --- Workloads ---
    {
        "capability_id": "newrelic.workloads.list",
        "provider": "newrelic",
        "description": "List workloads in an account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "integer"},
                "cursor": {"type": "string"},
            },
            "required": ["account_id"],
        },
        "required_scopes": ["nerdgraph:read"],
    },
    # --- Deployments ---
    {
        "capability_id": "newrelic.deployments.create_marker",
        "provider": "newrelic",
        "destructive": True,
        "description": "Create a deployment marker for change tracking",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entity_guid": {
                    "type": "string",
                    "description": "Entity GUID to attach deployment to",
                },
                "version": {
                    "type": "string",
                    "description": "Deployment version string",
                },
                "description": {
                    "type": "string",
                    "description": "Deployment description",
                },
                "user": {
                    "type": "string",
                    "description": "User who initiated the deployment",
                },
                "commit": {"type": "string", "description": "Git commit SHA"},
            },
            "required": ["entity_guid", "version"],
        },
        "required_scopes": ["nerdgraph:write"],
    },
]


# --- Accounts ---
CAPABILITIES += [
    _cap("newrelic.accounts.list", "List the accounts the API key can access"),
    _cap(
        "newrelic.accounts.get_organization",
        "Get the organization that owns the API key's user",
    ),
]

# --- NRQL (extended) ---
CAPABILITIES += [
    _cap(
        "newrelic.nrql.query_accounts",
        "Run one NRQL query across several accounts",
        {
            "account_ids": _arr(
                "Account IDs to query, from newrelic.accounts.list",
                {"type": "integer"},
            ),
            "query": _s(
                "NRQL query, e.g. SELECT count(*) FROM Transaction SINCE 1 day ago"
            ),
            "timeout": _i("Query timeout in seconds; NerdGraph defaults to 5"),
        },
        ["account_ids", "query"],
    ),
]

# --- Entities (extended) ---
_RELATIONSHIP_PROPS = {
    "source_guid": _s("Source entity GUID, from newrelic.entities.search"),
    "target_guid": _s("Target entity GUID, from newrelic.entities.search"),
    "type": _s(
        "Relationship type, e.g. BUILT_FROM, CALLS, CONTAINS, HOSTS, OWNS, SERVES"
    ),
}
CAPABILITIES += [
    _cap(
        "newrelic.entities.get_many",
        "Get up to 25 entities by GUID in one call",
        {"guids": _arr("Entity GUIDs, from newrelic.entities.search", maxItems=25)},
        ["guids"],
    ),
    _cap(
        "newrelic.entities.add_tags",
        "Add tags to an entity, keeping existing ones",
        {"guid": ENTITY_GUID, "tags": TAGS},
        ["guid", "tags"],
        write=True,
    ),
    _cap(
        "newrelic.entities.replace_tags",
        "Replace all custom tags on an entity",
        {"guid": ENTITY_GUID, "tags": TAGS},
        ["guid", "tags"],
        write=True,
    ),
    _cap(
        "newrelic.entities.delete_tags",
        "Delete tag keys and all their values from an entity",
        {"guid": ENTITY_GUID, "keys": _arr("Tag keys to delete")},
        ["guid", "keys"],
        write=True,
    ),
    _cap(
        "newrelic.entities.delete_tag_values",
        "Delete specific tag values from an entity",
        {"guid": ENTITY_GUID, "tags": TAGS},
        ["guid", "tags"],
        write=True,
    ),
    _cap(
        "newrelic.entities.list_relationships",
        "List entities related to an entity",
        {"guid": ENTITY_GUID, "cursor": CURSOR},
        ["guid"],
    ),
    _cap(
        "newrelic.entities.create_relationship",
        "Create or replace a user-defined relationship between two entities",
        _RELATIONSHIP_PROPS,
        ["source_guid", "target_guid", "type"],
        write=True,
    ),
    _cap(
        "newrelic.entities.delete_relationship",
        "Delete a user-defined relationship between two entities",
        _RELATIONSHIP_PROPS,
        ["source_guid", "target_guid"],
        write=True,
    ),
]
# --- Dashboards (extended) ---
DASHBOARD_GUID = _ref(
    "string",
    "Dashboard GUID, from newrelic.dashboards.list",
    "newrelic.dashboards.list",
    "$.dashboards[*].guid",
    "$.dashboards[*].name",
)
PAGE_GUID = _s("Dashboard page GUID, from newrelic.dashboards.get pages[].guid")
WIDGETS = _arr(
    "Widgets as returned by newrelic.dashboards.get; keep id to update an existing one",
    {"type": "object"},
)
CAPABILITIES += [
    _cap(
        "newrelic.dashboards.update",
        "Replace a dashboard's full configuration (pages without guid are recreated)",
        {
            "guid": DASHBOARD_GUID,
            "name": _s("Dashboard name"),
            "description": _s("Dashboard description"),
            "permissions": _s(
                "Who can see and edit the dashboard; keeps the current setting when left out",
                enum=["PRIVATE", "PUBLIC_READ_ONLY", "PUBLIC_READ_WRITE"],
            ),
            "pages": _arr(
                "All pages, each with guid, name and widgets, from newrelic.dashboards.get",
                {"type": "object"},
            ),
            "variables": _arr(
                "Dashboard template variables as NerdGraph DashboardVariableInput objects",
                {"type": "object"},
            ),
        },
        ["guid", "name", "pages"],
        write=True,
    ),
    _cap(
        "newrelic.dashboards.undelete",
        "Restore a deleted dashboard",
        {"guid": _s("GUID of the deleted dashboard")},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.dashboards.update_page",
        "Replace one dashboard page; widgets left out are removed, widgets without id are added",
        {
            "page_guid": PAGE_GUID,
            "name": _s("Page name"),
            "description": _s("Page description"),
            "widgets": WIDGETS,
        },
        ["page_guid", "name", "widgets"],
        write=True,
    ),
    _cap(
        "newrelic.dashboards.update_widgets",
        "Update existing widgets on a page without adding or removing any",
        {"page_guid": PAGE_GUID, "widgets": WIDGETS},
        ["page_guid", "widgets"],
        write=True,
    ),
    _cap(
        "newrelic.dashboards.create_snapshot_url",
        "Create a public URL with a static snapshot of a dashboard page",
        {"page_guid": PAGE_GUID},
        ["page_guid"],
        write=True,
    ),
]
# --- Alerts (policies, conditions, muting rules, issues) ---
POLICY_ID = _ref(
    "string",
    "Alert policy ID, from newrelic.alerts.list_policies",
    "newrelic.alerts.list_policies",
    "$.policies[*].id",
    "$.policies[*].name",
)
CONDITION_ID = _ref(
    "string",
    "NRQL condition ID, from newrelic.alerts.search_conditions",
    "newrelic.alerts.search_conditions",
    "$.conditions[*].id",
    "$.conditions[*].name",
)
MUTING_RULE_ID = _ref(
    "string",
    "Muting rule ID, from newrelic.alerts.list_muting_rules",
    "newrelic.alerts.list_muting_rules",
    "$.muting_rules[*].id",
    "$.muting_rules[*].name",
)
ISSUE_ID = _ref(
    "string",
    "Issue ID (UUID), from newrelic.alerts.list_issues",
    "newrelic.alerts.list_issues",
    "$.issues[*].issueId",
)
INCIDENT_PREFERENCE = _s(
    "How incidents are grouped under the policy",
    enum=["PER_POLICY", "PER_CONDITION", "PER_CONDITION_AND_TARGET"],
)
TERMS = _arr(
    "Threshold terms",
    {
        "type": "object",
        "properties": {
            "threshold": {"type": "number"},
            "thresholdDuration": {"type": "integer"},
            "thresholdOccurrences": {
                "type": "string",
                "enum": ["ALL", "AT_LEAST_ONCE"],
            },
            "operator": {
                "type": "string",
                "enum": [
                    "ABOVE",
                    "ABOVE_OR_EQUALS",
                    "BELOW",
                    "BELOW_OR_EQUALS",
                    "EQUALS",
                    "NOT_EQUALS",
                ],
            },
            "priority": {"type": "string", "enum": ["CRITICAL", "WARNING"]},
        },
    },
)
_CONDITION_PROPS = {
    "account_id": ACCOUNT_ID,
    "name": _s("Condition name"),
    "description": _s("Condition description"),
    "enabled": _b("Whether the condition is enabled"),
    "nrql_query": _s("NRQL query the condition evaluates"),
    "terms": TERMS,
    "runbook_url": _s("Runbook URL shown on incidents"),
    "title_template": _s("Template for incident titles"),
    "violation_time_limit_seconds": _i(
        "Seconds after which open incidents are force-closed"
    ),
    "signal": _obj(
        "Signal settings: aggregationWindow, aggregationMethod, aggregationDelay, fillOption",
        {
            "aggregationWindow": {"type": "integer"},
            "aggregationMethod": {
                "type": "string",
                "enum": ["CADENCE", "EVENT_FLOW", "EVENT_TIMER"],
            },
            "aggregationDelay": {"type": "integer"},
            "aggregationTimer": {"type": "integer"},
            "fillOption": {"type": "string", "enum": ["LAST_VALUE", "NONE", "STATIC"]},
            "fillValue": {"type": "number"},
            "slideBy": {"type": "integer"},
        },
    ),
    "expiration": _obj(
        "Loss-of-signal settings",
        {
            "expirationDuration": {"type": "integer"},
            "closeViolationsOnExpiration": {"type": "boolean"},
            "openViolationOnExpiration": {"type": "boolean"},
        },
    ),
}
BASELINE_DIRECTION = _s(
    "Which deviation from the baseline opens incidents",
    enum=["LOWER_ONLY", "UPPER_AND_LOWER", "UPPER_ONLY"],
)
_MUTING_RULE_PROPS = {
    "account_id": ACCOUNT_ID,
    "name": _s("Muting rule name"),
    "description": _s("Muting rule description"),
    "enabled": _b("Whether the rule is active"),
    "condition": _obj(
        "Match group: operator AND or OR, and conditions of attribute, operator, values",
        {
            "operator": {"type": "string", "enum": ["AND", "OR"]},
            "conditions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "attribute": {"type": "string"},
                        "operator": {"type": "string"},
                        "values": {"type": "array", "items": {"type": "string"}},
                    },
                },
            },
        },
    ),
    "schedule": _obj(
        "Optional window: startTime, endTime, timeZone, repeat, endRepeat, weeklyRepeatDays",
        {
            "startTime": {"type": "string"},
            "endTime": {"type": "string"},
            "timeZone": {"type": "string"},
            "repeat": {"type": "string", "enum": ["DAILY", "MONTHLY", "WEEKLY"]},
            "endRepeat": {"type": "string"},
            "repeatCount": {"type": "integer"},
            "weeklyRepeatDays": {"type": "array", "items": {"type": "string"}},
        },
    ),
    "action_on_window_ended": _s(
        "What happens to muted incidents when the window ends",
        enum=["CLOSE_ISSUES_ON_INACTIVE", "DO_NOTHING"],
    ),
}
_ISSUE_FILTER_PROPS = {
    "account_id": ACCOUNT_ID,
    "ids": _arr("Only these IDs"),
    "states": _arr("States to include, e.g. ACTIVATED, CREATED, CLOSED"),
    "priority": _s("Priority to include, e.g. CRITICAL or HIGH"),
    "entity_guids": _arr("Only items on these entity GUIDs"),
    "entity_types": _arr("Only items on these entity types"),
    "start_time": _i(
        "Window start in epoch milliseconds; defaults to the last 24 hours"
    ),
    "end_time": _i("Window end in epoch milliseconds"),
    "cursor": CURSOR,
}
CAPABILITIES += [
    _cap(
        "newrelic.alerts.get_policy",
        "Get an alert policy by ID",
        {"account_id": ACCOUNT_ID, "policy_id": POLICY_ID},
        ["account_id", "policy_id"],
    ),
    _cap(
        "newrelic.alerts.update_policy",
        "Rename an alert policy or change its incident grouping",
        {
            "account_id": ACCOUNT_ID,
            "policy_id": POLICY_ID,
            "name": _s("New policy name"),
            "incident_preference": INCIDENT_PREFERENCE,
        },
        ["account_id", "policy_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.search_conditions",
        "Search NRQL alert conditions in an account by policy, name or query",
        {
            "account_id": ACCOUNT_ID,
            "policy_id": POLICY_ID,
            "name": _s("Exact condition name"),
            "name_like": _s("Substring of the condition name"),
            "query": _s("Exact NRQL query"),
            "query_like": _s("Substring of the NRQL query"),
            "cursor": CURSOR,
        },
        ["account_id"],
    ),
    _cap(
        "newrelic.alerts.get_condition",
        "Get a NRQL alert condition by ID",
        {"account_id": ACCOUNT_ID, "condition_id": CONDITION_ID},
        ["account_id", "condition_id"],
    ),
    _cap(
        "newrelic.alerts.update_condition",
        "Update a static NRQL alert condition",
        {**_CONDITION_PROPS, "condition_id": CONDITION_ID},
        ["account_id", "condition_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.create_baseline_condition",
        "Create a baseline (anomaly) NRQL alert condition",
        {
            **_CONDITION_PROPS,
            "policy_id": POLICY_ID,
            "baseline_direction": BASELINE_DIRECTION,
        },
        [
            "account_id",
            "policy_id",
            "name",
            "nrql_query",
            "terms",
            "baseline_direction",
        ],
        write=True,
    ),
    _cap(
        "newrelic.alerts.update_baseline_condition",
        "Update a baseline NRQL alert condition",
        {
            **_CONDITION_PROPS,
            "condition_id": CONDITION_ID,
            "baseline_direction": BASELINE_DIRECTION,
        },
        ["account_id", "condition_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.list_muting_rules",
        "List alert muting rules in an account",
        {"account_id": ACCOUNT_ID},
        ["account_id"],
    ),
    _cap(
        "newrelic.alerts.get_muting_rule",
        "Get an alert muting rule by ID",
        {"account_id": ACCOUNT_ID, "rule_id": MUTING_RULE_ID},
        ["account_id", "rule_id"],
    ),
    _cap(
        "newrelic.alerts.create_muting_rule",
        "Silence alert notifications that match a condition, now or on a schedule",
        _MUTING_RULE_PROPS,
        ["account_id", "name", "condition"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.update_muting_rule",
        "Change a muting rule's condition, schedule or enabled state",
        {**_MUTING_RULE_PROPS, "rule_id": MUTING_RULE_ID},
        ["account_id", "rule_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.delete_muting_rule",
        "Delete a muting rule so matching alerts notify again",
        {"account_id": ACCOUNT_ID, "rule_id": MUTING_RULE_ID},
        ["account_id", "rule_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.list_issues",
        "List alert issues in an account, newest first",
        _ISSUE_FILTER_PROPS,
        ["account_id"],
    ),
    _cap(
        "newrelic.alerts.list_incidents",
        "List alert incidents in an account",
        _ISSUE_FILTER_PROPS,
        ["account_id"],
    ),
    _cap(
        "newrelic.alerts.acknowledge_issue",
        "Mark an open alert issue as being worked on",
        {"account_id": ACCOUNT_ID, "issue_id": ISSUE_ID},
        ["account_id", "issue_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.unacknowledge_issue",
        "Remove the acknowledgement from an alert issue",
        {"account_id": ACCOUNT_ID, "issue_id": ISSUE_ID},
        ["account_id", "issue_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.resolve_issue",
        "Resolve (close) an alert issue",
        {"account_id": ACCOUNT_ID, "issue_id": ISSUE_ID},
        ["account_id", "issue_id"],
        write=True,
    ),
]
# --- Notifications (destinations, channels) and workflows ---
DESTINATION_ID = _ref(
    "string",
    "Destination ID, from newrelic.notifications.list_destinations",
    "newrelic.notifications.list_destinations",
    "$.destinations[*].id",
    "$.destinations[*].name",
)
CHANNEL_ID = _ref(
    "string",
    "Channel ID, from newrelic.notifications.list_channels",
    "newrelic.notifications.list_channels",
    "$.channels[*].id",
    "$.channels[*].name",
)
WORKFLOW_ID = _ref(
    "string",
    "Workflow ID, from newrelic.workflows.list",
    "newrelic.workflows.list",
    "$.workflows[*].id",
    "$.workflows[*].name",
)
DESTINATION_TYPE = _s(
    "Destination type, e.g. EMAIL, WEBHOOK, SLACK, PAGERDUTY_SERVICE_INTEGRATION, JIRA"
)
CHANNEL_TYPE = _s(
    "Channel type, e.g. EMAIL, WEBHOOK, SLACK, PAGERDUTY_SERVICE_INTEGRATION, JIRA_NEXTGEN"
)
PRODUCT = _s("Product that sends to the channel, usually IINT for alert workflows")
PROPERTIES = _arr(
    "Type-specific settings as key and value pairs, e.g. key email with an address",
    {
        "type": "object",
        "properties": {
            "key": {"type": "string"},
            "value": {"type": "string"},
            "label": {"type": "string"},
            "display_value": {"type": "string"},
        },
        "required": ["key", "value"],
    },
)
DESTINATION_AUTH = _obj(
    "Credentials sent to the destination: type BASIC, TOKEN or CUSTOM_HEADERS plus that block",
    {
        "type": {
            "type": "string",
            "enum": ["BASIC", "CUSTOM_HEADERS", "OAUTH2", "TOKEN"],
        },
        "basic": {
            "type": "object",
            "properties": {"user": {"type": "string"}, "password": {"type": "string"}},
        },
        "token": {
            "type": "object",
            "properties": {"prefix": {"type": "string"}, "token": {"type": "string"}},
        },
        "customHeaders": {
            "type": "object",
            "properties": {
                "customHeaders": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "key": {"type": "string"},
                            "value": {"type": "string"},
                        },
                    },
                }
            },
        },
    },
)
SECURE_URL = _obj(
    "Webhook URL with a secret suffix that is stored encrypted",
    {"prefix": {"type": "string"}, "secureSuffix": {"type": "string"}},
)
_DESTINATION_PROPS = {
    "account_id": ACCOUNT_ID,
    "name": _s("Destination name"),
    "type": DESTINATION_TYPE,
    "properties": PROPERTIES,
    "auth": DESTINATION_AUTH,
    "secure_url": SECURE_URL,
}
ISSUES_FILTER = _obj(
    "Which issues the workflow handles: name, type FILTER, and predicates",
    {
        "id": {"type": "string"},
        "name": {"type": "string"},
        "type": {"type": "string", "enum": ["FILTER", "VIEW"]},
        "predicates": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "attribute": {"type": "string"},
                    "operator": {"type": "string"},
                    "values": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
    },
)
DESTINATION_CONFIGURATIONS = _arr(
    "Channels to notify, each with channelId and notificationTriggers",
    {
        "type": "object",
        "properties": {
            "channelId": {"type": "string"},
            "notificationTriggers": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "ACKNOWLEDGED",
                        "ACTIVATED",
                        "CLOSED",
                        "INVESTIGATING",
                        "OTHER_UPDATES",
                        "PRIORITY_CHANGED",
                    ],
                },
            },
            "updateOriginalMessage": {"type": "boolean"},
        },
        "required": ["channelId"],
    },
)
_WORKFLOW_PROPS = {
    "account_id": ACCOUNT_ID,
    "name": _s("Workflow name"),
    "enabled": _b("Whether the workflow runs"),
    "destinations_enabled": _b("Whether notifications are sent"),
    "enrichments_enabled": _b("Whether NRQL enrichments are attached"),
    "muting_rules_handling": _s(
        "How muted issues are handled",
        enum=[
            "DONT_NOTIFY_FULLY_MUTED_ISSUES",
            "DONT_NOTIFY_FULLY_OR_PARTIALLY_MUTED_ISSUES",
            "NOTIFY_ALL_ISSUES",
        ],
    ),
    "issues_filter": ISSUES_FILTER,
    "destination_configurations": DESTINATION_CONFIGURATIONS,
    "enrichments": _obj(
        "NRQL enrichments as nrql: list of name and configuration with query",
        {"nrql": {"type": "array", "items": {"type": "object"}}},
    ),
}
CAPABILITIES += [
    _cap(
        "newrelic.notifications.list_destinations",
        "List notification destinations (email, Slack, webhook, and so on)",
        {
            "account_id": ACCOUNT_ID,
            "destination_id": _s("Only this destination ID"),
            "name": _s("Destination name substring"),
            "exact_name": _s("Exact destination name"),
            "type": DESTINATION_TYPE,
            "active": _b("Only active or only inactive destinations"),
            "cursor": CURSOR,
        },
        ["account_id"],
    ),
    _cap(
        "newrelic.notifications.create_destination",
        "Add a place to send alerts, such as an email list, webhook or Slack workspace",
        _DESTINATION_PROPS,
        ["account_id", "name", "type", "properties"],
        write=True,
    ),
    _cap(
        "newrelic.notifications.update_destination",
        "Change a destination's name, properties, auth or active state",
        {
            **_DESTINATION_PROPS,
            "destination_id": DESTINATION_ID,
            "active": _b("Whether the destination is active"),
            "disable_auth": _b("Remove stored credentials from the destination"),
        },
        ["account_id", "destination_id"],
        write=True,
    ),
    _cap(
        "newrelic.notifications.delete_destination",
        "Delete a destination; channels that use it stop sending",
        {"account_id": ACCOUNT_ID, "destination_id": DESTINATION_ID},
        ["account_id", "destination_id"],
        write=True,
    ),
    _cap(
        "newrelic.notifications.list_channels",
        "Notification channels in an account with their destination, product and properties",
        {
            "account_id": ACCOUNT_ID,
            "channel_id": _s("Only this channel ID"),
            "name": _s("Channel name substring"),
            "destination_id": DESTINATION_ID,
            "type": CHANNEL_TYPE,
            "product": PRODUCT,
            "active": _b("Only active or only inactive channels"),
            "cursor": CURSOR,
        },
        ["account_id"],
    ),
    _cap(
        "newrelic.notifications.create_channel",
        "Create a notification channel on a destination",
        {
            "account_id": ACCOUNT_ID,
            "destination_id": DESTINATION_ID,
            "name": _s("Channel name"),
            "type": CHANNEL_TYPE,
            "product": PRODUCT,
            "properties": PROPERTIES,
        },
        ["account_id", "destination_id", "name", "type", "product"],
        write=True,
    ),
    _cap(
        "newrelic.notifications.update_channel",
        "Change a channel's name, properties or active state",
        {
            "account_id": ACCOUNT_ID,
            "channel_id": CHANNEL_ID,
            "name": _s("Channel name"),
            "active": _b("Whether the channel is active"),
            "properties": PROPERTIES,
        },
        ["account_id", "channel_id"],
        write=True,
    ),
    _cap(
        "newrelic.notifications.delete_channel",
        "Delete a channel; workflows that use it stop sending to it",
        {"account_id": ACCOUNT_ID, "channel_id": CHANNEL_ID},
        ["account_id", "channel_id"],
        write=True,
    ),
    _cap(
        "newrelic.workflows.list",
        "List alert workflows in an account",
        {
            "account_id": ACCOUNT_ID,
            "workflow_id": _s("Only this workflow ID"),
            "name": _s("Exact workflow name"),
            "name_like": _s("Workflow name substring"),
            "channel_id": _s("Only workflows that notify this channel ID"),
            "enabled": _b("Only enabled or only disabled workflows"),
            "cursor": CURSOR,
        },
        ["account_id"],
    ),
    _cap(
        "newrelic.workflows.create",
        "Create an alert workflow that routes issues to channels",
        _WORKFLOW_PROPS,
        ["account_id", "name", "issues_filter", "destination_configurations"],
        write=True,
    ),
    _cap(
        "newrelic.workflows.update",
        "Update an alert workflow",
        {
            **_WORKFLOW_PROPS,
            "workflow_id": WORKFLOW_ID,
            "delete_unused_channels": _b(
                "Delete channels no longer used by the workflow"
            ),
        },
        ["account_id", "workflow_id"],
        write=True,
    ),
    _cap(
        "newrelic.workflows.delete",
        "Delete an alert workflow",
        {
            "account_id": ACCOUNT_ID,
            "workflow_id": WORKFLOW_ID,
            "delete_channels": _b("Also delete the workflow's channels"),
        },
        ["account_id", "workflow_id"],
        write=True,
    ),
]
# --- Synthetics (monitors, private locations, secure credentials) ---
MONITOR_GUID = _ref(
    "string",
    "Synthetic monitor GUID, from newrelic.synthetics.list_monitors",
    "newrelic.synthetics.list_monitors",
    "$.monitors[*].guid",
    "$.monitors[*].name",
)
PRIVATE_LOCATION_GUID = _ref(
    "string",
    "Private location GUID, from newrelic.synthetics.list_private_locations",
    "newrelic.synthetics.list_private_locations",
    "$.private_locations[*].guid",
    "$.private_locations[*].name",
)
SECURE_CREDENTIAL_KEY = _ref(
    "string",
    "Secure credential key, from newrelic.synthetics.list_secure_credentials",
    "newrelic.synthetics.list_secure_credentials",
    "$.secure_credentials[*].key",
)
_MONITOR_COMMON = {
    "name": _s("Monitor name"),
    "period": _s(
        "How often the monitor runs",
        enum=[
            "EVERY_MINUTE",
            "EVERY_5_MINUTES",
            "EVERY_10_MINUTES",
            "EVERY_15_MINUTES",
            "EVERY_30_MINUTES",
            "EVERY_HOUR",
            "EVERY_6_HOURS",
            "EVERY_12_HOURS",
            "EVERY_DAY",
        ],
    ),
    "status": _s(
        "Whether the monitor runs; defaults to ENABLED on create",
        enum=["ENABLED", "DISABLED"],
    ),
    "public_locations": _arr("Public location IDs, e.g. AWS_US_EAST_1"),
    "private_locations": _arr(
        "Private location GUIDs, from newrelic.synthetics.list_private_locations"
    ),
    "apdex_target": {"type": "number", "description": "Apdex target in seconds"},
    "tags": TAGS,
}
_MONITOR_EXTRAS = {
    "uri": _s("URL the monitor checks"),
    "script": _s("Monitor script source"),
    "domain": _s("Domain whose TLS certificate is checked"),
    "days_until_expiration": _i(
        "Fail when the certificate expires within this many days"
    ),
    "steps": _arr(
        "Steps with ordinal, type (e.g. NAVIGATE, ASSERT_TEXT) and values",
        {
            "type": "object",
            "properties": {
                "ordinal": {"type": "integer"},
                "type": {"type": "string"},
                "values": {"type": "array", "items": {"type": "string"}},
            },
        },
    ),
    "runtime": _obj(
        "Runtime: runtimeType, runtimeTypeVersion and optional scriptLanguage",
        {
            "runtimeType": {"type": "string"},
            "runtimeTypeVersion": {"type": "string"},
            "scriptLanguage": {"type": "string"},
        },
    ),
    "browsers": _arr("Browsers to run in, e.g. CHROME, FIREFOX, EDGE"),
    "devices": _arr("Devices to emulate, e.g. DESKTOP, MOBILE_PORTRAIT"),
    "advanced_options": _obj(
        "Type-specific options as NerdGraph advancedOptions fields"
    ),
}
_MONITOR_KINDS = [
    ("simple_monitor", "ping", ["uri", "advanced_options"], ["uri"]),
    (
        "browser_monitor",
        "simple browser",
        ["uri", "advanced_options", "browsers", "devices", "runtime"],
        ["uri"],
    ),
    ("script_api_monitor", "scripted API", ["script", "runtime"], ["script"]),
    (
        "script_browser_monitor",
        "scripted browser",
        ["script", "runtime", "advanced_options", "browsers", "devices"],
        ["script"],
    ),
    (
        "cert_check_monitor",
        "certificate check",
        ["domain", "days_until_expiration", "runtime"],
        ["domain", "days_until_expiration"],
    ),
    ("broken_links_monitor", "broken links", ["uri", "runtime"], ["uri"]),
    (
        "step_monitor",
        "step",
        ["steps", "runtime", "advanced_options", "browsers", "devices"],
        ["steps"],
    ),
]
_MONITOR_CHECKS = {
    "simple_monitor": "requests a URL and checks it responds",
    "browser_monitor": "loads a page in a real browser and checks it renders",
    "script_api_monitor": "runs a script of API calls and assertions",
    "script_browser_monitor": "runs a Selenium script that drives a browser",
    "cert_check_monitor": "fails when a domain's SSL certificate is close to expiring",
    "broken_links_monitor": "checks every link on a page and fails on broken ones",
    "step_monitor": "replays codeless browser steps such as navigate and click",
}
for _name, _label, _extras, _needed in _MONITOR_KINDS:
    _props = {**_MONITOR_COMMON, **{k: _MONITOR_EXTRAS[k] for k in _extras}}
    CAPABILITIES += [
        _cap(
            f"newrelic.synthetics.create_{_name}",
            f"Create a {_label} monitor that {_MONITOR_CHECKS[_name]}",
            {"account_id": ACCOUNT_ID, **_props},
            ["account_id", "name", "period", *_needed],
            write=True,
        ),
        _cap(
            f"newrelic.synthetics.update_{_name}",
            f"Change a {_label} monitor's settings, period, locations or status",
            {"guid": MONITOR_GUID, **_props},
            ["guid"],
            write=True,
        ),
    ]

CAPABILITIES += [
    _cap(
        "newrelic.synthetics.delete_monitor",
        "Delete a synthetic monitor of any kind and stop its checks",
        {"guid": MONITOR_GUID},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.get_script",
        "Get the script of a scripted or step synthetic monitor",
        {"account_id": ACCOUNT_ID, "guid": MONITOR_GUID},
        ["account_id", "guid"],
    ),
    _cap(
        "newrelic.synthetics.list_private_locations",
        "List synthetics private locations in an account",
        {"account_id": ACCOUNT_ID, "cursor": CURSOR},
        ["account_id"],
    ),
    _cap(
        "newrelic.synthetics.create_private_location",
        "Create a synthetics private location (the minion key is not returned)",
        {
            "account_id": ACCOUNT_ID,
            "name": _s("Private location name"),
            "description": _s("Private location description"),
            "shared": _b("Share the location with other accounts in the organization"),
            "verified_script_execution": _b(
                "Require a password to run scripted monitors here"
            ),
        },
        ["account_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.update_private_location",
        "Change a private location's description or verified script execution",
        {
            "guid": PRIVATE_LOCATION_GUID,
            "description": _s("Private location description"),
            "shared": _b("Share the location with other accounts in the organization"),
            "verified_script_execution": _b(
                "Require a password to run scripted monitors here"
            ),
        },
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.delete_private_location",
        "Delete a private location; monitors can no longer run from it",
        {"guid": PRIVATE_LOCATION_GUID},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.purge_private_location_queue",
        "Drop all queued checks waiting at a private location",
        {"guid": PRIVATE_LOCATION_GUID},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.list_secure_credentials",
        "List synthetics secure credential keys (values are never returned)",
        {"account_id": ACCOUNT_ID, "cursor": CURSOR},
        ["account_id"],
    ),
    _cap(
        "newrelic.synthetics.create_secure_credential",
        "Store a secure credential that monitor scripts can read",
        {
            "account_id": ACCOUNT_ID,
            "key": _s("Credential name, uppercase letters, digits and underscores"),
            "value": _s("Secret value to store; it is never returned"),
            "description": _s("Credential description"),
        },
        ["account_id", "key", "value"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.update_secure_credential",
        "Change a secure credential's value or description",
        {
            "account_id": ACCOUNT_ID,
            "key": SECURE_CREDENTIAL_KEY,
            "value": _s("New secret value; it is never returned"),
            "description": _s("Credential description"),
        },
        ["account_id", "key"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.delete_secure_credential",
        "Delete a secure credential; scripts that reference it will fail",
        {"account_id": ACCOUNT_ID, "key": SECURE_CREDENTIAL_KEY},
        ["account_id", "key"],
        write=True,
    ),
]
# --- Service levels, workloads, change tracking ---
SLI_GUID = _s("Service level GUID, from newrelic.service_levels.list")
WORKLOAD_GUID = _ref(
    "string",
    "Workload GUID, from newrelic.workloads.list",
    "newrelic.workloads.list",
    "$.workloads[*].guid",
    "$.workloads[*].name",
)
_EVENTS_QUERY = {
    "from": {"type": "string"},
    "where": {"type": "string"},
    "select": {
        "type": "object",
        "properties": {
            "attribute": {"type": "string"},
            "function": {"type": "string"},
            "threshold": {"type": "number"},
        },
    },
}
_SLI_PROPS = {
    "name": _s("Service level name"),
    "description": _s("Service level description"),
    "valid_events": _obj(
        "Valid events: from (event type) and optional where clause", _EVENTS_QUERY
    ),
    "good_events": _obj(
        "Good events: from and where; give this or bad_events", _EVENTS_QUERY
    ),
    "bad_events": _obj(
        "Bad events: from and where; give this or good_events", _EVENTS_QUERY
    ),
    "objectives": _arr(
        "Objectives with target percent and timeWindow.rolling count and unit (DAY)",
        {
            "type": "object",
            "properties": {
                "target": {"type": "number"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "timeWindow": {"type": "object"},
            },
        },
    ),
}
_WORKLOAD_PROPS = {
    "name": _s("Workload name"),
    "description": _s("Workload description"),
    "entity_guids": _arr("Entity GUIDs to include, from newrelic.entities.search"),
    "entity_search_queries": _arr(
        "Entity search queries whose matches are included",
        {"type": "string"},
    ),
    "scope_account_ids": _arr(
        "Accounts the entity search queries look in, from newrelic.accounts.list",
        {"type": "integer"},
    ),
    "status_config": _obj("Workload status rules as NerdGraph statusConfig fields"),
}
CAPABILITIES += [
    _cap(
        "newrelic.service_levels.list",
        "List the service levels (SLIs and SLOs) defined on an entity",
        {"entity_guid": ENTITY_GUID},
        ["entity_guid"],
    ),
    _cap(
        "newrelic.service_levels.create",
        "Create a service level on an entity",
        {
            "account_id": ACCOUNT_ID,
            "entity_guid": ENTITY_GUID,
            **_SLI_PROPS,
        },
        ["account_id", "entity_guid", "name", "valid_events", "objectives"],
        write=True,
    ),
    _cap(
        "newrelic.service_levels.update",
        "Change a service level's name, description or objectives",
        {"guid": SLI_GUID, **_SLI_PROPS},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.service_levels.delete",
        "Delete a service level indicator and its objectives",
        {"guid": SLI_GUID},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.workloads.get",
        "Get a workload with its entities and search queries",
        {"account_id": ACCOUNT_ID, "guid": WORKLOAD_GUID},
        ["account_id", "guid"],
    ),
    _cap(
        "newrelic.workloads.create",
        "Create a workload that groups entities",
        {"account_id": ACCOUNT_ID, **_WORKLOAD_PROPS},
        ["account_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.workloads.update",
        "Update a workload; lists given replace the current ones",
        {"guid": WORKLOAD_GUID, **_WORKLOAD_PROPS},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.workloads.delete",
        "Delete a workload grouping; the entities in it are not deleted",
        {"guid": WORKLOAD_GUID},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.workloads.duplicate",
        "Copy a workload into an account",
        {
            "account_id": ACCOUNT_ID,
            "source_guid": WORKLOAD_GUID,
            "name": _s("Name for the copy; defaults to the source name"),
        },
        ["account_id", "source_guid"],
        write=True,
    ),
    _cap(
        "newrelic.change_tracking.create_event",
        "Record a change event (deployment, feature flag, config change) on entities",
        {
            "entity_search_query": _s(
                "Entity search query picking the changed entities, e.g. name = 'checkout'"
            ),
            "category": _s(
                "Change category, e.g. Deployment, Feature Flag, Operational"
            ),
            "type": _s(
                "Change type within the category, e.g. Basic, Rolling, Blue Green"
            ),
            "description": _s("Long description of the change"),
            "short_description": _s("One-line summary of the change"),
            "user": _s("Who made the change"),
            "group_id": _s("ID that groups related change events"),
            "timestamp": _i(
                "When the change happened, in epoch milliseconds; defaults to now"
            ),
            "custom_attributes": _obj("Extra attributes stored on the event"),
            "deployment": _obj(
                "Deployment fields: version, commit, changelog, deepLink",
                {
                    "version": {"type": "string"},
                    "commit": {"type": "string"},
                    "changelog": {"type": "string"},
                    "deepLink": {"type": "string"},
                },
            ),
            "feature_flag_id": _s("Feature flag ID for Feature Flag events"),
        },
        ["entity_search_query", "category", "type"],
        write=True,
    ),
]
# --- API keys and user management ---
KEY_TYPE = _s("Key type", enum=["USER", "INGEST"])
API_KEY_ID = _ref(
    "string",
    "API key ID, from newrelic.api_keys.list",
    "newrelic.api_keys.list",
    "$.keys[*].id",
    "$.keys[*].name",
)
AUTH_DOMAIN_ID = _ref(
    "string",
    "Authentication domain ID, from newrelic.users.list_authentication_domains",
    "newrelic.users.list_authentication_domains",
    "$.authentication_domains[*].id",
    "$.authentication_domains[*].name",
)
USER_ID = _s("User ID, from newrelic.users.list")
GROUP_ID = _s("Group ID, from newrelic.users.list_groups")
USER_TYPE = _s(
    "User type (seat tier)",
    enum=["BASIC_USER_TIER", "CORE_USER_TIER", "FULL_USER_TIER"],
)
CAPABILITIES += [
    _cap(
        "newrelic.api_keys.list",
        "List user and ingest API keys (key values are never returned)",
        {
            "types": _arr(
                "Key types to include; defaults to USER and INGEST",
                {"type": "string", "enum": ["USER", "INGEST"]},
            ),
            "account_ids": _arr(
                "Only keys for these accounts, from newrelic.accounts.list",
                {"type": "integer"},
            ),
            "user_ids": _arr(
                "Only user keys owned by these user IDs", {"type": "integer"}
            ),
            "ingest_types": _arr(
                "Only ingest keys of these kinds",
                {"type": "string", "enum": ["BROWSER", "LICENSE"]},
            ),
            "cursor": CURSOR,
        },
    ),
    _cap(
        "newrelic.api_keys.get",
        "Get one API key's metadata (the key value is never returned)",
        {"key_id": API_KEY_ID, "key_type": KEY_TYPE},
        ["key_id", "key_type"],
    ),
    _cap(
        "newrelic.api_keys.create",
        "Create a user or ingest key; returns its ID only, copy the key value from New Relic",
        {
            "key_type": KEY_TYPE,
            "account_id": ACCOUNT_ID,
            "user_id": _i("Owner of a USER key, from newrelic.users.list"),
            "ingest_type": _s("Kind of INGEST key", enum=["BROWSER", "LICENSE"]),
            "name": _s("Key name"),
            "notes": _s("Key notes"),
        },
        ["key_type", "account_id"],
        write=True,
    ),
    _cap(
        "newrelic.api_keys.update",
        "Rename an API key or change its notes",
        {
            "key_id": API_KEY_ID,
            "key_type": KEY_TYPE,
            "name": _s("New key name"),
            "notes": _s("New key notes"),
        },
        ["key_id", "key_type"],
        write=True,
    ),
    _cap(
        "newrelic.api_keys.delete",
        "Delete an API key; anything using it stops working",
        {"key_id": API_KEY_ID, "key_type": KEY_TYPE},
        ["key_id", "key_type"],
        write=True,
    ),
    _cap(
        "newrelic.users.list_authentication_domains",
        "List the organization's authentication domains",
        {"cursor": CURSOR},
    ),
    _cap(
        "newrelic.users.list",
        "List users in an authentication domain",
        {
            "authentication_domain_id": AUTH_DOMAIN_ID,
            "email": _s("Only the user with this email"),
            "name": _s("Only users with this exact name"),
            "cursor": CURSOR,
        },
        ["authentication_domain_id"],
    ),
    _cap(
        "newrelic.users.list_groups",
        "List groups in an authentication domain",
        {
            "authentication_domain_id": AUTH_DOMAIN_ID,
            "name": _s("Only the group with this exact name"),
            "cursor": CURSOR,
        },
        ["authentication_domain_id"],
    ),
    _cap(
        "newrelic.users.create",
        "Create a user in an authentication domain",
        {
            "authentication_domain_id": AUTH_DOMAIN_ID,
            "email": _s("User email address"),
            "name": _s("User full name"),
            "user_type": USER_TYPE,
        },
        ["authentication_domain_id", "email", "name"],
        write=True,
    ),
    _cap(
        "newrelic.users.update",
        "Update a user's name, email, time zone or type",
        {
            "user_id": USER_ID,
            "name": _s("User full name"),
            "email": _s("User email address"),
            "time_zone": _s("IANA time zone, e.g. America/New_York"),
            "user_type": USER_TYPE,
        },
        ["user_id"],
        write=True,
    ),
    _cap(
        "newrelic.users.delete",
        "Remove a user from the organization",
        {"user_id": USER_ID},
        ["user_id"],
        write=True,
    ),
    _cap(
        "newrelic.users.create_group",
        "Create a user group in an authentication domain",
        {"authentication_domain_id": AUTH_DOMAIN_ID, "name": _s("Group name")},
        ["authentication_domain_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.users.update_group",
        "Rename a user group",
        {"group_id": GROUP_ID, "name": _s("New group name")},
        ["group_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.users.delete_group",
        "Delete a group; its members lose the roles it granted",
        {"group_id": GROUP_ID},
        ["group_id"],
        write=True,
    ),
    _cap(
        "newrelic.users.add_to_groups",
        "Add users to groups so they get the groups' roles",
        {
            "user_ids": _arr("User IDs, from newrelic.users.list"),
            "group_ids": _arr("Group IDs, from newrelic.users.list_groups"),
        },
        ["user_ids", "group_ids"],
        write=True,
    ),
    _cap(
        "newrelic.users.remove_from_groups",
        "Take users out of groups and the roles those groups grant",
        {
            "user_ids": _arr("User IDs, from newrelic.users.list"),
            "group_ids": _arr("Group IDs, from newrelic.users.list_groups"),
        },
        ["user_ids", "group_ids"],
        write=True,
    ),
]
# --- Log configurations ---
PARSING_RULE_ID = _ref(
    "string",
    "Parsing rule ID, from newrelic.logs.list_parsing_rules",
    "newrelic.logs.list_parsing_rules",
    "$.parsing_rules[*].id",
    "$.parsing_rules[*].description",
)
PARTITION_RULE_ID = _ref(
    "string",
    "Data partition rule ID, from newrelic.logs.list_data_partition_rules",
    "newrelic.logs.list_data_partition_rules",
    "$.data_partition_rules[*].id",
    "$.data_partition_rules[*].targetDataPartition",
)
OBFUSCATION_EXPRESSION_ID = _ref(
    "string",
    "Obfuscation expression ID, from newrelic.logs.list_obfuscation_expressions",
    "newrelic.logs.list_obfuscation_expressions",
    "$.obfuscation_expressions[*].id",
    "$.obfuscation_expressions[*].name",
)
OBFUSCATION_RULE_ID = _ref(
    "string",
    "Obfuscation rule ID, from newrelic.logs.list_obfuscation_rules",
    "newrelic.logs.list_obfuscation_rules",
    "$.obfuscation_rules[*].id",
    "$.obfuscation_rules[*].name",
)
_PARSING_RULE_PROPS = {
    "account_id": ACCOUNT_ID,
    "description": _s("Rule description"),
    "enabled": _b("Whether the rule runs; defaults to true"),
    "grok": _s("Grok pattern that extracts attributes"),
    "lucene": _s("Lucene filter selecting the logs, e.g. logtype:nginx"),
    "nrql": _s(
        "NRQL selecting the logs, e.g. SELECT * FROM Log WHERE logtype = 'nginx'"
    ),
    "attribute": _s("Attribute to parse; defaults to message"),
}
_MATCHING_CRITERIA = _obj(
    "Match on one attribute: attributeName, matchingExpression, matchingMethod (EQUALS or LIKE)",
    {
        "attributeName": {"type": "string"},
        "matchingExpression": {"type": "string"},
        "matchingMethod": {"type": "string", "enum": ["EQUALS", "LIKE"]},
    },
)
_OBFUSCATION_RULE_PROPS = {
    "account_id": ACCOUNT_ID,
    "name": _s("Rule name"),
    "description": _s("Rule description"),
    "enabled": _b("Whether the rule runs; defaults to true on create"),
    "filter": _s("NRQL WHERE clause selecting the logs to obfuscate"),
    "actions": _arr(
        "Actions with attributes, expressionId and method (HASH_SHA256 or MASK)",
        {
            "type": "object",
            "properties": {
                "attributes": {"type": "array", "items": {"type": "string"}},
                "expressionId": {"type": "string"},
                "method": {"type": "string", "enum": ["HASH_SHA256", "MASK"]},
            },
        },
    ),
}
CAPABILITIES += [
    _cap(
        "newrelic.logs.list_parsing_rules",
        "List log parsing rules in an account",
        {"account_id": ACCOUNT_ID},
        ["account_id"],
    ),
    _cap(
        "newrelic.logs.create_parsing_rule",
        "Extract attributes from matching logs at ingest with a Grok pattern",
        _PARSING_RULE_PROPS,
        ["account_id", "description", "grok", "lucene", "nrql"],
        write=True,
    ),
    _cap(
        "newrelic.logs.update_parsing_rule",
        "Replace a log parsing rule's configuration",
        {**_PARSING_RULE_PROPS, "rule_id": PARSING_RULE_ID},
        ["account_id", "rule_id", "description", "grok", "lucene", "nrql"],
        write=True,
    ),
    _cap(
        "newrelic.logs.delete_parsing_rule",
        "Delete a parsing rule; new logs are no longer parsed by it",
        {"account_id": ACCOUNT_ID, "rule_id": PARSING_RULE_ID},
        ["account_id", "rule_id"],
        write=True,
    ),
    _cap(
        "newrelic.logs.test_grok",
        "Test a Grok pattern against sample log lines",
        {
            "account_id": ACCOUNT_ID,
            "grok": _s("Grok pattern to test"),
            "log_lines": _arr("Sample log lines"),
        },
        ["account_id", "grok", "log_lines"],
    ),
    _cap(
        "newrelic.logs.list_data_partition_rules",
        "List log data partition rules in an account",
        {"account_id": ACCOUNT_ID},
        ["account_id"],
    ),
    _cap(
        "newrelic.logs.create_data_partition_rule",
        "Route matching logs into a separate partition with its own retention",
        {
            "account_id": ACCOUNT_ID,
            "target_data_partition": _s(
                "Partition name; must start with Log_, e.g. Log_payments"
            ),
            "retention_policy": _s("Retention tier", enum=["STANDARD", "SECONDARY"]),
            "nrql": _s(
                "NRQL WHERE clause selecting the logs; give this or matching_criteria"
            ),
            "matching_criteria": _MATCHING_CRITERIA,
            "description": _s("Rule description"),
            "enabled": _b("Whether the rule runs; defaults to true"),
        },
        ["account_id", "target_data_partition", "retention_policy"],
        write=True,
    ),
    _cap(
        "newrelic.logs.update_data_partition_rule",
        "Change a partition rule's description, matching or enabled state",
        {
            "account_id": ACCOUNT_ID,
            "rule_id": PARTITION_RULE_ID,
            "nrql": _s("NRQL WHERE clause selecting the logs"),
            "matching_criteria": _MATCHING_CRITERIA,
            "description": _s("Rule description"),
            "enabled": _b("Whether the rule runs"),
        },
        ["account_id", "rule_id"],
        write=True,
    ),
    _cap(
        "newrelic.logs.delete_data_partition_rule",
        "Delete a partition rule; new logs go to the default partition",
        {"account_id": ACCOUNT_ID, "rule_id": PARTITION_RULE_ID},
        ["account_id", "rule_id"],
        write=True,
    ),
    _cap(
        "newrelic.logs.list_obfuscation_expressions",
        "List log obfuscation expressions (named regexes)",
        {"account_id": ACCOUNT_ID},
        ["account_id"],
    ),
    _cap(
        "newrelic.logs.create_obfuscation_expression",
        "Add a regex that obfuscation rules use to find sensitive log text",
        {
            "account_id": ACCOUNT_ID,
            "name": _s("Expression name"),
            "regex": _s("Regular expression matching the sensitive text"),
            "description": _s("Expression description"),
        },
        ["account_id", "name", "regex"],
        write=True,
    ),
    _cap(
        "newrelic.logs.update_obfuscation_expression",
        "Change an obfuscation expression's name, description or regex",
        {
            "account_id": ACCOUNT_ID,
            "expression_id": OBFUSCATION_EXPRESSION_ID,
            "name": _s("Expression name"),
            "regex": _s("Regular expression matching the sensitive text"),
            "description": _s("Expression description"),
        },
        ["account_id", "expression_id"],
        write=True,
    ),
    _cap(
        "newrelic.logs.delete_obfuscation_expression",
        "Delete an obfuscation expression that no rule uses",
        {"account_id": ACCOUNT_ID, "expression_id": OBFUSCATION_EXPRESSION_ID},
        ["account_id", "expression_id"],
        write=True,
    ),
    _cap(
        "newrelic.logs.list_obfuscation_rules",
        "Obfuscation rules in an account with their filter, actions and expressions",
        {"account_id": ACCOUNT_ID},
        ["account_id"],
    ),
    _cap(
        "newrelic.logs.create_obfuscation_rule",
        "Mask or hash sensitive text in matching logs at ingest",
        _OBFUSCATION_RULE_PROPS,
        ["account_id", "name", "filter", "actions"],
        write=True,
    ),
    _cap(
        "newrelic.logs.update_obfuscation_rule",
        "Change an obfuscation rule's filter, actions or enabled state",
        {**_OBFUSCATION_RULE_PROPS, "rule_id": OBFUSCATION_RULE_ID},
        ["account_id", "rule_id"],
        write=True,
    ),
    _cap(
        "newrelic.logs.delete_obfuscation_rule",
        "Delete an obfuscation rule; new logs are stored unmasked",
        {"account_id": ACCOUNT_ID, "rule_id": OBFUSCATION_RULE_ID},
        ["account_id", "rule_id"],
        write=True,
    ),
]
# --- Alerts (outlier and compound conditions) ---
OUTLIER_CONFIGURATION = _obj(
    "DBSCAN settings: epsilon, minimumPoints and optional evaluationGroupFacet",
    {
        "epsilon": {"type": "number"},
        "minimumPoints": {"type": "integer"},
        "evaluationGroupFacet": {"type": "string"},
    },
)
COMPOUND_CONDITION_ID = _ref(
    "string",
    "Compound condition ID, from newrelic.alerts.list_compound_conditions",
    "newrelic.alerts.list_compound_conditions",
    "$.compound_conditions[*].id",
    "$.compound_conditions[*].name",
)
_COMPOUND_CONDITION_PROPS = {
    "account_id": ACCOUNT_ID,
    "name": _s("Compound condition name"),
    "description": _s("Compound condition description"),
    "enabled": _b("Whether the condition is enabled"),
    "component_conditions": _arr(
        "Conditions combined, each an id from newrelic.alerts.search_conditions and an alias",
        {
            "type": "object",
            "properties": {"id": {"type": "string"}, "alias": {"type": "string"}},
            "required": ["id", "alias"],
        },
    ),
    "trigger_expression": _s("Expression over the aliases, e.g. a AND (b OR c)"),
    "threshold_duration": _i(
        "Seconds the expression must hold before it opens an incident"
    ),
    "facet_matching_behavior": _s(
        "How facets of the component conditions are matched",
        enum=["FACETS_IGNORED", "FACETS_MATCH"],
    ),
    "runbook_url": _s("Runbook URL shown on incidents"),
    "title_template": _s("Template for incident titles"),
}
CAPABILITIES += [
    _cap(
        "newrelic.alerts.create_outlier_condition",
        "Create an outlier NRQL alert condition",
        {
            **_CONDITION_PROPS,
            "policy_id": POLICY_ID,
            "outlier_configuration": OUTLIER_CONFIGURATION,
        },
        [
            "account_id",
            "policy_id",
            "name",
            "nrql_query",
            "terms",
            "outlier_configuration",
        ],
        write=True,
    ),
    _cap(
        "newrelic.alerts.update_outlier_condition",
        "Update an outlier NRQL alert condition",
        {
            **_CONDITION_PROPS,
            "condition_id": CONDITION_ID,
            "outlier_configuration": OUTLIER_CONFIGURATION,
        },
        ["account_id", "condition_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.list_compound_conditions",
        "List compound alert conditions in an account",
        {
            "account_id": ACCOUNT_ID,
            "condition_ids": _arr("Only return these compound condition IDs"),
            "cursor": CURSOR,
        },
        ["account_id"],
    ),
    _cap(
        "newrelic.alerts.create_compound_condition",
        "Create a compound condition that combines NRQL conditions",
        {**_COMPOUND_CONDITION_PROPS, "policy_id": POLICY_ID},
        [
            "account_id",
            "policy_id",
            "name",
            "component_conditions",
            "trigger_expression",
        ],
        write=True,
    ),
    _cap(
        "newrelic.alerts.update_compound_condition",
        "Change a compound condition's components, trigger expression or settings",
        {
            **_COMPOUND_CONDITION_PROPS,
            "condition_id": COMPOUND_CONDITION_ID,
            "policy_id": POLICY_ID,
        },
        ["account_id", "condition_id"],
        write=True,
    ),
    _cap(
        "newrelic.alerts.delete_compound_condition",
        "Delete a compound condition and stop it opening incidents",
        {"account_id": ACCOUNT_ID, "condition_id": COMPOUND_CONDITION_ID},
        ["account_id", "condition_id"],
        write=True,
    ),
]
# --- Synthetics (steps, monitor downtimes, automated tests) ---
DOWNTIME_GUID = _ref(
    "string",
    "Monitor downtime GUID, from newrelic.synthetics.list_monitor_downtimes",
    "newrelic.synthetics.list_monitor_downtimes",
    "$.downtimes[*].guid",
    "$.downtimes[*].name",
)
WEEK_DAYS = [
    "MONDAY",
    "TUESDAY",
    "WEDNESDAY",
    "THURSDAY",
    "FRIDAY",
    "SATURDAY",
    "SUNDAY",
]
_DOWNTIME_TIMES = {
    "name": _s("Downtime name"),
    "start_time": _s("Local start time, e.g. 2026-11-01T02:00:00"),
    "end_time": _s("Local end time, e.g. 2026-11-01T04:00:00"),
    "timezone": _s("IANA time zone for the times, e.g. America/New_York"),
    "monitor_guids": _arr(
        "Monitor GUIDs the downtime silences, from newrelic.synthetics.list_monitors"
    ),
}
END_REPEAT = _obj(
    "When repeats stop: onDate (YYYY-MM-DD) or onRepeat (count); omit to never stop",
    {"onDate": {"type": "string"}, "onRepeat": {"type": "integer"}},
)
MAINTENANCE_DAYS = _arr(
    "Days of the week the downtime runs",
    {"type": "string", "enum": WEEK_DAYS},
)
MONTHLY_FREQUENCY = _obj(
    "Monthly pattern: daysOfMonth list, or daysOfWeek with ordinalDayOfMonth and weekDay",
    {
        "daysOfMonth": {"type": "array", "items": {"type": "integer"}},
        "daysOfWeek": {
            "type": "object",
            "properties": {
                "ordinalDayOfMonth": {
                    "type": "string",
                    "enum": ["FIRST", "SECOND", "THIRD", "FOURTH", "LAST"],
                },
                "weekDay": {"type": "string", "enum": WEEK_DAYS},
            },
        },
    },
)
_DOWNTIME_REQUIRED = ["account_id", "name", "start_time", "end_time", "timezone"]
CAPABILITIES += [
    _cap(
        "newrelic.synthetics.get_steps",
        "Get the steps of a step monitor",
        {"account_id": ACCOUNT_ID, "monitor_guid": MONITOR_GUID},
        ["account_id", "monitor_guid"],
    ),
    _cap(
        "newrelic.synthetics.list_monitor_downtimes",
        "List synthetic monitor downtimes in an account",
        {"account_id": ACCOUNT_ID, "cursor": CURSOR},
        ["account_id"],
    ),
    _cap(
        "newrelic.synthetics.create_once_downtime",
        "Create a one-time monitor downtime",
        {"account_id": ACCOUNT_ID, **_DOWNTIME_TIMES},
        _DOWNTIME_REQUIRED,
        write=True,
    ),
    _cap(
        "newrelic.synthetics.create_daily_downtime",
        "Create a monitor downtime that repeats every day",
        {"account_id": ACCOUNT_ID, **_DOWNTIME_TIMES, "end_repeat": END_REPEAT},
        _DOWNTIME_REQUIRED,
        write=True,
    ),
    _cap(
        "newrelic.synthetics.create_weekly_downtime",
        "Create a monitor downtime that repeats on given weekdays",
        {
            "account_id": ACCOUNT_ID,
            **_DOWNTIME_TIMES,
            "end_repeat": END_REPEAT,
            "maintenance_days": MAINTENANCE_DAYS,
        },
        [*_DOWNTIME_REQUIRED, "maintenance_days"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.create_monthly_downtime",
        "Create a monitor downtime that repeats monthly",
        {
            "account_id": ACCOUNT_ID,
            **_DOWNTIME_TIMES,
            "end_repeat": END_REPEAT,
            "frequency": MONTHLY_FREQUENCY,
        },
        [*_DOWNTIME_REQUIRED, "frequency"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.update_downtime",
        "Update a monitor downtime; time fields need schedule set to the downtime's type",
        {
            "guid": DOWNTIME_GUID,
            **_DOWNTIME_TIMES,
            "schedule": _s(
                "Downtime type, required when changing times or repeats",
                enum=["once", "daily", "weekly", "monthly"],
            ),
            "end_repeat": END_REPEAT,
            "maintenance_days": MAINTENANCE_DAYS,
            "frequency": MONTHLY_FREQUENCY,
        },
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.delete_downtime",
        "Delete a monitor downtime",
        {"guid": DOWNTIME_GUID},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.start_automated_test",
        "Run a batch of synthetic monitors once as an automated test (CI)",
        {
            "tests": _arr(
                "Monitors to run: monitor_guid, optional is_blocking and overrides",
                {
                    "type": "object",
                    "properties": {
                        "monitor_guid": {"type": "string"},
                        "is_blocking": {"type": "boolean"},
                        "overrides": {"type": "object"},
                    },
                    "required": ["monitor_guid"],
                },
            ),
            "batch_name": _s("Name for the test batch"),
            "branch": _s("Source branch the test runs for"),
            "commit": _s("Commit SHA the test runs for"),
            "deep_link": _s("Link back to the CI run"),
            "platform": _s("CI platform name"),
            "repository": _s("Repository the test runs for"),
        },
        ["tests"],
        write=True,
    ),
    _cap(
        "newrelic.synthetics.get_automated_test_result",
        "Get the status and results of an automated test batch",
        {
            "account_id": ACCOUNT_ID,
            "batch_id": _s("Batch ID, from newrelic.synthetics.start_automated_test"),
        },
        ["account_id", "batch_id"],
    ),
]
# --- Data management (pipeline cloud rules, limits, events to metrics) ---
PIPELINE_RULE_ID = _ref(
    "string",
    "Pipeline cloud rule ID, from newrelic.data_management.list_pipeline_cloud_rules",
    "newrelic.data_management.list_pipeline_cloud_rules",
    "$.rules[*].id",
    "$.rules[*].name",
)
E2M_RULE_ID = _ref(
    "string",
    "Events-to-metrics rule ID, from newrelic.data_management.list_events_to_metrics_rules",
    "newrelic.data_management.list_events_to_metrics_rules",
    "$.rules[*].id",
    "$.rules[*].name",
)
ENTITY_VERSION = _i(
    "Current version from metadata.version; rejects the change if it moved"
)
_PIPELINE_RULE_PROPS = {
    "name": _s("Rule name"),
    "description": _s("Rule description"),
    "nrql": _s("DELETE FROM ... WHERE ... NRQL that selects the data to drop"),
    "tags": TAGS,
}
CAPABILITIES += [
    _cap(
        "newrelic.data_management.list_pipeline_cloud_rules",
        "List pipeline cloud rules that drop data at ingest",
        {"cursor": CURSOR},
    ),
    _cap(
        "newrelic.data_management.get_pipeline_cloud_rule",
        "One pipeline cloud rule with its NRQL drop filter and scope",
        {"rule_id": PIPELINE_RULE_ID},
        ["rule_id"],
    ),
    _cap(
        "newrelic.data_management.create_pipeline_cloud_rule",
        "Create a pipeline cloud rule that drops matching data in an account",
        {"account_id": ACCOUNT_ID, **_PIPELINE_RULE_PROPS},
        ["account_id", "name", "nrql"],
        write=True,
    ),
    _cap(
        "newrelic.data_management.update_pipeline_cloud_rule",
        "Change the NRQL, name or description of a pipeline cloud rule",
        {
            "rule_id": PIPELINE_RULE_ID,
            "version": ENTITY_VERSION,
            **_PIPELINE_RULE_PROPS,
        },
        ["rule_id"],
        write=True,
    ),
    _cap(
        "newrelic.data_management.delete_pipeline_cloud_rule",
        "Delete a pipeline cloud rule; matching data is kept again",
        {"rule_id": PIPELINE_RULE_ID, "version": ENTITY_VERSION},
        ["rule_id"],
        write=True,
    ),
    _cap(
        "newrelic.data_management.list_limits",
        "List ingest and query limits that apply to an account",
        {"account_id": ACCOUNT_ID},
        ["account_id"],
    ),
    _cap(
        "newrelic.data_management.create_account_limit",
        "Override a data limit for an account",
        {
            "account_id": ACCOUNT_ID,
            "limit_name": _ref(
                "string",
                "Limit name, from newrelic.data_management.list_limits",
                "newrelic.data_management.list_limits",
                "$.limits[*].name",
            ),
            "override_value": _i("New limit value"),
            "override_reason": _s("Why the limit is being changed"),
            "qualifier": _s("Qualifier the limit applies to, if the limit has one"),
        },
        ["account_id", "limit_name", "override_value", "override_reason"],
        write=True,
    ),
    _cap(
        "newrelic.data_management.list_events_to_metrics_rules",
        "List events-to-metrics rules in an account",
        {
            "account_id": ACCOUNT_ID,
            "rule_ids": _arr("Only return these rule IDs"),
        },
        ["account_id"],
    ),
    _cap(
        "newrelic.data_management.create_events_to_metrics_rule",
        "Turn matching events into stored metrics with a NRQL rule",
        {
            "account_id": ACCOUNT_ID,
            "name": _s("Rule name"),
            "description": _s("Rule description"),
            "nrql": _s("SELECT summary/uniqueCount/... AS 'metric.name' FROM ... NRQL"),
        },
        ["account_id", "name", "nrql"],
        write=True,
    ),
    _cap(
        "newrelic.data_management.update_events_to_metrics_rule",
        "Enable or disable an events-to-metrics rule",
        {
            "account_id": ACCOUNT_ID,
            "rule_id": E2M_RULE_ID,
            "enabled": _b("Whether the rule is enabled"),
        },
        ["account_id", "rule_id", "enabled"],
        write=True,
    ),
    _cap(
        "newrelic.data_management.delete_events_to_metrics_rule",
        "Delete an events-to-metrics rule and stop generating its metrics",
        {"account_id": ACCOUNT_ID, "rule_id": E2M_RULE_ID},
        ["account_id", "rule_id"],
        write=True,
    ),
]
# --- Teams, scorecards, collections (entity management) ---
TEAM_ID = _ref(
    "string",
    "Team ID, from newrelic.teams.list",
    "newrelic.teams.list",
    "$.teams[*].id",
    "$.teams[*].name",
)
SCORECARD_ID = _ref(
    "string",
    "Scorecard ID, from newrelic.scorecards.list",
    "newrelic.scorecards.list",
    "$.scorecards[*].id",
    "$.scorecards[*].name",
)
SCORECARD_RULE_ID = _ref(
    "string",
    "Scorecard rule ID, from newrelic.scorecards.list_rules",
    "newrelic.scorecards.list_rules",
    "$.rules[*].id",
    "$.rules[*].name",
)
COLLECTION_ID = _ref(
    "string",
    "Collection ID, from newrelic.collections.list or a team's membership.id",
    "newrelic.collections.list",
    "$.collections[*].id",
    "$.collections[*].name",
)
_SCOPE_PROPS = {
    "scope_type": _s(
        "Whether the entity belongs to an account or the organization",
        enum=["ACCOUNT", "ORGANIZATION"],
    ),
    "scope_id": _s(
        "Account ID or organization ID, from newrelic.accounts.list or get_organization"
    ),
}
_VERSION_PROPS = {"version": ENTITY_VERSION}
_TEAM_PROPS = {
    "name": _s("Team name"),
    "description": _s("Team description"),
    "aliases": _arr("Other names the team is known by"),
    "managers": _arr("Manager user IDs, from newrelic.users.list"),
    "parent_id": _s("Parent team ID, from newrelic.teams.list"),
    "resources": _arr(
        "Links and contacts: type, title and content",
        {
            "type": "object",
            "properties": {
                "type": {"type": "string"},
                "title": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["type", "content"],
        },
    ),
    "external_integration": _obj(
        "Linked external team: externalId and type, e.g. GITHUB_TEAM",
        {"externalId": {"type": "string"}, "type": {"type": "string"}},
    ),
    "tags": TAGS,
}
_SCORECARD_PROPS = {
    "name": _s("Scorecard name"),
    "description": _s("Scorecard description"),
    "progress_levels": _arr(
        "Progress levels: id, name, optional description and hexColorCode",
        {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "hexColorCode": {"type": "string"},
            },
            "required": ["id", "name"],
        },
    ),
    "tags": TAGS,
}
_SCORECARD_RULE_PROPS = {
    "name": _s("Rule name"),
    "description": _s("Rule description"),
    "enabled": _b("Whether the rule runs"),
    "nrql_query": _s("NRQL that returns a score per entity, faceted by entity id"),
    "account_ids": _arr(
        "Accounts the NRQL runs in, from newrelic.accounts.list", {"type": "integer"}
    ),
    "join_account_ids": _arr(
        "Extra accounts joined into the query, from newrelic.accounts.list",
        {"type": "integer"},
    ),
    "impact_weight": _i("Weight of this rule in the scorecard score"),
    "progress_level": _s("Progress level ID the rule belongs to"),
    "run_interval": _i("Minutes between rule runs"),
    "schedule": _obj(
        "Run schedule: enabled, period, rrule, firstRunAt, scheduleAt, timezone"
    ),
    "tags": TAGS,
}
CAPABILITIES += [
    _cap(
        "newrelic.teams.list",
        "Teams in the organization with aliases, managers and membership collection",
        {"cursor": CURSOR},
    ),
    _cap(
        "newrelic.teams.get",
        "One team with its aliases, managers, resources and membership collection",
        {"team_id": TEAM_ID},
        ["team_id"],
    ),
    _cap(
        "newrelic.teams.create",
        "Add a team with optional aliases, managers and resource links",
        {**_TEAM_PROPS, **_SCOPE_PROPS},
        ["name"],
        write=True,
    ),
    _cap(
        "newrelic.teams.update",
        "Update a team; lists given replace the current ones",
        {"team_id": TEAM_ID, **_TEAM_PROPS},
        ["team_id"],
        write=True,
    ),
    _cap(
        "newrelic.teams.delete",
        "Delete a team by ID, optionally guarded by its version",
        {"team_id": TEAM_ID, **_VERSION_PROPS},
        ["team_id"],
        write=True,
    ),
    _cap(
        "newrelic.scorecards.list",
        "Scorecards in the organization with progress levels and rules collection",
        {"cursor": CURSOR},
    ),
    _cap(
        "newrelic.scorecards.get",
        "Get a scorecard with its progress levels",
        {"scorecard_id": SCORECARD_ID},
        ["scorecard_id"],
    ),
    _cap(
        "newrelic.scorecards.create",
        "Add a scorecard that groups rules to grade entities",
        {**_SCORECARD_PROPS, **_SCOPE_PROPS},
        ["name"],
        write=True,
    ),
    _cap(
        "newrelic.scorecards.update",
        "Change a scorecard's name, description, progress levels or tags",
        {"scorecard_id": SCORECARD_ID, **_SCORECARD_PROPS},
        ["scorecard_id"],
        write=True,
    ),
    _cap(
        "newrelic.scorecards.delete",
        "Delete a scorecard by ID, optionally guarded by its version",
        {"scorecard_id": SCORECARD_ID, **_VERSION_PROPS},
        ["scorecard_id"],
        write=True,
    ),
    _cap(
        "newrelic.scorecards.list_rules",
        "Scorecard rules with their NRQL, schedule and last execution status",
        {"cursor": CURSOR},
    ),
    _cap(
        "newrelic.scorecards.create_rule",
        "Create a scorecard rule and optionally add it to a scorecard",
        {
            **_SCORECARD_RULE_PROPS,
            **_SCOPE_PROPS,
            "scorecard_id": SCORECARD_ID,
        },
        ["name", "nrql_query", "account_ids"],
        write=True,
    ),
    _cap(
        "newrelic.scorecards.update_rule",
        "Update a scorecard rule; give nrql_query with account_ids to change the query",
        {"rule_id": SCORECARD_RULE_ID, **_SCORECARD_RULE_PROPS},
        ["rule_id", "enabled"],
        write=True,
    ),
    _cap(
        "newrelic.scorecards.delete_rule",
        "Delete a scorecard rule by ID, optionally guarded by its version",
        {"rule_id": SCORECARD_RULE_ID, **_VERSION_PROPS},
        ["rule_id"],
        write=True,
    ),
    _cap("newrelic.collections.list", "List entity collections", {"cursor": CURSOR}),
    _cap(
        "newrelic.collections.create",
        "Create an entity collection",
        {"name": _s("Collection name"), "tags": TAGS, **_SCOPE_PROPS},
        ["name"],
        write=True,
    ),
    _cap(
        "newrelic.collections.update",
        "Rename or retag an entity collection",
        {
            "collection_id": COLLECTION_ID,
            "name": _s("Collection name"),
            "tags": TAGS,
        },
        ["collection_id"],
        write=True,
    ),
    _cap(
        "newrelic.collections.delete",
        "Delete an entity collection",
        {"collection_id": COLLECTION_ID, **_VERSION_PROPS},
        ["collection_id"],
        write=True,
    ),
    _cap(
        "newrelic.collections.list_members",
        "List the entities in a collection",
        {"collection_id": COLLECTION_ID, "cursor": CURSOR},
        ["collection_id"],
    ),
    _cap(
        "newrelic.collections.add_members",
        "Add entities to a collection",
        {
            "collection_id": COLLECTION_ID,
            "member_ids": _arr(
                "Entity IDs or GUIDs to add, from newrelic.entities.search"
            ),
        },
        ["collection_id", "member_ids"],
        write=True,
    ),
    _cap(
        "newrelic.collections.remove_members",
        "Remove entities from a collection",
        {
            "collection_id": COLLECTION_ID,
            "member_ids": _arr(
                "Entity IDs to remove, from newrelic.collections.list_members"
            ),
        },
        ["collection_id", "member_ids"],
        write=True,
    ),
]
# --- APM (key transactions, agent applications) and NRQL history ---
KEY_TRANSACTION_GUID = _ref(
    "string",
    "Key transaction GUID, from newrelic.apm.list_key_transactions",
    "newrelic.apm.list_key_transactions",
    "$.key_transactions[*].guid",
    "$.key_transactions[*].name",
)
APP_GUID = _s("Application entity GUID, from newrelic.entities.search")
_BROWSER_SETTINGS = {
    "cookies_enabled": _b("Whether the browser agent sets cookies"),
    "distributed_tracing_enabled": _b("Whether browser distributed tracing is on"),
    "loader_type": _s("Browser agent flavour", enum=["LITE", "PRO", "SPA"]),
}
CAPABILITIES += [
    _cap(
        "newrelic.apm.list_key_transactions",
        "List key transactions in an account",
        {"account_id": ACCOUNT_ID, "cursor": CURSOR},
        ["account_id"],
    ),
    _cap(
        "newrelic.apm.create_key_transaction",
        "Mark an APM transaction as a key transaction",
        {
            "application_guid": APP_GUID,
            "name": _s("Key transaction name"),
            "metric_name": _s(
                "Transaction metric name, e.g. WebTransaction/Controller/home"
            ),
            "apdex_target": {"type": "number", "description": "Apdex T in seconds"},
            "browser_apdex_target": {
                "type": "number",
                "description": "Browser Apdex T in seconds",
            },
        },
        [
            "application_guid",
            "name",
            "metric_name",
            "apdex_target",
            "browser_apdex_target",
        ],
        write=True,
    ),
    _cap(
        "newrelic.apm.update_key_transaction",
        "Update a key transaction's name or Apdex targets",
        {
            "guid": KEY_TRANSACTION_GUID,
            "name": _s("Key transaction name"),
            "apdex_target": {"type": "number", "description": "Apdex T in seconds"},
            "browser_apdex_target": {
                "type": "number",
                "description": "Browser Apdex T in seconds",
            },
        },
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.apm.delete_key_transaction",
        "Stop tracking an APM transaction as a key transaction",
        {"guid": KEY_TRANSACTION_GUID},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.apm.create_browser_application",
        "Create a standalone browser application",
        {"account_id": ACCOUNT_ID, "name": _s("Browser app name"), **_BROWSER_SETTINGS},
        ["account_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.apm.enable_browser_monitoring",
        "Turn on browser monitoring for an APM application",
        {"guid": APP_GUID, **_BROWSER_SETTINGS},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.apm.update_application_settings",
        "Update agent settings of an APM, browser or mobile application",
        {
            "guid": APP_GUID,
            "alias": _s("Display name for the application"),
            "apm_config": _obj(
                "APM config: apdexTarget, useServerSideConfig",
                {
                    "apdexTarget": {"type": "number"},
                    "useServerSideConfig": {"type": "boolean"},
                },
            ),
            "browser_config": _obj(
                "Browser config: apdexTarget", {"apdexTarget": {"type": "number"}}
            ),
            "browser_monitoring": _obj(
                "Browser monitoring: ajax.denyList, distributedTracing, loader, privacy"
            ),
            "error_collector": _obj(
                "Error collector: enabled, expected/ignored error classes and codes"
            ),
            "jfr": _obj(
                "Java Flight Recorder: enabled", {"enabled": {"type": "boolean"}}
            ),
            "mobile_settings": _obj(
                "Mobile settings: networkSettings, useCrashReports"
            ),
            "slow_sql": _obj("Slow SQL: enabled", {"enabled": {"type": "boolean"}}),
            "thread_profiler": _obj(
                "Thread profiler: enabled", {"enabled": {"type": "boolean"}}
            ),
            "tracer_type": _obj(
                "Tracer: value (CROSS_APPLICATION_TRACER, DISTRIBUTED_TRACING, NONE...)",
                {"value": {"type": "string"}},
            ),
            "transaction_tracer": _obj(
                "Transaction tracer: enabled, thresholds, recordSql, explain settings"
            ),
        },
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.apm.delete_application",
        "Delete an APM, browser or mobile application that stopped reporting",
        {"guid": APP_GUID},
        ["guid"],
        write=True,
    ),
    _cap(
        "newrelic.nrql.list_history",
        "List NRQL queries the user ran recently",
    ),
]
# --- Authorization management (roles, access grants) ---
ROLE_ID_ITEM = {"type": "string"}
_ACCESS_PROPS = {
    "group_id": GROUP_ID,
    "account_access_grants": _arr(
        "Account roles: accountId and roleId (from newrelic.users.list_roles)",
        {
            "type": "object",
            "properties": {
                "accountId": {"type": "integer"},
                "roleId": {"type": "string"},
                "dataAccessPolicyId": {"type": "string"},
            },
            "required": ["accountId", "roleId"],
        },
    ),
    "organization_role_ids": _arr(
        "Organization-scoped role IDs, from newrelic.users.list_roles", ROLE_ID_ITEM
    ),
    "group_access_grants": _arr(
        "Roles over other groups: groupId and roleId",
        {
            "type": "object",
            "properties": {
                "groupId": {"type": "string"},
                "roleId": {"type": "string"},
            },
            "required": ["groupId", "roleId"],
        },
    ),
    "entity_access_grants": _arr(
        "Entity roles: entity {id, type}, roleId and optional iamParent {id, scope}",
        {"type": "object"},
    ),
}
CAPABILITIES += [
    _cap(
        "newrelic.users.list_roles",
        "List standard and custom roles in the organization",
        {"role_ids": _arr("Only return these role IDs"), "cursor": CURSOR},
    ),
    _cap(
        "newrelic.users.grant_access",
        "Grant roles to a user group on accounts, the organization or entities",
        _ACCESS_PROPS,
        ["group_id"],
        write=True,
    ),
    _cap(
        "newrelic.users.revoke_access",
        "Revoke roles from a user group",
        _ACCESS_PROPS,
        ["group_id"],
        write=True,
    ),
]
# --- Cloud integrations and trace observers ---
LINKED_ACCOUNT_ID = _ref(
    "integer",
    "Linked cloud account ID, from newrelic.cloud.list_linked_accounts",
    "newrelic.cloud.list_linked_accounts",
    "$.linked_accounts[*].id",
    "$.linked_accounts[*].name",
)
TRACE_OBSERVER_ID = _ref(
    "integer",
    "Trace observer ID, from newrelic.tracing.list_trace_observers",
    "newrelic.tracing.list_trace_observers",
    "$.trace_observers[*].id",
    "$.trace_observers[*].name",
)
CLOUD_INTEGRATIONS = _obj(
    "Integrations keyed by provider (aws, azure, gcp...) then service, each a list of settings",
    {
        "aws": {"type": "object"},
        "awsGovcloud": {"type": "object"},
        "awsEuSovereign": {"type": "object"},
        "azure": {"type": "object"},
        "gcp": {"type": "object"},
        "oci": {"type": "object"},
    },
)
_LINK_NAME = _s("Name for the linked account in New Relic")
CAPABILITIES += [
    _cap(
        "newrelic.cloud.list_linked_accounts",
        "List cloud provider accounts linked to New Relic with their integrations",
        {
            "provider": _s(
                "Only this provider slug", enum=["aws", "azure", "gcp", "oci"]
            )
        },
    ),
    _cap(
        "newrelic.cloud.get_linked_account",
        "Get a linked cloud account with its integrations",
        {"account_id": ACCOUNT_ID, "linked_account_id": LINKED_ACCOUNT_ID},
        ["account_id", "linked_account_id"],
    ),
    _cap(
        "newrelic.cloud.link_aws_account",
        "Link an AWS account through an IAM role ARN",
        {
            "account_id": ACCOUNT_ID,
            "name": _LINK_NAME,
            "arn": _s("ARN of the IAM role New Relic assumes"),
            "metric_collection_mode": _s(
                "How metrics are collected", enum=["PULL", "PUSH"]
            ),
        },
        ["account_id", "name", "arn"],
        write=True,
    ),
    _cap(
        "newrelic.cloud.link_gcp_account",
        "Link a Google Cloud project",
        {
            "account_id": ACCOUNT_ID,
            "name": _LINK_NAME,
            "project_id": _s("Google Cloud project ID"),
        },
        ["account_id", "name", "project_id"],
        write=True,
    ),
    _cap(
        "newrelic.cloud.link_azure_account",
        "Link an Azure subscription through a service principal",
        {
            "account_id": ACCOUNT_ID,
            "name": _LINK_NAME,
            "application_id": _s("Azure app registration (client) ID"),
            "client_secret": _s(
                "Client secret of the app registration; sent, never returned"
            ),
            "subscription_id": _s("Azure subscription ID"),
            "tenant_id": _s("Azure tenant (directory) ID"),
        },
        [
            "account_id",
            "name",
            "application_id",
            "client_secret",
            "subscription_id",
            "tenant_id",
        ],
        write=True,
    ),
    _cap(
        "newrelic.cloud.rename_account",
        "Rename a linked cloud account",
        {
            "account_id": ACCOUNT_ID,
            "linked_account_id": LINKED_ACCOUNT_ID,
            "name": _LINK_NAME,
        },
        ["account_id", "linked_account_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.cloud.unlink_account",
        "Unlink a cloud account and stop its integrations",
        {"account_id": ACCOUNT_ID, "linked_account_id": LINKED_ACCOUNT_ID},
        ["account_id", "linked_account_id"],
        write=True,
    ),
    _cap(
        "newrelic.cloud.configure_integrations",
        "Enable or reconfigure cloud integrations on linked accounts",
        {"account_id": ACCOUNT_ID, "integrations": CLOUD_INTEGRATIONS},
        ["account_id", "integrations"],
        write=True,
    ),
    _cap(
        "newrelic.cloud.disable_integrations",
        "Disable cloud integrations on linked accounts",
        {"account_id": ACCOUNT_ID, "integrations": CLOUD_INTEGRATIONS},
        ["account_id", "integrations"],
        write=True,
    ),
    _cap(
        "newrelic.tracing.list_trace_observers",
        "List Infinite Tracing trace observers in an account",
        {"account_id": ACCOUNT_ID},
        ["account_id"],
    ),
    _cap(
        "newrelic.tracing.create_trace_observer",
        "Create an Infinite Tracing trace observer",
        {
            "account_id": ACCOUNT_ID,
            "name": _s("Trace observer name"),
            "provider_region": _s(
                "Region the observer runs in",
                enum=[
                    "AWS_EU_WEST_1",
                    "AWS_US_EAST_1",
                    "AWS_US_EAST_2",
                    "AWS_US_WEST_2",
                ],
            ),
            "monitoring": _b("Whether New Relic monitors the observer"),
        },
        ["account_id", "name", "provider_region"],
        write=True,
    ),
    _cap(
        "newrelic.tracing.delete_trace_observer",
        "Delete an Infinite Tracing trace observer",
        {"account_id": ACCOUNT_ID, "observer_id": TRACE_OBSERVER_ID},
        ["account_id", "observer_id"],
        write=True,
    ),
]
# --- Notebooks and workflow automation ---
NOTEBOOK_ID = _ref(
    "string",
    "Notebook ID, from newrelic.notebooks.list",
    "newrelic.notebooks.list",
    "$.notebooks[*].id",
    "$.notebooks[*].name",
)
WFA_NAME = _s("Workflow definition name, as set in its YAML")
WFA_YAML = _s("Workflow definition YAML; reference secrets by name, never inline them")
CAPABILITIES += [
    _cap(
        "newrelic.notebooks.list",
        "Notebooks in the organization with their scope, tags and version",
        {"cursor": CURSOR},
    ),
    _cap(
        "newrelic.notebooks.get",
        "Get a notebook's metadata and content reference",
        {"notebook_id": NOTEBOOK_ID},
        ["notebook_id"],
    ),
    _cap(
        "newrelic.notebooks.delete",
        "Delete a notebook by ID, optionally guarded by its version",
        {"notebook_id": NOTEBOOK_ID, "version": ENTITY_VERSION},
        ["notebook_id"],
        write=True,
    ),
    _cap(
        "newrelic.workflow_automation.get",
        "Get a workflow automation definition by name",
        {"account_id": ACCOUNT_ID, "name": WFA_NAME},
        ["account_id", "name"],
    ),
    _cap(
        "newrelic.workflow_automation.create",
        "Create a workflow automation definition in an account",
        {"account_id": ACCOUNT_ID, "yaml": WFA_YAML, "tags": TAGS},
        ["account_id", "yaml"],
        write=True,
    ),
    _cap(
        "newrelic.workflow_automation.update",
        "Publish a new version of a workflow automation definition",
        {"account_id": ACCOUNT_ID, "yaml": WFA_YAML, "tags": TAGS},
        ["account_id", "yaml"],
        write=True,
    ),
    _cap(
        "newrelic.workflow_automation.delete",
        "Delete a workflow automation definition",
        {"account_id": ACCOUNT_ID, "name": WFA_NAME},
        ["account_id", "name"],
        write=True,
    ),
]
# --- Customer administration ---
ORGANIZATION_ID = _ref(
    "string",
    "Organization ID, from newrelic.accounts.get_organization",
    "newrelic.accounts.get_organization",
    "$.organization.id",
    "$.organization.name",
)
CAPABILITIES += [
    _cap(
        "newrelic.organization.list_accounts",
        "List every account in the organization, including ones the user cannot query",
        {
            "organization_id": ORGANIZATION_ID,
            "name_contains": _s("Only accounts whose name contains this text"),
            "status": _s("Only accounts in this status", enum=["ACTIVE", "CANCELED"]),
            "cursor": CURSOR,
        },
        ["organization_id"],
    ),
    _cap(
        "newrelic.organization.list_account_shares",
        "List accounts shared between this organization and others",
        {
            "account_id": ACCOUNT_ID,
            "target_organization_id": _s("Only shares to this organization ID"),
            "cursor": CURSOR,
        },
    ),
    _cap(
        "newrelic.organization.list_grants",
        "List role grants in the organization, filtered by group, role or scope",
        {
            "organization_id": ORGANIZATION_ID,
            "group_id": GROUP_ID,
            "role_id": _i("Role ID, from newrelic.users.list_roles"),
            "scope_id": _s("Account ID or organization ID the grant applies to"),
            "authentication_domain_id": AUTH_DOMAIN_ID,
            "cursor": CURSOR,
        },
    ),
]
# --- Account management (managed accounts) ---
CAPABILITIES += [
    _cap(
        "newrelic.accounts.list_managed",
        "List accounts managed by the organization",
        {"is_canceled": _b("true for only canceled accounts, false for only active")},
    ),
    _cap(
        "newrelic.accounts.create",
        "Create a new account in the organization",
        {
            "name": _s("Account name"),
            "region_code": _s("Data center region", enum=["us01", "eu01"]),
        },
        ["name"],
        write=True,
    ),
    _cap(
        "newrelic.accounts.rename",
        "Rename a managed account",
        {"account_id": ACCOUNT_ID, "name": _s("New account name")},
        ["account_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.accounts.cancel",
        "Cancel a managed account; its data is deleted after the retention period",
        {"account_id": ACCOUNT_ID},
        ["account_id"],
        write=True,
    ),
]
# --- Pathpoint flows ---
FLOW_GUID = _s(
    "Pathpoint flow GUID, from newrelic.entities.search or a create response"
)
CAPABILITIES += [
    _cap(
        "newrelic.pathpoint.get_flow",
        "Get a Pathpoint business flow with its stages, levels, steps and KPIs",
        {"account_id": ACCOUNT_ID, "guid": FLOW_GUID},
        ["account_id", "guid"],
    ),
    _cap(
        "newrelic.pathpoint.create_flow",
        "Create a Pathpoint business flow in an account",
        {
            "account_id": ACCOUNT_ID,
            "flow": _obj(
                "Flow as PathPointFlowInput: name, description, category, stages, kpis",
                {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "category": {"type": "string"},
                    "healthRollup": {"type": "string"},
                    "refreshInterval": {"type": "string"},
                    "stages": {"type": "array", "items": {"type": "object"}},
                    "kpis": {"type": "array", "items": {"type": "object"}},
                },
            ),
        },
        ["account_id", "flow"],
        write=True,
    ),
    _cap(
        "newrelic.pathpoint.update_flow",
        "Replace a Pathpoint flow; include the current version from get_flow",
        {
            "guid": FLOW_GUID,
            "flow": _obj(
                "Flow as PathPointFlowUpdateInput: name, version and the full stages and kpis",
                {
                    "name": {"type": "string"},
                    "version": {"type": "integer"},
                    "description": {"type": "string"},
                    "category": {"type": "string"},
                    "healthRollup": {"type": "string"},
                    "refreshInterval": {"type": "string"},
                    "stages": {"type": "array", "items": {"type": "object"}},
                    "kpis": {"type": "array", "items": {"type": "object"}},
                },
            ),
        },
        ["guid", "flow"],
        write=True,
    ),
    _cap(
        "newrelic.pathpoint.delete_flow",
        "Delete a Pathpoint business flow",
        {"guid": FLOW_GUID},
        ["guid"],
        write=True,
    ),
]
# --- Fleet control ---
FLEET_ID = _ref(
    "string",
    "Fleet ID, from newrelic.fleets.list",
    "newrelic.fleets.list",
    "$.fleets[*].id",
    "$.fleets[*].name",
)
FLEET_DEPLOYMENT_ID = _ref(
    "string",
    "Fleet deployment ID, from newrelic.fleets.list_deployments",
    "newrelic.fleets.list_deployments",
    "$.deployments[*].id",
    "$.deployments[*].name",
)
RING = _s("Ring name inside the fleet, e.g. canary or default")
_DEPLOYMENT_PROPS = {
    "name": _s("Deployment name"),
    "description": _s("Deployment description"),
    "agents": _arr(
        "Agents to roll out: agentType, version, configurationVersionList of {id}",
        {
            "type": "object",
            "properties": {
                "agentType": {"type": "string"},
                "version": {"type": "string"},
                "configurationVersionList": {
                    "type": "array",
                    "items": {"type": "object"},
                },
            },
            "required": ["agentType", "version"],
        },
    ),
    "configuration_version_ids": _arr("Agent configuration version IDs to apply"),
    "tags": TAGS,
}
CAPABILITIES += [
    _cap("newrelic.fleets.list", "List agent fleets", {"cursor": CURSOR}),
    _cap(
        "newrelic.fleets.create",
        "Create an agent fleet",
        {
            "name": _s("Fleet name"),
            "description": _s("Fleet description"),
            "managed_entity_type": _s(
                "What the fleet manages",
                enum=["APPLICATION", "HOST", "KUBERNETESCLUSTER"],
            ),
            "operating_system": _s("Host operating system", enum=["LINUX", "WINDOWS"]),
            "product": _s("Product the fleet belongs to"),
            "tags": TAGS,
            **_SCOPE_PROPS,
        },
        ["name", "managed_entity_type"],
        write=True,
    ),
    _cap(
        "newrelic.fleets.update",
        "Rename, describe or retag a fleet",
        {
            "fleet_id": FLEET_ID,
            "name": _s("Fleet name"),
            "description": _s("Fleet description"),
            "tags": TAGS,
        },
        ["fleet_id"],
        write=True,
    ),
    _cap(
        "newrelic.fleets.delete",
        "Delete a fleet and its membership rings",
        {"fleet_id": FLEET_ID},
        ["fleet_id"],
        write=True,
    ),
    _cap(
        "newrelic.fleets.list_members",
        "List the entities in a fleet",
        {"fleet_id": FLEET_ID, "ring": RING, "cursor": CURSOR},
        ["fleet_id"],
    ),
    _cap(
        "newrelic.fleets.add_members",
        "Add entities to a ring of a fleet",
        {
            "fleet_id": FLEET_ID,
            "ring": RING,
            "entity_ids": _arr("Entity IDs to add, from newrelic.entities.search"),
        },
        ["fleet_id", "ring", "entity_ids"],
        write=True,
    ),
    _cap(
        "newrelic.fleets.remove_members",
        "Remove entities from a ring of a fleet",
        {
            "fleet_id": FLEET_ID,
            "ring": RING,
            "entity_ids": _arr(
                "Entity IDs to remove, from newrelic.fleets.list_members"
            ),
        },
        ["fleet_id", "ring", "entity_ids"],
        write=True,
    ),
    _cap(
        "newrelic.fleets.list_deployments",
        "Fleet deployments in the organization with their fleet ID, phase and config versions",
        {"cursor": CURSOR},
    ),
    _cap(
        "newrelic.fleets.create_deployment",
        "Create a deployment of agents and configurations for a fleet",
        {"fleet_id": FLEET_ID, **_DEPLOYMENT_PROPS, **_SCOPE_PROPS},
        ["fleet_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.fleets.update_deployment",
        "Update a fleet deployment before it runs",
        {"deployment_id": FLEET_DEPLOYMENT_ID, **_DEPLOYMENT_PROPS},
        ["deployment_id"],
        write=True,
    ),
    _cap(
        "newrelic.fleets.delete_deployment",
        "Delete a fleet deployment record by its entity ID",
        {"deployment_id": FLEET_DEPLOYMENT_ID},
        ["deployment_id"],
        write=True,
    ),
    _cap(
        "newrelic.fleets.deploy",
        "Start rolling out a fleet deployment to the given rings",
        {
            "deployment_id": FLEET_DEPLOYMENT_ID,
            "rings": _arr("Rings to deploy to, in order"),
        },
        ["deployment_id", "rings"],
        write=True,
    ),
]
# --- Organization settings and shared accounts ---
ACCOUNT_SHARE_ID = _ref(
    "string",
    "Account share ID, from newrelic.organization.list_account_shares",
    "newrelic.organization.list_account_shares",
    "$.account_shares[*].id",
    "$.account_shares[*].name",
)
CAPABILITIES += [
    _cap(
        "newrelic.organization.rename",
        "Change the organization's display name",
        {"organization_id": ORGANIZATION_ID, "name": _s("New organization name")},
        ["organization_id", "name"],
        write=True,
    ),
    _cap(
        "newrelic.organization.update_account_share",
        "Change the role that limits what a shared account's target organization can do",
        {
            "share_id": ACCOUNT_SHARE_ID,
            "limiting_role_id": _i("Role ID, from newrelic.users.list_roles"),
            "limiting_data_access_policy_id": _s(
                "Data access policy ID that limits the share"
            ),
        },
        ["share_id", "limiting_role_id"],
        write=True,
    ),
    _cap(
        "newrelic.organization.revoke_account_share",
        "Stop sharing an account with another organization",
        {"share_id": ACCOUNT_SHARE_ID},
        ["share_id"],
        write=True,
    ),
]

# --- Scope options ---
_SCOPE_OPTIONS = {
    option["scope"]: option
    for cap in CAPABILITIES
    for option in cap.get("scope_options", [])
}
for _cap_decl in CAPABILITIES:
    for _scope in _cap_decl["required_scopes"]:
        _listed = _SCOPE_OPTIONS[_scope]["capabilities"]
        if _cap_decl["capability_id"] not in _listed:
            _listed.append(_cap_decl["capability_id"])
