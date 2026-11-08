"""MongoDB Atlas capability declarations.

Atlas uses HTTP Digest auth with a public/private API key pair scoped at the
org or project. Permissions live on the API key itself (Project Owner, Read
Only, etc.) so capability-level deny is the operator's main lever. Destructive
capabilities are flagged ``destructive: True`` so the agent confirms with the
user before pausing/deleting clusters or rotating users.
"""

_ORG_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_organizations",
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].name",
    "description": "Atlas organization id.",
}

_GROUP_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_projects",
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].name",
    "description": "Atlas project id (the legacy 'group' id in Atlas URLs).",
}

_CLUSTER_NAME = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_clusters",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "description": "Cluster name within the selected project.",
}

_SNAPSHOT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_backups",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].description",
    "description": "Snapshot id to restore from.",
}


_PAGE_NUM = {
    "type": "integer",
    "minimum": 1,
    "default": 1,
    "description": "Page number (1-based).",
}
_ITEMS_PER_PAGE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 500,
    "default": 100,
    "description": "Items per page (max 500).",
}

_NODE_SPEC = {
    "type": "object",
    "properties": {
        "instance_size": {
            "type": "string",
            "enum": [
                "M10",
                "M20",
                "M30",
                "M40",
                "M50",
                "M60",
                "M80",
                "M140",
                "M200",
                "M300",
                "M400",
                "M700",
            ],
            "description": "Atlas tier for the node group (M10 and up).",
        },
        "node_count": {
            "type": "integer",
            "minimum": 0,
            "description": "Number of nodes of this kind in the region.",
        },
        "disk_size_gb": {
            "type": "number",
            "minimum": 10,
            "description": "Disk size per node in GB.",
        },
    },
}

_REGION_CONFIG = {
    "type": "object",
    "required": ["provider_name", "region_name", "priority"],
    "properties": {
        "provider_name": {
            "type": "string",
            "enum": ["AWS", "AZURE", "GCP", "TENANT"],
            "description": "Cloud provider for this region.",
        },
        "region_name": {
            "type": "string",
            "description": "Atlas region name (e.g. US_EAST_1, not us-east-1).",
        },
        "priority": {
            "type": "integer",
            "minimum": 0,
            "maximum": 7,
            "description": "Election priority (7=primary preferred, 0=read-only).",
        },
        "electable_specs": _NODE_SPEC,
        "read_only_specs": _NODE_SPEC,
        "analytics_specs": _NODE_SPEC,
    },
}

_REPLICATION_SPEC = {
    "type": "object",
    "properties": {
        "zone_name": {
            "type": "string",
            "description": "Zone label for geo-sharded clusters.",
        },
        "region_configs": {
            "type": "array",
            "minItems": 1,
            "items": _REGION_CONFIG,
        },
    },
}

_ROLE = {
    "type": "object",
    "required": ["database_name", "role_name"],
    "properties": {
        "database_name": {
            "type": "string",
            "description": "Database the role applies to (use 'admin' for built-ins).",
        },
        "collection_name": {
            "type": "string",
            "description": "Optional collection to scope the role to.",
        },
        "role_name": {
            "type": "string",
            "enum": [
                "atlasAdmin",
                "readWriteAnyDatabase",
                "readAnyDatabase",
                "backup",
                "clusterMonitor",
                "dbAdmin",
                "dbAdminAnyDatabase",
                "enableSharding",
                "read",
                "readWrite",
                "restore",
            ],
            "description": "Built-in MongoDB role name.",
        },
    },
}

_SCOPE = {
    "type": "object",
    "required": ["name", "type"],
    "properties": {
        "name": {
            "type": "string",
            "description": "Name of the cluster or data lake to scope this user to.",
        },
        "type": {
            "type": "string",
            "enum": ["CLUSTER", "DATA_LAKE"],
            "description": "Scope target type.",
        },
    },
}

_ACCESS_ENTRY = {
    "type": "object",
    "properties": {
        "ip_address": {
            "type": "string",
            "description": "Single IPv4/IPv6 address to allow.",
        },
        "cidr_block": {
            "type": "string",
            "description": "CIDR block to allow (e.g. 10.0.0.0/16).",
        },
        "aws_security_group": {
            "type": "string",
            "description": "AWS security group id when the project is peered to a VPC.",
        },
        "comment": {
            "type": "string",
            "description": "Free-form note shown in the Atlas UI.",
        },
        "delete_after_date": {
            "type": "string",
            "format": "date-time",
            "description": "ISO 8601 timestamp; entry auto-expires after this time.",
        },
    },
}


CAPABILITIES = [
    {
        "capability_id": "mongodb_atlas.list_organizations",
        "provider": "mongodb_atlas",
        "description": "List Atlas organizations visible to the API key.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Filter to organizations whose name matches this value.",
                },
                "page_num": _PAGE_NUM,
                "items_per_page": _ITEMS_PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.list_projects",
        "provider": "mongodb_atlas",
        "description": "List Atlas projects (called groups in the API URL).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_num": _PAGE_NUM,
                "items_per_page": _ITEMS_PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.get_project",
        "provider": "mongodb_atlas",
        "description": "Get one Atlas project by id.",
        "parameter_schema": {
            "type": "object",
            "required": ["group_id"],
            "properties": {"group_id": _GROUP_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.create_project",
        "provider": "mongodb_atlas",
        "description": "Create a new Atlas project in an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "org_id"],
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Project name shown in the Atlas UI.",
                },
                "org_id": _ORG_ID,
                "with_default_alerts_settings": {
                    "type": "boolean",
                    "default": True,
                    "description": "Seed default alert configurations for the project.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.list_clusters",
        "provider": "mongodb_atlas",
        "description": "List clusters in a project. Connection strings are omitted; use get_cluster to fetch them.",
        "parameter_schema": {
            "type": "object",
            "required": ["group_id"],
            "properties": {
                "group_id": _GROUP_ID,
                "page_num": _PAGE_NUM,
                "items_per_page": _ITEMS_PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.get_cluster",
        "provider": "mongodb_atlas",
        "description": "Get one cluster. Connection strings are stripped from the response.",
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "cluster_name"],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.create_cluster",
        "provider": "mongodb_atlas",
        "description": "Create a dedicated Atlas cluster (M10 and up).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "group_id",
                "name",
                "cluster_type",
                "replication_specs",
            ],
            "properties": {
                "group_id": _GROUP_ID,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Cluster name (unique within the project).",
                },
                "cluster_type": {
                    "type": "string",
                    "enum": ["REPLICASET", "SHARDED", "GEOSHARDED"],
                    "description": "Topology: REPLICASET, SHARDED, or GEOSHARDED.",
                },
                "mongo_db_major_version": {
                    "type": "string",
                    "enum": ["6.0", "7.0", "8.0"],
                    "description": "Major MongoDB version to provision.",
                },
                "backup_enabled": {
                    "type": "boolean",
                    "default": True,
                    "description": "Enable cloud backup snapshots.",
                },
                "termination_protection_enabled": {
                    "type": "boolean",
                    "default": False,
                    "description": "Block deletion until protection is disabled.",
                },
                "replication_specs": {
                    "type": "array",
                    "minItems": 1,
                    "items": _REPLICATION_SPEC,
                    "description": "One spec per zone; each holds the per-region node layout.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.update_cluster",
        "provider": "mongodb_atlas",
        "description": "Patch a cluster (resize, version bump, toggle backup, etc.).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "cluster_name"],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
                "patch": {
                    "type": "object",
                    "description": "Subset of the Atlas cluster JSON to merge (camelCase fields, e.g. mongoDBMajorVersion).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.delete_cluster",
        "provider": "mongodb_atlas",
        "description": "Delete a cluster. Irreversible; data is wiped.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "cluster_name"],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.pause_cluster",
        "provider": "mongodb_atlas",
        "description": "Pause a cluster to stop compute billing (M10+ only).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "cluster_name"],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.resume_cluster",
        "provider": "mongodb_atlas",
        "description": "Resume a paused cluster and restart compute billing.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "cluster_name"],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.list_database_users",
        "provider": "mongodb_atlas",
        "description": "List database users in a project. Passwords are dropped from the response.",
        "parameter_schema": {
            "type": "object",
            "required": ["group_id"],
            "properties": {
                "group_id": _GROUP_ID,
                "page_num": _PAGE_NUM,
                "items_per_page": _ITEMS_PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.create_database_user",
        "provider": "mongodb_atlas",
        "description": "Create a database user with one or more built-in roles.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "group_id",
                "username",
                "database_name",
                "roles",
            ],
            "properties": {
                "group_id": _GROUP_ID,
                "username": {
                    "type": "string",
                    "description": "Username for SCRAM auth (or AWS IAM ARN when aws_iam_type is set).",
                },
                "password": {
                    "type": "string",
                    "description": "SCRAM password. Required unless aws_iam_type or x509_type is set.",
                },
                "database_name": {
                    "type": "string",
                    "enum": ["admin", "$external"],
                    "default": "admin",
                    "description": "Auth database: admin for SCRAM, $external for IAM or X.509.",
                },
                "aws_iam_type": {
                    "type": "string",
                    "enum": ["NONE", "USER", "ROLE"],
                    "default": "NONE",
                    "description": "AWS IAM auth mode.",
                },
                "x509_type": {
                    "type": "string",
                    "enum": ["NONE", "MANAGED", "CUSTOMER"],
                    "default": "NONE",
                    "description": "X.509 client certificate mode.",
                },
                "roles": {
                    "type": "array",
                    "minItems": 1,
                    "items": _ROLE,
                    "description": "Role grants. Each role names a database, optional collection, and built-in role.",
                },
                "scopes": {
                    "type": "array",
                    "items": _SCOPE,
                    "description": "Restrict the user to specific clusters or data lakes.",
                },
                "delete_after_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 timestamp at which Atlas will auto-delete the user.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.update_database_user",
        "provider": "mongodb_atlas",
        "description": "Update a database user (rotate password, change roles).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "group_id",
                "database_name",
                "username",
            ],
            "properties": {
                "group_id": _GROUP_ID,
                "database_name": {
                    "type": "string",
                    "enum": ["admin", "$external"],
                    "description": "Auth database the user lives in.",
                },
                "username": {
                    "type": "string",
                    "description": "Username to update.",
                },
                "patch": {
                    "type": "object",
                    "description": "Fields to merge (camelCase per Atlas API, e.g. password, roles).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.delete_database_user",
        "provider": "mongodb_atlas",
        "description": "Delete a database user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "group_id",
                "database_name",
                "username",
            ],
            "properties": {
                "group_id": _GROUP_ID,
                "database_name": {
                    "type": "string",
                    "enum": ["admin", "$external"],
                    "description": "Auth database the user lives in.",
                },
                "username": {
                    "type": "string",
                    "description": "Username to delete.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.list_ip_access_list",
        "provider": "mongodb_atlas",
        "description": "List IP access entries for a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["group_id"],
            "properties": {
                "group_id": _GROUP_ID,
                "page_num": _PAGE_NUM,
                "items_per_page": _ITEMS_PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.add_ip_access_entry",
        "provider": "mongodb_atlas",
        "description": "Add one or more IPs, CIDR blocks, or AWS security groups to the project access list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "entries"],
            "properties": {
                "group_id": _GROUP_ID,
                "entries": {
                    "type": "array",
                    "minItems": 1,
                    "items": _ACCESS_ENTRY,
                    "description": "Each entry sets exactly one of ip_address, cidr_block, or aws_security_group.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.remove_ip_access_entry",
        "provider": "mongodb_atlas",
        "description": "Remove one IP, CIDR, or security group from the project access list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "entry_value"],
            "properties": {
                "group_id": _GROUP_ID,
                "entry_value": {
                    "type": "string",
                    "description": "The ipAddress, cidrBlock, or awsSecurityGroup value to remove (URL-encoded).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.list_backups",
        "provider": "mongodb_atlas",
        "description": "List cloud-backup snapshots for a cluster.",
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "cluster_name"],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
                "page_num": _PAGE_NUM,
                "items_per_page": _ITEMS_PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.take_snapshot",
        "provider": "mongodb_atlas",
        "description": "Take an on-demand snapshot of a cluster (returns PENDING; poll list_backups).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "group_id",
                "cluster_name",
                "description",
                "retention_in_days",
            ],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
                "description": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Free-form label for the snapshot.",
                },
                "retention_in_days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 365,
                    "description": "Days to retain the snapshot (1 to 365).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.restore_snapshot",
        "provider": "mongodb_atlas",
        "description": "Start a restore job from a snapshot. Download delivery URLs are stripped from the response.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "group_id",
                "cluster_name",
                "delivery_type",
                "snapshot_id",
            ],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
                "delivery_type": {
                    "type": "string",
                    "enum": ["automated", "download", "pointInTime"],
                    "description": "How the snapshot is delivered: automated restore, download, or point-in-time.",
                },
                "snapshot_id": _SNAPSHOT_ID,
                "target_cluster_name": {
                    "type": "string",
                    "description": "Target cluster for automated restores. Required when delivery_type is automated.",
                },
                "target_group_id": {
                    "type": "string",
                    "description": "Target project id when restoring into a different project.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.list_alerts",
        "provider": "mongodb_atlas",
        "description": "List open and closed alerts for a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["group_id"],
            "properties": {
                "group_id": _GROUP_ID,
                "status": {
                    "type": "string",
                    "enum": ["OPEN", "CLOSED", "TRACKING"],
                    "description": "Filter to OPEN, TRACKING, or CLOSED alerts.",
                },
                "page_num": _PAGE_NUM,
                "items_per_page": _ITEMS_PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.acknowledge_alert",
        "provider": "mongodb_atlas",
        "description": "Acknowledge an alert until a given time.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "alert_id"],
            "properties": {
                "group_id": _GROUP_ID,
                "alert_id": {
                    "type": "string",
                    "description": "Alert id from list_alerts.",
                },
                "acknowledged_until": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 timestamp; alert reopens after this time.",
                },
                "acknowledgement_comment": {
                    "type": "string",
                    "description": "Note shown in the Atlas alert history.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.list_search_indexes",
        "provider": "mongodb_atlas",
        "description": "List Atlas Search indexes for a database and collection.",
        "parameter_schema": {
            "type": "object",
            "required": [
                "group_id",
                "cluster_name",
                "database_name",
                "collection_name",
            ],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
                "database_name": {
                    "type": "string",
                    "description": "MongoDB database that holds the collection.",
                },
                "collection_name": {
                    "type": "string",
                    "description": "Collection whose indexes will be listed.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.create_search_index",
        "provider": "mongodb_atlas",
        "description": "Create an Atlas Search index (text or vector search).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "group_id",
                "cluster_name",
                "name",
                "database",
                "collection_name",
                "definition",
            ],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Index name (unique per collection).",
                },
                "database": {
                    "type": "string",
                    "description": "MongoDB database holding the collection.",
                },
                "collection_name": {
                    "type": "string",
                    "description": "Collection the index targets.",
                },
                "type": {
                    "type": "string",
                    "enum": ["search", "vectorSearch"],
                    "default": "search",
                    "description": "Index kind: 'search' for text, 'vectorSearch' for ANN.",
                },
                "definition": {
                    "type": "object",
                    "description": "Atlas Search index body (mappings, fields, analyzer).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.delete_search_index",
        "provider": "mongodb_atlas",
        "description": "Delete an Atlas Search index by id.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["group_id", "cluster_name", "index_id"],
            "properties": {
                "group_id": _GROUP_ID,
                "cluster_name": _CLUSTER_NAME,
                "index_id": {
                    "type": "string",
                    "description": "Search index id from list_search_indexes.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.get_org_invoices",
        "provider": "mongodb_atlas",
        "description": "List invoices for an organization.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {
                "org_id": _ORG_ID,
                "status_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter to invoices in these statuses (e.g. PAID, PENDING).",
                },
                "page_num": _PAGE_NUM,
                "items_per_page": _ITEMS_PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "mongodb_atlas.get_authenticated_user",
        "provider": "mongodb_atlas",
        "description": "Probe the API key by listing one organization. Used by verify.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
]


_PAGING = {"page_num": _PAGE_NUM, "items_per_page": _ITEMS_PER_PAGE}

_TEAM_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_teams",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].name",
    "description": "Team id from list_teams.",
}

_PROJECT_TEAM_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_project_teams",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].teamId",
    "x-enum-label-path": "$.results[*].teamId",
    "description": "Team id from list_project_teams.",
}

_ORG_USER_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_org_users",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].username",
    "description": "MongoDB Cloud user id from list_org_users.",
}

_PROJECT_USER_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_project_users",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].username",
    "description": "MongoDB Cloud user id from list_project_users.",
}

_ALERT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_alerts",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].eventTypeName",
    "description": "Alert id from list_alerts.",
}

_ALERT_CONFIG_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_alert_configs",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].eventTypeName",
    "description": "Alert configuration id from list_alert_configs.",
}

_CUSTOM_ROLE_NAME = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_custom_db_roles",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].roleName",
    "x-enum-label-path": "$.results[*].roleName",
    "description": "Custom role name from list_custom_db_roles.",
}

_FLEX_NAME = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_flex_clusters",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "description": "Flex cluster name from list_flex_clusters.",
}

_INVOICE_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.get_org_invoices",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].startDate",
    "description": "Invoice id from get_org_invoices.",
}

_SEARCH_INDEX_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_cluster_search_indexes",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].indexID",
    "x-enum-label-path": "$.results[*].name",
    "description": "Search index id from list_cluster_search_indexes.",
}

_ENTRY_VALUE = {
    "type": "string",
    "description": "IP address, CIDR block, or security group id from list_ip_access_list.",
}

_TAGS = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["key", "value"],
        "properties": {
            "key": {"type": "string", "description": "Tag key, 1 to 255 characters."},
            "value": {
                "type": "string",
                "description": "Tag value, 1 to 255 characters.",
            },
        },
    },
    "description": "Key and value tags. Replaces all existing tags on the resource.",
}

_ORG_ROLE_ENUM = [
    "ORG_OWNER",
    "ORG_GROUP_CREATOR",
    "ORG_BILLING_ADMIN",
    "ORG_BILLING_READ_ONLY",
    "ORG_STREAM_PROCESSING_ADMIN",
    "ORG_READ_ONLY",
    "ORG_MEMBER",
]

_ORG_ROLES = {
    "type": "array",
    "minItems": 1,
    "items": {"type": "string", "enum": _ORG_ROLE_ENUM},
    "description": "Organization roles to grant, for example ORG_MEMBER.",
}

_GROUP_ROLE = {
    "type": "string",
    "description": "Project role name, for example GROUP_READ_ONLY or GROUP_OWNER.",
}

_GROUP_ROLE_ASSIGNMENTS = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["group_id", "group_roles"],
        "properties": {
            "group_id": _GROUP_ID,
            "group_roles": {
                "type": "array",
                "items": _GROUP_ROLE,
                "description": "Project roles to grant in that project.",
            },
        },
    },
    "description": "Project role grants to apply alongside the organization roles.",
}

_TEAM_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Team ids from list_teams to add the user to.",
}

_ORG_MEMBERSHIP_STATUS = {
    "type": "string",
    "enum": ["PENDING", "ACTIVE"],
    "description": "Filter to users with a pending invitation or active membership.",
}

_LIMIT_NAME = {
    "type": "string",
    "enum": [
        "atlas.project.security.databaseAccess.users",
        "atlas.project.deployment.clusters",
        "atlas.project.deployment.serverlessMTMs",
        "atlas.project.security.databaseAccess.customRoles",
        "atlas.project.security.networkAccess.entries",
        "atlas.project.security.networkAccess.crossRegionEntries",
        "atlas.project.deployment.nodesPerPrivateLinkRegion",
        "dataFederation.bytesProcessed.query",
        "dataFederation.bytesProcessed.daily",
        "dataFederation.bytesProcessed.weekly",
        "dataFederation.bytesProcessed.monthly",
        "atlas.project.deployment.privateServiceConnectionsPerRegionGroup",
        "atlas.project.deployment.privateServiceConnectionsSubnetMask",
    ],
    "description": "Project limit name, as listed by list_project_limits.",
}

_INCLUDE_RAW = {
    "type": "boolean",
    "default": False,
    "description": "Include the raw document for each event. Atlas may change its shape.",
}

_DATE_FILTER = {
    "type": "string",
    "format": "date-time",
    "description": "ISO 8601 timestamp bound for the event list.",
}

_CUSTOM_ROLE_ACTIONS = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["action"],
        "properties": {
            "action": {
                "type": "string",
                "description": "Privilege action name, for example FIND or INSERT.",
            },
            "resources": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "cluster": {
                            "type": "boolean",
                            "description": "Set true to apply the action to the cluster resource.",
                        },
                        "db": {
                            "type": "string",
                            "description": "Database the action applies to. Empty means all.",
                        },
                        "collection": {
                            "type": "string",
                            "description": "Collection the action applies to. Empty means all.",
                        },
                    },
                },
                "description": "Resources the action applies to.",
            },
        },
    },
    "description": "Privilege actions the role grants.",
}

_INHERITED_ROLES = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["db", "role"],
        "properties": {
            "db": {"type": "string", "description": "Database of the inherited role."},
            "role": {
                "type": "string",
                "description": "Built-in or custom role name to inherit.",
            },
        },
    },
    "description": "Roles this custom role inherits privileges from.",
}

_GROUP_CLUSTER = {
    "type": "object",
    "required": ["group_id", "cluster_name"],
    "properties": {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
}

_SEARCH_NAME_PARAMS = {
    "group_id": _GROUP_ID,
    "cluster_name": _CLUSTER_NAME,
    "database_name": {
        "type": "string",
        "description": "Database that holds the indexed collection.",
    },
    "collection_name": {
        "type": "string",
        "description": "Collection the search index targets.",
    },
    "index_name": {
        "type": "string",
        "description": "Search index name from list_search_indexes.",
    },
}

_SEARCH_NODE_SPECS = {
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "required": ["instance_size", "node_count"],
        "properties": {
            "instance_size": {
                "type": "string",
                "description": "Search Node tier, for example S20_HIGHCPU_NVME.",
            },
            "node_count": {
                "type": "integer",
                "minimum": 2,
                "description": "Number of Search Nodes in the cluster.",
            },
        },
    },
    "description": "Search Node layout. Provide one entry.",
}

_CLUSTER_OBJECT = {
    "type": "object",
    "required": ["name"],
    "properties": {
        "name": {
            "type": "string",
            "description": "Name of the cluster to upgrade, from list_clusters.",
        },
    },
    "description": "Atlas cluster JSON in camelCase, including name and the target tier settings.",
}


def _cap(capability_id: str, description: str, properties: dict, **extra) -> dict:
    schema: dict = {"type": "object", "properties": properties}
    required = extra.pop("required", None)
    if required:
        schema["required"] = required
    cap = {
        "capability_id": f"mongodb_atlas.{capability_id}",
        "provider": "mongodb_atlas",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if extra.pop("destructive", False):
        cap["destructive"] = True
    return cap


_ORG = {"org_id": _ORG_ID}
_GROUP = {"group_id": _GROUP_ID}


ORGANIZATION_CAPABILITIES = [
    _cap(
        "get_organization",
        "Get one Atlas organization by id.",
        _ORG,
        required=["org_id"],
    ),
    _cap(
        "create_organization",
        "Create a new Atlas organization. The key must belong to a paying org with cross-org billing.",
        {
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Organization name shown in the Atlas UI.",
            },
            "org_owner_id": {
                "type": "string",
                "description": "MongoDB Cloud user id to make owner. Required when using an API key.",
            },
            "federation_settings_id": {
                "type": "string",
                "description": "Federation id to link the new organization to, if any.",
            },
            "skip_default_alerts_settings": {
                "type": "boolean",
                "description": "Set true to skip creating the default organization alerts.",
            },
        },
        required=["name"],
        destructive=True,
    ),
    _cap(
        "update_organization",
        "Rename an Atlas organization.",
        {
            "org_id": _ORG_ID,
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "New organization name.",
            },
            "skip_default_alerts_settings": {
                "type": "boolean",
                "description": "Set true to stop Atlas creating default organization alerts.",
            },
        },
        required=["org_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_organization",
        "Delete an organization. It must have no projects left.",
        _ORG,
        required=["org_id"],
        destructive=True,
    ),
    _cap(
        "list_organization_projects",
        "List projects that belong to one organization.",
        {
            "org_id": _ORG_ID,
            "name": {
                "type": "string",
                "description": "Filter to projects whose name matches this value.",
            },
            **_PAGING,
        },
        required=["org_id"],
    ),
    _cap(
        "get_organization_settings",
        "Get security and contact settings for an organization.",
        _ORG,
        required=["org_id"],
    ),
    _cap(
        "update_organization_settings",
        "Update security and contact settings for an organization.",
        {
            "org_id": _ORG_ID,
            "api_access_list_required": {
                "type": "boolean",
                "description": "Require API calls to come from the API access list.",
            },
            "multi_factor_auth_required": {
                "type": "boolean",
                "description": "Require every user to set up multi-factor authentication.",
            },
            "restrict_employee_access": {
                "type": "boolean",
                "description": "Block MongoDB Support from infrastructure access without permission.",
            },
            "gen_ai_features_enabled": {
                "type": "boolean",
                "description": "Allow generative AI features in this organization.",
            },
            "security_contact": {
                "type": "string",
                "description": "Email address that receives security notifications.",
            },
            "operations_contact": {
                "type": "string",
                "description": "Distribution list email that receives operational notices.",
            },
            "streams_cross_group_enabled": {
                "type": "boolean",
                "description": "Let stream processing workspaces reach clusters in other projects.",
            },
            "max_service_account_secret_validity_in_hours": {
                "type": "integer",
                "minimum": 1,
                "description": "Longest lifetime in hours for new service account secrets.",
            },
        },
        required=["org_id"],
        destructive=True,
    ),
]


PROJECT_CAPABILITIES = [
    _cap(
        "update_project",
        "Rename a project, change its tags, or toggle default alerts.",
        {
            "group_id": _GROUP_ID,
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "New project name.",
            },
            "tags": _TAGS,
            "with_default_alerts_settings": {
                "type": "boolean",
                "description": "Let Atlas create default alerts for the project.",
            },
        },
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "delete_project",
        "Delete a project. It must have no clusters left.",
        _GROUP,
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "get_project_by_name",
        "Get one project by its name.",
        {
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Exact project name.",
            }
        },
        required=["name"],
    ),
    _cap(
        "list_project_limits",
        "List configurable limits for a project and their current values.",
        _GROUP,
        required=["group_id"],
    ),
    _cap(
        "get_project_limit",
        "Get one configurable limit for a project.",
        {"group_id": _GROUP_ID, "limit_name": _LIMIT_NAME},
        required=["group_id", "limit_name"],
    ),
    _cap(
        "set_project_limit",
        "Set a configurable limit for a project.",
        {
            "group_id": _GROUP_ID,
            "limit_name": _LIMIT_NAME,
            "value": {"type": "integer", "description": "New value for the limit."},
        },
        required=["group_id", "limit_name", "value"],
        destructive=True,
    ),
    _cap(
        "delete_project_limit",
        "Reset a project limit to the Atlas default.",
        {"group_id": _GROUP_ID, "limit_name": _LIMIT_NAME},
        required=["group_id", "limit_name"],
        destructive=True,
    ),
    _cap(
        "get_project_ip_addresses",
        "Get the IP addresses Atlas uses for a project's outbound and inbound traffic.",
        _GROUP,
        required=["group_id"],
    ),
    _cap(
        "list_mongodb_versions",
        "Show which MongoDB versions a new or upgraded cluster can run, by cloud provider and tier.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP", "TENANT"],
                "description": "Filter to versions available on this cloud provider.",
            },
            "instance_size": {
                "type": "string",
                "description": "Filter to versions available for this tier, for example M10.",
            },
            "default_status": {
                "type": "string",
                "enum": ["DEFAULT"],
                "description": "Set DEFAULT to return only the default version.",
            },
            **_PAGING,
        },
        required=["group_id"],
    ),
]


CLOUD_USER_CAPABILITIES = [
    _cap(
        "list_org_users",
        "List MongoDB Cloud users in an organization.",
        {
            "org_id": _ORG_ID,
            "username": {
                "type": "string",
                "description": "Filter to this email address.",
            },
            "org_membership_status": _ORG_MEMBERSHIP_STATUS,
            **_PAGING,
        },
        required=["org_id"],
    ),
    _cap(
        "get_org_user",
        "Get one MongoDB Cloud user in an organization.",
        {"org_id": _ORG_ID, "user_id": _ORG_USER_ID},
        required=["org_id", "user_id"],
    ),
    _cap(
        "create_org_user",
        "Invite a user to an organization by email with organization and project roles.",
        {
            "org_id": _ORG_ID,
            "username": {
                "type": "string",
                "format": "email",
                "description": "Email address of the person to invite.",
            },
            "org_roles": _ORG_ROLES,
            "group_role_assignments": _GROUP_ROLE_ASSIGNMENTS,
            "team_ids": _TEAM_IDS,
        },
        required=["org_id", "username", "org_roles"],
        destructive=True,
    ),
    _cap(
        "update_org_user",
        "Replace a user's organization roles, project roles, or team membership.",
        {
            "org_id": _ORG_ID,
            "user_id": _ORG_USER_ID,
            "org_roles": _ORG_ROLES,
            "group_role_assignments": _GROUP_ROLE_ASSIGNMENTS,
            "team_ids": _TEAM_IDS,
        },
        required=["org_id", "user_id"],
        destructive=True,
    ),
    _cap(
        "remove_org_user",
        "Remove a user from an organization.",
        {"org_id": _ORG_ID, "user_id": _ORG_USER_ID},
        required=["org_id", "user_id"],
        destructive=True,
    ),
    _cap(
        "add_org_user_role",
        "Grant one organization role to a user.",
        {
            "org_id": _ORG_ID,
            "user_id": _ORG_USER_ID,
            "org_role": {
                "type": "string",
                "enum": _ORG_ROLE_ENUM,
                "description": "Organization role to grant.",
            },
        },
        required=["org_id", "user_id", "org_role"],
        destructive=True,
    ),
    _cap(
        "remove_org_user_role",
        "Revoke one organization role from a user.",
        {
            "org_id": _ORG_ID,
            "user_id": _ORG_USER_ID,
            "org_role": {
                "type": "string",
                "enum": _ORG_ROLE_ENUM,
                "description": "Organization role to revoke.",
            },
        },
        required=["org_id", "user_id", "org_role"],
        destructive=True,
    ),
    _cap(
        "list_project_users",
        "List MongoDB Cloud users with access to a project.",
        {
            "group_id": _GROUP_ID,
            "username": {
                "type": "string",
                "description": "Filter to this email address.",
            },
            "flatten_teams": {
                "type": "boolean",
                "default": False,
                "description": "Include users who get access through a team.",
            },
            "include_org_users": {
                "type": "boolean",
                "default": False,
                "description": "Include organization users with implicit project access.",
            },
            "org_membership_status": _ORG_MEMBERSHIP_STATUS,
            **_PAGING,
        },
        required=["group_id"],
    ),
    _cap(
        "get_project_user",
        "Get one MongoDB Cloud user in a project.",
        {"group_id": _GROUP_ID, "user_id": _PROJECT_USER_ID},
        required=["group_id", "user_id"],
    ),
    _cap(
        "add_project_user",
        "Add a user to a project by email with project roles. Unknown emails get an invite.",
        {
            "group_id": _GROUP_ID,
            "username": {
                "type": "string",
                "format": "email",
                "description": "Email address of the user to add.",
            },
            "roles": {
                "type": "array",
                "minItems": 1,
                "items": _GROUP_ROLE,
                "description": "Project roles to grant, for example GROUP_READ_ONLY.",
            },
        },
        required=["group_id", "username", "roles"],
        destructive=True,
    ),
    _cap(
        "remove_project_user",
        "Remove a user from a project.",
        {"group_id": _GROUP_ID, "user_id": _PROJECT_USER_ID},
        required=["group_id", "user_id"],
        destructive=True,
    ),
    _cap(
        "add_project_user_role",
        "Grant one project role to a user.",
        {"group_id": _GROUP_ID, "user_id": _PROJECT_USER_ID, "group_role": _GROUP_ROLE},
        required=["group_id", "user_id", "group_role"],
        destructive=True,
    ),
    _cap(
        "remove_project_user_role",
        "Revoke one project role from a user.",
        {"group_id": _GROUP_ID, "user_id": _PROJECT_USER_ID, "group_role": _GROUP_ROLE},
        required=["group_id", "user_id", "group_role"],
        destructive=True,
    ),
    _cap(
        "list_team_users",
        "List users who belong to a team.",
        {
            "org_id": _ORG_ID,
            "team_id": _TEAM_ID,
            "username": {
                "type": "string",
                "description": "Filter to this email address.",
            },
            "org_membership_status": _ORG_MEMBERSHIP_STATUS,
            **_PAGING,
        },
        required=["org_id", "team_id"],
    ),
    _cap(
        "add_team_user",
        "Add an organization user to a team.",
        {"org_id": _ORG_ID, "team_id": _TEAM_ID, "user_id": _ORG_USER_ID},
        required=["org_id", "team_id", "user_id"],
        destructive=True,
    ),
    _cap(
        "remove_team_user",
        "Remove a user from a team.",
        {"org_id": _ORG_ID, "team_id": _TEAM_ID, "user_id": _ORG_USER_ID},
        required=["org_id", "team_id", "user_id"],
        destructive=True,
    ),
]


TEAM_CAPABILITIES = [
    _cap(
        "list_teams",
        "List an organization's teams with their ids, for use in team and project role grants.",
        {**_ORG, **_PAGING},
        required=["org_id"],
    ),
    _cap(
        "get_team",
        "Get one team by id.",
        {"org_id": _ORG_ID, "team_id": _TEAM_ID},
        required=["org_id", "team_id"],
    ),
    _cap(
        "get_team_by_name",
        "Get one team by name.",
        {
            "org_id": _ORG_ID,
            "team_name": {
                "type": "string",
                "minLength": 1,
                "description": "Exact team name.",
            },
        },
        required=["org_id", "team_name"],
    ),
    _cap(
        "create_team",
        "Create a team in an organization with an initial set of members.",
        {
            "org_id": _ORG_ID,
            "name": {"type": "string", "minLength": 1, "description": "Team name."},
            "usernames": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "string", "format": "email"},
                "description": "Emails of organization users to add to the team.",
            },
        },
        required=["org_id", "name", "usernames"],
        destructive=True,
    ),
    _cap(
        "rename_team",
        "Rename a team.",
        {
            "org_id": _ORG_ID,
            "team_id": _TEAM_ID,
            "name": {"type": "string", "minLength": 1, "description": "New team name."},
        },
        required=["org_id", "team_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_team",
        "Delete a team. Members keep their organization access.",
        {"org_id": _ORG_ID, "team_id": _TEAM_ID},
        required=["org_id", "team_id"],
        destructive=True,
    ),
    _cap(
        "list_project_teams",
        "List teams with access to a project and their project roles.",
        {**_GROUP, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_project_team",
        "Get one team's project roles.",
        {"group_id": _GROUP_ID, "team_id": _PROJECT_TEAM_ID},
        required=["group_id", "team_id"],
    ),
    _cap(
        "add_project_teams",
        "Give one or more teams access to a project with project roles.",
        {
            "group_id": _GROUP_ID,
            "teams": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": ["team_id", "role_names"],
                    "properties": {
                        "team_id": {
                            "type": "string",
                            "description": "Team id from list_teams.",
                        },
                        "role_names": {
                            "type": "array",
                            "minItems": 1,
                            "items": _GROUP_ROLE,
                            "description": "Project roles to grant the team.",
                        },
                    },
                },
                "description": "Teams to add, each with its project roles.",
            },
        },
        required=["group_id", "teams"],
        destructive=True,
    ),
    _cap(
        "update_project_team_roles",
        "Replace the project roles a team holds.",
        {
            "group_id": _GROUP_ID,
            "team_id": _PROJECT_TEAM_ID,
            "role_names": {
                "type": "array",
                "minItems": 1,
                "items": _GROUP_ROLE,
                "description": "Full set of project roles for the team.",
            },
        },
        required=["group_id", "team_id", "role_names"],
        destructive=True,
    ),
    _cap(
        "remove_project_team",
        "Remove a team's access to a project.",
        {"group_id": _GROUP_ID, "team_id": _PROJECT_TEAM_ID},
        required=["group_id", "team_id"],
        destructive=True,
    ),
]


DATABASE_ACCESS_CAPABILITIES = [
    _cap(
        "get_database_user",
        "Get one database user. Passwords are dropped from the response.",
        {
            "group_id": _GROUP_ID,
            "database_name": {
                "type": "string",
                "enum": ["admin", "$external"],
                "description": "Auth database the user lives in.",
            },
            "username": {
                "type": "string",
                "description": "Username from list_database_users.",
            },
        },
        required=["group_id", "database_name", "username"],
    ),
    _cap(
        "list_custom_db_roles",
        "List custom database roles in a project.",
        _GROUP,
        required=["group_id"],
    ),
    _cap(
        "get_custom_db_role",
        "Get one custom database role.",
        {"group_id": _GROUP_ID, "role_name": _CUSTOM_ROLE_NAME},
        required=["group_id", "role_name"],
    ),
    _cap(
        "create_custom_db_role",
        "Create a custom database role from privilege actions and inherited roles.",
        {
            "group_id": _GROUP_ID,
            "role_name": {
                "type": "string",
                "minLength": 1,
                "description": "Name for the new role, unique within the project.",
            },
            "actions": _CUSTOM_ROLE_ACTIONS,
            "inherited_roles": _INHERITED_ROLES,
        },
        required=["group_id", "role_name"],
        destructive=True,
    ),
    _cap(
        "update_custom_db_role",
        "Replace the actions or inherited roles of a custom database role.",
        {
            "group_id": _GROUP_ID,
            "role_name": _CUSTOM_ROLE_NAME,
            "actions": _CUSTOM_ROLE_ACTIONS,
            "inherited_roles": _INHERITED_ROLES,
        },
        required=["group_id", "role_name"],
        destructive=True,
    ),
    _cap(
        "delete_custom_db_role",
        "Delete a custom database role.",
        {"group_id": _GROUP_ID, "role_name": _CUSTOM_ROLE_NAME},
        required=["group_id", "role_name"],
        destructive=True,
    ),
    _cap(
        "get_ip_access_entry",
        "Get one entry from the project IP access list.",
        {"group_id": _GROUP_ID, "entry_value": _ENTRY_VALUE},
        required=["group_id", "entry_value"],
    ),
    _cap(
        "get_ip_access_entry_status",
        "Get whether an access list entry is active on every cluster in the project.",
        {"group_id": _GROUP_ID, "entry_value": _ENTRY_VALUE},
        required=["group_id", "entry_value"],
    ),
]


ALERT_CAPABILITIES = [
    _cap(
        "get_alert",
        "Get one alert by id.",
        {"group_id": _GROUP_ID, "alert_id": _ALERT_ID},
        required=["group_id", "alert_id"],
    ),
    _cap(
        "list_alerts_for_config",
        "List alerts raised by one alert configuration.",
        {"group_id": _GROUP_ID, "alert_config_id": _ALERT_CONFIG_ID, **_PAGING},
        required=["group_id", "alert_config_id"],
    ),
    _cap(
        "list_alert_configs",
        "List alert configurations in a project. Notification secrets are dropped.",
        {**_GROUP, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_alert_config",
        "Get one alert configuration. Notification secrets are dropped.",
        {"group_id": _GROUP_ID, "alert_config_id": _ALERT_CONFIG_ID},
        required=["group_id", "alert_config_id"],
    ),
    _cap(
        "create_alert_config",
        "Create an alert configuration from Atlas alert configuration JSON.",
        {
            "group_id": _GROUP_ID,
            "alert_config": {
                "type": "object",
                "required": ["eventTypeName", "notifications"],
                "properties": {
                    "eventTypeName": {
                        "type": "string",
                        "description": "Event that triggers the alert, from list_event_types.",
                    },
                    "notifications": {
                        "type": "array",
                        "items": {"type": "object"},
                        "description": "Notification targets in camelCase, each with typeName such as EMAIL or GROUP.",
                    },
                },
                "description": "Atlas alert configuration JSON in camelCase, with eventTypeName.",
            },
        },
        required=["group_id", "alert_config"],
        destructive=True,
    ),
    _cap(
        "update_alert_config",
        "Replace an alert configuration with new Atlas alert configuration JSON.",
        {
            "group_id": _GROUP_ID,
            "alert_config_id": _ALERT_CONFIG_ID,
            "alert_config": {
                "type": "object",
                "required": ["eventTypeName", "notifications"],
                "properties": {
                    "eventTypeName": {
                        "type": "string",
                        "description": "Event that triggers the alert, from list_event_types.",
                    },
                    "notifications": {
                        "type": "array",
                        "items": {"type": "object"},
                        "description": "Notification targets in camelCase, each with typeName such as EMAIL or GROUP.",
                    },
                },
                "description": "Full Atlas alert configuration JSON in camelCase.",
            },
        },
        required=["group_id", "alert_config_id", "alert_config"],
        destructive=True,
    ),
    _cap(
        "toggle_alert_config",
        "Enable or disable an alert configuration.",
        {
            "group_id": _GROUP_ID,
            "alert_config_id": _ALERT_CONFIG_ID,
            "enabled": {
                "type": "boolean",
                "description": "Set true to enable the configuration or false to disable it.",
            },
        },
        required=["group_id", "alert_config_id", "enabled"],
        destructive=True,
    ),
    _cap(
        "delete_alert_config",
        "Delete an alert configuration.",
        {"group_id": _GROUP_ID, "alert_config_id": _ALERT_CONFIG_ID},
        required=["group_id", "alert_config_id"],
        destructive=True,
    ),
    _cap(
        "list_alert_configs_for_alert",
        "List the alert configurations that raised one alert.",
        {"group_id": _GROUP_ID, "alert_id": _ALERT_ID, **_PAGING},
        required=["group_id", "alert_id"],
    ),
    _cap(
        "list_alert_matcher_field_names",
        "List field names usable in alert configuration matchers.",
        {},
    ),
]


EVENT_CAPABILITIES = [
    _cap(
        "list_project_events",
        "List activity feed events for a project.",
        {
            "group_id": _GROUP_ID,
            "cluster_names": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Filter to events for these cluster names.",
            },
            "event_type": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Filter to these event types from list_event_types.",
            },
            "excluded_event_type": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Leave out these event types.",
            },
            "include_raw": _INCLUDE_RAW,
            "min_date": _DATE_FILTER,
            "max_date": _DATE_FILTER,
            **_PAGING,
        },
        required=["group_id"],
    ),
    _cap(
        "get_project_event",
        "Get one project event by id.",
        {
            "group_id": _GROUP_ID,
            "event_id": {
                "type": "string",
                "description": "Event id from list_project_events.",
            },
            "include_raw": _INCLUDE_RAW,
        },
        required=["group_id", "event_id"],
    ),
    _cap(
        "list_org_events",
        "List activity feed events for an organization.",
        {
            "org_id": _ORG_ID,
            "event_type": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Filter to these event types from list_event_types.",
            },
            "include_raw": _INCLUDE_RAW,
            "min_date": _DATE_FILTER,
            "max_date": _DATE_FILTER,
            **_PAGING,
        },
        required=["org_id"],
    ),
    _cap(
        "get_org_event",
        "Get one organization event by id.",
        {
            "org_id": _ORG_ID,
            "event_id": {
                "type": "string",
                "description": "Event id from list_org_events.",
            },
            "include_raw": _INCLUDE_RAW,
        },
        required=["org_id", "event_id"],
    ),
    _cap("list_event_types", "List every Atlas event type name.", dict(_PAGING)),
]


CLUSTER_OPERATION_CAPABILITIES = [
    _cap(
        "list_all_clusters",
        "List clusters across every project the key can see, grouped by project.",
        dict(_PAGING),
    ),
    _cap(
        "list_cloud_provider_regions",
        "Check which regions offer a given tier before creating or resizing a cluster.",
        {
            "group_id": _GROUP_ID,
            "providers": {
                "type": "array",
                "items": {"type": "string", "enum": ["AWS", "AZURE", "GCP"]},
                "description": "Filter to these cloud providers.",
            },
            "tier": {
                "type": "string",
                "description": "Filter to regions that offer this tier, for example M10.",
            },
            **_PAGING,
        },
        required=["group_id"],
    ),
    _cap(
        "get_cluster_status",
        "Get whether the latest changes to a cluster have been applied.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "get_cluster_advanced_config",
        "Get advanced mongod settings for a cluster, such as oplog size and TLS version.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "update_cluster_advanced_config",
        "Update advanced mongod settings for a cluster.",
        {
            **_GROUP_CLUSTER["properties"],
            "patch": {
                "type": "object",
                "description": "Advanced settings to merge in camelCase, for example oplogSizeMB.",
            },
        },
        required=["group_id", "cluster_name", "patch"],
        destructive=True,
    ),
    _cap(
        "restart_cluster_primaries",
        "Trigger a rolling restart of the primary nodes in a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "upgrade_shared_cluster",
        "Upgrade a shared tier cluster to a dedicated tier.",
        {"group_id": _GROUP_ID, "cluster": _CLUSTER_OBJECT},
        required=["group_id", "cluster"],
        destructive=True,
    ),
    _cap(
        "pin_feature_compatibility_version",
        "Pin the cluster feature compatibility version so a downgrade stays possible.",
        {
            **_GROUP_CLUSTER["properties"],
            "expiration_date": {
                "type": "string",
                "format": "date-time",
                "description": "ISO 8601 time the pin ends. Defaults to 4 weeks from now.",
            },
        },
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "unpin_feature_compatibility_version",
        "Remove the feature compatibility version pin from a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "grant_mongodb_employee_access",
        "Grant MongoDB Support temporary access to a cluster.",
        {
            **_GROUP_CLUSTER["properties"],
            "grant_type": {
                "type": "string",
                "enum": [
                    "CLUSTER_DATABASE_LOGS",
                    "CLUSTER_INFRASTRUCTURE",
                    "CLUSTER_INFRASTRUCTURE_AND_APP_SERVICES_SYNC_DATA",
                ],
                "description": "Level of access MongoDB Support receives.",
            },
            "expiration_time": {
                "type": "string",
                "format": "date-time",
                "description": "ISO 8601 time the access grant ends.",
            },
        },
        required=["group_id", "cluster_name", "grant_type", "expiration_time"],
        destructive=True,
    ),
    _cap(
        "revoke_mongodb_employee_access",
        "Revoke MongoDB Support access to a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "load_sample_dataset",
        "Load the MongoDB sample dataset into a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "get_sample_dataset_load",
        "Get the status of a sample dataset load.",
        {
            "group_id": _GROUP_ID,
            "sample_dataset_id": {
                "type": "string",
                "description": "Load job id returned by load_sample_dataset.",
            },
        },
        required=["group_id", "sample_dataset_id"],
    ),
    _cap(
        "create_rolling_index",
        "Build a MongoDB index one node at a time to avoid blocking the cluster.",
        {
            **_GROUP_CLUSTER["properties"],
            "db": {
                "type": "string",
                "description": "Database that holds the collection.",
            },
            "collection": {"type": "string", "description": "Collection to index."},
            "keys": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "object"},
                "description": 'Index keys, for example [{"email": "1"}].',
            },
            "options": {
                "type": "object",
                "description": "Index options in camelCase, for example unique or name.",
            },
            "collation": {
                "type": "object",
                "description": "Collation settings in camelCase, for example locale.",
            },
        },
        required=["group_id", "cluster_name", "db", "collection", "keys"],
        destructive=True,
    ),
    _cap(
        "start_outage_simulation",
        "Start a regional outage simulation on a multi-region cluster.",
        {
            **_GROUP_CLUSTER["properties"],
            "outage_filters": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": ["cloud_provider", "region_name"],
                    "properties": {
                        "cloud_provider": {
                            "type": "string",
                            "enum": ["AWS", "GCP", "AZURE"],
                            "description": "Cloud provider of the region to take down.",
                        },
                        "region_name": {
                            "type": "string",
                            "description": "Atlas region name, for example US_EAST_1.",
                        },
                        "type": {
                            "type": "string",
                            "enum": ["REGION"],
                            "default": "REGION",
                            "description": "Outage scope. Only REGION is supported.",
                        },
                    },
                },
                "description": "Regions to simulate an outage in.",
            },
        },
        required=["group_id", "cluster_name", "outage_filters"],
        destructive=True,
    ),
    _cap(
        "get_outage_simulation",
        "Get the outage simulation running on a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "end_outage_simulation",
        "End the outage simulation running on a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "get_aws_custom_dns",
        "Get whether AWS clusters in a project use custom DNS.",
        _GROUP,
        required=["group_id"],
    ),
    _cap(
        "set_aws_custom_dns",
        "Enable or disable custom DNS for AWS clusters in a project.",
        {
            "group_id": _GROUP_ID,
            "enabled": {
                "type": "boolean",
                "description": "Set true to enable custom DNS or false to disable it.",
            },
        },
        required=["group_id", "enabled"],
        destructive=True,
    ),
]


FLEX_CAPABILITIES = [
    _cap(
        "list_flex_clusters",
        "Find a project's Flex clusters with their state and version. Connection strings are omitted.",
        {**_GROUP, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_flex_cluster",
        "Get one Flex cluster. Connection strings are stripped from the response.",
        {"group_id": _GROUP_ID, "name": _FLEX_NAME},
        required=["group_id", "name"],
    ),
    _cap(
        "create_flex_cluster",
        "Create a Flex cluster, the low cost shared tier.",
        {
            "group_id": _GROUP_ID,
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Cluster name, unique within the project.",
            },
            "backing_provider_name": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP"],
                "description": "Cloud provider that hosts the Flex cluster.",
            },
            "region_name": {
                "type": "string",
                "description": "Atlas region name, for example US_EAST_1.",
            },
            "termination_protection_enabled": {
                "type": "boolean",
                "default": False,
                "description": "Block deletion until protection is disabled.",
            },
            "tags": _TAGS,
        },
        required=["group_id", "name", "backing_provider_name", "region_name"],
        destructive=True,
    ),
    _cap(
        "update_flex_cluster",
        "Update tags or termination protection on a Flex cluster.",
        {
            "group_id": _GROUP_ID,
            "name": _FLEX_NAME,
            "termination_protection_enabled": {
                "type": "boolean",
                "description": "Block deletion until protection is disabled.",
            },
            "tags": _TAGS,
        },
        required=["group_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_flex_cluster",
        "Delete a Flex cluster. Irreversible; data is wiped.",
        {"group_id": _GROUP_ID, "name": _FLEX_NAME},
        required=["group_id", "name"],
        destructive=True,
    ),
    _cap(
        "upgrade_flex_cluster",
        "Upgrade a Flex cluster to a dedicated cluster.",
        {"group_id": _GROUP_ID, "cluster": _CLUSTER_OBJECT},
        required=["group_id", "cluster"],
        destructive=True,
    ),
]


SEARCH_CAPABILITIES = [
    _cap(
        "list_cluster_search_indexes",
        "List every Atlas Search and Vector Search index on a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "get_search_index",
        "Get one Atlas Search index by id.",
        {**_GROUP_CLUSTER["properties"], "index_id": _SEARCH_INDEX_ID},
        required=["group_id", "cluster_name", "index_id"],
    ),
    _cap(
        "update_search_index",
        "Replace the definition of an Atlas Search index by id.",
        {
            **_GROUP_CLUSTER["properties"],
            "index_id": _SEARCH_INDEX_ID,
            "definition": {
                "type": "object",
                "description": "New index definition (mappings, fields, analyzer).",
            },
        },
        required=["group_id", "cluster_name", "index_id", "definition"],
        destructive=True,
    ),
    _cap(
        "get_search_index_by_name",
        "Get one Atlas Search index by database, collection, and index name.",
        dict(_SEARCH_NAME_PARAMS),
        required=[
            "group_id",
            "cluster_name",
            "database_name",
            "collection_name",
            "index_name",
        ],
    ),
    _cap(
        "update_search_index_by_name",
        "Replace the definition of an Atlas Search index found by name.",
        {
            **_SEARCH_NAME_PARAMS,
            "definition": {
                "type": "object",
                "description": "New index definition (mappings, fields, analyzer).",
            },
        },
        required=[
            "group_id",
            "cluster_name",
            "database_name",
            "collection_name",
            "index_name",
            "definition",
        ],
        destructive=True,
    ),
    _cap(
        "delete_search_index_by_name",
        "Delete an Atlas Search index found by name.",
        dict(_SEARCH_NAME_PARAMS),
        required=[
            "group_id",
            "cluster_name",
            "database_name",
            "collection_name",
            "index_name",
        ],
        destructive=True,
    ),
    _cap(
        "get_search_deployment",
        "Get the dedicated Search Nodes deployed for a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "create_search_deployment",
        "Deploy dedicated Search Nodes for a cluster.",
        {**_GROUP_CLUSTER["properties"], "specs": _SEARCH_NODE_SPECS},
        required=["group_id", "cluster_name", "specs"],
        destructive=True,
    ),
    _cap(
        "update_search_deployment",
        "Resize the dedicated Search Nodes of a cluster.",
        {**_GROUP_CLUSTER["properties"], "specs": _SEARCH_NODE_SPECS},
        required=["group_id", "cluster_name", "specs"],
        destructive=True,
    ),
    _cap(
        "delete_search_deployment",
        "Remove the dedicated Search Nodes from a cluster.",
        _GROUP_CLUSTER["properties"],
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
]


BILLING_CAPABILITIES = [
    _cap(
        "get_invoice",
        "Get one invoice with its line items.",
        {"org_id": _ORG_ID, "invoice_id": _INVOICE_ID},
        required=["org_id", "invoice_id"],
    ),
    _cap(
        "get_invoice_csv",
        "Get one invoice as CSV line items for spreadsheets. Keeps the last 1 MB.",
        {"org_id": _ORG_ID, "invoice_id": _INVOICE_ID},
        required=["org_id", "invoice_id"],
    ),
    _cap(
        "list_pending_invoices",
        "List the current month's pending invoices for an organization.",
        _ORG,
        required=["org_id"],
    ),
    _cap(
        "search_invoice_line_items",
        "Search and sort the line items of one invoice.",
        {
            "org_id": _ORG_ID,
            "invoice_id": _INVOICE_ID,
            "filters": {
                "type": "object",
                "description": 'Line item filters in camelCase, for example {"groupIds": [...]}.',
            },
            "sort_field": {
                "type": "string",
                "enum": ["USAGE_DATES", "BILL_DATES", "TOTAL_PRICE_CENTS"],
                "description": "Field to sort line items by.",
            },
            "sort_order": {
                "type": "string",
                "enum": ["ASCENDING", "DESCENDING"],
                "description": "Sort direction.",
            },
            **_PAGING,
        },
        required=["org_id", "invoice_id"],
    ),
    _cap(
        "create_cost_explorer_query",
        "Start a Cost Explorer usage query. Returns a token for get_cost_explorer_usage.",
        {
            "org_id": _ORG_ID,
            "start_date": {
                "type": "string",
                "format": "date",
                "description": "First day of a month to start from, as YYYY-MM-DD.",
            },
            "end_date": {
                "type": "string",
                "format": "date",
                "description": "First day of the month after the range ends, as YYYY-MM-DD.",
            },
            "group_by": {
                "type": "string",
                "enum": ["organizations", "projects", "clusters", "services"],
                "description": "Dimension to group usage by.",
            },
            "organizations": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Organization ids to include.",
            },
            "projects": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Project ids to include.",
            },
            "clusters": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Cluster unique ids to include.",
            },
            "services": {
                "type": "array",
                "items": {"type": "string"},
                "description": "SKU service names to include, for example Clusters.",
            },
            "include_partial_matches": {
                "type": "boolean",
                "description": "Include usage that lacks values for some filter fields.",
            },
        },
        required=["org_id", "start_date", "end_date"],
    ),
    _cap(
        "get_cost_explorer_usage",
        "Get the results of a Cost Explorer query. Retry while Atlas is still processing.",
        {
            "org_id": _ORG_ID,
            "token": {
                "type": "string",
                "description": "Query token returned by create_cost_explorer_query.",
            },
        },
        required=["org_id", "token"],
    ),
    _cap("list_skus", "List Atlas billing SKUs and their unit prices.", dict(_PAGING)),
    _cap(
        "get_sku",
        "Get one Atlas billing SKU.",
        {"sku_id": {"type": "string", "description": "SKU id from list_skus."}},
        required=["sku_id"],
    ),
]


PLATFORM_CAPABILITIES = [
    _cap(
        "get_system_status",
        "Get Atlas API status and the calling API key's public details.",
        {},
    ),
    _cap(
        "list_control_plane_ip_addresses",
        "List the IP addresses the Atlas control plane uses, by cloud provider and region.",
        {},
    ),
]


_CLOUD_PROVIDER = {
    "type": "string",
    "enum": ["AWS", "AZURE", "GCP"],
    "description": "Cloud provider that hosts the resource.",
}

_CIDR_ENTRIES = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "ip_address": {
                "type": "string",
                "description": "Single IPv4 or IPv6 address to allow.",
            },
            "cidr_block": {
                "type": "string",
                "description": "CIDR block to allow, for example 10.0.0.0/16.",
            },
        },
    },
    "minItems": 1,
    "description": "Addresses to allow. Give ip_address or cidr_block in each entry.",
}

_BACKUP_PRIVATE_ENDPOINT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_backup_private_endpoints",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cloud_provider": "$param:cloud_provider",
    },
    "x-enum-depends-on": ["group_id", "cloud_provider"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].regionName",
    "description": "Object storage private endpoint id from list_backup_private_endpoints.",
}

_EXPORT_BUCKET_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_backup_export_buckets",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*]._id",
    "x-enum-label-path": "$.results[*].bucketName",
    "description": "Export bucket id from list_backup_export_buckets.",
}

_BACKUP_SNAPSHOT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_backups",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].description",
    "description": "Snapshot id from list_backups.",
}

_EXPORT_JOB_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_backup_exports",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].state",
    "description": "Export job id from list_backup_exports.",
}

_RESTORE_JOB_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_restore_jobs",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].deliveryType",
    "description": "Restore job id from list_restore_jobs.",
}

_SHARDED_SNAPSHOT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_sharded_cluster_snapshots",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].description",
    "description": "Sharded cluster snapshot id from list_sharded_cluster_snapshots.",
}

_SNAPSHOT_DATABASE = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_snapshot_databases",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
        "snapshot_id": "$param:snapshot_id",
    },
    "x-enum-depends-on": ["group_id", "cluster_name", "snapshot_id"],
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "description": "Database name from list_snapshot_databases.",
}

_SNAPSHOT_COLLECTION = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_snapshot_collections",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
        "snapshot_id": "$param:snapshot_id",
        "database_name": "$param:database_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name", "snapshot_id", "database_name"],
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "description": "Collection name from list_snapshot_collections.",
}

_COLLECTION_RESTORE_JOB_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_collection_restore_jobs",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].createdAt",
    "description": "Collection restore job id from list_collection_restore_jobs.",
}

_FLEX_SNAPSHOT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_flex_snapshots",
    "x-enum-from-args": {"group_id": "$param:group_id", "name": "$param:name"},
    "x-enum-depends-on": ["group_id", "name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].finishTime",
    "description": "Flex snapshot id from list_flex_snapshots.",
}

_FLEX_RESTORE_JOB_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_flex_restore_jobs",
    "x-enum-from-args": {"group_id": "$param:group_id", "name": "$param:name"},
    "x-enum-depends-on": ["group_id", "name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].restoreScheduledDate",
    "description": "Flex restore job id from list_flex_restore_jobs.",
}

_PROCESS_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_processes",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].userAlias",
    "description": "MongoDB process id as hostname:port, from list_processes.",
}

_PROCESS_DATABASE = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_process_databases",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "process_id": "$param:process_id",
    },
    "x-enum-depends-on": ["group_id", "process_id"],
    "x-enum-value-path": "$.results[*].databaseName",
    "x-enum-label-path": "$.results[*].databaseName",
    "description": "Database name from list_process_databases.",
}

_PARTITION_NAME = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_process_disks",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "process_id": "$param:process_id",
    },
    "x-enum-depends-on": ["group_id", "process_id"],
    "x-enum-value-path": "$.results[*].partitionName",
    "x-enum-label-path": "$.results[*].partitionName",
    "description": "Disk partition name from list_process_disks.",
}

_QUERY_SHAPE_HASH = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_query_shapes",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].queryShapeHash",
    "x-enum-label-path": "$.results[*].namespace",
    "description": "Query shape hash from list_query_shapes.",
}

_SIMULATION_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_overload_simulations",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*].simulationId",
    "x-enum-label-path": "$.results[*].state",
    "description": "Overload simulation id from list_overload_simulations.",
}

_ARCHIVE_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_online_archives",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cluster_name": "$param:cluster_name",
    },
    "x-enum-depends-on": ["group_id", "cluster_name"],
    "x-enum-value-path": "$.results[*]._id",
    "x-enum-label-path": "$.results[*].collName",
    "description": "Online archive id from list_online_archives.",
}

_TENANT_NAME = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_federated_databases",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "description": "Federated database instance name from list_federated_databases.",
}

_PRIVATE_NETWORK_ENDPOINT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_federated_private_endpoints",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].endpointId",
    "x-enum-label-path": "$.results[*].comment",
    "description": "Endpoint id from list_federated_private_endpoints.",
}

_CONTAINER_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_all_network_containers",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].regionName",
    "description": "Network peering container id from list_all_network_containers.",
}

_PEER_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_network_peers",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].statusName",
    "description": "Network peering connection id from list_network_peers.",
}

_ENDPOINT_SERVICE_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_private_endpoint_services",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cloud_provider": "$param:cloud_provider",
    },
    "x-enum-depends-on": ["group_id", "cloud_provider"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].regionName",
    "description": "Private endpoint service id from list_private_endpoint_services.",
}

_EAR_ENDPOINT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_encryption_private_endpoints",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "cloud_provider": "$param:cloud_provider",
    },
    "x-enum-depends-on": ["group_id", "cloud_provider"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].regionName",
    "description": "Endpoint id from list_encryption_private_endpoints.",
}

_LOG_INTEGRATION_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_log_integrations",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].type",
    "description": "Log integration id from list_log_integrations.",
}

_ORG_LOG_INTEGRATION_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_org_log_integrations",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].type",
    "description": "Organization log integration id from list_org_log_integrations.",
}

_METRIC_INTEGRATION_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_metric_integrations",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].providerType",
    "description": "Metric integration id from list_metric_integrations.",
}

_API_KEY_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_org_api_keys",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].desc",
    "description": "Organization API key id from list_org_api_keys.",
}

_PROJECT_API_KEY_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_project_api_keys",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].desc",
    "description": "API key id from list_project_api_keys.",
}

_ORG_KEY_ROLES = {
    "type": "array",
    "minItems": 1,
    "items": {"type": "string", "enum": _ORG_ROLE_ENUM},
    "description": "Organization roles for the key, for example ORG_READ_ONLY.",
}

_ORG_SA_CLIENT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_org_service_accounts",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].clientId",
    "x-enum-label-path": "$.results[*].name",
    "description": "Service account client id from list_org_service_accounts.",
}

_PROJECT_SA_CLIENT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_project_service_accounts",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].clientId",
    "x-enum-label-path": "$.results[*].name",
    "description": "Service account client id from list_project_service_accounts.",
}

_INVOICE_REPORT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_invoice_reports",
    "x-enum-from-args": {"org_id": "$param:org_id", "invoice_id": "$param:invoice_id"},
    "x-enum-depends-on": ["org_id", "invoice_id"],
    "x-enum-value-path": "$.results[*].reportId",
    "x-enum-label-path": "$.results[*].state",
    "description": "Report id from list_invoice_reports.",
}

_RESOURCE_POLICY_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_resource_policies",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].name",
    "description": "Resource policy id from list_resource_policies.",
}

_ENDPOINT_SET_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_rate_limits",
    "x-enum-value-path": "$.results[*].endpointSetId",
    "x-enum-label-path": "$.results[*].endpointSetName",
    "description": "Endpoint set id from list_rate_limits.",
}


BACKUP_CAPABILITIES = [
    _cap(
        "list_backup_private_endpoints",
        "List object storage private endpoints used by Cloud Backups for one cloud provider.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS"],
                "description": "Cloud provider of the private endpoints.",
            },
            **_PAGING,
        },
        required=["group_id", "cloud_provider"],
    ),
    _cap(
        "create_backup_private_endpoint",
        "Create an object storage private endpoint for Cloud Backups in one region.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS"],
                "description": "Cloud provider of the private endpoint.",
            },
            "region_name": {
                "type": "string",
                "description": "Atlas region for the endpoint, for example US_EAST_1.",
            },
        },
        required=["group_id", "cloud_provider", "region_name"],
        destructive=True,
    ),
    _cap(
        "get_backup_private_endpoint",
        "Get one object storage private endpoint used by Cloud Backups.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS"],
                "description": "Cloud provider of the private endpoint.",
            },
            "endpoint_id": _BACKUP_PRIVATE_ENDPOINT_ID,
        },
        required=["group_id", "cloud_provider", "endpoint_id"],
    ),
    _cap(
        "delete_backup_private_endpoint",
        "Delete one object storage private endpoint used by Cloud Backups.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS"],
                "description": "Cloud provider of the private endpoint.",
            },
            "endpoint_id": _BACKUP_PRIVATE_ENDPOINT_ID,
        },
        required=["group_id", "cloud_provider", "endpoint_id"],
        destructive=True,
    ),
    _cap(
        "list_backup_export_buckets",
        "List the cloud storage buckets a project can export snapshots to.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "create_backup_export_bucket",
        "Register a cloud storage bucket as a snapshot export target.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": _CLOUD_PROVIDER,
            "bucket_name": {
                "type": "string",
                "description": "AWS S3 or Google Cloud Storage bucket name.",
            },
            "iam_role_id": {
                "type": "string",
                "description": "Cloud provider access role id from list_cloud_provider_access_roles.",
            },
            "role_id": {
                "type": "string",
                "description": "Azure service principal role id from list_cloud_provider_access_roles.",
            },
            "service_url": {
                "type": "string",
                "description": "Azure Blob Storage container URL.",
            },
            "require_private_networking": {
                "type": "boolean",
                "description": "Export over a private endpoint instead of the public internet.",
            },
        },
        required=["group_id", "cloud_provider"],
        destructive=True,
    ),
    _cap(
        "get_backup_export_bucket",
        "Get one snapshot export bucket.",
        {"group_id": _GROUP_ID, "export_bucket_id": _EXPORT_BUCKET_ID},
        required=["group_id", "export_bucket_id"],
    ),
    _cap(
        "update_backup_export_bucket",
        "Change whether snapshot exports to a bucket use private networking.",
        {
            "group_id": _GROUP_ID,
            "export_bucket_id": _EXPORT_BUCKET_ID,
            "require_private_networking": {
                "type": "boolean",
                "description": "Export over a private endpoint instead of the public internet.",
            },
        },
        required=["group_id", "export_bucket_id", "require_private_networking"],
        destructive=True,
    ),
    _cap(
        "delete_backup_export_bucket",
        "Remove a snapshot export bucket from a project.",
        {"group_id": _GROUP_ID, "export_bucket_id": _EXPORT_BUCKET_ID},
        required=["group_id", "export_bucket_id"],
        destructive=True,
    ),
    _cap(
        "get_backup_compliance_policy",
        "Get the Backup Compliance Policy of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "update_backup_compliance_policy",
        "Set the Backup Compliance Policy of a project. Atlas cannot remove it without MongoDB Support.",
        {
            "group_id": _GROUP_ID,
            "authorized_email": {
                "type": "string",
                "description": "Email of the person who authorized the policy.",
            },
            "authorized_user_first_name": {
                "type": "string",
                "description": "First name of the person who authorized the policy.",
            },
            "authorized_user_last_name": {
                "type": "string",
                "description": "Last name of the person who authorized the policy.",
            },
            "copy_protection_enabled": {
                "type": "boolean",
                "description": "Prevent deletion of snapshots copied to other regions.",
            },
            "encryption_at_rest_enabled": {
                "type": "boolean",
                "description": "Require encryption at rest with customer keys on all clusters.",
            },
            "pit_enabled": {
                "type": "boolean",
                "description": "Require continuous cloud backup on all clusters.",
            },
            "restore_window_days": {
                "type": "integer",
                "minimum": 1,
                "description": "Days back that continuous backup restores can reach.",
            },
            "on_demand_policy_item": {
                "type": "object",
                "description": "On-demand snapshot retention in camelCase, for example retentionUnit.",
            },
            "scheduled_policy_items": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Scheduled snapshot policies in camelCase, with frequencyType and retention.",
            },
            "overwrite_backup_policies": {
                "type": "boolean",
                "description": "Overwrite cluster backup policies that conflict with this policy.",
            },
        },
        required=[
            "group_id",
            "authorized_email",
            "authorized_user_first_name",
            "authorized_user_last_name",
        ],
        destructive=True,
    ),
    _cap(
        "disable_backup_compliance_policy",
        "Disable the Backup Compliance Policy of a project, when Atlas allows it.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "list_backup_exports",
        "List snapshot export jobs for a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME, **_PAGING},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "create_backup_export",
        "Export one snapshot to a registered export bucket.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
            "export_bucket_id": _EXPORT_BUCKET_ID,
            "custom_data": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["key", "value"],
                    "properties": {
                        "key": {"type": "string", "description": "Label key."},
                        "value": {"type": "string", "description": "Label value."},
                    },
                },
                "description": "Key and value labels written with the export metadata.",
            },
        },
        required=["group_id", "cluster_name", "snapshot_id", "export_bucket_id"],
        destructive=True,
    ),
    _cap(
        "get_backup_export",
        "Get one snapshot export job.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "export_id": _EXPORT_JOB_ID,
        },
        required=["group_id", "cluster_name", "export_id"],
    ),
    _cap(
        "list_restore_jobs",
        "List snapshot restore jobs for a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME, **_PAGING},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "get_restore_job",
        "Get one snapshot restore job.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "restore_job_id": _RESTORE_JOB_ID,
        },
        required=["group_id", "cluster_name", "restore_job_id"],
    ),
    _cap(
        "cancel_restore_job",
        "Cancel a snapshot restore job that has not finished.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "restore_job_id": _RESTORE_JOB_ID,
        },
        required=["group_id", "cluster_name", "restore_job_id"],
        destructive=True,
    ),
    _cap(
        "get_backup_schedule",
        "Get the cloud backup schedule and retention policies of a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "update_backup_schedule",
        "Update the cloud backup schedule of a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "schedule": {
                "type": "object",
                "description": "Backup schedule fields in camelCase, for example policies and referenceHourOfDay.",
            },
        },
        required=["group_id", "cluster_name", "schedule"],
        destructive=True,
    ),
    _cap(
        "delete_backup_schedule",
        "Remove all backup schedule policies from a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "get_snapshot",
        "Get one replica set snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
        },
        required=["group_id", "cluster_name", "snapshot_id"],
    ),
    _cap(
        "update_snapshot_retention",
        "Change how long Atlas keeps one snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
            "retention_unit": {
                "type": "string",
                "enum": ["DAYS", "WEEKS", "MONTHS", "YEARS"],
                "description": "Unit for retention_value.",
            },
            "retention_value": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of retention units to keep the snapshot.",
            },
        },
        required=[
            "group_id",
            "cluster_name",
            "snapshot_id",
            "retention_unit",
            "retention_value",
        ],
        destructive=True,
    ),
    _cap(
        "delete_snapshot",
        "Delete one replica set snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
        },
        required=["group_id", "cluster_name", "snapshot_id"],
        destructive=True,
    ),
    _cap(
        "list_snapshot_databases",
        "List the databases stored in one snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
            **_PAGING,
        },
        required=["group_id", "cluster_name", "snapshot_id"],
    ),
    _cap(
        "get_snapshot_database",
        "Get one database stored in a snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
            "database_name": _SNAPSHOT_DATABASE,
        },
        required=["group_id", "cluster_name", "snapshot_id", "database_name"],
    ),
    _cap(
        "list_snapshot_collections",
        "List the collections of one database stored in a snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
            "database_name": _SNAPSHOT_DATABASE,
            **_PAGING,
        },
        required=["group_id", "cluster_name", "snapshot_id", "database_name"],
    ),
    _cap(
        "get_snapshot_collection",
        "Get one collection stored in a snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
            "database_name": _SNAPSHOT_DATABASE,
            "collection_name": _SNAPSHOT_COLLECTION,
        },
        required=[
            "group_id",
            "cluster_name",
            "snapshot_id",
            "database_name",
            "collection_name",
        ],
    ),
    _cap(
        "list_sharded_cluster_snapshots",
        "List snapshots of a sharded cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "get_sharded_cluster_snapshot",
        "Get one sharded cluster snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _SHARDED_SNAPSHOT_ID,
        },
        required=["group_id", "cluster_name", "snapshot_id"],
    ),
    _cap(
        "delete_sharded_cluster_snapshot",
        "Delete one sharded cluster snapshot.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "snapshot_id": _SHARDED_SNAPSHOT_ID,
        },
        required=["group_id", "cluster_name", "snapshot_id"],
        destructive=True,
    ),
    _cap(
        "list_collection_restore_jobs",
        "List collection and database level restore jobs for a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME, **_PAGING},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "create_collection_restore_job",
        "Restore selected collections or databases from a snapshot or point in time.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "target_group_id": {
                "type": "string",
                "description": "Project id of the target cluster, from list_projects.",
            },
            "target_cluster_name": {
                "type": "string",
                "description": "Cluster to restore into, from list_clusters.",
            },
            "index_strategy": {
                "type": "string",
                "enum": ["ALL", "NONE", "ALL_EXCEPT_TTL"],
                "description": "Which indexes to rebuild after the restore.",
            },
            "write_strategy": {
                "type": "string",
                "enum": ["CREATE_NEW", "OVERWRITE_EXISTING"],
                "description": "How to handle existing target namespaces.",
            },
            "snapshot_id": _BACKUP_SNAPSHOT_ID,
            "point_in_time_utc_seconds": {
                "type": "integer",
                "minimum": 0,
                "description": "Point in time to restore, in seconds since the epoch.",
            },
            "oplog_ts": {
                "type": "integer",
                "minimum": 0,
                "description": "Oplog timestamp seconds to restore to.",
            },
            "oplog_inc": {
                "type": "integer",
                "minimum": 0,
                "description": "Oplog increment to restore to, used with oplog_ts.",
            },
            "collections": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["sourceNamespace"],
                    "properties": {
                        "sourceNamespace": {
                            "type": "string",
                            "description": "Namespace in the snapshot, as db or db.collection.",
                        },
                        "targetNamespace": {
                            "type": "string",
                            "description": "Namespace to restore into. Defaults to the source.",
                        },
                    },
                },
                "description": "Collections to restore, in camelCase.",
            },
            "databases": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["sourceNamespace"],
                    "properties": {
                        "sourceNamespace": {
                            "type": "string",
                            "description": "Namespace in the snapshot, as db or db.collection.",
                        },
                        "targetNamespace": {
                            "type": "string",
                            "description": "Namespace to restore into. Defaults to the source.",
                        },
                    },
                },
                "description": "Databases to restore, in camelCase.",
            },
            "collection_suffix": {
                "type": "string",
                "description": "Suffix appended to restored collection names.",
            },
            "database_suffix": {
                "type": "string",
                "description": "Suffix appended to restored database names.",
            },
        },
        required=[
            "group_id",
            "cluster_name",
            "target_group_id",
            "target_cluster_name",
            "index_strategy",
            "write_strategy",
        ],
        destructive=True,
    ),
    _cap(
        "get_collection_restore_job",
        "Get one collection restore job.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "job_id": _COLLECTION_RESTORE_JOB_ID,
        },
        required=["group_id", "cluster_name", "job_id"],
    ),
    _cap(
        "list_collection_restore_job_collections",
        "List the per collection state of a collection restore job.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "job_id": _COLLECTION_RESTORE_JOB_ID,
            "state": {
                "type": "string",
                "enum": [
                    "NOT_STARTED",
                    "IN_PROGRESS",
                    "FINALIZING",
                    "NOT_FOUND",
                    "UNSUPPORTED",
                    "SUCCESSFUL",
                    "ROLLBACK",
                    "NOT_RESTORED",
                    "FAILED",
                ],
                "description": "Only return collections in this state.",
            },
            "source_namespace": {
                "type": "string",
                "description": "Only return this source namespace.",
            },
            "target_namespace": {
                "type": "string",
                "description": "Only return this target namespace.",
            },
            **_PAGING,
        },
        required=["group_id", "cluster_name", "job_id"],
    ),
    _cap(
        "get_collection_restore_job_collection",
        "Get the restore state of one collection in a collection restore job.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "job_id": _COLLECTION_RESTORE_JOB_ID,
            "source_namespace": {
                "type": "string",
                "description": "Source namespace from list_collection_restore_job_collections.",
            },
        },
        required=["group_id", "cluster_name", "job_id", "source_namespace"],
    ),
]


FLEX_BACKUP_CAPABILITIES = [
    _cap(
        "list_flex_snapshots",
        "List the daily snapshots of a Flex cluster.",
        {"group_id": _GROUP_ID, "name": _FLEX_NAME, **_PAGING},
        required=["group_id", "name"],
    ),
    _cap(
        "get_flex_snapshot",
        "Get one Flex cluster snapshot.",
        {"group_id": _GROUP_ID, "name": _FLEX_NAME, "snapshot_id": _FLEX_SNAPSHOT_ID},
        required=["group_id", "name", "snapshot_id"],
    ),
    _cap(
        "download_flex_snapshot",
        "Start a download job for one Flex cluster snapshot. The download link is not returned.",
        {"group_id": _GROUP_ID, "name": _FLEX_NAME, "snapshot_id": _FLEX_SNAPSHOT_ID},
        required=["group_id", "name", "snapshot_id"],
        destructive=True,
    ),
    _cap(
        "list_flex_restore_jobs",
        "List restore jobs for a Flex cluster.",
        {"group_id": _GROUP_ID, "name": _FLEX_NAME, **_PAGING},
        required=["group_id", "name"],
    ),
    _cap(
        "create_flex_restore_job",
        "Restore a Flex cluster snapshot onto a target cluster.",
        {
            "group_id": _GROUP_ID,
            "name": _FLEX_NAME,
            "snapshot_id": _FLEX_SNAPSHOT_ID,
            "target_deployment_item_name": {
                "type": "string",
                "description": "Cluster to restore into, from list_clusters or list_flex_clusters.",
            },
            "target_project_id": {
                "type": "string",
                "description": "Project id of the target cluster. Defaults to group_id.",
            },
        },
        required=["group_id", "name", "snapshot_id", "target_deployment_item_name"],
        destructive=True,
    ),
    _cap(
        "get_flex_restore_job",
        "Get one Flex cluster restore job.",
        {
            "group_id": _GROUP_ID,
            "name": _FLEX_NAME,
            "restore_job_id": _FLEX_RESTORE_JOB_ID,
        },
        required=["group_id", "name", "restore_job_id"],
    ),
]


MONITORING_CAPABILITIES = [
    _cap(
        "list_processes",
        "List the MongoDB processes (mongod and mongos) running in a project.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_process",
        "Get one MongoDB process.",
        {"group_id": _GROUP_ID, "process_id": _PROCESS_ID},
        required=["group_id", "process_id"],
    ),
    _cap(
        "download_cluster_log",
        "Read a cluster host's mongod, mongos or audit log for debugging. Keeps the last 1 MB.",
        {
            "group_id": _GROUP_ID,
            "host_name": {
                "type": "string",
                "description": "Process hostname without the port, from list_processes.",
            },
            "log_name": {
                "type": "string",
                "enum": ["mongodb", "mongos", "mongodb-audit-log", "mongos-audit-log"],
                "description": "Which log to read. Audit logs need database auditing enabled.",
            },
            "start_date": {
                "type": "integer",
                "minimum": 1199145600,
                "description": "Start of the window in seconds since the epoch.",
            },
            "end_date": {
                "type": "integer",
                "minimum": 1199145600,
                "description": "End of the window in seconds since the epoch.",
            },
        },
        required=["group_id", "host_name", "log_name"],
    ),
    _cap(
        "get_process_measurements",
        "Get hardware and status metrics for one MongoDB process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "granularity": {
                "type": "string",
                "description": "Metric interval as an ISO 8601 duration, for example PT1M.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "metrics": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Measurement names to return, for example CONNECTIONS. Omit for all.",
            },
        },
        required=["group_id", "process_id", "granularity"],
    ),
    _cap(
        "list_process_databases",
        "List the databases on one MongoDB process.",
        {"group_id": _GROUP_ID, "process_id": _PROCESS_ID, **_PAGING},
        required=["group_id", "process_id"],
    ),
    _cap(
        "get_process_database",
        "Get one database on a MongoDB process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "database_name": _PROCESS_DATABASE,
        },
        required=["group_id", "process_id", "database_name"],
    ),
    _cap(
        "get_process_database_measurements",
        "Get storage metrics for one database on a MongoDB process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "database_name": _PROCESS_DATABASE,
            "granularity": {
                "type": "string",
                "description": "Metric interval as an ISO 8601 duration, for example PT1M.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "metrics": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Measurement names to return, for example CONNECTIONS. Omit for all.",
            },
        },
        required=["group_id", "process_id", "database_name", "granularity"],
    ),
    _cap(
        "list_process_disks",
        "List the disk partitions of one MongoDB process.",
        {"group_id": _GROUP_ID, "process_id": _PROCESS_ID, **_PAGING},
        required=["group_id", "process_id"],
    ),
    _cap(
        "get_process_disk",
        "Get one disk partition of a MongoDB process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "partition_name": _PARTITION_NAME,
        },
        required=["group_id", "process_id", "partition_name"],
    ),
    _cap(
        "get_process_disk_measurements",
        "Get disk metrics for one partition of a MongoDB process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "partition_name": _PARTITION_NAME,
            "granularity": {
                "type": "string",
                "description": "Metric interval as an ISO 8601 duration, for example PT1M.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "metrics": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Measurement names to return, for example CONNECTIONS. Omit for all.",
            },
        },
        required=["group_id", "process_id", "partition_name", "granularity"],
    ),
    _cap(
        "list_search_metric_types",
        "List the Atlas Search metric types available for one process.",
        {"group_id": _GROUP_ID, "process_id": _PROCESS_ID},
        required=["group_id", "process_id"],
    ),
    _cap(
        "get_search_metrics",
        "Get Atlas Search hardware and status metrics for one process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "granularity": {
                "type": "string",
                "description": "Metric interval as an ISO 8601 duration, for example PT1M.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "metrics": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Atlas Search metric names to return, from list_search_metric_types.",
            },
        },
        required=["group_id", "process_id", "granularity", "metrics"],
    ),
    _cap(
        "list_search_namespace_index_metrics",
        "Get Atlas Search metrics for every index on one collection.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "database_name": {
                "type": "string",
                "description": "Database that holds the indexed collection.",
            },
            "collection_name": {
                "type": "string",
                "description": "Collection the search indexes target.",
            },
            "granularity": {
                "type": "string",
                "description": "Metric interval as an ISO 8601 duration, for example PT1M.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "metrics": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Atlas Search metric names to return, from list_search_metric_types.",
            },
        },
        required=[
            "group_id",
            "process_id",
            "database_name",
            "collection_name",
            "granularity",
            "metrics",
        ],
    ),
    _cap(
        "get_search_index_metrics",
        "Get Atlas Search metrics for one search index.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "database_name": {
                "type": "string",
                "description": "Database that holds the indexed collection.",
            },
            "collection_name": {
                "type": "string",
                "description": "Collection the search index targets.",
            },
            "index_name": {
                "type": "string",
                "description": "Search index name from list_search_indexes.",
            },
            "granularity": {
                "type": "string",
                "description": "Metric interval as an ISO 8601 duration, for example PT1M.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "metrics": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Atlas Search metric names to return, from list_search_metric_types.",
            },
        },
        required=[
            "group_id",
            "process_id",
            "database_name",
            "collection_name",
            "index_name",
            "granularity",
            "metrics",
        ],
    ),
    _cap(
        "get_cluster_access_history",
        "Get database authentication attempts for a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "auth_result": {
                "type": "boolean",
                "description": "Only return successful (true) or failed (false) authentications.",
            },
            "start": {
                "type": "integer",
                "minimum": 0,
                "description": "Start of the window in milliseconds since the epoch.",
            },
            "end": {
                "type": "integer",
                "minimum": 0,
                "description": "End of the window in milliseconds since the epoch.",
            },
            "ip_address": {
                "type": "string",
                "description": "Only return attempts from this client IP address.",
            },
            "n_logs": {
                "type": "integer",
                "minimum": 0,
                "maximum": 20000,
                "description": "Maximum number of log lines to return.",
            },
        },
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "get_process_access_history",
        "Get database authentication attempts for one host.",
        {
            "group_id": _GROUP_ID,
            "hostname": {
                "type": "string",
                "description": "Process hostname without the port, from list_processes.",
            },
            "auth_result": {
                "type": "boolean",
                "description": "Only return successful (true) or failed (false) authentications.",
            },
            "start": {
                "type": "integer",
                "minimum": 0,
                "description": "Start of the window in milliseconds since the epoch.",
            },
            "end": {
                "type": "integer",
                "minimum": 0,
                "description": "End of the window in milliseconds since the epoch.",
            },
            "ip_address": {
                "type": "string",
                "description": "Only return attempts from this client IP address.",
            },
            "n_logs": {
                "type": "integer",
                "minimum": 0,
                "maximum": 20000,
                "description": "Maximum number of log lines to return.",
            },
        },
        required=["group_id", "hostname"],
    ),
    _cap(
        "get_project_activity_feed",
        "Get a pre-filtered Atlas UI link to the activity feed of a project.",
        {
            "group_id": _GROUP_ID,
            "event_types": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these event types, from list_event_types.",
            },
            "min_date": {
                "type": "string",
                "format": "date-time",
                "description": "Earliest event time as an ISO 8601 timestamp.",
            },
            "max_date": {
                "type": "string",
                "format": "date-time",
                "description": "Latest event time as an ISO 8601 timestamp.",
            },
            "cluster_names": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include events for these clusters, from list_clusters.",
            },
        },
        required=["group_id"],
    ),
    _cap(
        "get_org_activity_feed",
        "Get a pre-filtered Atlas UI link to the activity feed of an organization.",
        {
            "org_id": _ORG_ID,
            "event_types": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these event types, from list_event_types.",
            },
            "min_date": {
                "type": "string",
                "format": "date-time",
                "description": "Earliest event time as an ISO 8601 timestamp.",
            },
            "max_date": {
                "type": "string",
                "format": "date-time",
                "description": "Latest event time as an ISO 8601 timestamp.",
            },
        },
        required=["org_id"],
    ),
]


COLLECTION_METRICS_CAPABILITIES = [
    _cap(
        "list_collection_metric_names",
        "List the collection level latency metric names Atlas can report.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "get_cluster_ranked_namespaces",
        "Rank the busiest namespaces of a cluster by query latency.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "cluster_view": {
                "type": "string",
                "enum": ["PRIMARY", "SECONDARY", "INDIVIDUAL_PROCESS"],
                "description": "Cluster topology to report on.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
        },
        required=["group_id", "cluster_name", "cluster_view"],
    ),
    _cap(
        "get_cluster_collection_latency",
        "Get query latency metrics for one collection across a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "cluster_view": {
                "type": "string",
                "enum": ["PRIMARY", "SECONDARY", "INDIVIDUAL_PROCESS"],
                "description": "Cluster topology to report on.",
            },
            "database_name": {
                "type": "string",
                "description": "Database that holds the collection.",
            },
            "collection_name": {
                "type": "string",
                "description": "Collection to report on.",
            },
            "metrics": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Latency metric names to return, from list_collection_metric_names.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
        },
        required=[
            "group_id",
            "cluster_name",
            "cluster_view",
            "database_name",
            "collection_name",
        ],
    ),
    _cap(
        "get_process_ranked_namespaces",
        "Rank the busiest namespaces of one process by query latency.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
        },
        required=["group_id", "process_id"],
    ),
    _cap(
        "get_process_collection_latency",
        "Get query latency metrics for one collection on one process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "database_name": {
                "type": "string",
                "description": "Database that holds the collection.",
            },
            "collection_name": {
                "type": "string",
                "description": "Collection to report on.",
            },
            "metrics": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Latency metric names to return, from list_collection_metric_names.",
            },
            "start": {
                "type": "string",
                "format": "date-time",
                "description": "Start of the reporting window as an ISO 8601 timestamp. Use with end.",
            },
            "end": {
                "type": "string",
                "format": "date-time",
                "description": "End of the reporting window as an ISO 8601 timestamp. Use with start.",
            },
            "period": {
                "type": "string",
                "description": "Time span to report as an ISO 8601 duration, for example PT10H. Omit with start and end.",
            },
        },
        required=["group_id", "process_id", "database_name", "collection_name"],
    ),
    _cap(
        "list_pinned_namespaces",
        "List the namespaces pinned for collection level metrics on a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "pin_namespaces",
        "Replace the pinned namespaces of a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "namespaces": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Namespaces as db.collection, up to 100 per cluster.",
            },
        },
        required=["group_id", "cluster_name", "namespaces"],
        destructive=True,
    ),
    _cap(
        "add_pinned_namespaces",
        "Add namespaces to the pinned list of a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "namespaces": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Namespaces as db.collection, up to 100 per cluster.",
            },
        },
        required=["group_id", "cluster_name", "namespaces"],
        destructive=True,
    ),
    _cap(
        "unpin_namespaces",
        "Remove namespaces from the pinned list of a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "namespaces": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Namespaces as db.collection, up to 100 per cluster.",
            },
        },
        required=["group_id", "cluster_name", "namespaces"],
        destructive=True,
    ),
]


PERFORMANCE_CAPABILITIES = [
    _cap(
        "list_drop_index_suggestions",
        "List unused, redundant, and hidden indexes the Performance Advisor suggests dropping.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "get_schema_advice",
        "Get schema design advice for a cluster from the Performance Advisor.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "list_cluster_suggested_indexes",
        "List indexes the Performance Advisor suggests creating on a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "process_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these process ids, from list_processes.",
            },
            "namespaces": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these namespaces, as db.collection.",
            },
            "since": {
                "type": "integer",
                "minimum": 0,
                "description": "Start of the window in milliseconds since the epoch.",
            },
            "until": {
                "type": "integer",
                "minimum": 0,
                "description": "End of the window in milliseconds since the epoch.",
            },
        },
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "list_slow_query_namespaces",
        "List namespaces with slow queries on one process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "duration": {
                "type": "integer",
                "minimum": 0,
                "description": "Length of the window in milliseconds, counted from since.",
            },
            "since": {
                "type": "integer",
                "minimum": 0,
                "description": "Start of the window in milliseconds since the epoch.",
            },
        },
        required=["group_id", "process_id"],
    ),
    _cap(
        "list_slow_queries",
        "List slow query log lines for one process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "duration": {
                "type": "integer",
                "minimum": 0,
                "description": "Length of the window in milliseconds, counted from since.",
            },
            "namespaces": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these namespaces, as db.collection.",
            },
            "n_logs": {
                "type": "integer",
                "minimum": 0,
                "maximum": 20000,
                "description": "Maximum number of log lines to return.",
            },
            "since": {
                "type": "integer",
                "minimum": 0,
                "description": "Start of the window in milliseconds since the epoch.",
            },
            "include_metrics": {
                "type": "boolean",
                "description": "Include query metrics with each log line.",
            },
            "include_replica_state": {
                "type": "boolean",
                "description": "Include the replica state of the node.",
            },
            "include_op_type": {
                "type": "boolean",
                "description": "Include the operation type.",
            },
        },
        required=["group_id", "process_id"],
    ),
    _cap(
        "list_process_suggested_indexes",
        "List indexes the Performance Advisor suggests creating for one process.",
        {
            "group_id": _GROUP_ID,
            "process_id": _PROCESS_ID,
            "duration": {
                "type": "integer",
                "minimum": 0,
                "description": "Length of the window in milliseconds, counted from since.",
            },
            "namespaces": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these namespaces, as db.collection.",
            },
            "n_examples": {
                "type": "integer",
                "minimum": 0,
                "description": "Example queries to return per suggested index.",
            },
            "n_indexes": {
                "type": "integer",
                "minimum": 0,
                "description": "Maximum number of suggested indexes to return.",
            },
            "since": {
                "type": "integer",
                "minimum": 0,
                "description": "Start of the window in milliseconds since the epoch.",
            },
            **_PAGING,
        },
        required=["group_id", "process_id"],
    ),
    _cap(
        "get_managed_slow_ms",
        "Get whether Atlas manages the slow operation threshold of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "enable_managed_slow_ms",
        "Let Atlas manage the slow operation threshold of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "disable_managed_slow_ms",
        "Stop Atlas from managing the slow operation threshold of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
]


QUERY_SHAPE_CAPABILITIES = [
    _cap(
        "list_query_shape_summaries",
        "Summarize query statistics by query shape for a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "since": {
                "type": "integer",
                "minimum": 0,
                "description": "Start of the window in milliseconds since the epoch.",
            },
            "until": {
                "type": "integer",
                "minimum": 0,
                "description": "End of the window in milliseconds since the epoch.",
            },
            "process_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these process ids, from list_processes.",
            },
            "namespaces": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these namespaces, as db.collection.",
            },
            "commands": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these commands, for example find or aggregate.",
            },
            "n_summaries": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum number of summaries to return.",
            },
            "series": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Statistic series to include, for example TOTAL_EXECUTION_TIME.",
            },
            "query_shape_hashes": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these query shape hashes.",
            },
        },
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "get_query_shape_details",
        "Get detailed statistics for one query shape on a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "query_shape_hash": _QUERY_SHAPE_HASH,
            "since": {
                "type": "integer",
                "minimum": 0,
                "description": "Start of the window in milliseconds since the epoch.",
            },
            "until": {
                "type": "integer",
                "minimum": 0,
                "description": "End of the window in milliseconds since the epoch.",
            },
            "process_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only include these process ids, from list_processes.",
            },
        },
        required=["group_id", "cluster_name", "query_shape_hash"],
    ),
    _cap(
        "list_query_shapes",
        "Find query shapes a cluster is rejecting, with the hashes set_query_shape_status takes.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "status": {
                "type": "string",
                "enum": ["REJECTED"],
                "description": "Only return shapes with this status.",
            },
            **_PAGING,
        },
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "get_query_shape",
        "Get one query shape and its rejection status.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "query_shape_hash": _QUERY_SHAPE_HASH,
        },
        required=["group_id", "cluster_name", "query_shape_hash"],
    ),
    _cap(
        "set_query_shape_status",
        "Reject or allow queries that match one query shape.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "query_shape_hash": _QUERY_SHAPE_HASH,
            "status": {
                "type": "string",
                "enum": ["REJECTED", "UNREJECTED"],
                "description": "REJECTED blocks matching queries; UNREJECTED allows them.",
            },
        },
        required=["group_id", "cluster_name", "query_shape_hash", "status"],
        destructive=True,
    ),
]


CLUSTER_SETTINGS_CAPABILITIES = [
    _cap(
        "get_cluster_adaptive_settings",
        "Get the adaptive overload protection settings of a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "update_cluster_adaptive_settings",
        "Update the adaptive overload protection settings of a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "adaptive_settings_overrides": {
                "type": "object",
                "description": "Setting overrides in camelCase, keyed by setting name.",
            },
        },
        required=["group_id", "cluster_name", "adaptive_settings_overrides"],
        destructive=True,
    ),
    _cap(
        "list_overload_simulations",
        "List overload protection simulations for a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME, **_PAGING},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "create_overload_simulation",
        "Start an overload protection simulation on a cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "duration_seconds": {
                "type": "integer",
                "minimum": 1,
                "description": "How long the simulation runs, in seconds.",
            },
        },
        required=["group_id", "cluster_name", "duration_seconds"],
        destructive=True,
    ),
    _cap(
        "get_overload_simulation",
        "Get one overload protection simulation.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "simulation_id": _SIMULATION_ID,
        },
        required=["group_id", "cluster_name", "simulation_id"],
    ),
    _cap(
        "delete_overload_simulation",
        "Stop and delete one overload protection simulation.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "simulation_id": _SIMULATION_ID,
        },
        required=["group_id", "cluster_name", "simulation_id"],
        destructive=True,
    ),
    _cap(
        "get_global_writes",
        "Get the managed namespaces and custom zone mappings of a global cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "add_custom_zone_mappings",
        "Map locations to zones on a global cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "custom_zone_mappings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["location", "zone"],
                    "properties": {
                        "location": {
                            "type": "string",
                            "description": "ISO 3166 location code, for example US-NY.",
                        },
                        "zone": {
                            "type": "string",
                            "description": "Zone name from the cluster replication specs.",
                        },
                    },
                },
                "minItems": 1,
                "description": "Location to zone pairs.",
            },
        },
        required=["group_id", "cluster_name", "custom_zone_mappings"],
        destructive=True,
    ),
    _cap(
        "delete_custom_zone_mappings",
        "Remove all custom zone mappings from a global cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME},
        required=["group_id", "cluster_name"],
        destructive=True,
    ),
    _cap(
        "create_managed_namespace",
        "Shard a collection as a managed namespace on a global cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "db": {
                "type": "string",
                "description": "Database that holds the collection.",
            },
            "collection": {"type": "string", "description": "Collection to manage."},
            "custom_shard_key": {
                "type": "string",
                "description": "Second field of the compound shard key, after location.",
            },
            "is_custom_shard_key_hashed": {
                "type": "boolean",
                "description": "Hash the custom shard key.",
            },
            "is_shard_key_unique": {
                "type": "boolean",
                "description": "Enforce a unique shard key.",
            },
            "num_initial_chunks": {
                "type": "integer",
                "minimum": 1,
                "description": "Initial chunk count for an empty hashed shard key collection.",
            },
            "presplit_hashed_zones": {
                "type": "boolean",
                "description": "Create chunks for each zone up front.",
            },
        },
        required=["group_id", "cluster_name", "db", "collection", "custom_shard_key"],
        destructive=True,
    ),
    _cap(
        "delete_managed_namespace",
        "Remove one managed namespace from a global cluster.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "db": {
                "type": "string",
                "description": "Database of the managed namespace, from get_global_writes.",
            },
            "collection": {
                "type": "string",
                "description": "Collection of the managed namespace, from get_global_writes.",
            },
        },
        required=["group_id", "cluster_name", "db", "collection"],
        destructive=True,
    ),
    _cap(
        "list_online_archives",
        "List the online archives of a cluster.",
        {"group_id": _GROUP_ID, "cluster_name": _CLUSTER_NAME, **_PAGING},
        required=["group_id", "cluster_name"],
    ),
    _cap(
        "create_online_archive",
        "Create an online archive that moves old documents to cloud object storage.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "db_name": {
                "type": "string",
                "description": "Database that holds the collection.",
            },
            "coll_name": {"type": "string", "description": "Collection to archive."},
            "collection_type": {
                "type": "string",
                "enum": ["STANDARD", "TIMESERIES"],
                "description": "Collection type.",
            },
            "partition_fields": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Query fields to partition by, in camelCase with fieldName and order.",
            },
            "data_process_region": {
                "type": "object",
                "description": "Archive storage region in camelCase, with cloudProvider and region.",
            },
            "criteria": {
                "type": "object",
                "description": "Archiving rule in camelCase, with type DATE or CUSTOM and its fields.",
            },
            "data_expiration_rule": {
                "type": "object",
                "description": 'Expiry rule in camelCase, for example {"expireAfterDays": 30}.',
            },
            "schedule": {
                "type": "object",
                "description": "Archiving schedule in camelCase, with type DEFAULT, DAILY, WEEKLY, or MONTHLY.",
            },
            "paused": {
                "type": "boolean",
                "description": "Create or keep the archive paused.",
            },
        },
        required=["group_id", "cluster_name", "db_name", "coll_name", "criteria"],
        destructive=True,
    ),
    _cap(
        "get_online_archive",
        "Get one online archive.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "archive_id": _ARCHIVE_ID,
        },
        required=["group_id", "cluster_name", "archive_id"],
    ),
    _cap(
        "update_online_archive",
        "Update the rule, schedule, or paused state of an online archive.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "archive_id": _ARCHIVE_ID,
            "criteria": {
                "type": "object",
                "description": "Archiving rule in camelCase, with type DATE or CUSTOM and its fields.",
            },
            "data_expiration_rule": {
                "type": "object",
                "description": 'Expiry rule in camelCase, for example {"expireAfterDays": 30}.',
            },
            "schedule": {
                "type": "object",
                "description": "Archiving schedule in camelCase, with type DEFAULT, DAILY, WEEKLY, or MONTHLY.",
            },
            "paused": {
                "type": "boolean",
                "description": "Create or keep the archive paused.",
            },
        },
        required=["group_id", "cluster_name", "archive_id"],
        destructive=True,
    ),
    _cap(
        "delete_online_archive",
        "Delete an online archive and its archived data.",
        {
            "group_id": _GROUP_ID,
            "cluster_name": _CLUSTER_NAME,
            "archive_id": _ARCHIVE_ID,
        },
        required=["group_id", "cluster_name", "archive_id"],
        destructive=True,
    ),
]


DATA_FEDERATION_CAPABILITIES = [
    _cap(
        "list_federated_databases",
        "List the federated database instances in a project.",
        {
            "group_id": _GROUP_ID,
            "type": {
                "type": "string",
                "enum": ["USER", "ONLINE_ARCHIVE"],
                "description": "Only return this kind of instance.",
            },
        },
        required=["group_id"],
    ),
    _cap(
        "create_federated_database",
        "Create a federated database instance.",
        {
            "group_id": _GROUP_ID,
            "name": {
                "type": "string",
                "description": "Name of the federated database instance.",
            },
            "storage": {
                "type": "object",
                "description": "Storage config in camelCase, with databases and stores.",
            },
            "data_process_region": {
                "type": "object",
                "description": "Processing region in camelCase, with cloudProvider and region.",
            },
            "cloud_provider_config": {
                "type": "object",
                "description": "Cloud provider access config in camelCase, for example aws.roleId.",
            },
            "skip_role_validation": {
                "type": "boolean",
                "description": "Skip validating the cloud provider access role.",
            },
        },
        required=["group_id", "name"],
        destructive=True,
    ),
    _cap(
        "get_federated_database",
        "Get one federated database instance.",
        {"group_id": _GROUP_ID, "tenant_name": _TENANT_NAME},
        required=["group_id", "tenant_name"],
    ),
    _cap(
        "update_federated_database",
        "Update a federated database instance.",
        {
            "group_id": _GROUP_ID,
            "tenant_name": _TENANT_NAME,
            "name": {
                "type": "string",
                "description": "Name of the federated database instance.",
            },
            "storage": {
                "type": "object",
                "description": "Storage config in camelCase, with databases and stores.",
            },
            "data_process_region": {
                "type": "object",
                "description": "Processing region in camelCase, with cloudProvider and region.",
            },
            "cloud_provider_config": {
                "type": "object",
                "description": "Cloud provider access config in camelCase, for example aws.roleId.",
            },
            "skip_role_validation": {
                "type": "boolean",
                "description": "Skip validating the cloud provider access role.",
            },
        },
        required=["group_id", "tenant_name", "skip_role_validation"],
        destructive=True,
    ),
    _cap(
        "delete_federated_database",
        "Delete a federated database instance.",
        {"group_id": _GROUP_ID, "tenant_name": _TENANT_NAME},
        required=["group_id", "tenant_name"],
        destructive=True,
    ),
    _cap(
        "list_federated_database_limits",
        "List the query limits of a federated database instance.",
        {"group_id": _GROUP_ID, "tenant_name": _TENANT_NAME},
        required=["group_id", "tenant_name"],
    ),
    _cap(
        "get_federated_database_limit",
        "Get one query limit of a federated database instance.",
        {
            "group_id": _GROUP_ID,
            "tenant_name": _TENANT_NAME,
            "limit_name": {
                "type": "string",
                "enum": [
                    "bytesProcessed.query",
                    "bytesProcessed.daily",
                    "bytesProcessed.weekly",
                    "bytesProcessed.monthly",
                ],
                "description": "Query limit name.",
            },
        },
        required=["group_id", "tenant_name", "limit_name"],
    ),
    _cap(
        "set_federated_database_limit",
        "Set one query limit of a federated database instance.",
        {
            "group_id": _GROUP_ID,
            "tenant_name": _TENANT_NAME,
            "limit_name": {
                "type": "string",
                "enum": [
                    "bytesProcessed.query",
                    "bytesProcessed.daily",
                    "bytesProcessed.weekly",
                    "bytesProcessed.monthly",
                ],
                "description": "Query limit name.",
            },
            "value": {
                "type": "integer",
                "minimum": 0,
                "description": "Limit in bytes.",
            },
            "overrun_policy": {
                "type": "string",
                "enum": ["BLOCK", "BLOCK_AND_KILL"],
                "description": "What happens when a query crosses the limit.",
            },
        },
        required=["group_id", "tenant_name", "limit_name", "value"],
        destructive=True,
    ),
    _cap(
        "delete_federated_database_limit",
        "Remove one query limit from a federated database instance.",
        {
            "group_id": _GROUP_ID,
            "tenant_name": _TENANT_NAME,
            "limit_name": {
                "type": "string",
                "enum": [
                    "bytesProcessed.query",
                    "bytesProcessed.daily",
                    "bytesProcessed.weekly",
                    "bytesProcessed.monthly",
                ],
                "description": "Query limit name.",
            },
        },
        required=["group_id", "tenant_name", "limit_name"],
        destructive=True,
    ),
    _cap(
        "list_federated_private_endpoints",
        "List private endpoints for federated database instances and online archives.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "create_federated_private_endpoint",
        "Add a private endpoint for federated database instances and online archives.",
        {
            "group_id": _GROUP_ID,
            "endpoint_id": {
                "type": "string",
                "description": "Cloud provider endpoint id, for example vpce-0123456789abcdef0.",
            },
            "provider": {
                "type": "string",
                "enum": ["AWS", "AZURE"],
                "description": "Cloud provider of the endpoint.",
            },
            "region": {
                "type": "string",
                "description": "Cloud provider region of the endpoint.",
            },
            "comment": {
                "type": "string",
                "description": "Note that describes the endpoint.",
            },
            "customer_endpoint_dns_name": {
                "type": "string",
                "description": "DNS name of the endpoint.",
            },
            "customer_endpoint_ip_address": {
                "type": "string",
                "description": "Private IP address of an Azure endpoint.",
            },
            "azure_link_id": {
                "type": "string",
                "description": "Azure private link id of the endpoint.",
            },
        },
        required=["group_id", "endpoint_id"],
        destructive=True,
    ),
    _cap(
        "get_federated_private_endpoint",
        "Get one private endpoint for federated database instances.",
        {"group_id": _GROUP_ID, "endpoint_id": _PRIVATE_NETWORK_ENDPOINT_ID},
        required=["group_id", "endpoint_id"],
    ),
    _cap(
        "delete_federated_private_endpoint",
        "Remove one private endpoint for federated database instances.",
        {"group_id": _GROUP_ID, "endpoint_id": _PRIVATE_NETWORK_ENDPOINT_ID},
        required=["group_id", "endpoint_id"],
        destructive=True,
    ),
]


NETWORK_CAPABILITIES = [
    _cap(
        "list_network_containers",
        "List network peering containers in a project for one cloud provider.",
        {
            "group_id": _GROUP_ID,
            "provider_name": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP"],
                "description": "Cloud provider of the containers.",
            },
            **_PAGING,
        },
        required=["group_id", "provider_name"],
    ),
    _cap(
        "list_all_network_containers",
        "List network peering containers in a project for every cloud provider.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "create_network_container",
        "Create a network peering container for a cloud provider region.",
        {
            "group_id": _GROUP_ID,
            "container": {
                "type": "object",
                "required": ["providerName"],
                "properties": {
                    "providerName": {
                        "type": "string",
                        "enum": ["AWS", "AZURE", "GCP"],
                        "description": "Cloud provider for the container or peering connection.",
                    },
                },
                "description": "Container in camelCase, with providerName, atlasCidrBlock, and regionName or region.",
            },
        },
        required=["group_id", "container"],
        destructive=True,
    ),
    _cap(
        "get_network_container",
        "Get one network peering container.",
        {"group_id": _GROUP_ID, "container_id": _CONTAINER_ID},
        required=["group_id", "container_id"],
    ),
    _cap(
        "update_network_container",
        "Update a network peering container that has no clusters yet.",
        {
            "group_id": _GROUP_ID,
            "container_id": _CONTAINER_ID,
            "container": {
                "type": "object",
                "required": ["providerName"],
                "properties": {
                    "providerName": {
                        "type": "string",
                        "enum": ["AWS", "AZURE", "GCP"],
                        "description": "Cloud provider for the container or peering connection.",
                    },
                },
                "description": "Container in camelCase, with providerName, atlasCidrBlock, and regionName or region.",
            },
        },
        required=["group_id", "container_id", "container"],
        destructive=True,
    ),
    _cap(
        "delete_network_container",
        "Delete a network peering container that has no clusters or peers.",
        {"group_id": _GROUP_ID, "container_id": _CONTAINER_ID},
        required=["group_id", "container_id"],
        destructive=True,
    ),
    _cap(
        "list_network_peers",
        "List network peering connections in a project.",
        {
            "group_id": _GROUP_ID,
            "provider_name": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP"],
                "description": "Only return peers on this cloud provider.",
            },
            **_PAGING,
        },
        required=["group_id"],
    ),
    _cap(
        "create_network_peer",
        "Create a network peering connection to your cloud provider network.",
        {
            "group_id": _GROUP_ID,
            "peer": {
                "type": "object",
                "required": ["providerName"],
                "properties": {
                    "providerName": {
                        "type": "string",
                        "enum": ["AWS", "AZURE", "GCP"],
                        "description": "Cloud provider for the container or peering connection.",
                    },
                },
                "description": "Peering connection in camelCase, with providerName, containerId, and provider fields.",
            },
        },
        required=["group_id", "peer"],
        destructive=True,
    ),
    _cap(
        "get_network_peer",
        "Get one network peering connection.",
        {"group_id": _GROUP_ID, "peer_id": _PEER_ID},
        required=["group_id", "peer_id"],
    ),
    _cap(
        "update_network_peer",
        "Update a network peering connection.",
        {
            "group_id": _GROUP_ID,
            "peer_id": _PEER_ID,
            "peer": {
                "type": "object",
                "required": ["providerName"],
                "properties": {
                    "providerName": {
                        "type": "string",
                        "enum": ["AWS", "AZURE", "GCP"],
                        "description": "Cloud provider for the container or peering connection.",
                    },
                },
                "description": "Peering connection in camelCase, with providerName, containerId, and provider fields.",
            },
        },
        required=["group_id", "peer_id", "peer"],
        destructive=True,
    ),
    _cap(
        "delete_network_peer",
        "Delete a network peering connection.",
        {"group_id": _GROUP_ID, "peer_id": _PEER_ID},
        required=["group_id", "peer_id"],
        destructive=True,
    ),
    _cap(
        "list_private_endpoint_services",
        "Show the project's Private Link services for one provider, with region and status.",
        {"group_id": _GROUP_ID, "cloud_provider": _CLOUD_PROVIDER},
        required=["group_id", "cloud_provider"],
    ),
    _cap(
        "create_private_endpoint_service",
        "Create a private endpoint service in one cloud provider region.",
        {
            "group_id": _GROUP_ID,
            "provider_name": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP"],
                "description": "Cloud provider of the service.",
            },
            "region": {
                "type": "string",
                "description": "Cloud provider region, for example us-east-1.",
            },
            "port_mapping_enabled": {
                "type": "boolean",
                "description": "Use port mapping for GCP private endpoints.",
            },
            "supported_remote_regions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Extra AWS regions that may connect to the service.",
            },
        },
        required=["group_id", "provider_name", "region"],
        destructive=True,
    ),
    _cap(
        "get_private_endpoint_service",
        "Get one private endpoint service.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": _CLOUD_PROVIDER,
            "endpoint_service_id": _ENDPOINT_SERVICE_ID,
        },
        required=["group_id", "cloud_provider", "endpoint_service_id"],
    ),
    _cap(
        "update_private_endpoint_service",
        "Change the remote AWS regions allowed to reach a private endpoint service.",
        {
            "group_id": _GROUP_ID,
            "endpoint_service_id": {
                "type": "string",
                "description": "Private endpoint service id from list_private_endpoint_services.",
            },
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS"],
                "description": "Cloud provider of the service.",
            },
            "supported_remote_regions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "AWS regions that may connect to the service.",
            },
        },
        required=["group_id", "endpoint_service_id", "cloud_provider"],
        destructive=True,
    ),
    _cap(
        "delete_private_endpoint_service",
        "Delete a private endpoint service that has no endpoints.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": _CLOUD_PROVIDER,
            "endpoint_service_id": _ENDPOINT_SERVICE_ID,
        },
        required=["group_id", "cloud_provider", "endpoint_service_id"],
        destructive=True,
    ),
    _cap(
        "create_private_endpoint",
        "Register your cloud provider interface endpoint with a private endpoint service.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": _CLOUD_PROVIDER,
            "endpoint_service_id": _ENDPOINT_SERVICE_ID,
            "endpoint": {
                "type": "object",
                "description": "Endpoint in camelCase. AWS uses id; Azure adds privateEndpointIPAddress.",
            },
        },
        required=["group_id", "cloud_provider", "endpoint_service_id", "endpoint"],
        destructive=True,
    ),
    _cap(
        "get_private_endpoint",
        "Get one interface endpoint of a private endpoint service.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": _CLOUD_PROVIDER,
            "endpoint_service_id": _ENDPOINT_SERVICE_ID,
            "endpoint_id": {
                "type": "string",
                "description": "Interface endpoint id from get_private_endpoint_service.",
            },
        },
        required=["group_id", "cloud_provider", "endpoint_service_id", "endpoint_id"],
    ),
    _cap(
        "delete_private_endpoint",
        "Remove one interface endpoint from a private endpoint service.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": _CLOUD_PROVIDER,
            "endpoint_service_id": _ENDPOINT_SERVICE_ID,
            "endpoint_id": {
                "type": "string",
                "description": "Interface endpoint id from get_private_endpoint_service.",
            },
        },
        required=["group_id", "cloud_provider", "endpoint_service_id", "endpoint_id"],
        destructive=True,
    ),
    _cap(
        "get_private_endpoint_regional_mode",
        "Get whether regionalized private endpoints are on for a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "set_private_endpoint_regional_mode",
        "Turn regionalized private endpoints on or off for a project.",
        {
            "group_id": _GROUP_ID,
            "enabled": {
                "type": "boolean",
                "description": "Turn regionalized private endpoints on.",
            },
        },
        required=["group_id", "enabled"],
        destructive=True,
    ),
]


SECURITY_CAPABILITIES = [
    _cap(
        "get_audit_config",
        "Get the database auditing configuration of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "update_audit_config",
        "Update the database auditing configuration of a project.",
        {
            "group_id": _GROUP_ID,
            "enabled": {"type": "boolean", "description": "Turn database auditing on."},
            "audit_authorization_success": {
                "type": "boolean",
                "description": "Also audit successful authorization checks.",
            },
            "audit_filter": {
                "type": "string",
                "description": "Audit filter as a JSON string.",
            },
        },
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "list_cloud_provider_access_roles",
        "List the AWS IAM roles, Azure service principals, and GCP service accounts Atlas can use.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "create_cloud_provider_access_role",
        "Create a cloud provider access role for Atlas to assume.",
        {
            "group_id": _GROUP_ID,
            "provider_name": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP"],
                "description": "Cloud provider of the role.",
            },
            "atlas_azure_app_id": {
                "type": "string",
                "description": "Azure Active Directory application id Atlas uses.",
            },
            "service_principal_id": {
                "type": "string",
                "description": "Azure service principal id.",
            },
            "tenant_id": {
                "type": "string",
                "description": "Azure Active Directory tenant id.",
            },
        },
        required=["group_id", "provider_name"],
        destructive=True,
    ),
    _cap(
        "get_cloud_provider_access_role",
        "Get one cloud provider access role.",
        {
            "group_id": _GROUP_ID,
            "role_id": {
                "type": "string",
                "description": "Role id from list_cloud_provider_access_roles.",
            },
        },
        required=["group_id", "role_id"],
    ),
    _cap(
        "authorize_cloud_provider_access_role",
        "Authorize a cloud provider access role after you trust Atlas in your cloud account.",
        {
            "group_id": _GROUP_ID,
            "role_id": {
                "type": "string",
                "description": "Role id from list_cloud_provider_access_roles.",
            },
            "provider_name": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP"],
                "description": "Cloud provider of the role.",
            },
            "iam_assumed_role_arn": {
                "type": "string",
                "description": "ARN of the AWS IAM role Atlas assumes.",
            },
            "atlas_azure_app_id": {
                "type": "string",
                "description": "Azure Active Directory application id Atlas uses.",
            },
            "service_principal_id": {
                "type": "string",
                "description": "Azure service principal id.",
            },
            "tenant_id": {
                "type": "string",
                "description": "Azure Active Directory tenant id.",
            },
        },
        required=["group_id", "role_id", "provider_name"],
        destructive=True,
    ),
    _cap(
        "deauthorize_cloud_provider_access_role",
        "Revoke Atlas access to a cloud provider access role.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": _CLOUD_PROVIDER,
            "role_id": {
                "type": "string",
                "description": "Role id from list_cloud_provider_access_roles.",
            },
        },
        required=["group_id", "cloud_provider", "role_id"],
        destructive=True,
    ),
    _cap(
        "get_encryption_at_rest",
        "Get the customer key encryption at rest settings of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "update_encryption_at_rest",
        "Update the customer key encryption at rest settings of a project.",
        {
            "group_id": _GROUP_ID,
            "aws_kms": {
                "type": "object",
                "description": "AWS KMS settings in camelCase, for example enabled, customerMasterKeyID, roleId.",
            },
            "azure_key_vault": {
                "type": "object",
                "description": "Azure Key Vault settings in camelCase, for example keyVaultName.",
            },
            "google_cloud_kms": {
                "type": "object",
                "description": "Google Cloud KMS settings in camelCase, for example keyVersionResourceID.",
            },
            "enabled_for_search_nodes": {
                "type": "boolean",
                "description": "Also encrypt Search Nodes with the customer key.",
            },
        },
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "list_encryption_private_endpoints",
        "List private endpoints to your key management service for one cloud provider.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS", "AZURE"],
                "description": "Cloud provider of the key management service.",
            },
            **_PAGING,
        },
        required=["group_id", "cloud_provider"],
    ),
    _cap(
        "create_encryption_private_endpoint",
        "Create a private endpoint to your key management service in one region.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS", "AZURE"],
                "description": "Cloud provider of the key management service.",
            },
            "region_name": {
                "type": "string",
                "description": "Atlas region for the endpoint, for example US_EAST_1.",
            },
        },
        required=["group_id", "cloud_provider", "region_name"],
        destructive=True,
    ),
    _cap(
        "get_encryption_private_endpoint",
        "Get one private endpoint to your key management service.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS", "AZURE"],
                "description": "Cloud provider of the key management service.",
            },
            "endpoint_id": _EAR_ENDPOINT_ID,
        },
        required=["group_id", "cloud_provider", "endpoint_id"],
    ),
    _cap(
        "delete_encryption_private_endpoint",
        "Request deletion of one private endpoint to your key management service.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS", "AZURE"],
                "description": "Cloud provider of the key management service.",
            },
            "endpoint_id": _EAR_ENDPOINT_ID,
        },
        required=["group_id", "cloud_provider", "endpoint_id"],
        destructive=True,
    ),
    _cap(
        "get_user_security",
        "Get the LDAP and customer X.509 settings of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "update_user_security",
        "Update the LDAP or customer X.509 settings of a project.",
        {
            "group_id": _GROUP_ID,
            "ldap": {
                "type": "object",
                "description": "LDAP settings in camelCase, for example hostname, port, bindUsername, bindPassword.",
            },
            "customer_x509": {
                "type": "object",
                "description": "Customer X.509 settings in camelCase, with cas as a PEM string.",
            },
        },
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "verify_ldap_configuration",
        "Test an LDAP configuration against your LDAP server. Check with get_ldap_verification.",
        {
            "group_id": _GROUP_ID,
            "hostname": {
                "type": "string",
                "description": "LDAP server hostname or IP address.",
            },
            "port": {
                "type": "integer",
                "minimum": 1,
                "maximum": 65535,
                "description": "LDAP server port, usually 636.",
            },
            "bind_username": {
                "type": "string",
                "description": "Full DN Atlas binds as.",
            },
            "bind_password": {
                "type": "string",
                "description": "Password for bind_username.",
            },
            "ca_certificate": {
                "type": "string",
                "description": "PEM CA certificate to verify the LDAP server.",
            },
            "authz_query_template": {
                "type": "string",
                "description": "RFC 4515 query template Atlas uses for authorization.",
            },
        },
        required=["group_id", "hostname", "port", "bind_username", "bind_password"],
    ),
    _cap(
        "get_ldap_verification",
        "Get the result of an LDAP configuration test.",
        {
            "group_id": _GROUP_ID,
            "request_id": {
                "type": "string",
                "description": "Request id returned by verify_ldap_configuration.",
            },
        },
        required=["group_id", "request_id"],
    ),
    _cap(
        "delete_ldap_user_dn_mapping",
        "Remove the LDAP user to DN mapping of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "disable_customer_x509",
        "Turn off customer managed X.509 authentication for a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "list_database_user_certs",
        "List the Atlas managed X.509 certificates of a database user.",
        {
            "group_id": _GROUP_ID,
            "username": {
                "type": "string",
                "description": "X.509 database username from list_database_users.",
            },
            **_PAGING,
        },
        required=["group_id", "username"],
    ),
]


INTEGRATION_CAPABILITIES = [
    _cap(
        "list_integrations",
        "List the third-party service integrations of a project. Keys are stripped.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_integration",
        "Get one third-party service integration. Keys are stripped.",
        {
            "group_id": _GROUP_ID,
            "integration_type": {
                "type": "string",
                "enum": [
                    "PAGER_DUTY",
                    "SLACK",
                    "DATADOG",
                    "NEW_RELIC",
                    "OPS_GENIE",
                    "VICTOR_OPS",
                    "WEBHOOK",
                    "PROMETHEUS",
                    "MICROSOFT_TEAMS",
                ],
                "description": "Third-party service.",
            },
        },
        required=["group_id", "integration_type"],
    ),
    _cap(
        "create_integration",
        "Add a third-party service integration to a project.",
        {
            "group_id": _GROUP_ID,
            "integration_type": {
                "type": "string",
                "enum": [
                    "PAGER_DUTY",
                    "SLACK",
                    "DATADOG",
                    "NEW_RELIC",
                    "OPS_GENIE",
                    "VICTOR_OPS",
                    "WEBHOOK",
                    "PROMETHEUS",
                    "MICROSOFT_TEAMS",
                ],
                "description": "Third-party service.",
            },
            "integration": {
                "type": "object",
                "description": "Integration settings in camelCase, with type matching integration_type.",
            },
        },
        required=["group_id", "integration_type", "integration"],
        destructive=True,
    ),
    _cap(
        "update_integration",
        "Replace the settings of a third-party service integration.",
        {
            "group_id": _GROUP_ID,
            "integration_type": {
                "type": "string",
                "enum": [
                    "PAGER_DUTY",
                    "SLACK",
                    "DATADOG",
                    "NEW_RELIC",
                    "OPS_GENIE",
                    "VICTOR_OPS",
                    "WEBHOOK",
                    "PROMETHEUS",
                    "MICROSOFT_TEAMS",
                ],
                "description": "Third-party service.",
            },
            "integration": {
                "type": "object",
                "description": "Integration settings in camelCase, with type matching integration_type.",
            },
        },
        required=["group_id", "integration_type", "integration"],
        destructive=True,
    ),
    _cap(
        "delete_integration",
        "Remove a third-party service integration from a project.",
        {
            "group_id": _GROUP_ID,
            "integration_type": {
                "type": "string",
                "enum": [
                    "PAGER_DUTY",
                    "SLACK",
                    "DATADOG",
                    "NEW_RELIC",
                    "OPS_GENIE",
                    "VICTOR_OPS",
                    "WEBHOOK",
                    "PROMETHEUS",
                    "MICROSOFT_TEAMS",
                ],
                "description": "Third-party service.",
            },
        },
        required=["group_id", "integration_type"],
        destructive=True,
    ),
    _cap(
        "list_log_integrations",
        "List the push based log export integrations of a project. Keys are stripped.",
        {
            "group_id": _GROUP_ID,
            "integration_type": {
                "type": "string",
                "description": "Only return this type, for example S3_LOG_EXPORT.",
            },
            **_PAGING,
        },
        required=["group_id"],
    ),
    _cap(
        "create_log_integration",
        "Create a push based log export integration.",
        {
            "group_id": _GROUP_ID,
            "integration": {
                "type": "object",
                "required": ["type"],
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": [
                            "S3_LOG_EXPORT",
                            "DATADOG_LOG_EXPORT",
                            "GCS_LOG_EXPORT",
                            "OTEL_LOG_EXPORT",
                            "SPLUNK_LOG_EXPORT",
                            "AZURE_LOG_EXPORT",
                        ],
                        "description": "Service that receives the exported logs. Cannot change after create.",
                    },
                },
                "description": "Log export settings in camelCase, with type such as S3_LOG_EXPORT and its fields.",
            },
        },
        required=["group_id", "integration"],
        destructive=True,
    ),
    _cap(
        "get_log_integration",
        "Get one push based log export integration. Keys are stripped.",
        {"group_id": _GROUP_ID, "integration_id": _LOG_INTEGRATION_ID},
        required=["group_id", "integration_id"],
    ),
    _cap(
        "update_log_integration",
        "Replace the settings of a push based log export integration.",
        {
            "group_id": _GROUP_ID,
            "integration_id": _LOG_INTEGRATION_ID,
            "integration": {
                "type": "object",
                "required": ["type"],
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": [
                            "S3_LOG_EXPORT",
                            "DATADOG_LOG_EXPORT",
                            "GCS_LOG_EXPORT",
                            "OTEL_LOG_EXPORT",
                            "SPLUNK_LOG_EXPORT",
                            "AZURE_LOG_EXPORT",
                        ],
                        "description": "Service that receives the exported logs. Cannot change after create.",
                    },
                },
                "description": "Log export settings in camelCase, with type such as S3_LOG_EXPORT and its fields.",
            },
        },
        required=["group_id", "integration_id", "integration"],
        destructive=True,
    ),
    _cap(
        "delete_log_integration",
        "Remove a push based log export integration.",
        {"group_id": _GROUP_ID, "integration_id": _LOG_INTEGRATION_ID},
        required=["group_id", "integration_id"],
        destructive=True,
    ),
    _cap(
        "list_org_log_integrations",
        "List the log export integrations of an organization. Keys are stripped.",
        {"org_id": _ORG_ID, **_PAGING},
        required=["org_id"],
    ),
    _cap(
        "create_org_log_integration",
        "Create a log export integration for an organization.",
        {
            "org_id": _ORG_ID,
            "integration": {
                "type": "object",
                "required": ["type"],
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": [
                            "S3_LOG_EXPORT",
                            "DATADOG_LOG_EXPORT",
                            "GCS_LOG_EXPORT",
                            "OTEL_LOG_EXPORT",
                            "SPLUNK_LOG_EXPORT",
                            "AZURE_LOG_EXPORT",
                        ],
                        "description": "Service that receives the exported logs. Cannot change after create.",
                    },
                },
                "description": "Log export settings in camelCase, with type OTEL_LOG_EXPORT and its fields.",
            },
        },
        required=["org_id", "integration"],
        destructive=True,
    ),
    _cap(
        "get_org_log_integration",
        "Get one organization log export integration. Keys are stripped.",
        {"org_id": _ORG_ID, "integration_id": _ORG_LOG_INTEGRATION_ID},
        required=["org_id", "integration_id"],
    ),
    _cap(
        "update_org_log_integration",
        "Replace the settings of an organization log export integration.",
        {
            "org_id": _ORG_ID,
            "integration_id": _ORG_LOG_INTEGRATION_ID,
            "integration": {
                "type": "object",
                "required": ["type"],
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": [
                            "S3_LOG_EXPORT",
                            "DATADOG_LOG_EXPORT",
                            "GCS_LOG_EXPORT",
                            "OTEL_LOG_EXPORT",
                            "SPLUNK_LOG_EXPORT",
                            "AZURE_LOG_EXPORT",
                        ],
                        "description": "Service that receives the exported logs. Cannot change after create.",
                    },
                },
                "description": "Log export settings in camelCase, with type OTEL_LOG_EXPORT and its fields.",
            },
        },
        required=["org_id", "integration_id", "integration"],
        destructive=True,
    ),
    _cap(
        "delete_org_log_integration",
        "Remove an organization log export integration.",
        {"org_id": _ORG_ID, "integration_id": _ORG_LOG_INTEGRATION_ID},
        required=["org_id", "integration_id"],
        destructive=True,
    ),
    _cap(
        "list_metric_integrations",
        "List the OpenTelemetry metric export integrations of a project. Secrets are stripped.",
        {
            "group_id": _GROUP_ID,
            "integration_type": {
                "type": "string",
                "enum": ["OTEL"],
                "description": "Only return this integration type.",
            },
            "provider_type": {
                "type": "string",
                "enum": ["CUSTOM", "DATADOG", "DYNATRACE", "NEW_RELIC"],
                "description": "Only return this provider.",
            },
            **_PAGING,
        },
        required=["group_id"],
    ),
    _cap(
        "create_metric_integration",
        "Create an OpenTelemetry metric export integration.",
        {
            "group_id": _GROUP_ID,
            "integration": {
                "type": "object",
                "required": ["integrationType"],
                "properties": {
                    "integrationType": {
                        "type": "string",
                        "enum": ["OTEL"],
                        "description": "Export protocol. Cannot change after create.",
                    },
                },
                "description": "Metric export settings in camelCase, for example endpoint, authType, metricSelection.",
            },
        },
        required=["group_id", "integration"],
        destructive=True,
    ),
    _cap(
        "get_metric_integration",
        "Get one metric export integration. Secrets are stripped.",
        {"group_id": _GROUP_ID, "integration_id": _METRIC_INTEGRATION_ID},
        required=["group_id", "integration_id"],
    ),
    _cap(
        "update_metric_integration",
        "Replace the settings of a metric export integration.",
        {
            "group_id": _GROUP_ID,
            "integration_id": _METRIC_INTEGRATION_ID,
            "integration": {
                "type": "object",
                "required": ["integrationType"],
                "properties": {
                    "integrationType": {
                        "type": "string",
                        "enum": ["OTEL"],
                        "description": "Export protocol. Cannot change after create.",
                    },
                },
                "description": "Metric export settings in camelCase, for example endpoint, authType, metricSelection.",
            },
        },
        required=["group_id", "integration_id", "integration"],
        destructive=True,
    ),
    _cap(
        "delete_metric_integration",
        "Remove a metric export integration.",
        {"group_id": _GROUP_ID, "integration_id": _METRIC_INTEGRATION_ID},
        required=["group_id", "integration_id"],
        destructive=True,
    ),
]


MAINTENANCE_CAPABILITIES = [
    _cap(
        "get_maintenance_window",
        "Get the weekly maintenance window of a project.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "update_maintenance_window",
        "Update the weekly maintenance window of a project.",
        {
            "group_id": _GROUP_ID,
            "day_of_week": {
                "type": "integer",
                "minimum": 1,
                "maximum": 7,
                "description": "Day maintenance starts, 1 for Sunday through 7 for Saturday.",
            },
            "hour_of_day": {
                "type": "integer",
                "minimum": 0,
                "maximum": 23,
                "description": "Hour of day maintenance starts, 0 to 23, in UTC.",
            },
            "start_asap": {
                "type": "boolean",
                "description": "Start maintenance right away instead of waiting for the window.",
            },
            "auto_defer_once_enabled": {
                "type": "boolean",
                "description": "Defer the next maintenance one week automatically.",
            },
            "protected_hours": {
                "type": "object",
                "description": "Hours to avoid in camelCase, with startHourOfDay and endHourOfDay.",
            },
        },
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "reset_maintenance_window",
        "Reset the maintenance window of a project to the Atlas default.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "toggle_maintenance_auto_defer",
        "Turn automatic deferral of project maintenance on or off.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "defer_maintenance",
        "Defer the next scheduled maintenance of a project by one week.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "get_org_maintenance_settings",
        "Get the maintenance wave settings of an organization.",
        {"org_id": _ORG_ID},
        required=["org_id"],
    ),
    _cap(
        "update_org_maintenance_settings",
        "Update how an organization assigns projects to maintenance waves.",
        {
            "org_id": _ORG_ID,
            "wave_assignment_mode": {
                "type": "string",
                "enum": ["MANUAL", "ENV_TAG_MAPPING"],
                "description": "How projects are assigned to waves.",
            },
        },
        required=["org_id", "wave_assignment_mode"],
        destructive=True,
    ),
    _cap(
        "reset_org_maintenance_settings",
        "Reset the maintenance wave settings of an organization.",
        {"org_id": _ORG_ID},
        required=["org_id"],
        destructive=True,
    ),
    _cap(
        "get_org_delegation_settings",
        "Get the delegated MCP and partner access settings of an organization.",
        {"org_id": _ORG_ID},
        required=["org_id"],
    ),
    _cap(
        "update_org_delegation_settings",
        "Update the delegated MCP and partner access settings of an organization.",
        {
            "org_id": _ORG_ID,
            "delegated_mcp_access": {
                "type": "string",
                "enum": ["DISALLOWED", "READ_ONLY", "READ_WRITE"],
                "description": "Access level for delegated MCP clients.",
            },
            "delegated_partner_access": {
                "type": "string",
                "enum": ["DISALLOWED", "READ_WRITE"],
                "description": "Access level for delegated partners.",
            },
            "idle_refresh_token_lifetime": {
                "type": "integer",
                "minimum": 0,
                "description": "Seconds an unused refresh token stays valid.",
            },
            "maximum_refresh_token_lifetime": {
                "type": "integer",
                "minimum": 0,
                "description": "Maximum lifetime of a refresh token, in seconds.",
            },
        },
        required=["org_id"],
        destructive=True,
    ),
    _cap(
        "get_project_settings",
        "Get the feature settings of a project, such as Data Explorer and Performance Advisor.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "update_project_settings",
        "Turn project features such as Data Explorer and Performance Advisor on or off.",
        {
            "group_id": _GROUP_ID,
            "is_collect_database_specifics_statistics_enabled": {
                "type": "boolean",
                "description": "Collect database statistics in cluster metrics.",
            },
            "is_data_explorer_enabled": {
                "type": "boolean",
                "description": "Allow Data Explorer in the Atlas UI.",
            },
            "is_data_explorer_gen_ai_features_enabled": {
                "type": "boolean",
                "description": "Allow generative AI features in Data Explorer.",
            },
            "is_data_explorer_gen_ai_sample_document_passing_enabled": {
                "type": "boolean",
                "description": "Send sample documents to Data Explorer AI features.",
            },
            "is_data_validation_enabled": {
                "type": "boolean",
                "description": "Allow schema validation rules in Data Explorer.",
            },
            "is_extended_storage_sizes_enabled": {
                "type": "boolean",
                "description": "Allow extended storage sizes on clusters.",
            },
            "is_performance_advisor_enabled": {
                "type": "boolean",
                "description": "Turn on the Performance Advisor.",
            },
            "is_realtime_performance_panel_enabled": {
                "type": "boolean",
                "description": "Turn on the Real Time Performance Panel.",
            },
            "is_schema_advisor_enabled": {
                "type": "boolean",
                "description": "Turn on the Schema Advisor.",
            },
            "is_cluster_ai_assistant_enabled": {
                "type": "boolean",
                "description": "Turn on the cluster AI assistant.",
            },
            "is_atlas_home_page_ai_assistant_enabled": {
                "type": "boolean",
                "description": "Turn on the Atlas home page AI assistant.",
            },
            "is_native_reranking_enabled": {
                "type": "boolean",
                "description": "Turn on native reranking for vector search.",
            },
        },
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "migrate_project",
        "Move a project to another organization. The API key needs Organization Owner in both.",
        {
            "group_id": _GROUP_ID,
            "destination_org_id": {
                "type": "string",
                "description": "Organization id to move the project into, from list_organizations.",
            },
        },
        required=["group_id", "destination_org_id"],
        destructive=True,
    ),
]


MIGRATION_CAPABILITIES = [
    _cap(
        "list_migration_available_projects",
        "List Cloud Manager or Ops Manager projects that can live migrate into Atlas.",
        {"org_id": _ORG_ID},
        required=["org_id"],
    ),
    _cap(
        "delete_migration_link_token",
        "Revoke the live migration link token of an organization.",
        {"org_id": _ORG_ID},
        required=["org_id"],
        destructive=True,
    ),
    _cap(
        "validate_live_migration",
        "Check that a live migration request can run. Poll with get_live_migration_validation.",
        {
            "group_id": _GROUP_ID,
            "source": {
                "type": "object",
                "required": ["clusterName", "groupId"],
                "properties": {
                    "clusterName": {
                        "type": "string",
                        "description": "Name of the Atlas cluster to migrate into, from list_clusters.",
                    },
                    "groupId": {
                        "type": "string",
                        "description": "Atlas project id of the destination cluster, from list_projects.",
                    },
                },
                "description": "Source cluster in camelCase, with clusterName, groupId, ssl, managedAuthentication.",
            },
            "destination": {
                "type": "object",
                "required": ["clusterName", "groupId"],
                "properties": {
                    "clusterName": {
                        "type": "string",
                        "description": "Name of the Atlas cluster to migrate into, from list_clusters.",
                    },
                    "groupId": {
                        "type": "string",
                        "description": "Atlas project id of the destination cluster, from list_projects.",
                    },
                },
                "description": "Destination cluster in camelCase, with clusterName, groupId, hostnameSchemaType.",
            },
            "migration_hosts": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Migration host names from list_migration_available_projects.",
            },
            "drop_enabled": {
                "type": "boolean",
                "description": "Drop destination collections that also exist in the source first.",
            },
            "sharding": {
                "type": "object",
                "description": "Sharding config in camelCase, with createSupportingIndexes and shardingEntries.",
            },
        },
        required=[
            "group_id",
            "source",
            "destination",
            "migration_hosts",
            "drop_enabled",
        ],
    ),
    _cap(
        "get_live_migration_validation",
        "Get the status of a live migration validation.",
        {
            "group_id": _GROUP_ID,
            "validation_id": {
                "type": "string",
                "description": "Validation id returned by validate_live_migration.",
            },
        },
        required=["group_id", "validation_id"],
    ),
    _cap(
        "create_live_migration",
        "Start a live migration from a Cloud Manager or Ops Manager cluster into Atlas.",
        {
            "group_id": _GROUP_ID,
            "source": {
                "type": "object",
                "required": ["clusterName", "groupId"],
                "properties": {
                    "clusterName": {
                        "type": "string",
                        "description": "Name of the Atlas cluster to migrate into, from list_clusters.",
                    },
                    "groupId": {
                        "type": "string",
                        "description": "Atlas project id of the destination cluster, from list_projects.",
                    },
                },
                "description": "Source cluster in camelCase, with clusterName, groupId, ssl, managedAuthentication.",
            },
            "destination": {
                "type": "object",
                "required": ["clusterName", "groupId"],
                "properties": {
                    "clusterName": {
                        "type": "string",
                        "description": "Name of the Atlas cluster to migrate into, from list_clusters.",
                    },
                    "groupId": {
                        "type": "string",
                        "description": "Atlas project id of the destination cluster, from list_projects.",
                    },
                },
                "description": "Destination cluster in camelCase, with clusterName, groupId, hostnameSchemaType.",
            },
            "migration_hosts": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Migration host names from list_migration_available_projects.",
            },
            "drop_enabled": {
                "type": "boolean",
                "description": "Drop destination collections that also exist in the source first.",
            },
            "sharding": {
                "type": "object",
                "description": "Sharding config in camelCase, with createSupportingIndexes and shardingEntries.",
            },
        },
        required=[
            "group_id",
            "source",
            "destination",
            "migration_hosts",
            "drop_enabled",
        ],
        destructive=True,
    ),
    _cap(
        "get_live_migration",
        "Get the status of a live migration.",
        {
            "group_id": _GROUP_ID,
            "live_migration_id": {
                "type": "string",
                "description": "Live migration id returned by create_live_migration.",
            },
        },
        required=["group_id", "live_migration_id"],
    ),
    _cap(
        "cutover_live_migration",
        "Cut over a live migration so the application uses the Atlas cluster.",
        {
            "group_id": _GROUP_ID,
            "live_migration_id": {
                "type": "string",
                "description": "Live migration id returned by create_live_migration.",
            },
        },
        required=["group_id", "live_migration_id"],
        destructive=True,
    ),
]


API_KEY_CAPABILITIES = [
    _cap(
        "list_org_api_keys",
        "List the API keys of an organization. Private keys are stripped.",
        {"org_id": _ORG_ID, **_PAGING},
        required=["org_id"],
    ),
    _cap(
        "create_org_api_key",
        "Create an organization API key. The private key is stripped from the response.",
        {
            "org_id": _ORG_ID,
            "description": {
                "type": "string",
                "maxLength": 250,
                "description": "Description of the API key, 1 to 250 characters.",
            },
            "roles": _ORG_KEY_ROLES,
        },
        required=["org_id", "description", "roles"],
        destructive=True,
    ),
    _cap(
        "get_org_api_key",
        "Get one organization API key. The private key is stripped.",
        {"org_id": _ORG_ID, "api_user_id": _API_KEY_ID},
        required=["org_id", "api_user_id"],
    ),
    _cap(
        "update_org_api_key",
        "Change the description or organization roles of an API key.",
        {
            "org_id": _ORG_ID,
            "api_user_id": _API_KEY_ID,
            "description": {
                "type": "string",
                "maxLength": 250,
                "description": "Description of the API key, 1 to 250 characters.",
            },
            "roles": _ORG_KEY_ROLES,
        },
        required=["org_id", "api_user_id"],
        destructive=True,
    ),
    _cap(
        "delete_org_api_key",
        "Delete an organization API key.",
        {"org_id": _ORG_ID, "api_user_id": _API_KEY_ID},
        required=["org_id", "api_user_id"],
        destructive=True,
    ),
    _cap(
        "list_api_key_access_list",
        "List the IP access list of an organization API key.",
        {"org_id": _ORG_ID, "api_user_id": _API_KEY_ID, **_PAGING},
        required=["org_id", "api_user_id"],
    ),
    _cap(
        "add_api_key_access_entries",
        "Allow more IP addresses or CIDR blocks to use an organization API key.",
        {"org_id": _ORG_ID, "api_user_id": _API_KEY_ID, "entries": _CIDR_ENTRIES},
        required=["org_id", "api_user_id", "entries"],
        destructive=True,
    ),
    _cap(
        "get_api_key_access_entry",
        "Get one IP access list entry of an organization API key.",
        {
            "org_id": _ORG_ID,
            "api_user_id": _API_KEY_ID,
            "ip_address": {
                "type": "string",
                "description": "IP address or CIDR block from list_api_key_access_list.",
            },
        },
        required=["org_id", "api_user_id", "ip_address"],
    ),
    _cap(
        "delete_api_key_access_entry",
        "Remove one IP access list entry from an organization API key.",
        {
            "org_id": _ORG_ID,
            "api_user_id": _API_KEY_ID,
            "ip_address": {
                "type": "string",
                "description": "IP address or CIDR block from list_api_key_access_list.",
            },
        },
        required=["org_id", "api_user_id", "ip_address"],
        destructive=True,
    ),
    _cap(
        "list_project_api_keys",
        "List the organization API keys assigned to a project. Private keys are stripped.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "create_project_api_key",
        "Create an organization API key and assign it to a project. The private key is stripped.",
        {
            "group_id": _GROUP_ID,
            "description": {
                "type": "string",
                "maxLength": 250,
                "description": "Description of the API key, 1 to 250 characters.",
            },
            "roles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Project roles for the key, for example GROUP_READ_ONLY.",
            },
        },
        required=["group_id", "description", "roles"],
        destructive=True,
    ),
    _cap(
        "assign_project_api_key",
        "Assign an existing organization API key to a project.",
        {
            "group_id": _GROUP_ID,
            "api_user_id": _API_KEY_ID,
            "org_id": _ORG_ID,
            "roles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Project roles for the key, for example GROUP_READ_ONLY.",
            },
        },
        required=["group_id", "api_user_id", "roles"],
        destructive=True,
    ),
    _cap(
        "update_project_api_key_roles",
        "Change the project roles of an API key assigned to a project.",
        {
            "group_id": _GROUP_ID,
            "api_user_id": _PROJECT_API_KEY_ID,
            "description": {
                "type": "string",
                "maxLength": 250,
                "description": "Description of the API key, 1 to 250 characters.",
            },
            "roles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Project roles for the key, for example GROUP_READ_ONLY.",
            },
        },
        required=["group_id", "api_user_id"],
        destructive=True,
    ),
    _cap(
        "remove_project_api_key",
        "Unassign an organization API key from a project.",
        {"group_id": _GROUP_ID, "api_user_id": _PROJECT_API_KEY_ID},
        required=["group_id", "api_user_id"],
        destructive=True,
    ),
]


SERVICE_ACCOUNT_CAPABILITIES = [
    _cap(
        "list_org_service_accounts",
        "List the service accounts of an organization. Secrets are stripped.",
        {
            "org_id": _ORG_ID,
            "include_system_managed": {
                "type": "boolean",
                "description": "Include service accounts that Atlas manages.",
            },
            **_PAGING,
        },
        required=["org_id"],
    ),
    _cap(
        "create_org_service_account",
        "Create an organization service account. Secrets are stripped.",
        {
            "org_id": _ORG_ID,
            "name": {
                "type": "string",
                "maxLength": 64,
                "description": "Service account name, 1 to 64 characters.",
            },
            "description": {
                "type": "string",
                "maxLength": 250,
                "description": "Service account description, up to 250 characters.",
            },
            "roles": _ORG_KEY_ROLES,
            "secret_expires_after_hours": {
                "type": "integer",
                "minimum": 8,
                "description": "Hours until the secret expires, for example 720.",
            },
            "without_initial_secret": {
                "type": "boolean",
                "description": "Create the account without a first secret.",
            },
        },
        required=["org_id", "name", "description", "roles"],
        destructive=True,
    ),
    _cap(
        "get_org_service_account",
        "Get one service account. Secrets are stripped.",
        {"org_id": _ORG_ID, "client_id": _ORG_SA_CLIENT_ID},
        required=["org_id", "client_id"],
    ),
    _cap(
        "update_org_service_account",
        "Change the name, description, or roles of a service account.",
        {
            "org_id": _ORG_ID,
            "client_id": _ORG_SA_CLIENT_ID,
            "name": {
                "type": "string",
                "maxLength": 64,
                "description": "Service account name, 1 to 64 characters.",
            },
            "description": {
                "type": "string",
                "maxLength": 250,
                "description": "Service account description, up to 250 characters.",
            },
            "roles": _ORG_KEY_ROLES,
        },
        required=["org_id", "client_id"],
        destructive=True,
    ),
    _cap(
        "delete_org_service_account",
        "Delete a service account.",
        {"org_id": _ORG_ID, "client_id": _ORG_SA_CLIENT_ID},
        required=["org_id", "client_id"],
        destructive=True,
    ),
    _cap(
        "list_org_service_account_access_list",
        "List the IP access list of a service account.",
        {"org_id": _ORG_ID, "client_id": _ORG_SA_CLIENT_ID, **_PAGING},
        required=["org_id", "client_id"],
    ),
    _cap(
        "add_org_service_account_access_entries",
        "Allow more IP addresses or CIDR blocks to use a service account.",
        {"org_id": _ORG_ID, "client_id": _ORG_SA_CLIENT_ID, "entries": _CIDR_ENTRIES},
        required=["org_id", "client_id", "entries"],
        destructive=True,
    ),
    _cap(
        "delete_org_service_account_access_entry",
        "Remove one IP access list entry from a service account.",
        {
            "org_id": _ORG_ID,
            "client_id": _ORG_SA_CLIENT_ID,
            "ip_address": {
                "type": "string",
                "description": "IP address or CIDR block from the service account access list.",
            },
        },
        required=["org_id", "client_id", "ip_address"],
        destructive=True,
    ),
    _cap(
        "create_org_service_account_secret",
        "Create a new secret for a service account. The secret value is stripped.",
        {
            "org_id": _ORG_ID,
            "client_id": _ORG_SA_CLIENT_ID,
            "secret_expires_after_hours": {
                "type": "integer",
                "minimum": 8,
                "description": "Hours until the secret expires, for example 720.",
            },
        },
        required=["org_id", "client_id", "secret_expires_after_hours"],
        destructive=True,
    ),
    _cap(
        "delete_org_service_account_secret",
        "Delete one secret of a service account.",
        {
            "org_id": _ORG_ID,
            "client_id": _ORG_SA_CLIENT_ID,
            "secret_id": {
                "type": "string",
                "description": "Secret id from the secrets list of the service account.",
            },
        },
        required=["org_id", "client_id", "secret_id"],
        destructive=True,
    ),
    _cap(
        "list_org_service_account_projects",
        "List the projects a service account is assigned to.",
        {"org_id": _ORG_ID, "client_id": _ORG_SA_CLIENT_ID, **_PAGING},
        required=["org_id", "client_id"],
    ),
    _cap(
        "list_project_service_accounts",
        "List the service accounts of a project. Secrets are stripped.",
        {
            "group_id": _GROUP_ID,
            "include_system_managed": {
                "type": "boolean",
                "description": "Include service accounts that Atlas manages.",
            },
            **_PAGING,
        },
        required=["group_id"],
    ),
    _cap(
        "create_project_service_account",
        "Create a project service account. Secrets are stripped.",
        {
            "group_id": _GROUP_ID,
            "name": {
                "type": "string",
                "maxLength": 64,
                "description": "Service account name, 1 to 64 characters.",
            },
            "description": {
                "type": "string",
                "maxLength": 250,
                "description": "Service account description, up to 250 characters.",
            },
            "roles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Project roles for the key, for example GROUP_READ_ONLY.",
            },
            "secret_expires_after_hours": {
                "type": "integer",
                "minimum": 8,
                "description": "Hours until the secret expires, for example 720.",
            },
            "without_initial_secret": {
                "type": "boolean",
                "description": "Create the account without a first secret.",
            },
        },
        required=["group_id", "name", "description", "roles"],
        destructive=True,
    ),
    _cap(
        "get_project_service_account",
        "Get one service account. Secrets are stripped.",
        {"group_id": _GROUP_ID, "client_id": _PROJECT_SA_CLIENT_ID},
        required=["group_id", "client_id"],
    ),
    _cap(
        "update_project_service_account",
        "Change the name, description, or roles of a service account.",
        {
            "group_id": _GROUP_ID,
            "client_id": _PROJECT_SA_CLIENT_ID,
            "name": {
                "type": "string",
                "maxLength": 64,
                "description": "Service account name, 1 to 64 characters.",
            },
            "description": {
                "type": "string",
                "maxLength": 250,
                "description": "Service account description, up to 250 characters.",
            },
            "roles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Project roles for the key, for example GROUP_READ_ONLY.",
            },
        },
        required=["group_id", "client_id"],
        destructive=True,
    ),
    _cap(
        "delete_project_service_account",
        "Remove a service account from a project.",
        {"group_id": _GROUP_ID, "client_id": _PROJECT_SA_CLIENT_ID},
        required=["group_id", "client_id"],
        destructive=True,
    ),
    _cap(
        "list_project_service_account_access_list",
        "List the IP access list of a service account.",
        {"group_id": _GROUP_ID, "client_id": _PROJECT_SA_CLIENT_ID, **_PAGING},
        required=["group_id", "client_id"],
    ),
    _cap(
        "add_project_service_account_access_entries",
        "Allow more IP addresses or CIDR blocks to use a service account.",
        {
            "group_id": _GROUP_ID,
            "client_id": _PROJECT_SA_CLIENT_ID,
            "entries": _CIDR_ENTRIES,
        },
        required=["group_id", "client_id", "entries"],
        destructive=True,
    ),
    _cap(
        "delete_project_service_account_access_entry",
        "Remove one IP access list entry from a service account.",
        {
            "group_id": _GROUP_ID,
            "client_id": _PROJECT_SA_CLIENT_ID,
            "ip_address": {
                "type": "string",
                "description": "IP address or CIDR block from the service account access list.",
            },
        },
        required=["group_id", "client_id", "ip_address"],
        destructive=True,
    ),
    _cap(
        "create_project_service_account_secret",
        "Create a new secret for a service account. The secret value is stripped.",
        {
            "group_id": _GROUP_ID,
            "client_id": _PROJECT_SA_CLIENT_ID,
            "secret_expires_after_hours": {
                "type": "integer",
                "minimum": 8,
                "description": "Hours until the secret expires, for example 720.",
            },
        },
        required=["group_id", "client_id", "secret_expires_after_hours"],
        destructive=True,
    ),
    _cap(
        "delete_project_service_account_secret",
        "Delete one secret of a service account.",
        {
            "group_id": _GROUP_ID,
            "client_id": _PROJECT_SA_CLIENT_ID,
            "secret_id": {
                "type": "string",
                "description": "Secret id from the secrets list of the service account.",
            },
        },
        required=["group_id", "client_id", "secret_id"],
        destructive=True,
    ),
    _cap(
        "assign_project_service_account",
        "Assign an organization service account to a project.",
        {
            "group_id": _GROUP_ID,
            "client_id": _ORG_SA_CLIENT_ID,
            "org_id": _ORG_ID,
            "roles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Project roles for the key, for example GROUP_READ_ONLY.",
            },
        },
        required=["group_id", "client_id", "roles"],
        destructive=True,
    ),
]


BILLING_EXTRA_CAPABILITIES = [
    _cap(
        "list_invoice_reports",
        "List the generated reports of one invoice.",
        {"org_id": _ORG_ID, "invoice_id": _INVOICE_ID, **_PAGING},
        required=["org_id", "invoice_id"],
    ),
    _cap(
        "create_invoice_report",
        "Start generating a FOCUS CSV report for one invoice.",
        {
            "org_id": _ORG_ID,
            "invoice_id": _INVOICE_ID,
            "report_type": {
                "type": "string",
                "enum": ["FOCUS"],
                "description": "Report type.",
            },
            "report_format": {
                "type": "string",
                "enum": ["CSV"],
                "description": "Report file format.",
            },
            "format_spec_version": {
                "type": "string",
                "description": "FOCUS specification version, for example 1.2.",
            },
        },
        required=["org_id", "invoice_id", "report_type", "report_format"],
    ),
    _cap(
        "get_invoice_report",
        "Get one invoice report, including its download link when ready.",
        {"org_id": _ORG_ID, "invoice_id": _INVOICE_ID, "report_id": _INVOICE_REPORT_ID},
        required=["org_id", "invoice_id", "report_id"],
    ),
    _cap(
        "get_associated_invoices",
        "Get the invoices of an organization and its linked organizations for one month.",
        {
            "org_id": _ORG_ID,
            "month": {
                "type": "integer",
                "minimum": 1,
                "maximum": 12,
                "description": "Billing month, 1 to 12.",
            },
            "year": {
                "type": "integer",
                "minimum": 2000,
                "description": "Billing year, for example 2026.",
            },
            "include_linked_orgs": {
                "type": "boolean",
                "description": "Include invoices of linked organizations.",
            },
        },
        required=["org_id"],
    ),
]


RESOURCE_POLICY_CAPABILITIES = [
    _cap(
        "list_resource_policies",
        "List the Atlas resource policies of an organization.",
        {"org_id": _ORG_ID},
        required=["org_id"],
    ),
    _cap(
        "create_resource_policy",
        "Create an Atlas resource policy that restricts cluster configuration.",
        {
            "org_id": _ORG_ID,
            "name": {"type": "string", "description": "Resource policy name."},
            "description": {
                "type": "string",
                "description": "Resource policy description.",
            },
            "policies": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["body"],
                    "properties": {
                        "body": {
                            "type": "string",
                            "description": "Cedar policy text, for example forbid (...).",
                        }
                    },
                },
                "minItems": 1,
                "description": "Cedar policies, each as an object with a body string.",
            },
        },
        required=["org_id", "name", "policies"],
        destructive=True,
    ),
    _cap(
        "validate_resource_policy",
        "Check an Atlas resource policy for errors without saving it.",
        {
            "org_id": _ORG_ID,
            "name": {"type": "string", "description": "Resource policy name."},
            "description": {
                "type": "string",
                "description": "Resource policy description.",
            },
            "policies": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["body"],
                    "properties": {
                        "body": {
                            "type": "string",
                            "description": "Cedar policy text, for example forbid (...).",
                        }
                    },
                },
                "minItems": 1,
                "description": "Cedar policies, each as an object with a body string.",
            },
        },
        required=["org_id", "name", "policies"],
    ),
    _cap(
        "get_resource_policy",
        "Get one Atlas resource policy.",
        {"org_id": _ORG_ID, "resource_policy_id": _RESOURCE_POLICY_ID},
        required=["org_id", "resource_policy_id"],
    ),
    _cap(
        "update_resource_policy",
        "Update an Atlas resource policy.",
        {
            "org_id": _ORG_ID,
            "resource_policy_id": _RESOURCE_POLICY_ID,
            "name": {"type": "string", "description": "Resource policy name."},
            "description": {
                "type": "string",
                "description": "Resource policy description.",
            },
            "policies": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["body"],
                    "properties": {
                        "body": {
                            "type": "string",
                            "description": "Cedar policy text, for example forbid (...).",
                        }
                    },
                },
                "minItems": 1,
                "description": "Cedar policies, each as an object with a body string.",
            },
        },
        required=["org_id", "resource_policy_id"],
        destructive=True,
    ),
    _cap(
        "delete_resource_policy",
        "Delete an Atlas resource policy.",
        {"org_id": _ORG_ID, "resource_policy_id": _RESOURCE_POLICY_ID},
        required=["org_id", "resource_policy_id"],
        destructive=True,
    ),
    _cap(
        "list_non_compliant_resources",
        "List resources in an organization that break its resource policies.",
        {"org_id": _ORG_ID},
        required=["org_id"],
    ),
]


RATE_LIMIT_CAPABILITIES = [
    _cap(
        "list_rate_limits",
        "List Admin API rate limits by endpoint set, with remaining capacity.",
        {
            "group_id": {
                **_GROUP_ID,
                "description": "Report limits for this project, from list_projects.",
            },
            "org_id": {
                **_ORG_ID,
                "description": "Report limits for this organization, from list_organizations.",
            },
            "user_id": {
                "type": "string",
                "description": "Report limits for this user or service account id.",
            },
            "ip_address": {
                "type": "string",
                "description": "Report IP scoped limits for this address.",
            },
            "name": {
                "type": "string",
                "description": "Only return endpoint sets with this name.",
            },
            "endpoint_path": {
                "type": "string",
                "description": "Only return endpoint sets that include this path.",
            },
            **_PAGING,
        },
    ),
    _cap(
        "get_rate_limit",
        "Get the Admin API rate limit for one endpoint set.",
        {
            "endpoint_set_id": _ENDPOINT_SET_ID,
            "group_id": {
                **_GROUP_ID,
                "description": "Report limits for this project, from list_projects.",
            },
            "org_id": {
                **_ORG_ID,
                "description": "Report limits for this organization, from list_organizations.",
            },
            "user_id": {
                "type": "string",
                "description": "Report limits for this user or service account id.",
            },
            "ip_address": {
                "type": "string",
                "description": "Report IP scoped limits for this address.",
            },
        },
        required=["endpoint_set_id"],
    ),
]


_STREAM_WORKSPACE = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_stream_workspaces",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "description": "Stream workspace name from list_stream_workspaces.",
}

_STREAM_CONNECTION = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_stream_connections",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "workspace_name": "$param:workspace_name",
    },
    "x-enum-depends-on": ["group_id", "workspace_name"],
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "description": "Connection name from list_stream_connections.",
}

_STREAM_FAILOVER_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_stream_failover_connections",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "workspace_name": "$param:workspace_name",
        "connection_name": "$param:connection_name",
    },
    "x-enum-depends-on": ["group_id", "workspace_name", "connection_name"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].name",
    "description": "Failover connection id from list_stream_failover_connections.",
}

_STREAM_PROCESSOR = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_stream_processors",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "workspace_name": "$param:workspace_name",
    },
    "x-enum-depends-on": ["group_id", "workspace_name"],
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "description": "Stream processor name from list_stream_processors.",
}

_STREAM_PRIVATE_LINK_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_stream_private_link_connections",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*]._id",
    "x-enum-label-path": "$.results[*].provider",
    "description": "Private Link connection id from list_stream_private_link_connections.",
}

_STREAM_WS_ENDPOINT_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_stream_workspace_private_endpoints",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].customerDnsName",
    "description": "Workspace private endpoint id from list_stream_workspace_private_endpoints.",
}

_FEDERATION_SETTINGS_ID = {
    "type": "string",
    "description": "Federation settings id from get_org_federation_settings (its id field).",
}

_FEDERATED_ORG_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_federation_org_configs",
    "x-enum-from-args": {"federation_settings_id": "$param:federation_settings_id"},
    "x-enum-depends-on": ["federation_settings_id"],
    "x-enum-value-path": "$.results[*].orgId",
    "x-enum-label-path": "$.results[*].orgId",
    "description": "Connected organization id from list_federation_org_configs.",
}

_ROLE_MAPPING_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_federation_role_mappings",
    "x-enum-from-args": {
        "federation_settings_id": "$param:federation_settings_id",
        "org_id": "$param:org_id",
    },
    "x-enum-depends-on": ["federation_settings_id", "org_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].externalGroupName",
    "description": "Role mapping id from list_federation_role_mappings.",
}

_IDENTITY_PROVIDER_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_identity_providers",
    "x-enum-from-args": {"federation_settings_id": "$param:federation_settings_id"},
    "x-enum-depends-on": ["federation_settings_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].displayName",
    "description": "Identity provider id from list_identity_providers.",
}

_PROJECT_MCP_CONFIG_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_project_mcp_configs",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].mcpConfigId",
    "x-enum-label-path": "$.results[*].mcpConfigName",
    "description": "MCP configuration id from list_project_mcp_configs.",
}

_PROJECT_MCP_SECRET_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_project_mcp_config_secrets",
    "x-enum-from-args": {
        "group_id": "$param:group_id",
        "mcp_config_id": "$param:mcp_config_id",
    },
    "x-enum-depends-on": ["group_id", "mcp_config_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].maskedSecretValue",
    "description": "Secret id from list_project_mcp_config_secrets.",
}

_ORG_MCP_CONFIG_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_org_mcp_configs",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].mcpConfigId",
    "x-enum-label-path": "$.results[*].mcpConfigName",
    "description": "MCP configuration id from list_org_mcp_configs.",
}

_ORG_MCP_SECRET_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_org_mcp_config_secrets",
    "x-enum-from-args": {
        "org_id": "$param:org_id",
        "mcp_config_id": "$param:mcp_config_id",
    },
    "x-enum-depends-on": ["org_id", "mcp_config_id"],
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].maskedSecretValue",
    "description": "Secret id from list_org_mcp_config_secrets.",
}

_PROJECT_AI_KEY_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_project_ai_model_api_keys",
    "x-enum-from-args": {"group_id": "$param:group_id"},
    "x-enum-depends-on": ["group_id"],
    "x-enum-value-path": "$.results[*].apiKeyId",
    "x-enum-label-path": "$.results[*].name",
    "description": "AI model API key id from list_project_ai_model_api_keys.",
}

_ORG_AI_KEY_ID = {
    "type": "string",
    "x-enum-from": "mongodb_atlas.list_org_ai_model_api_keys",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.results[*].apiKeyId",
    "x-enum-label-path": "$.results[*].name",
    "description": "AI model API key id from list_org_ai_model_api_keys.",
}


STREAM_CAPABILITIES = [
    _cap(
        "list_stream_workspaces",
        "List the Atlas Stream Processing workspaces in a project. Connection secrets are stripped.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_stream_workspace",
        "Get one stream workspace. Connection secrets are stripped.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "include_connections": {
                "type": "boolean",
                "description": "Include the workspace connections in the response.",
            },
        },
        required=["group_id", "workspace_name"],
    ),
    _cap(
        "create_stream_workspace",
        "Create an Atlas Stream Processing workspace.",
        {
            "group_id": _GROUP_ID,
            "name": {
                "type": "string",
                "description": "Name for the new stream workspace.",
            },
            "data_process_region": {
                "type": "object",
                "required": ["cloudProvider", "region"],
                "properties": {
                    "cloudProvider": {
                        "type": "string",
                        "description": "Cloud provider for stream processing, such as AWS, AZURE or GCP.",
                    },
                    "region": {
                        "type": "string",
                        "description": "Provider region name in Atlas format, such as VIRGINIA_USA.",
                    },
                },
                "description": "Where to process data, as an object with cloudProvider and region, e.g. AWS and VIRGINIA_USA.",
            },
            "stream_config": {
                "type": "object",
                "description": "Workspace tier settings, as an object with tier and maxTierSize, e.g. SP10.",
            },
            "failover_regions": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Failover regions, each an object with cloudProvider and region.",
            },
            "sample_connections": {
                "type": "object",
                "description": 'Sample connections to add, for example {"solar": true}.',
            },
        },
        required=["group_id", "name", "data_process_region"],
        destructive=True,
    ),
    _cap(
        "create_sample_stream_workspace",
        "Create a stream workspace that comes with the sample data connections.",
        {
            "group_id": _GROUP_ID,
            "name": {
                "type": "string",
                "description": "Name for the new stream workspace.",
            },
            "data_process_region": {
                "type": "object",
                "required": ["cloudProvider", "region"],
                "properties": {
                    "cloudProvider": {
                        "type": "string",
                        "description": "Cloud provider for stream processing, such as AWS, AZURE or GCP.",
                    },
                    "region": {
                        "type": "string",
                        "description": "Provider region name in Atlas format, such as VIRGINIA_USA.",
                    },
                },
                "description": "Where to process data, as an object with cloudProvider and region, e.g. AWS and VIRGINIA_USA.",
            },
            "stream_config": {
                "type": "object",
                "description": "Workspace tier settings, as an object with tier and maxTierSize, e.g. SP10.",
            },
        },
        required=["group_id", "name", "data_process_region"],
        destructive=True,
    ),
    _cap(
        "update_stream_workspace",
        "Change the region, tier or failover settings of a stream workspace.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "cloud_provider": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP"],
                "description": "Cloud provider of the new region.",
            },
            "region": {
                "type": "string",
                "description": "New processing region, for example VIRGINIA_USA.",
            },
            "stream_config": {
                "type": "object",
                "description": "Workspace tier settings, as an object with tier and maxTierSize, e.g. SP10.",
            },
            "failover_regions": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Failover regions, each an object with cloudProvider and region.",
            },
            "processor_status": {
                "type": "object",
                "description": "Processor failover request, as an object with status, region and mode.",
            },
        },
        required=["group_id", "workspace_name"],
        destructive=True,
    ),
    _cap(
        "delete_stream_workspace",
        "Delete a stream workspace and all its connections and processors.",
        {"group_id": _GROUP_ID, "workspace_name": _STREAM_WORKSPACE},
        required=["group_id", "workspace_name"],
        destructive=True,
    ),
    _cap(
        "list_stream_connections",
        "List the connections of a stream workspace. Secrets are stripped.",
        {"group_id": _GROUP_ID, "workspace_name": _STREAM_WORKSPACE, **_PAGING},
        required=["group_id", "workspace_name"],
    ),
    _cap(
        "get_stream_connection",
        "Get one connection of a stream workspace. Secrets are stripped.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection_name": _STREAM_CONNECTION,
        },
        required=["group_id", "workspace_name", "connection_name"],
    ),
    _cap(
        "create_stream_connection",
        "Add a source or sink connection to a stream workspace.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection": {
                "type": "object",
                "required": ["type"],
                "properties": {
                    "type": {
                        "type": "string",
                        "description": "Connection type, such as Kafka, Cluster, Https or S3.",
                    },
                },
                "description": "Connection settings. Set type (Kafka, Cluster, Https, S3 and others), name and the type fields.",
            },
        },
        required=["group_id", "workspace_name", "connection"],
        destructive=True,
    ),
    _cap(
        "update_stream_connection",
        "Change the settings of a stream workspace connection.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection_name": _STREAM_CONNECTION,
            "connection": {
                "type": "object",
                "required": ["type"],
                "properties": {
                    "type": {
                        "type": "string",
                        "description": "Connection type, such as Kafka, Cluster, Https or S3.",
                    },
                },
                "description": "Connection settings. Set type (Kafka, Cluster, Https, S3 and others), name and the type fields.",
            },
        },
        required=["group_id", "workspace_name", "connection_name", "connection"],
        destructive=True,
    ),
    _cap(
        "delete_stream_connection",
        "Delete a connection from a stream workspace.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection_name": _STREAM_CONNECTION,
        },
        required=["group_id", "workspace_name", "connection_name"],
        destructive=True,
    ),
    _cap(
        "list_stream_failover_connections",
        "List the failover connections of a stream connection. Secrets are stripped.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection_name": _STREAM_CONNECTION,
            **_PAGING,
        },
        required=["group_id", "workspace_name", "connection_name"],
    ),
    _cap(
        "get_stream_failover_connection",
        "Get one failover connection of a stream connection. Secrets are stripped.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection_name": _STREAM_CONNECTION,
            "failover_connection_id": _STREAM_FAILOVER_ID,
        },
        required=[
            "group_id",
            "workspace_name",
            "connection_name",
            "failover_connection_id",
        ],
    ),
    _cap(
        "create_stream_failover_connection",
        "Add a failover connection to a Kafka or cluster stream connection.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection_name": _STREAM_CONNECTION,
            "connection": {
                "type": "object",
                "required": ["type"],
                "properties": {
                    "type": {
                        "type": "string",
                        "description": "Connection type, such as Kafka, Cluster, Https or S3.",
                    },
                },
                "description": "Failover connection settings. Set type (Kafka or Cluster) plus that type's fields.",
            },
        },
        required=["group_id", "workspace_name", "connection_name", "connection"],
        destructive=True,
    ),
    _cap(
        "update_stream_failover_connection",
        "Change the settings of a stream failover connection.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection_name": _STREAM_CONNECTION,
            "failover_connection_id": _STREAM_FAILOVER_ID,
            "connection": {
                "type": "object",
                "required": ["type"],
                "properties": {
                    "type": {
                        "type": "string",
                        "description": "Connection type, such as Kafka, Cluster, Https or S3.",
                    },
                },
                "description": "Failover connection settings. Set type (Kafka or Cluster) plus that type's fields.",
            },
        },
        required=[
            "group_id",
            "workspace_name",
            "connection_name",
            "failover_connection_id",
            "connection",
        ],
        destructive=True,
    ),
    _cap(
        "delete_stream_failover_connection",
        "Delete a failover connection from a stream connection.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "connection_name": _STREAM_CONNECTION,
            "failover_connection_id": _STREAM_FAILOVER_ID,
        },
        required=[
            "group_id",
            "workspace_name",
            "connection_name",
            "failover_connection_id",
        ],
        destructive=True,
    ),
    _cap(
        "list_stream_processors",
        "List the stream processors in a stream workspace.",
        {"group_id": _GROUP_ID, "workspace_name": _STREAM_WORKSPACE, **_PAGING},
        required=["group_id", "workspace_name"],
    ),
    _cap(
        "get_stream_processor",
        "Get one stream processor, including its state and stats.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "processor_name": _STREAM_PROCESSOR,
        },
        required=["group_id", "workspace_name", "processor_name"],
    ),
    _cap(
        "create_stream_processor",
        "Create a stream processor from an aggregation pipeline.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "name": {
                "type": "string",
                "description": "Name for the new stream processor.",
            },
            "pipeline": {
                "type": "array",
                "items": {"type": "object"},
                "minItems": 1,
                "description": 'Aggregation pipeline stages, each an object such as {"$source": {...}}.',
            },
            "options": {
                "type": "object",
                "description": "Processor options, such as dlq (dead letter queue) and autoscaling settings.",
            },
            "tier": {
                "type": "string",
                "enum": ["SP2", "SP5", "SP10", "SP30", "SP50"],
                "description": "Processor tier.",
            },
            "failover_enabled": {
                "type": "boolean",
                "description": "Let the processor fail over to another region.",
            },
        },
        required=["group_id", "workspace_name", "name", "pipeline"],
        destructive=True,
    ),
    _cap(
        "update_stream_processor",
        "Change the pipeline, name, tier or options of a stopped stream processor.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "processor_name": _STREAM_PROCESSOR,
            "name": {
                "type": "string",
                "description": "New name for the stream processor.",
            },
            "pipeline": {
                "type": "array",
                "items": {"type": "object"},
                "description": "New aggregation pipeline stages, each an object.",
            },
            "options": {
                "type": "object",
                "description": "Processor options, such as dlq (dead letter queue) and autoscaling settings.",
            },
            "tier": {
                "type": "string",
                "enum": ["SP2", "SP5", "SP10", "SP30", "SP50"],
                "description": "Processor tier.",
            },
            "failover_enabled": {
                "type": "boolean",
                "description": "Let the processor fail over to another region.",
            },
        },
        required=["group_id", "workspace_name", "processor_name"],
        destructive=True,
    ),
    _cap(
        "delete_stream_processor",
        "Delete a stream processor.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "processor_name": _STREAM_PROCESSOR,
        },
        required=["group_id", "workspace_name", "processor_name"],
        destructive=True,
    ),
    _cap(
        "start_stream_processor",
        "Start a stream processor.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "processor_name": _STREAM_PROCESSOR,
        },
        required=["group_id", "workspace_name", "processor_name"],
        destructive=True,
    ),
    _cap(
        "start_stream_processor_with_options",
        "Start a stream processor with a tier, start time, checkpoint or failover choice.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "processor_name": _STREAM_PROCESSOR,
            "tier": {
                "type": "string",
                "enum": ["SP2", "SP5", "SP10", "SP30", "SP50"],
                "description": "Processor tier.",
            },
            "start_at_operation_time": {
                "type": "string",
                "format": "date-time",
                "description": "Change stream time to start from, as an ISO 8601 timestamp.",
            },
            "resume_from_checkpoint": {
                "type": "boolean",
                "description": "Resume from the last checkpoint instead of starting fresh.",
            },
            "autoscaling": {
                "type": "object",
                "description": "Autoscaling settings, as an object with enabled, minTier and maxTier.",
            },
            "failover": {
                "type": "object",
                "description": "Failover request, as an object with region and optional mode and dryRun.",
            },
        },
        required=["group_id", "workspace_name", "processor_name"],
        destructive=True,
    ),
    _cap(
        "stop_stream_processor",
        "Stop a running stream processor.",
        {
            "group_id": _GROUP_ID,
            "workspace_name": _STREAM_WORKSPACE,
            "processor_name": _STREAM_PROCESSOR,
        },
        required=["group_id", "workspace_name", "processor_name"],
        destructive=True,
    ),
    _cap(
        "get_stream_account_details",
        "Get the Atlas cloud account id and VPC id used for stream processing in a region.",
        {
            "group_id": _GROUP_ID,
            "cloud_provider": {
                "type": "string",
                "enum": ["aws", "azure", "gcp"],
                "description": "Cloud provider, in lower case.",
            },
            "region_name": {
                "type": "string",
                "description": "Provider region name, for example US_EAST_1.",
            },
        },
        required=["group_id", "cloud_provider", "region_name"],
    ),
    _cap(
        "list_stream_private_link_connections",
        "List the stream processing Private Link connections in a project.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_stream_private_link_connection",
        "Get one stream processing Private Link connection.",
        {"group_id": _GROUP_ID, "connection_id": _STREAM_PRIVATE_LINK_ID},
        required=["group_id", "connection_id"],
    ),
    _cap(
        "create_stream_private_link_connection",
        "Create a Private Link connection for stream processing.",
        {
            "group_id": _GROUP_ID,
            "provider": {
                "type": "string",
                "enum": ["AWS", "AZURE", "GCP"],
                "description": "Cloud provider of the Private Link.",
            },
            "region": {
                "type": "string",
                "description": "Provider region of the endpoint service.",
            },
            "vendor": {
                "type": "string",
                "description": "Service vendor, for example CONFLUENT, MSK, S3 or KINESIS.",
            },
            "service_endpoint_id": {
                "type": "string",
                "description": "Endpoint service id or name from the cloud provider.",
            },
            "arn": {
                "type": "string",
                "description": "Amazon Resource Name of the AWS MSK cluster.",
            },
            "dns_domain": {
                "type": "string",
                "description": "DNS domain of the endpoint service.",
            },
            "dns_sub_domain": {
                "type": "array",
                "items": {"type": "string"},
                "description": "DNS sub-domains of the endpoint service.",
            },
            "authentication_scheme": {
                "type": "string",
                "enum": ["TLS", "SASL_SCRAM", "IAM"],
                "description": "Kafka authentication scheme.",
            },
            "azure_resource_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Azure resource ids for an Azure Private Link.",
            },
            "gcp_service_attachment_uris": {
                "type": "array",
                "items": {"type": "string"},
                "description": "GCP service attachment URIs for a GCP Private Service Connect.",
            },
            "gcp_connection_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "GCP connection ids for a GCP Private Service Connect.",
            },
        },
        required=["group_id", "provider"],
        destructive=True,
    ),
    _cap(
        "update_stream_private_link_connection",
        "Change the DNS domain of a stream processing Private Link connection.",
        {
            "group_id": _GROUP_ID,
            "connection_id": _STREAM_PRIVATE_LINK_ID,
            "dns_domain": {
                "type": "string",
                "description": "New DNS domain of the endpoint service.",
            },
        },
        required=["group_id", "connection_id", "dns_domain"],
        destructive=True,
    ),
    _cap(
        "delete_stream_private_link_connection",
        "Delete a stream processing Private Link connection.",
        {"group_id": _GROUP_ID, "connection_id": _STREAM_PRIVATE_LINK_ID},
        required=["group_id", "connection_id"],
        destructive=True,
    ),
    _cap(
        "list_stream_vpc_peering_connections",
        "List the stream processing VPC peering connections from one AWS account.",
        {
            "group_id": _GROUP_ID,
            "requester_account_id": {
                "type": "string",
                "description": "AWS account id that requested the peering.",
            },
            **_PAGING,
        },
        required=["group_id", "requester_account_id"],
    ),
    _cap(
        "list_active_stream_vpc_peering_connections",
        "List the active incoming stream processing VPC peering connections.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "accept_stream_vpc_peering_connection",
        "Accept an incoming VPC peering connection for stream processing.",
        {
            "group_id": _GROUP_ID,
            "peering_id": {
                "type": "string",
                "description": "VPC peering connection id from list_active_stream_vpc_peering_connections.",
            },
            "requester_account_id": {
                "type": "string",
                "description": "AWS account id that requested the peering.",
            },
            "requester_vpc_id": {
                "type": "string",
                "description": "AWS VPC id that requested the peering.",
            },
        },
        required=["group_id", "peering_id", "requester_account_id", "requester_vpc_id"],
        destructive=True,
    ),
    _cap(
        "reject_stream_vpc_peering_connection",
        "Reject an incoming VPC peering connection for stream processing.",
        {
            "group_id": _GROUP_ID,
            "peering_id": {
                "type": "string",
                "description": "VPC peering connection id from list_active_stream_vpc_peering_connections.",
            },
        },
        required=["group_id", "peering_id"],
        destructive=True,
    ),
    _cap(
        "delete_stream_vpc_peering_connection",
        "Delete a stream processing VPC peering connection.",
        {
            "group_id": _GROUP_ID,
            "peering_id": {
                "type": "string",
                "description": "VPC peering connection id from list_active_stream_vpc_peering_connections.",
            },
        },
        required=["group_id", "peering_id"],
        destructive=True,
    ),
    _cap(
        "list_stream_workspace_private_endpoints",
        "List the private endpoints that reach stream workspaces in a project.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_stream_workspace_private_endpoint",
        "Get one stream workspace private endpoint.",
        {"group_id": _GROUP_ID, "endpoint_id": _STREAM_WS_ENDPOINT_ID},
        required=["group_id", "endpoint_id"],
    ),
    _cap(
        "create_stream_workspace_private_endpoint",
        "Register a cloud private endpoint that reaches stream workspaces.",
        {
            "group_id": _GROUP_ID,
            "endpoint_id": {
                "type": "string",
                "description": "Interface endpoint id from your cloud provider, for example vpce-0abc.",
            },
            "region": {
                "type": "string",
                "description": "Cloud provider region of the endpoint, for example us-east-1.",
            },
            "customer_dns_name": {
                "type": "string",
                "description": "DNS name your applications use for the endpoint.",
            },
        },
        required=["group_id", "endpoint_id", "region", "customer_dns_name"],
        destructive=True,
    ),
    _cap(
        "delete_stream_workspace_private_endpoint",
        "Remove a stream workspace private endpoint.",
        {"group_id": _GROUP_ID, "endpoint_id": _STREAM_WS_ENDPOINT_ID},
        required=["group_id", "endpoint_id"],
        destructive=True,
    ),
]


FEDERATED_AUTH_CAPABILITIES = [
    _cap(
        "get_org_federation_settings",
        "Get the federation settings an organization belongs to, including its id.",
        {"org_id": _ORG_ID},
        required=["org_id"],
    ),
    _cap(
        "delete_federation_settings",
        "Delete a federation. It must have no connected organizations or identity providers.",
        {"federation_settings_id": _FEDERATION_SETTINGS_ID},
        required=["federation_settings_id"],
        destructive=True,
    ),
    _cap(
        "list_federation_org_configs",
        "List the organizations connected to a federation and their SSO settings.",
        {"federation_settings_id": _FEDERATION_SETTINGS_ID, **_PAGING},
        required=["federation_settings_id"],
    ),
    _cap(
        "get_federation_org_config",
        "Get the SSO settings of one organization connected to a federation.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "org_id": _FEDERATED_ORG_ID,
        },
        required=["federation_settings_id", "org_id"],
    ),
    _cap(
        "update_federation_org_config",
        "Change the identity provider, domain restriction or default roles of a connected org.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "org_id": _FEDERATED_ORG_ID,
            "domain_restriction_enabled": {
                "type": "boolean",
                "description": "Only let users from allowed domains into the org.",
            },
            "identity_provider_id": {
                "type": "string",
                "description": "SAML identity provider okta id for UI sign in, from list_identity_providers.",
            },
            "data_access_identity_provider_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Identity provider ids used for database access.",
            },
            "domain_allow_list": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Email domains allowed to sign in, for example example.com.",
            },
            "post_auth_role_grants": {
                "type": "array",
                "items": {"type": "string", "enum": _ORG_ROLE_ENUM},
                "description": "Organization roles granted to users on first sign in.",
            },
            "instant_user_provisioning_disabled": {
                "type": "boolean",
                "description": "Stop creating users automatically on first sign in.",
            },
            "role_mappings": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Role mappings, each an object with externalGroupName and roleAssignments.",
            },
        },
        required=["federation_settings_id", "org_id", "domain_restriction_enabled"],
        destructive=True,
    ),
    _cap(
        "remove_federation_org_config",
        "Disconnect an organization from a federation.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "org_id": _FEDERATED_ORG_ID,
        },
        required=["federation_settings_id", "org_id"],
        destructive=True,
    ),
    _cap(
        "list_federation_role_mappings",
        "List the identity provider group to Atlas role mappings of a connected org.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "org_id": _FEDERATED_ORG_ID,
        },
        required=["federation_settings_id", "org_id"],
    ),
    _cap(
        "get_federation_role_mapping",
        "Get one role mapping of a connected organization.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "org_id": _FEDERATED_ORG_ID,
            "role_mapping_id": _ROLE_MAPPING_ID,
        },
        required=["federation_settings_id", "org_id", "role_mapping_id"],
    ),
    _cap(
        "create_federation_role_mapping",
        "Map an identity provider group to Atlas org or project roles.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "org_id": _FEDERATED_ORG_ID,
            "external_group_name": {
                "type": "string",
                "description": "Group name in the identity provider, as sent in the groups claim.",
            },
            "role_assignments": {
                "type": "array",
                "items": {"type": "object"},
                "minItems": 1,
                "description": "Roles to grant, each an object with role and either orgId or groupId.",
            },
        },
        required=[
            "federation_settings_id",
            "org_id",
            "external_group_name",
            "role_assignments",
        ],
        destructive=True,
    ),
    _cap(
        "update_federation_role_mapping",
        "Replace one role mapping of a connected organization.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "org_id": _FEDERATED_ORG_ID,
            "role_mapping_id": _ROLE_MAPPING_ID,
            "external_group_name": {
                "type": "string",
                "description": "Group name in the identity provider, as sent in the groups claim.",
            },
            "role_assignments": {
                "type": "array",
                "items": {"type": "object"},
                "minItems": 1,
                "description": "Roles to grant, each an object with role and either orgId or groupId.",
            },
        },
        required=[
            "federation_settings_id",
            "org_id",
            "role_mapping_id",
            "external_group_name",
            "role_assignments",
        ],
        destructive=True,
    ),
    _cap(
        "delete_federation_role_mapping",
        "Delete one role mapping of a connected organization.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "org_id": _FEDERATED_ORG_ID,
            "role_mapping_id": _ROLE_MAPPING_ID,
        },
        required=["federation_settings_id", "org_id", "role_mapping_id"],
        destructive=True,
    ),
    _cap(
        "list_identity_providers",
        "List the SAML and OIDC identity providers of a federation.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "protocol": {
                "type": "array",
                "items": {"type": "string", "enum": ["SAML", "OIDC"]},
                "description": "Only return these protocols.",
            },
            "idp_type": {
                "type": "array",
                "items": {"type": "string", "enum": ["WORKFORCE", "WORKLOAD"]},
                "description": "Only return these provider types.",
            },
            **_PAGING,
        },
        required=["federation_settings_id"],
    ),
    _cap(
        "get_identity_provider",
        "Get one identity provider of a federation.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "identity_provider_id": _IDENTITY_PROVIDER_ID,
        },
        required=["federation_settings_id", "identity_provider_id"],
    ),
    _cap(
        "get_identity_provider_metadata",
        "Get the SAML metadata XML of one identity provider, returned as text in raw.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "identity_provider_id": _IDENTITY_PROVIDER_ID,
        },
        required=["federation_settings_id", "identity_provider_id"],
    ),
    _cap(
        "create_identity_provider",
        "Add an OIDC workforce or workload identity provider to a federation.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "identity_provider": {
                "type": "object",
                "required": ["protocol", "idpType"],
                "properties": {
                    "protocol": {
                        "type": "string",
                        "description": "Identity protocol, OIDC for new providers.",
                    },
                    "idpType": {
                        "type": "string",
                        "enum": ["WORKFORCE", "WORKLOAD"],
                        "description": "WORKFORCE for human sign-in or WORKLOAD for application access.",
                    },
                },
                "description": "Provider settings: protocol OIDC, idpType, displayName, issuerUri, audience and claims.",
            },
        },
        required=["federation_settings_id", "identity_provider"],
        destructive=True,
    ),
    _cap(
        "update_identity_provider",
        "Change the settings of one identity provider.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "identity_provider_id": _IDENTITY_PROVIDER_ID,
            "identity_provider": {
                "type": "object",
                "description": "Fields to change, such as displayName, issuerUri, ssoUrl, status or audience.",
            },
        },
        required=[
            "federation_settings_id",
            "identity_provider_id",
            "identity_provider",
        ],
        destructive=True,
    ),
    _cap(
        "delete_identity_provider",
        "Delete one identity provider from a federation.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "identity_provider_id": _IDENTITY_PROVIDER_ID,
        },
        required=["federation_settings_id", "identity_provider_id"],
        destructive=True,
    ),
    _cap(
        "revoke_identity_provider_jwks",
        "Revoke the cached JWKS of an OIDC identity provider so Atlas fetches new keys.",
        {
            "federation_settings_id": _FEDERATION_SETTINGS_ID,
            "identity_provider_id": _IDENTITY_PROVIDER_ID,
        },
        required=["federation_settings_id", "identity_provider_id"],
        destructive=True,
    ),
]


MCP_CONFIG_CAPABILITIES = [
    _cap(
        "list_project_mcp_configs",
        "List the remote MCP server configurations of a project.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_project_mcp_config",
        "Get one remote MCP server configuration of a project.",
        {"group_id": _GROUP_ID, "mcp_config_id": _PROJECT_MCP_CONFIG_ID},
        required=["group_id", "mcp_config_id"],
    ),
    _cap(
        "create_project_mcp_config",
        "Create a remote MCP server configuration for a project.",
        {
            "group_id": _GROUP_ID,
            "mcp_config_name": {
                "type": "string",
                "description": "Name of the MCP configuration.",
            },
            "roles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Project roles for the MCP server, for example GROUP_READ_ONLY.",
            },
            "ip_access_list": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "ipAddress": {
                            "type": "string",
                            "description": "Single IPv4 or IPv6 address to allow.",
                        },
                        "cidrBlock": {
                            "type": "string",
                            "description": "CIDR block to allow, for example 10.0.0.0/16.",
                        },
                    },
                },
                "description": "Addresses allowed to use the MCP server, each with ipAddress or cidrBlock.",
            },
        },
        required=["group_id", "mcp_config_name", "roles"],
        destructive=True,
    ),
    _cap(
        "update_project_mcp_config",
        "Change the name, roles or access list of a project MCP configuration.",
        {
            "group_id": _GROUP_ID,
            "mcp_config_id": _PROJECT_MCP_CONFIG_ID,
            "mcp_config_name": {
                "type": "string",
                "description": "Name of the MCP configuration.",
            },
            "roles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Project roles for the MCP server, for example GROUP_READ_ONLY.",
            },
            "ip_access_list": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "ipAddress": {
                            "type": "string",
                            "description": "Single IPv4 or IPv6 address to allow.",
                        },
                        "cidrBlock": {
                            "type": "string",
                            "description": "CIDR block to allow, for example 10.0.0.0/16.",
                        },
                    },
                },
                "description": "Addresses allowed to use the MCP server, each with ipAddress or cidrBlock.",
            },
        },
        required=["group_id", "mcp_config_id"],
        destructive=True,
    ),
    _cap(
        "delete_project_mcp_config",
        "Delete a project MCP configuration.",
        {
            "group_id": _GROUP_ID,
            "mcp_config_id": _PROJECT_MCP_CONFIG_ID,
            "cascading": {
                "type": "boolean",
                "description": "Also delete it when it still has active secrets.",
            },
        },
        required=["group_id", "mcp_config_id"],
        destructive=True,
    ),
    _cap(
        "list_project_mcp_config_secrets",
        "List the client secrets of a project MCP configuration. Secret values are stripped.",
        {"group_id": _GROUP_ID, "mcp_config_id": _PROJECT_MCP_CONFIG_ID, **_PAGING},
        required=["group_id", "mcp_config_id"],
    ),
    _cap(
        "get_project_mcp_config_secret",
        "Get one client secret of a project MCP configuration. The value is stripped.",
        {
            "group_id": _GROUP_ID,
            "mcp_config_id": _PROJECT_MCP_CONFIG_ID,
            "secret_id": _PROJECT_MCP_SECRET_ID,
        },
        required=["group_id", "mcp_config_id", "secret_id"],
    ),
    _cap(
        "create_project_mcp_config_secret",
        "Create a client secret for a project MCP configuration. The value is stripped.",
        {
            "group_id": _GROUP_ID,
            "mcp_config_id": _PROJECT_MCP_CONFIG_ID,
            "secret_expires_after_hours": {
                "type": "integer",
                "minimum": 1,
                "description": "Hours until the secret expires, for example 720.",
            },
        },
        required=["group_id", "mcp_config_id", "secret_expires_after_hours"],
        destructive=True,
    ),
    _cap(
        "delete_project_mcp_config_secret",
        "Delete one client secret of a project MCP configuration.",
        {
            "group_id": _GROUP_ID,
            "mcp_config_id": _PROJECT_MCP_CONFIG_ID,
            "secret_id": _PROJECT_MCP_SECRET_ID,
        },
        required=["group_id", "mcp_config_id", "secret_id"],
        destructive=True,
    ),
    _cap(
        "list_org_mcp_configs",
        "List the remote MCP server configurations of an organization.",
        {"org_id": _ORG_ID, **_PAGING},
        required=["org_id"],
    ),
    _cap(
        "get_org_mcp_config",
        "Get one remote MCP server configuration of an organization.",
        {"org_id": _ORG_ID, "mcp_config_id": _ORG_MCP_CONFIG_ID},
        required=["org_id", "mcp_config_id"],
    ),
    _cap(
        "create_org_mcp_config",
        "Create a remote MCP server configuration for an organization.",
        {
            "org_id": _ORG_ID,
            "mcp_config_name": {
                "type": "string",
                "description": "Name of the MCP configuration.",
            },
            "roles": _ORG_KEY_ROLES,
            "ip_access_list": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "ipAddress": {
                            "type": "string",
                            "description": "Single IPv4 or IPv6 address to allow.",
                        },
                        "cidrBlock": {
                            "type": "string",
                            "description": "CIDR block to allow, for example 10.0.0.0/16.",
                        },
                    },
                },
                "description": "Addresses allowed to use the MCP server, each with ipAddress or cidrBlock.",
            },
        },
        required=["org_id", "mcp_config_name", "roles"],
        destructive=True,
    ),
    _cap(
        "update_org_mcp_config",
        "Change the name, roles or access list of an organization MCP configuration.",
        {
            "org_id": _ORG_ID,
            "mcp_config_id": _ORG_MCP_CONFIG_ID,
            "mcp_config_name": {
                "type": "string",
                "description": "Name of the MCP configuration.",
            },
            "roles": _ORG_KEY_ROLES,
            "ip_access_list": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "ipAddress": {
                            "type": "string",
                            "description": "Single IPv4 or IPv6 address to allow.",
                        },
                        "cidrBlock": {
                            "type": "string",
                            "description": "CIDR block to allow, for example 10.0.0.0/16.",
                        },
                    },
                },
                "description": "Addresses allowed to use the MCP server, each with ipAddress or cidrBlock.",
            },
        },
        required=["org_id", "mcp_config_id"],
        destructive=True,
    ),
    _cap(
        "delete_org_mcp_config",
        "Delete an organization MCP configuration.",
        {
            "org_id": _ORG_ID,
            "mcp_config_id": _ORG_MCP_CONFIG_ID,
            "cascading": {
                "type": "boolean",
                "description": "Also delete it when it still has active secrets.",
            },
        },
        required=["org_id", "mcp_config_id"],
        destructive=True,
    ),
    _cap(
        "list_org_mcp_config_secrets",
        "List the client secrets of an organization MCP configuration. Secret values are stripped.",
        {"org_id": _ORG_ID, "mcp_config_id": _ORG_MCP_CONFIG_ID, **_PAGING},
        required=["org_id", "mcp_config_id"],
    ),
    _cap(
        "get_org_mcp_config_secret",
        "Get one client secret of an organization MCP configuration. The value is stripped.",
        {
            "org_id": _ORG_ID,
            "mcp_config_id": _ORG_MCP_CONFIG_ID,
            "secret_id": _ORG_MCP_SECRET_ID,
        },
        required=["org_id", "mcp_config_id", "secret_id"],
    ),
    _cap(
        "create_org_mcp_config_secret",
        "Create a client secret for an organization MCP configuration. The value is stripped.",
        {
            "org_id": _ORG_ID,
            "mcp_config_id": _ORG_MCP_CONFIG_ID,
            "secret_expires_after_hours": {
                "type": "integer",
                "minimum": 1,
                "description": "Hours until the secret expires, for example 720.",
            },
        },
        required=["org_id", "mcp_config_id", "secret_expires_after_hours"],
        destructive=True,
    ),
    _cap(
        "delete_org_mcp_config_secret",
        "Delete one client secret of an organization MCP configuration.",
        {
            "org_id": _ORG_ID,
            "mcp_config_id": _ORG_MCP_CONFIG_ID,
            "secret_id": _ORG_MCP_SECRET_ID,
        },
        required=["org_id", "mcp_config_id", "secret_id"],
        destructive=True,
    ),
]


AI_MODEL_CAPABILITIES = [
    _cap(
        "list_project_ai_model_api_keys",
        "List the Atlas AI model API keys of a project. Secrets are stripped.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "get_project_ai_model_api_key",
        "Get one AI model API key of a project. The secret is stripped.",
        {"group_id": _GROUP_ID, "api_key_id": _PROJECT_AI_KEY_ID},
        required=["group_id", "api_key_id"],
    ),
    _cap(
        "create_project_ai_model_api_key",
        "Create an AI model API key for a project. The secret is stripped.",
        {
            "group_id": _GROUP_ID,
            "name": {"type": "string", "description": "Name for the new API key."},
            "cloud": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Cloud scope of the limit. Atlas only accepts ANY today.",
            },
            "geography": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Geography scope of the limit. Atlas only accepts ANY today.",
            },
        },
        required=["group_id", "name", "cloud", "geography"],
        destructive=True,
    ),
    _cap(
        "update_project_ai_model_api_key",
        "Rename an AI model API key of a project.",
        {
            "group_id": _GROUP_ID,
            "api_key_id": _PROJECT_AI_KEY_ID,
            "name": {"type": "string", "description": "New name for the API key."},
        },
        required=["group_id", "api_key_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_project_ai_model_api_key",
        "Delete an AI model API key of a project.",
        {"group_id": _GROUP_ID, "api_key_id": _PROJECT_AI_KEY_ID},
        required=["group_id", "api_key_id"],
        destructive=True,
    ),
    _cap(
        "list_org_ai_model_api_keys",
        "List the AI model API keys across an organization. Secrets are stripped.",
        {"org_id": _ORG_ID, **_PAGING},
        required=["org_id"],
    ),
    _cap(
        "get_org_ai_model_api_key",
        "Get one AI model API key of an organization. The secret is stripped.",
        {"org_id": _ORG_ID, "api_key_id": _ORG_AI_KEY_ID},
        required=["org_id", "api_key_id"],
    ),
    _cap(
        "list_project_ai_model_rate_limits",
        "List the AI model request and token rate limits of a project.",
        {"group_id": _GROUP_ID, **_PAGING},
        required=["group_id"],
    ),
    _cap(
        "reset_project_ai_model_rate_limits",
        "Reset every AI model rate limit of a project to the default.",
        {"group_id": _GROUP_ID},
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "get_project_ai_model_rate_limit",
        "Get the AI model rate limit of one model group in a project.",
        {
            "group_id": _GROUP_ID,
            "cloud": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Cloud scope of the limit. Atlas only accepts ANY today.",
            },
            "geography": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Geography scope of the limit. Atlas only accepts ANY today.",
            },
            "model_group_name": {
                "type": "string",
                "description": "Model group name from list_project_ai_model_rate_limits, e.g. embedding.",
            },
        },
        required=["group_id", "cloud", "geography", "model_group_name"],
    ),
    _cap(
        "update_project_ai_model_rate_limit",
        "Set the requests and tokens per minute limits of one model group in a project.",
        {
            "group_id": _GROUP_ID,
            "cloud": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Cloud scope of the limit. Atlas only accepts ANY today.",
            },
            "geography": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Geography scope of the limit. Atlas only accepts ANY today.",
            },
            "model_group_name": {
                "type": "string",
                "description": "Model group name from list_project_ai_model_rate_limits, e.g. embedding.",
            },
            "requests_per_minute_limit": {
                "type": "integer",
                "minimum": 0,
                "description": "Maximum requests per minute.",
            },
            "tokens_per_minute_limit": {
                "type": "integer",
                "minimum": 0,
                "description": "Maximum tokens per minute.",
            },
        },
        required=[
            "group_id",
            "cloud",
            "geography",
            "model_group_name",
            "requests_per_minute_limit",
            "tokens_per_minute_limit",
        ],
        destructive=True,
    ),
    _cap(
        "reset_project_ai_model_rate_limit",
        "Reset the AI model rate limit of one model group in a project to the default.",
        {
            "group_id": _GROUP_ID,
            "cloud": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Cloud scope of the limit. Atlas only accepts ANY today.",
            },
            "geography": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Geography scope of the limit. Atlas only accepts ANY today.",
            },
            "model_group_name": {
                "type": "string",
                "description": "Model group name from list_project_ai_model_rate_limits, e.g. embedding.",
            },
        },
        required=["group_id", "cloud", "geography", "model_group_name"],
        destructive=True,
    ),
    _cap(
        "list_org_ai_model_rate_limits",
        "List the AI model rate limits of an organization.",
        {"org_id": _ORG_ID, **_PAGING},
        required=["org_id"],
    ),
    _cap(
        "get_org_ai_model_rate_limit",
        "Get the AI model rate limit of one model group in an organization.",
        {
            "org_id": _ORG_ID,
            "cloud": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Cloud scope of the limit. Atlas only accepts ANY today.",
            },
            "geography": {
                "type": "string",
                "enum": ["ANY"],
                "description": "Geography scope of the limit. Atlas only accepts ANY today.",
            },
            "model_group_name": {
                "type": "string",
                "description": "Model group name from list_project_ai_model_rate_limits, e.g. embedding.",
            },
        },
        required=["org_id", "cloud", "geography", "model_group_name"],
    ),
]


CAPABILITIES += (
    ORGANIZATION_CAPABILITIES
    + PROJECT_CAPABILITIES
    + CLOUD_USER_CAPABILITIES
    + TEAM_CAPABILITIES
    + DATABASE_ACCESS_CAPABILITIES
    + ALERT_CAPABILITIES
    + EVENT_CAPABILITIES
    + CLUSTER_OPERATION_CAPABILITIES
    + FLEX_CAPABILITIES
    + SEARCH_CAPABILITIES
    + BILLING_CAPABILITIES
    + PLATFORM_CAPABILITIES
    + BACKUP_CAPABILITIES
    + FLEX_BACKUP_CAPABILITIES
    + MONITORING_CAPABILITIES
    + COLLECTION_METRICS_CAPABILITIES
    + PERFORMANCE_CAPABILITIES
    + QUERY_SHAPE_CAPABILITIES
    + CLUSTER_SETTINGS_CAPABILITIES
    + DATA_FEDERATION_CAPABILITIES
    + NETWORK_CAPABILITIES
    + SECURITY_CAPABILITIES
    + INTEGRATION_CAPABILITIES
    + MAINTENANCE_CAPABILITIES
    + MIGRATION_CAPABILITIES
    + API_KEY_CAPABILITIES
    + SERVICE_ACCOUNT_CAPABILITIES
    + BILLING_EXTRA_CAPABILITIES
    + RESOURCE_POLICY_CAPABILITIES
    + RATE_LIMIT_CAPABILITIES
    + STREAM_CAPABILITIES
    + FEDERATED_AUTH_CAPABILITIES
    + MCP_CONFIG_CAPABILITIES
    + AI_MODEL_CAPABILITIES
)
