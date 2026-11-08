"""Upstash capability declarations.

Upstash management API keys are account-scoped with no per-resource ACL, so
capability-level deny is the only permissioning lever. Destructive
capabilities (create/delete/reset/move) are flagged ``destructive: True``.
"""

_DB_ID = {
    "type": "string",
    "x-enum-from": "upstash.list_databases",
    "x-enum-value-path": "$.databases[*].database_id",
    "x-enum-label-path": "$.databases[*].database_name",
}
_TEAM_ID = {
    "type": "string",
    "x-enum-from": "upstash.list_teams",
    "x-enum-value-path": "$.teams[*].team_id",
    "x-enum-label-path": "$.teams[*].team_name",
}
_SEARCH_INDEX_ID = {
    "type": "string",
    "x-enum-from": "upstash.list_search_indexes",
    "x-enum-value-path": "$.indexes[*].id",
    "x-enum-label-path": "$.indexes[*].name",
}
_QSTASH_ID = {
    "type": "string",
    "x-enum-from": "upstash.list_qstash_users",
    "x-enum-value-path": "$.qstash_users[*].id",
    "x-enum-label-path": "$.qstash_users[*].region",
}
_BACKUP_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Backup id from upstash.list_database_backups.",
}
_PERIOD = {
    "type": "string",
    "enum": ["1h", "3h", "12h", "1d", "3d", "7d", "30d"],
    "description": "Time window the figures cover.",
}
_READ_REGIONS = {
    "type": "array",
    "items": {
        "type": "string",
        "enum": [
            "us-east-1",
            "us-east-2",
            "us-west-1",
            "us-west-2",
            "ca-central-1",
            "eu-central-1",
            "eu-west-1",
            "eu-west-2",
            "sa-east-1",
            "ap-south-1",
            "ap-northeast-1",
            "ap-southeast-1",
            "ap-southeast-2",
        ],
    },
    "description": "Full list of read replica regions to keep on the database.",
}
_PRIMARY_REGIONS = [
    *_READ_REGIONS["items"]["enum"],
    "af-south-1",
    "us-central1",
    "us-east4",
    "europe-west1",
    "asia-northeast1",
]
_REDIS_PLANS = [
    "free",
    "payg",
    "fixed_250mb",
    "fixed_1gb",
    "fixed_5gb",
    "fixed_10gb",
    "fixed_50gb",
    "fixed_100gb",
    "fixed_500gb",
]


def _db_only(capability_id: str, description: str, destructive: bool) -> dict:
    cap = {
        "capability_id": capability_id,
        "provider": "upstash",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "required": ["database_id"],
            "properties": {"database_id": _DB_ID},
        },
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _by_id(
    capability_id: str,
    description: str,
    key: str,
    id_schema: dict,
    destructive: bool,
    extra: dict | None = None,
    extra_required: tuple[str, ...] = (),
) -> dict:
    cap = {
        "capability_id": capability_id,
        "provider": "upstash",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "required": [key, *extra_required],
            "properties": {key: id_schema, **(extra or {})},
        },
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


_VECTOR_INDEX_ID = {
    "type": "string",
    "x-enum-from": "upstash.list_vector_indexes",
    "x-enum-value-path": "$.indexes[*].id",
    "x-enum-label-path": "$.indexes[*].name",
}


CAPABILITIES = [
    # ---- redis ---------------------------------------------------------
    {
        "capability_id": "upstash.list_databases",
        "provider": "upstash",
        "description": "List Redis databases on the account.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.get_database",
        "provider": "upstash",
        "description": "Get one Redis database (connection details scrubbed).",
        "parameter_schema": {
            "type": "object",
            "required": ["database_id"],
            "properties": {"database_id": _DB_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.create_database",
        "provider": "upstash",
        "description": "Create a global Redis database. Returns the password once.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "platform", "primary_region"],
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Human-readable database name.",
                },
                "platform": {
                    "type": "string",
                    "enum": ["aws", "gcp"],
                    "description": "Cloud platform that hosts the database.",
                },
                "primary_region": {
                    "type": "string",
                    "enum": _PRIMARY_REGIONS,
                    "description": "Primary region of the database; must be offered on the chosen platform.",
                },
                "read_regions": {
                    **_READ_REGIONS,
                    "description": "Read replica regions to add next to the primary region.",
                },
                "eviction": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true to evict keys when the memory limit is reached.",
                },
                "tls": {
                    "type": "boolean",
                    "default": True,
                    "description": "Set false to disable TLS on the database endpoint.",
                },
                "plan": {
                    "type": "string",
                    "enum": _REDIS_PLANS,
                    "description": "Plan for the database; omit for pay as you go.",
                },
                "budget": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Monthly budget in dollars for pay as you go databases.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.delete_database",
        "provider": "upstash",
        "description": "Permanently delete a Redis database.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["database_id"],
            "properties": {"database_id": _DB_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.reset_database_password",
        "provider": "upstash",
        "description": "Rotate the Redis database password. Returns the new password once.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["database_id"],
            "properties": {"database_id": _DB_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.rename_database",
        "provider": "upstash",
        "description": "Rename a Redis database.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["database_id", "name"],
            "properties": {
                "database_id": _DB_ID,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "New name for the database.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.enable_eviction",
        "provider": "upstash",
        "description": "Enable key eviction on a Redis database.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["database_id"],
            "properties": {"database_id": _DB_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.disable_eviction",
        "provider": "upstash",
        "description": "Disable key eviction on a Redis database.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["database_id"],
            "properties": {"database_id": _DB_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.move_to_team",
        "provider": "upstash",
        "description": "Move a Redis database between a team and personal account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["database_id", "team_id"],
            "properties": {
                "database_id": _DB_ID,
                "team_id": _TEAM_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.get_database_stats",
        "provider": "upstash",
        "description": "Usage metrics for a database (commands, bandwidth, storage).",
        "parameter_schema": {
            "type": "object",
            "required": ["database_id"],
            "properties": {"database_id": _DB_ID, "period": _PERIOD},
        },
        "required_scopes": [],
    },
    _db_only("upstash.enable_tls", "Enable TLS on a Redis database.", True),
    _db_only(
        "upstash.enable_auto_upgrade",
        "Enable automatic plan upgrades on a Redis database.",
        True,
    ),
    _db_only(
        "upstash.disable_auto_upgrade",
        "Disable automatic plan upgrades on a Redis database.",
        True,
    ),
    _by_id(
        "upstash.change_database_plan",
        "Change the plan of a Redis database. May change billing.",
        "database_id",
        _DB_ID,
        True,
        extra={
            "plan_name": {
                "type": "string",
                "enum": _REDIS_PLANS,
                "description": "Plan to move the database to.",
            },
            "auto_upgrade": {
                "type": "boolean",
                "description": "Set true to let the database upgrade itself when it hits limits.",
            },
            "prod_pack_enabled": {
                "type": "boolean",
                "description": "Set true to turn on the Production Pack add-on.",
            },
        },
        extra_required=("plan_name",),
    ),
    _by_id(
        "upstash.update_database_budget",
        "Set the monthly budget of a pay as you go Redis database.",
        "database_id",
        _DB_ID,
        True,
        extra={
            "budget": {
                "type": "integer",
                "minimum": 0,
                "description": "New monthly budget in dollars.",
            },
        },
        extra_required=("budget",),
    ),
    _by_id(
        "upstash.update_database_regions",
        "Replace the read replica regions of a global Redis database.",
        "database_id",
        _DB_ID,
        True,
        extra={"read_regions": _READ_REGIONS},
        extra_required=("read_regions",),
    ),
    _by_id(
        "upstash.get_database_traffic",
        "Where a Redis database's traffic comes from (Pro or Production Pack only).",
        "database_id",
        _DB_ID,
        False,
        extra={"period": _PERIOD},
    ),
    _by_id(
        "upstash.get_database_insights",
        "Latency and throughput insight series for a Redis database (Pro only).",
        "database_id",
        _DB_ID,
        False,
        extra={
            "period": _PERIOD,
            "replica": {
                "type": "string",
                "description": "Replica group key from a previous insights response.",
            },
            "by": {
                "type": "string",
                "enum": ["region"],
                "description": "Set to region for one series per region.",
            },
        },
    ),
    # ---- redis backups -------------------------------------------------
    _db_only(
        "upstash.list_database_backups",
        "List backups of a Redis database.",
        False,
    ),
    _by_id(
        "upstash.create_database_backup",
        "Create a manual backup of a Redis database.",
        "database_id",
        _DB_ID,
        True,
        extra={
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Name for the new backup.",
            },
        },
        extra_required=("name",),
    ),
    _by_id(
        "upstash.delete_database_backup",
        "Permanently delete a backup of a Redis database.",
        "database_id",
        _DB_ID,
        True,
        extra={"backup_id": _BACKUP_ID},
        extra_required=("backup_id",),
    ),
    _by_id(
        "upstash.restore_database_backup",
        "Restore a Redis database from a backup, overwriting its current data.",
        "database_id",
        _DB_ID,
        True,
        extra={"backup_id": _BACKUP_ID},
        extra_required=("backup_id",),
    ),
    _db_only(
        "upstash.enable_daily_backup",
        "Turn on daily automatic backups for a Redis database.",
        True,
    ),
    _db_only(
        "upstash.disable_daily_backup",
        "Turn off daily automatic backups for a Redis database.",
        True,
    ),
    _by_id(
        "upstash.analyze_database_backup",
        "Start offline analysis of a completed backup (Pro or Production Pack only).",
        "database_id",
        _DB_ID,
        True,
        extra={"backup_id": _BACKUP_ID},
        extra_required=("backup_id",),
    ),
    _by_id(
        "upstash.get_database_backup_analysis",
        "Get the state and report of a backup analysis.",
        "database_id",
        _DB_ID,
        False,
        extra={"backup_id": _BACKUP_ID},
        extra_required=("backup_id",),
    ),
    # ---- qstash --------------------------------------------------------
    {
        "capability_id": "upstash.list_qstash_users",
        "provider": "upstash",
        "description": "List QStash instances on the account (tokens scrubbed).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    _by_id(
        "upstash.get_qstash_user",
        "Get one QStash instance with its limits and plan (tokens scrubbed).",
        "qstash_id",
        _QSTASH_ID,
        False,
    ),
    _by_id(
        "upstash.rotate_qstash_token",
        "Rotate the QStash token. Returns the new token once.",
        "qstash_id",
        _QSTASH_ID,
        True,
    ),
    _by_id(
        "upstash.set_qstash_plan",
        "Change the plan of a QStash instance. May change billing.",
        "qstash_id",
        _QSTASH_ID,
        True,
        extra={
            "plan_name": {
                "type": "string",
                "enum": [
                    "paid",
                    "qstash_fixed_1m",
                    "qstash_fixed_10m",
                    "qstash_fixed_100m",
                ],
                "description": "Plan to move the QStash instance to.",
            },
        },
        extra_required=("plan_name",),
    ),
    _by_id(
        "upstash.get_qstash_stats",
        "Usage metrics for a QStash instance (messages, bandwidth, billing).",
        "qstash_id",
        _QSTASH_ID,
        False,
        extra={"period": _PERIOD},
    ),
    {
        "capability_id": "upstash.list_qstash_ipv4",
        "provider": "upstash",
        "description": "List the IPv4 addresses QStash sends requests from.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    _by_id(
        "upstash.move_qstash_to_team",
        "Move a QStash instance to a team.",
        "qstash_id",
        _QSTASH_ID,
        True,
        extra={"team_id": _TEAM_ID},
        extra_required=("team_id",),
    ),
    _by_id(
        "upstash.update_qstash_budget",
        "Set the monthly budget of a QStash instance.",
        "qstash_id",
        _QSTASH_ID,
        True,
        extra={
            "budget": {
                "type": "integer",
                "anyOf": [{"const": 0}, {"minimum": 20, "maximum": 10000}],
                "description": "Monthly budget in dollars; 0 removes the limit, else 20 to 10000.",
            },
        },
        extra_required=("budget",),
    ),
    _by_id(
        "upstash.enable_qstash_prod_pack",
        "Turn on the Production Pack add-on for a QStash instance. Adds cost.",
        "qstash_id",
        _QSTASH_ID,
        True,
    ),
    _by_id(
        "upstash.disable_qstash_prod_pack",
        "Turn off the Production Pack add-on for a QStash instance.",
        "qstash_id",
        _QSTASH_ID,
        True,
    ),
    # ---- vector --------------------------------------------------------
    {
        "capability_id": "upstash.list_vector_indexes",
        "provider": "upstash",
        "description": "List Vector indexes (REST tokens scrubbed).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.get_vector_index",
        "provider": "upstash",
        "description": "Get one Vector index (REST tokens scrubbed).",
        "parameter_schema": {
            "type": "object",
            "required": ["index_id"],
            "properties": {"index_id": _VECTOR_INDEX_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.create_vector_index",
        "provider": "upstash",
        "description": "Create a Vector index. Returns the REST tokens once.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "name",
                "region",
                "similarity_function",
                "dimension_count",
            ],
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Index name.",
                },
                "region": {
                    "type": "string",
                    "enum": ["eu-west-1", "us-east-1", "us-central1"],
                    "description": "Region that hosts the index.",
                },
                "similarity_function": {
                    "type": "string",
                    "enum": ["COSINE", "EUCLIDEAN", "DOT_PRODUCT"],
                    "description": "Similarity metric used for queries.",
                },
                "dimension_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 4096,
                    "description": "Vector dimension.",
                },
                "type": {
                    "type": "string",
                    "enum": ["payg", "fixed", "paid"],
                    "default": "payg",
                    "description": "Billing type.",
                },
                "embedding_model": {
                    "type": "string",
                    "enum": [
                        "BGE_SMALL_EN_V1_5",
                        "BGE_BASE_EN_V1_5",
                        "BGE_LARGE_EN_V1_5",
                        "BGE_M3",
                    ],
                    "description": "Optional managed embedding model name.",
                },
                "index_type": {
                    "type": "string",
                    "enum": ["DENSE", "SPARSE", "HYBRID"],
                    "description": "Kind of vectors the index stores; defaults to DENSE.",
                },
                "sparse_embedding_model": {
                    "type": "string",
                    "enum": ["BM25", "BGE_M3"],
                    "description": "Managed sparse embedding model for SPARSE or HYBRID indexes.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.delete_vector_index",
        "provider": "upstash",
        "description": "Delete a Vector index permanently.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["index_id"],
            "properties": {
                "index_id": _VECTOR_INDEX_ID,
            },
        },
        "required_scopes": [],
    },
    _by_id(
        "upstash.rename_vector_index",
        "Rename a Vector index.",
        "index_id",
        _VECTOR_INDEX_ID,
        True,
        extra={
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "New name for the index.",
            },
        },
        extra_required=("name",),
    ),
    _by_id(
        "upstash.reset_vector_index_password",
        "Rotate the regular and read-only tokens of a Vector index.",
        "index_id",
        _VECTOR_INDEX_ID,
        True,
    ),
    _by_id(
        "upstash.set_vector_index_plan",
        "Change the plan of a Vector index. May change billing.",
        "index_id",
        _VECTOR_INDEX_ID,
        True,
        extra={
            "target_plan": {
                "type": "string",
                "enum": ["free", "payg", "fixed"],
                "description": "Plan to move the index to.",
            },
        },
        extra_required=("target_plan",),
    ),
    _by_id(
        "upstash.transfer_vector_index",
        "Transfer a Vector index to a team.",
        "index_id",
        _VECTOR_INDEX_ID,
        True,
        extra={"team_id": _TEAM_ID},
        extra_required=("team_id",),
    ),
    {
        "capability_id": "upstash.get_vector_stats",
        "provider": "upstash",
        "description": "Account-wide Vector usage totals (requests, storage, billing).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    _by_id(
        "upstash.get_vector_index_stats",
        "Usage metrics for one Vector index (queries, updates, latency).",
        "index_id",
        _VECTOR_INDEX_ID,
        False,
        extra={"period": _PERIOD},
    ),
    # ---- search --------------------------------------------------------
    {
        "capability_id": "upstash.list_search_indexes",
        "provider": "upstash",
        "description": "List Search indexes (REST tokens scrubbed).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    _by_id(
        "upstash.get_search_index",
        "Get one Search index (REST tokens scrubbed).",
        "index_id",
        _SEARCH_INDEX_ID,
        False,
    ),
    {
        "capability_id": "upstash.create_search_index",
        "provider": "upstash",
        "description": "Create a Search index. Returns the REST tokens once.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "region", "type"],
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Name for the new index.",
                },
                "region": {
                    "type": "string",
                    "enum": ["eu-west-1", "us-central1"],
                    "description": "Region that hosts the index.",
                },
                "type": {
                    "type": "string",
                    "enum": ["free", "payg", "fixed"],
                    "description": "Billing plan for the index.",
                },
            },
        },
        "required_scopes": [],
    },
    _by_id(
        "upstash.delete_search_index",
        "Permanently delete a Search index.",
        "index_id",
        _SEARCH_INDEX_ID,
        True,
    ),
    _by_id(
        "upstash.rename_search_index",
        "Rename a Search index.",
        "index_id",
        _SEARCH_INDEX_ID,
        True,
        extra={
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "New name for the index.",
            },
        },
        extra_required=("name",),
    ),
    _by_id(
        "upstash.reset_search_index_password",
        "Rotate the regular and read-only tokens of a Search index.",
        "index_id",
        _SEARCH_INDEX_ID,
        True,
    ),
    _by_id(
        "upstash.transfer_search_index",
        "Transfer a Search index to a team.",
        "index_id",
        _SEARCH_INDEX_ID,
        True,
        extra={"team_id": _TEAM_ID},
        extra_required=("team_id",),
    ),
    {
        "capability_id": "upstash.get_search_stats",
        "provider": "upstash",
        "description": "Account-wide Search usage totals (requests, storage, billing).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    _by_id(
        "upstash.get_search_index_stats",
        "Usage metrics for one Search index.",
        "index_id",
        _SEARCH_INDEX_ID,
        False,
        extra={"period": _PERIOD},
    ),
    # ---- account & teams ----------------------------------------------
    {
        "capability_id": "upstash.list_teams",
        "provider": "upstash",
        "description": "List teams the account belongs to.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "upstash.create_team",
        "provider": "upstash",
        "description": "Create a team.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["team_name"],
            "properties": {
                "team_name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Name for the new team.",
                },
                "copy_cc": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true to copy your saved credit card to the team.",
                },
            },
        },
        "required_scopes": [],
    },
    _by_id(
        "upstash.delete_team",
        "Permanently delete a team.",
        "team_id",
        _TEAM_ID,
        True,
    ),
    _by_id(
        "upstash.list_team_members",
        "List members of a team with their roles.",
        "team_id",
        _TEAM_ID,
        False,
    ),
    _by_id(
        "upstash.add_team_member",
        "Add a member to a team by email.",
        "team_id",
        _TEAM_ID,
        True,
        extra={
            "member_email": {
                "type": "string",
                "format": "email",
                "description": "Email of the Upstash user to add.",
            },
            "member_role": {
                "type": "string",
                "enum": ["admin", "dev", "finance"],
                "description": "Role the new member gets in the team.",
            },
        },
        extra_required=("member_email", "member_role"),
    ),
    _by_id(
        "upstash.remove_team_member",
        "Remove a member from a team.",
        "team_id",
        _TEAM_ID,
        True,
        extra={
            "member_email": {
                "type": "string",
                "format": "email",
                "description": "Email of the member, from upstash.list_team_members.",
            },
        },
        extra_required=("member_email",),
    ),
    {
        "capability_id": "upstash.list_audit_logs",
        "provider": "upstash",
        "description": "List account audit log entries (who did what, when, from which IP).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
]
