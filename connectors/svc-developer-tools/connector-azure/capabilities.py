"""Azure capability declarations for Azure Resource Manager and the Key Vault
data plane.

Azure Resource Manager exposes exactly one delegated OAuth scope —
user_impersonation. Read vs write is enforced server-side via RBAC on the
caller's identity, not via OAuth scopes.
"""

SCOPE_ARM_USER_IMPERSONATION = "https://management.azure.com/user_impersonation"
SCOPE_KEYVAULT_USER_IMPERSONATION = "https://vault.azure.net/user_impersonation"


def _cap(
    capability_id,
    description,
    properties=None,
    required=(),
    destructive=False,
    scope=SCOPE_ARM_USER_IMPERSONATION,
):
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "azure",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _from(description, source, **extra):
    return _str(description, **{"x-enum-from": source}, **extra)


SUBSCRIPTION_ID = _from(
    "Azure subscription ID from azure.subscriptions.list", "azure.subscriptions.list"
)
RESOURCE_GROUP = _from(
    "Resource group name from azure.resource_groups.list", "azure.resource_groups.list"
)
RESOURCE_GROUP_OPTIONAL = _from(
    "Resource group name; omit to cover the whole subscription",
    "azure.resource_groups.list",
)
LOCATION = _from(
    "Azure region name from azure.subscriptions.list_locations, e.g. eastus",
    "azure.subscriptions.list_locations",
)
ARM_SCOPE = _str("ARM scope path, e.g. /subscriptions/{id}/resourceGroups/{name}")
TAGS = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "Tags as key/value string pairs",
}
FILTER = _str("OData $filter expression supported by this Azure list call")
TOP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 1000,
    "description": "Maximum number of results to return",
}
VAULT_URI = _str(
    "Key Vault URI from azure.key_vault.list_vaults, e.g. https://x.vault.azure.net"
)
SUB_RG = {"subscription_id": SUBSCRIPTION_ID, "resource_group": RESOURCE_GROUP}
VM_NAME = _from(
    "VM name from azure.virtual_machines.list", "azure.virtual_machines.list"
)
SCALE_SET_NAME = _from(
    "Scale set name from azure.vm_scale_sets.list", "azure.vm_scale_sets.list"
)
DISK_NAME = _from("Disk name from azure.disks.list", "azure.disks.list")
VNET_NAME = _from(
    "Virtual network name from azure.virtual_networks.list",
    "azure.virtual_networks.list",
)
NSG_NAME = _from(
    "Network security group name from azure.network_security_groups.list",
    "azure.network_security_groups.list",
)
DNS_ZONE = _from("DNS zone name from azure.dns.list_zones", "azure.dns.list_zones")
STRING_LIST = {"type": "array", "items": {"type": "string"}}
STORAGE_ACCOUNT = _from(
    "Storage account name from azure.storage_accounts.list",
    "azure.storage_accounts.list",
)
WEB_APP_NAME = _from("Web app name from azure.web_apps.list", "azure.web_apps.list")
FUNCTION_APP_NAME = _from(
    "Function app name from azure.function_apps.list", "azure.function_apps.list"
)
SECRET_NAME = _from(
    "Secret name from azure.key_vault.list_secrets", "azure.key_vault.list_secrets"
)
KV_MAXRESULTS = {
    "type": "integer",
    "minimum": 1,
    "maximum": 25,
    "description": "Maximum number of items to return, up to 25",
}
SECRET_ATTRIBUTES = {
    "enabled": {"type": "boolean", "description": "Whether the secret can be read"},
    "expires": {
        "type": "integer",
        "description": "Expiry as Unix seconds; reads fail after this time",
    },
    "not_before": {
        "type": "integer",
        "description": "Unix seconds before which the secret cannot be read",
    },
    "content_type": _str("Free-form content type hint, e.g. text/plain"),
    "tags": TAGS,
}
RESOURCE_URI = _from(
    "Full ARM resource ID from azure.resources.list", "azure.resources.list"
)
COST_SCOPE = _str("Subscription or resource group scope, e.g. /subscriptions/{id}")
COST_QUERY_PROPS = {
    "scope": COST_SCOPE,
    "cost_type": _str(
        "Cost view to use",
        enum=["ActualCost", "AmortizedCost", "Usage"],
        default="ActualCost",
    ),
    "timeframe": _str(
        "Period to cover; Custom needs from_date and to_date",
        enum=[
            "MonthToDate",
            "BillingMonthToDate",
            "TheLastMonth",
            "TheLastBillingMonth",
            "WeekToDate",
            "Custom",
        ],
    ),
    "from_date": _str("Start date for a Custom timeframe, e.g. 2026-01-01"),
    "to_date": _str("End date for a Custom timeframe, e.g. 2026-01-31"),
    "granularity": _str(
        "Row grain; None returns one total per group", enum=["None", "Daily", "Monthly"]
    ),
    "group_by": _str("Dimension to group by, e.g. ServiceName or ResourceGroupName"),
}
AKS_CLUSTER = _from(
    "AKS cluster name from azure.aks.list_clusters", "azure.aks.list_clusters"
)
CONTAINER_GROUP = _from(
    "Container group name from azure.container_instances.list",
    "azure.container_instances.list",
)
CONTAINER_APP = _from(
    "Container app name from azure.container_apps.list", "azure.container_apps.list"
)
SQL_SERVER = _from(
    "SQL server name from azure.sql.list_servers", "azure.sql.list_servers"
)
POSTGRES_SERVER = _from(
    "Server name from azure.postgresql.list_servers", "azure.postgresql.list_servers"
)
MYSQL_SERVER = _from(
    "Server name from azure.mysql.list_servers", "azure.mysql.list_servers"
)
MAX_PAGE_SIZE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 1000,
    "description": "Maximum number of items to return",
}
INSTANCE_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Instance IDs from azure.vm_scale_sets.list_instances; omit for all",
}
SUB_RG_OPTIONAL = {
    "subscription_id": SUBSCRIPTION_ID,
    "resource_group": RESOURCE_GROUP_OPTIONAL,
}
RESOURCE_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Full ARM resource IDs from azure.resources.list",
}
POLICY_SCOPE = _str("Scope of the assignment, e.g. /subscriptions/{id}")
IDENTITY_NAME = _from(
    "Identity name from azure.managed_identities.list",
    "azure.managed_identities.list",
)
GALLERY_NAME = _from("Gallery name from azure.galleries.list", "azure.galleries.list")
RUN_COMMAND_NAME = _from(
    "Run command name from azure.virtual_machines.list_run_commands",
    "azure.virtual_machines.list_run_commands",
)
SUBNET_NAME = _from("Subnet name from azure.subnets.list", "azure.subnets.list")
NIC_NAME = _from(
    "Network interface name from azure.network_interfaces.list",
    "azure.network_interfaces.list",
)
PUBLIC_IP_NAME = _from(
    "Public IP name from azure.public_ips.list", "azure.public_ips.list"
)
ROUTE_TABLE_NAME = _from(
    "Route table name from azure.route_tables.list", "azure.route_tables.list"
)
APP_GATEWAY_NAME = _from(
    "Application gateway name from azure.application_gateways.list",
    "azure.application_gateways.list",
)
PRIVATE_DNS_ZONE = _from(
    "Private DNS zone name from azure.private_dns.list_zones",
    "azure.private_dns.list_zones",
)
DNS_WRITABLE_TYPE = _str(
    "Kind of records in the set; a CNAME set holds one value",
    enum=["A", "AAAA", "CNAME", "MX", "TXT", "PTR", "SRV"],
)
DNS_VALUES = {
    **STRING_LIST,
    "description": "Values; MX as '10 mail.x.com', SRV as '10 5 443 host.x.com'",
}
DNS_TTL = {
    "type": "integer",
    "minimum": 1,
    "default": 3600,
    "description": "Time to live in seconds",
}
KV_VAULT_NAME = _from(
    "Vault name from azure.key_vault.list_vaults", "azure.key_vault.list_vaults"
)
KEY_NAME = _from("Key name from azure.key_vault.list_keys", "azure.key_vault.list_keys")
KEY_VERSION = _from(
    "Key version from azure.key_vault.list_key_versions; omit for the latest",
    "azure.key_vault.list_key_versions",
)
CERTIFICATE_NAME = _from(
    "Certificate name from azure.key_vault.list_certificates",
    "azure.key_vault.list_certificates",
)
DELETED_CERTIFICATE_NAME = _from(
    "Deleted certificate name from azure.key_vault.list_deleted_certificates",
    "azure.key_vault.list_deleted_certificates",
)
DELETED_KEY_NAME = _from(
    "Deleted key name from azure.key_vault.list_deleted_keys",
    "azure.key_vault.list_deleted_keys",
)
KEY_OPS = {
    "type": "array",
    "items": {
        "type": "string",
        "enum": ["encrypt", "decrypt", "sign", "verify", "wrapKey", "unwrapKey"],
    },
    "description": "Operations the key may be used for; omit for all",
}
KEY_ATTRIBUTES = {
    "enabled": {"type": "boolean", "description": "Whether the key can be used"},
    "expires": {
        "type": "integer",
        "description": "Expiry as Unix seconds; the key stops working after this",
    },
    "not_before": {
        "type": "integer",
        "description": "Unix seconds before which the key cannot be used",
    },
    "tags": TAGS,
}
ENCRYPT_ALGORITHM = _str(
    "RSA padding scheme", enum=["RSA-OAEP", "RSA-OAEP-256", "RSA1_5"]
)
SIGN_ALGORITHM = _str(
    "Signature algorithm matching the key type and digest size",
    enum=[
        "RS256",
        "RS384",
        "RS512",
        "PS256",
        "PS384",
        "PS512",
        "ES256",
        "ES384",
        "ES512",
        "ES256K",
    ],
)
KV_PERMISSION_LIST = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Permission names, e.g. get, list; all grants everything",
}
ACTION_GROUP_NAME = _from(
    "Action group name from azure.monitor.list_action_groups",
    "azure.monitor.list_action_groups",
)
WORKSPACE_NAME = _from(
    "Workspace name from azure.log_analytics.list_workspaces",
    "azure.log_analytics.list_workspaces",
)
RULE_ENABLED = {"type": "boolean", "description": "true turns the rule on, false off"}
SLOT_NAME = _from(
    "Slot name from azure.web_apps.list_slots", "azure.web_apps.list_slots"
)
STATIC_SITE_NAME = _from(
    "Static web app name from azure.static_web_apps.list", "azure.static_web_apps.list"
)
AGENT_POOL_NAME = _from(
    "Node pool name from azure.aks.list_agent_pools", "azure.aks.list_agent_pools"
)
K8S_VERSION = _str("Target version from azure.aks.get_upgrade_profile, e.g. 1.30.4")
REGISTRY_NAME = _from(
    "Registry name from azure.container_registry.list", "azure.container_registry.list"
)
REVISION_NAME = _from(
    "Revision name from azure.container_apps.list_revisions",
    "azure.container_apps.list_revisions",
)
JOB_NAME = _from(
    "Job name from azure.container_apps.list_jobs", "azure.container_apps.list_jobs"
)
SQL_DATABASE = _from(
    "Database name from azure.sql.list_databases", "azure.sql.list_databases"
)
COSMOS_ACCOUNT = _from(
    "Cosmos DB account name from azure.cosmos_db.list_accounts",
    "azure.cosmos_db.list_accounts",
)
REDIS_CACHE = _from("Cache name from azure.redis.list", "azure.redis.list")
FIREWALL_RULE_PROPS = {
    "rule_name": _str(
        "Rule name, unique on the server; letters, digits and _ are safe"
    ),
    "start_ip_address": _str("First IPv4 address allowed, e.g. 203.0.113.10"),
    "end_ip_address": _str("Last IPv4 address allowed; same as start for one IP"),
}
EVENT_HUBS_NAMESPACE = _from(
    "Namespace name from azure.event_hubs.list_namespaces",
    "azure.event_hubs.list_namespaces",
)
EVENT_HUB_NAME = _from(
    "Event hub name from azure.event_hubs.list_hubs", "azure.event_hubs.list_hubs"
)
SERVICE_BUS_NAMESPACE = _from(
    "Namespace name from azure.service_bus.list_namespaces",
    "azure.service_bus.list_namespaces",
)
SB_QUEUE_NAME = _from(
    "Queue name from azure.service_bus.list_queues", "azure.service_bus.list_queues"
)
SB_TOPIC_NAME = _from(
    "Topic name from azure.service_bus.list_topics", "azure.service_bus.list_topics"
)
ISO_DURATION = _str("ISO 8601 duration, e.g. PT1M or P14D")
SB_ENTITY_PROPS = {
    "max_size_mb": {
        "type": "integer",
        "minimum": 1024,
        "description": "Maximum size in megabytes, e.g. 1024",
    },
    "default_message_ttl": ISO_DURATION,
    "enable_partitioning": {
        "type": "boolean",
        "description": "Spread the entity across message brokers; set at create only",
    },
}
EVENT_GRID_SOURCE = _str(
    "ARM ID of the event source, e.g. a topic, storage account or subscription"
)

LOGIC_WORKFLOW = _from(
    "Workflow name from azure.logic_apps.list_workflows",
    "azure.logic_apps.list_workflows",
)
LOGIC_RUN = _from(
    "Run name from azure.logic_apps.list_runs", "azure.logic_apps.list_runs"
)
DATA_FACTORY = _from(
    "Factory name from azure.data_factory.list_factories",
    "azure.data_factory.list_factories",
)
ADF_PIPELINE = _from(
    "Pipeline name from azure.data_factory.list_pipelines",
    "azure.data_factory.list_pipelines",
)
ADF_RUN_ID = _str("Run ID from azure.data_factory.create_pipeline_run or query_runs")
ADF_TRIGGER = _from(
    "Trigger name from azure.data_factory.list_triggers",
    "azure.data_factory.list_triggers",
)
APIM_SERVICE = _from(
    "API Management service name from azure.api_management.list_services",
    "azure.api_management.list_services",
)
APIM_API = _from(
    "API ID from azure.api_management.list_apis", "azure.api_management.list_apis"
)

AUTOMATION_ACCOUNT = _from(
    "Automation account name from azure.automation.list_accounts",
    "azure.automation.list_accounts",
)
AUTOMATION_JOB = _from(
    "Job name from azure.automation.list_jobs", "azure.automation.list_jobs"
)
RECOVERY_VAULT = _from(
    "Recovery Services vault name from azure.backup.list_vaults",
    "azure.backup.list_vaults",
)
PROTECTED_ITEM_ID = _from(
    "Protected item ID from azure.backup.list_protected_items",
    "azure.backup.list_protected_items",
)
CDN_PROFILE = _from(
    "CDN or Front Door profile name from azure.cdn.list_profiles",
    "azure.cdn.list_profiles",
)
CONTENT_PATHS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Paths to purge, e.g. /images/* or /index.html; /* purges all",
}
SYNAPSE_WORKSPACE = _from(
    "Synapse workspace name from azure.synapse.list_workspaces",
    "azure.synapse.list_workspaces",
)
SQL_POOL = _from(
    "Dedicated SQL pool name from azure.synapse.list_sql_pools",
    "azure.synapse.list_sql_pools",
)

ACTION_GROUP_IDS = {
    **STRING_LIST,
    "description": "Action group IDs from azure.monitor.list_action_groups",
}
GUID_NAME = _str("GUID to use as an idempotency key; generated if omitted")
PERMISSION_LIST = {
    **STRING_LIST,
    "description": "Operation patterns, e.g. Microsoft.Compute/virtualMachines/read",
}

VNET_GATEWAY_NAME = _from(
    "Gateway name from azure.virtual_network_gateways.list",
    "azure.virtual_network_gateways.list",
)

APP_SERVICE_PLAN = _from(
    "Plan name from azure.app_service_plans.list", "azure.app_service_plans.list"
)


CAPABILITIES = [
    # --- Identity / Verify ---
    {
        "capability_id": "azure.get_tenant",
        "provider": "azure",
        "description": "List Azure AD tenants accessible to the authenticated token (GET /tenants) — used for credential verification",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Subscriptions ---
    {
        "capability_id": "azure.subscriptions.list",
        "provider": "azure",
        "description": "List all Azure subscriptions accessible to the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
        "scope_options": [
            {
                "scope": SCOPE_ARM_USER_IMPERSONATION,
                "label": "Manage Azure resources on your behalf (read/write enforced by Azure RBAC)",
                "capabilities": [
                    "azure.subscriptions.list",
                    "azure.resource_groups.list",
                    "azure.resource_groups.get",
                    "azure.virtual_machines.list",
                    "azure.virtual_machines.get",
                    "azure.virtual_machines.start",
                    "azure.virtual_machines.deallocate",
                    "azure.storage_accounts.list",
                    "azure.function_apps.list",
                    "azure.key_vault.list_vaults",
                    "azure.monitor.list_alerts",
                ],
                "default": True,
            },
        ],
    },
    # --- Resource Groups ---
    {
        "capability_id": "azure.resource_groups.list",
        "provider": "azure",
        "description": "List resource groups in a subscription",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "filter": {
                    "type": "string",
                    "description": "OData filter expression (e.g. tagName eq 'env')",
                },
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum number of results",
                },
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.resource_groups.get",
        "provider": "azure",
        "description": "Get details of a specific resource group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "name": {"type": "string", "description": "Resource group name"},
            },
            "required": ["subscription_id", "name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Virtual Machines ---
    {
        "capability_id": "azure.virtual_machines.list",
        "provider": "azure",
        "description": "List virtual machines in a subscription or resource group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "resource_group": {
                    "type": "string",
                    "description": "Resource group name (omit to list across subscription)",
                },
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.virtual_machines.get",
        "provider": "azure",
        "description": "Get details of a specific virtual machine including instance view",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "resource_group": {
                    "type": "string",
                    "description": "Resource group name",
                },
                "vm_name": {"type": "string", "description": "Virtual machine name"},
            },
            "required": ["subscription_id", "resource_group", "vm_name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.virtual_machines.start",
        "provider": "azure",
        "description": "Start a virtual machine",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "resource_group": {
                    "type": "string",
                    "description": "Resource group name",
                },
                "vm_name": {"type": "string", "description": "Virtual machine name"},
            },
            "required": ["subscription_id", "resource_group", "vm_name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.virtual_machines.deallocate",
        "provider": "azure",
        "description": "Deallocate (stop and release compute resources) a virtual machine",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "resource_group": {
                    "type": "string",
                    "description": "Resource group name",
                },
                "vm_name": {"type": "string", "description": "Virtual machine name"},
            },
            "required": ["subscription_id", "resource_group", "vm_name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Storage Accounts ---
    {
        "capability_id": "azure.storage_accounts.list",
        "provider": "azure",
        "description": "List storage accounts in a subscription or resource group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "resource_group": {
                    "type": "string",
                    "description": "Resource group name (omit to list across subscription)",
                },
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Function Apps ---
    {
        "capability_id": "azure.function_apps.list",
        "provider": "azure",
        "description": "List Azure Function apps in a subscription or resource group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "resource_group": {
                    "type": "string",
                    "description": "Resource group name (omit to list across subscription)",
                },
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Key Vault ---
    {
        "capability_id": "azure.key_vault.list_vaults",
        "provider": "azure",
        "description": "List key vaults in a subscription or resource group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "resource_group": {
                    "type": "string",
                    "description": "Resource group name (omit to list across subscription)",
                },
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Maximum number of results",
                },
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Monitor Alerts ---
    {
        "capability_id": "azure.monitor.list_alerts",
        "provider": "azure",
        "description": "List Azure Monitor alerts in a subscription with optional filtering",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Azure subscription ID",
                },
                "severity": {
                    "type": "string",
                    "enum": ["Sev0", "Sev1", "Sev2", "Sev3", "Sev4"],
                    "description": "Filter by alert severity",
                },
                "alert_state": {
                    "type": "string",
                    "enum": ["New", "Acknowledged", "Closed"],
                    "description": "Filter by alert state",
                },
                "monitor_condition": {
                    "type": "string",
                    "enum": ["Fired", "Resolved"],
                    "description": "Filter by monitor condition",
                },
                "time_range": {
                    "type": "string",
                    "enum": ["1h", "1d", "7d", "30d"],
                    "description": "Filter by time range",
                },
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Resources (generic) ---
    {
        "capability_id": "azure.resources.list",
        "provider": "azure",
        "description": "List all resources in a subscription or resource group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "filter": {"type": "string", "description": "OData filter"},
                "top": {"type": "integer", "minimum": 1, "maximum": 1000},
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Virtual Machines (destructive lifecycle) ---
    {
        "capability_id": "azure.virtual_machines.restart",
        "provider": "azure",
        "description": "Restart a virtual machine. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "vm_name": {
                    "type": "string",
                    "x-enum-from": "azure.virtual_machines.list",
                },
            },
            "required": ["subscription_id", "resource_group", "vm_name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.virtual_machines.power_off",
        "provider": "azure",
        "description": "Power off a virtual machine (compute billing retained). Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "vm_name": {
                    "type": "string",
                    "x-enum-from": "azure.virtual_machines.list",
                },
            },
            "required": ["subscription_id", "resource_group", "vm_name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Storage Accounts (extra) ---
    {
        "capability_id": "azure.storage_accounts.list_keys",
        "provider": "azure",
        "description": "List access keys for a storage account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "account_name": {"type": "string"},
            },
            "required": ["subscription_id", "resource_group", "account_name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.storage.list_containers",
        "provider": "azure",
        "description": "List blob containers in a storage account (ARM)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "account_name": {"type": "string"},
                "max_page_size": {"type": "integer", "minimum": 1, "maximum": 100},
            },
            "required": ["subscription_id", "resource_group", "account_name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Function Apps (destructive) ---
    {
        "capability_id": "azure.function_apps.restart",
        "provider": "azure",
        "description": "Restart a Function App. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "name": {
                    "type": "string",
                    "x-enum-from": "azure.function_apps.list",
                },
            },
            "required": ["subscription_id", "resource_group", "name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Web Apps (App Service) ---
    {
        "capability_id": "azure.web_apps.list",
        "provider": "azure",
        "description": "List App Service web apps in a subscription or resource group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.web_apps.start",
        "provider": "azure",
        "description": "Start an App Service web app. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "name": {"type": "string", "x-enum-from": "azure.web_apps.list"},
            },
            "required": ["subscription_id", "resource_group", "name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.web_apps.stop",
        "provider": "azure",
        "description": "Stop an App Service web app. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "name": {"type": "string", "x-enum-from": "azure.web_apps.list"},
            },
            "required": ["subscription_id", "resource_group", "name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.web_apps.restart",
        "provider": "azure",
        "description": "Restart an App Service web app. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "resource_group": {"type": "string"},
                "name": {"type": "string", "x-enum-from": "azure.web_apps.list"},
            },
            "required": ["subscription_id", "resource_group", "name"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Key Vault (data plane) ---
    {
        "capability_id": "azure.key_vault.list_secrets",
        "provider": "azure",
        "description": "List secret names in a Key Vault (no values)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_uri": {
                    "type": "string",
                    "description": "Key Vault URI, e.g. https://my-vault.vault.azure.net",
                },
                "maxresults": {"type": "integer", "minimum": 1, "maximum": 25},
            },
            "required": ["vault_uri"],
        },
        "required_scopes": [SCOPE_KEYVAULT_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.key_vault.get_secret",
        "provider": "azure",
        "description": "Read a secret value from a Key Vault",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_uri": {"type": "string"},
                "secret_name": {
                    "type": "string",
                    "x-enum-from": "azure.key_vault.list_secrets",
                },
                "version": {"type": "string"},
            },
            "required": ["vault_uri", "secret_name"],
        },
        "required_scopes": [SCOPE_KEYVAULT_USER_IMPERSONATION],
    },
    # --- Monitor (extras) ---
    {
        "capability_id": "azure.monitor.list_metrics",
        "provider": "azure",
        "description": "Query metric values for a resource",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_uri": {
                    "type": "string",
                    "description": "Full ARM resource URI",
                },
                "metricnames": {"type": "string"},
                "timespan": {"type": "string"},
                "interval": {"type": "string"},
                "aggregation": {"type": "string"},
            },
            "required": ["resource_uri", "metricnames"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.monitor.list_activity_log",
        "provider": "azure",
        "description": "List subscription-level activity log entries",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {"type": "string"},
                "filter": {"type": "string", "description": "OData filter"},
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- RBAC ---
    {
        "capability_id": "azure.rbac.list_role_assignments",
        "provider": "azure",
        "description": "List RBAC role assignments at a scope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "string",
                    "description": "ARM scope (e.g. /subscriptions/{id})",
                },
                "filter": {"type": "string"},
            },
            "required": ["scope"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.rbac.create_role_assignment",
        "provider": "azure",
        "description": "Grant a role to a principal at a scope. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {"type": "string"},
                "role_definition_id": {"type": "string"},
                "principal_id": {"type": "string"},
            },
            "required": [
                "scope",
                "role_definition_id",
                "principal_id",
            ],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    {
        "capability_id": "azure.rbac.delete_role_assignment",
        "provider": "azure",
        "description": "Revoke a role assignment by full ID. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_assignment_id": {
                    "type": "string",
                    "description": "Full ARM ID of the role assignment to delete",
                    "x-enum-from": "azure.rbac.list_role_assignments",
                },
            },
            "required": ["role_assignment_id"],
        },
        "required_scopes": [SCOPE_ARM_USER_IMPERSONATION],
    },
    # --- Resource Manager core ---
    _cap(
        "azure.subscriptions.get",
        "Get one subscription, including state, spending limit and quota type",
        {"subscription_id": SUBSCRIPTION_ID},
        ["subscription_id"],
    ),
    _cap(
        "azure.subscriptions.list_locations",
        "List Azure regions available to a subscription",
        {"subscription_id": SUBSCRIPTION_ID},
        ["subscription_id"],
    ),
    _cap(
        "azure.resource_groups.create",
        "Create a resource group, or update its location and tags if it exists",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "name": _str(
                "New group name, 1 to 90 letters, digits, _ - . ( ); no trailing period"
            ),
            "location": LOCATION,
            "tags": TAGS,
        },
        ["subscription_id", "name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.resource_groups.update_tags",
        "Replace the tags on a resource group",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "name": RESOURCE_GROUP,
            "tags": TAGS,
        },
        ["subscription_id", "name", "tags"],
        destructive=True,
    ),
    _cap(
        "azure.resource_groups.delete",
        "Delete a resource group and every resource inside it",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "name": RESOURCE_GROUP,
            "force_deletion_types": _str(
                "Resource types to force delete, e.g. Microsoft.Compute/virtualMachines",
                enum=[
                    "Microsoft.Compute/virtualMachines",
                    "Microsoft.Compute/virtualMachineScaleSets",
                    "Microsoft.Compute/virtualMachines,"
                    "Microsoft.Compute/virtualMachineScaleSets",
                ],
            ),
        },
        ["subscription_id", "name"],
        destructive=True,
    ),
    _cap(
        "azure.resources.get",
        "Get any resource by its full ARM ID",
        {
            "resource_id": _from(
                "Full ARM resource ID from azure.resources.list", "azure.resources.list"
            ),
            "api_version": _str(
                "API version for the resource type, from azure.providers.get",
                pattern=r"^\d{4}-\d{2}-\d{2}(-preview)?$",
            ),
        },
        ["resource_id", "api_version"],
    ),
    _cap(
        "azure.resource_graph.list_resources",
        "Find resources across subscriptions with Azure Resource Graph",
        {
            "subscription_ids": {
                **STRING_LIST,
                "description": "Subscription IDs from azure.subscriptions.list; omit for all",
            },
            "resource_type": _str(
                "Resource type to match, e.g. Microsoft.Compute/virtualMachines"
            ),
            "resource_group": _str("Resource group name to match, any case"),
            "location": _str("Region to match, e.g. eastus"),
            "name_contains": _str("Text the resource name must contain, any case"),
            "tag_name": _str("Only resources with this tag set"),
            "tag_value": _str("Value tag_name must have, any case; needs tag_name"),
            "top": TOP,
            "skip_token": _str("skip_token from the previous page of results"),
        },
    ),
    _cap(
        "azure.tags.get",
        "Get the tags at a subscription, resource group or resource scope",
        {"scope": ARM_SCOPE},
        ["scope"],
    ),
    _cap(
        "azure.tags.update",
        "Merge, replace or delete tags at a subscription, resource group or resource",
        {
            "scope": ARM_SCOPE,
            "tags": TAGS,
            "operation": _str(
                "Merge adds tags, Replace overwrites all, Delete removes the listed keys",
                enum=["Merge", "Replace", "Delete"],
                default="Merge",
            ),
        },
        ["scope", "tags"],
        destructive=True,
    ),
    _cap(
        "azure.providers.list",
        "List resource providers and their registration state for a subscription",
        {"subscription_id": SUBSCRIPTION_ID},
        ["subscription_id"],
    ),
    _cap(
        "azure.providers.get",
        "Get a resource provider with its resource types, regions and API versions",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "namespace": _str("Provider namespace, e.g. Microsoft.Compute"),
        },
        ["subscription_id", "namespace"],
    ),
    _cap(
        "azure.providers.register",
        "Register a resource provider namespace on a subscription",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "namespace": _str("Provider namespace, e.g. Microsoft.ContainerService"),
        },
        ["subscription_id", "namespace"],
        destructive=True,
    ),
    _cap(
        "azure.providers.unregister",
        "Unregister a resource provider namespace from a subscription",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "namespace": _str("Provider namespace from azure.providers.list"),
        },
        ["subscription_id", "namespace"],
        destructive=True,
    ),
    _cap(
        "azure.deployments.list",
        "List ARM template deployments in a resource group",
        {**SUB_RG, "filter": FILTER, "top": TOP},
        ["subscription_id", "resource_group"],
    ),
    _cap(
        "azure.deployments.get",
        "Get an ARM deployment with its outputs and created resources",
        {
            **SUB_RG,
            "deployment_name": _from(
                "Deployment name from azure.deployments.list", "azure.deployments.list"
            ),
        },
        ["subscription_id", "resource_group", "deployment_name"],
    ),
    _cap(
        "azure.deployments.create",
        "Deploy an ARM template to a resource group",
        {
            **SUB_RG,
            "deployment_name": _str(
                "Deployment name, 1 to 64 letters, digits, _ - . ( ); reuse replaces it"
            ),
            "template": {
                "type": "object",
                "description": "ARM template JSON; use this or template_uri",
            },
            "template_uri": _str("HTTPS URL of an ARM template; use this or template"),
            "parameters": {
                "type": "object",
                "description": "Template parameters as {name: {value: ...}}",
            },
            "mode": _str(
                "Incremental keeps other resources, Complete deletes resources not in it",
                enum=["Incremental", "Complete"],
                default="Incremental",
            ),
        },
        ["subscription_id", "resource_group", "deployment_name"],
        destructive=True,
    ),
    _cap(
        "azure.deployments.validate",
        "Check whether an ARM template would deploy, without deploying it",
        {
            **SUB_RG,
            "deployment_name": _str(
                "Deployment name to check, 1 to 64 letters, digits, _ - . ( )"
            ),
            "template": {
                "type": "object",
                "description": "ARM template JSON; use this or template_uri",
            },
            "template_uri": _str("HTTPS URL of an ARM template; use this or template"),
            "parameters": {
                "type": "object",
                "description": "Template parameters as {name: {value: ...}}",
            },
            "mode": _str(
                "Deployment mode to validate",
                enum=["Incremental", "Complete"],
                default="Incremental",
            ),
        },
        ["subscription_id", "resource_group", "deployment_name"],
    ),
    _cap(
        "azure.deployments.cancel",
        "Cancel a running ARM deployment",
        {
            **SUB_RG,
            "deployment_name": _from(
                "Deployment name from azure.deployments.list", "azure.deployments.list"
            ),
        },
        ["subscription_id", "resource_group", "deployment_name"],
        destructive=True,
    ),
    _cap(
        "azure.deployments.delete",
        "Delete a deployment record from history; deployed resources are kept",
        {
            **SUB_RG,
            "deployment_name": _from(
                "Deployment name from azure.deployments.list", "azure.deployments.list"
            ),
        },
        ["subscription_id", "resource_group", "deployment_name"],
        destructive=True,
    ),
    _cap(
        "azure.deployments.list_operations",
        "List the per-resource operations of an ARM deployment",
        {
            **SUB_RG,
            "deployment_name": _from(
                "Deployment name from azure.deployments.list", "azure.deployments.list"
            ),
        },
        ["subscription_id", "resource_group", "deployment_name"],
    ),
    _cap(
        "azure.locks.list",
        "List management locks in a subscription or resource group",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.locks.create",
        "Create or update a delete or read-only lock on a subscription or resource group",
        {
            **SUB_RG_OPTIONAL,
            "lock_name": _str("New lock name, 1 to 90 characters, unique at the scope"),
            "level": _str(
                "CanNotDelete blocks deletes, ReadOnly blocks all changes",
                enum=["CanNotDelete", "ReadOnly"],
            ),
            "notes": _str("Why the lock exists"),
        },
        ["subscription_id", "lock_name", "level"],
        destructive=True,
    ),
    _cap(
        "azure.locks.delete",
        "Remove a management lock",
        {
            **SUB_RG_OPTIONAL,
            "lock_name": _from("Lock name from azure.locks.list", "azure.locks.list"),
        },
        ["subscription_id", "lock_name"],
        destructive=True,
    ),
    _cap(
        "azure.policy.list_assignments",
        "List Azure Policy assignments for a subscription or resource group",
        {**SUB_RG_OPTIONAL, "filter": FILTER},
        ["subscription_id"],
    ),
    _cap(
        "azure.policy.list_definitions",
        "List Azure Policy definitions available to a subscription",
        {"subscription_id": SUBSCRIPTION_ID, "filter": FILTER, "top": TOP},
        ["subscription_id"],
    ),
    _cap(
        "azure.policy.list_states",
        "List latest policy compliance states for resources",
        {
            **SUB_RG_OPTIONAL,
            "filter": _str("OData filter, e.g. complianceState eq 'NonCompliant'"),
            "top": TOP,
        },
        ["subscription_id"],
    ),
    _cap("azure.management_groups.list", "List management groups in the tenant"),
    _cap(
        "azure.management_groups.get",
        "Get a management group and optionally its direct children",
        {
            "group_id": _from(
                "Management group name from azure.management_groups.list",
                "azure.management_groups.list",
            ),
            "expand_children": {
                "type": "boolean",
                "description": "Include child groups and subscriptions",
            },
        },
        ["group_id"],
    ),
    _cap(
        "azure.rbac.list_role_definitions",
        "List built-in and custom role definitions at a scope",
        {
            "scope": ARM_SCOPE,
            "filter": _str(
                "OData filter, e.g. roleName eq 'Reader' or type eq 'CustomRole'"
            ),
        },
        ["scope"],
    ),
    _cap(
        "azure.rbac.get_role_definition",
        "Get a role definition with its allowed actions",
        {
            "role_definition_id": _from(
                "Full role definition ID from azure.rbac.list_role_definitions",
                "azure.rbac.list_role_definitions",
            )
        },
        ["role_definition_id"],
    ),
    # --- Compute ---
    _cap(
        "azure.virtual_machines.delete",
        "Delete a virtual machine; attached disks and NICs follow their delete options",
        {
            **SUB_RG,
            "vm_name": VM_NAME,
            "force_deletion": {
                "type": "boolean",
                "description": "Skip graceful shutdown and force the delete",
            },
        },
        ["subscription_id", "resource_group", "vm_name"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.update_tags",
        "Replace the tags on a virtual machine",
        {**SUB_RG, "vm_name": VM_NAME, "tags": TAGS},
        ["subscription_id", "resource_group", "vm_name", "tags"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.resize",
        "Change a virtual machine size; a running VM restarts",
        {
            **SUB_RG,
            "vm_name": VM_NAME,
            "vm_size": _str(
                "Target size from azure.virtual_machines.list_available_sizes, e.g. Standard_D2s_v5"
            ),
        },
        ["subscription_id", "resource_group", "vm_name", "vm_size"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.redeploy",
        "Move a virtual machine to a new host node and power it back on",
        {**SUB_RG, "vm_name": VM_NAME},
        ["subscription_id", "resource_group", "vm_name"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.get_instance_view",
        "Get the runtime state of a virtual machine, including power state",
        {**SUB_RG, "vm_name": VM_NAME},
        ["subscription_id", "resource_group", "vm_name"],
    ),
    _cap(
        "azure.virtual_machines.list_available_sizes",
        "List sizes an existing virtual machine can be resized to",
        {**SUB_RG, "vm_name": VM_NAME},
        ["subscription_id", "resource_group", "vm_name"],
    ),
    _cap(
        "azure.compute.list_vm_sizes",
        "List virtual machine sizes offered in a region",
        {"subscription_id": SUBSCRIPTION_ID, "location": LOCATION},
        ["subscription_id", "location"],
    ),
    _cap(
        "azure.compute.list_usage",
        "List compute quota usage and limits for a region",
        {"subscription_id": SUBSCRIPTION_ID, "location": LOCATION},
        ["subscription_id", "location"],
    ),
    _cap(
        "azure.compute.list_skus",
        "List compute SKUs with regions and restrictions for a subscription",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "location": LOCATION,
            "resource_type": _str(
                "Only return this SKU type, e.g. virtualMachines or disks"
            ),
        },
        ["subscription_id"],
    ),
    _cap(
        "azure.vm_scale_sets.list",
        "List virtual machine scale sets in a subscription or resource group",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.vm_scale_sets.get",
        "Get a virtual machine scale set with its SKU and capacity",
        {**SUB_RG, "scale_set_name": SCALE_SET_NAME},
        ["subscription_id", "resource_group", "scale_set_name"],
    ),
    _cap(
        "azure.vm_scale_sets.list_instances",
        "List the VM instances in a scale set",
        {**SUB_RG, "scale_set_name": SCALE_SET_NAME},
        ["subscription_id", "resource_group", "scale_set_name"],
    ),
    _cap(
        "azure.vm_scale_sets.start",
        "Start all or selected instances in a scale set",
        {**SUB_RG, "scale_set_name": SCALE_SET_NAME, "instance_ids": INSTANCE_IDS},
        ["subscription_id", "resource_group", "scale_set_name"],
        destructive=True,
    ),
    _cap(
        "azure.vm_scale_sets.power_off",
        "Power off all or selected instances in a scale set; compute is still billed",
        {**SUB_RG, "scale_set_name": SCALE_SET_NAME, "instance_ids": INSTANCE_IDS},
        ["subscription_id", "resource_group", "scale_set_name"],
        destructive=True,
    ),
    _cap(
        "azure.vm_scale_sets.restart",
        "Restart all or selected instances in a scale set",
        {**SUB_RG, "scale_set_name": SCALE_SET_NAME, "instance_ids": INSTANCE_IDS},
        ["subscription_id", "resource_group", "scale_set_name"],
        destructive=True,
    ),
    _cap(
        "azure.vm_scale_sets.deallocate",
        "Deallocate all or selected instances in a scale set",
        {**SUB_RG, "scale_set_name": SCALE_SET_NAME, "instance_ids": INSTANCE_IDS},
        ["subscription_id", "resource_group", "scale_set_name"],
        destructive=True,
    ),
    _cap(
        "azure.vm_scale_sets.scale",
        "Set the instance count of a scale set",
        {
            **SUB_RG,
            "scale_set_name": SCALE_SET_NAME,
            "capacity": {
                "type": "integer",
                "minimum": 0,
                "description": "Number of instances the scale set should run",
            },
        },
        ["subscription_id", "resource_group", "scale_set_name", "capacity"],
        destructive=True,
    ),
    _cap(
        "azure.vm_scale_sets.delete",
        "Delete a virtual machine scale set and its instances",
        {
            **SUB_RG,
            "scale_set_name": SCALE_SET_NAME,
            "force_deletion": {
                "type": "boolean",
                "description": "Skip graceful shutdown and force the delete",
            },
        },
        ["subscription_id", "resource_group", "scale_set_name"],
        destructive=True,
    ),
    _cap(
        "azure.disks.list",
        "List managed disks in a subscription or resource group",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.disks.get",
        "Get a managed disk with its size, SKU and attachment",
        {**SUB_RG, "disk_name": DISK_NAME},
        ["subscription_id", "resource_group", "disk_name"],
    ),
    _cap(
        "azure.disks.update",
        "Grow a managed disk, change its SKU or replace its tags",
        {
            **SUB_RG,
            "disk_name": DISK_NAME,
            "disk_size_gb": {
                "type": "integer",
                "minimum": 1,
                "description": "New size in GiB; disks can only grow",
            },
            "sku": _str(
                "Disk SKU name",
                enum=[
                    "Standard_LRS",
                    "Premium_LRS",
                    "StandardSSD_LRS",
                    "UltraSSD_LRS",
                    "Premium_ZRS",
                    "StandardSSD_ZRS",
                    "PremiumV2_LRS",
                ],
            ),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "disk_name"],
        destructive=True,
    ),
    _cap(
        "azure.disks.delete",
        "Delete an unattached managed disk",
        {**SUB_RG, "disk_name": DISK_NAME},
        ["subscription_id", "resource_group", "disk_name"],
        destructive=True,
    ),
    _cap(
        "azure.snapshots.list",
        "List disk snapshots in a subscription or resource group",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.snapshots.create",
        "Snapshot a managed disk",
        {
            **SUB_RG,
            "snapshot_name": _str("New snapshot name, 1 to 80 letters, digits, _ . -"),
            "source_disk_id": _str("Full ARM ID of the disk, from azure.disks.list"),
            "location": LOCATION,
            "incremental": {
                "type": "boolean",
                "default": True,
                "description": "Store only changes since the last snapshot",
            },
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "snapshot_name",
            "source_disk_id",
            "location",
        ],
        destructive=True,
    ),
    _cap(
        "azure.snapshots.delete",
        "Delete a disk snapshot",
        {
            **SUB_RG,
            "snapshot_name": _from(
                "Snapshot name from azure.snapshots.list", "azure.snapshots.list"
            ),
        },
        ["subscription_id", "resource_group", "snapshot_name"],
        destructive=True,
    ),
    _cap(
        "azure.images.list",
        "List custom VM images in a subscription or resource group",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.availability_sets.list",
        "List availability sets in a subscription or resource group",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    # --- Network ---
    _cap(
        "azure.virtual_networks.list",
        "List virtual networks with address space and subnet names",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.virtual_networks.get",
        "Get a virtual network with its subnets",
        {**SUB_RG, "vnet_name": VNET_NAME},
        ["subscription_id", "resource_group", "vnet_name"],
    ),
    _cap(
        "azure.subnets.list",
        "List subnets in a virtual network",
        {**SUB_RG, "vnet_name": VNET_NAME},
        ["subscription_id", "resource_group", "vnet_name"],
    ),
    _cap(
        "azure.network_security_groups.list",
        "List network security groups with rule counts",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.network_security_groups.get",
        "Get a network security group with its custom and default rules",
        {**SUB_RG, "nsg_name": NSG_NAME},
        ["subscription_id", "resource_group", "nsg_name"],
    ),
    _cap(
        "azure.network_security_groups.create_rule",
        "Create or replace a security rule in a network security group",
        {
            **SUB_RG,
            "nsg_name": NSG_NAME,
            "rule_name": _str(
                "Rule name, 1 to 80 letters, digits, _ . -, unique in the NSG"
            ),
            "priority": {
                "type": "integer",
                "minimum": 100,
                "maximum": 4096,
                "description": "Rule priority; lower numbers are evaluated first",
            },
            "direction": _str(
                "Inbound matches traffic entering the subnet or NIC, Outbound leaving it",
                enum=["Inbound", "Outbound"],
            ),
            "access": _str("Allow or deny matching traffic", enum=["Allow", "Deny"]),
            "protocol": _str(
                "Protocol to match; * matches all",
                enum=["Tcp", "Udp", "Icmp", "Esp", "Ah", "*"],
            ),
            "source_address_prefixes": {
                **STRING_LIST,
                "description": "Source CIDRs or service tags; defaults to *",
            },
            "source_port_ranges": {
                **STRING_LIST,
                "description": "Source ports or ranges like 1000-2000; defaults to *",
            },
            "destination_address_prefixes": {
                **STRING_LIST,
                "description": "Destination CIDRs or service tags; defaults to *",
            },
            "destination_port_ranges": {
                **STRING_LIST,
                "description": "Destination ports or ranges like 443; defaults to *",
            },
            "description": _str("Why the rule exists"),
        },
        [
            "subscription_id",
            "resource_group",
            "nsg_name",
            "rule_name",
            "priority",
            "direction",
            "access",
            "protocol",
        ],
        destructive=True,
    ),
    _cap(
        "azure.network_security_groups.delete_rule",
        "Delete a security rule from a network security group",
        {
            **SUB_RG,
            "nsg_name": NSG_NAME,
            "rule_name": _str("Rule name from azure.network_security_groups.get"),
        },
        ["subscription_id", "resource_group", "nsg_name", "rule_name"],
        destructive=True,
    ),
    _cap(
        "azure.public_ips.list",
        "List public IP addresses with their assignment",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.network_interfaces.list",
        "List network interfaces with private IPs and attached VMs",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.load_balancers.list",
        "List load balancers with frontends, backend pools and rules",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.route_tables.list",
        "List route tables and their routes",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.dns.list_zones",
        "List Azure DNS zones with their name servers",
        {**SUB_RG_OPTIONAL, "top": TOP},
        ["subscription_id"],
    ),
    _cap(
        "azure.dns.list_record_sets",
        "List record sets in an Azure DNS zone",
        {
            **SUB_RG,
            "zone_name": DNS_ZONE,
            "record_type": _str(
                "Only list this record type",
                enum=["A", "AAAA", "CNAME", "MX", "TXT", "PTR", "SRV", "CAA", "NS"],
            ),
            "top": TOP,
        },
        ["subscription_id", "resource_group", "zone_name"],
    ),
    _cap(
        "azure.dns.upsert_record_set",
        "Create or replace a record set in an Azure DNS zone",
        {
            **SUB_RG,
            "zone_name": DNS_ZONE,
            "record_type": _str(
                "Kind of records in the set; a CNAME set holds one value",
                enum=["A", "AAAA", "CNAME", "MX", "TXT", "PTR", "SRV"],
            ),
            "record_name": _str("Relative record name; use @ for the zone apex"),
            "values": {
                **STRING_LIST,
                "description": "Values; MX as '10 mail.x.com', SRV as '10 5 443 host.x.com'",
            },
            "ttl": {
                "type": "integer",
                "minimum": 1,
                "default": 3600,
                "description": "Time to live in seconds",
            },
        },
        [
            "subscription_id",
            "resource_group",
            "zone_name",
            "record_type",
            "record_name",
            "values",
        ],
        destructive=True,
    ),
    _cap(
        "azure.dns.delete_record_set",
        "Delete a record set from an Azure DNS zone",
        {
            **SUB_RG,
            "zone_name": DNS_ZONE,
            "record_type": _str(
                "Type of the record set to delete, as shown by azure.dns.list_record_sets",
                enum=["A", "AAAA", "CNAME", "MX", "TXT", "PTR", "SRV"],
            ),
            "record_name": _str("Relative record name from azure.dns.list_record_sets"),
        },
        [
            "subscription_id",
            "resource_group",
            "zone_name",
            "record_type",
            "record_name",
        ],
        destructive=True,
    ),
    _cap(
        "azure.private_dns.list_zones",
        "List private DNS zones",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    # --- Storage ---
    _cap(
        "azure.storage_accounts.get",
        "Get a storage account with its security settings and endpoints",
        {**SUB_RG, "account_name": STORAGE_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.storage_accounts.create",
        "Create a storage account with HTTPS only and TLS 1.2",
        {
            **SUB_RG,
            "account_name": _str(
                "Globally unique name, 3 to 24 lowercase letters and digits",
                pattern="^[a-z0-9]{3,24}$",
            ),
            "location": LOCATION,
            "sku": _str(
                "Replication SKU",
                enum=[
                    "Standard_LRS",
                    "Standard_GRS",
                    "Standard_RAGRS",
                    "Standard_ZRS",
                    "Standard_GZRS",
                    "Standard_RAGZRS",
                    "Premium_LRS",
                    "Premium_ZRS",
                ],
                default="Standard_LRS",
            ),
            "kind": _str(
                "Account kind",
                enum=["StorageV2", "BlobStorage", "BlockBlobStorage", "FileStorage"],
                default="StorageV2",
            ),
            "access_tier": _str(
                "Default blob access tier", enum=["Hot", "Cool", "Cold"]
            ),
            "allow_blob_public_access": {
                "type": "boolean",
                "default": False,
                "description": "Allow containers to be made public",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "account_name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.storage_accounts.delete",
        "Delete a storage account and all data in it",
        {**SUB_RG, "account_name": STORAGE_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage_accounts.regenerate_key",
        "Rotate a storage account access key; clients using it stop working",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "key_name": _str("Key to rotate", enum=["key1", "key2"]),
        },
        ["subscription_id", "resource_group", "account_name", "key_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage_accounts.check_name",
        "Check whether a storage account name is available",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "name": _str("Storage account name to check"),
        },
        ["subscription_id", "name"],
    ),
    _cap(
        "azure.storage.create_container",
        "Create a blob container in a storage account",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "container_name": _str(
                "Container name, 3 to 63 lowercase letters, digits, dashes"
            ),
            "public_access": _str(
                "Anonymous read access level",
                enum=["None", "Blob", "Container"],
                default="None",
            ),
            "metadata": TAGS,
        },
        ["subscription_id", "resource_group", "account_name", "container_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.delete_container",
        "Delete a blob container and every blob in it",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "container_name": _from(
                "Container name from azure.storage.list_containers",
                "azure.storage.list_containers",
            ),
        },
        ["subscription_id", "resource_group", "account_name", "container_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.list_file_shares",
        "List Azure Files shares in a storage account",
        {**SUB_RG, "account_name": STORAGE_ACCOUNT, "max_page_size": MAX_PAGE_SIZE},
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.storage.list_queues",
        "List queues in a storage account",
        {**SUB_RG, "account_name": STORAGE_ACCOUNT, "max_page_size": MAX_PAGE_SIZE},
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.storage.list_tables",
        "List tables in a storage account",
        {**SUB_RG, "account_name": STORAGE_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
    ),
    # --- App Service ---
    _cap(
        "azure.web_apps.get",
        "Get an App Service web app with its state, host names and plan",
        {**SUB_RG, "name": WEB_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.web_apps.get_config",
        "Get the runtime configuration of a web app, such as stack and TLS settings",
        {**SUB_RG, "name": WEB_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.web_apps.list_app_settings",
        "List app setting names for a web or function app; values are not returned",
        {**SUB_RG, "name": WEB_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.web_apps.update_app_settings",
        "Set or remove app settings on a web or function app; the app restarts",
        {
            **SUB_RG,
            "name": WEB_APP_NAME,
            "set": {
                **TAGS,
                "description": "Settings to add or overwrite, as name/value pairs",
            },
            "remove": {
                **STRING_LIST,
                "description": "Setting names from azure.web_apps.list_app_settings to remove",
            },
        },
        ["subscription_id", "resource_group", "name"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.list_slots",
        "List deployment slots of a web app",
        {**SUB_RG, "name": WEB_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.web_apps.swap_slot",
        "Swap a deployment slot into production or another slot",
        {
            **SUB_RG,
            "name": WEB_APP_NAME,
            "slot": _from(
                "Source slot name from azure.web_apps.list_slots",
                "azure.web_apps.list_slots",
            ),
            "target_slot": _str("Slot to swap with; defaults to production"),
            "preserve_vnet": {
                "type": "boolean",
                "default": True,
                "description": "Keep each slot's virtual network integration",
            },
        },
        ["subscription_id", "resource_group", "name", "slot"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.list_deployments",
        "List code deployments of a web or function app",
        {**SUB_RG, "name": WEB_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.app_service_plans.list",
        "List App Service plans with SKU and site count",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.function_apps.get",
        "Get a function app with its state, host names and plan",
        {**SUB_RG, "name": FUNCTION_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.function_apps.start",
        "Start a stopped function app",
        {**SUB_RG, "name": FUNCTION_APP_NAME},
        ["subscription_id", "resource_group", "name"],
        destructive=True,
    ),
    _cap(
        "azure.function_apps.stop",
        "Stop a function app; triggers stop firing",
        {**SUB_RG, "name": FUNCTION_APP_NAME},
        ["subscription_id", "resource_group", "name"],
        destructive=True,
    ),
    _cap(
        "azure.function_apps.list_functions",
        "List the functions in a function app with their trigger types",
        {**SUB_RG, "name": FUNCTION_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.function_apps.sync_triggers",
        "Resync a function app's triggers with the scale controller",
        {**SUB_RG, "name": FUNCTION_APP_NAME},
        ["subscription_id", "resource_group", "name"],
        destructive=True,
    ),
    # --- Key Vault ---
    _cap(
        "azure.key_vault.get_vault",
        "Get a key vault with its URI, SKU and protection settings",
        {
            **SUB_RG,
            "vault_name": _from(
                "Vault name from azure.key_vault.list_vaults",
                "azure.key_vault.list_vaults",
            ),
        },
        ["subscription_id", "resource_group", "vault_name"],
    ),
    _cap(
        "azure.key_vault.list_deleted_vaults",
        "List soft-deleted key vaults in a subscription",
        {"subscription_id": SUBSCRIPTION_ID},
        ["subscription_id"],
    ),
    _cap(
        "azure.key_vault.set_secret",
        "Create a secret or add a new version of it",
        {
            "vault_uri": VAULT_URI,
            "secret_name": _str("Secret name, letters, digits and dashes"),
            "value": _str("Secret value to store"),
            **SECRET_ATTRIBUTES,
        },
        ["vault_uri", "secret_name", "value"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.update_secret",
        "Change a secret version's enabled flag, dates, content type or tags",
        {
            "vault_uri": VAULT_URI,
            "secret_name": SECRET_NAME,
            "version": _from(
                "Secret version from azure.key_vault.list_secret_versions",
                "azure.key_vault.list_secret_versions",
            ),
            **SECRET_ATTRIBUTES,
        },
        ["vault_uri", "secret_name", "version"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.delete_secret",
        "Delete a secret; it stays recoverable if soft delete is on",
        {"vault_uri": VAULT_URI, "secret_name": SECRET_NAME},
        ["vault_uri", "secret_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.list_secret_versions",
        "List versions of a secret (no values)",
        {
            "vault_uri": VAULT_URI,
            "secret_name": SECRET_NAME,
            "maxresults": KV_MAXRESULTS,
        },
        ["vault_uri", "secret_name"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.list_deleted_secrets",
        "List soft-deleted secrets in a key vault",
        {"vault_uri": VAULT_URI, "maxresults": KV_MAXRESULTS},
        ["vault_uri"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.recover_deleted_secret",
        "Restore a soft-deleted secret",
        {
            "vault_uri": VAULT_URI,
            "secret_name": _from(
                "Deleted secret name from azure.key_vault.list_deleted_secrets",
                "azure.key_vault.list_deleted_secrets",
            ),
        },
        ["vault_uri", "secret_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.purge_deleted_secret",
        "Permanently erase a soft-deleted secret; this cannot be undone",
        {
            "vault_uri": VAULT_URI,
            "secret_name": _from(
                "Deleted secret name from azure.key_vault.list_deleted_secrets",
                "azure.key_vault.list_deleted_secrets",
            ),
        },
        ["vault_uri", "secret_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.list_keys",
        "List cryptographic keys in a key vault",
        {"vault_uri": VAULT_URI, "maxresults": KV_MAXRESULTS},
        ["vault_uri"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.get_key",
        "Get a key's type, allowed operations and public key",
        {
            "vault_uri": VAULT_URI,
            "key_name": _from(
                "Key name from azure.key_vault.list_keys", "azure.key_vault.list_keys"
            ),
            "version": _str("Key version; omit for the latest"),
        },
        ["vault_uri", "key_name"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.list_certificates",
        "List certificates in a key vault with thumbprints and expiry",
        {"vault_uri": VAULT_URI, "maxresults": KV_MAXRESULTS},
        ["vault_uri"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.get_certificate",
        "Get a certificate with its public DER bytes, subject and issuer",
        {
            "vault_uri": VAULT_URI,
            "certificate_name": _from(
                "Certificate name from azure.key_vault.list_certificates",
                "azure.key_vault.list_certificates",
            ),
            "version": _str("Certificate version; omit for the latest"),
        },
        ["vault_uri", "certificate_name"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    # --- Monitor ---
    _cap(
        "azure.monitor.get_alert",
        "Get one fired Azure Monitor alert",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "alert_id": _from(
                "Alert name (GUID) from azure.monitor.list_alerts",
                "azure.monitor.list_alerts",
            ),
        },
        ["subscription_id", "alert_id"],
    ),
    _cap(
        "azure.monitor.change_alert_state",
        "Acknowledge, close or reopen a fired Azure Monitor alert",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "alert_id": _from(
                "Alert name (GUID) from azure.monitor.list_alerts",
                "azure.monitor.list_alerts",
            ),
            "new_state": _str("State to set", enum=["New", "Acknowledged", "Closed"]),
            "comment": _str("Note recorded in the alert history"),
        },
        ["subscription_id", "alert_id", "new_state"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.list_metric_definitions",
        "List the metrics a resource emits, with units and dimensions",
        {
            "resource_uri": RESOURCE_URI,
            "metricnamespace": _str(
                "Metric namespace, e.g. Microsoft.Compute/virtualMachines"
            ),
        },
        ["resource_uri"],
    ),
    _cap(
        "azure.monitor.list_action_groups",
        "List Azure Monitor action groups with receiver counts",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.monitor.list_metric_alert_rules",
        "List metric alert rules",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.monitor.list_log_alert_rules",
        "List log search alert rules",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.monitor.list_activity_log_alert_rules",
        "List activity log alert rules",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.monitor.list_diagnostic_settings",
        "List where a resource sends its logs and metrics",
        {"resource_uri": RESOURCE_URI},
        ["resource_uri"],
    ),
    _cap(
        "azure.log_analytics.list_workspaces",
        "List Log Analytics workspaces with retention and daily cap",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    # --- Cost Management ---
    _cap(
        "azure.cost.query",
        "Get actual or amortized cost totals for a scope, optionally grouped",
        COST_QUERY_PROPS,
        ["scope"],
    ),
    _cap(
        "azure.cost.forecast",
        "Forecast cost for a scope over a date range",
        {
            **COST_QUERY_PROPS,
            "timeframe": _str("Forecasts only support a Custom range", enum=["Custom"]),
            "from_date": _str("First day to forecast, e.g. 2026-11-01"),
            "to_date": _str("Last day to forecast, e.g. 2026-11-30"),
            "granularity": _str("Row grain", enum=["Daily", "Monthly"]),
            "include_actual_cost": {
                "type": "boolean",
                "description": "Also return actual cost rows for past dates",
            },
        },
        ["scope", "from_date", "to_date"],
    ),
    _cap(
        "azure.cost.list_budgets",
        "List budgets with current and forecast spend",
        {"scope": COST_SCOPE},
        ["scope"],
    ),
    _cap(
        "azure.cost.get_budget",
        "Get a budget with current and forecast spend",
        {
            "scope": COST_SCOPE,
            "budget_name": _from(
                "Budget name from azure.cost.list_budgets", "azure.cost.list_budgets"
            ),
        },
        ["scope", "budget_name"],
    ),
    _cap(
        "azure.cost.create_budget",
        "Create or replace a cost budget with email alerts",
        {
            "scope": COST_SCOPE,
            "budget_name": _str(
                "Budget name, 1 to 63 letters, digits, _ -, unique in the scope"
            ),
            "amount": {
                "type": "number",
                "exclusiveMinimum": 0,
                "description": "Budget amount in the billing currency",
            },
            "time_grain": _str(
                "Reset period",
                enum=["Monthly", "Quarterly", "Annually"],
                default="Monthly",
            ),
            "start_date": _str(
                "First day of the budget, first of a month, e.g. 2026-11-01"
            ),
            "end_date": _str("Last day of the budget; defaults to ten years out"),
            "contact_emails": {
                **STRING_LIST,
                "description": "Email addresses that get alerts",
            },
            "thresholds": {
                "type": "array",
                "items": {"type": "number"},
                "description": "Percent of budget that triggers an alert; defaults to 80 and 100",
            },
        },
        ["scope", "budget_name", "amount", "start_date"],
        destructive=True,
    ),
    _cap(
        "azure.cost.delete_budget",
        "Delete a cost budget",
        {
            "scope": COST_SCOPE,
            "budget_name": _from(
                "Budget name from azure.cost.list_budgets", "azure.cost.list_budgets"
            ),
        },
        ["scope", "budget_name"],
        destructive=True,
    ),
    # --- Containers ---
    _cap(
        "azure.aks.list_clusters",
        "List AKS clusters with version and power state",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.aks.get_cluster",
        "Get an AKS cluster with its node pools",
        {**SUB_RG, "cluster_name": AKS_CLUSTER},
        ["subscription_id", "resource_group", "cluster_name"],
    ),
    _cap(
        "azure.aks.start_cluster",
        "Start a stopped AKS cluster",
        {**SUB_RG, "cluster_name": AKS_CLUSTER},
        ["subscription_id", "resource_group", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "azure.aks.stop_cluster",
        "Stop an AKS cluster; workloads go down until it is started",
        {**SUB_RG, "cluster_name": AKS_CLUSTER},
        ["subscription_id", "resource_group", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "azure.aks.list_agent_pools",
        "List node pools in an AKS cluster",
        {**SUB_RG, "cluster_name": AKS_CLUSTER},
        ["subscription_id", "resource_group", "cluster_name"],
    ),
    _cap(
        "azure.aks.scale_agent_pool",
        "Set the node count of an AKS node pool that does not use autoscaling",
        {
            **SUB_RG,
            "cluster_name": AKS_CLUSTER,
            "pool_name": _from(
                "Node pool name from azure.aks.list_agent_pools",
                "azure.aks.list_agent_pools",
            ),
            "count": {
                "type": "integer",
                "minimum": 0,
                "description": "Number of nodes the pool should run",
            },
        },
        ["subscription_id", "resource_group", "cluster_name", "pool_name", "count"],
        destructive=True,
    ),
    _cap(
        "azure.aks.get_upgrade_profile",
        "List Kubernetes versions an AKS cluster and its pools can upgrade to",
        {**SUB_RG, "cluster_name": AKS_CLUSTER},
        ["subscription_id", "resource_group", "cluster_name"],
    ),
    _cap(
        "azure.container_instances.list",
        "List container instance groups with images and IPs",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.container_instances.get",
        "Get a container group with per-container state and restart counts",
        {**SUB_RG, "group_name": CONTAINER_GROUP},
        ["subscription_id", "resource_group", "group_name"],
    ),
    _cap(
        "azure.container_instances.start",
        "Start a stopped container group",
        {**SUB_RG, "group_name": CONTAINER_GROUP},
        ["subscription_id", "resource_group", "group_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_instances.stop",
        "Stop all containers in a container group",
        {**SUB_RG, "group_name": CONTAINER_GROUP},
        ["subscription_id", "resource_group", "group_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_instances.restart",
        "Restart all containers in a container group",
        {**SUB_RG, "group_name": CONTAINER_GROUP},
        ["subscription_id", "resource_group", "group_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_instances.delete",
        "Delete a container group",
        {**SUB_RG, "group_name": CONTAINER_GROUP},
        ["subscription_id", "resource_group", "group_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_instances.get_logs",
        "Get recent log output from a container in a container group",
        {
            **SUB_RG,
            "group_name": CONTAINER_GROUP,
            "container_name": _str("Container name from azure.container_instances.get"),
            "tail": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10000,
                "description": "Number of lines from the end of the log",
            },
            "timestamps": {
                "type": "boolean",
                "description": "Prefix each line with a timestamp",
            },
        },
        ["subscription_id", "resource_group", "group_name", "container_name"],
    ),
    _cap(
        "azure.container_registry.list",
        "List container registries with login server and SKU",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.container_apps.list",
        "List Container Apps with ingress FQDN and latest revision",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.container_apps.get",
        "Get a Container App with its scale settings and images",
        {**SUB_RG, "app_name": CONTAINER_APP},
        ["subscription_id", "resource_group", "app_name"],
    ),
    _cap(
        "azure.container_apps.start",
        "Start a stopped Container App",
        {**SUB_RG, "app_name": CONTAINER_APP},
        ["subscription_id", "resource_group", "app_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_apps.stop",
        "Stop a Container App; all replicas shut down",
        {**SUB_RG, "app_name": CONTAINER_APP},
        ["subscription_id", "resource_group", "app_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_apps.list_revisions",
        "List revisions of a Container App with traffic split and health",
        {**SUB_RG, "app_name": CONTAINER_APP},
        ["subscription_id", "resource_group", "app_name"],
    ),
    _cap(
        "azure.container_apps.list_environments",
        "List Container Apps environments",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    # --- Databases ---
    _cap(
        "azure.sql.list_servers",
        "List Azure SQL logical servers",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.sql.list_databases",
        "List databases on an Azure SQL server with SKU and status",
        {**SUB_RG, "server_name": SQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.sql.get_database",
        "Get an Azure SQL database with its SKU, size and status",
        {
            **SUB_RG,
            "server_name": SQL_SERVER,
            "database_name": _from(
                "Database name from azure.sql.list_databases",
                "azure.sql.list_databases",
            ),
        },
        ["subscription_id", "resource_group", "server_name", "database_name"],
    ),
    _cap(
        "azure.sql.list_firewall_rules",
        "List IP firewall rules on an Azure SQL server",
        {**SUB_RG, "server_name": SQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.sql.create_firewall_rule",
        "Create or replace an IPv4 firewall rule on an Azure SQL server",
        {
            **SUB_RG,
            "server_name": SQL_SERVER,
            "rule_name": _str("Rule name, up to 128 characters, unique on the server"),
            "start_ip_address": _str("First IPv4 address allowed, e.g. 203.0.113.10"),
            "end_ip_address": _str(
                "Last IPv4 address allowed; same as start for one IP"
            ),
        },
        [
            "subscription_id",
            "resource_group",
            "server_name",
            "rule_name",
            "start_ip_address",
            "end_ip_address",
        ],
        destructive=True,
    ),
    _cap(
        "azure.sql.delete_firewall_rule",
        "Delete a firewall rule from an Azure SQL server",
        {
            **SUB_RG,
            "server_name": SQL_SERVER,
            "rule_name": _from(
                "Rule name from azure.sql.list_firewall_rules",
                "azure.sql.list_firewall_rules",
            ),
        },
        ["subscription_id", "resource_group", "server_name", "rule_name"],
        destructive=True,
    ),
    _cap(
        "azure.cosmos_db.list_accounts",
        "List Cosmos DB accounts with endpoints, regions and consistency",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.postgresql.list_servers",
        "List Azure Database for PostgreSQL flexible servers",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.postgresql.start_server",
        "Start a stopped PostgreSQL flexible server",
        {**SUB_RG, "server_name": POSTGRES_SERVER},
        ["subscription_id", "resource_group", "server_name"],
        destructive=True,
    ),
    _cap(
        "azure.postgresql.stop_server",
        "Stop a PostgreSQL flexible server; Azure restarts it after seven days",
        {**SUB_RG, "server_name": POSTGRES_SERVER},
        ["subscription_id", "resource_group", "server_name"],
        destructive=True,
    ),
    _cap(
        "azure.postgresql.restart_server",
        "Restart a PostgreSQL flexible server",
        {**SUB_RG, "server_name": POSTGRES_SERVER},
        ["subscription_id", "resource_group", "server_name"],
        destructive=True,
    ),
    _cap(
        "azure.mysql.list_servers",
        "List Azure Database for MySQL flexible servers",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.mysql.start_server",
        "Start a stopped MySQL flexible server",
        {**SUB_RG, "server_name": MYSQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
        destructive=True,
    ),
    _cap(
        "azure.mysql.stop_server",
        "Stop a MySQL flexible server; Azure restarts it after 30 days",
        {**SUB_RG, "server_name": MYSQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
        destructive=True,
    ),
    _cap(
        "azure.mysql.restart_server",
        "Restart a MySQL flexible server",
        {**SUB_RG, "server_name": MYSQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
        destructive=True,
    ),
    _cap(
        "azure.redis.list",
        "List Azure Cache for Redis instances with host, ports and SKU",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    # --- Advisor, health and security ---
    _cap(
        "azure.advisor.list_recommendations",
        "List Azure Advisor recommendations, including cost savings",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "category": _str(
                "Only return this category",
                enum=[
                    "Cost",
                    "HighAvailability",
                    "OperationalExcellence",
                    "Performance",
                    "Security",
                ],
            ),
            "top": TOP,
        },
        ["subscription_id"],
    ),
    _cap(
        "azure.resource_health.list_statuses",
        "List current availability of resources in a subscription or resource group",
        {**SUB_RG_OPTIONAL, "filter": FILTER},
        ["subscription_id"],
    ),
    _cap(
        "azure.resource_health.get_status",
        "Get the current availability of one resource",
        {"resource_uri": RESOURCE_URI},
        ["resource_uri"],
    ),
    _cap(
        "azure.service_health.list_events",
        "List Azure service issues, maintenance and advisories for a subscription",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "filter": _str("OData filter, e.g. eventType eq 'ServiceIssue'"),
            "query_start_time": _str("Only events after this date, e.g. 10/01/2026"),
        },
        ["subscription_id"],
    ),
    _cap(
        "azure.security.list_alerts",
        "List Microsoft Defender for Cloud security alerts",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.security.list_secure_scores",
        "List Defender for Cloud secure scores for a subscription",
        {"subscription_id": SUBSCRIPTION_ID},
        ["subscription_id"],
    ),
    _cap(
        "azure.security.list_assessments",
        "List Defender for Cloud security assessments at a scope",
        {"scope": ARM_SCOPE},
        ["scope"],
    ),
    # --- Resource Manager (moves, templates, policy, identities) ---
    _cap(
        "azure.resources.move",
        "Move resources to another resource group or subscription",
        {
            **SUB_RG,
            "resource_ids": RESOURCE_IDS,
            "target_resource_group_id": _str(
                "Target resource group ID, e.g. /subscriptions/{id}/resourceGroups/{name}"
            ),
        },
        [
            "subscription_id",
            "resource_group",
            "resource_ids",
            "target_resource_group_id",
        ],
        destructive=True,
    ),
    _cap(
        "azure.resources.validate_move",
        "Check whether resources can be moved without moving them",
        {
            **SUB_RG,
            "resource_ids": RESOURCE_IDS,
            "target_resource_group_id": _str(
                "Target resource group ID, e.g. /subscriptions/{id}/resourceGroups/{name}"
            ),
        },
        [
            "subscription_id",
            "resource_group",
            "resource_ids",
            "target_resource_group_id",
        ],
    ),
    _cap(
        "azure.resource_groups.export_template",
        "Export an ARM template that describes a resource group",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "name": RESOURCE_GROUP,
            "resource_ids": {
                **RESOURCE_IDS,
                "description": "Only export these resource IDs; omit for all",
            },
            "include_parameter_defaults": {
                "type": "boolean",
                "description": "Give template parameters their current values as defaults",
            },
            "include_comments": {
                "type": "boolean",
                "description": "Add comments explaining export problems",
            },
            "skip_resource_name_parameterization": {
                "type": "boolean",
                "description": "Keep resource names literal instead of parameters",
            },
        },
        ["subscription_id", "name"],
    ),
    _cap(
        "azure.policy.get_assignment",
        "Get a policy assignment with its parameters and enforcement mode",
        {
            "scope": POLICY_SCOPE,
            "assignment_name": _from(
                "Assignment name from azure.policy.list_assignments",
                "azure.policy.list_assignments",
            ),
        },
        ["scope", "assignment_name"],
    ),
    _cap(
        "azure.policy.create_assignment",
        "Assign a policy or initiative at a scope",
        {
            "scope": POLICY_SCOPE,
            "assignment_name": _str(
                "Assignment name, up to 64 characters, unique at the scope"
            ),
            "policy_definition_id": _from(
                "Policy or initiative ID from azure.policy.list_definitions",
                "azure.policy.list_definitions",
            ),
            "display_name": _str("Name shown in the portal"),
            "description": _str("Why the policy is assigned"),
            "parameters": {
                "type": "object",
                "description": "Policy parameter values keyed by parameter name",
            },
            "enforcement_mode": _str(
                "DoNotEnforce audits without blocking",
                enum=["Default", "DoNotEnforce"],
                default="Default",
            ),
            "not_scopes": {
                **STRING_LIST,
                "description": "Scopes excluded from the assignment",
            },
            "assign_identity": {
                "type": "boolean",
                "description": "Give the assignment a managed identity for remediation",
            },
            "location": {
                **LOCATION,
                "description": "Region for the managed identity; needed with assign_identity",
            },
        },
        ["scope", "assignment_name", "policy_definition_id"],
        destructive=True,
    ),
    _cap(
        "azure.policy.delete_assignment",
        "Remove a policy assignment",
        {
            "scope": POLICY_SCOPE,
            "assignment_name": _from(
                "Assignment name from azure.policy.list_assignments",
                "azure.policy.list_assignments",
            ),
        },
        ["scope", "assignment_name"],
        destructive=True,
    ),
    _cap(
        "azure.policy.get_definition",
        "Get a policy definition with its rule and parameters",
        {
            "definition_id": _from(
                "Policy definition ID from azure.policy.list_definitions",
                "azure.policy.list_definitions",
            )
        },
        ["definition_id"],
    ),
    _cap(
        "azure.policy.list_set_definitions",
        "List policy initiatives (policy set definitions)",
        {"subscription_id": SUBSCRIPTION_ID, "filter": FILTER},
        ["subscription_id"],
    ),
    _cap(
        "azure.policy.list_exemptions",
        "List policy exemptions at a scope",
        {"scope": ARM_SCOPE, "filter": _str("OData filter, e.g. atScope()")},
        ["scope"],
    ),
    _cap(
        "azure.policy.trigger_evaluation",
        "Start an on-demand policy compliance scan",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
        destructive=True,
    ),
    _cap(
        "azure.policy.summarize_states",
        "Summarize non-compliant resources and policies per assignment",
        {**SUB_RG_OPTIONAL, "filter": FILTER},
        ["subscription_id"],
    ),
    _cap(
        "azure.management_groups.list_subscriptions",
        "List subscriptions directly under a management group",
        {
            "group_id": _from(
                "Management group name from azure.management_groups.list",
                "azure.management_groups.list",
            )
        },
        ["group_id"],
    ),
    _cap(
        "azure.managed_identities.list",
        "List user-assigned managed identities",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.managed_identities.get",
        "Get a user-assigned managed identity with its client and principal IDs",
        {**SUB_RG, "identity_name": IDENTITY_NAME},
        ["subscription_id", "resource_group", "identity_name"],
    ),
    _cap(
        "azure.managed_identities.create",
        "Create or update a user-assigned managed identity",
        {
            **SUB_RG,
            "identity_name": _str(
                "Identity name, 3 to 128 letters, digits, - _, starting with a letter or digit"
            ),
            "location": LOCATION,
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "identity_name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.managed_identities.delete",
        "Delete a user-assigned managed identity",
        {**SUB_RG, "identity_name": IDENTITY_NAME},
        ["subscription_id", "resource_group", "identity_name"],
        destructive=True,
    ),
    _cap(
        "azure.managed_identities.list_federated_credentials",
        "List federated credentials that let external tokens act as an identity",
        {**SUB_RG, "identity_name": IDENTITY_NAME},
        ["subscription_id", "resource_group", "identity_name"],
    ),
    _cap(
        "azure.managed_identities.create_federated_credential",
        "Trust an external OIDC issuer and subject for a managed identity",
        {
            **SUB_RG,
            "identity_name": IDENTITY_NAME,
            "credential_name": _str(
                "Credential name, 3 to 120 letters, digits, - _, unique on the identity"
            ),
            "issuer": _str(
                "OIDC issuer URL, e.g. https://token.actions.githubusercontent.com"
            ),
            "subject": _str("Token subject, e.g. repo:org/repo:ref:refs/heads/main"),
            "audiences": {
                **STRING_LIST,
                "description": "Accepted audiences; defaults to api://AzureADTokenExchange",
            },
        },
        [
            "subscription_id",
            "resource_group",
            "identity_name",
            "credential_name",
            "issuer",
            "subject",
        ],
        destructive=True,
    ),
    _cap(
        "azure.managed_identities.delete_federated_credential",
        "Remove a federated credential from a managed identity",
        {
            **SUB_RG,
            "identity_name": IDENTITY_NAME,
            "credential_name": _from(
                "Credential name from azure.managed_identities.list_federated_credentials",
                "azure.managed_identities.list_federated_credentials",
            ),
        },
        ["subscription_id", "resource_group", "identity_name", "credential_name"],
        destructive=True,
    ),
    # --- Compute (create, run commands, galleries, placement) ---
    _cap(
        "azure.virtual_machines.create",
        "Create a virtual machine from a marketplace or gallery image",
        {
            **SUB_RG,
            "vm_name": _str("VM name, up to 15 characters on Windows or 64 on Linux"),
            "location": LOCATION,
            "vm_size": _from(
                "VM size from azure.compute.list_vm_sizes, e.g. Standard_B2s",
                "azure.compute.list_vm_sizes",
            ),
            "network_interface_id": _from(
                "Full ARM ID of the NIC from azure.network_interfaces.list",
                "azure.network_interfaces.list",
            ),
            "image_publisher": _str("Marketplace image publisher, e.g. Canonical"),
            "image_offer": _str("Marketplace image offer, e.g. ubuntu-24_04-lts"),
            "image_sku": _str("Marketplace image SKU, e.g. server"),
            "image_version": _str("Marketplace image version; defaults to latest"),
            "image_id": _str(
                "Image ID from azure.images.list or azure.galleries.list_image_versions"
            ),
            "admin_username": _str("Administrator user name for the OS"),
            "ssh_public_key": _str("OpenSSH public key for Linux; disables passwords"),
            "admin_password": _str("Administrator password, used when no SSH key"),
            "computer_name": _str("Host name inside the OS; defaults to the VM name"),
            "os_disk_type": _str(
                "OS disk storage type",
                enum=["Standard_LRS", "StandardSSD_LRS", "Premium_LRS"],
                default="StandardSSD_LRS",
            ),
            "os_disk_size_gb": {
                "type": "integer",
                "minimum": 1,
                "description": "OS disk size in GiB; defaults to the image size",
            },
            "zone": _str("Availability zone, e.g. 1"),
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "vm_name",
            "location",
            "vm_size",
            "network_interface_id",
            "admin_username",
        ],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.generalize",
        "Mark a deallocated, sysprepped VM as generalized so it can be captured",
        {**SUB_RG, "vm_name": VM_NAME},
        ["subscription_id", "resource_group", "vm_name"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.reimage",
        "Reimage a VM's ephemeral OS disk back to its image",
        {
            **SUB_RG,
            "vm_name": VM_NAME,
            "temp_disk": {
                "type": "boolean",
                "description": "Also reimage the temporary disk",
            },
        },
        ["subscription_id", "resource_group", "vm_name"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.reapply",
        "Reapply a VM's last known good state to clear a failed state",
        {**SUB_RG, "vm_name": VM_NAME},
        ["subscription_id", "resource_group", "vm_name"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.list_run_commands",
        "List managed run commands on a VM",
        {**SUB_RG, "vm_name": VM_NAME},
        ["subscription_id", "resource_group", "vm_name"],
    ),
    _cap(
        "azure.virtual_machines.create_run_command",
        "Run a script on a VM as a managed run command",
        {
            **SUB_RG,
            "vm_name": VM_NAME,
            "command_name": _str(
                "Run command name, unique on the VM; an existing name is replaced"
            ),
            "location": {**LOCATION, "description": "Region of the VM, e.g. eastus"},
            "script": _str("Shell or PowerShell script to run inside the VM"),
            "command_id": _str(
                "Built-in command instead of a script, e.g. RunShellScript"
            ),
            "parameters": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "Script parameters as name/value pairs",
            },
            "timeout_in_seconds": {
                "type": "integer",
                "minimum": 1,
                "maximum": 5400,
                "description": "Stop the script after this many seconds",
            },
            "run_as_user": _str("OS user to run as; defaults to root or SYSTEM"),
        },
        ["subscription_id", "resource_group", "vm_name", "command_name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_machines.get_run_command",
        "Get a run command's state, exit code and output",
        {**SUB_RG, "vm_name": VM_NAME, "command_name": RUN_COMMAND_NAME},
        ["subscription_id", "resource_group", "vm_name", "command_name"],
    ),
    _cap(
        "azure.virtual_machines.delete_run_command",
        "Delete a run command from a VM",
        {**SUB_RG, "vm_name": VM_NAME, "command_name": RUN_COMMAND_NAME},
        ["subscription_id", "resource_group", "vm_name", "command_name"],
        destructive=True,
    ),
    _cap(
        "azure.vm_scale_sets.reimage",
        "Reimage all or selected instances in a scale set",
        {**SUB_RG, "scale_set_name": SCALE_SET_NAME, "instance_ids": INSTANCE_IDS},
        ["subscription_id", "resource_group", "scale_set_name"],
        destructive=True,
    ),
    _cap(
        "azure.vm_scale_sets.delete_instances",
        "Delete selected instances from a scale set",
        {
            **SUB_RG,
            "scale_set_name": SCALE_SET_NAME,
            "instance_ids": {
                **INSTANCE_IDS,
                "description": "Instance IDs from azure.vm_scale_sets.list_instances",
            },
        },
        ["subscription_id", "resource_group", "scale_set_name", "instance_ids"],
        destructive=True,
    ),
    _cap(
        "azure.vm_scale_sets.upgrade_instances",
        "Upgrade selected instances to the scale set's latest model",
        {
            **SUB_RG,
            "scale_set_name": SCALE_SET_NAME,
            "instance_ids": {
                **INSTANCE_IDS,
                "description": "Instance IDs from azure.vm_scale_sets.list_instances",
            },
        },
        ["subscription_id", "resource_group", "scale_set_name", "instance_ids"],
        destructive=True,
    ),
    _cap(
        "azure.disks.create",
        "Create an empty managed disk or copy one from a disk or snapshot",
        {
            **SUB_RG,
            "disk_name": _str("New disk name, 1 to 80 letters, digits, _ . -"),
            "location": LOCATION,
            "disk_size_gb": {
                "type": "integer",
                "minimum": 1,
                "description": "Size in GiB; required for an empty disk",
            },
            "sku": _str(
                "Disk storage type",
                enum=[
                    "Standard_LRS",
                    "StandardSSD_LRS",
                    "Premium_LRS",
                    "PremiumV2_LRS",
                    "UltraSSD_LRS",
                    "StandardSSD_ZRS",
                    "Premium_ZRS",
                ],
                default="StandardSSD_LRS",
            ),
            "source_resource_id": _str(
                "Disk or snapshot ID to copy, from azure.disks.list or azure.snapshots.list"
            ),
            "zone": _str("Availability zone, e.g. 1"),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "disk_name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.galleries.list",
        "List Azure Compute Galleries",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.galleries.list_images",
        "List image definitions in a compute gallery",
        {**SUB_RG, "gallery_name": GALLERY_NAME},
        ["subscription_id", "resource_group", "gallery_name"],
    ),
    _cap(
        "azure.galleries.list_image_versions",
        "List versions of a gallery image with replication regions",
        {
            **SUB_RG,
            "gallery_name": GALLERY_NAME,
            "image_name": _from(
                "Image definition name from azure.galleries.list_images",
                "azure.galleries.list_images",
            ),
        },
        ["subscription_id", "resource_group", "gallery_name", "image_name"],
    ),
    _cap(
        "azure.dedicated_host_groups.list",
        "List dedicated host groups and their hosts",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.proximity_placement_groups.list",
        "List proximity placement groups and their members",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.ssh_public_keys.list",
        "List SSH public key resources stored in Azure",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    # --- Network (writes, gateways, private DNS) ---
    _cap(
        "azure.virtual_networks.create",
        "Create a virtual network; fails if the name is already used",
        {
            **SUB_RG,
            "vnet_name": _str("New network name, 2 to 64 letters, digits, _ . -"),
            "location": LOCATION,
            "address_prefixes": {
                **STRING_LIST,
                "description": "Address space CIDRs, e.g. 10.0.0.0/16",
            },
            "dns_servers": {
                **STRING_LIST,
                "description": "Custom DNS server IPs; omit for Azure DNS",
            },
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "vnet_name",
            "location",
            "address_prefixes",
        ],
        destructive=True,
    ),
    _cap(
        "azure.virtual_networks.delete",
        "Delete a virtual network; it must have no connected resources",
        {**SUB_RG, "vnet_name": VNET_NAME},
        ["subscription_id", "resource_group", "vnet_name"],
        destructive=True,
    ),
    _cap(
        "azure.subnets.get",
        "Get a subnet with its service endpoints, delegations and usage",
        {**SUB_RG, "vnet_name": VNET_NAME, "subnet_name": SUBNET_NAME},
        ["subscription_id", "resource_group", "vnet_name", "subnet_name"],
    ),
    _cap(
        "azure.subnets.create",
        "Create a subnet, or update one and keep the settings you leave out",
        {
            **SUB_RG,
            "vnet_name": VNET_NAME,
            "subnet_name": _str(
                "Subnet name, 1 to 80 letters, digits, _ . -, unique in the network"
            ),
            "address_prefix": _str(
                "Subnet CIDR inside the address space, e.g. 10.0.1.0/24"
            ),
            "network_security_group_id": _str(
                "NSG ID to attach, from azure.network_security_groups.list"
            ),
            "route_table_id": _str(
                "Route table ID to attach, from azure.route_tables.list"
            ),
            "nat_gateway_id": _str(
                "NAT gateway ID to attach, from azure.nat_gateways.list"
            ),
            "service_endpoints": {
                **STRING_LIST,
                "description": "Service endpoints, e.g. Microsoft.Storage",
            },
            "delegation": _str(
                "Service to delegate to, e.g. Microsoft.Web/serverFarms"
            ),
            "private_endpoint_network_policies": _str(
                "Whether NSGs and routes apply to private endpoints",
                enum=["Disabled", "Enabled", "NetworkSecurityGroupEnabled"],
            ),
        },
        [
            "subscription_id",
            "resource_group",
            "vnet_name",
            "subnet_name",
            "address_prefix",
        ],
        destructive=True,
    ),
    _cap(
        "azure.subnets.delete",
        "Delete a subnet; it must have no connected resources",
        {**SUB_RG, "vnet_name": VNET_NAME, "subnet_name": SUBNET_NAME},
        ["subscription_id", "resource_group", "vnet_name", "subnet_name"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_networks.list_peerings",
        "List peerings of a virtual network with their state",
        {**SUB_RG, "vnet_name": VNET_NAME},
        ["subscription_id", "resource_group", "vnet_name"],
    ),
    _cap(
        "azure.virtual_networks.create_peering",
        "Peer a virtual network with another; the remote side needs its own peering",
        {
            **SUB_RG,
            "vnet_name": VNET_NAME,
            "peering_name": _str("Peering name, 1 to 80 letters, digits, _ . -"),
            "remote_vnet_id": _str(
                "Full ARM ID of the remote network, from azure.virtual_networks.list"
            ),
            "allow_virtual_network_access": {
                "type": "boolean",
                "default": True,
                "description": "Let the two networks reach each other",
            },
            "allow_forwarded_traffic": {
                "type": "boolean",
                "description": "Accept traffic forwarded from the remote network",
            },
            "allow_gateway_transit": {
                "type": "boolean",
                "description": "Let the remote network use this network's gateway",
            },
            "use_remote_gateways": {
                "type": "boolean",
                "description": "Use the remote network's gateway",
            },
        },
        [
            "subscription_id",
            "resource_group",
            "vnet_name",
            "peering_name",
            "remote_vnet_id",
        ],
        destructive=True,
    ),
    _cap(
        "azure.virtual_networks.delete_peering",
        "Remove a virtual network peering",
        {
            **SUB_RG,
            "vnet_name": VNET_NAME,
            "peering_name": _from(
                "Peering name from azure.virtual_networks.list_peerings",
                "azure.virtual_networks.list_peerings",
            ),
        },
        ["subscription_id", "resource_group", "vnet_name", "peering_name"],
        destructive=True,
    ),
    _cap(
        "azure.public_ips.create",
        "Create or update a static Standard SKU public IP address",
        {
            **SUB_RG,
            "ip_name": _str("New public IP name, 1 to 80 letters, digits, _ . -"),
            "location": LOCATION,
            "ip_version": _str(
                "Address family of the allocated address",
                enum=["IPv4", "IPv6"],
                default="IPv4",
            ),
            "tier": _str(
                "Regional or cross-region",
                enum=["Regional", "Global"],
                default="Regional",
            ),
            "dns_label": _str("DNS label giving <label>.<region>.cloudapp.azure.com"),
            "zones": {**STRING_LIST, "description": "Availability zones, e.g. 1, 2, 3"},
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "ip_name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.public_ips.delete",
        "Delete a public IP address; it must not be in use",
        {**SUB_RG, "ip_name": PUBLIC_IP_NAME},
        ["subscription_id", "resource_group", "ip_name"],
        destructive=True,
    ),
    _cap(
        "azure.network_interfaces.get",
        "Get a network interface with its IPs and attached VM",
        {**SUB_RG, "nic_name": NIC_NAME},
        ["subscription_id", "resource_group", "nic_name"],
    ),
    _cap(
        "azure.network_interfaces.create",
        "Create or replace a network interface in a subnet",
        {
            **SUB_RG,
            "nic_name": _str("New NIC name, 1 to 80 letters, digits, _ . -"),
            "location": LOCATION,
            "subnet_id": _str("Full ARM ID of the subnet, from azure.subnets.list"),
            "private_ip_address": _str("Static private IP; omit for dynamic"),
            "public_ip_id": _str("Public IP ID to attach, from azure.public_ips.list"),
            "network_security_group_id": _str(
                "NSG ID to attach, from azure.network_security_groups.list"
            ),
            "accelerated_networking": {
                "type": "boolean",
                "description": "Enable accelerated networking if the VM size supports it",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "nic_name", "location", "subnet_id"],
        destructive=True,
    ),
    _cap(
        "azure.network_interfaces.delete",
        "Delete a network interface that is not attached to a VM",
        {**SUB_RG, "nic_name": NIC_NAME},
        ["subscription_id", "resource_group", "nic_name"],
        destructive=True,
    ),
    _cap(
        "azure.network_security_groups.create",
        "Create an empty network security group; fails if the name is used",
        {
            **SUB_RG,
            "nsg_name": _str("New NSG name, 1 to 80 letters, digits, _ . -"),
            "location": LOCATION,
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "nsg_name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.network_security_groups.delete",
        "Delete a network security group",
        {**SUB_RG, "nsg_name": NSG_NAME},
        ["subscription_id", "resource_group", "nsg_name"],
        destructive=True,
    ),
    _cap(
        "azure.route_tables.create",
        "Create an empty route table; fails if the name is used",
        {
            **SUB_RG,
            "route_table_name": _str(
                "New route table name, 1 to 80 letters, digits, _ . -"
            ),
            "location": LOCATION,
            "disable_bgp_route_propagation": {
                "type": "boolean",
                "description": "Stop gateway routes from propagating to the subnets",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "route_table_name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.route_tables.delete",
        "Delete a route table",
        {**SUB_RG, "route_table_name": ROUTE_TABLE_NAME},
        ["subscription_id", "resource_group", "route_table_name"],
        destructive=True,
    ),
    _cap(
        "azure.route_tables.create_route",
        "Create or replace a route in a route table",
        {
            **SUB_RG,
            "route_table_name": ROUTE_TABLE_NAME,
            "route_name": _str(
                "Route name, 1 to 80 letters, digits, _ . -, unique in the table"
            ),
            "address_prefix": _str("Destination CIDR or service tag, e.g. 0.0.0.0/0"),
            "next_hop_type": _str(
                "Where matching traffic goes",
                enum=[
                    "VirtualNetworkGateway",
                    "VnetLocal",
                    "Internet",
                    "VirtualAppliance",
                    "None",
                ],
            ),
            "next_hop_ip_address": _str("Appliance IP; required for VirtualAppliance"),
        },
        [
            "subscription_id",
            "resource_group",
            "route_table_name",
            "route_name",
            "address_prefix",
            "next_hop_type",
        ],
        destructive=True,
    ),
    _cap(
        "azure.route_tables.delete_route",
        "Delete a route from a route table",
        {
            **SUB_RG,
            "route_table_name": ROUTE_TABLE_NAME,
            "route_name": _str("Route name from azure.route_tables.list"),
        },
        ["subscription_id", "resource_group", "route_table_name", "route_name"],
        destructive=True,
    ),
    _cap(
        "azure.load_balancers.get",
        "Get a load balancer with frontends, pools, rules and probes",
        {
            **SUB_RG,
            "lb_name": _from(
                "Load balancer name from azure.load_balancers.list",
                "azure.load_balancers.list",
            ),
        },
        ["subscription_id", "resource_group", "lb_name"],
    ),
    _cap(
        "azure.private_endpoints.list",
        "List private endpoints with their target services and status",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.application_gateways.list",
        "List application gateways with SKU, state and routing summary",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.application_gateways.start",
        "Start a stopped application gateway",
        {**SUB_RG, "gateway_name": APP_GATEWAY_NAME},
        ["subscription_id", "resource_group", "gateway_name"],
        destructive=True,
    ),
    _cap(
        "azure.application_gateways.stop",
        "Stop an application gateway; it stops serving traffic",
        {**SUB_RG, "gateway_name": APP_GATEWAY_NAME},
        ["subscription_id", "resource_group", "gateway_name"],
        destructive=True,
    ),
    _cap(
        "azure.firewalls.list",
        "List Azure Firewalls with tier, policy and IPs",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.nat_gateways.list",
        "List NAT gateways with their public IPs and subnets",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.bastion_hosts.list",
        "List Azure Bastion hosts",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.network_watchers.list",
        "List Network Watcher instances per region",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.dns.get_zone",
        "Get an Azure DNS zone with its name servers and record count",
        {**SUB_RG, "zone_name": DNS_ZONE},
        ["subscription_id", "resource_group", "zone_name"],
    ),
    _cap(
        "azure.dns.create_zone",
        "Create a public DNS zone; fails if it already exists",
        {
            **SUB_RG,
            "zone_name": _str("Domain name for the zone, e.g. example.com"),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "zone_name"],
        destructive=True,
    ),
    _cap(
        "azure.dns.delete_zone",
        "Delete a DNS zone and all of its records",
        {**SUB_RG, "zone_name": DNS_ZONE},
        ["subscription_id", "resource_group", "zone_name"],
        destructive=True,
    ),
    _cap(
        "azure.private_dns.create_zone",
        "Create a private DNS zone; fails if it already exists",
        {
            **SUB_RG,
            "zone_name": _str("Zone name, e.g. privatelink.blob.core.windows.net"),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "zone_name"],
        destructive=True,
    ),
    _cap(
        "azure.private_dns.delete_zone",
        "Delete a private DNS zone; remove its network links first",
        {**SUB_RG, "zone_name": PRIVATE_DNS_ZONE},
        ["subscription_id", "resource_group", "zone_name"],
        destructive=True,
    ),
    _cap(
        "azure.private_dns.list_record_sets",
        "List record sets in a private DNS zone",
        {
            **SUB_RG,
            "zone_name": PRIVATE_DNS_ZONE,
            "record_type": _str(
                "Only list this record type",
                enum=["A", "AAAA", "CNAME", "MX", "TXT", "PTR", "SRV", "SOA"],
            ),
            "top": TOP,
        },
        ["subscription_id", "resource_group", "zone_name"],
    ),
    _cap(
        "azure.private_dns.upsert_record_set",
        "Create or replace a record set in a private DNS zone",
        {
            **SUB_RG,
            "zone_name": PRIVATE_DNS_ZONE,
            "record_type": DNS_WRITABLE_TYPE,
            "record_name": _str("Relative record name; use @ for the zone apex"),
            "values": DNS_VALUES,
            "ttl": DNS_TTL,
        },
        [
            "subscription_id",
            "resource_group",
            "zone_name",
            "record_type",
            "record_name",
            "values",
        ],
        destructive=True,
    ),
    _cap(
        "azure.private_dns.delete_record_set",
        "Delete a record set from a private DNS zone",
        {
            **SUB_RG,
            "zone_name": PRIVATE_DNS_ZONE,
            "record_type": DNS_WRITABLE_TYPE,
            "record_name": _str(
                "Relative record name from azure.private_dns.list_record_sets"
            ),
        },
        [
            "subscription_id",
            "resource_group",
            "zone_name",
            "record_type",
            "record_name",
        ],
        destructive=True,
    ),
    _cap(
        "azure.private_dns.list_virtual_network_links",
        "List virtual networks linked to a private DNS zone",
        {**SUB_RG, "zone_name": PRIVATE_DNS_ZONE},
        ["subscription_id", "resource_group", "zone_name"],
    ),
    _cap(
        "azure.private_dns.create_virtual_network_link",
        "Link a virtual network to a private DNS zone",
        {
            **SUB_RG,
            "zone_name": PRIVATE_DNS_ZONE,
            "link_name": _str(
                "Link name, 1 to 80 letters, digits, _ . -, unique in the zone"
            ),
            "virtual_network_id": _str(
                "Full ARM ID of the network, from azure.virtual_networks.list"
            ),
            "registration_enabled": {
                "type": "boolean",
                "description": "Auto-register VM host names from the network",
            },
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "zone_name",
            "link_name",
            "virtual_network_id",
        ],
        destructive=True,
    ),
    _cap(
        "azure.private_dns.delete_virtual_network_link",
        "Unlink a virtual network from a private DNS zone",
        {
            **SUB_RG,
            "zone_name": PRIVATE_DNS_ZONE,
            "link_name": _from(
                "Link name from azure.private_dns.list_virtual_network_links",
                "azure.private_dns.list_virtual_network_links",
            ),
        },
        ["subscription_id", "resource_group", "zone_name", "link_name"],
        destructive=True,
    ),
    # --- Storage (account update, shares, queues, tables, policies) ---
    _cap(
        "azure.storage_accounts.update",
        "Change a storage account's SKU, tier, security settings or tags",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "sku": _str(
                "Redundancy SKU",
                enum=[
                    "Standard_LRS",
                    "Standard_GRS",
                    "Standard_RAGRS",
                    "Standard_ZRS",
                    "Standard_GZRS",
                    "Standard_RAGZRS",
                ],
            ),
            "access_tier": _str("Default blob tier", enum=["Hot", "Cool", "Cold"]),
            "minimum_tls_version": _str(
                "Lowest TLS version accepted", enum=["TLS1_0", "TLS1_1", "TLS1_2"]
            ),
            "https_only": {
                "type": "boolean",
                "description": "Reject plain HTTP requests",
            },
            "allow_blob_public_access": {
                "type": "boolean",
                "description": "Allow containers to be made public",
            },
            "allow_shared_key_access": {
                "type": "boolean",
                "description": "Allow account key and SAS authorization",
            },
            "public_network_access": _str(
                "Whether the public endpoint is reachable", enum=["Enabled", "Disabled"]
            ),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "account_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.create_file_share",
        "Create or update an Azure Files share",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "share_name": _str("Share name, 3 to 63 lowercase letters, digits, dashes"),
            "quota_gb": {
                "type": "integer",
                "minimum": 1,
                "maximum": 102400,
                "description": "Maximum share size in GiB",
            },
            "access_tier": _str(
                "Share tier", enum=["TransactionOptimized", "Hot", "Cool", "Premium"]
            ),
            "protocol": _str(
                "File protocol; NFS needs a premium account", enum=["SMB", "NFS"]
            ),
            "metadata": TAGS,
        },
        ["subscription_id", "resource_group", "account_name", "share_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.delete_file_share",
        "Delete an Azure Files share and its files",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "share_name": _from(
                "Share name from azure.storage.list_file_shares",
                "azure.storage.list_file_shares",
            ),
            "include_snapshots": {
                "type": "boolean",
                "description": "Also delete the share's snapshots",
            },
        },
        ["subscription_id", "resource_group", "account_name", "share_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.create_queue",
        "Create a storage queue",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "queue_name": _str("Queue name, 3 to 63 lowercase letters, digits, dashes"),
            "metadata": TAGS,
        },
        ["subscription_id", "resource_group", "account_name", "queue_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.delete_queue",
        "Delete a storage queue and its messages",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "queue_name": _from(
                "Queue name from azure.storage.list_queues", "azure.storage.list_queues"
            ),
        },
        ["subscription_id", "resource_group", "account_name", "queue_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.create_table",
        "Create a storage table",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "table_name": _str(
                "Table name, 3 to 63 letters or digits, starting with a letter"
            ),
        },
        ["subscription_id", "resource_group", "account_name", "table_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.delete_table",
        "Delete a storage table and its entities",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "table_name": _from(
                "Table name from azure.storage.list_tables", "azure.storage.list_tables"
            ),
        },
        ["subscription_id", "resource_group", "account_name", "table_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.get_blob_service_properties",
        "Get blob soft delete, versioning and change feed settings",
        {**SUB_RG, "account_name": STORAGE_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.storage.update_blob_service_properties",
        "Change blob soft delete, versioning or change feed settings",
        {
            **SUB_RG,
            "account_name": STORAGE_ACCOUNT,
            "blob_soft_delete_days": {
                "type": "integer",
                "minimum": 0,
                "maximum": 365,
                "description": "Days to keep deleted blobs; 0 turns soft delete off",
            },
            "container_soft_delete_days": {
                "type": "integer",
                "minimum": 0,
                "maximum": 365,
                "description": "Days to keep deleted containers; 0 turns it off",
            },
            "versioning_enabled": {
                "type": "boolean",
                "description": "Keep previous versions of overwritten blobs",
            },
            "change_feed_enabled": {
                "type": "boolean",
                "description": "Record a log of blob changes",
            },
        },
        ["subscription_id", "resource_group", "account_name"],
        destructive=True,
    ),
    _cap(
        "azure.storage.get_lifecycle_policy",
        "Get a storage account's lifecycle management rules",
        {**SUB_RG, "account_name": STORAGE_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.storage.delete_lifecycle_policy",
        "Remove all lifecycle management rules from a storage account",
        {**SUB_RG, "account_name": STORAGE_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
        destructive=True,
    ),
    # --- Key Vault (vault management, keys, crypto, certificates) ---
    _cap(
        "azure.key_vault.create_vault",
        "Create a key vault with soft delete; fails if the name is used",
        {
            **SUB_RG,
            "vault_name": _str("Globally unique vault name, 3 to 24 characters"),
            "location": LOCATION,
            "tenant_id": _from(
                "Entra tenant ID from azure.get_tenant", "azure.get_tenant"
            ),
            "sku": _str(
                "Pricing tier", enum=["standard", "premium"], default="standard"
            ),
            "rbac_authorization": {
                "type": "boolean",
                "default": True,
                "description": "Use Azure RBAC instead of access policies",
            },
            "soft_delete_retention_days": {
                "type": "integer",
                "minimum": 7,
                "maximum": 90,
                "default": 90,
                "description": "Days deleted items stay recoverable",
            },
            "purge_protection": {
                "type": "boolean",
                "description": "Block purges during retention; cannot be turned off",
            },
            "public_network_access": _str(
                "Whether the public endpoint is reachable", enum=["Enabled", "Disabled"]
            ),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "vault_name", "location", "tenant_id"],
        destructive=True,
    ),
    _cap(
        "azure.key_vault.update_vault",
        "Change a key vault's authorization model, network access or tags",
        {
            **SUB_RG,
            "vault_name": KV_VAULT_NAME,
            "rbac_authorization": {
                "type": "boolean",
                "description": "Use Azure RBAC instead of access policies",
            },
            "purge_protection": {
                "type": "boolean",
                "description": "Turn on purge protection; it cannot be turned off",
            },
            "public_network_access": _str(
                "Whether the public endpoint is reachable", enum=["Enabled", "Disabled"]
            ),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "vault_name"],
        destructive=True,
    ),
    _cap(
        "azure.key_vault.delete_vault",
        "Delete a key vault; it stays recoverable until purged",
        {**SUB_RG, "vault_name": KV_VAULT_NAME},
        ["subscription_id", "resource_group", "vault_name"],
        destructive=True,
    ),
    _cap(
        "azure.key_vault.purge_deleted_vault",
        "Permanently erase a soft-deleted key vault; this cannot be undone",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "location": _str(
                "Region of the deleted vault, from azure.key_vault.list_deleted_vaults"
            ),
            "vault_name": _from(
                "Deleted vault name from azure.key_vault.list_deleted_vaults",
                "azure.key_vault.list_deleted_vaults",
            ),
        },
        ["subscription_id", "location", "vault_name"],
        destructive=True,
    ),
    _cap(
        "azure.key_vault.update_access_policy",
        "Add, replace or remove a vault access policy for one principal",
        {
            **SUB_RG,
            "vault_name": KV_VAULT_NAME,
            "operation": _str(
                "add merges permissions, replace overwrites, remove takes them away",
                enum=["add", "replace", "remove"],
            ),
            "tenant_id": _from(
                "Entra tenant ID from azure.get_tenant", "azure.get_tenant"
            ),
            "object_id": _str("Object ID of the user, group or service principal"),
            "keys_permissions": KV_PERMISSION_LIST,
            "secrets_permissions": KV_PERMISSION_LIST,
            "certificates_permissions": KV_PERMISSION_LIST,
        },
        [
            "subscription_id",
            "resource_group",
            "vault_name",
            "operation",
            "tenant_id",
            "object_id",
        ],
        destructive=True,
    ),
    _cap(
        "azure.key_vault.create_key",
        "Create a key or add a new version of it",
        {
            "vault_uri": VAULT_URI,
            "key_name": _str("Key name, letters, digits and dashes"),
            "key_type": _str(
                "Key type; HSM types need a premium vault",
                enum=["RSA", "RSA-HSM", "EC", "EC-HSM"],
                default="RSA",
            ),
            "key_size": {
                "type": "integer",
                "enum": [2048, 3072, 4096],
                "default": 2048,
                "description": "RSA key size in bits",
            },
            "curve": _str(
                "Elliptic curve for EC keys",
                enum=["P-256", "P-384", "P-521", "P-256K"],
                default="P-256",
            ),
            "key_ops": KEY_OPS,
            **KEY_ATTRIBUTES,
        },
        ["vault_uri", "key_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.rotate_key",
        "Create a new version of a key using its rotation policy",
        {"vault_uri": VAULT_URI, "key_name": KEY_NAME},
        ["vault_uri", "key_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.update_key",
        "Change a key version's allowed operations, dates or tags",
        {
            "vault_uri": VAULT_URI,
            "key_name": KEY_NAME,
            "version": {
                **KEY_VERSION,
                "description": "Key version from azure.key_vault.list_key_versions",
            },
            "key_ops": KEY_OPS,
            **KEY_ATTRIBUTES,
        },
        ["vault_uri", "key_name", "version"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.delete_key",
        "Delete a key and all its versions; recoverable until purged",
        {"vault_uri": VAULT_URI, "key_name": KEY_NAME},
        ["vault_uri", "key_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.list_key_versions",
        "List versions of a key with their dates and state",
        {"vault_uri": VAULT_URI, "key_name": KEY_NAME, "maxresults": KV_MAXRESULTS},
        ["vault_uri", "key_name"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.list_deleted_keys",
        "List soft-deleted keys with their purge dates",
        {"vault_uri": VAULT_URI, "maxresults": KV_MAXRESULTS},
        ["vault_uri"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.recover_deleted_key",
        "Restore a soft-deleted key",
        {"vault_uri": VAULT_URI, "key_name": DELETED_KEY_NAME},
        ["vault_uri", "key_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.purge_deleted_key",
        "Permanently erase a soft-deleted key; this cannot be undone",
        {"vault_uri": VAULT_URI, "key_name": DELETED_KEY_NAME},
        ["vault_uri", "key_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.encrypt",
        "Encrypt a small payload with an RSA key in the vault",
        {
            "vault_uri": VAULT_URI,
            "key_name": KEY_NAME,
            "version": KEY_VERSION,
            "algorithm": ENCRYPT_ALGORITHM,
            "plaintext": _str("Bytes to encrypt, base64url encoded"),
        },
        ["vault_uri", "key_name", "algorithm", "plaintext"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.decrypt",
        "Decrypt a payload with an RSA key in the vault",
        {
            "vault_uri": VAULT_URI,
            "key_name": KEY_NAME,
            "version": KEY_VERSION,
            "algorithm": ENCRYPT_ALGORITHM,
            "ciphertext": _str("Ciphertext from azure.key_vault.encrypt, base64url"),
        },
        ["vault_uri", "key_name", "algorithm", "ciphertext"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.sign",
        "Sign a digest with a key in the vault",
        {
            "vault_uri": VAULT_URI,
            "key_name": KEY_NAME,
            "version": KEY_VERSION,
            "algorithm": SIGN_ALGORITHM,
            "digest": _str("Hash of the data to sign, base64url encoded"),
        },
        ["vault_uri", "key_name", "algorithm", "digest"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.verify",
        "Check a signature over a digest with a key in the vault",
        {
            "vault_uri": VAULT_URI,
            "key_name": KEY_NAME,
            "version": KEY_VERSION,
            "algorithm": SIGN_ALGORITHM,
            "digest": _str("Hash of the signed data, base64url encoded"),
            "signature": _str("Signature to check, base64url encoded"),
        },
        ["vault_uri", "key_name", "algorithm", "digest", "signature"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.wrap_key",
        "Wrap a symmetric key with an RSA key in the vault",
        {
            "vault_uri": VAULT_URI,
            "key_name": KEY_NAME,
            "version": KEY_VERSION,
            "algorithm": ENCRYPT_ALGORITHM,
            "key": _str("Symmetric key bytes to wrap, base64url encoded"),
        },
        ["vault_uri", "key_name", "algorithm", "key"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.unwrap_key",
        "Unwrap a key wrapped with azure.key_vault.wrap_key; returns the raw key",
        {
            "vault_uri": VAULT_URI,
            "key_name": KEY_NAME,
            "version": KEY_VERSION,
            "algorithm": ENCRYPT_ALGORITHM,
            "wrapped_key": _str(
                "Wrapped key from azure.key_vault.wrap_key, base64url encoded"
            ),
        },
        ["vault_uri", "key_name", "algorithm", "wrapped_key"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.create_certificate",
        "Start issuing a certificate; self-signed unless an issuer is named",
        {
            "vault_uri": VAULT_URI,
            "certificate_name": _str("Certificate name, letters, digits and dashes"),
            "subject": _str("X.509 subject, e.g. CN=app.example.com"),
            "dns_names": {
                **STRING_LIST,
                "description": "Subject alternative DNS names",
            },
            "validity_months": {
                "type": "integer",
                "minimum": 1,
                "maximum": 120,
                "default": 12,
                "description": "How long the certificate is valid",
            },
            "issuer": _str("Issuer name: Self, Unknown for a CSR, or a configured CA"),
            "key_type": _str(
                "RSA or EC key pair; the HSM variants need a Premium vault",
                enum=["RSA", "RSA-HSM", "EC", "EC-HSM"],
                default="RSA",
            ),
            "key_size": {
                "type": "integer",
                "enum": [2048, 3072, 4096],
                "default": 2048,
                "description": "RSA key size in bits",
            },
            "curve": _str(
                "Elliptic curve for EC keys",
                enum=["P-256", "P-384", "P-521", "P-256K"],
                default="P-256",
            ),
            "exportable": {
                "type": "boolean",
                "default": True,
                "description": "Allow the private key to be downloaded as a secret",
            },
            "content_type": _str(
                "Format of the stored secret",
                enum=["application/x-pkcs12", "application/x-pem-file"],
                default="application/x-pkcs12",
            ),
            "tags": TAGS,
        },
        ["vault_uri", "certificate_name", "subject"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.get_certificate_operation",
        "Get the status of a pending certificate request",
        {"vault_uri": VAULT_URI, "certificate_name": CERTIFICATE_NAME},
        ["vault_uri", "certificate_name"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.get_certificate_policy",
        "Get a certificate's issuance and renewal policy",
        {"vault_uri": VAULT_URI, "certificate_name": CERTIFICATE_NAME},
        ["vault_uri", "certificate_name"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.list_certificate_versions",
        "List versions of a certificate with thumbprints and expiry",
        {
            "vault_uri": VAULT_URI,
            "certificate_name": CERTIFICATE_NAME,
            "maxresults": KV_MAXRESULTS,
        },
        ["vault_uri", "certificate_name"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.delete_certificate",
        "Delete a certificate and its versions; recoverable until purged",
        {"vault_uri": VAULT_URI, "certificate_name": CERTIFICATE_NAME},
        ["vault_uri", "certificate_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.list_deleted_certificates",
        "List soft-deleted certificates with their purge dates",
        {"vault_uri": VAULT_URI, "maxresults": KV_MAXRESULTS},
        ["vault_uri"],
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.recover_deleted_certificate",
        "Restore a soft-deleted certificate",
        {"vault_uri": VAULT_URI, "certificate_name": DELETED_CERTIFICATE_NAME},
        ["vault_uri", "certificate_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    _cap(
        "azure.key_vault.purge_deleted_certificate",
        "Permanently erase a soft-deleted certificate; this cannot be undone",
        {"vault_uri": VAULT_URI, "certificate_name": DELETED_CERTIFICATE_NAME},
        ["vault_uri", "certificate_name"],
        destructive=True,
        scope=SCOPE_KEYVAULT_USER_IMPERSONATION,
    ),
    # --- Monitor (rule, action group and diagnostic writes; inventory) ---
    _cap(
        "azure.monitor.create_action_group",
        "Create or replace an action group that emails or calls webhooks",
        {
            **SUB_RG,
            "group_name": _str(
                "Action group name, up to 260 characters, unique in the group"
            ),
            "short_name": _str(
                "Short name shown in SMS and email, up to 12 characters"
            ),
            "emails": {**STRING_LIST, "description": "Email addresses to notify"},
            "webhook_urls": {
                **STRING_LIST,
                "description": "HTTPS URLs to POST alerts to",
            },
            "use_common_alert_schema": {
                "type": "boolean",
                "default": True,
                "description": "Send alerts in the common alert schema",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "group_name", "short_name"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.delete_action_group",
        "Delete an action group",
        {**SUB_RG, "group_name": ACTION_GROUP_NAME},
        ["subscription_id", "resource_group", "group_name"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.create_metric_alert_rule",
        "Create or replace a static-threshold metric alert on one resource",
        {
            **SUB_RG,
            "rule_name": _str(
                "Rule name, up to 260 characters; avoid / \\ % # ? & : < > *"
            ),
            "resource_uri": RESOURCE_URI,
            "metric_name": _str(
                "Metric from azure.monitor.list_metric_definitions, e.g. Percentage CPU"
            ),
            "metric_namespace": _str(
                "Metric namespace when not the resource's default"
            ),
            "operator": _str(
                "Comparison against the threshold",
                enum=[
                    "GreaterThan",
                    "GreaterThanOrEqual",
                    "LessThan",
                    "LessThanOrEqual",
                    "Equals",
                ],
            ),
            "threshold": {
                "type": "number",
                "description": "Value that fires the alert",
            },
            "aggregation": _str(
                "How samples are combined",
                enum=["Average", "Minimum", "Maximum", "Total", "Count"],
                default="Average",
            ),
            "severity": {
                "type": "integer",
                "minimum": 0,
                "maximum": 4,
                "default": 2,
                "description": "0 is critical, 4 is verbose",
            },
            "evaluation_frequency": _str("How often to check, e.g. PT1M or PT5M"),
            "window_size": _str("Look-back window, e.g. PT15M or PT1H"),
            "action_group_ids": {
                **STRING_LIST,
                "description": "Action group IDs from azure.monitor.list_action_groups",
            },
            "auto_mitigate": {
                "type": "boolean",
                "default": True,
                "description": "Resolve the alert when the condition clears",
            },
            "description": _str("What the alert means"),
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "rule_name",
            "resource_uri",
            "metric_name",
            "operator",
            "threshold",
        ],
        destructive=True,
    ),
    _cap(
        "azure.monitor.set_metric_alert_rule_enabled",
        "Turn a metric alert rule on or off",
        {
            **SUB_RG,
            "rule_name": _from(
                "Rule name from azure.monitor.list_metric_alert_rules",
                "azure.monitor.list_metric_alert_rules",
            ),
            "enabled": RULE_ENABLED,
        },
        ["subscription_id", "resource_group", "rule_name", "enabled"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.delete_metric_alert_rule",
        "Delete a metric alert rule",
        {
            **SUB_RG,
            "rule_name": _from(
                "Rule name from azure.monitor.list_metric_alert_rules",
                "azure.monitor.list_metric_alert_rules",
            ),
        },
        ["subscription_id", "resource_group", "rule_name"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.set_log_alert_rule_enabled",
        "Turn a log search alert rule on or off",
        {
            **SUB_RG,
            "rule_name": _from(
                "Rule name from azure.monitor.list_log_alert_rules",
                "azure.monitor.list_log_alert_rules",
            ),
            "enabled": RULE_ENABLED,
        },
        ["subscription_id", "resource_group", "rule_name", "enabled"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.delete_log_alert_rule",
        "Delete a log search alert rule",
        {
            **SUB_RG,
            "rule_name": _from(
                "Rule name from azure.monitor.list_log_alert_rules",
                "azure.monitor.list_log_alert_rules",
            ),
        },
        ["subscription_id", "resource_group", "rule_name"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.set_activity_log_alert_rule_enabled",
        "Turn an activity log alert rule on or off",
        {
            **SUB_RG,
            "rule_name": _from(
                "Rule name from azure.monitor.list_activity_log_alert_rules",
                "azure.monitor.list_activity_log_alert_rules",
            ),
            "enabled": RULE_ENABLED,
        },
        ["subscription_id", "resource_group", "rule_name", "enabled"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.delete_activity_log_alert_rule",
        "Delete an activity log alert rule",
        {
            **SUB_RG,
            "rule_name": _from(
                "Rule name from azure.monitor.list_activity_log_alert_rules",
                "azure.monitor.list_activity_log_alert_rules",
            ),
        },
        ["subscription_id", "resource_group", "rule_name"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.list_diagnostic_categories",
        "List the log and metric categories a resource can export",
        {"resource_uri": RESOURCE_URI},
        ["resource_uri"],
    ),
    _cap(
        "azure.monitor.create_diagnostic_setting",
        "Send a resource's logs and metrics to a workspace, storage or event hub",
        {
            "resource_uri": RESOURCE_URI,
            "setting_name": _str(
                "Setting name, unique on the resource; a resource allows 5 settings"
            ),
            "workspace_id": _str(
                "Log Analytics workspace ID from azure.log_analytics.list_workspaces"
            ),
            "storage_account_id": _str(
                "Storage account ID from azure.storage_accounts.list"
            ),
            "event_hub_authorization_rule_id": _str(
                "Event hub namespace authorization rule ID to stream to"
            ),
            "log_categories": {
                **STRING_LIST,
                "description": "Categories from list_diagnostic_categories; omit for all",
            },
            "include_metrics": {
                "type": "boolean",
                "default": True,
                "description": "Also export all platform metrics",
            },
        },
        ["resource_uri", "setting_name"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.delete_diagnostic_setting",
        "Stop exporting a resource's logs and metrics",
        {
            "resource_uri": RESOURCE_URI,
            "setting_name": _from(
                "Setting name from azure.monitor.list_diagnostic_settings",
                "azure.monitor.list_diagnostic_settings",
            ),
        },
        ["resource_uri", "setting_name"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.list_autoscale_settings",
        "List autoscale settings with their capacity profiles",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.monitor.list_data_collection_rules",
        "List data collection rules with their streams and destinations",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.app_insights.list_components",
        "List Application Insights resources",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.app_insights.get_component",
        "Get an Application Insights resource with its workspace and retention",
        {
            **SUB_RG,
            "component_name": _from(
                "Component name from azure.app_insights.list_components",
                "azure.app_insights.list_components",
            ),
        },
        ["subscription_id", "resource_group", "component_name"],
    ),
    _cap(
        "azure.log_analytics.get_workspace",
        "Get a Log Analytics workspace with retention and network settings",
        {**SUB_RG, "workspace_name": WORKSPACE_NAME},
        ["subscription_id", "resource_group", "workspace_name"],
    ),
    _cap(
        "azure.log_analytics.create_workspace",
        "Create or update a pay-as-you-go Log Analytics workspace",
        {
            **SUB_RG,
            "workspace_name": _str(
                "Workspace name, 4 to 63 letters, digits and hyphens"
            ),
            "location": LOCATION,
            "retention_in_days": {
                "type": "integer",
                "minimum": 30,
                "maximum": 730,
                "default": 30,
                "description": "Days to keep data",
            },
            "daily_quota_gb": {
                "type": "number",
                "description": "Daily ingestion cap in GB; omit for no cap",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "workspace_name", "location"],
        destructive=True,
    ),
    _cap(
        "azure.log_analytics.delete_workspace",
        "Delete a Log Analytics workspace; recoverable for 14 days unless forced",
        {
            **SUB_RG,
            "workspace_name": WORKSPACE_NAME,
            "force": {
                "type": "boolean",
                "description": "Delete permanently with no recovery period",
            },
        },
        ["subscription_id", "resource_group", "workspace_name"],
        destructive=True,
    ),
    # --- App Service (config, slots, host names, certificates, static sites) ---
    _cap(
        "azure.web_apps.update",
        "Change a web app's HTTPS-only, session affinity or tags",
        {
            **SUB_RG,
            "name": WEB_APP_NAME,
            "https_only": {"type": "boolean", "description": "Redirect HTTP to HTTPS"},
            "client_affinity_enabled": {
                "type": "boolean",
                "description": "Pin each client to one instance with a cookie",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "name"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.update_config",
        "Change a web app's runtime settings, such as Always On or TLS",
        {
            **SUB_RG,
            "name": WEB_APP_NAME,
            "always_on": {
                "type": "boolean",
                "description": "Keep the app loaded when idle",
            },
            "http20_enabled": {"type": "boolean", "description": "Allow HTTP/2"},
            "web_sockets_enabled": {
                "type": "boolean",
                "description": "Allow WebSockets",
            },
            "use_32_bit_worker_process": {
                "type": "boolean",
                "description": "Run in a 32-bit worker process",
            },
            "min_tls_version": _str(
                "Lowest TLS version accepted", enum=["1.0", "1.1", "1.2", "1.3"]
            ),
            "ftps_state": _str(
                "FTP access", enum=["AllAllowed", "FtpsOnly", "Disabled"]
            ),
            "linux_fx_version": _str("Linux runtime stack, e.g. NODE|20-lts"),
            "health_check_path": _str(
                "Path pinged to check instance health, e.g. /health"
            ),
            "number_of_workers": {
                "type": "integer",
                "minimum": 1,
                "description": "Instances to run this app on within the plan",
            },
        },
        ["subscription_id", "resource_group", "name"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.list_connection_strings",
        "List connection string names and types; values are not returned",
        {**SUB_RG, "name": WEB_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.web_apps.get_logs_config",
        "Get which application and HTTP logs a web app writes",
        {**SUB_RG, "name": WEB_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.web_apps.start_slot",
        "Start a deployment slot",
        {**SUB_RG, "name": WEB_APP_NAME, "slot": SLOT_NAME},
        ["subscription_id", "resource_group", "name", "slot"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.stop_slot",
        "Stop a deployment slot",
        {**SUB_RG, "name": WEB_APP_NAME, "slot": SLOT_NAME},
        ["subscription_id", "resource_group", "name", "slot"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.restart_slot",
        "Restart a deployment slot",
        {**SUB_RG, "name": WEB_APP_NAME, "slot": SLOT_NAME},
        ["subscription_id", "resource_group", "name", "slot"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.list_hostnames",
        "List host names bound to a web app with their TLS state",
        {**SUB_RG, "name": WEB_APP_NAME},
        ["subscription_id", "resource_group", "name"],
    ),
    _cap(
        "azure.web_apps.add_hostname",
        "Bind a custom domain to a web app; DNS must already point to it",
        {
            **SUB_RG,
            "name": WEB_APP_NAME,
            "hostname": _str("Custom domain, e.g. www.example.com"),
            "dns_record_type": _str(
                "DNS record used to verify the domain",
                enum=["CName", "A", "TXT"],
                default="CName",
            ),
        },
        ["subscription_id", "resource_group", "name", "hostname"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.delete_hostname",
        "Remove a custom domain from a web app",
        {
            **SUB_RG,
            "name": WEB_APP_NAME,
            "hostname": _from(
                "Host name from azure.web_apps.list_hostnames",
                "azure.web_apps.list_hostnames",
            ),
        },
        ["subscription_id", "resource_group", "name", "hostname"],
        destructive=True,
    ),
    _cap(
        "azure.app_service.list_certificates",
        "List App Service TLS certificates with thumbprints and expiry",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.static_web_apps.list",
        "List Static Web Apps with their host names and source repos",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.static_web_apps.get",
        "Get a Static Web App",
        {**SUB_RG, "site_name": STATIC_SITE_NAME},
        ["subscription_id", "resource_group", "site_name"],
    ),
    _cap(
        "azure.static_web_apps.list_builds",
        "List production and preview builds of a Static Web App",
        {**SUB_RG, "site_name": STATIC_SITE_NAME},
        ["subscription_id", "resource_group", "site_name"],
    ),
    _cap(
        "azure.static_web_apps.list_custom_domains",
        "List custom domains on a Static Web App with validation status",
        {**SUB_RG, "site_name": STATIC_SITE_NAME},
        ["subscription_id", "resource_group", "site_name"],
    ),
    # --- Containers (AKS upgrades and pools, registries, revisions, jobs) ---
    _cap(
        "azure.aks.upgrade_cluster",
        "Upgrade an AKS cluster's Kubernetes version",
        {
            **SUB_RG,
            "cluster_name": AKS_CLUSTER,
            "kubernetes_version": K8S_VERSION,
            "control_plane_only": {
                "type": "boolean",
                "description": "Upgrade only the control plane and leave node pools",
            },
        },
        ["subscription_id", "resource_group", "cluster_name", "kubernetes_version"],
        destructive=True,
    ),
    _cap(
        "azure.aks.create_agent_pool",
        "Add or replace a node pool in an AKS cluster",
        {
            **SUB_RG,
            "cluster_name": AKS_CLUSTER,
            "pool_name": _str("Pool name, up to 12 lowercase letters and digits"),
            "vm_size": _from(
                "Node VM size from azure.compute.list_vm_sizes, e.g. Standard_D4s_v5",
                "azure.compute.list_vm_sizes",
            ),
            "count": {
                "type": "integer",
                "minimum": 0,
                "default": 1,
                "description": "Node count when autoscaling is off",
            },
            "mode": _str(
                "System pools run cluster add-ons",
                enum=["User", "System"],
                default="User",
            ),
            "os_type": _str("Node OS", enum=["Linux", "Windows"], default="Linux"),
            "enable_auto_scaling": {
                "type": "boolean",
                "description": "Let the cluster autoscaler size the pool",
            },
            "min_count": {
                "type": "integer",
                "minimum": 0,
                "description": "Fewest nodes when autoscaling",
            },
            "max_count": {
                "type": "integer",
                "minimum": 0,
                "description": "Most nodes when autoscaling",
            },
            "kubernetes_version": {
                **K8S_VERSION,
                "description": "Node Kubernetes version; defaults to the control plane",
            },
            "zones": {**STRING_LIST, "description": "Availability zones, e.g. 1, 2, 3"},
            "node_labels": {**TAGS, "description": "Kubernetes labels for the nodes"},
            "node_taints": {
                **STRING_LIST,
                "description": "Taints like key=value:NoSchedule",
            },
        },
        ["subscription_id", "resource_group", "cluster_name", "pool_name", "vm_size"],
        destructive=True,
    ),
    _cap(
        "azure.aks.upgrade_agent_pool",
        "Upgrade one AKS node pool's Kubernetes version",
        {
            **SUB_RG,
            "cluster_name": AKS_CLUSTER,
            "pool_name": AGENT_POOL_NAME,
            "kubernetes_version": K8S_VERSION,
        },
        [
            "subscription_id",
            "resource_group",
            "cluster_name",
            "pool_name",
            "kubernetes_version",
        ],
        destructive=True,
    ),
    _cap(
        "azure.aks.delete_agent_pool",
        "Delete a node pool and its nodes from an AKS cluster",
        {**SUB_RG, "cluster_name": AKS_CLUSTER, "pool_name": AGENT_POOL_NAME},
        ["subscription_id", "resource_group", "cluster_name", "pool_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_registry.get",
        "Get a container registry with its SKU, access and retention settings",
        {**SUB_RG, "registry_name": REGISTRY_NAME},
        ["subscription_id", "resource_group", "registry_name"],
    ),
    _cap(
        "azure.container_registry.list_replications",
        "List geo-replications of a Premium container registry",
        {**SUB_RG, "registry_name": REGISTRY_NAME},
        ["subscription_id", "resource_group", "registry_name"],
    ),
    _cap(
        "azure.container_registry.list_webhooks",
        "List webhooks on a container registry",
        {**SUB_RG, "registry_name": REGISTRY_NAME},
        ["subscription_id", "resource_group", "registry_name"],
    ),
    _cap(
        "azure.container_registry.get_usage",
        "Get storage and webhook usage against a registry's limits",
        {**SUB_RG, "registry_name": REGISTRY_NAME},
        ["subscription_id", "resource_group", "registry_name"],
    ),
    _cap(
        "azure.container_apps.activate_revision",
        "Activate a Container App revision so it can receive traffic",
        {**SUB_RG, "app_name": CONTAINER_APP, "revision_name": REVISION_NAME},
        ["subscription_id", "resource_group", "app_name", "revision_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_apps.deactivate_revision",
        "Deactivate a Container App revision and stop its replicas",
        {**SUB_RG, "app_name": CONTAINER_APP, "revision_name": REVISION_NAME},
        ["subscription_id", "resource_group", "app_name", "revision_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_apps.restart_revision",
        "Restart the replicas of a Container App revision",
        {**SUB_RG, "app_name": CONTAINER_APP, "revision_name": REVISION_NAME},
        ["subscription_id", "resource_group", "app_name", "revision_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_apps.list_jobs",
        "List Container Apps jobs with their triggers",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.container_apps.start_job",
        "Start a run of a Container Apps job",
        {**SUB_RG, "job_name": JOB_NAME},
        ["subscription_id", "resource_group", "job_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_apps.list_job_executions",
        "List recent runs of a Container Apps job with status",
        {**SUB_RG, "job_name": JOB_NAME},
        ["subscription_id", "resource_group", "job_name"],
    ),
    # --- Databases (SQL writes, flexible server rules, Cosmos, Redis) ---
    _cap(
        "azure.sql.create_database",
        "Create or replace a database on an Azure SQL server",
        {
            **SUB_RG,
            "server_name": SQL_SERVER,
            "database_name": _str(
                "Database name, up to 128 characters; no < > * % & : \\ / ?"
            ),
            "location": {
                **LOCATION,
                "description": "Region of the server, e.g. eastus",
            },
            "sku": _str("Service objective, e.g. GP_S_Gen5_1, S0 or Basic"),
            "max_size_gb": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum database size in GB",
            },
            "collation": _str("Collation, e.g. SQL_Latin1_General_CP1_CI_AS"),
            "zone_redundant": {
                "type": "boolean",
                "description": "Spread replicas across availability zones",
            },
            "elastic_pool_id": _str(
                "Elastic pool ID from azure.sql.list_elastic_pools; replaces sku"
            ),
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "server_name",
            "database_name",
            "location",
        ],
        destructive=True,
    ),
    _cap(
        "azure.sql.update_database",
        "Scale an Azure SQL database or change its size limit or tags",
        {
            **SUB_RG,
            "server_name": SQL_SERVER,
            "database_name": SQL_DATABASE,
            "sku": _str("New service objective, e.g. GP_Gen5_4 or S3"),
            "max_size_gb": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum database size in GB",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "server_name", "database_name"],
        destructive=True,
    ),
    _cap(
        "azure.sql.delete_database",
        "Delete an Azure SQL database",
        {**SUB_RG, "server_name": SQL_SERVER, "database_name": SQL_DATABASE},
        ["subscription_id", "resource_group", "server_name", "database_name"],
        destructive=True,
    ),
    _cap(
        "azure.sql.list_elastic_pools",
        "List elastic pools on an Azure SQL server",
        {**SUB_RG, "server_name": SQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.sql.list_managed_instances",
        "List Azure SQL Managed Instances",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.postgresql.list_databases",
        "List databases on a PostgreSQL flexible server",
        {**SUB_RG, "server_name": POSTGRES_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.postgresql.list_firewall_rules",
        "List IP firewall rules on a PostgreSQL flexible server",
        {**SUB_RG, "server_name": POSTGRES_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.postgresql.create_firewall_rule",
        "Create or replace an IPv4 firewall rule on a PostgreSQL flexible server",
        {**SUB_RG, "server_name": POSTGRES_SERVER, **FIREWALL_RULE_PROPS},
        [
            "subscription_id",
            "resource_group",
            "server_name",
            "rule_name",
            "start_ip_address",
            "end_ip_address",
        ],
        destructive=True,
    ),
    _cap(
        "azure.postgresql.delete_firewall_rule",
        "Delete a firewall rule from a PostgreSQL flexible server",
        {
            **SUB_RG,
            "server_name": POSTGRES_SERVER,
            "rule_name": _from(
                "Rule name from azure.postgresql.list_firewall_rules",
                "azure.postgresql.list_firewall_rules",
            ),
        },
        ["subscription_id", "resource_group", "server_name", "rule_name"],
        destructive=True,
    ),
    _cap(
        "azure.mysql.list_databases",
        "List databases on a MySQL flexible server",
        {**SUB_RG, "server_name": MYSQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.mysql.list_firewall_rules",
        "List IP firewall rules on a MySQL flexible server",
        {**SUB_RG, "server_name": MYSQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.mysql.create_firewall_rule",
        "Create or replace an IPv4 firewall rule on a MySQL flexible server",
        {**SUB_RG, "server_name": MYSQL_SERVER, **FIREWALL_RULE_PROPS},
        [
            "subscription_id",
            "resource_group",
            "server_name",
            "rule_name",
            "start_ip_address",
            "end_ip_address",
        ],
        destructive=True,
    ),
    _cap(
        "azure.mysql.delete_firewall_rule",
        "Delete a firewall rule from a MySQL flexible server",
        {
            **SUB_RG,
            "server_name": MYSQL_SERVER,
            "rule_name": _from(
                "Rule name from azure.mysql.list_firewall_rules",
                "azure.mysql.list_firewall_rules",
            ),
        },
        ["subscription_id", "resource_group", "server_name", "rule_name"],
        destructive=True,
    ),
    _cap(
        "azure.cosmos_db.get_account",
        "Get a Cosmos DB account with regions, consistency and network rules",
        {**SUB_RG, "account_name": COSMOS_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.cosmos_db.list_sql_databases",
        "List NoSQL API databases in a Cosmos DB account",
        {**SUB_RG, "account_name": COSMOS_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.cosmos_db.list_sql_containers",
        "List containers in a Cosmos DB NoSQL database with partition keys",
        {
            **SUB_RG,
            "account_name": COSMOS_ACCOUNT,
            "database_name": _from(
                "Database name from azure.cosmos_db.list_sql_databases",
                "azure.cosmos_db.list_sql_databases",
            ),
        },
        ["subscription_id", "resource_group", "account_name", "database_name"],
    ),
    _cap(
        "azure.redis.get",
        "Get an Azure Cache for Redis instance with SKU and network settings",
        {**SUB_RG, "cache_name": REDIS_CACHE},
        ["subscription_id", "resource_group", "cache_name"],
    ),
    _cap(
        "azure.redis.reboot",
        "Reboot Redis cache nodes; connections drop and data may be lost",
        {
            **SUB_RG,
            "cache_name": REDIS_CACHE,
            "reboot_type": _str(
                "Which nodes to reboot",
                enum=["PrimaryNode", "SecondaryNode", "AllNodes"],
                default="AllNodes",
            ),
            "shard_id": {
                "type": "integer",
                "minimum": 0,
                "description": "Shard to reboot on a clustered cache; omit for all",
            },
        },
        ["subscription_id", "resource_group", "cache_name"],
        destructive=True,
    ),
    # --- Cost exports and usage, Defender actions, Advisor suppressions ---
    _cap(
        "azure.cost.list_exports",
        "List scheduled Cost Management exports at a scope",
        {"scope": COST_SCOPE},
        ["scope"],
    ),
    _cap(
        "azure.cost.run_export",
        "Run a Cost Management export now, writing a file to its storage target",
        {
            "scope": COST_SCOPE,
            "export_name": _from(
                "Export name from azure.cost.list_exports", "azure.cost.list_exports"
            ),
        },
        ["scope", "export_name"],
        destructive=True,
    ),
    _cap(
        "azure.cost.list_usage_details",
        "List itemized usage and charges at a scope",
        {
            "scope": COST_SCOPE,
            "metric": _str("Cost view", enum=["actualcost", "amortizedcost", "usage"]),
            "filter": _str("OData filter, e.g. properties/usageStart ge '2026-10-01'"),
            "top": TOP,
        },
        ["scope"],
    ),
    _cap(
        "azure.security.update_alert_state",
        "Dismiss, resolve, reactivate or start working a Defender alert",
        {
            "alert_id": _from(
                "Full alert ID from azure.security.list_alerts",
                "azure.security.list_alerts",
            ),
            "state": _str(
                "New alert status",
                enum=["Active", "InProgress", "Resolved", "Dismissed"],
            ),
        },
        ["alert_id", "state"],
        destructive=True,
    ),
    _cap(
        "azure.security.list_pricings",
        "List Defender for Cloud plans and whether each is enabled",
        {"subscription_id": SUBSCRIPTION_ID},
        ["subscription_id"],
    ),
    _cap(
        "azure.security.update_pricing",
        "Turn a Defender for Cloud plan on (billed) or off",
        {
            "subscription_id": SUBSCRIPTION_ID,
            "pricing_name": _from(
                "Plan name from azure.security.list_pricings, e.g. VirtualMachines",
                "azure.security.list_pricings",
            ),
            "pricing_tier": _str(
                "Standard enables the paid plan, Free disables it",
                enum=["Free", "Standard"],
            ),
            "sub_plan": _str("Plan variant, e.g. P1 or P2 for servers"),
        },
        ["subscription_id", "pricing_name", "pricing_tier"],
        destructive=True,
    ),
    _cap(
        "azure.advisor.list_suppressions",
        "List postponed or dismissed Advisor recommendations",
        {"subscription_id": SUBSCRIPTION_ID},
        ["subscription_id"],
    ),
    _cap(
        "azure.advisor.suppress_recommendation",
        "Postpone or dismiss an Advisor recommendation",
        {
            "recommendation_id": _from(
                "Recommendation ID from azure.advisor.list_recommendations",
                "azure.advisor.list_recommendations",
            ),
            "suppression_name": _str("Suppression name, any unique label, e.g. a GUID"),
            "days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 365,
                "description": "Postpone for this many days; omit to dismiss",
            },
        },
        ["recommendation_id", "suppression_name"],
        destructive=True,
    ),
    _cap(
        "azure.advisor.delete_suppression",
        "Bring back a postponed or dismissed Advisor recommendation",
        {
            "recommendation_id": _from(
                "Recommendation ID from azure.advisor.list_recommendations",
                "azure.advisor.list_recommendations",
            ),
            "suppression_name": _from(
                "Suppression name from azure.advisor.list_suppressions",
                "azure.advisor.list_suppressions",
            ),
        },
        ["recommendation_id", "suppression_name"],
        destructive=True,
    ),
    # --- Messaging (Event Hubs, Service Bus, Event Grid) ---
    _cap(
        "azure.event_hubs.list_namespaces",
        "List Event Hubs namespaces with SKU and throughput units",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.event_hubs.get_namespace",
        "Get an Event Hubs namespace",
        {**SUB_RG, "namespace_name": EVENT_HUBS_NAMESPACE},
        ["subscription_id", "resource_group", "namespace_name"],
    ),
    _cap(
        "azure.event_hubs.list_hubs",
        "List event hubs in a namespace with partition counts",
        {**SUB_RG, "namespace_name": EVENT_HUBS_NAMESPACE},
        ["subscription_id", "resource_group", "namespace_name"],
    ),
    _cap(
        "azure.event_hubs.create_hub",
        "Create or update an event hub in a namespace",
        {
            **SUB_RG,
            "namespace_name": EVENT_HUBS_NAMESPACE,
            "hub_name": _str("Event hub name, 1 to 256 letters, digits, . - _"),
            "partition_count": {
                "type": "integer",
                "minimum": 1,
                "maximum": 1024,
                "description": "Number of partitions; fixed after create on most tiers",
            },
            "retention_days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 90,
                "description": "Days to keep events",
            },
        },
        ["subscription_id", "resource_group", "namespace_name", "hub_name"],
        destructive=True,
    ),
    _cap(
        "azure.event_hubs.delete_hub",
        "Delete an event hub and all of its events",
        {**SUB_RG, "namespace_name": EVENT_HUBS_NAMESPACE, "hub_name": EVENT_HUB_NAME},
        ["subscription_id", "resource_group", "namespace_name", "hub_name"],
        destructive=True,
    ),
    _cap(
        "azure.event_hubs.list_consumer_groups",
        "List consumer groups on an event hub",
        {**SUB_RG, "namespace_name": EVENT_HUBS_NAMESPACE, "hub_name": EVENT_HUB_NAME},
        ["subscription_id", "resource_group", "namespace_name", "hub_name"],
    ),
    _cap(
        "azure.event_hubs.create_consumer_group",
        "Create a consumer group on an event hub",
        {
            **SUB_RG,
            "namespace_name": EVENT_HUBS_NAMESPACE,
            "hub_name": EVENT_HUB_NAME,
            "consumer_group_name": _str(
                "Consumer group name, 1 to 50 letters, digits, . - _"
            ),
            "user_metadata": _str("Optional free-form note stored on the group"),
        },
        [
            "subscription_id",
            "resource_group",
            "namespace_name",
            "hub_name",
            "consumer_group_name",
        ],
        destructive=True,
    ),
    _cap(
        "azure.event_hubs.delete_consumer_group",
        "Delete a consumer group and its checkpoints",
        {
            **SUB_RG,
            "namespace_name": EVENT_HUBS_NAMESPACE,
            "hub_name": EVENT_HUB_NAME,
            "consumer_group_name": _from(
                "Consumer group from azure.event_hubs.list_consumer_groups",
                "azure.event_hubs.list_consumer_groups",
            ),
        },
        [
            "subscription_id",
            "resource_group",
            "namespace_name",
            "hub_name",
            "consumer_group_name",
        ],
        destructive=True,
    ),
    _cap(
        "azure.service_bus.list_namespaces",
        "List Service Bus namespaces with SKU and status",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.service_bus.get_namespace",
        "Get a Service Bus namespace",
        {**SUB_RG, "namespace_name": SERVICE_BUS_NAMESPACE},
        ["subscription_id", "resource_group", "namespace_name"],
    ),
    _cap(
        "azure.service_bus.list_queues",
        "List queues in a Service Bus namespace with message counts",
        {**SUB_RG, "namespace_name": SERVICE_BUS_NAMESPACE},
        ["subscription_id", "resource_group", "namespace_name"],
    ),
    _cap(
        "azure.service_bus.get_queue",
        "Get a Service Bus queue with active and dead-letter counts",
        {
            **SUB_RG,
            "namespace_name": SERVICE_BUS_NAMESPACE,
            "queue_name": SB_QUEUE_NAME,
        },
        ["subscription_id", "resource_group", "namespace_name", "queue_name"],
    ),
    _cap(
        "azure.service_bus.create_queue",
        "Create or update a Service Bus queue",
        {
            **SUB_RG,
            "namespace_name": SERVICE_BUS_NAMESPACE,
            "queue_name": _str("Queue name, 1 to 260 letters, digits, . - _"),
            **SB_ENTITY_PROPS,
            "lock_duration": _str("Peek-lock duration as ISO 8601, e.g. PT1M"),
            "max_delivery_count": {
                "type": "integer",
                "minimum": 1,
                "description": "Deliveries before a message is dead-lettered",
            },
            "requires_session": {
                "type": "boolean",
                "description": "Require session IDs on messages; set at create only",
            },
            "dead_letter_on_expiration": {
                "type": "boolean",
                "description": "Move expired messages to the dead-letter queue",
            },
        },
        ["subscription_id", "resource_group", "namespace_name", "queue_name"],
        destructive=True,
    ),
    _cap(
        "azure.service_bus.delete_queue",
        "Delete a Service Bus queue and its messages",
        {
            **SUB_RG,
            "namespace_name": SERVICE_BUS_NAMESPACE,
            "queue_name": SB_QUEUE_NAME,
        },
        ["subscription_id", "resource_group", "namespace_name", "queue_name"],
        destructive=True,
    ),
    _cap(
        "azure.service_bus.list_topics",
        "List topics in a Service Bus namespace",
        {**SUB_RG, "namespace_name": SERVICE_BUS_NAMESPACE},
        ["subscription_id", "resource_group", "namespace_name"],
    ),
    _cap(
        "azure.service_bus.create_topic",
        "Create or update a Service Bus topic",
        {
            **SUB_RG,
            "namespace_name": SERVICE_BUS_NAMESPACE,
            "topic_name": _str("Topic name, 1 to 260 letters, digits, . - _"),
            **SB_ENTITY_PROPS,
        },
        ["subscription_id", "resource_group", "namespace_name", "topic_name"],
        destructive=True,
    ),
    _cap(
        "azure.service_bus.delete_topic",
        "Delete a Service Bus topic with its subscriptions",
        {
            **SUB_RG,
            "namespace_name": SERVICE_BUS_NAMESPACE,
            "topic_name": SB_TOPIC_NAME,
        },
        ["subscription_id", "resource_group", "namespace_name", "topic_name"],
        destructive=True,
    ),
    _cap(
        "azure.service_bus.list_subscriptions",
        "List subscriptions on a Service Bus topic with message counts",
        {
            **SUB_RG,
            "namespace_name": SERVICE_BUS_NAMESPACE,
            "topic_name": SB_TOPIC_NAME,
        },
        ["subscription_id", "resource_group", "namespace_name", "topic_name"],
    ),
    _cap(
        "azure.service_bus.create_subscription",
        "Create or update a subscription on a Service Bus topic",
        {
            **SUB_RG,
            "namespace_name": SERVICE_BUS_NAMESPACE,
            "topic_name": SB_TOPIC_NAME,
            "subscription_name": _str(
                "Subscription name, 1 to 50 letters, digits, . - _, unique in the topic"
            ),
            "lock_duration": _str("Peek-lock duration as ISO 8601, e.g. PT1M"),
            "max_delivery_count": {
                "type": "integer",
                "minimum": 1,
                "description": "Deliveries before a message is dead-lettered",
            },
            "requires_session": {
                "type": "boolean",
                "description": "Require session IDs on messages; set at create only",
            },
            "default_message_ttl": ISO_DURATION,
            "forward_to": _str("Queue or topic name in this namespace to forward to"),
        },
        [
            "subscription_id",
            "resource_group",
            "namespace_name",
            "topic_name",
            "subscription_name",
        ],
        destructive=True,
    ),
    _cap(
        "azure.service_bus.delete_subscription",
        "Delete a subscription from a Service Bus topic",
        {
            **SUB_RG,
            "namespace_name": SERVICE_BUS_NAMESPACE,
            "topic_name": SB_TOPIC_NAME,
            "subscription_name": _from(
                "Subscription name from azure.service_bus.list_subscriptions",
                "azure.service_bus.list_subscriptions",
            ),
        },
        [
            "subscription_id",
            "resource_group",
            "namespace_name",
            "topic_name",
            "subscription_name",
        ],
        destructive=True,
    ),
    _cap(
        "azure.event_grid.list_topics",
        "List Event Grid custom topics",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.event_grid.list_system_topics",
        "List Event Grid system topics and the Azure sources they track",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.event_grid.list_domains",
        "List Event Grid domains",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.event_grid.list_event_subscriptions",
        "List Event Grid subscriptions on a topic or Azure resource",
        {"source_id": EVENT_GRID_SOURCE},
        ["source_id"],
    ),
    _cap(
        "azure.event_grid.delete_event_subscription",
        "Delete an Event Grid subscription so events stop flowing to it",
        {
            "source_id": EVENT_GRID_SOURCE,
            "event_subscription_name": _from(
                "Name from azure.event_grid.list_event_subscriptions",
                "azure.event_grid.list_event_subscriptions",
            ),
        },
        ["source_id", "event_subscription_name"],
        destructive=True,
    ),
    # --- Integration (Logic Apps, Data Factory, API Management) ---
    _cap(
        "azure.logic_apps.list_workflows",
        "List Logic Apps (Consumption) workflows with state",
        {**SUB_RG_OPTIONAL, "top": TOP},
        ["subscription_id"],
    ),
    _cap(
        "azure.logic_apps.get_workflow",
        "Get a Logic Apps workflow with its trigger and action names",
        {**SUB_RG, "workflow_name": LOGIC_WORKFLOW},
        ["subscription_id", "resource_group", "workflow_name"],
    ),
    _cap(
        "azure.logic_apps.enable_workflow",
        "Enable a Logic Apps workflow so its triggers fire again",
        {**SUB_RG, "workflow_name": LOGIC_WORKFLOW},
        ["subscription_id", "resource_group", "workflow_name"],
        destructive=True,
    ),
    _cap(
        "azure.logic_apps.disable_workflow",
        "Disable a Logic Apps workflow so its triggers stop firing",
        {**SUB_RG, "workflow_name": LOGIC_WORKFLOW},
        ["subscription_id", "resource_group", "workflow_name"],
        destructive=True,
    ),
    _cap(
        "azure.logic_apps.list_runs",
        "List recent runs of a Logic Apps workflow",
        {
            **SUB_RG,
            "workflow_name": LOGIC_WORKFLOW,
            "status": _str(
                "Only runs in this status",
                enum=["Running", "Succeeded", "Failed", "Cancelled", "Waiting"],
            ),
            "top": {**TOP, "maximum": 250},
        },
        ["subscription_id", "resource_group", "workflow_name"],
    ),
    _cap(
        "azure.logic_apps.get_run",
        "Get one Logic Apps run with its status and error",
        {**SUB_RG, "workflow_name": LOGIC_WORKFLOW, "run_name": LOGIC_RUN},
        ["subscription_id", "resource_group", "workflow_name", "run_name"],
    ),
    _cap(
        "azure.logic_apps.cancel_run",
        "Cancel a running Logic Apps run",
        {**SUB_RG, "workflow_name": LOGIC_WORKFLOW, "run_name": LOGIC_RUN},
        ["subscription_id", "resource_group", "workflow_name", "run_name"],
        destructive=True,
    ),
    _cap(
        "azure.logic_apps.list_triggers",
        "List triggers of a Logic Apps workflow with schedule and state",
        {**SUB_RG, "workflow_name": LOGIC_WORKFLOW},
        ["subscription_id", "resource_group", "workflow_name"],
    ),
    _cap(
        "azure.logic_apps.run_trigger",
        "Fire a Logic Apps trigger now, starting a new run",
        {
            **SUB_RG,
            "workflow_name": LOGIC_WORKFLOW,
            "trigger_name": _from(
                "Trigger name from azure.logic_apps.list_triggers",
                "azure.logic_apps.list_triggers",
            ),
        },
        ["subscription_id", "resource_group", "workflow_name", "trigger_name"],
        destructive=True,
    ),
    _cap(
        "azure.data_factory.list_factories",
        "List Data Factory instances",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.data_factory.list_pipelines",
        "List pipelines in a data factory with their parameter names",
        {**SUB_RG, "factory_name": DATA_FACTORY},
        ["subscription_id", "resource_group", "factory_name"],
    ),
    _cap(
        "azure.data_factory.create_pipeline_run",
        "Start a Data Factory pipeline run",
        {
            **SUB_RG,
            "factory_name": DATA_FACTORY,
            "pipeline_name": ADF_PIPELINE,
            "parameters": {
                "type": "object",
                "description": "Pipeline parameter values keyed by parameter name",
            },
        },
        ["subscription_id", "resource_group", "factory_name", "pipeline_name"],
        destructive=True,
    ),
    _cap(
        "azure.data_factory.get_pipeline_run",
        "Get the status of a Data Factory pipeline run",
        {**SUB_RG, "factory_name": DATA_FACTORY, "run_id": ADF_RUN_ID},
        ["subscription_id", "resource_group", "factory_name", "run_id"],
    ),
    _cap(
        "azure.data_factory.query_pipeline_runs",
        "Find Data Factory pipeline runs updated in a time window",
        {
            **SUB_RG,
            "factory_name": DATA_FACTORY,
            "last_updated_after": _str(
                "Window start as ISO 8601, e.g. 2026-10-01T00:00Z"
            ),
            "last_updated_before": _str(
                "Window end as ISO 8601, e.g. 2026-10-02T00:00Z"
            ),
            "pipeline_name": ADF_PIPELINE,
            "status": _str(
                "Only runs in this status",
                enum=["Queued", "InProgress", "Succeeded", "Failed", "Cancelled"],
            ),
            "continuation_token": _str(
                "Token from a previous call to get the next page"
            ),
        },
        [
            "subscription_id",
            "resource_group",
            "factory_name",
            "last_updated_after",
            "last_updated_before",
        ],
    ),
    _cap(
        "azure.data_factory.cancel_pipeline_run",
        "Cancel a running Data Factory pipeline run",
        {
            **SUB_RG,
            "factory_name": DATA_FACTORY,
            "run_id": ADF_RUN_ID,
            "recursive": {
                "type": "boolean",
                "description": "Also cancel child pipeline runs",
            },
        },
        ["subscription_id", "resource_group", "factory_name", "run_id"],
        destructive=True,
    ),
    _cap(
        "azure.data_factory.list_triggers",
        "List Data Factory triggers with their state and pipelines",
        {**SUB_RG, "factory_name": DATA_FACTORY},
        ["subscription_id", "resource_group", "factory_name"],
    ),
    _cap(
        "azure.data_factory.start_trigger",
        "Start a Data Factory trigger so it schedules pipeline runs",
        {**SUB_RG, "factory_name": DATA_FACTORY, "trigger_name": ADF_TRIGGER},
        ["subscription_id", "resource_group", "factory_name", "trigger_name"],
        destructive=True,
    ),
    _cap(
        "azure.data_factory.stop_trigger",
        "Stop a Data Factory trigger",
        {**SUB_RG, "factory_name": DATA_FACTORY, "trigger_name": ADF_TRIGGER},
        ["subscription_id", "resource_group", "factory_name", "trigger_name"],
        destructive=True,
    ),
    _cap(
        "azure.api_management.list_services",
        "List API Management services with SKU and gateway URL",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.api_management.get_service",
        "Get an API Management service",
        {**SUB_RG, "service_name": APIM_SERVICE},
        ["subscription_id", "resource_group", "service_name"],
    ),
    _cap(
        "azure.api_management.list_apis",
        "List APIs published in an API Management service",
        {**SUB_RG, "service_name": APIM_SERVICE, "top": TOP},
        ["subscription_id", "resource_group", "service_name"],
    ),
    _cap(
        "azure.api_management.get_api",
        "Get an API in an API Management service",
        {**SUB_RG, "service_name": APIM_SERVICE, "api_id": APIM_API},
        ["subscription_id", "resource_group", "service_name", "api_id"],
    ),
    _cap(
        "azure.api_management.list_operations",
        "List the operations (method and URL template) of an API",
        {**SUB_RG, "service_name": APIM_SERVICE, "api_id": APIM_API},
        ["subscription_id", "resource_group", "service_name", "api_id"],
    ),
    _cap(
        "azure.api_management.delete_api",
        "Delete an API from an API Management service",
        {
            **SUB_RG,
            "service_name": APIM_SERVICE,
            "api_id": APIM_API,
            "delete_revisions": {
                "type": "boolean",
                "description": "Also delete every revision of the API",
            },
        },
        ["subscription_id", "resource_group", "service_name", "api_id"],
        destructive=True,
    ),
    _cap(
        "azure.api_management.list_products",
        "List products in an API Management service",
        {**SUB_RG, "service_name": APIM_SERVICE, "top": TOP},
        ["subscription_id", "resource_group", "service_name"],
    ),
    _cap(
        "azure.api_management.list_subscriptions",
        "List API Management subscriptions without their keys",
        {**SUB_RG, "service_name": APIM_SERVICE, "top": TOP},
        ["subscription_id", "resource_group", "service_name"],
    ),
    _cap(
        "azure.api_management.list_backends",
        "List API Management backends without their credentials",
        {**SUB_RG, "service_name": APIM_SERVICE, "top": TOP},
        ["subscription_id", "resource_group", "service_name"],
    ),
    # --- Operations (Automation, Backup, CDN and Front Door, analytics) ---
    _cap(
        "azure.automation.list_accounts",
        "List Azure Automation accounts",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.automation.list_runbooks",
        "List runbooks in an Automation account",
        {**SUB_RG, "account_name": AUTOMATION_ACCOUNT},
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.automation.start_runbook",
        "Start a runbook job in an Automation account",
        {
            **SUB_RG,
            "account_name": AUTOMATION_ACCOUNT,
            "runbook_name": _from(
                "Runbook name from azure.automation.list_runbooks",
                "azure.automation.list_runbooks",
            ),
            "parameters": {
                "type": "object",
                "description": "Runbook parameter values keyed by parameter name",
            },
            "run_on": _str("Hybrid worker group name; omit to run in Azure"),
            "job_name": _str(
                "Job GUID to use as an idempotency key; generated if omitted"
            ),
        },
        ["subscription_id", "resource_group", "account_name", "runbook_name"],
        destructive=True,
    ),
    _cap(
        "azure.automation.list_jobs",
        "List runbook jobs in an Automation account with status",
        {
            **SUB_RG,
            "account_name": AUTOMATION_ACCOUNT,
            "runbook_name": _from(
                "Only jobs of this runbook, from azure.automation.list_runbooks",
                "azure.automation.list_runbooks",
            ),
        },
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.automation.get_job",
        "Get a runbook job with status and exception text",
        {**SUB_RG, "account_name": AUTOMATION_ACCOUNT, "job_name": AUTOMATION_JOB},
        ["subscription_id", "resource_group", "account_name", "job_name"],
    ),
    _cap(
        "azure.automation.stop_job",
        "Stop a running runbook job",
        {**SUB_RG, "account_name": AUTOMATION_ACCOUNT, "job_name": AUTOMATION_JOB},
        ["subscription_id", "resource_group", "account_name", "job_name"],
        destructive=True,
    ),
    _cap(
        "azure.automation.list_job_streams",
        "List output, error and warning stream summaries of a runbook job",
        {
            **SUB_RG,
            "account_name": AUTOMATION_ACCOUNT,
            "job_name": AUTOMATION_JOB,
            "stream_type": _str(
                "Only this stream",
                enum=["Output", "Error", "Warning", "Verbose", "Debug", "Progress"],
            ),
        },
        ["subscription_id", "resource_group", "account_name", "job_name"],
    ),
    _cap(
        "azure.backup.list_vaults",
        "List Recovery Services vaults",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.backup.get_vault",
        "Get a Recovery Services vault with redundancy settings",
        {**SUB_RG, "vault_name": RECOVERY_VAULT},
        ["subscription_id", "resource_group", "vault_name"],
    ),
    _cap(
        "azure.backup.list_policies",
        "List backup policies in a Recovery Services vault",
        {
            **SUB_RG,
            "vault_name": RECOVERY_VAULT,
            "backup_management_type": _str(
                "Only policies of this kind, e.g. AzureIaasVM",
                enum=[
                    "AzureIaasVM",
                    "AzureStorage",
                    "AzureWorkload",
                    "AzureSql",
                    "MAB",
                    "DPM",
                    "AzureBackupServer",
                ],
            ),
        },
        ["subscription_id", "resource_group", "vault_name"],
    ),
    _cap(
        "azure.backup.list_protected_items",
        "List items protected by a vault with last backup status",
        {
            **SUB_RG,
            "vault_name": RECOVERY_VAULT,
            "backup_management_type": _str(
                "Only items of this kind, e.g. AzureIaasVM",
                enum=[
                    "AzureIaasVM",
                    "AzureStorage",
                    "AzureWorkload",
                    "AzureSql",
                    "MAB",
                    "DPM",
                    "AzureBackupServer",
                ],
            ),
        },
        ["subscription_id", "resource_group", "vault_name"],
    ),
    _cap(
        "azure.backup.list_recovery_points",
        "List restore points for a protected item",
        {"protected_item_id": PROTECTED_ITEM_ID},
        ["protected_item_id"],
    ),
    _cap(
        "azure.backup.trigger_backup",
        "Start an on-demand backup of a protected item",
        {
            "protected_item_id": PROTECTED_ITEM_ID,
            "request_type": _str(
                "Backup kind matching the item workload",
                enum=[
                    "IaasVMBackupRequest",
                    "AzureFileShareBackupRequest",
                    "AzureWorkloadBackupRequest",
                ],
                default="IaasVMBackupRequest",
            ),
            "expiry_time": _str("Keep the restore point until this UTC time, ISO 8601"),
            "backup_type": _str(
                "Workload backup type for SQL or SAP HANA items",
                enum=["Full", "Differential", "Log", "CopyOnlyFull"],
            ),
        },
        ["protected_item_id"],
        destructive=True,
    ),
    _cap(
        "azure.backup.list_jobs",
        "List backup and restore jobs in a Recovery Services vault",
        {
            **SUB_RG,
            "vault_name": RECOVERY_VAULT,
            "status": _str(
                "Only jobs in this status",
                enum=[
                    "InProgress",
                    "Completed",
                    "Failed",
                    "CompletedWithWarnings",
                    "Cancelled",
                ],
            ),
            "backup_management_type": _str(
                "Only jobs of this kind, e.g. AzureIaasVM",
                enum=[
                    "AzureIaasVM",
                    "AzureStorage",
                    "AzureWorkload",
                    "AzureSql",
                    "MAB",
                    "DPM",
                    "AzureBackupServer",
                ],
            ),
        },
        ["subscription_id", "resource_group", "vault_name"],
    ),
    _cap(
        "azure.cdn.list_profiles",
        "List Azure CDN and Front Door profiles",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.cdn.list_endpoints",
        "List endpoints of a classic Azure CDN profile",
        {**SUB_RG, "profile_name": CDN_PROFILE},
        ["subscription_id", "resource_group", "profile_name"],
    ),
    _cap(
        "azure.cdn.purge_endpoint",
        "Purge cached content from a classic Azure CDN endpoint",
        {
            **SUB_RG,
            "profile_name": CDN_PROFILE,
            "endpoint_name": _from(
                "Endpoint name from azure.cdn.list_endpoints",
                "azure.cdn.list_endpoints",
            ),
            "content_paths": CONTENT_PATHS,
        },
        [
            "subscription_id",
            "resource_group",
            "profile_name",
            "endpoint_name",
            "content_paths",
        ],
        destructive=True,
    ),
    _cap(
        "azure.cdn.list_afd_endpoints",
        "List endpoints of an Azure Front Door Standard or Premium profile",
        {**SUB_RG, "profile_name": CDN_PROFILE},
        ["subscription_id", "resource_group", "profile_name"],
    ),
    _cap(
        "azure.cdn.purge_afd_endpoint",
        "Purge cached content from an Azure Front Door endpoint",
        {
            **SUB_RG,
            "profile_name": CDN_PROFILE,
            "endpoint_name": _from(
                "Endpoint name from azure.cdn.list_afd_endpoints",
                "azure.cdn.list_afd_endpoints",
            ),
            "content_paths": CONTENT_PATHS,
            "domains": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only purge these host names; omit for all domains",
            },
        },
        [
            "subscription_id",
            "resource_group",
            "profile_name",
            "endpoint_name",
            "content_paths",
        ],
        destructive=True,
    ),
    _cap(
        "azure.cdn.list_custom_domains",
        "List custom domains of a Front Door profile with validation state",
        {**SUB_RG, "profile_name": CDN_PROFILE},
        ["subscription_id", "resource_group", "profile_name"],
    ),
    _cap(
        "azure.synapse.list_workspaces",
        "List Azure Synapse Analytics workspaces",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.synapse.list_sql_pools",
        "List dedicated SQL pools in a Synapse workspace with status",
        {**SUB_RG, "workspace_name": SYNAPSE_WORKSPACE},
        ["subscription_id", "resource_group", "workspace_name"],
    ),
    _cap(
        "azure.synapse.pause_sql_pool",
        "Pause a dedicated SQL pool to stop compute billing",
        {**SUB_RG, "workspace_name": SYNAPSE_WORKSPACE, "sql_pool_name": SQL_POOL},
        ["subscription_id", "resource_group", "workspace_name", "sql_pool_name"],
        destructive=True,
    ),
    _cap(
        "azure.synapse.resume_sql_pool",
        "Resume a paused dedicated SQL pool (billed)",
        {**SUB_RG, "workspace_name": SYNAPSE_WORKSPACE, "sql_pool_name": SQL_POOL},
        ["subscription_id", "resource_group", "workspace_name", "sql_pool_name"],
        destructive=True,
    ),
    _cap(
        "azure.databricks.list_workspaces",
        "List Azure Databricks workspaces with their URLs",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.batch.list_accounts",
        "List Azure Batch accounts with core quotas",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.batch.list_pools",
        "List pools in a Batch account with node counts",
        {
            **SUB_RG,
            "account_name": _from(
                "Batch account name from azure.batch.list_accounts",
                "azure.batch.list_accounts",
            ),
        },
        ["subscription_id", "resource_group", "account_name"],
    ),
    _cap(
        "azure.machine_learning.list_workspaces",
        "List Azure Machine Learning workspaces",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.machine_learning.list_computes",
        "List compute targets in a Machine Learning workspace",
        {
            **SUB_RG,
            "workspace_name": _from(
                "Workspace name from azure.machine_learning.list_workspaces",
                "azure.machine_learning.list_workspaces",
            ),
        },
        ["subscription_id", "resource_group", "workspace_name"],
    ),
    # --- RBAC custom roles and PIM, log and activity alert rules, cost exports ---
    _cap(
        "azure.rbac.create_role_definition",
        "Create or update a custom RBAC role",
        {
            "role_name": _str("Display name for the custom role"),
            "description": _str("What the role allows"),
            "assignable_scopes": {
                **STRING_LIST,
                "description": "Scopes where the role can be assigned, e.g. /subscriptions/{id}",
            },
            "actions": PERMISSION_LIST,
            "not_actions": {
                **PERMISSION_LIST,
                "description": "Control-plane operations to exclude",
            },
            "data_actions": {
                **PERMISSION_LIST,
                "description": "Data-plane operations to allow",
            },
            "not_data_actions": {
                **PERMISSION_LIST,
                "description": "Data-plane operations to exclude",
            },
            "role_definition_name": _str(
                "Existing custom role GUID to update; a new GUID is generated if omitted"
            ),
        },
        ["role_name", "assignable_scopes"],
        destructive=True,
    ),
    _cap(
        "azure.rbac.delete_role_definition",
        "Delete a custom RBAC role that has no assignments",
        {
            "role_definition_id": _from(
                "Custom role ID from azure.rbac.list_role_definitions",
                "azure.rbac.list_role_definitions",
            )
        },
        ["role_definition_id"],
        destructive=True,
    ),
    _cap(
        "azure.rbac.list_deny_assignments",
        "List deny assignments that block actions at a scope",
        {"scope": ARM_SCOPE},
        ["scope"],
    ),
    _cap(
        "azure.rbac.list_eligible_roles",
        "List PIM eligible role assignments at a scope",
        {
            "scope": ARM_SCOPE,
            "mine_only": {
                "type": "boolean",
                "description": "Only roles the signed-in user is eligible for",
            },
        },
        ["scope"],
    ),
    _cap(
        "azure.rbac.list_active_role_schedules",
        "List active PIM role assignments at a scope with end times",
        {
            "scope": ARM_SCOPE,
            "mine_only": {
                "type": "boolean",
                "description": "Only roles active for the signed-in user",
            },
        },
        ["scope"],
    ),
    _cap(
        "azure.rbac.activate_eligible_role",
        "Activate a PIM eligible role for the signed-in user for a time",
        {
            "scope": _str(
                "Scope of the eligible role, from azure.rbac.list_eligible_roles"
            ),
            "role_definition_id": _str(
                "Role definition ID from azure.rbac.list_eligible_roles"
            ),
            "principal_id": _str("Your object ID, from azure.rbac.list_eligible_roles"),
            "justification": _str("Reason for activating, kept in the audit log"),
            "duration": _str(
                "How long to stay active, e.g. PT8H or PT30M", default="PT8H"
            ),
            "eligibility_schedule_id": _str(
                "Eligibility schedule ID from azure.rbac.list_eligible_roles"
            ),
            "request_name": GUID_NAME,
        },
        ["scope", "role_definition_id", "principal_id", "justification"],
        destructive=True,
    ),
    _cap(
        "azure.monitor.create_log_alert_rule",
        "Create or replace a log search alert on a workspace or resource",
        {
            **SUB_RG,
            "rule_name": _str(
                "Rule name, up to 260 characters; avoid / \\ % # ? & : < > *"
            ),
            "location": LOCATION,
            "scope_resource_id": _str(
                "Log Analytics workspace or resource ID the query runs against"
            ),
            "query": _str("KQL query whose row count is compared to the threshold"),
            "operator": _str(
                "Comparison of the row count to the threshold",
                enum=[
                    "GreaterThan",
                    "GreaterThanOrEqual",
                    "LessThan",
                    "LessThanOrEqual",
                    "Equals",
                ],
                default="GreaterThan",
            ),
            "threshold": {
                "type": "number",
                "default": 0,
                "description": "Row count that fires the alert",
            },
            "severity": {
                "type": "integer",
                "minimum": 0,
                "maximum": 4,
                "default": 3,
                "description": "0 is critical, 4 is verbose",
            },
            "evaluation_frequency": _str("How often to run, e.g. PT5M or PT1H"),
            "window_size": _str("Time range the query covers, e.g. PT5M or PT1H"),
            "action_group_ids": ACTION_GROUP_IDS,
            "auto_mitigate": {
                "type": "boolean",
                "default": True,
                "description": "Resolve the alert when the condition clears",
            },
            "description": _str("What the alert means"),
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "rule_name",
            "location",
            "scope_resource_id",
            "query",
        ],
        destructive=True,
    ),
    _cap(
        "azure.monitor.create_activity_log_alert_rule",
        "Create or replace an activity log alert, e.g. on deletes or health events",
        {
            **SUB_RG,
            "rule_name": _str(
                "Rule name, up to 260 characters; avoid / \\ % # ? & : < > *"
            ),
            "scope": _str("Subscription, resource group or resource the alert watches"),
            "category": _str(
                "Activity log category to match",
                enum=[
                    "Administrative",
                    "ServiceHealth",
                    "ResourceHealth",
                    "Alert",
                    "Autoscale",
                    "Policy",
                    "Recommendation",
                    "Security",
                ],
            ),
            "operation_name": _str(
                "Operation to match, e.g. Microsoft.Compute/virtualMachines/delete"
            ),
            "level": _str(
                "Event level to match",
                enum=["Critical", "Error", "Warning", "Informational", "Verbose"],
            ),
            "status": _str("Event status to match, e.g. Succeeded or Failed"),
            "resource_id": _str("Only events on this resource ID"),
            "action_group_ids": ACTION_GROUP_IDS,
            "description": _str("What the alert means"),
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "rule_name",
            "scope",
            "category",
            "action_group_ids",
        ],
        destructive=True,
    ),
    _cap(
        "azure.cost.create_export",
        "Create or replace a scheduled Cost Management export to blob storage",
        {
            "scope": COST_SCOPE,
            "export_name": _str("Export name, unique in the scope"),
            "recurrence": _str(
                "How often to export",
                enum=["Daily", "Weekly", "Monthly", "Annually"],
                default="Daily",
            ),
            "from_date": _str("Schedule start as ISO 8601, e.g. 2026-11-01T00:00:00Z"),
            "to_date": _str("Schedule end as ISO 8601, e.g. 2027-11-01T00:00:00Z"),
            "export_type": _str(
                "Cost view to export",
                enum=["ActualCost", "AmortizedCost", "Usage"],
                default="ActualCost",
            ),
            "timeframe": _str(
                "Period each run covers",
                enum=[
                    "MonthToDate",
                    "TheLastMonth",
                    "WeekToDate",
                    "BillingMonthToDate",
                    "TheLastBillingMonth",
                ],
                default="MonthToDate",
            ),
            "storage_account_id": _str(
                "Storage account ID from azure.storage_accounts.list"
            ),
            "container": _str("Blob container that receives the files"),
            "root_folder_path": _str("Folder inside the container, e.g. exports/daily"),
        },
        [
            "scope",
            "export_name",
            "from_date",
            "to_date",
            "storage_account_id",
            "container",
        ],
        destructive=True,
    ),
    _cap(
        "azure.cost.delete_export",
        "Delete a Cost Management export schedule",
        {
            "scope": COST_SCOPE,
            "export_name": _from(
                "Export name from azure.cost.list_exports", "azure.cost.list_exports"
            ),
        },
        ["scope", "export_name"],
        destructive=True,
    ),
    _cap(
        "azure.cost.list_reservation_orders",
        "List reservation orders the signed-in user can see, with terms and expiry",
    ),
    _cap(
        "azure.cost.list_savings_plan_orders",
        "List savings plan orders the signed-in user can see, with terms and expiry",
    ),
    # --- Disk encryption, capacity, galleries, VPN gateways, network policies ---
    _cap(
        "azure.disk_encryption_sets.list",
        "List disk encryption sets and the Key Vault keys they use",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.capacity_reservation_groups.list",
        "List on-demand capacity reservation groups",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.vm_scale_sets.update",
        "Change a scale set's VM size, upgrade policy or tags",
        {
            **SUB_RG,
            "scale_set_name": SCALE_SET_NAME,
            "sku_name": _str(
                "New VM size from azure.compute.list_vm_sizes, e.g. Standard_D4s_v5"
            ),
            "upgrade_mode": _str(
                "How model changes roll out to instances",
                enum=["Automatic", "Manual", "Rolling"],
            ),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "scale_set_name"],
        destructive=True,
    ),
    _cap(
        "azure.galleries.create_image_version",
        "Publish a gallery image version from a VM or managed image",
        {
            **SUB_RG,
            "gallery_name": GALLERY_NAME,
            "image_name": _from(
                "Image definition name from azure.galleries.list_images",
                "azure.galleries.list_images",
            ),
            "version_name": _str("Semantic version for the image, e.g. 1.0.0"),
            "location": LOCATION,
            "source_id": _str(
                "ID of a generalized VM or managed image from azure.resources.list"
            ),
            "target_regions": {
                **STRING_LIST,
                "description": "Regions to replicate to; defaults to location",
            },
            "replica_count": {
                "type": "integer",
                "minimum": 1,
                "maximum": 100,
                "default": 1,
                "description": "Replicas per region",
            },
            "exclude_from_latest": {
                "type": "boolean",
                "description": "Skip this version when deploying the latest version",
            },
            "end_of_life_date": _str("End-of-life date as ISO 8601, e.g. 2027-12-31"),
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "gallery_name",
            "image_name",
            "version_name",
            "location",
            "source_id",
        ],
        destructive=True,
    ),
    _cap(
        "azure.virtual_network_gateways.list",
        "List VPN and ExpressRoute gateways in a resource group",
        SUB_RG,
        ["subscription_id", "resource_group"],
    ),
    _cap(
        "azure.virtual_network_gateways.reset",
        "Reset a VPN gateway, briefly dropping its tunnels",
        {**SUB_RG, "gateway_name": VNET_GATEWAY_NAME},
        ["subscription_id", "resource_group", "gateway_name"],
        destructive=True,
    ),
    _cap(
        "azure.virtual_network_gateways.list_connections",
        "List gateway connections with status and traffic, without shared keys",
        SUB_RG,
        ["subscription_id", "resource_group"],
    ),
    _cap(
        "azure.express_route_circuits.list",
        "List ExpressRoute circuits with provider and bandwidth",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.firewall_policies.list",
        "List Azure Firewall policies",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.waf_policies.list",
        "List Application Gateway WAF policies with mode and rule sets",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.ddos_protection_plans.list",
        "List DDoS protection plans and the networks they cover",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    _cap(
        "azure.private_link_services.list",
        "List Private Link services with alias and connection states",
        SUB_RG_OPTIONAL,
        ["subscription_id"],
    ),
    # --- App Service plans and slots, ACR tasks, AKS maintenance, container writes ---
    _cap(
        "azure.app_service_plans.get",
        "Get an App Service plan with SKU and worker count",
        {**SUB_RG, "plan_name": APP_SERVICE_PLAN},
        ["subscription_id", "resource_group", "plan_name"],
    ),
    _cap(
        "azure.app_service_plans.scale",
        "Change an App Service plan's pricing tier or instance count (billed)",
        {
            **SUB_RG,
            "plan_name": APP_SERVICE_PLAN,
            "sku_name": _str("New pricing tier, e.g. B1, P1v3 or EP1"),
            "capacity": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of workers the plan runs",
            },
        },
        ["subscription_id", "resource_group", "plan_name"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.delete",
        "Delete a web or function app and its slots",
        {
            **SUB_RG,
            "name": WEB_APP_NAME,
            "delete_empty_plan": {
                "type": "boolean",
                "description": "Also delete the App Service plan if no apps remain",
            },
        },
        ["subscription_id", "resource_group", "name"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.create_slot",
        "Create a deployment slot on a web app",
        {
            **SUB_RG,
            "name": WEB_APP_NAME,
            "slot": _str(
                "New slot name, e.g. staging; becomes part of the slot host name"
            ),
            "clone_settings": {
                "type": "boolean",
                "description": "Copy configuration from the production slot",
            },
        },
        ["subscription_id", "resource_group", "name", "slot"],
        destructive=True,
    ),
    _cap(
        "azure.web_apps.delete_slot",
        "Delete a deployment slot",
        {**SUB_RG, "name": WEB_APP_NAME, "slot": SLOT_NAME},
        ["subscription_id", "resource_group", "name", "slot"],
        destructive=True,
    ),
    _cap(
        "azure.container_registry.list_tasks",
        "List ACR Tasks defined on a registry",
        {**SUB_RG, "registry_name": REGISTRY_NAME},
        ["subscription_id", "resource_group", "registry_name"],
    ),
    _cap(
        "azure.container_registry.list_runs",
        "List recent ACR Task runs with status and pushed images",
        {
            **SUB_RG,
            "registry_name": REGISTRY_NAME,
            "status": _str(
                "Only runs in this status",
                enum=[
                    "Queued",
                    "Started",
                    "Running",
                    "Succeeded",
                    "Failed",
                    "Canceled",
                ],
            ),
            "top": {**TOP, "maximum": 100},
        },
        ["subscription_id", "resource_group", "registry_name"],
    ),
    _cap(
        "azure.container_registry.run_task",
        "Run an ACR Task now, e.g. to rebuild and push an image",
        {
            **SUB_RG,
            "registry_name": REGISTRY_NAME,
            "task_name": _from(
                "Task name from azure.container_registry.list_tasks",
                "azure.container_registry.list_tasks",
            ),
        },
        ["subscription_id", "resource_group", "registry_name", "task_name"],
        destructive=True,
    ),
    _cap(
        "azure.aks.list_maintenance_configurations",
        "List planned maintenance windows of an AKS cluster",
        {**SUB_RG, "cluster_name": AKS_CLUSTER},
        ["subscription_id", "resource_group", "cluster_name"],
    ),
    _cap(
        "azure.container_apps.update",
        "Deploy a new image or change replica limits on a container app",
        {
            **SUB_RG,
            "app_name": CONTAINER_APP,
            "image": _str("New image, e.g. myacr.azurecr.io/api:1.4.2"),
            "container_name": _str(
                "Container to update from azure.container_apps.get; defaults to first"
            ),
            "min_replicas": {
                "type": "integer",
                "minimum": 0,
                "description": "Minimum replicas; 0 allows scale to zero",
            },
            "max_replicas": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum replicas",
            },
        },
        ["subscription_id", "resource_group", "app_name"],
        destructive=True,
    ),
    _cap(
        "azure.container_instances.create",
        "Create or replace a single-container group from a public image",
        {
            **SUB_RG,
            "group_name": _str(
                "Group name, 1 to 63 lowercase letters, digits and single hyphens"
            ),
            "location": LOCATION,
            "image": _str(
                "Container image, e.g. mcr.microsoft.com/azuredocs/aci-helloworld"
            ),
            "container_name": _str("Container name; defaults to the group name"),
            "cpu": {
                "type": "number",
                "minimum": 0.1,
                "default": 1,
                "description": "CPU cores",
            },
            "memory_gb": {
                "type": "number",
                "minimum": 0.1,
                "default": 1.5,
                "description": "Memory in GB",
            },
            "ports": {
                "type": "array",
                "items": {"type": "integer"},
                "description": "TCP ports the container listens on, e.g. [80]",
            },
            "public_ip": {
                "type": "boolean",
                "description": "Expose the ports on a public IP address",
            },
            "dns_name_label": _str("DNS label for the public IP, e.g. my-demo"),
            "environment": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "Plain environment variables; do not put secrets here",
            },
            "command": {
                **STRING_LIST,
                "description": 'Command override, e.g. ["python", "app.py"]',
            },
            "os_type": _str("Container OS", enum=["Linux", "Windows"], default="Linux"),
            "restart_policy": _str(
                "When to restart the container",
                enum=["Always", "OnFailure", "Never"],
                default="Always",
            ),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "group_name", "location", "image"],
        destructive=True,
    ),
    # --- SQL HA and security, Cosmos throughput, Redis, flexible server writes ---
    _cap(
        "azure.sql.list_failover_groups",
        "List auto-failover groups on an Azure SQL server with replication role",
        {**SUB_RG, "server_name": SQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.sql.failover_group",
        "Fail over a SQL failover group so this secondary server becomes primary",
        {
            **SUB_RG,
            "server_name": _from(
                "Secondary server name from azure.sql.list_servers",
                "azure.sql.list_servers",
            ),
            "failover_group_name": _from(
                "Failover group name from azure.sql.list_failover_groups",
                "azure.sql.list_failover_groups",
            ),
            "allow_data_loss": {
                "type": "boolean",
                "description": "Force failover even if recent writes would be lost",
            },
        },
        ["subscription_id", "resource_group", "server_name", "failover_group_name"],
        destructive=True,
    ),
    _cap(
        "azure.sql.get_transparent_data_encryption",
        "Check whether transparent data encryption is on for a SQL database",
        {**SUB_RG, "server_name": SQL_SERVER, "database_name": SQL_DATABASE},
        ["subscription_id", "resource_group", "server_name", "database_name"],
    ),
    _cap(
        "azure.sql.get_auditing_settings",
        "Get server-level auditing settings for an Azure SQL server",
        {**SUB_RG, "server_name": SQL_SERVER},
        ["subscription_id", "resource_group", "server_name"],
    ),
    _cap(
        "azure.cosmos_db.get_throughput",
        "Get provisioned RU/s for a Cosmos DB NoSQL database or container",
        {
            **SUB_RG,
            "account_name": COSMOS_ACCOUNT,
            "database_name": _from(
                "Database name from azure.cosmos_db.list_sql_databases",
                "azure.cosmos_db.list_sql_databases",
            ),
            "container_name": _from(
                "Container from azure.cosmos_db.list_sql_containers; omit for database",
                "azure.cosmos_db.list_sql_containers",
            ),
        },
        ["subscription_id", "resource_group", "account_name", "database_name"],
    ),
    _cap(
        "azure.cosmos_db.update_throughput",
        "Change RU/s on a Cosmos DB NoSQL database or container (billed)",
        {
            **SUB_RG,
            "account_name": COSMOS_ACCOUNT,
            "database_name": _from(
                "Database name from azure.cosmos_db.list_sql_databases",
                "azure.cosmos_db.list_sql_databases",
            ),
            "container_name": _from(
                "Container from azure.cosmos_db.list_sql_containers; omit for database",
                "azure.cosmos_db.list_sql_containers",
            ),
            "throughput": {
                "type": "integer",
                "minimum": 400,
                "description": "Manual RU/s; use this or autoscale_max_throughput",
            },
            "autoscale_max_throughput": {
                "type": "integer",
                "minimum": 1000,
                "description": "Autoscale ceiling in RU/s; use this or throughput",
            },
        },
        ["subscription_id", "resource_group", "account_name", "database_name"],
        destructive=True,
    ),
    _cap(
        "azure.redis.update",
        "Scale a Redis cache or change its TLS, port or network settings",
        {
            **SUB_RG,
            "cache_name": REDIS_CACHE,
            "sku_name": _str("Tier", enum=["Basic", "Standard", "Premium"]),
            "family": _str(
                "SKU family: C for Basic or Standard, P for Premium", enum=["C", "P"]
            ),
            "capacity": {
                "type": "integer",
                "minimum": 0,
                "maximum": 6,
                "description": "Size within the family, 0 to 6 for C, 1 to 5 for P",
            },
            "non_ssl_port_enabled": {
                "type": "boolean",
                "description": "Open the unencrypted port 6379",
            },
            "minimum_tls_version": _str(
                "Lowest TLS version accepted", enum=["1.0", "1.1", "1.2"]
            ),
            "public_network_access": _str(
                "Allow access from the public internet", enum=["Enabled", "Disabled"]
            ),
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "cache_name"],
        destructive=True,
    ),
    _cap(
        "azure.redis.list_firewall_rules",
        "List IP firewall rules on a Redis cache",
        {**SUB_RG, "cache_name": REDIS_CACHE},
        ["subscription_id", "resource_group", "cache_name"],
    ),
    _cap(
        "azure.redis.create_firewall_rule",
        "Create or replace an IP firewall rule on a Redis cache",
        {**SUB_RG, "cache_name": REDIS_CACHE, **FIREWALL_RULE_PROPS},
        [
            "subscription_id",
            "resource_group",
            "cache_name",
            "rule_name",
            "start_ip_address",
            "end_ip_address",
        ],
        destructive=True,
    ),
    _cap(
        "azure.redis.delete_firewall_rule",
        "Delete an IP firewall rule from a Redis cache",
        {
            **SUB_RG,
            "cache_name": REDIS_CACHE,
            "rule_name": _from(
                "Rule name from azure.redis.list_firewall_rules",
                "azure.redis.list_firewall_rules",
            ),
        },
        ["subscription_id", "resource_group", "cache_name", "rule_name"],
        destructive=True,
    ),
    _cap(
        "azure.postgresql.create_server",
        "Create a PostgreSQL flexible server (billed)",
        {
            **SUB_RG,
            "server_name": _str(
                "Server name, 3 to 63 lowercase letters, digits, hyphens; part of the host name"
            ),
            "location": LOCATION,
            "sku_name": _str("Compute size, e.g. Standard_B1ms"),
            "tier": _str(
                "Compute tier", enum=["Burstable", "GeneralPurpose", "MemoryOptimized"]
            ),
            "version": _str("Major version, e.g. 16"),
            "administrator_login": _str("Admin user name to create"),
            "administrator_password": _str("Admin password to set; never returned"),
            "storage_size_gb": {
                "type": "integer",
                "minimum": 20,
                "description": "Storage in GB",
            },
            "backup_retention_days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 35,
                "description": "Days of point-in-time restore",
            },
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "server_name",
            "location",
            "sku_name",
            "tier",
            "administrator_login",
            "administrator_password",
        ],
        destructive=True,
    ),
    _cap(
        "azure.postgresql.update_server",
        "Scale a PostgreSQL flexible server or change storage, backups or tags",
        {
            **SUB_RG,
            "server_name": POSTGRES_SERVER,
            "sku_name": _str("New compute size, e.g. Standard_D2ds_v4; needs tier"),
            "tier": _str(
                "Compute tier", enum=["Burstable", "GeneralPurpose", "MemoryOptimized"]
            ),
            "storage_size_gb": {
                "type": "integer",
                "minimum": 20,
                "description": "Storage in GB; can only grow",
            },
            "backup_retention_days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 35,
                "description": "Days of point-in-time restore",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "server_name"],
        destructive=True,
    ),
    _cap(
        "azure.mysql.create_server",
        "Create a MySQL flexible server (billed)",
        {
            **SUB_RG,
            "server_name": _str(
                "Server name, 3 to 63 lowercase letters, digits, hyphens; part of the host name"
            ),
            "location": LOCATION,
            "sku_name": _str("Compute size, e.g. Standard_B1ms"),
            "tier": _str(
                "Compute tier", enum=["Burstable", "GeneralPurpose", "BusinessCritical"]
            ),
            "version": _str("Major version, e.g. 8.0.21"),
            "administrator_login": _str("Admin user name to create"),
            "administrator_password": _str("Admin password to set; never returned"),
            "storage_size_gb": {
                "type": "integer",
                "minimum": 20,
                "description": "Storage in GB",
            },
            "backup_retention_days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 35,
                "description": "Days of point-in-time restore",
            },
            "tags": TAGS,
        },
        [
            "subscription_id",
            "resource_group",
            "server_name",
            "location",
            "sku_name",
            "tier",
            "administrator_login",
            "administrator_password",
        ],
        destructive=True,
    ),
    _cap(
        "azure.mysql.update_server",
        "Scale a MySQL flexible server or change storage, backups or tags",
        {
            **SUB_RG,
            "server_name": MYSQL_SERVER,
            "sku_name": _str("New compute size, e.g. Standard_D2ds_v4; needs tier"),
            "tier": _str(
                "Compute tier", enum=["Burstable", "GeneralPurpose", "BusinessCritical"]
            ),
            "storage_size_gb": {
                "type": "integer",
                "minimum": 20,
                "description": "Storage in GB; can only grow",
            },
            "backup_retention_days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 35,
                "description": "Days of point-in-time restore",
            },
            "tags": TAGS,
        },
        ["subscription_id", "resource_group", "server_name"],
        destructive=True,
    ),
]

_SCOPE_OPTIONS = next(
    c for c in CAPABILITIES if c["capability_id"] == "azure.subscriptions.list"
)["scope_options"]
_SCOPE_OPTIONS[0]["capabilities"] = [
    c["capability_id"]
    for c in CAPABILITIES
    if SCOPE_ARM_USER_IMPERSONATION in c["required_scopes"]
]
_SCOPE_OPTIONS.append(
    {
        "scope": SCOPE_KEYVAULT_USER_IMPERSONATION,
        "label": "Read and manage Key Vault secrets, keys and certificates",
        "capabilities": [
            c["capability_id"]
            for c in CAPABILITIES
            if SCOPE_KEYVAULT_USER_IMPERSONATION in c["required_scopes"]
        ],
        "default": False,
    }
)
