"""Vultr capability declarations.

Vultr uses an API-key auth flow with no per-project scoping. The Personal
Access Token carries full account power, so capability-level deny is the
only permissioning lever. Destructive capabilities are flagged via
``destructive: True`` to surface in the operator UI.
"""

_INSTANCE_ID = {
    "type": "string",
    "format": "uuid",
    "x-enum-from": "vultr.list_instances",
    "x-enum-value-path": "$.instances[*].id",
    "x-enum-label-path": "$.instances[*].label",
}
_REGION_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_regions",
    "x-enum-value-path": "$.regions[*].id",
    "x-enum-label-path": "$.regions[*].city",
}
_PLAN_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_plans",
    "x-enum-value-path": "$.plans[*].id",
    "x-enum-label-path": "$.plans[*].id",
}
_OS_ID = {
    "type": "integer",
    "x-enum-from": "vultr.list_os",
    "x-enum-value-path": "$.os[*].id",
    "x-enum-label-path": "$.os[*].name",
}
_SNAPSHOT_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_snapshots",
    "x-enum-value-path": "$.snapshots[*].id",
    "x-enum-label-path": "$.snapshots[*].description",
}
_SSH_KEY_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_ssh_keys",
    "x-enum-value-path": "$.ssh_keys[*].id",
    "x-enum-label-path": "$.ssh_keys[*].name",
}
_BLOCK_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_blocks",
    "x-enum-value-path": "$.blocks[*].id",
    "x-enum-label-path": "$.blocks[*].label",
}
_DOMAIN_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_dns_domains",
    "x-enum-value-path": "$.domains[*].domain",
    "x-enum-label-path": "$.domains[*].domain",
}
_DNS_RECORD_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_dns_records",
    "x-enum-from-args": {"domain": "$param:domain"},
    "x-enum-depends-on": ["domain"],
    "x-enum-value-path": "$.records[*].id",
    "x-enum-label-path": "$.records[*].name",
}
_OBJECT_STORAGE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_object_storage",
    "x-enum-value-path": "$.object_storages[*].id",
    "x-enum-label-path": "$.object_storages[*].label",
}
_VKE_CLUSTER_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_kubernetes_clusters",
    "x-enum-value-path": "$.vke_clusters[*].id",
    "x-enum-label-path": "$.vke_clusters[*].label",
}

_BARE_METAL_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_bare_metals",
    "x-enum-value-path": "$.bare_metals[*].id",
    "x-enum-label-path": "$.bare_metals[*].label",
}
_BLOCK_SNAPSHOT_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_block_snapshots",
    "x-enum-value-path": "$.snapshots[*].id",
    "x-enum-label-path": "$.snapshots[*].description",
}
_STARTUP_SCRIPT_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_startup_scripts",
    "x-enum-value-path": "$.startup_scripts[*].id",
    "x-enum-label-path": "$.startup_scripts[*].name",
}
_ISO_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_isos",
    "x-enum-value-path": "$.isos[*].id",
    "x-enum-label-path": "$.isos[*].filename",
}
_BACKUP_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_backups",
    "x-enum-value-path": "$.backups[*].id",
    "x-enum-label-path": "$.backups[*].description",
}
_INVOICE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_invoices",
    "x-enum-value-path": "$.billing_invoices[*].id",
    "x-enum-label-path": "$.billing_invoices[*].date",
}
_APP_IMAGE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_applications",
    "x-enum-value-path": "$.applications[*].image_id",
    "x-enum-label-path": "$.applications[*].name",
}
_FIREWALL_GROUP_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_firewall_groups",
    "x-enum-value-path": "$.firewall_groups[*].id",
    "x-enum-label-path": "$.firewall_groups[*].description",
}
_FIREWALL_RULE_ID = {
    "type": "integer",
    "x-enum-from": "vultr.list_firewall_rules",
    "x-enum-from-args": {"firewall_group_id": "$param:firewall_group_id"},
    "x-enum-depends-on": ["firewall_group_id"],
    "x-enum-value-path": "$.firewall_rules[*].id",
    "x-enum-label-path": "$.firewall_rules[*].notes",
}
_RESERVED_IP_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_reserved_ips",
    "x-enum-value-path": "$.reserved_ips[*].id",
    "x-enum-label-path": "$.reserved_ips[*].subnet",
}
_VPC_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_vpcs",
    "x-enum-value-path": "$.vpcs[*].id",
    "x-enum-label-path": "$.vpcs[*].description",
}
_LOAD_BALANCER_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_load_balancers",
    "x-enum-value-path": "$.load_balancers[*].id",
    "x-enum-label-path": "$.load_balancers[*].label",
}
_FORWARDING_RULE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_load_balancer_forwarding_rules",
    "x-enum-from-args": {"load_balancer_id": "$param:load_balancer_id"},
    "x-enum-depends-on": ["load_balancer_id"],
    "x-enum-value-path": "$.forwarding_rules[*].id",
    "x-enum-label-path": "$.forwarding_rules[*].frontend_port",
}
_LB_FIREWALL_RULE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_load_balancer_firewall_rules",
    "x-enum-from-args": {"load_balancer_id": "$param:load_balancer_id"},
    "x-enum-depends-on": ["load_balancer_id"],
    "x-enum-value-path": "$.firewall_rules[*].id",
    "x-enum-label-path": "$.firewall_rules[*].source",
}
_NODE_POOL_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_kubernetes_node_pools",
    "x-enum-from-args": {"cluster_id": "$param:cluster_id"},
    "x-enum-depends-on": ["cluster_id"],
    "x-enum-value-path": "$.node_pools[*].id",
    "x-enum-label-path": "$.node_pools[*].label",
}
_POOL_ARGS = {"cluster_id": "$param:cluster_id", "node_pool_id": "$param:node_pool_id"}
_NODE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_kubernetes_nodes",
    "x-enum-from-args": _POOL_ARGS,
    "x-enum-depends-on": ["cluster_id", "node_pool_id"],
    "x-enum-value-path": "$.worker_nodes[*].id",
    "x-enum-label-path": "$.worker_nodes[*].label",
}
_NODE_LABEL_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_kubernetes_node_pool_labels",
    "x-enum-from-args": _POOL_ARGS,
    "x-enum-depends-on": ["cluster_id", "node_pool_id"],
    "x-enum-value-path": "$.labels[*].id",
    "x-enum-label-path": "$.labels[*].key",
}
_NODE_TAINT_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_kubernetes_node_pool_taints",
    "x-enum-from-args": _POOL_ARGS,
    "x-enum-depends-on": ["cluster_id", "node_pool_id"],
    "x-enum-value-path": "$.taints[*].id",
    "x-enum-label-path": "$.taints[*].key",
}
_OBJ_CLUSTER_ID = {
    "type": "integer",
    "x-enum-from": "vultr.list_object_storage_clusters",
    "x-enum-value-path": "$.clusters[*].id",
    "x-enum-label-path": "$.clusters[*].hostname",
}
_OBJ_TIER_ID = {
    "type": "integer",
    "x-enum-from": "vultr.list_object_storage_tiers",
    "x-enum-value-path": "$.tiers[*].id",
    "x-enum-label-path": "$.tiers[*].sales_name",
}
_BUCKET_NAME = {
    "type": "string",
    "x-enum-from": "vultr.list_object_storage_buckets",
    "x-enum-from-args": {"object_storage_id": "$param:object_storage_id"},
    "x-enum-depends-on": ["object_storage_id"],
    "x-enum-value-path": "$.buckets[*].name",
    "x-enum-label-path": "$.buckets[*].name",
}

_DATABASE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_databases",
    "x-enum-value-path": "$.databases[*].id",
    "x-enum-label-path": "$.databases[*].label",
}
_DB_PLAN_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_database_plans",
    "x-enum-value-path": "$.plans[*].id",
    "x-enum-label-path": "$.plans[*].id",
}
_DB_ARGS = {"database_id": "$param:database_id"}
_DB_USERNAME = {
    "type": "string",
    "x-enum-from": "vultr.list_database_users",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.users[*].username",
    "x-enum-label-path": "$.users[*].username",
}
_DB_NAME = {
    "type": "string",
    "x-enum-from": "vultr.list_database_dbs",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.dbs[*].name",
    "x-enum-label-path": "$.dbs[*].name",
}
_DB_TOPIC_NAME = {
    "type": "string",
    "x-enum-from": "vultr.list_database_topics",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.topics[*].name",
    "x-enum-label-path": "$.topics[*].name",
}
_DB_QUOTA_CLIENT = {
    "type": "string",
    "x-enum-from": "vultr.list_database_quotas",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.quotas[*].client_id",
    "x-enum-label-path": "$.quotas[*].client_id",
}
_DB_QUOTA_USER = {
    "type": "string",
    "x-enum-from": "vultr.list_database_quotas",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.quotas[*].user",
    "x-enum-label-path": "$.quotas[*].user",
}
_DB_CONNECTOR_CLASS = {
    "type": "string",
    "x-enum-from": "vultr.list_database_available_connectors",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.available_connectors[*].class",
    "x-enum-label-path": "$.available_connectors[*].title",
}
_DB_CONNECTOR_NAME = {
    "type": "string",
    "x-enum-from": "vultr.list_database_connectors",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.connectors[*].name",
    "x-enum-label-path": "$.connectors[*].name",
}
_DB_POOL_NAME = {
    "type": "string",
    "x-enum-from": "vultr.list_database_connection_pools",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.connection_pools[*].name",
    "x-enum-label-path": "$.connection_pools[*].name",
}
_DB_VERSION = {
    "type": "string",
    "x-enum-from": "vultr.list_database_versions",
    "x-enum-from-args": _DB_ARGS,
    "x-enum-depends-on": ["database_id"],
    "x-enum-value-path": "$.available_versions[*]",
    "x-enum-label-path": "$.available_versions[*]",
}

_NAT_GATEWAY_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_vpc_nat_gateways",
    "x-enum-from-args": {"vpc_id": "$param:vpc_id"},
    "x-enum-depends-on": ["vpc_id"],
    "x-enum-value-path": "$.nat_gateways[*].id",
    "x-enum-label-path": "$.nat_gateways[*].label",
}
_NAT_ARGS = {"vpc_id": "$param:vpc_id", "nat_gateway_id": "$param:nat_gateway_id"}
_NAT_FIREWALL_RULE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_nat_gateway_firewall_rules",
    "x-enum-from-args": _NAT_ARGS,
    "x-enum-depends-on": ["vpc_id", "nat_gateway_id"],
    "x-enum-value-path": "$.firewall_rules[*].id",
    "x-enum-label-path": "$.firewall_rules[*].subnet",
}
_NAT_PFR_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_nat_gateway_port_forwarding_rules",
    "x-enum-from-args": _NAT_ARGS,
    "x-enum-depends-on": ["vpc_id", "nat_gateway_id"],
    "x-enum-value-path": "$.port_forwarding_rules[*].id",
    "x-enum-label-path": "$.port_forwarding_rules[*].name",
}

_PULL_ZONE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_cdn_pull_zones",
    "x-enum-value-path": "$.pull_zones[*].id",
    "x-enum-label-path": "$.pull_zones[*].label",
}
_PUSH_ZONE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_cdn_push_zones",
    "x-enum-value-path": "$.push_zones[*].id",
    "x-enum-label-path": "$.push_zones[*].label",
}
_PUSH_ZONE_FILE = {
    "type": "string",
    "x-enum-from": "vultr.list_cdn_push_zone_files",
    "x-enum-from-args": {"push_zone_id": "$param:push_zone_id"},
    "x-enum-depends-on": ["push_zone_id"],
    "x-enum-value-path": "$.files[*].name",
    "x-enum-label-path": "$.files[*].name",
}

_REGISTRY_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_registries",
    "x-enum-value-path": "$.registries[*].id",
    "x-enum-label-path": "$.registries[*].name",
}
_VCR_ARGS = {"registry_id": "$param:registry_id"}
_REGISTRY_IMAGE = {
    "type": "string",
    "x-enum-from": "vultr.list_registry_repositories",
    "x-enum-from-args": _VCR_ARGS,
    "x-enum-depends-on": ["registry_id"],
    "x-enum-value-path": "$.repositories[*].image",
    "x-enum-label-path": "$.repositories[*].name",
}
_REGISTRY_ARTIFACT = {
    "type": "string",
    "x-enum-from": "vultr.list_registry_artifacts",
    "x-enum-from-args": {
        "registry_id": "$param:registry_id",
        "image_name": "$param:image_name",
    },
    "x-enum-depends-on": ["registry_id", "image_name"],
    "x-enum-value-path": "$.artifacts[*].digest",
    "x-enum-label-path": "$.artifacts[*].digest",
}
_REGISTRY_REPLICATION = {
    "type": "string",
    "x-enum-from": "vultr.list_registry_replications",
    "x-enum-from-args": _VCR_ARGS,
    "x-enum-depends-on": ["registry_id"],
    "x-enum-value-path": "$.replications[*].region",
    "x-enum-label-path": "$.replications[*].region",
}
_REGISTRY_RULE_ID = {
    "type": "integer",
    "x-enum-from": "vultr.list_registry_retention_rules",
    "x-enum-from-args": _VCR_ARGS,
    "x-enum-depends-on": ["registry_id"],
    "x-enum-value-path": "$.retention_rules[*].id",
    "x-enum-label-path": "$.retention_rules[*].template",
}
_REGISTRY_ROBOT = {
    "type": "string",
    "x-enum-from": "vultr.list_registry_robots",
    "x-enum-from-args": _VCR_ARGS,
    "x-enum-depends-on": ["registry_id"],
    "x-enum-value-path": "$.robots[*].name",
    "x-enum-label-path": "$.robots[*].name",
}
_REGISTRY_REGION = {
    "type": "string",
    "x-enum-from": "vultr.list_registry_regions",
    "x-enum-value-path": "$.regions[*].name",
    "x-enum-label-path": "$.regions[*].name",
}

_VFS_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_vfs",
    "x-enum-value-path": "$.vfs[*].id",
    "x-enum-label-path": "$.vfs[*].label",
}
_VFS_TARGET_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_vfs_attachments",
    "x-enum-from-args": {"vfs_id": "$param:vfs_id"},
    "x-enum-depends-on": ["vfs_id"],
    "x-enum-value-path": "$.attachments[*].target_id",
    "x-enum-label-path": "$.attachments[*].target_id",
}

_INFERENCE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_inference",
    "x-enum-value-path": "$.subscriptions[*].id",
    "x-enum-label-path": "$.subscriptions[*].label",
}

_USER_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_users",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].email",
}

_ORGANIZATION_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_organizations",
    "x-enum-value-path": "$.orgs[*].id",
    "x-enum-label-path": "$.orgs[*].name",
}
_SUSPENDED_USER_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_organization_suspended_users",
    "x-enum-from-args": {"organization_id": "$param:organization_id"},
    "x-enum-depends-on": ["organization_id"],
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].email",
}
_INVITATION_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_invitations",
    "x-enum-value-path": "$.invites[*].id",
    "x-enum-label-path": "$.invites[*].email_invited",
}
_GROUP_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_groups",
    "x-enum-value-path": "$.groups[*].id",
    "x-enum-label-path": "$.groups[*].display_name",
}
_ROLE_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_roles",
    "x-enum-value-path": "$.roles[*].id",
    "x-enum-label-path": "$.roles[*].name",
}
_POLICY_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_policies",
    "x-enum-value-path": "$.policies[*].id",
    "x-enum-label-path": "$.policies[*].name",
}
_ROLE_TRUST_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_role_trusts",
    "x-enum-value-path": "$.role_trusts[*].id",
    "x-enum-label-path": "$.role_trusts[*].role_name",
}

_OIDC_PROVIDER_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_oidc_providers",
    "x-enum-value-path": "$.providers[*].id",
    "x-enum-label-path": "$.providers[*].name",
}
_OIDC_ISSUER_ID = {
    "type": "string",
    "x-enum-from": "vultr.list_oidc_issuers",
    "x-enum-value-path": "$.issuers[*].id",
    "x-enum-label-path": "$.issuers[*].uri",
}


CAPABILITIES = [
    {
        "capability_id": "vultr.get_account",
        "provider": "vultr",
        "description": "Account info (balance, email, plan).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_instances",
        "provider": "vultr",
        "description": "List cloud compute instances with cursor pagination.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                    "description": "Page size, 1 to 500.",
                },
                "cursor": {
                    "type": "string",
                    "description": "Opaque cursor from meta.links.next of the prior page.",
                },
                "label": {
                    "type": "string",
                    "description": "Filter by instance label.",
                },
                "main_ip": {
                    "type": "string",
                    "description": "Filter by main IPv4 address.",
                },
                "region": {
                    "type": "string",
                    "description": "Filter by region id (e.g. ewr, lax).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.get_instance",
        "provider": "vultr",
        "description": "Fetch one instance by id.",
        "parameter_schema": {
            "type": "object",
            "required": ["instance_id"],
            "properties": {"instance_id": _INSTANCE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.create_instance",
        "provider": "vultr",
        "description": "Provision a new cloud compute instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["region", "plan"],
            "properties": {
                "region": _REGION_ID,
                "plan": _PLAN_ID,
                "os_id": _OS_ID,
                "iso_id": {
                    "type": "string",
                    "description": "Custom ISO id to boot from.",
                },
                "snapshot_id": _SNAPSHOT_ID,
                "app_id": {
                    "type": "integer",
                    "description": "Marketplace app id to deploy.",
                },
                "image_id": {
                    "type": "string",
                    "description": "Marketplace image id (alternative to app_id).",
                },
                "label": {
                    "type": "string",
                    "description": "Human-readable instance label.",
                },
                "hostname": {
                    "type": "string",
                    "description": "Initial OS hostname.",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Free-form tags applied to the instance.",
                },
                "sshkey_id": {
                    "type": "array",
                    "items": _SSH_KEY_ID,
                    "description": "SSH key ids to install for root access.",
                },
                "user_data": {
                    "type": "string",
                    "description": "Base64-encoded cloud-init user data.",
                },
                "backups": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Automated backups add cost when enabled.",
                },
                "ddos_protection": {
                    "type": "boolean",
                    "default": False,
                    "description": "DDoS protection add-on. Adds cost when true.",
                },
                "enable_ipv6": {
                    "type": "boolean",
                    "default": False,
                    "description": "Provision an IPv6 address on the instance.",
                },
                "firewall_group_id": {
                    "type": "string",
                    "description": "Attach to an existing firewall group.",
                },
                "vpc2_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "VPC2 network ids to attach.",
                },
                "reserved_ipv4": {
                    "type": "string",
                    "description": "Assign a pre-allocated reserved IPv4 address.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.delete_instance",
        "provider": "vultr",
        "description": "Permanently delete an instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["instance_id"],
            "properties": {"instance_id": _INSTANCE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.start_instance",
        "provider": "vultr",
        "description": "Power on a stopped instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["instance_id"],
            "properties": {"instance_id": _INSTANCE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.halt_instance",
        "provider": "vultr",
        "description": "Hard stop a running instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["instance_id"],
            "properties": {"instance_id": _INSTANCE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.reboot_instance",
        "provider": "vultr",
        "description": "Reboot a running instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["instance_id"],
            "properties": {"instance_id": _INSTANCE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.reinstall_instance",
        "provider": "vultr",
        "description": "Reinstall the instance OS. All data on the instance is wiped.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["instance_id"],
            "properties": {
                "instance_id": _INSTANCE_ID,
                "hostname": {
                    "type": "string",
                    "description": "Optional new hostname after reinstall.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.resize_instance",
        "provider": "vultr",
        "description": "Move an instance to a different plan. May cause a reboot.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["instance_id", "plan"],
            "properties": {"instance_id": _INSTANCE_ID, "plan": _PLAN_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_regions",
        "provider": "vultr",
        "description": "List Vultr regions and their city codes.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_plans",
        "provider": "vultr",
        "description": "List compute plans, optionally filtered by family.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["vc2", "vhf", "voc", "vbm", "vcg"],
                    "description": "Plan family filter (vc2, vhf, voc, vbm, vcg).",
                },
                "os": {
                    "type": "string",
                    "enum": ["windows"],
                    "description": "Set to windows to restrict to Windows-licensed plans.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_os",
        "provider": "vultr",
        "description": "List OS images available for new instances.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_snapshots",
        "provider": "vultr",
        "description": "List instance snapshots, optionally filtered by description.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "description": "Filter snapshots by description substring.",
                }
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.create_snapshot",
        "provider": "vultr",
        "description": "Create a snapshot of an instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["instance_id"],
            "properties": {
                "instance_id": _INSTANCE_ID,
                "description": {
                    "type": "string",
                    "description": "Optional snapshot description.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.delete_snapshot",
        "provider": "vultr",
        "description": "Delete a snapshot permanently.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["snapshot_id"],
            "properties": {"snapshot_id": _SNAPSHOT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_ssh_keys",
        "provider": "vultr",
        "description": "List SSH public keys registered on the account.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.create_ssh_key",
        "provider": "vultr",
        "description": "Upload an SSH public key for use on new instances.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "ssh_key"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Human-readable key label.",
                },
                "ssh_key": {
                    "type": "string",
                    "description": "OpenSSH public key contents (e.g. ssh-ed25519 AAAA...).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.delete_ssh_key",
        "provider": "vultr",
        "description": "Delete an SSH key from the account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["ssh_key_id"],
            "properties": {"ssh_key_id": _SSH_KEY_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_blocks",
        "provider": "vultr",
        "description": "List block-storage volumes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                    "description": "Page size, 1 to 500.",
                },
                "cursor": {
                    "type": "string",
                    "description": "Opaque cursor from the prior page.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.create_block",
        "provider": "vultr",
        "description": "Create a block-storage volume.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["region", "size_gb"],
            "properties": {
                "region": _REGION_ID,
                "size_gb": {
                    "type": "integer",
                    "minimum": 10,
                    "maximum": 40000,
                    "description": "Volume size in GB, 10 to 40000.",
                },
                "label": {
                    "type": "string",
                    "description": "Human-readable volume label.",
                },
                "block_type": {
                    "type": "string",
                    "enum": ["high_perf", "storage_opt"],
                    "default": "high_perf",
                    "description": "high_perf for NVMe, storage_opt for HDD.",
                },
                "snapshot_id": {
                    **_BLOCK_SNAPSHOT_ID,
                    "description": "Block snapshot id from list_block_snapshots to restore.",
                },
                "os_id": {
                    **_OS_ID,
                    "description": "OS id from list_os to make a bootable volume.",
                },
                "bootable": {
                    "type": "boolean",
                    "description": "Create the volume as a bootable disk.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.attach_block",
        "provider": "vultr",
        "description": "Attach a block-storage volume to an instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["block_id", "instance_id"],
            "properties": {
                "block_id": _BLOCK_ID,
                "instance_id": _INSTANCE_ID,
                "live": {
                    "type": "boolean",
                    "default": True,
                    "description": "Hot-attach without rebooting the instance.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.detach_block",
        "provider": "vultr",
        "description": "Detach a block-storage volume from its instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["block_id"],
            "properties": {
                "block_id": _BLOCK_ID,
                "live": {
                    "type": "boolean",
                    "default": True,
                    "description": "Hot-detach without rebooting the instance.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_dns_domains",
        "provider": "vultr",
        "description": "List DNS domains managed by Vultr DNS.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.create_dns_domain",
        "provider": "vultr",
        "description": "Add a domain to Vultr DNS.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["domain"],
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Apex domain to register (e.g. example.com).",
                },
                "ip": {
                    "type": "string",
                    "description": "Optional A record value created at the apex.",
                },
                "dns_sec": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Enable DNSSEC for the new domain.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_dns_records",
        "provider": "vultr",
        "description": "List DNS records for a domain.",
        "parameter_schema": {
            "type": "object",
            "required": ["domain"],
            "properties": {"domain": _DOMAIN_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.create_dns_record",
        "provider": "vultr",
        "description": "Create a DNS record on a domain.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["domain", "name", "type", "data"],
            "properties": {
                "domain": _DOMAIN_ID,
                "name": {
                    "type": "string",
                    "description": "Subdomain only; empty string for the apex.",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "A",
                        "AAAA",
                        "CNAME",
                        "NS",
                        "MX",
                        "SRV",
                        "TXT",
                        "CAA",
                        "SSHFP",
                    ],
                    "description": "DNS record type.",
                },
                "data": {
                    "type": "string",
                    "description": "Record value (IP, hostname, text, etc.).",
                },
                "ttl": {
                    "type": "integer",
                    "minimum": 60,
                    "default": 300,
                    "description": "Time-to-live in seconds.",
                },
                "priority": {
                    "type": "integer",
                    "description": "Priority for MX and SRV records.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.update_dns_record",
        "provider": "vultr",
        "description": "Update fields on an existing DNS record.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["domain", "record_id"],
            "properties": {
                "domain": _DOMAIN_ID,
                "record_id": _DNS_RECORD_ID,
                "name": {
                    "type": "string",
                    "description": "New subdomain value.",
                },
                "data": {
                    "type": "string",
                    "description": "New record value.",
                },
                "ttl": {
                    "type": "integer",
                    "description": "New TTL in seconds.",
                },
                "priority": {
                    "type": "integer",
                    "description": "New priority for MX or SRV.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.delete_dns_record",
        "provider": "vultr",
        "description": "Delete a DNS record from a domain.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["domain", "record_id"],
            "properties": {
                "domain": _DOMAIN_ID,
                "record_id": _DNS_RECORD_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_object_storage",
        "provider": "vultr",
        "description": "List object-storage subscriptions. S3 keys are redacted.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.get_object_storage",
        "provider": "vultr",
        "description": "Fetch one object-storage subscription. S3 keys are redacted.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {"id": _OBJECT_STORAGE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.list_kubernetes_clusters",
        "provider": "vultr",
        "description": "List Vultr Kubernetes Engine (VKE) clusters.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.create_kubernetes_cluster",
        "provider": "vultr",
        "description": "Create a Vultr Kubernetes Engine (VKE) cluster.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["region", "version", "node_pools"],
            "properties": {
                "label": {
                    "type": "string",
                    "description": "Human-readable cluster label.",
                },
                "region": _REGION_ID,
                "version": {
                    "type": "string",
                    "description": "Kubernetes version, e.g. v1.30.0+1.",
                },
                "ha_controlplanes": {
                    "type": "boolean",
                    "default": False,
                    "description": "Provision multiple controlplanes for HA. Adds cost.",
                },
                "enable_firewall": {
                    "type": "boolean",
                    "default": False,
                    "description": "Provision a managed firewall for the cluster.",
                },
                "node_pools": {
                    "type": "array",
                    "description": "Initial node pools for the cluster.",
                    "items": {
                        "type": "object",
                        "required": ["node_quantity", "plan", "label"],
                        "properties": {
                            "node_quantity": {
                                "type": "integer",
                                "minimum": 1,
                            },
                            "plan": {"type": "string"},
                            "label": {"type": "string"},
                            "tag": {"type": "string"},
                            "auto_scaler": {"type": "boolean"},
                            "min_nodes": {"type": "integer"},
                            "max_nodes": {"type": "integer"},
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vultr.delete_kubernetes_cluster",
        "provider": "vultr",
        "description": "Delete a VKE cluster, optionally including linked resources.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["cluster_id"],
            "properties": {
                "cluster_id": _VKE_CLUSTER_ID,
                "delete_linked_resources": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also delete instances, load balancers, and block storage tied to the cluster.",
                },
            },
        },
        "required_scopes": [],
    },
]


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _bool(description: str, **extra) -> dict:
    return {"type": "boolean", "description": description, **extra}


def _strs(description: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": description}


def _obj(description: str) -> dict:
    return {"type": "object", "description": description}


def _objs(description: str) -> dict:
    return {"type": "array", "items": {"type": "object"}, "description": description}


def _cap(
    capability_id: str,
    description: str,
    properties: dict = None,
    required: tuple = (),
    destructive: bool = False,
) -> dict:
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "vultr",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _ref(enum: dict, description: str) -> dict:
    return {**enum, "description": description}


_PAGING = {
    "per_page": _int("Page size, 1 to 500.", minimum=1, maximum=500),
    "cursor": _str("Opaque cursor from meta.links.next of the prior page."),
}
_INST = {"instance_id": _INSTANCE_ID}
_BM = {"baremetal_id": _BARE_METAL_ID}
_FW = {"firewall_group_id": _FIREWALL_GROUP_ID}
_LB = {"load_balancer_id": _LOAD_BALANCER_ID}
_VKE = {"cluster_id": _VKE_CLUSTER_ID}
_POOL = {"cluster_id": _VKE_CLUSTER_ID, "node_pool_id": _NODE_POOL_ID}
_OBJ = {"object_storage_id": _OBJECT_STORAGE_ID}
_DOMAIN = {"domain": _DOMAIN_ID}
_INSTANCE_IDS = {
    "instance_ids": {
        "type": "array",
        "items": _INSTANCE_ID,
        "description": "Instance ids from list_instances.",
    }
}
_BARE_METAL_IDS = {
    "baremetal_ids": {
        "type": "array",
        "items": _BARE_METAL_ID,
        "description": "Bare metal server ids from list_bare_metals.",
    }
}
_UPGRADE_TYPE = _str(
    "Limit to one upgrade kind.", enum=["all", "applications", "os", "plans"]
)
_USER_SCHEME = _str("Linux login user: root or limited.", enum=["root", "limited"])
_LB_FIELDS = {
    "label": _str("Human-readable load balancer label."),
    "instances": {
        "type": "array",
        "items": _INSTANCE_ID,
        "description": "Instance ids from list_instances to balance across.",
    },
    "nodes": _int("Number of load balancer nodes, an odd number from 1 to 99."),
    "health_check": _obj(
        "Health check object: protocol, port, path, check_interval and thresholds."
    ),
    "sticky_session": _obj("Sticky session object with a cookie_name field."),
    "forwarding_rules": _objs(
        "Rules with frontend_protocol, frontend_port, backend_protocol, backend_port."
    ),
    "ssl": _obj("Custom certificate object: certificate, private_key and chain."),
    "auto_ssl": _obj("Auto SSL object with domain_zone and domain_sub."),
    "ssl_redirect": _bool("Redirect HTTP traffic to HTTPS."),
    "http2": _bool("Enable HTTP/2."),
    "http3": _bool("Enable HTTP/3."),
    "proxy_protocol": _bool("Enable PROXY protocol to backends."),
    "balancing_algorithm": _str(
        "Balancing algorithm.", enum=["roundrobin", "leastconn"]
    ),
    "firewall_rules": _objs("Firewall rules with port, ip_type and source."),
    "timeout": _int("Connection idle timeout in seconds."),
    "vpc": _ref(_VPC_ID, "VPC id from list_vpcs to balance over private network."),
    "global_regions": _objs("Extra regions as objects with region_id and vpc_id."),
}
_NODE_POOL_FIELDS = {
    "node_quantity": _int("Number of nodes in the pool.", minimum=1),
    "tag": _str("Tag applied to the pool's nodes."),
    "min_nodes": _int("Autoscaler minimum node count."),
    "max_nodes": _int("Autoscaler maximum node count."),
    "auto_scaler": _bool("Enable the cluster autoscaler for this pool."),
    "labels": _obj("Kubernetes node labels as a key to value map."),
    "taints": _objs("Kubernetes taints as objects with key, value and effect."),
    "user_data": _str("Base64-encoded user data for the pool's nodes."),
}


CAPABILITIES += [
    # ---- account, billing, catalog ----------------------------------------
    _cap(
        "vultr.get_account_bandwidth",
        "Account bandwidth usage for the previous, current and projected month.",
    ),
    _cap(
        "vultr.list_billing_history",
        "List billing history entries (charges and payments).",
        _PAGING,
    ),
    _cap("vultr.list_invoices", "List billing invoices.", _PAGING),
    _cap(
        "vultr.get_invoice",
        "Fetch one billing invoice.",
        {"invoice_id": _INVOICE_ID},
        ("invoice_id",),
    ),
    _cap(
        "vultr.list_invoice_items",
        "List line items on a billing invoice.",
        {"invoice_id": _INVOICE_ID, **_PAGING},
        ("invoice_id",),
    ),
    _cap(
        "vultr.list_pending_charges",
        "List charges accrued since the last invoice.",
    ),
    _cap(
        "vultr.list_applications",
        "List one-click and marketplace applications.",
        {
            "type": _str(
                "Application family filter.", enum=["all", "marketplace", "one-click"]
            ),
            **_PAGING,
        },
    ),
    _cap(
        "vultr.list_marketplace_app_variables",
        "List the user-supplied variables a marketplace app needs at deploy.",
        {
            "image_id": _ref(
                _APP_IMAGE_ID, "Marketplace image_id from list_applications."
            )
        },
        ("image_id",),
    ),
    _cap(
        "vultr.get_region_availability",
        "List plan ids currently available in a region.",
        {
            "region_id": _REGION_ID,
            "type": _str(
                "Plan family filter.",
                enum=[
                    "all",
                    "vc2",
                    "vdc",
                    "vhf",
                    "vhp",
                    "voc",
                    "voc-g",
                    "voc-c",
                    "voc-m",
                    "voc-s",
                    "vcg",
                    "vbm",
                ],
            ),
        },
        ("region_id",),
    ),
    _cap("vultr.list_bare_metal_plans", "List bare metal plans.", _PAGING),
    _cap("vultr.list_public_isos", "List the public ISO library.", _PAGING),
    _cap(
        "vultr.list_backups",
        "List automatic instance backups.",
        {"instance_id": _INSTANCE_ID, **_PAGING},
    ),
    _cap(
        "vultr.get_backup",
        "Fetch one backup.",
        {"backup_id": _BACKUP_ID},
        ("backup_id",),
    ),
    _cap(
        "vultr.list_kubernetes_versions",
        "List Kubernetes versions supported for new VKE clusters.",
    ),
    _cap("vultr.list_subaccounts", "List subaccounts of this account.", _PAGING),
    _cap(
        "vultr.create_subaccount",
        "Create a subaccount under this account.",
        {
            "email": _str("Email address that owns the new subaccount."),
            "subaccount_name": _str("Display name for the subaccount."),
            "subaccount_id": _str("Your own reference id for the subaccount."),
        },
        ("email",),
        destructive=True,
    ),
    _cap(
        "vultr.list_logs",
        "List account audit logs in a time window.",
        {
            "start_time": _str("Window start as an ISO 8601 timestamp."),
            "end_time": _str("Window end as an ISO 8601 timestamp."),
            "log_level": _str(
                "Minimum log level.",
                enum=["all", "info", "debug", "warning", "error", "critical"],
            ),
            "resource_type": _str("Resource type filter, such as instances."),
            "resource_id": _str("Resource id filter from the matching list call."),
        },
        ("start_time", "end_time"),
    ),
    # ---- instances --------------------------------------------------------
    _cap(
        "vultr.update_instance",
        "Update instance settings. Changing os_id or app_id reinstalls it.",
        {
            **_INST,
            "label": _str("New instance label."),
            "tags": _strs("Replacement list of tags."),
            "os_id": _ref(_OS_ID, "New OS id from list_os. Wipes the instance."),
            "app_id": _int("New one-click app id from list_applications. Wipes data."),
            "image_id": _str("New marketplace image_id from list_applications."),
            "enable_ipv6": _bool("Add an IPv6 address."),
            "attach_vpc": {
                "type": "array",
                "items": _VPC_ID,
                "description": "VPC ids from list_vpcs to attach.",
            },
            "detach_vpc": {
                "type": "array",
                "items": _VPC_ID,
                "description": "VPC ids from list_vpcs to detach.",
            },
            "backups": _str(
                "Automatic backups add cost.", enum=["enabled", "disabled"]
            ),
            "ddos_protection": _bool("DDoS protection add-on. Adds cost when true."),
            "user_data": _str("Base64-encoded cloud-init user data."),
            "firewall_group_id": _ref(
                _FIREWALL_GROUP_ID, "Firewall group id from list_firewall_groups."
            ),
            "user_scheme": _USER_SCHEME,
        },
        ("instance_id",),
        destructive=True,
    ),
    _cap(
        "vultr.start_instances",
        "Power on several instances at once.",
        _INSTANCE_IDS,
        ("instance_ids",),
        destructive=True,
    ),
    _cap(
        "vultr.halt_instances",
        "Hard stop several instances at once.",
        _INSTANCE_IDS,
        ("instance_ids",),
        destructive=True,
    ),
    _cap(
        "vultr.reboot_instances",
        "Reboot several instances at once.",
        _INSTANCE_IDS,
        ("instance_ids",),
        destructive=True,
    ),
    _cap(
        "vultr.restore_instance",
        "Restore an instance from a backup or snapshot. Current data is replaced.",
        {
            **_INST,
            "backup_id": _ref(_BACKUP_ID, "Backup id from list_backups."),
            "snapshot_id": _ref(_SNAPSHOT_ID, "Snapshot id from list_snapshots."),
        },
        ("instance_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_instance_bandwidth",
        "Daily bandwidth usage for an instance.",
        _INST,
        ("instance_id",),
    ),
    _cap(
        "vultr.list_instance_neighbors",
        "List instances on the same physical host.",
        _INST,
        ("instance_id",),
    ),
    _cap(
        "vultr.list_instance_vpcs",
        "List VPCs attached to an instance.",
        {**_INST, **_PAGING},
        ("instance_id",),
    ),
    _cap(
        "vultr.attach_instance_vpc",
        "Attach a VPC to an instance.",
        {**_INST, "vpc_id": _VPC_ID},
        ("instance_id", "vpc_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_instance_vpc",
        "Detach a VPC from an instance.",
        {**_INST, "vpc_id": _VPC_ID},
        ("instance_id", "vpc_id"),
        destructive=True,
    ),
    _cap(
        "vultr.get_instance_iso_status",
        "Show the ISO mounted on an instance, if any.",
        _INST,
        ("instance_id",),
    ),
    _cap(
        "vultr.attach_instance_iso",
        "Mount an ISO on an instance. The instance reboots.",
        {
            **_INST,
            "iso_id": _ref(_ISO_ID, "ISO id from list_isos or list_public_isos."),
        },
        ("instance_id", "iso_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_instance_iso",
        "Unmount the ISO from an instance. The instance reboots.",
        _INST,
        ("instance_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_instance_backup_schedule",
        "Show the automatic backup schedule of an instance.",
        _INST,
        ("instance_id",),
    ),
    _cap(
        "vultr.set_instance_backup_schedule",
        "Set the automatic backup schedule of an instance.",
        {
            **_INST,
            "type": _str(
                "Schedule cadence.",
                enum=["daily", "weekly", "monthly", "daily_alt_even", "daily_alt_odd"],
            ),
            "hour": _int("UTC hour to run the backup, 0 to 23.", minimum=0, maximum=23),
            "dow": _int("Day of week for weekly backups, 1 Sunday to 7 Saturday."),
            "dom": _int("Day of month for monthly backups, 1 to 28."),
        },
        ("instance_id", "type"),
        destructive=True,
    ),
    _cap(
        "vultr.list_instance_ipv4",
        "List IPv4 addresses on an instance.",
        {
            **_INST,
            "public_network": _bool("Only list public network addresses."),
            **_PAGING,
        },
        ("instance_id",),
    ),
    _cap(
        "vultr.create_instance_ipv4",
        "Add an extra IPv4 address to an instance. Adds cost.",
        {**_INST, "reboot": _bool("Reboot the instance to apply the new address.")},
        ("instance_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_instance_ipv4",
        "Remove an IPv4 address from an instance.",
        {**_INST, "ipv4": _str("IPv4 address from list_instance_ipv4.")},
        ("instance_id", "ipv4"),
        destructive=True,
    ),
    _cap(
        "vultr.list_instance_ipv6",
        "List IPv6 addresses on an instance.",
        {**_INST, **_PAGING},
        ("instance_id",),
    ),
    _cap(
        "vultr.list_instance_reverse_ipv6",
        "List IPv6 reverse DNS entries on an instance.",
        _INST,
        ("instance_id",),
    ),
    _cap(
        "vultr.create_instance_reverse_ipv6",
        "Set reverse DNS for an IPv6 address on an instance.",
        {
            **_INST,
            "ip": _str("IPv6 address from list_instance_ipv6."),
            "reverse": _str("Hostname the address resolves back to."),
        },
        ("instance_id", "ip", "reverse"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_instance_reverse_ipv6",
        "Remove reverse DNS for an IPv6 address on an instance.",
        {**_INST, "ipv6": _str("IPv6 address from list_instance_reverse_ipv6.")},
        ("instance_id", "ipv6"),
        destructive=True,
    ),
    _cap(
        "vultr.create_instance_reverse_ipv4",
        "Set reverse DNS for an IPv4 address on an instance.",
        {
            **_INST,
            "ip": _str("IPv4 address from list_instance_ipv4."),
            "reverse": _str("Hostname the address resolves back to."),
        },
        ("instance_id", "ip", "reverse"),
        destructive=True,
    ),
    _cap(
        "vultr.set_instance_default_reverse_ipv4",
        "Reset reverse DNS for an IPv4 address to the Vultr default.",
        {**_INST, "ip": _str("IPv4 address from list_instance_ipv4.")},
        ("instance_id", "ip"),
        destructive=True,
    ),
    _cap(
        "vultr.get_instance_user_data",
        "Fetch the base64 cloud-init user data of an instance.",
        _INST,
        ("instance_id",),
    ),
    _cap(
        "vultr.list_instance_upgrades",
        "List plan, OS and app upgrades available to an instance.",
        {**_INST, "type": _UPGRADE_TYPE},
        ("instance_id",),
    ),
    # ---- bare metal -------------------------------------------------------
    _cap("vultr.list_bare_metals", "List bare metal servers.", _PAGING),
    _cap(
        "vultr.get_bare_metal",
        "Fetch one bare metal server.",
        _BM,
        ("baremetal_id",),
    ),
    _cap(
        "vultr.create_bare_metal",
        "Provision a bare metal server. Adds cost.",
        {
            "region": _REGION_ID,
            "plan": _ref(
                {
                    "type": "string",
                    "x-enum-from": "vultr.list_bare_metal_plans",
                    "x-enum-value-path": "$.plans_metal[*].id",
                    "x-enum-label-path": "$.plans_metal[*].id",
                },
                "Bare metal plan id from list_bare_metal_plans.",
            ),
            "os_id": _OS_ID,
            "script_id": _ref(
                _STARTUP_SCRIPT_ID, "Startup script id from list_startup_scripts."
            ),
            "snapshot_id": _SNAPSHOT_ID,
            "enable_ipv6": _bool("Provision an IPv6 address."),
            "label": _str("Human-readable server label."),
            "sshkey_id": {
                "type": "array",
                "items": _SSH_KEY_ID,
                "description": "SSH key ids from list_ssh_keys to install.",
            },
            "app_id": _int("One-click app id from list_applications."),
            "image_id": _str("Marketplace image_id from list_applications."),
            "user_data": _str("Base64-encoded cloud-init user data."),
            "activation_email": _bool("Email the server details when it is ready."),
            "hostname": _str("Initial OS hostname."),
            "mdisk_mode": _str(
                "Disk layout for multi-disk plans.",
                enum=["raid1", "jbod", "none"],
            ),
            "reserved_ipv4": _str("Reserved IPv4 id from list_reserved_ips to assign."),
            "persistent_pxe": _bool("Keep booting from the iPXE chain URL."),
            "ipxe_chain_url": _str("URL of an iPXE script to boot from."),
            "tags": _strs("Free-form tags applied to the server."),
            "user_scheme": _USER_SCHEME,
            "app_variables": _obj("Marketplace app variables as a name to value map."),
        },
        ("region", "plan"),
        destructive=True,
    ),
    _cap(
        "vultr.update_bare_metal",
        "Update a bare metal server. Changing os_id or app_id reinstalls it.",
        {
            **_BM,
            "os_id": _ref(_OS_ID, "New OS id from list_os. Wipes the server."),
            "enable_ipv6": _bool("Add an IPv6 address."),
            "label": _str("New server label."),
            "app_id": _int("New one-click app id from list_applications. Wipes data."),
            "image_id": _str("New marketplace image_id from list_applications."),
            "user_data": _str("Base64-encoded cloud-init user data."),
            "ipxe_chain_url": _str("URL of an iPXE script to boot from."),
            "mdisk_mode": _str(
                "Disk layout for multi-disk plans.", enum=["raid1", "jbod", "none"]
            ),
            "tags": _strs("Replacement list of tags."),
            "user_scheme": _USER_SCHEME,
        },
        ("baremetal_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_bare_metal",
        "Permanently delete a bare metal server.",
        _BM,
        ("baremetal_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_bare_metal_bandwidth",
        "Daily bandwidth usage for a bare metal server.",
        _BM,
        ("baremetal_id",),
    ),
    _cap(
        "vultr.get_bare_metal_user_data",
        "Fetch the base64 cloud-init user data of a bare metal server.",
        _BM,
        ("baremetal_id",),
    ),
    _cap(
        "vultr.list_bare_metal_ipv4",
        "List IPv4 addresses on a bare metal server.",
        {**_BM, **_PAGING},
        ("baremetal_id",),
    ),
    _cap(
        "vultr.list_bare_metal_ipv6",
        "List IPv6 addresses on a bare metal server.",
        {**_BM, **_PAGING},
        ("baremetal_id",),
    ),
    _cap(
        "vultr.start_bare_metal",
        "Power on a bare metal server.",
        _BM,
        ("baremetal_id",),
        destructive=True,
    ),
    _cap(
        "vultr.halt_bare_metal",
        "Hard stop a bare metal server.",
        _BM,
        ("baremetal_id",),
        destructive=True,
    ),
    _cap(
        "vultr.reboot_bare_metal",
        "Reboot a bare metal server.",
        _BM,
        ("baremetal_id",),
        destructive=True,
    ),
    _cap(
        "vultr.reinstall_bare_metal",
        "Reinstall a bare metal server OS. All data is wiped.",
        {**_BM, "hostname": _str("Optional new hostname after reinstall.")},
        ("baremetal_id",),
        destructive=True,
    ),
    _cap(
        "vultr.start_bare_metals",
        "Power on several bare metal servers at once.",
        _BARE_METAL_IDS,
        ("baremetal_ids",),
        destructive=True,
    ),
    _cap(
        "vultr.halt_bare_metals",
        "Hard stop several bare metal servers at once.",
        _BARE_METAL_IDS,
        ("baremetal_ids",),
        destructive=True,
    ),
    _cap(
        "vultr.reboot_bare_metals",
        "Reboot several bare metal servers at once.",
        _BARE_METAL_IDS,
        ("baremetal_ids",),
        destructive=True,
    ),
    _cap(
        "vultr.list_bare_metal_upgrades",
        "List OS and app upgrades available to a bare metal server.",
        {**_BM, "type": _UPGRADE_TYPE},
        ("baremetal_id",),
    ),
    _cap(
        "vultr.list_bare_metal_vpcs",
        "List VPCs attached to a bare metal server.",
        {**_BM, **_PAGING},
        ("baremetal_id",),
    ),
    _cap(
        "vultr.attach_bare_metal_vpc",
        "Attach a VPC to a bare metal server.",
        {**_BM, "vpc_id": _VPC_ID},
        ("baremetal_id", "vpc_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_bare_metal_vpc",
        "Detach a VPC from a bare metal server.",
        {**_BM, "vpc_id": _VPC_ID},
        ("baremetal_id", "vpc_id"),
        destructive=True,
    ),
    # ---- block storage ----------------------------------------------------
    _cap(
        "vultr.get_block",
        "Fetch one block-storage volume.",
        {"block_id": _BLOCK_ID},
        ("block_id",),
    ),
    _cap(
        "vultr.update_block",
        "Resize or relabel a block-storage volume. Size can only grow.",
        {
            "block_id": _BLOCK_ID,
            "size_gb": _int("New size in GB, larger than the current size."),
            "label": _str("New volume label."),
        },
        ("block_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_block",
        "Permanently delete a block-storage volume.",
        {"block_id": _BLOCK_ID},
        ("block_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_block_snapshots",
        "List block-storage snapshots.",
        _PAGING,
    ),
    _cap(
        "vultr.get_block_snapshot",
        "Fetch one block-storage snapshot.",
        {"block_snapshot_id": _BLOCK_SNAPSHOT_ID},
        ("block_snapshot_id",),
    ),
    _cap(
        "vultr.create_block_snapshot",
        "Snapshot a block-storage volume. Adds cost.",
        {
            "block_id": _BLOCK_ID,
            "description": _str("Optional snapshot description."),
        },
        ("block_id",),
        destructive=True,
    ),
    _cap(
        "vultr.update_block_snapshot",
        "Change the description of a block-storage snapshot.",
        {
            "block_snapshot_id": _BLOCK_SNAPSHOT_ID,
            "description": _str("New snapshot description."),
        },
        ("block_snapshot_id", "description"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_block_snapshot",
        "Permanently delete a block-storage snapshot.",
        {"block_snapshot_id": _BLOCK_SNAPSHOT_ID},
        ("block_snapshot_id",),
        destructive=True,
    ),
    # ---- snapshots --------------------------------------------------------
    _cap(
        "vultr.get_snapshot",
        "Fetch one instance snapshot.",
        {"snapshot_id": _SNAPSHOT_ID},
        ("snapshot_id",),
    ),
    _cap(
        "vultr.update_snapshot",
        "Change the description of an instance snapshot.",
        {
            "snapshot_id": _SNAPSHOT_ID,
            "description": _str("New snapshot description."),
        },
        ("snapshot_id", "description"),
        destructive=True,
    ),
    _cap(
        "vultr.create_snapshot_from_url",
        "Import a raw disk image from a public URL as a snapshot.",
        {
            "url": _str("Public HTTP or HTTPS URL of a raw disk image."),
            "description": _str("Optional snapshot description."),
            "uefi": _bool("Boot the imported image with UEFI."),
        },
        ("url",),
        destructive=True,
    ),
    # ---- ssh keys ---------------------------------------------------------
    _cap(
        "vultr.get_ssh_key",
        "Fetch one SSH key.",
        {"ssh_key_id": _SSH_KEY_ID},
        ("ssh_key_id",),
    ),
    _cap(
        "vultr.update_ssh_key",
        "Rename an SSH key or replace its public key.",
        {
            "ssh_key_id": _SSH_KEY_ID,
            "name": _str("New key label."),
            "ssh_key": _str("New OpenSSH public key contents."),
        },
        ("ssh_key_id",),
        destructive=True,
    ),
    # ---- startup scripts --------------------------------------------------
    _cap("vultr.list_startup_scripts", "List startup scripts.", _PAGING),
    _cap(
        "vultr.get_startup_script",
        "Fetch one startup script with its base64 body.",
        {"startup_script_id": _STARTUP_SCRIPT_ID},
        ("startup_script_id",),
    ),
    _cap(
        "vultr.create_startup_script",
        "Create a boot or PXE startup script.",
        {
            "name": _str("Human-readable script name."),
            "script": _str("Base64-encoded script body."),
            "type": _str("Script kind.", enum=["boot", "pxe"]),
        },
        ("name", "script"),
        destructive=True,
    ),
    _cap(
        "vultr.update_startup_script",
        "Update a startup script.",
        {
            "startup_script_id": _STARTUP_SCRIPT_ID,
            "name": _str("New script name."),
            "script": _str("New base64-encoded script body."),
            "type": _str("Script kind.", enum=["boot", "pxe"]),
        },
        ("startup_script_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_startup_script",
        "Delete a startup script.",
        {"startup_script_id": _STARTUP_SCRIPT_ID},
        ("startup_script_id",),
        destructive=True,
    ),
    # ---- iso --------------------------------------------------------------
    _cap("vultr.list_isos", "List custom ISOs uploaded to the account.", _PAGING),
    _cap("vultr.get_iso", "Fetch one custom ISO.", {"iso_id": _ISO_ID}, ("iso_id",)),
    _cap(
        "vultr.create_iso",
        "Import a custom ISO from a public URL.",
        {"url": _str("Public HTTP or HTTPS URL of the ISO file.")},
        ("url",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_iso",
        "Delete a custom ISO.",
        {"iso_id": _ISO_ID},
        ("iso_id",),
        destructive=True,
    ),
    # ---- firewalls --------------------------------------------------------
    _cap("vultr.list_firewall_groups", "List firewall groups.", _PAGING),
    _cap(
        "vultr.get_firewall_group",
        "Fetch one firewall group.",
        _FW,
        ("firewall_group_id",),
    ),
    _cap(
        "vultr.create_firewall_group",
        "Create a firewall group.",
        {"description": _str("Human-readable group description.")},
        destructive=True,
    ),
    _cap(
        "vultr.update_firewall_group",
        "Change the description of a firewall group.",
        {**_FW, "description": _str("New group description.")},
        ("firewall_group_id", "description"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_firewall_group",
        "Delete a firewall group.",
        _FW,
        ("firewall_group_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_firewall_rules",
        "List rules in a firewall group.",
        {**_FW, **_PAGING},
        ("firewall_group_id",),
    ),
    _cap(
        "vultr.get_firewall_rule",
        "Fetch one firewall rule.",
        {**_FW, "firewall_rule_id": _FIREWALL_RULE_ID},
        ("firewall_group_id", "firewall_rule_id"),
    ),
    _cap(
        "vultr.create_firewall_rule",
        "Add an inbound allow rule to a firewall group.",
        {
            **_FW,
            "ip_type": _str("Address family.", enum=["v4", "v6"]),
            "protocol": _str(
                "Protocol.", enum=["icmp", "tcp", "udp", "gre", "esp", "ah"]
            ),
            "subnet": _str("Source subnet address, such as 0.0.0.0 for any."),
            "subnet_size": _int("Source subnet prefix length, such as 0 or 32."),
            "port": _str("Port or range for TCP and UDP, such as 22 or 8000:9000."),
            "source": _str("Optional source shortcut: empty, cloudflare or a LB id."),
            "notes": _str("Free-form note on the rule."),
        },
        ("firewall_group_id", "ip_type", "protocol", "subnet", "subnet_size"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_firewall_rule",
        "Delete a firewall rule.",
        {**_FW, "firewall_rule_id": _FIREWALL_RULE_ID},
        ("firewall_group_id", "firewall_rule_id"),
        destructive=True,
    ),
    # ---- reserved ips -----------------------------------------------------
    _cap("vultr.list_reserved_ips", "List reserved IP addresses.", _PAGING),
    _cap(
        "vultr.get_reserved_ip",
        "Fetch one reserved IP.",
        {"reserved_ip_id": _RESERVED_IP_ID},
        ("reserved_ip_id",),
    ),
    _cap(
        "vultr.create_reserved_ip",
        "Reserve a new IP address in a region. Adds cost.",
        {
            "region": _REGION_ID,
            "ip_type": _str("Address family.", enum=["v4", "v6"]),
            "label": _str("Human-readable label."),
        },
        ("region", "ip_type"),
        destructive=True,
    ),
    _cap(
        "vultr.update_reserved_ip",
        "Change the label of a reserved IP.",
        {"reserved_ip_id": _RESERVED_IP_ID, "label": _str("New label.")},
        ("reserved_ip_id", "label"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_reserved_ip",
        "Release a reserved IP.",
        {"reserved_ip_id": _RESERVED_IP_ID},
        ("reserved_ip_id",),
        destructive=True,
    ),
    _cap(
        "vultr.convert_reserved_ip",
        "Convert an instance's existing IP into a reserved IP.",
        {
            "ip_address": _str("IP address currently assigned to an instance."),
            "label": _str("Human-readable label."),
        },
        ("ip_address",),
        destructive=True,
    ),
    _cap(
        "vultr.attach_reserved_ip",
        "Attach a reserved IP to an instance.",
        {"reserved_ip_id": _RESERVED_IP_ID, "instance_id": _INSTANCE_ID},
        ("reserved_ip_id", "instance_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_reserved_ip",
        "Detach a reserved IP from its instance.",
        {"reserved_ip_id": _RESERVED_IP_ID},
        ("reserved_ip_id",),
        destructive=True,
    ),
    # ---- vpcs -------------------------------------------------------------
    _cap("vultr.list_vpcs", "List VPC networks.", _PAGING),
    _cap("vultr.get_vpc", "Fetch one VPC.", {"vpc_id": _VPC_ID}, ("vpc_id",)),
    _cap(
        "vultr.create_vpc",
        "Create a VPC network in a region.",
        {
            "region": _REGION_ID,
            "description": _str("Human-readable VPC description."),
            "v4_subnet": _str("IPv4 network address, such as 10.99.0.0."),
            "v4_subnet_mask": _int("IPv4 prefix length, such as 24."),
        },
        ("region",),
        destructive=True,
    ),
    _cap(
        "vultr.update_vpc",
        "Change the description of a VPC.",
        {"vpc_id": _VPC_ID, "description": _str("New VPC description.")},
        ("vpc_id", "description"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_vpc",
        "Delete a VPC.",
        {"vpc_id": _VPC_ID},
        ("vpc_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_vpc_attachments",
        "List instances and servers attached to a VPC.",
        {"vpc_id": _VPC_ID, **_PAGING},
        ("vpc_id",),
    ),
    # ---- load balancers ---------------------------------------------------
    _cap("vultr.list_load_balancers", "List load balancers.", _PAGING),
    _cap(
        "vultr.get_load_balancer",
        "Fetch one load balancer.",
        _LB,
        ("load_balancer_id",),
    ),
    _cap(
        "vultr.create_load_balancer",
        "Create a load balancer. Adds cost.",
        {"region": _REGION_ID, **_LB_FIELDS},
        ("region",),
        destructive=True,
    ),
    _cap(
        "vultr.update_load_balancer",
        "Update a load balancer's settings.",
        {**_LB, **_LB_FIELDS},
        ("load_balancer_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_load_balancer",
        "Delete a load balancer.",
        _LB,
        ("load_balancer_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_load_balancer_forwarding_rules",
        "List forwarding rules on a load balancer.",
        {**_LB, **_PAGING},
        ("load_balancer_id",),
    ),
    _cap(
        "vultr.get_load_balancer_forwarding_rule",
        "Fetch one load balancer forwarding rule.",
        {**_LB, "forwarding_rule_id": _FORWARDING_RULE_ID},
        ("load_balancer_id", "forwarding_rule_id"),
    ),
    _cap(
        "vultr.create_load_balancer_forwarding_rule",
        "Add a forwarding rule to a load balancer.",
        {
            **_LB,
            "frontend_protocol": _str(
                "Public protocol.", enum=["http", "https", "tcp"]
            ),
            "frontend_port": _int("Public port."),
            "backend_protocol": _str(
                "Backend protocol.", enum=["http", "https", "tcp"]
            ),
            "backend_port": _int("Backend instance port."),
        },
        (
            "load_balancer_id",
            "frontend_protocol",
            "frontend_port",
            "backend_protocol",
            "backend_port",
        ),
        destructive=True,
    ),
    _cap(
        "vultr.delete_load_balancer_forwarding_rule",
        "Delete a load balancer forwarding rule.",
        {**_LB, "forwarding_rule_id": _FORWARDING_RULE_ID},
        ("load_balancer_id", "forwarding_rule_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_load_balancer_firewall_rules",
        "List firewall rules on a load balancer.",
        {**_LB, **_PAGING},
        ("load_balancer_id",),
    ),
    _cap(
        "vultr.get_load_balancer_firewall_rule",
        "Fetch one load balancer firewall rule.",
        {**_LB, "lb_firewall_rule_id": _LB_FIREWALL_RULE_ID},
        ("load_balancer_id", "lb_firewall_rule_id"),
    ),
    _cap(
        "vultr.create_load_balancer_firewall_rules",
        "Add firewall rules to a load balancer.",
        {
            **_LB,
            "firewall_rules": _objs(
                "Rules with port, ip_type (v4 or v6) and source CIDR."
            ),
        },
        ("load_balancer_id", "firewall_rules"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_load_balancer_firewall_rule",
        "Delete a load balancer firewall rule.",
        {**_LB, "lb_firewall_rule_id": _LB_FIREWALL_RULE_ID},
        ("load_balancer_id", "lb_firewall_rule_id"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_load_balancer_ssl",
        "Remove the custom SSL certificate from a load balancer.",
        _LB,
        ("load_balancer_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_load_balancer_auto_ssl",
        "Turn off Auto SSL on a load balancer.",
        _LB,
        ("load_balancer_id",),
        destructive=True,
    ),
    # ---- dns --------------------------------------------------------------
    _cap("vultr.get_dns_domain", "Fetch one DNS domain.", _DOMAIN, ("domain",)),
    _cap(
        "vultr.update_dns_domain",
        "Turn DNSSEC on or off for a domain.",
        {**_DOMAIN, "dns_sec": _str("DNSSEC state.", enum=["enabled", "disabled"])},
        ("domain", "dns_sec"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_dns_domain",
        "Remove a domain and all its records from Vultr DNS.",
        _DOMAIN,
        ("domain",),
        destructive=True,
    ),
    _cap(
        "vultr.get_dns_soa", "Fetch the SOA record of a domain.", _DOMAIN, ("domain",)
    ),
    _cap(
        "vultr.update_dns_soa",
        "Update the SOA record of a domain.",
        {
            **_DOMAIN,
            "nsprimary": _str("Primary nameserver hostname."),
            "email": _str("Administrative contact email."),
        },
        ("domain",),
        destructive=True,
    ),
    _cap(
        "vultr.get_dns_dnssec",
        "Fetch the DNSSEC DS and DNSKEY records of a domain.",
        _DOMAIN,
        ("domain",),
    ),
    _cap(
        "vultr.get_dns_record",
        "Fetch one DNS record.",
        {**_DOMAIN, "record_id": _DNS_RECORD_ID},
        ("domain", "record_id"),
    ),
    # ---- kubernetes -------------------------------------------------------
    _cap(
        "vultr.get_kubernetes_cluster",
        "Fetch one VKE cluster with its node pools.",
        _VKE,
        ("cluster_id",),
    ),
    _cap(
        "vultr.update_kubernetes_cluster",
        "Relabel a VKE cluster or change its OIDC settings.",
        {
            **_VKE,
            "label": _str("New cluster label."),
            "oidc": _obj(
                "OIDC object: issuer_url, client_id, username_claim, groups_claim."
            ),
        },
        ("cluster_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_kubernetes_cluster_upgrades",
        "List Kubernetes versions a VKE cluster can upgrade to.",
        _VKE,
        ("cluster_id",),
    ),
    _cap(
        "vultr.list_kubernetes_cluster_resources",
        "List block storage and load balancers a VKE cluster has provisioned.",
        _VKE,
        ("cluster_id",),
    ),
    _cap(
        "vultr.upgrade_kubernetes_cluster",
        "Start a Kubernetes version upgrade of a VKE cluster.",
        {
            **_VKE,
            "upgrade_version": _str(
                "Target version from list_kubernetes_cluster_upgrades."
            ),
        },
        ("cluster_id", "upgrade_version"),
        destructive=True,
    ),
    _cap(
        "vultr.list_kubernetes_node_pools",
        "List node pools in a VKE cluster.",
        {**_VKE, **_PAGING},
        ("cluster_id",),
    ),
    _cap(
        "vultr.get_kubernetes_node_pool",
        "Fetch one VKE node pool.",
        _POOL,
        ("cluster_id", "node_pool_id"),
    ),
    _cap(
        "vultr.create_kubernetes_node_pool",
        "Add a node pool to a VKE cluster. Adds cost.",
        {
            **_VKE,
            "label": _str("Node pool label."),
            "plan": _PLAN_ID,
            "vpc_only": _bool("Give nodes VPC addresses only, no public IPv4."),
            **_NODE_POOL_FIELDS,
        },
        ("cluster_id", "node_quantity", "label", "plan"),
        destructive=True,
    ),
    _cap(
        "vultr.update_kubernetes_node_pool",
        "Resize or reconfigure a VKE node pool.",
        {**_POOL, **_NODE_POOL_FIELDS},
        ("cluster_id", "node_pool_id"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_kubernetes_node_pool",
        "Delete a VKE node pool and its nodes.",
        _POOL,
        ("cluster_id", "node_pool_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_kubernetes_nodes",
        "List worker nodes in a VKE node pool.",
        {**_POOL, **_PAGING},
        ("cluster_id", "node_pool_id"),
    ),
    _cap(
        "vultr.delete_kubernetes_node",
        "Delete one worker node from a VKE node pool.",
        {**_POOL, "node_id": _NODE_ID},
        ("cluster_id", "node_pool_id", "node_id"),
        destructive=True,
    ),
    _cap(
        "vultr.recycle_kubernetes_node",
        "Replace one worker node in a VKE node pool with a fresh one.",
        {**_POOL, "node_id": _NODE_ID},
        ("cluster_id", "node_pool_id", "node_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_kubernetes_node_pool_labels",
        "List Kubernetes labels on a VKE node pool.",
        _POOL,
        ("cluster_id", "node_pool_id"),
    ),
    _cap(
        "vultr.get_kubernetes_node_pool_label",
        "Fetch one Kubernetes label on a VKE node pool.",
        {**_POOL, "label_id": _NODE_LABEL_ID},
        ("cluster_id", "node_pool_id", "label_id"),
    ),
    _cap(
        "vultr.create_kubernetes_node_pool_label",
        "Add a Kubernetes label to a VKE node pool.",
        {**_POOL, "key": _str("Label key."), "value": _str("Label value.")},
        ("cluster_id", "node_pool_id", "key", "value"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_kubernetes_node_pool_label",
        "Remove a Kubernetes label from a VKE node pool.",
        {**_POOL, "label_id": _NODE_LABEL_ID},
        ("cluster_id", "node_pool_id", "label_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_kubernetes_node_pool_taints",
        "List Kubernetes taints on a VKE node pool.",
        _POOL,
        ("cluster_id", "node_pool_id"),
    ),
    _cap(
        "vultr.get_kubernetes_node_pool_taint",
        "Fetch one Kubernetes taint on a VKE node pool.",
        {**_POOL, "taint_id": _NODE_TAINT_ID},
        ("cluster_id", "node_pool_id", "taint_id"),
    ),
    _cap(
        "vultr.create_kubernetes_node_pool_taint",
        "Add a Kubernetes taint to a VKE node pool.",
        {
            **_POOL,
            "key": _str("Taint key."),
            "value": _str("Taint value."),
            "effect": _str(
                "Taint effect.", enum=["NoSchedule", "PreferNoSchedule", "NoExecute"]
            ),
        },
        ("cluster_id", "node_pool_id", "key", "value", "effect"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_kubernetes_node_pool_taint",
        "Remove a Kubernetes taint from a VKE node pool.",
        {**_POOL, "taint_id": _NODE_TAINT_ID},
        ("cluster_id", "node_pool_id", "taint_id"),
        destructive=True,
    ),
    # ---- object storage ---------------------------------------------------
    _cap(
        "vultr.create_object_storage",
        "Create an object-storage subscription. Adds cost. S3 keys are redacted.",
        {
            "cluster_id": _ref(
                _OBJ_CLUSTER_ID, "Cluster id from list_object_storage_clusters."
            ),
            "tier_id": _ref(_OBJ_TIER_ID, "Tier id from list_object_storage_tiers."),
            "label": _str("Human-readable subscription label."),
        },
        ("cluster_id",),
        destructive=True,
    ),
    _cap(
        "vultr.update_object_storage",
        "Change the label of an object-storage subscription.",
        {**_OBJ, "label": _str("New subscription label.")},
        ("object_storage_id", "label"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_object_storage",
        "Delete an object-storage subscription and all its data.",
        _OBJ,
        ("object_storage_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_object_storage_clusters",
        "List object-storage clusters (locations).",
        _PAGING,
    ),
    _cap("vultr.list_object_storage_tiers", "List object-storage performance tiers."),
    _cap(
        "vultr.list_object_storage_cluster_tiers",
        "List object-storage tiers offered in one cluster.",
        {
            "cluster_id": _ref(
                _OBJ_CLUSTER_ID, "Cluster id from list_object_storage_clusters."
            )
        },
        ("cluster_id",),
    ),
    _cap(
        "vultr.regenerate_object_storage_keys",
        "Rotate S3 keys of a subscription. Old keys stop working. New keys are redacted.",
        _OBJ,
        ("object_storage_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_object_storage_buckets",
        "List buckets in an object-storage subscription.",
        _OBJ,
        ("object_storage_id",),
    ),
    _cap(
        "vultr.create_object_storage_bucket",
        "Create a bucket in an object-storage subscription.",
        {
            **_OBJ,
            "name": _str("Bucket name, lowercase letters, digits and hyphens."),
            "enable_bucket_versioning": _bool("Keep previous versions of objects."),
            "enable_object_lock": _bool("Enable object lock. Requires versioning."),
        },
        ("object_storage_id", "name"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_object_storage_bucket",
        "Delete a bucket from an object-storage subscription.",
        {**_OBJ, "bucket_name": _BUCKET_NAME},
        ("object_storage_id", "bucket_name"),
        destructive=True,
    ),
]

_DB = {"database_id": _DATABASE_ID}
_DB_ENGINE = _str("Database engine.", enum=["mysql", "pg", "valkey", "kafka"])
_DB_FIELDS = {
    "region": _ref(_REGION_ID, "Region id from list_regions."),
    "plan": _ref(_DB_PLAN_ID, "Plan id from list_database_plans."),
    "label": _str("Human-readable cluster label."),
    "tag": _str("Free-form tag for grouping clusters."),
    "vpc_id": _ref(_VPC_ID, "VPC id from list_vpcs to attach the cluster to."),
    "maintenance_dow": _str(
        "Weekly maintenance day.",
        enum=[
            "sunday",
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
        ],
    ),
    "maintenance_time": _str("Maintenance start time in UTC, HH:00 format."),
    "backup_hour": _str("Backup start hour in UTC, 0 to 23, as a string."),
    "backup_minute": _str("Backup start minute in UTC, 0 to 59, as a string."),
    "trusted_ips": _strs("IPv4 addresses or CIDRs allowed to connect."),
    "mysql_sql_modes": _strs("MySQL SQL modes to enable."),
    "mysql_require_primary_key": _bool("Require a primary key on MySQL tables."),
    "mysql_slow_query_log": _bool("Enable the MySQL slow query log."),
    "mysql_long_query_time": _int("Seconds after which a MySQL query counts as slow."),
    "eviction_policy": _str("Valkey eviction policy, such as allkeys-lru."),
    "enable_kafka_rest": _bool("Enable the Kafka REST proxy."),
    "enable_schema_registry": _bool("Enable the Kafka schema registry."),
    "enable_kafka_connect": _bool("Enable Kafka Connect."),
}
_DB_TOPIC_FIELDS = {
    "partitions": _int("Number of topic partitions."),
    "replication": _int("Replication factor for the topic."),
    "retention_hours": _int("Hours to retain messages."),
    "retention_bytes": _int("Bytes to retain per partition."),
}
_DB_QUOTA_FIELDS = {
    "consumer_byte_rate": _int("Consumer byte rate limit per second."),
    "producer_byte_rate": _int("Producer byte rate limit per second."),
    "request_percentage": _int("Share of broker request time allowed, as a percent."),
}
_DB_POOL_FIELDS = {
    "database": _ref(_DB_NAME, "Logical database from list_database_dbs."),
    "username": _ref(_DB_USERNAME, "Database user from list_database_users."),
    "mode": _str("PgBouncer pool mode.", enum=["session", "transaction", "statement"]),
    "size": _int("Number of server connections in the pool."),
}
_DB_RESTORE_FIELDS = {
    "type": _str(
        "Restore from the latest backup or a point in time.",
        enum=["latest_backup", "pitr"],
    ),
    "date": _str("Point in time date, YYYY-MM-DD. Used with type pitr."),
    "time": _str("Point in time, HH:MM:SS in UTC. Used with type pitr."),
}
_DB_OPTIONS = {
    "options": _obj(
        "Option names to values. Names come from available_options of the get call."
    )
}
_DB_CONNECTOR = {**_DB, "connector_name": _DB_CONNECTOR_NAME}
_DB_QUOTA_KEY = {
    **_DB,
    "client_id": _ref(_DB_QUOTA_CLIENT, "Kafka client id from list_database_quotas."),
    "username": _ref(_DB_QUOTA_USER, "Kafka user from list_database_quotas."),
}


CAPABILITIES += [
    # ---- databases --------------------------------------------------------
    _cap(
        "vultr.list_database_plans",
        "List managed database plans.",
        {
            "engine": _DB_ENGINE,
            "nodes": _int("Only plans with this many nodes."),
            "region": _ref(_REGION_ID, "Only plans offered in this region."),
        },
    ),
    _cap(
        "vultr.list_databases",
        "List managed database clusters. Credentials are redacted.",
        {
            "label": _str("Only clusters with this label."),
            "tag": _str("Only clusters with this tag."),
            "region": _ref(_REGION_ID, "Only clusters in this region."),
        },
    ),
    _cap(
        "vultr.create_database",
        "Create a managed database cluster. Adds cost. Credentials are redacted.",
        {
            "database_engine": _DB_ENGINE,
            "database_engine_version": _str("Engine version, such as 16 for pg."),
            **_DB_FIELDS,
        },
        ("database_engine", "database_engine_version", "region", "plan", "label"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database",
        "Fetch one managed database cluster. Credentials are redacted.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.update_database",
        "Update a managed database cluster's settings, plan or region.",
        {
            **_DB,
            **_DB_FIELDS,
            "cluster_time_zone": _str("Cluster time zone, such as UTC or Europe/Oslo."),
        },
        ("database_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_database",
        "Delete a managed database cluster and all its data.",
        _DB,
        ("database_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_usage",
        "Disk, memory and CPU usage of a managed database cluster.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.list_database_users",
        "List users of a managed database. Passwords and keys are redacted.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.create_database_user",
        "Create a database user. The password in the response is redacted.",
        {
            **_DB,
            "username": _str("New database username."),
            "password": _str("Password for the user. Omit to have one generated."),
            "encryption": _str(
                "MySQL password encryption.",
                enum=["caching_sha2_password", "mysql_native_password"],
            ),
            "permission": _str(
                "Kafka permission.", enum=["admin", "read", "write", "readwrite"]
            ),
        },
        ("database_id", "username"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_user",
        "Fetch one database user. Password and keys are redacted.",
        {**_DB, "username": _DB_USERNAME},
        ("database_id", "username"),
    ),
    _cap(
        "vultr.update_database_user",
        "Reset a database user's password.",
        {
            **_DB,
            "username": _DB_USERNAME,
            "password": _str("New password. Omit to have one generated."),
        },
        ("database_id", "username"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_database_user",
        "Delete a database user.",
        {**_DB, "username": _DB_USERNAME},
        ("database_id", "username"),
        destructive=True,
    ),
    _cap(
        "vultr.update_database_user_acl",
        "Set Valkey ACL rules or the Kafka permission of a database user.",
        {
            **_DB,
            "username": _DB_USERNAME,
            "acl_categories": _strs("Valkey ACL categories, such as +@all."),
            "acl_channels": _strs("Valkey pub/sub channel patterns."),
            "acl_commands": _strs("Valkey commands to allow or deny, such as +get."),
            "acl_keys": _strs("Valkey key patterns."),
            "permission": _str(
                "Kafka permission.", enum=["admin", "read", "write", "readwrite"]
            ),
        },
        ("database_id", "username"),
        destructive=True,
    ),
    _cap(
        "vultr.list_database_dbs",
        "List logical databases in a MySQL or PostgreSQL cluster.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.create_database_db",
        "Create a logical database in a MySQL or PostgreSQL cluster.",
        {**_DB, "name": _str("New logical database name.")},
        ("database_id", "name"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_db",
        "Fetch one logical database.",
        {**_DB, "db_name": _DB_NAME},
        ("database_id", "db_name"),
    ),
    _cap(
        "vultr.delete_database_db",
        "Delete a logical database and its data.",
        {**_DB, "db_name": _DB_NAME},
        ("database_id", "db_name"),
        destructive=True,
    ),
    _cap(
        "vultr.list_database_topics",
        "List topics in a Kafka cluster.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.create_database_topic",
        "Create a topic in a Kafka cluster.",
        {**_DB, "name": _str("New topic name."), **_DB_TOPIC_FIELDS},
        ("database_id", "name", *_DB_TOPIC_FIELDS),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_topic",
        "Fetch one Kafka topic.",
        {**_DB, "topic_name": _DB_TOPIC_NAME},
        ("database_id", "topic_name"),
    ),
    _cap(
        "vultr.update_database_topic",
        "Change partitions, replication or retention of a Kafka topic.",
        {**_DB, "topic_name": _DB_TOPIC_NAME, **_DB_TOPIC_FIELDS},
        ("database_id", "topic_name", *_DB_TOPIC_FIELDS),
        destructive=True,
    ),
    _cap(
        "vultr.delete_database_topic",
        "Delete a Kafka topic and its messages.",
        {**_DB, "topic_name": _DB_TOPIC_NAME},
        ("database_id", "topic_name"),
        destructive=True,
    ),
    _cap(
        "vultr.list_database_quotas",
        "List client quotas in a Kafka cluster.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.create_database_quota",
        "Create a client quota in a Kafka cluster.",
        {
            **_DB,
            "client_id": _str("Kafka client id the quota applies to."),
            "user": _ref(_DB_USERNAME, "Kafka user from list_database_users."),
            **_DB_QUOTA_FIELDS,
        },
        ("database_id", "client_id", "user", *_DB_QUOTA_FIELDS),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_quota",
        "Fetch one Kafka client quota.",
        _DB_QUOTA_KEY,
        ("database_id", "client_id", "username"),
    ),
    _cap(
        "vultr.update_database_quota",
        "Change the limits of a Kafka client quota.",
        {**_DB_QUOTA_KEY, **_DB_QUOTA_FIELDS},
        ("database_id", "client_id", "username"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_database_quota",
        "Delete a Kafka client quota.",
        _DB_QUOTA_KEY,
        ("database_id", "client_id", "username"),
        destructive=True,
    ),
    _cap(
        "vultr.list_database_maintenance_updates",
        "List pending maintenance updates for a managed database.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.start_database_maintenance",
        "Apply pending maintenance updates now. May restart the cluster.",
        _DB,
        ("database_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_database_available_connectors",
        "List Kafka Connect connector classes available to a cluster.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.get_database_connector_schema",
        "List configuration options of a Kafka Connect connector class.",
        {**_DB, "connector_class": _DB_CONNECTOR_CLASS},
        ("database_id", "connector_class"),
    ),
    _cap(
        "vultr.list_database_connectors",
        "List Kafka Connect connectors on a cluster.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.create_database_connector",
        "Create a Kafka Connect connector.",
        {
            **_DB,
            "name": _str("New connector name."),
            "class": _ref(
                _DB_CONNECTOR_CLASS, "Class from list_database_available_connectors."
            ),
            "topics": _str("Comma-separated topic names the connector uses."),
            "config": _obj("Connector settings from get_database_connector_schema."),
        },
        ("database_id", "name", "class", "topics"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_connector",
        "Fetch one Kafka Connect connector.",
        _DB_CONNECTOR,
        ("database_id", "connector_name"),
    ),
    _cap(
        "vultr.update_database_connector",
        "Change the topics or settings of a Kafka Connect connector.",
        {
            **_DB_CONNECTOR,
            "topics": _str("Comma-separated topic names the connector uses."),
            "config": _obj("Connector settings from get_database_connector_schema."),
        },
        ("database_id", "connector_name"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_database_connector",
        "Delete a Kafka Connect connector.",
        _DB_CONNECTOR,
        ("database_id", "connector_name"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_connector_status",
        "Fetch the state and task states of a Kafka Connect connector.",
        _DB_CONNECTOR,
        ("database_id", "connector_name"),
    ),
    _cap(
        "vultr.restart_database_connector",
        "Restart a Kafka Connect connector.",
        _DB_CONNECTOR,
        ("database_id", "connector_name"),
        destructive=True,
    ),
    _cap(
        "vultr.pause_database_connector",
        "Pause a Kafka Connect connector.",
        _DB_CONNECTOR,
        ("database_id", "connector_name"),
        destructive=True,
    ),
    _cap(
        "vultr.resume_database_connector",
        "Resume a paused Kafka Connect connector.",
        _DB_CONNECTOR,
        ("database_id", "connector_name"),
        destructive=True,
    ),
    _cap(
        "vultr.restart_database_connector_task",
        "Restart one task of a Kafka Connect connector.",
        {
            **_DB_CONNECTOR,
            "task_id": _int("Task id from get_database_connector_status."),
        },
        ("database_id", "connector_name", "task_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_database_alerts",
        "List service alerts for a managed database over a period.",
        {
            **_DB,
            "period": _str("Look-back window.", enum=["day", "week", "month", "year"]),
        },
        ("database_id", "period"),
    ),
    _cap(
        "vultr.get_database_migration",
        "Fetch the status of a running migration. The source password is redacted.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.start_database_migration",
        "Start migrating data from an external database into this cluster.",
        {
            **_DB,
            "host": _str("Source database hostname or IP address."),
            "port": _int("Source database port."),
            "username": _str("Source database username."),
            "password": _str("Source database password."),
            "database": _str("Source database name. Not used for Valkey."),
            "ignored_databases": _str("Comma-separated source databases to skip."),
            "ssl": _bool("Connect to the source over TLS."),
        },
        ("database_id", "host", "port", "username", "password", "ssl"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_database_migration",
        "Stop a running migration and detach the source database.",
        _DB,
        ("database_id",),
        destructive=True,
    ),
    _cap(
        "vultr.create_database_read_replica",
        "Create a read replica of a managed database. Adds cost.",
        {
            **_DB,
            "region": _ref(_REGION_ID, "Region id from list_regions for the replica."),
            "label": _str("Human-readable replica label."),
        },
        ("database_id", "region", "label"),
        destructive=True,
    ),
    _cap(
        "vultr.promote_database_read_replica",
        "Promote a read replica to a standalone cluster.",
        _DB,
        ("database_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_backups",
        "Fetch the latest and oldest backup times of a managed database.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.restore_database_backup",
        "Restore a backup into a new managed database cluster. Adds cost.",
        {**_DB, "label": _str("Label for the new cluster."), **_DB_RESTORE_FIELDS},
        ("database_id", "label"),
        destructive=True,
    ),
    _cap(
        "vultr.fork_database",
        "Fork a managed database into a new cluster. Adds cost.",
        {
            **_DB,
            "label": _str("Label for the new cluster."),
            "region": _ref(_REGION_ID, "Region id from list_regions for the fork."),
            "plan": _ref(_DB_PLAN_ID, "Plan id from list_database_plans for the fork."),
            **_DB_RESTORE_FIELDS,
        },
        ("database_id", "label", "region", "plan"),
        destructive=True,
    ),
    _cap(
        "vultr.list_database_connection_pools",
        "List PgBouncer connection pools and connection counts.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.create_database_connection_pool",
        "Create a PgBouncer connection pool.",
        {**_DB, "name": _str("New pool name."), **_DB_POOL_FIELDS},
        ("database_id", "name", *_DB_POOL_FIELDS),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_connection_pool",
        "Fetch one PgBouncer connection pool.",
        {**_DB, "pool_name": _DB_POOL_NAME},
        ("database_id", "pool_name"),
    ),
    _cap(
        "vultr.update_database_connection_pool",
        "Change a PgBouncer connection pool.",
        {**_DB, "pool_name": _DB_POOL_NAME, **_DB_POOL_FIELDS},
        ("database_id", "pool_name"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_database_connection_pool",
        "Delete a PgBouncer connection pool.",
        {**_DB, "pool_name": _DB_POOL_NAME},
        ("database_id", "pool_name"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_advanced_options",
        "List configured and available engine options of a managed database.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.update_database_advanced_options",
        "Set engine options of a managed database. May restart the cluster.",
        {**_DB, **_DB_OPTIONS},
        ("database_id", "options"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_kafka_rest_options",
        "List configured and available Kafka REST proxy options.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.update_database_kafka_rest_options",
        "Set Kafka REST proxy options.",
        {**_DB, **_DB_OPTIONS},
        ("database_id", "options"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_schema_registry_options",
        "List configured and available Kafka schema registry options.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.update_database_schema_registry_options",
        "Set Kafka schema registry options.",
        {**_DB, **_DB_OPTIONS},
        ("database_id", "options"),
        destructive=True,
    ),
    _cap(
        "vultr.get_database_kafka_connect_options",
        "List configured and available Kafka Connect options.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.update_database_kafka_connect_options",
        "Set Kafka Connect options.",
        {**_DB, **_DB_OPTIONS},
        ("database_id", "options"),
        destructive=True,
    ),
    _cap(
        "vultr.list_database_versions",
        "List engine versions a managed database can upgrade to.",
        _DB,
        ("database_id",),
    ),
    _cap(
        "vultr.start_database_version_upgrade",
        "Upgrade a managed database to a newer engine version. Cannot be undone.",
        {
            **_DB,
            "version": _ref(_DB_VERSION, "Target version from list_database_versions."),
        },
        ("database_id", "version"),
        destructive=True,
    ),
]

_NAT_VPC = {"vpc_id": _ref(_VPC_ID, "VPC id from list_vpcs.")}
_NAT = {**_NAT_VPC, "nat_gateway_id": _NAT_GATEWAY_ID}
_NAT_GATEWAY_FIELDS = {
    "label": _str("Human-readable NAT gateway label."),
    "tag": _str("Free-form tag for the NAT gateway."),
}
_NAT_FW = {**_NAT, "nat_rule_id": _NAT_FIREWALL_RULE_ID}
_NAT_PF = {**_NAT, "nat_rule_id": _NAT_PFR_ID}
_NAT_PFR_FIELDS = {
    "name": _str("Rule name."),
    "description": _str("Free-form rule description."),
    "internal_ip": _str("Private VPC IP address that receives the traffic."),
    "protocol": _str("Forwarded protocol.", enum=["tcp", "udp", "both"]),
    "external_port": _int("Public port on the NAT gateway."),
    "internal_port": _int("Port on the internal host."),
    "enabled": _bool("Whether the rule is active."),
}


CAPABILITIES += [
    # ---- vpc nat gateways -------------------------------------------------
    _cap(
        "vultr.list_vpc_nat_gateways",
        "List NAT gateways of a VPC.",
        {**_NAT_VPC, **_PAGING},
        ("vpc_id",),
    ),
    _cap(
        "vultr.create_vpc_nat_gateway",
        "Create a NAT gateway for a VPC. Adds cost.",
        {**_NAT_VPC, **_NAT_GATEWAY_FIELDS},
        ("vpc_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_vpc_nat_gateway",
        "Fetch one VPC NAT gateway.",
        _NAT,
        ("vpc_id", "nat_gateway_id"),
    ),
    _cap(
        "vultr.update_vpc_nat_gateway",
        "Change the label or tag of a VPC NAT gateway.",
        {**_NAT, **_NAT_GATEWAY_FIELDS},
        ("vpc_id", "nat_gateway_id"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_vpc_nat_gateway",
        "Delete a VPC NAT gateway.",
        _NAT,
        ("vpc_id", "nat_gateway_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_nat_gateway_firewall_rules",
        "List firewall rules of a VPC NAT gateway.",
        {**_NAT, **_PAGING},
        ("vpc_id", "nat_gateway_id"),
    ),
    _cap(
        "vultr.create_nat_gateway_firewall_rule",
        "Add an inbound firewall rule to a VPC NAT gateway.",
        {
            **_NAT,
            "protocol": _str("Matched protocol.", enum=["tcp", "udp", "icmp", "gre"]),
            "port": _str("Port or port range such as 8000:8100."),
            "subnet": _str("Source IPv4 address or network."),
            "subnet_size": _int("Source prefix length, 0 to 32."),
            "notes": _str("Free-form note on the rule."),
        },
        ("vpc_id", "nat_gateway_id", "protocol", "port", "subnet", "subnet_size"),
        destructive=True,
    ),
    _cap(
        "vultr.get_nat_gateway_firewall_rule",
        "Fetch one firewall rule of a VPC NAT gateway.",
        _NAT_FW,
        ("vpc_id", "nat_gateway_id", "nat_rule_id"),
    ),
    _cap(
        "vultr.update_nat_gateway_firewall_rule",
        "Change the note on a NAT gateway firewall rule.",
        {**_NAT_FW, "notes": _str("New note on the rule.")},
        ("vpc_id", "nat_gateway_id", "nat_rule_id", "notes"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_nat_gateway_firewall_rule",
        "Delete a firewall rule from a VPC NAT gateway.",
        _NAT_FW,
        ("vpc_id", "nat_gateway_id", "nat_rule_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_nat_gateway_port_forwarding_rules",
        "List port forwarding rules of a VPC NAT gateway.",
        {**_NAT, **_PAGING},
        ("vpc_id", "nat_gateway_id"),
    ),
    _cap(
        "vultr.create_nat_gateway_port_forwarding_rule",
        "Forward a public NAT gateway port to a host in the VPC.",
        {**_NAT, **_NAT_PFR_FIELDS},
        (
            "vpc_id",
            "nat_gateway_id",
            "name",
            "internal_ip",
            "protocol",
            "external_port",
            "internal_port",
        ),
        destructive=True,
    ),
    _cap(
        "vultr.get_nat_gateway_port_forwarding_rule",
        "Fetch one port forwarding rule of a VPC NAT gateway.",
        _NAT_PF,
        ("vpc_id", "nat_gateway_id", "nat_rule_id"),
    ),
    _cap(
        "vultr.update_nat_gateway_port_forwarding_rule",
        "Change a NAT gateway port forwarding rule.",
        {**_NAT_PF, **_NAT_PFR_FIELDS},
        ("vpc_id", "nat_gateway_id", "nat_rule_id"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_nat_gateway_port_forwarding_rule",
        "Delete a port forwarding rule from a VPC NAT gateway.",
        _NAT_PF,
        ("vpc_id", "nat_gateway_id", "nat_rule_id"),
        destructive=True,
    ),
]

_PULL = {"pull_zone_id": _PULL_ZONE_ID}
_PUSH = {"push_zone_id": _PUSH_ZONE_ID}
_CDN_FIELDS = {
    "label": _str("Human-readable zone label."),
    "vanity_domain": _str(
        "Custom hostname served by the zone, such as cdn.example.com."
    ),
    "ssl_cert": _str("PEM certificate for the vanity domain."),
    "ssl_cert_key": _str("PEM private key for the vanity domain certificate."),
    "cors": _bool("Send permissive CORS headers."),
    "gzip": _bool("Compress responses with gzip."),
    "block_ai": _bool("Block known AI crawlers."),
    "block_bad_bots": _bool("Block known malicious bots."),
    "regions": _strs("Region ids from list_regions to serve from."),
}


CAPABILITIES += [
    # ---- cdn --------------------------------------------------------------
    _cap(
        "vultr.list_cdn_pull_zones",
        "List CDN pull zones. TLS private keys are redacted.",
    ),
    _cap(
        "vultr.create_cdn_pull_zone",
        "Create a CDN pull zone in front of an origin. Adds cost.",
        {
            **_CDN_FIELDS,
            "origin_scheme": _str("Origin protocol.", enum=["http", "https"]),
            "origin_domain": _str("Origin hostname, such as www.example.com."),
        },
        ("label", "origin_scheme", "origin_domain"),
        destructive=True,
    ),
    _cap(
        "vultr.get_cdn_pull_zone",
        "Fetch one CDN pull zone. The TLS private key is redacted.",
        _PULL,
        ("pull_zone_id",),
    ),
    _cap(
        "vultr.update_cdn_pull_zone",
        "Change settings of a CDN pull zone.",
        {**_PULL, **_CDN_FIELDS},
        ("pull_zone_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_cdn_pull_zone",
        "Delete a CDN pull zone.",
        _PULL,
        ("pull_zone_id",),
        destructive=True,
    ),
    _cap(
        "vultr.purge_cdn_pull_zone",
        "Purge all cached content of a CDN pull zone.",
        _PULL,
        ("pull_zone_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_cdn_push_zones",
        "List CDN push zones. TLS private keys are redacted.",
    ),
    _cap(
        "vultr.create_cdn_push_zone",
        "Create a CDN push zone. Adds cost.",
        _CDN_FIELDS,
        ("label",),
        destructive=True,
    ),
    _cap(
        "vultr.get_cdn_push_zone",
        "Fetch one CDN push zone. The TLS private key is redacted.",
        _PUSH,
        ("push_zone_id",),
    ),
    _cap(
        "vultr.update_cdn_push_zone",
        "Change settings of a CDN push zone.",
        {**_PUSH, **_CDN_FIELDS},
        ("push_zone_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_cdn_push_zone",
        "Delete a CDN push zone and its files.",
        _PUSH,
        ("push_zone_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_cdn_push_zone_files",
        "List files uploaded to a CDN push zone.",
        _PUSH,
        ("push_zone_id",),
    ),
    _cap(
        "vultr.get_cdn_push_zone_file",
        "Fetch metadata of one file in a CDN push zone.",
        {**_PUSH, "file_name": _PUSH_ZONE_FILE},
        ("push_zone_id", "file_name"),
    ),
    _cap(
        "vultr.delete_cdn_push_zone_file",
        "Delete a file from a CDN push zone.",
        {**_PUSH, "file_name": _PUSH_ZONE_FILE},
        ("push_zone_id", "file_name"),
        destructive=True,
    ),
]

_VCR = {"registry_id": _REGISTRY_ID}
_VCR_REPO = {**_VCR, "image_name": _REGISTRY_IMAGE}
_VCR_PLAN = _str(
    "Registry plan.", enum=["start_up", "business", "premium", "enterprise"]
)


CAPABILITIES += [
    # ---- container registry -----------------------------------------------
    _cap(
        "vultr.list_registries",
        "List container registries. Root passwords are redacted.",
        _PAGING,
    ),
    _cap(
        "vultr.create_registry",
        "Create a container registry. Adds cost. The root password is redacted.",
        {
            "name": _str("Registry name, lowercase letters and digits."),
            "public": _bool("Allow anonymous pulls."),
            "region": _ref(_REGISTRY_REGION, "Region name from list_registry_regions."),
            "plan": _VCR_PLAN,
        },
        ("name", "public", "region", "plan"),
        destructive=True,
    ),
    _cap(
        "vultr.get_registry",
        "Fetch one container registry. The root password is redacted.",
        _VCR,
        ("registry_id",),
    ),
    _cap(
        "vultr.update_registry",
        "Change visibility or plan of a container registry.",
        {**_VCR, "public": _bool("Allow anonymous pulls."), "plan": _VCR_PLAN},
        ("registry_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_registry",
        "Delete a container registry and all its images.",
        _VCR,
        ("registry_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_registry_repositories",
        "List image repositories in a container registry.",
        {**_VCR, **_PAGING},
        ("registry_id",),
    ),
    _cap(
        "vultr.get_registry_repository",
        "Fetch one image repository.",
        _VCR_REPO,
        ("registry_id", "image_name"),
    ),
    _cap(
        "vultr.update_registry_repository",
        "Change the description of an image repository.",
        {**_VCR_REPO, "description": _str("New repository description.")},
        ("registry_id", "image_name", "description"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_registry_repository",
        "Delete an image repository and all its artifacts.",
        _VCR_REPO,
        ("registry_id", "image_name"),
        destructive=True,
    ),
    _cap(
        "vultr.list_registry_artifacts",
        "List artifacts (image manifests) in a repository.",
        {**_VCR_REPO, **_PAGING},
        ("registry_id", "image_name"),
    ),
    _cap(
        "vultr.get_registry_artifact",
        "Fetch one artifact with its tags.",
        {**_VCR_REPO, "digest": _REGISTRY_ARTIFACT},
        ("registry_id", "image_name", "digest"),
    ),
    _cap(
        "vultr.delete_registry_artifact",
        "Delete an artifact and its tags from a repository.",
        {**_VCR_REPO, "digest": _REGISTRY_ARTIFACT},
        ("registry_id", "image_name", "digest"),
        destructive=True,
    ),
    _cap(
        "vultr.list_registry_replications",
        "List regions a container registry replicates to.",
        {**_VCR, **_PAGING},
        ("registry_id",),
    ),
    _cap(
        "vultr.create_registry_replication",
        "Replicate a container registry to another region. Adds cost.",
        {
            **_VCR,
            "region": _ref(_REGISTRY_REGION, "Region name from list_registry_regions."),
        },
        ("registry_id", "region"),
        destructive=True,
    ),
    _cap(
        "vultr.get_registry_replication",
        "Fetch one registry replication.",
        {**_VCR, "replication_region": _REGISTRY_REPLICATION},
        ("registry_id", "replication_region"),
    ),
    _cap(
        "vultr.delete_registry_replication",
        "Stop replicating a container registry to a region.",
        {**_VCR, "replication_region": _REGISTRY_REPLICATION},
        ("registry_id", "replication_region"),
        destructive=True,
    ),
    _cap(
        "vultr.update_registry_retention_schedule",
        "Set when the registry retention policy runs.",
        {**_VCR, "cron": _str("Cron expression, such as 0 0 * * 0 for weekly.")},
        ("registry_id", "cron"),
        destructive=True,
    ),
    _cap(
        "vultr.execute_registry_retention",
        "Run the retention policy now. Deletes matching artifacts unless dry run.",
        {**_VCR, "dry_run": _bool("Report what would be deleted without deleting.")},
        ("registry_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_registry_retention_rules",
        "List retention rules of a container registry.",
        {**_VCR, **_PAGING},
        ("registry_id",),
    ),
    _cap(
        "vultr.create_registry_retention_rule",
        "Add a retention rule that decides which artifacts to keep.",
        {
            **_VCR,
            "rule_type": _str(
                "Rule template, such as latestPushedK or nDaysSinceLastPull."
            ),
            "count": _int("Number of artifacts or days the rule keeps."),
            "repository_action": _str(
                "Include or exclude matching repositories.",
                enum=["matching", "excluding"],
            ),
            "repository_match": _str("Repository glob pattern, such as **."),
            "tag_action": _str(
                "Include or exclude matching tags.", enum=["matching", "excluding"]
            ),
            "tag_match": _str("Tag glob pattern, such as v*."),
            "untagged": _bool("Also apply the rule to untagged artifacts."),
        },
        ("registry_id", "rule_type"),
        destructive=True,
    ),
    _cap(
        "vultr.get_registry_retention_rule",
        "Fetch one registry retention rule.",
        {**_VCR, "retention_rule_id": _REGISTRY_RULE_ID},
        ("registry_id", "retention_rule_id"),
    ),
    _cap(
        "vultr.update_registry_retention_rule",
        "Enable or disable a registry retention rule.",
        {
            **_VCR,
            "retention_rule_id": _REGISTRY_RULE_ID,
            "disabled": _bool("True to disable the rule."),
        },
        ("registry_id", "retention_rule_id", "disabled"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_registry_retention_rule",
        "Delete a registry retention rule.",
        {**_VCR, "retention_rule_id": _REGISTRY_RULE_ID},
        ("registry_id", "retention_rule_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_registry_robots",
        "List robot accounts of a container registry. Secrets are redacted.",
        {**_VCR, **_PAGING},
        ("registry_id",),
    ),
    _cap(
        "vultr.get_registry_robot",
        "Fetch one registry robot account. The secret is redacted.",
        {**_VCR, "robot_name": _REGISTRY_ROBOT},
        ("registry_id", "robot_name"),
    ),
    _cap(
        "vultr.update_registry_robot",
        "Change a registry robot account's description, expiry or access.",
        {
            **_VCR,
            "robot_name": _REGISTRY_ROBOT,
            "description": _str("New robot description."),
            "disable": _bool("True to disable the robot account."),
            "duration": _int("Lifetime in days, or -1 for no expiry."),
            "access": _obj("Access object with action, resource and effect."),
        },
        ("registry_id", "robot_name"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_registry_robot",
        "Delete a registry robot account.",
        {**_VCR, "robot_name": _REGISTRY_ROBOT},
        ("registry_id", "robot_name"),
        destructive=True,
    ),
    _cap(
        "vultr.list_registry_regions",
        "List regions where container registries can be created.",
        _PAGING,
    ),
    _cap("vultr.list_registry_plans", "List container registry plans and prices."),
]

_VFS = {"vfs_id": _VFS_ID}
_VFS_SIZE = _obj('Size object with a gb field, such as {"gb": 40}.')


CAPABILITIES += [
    # ---- file system storage ----------------------------------------------
    _cap("vultr.list_vfs", "List file system storage volumes.", _PAGING),
    _cap(
        "vultr.create_vfs",
        "Create a file system storage volume. Adds cost.",
        {
            "region": _ref(_REGION_ID, "Region id from list_regions."),
            "label": _str("Human-readable volume label."),
            "storage_size": _VFS_SIZE,
            "disk_type": _str("Disk type.", enum=["nvme"]),
            "tags": _strs("Tags for the volume."),
        },
        ("region", "label", "storage_size"),
        destructive=True,
    ),
    _cap(
        "vultr.get_vfs",
        "Fetch one file system storage volume.",
        _VFS,
        ("vfs_id",),
    ),
    _cap(
        "vultr.update_vfs",
        "Rename or grow a file system storage volume.",
        {**_VFS, "label": _str("New volume label."), "storage_size": _VFS_SIZE},
        ("vfs_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_vfs",
        "Delete a file system storage volume and its data.",
        _VFS,
        ("vfs_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_vfs_attachments",
        "List instances a file system storage volume is attached to.",
        _VFS,
        ("vfs_id",),
    ),
    _cap(
        "vultr.attach_vfs",
        "Attach a file system storage volume to an instance.",
        {**_VFS, "target_id": _ref(_INSTANCE_ID, "Instance id from list_instances.")},
        ("vfs_id", "target_id"),
        destructive=True,
    ),
    _cap(
        "vultr.get_vfs_attachment",
        "Fetch one attachment of a file system storage volume.",
        {**_VFS, "target_id": _VFS_TARGET_ID},
        ("vfs_id", "target_id"),
    ),
    _cap(
        "vultr.detach_vfs",
        "Detach a file system storage volume from an instance.",
        {**_VFS, "target_id": _VFS_TARGET_ID},
        ("vfs_id", "target_id"),
        destructive=True,
    ),
]

_INF = {"inference_id": _INFERENCE_ID}


CAPABILITIES += [
    # ---- serverless inference ---------------------------------------------
    _cap(
        "vultr.list_inference",
        "List serverless inference subscriptions. API keys are redacted.",
    ),
    _cap(
        "vultr.create_inference",
        "Create a serverless inference subscription. Adds cost. Key is redacted.",
        {"label": _str("Human-readable subscription label.")},
        ("label",),
        destructive=True,
    ),
    _cap(
        "vultr.get_inference",
        "Fetch one serverless inference subscription. The API key is redacted.",
        _INF,
        ("inference_id",),
    ),
    _cap(
        "vultr.update_inference",
        "Rename a serverless inference subscription.",
        {**_INF, "label": _str("New subscription label.")},
        ("inference_id", "label"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_inference",
        "Delete a serverless inference subscription. Its API key stops working.",
        _INF,
        ("inference_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_inference_usage",
        "Token, audio and image usage of a serverless inference subscription.",
        _INF,
        ("inference_id",),
    ),
]

_USER = {"user_id": _USER_ID}
_USER_FIELDS = {
    "email": _str("User email address."),
    "name": _str("User display name."),
    "password": _str("Login password for the user."),
    "api_enabled": _bool("Allow the user to have an API key."),
    "acls": _strs("Permission names, such as manage_servers or billing."),
}


CAPABILITIES += [
    # ---- users ------------------------------------------------------------
    _cap("vultr.list_users", "List account users. API keys are redacted.", _PAGING),
    _cap(
        "vultr.create_user",
        "Create an account user with chosen permissions. API key is redacted.",
        {
            **_USER_FIELDS,
            "service_user": _bool("Create an API-only service user without a login."),
        },
        ("email", "name"),
        destructive=True,
    ),
    _cap(
        "vultr.get_user",
        "Fetch one account user. The API key is redacted.",
        _USER,
        ("user_id",),
    ),
    _cap(
        "vultr.update_user",
        "Change an account user's details, password or permissions.",
        {**_USER, **_USER_FIELDS},
        ("user_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_user",
        "Delete an account user.",
        _USER,
        ("user_id",),
        destructive=True,
    ),
]

_ORG = {"organization_id": _ORGANIZATION_ID}
_ORG_NAME = {"name": _str("Organization name.")}
_ORG_FIELDS = {
    **_ORG_NAME,
    "type": _str("Organization type.", enum=["Personal/Team", "Business/Enterprise"]),
}
_ORG_USER = {**_ORG, "user_id": _ref(_USER_ID, "User id from list_users.")}
_INVITE = {"invitation_id": _INVITATION_ID}
_GROUP = {"group_id": _GROUP_ID}
_GROUP_FIELDS = {
    "display_name": _str("Group name shown in the control panel."),
    "description": _str("Free-form group description."),
}
_ROLE = {"role_id": _ROLE_ID}
_ROLE_FIELDS = {
    "name": _str("Role name."),
    "description": _str("Free-form role description."),
    "role_type": _str(
        "Assumable roles are taken on temporarily, assignable ones granted directly.",
        enum=["assumable", "assignable"],
    ),
    "max_session_duration": _int("Longest assumed session in seconds."),
}
_POLICY = {"policy_id": _POLICY_ID}
_POLICY_FIELDS = {
    "name": _str("Policy name."),
    "description": _str("Free-form policy description."),
    "policy_document": _obj(
        "Document with Version and Statement list of Effect, Action, Resource."
    ),
}
_TRUST = {"role_trust_id": _ROLE_TRUST_ID}
_TRUST_UPDATE = {
    "trust_type": _str("Trust kind.", enum=["TemporaryAssumption"]),
    "conditions": _obj(
        "Conditions with time_of_day start and end hours and ip_address list."
    ),
    "valid_until": _str("Expiry as an ISO 8601 timestamp."),
}
_TRUST_FIELDS = {
    "role_id": _ref(_ROLE_ID, "Role id from list_roles to trust."),
    "trusted_user_id": _ref(_USER_ID, "User id from list_users allowed to assume it."),
    "trusted_group_id": _ref(
        _GROUP_ID, "Group id from list_groups allowed to assume it."
    ),
    **_TRUST_UPDATE,
}
_IAM_USER = {"user_id": _ref(_USER_ID, "User id from list_users.")}


CAPABILITIES += [
    # ---- organizations and iam --------------------------------------------
    _cap("vultr.list_organizations", "List organizations you belong to.", _PAGING),
    _cap(
        "vultr.create_organization",
        "Create an organization.",
        _ORG_FIELDS,
        ("name",),
        destructive=True,
    ),
    _cap(
        "vultr.get_organization",
        "Fetch one organization.",
        _ORG,
        ("organization_id",),
    ),
    _cap(
        "vultr.update_organization",
        "Rename an organization.",
        {**_ORG, **_ORG_NAME},
        ("organization_id", "name"),
        destructive=True,
    ),
    _cap(
        "vultr.delete_organization",
        "Delete an organization.",
        _ORG,
        ("organization_id",),
        destructive=True,
    ),
    _cap(
        "vultr.restore_organization",
        "Restore a deleted organization.",
        _ORG,
        ("organization_id",),
        destructive=True,
    ),
    _cap(
        "vultr.remove_organization_user",
        "Remove a user from an organization.",
        _ORG_USER,
        ("organization_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.suspend_organization_user",
        "Suspend a user's access to an organization.",
        _ORG_USER,
        ("organization_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.unsuspend_organization_user",
        "Restore a suspended user's access to an organization.",
        {**_ORG, "user_id": _SUSPENDED_USER_ID},
        ("organization_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_organization_suspended_users",
        "List suspended users of an organization.",
        {**_ORG, **_PAGING},
        ("organization_id",),
    ),
    _cap("vultr.list_invitations", "List organization invitations.", _PAGING),
    _cap(
        "vultr.create_invitation",
        "Invite someone by email to join the organization. Sends an email.",
        {
            "email_invited": _str("Email address to invite."),
            "permissions": _obj("Permissions object with an api_enabled flag."),
        },
        ("email_invited",),
        destructive=True,
    ),
    _cap(
        "vultr.get_invitation",
        "Fetch one organization invitation.",
        _INVITE,
        ("invitation_id",),
    ),
    _cap(
        "vultr.resend_invitation",
        "Send an organization invitation email again.",
        _INVITE,
        ("invitation_id",),
        destructive=True,
    ),
    _cap("vultr.list_groups", "List IAM groups.", _PAGING),
    _cap(
        "vultr.create_group",
        "Create an IAM group.",
        _GROUP_FIELDS,
        ("display_name",),
        destructive=True,
    ),
    _cap(
        "vultr.get_group",
        "Fetch one IAM group with its members.",
        _GROUP,
        ("group_id",),
    ),
    _cap(
        "vultr.update_group",
        "Rename or describe an IAM group.",
        {**_GROUP, **_GROUP_FIELDS},
        ("group_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_group",
        "Delete an IAM group.",
        _GROUP,
        ("group_id",),
        destructive=True,
    ),
    _cap(
        "vultr.add_group_member",
        "Add a user to an IAM group.",
        {
            **_GROUP,
            **_IAM_USER,
            "display_name": _str("Name to show for the member."),
        },
        ("group_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.remove_group_member",
        "Remove a user from an IAM group.",
        {**_GROUP, **_IAM_USER},
        ("group_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_group_policies",
        "List policies that apply to an IAM group, direct and from roles.",
        _GROUP,
        ("group_id",),
    ),
    _cap(
        "vultr.list_group_roles",
        "List roles assigned to an IAM group.",
        _GROUP,
        ("group_id",),
    ),
    _cap("vultr.list_roles", "List IAM roles.", _PAGING),
    _cap(
        "vultr.create_role",
        "Create an IAM role.",
        _ROLE_FIELDS,
        ("name",),
        destructive=True,
    ),
    _cap(
        "vultr.get_role", "Fetch one IAM role with its policies.", _ROLE, ("role_id",)
    ),
    _cap(
        "vultr.update_role",
        "Change an IAM role.",
        {**_ROLE, **_ROLE_FIELDS},
        ("role_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_role",
        "Delete an IAM role.",
        _ROLE,
        ("role_id",),
        destructive=True,
    ),
    _cap(
        "vultr.restore_role",
        "Restore a deleted IAM role.",
        _ROLE,
        ("role_id",),
        destructive=True,
    ),
    _cap("vultr.list_policies", "List IAM policies.", _PAGING),
    _cap(
        "vultr.create_policy",
        "Create an IAM policy.",
        _POLICY_FIELDS,
        ("name", "policy_document"),
        destructive=True,
    ),
    _cap("vultr.get_policy", "Fetch one IAM policy.", _POLICY, ("policy_id",)),
    _cap(
        "vultr.update_policy",
        "Change an IAM policy and its document.",
        {**_POLICY, **_POLICY_FIELDS},
        ("policy_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_policy",
        "Delete an IAM policy.",
        _POLICY,
        ("policy_id",),
        destructive=True,
    ),
    _cap(
        "vultr.restore_policy",
        "Restore a deleted IAM policy.",
        _POLICY,
        ("policy_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_role_policies",
        "List policies attached to an IAM role.",
        {**_ROLE, **_PAGING},
        ("role_id",),
    ),
    _cap(
        "vultr.attach_role_policy",
        "Attach an IAM policy to a role.",
        {**_ROLE, **_POLICY},
        ("role_id", "policy_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_role_policy",
        "Detach an IAM policy from a role.",
        {**_ROLE, **_POLICY},
        ("role_id", "policy_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_role_users",
        "List users assigned an IAM role.",
        {**_ROLE, **_PAGING},
        ("role_id",),
    ),
    _cap(
        "vultr.attach_role_user",
        "Assign an IAM role to a user.",
        {**_ROLE, **_IAM_USER},
        ("role_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_role_user",
        "Remove an IAM role from a user.",
        {**_ROLE, **_IAM_USER},
        ("role_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_role_groups",
        "List groups assigned an IAM role.",
        {**_ROLE, **_PAGING},
        ("role_id",),
    ),
    _cap(
        "vultr.attach_role_group",
        "Assign an IAM role to a group.",
        {**_ROLE, **_GROUP},
        ("role_id", "group_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_role_group",
        "Remove an IAM role from a group.",
        {**_ROLE, **_GROUP},
        ("role_id", "group_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_policy_users",
        "List users an IAM policy is attached to.",
        {**_POLICY, **_PAGING},
        ("policy_id",),
    ),
    _cap(
        "vultr.attach_policy_user",
        "Attach an IAM policy directly to a user.",
        {**_POLICY, **_IAM_USER},
        ("policy_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_policy_user",
        "Detach an IAM policy from a user.",
        {**_POLICY, **_IAM_USER},
        ("policy_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "vultr.list_policy_groups",
        "List groups an IAM policy is attached to.",
        {**_POLICY, **_PAGING},
        ("policy_id",),
    ),
    _cap(
        "vultr.attach_policy_group",
        "Attach an IAM policy directly to a group.",
        {**_POLICY, **_GROUP},
        ("policy_id", "group_id"),
        destructive=True,
    ),
    _cap(
        "vultr.detach_policy_group",
        "Detach an IAM policy from a group.",
        {**_POLICY, **_GROUP},
        ("policy_id", "group_id"),
        destructive=True,
    ),
    _cap("vultr.list_role_trusts", "List IAM role trusts.", _PAGING),
    _cap(
        "vultr.create_role_trust",
        "Let a user or group assume an IAM role, with optional conditions.",
        _TRUST_FIELDS,
        ("role_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_role_trust", "Fetch one IAM role trust.", _TRUST, ("role_trust_id",)
    ),
    _cap(
        "vultr.update_role_trust",
        "Change an IAM role trust's type, conditions or expiry.",
        {**_TRUST, **_TRUST_UPDATE},
        ("role_trust_id",),
        destructive=True,
    ),
    _cap(
        "vultr.delete_role_trust",
        "Delete an IAM role trust.",
        _TRUST,
        ("role_trust_id",),
        destructive=True,
    ),
    _cap(
        "vultr.restore_role_trust",
        "Restore a deleted IAM role trust.",
        _TRUST,
        ("role_trust_id",),
        destructive=True,
    ),
    _cap(
        "vultr.list_role_trusts_by_role",
        "List trusts that let users or groups assume one IAM role.",
        _ROLE,
        ("role_id",),
    ),
    _cap(
        "vultr.list_assumable_role_trusts",
        "List IAM roles a user may assume.",
        _IAM_USER,
        ("user_id",),
    ),
    _cap(
        "vultr.list_role_sessions",
        "List a user's assumed role sessions. Session tokens are redacted.",
        _IAM_USER,
        ("user_id",),
    ),
    _cap(
        "vultr.list_user_groups",
        "List IAM groups a user belongs to.",
        {**_IAM_USER, **_PAGING},
        ("user_id",),
    ),
    _cap(
        "vultr.list_user_roles",
        "List a user's IAM roles, direct and inherited.",
        {**_IAM_USER, **_PAGING},
        ("user_id",),
    ),
    _cap(
        "vultr.list_user_policies",
        "List a user's IAM policies, direct and inherited.",
        {**_IAM_USER, **_PAGING},
        ("user_id",),
    ),
    _cap("vultr.list_my_groups", "List IAM groups of the token's user.", _PAGING),
    _cap("vultr.list_my_roles", "List IAM roles of the token's user.", _PAGING),
    _cap("vultr.list_my_policies", "List IAM policies of the token's user.", _PAGING),
]

_OIDC_PROVIDER = {"oidc_provider_id": _OIDC_PROVIDER_ID}
_OIDC_ISSUER = {"oidc_issuer_id": _OIDC_ISSUER_ID}


CAPABILITIES += [
    # ---- oidc -------------------------------------------------------------
    _cap("vultr.list_oidc_providers", "List OIDC identity providers."),
    _cap(
        "vultr.create_oidc_provider",
        "Create an OIDC identity provider.",
        {"name": _str("Provider name.")},
        ("name",),
        destructive=True,
    ),
    _cap(
        "vultr.get_oidc_provider",
        "Fetch one OIDC identity provider.",
        _OIDC_PROVIDER,
        ("oidc_provider_id",),
    ),
    _cap(
        "vultr.delete_oidc_provider",
        "Delete an OIDC identity provider.",
        _OIDC_PROVIDER,
        ("oidc_provider_id",),
        destructive=True,
    ),
    _cap(
        "vultr.get_oidc_configuration",
        "Fetch the OpenID discovery document of an OIDC provider.",
        _OIDC_PROVIDER,
        ("oidc_provider_id",),
    ),
    _cap("vultr.list_oidc_issuers", "List trusted external OIDC token issuers."),
    _cap(
        "vultr.create_oidc_issuer",
        "Trust an external OIDC token issuer by URI and public JWK.",
        {
            "issuer": _obj(
                "Issuer with source, source_id, uri and JWK fields kty, kid, n, e, alg, use."
            )
        },
        ("issuer",),
        destructive=True,
    ),
    _cap(
        "vultr.get_oidc_issuer",
        "Fetch one trusted OIDC token issuer.",
        _OIDC_ISSUER,
        ("oidc_issuer_id",),
    ),
    _cap(
        "vultr.delete_oidc_issuer",
        "Stop trusting an external OIDC token issuer.",
        _OIDC_ISSUER,
        ("oidc_issuer_id",),
        destructive=True,
    ),
]
