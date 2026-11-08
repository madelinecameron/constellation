"""DigitalOcean capability declarations for the DigitalOcean API v2."""

CAPABILITIES = [
    # --- Identity / Verify ---
    {
        "capability_id": "digitalocean.get_account",
        "provider": "digitalocean",
        "description": "Get the authenticated DigitalOcean account (GET /v2/account)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    # --- Droplets ---
    {
        "capability_id": "digitalocean.droplets.list",
        "provider": "digitalocean",
        "description": "List droplets with optional filtering by tag or name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_name": {"type": "string", "description": "Filter droplets by tag"},
                "name": {
                    "type": "string",
                    "description": "Filter droplets by exact name",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
        "scope_options": [
            {
                "scope": "read",
                "label": "Read all DigitalOcean resources",
                "capabilities": [
                    "digitalocean.droplets.list",
                    "digitalocean.droplets.get",
                    "digitalocean.domains.list",
                    "digitalocean.domains.get",
                    "digitalocean.domains.records.list",
                    "digitalocean.databases.list",
                    "digitalocean.databases.get",
                    "digitalocean.apps.list",
                    "digitalocean.apps.get",
                    "digitalocean.volumes.list",
                    "digitalocean.volumes.get",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "digitalocean.droplets.get",
        "provider": "digitalocean",
        "description": "Get details of a specific droplet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "droplet_id": {"type": "integer", "description": "Droplet ID"},
            },
            "required": ["droplet_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.droplets.create",
        "provider": "digitalocean",
        "description": "Create a new droplet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Hostname for the droplet"},
                "region": {
                    "type": "string",
                    "description": "Region slug (e.g. nyc1, sfo3)",
                },
                "size": {
                    "type": "string",
                    "description": "Size slug (e.g. s-1vcpu-1gb)",
                },
                "image": {
                    "type": "string",
                    "description": "Image slug or ID (e.g. ubuntu-22-04-x64)",
                },
                "ssh_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "SSH key IDs or fingerprints",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tags to apply to the droplet",
                },
                "vpc_uuid": {
                    "type": "string",
                    "description": "VPC UUID to place the droplet in",
                },
                "user_data": {
                    "type": "string",
                    "description": "Cloud-init user data script",
                },
                "backups": {
                    "type": "boolean",
                    "description": "Enable automated backups",
                },
                "ipv6": {"type": "boolean", "description": "Enable IPv6 networking"},
                "monitoring": {
                    "type": "boolean",
                    "description": "Install the metrics agent",
                },
                "volumes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Volume IDs from digitalocean.volumes.list to attach",
                },
                "backup_policy": {
                    "type": "object",
                    "description": "Backup plan, weekday, and hour when backups is true",
                },
            },
            "required": ["name", "region", "size", "image"],
        },
        "required_scopes": ["write"],
        "scope_options": [
            {
                "scope": "write",
                "label": "Create, change, and delete DigitalOcean resources",
                "capabilities": [
                    "digitalocean.droplets.create",
                    "digitalocean.droplets.delete",
                    "digitalocean.droplets.action",
                    "digitalocean.domains.records.create",
                    "digitalocean.domains.records.update",
                    "digitalocean.domains.records.delete",
                    "digitalocean.apps.create_deployment",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "digitalocean.droplets.delete",
        "provider": "digitalocean",
        "description": "Delete a droplet. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "droplet_id": {
                    "type": "integer",
                    "description": "Droplet ID to delete",
                    "x-enum-from": "digitalocean.droplets.list",
                },
            },
            "required": ["droplet_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "digitalocean.droplets.action",
        "provider": "digitalocean",
        "description": "Perform an action on a droplet (power_on, power_off, reboot, shutdown, etc.)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "droplet_id": {"type": "integer", "description": "Droplet ID"},
                "type": {
                    "type": "string",
                    "enum": [
                        "power_on",
                        "power_off",
                        "reboot",
                        "shutdown",
                        "enable_ipv6",
                        "enable_backups",
                        "disable_backups",
                        "power_cycle",
                        "enable_private_networking",
                        "password_reset",
                        "resize",
                        "rebuild",
                        "rename",
                        "change_kernel",
                        "restore",
                        "change_backup_policy",
                    ],
                    "description": "Action type to perform",
                },
                "size": {
                    "type": "string",
                    "description": "New size slug from digitalocean.sizes.list, for resize",
                },
                "disk": {
                    "type": "boolean",
                    "description": "Also grow the disk on resize. Cannot be reverted",
                },
                "image": {
                    "type": "string",
                    "description": "Image slug or ID for rebuild, or backup image ID for restore",
                },
                "name": {
                    "type": "string",
                    "description": "New hostname, for rename",
                },
                "kernel": {
                    "type": "integer",
                    "description": "Kernel ID from digitalocean.droplets.list_kernels",
                },
                "backup_policy": {
                    "type": "object",
                    "description": "Backup plan, weekday, and hour, for backup actions",
                },
            },
            "required": ["droplet_id", "type"],
        },
        "required_scopes": ["write"],
    },
    # --- Domains ---
    {
        "capability_id": "digitalocean.domains.list",
        "provider": "digitalocean",
        "description": "List all domains",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.domains.get",
        "provider": "digitalocean",
        "description": "Get details of a specific domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_name": {
                    "type": "string",
                    "description": "The domain name (e.g. example.com)",
                },
            },
            "required": ["domain_name"],
        },
        "required_scopes": ["read"],
    },
    # --- DNS Records ---
    {
        "capability_id": "digitalocean.domains.records.list",
        "provider": "digitalocean",
        "description": "List DNS records for a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_name": {"type": "string", "description": "The domain name"},
                "type": {
                    "type": "string",
                    "description": "Filter by record type (A, AAAA, CNAME, MX, TXT, NS, SRV)",
                },
                "name": {"type": "string", "description": "Filter by record name"},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
            "required": ["domain_name"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.domains.records.create",
        "provider": "digitalocean",
        "description": "Create a DNS record for a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_name": {"type": "string", "description": "The domain name"},
                "type": {
                    "type": "string",
                    "enum": ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "CAA"],
                    "description": "Record type",
                },
                "name": {"type": "string", "description": "Record name (e.g. www, @)"},
                "data": {"type": "string", "description": "Record value"},
                "ttl": {"type": "integer", "description": "Time to live in seconds"},
                "priority": {
                    "type": "integer",
                    "description": "Priority (for MX and SRV records)",
                },
                "port": {"type": "integer", "description": "Port (for SRV records)"},
                "weight": {
                    "type": "integer",
                    "description": "Weight (for SRV records)",
                },
            },
            "required": ["domain_name", "type", "name", "data"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "digitalocean.domains.records.update",
        "provider": "digitalocean",
        "description": "Update a DNS record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_name": {"type": "string", "description": "The domain name"},
                "record_id": {"type": "integer", "description": "Record ID to update"},
                "name": {"type": "string", "description": "Updated record name"},
                "data": {"type": "string", "description": "Updated record value"},
                "ttl": {"type": "integer", "description": "Updated TTL"},
                "priority": {"type": "integer", "description": "Updated priority"},
            },
            "required": ["domain_name", "record_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "digitalocean.domains.records.delete",
        "provider": "digitalocean",
        "description": "Delete a DNS record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_name": {"type": "string", "description": "The domain name"},
                "record_id": {"type": "integer", "description": "Record ID to delete"},
            },
            "required": ["domain_name", "record_id"],
        },
        "required_scopes": ["write"],
        "destructive": True,
    },
    # --- Databases ---
    {
        "capability_id": "digitalocean.databases.list",
        "provider": "digitalocean",
        "description": "List managed database clusters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.databases.get",
        "provider": "digitalocean",
        "description": "Get details of a managed database cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "database_id": {
                    "type": "string",
                    "description": "Database cluster UUID",
                },
            },
            "required": ["database_id"],
        },
        "required_scopes": ["read"],
    },
    # --- App Platform ---
    {
        "capability_id": "digitalocean.apps.list",
        "provider": "digitalocean",
        "description": "List App Platform apps",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.apps.get",
        "provider": "digitalocean",
        "description": "Get details of an App Platform app",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": {"type": "string", "description": "App UUID"},
            },
            "required": ["app_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.apps.create_deployment",
        "provider": "digitalocean",
        "description": "Create a new deployment for an App Platform app",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": {"type": "string", "description": "App UUID"},
                "force_build": {
                    "type": "boolean",
                    "description": "Force a rebuild even if no changes detected",
                },
            },
            "required": ["app_id"],
        },
        "required_scopes": ["write"],
    },
    # --- Volumes ---
    {
        "capability_id": "digitalocean.volumes.list",
        "provider": "digitalocean",
        "description": "List block storage volumes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "region": {"type": "string", "description": "Filter by region slug"},
                "name": {
                    "type": "string",
                    "description": "Filter by exact volume name",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.volumes.get",
        "provider": "digitalocean",
        "description": "Get details of a block storage volume",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string", "description": "Volume UUID"},
            },
            "required": ["volume_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Droplet snapshots / actions ---
    {
        "capability_id": "digitalocean.droplets.snapshot",
        "provider": "digitalocean",
        "description": "Snapshot a droplet. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "droplet_id": {
                    "type": "integer",
                    "x-enum-from": "digitalocean.droplets.list",
                },
                "name": {"type": "string", "description": "Optional snapshot name"},
            },
            "required": ["droplet_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "digitalocean.droplets.list_snapshots",
        "provider": "digitalocean",
        "description": "List snapshots of a droplet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "droplet_id": {
                    "type": "integer",
                    "x-enum-from": "digitalocean.droplets.list",
                },
            },
            "required": ["droplet_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Account-level snapshots ---
    {
        "capability_id": "digitalocean.snapshots.list",
        "provider": "digitalocean",
        "description": "List account snapshots (droplet + volume)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_type": {
                    "type": "string",
                    "enum": ["droplet", "volume"],
                    "description": "Filter by resource type",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.snapshots.delete",
        "provider": "digitalocean",
        "description": "Delete a snapshot. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "snapshot_id": {
                    "type": "string",
                    "x-enum-from": "digitalocean.snapshots.list",
                },
            },
            "required": ["snapshot_id"],
        },
        "required_scopes": ["write"],
    },
    # --- Images ---
    {
        "capability_id": "digitalocean.images.list",
        "provider": "digitalocean",
        "description": "List images (distribution, application, or user images)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["distribution", "application", "user"],
                },
                "private": {"type": "boolean"},
                "tag_name": {"type": "string"},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    # --- SSH keys ---
    {
        "capability_id": "digitalocean.ssh_keys.list",
        "provider": "digitalocean",
        "description": "List SSH keys on the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.ssh_keys.create",
        "provider": "digitalocean",
        "description": "Upload an SSH public key. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "public_key": {
                    "type": "string",
                    "description": "OpenSSH public key text",
                },
            },
            "required": ["name", "public_key"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "digitalocean.ssh_keys.delete",
        "provider": "digitalocean",
        "description": "Delete an SSH key. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ssh_key_id": {
                    "type": "string",
                    "description": "SSH key ID or fingerprint",
                    "x-enum-from": "digitalocean.ssh_keys.list",
                },
            },
            "required": ["ssh_key_id"],
        },
        "required_scopes": ["write"],
    },
    # --- Resolvers ---
    {
        "capability_id": "digitalocean.regions.list",
        "provider": "digitalocean",
        "description": "List DigitalOcean regions (resolver)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.sizes.list",
        "provider": "digitalocean",
        "description": "List droplet sizes (resolver)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    # --- Database extras ---
    {
        "capability_id": "digitalocean.databases.list_firewall_rules",
        "provider": "digitalocean",
        "description": "List trusted sources (firewall rules) on a database cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "database_id": {
                    "type": "string",
                    "x-enum-from": "digitalocean.databases.list",
                },
            },
            "required": ["database_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.databases.list_backups",
        "provider": "digitalocean",
        "description": "List backups for a database cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "database_id": {
                    "type": "string",
                    "x-enum-from": "digitalocean.databases.list",
                },
            },
            "required": ["database_id"],
        },
        "required_scopes": ["read"],
    },
    # --- App Platform extras ---
    {
        "capability_id": "digitalocean.apps.list_deployments",
        "provider": "digitalocean",
        "description": "List deployments for an App Platform app",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": {"type": "string", "x-enum-from": "digitalocean.apps.list"},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
            "required": ["app_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.apps.get_deployment",
        "provider": "digitalocean",
        "description": "Get a specific App Platform deployment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": {"type": "string", "x-enum-from": "digitalocean.apps.list"},
                "deployment_id": {"type": "string"},
            },
            "required": ["app_id", "deployment_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.apps.get_logs",
        "provider": "digitalocean",
        "description": "Get aggregate or component logs for an App Platform deployment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": {"type": "string", "x-enum-from": "digitalocean.apps.list"},
                "deployment_id": {"type": "string"},
                "component_name": {"type": "string"},
                "type": {
                    "type": "string",
                    "enum": ["BUILD", "DEPLOY", "RUN"],
                    "description": "Log type",
                },
            },
            "required": ["app_id", "deployment_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Kubernetes (DOKS) ---
    {
        "capability_id": "digitalocean.kubernetes.list_clusters",
        "provider": "digitalocean",
        "description": "List DigitalOcean Kubernetes (DOKS) clusters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.kubernetes.get_cluster",
        "provider": "digitalocean",
        "description": "Get a DOKS cluster",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_id": {
                    "type": "string",
                    "x-enum-from": "digitalocean.kubernetes.list_clusters",
                },
            },
            "required": ["cluster_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.kubernetes.get_kubeconfig",
        "provider": "digitalocean",
        "description": "Download kubeconfig for a DOKS cluster (credentials scrubbed from response)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_id": {
                    "type": "string",
                    "x-enum-from": "digitalocean.kubernetes.list_clusters",
                },
                "expiry_seconds": {"type": "integer", "minimum": 60, "maximum": 86400},
            },
            "required": ["cluster_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.kubernetes.delete_cluster",
        "provider": "digitalocean",
        "description": "Delete a DOKS cluster. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cluster_id": {
                    "type": "string",
                    "x-enum-from": "digitalocean.kubernetes.list_clusters",
                },
            },
            "required": ["cluster_id"],
        },
        "required_scopes": ["write"],
    },
    # --- Load Balancers ---
    {
        "capability_id": "digitalocean.load_balancers.list",
        "provider": "digitalocean",
        "description": "List load balancers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "digitalocean.load_balancers.get",
        "provider": "digitalocean",
        "description": "Get a load balancer",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "lb_id": {
                    "type": "string",
                    "x-enum-from": "digitalocean.load_balancers.list",
                },
            },
            "required": ["lb_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Actions ---
    {
        "capability_id": "digitalocean.actions.get",
        "provider": "digitalocean",
        "description": "Poll a DigitalOcean action by ID (for tracking async operations)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": {"type": "integer"},
            },
            "required": ["action_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Projects ---
    {
        "capability_id": "digitalocean.projects.list",
        "provider": "digitalocean",
        "description": "List projects",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 20,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": ["read"],
    },
]


def _cap(
    capability_id,
    description,
    properties=None,
    required=None,
    write=False,
    destructive=None,
):
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "digitalocean",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": ["write" if write else "read"],
    }
    if write:
        cap["destructive"] = write if destructive is None else destructive
    return cap


def _paged(**properties):
    return {
        **properties,
        "per_page": {
            "type": "integer",
            "minimum": 1,
            "maximum": 200,
            "default": 20,
            "description": "Results per page, up to 200",
        },
        "page": {
            "type": "integer",
            "minimum": 1,
            "default": 1,
            "description": "Page number to fetch, starting at 1",
        },
    }


def _ref(type_, description, source=None, **extra):
    prop = {"type": type_, "description": description, **extra}
    if source:
        prop["x-enum-from"] = source
    return prop


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _bool(description):
    return {"type": "boolean", "description": description}


def _obj(description):
    return {"type": "object", "description": description}


def _arr(description, items=None):
    return {
        "type": "array",
        "items": items or {"type": "string"},
        "description": description,
    }


_DROPLET_ID = _ref(
    "integer",
    "Droplet ID from digitalocean.droplets.list",
    "digitalocean.droplets.list",
)
_IMAGE_ID = _ref(
    "integer", "Image ID from digitalocean.images.list", "digitalocean.images.list"
)
_ACTION_ID = _int("Action ID returned when the action was started")
_DOMAIN = _ref(
    "string", "Domain name from digitalocean.domains.list", "digitalocean.domains.list"
)
_FIREWALL_ID = _ref(
    "string",
    "Firewall ID from digitalocean.firewalls.list",
    "digitalocean.firewalls.list",
)
_RESERVED_IP = _ref(
    "string",
    "Reserved IPv4 address from digitalocean.reserved_ips.list",
    "digitalocean.reserved_ips.list",
)
_RESERVED_IPV6 = _ref(
    "string",
    "Reserved IPv6 address from digitalocean.reserved_ipv6.list",
    "digitalocean.reserved_ipv6.list",
)
_VPC_ID = _ref("string", "VPC ID from digitalocean.vpcs.list", "digitalocean.vpcs.list")
_PEERING_ID = _ref(
    "string",
    "VPC peering ID from digitalocean.vpc_peerings.list",
    "digitalocean.vpc_peerings.list",
)
_NAT_ID = _ref(
    "string",
    "NAT gateway ID from digitalocean.nat_gateways.list",
    "digitalocean.nat_gateways.list",
)
_TAG = _ref("string", "Tag name from digitalocean.tags.list", "digitalocean.tags.list")
_VOLUME_ID = _ref(
    "string", "Volume ID from digitalocean.volumes.list", "digitalocean.volumes.list"
)
_LB_ID = _ref(
    "string",
    "Load balancer ID from digitalocean.load_balancers.list",
    "digitalocean.load_balancers.list",
)
_CERT_ID = _ref(
    "string",
    "Certificate ID from digitalocean.certificates.list",
    "digitalocean.certificates.list",
)
_CLUSTER_ID = _ref(
    "string",
    "Cluster ID from digitalocean.kubernetes.list_clusters",
    "digitalocean.kubernetes.list_clusters",
)
_NODE_POOL_ID = _ref(
    "string",
    "Node pool ID from digitalocean.kubernetes.list_node_pools",
    "digitalocean.kubernetes.list_node_pools",
)
_PROJECT_ID = _ref(
    "string", "Project ID from digitalocean.projects.list", "digitalocean.projects.list"
)
_POOL_ID = _ref(
    "string",
    "Autoscale pool ID from digitalocean.autoscale_pools.list",
    "digitalocean.autoscale_pools.list",
)
_REGION = _str("Region slug from digitalocean.regions.list, such as nyc3")
_DROPLET_IDS = _arr("Droplet IDs from digitalocean.droplets.list", {"type": "integer"})
_TAGS = _arr("Tag names to apply")
_RULES = {
    "type": "array",
    "items": {"type": "object"},
    "description": "Rule objects with protocol, ports, and sources or destinations",
}
_URNS = _arr("Resource URNs, such as do:droplet:123456")

CAPABILITIES += [
    # --- Account-level actions ---
    _cap(
        "digitalocean.actions.list", "List all actions taken on the account", _paged()
    ),
    # --- SSH key extras ---
    _cap(
        "digitalocean.ssh_keys.get",
        "Get an SSH key by ID or fingerprint",
        {
            "ssh_key_id": _ref(
                "string",
                "SSH key ID or fingerprint from digitalocean.ssh_keys.list",
                "digitalocean.ssh_keys.list",
            )
        },
        ["ssh_key_id"],
    ),
    _cap(
        "digitalocean.ssh_keys.update",
        "Rename an SSH key",
        {
            "ssh_key_id": _ref(
                "string",
                "SSH key ID or fingerprint from digitalocean.ssh_keys.list",
                "digitalocean.ssh_keys.list",
            ),
            "name": _str("New display name for the key"),
        },
        ["ssh_key_id", "name"],
        write=True,
    ),
    # --- Snapshot extras ---
    _cap(
        "digitalocean.snapshots.get",
        "Get a droplet or volume snapshot",
        {
            "snapshot_id": _ref(
                "string",
                "Snapshot ID from digitalocean.snapshots.list",
                "digitalocean.snapshots.list",
            )
        },
        ["snapshot_id"],
    ),
    # --- Image extras ---
    _cap(
        "digitalocean.images.get",
        "Get an image by ID or public slug",
        {"image_id": _str("Image ID or slug from digitalocean.images.list")},
        ["image_id"],
    ),
    _cap(
        "digitalocean.images.create",
        "Import a custom image from a public URL",
        {
            "name": _str("Display name for the image"),
            "url": _str("Public URL of a raw, qcow2, vhdx, vdi, or vmdk image file"),
            "region": _REGION,
            "distribution": _str("Distribution name, such as Ubuntu"),
            "description": _str("Free text description of the image"),
            "tags": _TAGS,
        },
        ["name", "url", "region"],
        write=True,
    ),
    _cap(
        "digitalocean.images.update",
        "Update the name, distribution, or description of a custom image",
        {
            "image_id": _IMAGE_ID,
            "name": _str("New display name"),
            "distribution": _str("New distribution name"),
            "description": _str("New description"),
        },
        ["image_id"],
        write=True,
    ),
    _cap(
        "digitalocean.images.delete",
        "Delete a snapshot, backup, or custom image",
        {"image_id": _IMAGE_ID},
        ["image_id"],
        write=True,
    ),
    _cap(
        "digitalocean.images.action",
        "Transfer an image to another region or convert a backup to a snapshot",
        {
            "image_id": _IMAGE_ID,
            "type": _str("Action to run", enum=["transfer", "convert"]),
            "region": _str(
                "Target region slug for transfer, from digitalocean.regions.list"
            ),
        },
        ["image_id", "type"],
        write=True,
    ),
    _cap(
        "digitalocean.images.list_actions",
        "List actions taken on an image",
        _paged(image_id=_IMAGE_ID),
        ["image_id"],
    ),
    _cap(
        "digitalocean.images.get_action",
        "Get one action taken on an image",
        {"image_id": _IMAGE_ID, "action_id": _ACTION_ID},
        ["image_id", "action_id"],
    ),
    # --- 1-Click applications ---
    _cap(
        "digitalocean.one_clicks.list",
        "List 1-Click Marketplace applications",
        {"type": _str("Filter by application type", enum=["droplet", "kubernetes"])},
    ),
    _cap(
        "digitalocean.one_clicks.install_kubernetes",
        "Install Kubernetes 1-Click applications on a cluster",
        {
            "addon_slugs": _arr("1-Click slugs from digitalocean.one_clicks.list"),
            "cluster_uuid": _ref(
                "string",
                "Cluster ID from digitalocean.kubernetes.list_clusters",
                "digitalocean.kubernetes.list_clusters",
            ),
        },
        ["addon_slugs", "cluster_uuid"],
        write=True,
    ),
    # --- Droplet extras ---
    _cap(
        "digitalocean.droplets.list_actions",
        "List actions taken on a droplet",
        _paged(droplet_id=_DROPLET_ID),
        ["droplet_id"],
    ),
    _cap(
        "digitalocean.droplets.get_action",
        "Get one action taken on a droplet",
        {"droplet_id": _DROPLET_ID, "action_id": _ACTION_ID},
        ["droplet_id", "action_id"],
    ),
    _cap(
        "digitalocean.droplets.action_by_tag",
        "Run an action on every droplet that has a tag",
        {
            "tag_name": _TAG,
            "type": _str(
                "Action to run on each droplet",
                enum=[
                    "enable_backups",
                    "disable_backups",
                    "power_cycle",
                    "power_on",
                    "power_off",
                    "shutdown",
                    "enable_ipv6",
                    "enable_private_networking",
                    "snapshot",
                ],
            ),
            "name": _str("Snapshot name, used only by the snapshot action"),
        },
        ["tag_name", "type"],
        write=True,
    ),
    _cap(
        "digitalocean.droplets.delete_by_tag",
        "Delete every droplet that has a tag",
        {"tag_name": _TAG},
        ["tag_name"],
        write=True,
    ),
    _cap(
        "digitalocean.droplets.list_backups",
        "List backup images of a droplet with their size, region, and creation time",
        _paged(droplet_id=_DROPLET_ID),
        ["droplet_id"],
    ),
    _cap(
        "digitalocean.droplets.get_backup_policy",
        "Get a droplet's backup plan, weekday, hour, and next backup window",
        {"droplet_id": _DROPLET_ID},
        ["droplet_id"],
    ),
    _cap(
        "digitalocean.droplets.list_backup_policies",
        "List backup policies for all droplets on the account",
        _paged(),
    ),
    _cap(
        "digitalocean.droplets.list_supported_backup_policies",
        "List the backup policies droplets support",
    ),
    _cap(
        "digitalocean.droplets.list_kernels",
        "List kernels available to a droplet",
        _paged(droplet_id=_DROPLET_ID),
        ["droplet_id"],
    ),
    _cap(
        "digitalocean.droplets.list_firewalls",
        "List cloud firewalls applied to a droplet",
        _paged(droplet_id=_DROPLET_ID),
        ["droplet_id"],
    ),
    _cap(
        "digitalocean.droplets.list_neighbors",
        "List droplets that share a physical host with a droplet",
        {"droplet_id": _DROPLET_ID},
        ["droplet_id"],
    ),
    _cap(
        "digitalocean.droplets.list_neighbor_ids",
        "List groups of droplet IDs that share physical hosts",
    ),
    _cap(
        "digitalocean.droplets.list_associated_resources",
        "List snapshots, volumes, and reserved IPs that can be destroyed with a droplet",
        {"droplet_id": _DROPLET_ID},
        ["droplet_id"],
    ),
    _cap(
        "digitalocean.droplets.destroy_with_resources",
        "Destroy a droplet and the chosen associated resources",
        {
            "droplet_id": _DROPLET_ID,
            "reserved_ips": _arr(
                "Reserved IPs from list_associated_resources to release"
            ),
            "floating_ips": _arr(
                "Floating IPs from list_associated_resources to release"
            ),
            "snapshots": _arr("Snapshot IDs from list_associated_resources to delete"),
            "volumes": _arr("Volume IDs from list_associated_resources to delete"),
            "volume_snapshots": _arr(
                "Volume snapshot IDs from list_associated_resources to delete"
            ),
        },
        ["droplet_id"],
        write=True,
    ),
    _cap(
        "digitalocean.droplets.destroy_with_all_resources",
        "Destroy a droplet and every associated resource. Cannot be undone",
        {"droplet_id": _DROPLET_ID},
        ["droplet_id"],
        write=True,
    ),
    _cap(
        "digitalocean.droplets.get_destroy_status",
        "Check the status of a destroy with associated resources request",
        {"droplet_id": _DROPLET_ID},
        ["droplet_id"],
    ),
    _cap(
        "digitalocean.droplets.retry_destroy",
        "Retry a failed destroy with associated resources request",
        {"droplet_id": _DROPLET_ID},
        ["droplet_id"],
        write=True,
    ),
    # --- Droplet autoscale pools ---
    _cap(
        "digitalocean.autoscale_pools.list",
        "List droplet autoscale pools",
        _paged(name=_str("Filter by exact pool name")),
    ),
    _cap(
        "digitalocean.autoscale_pools.create",
        "Create a droplet autoscale pool",
        {
            "name": _str("Name for the pool"),
            "config": _obj(
                "Scaling config with target_number_instances or min and max"
            ),
            "droplet_template": _obj(
                "Droplet template with size, region, image, ssh_keys"
            ),
        },
        ["name", "config", "droplet_template"],
        write=True,
    ),
    _cap(
        "digitalocean.autoscale_pools.get",
        "Get a droplet autoscale pool",
        {"autoscale_pool_id": _POOL_ID},
        ["autoscale_pool_id"],
    ),
    _cap(
        "digitalocean.autoscale_pools.update",
        "Replace the config and template of a droplet autoscale pool",
        {
            "autoscale_pool_id": _POOL_ID,
            "name": _str("Name for the pool"),
            "config": _obj(
                "Scaling config with target_number_instances or min and max"
            ),
            "droplet_template": _obj(
                "Droplet template with size, region, image, ssh_keys"
            ),
        },
        ["autoscale_pool_id", "name", "config", "droplet_template"],
        write=True,
    ),
    _cap(
        "digitalocean.autoscale_pools.delete",
        "Delete an autoscale pool and its droplets",
        {"autoscale_pool_id": _POOL_ID},
        ["autoscale_pool_id"],
        write=True,
    ),
    _cap(
        "digitalocean.autoscale_pools.delete_with_droplets",
        "Delete an autoscale pool with its droplets and associated resources. Cannot be undone",
        {"autoscale_pool_id": _POOL_ID},
        ["autoscale_pool_id"],
        write=True,
    ),
    _cap(
        "digitalocean.autoscale_pools.list_members",
        "List droplets in an autoscale pool",
        _paged(autoscale_pool_id=_POOL_ID),
        ["autoscale_pool_id"],
    ),
    _cap(
        "digitalocean.autoscale_pools.list_history",
        "List scaling events of an autoscale pool",
        _paged(autoscale_pool_id=_POOL_ID),
        ["autoscale_pool_id"],
    ),
    # --- Domain extras ---
    _cap(
        "digitalocean.domains.create",
        "Add a domain to DigitalOcean DNS",
        {
            "name": _str("Domain name to add, such as example.com"),
            "ip_address": _str("Optional IPv4 address for an apex A record"),
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.domains.delete",
        "Remove a domain and all its records from DigitalOcean DNS",
        {"domain_name": _DOMAIN},
        ["domain_name"],
        write=True,
    ),
    _cap(
        "digitalocean.domains.records.get",
        "Get one DNS record of a domain",
        {
            "domain_name": _DOMAIN,
            "record_id": _int("Record ID from digitalocean.domains.records.list"),
        },
        ["domain_name", "record_id"],
    ),
    # --- Firewalls ---
    _cap("digitalocean.firewalls.list", "List cloud firewalls", _paged()),
    _cap(
        "digitalocean.firewalls.create",
        "Create a cloud firewall",
        {
            "name": _str("Name for the firewall"),
            "inbound_rules": _RULES,
            "outbound_rules": _RULES,
            "droplet_ids": _DROPLET_IDS,
            "tags": _arr("Tag names whose droplets get this firewall"),
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.firewalls.get",
        "Get a cloud firewall",
        {"firewall_id": _FIREWALL_ID},
        ["firewall_id"],
    ),
    _cap(
        "digitalocean.firewalls.update",
        "Replace the full configuration of a cloud firewall",
        {
            "firewall_id": _FIREWALL_ID,
            "name": _str("Name for the firewall"),
            "inbound_rules": _RULES,
            "outbound_rules": _RULES,
            "droplet_ids": _DROPLET_IDS,
            "tags": _arr("Tag names whose droplets get this firewall"),
        },
        ["firewall_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.firewalls.delete",
        "Delete a cloud firewall",
        {"firewall_id": _FIREWALL_ID},
        ["firewall_id"],
        write=True,
    ),
    _cap(
        "digitalocean.firewalls.add_droplets",
        "Apply a cloud firewall to droplets",
        {"firewall_id": _FIREWALL_ID, "droplet_ids": _DROPLET_IDS},
        ["firewall_id", "droplet_ids"],
        write=True,
    ),
    _cap(
        "digitalocean.firewalls.remove_droplets",
        "Remove droplets from a cloud firewall",
        {"firewall_id": _FIREWALL_ID, "droplet_ids": _DROPLET_IDS},
        ["firewall_id", "droplet_ids"],
        write=True,
    ),
    _cap(
        "digitalocean.firewalls.add_tags",
        "Apply a cloud firewall to every droplet with the given tags",
        {
            "firewall_id": _FIREWALL_ID,
            "tags": _arr("Tag names from digitalocean.tags.list"),
        },
        ["firewall_id", "tags"],
        write=True,
    ),
    _cap(
        "digitalocean.firewalls.remove_tags",
        "Remove tags from a cloud firewall",
        {
            "firewall_id": _FIREWALL_ID,
            "tags": _arr("Tag names from digitalocean.tags.list"),
        },
        ["firewall_id", "tags"],
        write=True,
    ),
    _cap(
        "digitalocean.firewalls.add_rules",
        "Add inbound or outbound rules to a cloud firewall",
        {
            "firewall_id": _FIREWALL_ID,
            "inbound_rules": _RULES,
            "outbound_rules": _RULES,
        },
        ["firewall_id"],
        write=True,
    ),
    _cap(
        "digitalocean.firewalls.remove_rules",
        "Remove inbound or outbound rules from a cloud firewall",
        {
            "firewall_id": _FIREWALL_ID,
            "inbound_rules": _RULES,
            "outbound_rules": _RULES,
        },
        ["firewall_id"],
        write=True,
    ),
    # --- Reserved IPs ---
    _cap("digitalocean.reserved_ips.list", "List reserved IPv4 addresses", _paged()),
    _cap(
        "digitalocean.reserved_ips.create",
        "Reserve an IPv4 address for a droplet or a region",
        {
            "droplet_id": _ref(
                "integer",
                "Droplet ID from digitalocean.droplets.list to assign the IP to",
                "digitalocean.droplets.list",
            ),
            "region": _str("Region slug to reserve in when no droplet is given"),
            "project_id": _ref(
                "string",
                "Project ID from digitalocean.projects.list to place the IP in",
                "digitalocean.projects.list",
            ),
        },
        write=True,
    ),
    _cap(
        "digitalocean.reserved_ips.get",
        "Get a reserved IPv4 address",
        {"reserved_ip": _RESERVED_IP},
        ["reserved_ip"],
    ),
    _cap(
        "digitalocean.reserved_ips.delete",
        "Release a reserved IPv4 address",
        {"reserved_ip": _RESERVED_IP},
        ["reserved_ip"],
        write=True,
    ),
    _cap(
        "digitalocean.reserved_ips.action",
        "Assign a reserved IPv4 address to a droplet or unassign it",
        {
            "reserved_ip": _RESERVED_IP,
            "type": _str("Action to run", enum=["assign", "unassign"]),
            "droplet_id": _ref(
                "integer",
                "Droplet ID from digitalocean.droplets.list, needed for assign",
                "digitalocean.droplets.list",
            ),
        },
        ["reserved_ip", "type"],
        write=True,
    ),
    _cap(
        "digitalocean.reserved_ips.list_actions",
        "List actions taken on a reserved IPv4 address",
        _paged(reserved_ip=_RESERVED_IP),
        ["reserved_ip"],
    ),
    _cap(
        "digitalocean.reserved_ips.get_action",
        "Get one action taken on a reserved IPv4 address",
        {"reserved_ip": _RESERVED_IP, "action_id": _ACTION_ID},
        ["reserved_ip", "action_id"],
    ),
    _cap("digitalocean.reserved_ipv6.list", "List reserved IPv6 addresses", _paged()),
    _cap(
        "digitalocean.reserved_ipv6.create",
        "Reserve an IPv6 address in a region",
        {"region_slug": _REGION},
        ["region_slug"],
        write=True,
    ),
    _cap(
        "digitalocean.reserved_ipv6.get",
        "Get a reserved IPv6 address",
        {"reserved_ipv6": _RESERVED_IPV6},
        ["reserved_ipv6"],
    ),
    _cap(
        "digitalocean.reserved_ipv6.delete",
        "Release a reserved IPv6 address",
        {"reserved_ipv6": _RESERVED_IPV6},
        ["reserved_ipv6"],
        write=True,
    ),
    _cap(
        "digitalocean.reserved_ipv6.action",
        "Assign a reserved IPv6 address to a droplet or unassign it",
        {
            "reserved_ipv6": _RESERVED_IPV6,
            "type": _str("Action to run", enum=["assign", "unassign"]),
            "droplet_id": _ref(
                "integer",
                "Droplet ID from digitalocean.droplets.list, needed for assign",
                "digitalocean.droplets.list",
            ),
        },
        ["reserved_ipv6", "type"],
        write=True,
    ),
    # --- VPCs ---
    _cap("digitalocean.vpcs.list", "List VPC networks", _paged()),
    _cap(
        "digitalocean.vpcs.create",
        "Create a VPC network",
        {
            "name": _str("Name for the VPC"),
            "region": _REGION,
            "description": _str("Free text description"),
            "ip_range": _str(
                "Private IPv4 range in CIDR notation, such as 10.10.10.0/24"
            ),
        },
        ["name", "region"],
        write=True,
    ),
    _cap("digitalocean.vpcs.get", "Get a VPC network", {"vpc_id": _VPC_ID}, ["vpc_id"]),
    _cap(
        "digitalocean.vpcs.update",
        "Update the name, description, or default flag of a VPC",
        {
            "vpc_id": _VPC_ID,
            "name": _str("New name"),
            "description": _str("New description"),
            "default": _bool("Make this the default VPC for its region"),
        },
        ["vpc_id"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.delete",
        "Delete an empty VPC network",
        {"vpc_id": _VPC_ID},
        ["vpc_id"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.list_members",
        "List resources in a VPC network",
        _paged(
            vpc_id=_VPC_ID,
            resource_type=_str("Filter by resource type, such as droplet"),
        ),
        ["vpc_id"],
    ),
    _cap(
        "digitalocean.vpcs.list_peerings",
        "List peerings of a VPC network",
        _paged(vpc_id=_VPC_ID),
        ["vpc_id"],
    ),
    _cap(
        "digitalocean.vpcs.create_peering",
        "Peer a VPC network with another VPC",
        {
            "vpc_id": _VPC_ID,
            "name": _str("Name for the peering"),
            "peer_vpc_id": _ref(
                "string",
                "Second VPC ID from digitalocean.vpcs.list",
                "digitalocean.vpcs.list",
            ),
        },
        ["vpc_id", "name", "peer_vpc_id"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.update_peering",
        "Rename a peering of a VPC network",
        {"vpc_id": _VPC_ID, "vpc_peering_id": _PEERING_ID, "name": _str("New name")},
        ["vpc_id", "vpc_peering_id", "name"],
        write=True,
    ),
    # --- VPC peerings ---
    _cap(
        "digitalocean.vpc_peerings.list",
        "List VPC peerings on the account",
        _paged(region=_str("Filter by region slug")),
    ),
    _cap(
        "digitalocean.vpc_peerings.create",
        "Create a peering between two VPC networks",
        {
            "name": _str("Name for the peering"),
            "vpc_ids": _arr("Exactly two VPC IDs from digitalocean.vpcs.list"),
        },
        ["name", "vpc_ids"],
        write=True,
    ),
    _cap(
        "digitalocean.vpc_peerings.get",
        "Get a VPC peering with its two VPC IDs and status",
        {"vpc_peering_id": _PEERING_ID},
        ["vpc_peering_id"],
    ),
    _cap(
        "digitalocean.vpc_peerings.update",
        "Rename a VPC peering",
        {"vpc_peering_id": _PEERING_ID, "name": _str("New name")},
        ["vpc_peering_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.vpc_peerings.delete",
        "Delete a VPC peering. Traffic between the two VPCs stops",
        {"vpc_peering_id": _PEERING_ID},
        ["vpc_peering_id"],
        write=True,
    ),
    # --- VPC NAT gateways ---
    _cap(
        "digitalocean.nat_gateways.list",
        "List VPC NAT gateways",
        _paged(
            state=_str("Filter by state, such as ACTIVE"),
            region=_str("Filter by region slug"),
            type=_str("Filter by gateway type, such as PUBLIC"),
            name=_str("Filter by gateway name"),
        ),
    ),
    _cap(
        "digitalocean.nat_gateways.create",
        "Create a VPC NAT gateway",
        {
            "name": _str("Name for the gateway"),
            "type": _str("Gateway type, defaults to PUBLIC", enum=["PUBLIC"]),
            "region": _REGION,
            "size": _int("Gateway size unit, starting at 1"),
            "vpcs": {
                "type": "array",
                "items": {"type": "object"},
                "description": "VPC objects with vpc_uuid and optional default_gateway",
            },
            "udp_timeout_seconds": _int("UDP connection timeout in seconds"),
            "icmp_timeout_seconds": _int("ICMP connection timeout in seconds"),
            "tcp_timeout_seconds": _int("TCP connection timeout in seconds"),
            "egresses": _obj("Egress config, such as public_gateways"),
        },
        ["name", "region", "size", "vpcs"],
        write=True,
    ),
    _cap(
        "digitalocean.nat_gateways.get",
        "Get a VPC NAT gateway",
        {"nat_gateway_id": _NAT_ID},
        ["nat_gateway_id"],
    ),
    _cap(
        "digitalocean.nat_gateways.update",
        "Update the name, size, or timeouts of a VPC NAT gateway",
        {
            "nat_gateway_id": _NAT_ID,
            "name": _str("Name for the gateway"),
            "size": _int("Gateway size unit, starting at 1"),
            "udp_timeout_seconds": _int("UDP connection timeout in seconds"),
            "icmp_timeout_seconds": _int("ICMP connection timeout in seconds"),
            "tcp_timeout_seconds": _int("TCP connection timeout in seconds"),
        },
        ["nat_gateway_id", "name", "size"],
        write=True,
    ),
    _cap(
        "digitalocean.nat_gateways.delete",
        "Delete a VPC NAT gateway",
        {"nat_gateway_id": _NAT_ID},
        ["nat_gateway_id"],
        write=True,
    ),
    # --- Tags ---
    _cap("digitalocean.tags.list", "List tags and the resources they cover", _paged()),
    _cap(
        "digitalocean.tags.create",
        "Create a tag",
        {"name": _str("Tag name, letters, numbers, colons, dashes, and underscores")},
        ["name"],
        write=True,
    ),
    _cap("digitalocean.tags.get", "Get a tag", {"tag_name": _TAG}, ["tag_name"]),
    _cap(
        "digitalocean.tags.delete",
        "Delete a tag and remove it from all resources",
        {"tag_name": _TAG},
        ["tag_name"],
        write=True,
    ),
    _cap(
        "digitalocean.tags.tag_resources",
        "Apply a tag to resources",
        {
            "tag_name": _TAG,
            "resources": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Objects with resource_id and resource_type, such as droplet",
            },
        },
        ["tag_name", "resources"],
        write=True,
    ),
    _cap(
        "digitalocean.tags.untag_resources",
        "Remove a tag from resources",
        {
            "tag_name": _TAG,
            "resources": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Objects with resource_id and resource_type, such as droplet",
            },
        },
        ["tag_name", "resources"],
        write=True,
    ),
    # --- Volume extras ---
    _cap(
        "digitalocean.volumes.create",
        "Create a block storage volume, optionally from a snapshot",
        {
            "name": _str("Name for the volume, lowercase letters, numbers, and dashes"),
            "size_gigabytes": _int("Size in GiB"),
            "region": _str("Region slug, required unless snapshot_id is given"),
            "snapshot_id": _str("Volume snapshot ID from digitalocean.snapshots.list"),
            "description": _str("Free text description"),
            "filesystem_type": _str("Filesystem to format with", enum=["ext4", "xfs"]),
            "filesystem_label": _str("Filesystem label"),
            "tags": _TAGS,
        },
        ["name", "size_gigabytes"],
        write=True,
    ),
    _cap(
        "digitalocean.volumes.delete",
        "Delete a detached block storage volume",
        {"volume_id": _VOLUME_ID},
        ["volume_id"],
        write=True,
    ),
    _cap(
        "digitalocean.volumes.delete_by_name",
        "Delete a detached block storage volume by name and region",
        {"name": _str("Volume name from digitalocean.volumes.list"), "region": _REGION},
        ["name", "region"],
        write=True,
    ),
    _cap(
        "digitalocean.volumes.list_snapshots",
        "List snapshots of a volume",
        _paged(volume_id=_VOLUME_ID),
        ["volume_id"],
    ),
    _cap(
        "digitalocean.volumes.create_snapshot",
        "Snapshot a block storage volume",
        {"volume_id": _VOLUME_ID, "name": _str("Name for the snapshot"), "tags": _TAGS},
        ["volume_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.volumes.get_snapshot",
        "Get a volume snapshot",
        {"snapshot_id": _str("Snapshot ID from digitalocean.volumes.list_snapshots")},
        ["snapshot_id"],
    ),
    _cap(
        "digitalocean.volumes.delete_snapshot",
        "Delete a volume snapshot",
        {"snapshot_id": _str("Snapshot ID from digitalocean.volumes.list_snapshots")},
        ["snapshot_id"],
        write=True,
    ),
    _cap(
        "digitalocean.volumes.action",
        "Attach, detach, or resize a volume by ID",
        {
            "volume_id": _VOLUME_ID,
            "type": _str("Action to run", enum=["attach", "detach", "resize"]),
            "droplet_id": _ref(
                "integer",
                "Droplet ID from digitalocean.droplets.list, needed for attach and detach",
                "digitalocean.droplets.list",
            ),
            "size_gigabytes": _int("New size in GiB, needed for resize"),
            "region": _str("Region slug of the volume"),
            "tags": _TAGS,
        },
        ["volume_id", "type"],
        write=True,
    ),
    _cap(
        "digitalocean.volumes.action_by_name",
        "Attach or detach a volume by name and region",
        {
            "volume_name": _str("Volume name from digitalocean.volumes.list"),
            "region": _REGION,
            "type": _str("Action to run", enum=["attach", "detach"]),
            "droplet_id": _DROPLET_ID,
            "tags": _TAGS,
        },
        ["volume_name", "region", "type", "droplet_id"],
        write=True,
    ),
    _cap(
        "digitalocean.volumes.list_actions",
        "List actions taken on a volume",
        _paged(volume_id=_VOLUME_ID),
        ["volume_id"],
    ),
    _cap(
        "digitalocean.volumes.get_action",
        "Get one action taken on a volume",
        {"volume_id": _VOLUME_ID, "action_id": _ACTION_ID},
        ["volume_id", "action_id"],
    ),
]

_LB_PROPERTIES = {
    "name": _str("Name for the load balancer"),
    "region": _REGION,
    "size": _str("Size slug for regional load balancers, such as lb-small"),
    "size_unit": _int("Number of nodes, 1 to 200"),
    "type": _str("Load balancer type", enum=["REGIONAL", "REGIONAL_NETWORK", "GLOBAL"]),
    "network": _str("Network visibility", enum=["EXTERNAL", "INTERNAL"]),
    "network_stack": _str("IP stack", enum=["IPV4", "DUALSTACK"]),
    "algorithm": _str("Balancing algorithm", enum=["round_robin", "least_connections"]),
    "forwarding_rules": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Rules with entry and target protocol and port",
    },
    "health_check": _obj("Health check with protocol, port, path, and thresholds"),
    "sticky_sessions": _obj("Sticky session config with type and cookie settings"),
    "redirect_http_to_https": _bool("Redirect HTTP traffic to HTTPS"),
    "enable_proxy_protocol": _bool("Send PROXY protocol headers to backends"),
    "enable_backend_keepalive": _bool("Keep backend connections alive"),
    "http_idle_timeout_seconds": _int("HTTP idle timeout in seconds, 30 to 600"),
    "disable_lets_encrypt_dns_records": _bool(
        "Skip DNS records for Let's Encrypt certs"
    ),
    "firewall": _obj("Firewall config with allow and deny lists"),
    "droplet_ids": _DROPLET_IDS,
    "tag": _str("Tag whose droplets receive traffic, instead of droplet_ids"),
    "vpc_uuid": _str("VPC ID from digitalocean.vpcs.list"),
    "project_id": _str("Project ID from digitalocean.projects.list"),
    "domains": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Domain objects for global load balancers",
    },
    "glb_settings": _obj("Global load balancer settings"),
    "target_load_balancer_ids": _arr("Regional load balancer IDs behind a global one"),
    "tls_cipher_policy": _str("TLS cipher policy", enum=["DEFAULT", "STRONG"]),
}

_KUBE_PROPERTIES = {
    "tags": _TAGS,
    "maintenance_policy": _obj("Maintenance window with start_time and day"),
    "auto_upgrade": _bool("Upgrade patch versions automatically"),
    "surge_upgrade": _bool("Add surge nodes during upgrades"),
    "ha": _bool("Run a highly available control plane"),
    "control_plane_firewall": _obj(
        "Control plane firewall with enabled and allowed_addresses"
    ),
    "cluster_autoscaler_configuration": _obj("Cluster autoscaler tuning"),
}

_NODE_POOL_PROPERTIES = {
    "tags": _TAGS,
    "labels": _obj("Kubernetes labels to apply to nodes"),
    "taints": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Taints with key, value, and effect",
    },
    "auto_scale": _bool("Enable node pool autoscaling"),
    "min_nodes": _int("Minimum nodes when autoscaling"),
    "max_nodes": _int("Maximum nodes when autoscaling"),
}

_PROJECT_PURPOSE = _str(
    "Purpose, such as Web Application or Operational / Developer tooling"
)
_PROJECT_ENV = _str(
    "Deployment environment", enum=["Development", "Staging", "Production"]
)

CAPABILITIES += [
    # --- Load balancer extras ---
    _cap(
        "digitalocean.load_balancers.create",
        "Create a load balancer in a region with forwarding rules and target droplets or a tag",
        _LB_PROPERTIES,
        ["name", "forwarding_rules"],
        write=True,
    ),
    _cap(
        "digitalocean.load_balancers.update",
        "Replace the full configuration of a load balancer",
        {"lb_id": _LB_ID, **_LB_PROPERTIES},
        ["lb_id", "name", "forwarding_rules"],
        write=True,
    ),
    _cap(
        "digitalocean.load_balancers.delete",
        "Delete a load balancer. Its droplets keep running",
        {"lb_id": _LB_ID},
        ["lb_id"],
        write=True,
    ),
    _cap(
        "digitalocean.load_balancers.purge_cache",
        "Purge the CDN cache of a global load balancer",
        {"lb_id": _LB_ID},
        ["lb_id"],
        write=True,
    ),
    _cap(
        "digitalocean.load_balancers.add_droplets",
        "Send traffic from a load balancer to more droplets by ID",
        {"lb_id": _LB_ID, "droplet_ids": _DROPLET_IDS},
        ["lb_id", "droplet_ids"],
        write=True,
    ),
    _cap(
        "digitalocean.load_balancers.remove_droplets",
        "Stop a load balancer sending traffic to the given droplets",
        {"lb_id": _LB_ID, "droplet_ids": _DROPLET_IDS},
        ["lb_id", "droplet_ids"],
        write=True,
    ),
    _cap(
        "digitalocean.load_balancers.add_forwarding_rules",
        "Add entry port to target port mappings to a load balancer",
        {"lb_id": _LB_ID, "forwarding_rules": _LB_PROPERTIES["forwarding_rules"]},
        ["lb_id", "forwarding_rules"],
        write=True,
    ),
    _cap(
        "digitalocean.load_balancers.remove_forwarding_rules",
        "Remove entry port to target port mappings from a load balancer",
        {"lb_id": _LB_ID, "forwarding_rules": _LB_PROPERTIES["forwarding_rules"]},
        ["lb_id", "forwarding_rules"],
        write=True,
    ),
    # --- Certificates ---
    _cap(
        "digitalocean.certificates.list",
        "List TLS certificates",
        _paged(name=_str("Filter by certificate name")),
    ),
    _cap(
        "digitalocean.certificates.create",
        "Upload a custom TLS certificate or request a Let's Encrypt one",
        {
            "name": _str("Name for the certificate"),
            "type": _str(
                "Certificate type, defaults to custom", enum=["custom", "lets_encrypt"]
            ),
            "dns_names": _arr("Domain names for a Let's Encrypt certificate"),
            "private_key": _str("PEM private key for a custom certificate"),
            "leaf_certificate": _str("PEM leaf certificate for a custom certificate"),
            "certificate_chain": _str(
                "PEM intermediate chain for a custom certificate"
            ),
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.certificates.get",
        "Get a TLS certificate",
        {"certificate_id": _CERT_ID},
        ["certificate_id"],
    ),
    _cap(
        "digitalocean.certificates.delete",
        "Delete a TLS certificate",
        {"certificate_id": _CERT_ID},
        ["certificate_id"],
        write=True,
    ),
    # --- Kubernetes extras ---
    _cap(
        "digitalocean.kubernetes.create_cluster",
        "Create a DOKS cluster with a version, region, and at least one node pool",
        {
            "name": _str("Name for the cluster"),
            "region": _REGION,
            "version": _str("Version slug from digitalocean.kubernetes.get_options"),
            "node_pools": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Node pools with size, name, and count",
            },
            "vpc_uuid": _str("VPC ID from digitalocean.vpcs.list"),
            "cluster_subnet": _str("Pod network range in CIDR notation"),
            "service_subnet": _str("Service network range in CIDR notation"),
            **_KUBE_PROPERTIES,
        },
        ["name", "region", "version", "node_pools"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.update_cluster",
        "Update the settings of a Kubernetes cluster",
        {
            "cluster_id": _CLUSTER_ID,
            "name": _str("Name for the cluster"),
            **_KUBE_PROPERTIES,
        },
        ["cluster_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.list_associated_resources",
        "List load balancers and volumes that can be destroyed with a cluster",
        {"cluster_id": _CLUSTER_ID},
        ["cluster_id"],
    ),
    _cap(
        "digitalocean.kubernetes.destroy_with_resources",
        "Destroy a cluster and the chosen associated resources",
        {
            "cluster_id": _CLUSTER_ID,
            "load_balancers": _arr("Load balancer IDs from list_associated_resources"),
            "volumes": _arr("Volume IDs from list_associated_resources"),
            "volume_snapshots": _arr(
                "Volume snapshot IDs from list_associated_resources"
            ),
        },
        ["cluster_id"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.destroy_with_all_resources",
        "Destroy a cluster and every associated resource. Cannot be undone",
        {"cluster_id": _CLUSTER_ID},
        ["cluster_id"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.list_upgrades",
        "List versions a Kubernetes cluster can upgrade to",
        {"cluster_id": _CLUSTER_ID},
        ["cluster_id"],
    ),
    _cap(
        "digitalocean.kubernetes.upgrade_cluster",
        "Upgrade a Kubernetes cluster to a newer version",
        {
            "cluster_id": _CLUSTER_ID,
            "version": _str("Version slug from digitalocean.kubernetes.list_upgrades"),
        },
        ["cluster_id", "version"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.list_node_pools",
        "List node pools of a Kubernetes cluster",
        {"cluster_id": _CLUSTER_ID},
        ["cluster_id"],
    ),
    _cap(
        "digitalocean.kubernetes.create_node_pool",
        "Add a node pool to a Kubernetes cluster",
        {
            "cluster_id": _CLUSTER_ID,
            "size": _str("Droplet size slug from digitalocean.sizes.list"),
            "name": _str("Name for the node pool"),
            "count": _int("Number of nodes"),
            **_NODE_POOL_PROPERTIES,
        },
        ["cluster_id", "size", "name", "count"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.get_node_pool",
        "Get a node pool of a Kubernetes cluster",
        {"cluster_id": _CLUSTER_ID, "node_pool_id": _NODE_POOL_ID},
        ["cluster_id", "node_pool_id"],
    ),
    _cap(
        "digitalocean.kubernetes.update_node_pool",
        "Update the name, size count, labels, or autoscaling of a node pool",
        {
            "cluster_id": _CLUSTER_ID,
            "node_pool_id": _NODE_POOL_ID,
            "name": _str("Name for the node pool"),
            "count": _int("Number of nodes"),
            **_NODE_POOL_PROPERTIES,
        },
        ["cluster_id", "node_pool_id", "name", "count"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.delete_node_pool",
        "Delete a node pool and its nodes",
        {"cluster_id": _CLUSTER_ID, "node_pool_id": _NODE_POOL_ID},
        ["cluster_id", "node_pool_id"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.delete_node",
        "Delete or replace a single node in a node pool",
        {
            "cluster_id": _CLUSTER_ID,
            "node_pool_id": _NODE_POOL_ID,
            "node_id": _str("Node ID from digitalocean.kubernetes.get_node_pool"),
            "skip_drain": _bool("Delete without draining workloads first"),
            "replace": _bool("Replace the node with a new one instead of removing it"),
        },
        ["cluster_id", "node_pool_id", "node_id"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.get_user",
        "Get the user and groups the API token maps to in a cluster",
        {"cluster_id": _CLUSTER_ID},
        ["cluster_id"],
    ),
    _cap(
        "digitalocean.kubernetes.get_options",
        "List Kubernetes versions, regions, and node sizes",
    ),
    _cap(
        "digitalocean.kubernetes.run_clusterlint",
        "Start a clusterlint diagnostic run on a cluster",
        {
            "cluster_id": _CLUSTER_ID,
            "include_groups": _arr("Check groups to include"),
            "include_checks": _arr("Checks to include"),
            "exclude_groups": _arr("Check groups to exclude"),
            "exclude_checks": _arr("Checks to exclude"),
        },
        ["cluster_id"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.get_clusterlint",
        "Get clusterlint diagnostics for a cluster",
        {
            "cluster_id": _CLUSTER_ID,
            "run_id": _str(
                "Run ID from digitalocean.kubernetes.run_clusterlint, latest if empty"
            ),
        },
        ["cluster_id"],
    ),
    _cap(
        "digitalocean.kubernetes.add_registry",
        "Give Kubernetes clusters pull access to the container registry",
        {
            "cluster_uuids": _arr(
                "Cluster IDs from digitalocean.kubernetes.list_clusters"
            ),
            "registries": _arr("Registry names, for accounts with several registries"),
        },
        ["cluster_uuids"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.remove_registry",
        "Remove container registry access from Kubernetes clusters",
        {
            "cluster_uuids": _arr(
                "Cluster IDs from digitalocean.kubernetes.list_clusters"
            ),
            "registries": _arr("Registry names, for accounts with several registries"),
        },
        ["cluster_uuids"],
        write=True,
    ),
    _cap(
        "digitalocean.kubernetes.list_status_messages",
        "List status messages for a Kubernetes cluster",
        {
            "cluster_id": _CLUSTER_ID,
            "since": _str("Only messages after this ISO 8601 timestamp"),
        },
        ["cluster_id"],
    ),
    # --- Project extras ---
    _cap(
        "digitalocean.projects.create",
        "Create a project with a name, purpose, and environment to group resources",
        {
            "name": _str("Name for the project"),
            "purpose": _PROJECT_PURPOSE,
            "description": _str("Free text description"),
            "environment": _PROJECT_ENV,
        },
        ["name", "purpose"],
        write=True,
    ),
    _cap(
        "digitalocean.projects.get",
        "Get a project's name, purpose, environment, and owner",
        {"project_id": _PROJECT_ID},
        ["project_id"],
    ),
    _cap(
        "digitalocean.projects.update",
        "Update fields of a project",
        {
            "project_id": _PROJECT_ID,
            "name": _str("New name"),
            "description": _str("New description"),
            "purpose": _PROJECT_PURPOSE,
            "environment": _PROJECT_ENV,
            "is_default": _bool("Make this the default project"),
        },
        ["project_id"],
        write=True,
    ),
    _cap(
        "digitalocean.projects.delete",
        "Delete an empty project",
        {"project_id": _PROJECT_ID},
        ["project_id"],
        write=True,
    ),
    _cap(
        "digitalocean.projects.get_default",
        "Get the project that new resources join when none is chosen",
    ),
    _cap(
        "digitalocean.projects.update_default",
        "Update fields of the default project",
        {
            "name": _str("New name"),
            "description": _str("New description"),
            "purpose": _PROJECT_PURPOSE,
            "environment": _PROJECT_ENV,
        },
        write=True,
    ),
    _cap(
        "digitalocean.projects.list_resources",
        "List resources assigned to a project",
        _paged(project_id=_PROJECT_ID),
        ["project_id"],
    ),
    _cap(
        "digitalocean.projects.assign_resources",
        "Move resources into a project",
        {"project_id": _PROJECT_ID, "resources": _URNS},
        ["project_id", "resources"],
        write=True,
    ),
    _cap(
        "digitalocean.projects.list_default_resources",
        "List resource URNs assigned to the default project",
        _paged(),
    ),
    _cap(
        "digitalocean.projects.assign_default_resources",
        "Move resources into the default project",
        {"resources": _URNS},
        ["resources"],
        write=True,
    ),
]


_DATABASE_ID = _ref(
    "string",
    "Database cluster ID from digitalocean.databases.list",
    "digitalocean.databases.list",
)
_DB_ENGINE = _str(
    "Engine slug",
    enum=[
        "pg",
        "mysql",
        "redis",
        "valkey",
        "mongodb",
        "kafka",
        "opensearch",
        "advanced_pg",
        "advanced_mysql",
    ],
)
_DB_SIZE = _str(
    "Node size slug from digitalocean.databases.get_options, such as db-s-1vcpu-1gb"
)
_DB_STORAGE = _int("Extra storage in MiB beyond the size's base allowance")
_DB_SETTINGS = _obj("DigitalOcean specific settings, such as service_cnames")
_REPLICA_NAME = _ref(
    "string",
    "Replica name from digitalocean.databases.list_replicas",
    "digitalocean.databases.list_replicas",
)
_DB_USERNAME = _ref(
    "string",
    "User name from digitalocean.databases.list_users",
    "digitalocean.databases.list_users",
)
_DB_NAME = _ref(
    "string",
    "Database name from digitalocean.databases.list_dbs",
    "digitalocean.databases.list_dbs",
)
_DB_POOL = _ref(
    "string",
    "Pool name from digitalocean.databases.list_pools",
    "digitalocean.databases.list_pools",
)
_POOL_MODE = _str("PgBouncer mode", enum=["session", "transaction", "statement"])
_TOPIC = _ref(
    "string",
    "Topic name from digitalocean.databases.list_kafka_topics",
    "digitalocean.databases.list_kafka_topics",
)
_LOGSINK_ID = _ref(
    "string",
    "Logsink ID from digitalocean.databases.list_logsinks",
    "digitalocean.databases.list_logsinks",
)
_SUBJECT = _ref(
    "string",
    "Schema subject from digitalocean.databases.list_kafka_schemas",
    "digitalocean.databases.list_kafka_schemas",
)
_COMPAT = _str(
    "Schema compatibility level",
    enum=[
        "NONE",
        "BACKWARD",
        "BACKWARD_TRANSITIVE",
        "FORWARD",
        "FORWARD_TRANSITIVE",
        "FULL",
        "FULL_TRANSITIVE",
    ],
)
_APP_ID = _ref("string", "App ID from digitalocean.apps.list", "digitalocean.apps.list")
_APP_SPEC = _obj(
    "App spec with name, region, and services, workers, jobs, or static_sites"
)
_DEPLOYMENT_ID = _ref(
    "string",
    "Deployment ID from digitalocean.apps.list_deployments",
    "digitalocean.apps.list_deployments",
)
_JOB_INVOCATION_ID = _ref(
    "string",
    "Job invocation ID from digitalocean.apps.list_job_invocations",
    "digitalocean.apps.list_job_invocations",
)
_APP_EVENT_ID = _ref(
    "string",
    "Event ID from digitalocean.apps.list_events",
    "digitalocean.apps.list_events",
)
_REGISTRY = _ref(
    "string",
    "Registry name from digitalocean.registries.list",
    "digitalocean.registries.list",
)
_REPOSITORY = _ref(
    "string",
    "Repository name from digitalocean.registries.list_repositories",
    "digitalocean.registries.list_repositories",
)
_GC_ID = _ref(
    "string",
    "Garbage collection ID from digitalocean.registries.list_garbage_collections",
    "digitalocean.registries.list_garbage_collections",
)
_REGISTRY_TIER = _str(
    "Subscription tier slug", enum=["starter", "basic", "professional"]
)
_CDN_ID = _ref(
    "string",
    "CDN endpoint ID from digitalocean.cdn.list_endpoints",
    "digitalocean.cdn.list_endpoints",
)
_CDN_TTL = _int("Edge cache TTL in seconds", enum=[60, 600, 3600, 86400, 604800])
_CHECK_ID = _ref(
    "string",
    "Uptime check ID from digitalocean.uptime.list_checks",
    "digitalocean.uptime.list_checks",
)
_UPTIME_ALERT_ID = _ref(
    "string",
    "Uptime alert ID from digitalocean.uptime.list_alerts",
    "digitalocean.uptime.list_alerts",
)
_UPTIME_ALERT_TYPE = _str(
    "Alert type", enum=["latency", "down", "down_global", "ssl_expiry"]
)
_UPTIME_PERIOD = _str(
    "How long the threshold must be exceeded",
    enum=["2m", "3m", "5m", "10m", "15m", "30m", "1h"],
)
_UPTIME_NOTIFY = _obj("Notification targets with email and slack lists")
_SPACES_KEY = _ref(
    "string",
    "Access key ID from digitalocean.spaces_keys.list",
    "digitalocean.spaces_keys.list",
)
_SPACES_GRANTS = {
    "type": "array",
    "items": {"type": "object"},
    "description": "Grants with bucket and permission (read, readwrite, fullaccess)",
}
_INVOICE_ID = _ref(
    "string",
    "Invoice UUID from digitalocean.billing.list_invoices",
    "digitalocean.billing.list_invoices",
)
_NAMESPACE_ID = _ref(
    "string",
    "Namespace ID from digitalocean.functions.list_namespaces",
    "digitalocean.functions.list_namespaces",
)
_TRIGGER = _ref(
    "string",
    "Trigger name from digitalocean.functions.list_triggers",
    "digitalocean.functions.list_triggers",
)
_FN_KEY_ID = _ref(
    "string",
    "Access key ID from digitalocean.functions.list_keys",
    "digitalocean.functions.list_keys",
)
_SCHEDULE = _obj("Schedule details with cron and an optional body")
_NFS_ID = _ref(
    "string", "NFS share ID from digitalocean.nfs.list", "digitalocean.nfs.list"
)
_NFS_REGION = _str("Region slug where the share lives, such as atl1")
_NFS_SNAPSHOT_ID = _ref(
    "string",
    "NFS snapshot ID from digitalocean.nfs.list_snapshots",
    "digitalocean.nfs.list_snapshots",
)
_ACCESS_POINT_ID = _ref(
    "string",
    "Access point ID from digitalocean.nfs.list_access_points",
    "digitalocean.nfs.list_access_points",
)
_BYOIP_ID = _ref(
    "string",
    "BYOIP prefix ID from digitalocean.byoip_prefixes.list",
    "digitalocean.byoip_prefixes.list",
)
_PA_ID = _ref(
    "string",
    "Partner attachment ID from digitalocean.partner_attachments.list",
    "digitalocean.partner_attachments.list",
)
_BGP = _obj(
    "BGP settings with local_router_ip, peer_router_ip, peer_router_asn, auth_key"
)
_ADDON_ID = _ref(
    "string",
    "Add-on resource ID from digitalocean.addons.list",
    "digitalocean.addons.list",
)
_ADDON_APP = _ref(
    "string",
    "Add-on app slug from digitalocean.addons.list_apps",
    "digitalocean.addons.list_apps",
)
_SCAN_ID = _ref(
    "string",
    "Scan ID from digitalocean.security.list_scans",
    "digitalocean.security.list_scans",
)
_SEVERITY = _str(
    "Only include findings of this severity", enum=["LOW", "MEDIUM", "HIGH", "CRITICAL"]
)
_SUBNET_ID = _ref(
    "string",
    "Subnet ID from digitalocean.vpcs.list_subnets",
    "digitalocean.vpcs.list_subnets",
)
_ROUTE_ID = _ref(
    "string",
    "Route ID from digitalocean.vpcs.list_subnet_routes",
    "digitalocean.vpcs.list_subnet_routes",
)
_VECTOR_DB_ID = _ref(
    "string",
    "Vector database ID from digitalocean.vector_databases.list",
    "digitalocean.vector_databases.list",
)
_VECTOR_SIZE = _str("Resource tier", enum=["small", "medium", "large"])
_VECTOR_BACKUP_ID = _ref(
    "string",
    "Backup ID from digitalocean.vector_databases.list_backups",
    "digitalocean.vector_databases.list_backups",
)
_TRANSFER_ID = _int("Transfer ID returned by digitalocean.images.start_transfer")
_ALERT_POLICY_ID = _ref(
    "string",
    "Alert policy ID from digitalocean.monitoring.list_alert_policies",
    "digitalocean.monitoring.list_alert_policies",
)
_DESTINATION_ID = _ref(
    "string",
    "Destination ID from digitalocean.monitoring.list_destinations",
    "digitalocean.monitoring.list_destinations",
)
_SINK_ID = _ref(
    "string",
    "Sink ID from digitalocean.monitoring.list_sinks",
    "digitalocean.monitoring.list_sinks",
)
_START = _str("Window start as a UNIX timestamp in seconds")
_END = _str("Window end as a UNIX timestamp in seconds")
_ALERT_POLICY_PROPS = {
    "type": _str("Metric the policy watches, such as v1/insights/droplet/cpu"),
    "description": _str("Display name of the policy"),
    "compare": _str("Comparison against value", enum=["GreaterThan", "LessThan"]),
    "value": {"type": "number", "description": "Threshold that triggers the alert"},
    "window": _str("Evaluation window", enum=["5m", "10m", "30m", "1h"]),
    "entities": _arr("Resource IDs the policy applies to"),
    "tags": _arr("Tags whose resources the policy applies to"),
    "alerts": _obj("Notification targets with email and slack lists"),
    "enabled": _bool("Whether the policy is active"),
}
_INSIGHTS_REGION = _str("Region slug to query, such as nyc3")
_RULE_ID = _ref(
    "string",
    "Alert rule ID from digitalocean.insights.list_alert_rules",
    "digitalocean.insights.list_alert_rules",
)
_CHANNEL_ID = _ref(
    "string",
    "Channel ID from digitalocean.insights.list_notification_channels",
    "digitalocean.insights.list_notification_channels",
)
_CHANNEL_PROPS = {
    "name": _str("Display name of the channel"),
    "email": _obj("Email settings with a to address of a verified team member"),
    "slack": _obj("Slack settings with webhook_url and channel"),
    "webhook": _obj(
        "Webhook settings with url and optional auth, headers, or signature"
    ),
}
_RULE_STATUS = _str(
    "Rule status", enum=["ALERT_RULE_STATUS_ACTIVE", "ALERT_RULE_STATUS_PAUSED"]
)
_SEARCH_PROPS = {
    "time_range": _obj("Time window with from and to timestamps"),
    "filter": _obj("Boolean filter tree to narrow results"),
    "order_by": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Sort clauses with field and direction",
    },
    "pagination": _obj("Page size and cursor settings"),
}
_PROM_MATCH = _arr('Series selectors, such as up{job="api"}')
_PROM_TIME = _str("RFC3339 or UNIX timestamp")
_RESOURCE_URN = _str("Resource URN, such as do:droplet:123456")

CAPABILITIES += [
    _cap(
        "digitalocean.databases.get_options",
        "List database engines, versions, regions, and sizes",
    ),
    _cap(
        "digitalocean.databases.create",
        "Create a managed database cluster",
        {
            "name": _str("Unique name for the cluster"),
            "engine": _DB_ENGINE,
            "version": _str("Engine version, such as 16 for PostgreSQL"),
            "num_nodes": _int("Number of nodes, 1 to 3"),
            "size": _DB_SIZE,
            "region": _REGION,
            "private_network_uuid": _str(
                "VPC ID from digitalocean.vpcs.list to place the cluster in"
            ),
            "tags": _TAGS,
            "project_id": _str(
                "Project ID from digitalocean.projects.list to assign the cluster to"
            ),
            "rules": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Trusted source rules with type and value",
            },
            "storage_size_mib": _DB_STORAGE,
            "autoscale": _obj("Storage autoscale settings"),
            "do_settings": _DB_SETTINGS,
            "backup_restore": _obj(
                "Backup to restore from, with database_name and backup_created_at"
            ),
        },
        ["name", "engine", "num_nodes", "size", "region"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.delete",
        "Destroy a database cluster and all its data",
        {"database_id": _DATABASE_ID},
        ["database_id"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_config",
        "Get the engine configuration of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.update_config",
        "Change engine configuration settings of a cluster",
        {
            "database_id": _DATABASE_ID,
            "config": _obj("Engine settings to change, keyed by setting name"),
        },
        ["database_id", "config"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_ca",
        "Get the public CA certificate of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.get_online_migration",
        "Get the status of an online migration",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.start_online_migration",
        "Start an online migration from an external database",
        {
            "database_id": _DATABASE_ID,
            "source": _obj(
                "Source connection with host, port, dbname, username, password"
            ),
            "disable_ssl": _bool("Connect to the source without SSL"),
            "ignore_dbs": _arr("Database names to skip"),
        },
        ["database_id", "source"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.stop_online_migration",
        "Stop a running online migration",
        {
            "database_id": _DATABASE_ID,
            "migration_id": _str(
                "Migration ID from digitalocean.databases.get_online_migration"
            ),
        },
        ["database_id", "migration_id"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.migrate",
        "Move a cluster to another region",
        {"database_id": _DATABASE_ID, "region": _REGION},
        ["database_id", "region"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.resize",
        "Change the node size, node count, or storage of a cluster",
        {
            "database_id": _DATABASE_ID,
            "size": _DB_SIZE,
            "num_nodes": _int("Number of nodes, 1 to 3"),
            "storage_size_mib": _DB_STORAGE,
        },
        ["database_id", "size", "num_nodes"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.update_firewall_rules",
        "Replace the trusted sources of a cluster",
        {
            "database_id": _DATABASE_ID,
            "rules": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Rules with type (droplet, k8s, ip_addr, tag, app) and value",
            },
        },
        ["database_id", "rules"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_do_settings",
        "Get DigitalOcean specific settings of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.update_do_settings",
        "Change DigitalOcean specific settings of a cluster",
        {"database_id": _DATABASE_ID, "do_settings": _DB_SETTINGS},
        ["database_id", "do_settings"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.update_maintenance_window",
        "Set the weekly maintenance window of a cluster",
        {
            "database_id": _DATABASE_ID,
            "day": _str("Day of the week, such as tuesday"),
            "hour": _str("Hour in UTC, 24 hour format, such as 14:00"),
        },
        ["database_id", "day", "hour"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.install_update",
        "Start pending maintenance on a cluster now",
        {"database_id": _DATABASE_ID},
        ["database_id"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_replicas",
        "List read-only replicas of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.create_replica",
        "Create a read-only replica of a cluster",
        {
            "database_id": _DATABASE_ID,
            "name": _str("Name for the replica"),
            "size": _DB_SIZE,
            "region": _str(
                "Region slug for the replica, defaults to the cluster region"
            ),
            "tags": _TAGS,
            "private_network_uuid": _str(
                "VPC ID from digitalocean.vpcs.list for the replica"
            ),
            "storage_size_mib": _DB_STORAGE,
            "do_settings": _DB_SETTINGS,
        },
        ["database_id", "name", "size"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_events",
        "List event logs of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.get_replica",
        "Get a read-only replica",
        {"database_id": _DATABASE_ID, "replica_name": _REPLICA_NAME},
        ["database_id", "replica_name"],
    ),
    _cap(
        "digitalocean.databases.delete_replica",
        "Destroy a read-only replica",
        {"database_id": _DATABASE_ID, "replica_name": _REPLICA_NAME},
        ["database_id", "replica_name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.promote_replica",
        "Promote a read-only replica to a standalone primary cluster",
        {"database_id": _DATABASE_ID, "replica_name": _REPLICA_NAME},
        ["database_id", "replica_name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_users",
        "List users of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.create_user",
        "Add a user to a cluster",
        {
            "database_id": _DATABASE_ID,
            "name": _str("User name"),
            "mysql_settings": _obj("MySQL auth plugin, such as caching_sha2_password"),
            "settings": _obj("Engine specific settings, such as ACLs or MongoDB role"),
            "readonly": _bool("Create a read-only MongoDB user"),
        },
        ["database_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_user",
        "Get a cluster user",
        {"database_id": _DATABASE_ID, "username": _DB_USERNAME},
        ["database_id", "username"],
    ),
    _cap(
        "digitalocean.databases.delete_user",
        "Remove a user from a cluster",
        {"database_id": _DATABASE_ID, "username": _DB_USERNAME},
        ["database_id", "username"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.update_user",
        "Change the settings of a cluster user",
        {
            "database_id": _DATABASE_ID,
            "username": _DB_USERNAME,
            "settings": _obj("Settings to change, such as ACLs or OpenSearch ACLs"),
        },
        ["database_id", "username", "settings"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.reset_user_auth",
        "Reset the password or auth method of a cluster user",
        {
            "database_id": _DATABASE_ID,
            "username": _DB_USERNAME,
            "mysql_settings": _obj(
                "New MySQL auth plugin, such as mysql_native_password"
            ),
        },
        ["database_id", "username"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_dbs",
        "List databases inside a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.create_db",
        "Create a database inside a cluster",
        {"database_id": _DATABASE_ID, "name": _str("Database name")},
        ["database_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_db",
        "Get a database inside a cluster",
        {"database_id": _DATABASE_ID, "database_name": _DB_NAME},
        ["database_id", "database_name"],
    ),
    _cap(
        "digitalocean.databases.delete_db",
        "Delete a database inside a cluster",
        {"database_id": _DATABASE_ID, "database_name": _DB_NAME},
        ["database_id", "database_name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_pools",
        "List PostgreSQL connection pools of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.create_pool",
        "Add a PostgreSQL connection pool to a cluster",
        {
            "database_id": _DATABASE_ID,
            "name": _str("Pool name, 3 to 60 characters"),
            "mode": _POOL_MODE,
            "size": _int("Number of backend connections"),
            "db": _str("Database name from digitalocean.databases.list_dbs"),
            "user": _str(
                "User name from digitalocean.databases.list_users, defaults to inbound user"
            ),
        },
        ["database_id", "name", "mode", "size", "db"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_pool",
        "Get a PostgreSQL connection pool",
        {"database_id": _DATABASE_ID, "pool_name": _DB_POOL},
        ["database_id", "pool_name"],
    ),
    _cap(
        "digitalocean.databases.update_pool",
        "Change a PostgreSQL connection pool",
        {
            "database_id": _DATABASE_ID,
            "pool_name": _DB_POOL,
            "mode": _POOL_MODE,
            "size": _int("Number of backend connections"),
            "db": _str("Database name from digitalocean.databases.list_dbs"),
            "user": _str("User name from digitalocean.databases.list_users"),
        },
        ["database_id", "pool_name", "mode", "size", "db"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.delete_pool",
        "Delete a PostgreSQL connection pool",
        {"database_id": _DATABASE_ID, "pool_name": _DB_POOL},
        ["database_id", "pool_name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_eviction_policy",
        "Get the eviction policy of a Caching or Valkey cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.update_eviction_policy",
        "Set the eviction policy of a Caching or Valkey cluster",
        {
            "database_id": _DATABASE_ID,
            "eviction_policy": _str(
                "Eviction policy",
                enum=[
                    "noeviction",
                    "allkeys_lru",
                    "allkeys_random",
                    "volatile_lru",
                    "volatile_random",
                    "volatile_ttl",
                ],
            ),
        },
        ["database_id", "eviction_policy"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_sql_mode",
        "Get the SQL modes of a MySQL cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.update_sql_mode",
        "Set the SQL modes of a MySQL cluster",
        {
            "database_id": _DATABASE_ID,
            "sql_mode": _str("Comma separated SQL modes, such as ANSI,TRADITIONAL"),
        },
        ["database_id", "sql_mode"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.upgrade_major_version",
        "Upgrade a cluster to a new major engine version",
        {
            "database_id": _DATABASE_ID,
            "version": _str(
                "Target major version from digitalocean.databases.get_options"
            ),
        },
        ["database_id", "version"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_autoscale",
        "Get the storage autoscale settings of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.update_autoscale",
        "Change the storage autoscale settings of a cluster",
        {
            "database_id": _DATABASE_ID,
            "storage": _obj(
                "Storage autoscale with enabled, threshold_percent, increment_gib"
            ),
        },
        ["database_id", "storage"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_kafka_topics",
        "List topics of a Kafka cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.create_kafka_topic",
        "Create a topic in a Kafka cluster",
        {
            "database_id": _DATABASE_ID,
            "name": _str("Topic name"),
            "replication_factor": _int("Number of nodes to replicate data across"),
            "partition_count": _int("Number of partitions"),
            "config": _obj("Topic settings, such as retention_ms or cleanup_policy"),
        },
        ["database_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_kafka_topic",
        "Get a topic of a Kafka cluster",
        {"database_id": _DATABASE_ID, "topic_name": _TOPIC},
        ["database_id", "topic_name"],
    ),
    _cap(
        "digitalocean.databases.update_kafka_topic",
        "Change a topic of a Kafka cluster",
        {
            "database_id": _DATABASE_ID,
            "topic_name": _TOPIC,
            "replication_factor": _int("Number of nodes to replicate data across"),
            "partition_count": _int("Number of partitions, can only grow"),
            "config": _obj("Topic settings to change"),
        },
        ["database_id", "topic_name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.delete_kafka_topic",
        "Delete a topic of a Kafka cluster",
        {"database_id": _DATABASE_ID, "topic_name": _TOPIC},
        ["database_id", "topic_name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_logsinks",
        "List log sinks of a cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.create_logsink",
        "Add a log sink to a cluster",
        {
            "database_id": _DATABASE_ID,
            "sink_name": _str("Name for the sink"),
            "sink_type": _str(
                "Sink type", enum=["rsyslog", "elasticsearch", "opensearch", "datadog"]
            ),
            "config": _obj("Sink settings for the chosen sink_type"),
        },
        ["database_id", "sink_name", "sink_type", "config"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_logsink",
        "Get a log sink of a cluster",
        {"database_id": _DATABASE_ID, "logsink_id": _LOGSINK_ID},
        ["database_id", "logsink_id"],
    ),
    _cap(
        "digitalocean.databases.update_logsink",
        "Change the settings of a log sink",
        {
            "database_id": _DATABASE_ID,
            "logsink_id": _LOGSINK_ID,
            "config": _obj("New sink settings"),
        },
        ["database_id", "logsink_id", "config"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.delete_logsink",
        "Remove a log sink from a cluster",
        {"database_id": _DATABASE_ID, "logsink_id": _LOGSINK_ID},
        ["database_id", "logsink_id"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_kafka_schemas",
        "List schema registry subjects of a Kafka cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.create_kafka_schema",
        "Register a schema in a Kafka cluster",
        {
            "database_id": _DATABASE_ID,
            "subject_name": _str("Schema subject name"),
            "schema_type": _str("Schema format", enum=["AVRO", "JSON", "PROTOBUF"]),
            "schema": _str("Schema definition in the chosen format"),
        },
        ["database_id", "subject_name", "schema_type", "schema"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_kafka_schema",
        "Get the latest schema of a subject",
        {"database_id": _DATABASE_ID, "subject_name": _SUBJECT},
        ["database_id", "subject_name"],
    ),
    _cap(
        "digitalocean.databases.delete_kafka_schema",
        "Delete a schema subject",
        {"database_id": _DATABASE_ID, "subject_name": _SUBJECT},
        ["database_id", "subject_name"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_kafka_schema_version",
        "Get a specific version of a schema subject",
        {
            "database_id": _DATABASE_ID,
            "subject_name": _SUBJECT,
            "version": _str("Schema version number or latest"),
        },
        ["database_id", "subject_name", "version"],
    ),
    _cap(
        "digitalocean.databases.get_schema_registry_config",
        "Get the schema registry compatibility level",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.update_schema_registry_config",
        "Set the schema registry compatibility level",
        {"database_id": _DATABASE_ID, "compatibility_level": _COMPAT},
        ["database_id", "compatibility_level"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.get_kafka_schema_subject_config",
        "Get the compatibility level of a subject",
        {"database_id": _DATABASE_ID, "subject_name": _SUBJECT},
        ["database_id", "subject_name"],
    ),
    _cap(
        "digitalocean.databases.update_kafka_schema_subject_config",
        "Set the compatibility level of a subject",
        {
            "database_id": _DATABASE_ID,
            "subject_name": _SUBJECT,
            "compatibility_level": _COMPAT,
        },
        ["database_id", "subject_name", "compatibility_level"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.update_metrics_credentials",
        "Set the basic auth login for cluster metrics endpoints",
        {"credentials": _obj("Login with basic_auth_username and basic_auth_password")},
        ["credentials"],
        write=True,
    ),
    _cap(
        "digitalocean.databases.list_opensearch_indexes",
        "List indexes of an OpenSearch cluster",
        {"database_id": _DATABASE_ID},
        ["database_id"],
    ),
    _cap(
        "digitalocean.databases.delete_opensearch_index",
        "Delete an index of an OpenSearch cluster",
        {
            "database_id": _DATABASE_ID,
            "index_name": _str(
                "Index name from digitalocean.databases.list_opensearch_indexes"
            ),
        },
        ["database_id", "index_name"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.create",
        "Create an App Platform app from a spec",
        {
            "spec": _APP_SPEC,
            "project_id": _str(
                "Project ID from digitalocean.projects.list to assign the app to"
            ),
        },
        ["spec"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.update",
        "Replace the spec of an app and redeploy it",
        {
            "app_id": _APP_ID,
            "spec": _APP_SPEC,
            "update_all_source_versions": _bool(
                "Also pull the newest commit or image for every component"
            ),
        },
        ["app_id", "spec"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.delete",
        "Delete an app and all its deployments",
        {"app_id": _APP_ID},
        ["app_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.restart",
        "Restart an app or some of its components",
        {
            "app_id": _APP_ID,
            "components": _arr("Component names to restart, all when omitted"),
        },
        ["app_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.list_instances",
        "List running instances of an app",
        {"app_id": _APP_ID},
        ["app_id"],
    ),
    _cap(
        "digitalocean.apps.cancel_deployment",
        "Cancel an in progress deployment",
        {"app_id": _APP_ID, "deployment_id": _DEPLOYMENT_ID},
        ["app_id", "deployment_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.list_job_invocations",
        "List job invocations of an app",
        _paged(
            app_id=_APP_ID,
            job_names=_arr("Only include these job names"),
            deployment_id=_str("Only include invocations from this deployment ID"),
        ),
        ["app_id"],
    ),
    _cap(
        "digitalocean.apps.get_job_invocation",
        "Get the status, trigger, and timing of one job run in an app",
        {
            "app_id": _APP_ID,
            "job_invocation_id": _JOB_INVOCATION_ID,
            "job_name": _str("Job name the invocation belongs to"),
        },
        ["app_id", "job_invocation_id"],
    ),
    _cap(
        "digitalocean.apps.cancel_job_invocation",
        "Cancel a running job invocation",
        {
            "app_id": _APP_ID,
            "job_invocation_id": _JOB_INVOCATION_ID,
            "job_name": _str("Job name the invocation belongs to"),
        },
        ["app_id", "job_invocation_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.list_events",
        "List events of an app, such as deployments and autoscaling",
        _paged(app_id=_APP_ID, event_types=_arr("Only include these event types")),
        ["app_id"],
    ),
    _cap(
        "digitalocean.apps.get_event",
        "Get an app event",
        {"app_id": _APP_ID, "event_id": _APP_EVENT_ID},
        ["app_id", "event_id"],
    ),
    _cap(
        "digitalocean.apps.cancel_event",
        "Cancel an in progress app event",
        {"app_id": _APP_ID, "event_id": _APP_EVENT_ID},
        ["app_id", "event_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.list_instance_sizes",
        "List App Platform instance sizes and prices",
    ),
    _cap(
        "digitalocean.apps.get_instance_size",
        "Get an App Platform instance size",
        {"slug": _str("Instance size slug from digitalocean.apps.list_instance_sizes")},
        ["slug"],
    ),
    _cap("digitalocean.apps.list_regions", "List App Platform regions"),
    _cap(
        "digitalocean.apps.propose",
        "Validate an app spec and preview its cost without deploying",
        {
            "spec": _APP_SPEC,
            "app_id": _str(
                "App ID from digitalocean.apps.list to treat the spec as an update"
            ),
        },
        ["spec"],
    ),
    _cap(
        "digitalocean.apps.list_alerts",
        "List alerts configured for an app",
        {"app_id": _APP_ID},
        ["app_id"],
    ),
    _cap(
        "digitalocean.apps.update_alert_destinations",
        "Set the emails and Slack webhooks an app alert notifies",
        {
            "app_id": _APP_ID,
            "alert_id": _str("Alert ID from digitalocean.apps.list_alerts"),
            "emails": _arr("Email addresses of team members to notify"),
            "slack_webhooks": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Slack targets with url and channel",
            },
        },
        ["app_id", "alert_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.rollback",
        "Roll an app back to a previous deployment",
        {
            "app_id": _APP_ID,
            "deployment_id": _DEPLOYMENT_ID,
            "skip_pin": _bool(
                "Let new deployments replace the rollback instead of pinning it"
            ),
        },
        ["app_id", "deployment_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.validate_rollback",
        "Check whether an app can roll back to a deployment",
        {
            "app_id": _APP_ID,
            "deployment_id": _DEPLOYMENT_ID,
            "skip_pin": _bool("Validate as if the rollback will not be pinned"),
        },
        ["app_id", "deployment_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.commit_rollback",
        "Commit a pinned rollback so new deployments resume",
        {"app_id": _APP_ID},
        ["app_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.revert_rollback",
        "Revert a pinned rollback to the previous deployment",
        {"app_id": _APP_ID},
        ["app_id"],
        write=True,
    ),
    _cap(
        "digitalocean.apps.get_bandwidth_metrics",
        "Get daily bandwidth usage of an app",
        {
            "app_id": _APP_ID,
            "date": _str("Day to query as an RFC3339 timestamp, defaults to yesterday"),
        },
        ["app_id"],
    ),
    _cap(
        "digitalocean.apps.list_bandwidth_metrics",
        "Get daily bandwidth usage of several apps",
        {
            "app_ids": _arr("App IDs from digitalocean.apps.list"),
            "date": _str("Day to query as an RFC3339 timestamp, defaults to yesterday"),
        },
        ["app_ids"],
    ),
    _cap(
        "digitalocean.apps.get_health",
        "Get the health of an app's components",
        {"app_id": _APP_ID},
        ["app_id"],
    ),
    _cap("digitalocean.registries.list", "List container registries"),
    _cap(
        "digitalocean.registries.create",
        "Create a container registry",
        {
            "name": _str(
                "Globally unique lowercase name, letters, numbers, and dashes"
            ),
            "subscription_tier_slug": _REGISTRY_TIER,
            "region": _str("Region slug for registry storage, such as nyc3"),
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.registries.get",
        "Get a container registry",
        {"registry_name": _REGISTRY},
        ["registry_name"],
    ),
    _cap(
        "digitalocean.registries.delete",
        "Delete a container registry and all its images",
        {"registry_name": _REGISTRY},
        ["registry_name"],
        write=True,
    ),
    _cap(
        "digitalocean.registries.get_subscription", "Get the registry subscription tier"
    ),
    _cap(
        "digitalocean.registries.update_subscription",
        "Change the registry subscription tier",
        {"tier_slug": _REGISTRY_TIER},
        ["tier_slug"],
        write=True,
    ),
    _cap(
        "digitalocean.registries.get_options",
        "List registry subscription tiers and regions",
    ),
    _cap(
        "digitalocean.registries.get_garbage_collection",
        "Get the active garbage collection of a registry",
        {"registry_name": _REGISTRY},
        ["registry_name"],
    ),
    _cap(
        "digitalocean.registries.run_garbage_collection",
        "Start garbage collection on a registry",
        {"registry_name": _REGISTRY},
        ["registry_name"],
        write=True,
    ),
    _cap(
        "digitalocean.registries.list_garbage_collections",
        "List past garbage collections of a registry",
        _paged(registry_name=_REGISTRY),
        ["registry_name"],
    ),
    _cap(
        "digitalocean.registries.update_garbage_collection",
        "Cancel a running garbage collection",
        {
            "registry_name": _REGISTRY,
            "garbage_collection_uuid": _GC_ID,
            "cancel": _bool("Set true to cancel the garbage collection"),
        },
        ["registry_name", "garbage_collection_uuid", "cancel"],
        write=True,
    ),
    _cap(
        "digitalocean.registries.list_repositories",
        "List image repositories in a registry with latest manifest and tag count",
        _paged(
            registry_name=_REGISTRY,
            page_token=_str("Page token from the previous response links"),
        ),
        ["registry_name"],
    ),
    _cap(
        "digitalocean.registries.delete_repository",
        "Delete a repository and all its tags",
        {"registry_name": _REGISTRY, "repository_name": _REPOSITORY},
        ["registry_name", "repository_name"],
        write=True,
    ),
    _cap(
        "digitalocean.registries.list_repository_tags",
        "List image tags in a repository with digest, size, and update time",
        _paged(registry_name=_REGISTRY, repository_name=_REPOSITORY),
        ["registry_name", "repository_name"],
    ),
    _cap(
        "digitalocean.registries.delete_repository_tag",
        "Untag an image. Run garbage collection to free the space",
        {
            "registry_name": _REGISTRY,
            "repository_name": _REPOSITORY,
            "repository_tag": _str(
                "Tag from digitalocean.registries.list_repository_tags"
            ),
        },
        ["registry_name", "repository_name", "repository_tag"],
        write=True,
    ),
    _cap(
        "digitalocean.registries.list_repository_manifests",
        "List image manifests in a repository with digest, tags, and size",
        _paged(registry_name=_REGISTRY, repository_name=_REPOSITORY),
        ["registry_name", "repository_name"],
    ),
    _cap(
        "digitalocean.registries.delete_repository_manifest",
        "Delete a manifest and its tags from a repository",
        {
            "registry_name": _REGISTRY,
            "repository_name": _REPOSITORY,
            "manifest_digest": _str(
                "Digest from digitalocean.registries.list_repository_manifests, such as sha256:abc"
            ),
        },
        ["registry_name", "repository_name", "manifest_digest"],
        write=True,
    ),
    _cap(
        "digitalocean.registries.validate_name",
        "Check that a registry name is available",
        {"name": _str("Registry name to check")},
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.cdn.list_endpoints",
        "List Spaces CDN endpoints with origin, custom domain, and cache TTL",
        _paged(),
    ),
    _cap(
        "digitalocean.cdn.create_endpoint",
        "Create a CDN endpoint for a Spaces bucket",
        {
            "origin": _str(
                "Spaces bucket origin FQDN, such as static.nyc3.digitaloceanspaces.com"
            ),
            "ttl": _CDN_TTL,
            "certificate_id": _str(
                "Certificate ID from digitalocean.certificates.list for custom_domain"
            ),
            "custom_domain": _str("Custom subdomain FQDN served by the CDN"),
        },
        ["origin"],
        write=True,
    ),
    _cap(
        "digitalocean.cdn.get_endpoint",
        "Get a CDN endpoint's origin, custom domain, certificate, and cache TTL",
        {"cdn_id": _CDN_ID},
        ["cdn_id"],
    ),
    _cap(
        "digitalocean.cdn.update_endpoint",
        "Change the TTL or custom domain of a CDN endpoint",
        {
            "cdn_id": _CDN_ID,
            "ttl": _CDN_TTL,
            "certificate_id": _str(
                "Certificate ID from digitalocean.certificates.list"
            ),
            "custom_domain": _str("Custom subdomain FQDN, empty string to remove it"),
        },
        ["cdn_id"],
        write=True,
    ),
    _cap(
        "digitalocean.cdn.delete_endpoint",
        "Delete a CDN endpoint. Content is then served only from the Spaces origin",
        {"cdn_id": _CDN_ID},
        ["cdn_id"],
        write=True,
    ),
    _cap(
        "digitalocean.cdn.purge_cache",
        "Purge cached files from a CDN endpoint",
        {
            "cdn_id": _CDN_ID,
            "files": _arr("Paths to purge, such as assets/app.js or * for everything"),
        },
        ["cdn_id", "files"],
        write=True,
    ),
    _cap(
        "digitalocean.uptime.list_checks",
        "List uptime checks with target URL, type, regions, and enabled state",
        _paged(),
    ),
    _cap(
        "digitalocean.uptime.create_check",
        "Start an HTTP, HTTPS, or ping check of a target from chosen regions",
        {
            "name": _str("Display name of the check"),
            "type": _str("Check type", enum=["ping", "http", "https"]),
            "target": _str("URL or host to check"),
            "regions": _arr("Regions to check from, such as us_east, eu_west"),
            "enabled": _bool("Whether the check runs"),
        },
        ["name", "type", "target", "regions", "enabled"],
        write=True,
    ),
    _cap(
        "digitalocean.uptime.get_check",
        "Get an uptime check's target, type, regions, and enabled state",
        {"check_id": _CHECK_ID},
        ["check_id"],
    ),
    _cap(
        "digitalocean.uptime.update_check",
        "Change the name, target, type, regions, or enabled state of an uptime check",
        {
            "check_id": _CHECK_ID,
            "name": _str("New display name"),
            "type": _str("Check type", enum=["ping", "http", "https"]),
            "target": _str("URL or host to check"),
            "regions": _arr("Regions to check from, such as us_east, eu_west"),
            "enabled": _bool("Whether the check runs"),
        },
        ["check_id"],
        write=True,
    ),
    _cap(
        "digitalocean.uptime.delete_check",
        "Delete an uptime check and its alerts",
        {"check_id": _CHECK_ID},
        ["check_id"],
        write=True,
    ),
    _cap(
        "digitalocean.uptime.get_check_state",
        "Get the current state of an uptime check",
        {"check_id": _CHECK_ID},
        ["check_id"],
    ),
    _cap(
        "digitalocean.uptime.list_alerts",
        "List alerts of an uptime check",
        _paged(check_id=_CHECK_ID),
        ["check_id"],
    ),
    _cap(
        "digitalocean.uptime.create_alert",
        "Add an alert to an uptime check",
        {
            "check_id": _CHECK_ID,
            "name": _str("Display name of the alert"),
            "type": _UPTIME_ALERT_TYPE,
            "threshold": _int(
                "Threshold that triggers the alert, such as latency in ms"
            ),
            "comparison": _str(
                "Comparison against threshold", enum=["greater_than", "less_than"]
            ),
            "notifications": _UPTIME_NOTIFY,
            "period": _UPTIME_PERIOD,
        },
        ["check_id", "name", "type", "notifications", "period"],
        write=True,
    ),
    _cap(
        "digitalocean.uptime.get_alert",
        "Get an uptime check alert",
        {"check_id": _CHECK_ID, "alert_id": _UPTIME_ALERT_ID},
        ["check_id", "alert_id"],
    ),
    _cap(
        "digitalocean.uptime.update_alert",
        "Change an uptime check alert",
        {
            "check_id": _CHECK_ID,
            "alert_id": _UPTIME_ALERT_ID,
            "name": _str("Display name of the alert"),
            "type": _UPTIME_ALERT_TYPE,
            "threshold": _int(
                "Threshold that triggers the alert, such as latency in ms"
            ),
            "comparison": _str(
                "Comparison against threshold", enum=["greater_than", "less_than"]
            ),
            "notifications": _UPTIME_NOTIFY,
            "period": _UPTIME_PERIOD,
        },
        ["check_id", "alert_id", "name", "type", "notifications", "period"],
        write=True,
    ),
    _cap(
        "digitalocean.uptime.delete_alert",
        "Delete an uptime check alert",
        {"check_id": _CHECK_ID, "alert_id": _UPTIME_ALERT_ID},
        ["check_id", "alert_id"],
        write=True,
    ),
    _cap(
        "digitalocean.spaces_keys.list",
        "List Spaces access keys",
        _paged(
            name=_str("Only include keys with this name"),
            bucket=_str("Only include keys with grants on this bucket"),
            permission=_str(
                "Only include keys with this permission",
                enum=["read", "readwrite", "fullaccess"],
            ),
            sort=_str("Field to sort by, such as created_at"),
            sort_direction=_str("Sort direction", enum=["asc", "desc"]),
        ),
    ),
    _cap(
        "digitalocean.spaces_keys.create",
        "Create a Spaces access key. The secret is not returned",
        {"name": _str("Name for the key"), "grants": _SPACES_GRANTS},
        ["name", "grants"],
        write=True,
    ),
    _cap(
        "digitalocean.spaces_keys.get",
        "Get a Spaces access key",
        {"access_key": _SPACES_KEY},
        ["access_key"],
    ),
    _cap(
        "digitalocean.spaces_keys.update",
        "Rename a Spaces access key or change its grants",
        {
            "access_key": _SPACES_KEY,
            "name": _str("New name for the key"),
            "grants": _SPACES_GRANTS,
        },
        ["access_key"],
        write=True,
    ),
    _cap(
        "digitalocean.spaces_keys.delete",
        "Delete a Spaces access key",
        {"access_key": _SPACES_KEY},
        ["access_key"],
        write=True,
    ),
    _cap(
        "digitalocean.billing.get_balance",
        "Get the account balance and month to date usage",
    ),
    _cap(
        "digitalocean.billing.get_prepayment_config", "Get the prepayment configuration"
    ),
    _cap(
        "digitalocean.billing.get_prepayment_status",
        "Get the prepayment gate state, balance, and auto prepay setting",
    ),
    _cap("digitalocean.billing.list_history", "List billing history entries", _paged()),
    _cap(
        "digitalocean.billing.list_invoices",
        "List invoices and the current invoice preview",
        _paged(),
    ),
    _cap(
        "digitalocean.billing.get_invoice",
        "List the line items of an invoice",
        _paged(invoice_uuid=_INVOICE_ID),
        ["invoice_uuid"],
    ),
    _cap(
        "digitalocean.billing.get_invoice_summary",
        "Get an invoice's charges by product, overages, taxes, and credits",
        {"invoice_uuid": _INVOICE_ID},
        ["invoice_uuid"],
    ),
    _cap(
        "digitalocean.billing.list_insights",
        "List daily billing insights for a team or organization",
        _paged(
            account_urn=_str(
                "Account URN, such as do:team:<uuid> from digitalocean.get_account"
            ),
            start_date=_str("First day in YYYY-MM-DD format"),
            end_date=_str(
                "Last day in YYYY-MM-DD format, within 31 days of start_date"
            ),
        ),
        ["account_urn", "start_date", "end_date"],
    ),
    _cap(
        "digitalocean.functions.list_namespaces",
        "List Functions namespaces with region, label, and API host",
    ),
    _cap(
        "digitalocean.functions.create_namespace",
        "Create a Functions namespace in a region to hold functions and triggers",
        {
            "region": _str("Region slug for the namespace, such as nyc1"),
            "label": _str("Unique name for the namespace"),
        },
        ["region", "label"],
        write=True,
    ),
    _cap(
        "digitalocean.functions.get_namespace",
        "Get a Functions namespace. DigitalOcean needs function:admin, so this uses write",
        {"namespace_id": _NAMESPACE_ID},
        ["namespace_id"],
        write=True,
        destructive=False,
    ),
    _cap(
        "digitalocean.functions.delete_namespace",
        "Delete a Functions namespace and every function and trigger in it",
        {"namespace_id": _NAMESPACE_ID},
        ["namespace_id"],
        write=True,
    ),
    _cap(
        "digitalocean.functions.list_triggers",
        "List triggers in a namespace",
        {"namespace_id": _NAMESPACE_ID},
        ["namespace_id"],
    ),
    _cap(
        "digitalocean.functions.create_trigger",
        "Create a scheduled trigger for a function",
        {
            "namespace_id": _NAMESPACE_ID,
            "name": _str("Unique trigger name within the namespace"),
            "function": _str("Name of a function in the namespace"),
            "type": _str("Trigger type", enum=["SCHEDULED"]),
            "is_enabled": _bool("Whether the trigger fires"),
            "scheduled_details": _SCHEDULE,
        },
        ["namespace_id", "name", "function", "type", "is_enabled", "scheduled_details"],
        write=True,
    ),
    _cap(
        "digitalocean.functions.get_trigger",
        "Get a trigger's function, cron schedule, enabled state, and next run",
        {"namespace_id": _NAMESPACE_ID, "trigger_name": _TRIGGER},
        ["namespace_id", "trigger_name"],
    ),
    _cap(
        "digitalocean.functions.update_trigger",
        "Pause, resume, or reschedule a trigger",
        {
            "namespace_id": _NAMESPACE_ID,
            "trigger_name": _TRIGGER,
            "is_enabled": _bool("Whether the trigger fires"),
            "scheduled_details": _SCHEDULE,
        },
        ["namespace_id", "trigger_name"],
        write=True,
    ),
    _cap(
        "digitalocean.functions.delete_trigger",
        "Delete a trigger. Its function stops running on that schedule",
        {"namespace_id": _NAMESPACE_ID, "trigger_name": _TRIGGER},
        ["namespace_id", "trigger_name"],
        write=True,
    ),
    _cap(
        "digitalocean.functions.list_keys",
        "List access keys of a namespace, without secrets. Needs function:admin, so uses write",
        {"namespace_id": _NAMESPACE_ID},
        ["namespace_id"],
        write=True,
        destructive=False,
    ),
    _cap(
        "digitalocean.functions.create_key",
        "Create a namespace access key. The secret is not returned",
        {
            "namespace_id": _NAMESPACE_ID,
            "name": _str("Name for the key"),
            "expires_in": _str(
                "Lifetime such as 24h or 30d, never expires when omitted"
            ),
        },
        ["namespace_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.functions.update_key",
        "Rename a namespace access key",
        {
            "namespace_id": _NAMESPACE_ID,
            "key_id": _FN_KEY_ID,
            "name": _str("New name for the key"),
        },
        ["namespace_id", "key_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.functions.delete_key",
        "Delete a namespace access key",
        {"namespace_id": _NAMESPACE_ID, "key_id": _FN_KEY_ID},
        ["namespace_id", "key_id"],
        write=True,
    ),
    _cap(
        "digitalocean.nfs.list", "List NFS shares in a region", {"region": _NFS_REGION}
    ),
    _cap(
        "digitalocean.nfs.create",
        "Create an NFS share",
        {
            "name": _str("Name of the share"),
            "size_gib": _int("Size in GiB, at least 50"),
            "region": _NFS_REGION,
            "vpc_ids": _arr(
                "VPC IDs from digitalocean.vpcs.list that can reach the share"
            ),
            "performance_tier": _str("Performance tier, such as standard"),
        },
        ["name", "size_gib", "region", "vpc_ids"],
        write=True,
    ),
    _cap(
        "digitalocean.nfs.get",
        "Get an NFS share",
        {"nfs_id": _NFS_ID, "region": _NFS_REGION},
        ["nfs_id"],
    ),
    _cap(
        "digitalocean.nfs.delete",
        "Delete an NFS share and its data",
        {"nfs_id": _NFS_ID, "region": _NFS_REGION},
        ["nfs_id"],
        write=True,
    ),
    _cap(
        "digitalocean.nfs.action",
        "Resize, snapshot, attach, detach, or retier an NFS share",
        {
            "nfs_id": _NFS_ID,
            "type": _str(
                "Action type",
                enum=[
                    "resize",
                    "snapshot",
                    "attach",
                    "detach",
                    "reassign",
                    "switch_performance_tier",
                ],
            ),
            "region": _NFS_REGION,
            "params": _obj(
                "Action inputs, such as size_gib, name, vpc_id, or performance_tier"
            ),
        },
        ["nfs_id", "type"],
        write=True,
    ),
    _cap(
        "digitalocean.nfs.list_snapshots",
        "List NFS snapshots in a region",
        {
            "region": _NFS_REGION,
            "share_id": _str(
                "Only include snapshots of this share ID from digitalocean.nfs.list"
            ),
        },
    ),
    _cap(
        "digitalocean.nfs.get_snapshot",
        "Get an NFS snapshot's source share, size, and status",
        {"nfs_snapshot_id": _NFS_SNAPSHOT_ID, "region": _NFS_REGION},
        ["nfs_snapshot_id"],
    ),
    _cap(
        "digitalocean.nfs.delete_snapshot",
        "Delete an NFS snapshot. The source share is not changed",
        {"nfs_snapshot_id": _NFS_SNAPSHOT_ID, "region": _NFS_REGION},
        ["nfs_snapshot_id"],
        write=True,
    ),
    _cap(
        "digitalocean.nfs.create_access_point",
        "Create an access point on an NFS share",
        {
            "share_id": _NFS_ID,
            "name": _str("Access point name, unique per share"),
            "path": _str("Export sub path starting with /, such as /data"),
            "access_policy": _obj(
                "Access policy with allowed network CIDRs and permissions"
            ),
            "vpc_id": _str(
                "VPC ID from digitalocean.vpcs.list to pin the access point to"
            ),
        },
        ["share_id", "name", "path", "access_policy", "vpc_id"],
        write=True,
    ),
    _cap(
        "digitalocean.nfs.list_access_points",
        "List access points of an NFS share",
        {
            "share_id": _NFS_ID,
            "status": _str(
                "Only include access points in this status",
                enum=[
                    "ACCESS_POINT_CREATING",
                    "ACCESS_POINT_ACTIVE",
                    "ACCESS_POINT_FAILED",
                    "ACCESS_POINT_DELETED",
                ],
            ),
        },
        ["share_id"],
    ),
    _cap(
        "digitalocean.nfs.get_access_point",
        "Get an NFS access point's path, share, VPC, and access policy",
        {"access_point_id": _ACCESS_POINT_ID},
        ["access_point_id"],
    ),
    _cap(
        "digitalocean.nfs.delete_access_point",
        "Delete an NFS access point. Clients using it lose access",
        {"access_point_id": _ACCESS_POINT_ID},
        ["access_point_id"],
        write=True,
    ),
    _cap(
        "digitalocean.byoip_prefixes.list", "List bring your own IP prefixes", _paged()
    ),
    _cap(
        "digitalocean.byoip_prefixes.create",
        "Start onboarding a bring your own IP prefix",
        {
            "prefix": _str("IP prefix in CIDR notation"),
            "region": _REGION,
            "signature": _str("Signed ownership hash for the prefix"),
        },
        ["prefix", "region", "signature"],
        write=True,
    ),
    _cap(
        "digitalocean.byoip_prefixes.get",
        "Get a bring your own IP prefix",
        {"byoip_prefix_uuid": _BYOIP_ID},
        ["byoip_prefix_uuid"],
    ),
    _cap(
        "digitalocean.byoip_prefixes.update",
        "Start or stop advertising a bring your own IP prefix",
        {
            "byoip_prefix_uuid": _BYOIP_ID,
            "advertise": _bool("Whether DigitalOcean advertises the prefix"),
        },
        ["byoip_prefix_uuid", "advertise"],
        write=True,
    ),
    _cap(
        "digitalocean.byoip_prefixes.delete",
        "Delete a bring your own IP prefix",
        {"byoip_prefix_uuid": _BYOIP_ID},
        ["byoip_prefix_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.byoip_prefixes.list_ips",
        "List IPs in use from a bring your own IP prefix",
        _paged(byoip_prefix_uuid=_BYOIP_ID),
        ["byoip_prefix_uuid"],
    ),
    _cap(
        "digitalocean.partner_attachments.list",
        "List partner network attachments",
        _paged(),
    ),
    _cap(
        "digitalocean.partner_attachments.create",
        "Create a partner network attachment",
        {
            "name": _str("Unique name, letters, numbers, dashes, and periods"),
            "connection_bandwidth_in_mbps": _int(
                "Bandwidth in Mbps", enum=[1000, 2000, 5000, 10000]
            ),
            "region": _str("Region", enum=["nyc", "sfo", "fra", "ams", "sgp"]),
            "naas_provider": _str("Network as a service provider, such as MEGAPORT"),
            "vpc_ids": _arr("VPC IDs from digitalocean.vpcs.list to connect"),
            "parent_uuid": _str("Partner attachment ID to pair with for redundancy"),
            "bgp": _BGP,
            "redundancy_zone": _str(
                "Redundancy zone", enum=["MEGAPORT_BLUE", "MEGAPORT_RED"]
            ),
        },
        ["name", "connection_bandwidth_in_mbps", "region", "naas_provider", "vpc_ids"],
        write=True,
    ),
    _cap(
        "digitalocean.partner_attachments.get",
        "Get a partner network attachment",
        {"pa_id": _PA_ID},
        ["pa_id"],
    ),
    _cap(
        "digitalocean.partner_attachments.update",
        "Rename a partner attachment or change its VPCs or BGP",
        {
            "pa_id": _PA_ID,
            "name": _str("New name"),
            "vpc_ids": _arr("VPC IDs from digitalocean.vpcs.list to connect"),
            "bgp": _BGP,
        },
        ["pa_id"],
        write=True,
    ),
    _cap(
        "digitalocean.partner_attachments.delete",
        "Delete a partner network attachment",
        {"pa_id": _PA_ID},
        ["pa_id"],
        write=True,
    ),
    _cap(
        "digitalocean.partner_attachments.list_remote_routes",
        "List the remote CIDR routes of a partner network attachment",
        _paged(pa_id=_PA_ID),
        ["pa_id"],
    ),
    _cap(
        "digitalocean.partner_attachments.regenerate_service_key",
        "Regenerate the service key of a partner attachment. The key is not returned",
        {"pa_id": _PA_ID},
        ["pa_id"],
        write=True,
    ),
    _cap(
        "digitalocean.addons.list_apps",
        "List add-on applications available in the marketplace",
    ),
    _cap(
        "digitalocean.addons.get_app_metadata",
        "Get the metadata fields an add-on application needs",
        {"app_slug": _ADDON_APP},
        ["app_slug"],
    ),
    _cap("digitalocean.addons.list", "List provisioned add-on resources"),
    _cap(
        "digitalocean.addons.create",
        "Provision an add-on resource. May incur charges",
        {
            "app_slug": _ADDON_APP,
            "plan_slug": _str("Plan slug of the add-on application"),
            "name": _str("Name for the resource"),
            "metadata": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Metadata with name and value, fields from digitalocean.addons.get_app_metadata",
            },
            "linked_droplet_id": _int(
                "Droplet ID from digitalocean.droplets.list to link"
            ),
            "fleet_uuid": _str(
                "Project ID from digitalocean.projects.list for the resource"
            ),
        },
        ["app_slug", "plan_slug", "name", "metadata"],
        write=True,
    ),
    _cap(
        "digitalocean.addons.get",
        "Get an add-on resource",
        {"resource_uuid": _ADDON_ID},
        ["resource_uuid"],
    ),
    _cap(
        "digitalocean.addons.delete",
        "Deprovision an add-on resource",
        {"resource_uuid": _ADDON_ID},
        ["resource_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.addons.update",
        "Rename an add-on resource",
        {"resource_uuid": _ADDON_ID, "name": _str("New name for the resource")},
        ["resource_uuid", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.addons.update_plan",
        "Change the plan of an add-on resource. May change charges",
        {
            "resource_uuid": _ADDON_ID,
            "plan_slug": _str("New plan slug of the add-on application"),
        },
        ["resource_uuid", "plan_slug"],
        write=True,
    ),
    _cap("digitalocean.security.list_scans", "List security posture scans", _paged()),
    _cap(
        "digitalocean.security.create_scan",
        "Start a security posture scan",
        None,
        None,
        write=True,
    ),
    _cap(
        "digitalocean.security.get_scan",
        "Get a security scan with its findings",
        _paged(
            scan_id=_SCAN_ID,
            severity=_SEVERITY,
            type=_str("Only include findings of this type"),
        ),
        ["scan_id"],
    ),
    _cap(
        "digitalocean.security.get_latest_scan",
        "Get the latest security scan with its findings",
        _paged(severity=_SEVERITY, type=_str("Only include findings of this type")),
    ),
    _cap(
        "digitalocean.security.create_scan_rule",
        "Exclude a resource from future security scans",
        {"resource": _RESOURCE_URN},
        ["resource"],
        write=True,
    ),
    _cap(
        "digitalocean.security.list_affected_resources",
        "List resources affected by a scan finding",
        _paged(
            scan_id=_SCAN_ID,
            finding_uuid=_str("Finding ID from digitalocean.security.get_scan"),
        ),
        ["scan_id", "finding_uuid"],
    ),
    _cap(
        "digitalocean.security.get_settings",
        "Get security scan settings and plan coverage",
        _paged(),
    ),
    _cap(
        "digitalocean.security.update_plan",
        "Change which plan tiers security scans cover",
        {"tier_coverage": _obj("Coverage per plan tier, keyed by tier slug")},
        ["tier_coverage"],
        write=True,
    ),
    _cap(
        "digitalocean.security.create_suppression",
        "Suppress a scan rule for some resources",
        {
            "rule_uuid": _str(
                "Rule ID from a finding in digitalocean.security.get_scan"
            ),
            "resources": _URNS,
        },
        ["rule_uuid", "resources"],
        write=True,
    ),
    _cap(
        "digitalocean.security.delete_suppression",
        "Remove a scan rule suppression",
        {
            "suppression_uuid": _str(
                "Suppression ID from digitalocean.security.get_settings"
            )
        },
        ["suppression_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.organizations.list_teams",
        "List teams in the organization with their names and IDs",
    ),
    _cap(
        "digitalocean.organizations.create_team",
        "Create a team in the organization and invite members",
        {
            "name": _str("Name of the team"),
            "invitations": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Invites with email and role, owner is not allowed",
            },
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.list_subnets",
        "List subnets of a VPC",
        _paged(vpc_uuid=_VPC_ID),
        ["vpc_uuid"],
    ),
    _cap(
        "digitalocean.vpcs.create_subnet",
        "Create a subnet in a VPC",
        {
            "vpc_uuid": _VPC_ID,
            "name": _str("Name of the subnet"),
            "ip_range": _str("RFC1918 CIDR between /16 and /24, such as 10.10.1.0/24"),
        },
        ["vpc_uuid", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.get_subnet",
        "Get a VPC subnet",
        {"vpc_uuid": _VPC_ID, "subnet_uuid": _SUBNET_ID},
        ["vpc_uuid", "subnet_uuid"],
    ),
    _cap(
        "digitalocean.vpcs.update_subnet",
        "Rename a VPC subnet",
        {
            "vpc_uuid": _VPC_ID,
            "subnet_uuid": _SUBNET_ID,
            "name": _str("New name of the subnet"),
        },
        ["vpc_uuid", "subnet_uuid", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.delete_subnet",
        "Delete an empty VPC subnet",
        {"vpc_uuid": _VPC_ID, "subnet_uuid": _SUBNET_ID},
        ["vpc_uuid", "subnet_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.list_subnet_members",
        "List resources in a VPC subnet",
        _paged(
            vpc_uuid=_VPC_ID,
            subnet_uuid=_SUBNET_ID,
            resource_type=_str(
                "Only include this resource type",
                enum=[
                    "droplet",
                    "loadbalancer",
                    "kubernetes",
                    "dbaas",
                    "nat_gateway",
                    "app",
                    "nfs_share",
                ],
            ),
        ),
        ["vpc_uuid", "subnet_uuid"],
    ),
    _cap(
        "digitalocean.vpcs.list_routes",
        "List routes of a VPC",
        _paged(vpc_uuid=_VPC_ID),
        ["vpc_uuid"],
    ),
    _cap(
        "digitalocean.vpcs.list_subnet_routes",
        "List routes of a VPC subnet",
        _paged(vpc_uuid=_VPC_ID, subnet_uuid=_SUBNET_ID),
        ["vpc_uuid", "subnet_uuid"],
    ),
    _cap(
        "digitalocean.vpcs.create_subnet_route",
        "Add a route to a VPC subnet",
        {
            "vpc_uuid": _VPC_ID,
            "subnet_uuid": _SUBNET_ID,
            "destination_cidr": _str("Destination IPv4 CIDR, such as 0.0.0.0/0"),
            "target_urns": _arr("Next hop URNs, such as do:droplet:123456"),
        },
        ["vpc_uuid", "subnet_uuid", "destination_cidr", "target_urns"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.update_subnet_route",
        "Change the next hops of a VPC subnet route",
        {
            "vpc_uuid": _VPC_ID,
            "subnet_uuid": _SUBNET_ID,
            "route_uuid": _ROUTE_ID,
            "target_urns": _arr("Next hop URNs, such as do:droplet:123456"),
        },
        ["vpc_uuid", "subnet_uuid", "route_uuid", "target_urns"],
        write=True,
    ),
    _cap(
        "digitalocean.vpcs.delete_subnet_route",
        "Delete a VPC subnet route",
        {"vpc_uuid": _VPC_ID, "subnet_uuid": _SUBNET_ID, "route_uuid": _ROUTE_ID},
        ["vpc_uuid", "subnet_uuid", "route_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.vector_databases.list",
        "List vector databases with region, size, and status",
        _paged(),
    ),
    _cap(
        "digitalocean.vector_databases.create",
        "Create a vector database",
        {
            "name": _str("Name of the database"),
            "project_id": _str("Project ID from digitalocean.projects.list"),
            "region": _REGION,
            "size": _VECTOR_SIZE,
            "tags": _TAGS,
        },
        ["name", "project_id", "region", "size"],
        write=True,
    ),
    _cap(
        "digitalocean.vector_databases.get",
        "Get a vector database",
        {"id": _VECTOR_DB_ID},
        ["id"],
    ),
    _cap(
        "digitalocean.vector_databases.update",
        "Change the settings or project of a vector database",
        {
            "id": _VECTOR_DB_ID,
            "config": _obj("Advanced settings, such as default_quantization"),
            "project_id": _str("New project ID from digitalocean.projects.list"),
        },
        ["id"],
        write=True,
    ),
    _cap(
        "digitalocean.vector_databases.delete",
        "Delete a vector database",
        {"id": _VECTOR_DB_ID},
        ["id"],
        write=True,
    ),
    _cap(
        "digitalocean.vector_databases.list_backups",
        "List backups of a vector database",
        {"id": _VECTOR_DB_ID},
        ["id"],
    ),
    _cap(
        "digitalocean.vector_databases.get_restore_status",
        "Get the status of a vector database restore",
        {"id": _VECTOR_DB_ID, "backup_id": _VECTOR_BACKUP_ID},
        ["id", "backup_id"],
    ),
    _cap(
        "digitalocean.vector_databases.restore_backup",
        "Restore a vector database from a backup",
        {"id": _VECTOR_DB_ID, "backup_id": _VECTOR_BACKUP_ID},
        ["id", "backup_id"],
        write=True,
    ),
    _cap(
        "digitalocean.vector_databases.resize",
        "Change the size of a vector database",
        {"id": _VECTOR_DB_ID, "size": _VECTOR_SIZE},
        ["id", "size"],
        write=True,
    ),
    _cap(
        "digitalocean.vector_databases.update_tags",
        "Replace the tags of a vector database",
        {"id": _VECTOR_DB_ID, "tags": _TAGS},
        ["id", "tags"],
        write=True,
    ),
    _cap(
        "digitalocean.images.start_transfer",
        "Offer a custom image to another team",
        {
            "image_id": _IMAGE_ID,
            "recipient_email": _str("Email of the receiving account"),
            "recipient_uuid": _str("Team ID of the receiving account"),
        },
        ["image_id", "recipient_email", "recipient_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.images.accept_transfer",
        "Accept an image offered to this team",
        {
            "image_id": _int("Image ID from the transfer offer"),
            "transfer_id": _TRANSFER_ID,
            "recipient_uuid": _str(
                "Team ID of this account from digitalocean.get_account"
            ),
        },
        ["image_id", "transfer_id", "recipient_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.images.cancel_transfer",
        "Cancel an image transfer offer",
        {"image_id": _IMAGE_ID, "transfer_id": _TRANSFER_ID},
        ["image_id", "transfer_id"],
        write=True,
    ),
    _cap(
        "digitalocean.images.decline_transfer",
        "Decline an image offered to this team",
        {
            "image_id": _int("Image ID from the transfer offer"),
            "transfer_id": _TRANSFER_ID,
        },
        ["image_id", "transfer_id"],
        write=True,
    ),
    _cap(
        "digitalocean.monitoring.list_alert_policies",
        "List monitoring alert policies with metric, threshold, and notify targets",
        _paged(),
    ),
    _cap(
        "digitalocean.monitoring.create_alert_policy",
        "Alert by email or Slack when a droplet or app metric crosses a threshold",
        {**_ALERT_POLICY_PROPS},
        [
            "type",
            "description",
            "compare",
            "value",
            "window",
            "entities",
            "tags",
            "alerts",
            "enabled",
        ],
        write=True,
    ),
    _cap(
        "digitalocean.monitoring.get_alert_policy",
        "Get an alert policy's metric, threshold, window, and notify targets",
        {"alert_uuid": _ALERT_POLICY_ID},
        ["alert_uuid"],
    ),
    _cap(
        "digitalocean.monitoring.update_alert_policy",
        "Replace a monitoring alert policy",
        {"alert_uuid": _ALERT_POLICY_ID, **_ALERT_POLICY_PROPS},
        [
            "alert_uuid",
            "type",
            "description",
            "compare",
            "value",
            "window",
            "entities",
            "tags",
            "alerts",
            "enabled",
        ],
        write=True,
    ),
    _cap(
        "digitalocean.monitoring.delete_alert_policy",
        "Delete an alert policy. Its alerts stop firing",
        {"alert_uuid": _ALERT_POLICY_ID},
        ["alert_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.monitoring.get_droplet_metrics",
        "Get a droplet metric time series",
        {
            "metric": _str(
                "Metric to fetch",
                enum=[
                    "bandwidth",
                    "cpu",
                    "filesystem_free",
                    "filesystem_size",
                    "load_1",
                    "load_5",
                    "load_15",
                    "memory_cached",
                    "memory_free",
                    "memory_total",
                    "memory_available",
                ],
            ),
            "droplet_id": _DROPLET_ID,
            "start": _START,
            "end": _END,
            "interface": _str(
                "Network interface, required for bandwidth", enum=["private", "public"]
            ),
            "direction": _str(
                "Traffic direction, required for bandwidth",
                enum=["inbound", "outbound"],
            ),
        },
        ["metric", "droplet_id", "start", "end"],
    ),
    _cap(
        "digitalocean.monitoring.get_app_metrics",
        "Get an app metric time series",
        {
            "metric": _str(
                "Metric to fetch",
                enum=["memory_percentage", "cpu_percentage", "restart_count"],
            ),
            "app_id": _APP_ID,
            "app_component": _str(
                "Component name from the app spec, all components when omitted"
            ),
            "start": _START,
            "end": _END,
        },
        ["metric", "app_id", "start", "end"],
    ),
    _cap(
        "digitalocean.monitoring.get_load_balancer_metrics",
        "Get a load balancer metric time series",
        {
            "metric": _str(
                "Metric to fetch",
                enum=[
                    "frontend_connections_current",
                    "frontend_connections_limit",
                    "frontend_cpu_utilization",
                    "frontend_firewall_dropped_bytes",
                    "frontend_firewall_dropped_packets",
                    "frontend_http_responses",
                    "frontend_http_requests_per_second",
                    "frontend_network_throughput_http",
                    "frontend_network_throughput_udp",
                    "frontend_network_throughput_tcp",
                    "frontend_nlb_tcp_network_throughput",
                    "frontend_nlb_udp_network_throughput",
                    "frontend_tls_connections_current",
                    "frontend_tls_connections_limit",
                    "frontend_tls_connections_exceeding_rate_limit",
                    "droplets_http_session_duration_avg",
                    "droplets_http_session_duration_50p",
                    "droplets_http_session_duration_95p",
                    "droplets_http_response_time_avg",
                    "droplets_http_response_time_50p",
                    "droplets_http_response_time_95p",
                    "droplets_http_response_time_99p",
                    "droplets_queue_size",
                    "droplets_http_responses",
                    "droplets_connections",
                    "droplets_health_checks",
                    "droplets_downtime",
                ],
            ),
            "lb_id": _LB_ID,
            "start": _START,
            "end": _END,
        },
        ["metric", "lb_id", "start", "end"],
    ),
    _cap(
        "digitalocean.monitoring.get_autoscale_pool_metrics",
        "Get an autoscale pool metric time series",
        {
            "metric": _str(
                "Metric to fetch",
                enum=[
                    "current_instances",
                    "target_instances",
                    "current_cpu_utilization",
                    "target_cpu_utilization",
                    "current_memory_utilization",
                    "target_memory_utilization",
                ],
            ),
            "autoscale_pool_id": _POOL_ID,
            "start": _START,
            "end": _END,
        },
        ["metric", "autoscale_pool_id", "start", "end"],
    ),
    _cap(
        "digitalocean.monitoring.get_mysql_metrics",
        "Get a MySQL database metric time series",
        {
            "metric": _str(
                "Metric to fetch",
                enum=[
                    "cpu_usage",
                    "load",
                    "memory_usage",
                    "disk_usage",
                    "threads_connected",
                    "threads_created_rate",
                    "threads_active",
                    "index_vs_sequential_reads",
                    "op_rates",
                    "schema_throughput",
                    "schema_latency",
                ],
            ),
            "database_id": _DATABASE_ID,
            "start": _START,
            "end": _END,
            "aggregate": _str(
                "Required for cpu_usage, memory_usage, disk_usage, and load (avg or max only)",
                enum=["avg", "max", "min"],
            ),
            "variant": _str(
                "Required: load1/5/15 for load, an operation for op_rates and schema metrics",
                enum=[
                    "load1",
                    "load5",
                    "load15",
                    "select",
                    "insert",
                    "update",
                    "delete",
                    "fetch",
                ],
            ),
            "schema": _str(
                "Schema name, required for schema_throughput and schema_latency"
            ),
        },
        ["metric", "database_id", "start", "end"],
    ),
    _cap(
        "digitalocean.monitoring.list_destinations", "List log forwarding destinations"
    ),
    _cap(
        "digitalocean.monitoring.create_destination",
        "Create a log forwarding destination",
        {
            "name": _str("Name of the destination"),
            "type": _str(
                "Destination type", enum=["opensearch_dbaas", "opensearch_ext"]
            ),
            "config": _obj("OpenSearch endpoint, cluster, index, and credentials"),
        },
        ["type", "config"],
        write=True,
    ),
    _cap(
        "digitalocean.monitoring.get_destination",
        "Get a log forwarding destination",
        {"destination_uuid": _DESTINATION_ID},
        ["destination_uuid"],
    ),
    _cap(
        "digitalocean.monitoring.update_destination",
        "Change a log forwarding destination",
        {
            "destination_uuid": _DESTINATION_ID,
            "name": _str("Name of the destination"),
            "type": _str(
                "Destination type", enum=["opensearch_dbaas", "opensearch_ext"]
            ),
            "config": _obj("OpenSearch endpoint, cluster, index, and credentials"),
        },
        ["destination_uuid", "type", "config"],
        write=True,
    ),
    _cap(
        "digitalocean.monitoring.delete_destination",
        "Delete a log forwarding destination",
        {"destination_uuid": _DESTINATION_ID},
        ["destination_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.monitoring.list_sinks",
        "List log forwarding sinks",
        {"resource_id": _str("Only include sinks for this resource URN")},
    ),
    _cap(
        "digitalocean.monitoring.create_sink",
        "Forward logs of resources to a destination",
        {
            "destination_uuid": _DESTINATION_ID,
            "resources": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Resources with urn and name, such as do:dbaas:<uuid>",
            },
        },
        ["destination_uuid", "resources"],
        write=True,
    ),
    _cap(
        "digitalocean.monitoring.get_sink",
        "Get a log forwarding sink",
        {"sink_uuid": _SINK_ID},
        ["sink_uuid"],
    ),
    _cap(
        "digitalocean.monitoring.delete_sink",
        "Delete a log forwarding sink",
        {"sink_uuid": _SINK_ID},
        ["sink_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.insights.list_alert_instances",
        "List fired Insights alerts",
        _paged(
            status=_str(
                "Only include alerts in this status", enum=["active", "resolved"]
            ),
            rule_id=_RULE_ID,
            resource_urn=_str("Only include alerts for this resource URN"),
        ),
    ),
    _cap(
        "digitalocean.insights.get_alert_instance",
        "Get a fired Insights alert",
        {
            "id": _str(
                "Alert instance ID from digitalocean.insights.list_alert_instances"
            )
        },
        ["id"],
    ),
    _cap(
        "digitalocean.insights.list_alert_rules",
        "List Insights alert rules with their query, thresholds, and channels",
        _paged(resource_urn=_str("Only include rules for this resource URN")),
    ),
    _cap(
        "digitalocean.insights.create_alert_rule",
        "Notify channels when an Insights query crosses a threshold",
        {
            "spec": _obj(
                "Rule spec with name, query, thresholds, and notification channels"
            ),
            "status": _RULE_STATUS,
        },
        ["spec"],
        write=True,
    ),
    _cap(
        "digitalocean.insights.get_alert_rule",
        "Get an Insights alert rule's query, thresholds, and channels",
        {"id": _RULE_ID},
        ["id"],
    ),
    _cap(
        "digitalocean.insights.update_alert_rule",
        "Replace an Insights alert rule",
        {
            "id": _RULE_ID,
            "spec": _obj(
                "Rule spec with name, query, thresholds, and notification channels"
            ),
            "status": _RULE_STATUS,
        },
        ["id", "spec"],
        write=True,
    ),
    _cap(
        "digitalocean.insights.delete_alert_rule",
        "Delete an Insights alert rule. It stops firing",
        {"id": _RULE_ID},
        ["id"],
        write=True,
    ),
    _cap(
        "digitalocean.insights.list_notification_channels",
        "List Insights notification channels such as email, Slack, and webhooks",
        _paged(),
    ),
    _cap(
        "digitalocean.insights.create_notification_channel",
        "Add an email, Slack, or webhook target that alert rules can notify",
        {**_CHANNEL_PROPS},
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.insights.get_notification_channel",
        "Get an Insights notification channel's type and target, without secrets",
        {"id": _CHANNEL_ID},
        ["id"],
    ),
    _cap(
        "digitalocean.insights.update_notification_channel",
        "Replace an Insights notification channel",
        {"id": _CHANNEL_ID, **_CHANNEL_PROPS},
        ["id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.insights.delete_notification_channel",
        "Delete an Insights notification channel. Rules stop notifying it",
        {"id": _CHANNEL_ID},
        ["id"],
        write=True,
    ),
    _cap(
        "digitalocean.insights.query",
        "Run an instant PromQL query",
        {
            "region": _INSIGHTS_REGION,
            "query": _str("PromQL expression, such as do.droplets.cpu_time"),
            "time": _PROM_TIME,
            "timeout": _str("Evaluation timeout, such as 30s"),
        },
        ["region", "query"],
    ),
    _cap(
        "digitalocean.insights.query_range",
        "Run a PromQL query over a time range",
        {
            "region": _INSIGHTS_REGION,
            "query": _str("PromQL expression, such as do.droplets.cpu_time"),
            "start": _PROM_TIME,
            "end": _PROM_TIME,
            "step": _str("Resolution step, such as 15s or 1m"),
            "timeout": _str("Evaluation timeout, such as 30s"),
        },
        ["region", "query", "start", "end", "step"],
    ),
    _cap(
        "digitalocean.insights.list_labels",
        "List PromQL label names",
        {
            "region": _INSIGHTS_REGION,
            "start": _PROM_TIME,
            "end": _PROM_TIME,
            "match": _PROM_MATCH,
        },
        ["region"],
    ),
    _cap(
        "digitalocean.insights.list_label_values",
        "List values of a PromQL label",
        {
            "region": _INSIGHTS_REGION,
            "name": _str("Label name from digitalocean.insights.list_labels"),
            "start": _PROM_TIME,
            "end": _PROM_TIME,
            "match": _PROM_MATCH,
        },
        ["region", "name"],
    ),
    _cap(
        "digitalocean.insights.list_series",
        "Find PromQL series matching label selectors",
        {
            "region": _INSIGHTS_REGION,
            "match": _PROM_MATCH,
            "start": _PROM_TIME,
            "end": _PROM_TIME,
        },
        ["region", "match"],
    ),
    _cap(
        "digitalocean.insights.search_logs",
        "Search collected logs",
        {"region": _INSIGHTS_REGION, **_SEARCH_PROPS},
        ["region", "time_range"],
    ),
    _cap(
        "digitalocean.insights.search_traces",
        "Search collected traces",
        {"region": _INSIGHTS_REGION, **_SEARCH_PROPS},
        ["region", "time_range"],
    ),
    _cap(
        "digitalocean.insights.get_trace",
        "Get a trace with its spans",
        {
            "region": _INSIGHTS_REGION,
            "trace_id": _str("Trace ID, 32 lowercase hex characters"),
            "from": _str("Lookup window start, such as 24h or an RFC3339 timestamp"),
            "to": _str("Lookup window end, defaults to now"),
        },
        ["region", "trace_id"],
    ),
    _cap(
        "digitalocean.insights.search_spans",
        "Search collected spans",
        {"region": _INSIGHTS_REGION, **_SEARCH_PROPS},
        ["region", "time_range"],
    ),
    _cap(
        "digitalocean.insights.list_resources",
        "List which signals are enabled per resource",
        {
            "product_types": _arr("Only include these product types, such as droplet"),
            "regions": _arr("Only include these region slugs"),
            "page": _int("Page number to fetch, starting at 1"),
            "per_page": _int("Results per page"),
            "sort": _str("Sort field", enum=["resource_urn", "effective_at"]),
            "sort_direction": _str("Sort direction", enum=["asc", "desc"]),
        },
    ),
    _cap(
        "digitalocean.insights.get_resource",
        "Get which signals are enabled for a resource",
        {"resource_urn": _RESOURCE_URN},
        ["resource_urn"],
    ),
    _cap(
        "digitalocean.insights.update_resource_signals",
        "Enable or disable metrics, logs, or traces for a resource",
        {
            "resource_urn": _RESOURCE_URN,
            "region": _str(
                "Region slug, only for the first enablement of a regional resource"
            ),
            "metrics": _bool("Collect metrics"),
            "logs": _bool("Collect logs"),
            "traces": _bool("Collect traces"),
        },
        ["resource_urn"],
        write=True,
    ),
    _cap(
        "digitalocean.billing.get_invoice_csv",
        "Download the line items of an invoice as CSV text",
        {"invoice_uuid": _INVOICE_ID},
        ["invoice_uuid"],
    ),
]


_PAGE_SIZE = _int("Results per page, up to 200")
_PAGE_TOKEN = _str("next_page_token from the previous response")
_SORT_DIRECTION = _str(
    "Sort direction", enum=["SORT_DIRECTION_ASC", "SORT_DIRECTION_DESC"]
)
_DI_ID = _ref(
    "string",
    "Dedicated Inference ID from digitalocean.dedicated_inference.list",
    "digitalocean.dedicated_inference.list",
)
_DI_ACCELERATOR_ID = _ref(
    "string",
    "Accelerator ID from digitalocean.dedicated_inference.list_accelerators",
    "digitalocean.dedicated_inference.list_accelerators",
)
_DI_TOKEN_ID = _ref(
    "string",
    "Token ID from digitalocean.dedicated_inference.list_tokens",
    "digitalocean.dedicated_inference.list_tokens",
)
_DI_REGION = _str("Region slug", enum=["nyc2", "tor1", "atl1"])
_DI_SPEC = _obj(
    "Deployment spec with version, name, region, vpc, and model_deployments"
)
_DI_ACCESS_TOKENS = _obj(
    "Provider tokens for gated models, such as a Hugging Face token"
)
_MICROVM_ID = _ref(
    "string", "MicroVM ID from digitalocean.microvms.list", "digitalocean.microvms.list"
)
_MICROVM_CHECKPOINT_ID = _ref(
    "string",
    "Checkpoint ID from digitalocean.microvms.list_checkpoints",
    "digitalocean.microvms.list_checkpoints",
)
_HARNESS_CONFIG_ID = _ref(
    "string",
    "Environment config ID from digitalocean.harness.list_configs",
    "digitalocean.harness.list_configs",
)
_HARNESS_SESSION_ID = _ref(
    "string",
    "Session ID from digitalocean.harness.list_sessions",
    "digitalocean.harness.list_sessions",
)
_HARNESS_CHECKPOINT_ID = _ref(
    "string",
    "Checkpoint ID from digitalocean.harness.list_session_checkpoints",
    "digitalocean.harness.list_session_checkpoints",
)
_HARNESS_TEMPLATE_ID = _ref(
    "string",
    "Template ID from digitalocean.harness.list_templates",
    "digitalocean.harness.list_templates",
)
_HARNESS_BUILD_ID = _ref(
    "string",
    "Build ID from digitalocean.harness.list_template_builds",
    "digitalocean.harness.list_template_builds",
)
_HARNESS_TRIGGER_ID = _ref(
    "string",
    "Trigger ID from digitalocean.harness.list_triggers",
    "digitalocean.harness.list_triggers",
)
_HARNESS_EXECUTION_ID = _ref(
    "string",
    "Execution ID from digitalocean.harness.list_trigger_executions",
    "digitalocean.harness.list_trigger_executions",
)
_HARNESS_SESSION_STATUS = _str(
    "Only include sessions in this status",
    enum=[
        "SESSION_STATUS_PROVISIONING",
        "SESSION_STATUS_READY",
        "SESSION_STATUS_DETACHED",
        "SESSION_STATUS_DESTROYING",
        "SESSION_STATUS_DESTROYED",
        "SESSION_STATUS_FAILED",
        "SESSION_STATUS_PAUSED",
        "SESSION_STATUS_ALL",
    ],
)
_TRIGGER_OUTPUT = _obj("Output delivery with mode and its email or slack settings")
_TRIGGER_CRON = _obj("Cron settings with schedule and optional timezone")
_AG_ACTOR_ID = _str(
    "Session actor_id or connection user_id, up to 64 letters, digits, . _ -"
)
_AG_CONNECTION_ID = _ref(
    "string",
    "Connection ID from digitalocean.action_gateway.list_connections",
    "digitalocean.action_gateway.list_connections",
)
_AG_SERVER_REF = _ref(
    "string",
    "serverRef from digitalocean.action_gateway.list_mcp_servers",
    "digitalocean.action_gateway.list_mcp_servers",
)
_AG_VIEW_ID = _ref(
    "string",
    "Output view ID from digitalocean.action_gateway.list_output_views",
    "digitalocean.action_gateway.list_output_views",
)
_AG_SESSION_URN = _ref(
    "string",
    "Session URN from digitalocean.action_gateway.list_sessions",
    "digitalocean.action_gateway.list_sessions",
)
_AG_TOOLBELT = _ref(
    "string",
    "Toolbelt name from digitalocean.action_gateway.list_toolbelts",
    "digitalocean.action_gateway.list_toolbelts",
)
_AG_USER_ID = _ref(
    "string",
    "User ID from digitalocean.action_gateway.list_users",
    "digitalocean.action_gateway.list_users",
)
_AG_TOOL_SLUG = _str(
    "Tool slug from digitalocean.action_gateway.list_tools, such as exa_search"
)
_AG_TOOL_SLUGS = _arr(
    "Tool slugs from digitalocean.action_gateway.list_tools, optionally @version"
)
_AG_WINDOW = _str(
    "Window to aggregate over, 24 hours by default",
    enum=[
        "HEALTH_WINDOW_ONE_HOUR",
        "HEALTH_WINDOW_TWENTY_FOUR_HOURS",
        "HEALTH_WINDOW_SEVEN_DAYS",
        "HEALTH_WINDOW_THIRTY_DAYS",
    ],
)
_AG_TOOL = _str(
    "Tool slug from digitalocean.action_gateway.list_tools, optionally @version"
)
_AG_TOOL_ID = _str("Tool version ID, instead of tool")
_AG_VIEW_FIELDS = _arr("Dotted output paths of the tool to keep, 1 to 64")
_AG_STATUS = _str(
    "Toolbelt status, active by default", enum=["active", "deprecated", "all"]
)
_AG_VERSION = _str("Toolbelt version number, latest when omitted")
_GENAI_AGENT_ID = _ref(
    "string",
    "Agent ID from digitalocean.genai.list_agents",
    "digitalocean.genai.list_agents",
)
_GENAI_AGENT_KEY_ID = _ref(
    "string",
    "Agent API key ID from digitalocean.genai.list_agent_api_keys",
    "digitalocean.genai.list_agent_api_keys",
)
_GENAI_FUNCTION_ID = _str(
    "Function route ID from the agent's functions in digitalocean.genai.get_agent"
)
_GENAI_GUARDRAIL_ID = _str(
    "Guardrail ID from the agent's guardrails in digitalocean.genai.get_agent"
)
_GENAI_KB_ID = _ref(
    "string",
    "Knowledge base ID from digitalocean.genai.list_knowledge_bases",
    "digitalocean.genai.list_knowledge_bases",
)
_GENAI_DATA_SOURCE_ID = _ref(
    "string",
    "Data source ID from digitalocean.genai.list_knowledge_base_data_sources",
    "digitalocean.genai.list_knowledge_base_data_sources",
)
_GENAI_ANTHROPIC_KEY_ID = _ref(
    "string",
    "Key ID from digitalocean.genai.list_anthropic_api_keys",
    "digitalocean.genai.list_anthropic_api_keys",
)
_GENAI_OPENAI_KEY_ID = _ref(
    "string",
    "Key ID from digitalocean.genai.list_openai_api_keys",
    "digitalocean.genai.list_openai_api_keys",
)
_GENAI_MODEL_KEY_ID = _ref(
    "string",
    "Key ID from digitalocean.genai.list_model_api_keys",
    "digitalocean.genai.list_model_api_keys",
)
_GENAI_CUSTOM_MODEL_ID = _ref(
    "string",
    "Custom model ID from digitalocean.genai.list_custom_models",
    "digitalocean.genai.list_custom_models",
)
_GENAI_DATASET_ID = _ref(
    "string",
    "Dataset ID from digitalocean.genai.list_evaluation_datasets",
    "digitalocean.genai.list_evaluation_datasets",
)
_GENAI_CUSTOM_METRIC_ID = _ref(
    "string",
    "Metric ID from digitalocean.genai.list_evaluation_metrics",
    "digitalocean.genai.list_evaluation_metrics",
)
_GENAI_EVAL_RUN_ID = _str(
    "Run ID from digitalocean.genai.list_evaluation_runs_by_test_case"
)
_GENAI_TEST_CASE_ID = _ref(
    "string",
    "Test case ID from digitalocean.genai.list_evaluation_test_cases",
    "digitalocean.genai.list_evaluation_test_cases",
)
_GENAI_TEST_CASE_VERSION = _int("Test case version, latest when omitted")
_GENAI_INDEXING_JOB_ID = _ref(
    "string",
    "Indexing job ID from digitalocean.genai.list_indexing_jobs",
    "digitalocean.genai.list_indexing_jobs",
)
_GENAI_PRESET_ID = _ref(
    "string",
    "Preset ID from digitalocean.genai.list_model_evaluation_presets",
    "digitalocean.genai.list_model_evaluation_presets",
)
_GENAI_MODEL_EVAL_RUN_ID = _ref(
    "string",
    "Run ID from digitalocean.genai.list_model_evaluation_runs",
    "digitalocean.genai.list_model_evaluation_runs",
)
_GENAI_ROUTER_ID = _ref(
    "string",
    "Model router ID from digitalocean.genai.list_model_routers",
    "digitalocean.genai.list_model_routers",
)
_GENAI_LIBRARY_ID = _ref(
    "string",
    "Library entry ID from digitalocean.genai.list_scenario_library",
    "digitalocean.genai.list_scenario_library",
)
_GENAI_SCENARIO_SET_ID = _ref(
    "string",
    "Scenario set ID from digitalocean.genai.list_scenario_sets",
    "digitalocean.genai.list_scenario_sets",
)
_GENAI_SIM_RUN_ID = _ref(
    "string",
    "Simulation run ID from digitalocean.genai.list_simulation_runs",
    "digitalocean.genai.list_simulation_runs",
)
_GENAI_EPISODE_ID = _ref(
    "string",
    "Episode ID from digitalocean.genai.list_simulation_episodes",
    "digitalocean.genai.list_simulation_episodes",
)
_GENAI_WORKSPACE_ID = _ref(
    "string",
    "Workspace ID from digitalocean.genai.list_workspaces",
    "digitalocean.genai.list_workspaces",
)
_GENAI_SCHEDULE_ID = _str("Schedule ID from digitalocean.genai.get_scheduled_indexing")
_GENAI_AGENT_PROPS = {
    "name": _str("Agent name"),
    "description": _str("Description of the agent, not used in inference"),
    "instruction": _str("System instruction that guides the agent"),
    "model_uuid": _str("Foundation model ID from digitalocean.genai.list_models"),
    "model_router_uuid": _str(
        "Model router ID from digitalocean.genai.list_model_routers"
    ),
    "router_preset_slug": _str(
        "Router preset slug from digitalocean.genai.list_model_router_presets"
    ),
    "anthropic_key_uuid": _str(
        "Key ID from digitalocean.genai.list_anthropic_api_keys"
    ),
    "open_ai_key_uuid": _str("Key ID from digitalocean.genai.list_openai_api_keys"),
    "model_provider_key_uuid": _str("Model provider key ID for third party models"),
    "project_id": _str("Project ID from digitalocean.projects.list"),
    "workspace_uuid": _str("Workspace ID from digitalocean.genai.list_workspaces"),
    "mcp_servers": {
        "type": "array",
        "items": {"type": "object"},
        "description": "MCP servers with server_url, server_label, and optional allowed_tools",
    },
    "reasoning_effort": _str("Reasoning effort for models that support it"),
    "thinking_token_budget": _int("Token budget for model thinking"),
    "web_fetch_enabled": _bool("Let the agent fetch public web pages"),
    "web_search_enabled": _bool("Let the agent search the public web"),
    "tags": _TAGS,
}
_GENAI_KEY_PROPS = {
    "name": _str("Name of the key"),
    "api_key": _str("Provider API key value; it is stored and never returned"),
}
_GENAI_ROUTER_PROPS = {
    "name": _str("Router name of lowercase letters, digits, and hyphens"),
    "description": _str("Router description"),
    "fallback_models": _arr("Fallback model IDs in failover order, at least one"),
    "policies": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Routing policies with task and model selection",
    },
}
_GENAI_CHUNKING = {
    "chunking_algorithm": _str(
        "Chunking algorithm",
        enum=[
            "CHUNKING_ALGORITHM_SECTION_BASED",
            "CHUNKING_ALGORITHM_HIERARCHICAL",
            "CHUNKING_ALGORITHM_SEMANTIC",
            "CHUNKING_ALGORITHM_FIXED_LENGTH",
        ],
    ),
    "chunking_options": _obj(
        "Options for the chunking algorithm, such as max_chunk_size"
    ),
}

CAPABILITIES += [
    _cap(
        "digitalocean.dedicated_inference.list",
        "List Dedicated Inference deployments",
        _paged(region=_DI_REGION),
    ),
    _cap(
        "digitalocean.dedicated_inference.create",
        "Create a Dedicated Inference deployment",
        {"spec": _DI_SPEC, "access_tokens": _DI_ACCESS_TOKENS},
        ["spec"],
        write=True,
    ),
    _cap(
        "digitalocean.dedicated_inference.get",
        "Get a Dedicated Inference deployment",
        {"dedicated_inference_id": _DI_ID},
        ["dedicated_inference_id"],
    ),
    _cap(
        "digitalocean.dedicated_inference.update",
        "Change the spec or provider tokens of a Dedicated Inference",
        {
            "dedicated_inference_id": _DI_ID,
            "spec": _DI_SPEC,
            "access_tokens": _DI_ACCESS_TOKENS,
        },
        ["dedicated_inference_id"],
        write=True,
    ),
    _cap(
        "digitalocean.dedicated_inference.delete",
        "Delete a Dedicated Inference deployment",
        {"dedicated_inference_id": _DI_ID},
        ["dedicated_inference_id"],
        write=True,
    ),
    _cap(
        "digitalocean.dedicated_inference.list_accelerators",
        "List the GPU accelerators of a Dedicated Inference",
        _paged(
            dedicated_inference_id=_DI_ID,
            slug=_str("Only include accelerators with this GPU slug"),
        ),
        ["dedicated_inference_id"],
    ),
    _cap(
        "digitalocean.dedicated_inference.get_accelerator",
        "Get a GPU accelerator of a Dedicated Inference",
        {"dedicated_inference_id": _DI_ID, "accelerator_id": _DI_ACCELERATOR_ID},
        ["dedicated_inference_id", "accelerator_id"],
    ),
    _cap(
        "digitalocean.dedicated_inference.get_ca",
        "Get the CA certificate of a Dedicated Inference endpoint",
        {"dedicated_inference_id": _DI_ID},
        ["dedicated_inference_id"],
    ),
    _cap(
        "digitalocean.dedicated_inference.list_tokens",
        "List access tokens of a Dedicated Inference",
        _paged(dedicated_inference_id=_DI_ID),
        ["dedicated_inference_id"],
    ),
    _cap(
        "digitalocean.dedicated_inference.create_token",
        "Create an access token for a Dedicated Inference",
        {"dedicated_inference_id": _DI_ID, "name": _str("Name for the new token")},
        ["dedicated_inference_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.dedicated_inference.delete_token",
        "Revoke an access token of a Dedicated Inference",
        {"dedicated_inference_id": _DI_ID, "token_id": _DI_TOKEN_ID},
        ["dedicated_inference_id", "token_id"],
        write=True,
    ),
    _cap(
        "digitalocean.dedicated_inference.list_sizes",
        "List Dedicated Inference GPU sizes and enabled regions",
    ),
    _cap(
        "digitalocean.dedicated_inference.get_gpu_model_config",
        "List which models run on which GPU sizes",
    ),
    _cap(
        "digitalocean.microvms.list",
        "List MicroVMs with region, size, and state",
        _paged(
            region=_str("Only include MicroVMs in this region slug"),
            name=_str("Only include the MicroVM with this exact name"),
            tag_name=_str("Only include MicroVMs with this tag"),
        ),
    ),
    _cap(
        "digitalocean.microvms.create",
        "Create a MicroVM from an OCI image or a checkpoint",
        {
            "name": _str(
                "Unique name of 1 to 63 lowercase letters, digits, and hyphens"
            ),
            "source": _obj("Source with exactly one of oci_ref or checkpoint_id"),
            "region": _REGION,
            "size": _obj(
                "Size with a cpu and memory pair from digitalocean.microvms.get_options"
            ),
            "networking": _str("Outbound networking mode", enum=["public", "vpc"]),
            "vpc_uuid": _str(
                "VPC ID from digitalocean.vpcs.list, required for vpc networking"
            ),
            "auto_pause": _obj("Auto pause settings with idle_timeout"),
            "auto_resume": _bool(
                "Resume on an HTTP request, command, or console session"
            ),
            "http_port": _int("Guest port that serves HTTP, 8080 by default"),
            "http_protocol": _str("Protocol of the HTTP port", enum=["http", "http2"]),
            "ports": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Guest ports to declare, up to five, including http_port",
            },
            "environment": _obj("Environment variables passed in at boot"),
            "tags": _TAGS,
        },
        ["name", "source"],
        write=True,
    ),
    _cap(
        "digitalocean.microvms.get_options",
        "List MicroVM regions, sizes, prices, and account limits",
    ),
    _cap(
        "digitalocean.microvms.list_checkpoints",
        "List MicroVM checkpoints newest first, optionally for one MicroVM",
        _paged(microvm_id=_str("Only include checkpoints of this MicroVM ID")),
    ),
    _cap(
        "digitalocean.microvms.get_checkpoint",
        "Get a MicroVM checkpoint's source MicroVM, size, and creation time",
        {"checkpoint_id": _MICROVM_CHECKPOINT_ID},
        ["checkpoint_id"],
    ),
    _cap(
        "digitalocean.microvms.delete_checkpoint",
        "Delete a MicroVM checkpoint. It can no longer be restored",
        {"checkpoint_id": _MICROVM_CHECKPOINT_ID},
        ["checkpoint_id"],
        write=True,
    ),
    _cap(
        "digitalocean.microvms.get",
        "Get a MicroVM's region, size, state, ports, and endpoint URLs",
        {"microvm_id": _MICROVM_ID},
        ["microvm_id"],
    ),
    _cap(
        "digitalocean.microvms.delete",
        "Delete a MicroVM and the data on its disk. Its checkpoints are kept",
        {"microvm_id": _MICROVM_ID},
        ["microvm_id"],
        write=True,
    ),
    _cap(
        "digitalocean.microvms.pause",
        "Pause a MicroVM, keeping its memory, files, and processes for resume",
        {"microvm_id": _MICROVM_ID},
        ["microvm_id"],
        write=True,
    ),
    _cap(
        "digitalocean.microvms.resume",
        "Resume a paused MicroVM",
        {"microvm_id": _MICROVM_ID},
        ["microvm_id"],
        write=True,
    ),
    _cap(
        "digitalocean.microvms.run_command",
        "Run a command in a MicroVM and return its output",
        {
            "microvm_id": _MICROVM_ID,
            "argv": _arr("Command and its arguments, run without a shell"),
            "cwd": _str("Working directory to run the command in"),
        },
        ["microvm_id", "argv"],
        write=True,
    ),
    _cap(
        "digitalocean.microvms.create_checkpoint",
        "Checkpoint the state of a MicroVM",
        {
            "microvm_id": _MICROVM_ID,
            "name": _str("Checkpoint name, generated when omitted"),
        },
        ["microvm_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.list_configs",
        "List agent environment configs",
        {
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
            "search": _str("Only include configs whose name contains this text"),
        },
    ),
    _cap(
        "digitalocean.harness.create_config",
        "Create an agent environment config from a manifest",
        {
            "name": _str("Config name, unique among the team's configs"),
            "manifest_yaml": _str("Environment spec YAML text, up to 512 KiB"),
            "insights": _obj("Insights opt in with metrics, logs, and traces flags"),
        },
        ["name", "manifest_yaml"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.get_config",
        "Get an agent environment config and its spec",
        {"config_id": _HARNESS_CONFIG_ID},
        ["config_id"],
    ),
    _cap(
        "digitalocean.harness.delete_config",
        "Delete an agent environment config",
        {"config_id": _HARNESS_CONFIG_ID},
        ["config_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.clone_config",
        "Clone an agent environment config under a new name",
        {
            "config_id": _HARNESS_CONFIG_ID,
            "name": _str("New config name, unique among the team's configs"),
            "secrets": _obj(
                "Secret slot values the source declares; they are never returned"
            ),
            "oauth_assignments": _obj(
                "OAuth slot to OAuth assignment ID map the source declares"
            ),
        },
        ["config_id", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.list_config_sessions",
        "List sessions created from an environment config",
        {
            "config_id": _HARNESS_CONFIG_ID,
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
            "status": _HARNESS_SESSION_STATUS,
        },
        ["config_id"],
    ),
    _cap(
        "digitalocean.harness.list_sessions",
        "List agent sessions",
        {
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
            "status": _HARNESS_SESSION_STATUS,
            "name": _str("Only include the live session with this exact name"),
            "search": _str("Only include sessions whose name contains this text"),
        },
    ),
    _cap(
        "digitalocean.harness.create_session",
        "Start an agent session from an environment config",
        {
            "name": _str("Session name, not UUID shaped"),
            "config_id": _str(
                "Environment config ID from digitalocean.harness.list_configs"
            ),
            "resume_on_topoff": _bool(
                "Resume automatically when the prepaid balance is restored"
            ),
            "openai_session_id": _str(
                "OpenAI Agents session ID, only for the codex-agentapi adapter"
            ),
        },
        ["name", "config_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.validate_policy",
        "Check a manifest's tool permission policy without a session",
        {"manifest_yaml": _str("Agent manifest YAML text to check")},
        ["manifest_yaml"],
    ),
    _cap("digitalocean.harness.list_sandbox_sizes", "List agent sandbox sizes"),
    _cap(
        "digitalocean.harness.delete_session",
        "Destroy an agent session and its sandbox",
        {"session_id": _HARNESS_SESSION_ID},
        ["session_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.get_session",
        "Get an agent session",
        {"session_id": _HARNESS_SESSION_ID},
        ["session_id"],
    ),
    _cap(
        "digitalocean.harness.update_session",
        "Change the settings of an agent session",
        {
            "session_id": _HARNESS_SESSION_ID,
            "resume_on_topoff": _bool(
                "Resume automatically when the prepaid balance is restored"
            ),
        },
        ["session_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.list_session_checkpoints",
        "List checkpoints of an agent session",
        {
            "session_id": _HARNESS_SESSION_ID,
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
        },
        ["session_id"],
    ),
    _cap(
        "digitalocean.harness.create_session_checkpoint",
        "Checkpoint the sandbox state of an agent session",
        {
            "session_id": _HARNESS_SESSION_ID,
            "label": _str("Label stored on the checkpoint"),
        },
        ["session_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.get_session_checkpoint",
        "Get a checkpoint of an agent session",
        {"session_id": _HARNESS_SESSION_ID, "checkpoint_id": _HARNESS_CHECKPOINT_ID},
        ["session_id", "checkpoint_id"],
    ),
    _cap(
        "digitalocean.harness.delete_session_checkpoint",
        "Delete a checkpoint of an agent session",
        {"session_id": _HARNESS_SESSION_ID, "checkpoint_id": _HARNESS_CHECKPOINT_ID},
        ["session_id", "checkpoint_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.rollback_session",
        "Rewind an agent session to a checkpoint",
        {"session_id": _HARNESS_SESSION_ID, "checkpoint_id": _HARNESS_CHECKPOINT_ID},
        ["session_id", "checkpoint_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.fork_session",
        "Create child sessions from a checkpoint of a session",
        {
            "session_id": _HARNESS_SESSION_ID,
            "from_checkpoint_id": _str(
                "Ready checkpoint ID to fork from, a new one when omitted"
            ),
            "count": _int("Number of child sessions, 1 to 4", minimum=1, maximum=4),
        },
        ["session_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.resolve_hitl",
        "Approve, reject, or defer a pending human review request",
        {
            "session_id": _HARNESS_SESSION_ID,
            "request_id": _str("Review request ID from the session's events"),
            "outcome": _str(
                "Decision",
                enum=[
                    "HITL_OUTCOME_APPROVE",
                    "HITL_OUTCOME_REJECT",
                    "HITL_OUTCOME_DEFER",
                ],
            ),
            "reason": _str("Reason recorded in the audit trail"),
        },
        ["session_id", "request_id", "outcome"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.send_input",
        "Send a chat message into an agent session",
        {
            "session_id": _HARNESS_SESSION_ID,
            "text": _str("Message to deliver to the agent"),
        },
        ["session_id", "text"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.pause_session",
        "Pause the sandbox of an agent session",
        {"session_id": _HARNESS_SESSION_ID},
        ["session_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.resume_session",
        "Resume a paused agent session",
        {"session_id": _HARNESS_SESSION_ID},
        ["session_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.exec_in_sandbox",
        "Run a one shot command in an agent session's sandbox",
        {
            "session_id": _HARNESS_SESSION_ID,
            "argv": _arr("Program and arguments, run without a shell"),
            "workdir": _str("Working directory, /workspace by default"),
            "stdin": _str("Base64 stdin sent in full before EOF"),
            "timeout_seconds": _int(
                "Timeout in seconds, 60 by default and at most 240"
            ),
        },
        ["session_id", "argv"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.get_session_ingress",
        "Get the public HTTPS URL of a session's agent server",
        {"session_id": _HARNESS_SESSION_ID},
        ["session_id"],
    ),
    _cap(
        "digitalocean.harness.list_templates",
        "List the team's custom agent templates",
        {"page_size": _PAGE_SIZE, "page_token": _PAGE_TOKEN},
    ),
    _cap(
        "digitalocean.harness.create_template",
        "Create a custom agent template and start its build",
        {
            "name": _str("Template name"),
            "base_template": _str(
                "Base template key, such as coding-base or langgraph"
            ),
            "source_oci_ref": _str("OCI image reference to build from"),
        },
        ["name", "base_template", "source_oci_ref"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.get_template",
        "Get a custom agent template",
        {"template_id": _HARNESS_TEMPLATE_ID},
        ["template_id"],
    ),
    _cap(
        "digitalocean.harness.update_template",
        "Change a template's source and start a new build",
        {
            "template_id": _HARNESS_TEMPLATE_ID,
            "source_oci_ref": _str("New OCI image reference to build from"),
            "base_template": _str("New base template key"),
        },
        ["template_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.delete_template",
        "Delete a custom agent template",
        {"template_id": _HARNESS_TEMPLATE_ID},
        ["template_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.list_template_builds",
        "List build history of a custom agent template",
        {
            "template_id": _HARNESS_TEMPLATE_ID,
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
        },
        ["template_id"],
    ),
    _cap(
        "digitalocean.harness.get_template_build",
        "Get a build of a custom agent template",
        {"template_id": _HARNESS_TEMPLATE_ID, "build_id": _HARNESS_BUILD_ID},
        ["template_id", "build_id"],
    ),
    _cap(
        "digitalocean.harness.list_triggers",
        "List agent webhook and cron triggers",
        {
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
            "kind": _str("Only include this kind", enum=["webhook", "cron"]),
            "status": _str("Only include this status", enum=["active", "paused"]),
        },
    ),
    _cap(
        "digitalocean.harness.create_trigger",
        "Create a webhook or cron trigger that runs an agent",
        {
            "kind": _str("How the trigger fires", enum=["webhook", "cron"]),
            "name": _str("Team unique trigger name, not UUID shaped"),
            "session_mode": _str(
                "New session per fire, or reuse a paused one", enum=["fresh", "reuse"]
            ),
            "prompt_template": _str("Prompt sent on each fire"),
            "output": _TRIGGER_OUTPUT,
            "session_template": _str("Agent manifest YAML or JSON, for fresh mode"),
            "bound_session_id": _str(
                "Paused session ID from digitalocean.harness.list_reusable_sessions"
            ),
            "webhook": _obj("Webhook settings, such as provider"),
            "cron": _TRIGGER_CRON,
        },
        ["kind", "name", "session_mode", "prompt_template", "output"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.get_trigger_by_session",
        "Find the trigger that created or binds a session",
        {"session_id": _HARNESS_SESSION_ID},
        ["session_id"],
    ),
    _cap(
        "digitalocean.harness.list_reusable_sessions",
        "List paused sessions a reuse trigger can bind",
        {"page_size": _PAGE_SIZE, "page_token": _PAGE_TOKEN},
    ),
    _cap(
        "digitalocean.harness.get_trigger",
        "Get an agent trigger",
        {"trigger_id": _HARNESS_TRIGGER_ID},
        ["trigger_id"],
    ),
    _cap(
        "digitalocean.harness.update_trigger",
        "Change, pause, or re-enable an agent trigger",
        {
            "trigger_id": _HARNESS_TRIGGER_ID,
            "name": _str("New team unique trigger name"),
            "status": _str("Trigger state", enum=["active", "paused"]),
            "prompt_template": _str("New prompt sent on each fire"),
            "output": _TRIGGER_OUTPUT,
            "session_template": _str("Full replacement agent manifest, for fresh mode"),
            "bound_session_id": _str(
                "Paused session ID from digitalocean.harness.list_reusable_sessions"
            ),
            "cron": _TRIGGER_CRON,
        },
        ["trigger_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.delete_trigger",
        "Delete an agent trigger",
        {"trigger_id": _HARNESS_TRIGGER_ID},
        ["trigger_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.list_trigger_executions",
        "List executions of an agent trigger",
        {
            "trigger_id": _HARNESS_TRIGGER_ID,
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
            "status": _str(
                "Only include this status",
                enum=["pending", "running", "succeeded", "failed"],
            ),
        },
        ["trigger_id"],
    ),
    _cap(
        "digitalocean.harness.get_trigger_execution",
        "Get an execution of an agent trigger with its payload",
        {"trigger_id": _HARNESS_TRIGGER_ID, "execution_id": _HARNESS_EXECUTION_ID},
        ["trigger_id", "execution_id"],
    ),
    _cap(
        "digitalocean.harness.cancel_trigger_execution",
        "Cancel a running execution of an agent trigger",
        {
            "trigger_id": _HARNESS_TRIGGER_ID,
            "execution_id": _HARNESS_EXECUTION_ID,
            "force": _bool("Cancel even if the execution has not started a run"),
        },
        ["trigger_id", "execution_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.rotate_trigger_secret",
        "Issue a new webhook signing secret for a trigger",
        {
            "trigger_id": _HARNESS_TRIGGER_ID,
            "grace_period_seconds": _int(
                "Seconds the old secret keeps working, 300 by default"
            ),
        },
        ["trigger_id"],
        write=True,
    ),
    _cap(
        "digitalocean.harness.list_webhook_providers",
        "List supported webhook providers for triggers",
    ),
    _cap(
        "digitalocean.action_gateway.get_actor_limits",
        "Get the configured and effective limits of an actor",
        {"actor_id": _AG_ACTOR_ID},
        ["actor_id"],
    ),
    _cap(
        "digitalocean.action_gateway.clear_actor_limits",
        "Clear limit overrides of an actor",
        {
            "actor_id": _AG_ACTOR_ID,
            "categories": _arr("Limit categories to clear, each once"),
        },
        ["actor_id", "categories"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.set_actor_limits",
        "Set limit overrides for an actor",
        {
            "actor_id": _AG_ACTOR_ID,
            "overrides": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Limits to set, at most one per category",
            },
        },
        ["actor_id", "overrides"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.create_connection",
        "Connect a user to a tool provider",
        {
            "provider": _str(
                "Provider slug from digitalocean.action_gateway.list_providers"
            ),
            "user_id": _str("Your ID for the user, up to 64 letters, digits, . _ -"),
            "scopes": _arr("OAuth scopes to request, all offered scopes by default"),
            "connection_parameters": _obj(
                "Values for the provider's connection_parameters"
            ),
            "credential": _obj(
                "Credential to connect through, the shared OAuth app by default"
            ),
            "network": _obj("Private network settings with vpc_uuid"),
        },
        ["provider", "user_id"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.list_connections",
        "List tool provider connections",
        _paged(
            provider=_str("Only include this provider slug"),
            user_id=_str("Only include user IDs containing this text"),
            status=_str(
                "Only include this status", enum=["pending", "active", "expired"]
            ),
            sort=_str(
                "Sort field", enum=["created_at", "provider", "user_id", "status"]
            ),
            sort_direction=_str("Sort direction", enum=["asc", "desc"]),
        ),
    ),
    _cap(
        "digitalocean.action_gateway.get_connection",
        "Get a tool provider connection",
        {"id": _AG_CONNECTION_ID},
        ["id"],
    ),
    _cap(
        "digitalocean.action_gateway.delete_connection",
        "Delete a tool provider connection",
        {"id": _AG_CONNECTION_ID},
        ["id"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.create_mcp_server",
        "Register an MCP server",
        {
            "serverRef": _str(
                "Team unique ID of lowercase letters, digits, and hyphens"
            ),
            "endpoint": _str("Public HTTPS URL of the server's MCP endpoint"),
            "transport": _str("Transport", enum=["streamable_http"]),
            "credentialRefSource": _str(
                "How requests authenticate", enum=["none", "secret", "connection"]
            ),
            "description": _str("Description shown on the catalog card"),
            "credentialRef": _str("Reference to a team secret, for secret auth"),
            "api_key": _str(
                "Key or token for secret auth; it is stored and never returned"
            ),
            "oauth_client_id": _str("OAuth client ID, for connection auth"),
            "oauth_client_secret": _str(
                "OAuth client secret, for connection auth; never returned"
            ),
            "oauth_authorize_url": _str(
                "OAuth authorization endpoint, for connection auth"
            ),
            "oauth_token_url": _str("OAuth token endpoint, for connection auth"),
            "oauth_scopes": _arr(
                "Scopes to request from each user, for connection auth"
            ),
            "oauth_authorization_ttl_seconds": _str(
                "Seconds a user's consent can be reused"
            ),
        },
        ["serverRef", "endpoint"],
        write=True,
    ),
    _cap("digitalocean.action_gateway.list_mcp_servers", "List the team's MCP servers"),
    _cap(
        "digitalocean.action_gateway.get_mcp_server",
        "Get a registered MCP server's endpoint, sync status, and tool count",
        {"server_ref": _AG_SERVER_REF},
        ["server_ref"],
    ),
    _cap(
        "digitalocean.action_gateway.update_mcp_server",
        "Change the description of an MCP server",
        {
            "server_ref": _AG_SERVER_REF,
            "description": _str("New description; empty clears it"),
        },
        ["server_ref"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.delete_mcp_server",
        "Delete a registered MCP server and stop syncing its tools",
        {"server_ref": _AG_SERVER_REF},
        ["server_ref"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.resync_mcp_server",
        "Discover the tools of an MCP server again",
        {
            "server_ref": _AG_SERVER_REF,
            "user_id": _str("User ID to connect as, for connection auth servers"),
        },
        ["server_ref"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.list_mcp_server_tools",
        "List tools an MCP server exposes and whether each is enabled",
        {"server_ref": _AG_SERVER_REF},
        ["server_ref"],
    ),
    _cap(
        "digitalocean.action_gateway.set_mcp_server_tools",
        "Set which tools of an MCP server are enabled",
        {
            "server_ref": _AG_SERVER_REF,
            "enabledToolSlugs": _arr(
                "Complete set of tool slugs to enable; others are disabled"
            ),
            "user_id": _str("User ID to verify tools as, for connection auth servers"),
        },
        ["server_ref", "enabledToolSlugs"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.create_output_view",
        "Create an output view that trims a tool's output",
        {
            "tool": _AG_TOOL,
            "tool_id": _AG_TOOL_ID,
            "name": _str("View name of lowercase letters, digits, _ and -"),
            "description": _str("View description"),
            "fields": _AG_VIEW_FIELDS,
        },
        ["name", "fields"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.list_output_views",
        "List saved output views that trim tool results to chosen fields",
        {
            "tool": _AG_TOOL,
            "tool_id": _AG_TOOL_ID,
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
        },
    ),
    _cap(
        "digitalocean.action_gateway.preview_output_view",
        "Validate an output view without saving it",
        {
            "tool": _AG_TOOL,
            "tool_id": _AG_TOOL_ID,
            "name": _str("View name of lowercase letters, digits, _ and -"),
            "description": _str("View description"),
            "fields": _AG_VIEW_FIELDS,
        },
        ["fields"],
        write=True,
        destructive=False,
    ),
    _cap(
        "digitalocean.action_gateway.get_output_view",
        "Get an output view's tool and the fields it keeps",
        {"view_id": _AG_VIEW_ID},
        ["view_id"],
    ),
    _cap(
        "digitalocean.action_gateway.delete_output_view",
        "Delete an output view by ID from digitalocean.action_gateway.list_output_views",
        {"view_id": _AG_VIEW_ID},
        ["view_id"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.create_session",
        "Create a tool session and get its MCP URL",
        {
            "name": _str("Session name"),
            "actorId": _str("User ID whose connections the session's tool calls use"),
            "policy": _obj("Tool permission policy, ask before every call by default"),
            "tools": _arr("Tools or toolbelts to enable, all when omitted"),
            "config": _obj("Session options, such as preloadTools"),
            "network": _obj("Network binding with vpc_uuid"),
            "insights": _obj("Insights telemetry opt in"),
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.list_sessions",
        "List tool sessions",
        _paged(end_user_id=_str("Only include sessions with this actor_id")),
    ),
    _cap(
        "digitalocean.action_gateway.search_sessions",
        "Search tool sessions by name, actor, or URN",
        {
            "query": _str("Text to match in name, actor_id, session_urn, or agentName"),
            "end_user_id": _str("Only include sessions with this actor_id"),
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
        },
    ),
    _cap(
        "digitalocean.action_gateway.delete_session",
        "Delete a tool session",
        {"session_urn": _AG_SESSION_URN},
        ["session_urn"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.create_toolbelt",
        "Create a toolbelt of catalog tools",
        {
            "name": _str("Team unique name of lowercase letters, digits, _ and -"),
            "version": _str("Initial version number, 1 by default"),
            "display_name": _str("Human readable label"),
            "description": _str("Toolbelt description"),
            "tools": _AG_TOOL_SLUGS,
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.list_toolbelts",
        "List toolbelts, the named tool sets agents can use",
        _paged(status=_AG_STATUS),
    ),
    _cap(
        "digitalocean.action_gateway.search_toolbelts",
        "Search toolbelts by name or description",
        {
            "query": _str("Text to match in name, display_name, or description"),
            "status": _AG_STATUS,
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
        },
    ),
    _cap(
        "digitalocean.action_gateway.get_toolbelt",
        "Get a toolbelt and its tools",
        {
            "name": _AG_TOOLBELT,
            "version": _AG_VERSION,
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
            "search": _str("Only include tool details matching this text"),
        },
        ["name"],
    ),
    _cap(
        "digitalocean.action_gateway.delete_toolbelt",
        "Delete a toolbelt by name from digitalocean.action_gateway.list_toolbelts",
        {"name": _AG_TOOLBELT},
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.list_toolbelt_providers",
        "List the providers of a toolbelt's tools with each provider's tool count",
        _paged(
            name=_AG_TOOLBELT,
            version=_AG_VERSION,
            search=_str("Only include providers matching this text"),
        ),
        ["name"],
    ),
    _cap(
        "digitalocean.action_gateway.list_toolbelt_provider_tools",
        "List a toolbelt's tools from one provider",
        _paged(
            name=_AG_TOOLBELT,
            provider=_str(
                "Provider ID from digitalocean.action_gateway.list_toolbelt_providers"
            ),
            version=_AG_VERSION,
            search=_str("Only include tools matching this text"),
        ),
        ["name", "provider"],
    ),
    _cap(
        "digitalocean.action_gateway.add_toolbelt_tools",
        "Give agents that use a toolbelt access to more tools by slug",
        {"name": _AG_TOOLBELT, "tools": _AG_TOOL_SLUGS},
        ["name", "tools"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.remove_toolbelt_tools",
        "Take tools out of a toolbelt by slug",
        {"name": _AG_TOOLBELT, "tools": _AG_TOOL_SLUGS},
        ["name", "tools"],
        write=True,
    ),
    _cap(
        "digitalocean.action_gateway.list_tools",
        "List catalog tools",
        _paged(toolkit_id=_str("Only include this provider ID")),
    ),
    _cap(
        "digitalocean.action_gateway.list_tool_health",
        "List health of catalog tools",
        _paged(provider=_str("Only include this provider ID"), window=_AG_WINDOW),
    ),
    _cap(
        "digitalocean.action_gateway.list_provider_health",
        "List health of tool providers",
        _paged(provider=_str("Only include this provider ID"), window=_AG_WINDOW),
    ),
    _cap(
        "digitalocean.action_gateway.get_tool_health",
        "Get health of a catalog tool",
        {
            "tool_slug": _AG_TOOL_SLUG,
            "window": _AG_WINDOW,
            "include_history": _bool("Also return the window split into points"),
        },
        ["tool_slug"],
    ),
    _cap("digitalocean.action_gateway.list_providers", "List tool providers"),
    _cap(
        "digitalocean.action_gateway.search_providers",
        "Search tool providers",
        {
            "query": _str("Text to match in name, display_name, or description"),
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
        },
    ),
    _cap(
        "digitalocean.action_gateway.search_tools",
        "Search catalog tools",
        {
            "query": _str("Text to match in name, title, description, or category"),
            "provider": _arr("Only include these provider IDs"),
            "toolbelt": _str("Only include members of this toolbelt name"),
            "page_size": _PAGE_SIZE,
            "page_token": _PAGE_TOKEN,
        },
    ),
    _cap("digitalocean.action_gateway.list_toolkits", "List tool provider toolkits"),
    _cap(
        "digitalocean.action_gateway.list_users",
        "List users with connections or sessions",
        _paged(
            user_id=_str("Only include user IDs with this prefix"),
            sort=_str(
                "Sort field",
                enum=["created_at", "user_id", "session_count", "connection_count"],
            ),
            sort_direction=_str("Sort direction", enum=["asc", "desc"]),
        ),
    ),
    _cap(
        "digitalocean.action_gateway.get_user",
        "Get a user's connections and sessions",
        {"user_id": _AG_USER_ID},
        ["user_id"],
    ),
    _cap(
        "digitalocean.genai.list_agents",
        "List AI agents",
        _paged(only_deployed=_bool("Only include deployed agents")),
    ),
    _cap(
        "digitalocean.genai.create_agent",
        "Create an AI agent",
        {
            "knowledge_base_uuid": _arr(
                "Knowledge base IDs from digitalocean.genai.list_knowledge_bases"
            ),
            "region": _REGION,
            **_GENAI_AGENT_PROPS,
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_agent_api_keys",
        "List API keys of an AI agent",
        _paged(agent_uuid=_GENAI_AGENT_ID),
        ["agent_uuid"],
    ),
    _cap(
        "digitalocean.genai.create_agent_api_key",
        "Create an API key for an AI agent",
        {"agent_uuid": _GENAI_AGENT_ID, "name": _str("Name to identify the key")},
        ["agent_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.update_agent_api_key",
        "Rename an API key of an AI agent",
        {
            "agent_uuid": _GENAI_AGENT_ID,
            "api_key_uuid": _GENAI_AGENT_KEY_ID,
            "name": _str("New key name"),
        },
        ["agent_uuid", "api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_agent_api_key",
        "Delete an API key of an AI agent",
        {"agent_uuid": _GENAI_AGENT_ID, "api_key_uuid": _GENAI_AGENT_KEY_ID},
        ["agent_uuid", "api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.regenerate_agent_api_key",
        "Regenerate an API key of an AI agent",
        {"agent_uuid": _GENAI_AGENT_ID, "api_key_uuid": _GENAI_AGENT_KEY_ID},
        ["agent_uuid", "api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.attach_agent_function",
        "Add a function route to an AI agent",
        {
            "agent_uuid": _GENAI_AGENT_ID,
            "description": _str("Function description"),
            "faas_name": _str("Function name in DigitalOcean Functions"),
            "faas_namespace": _str(
                "Namespace ID from digitalocean.functions.list_namespaces"
            ),
            "function_name": _str("Name the agent uses for the function"),
            "input_schema": _obj("JSON schema of the function input"),
            "output_schema": _obj("JSON schema of the function output"),
        },
        ["agent_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.update_agent_function",
        "Change a function route of an AI agent",
        {
            "agent_uuid": _GENAI_AGENT_ID,
            "function_uuid": _GENAI_FUNCTION_ID,
            "description": _str("Function description"),
            "faas_name": _str("Function name in DigitalOcean Functions"),
            "faas_namespace": _str(
                "Namespace ID from digitalocean.functions.list_namespaces"
            ),
            "function_name": _str("Name the agent uses for the function"),
            "input_schema": _obj("JSON schema of the function input"),
            "output_schema": _obj("JSON schema of the function output"),
        },
        ["agent_uuid", "function_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.detach_agent_function",
        "Remove a function route from an AI agent",
        {"agent_uuid": _GENAI_AGENT_ID, "function_uuid": _GENAI_FUNCTION_ID},
        ["agent_uuid", "function_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.attach_agent_guardrails",
        "Attach guardrails to an AI agent",
        {
            "agent_uuid": _GENAI_AGENT_ID,
            "guardrails": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Guardrails with guardrail_uuid and priority",
            },
        },
        ["agent_uuid", "guardrails"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.detach_agent_guardrail",
        "Detach a guardrail from an AI agent",
        {"agent_uuid": _GENAI_AGENT_ID, "guardrail_uuid": _GENAI_GUARDRAIL_ID},
        ["agent_uuid", "guardrail_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.attach_knowledge_base",
        "Attach a knowledge base to an AI agent",
        {"agent_uuid": _GENAI_AGENT_ID, "knowledge_base_uuid": _GENAI_KB_ID},
        ["agent_uuid", "knowledge_base_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.detach_knowledge_base",
        "Detach a knowledge base from an AI agent",
        {"agent_uuid": _GENAI_AGENT_ID, "knowledge_base_uuid": _GENAI_KB_ID},
        ["agent_uuid", "knowledge_base_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.attach_child_agent",
        "Route an AI agent to a child agent",
        {
            "parent_agent_uuid": _GENAI_AGENT_ID,
            "child_agent_uuid": _str(
                "Agent ID to route to, from digitalocean.genai.list_agents"
            ),
            "if_case": _str("When the child agent should be used"),
            "route_name": _str("Name of the route"),
        },
        ["parent_agent_uuid", "child_agent_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.update_child_agent",
        "Change the route from an AI agent to a child agent",
        {
            "parent_agent_uuid": _GENAI_AGENT_ID,
            "child_agent_uuid": _str(
                "Agent ID to route to, from digitalocean.genai.list_agents"
            ),
            "if_case": _str("When the child agent should be used"),
            "route_name": _str("Name of the route"),
            "uuid": _str("Route ID from digitalocean.genai.list_child_agents"),
        },
        ["parent_agent_uuid", "child_agent_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.detach_child_agent",
        "Remove the route from an AI agent to a child agent",
        {
            "parent_agent_uuid": _GENAI_AGENT_ID,
            "child_agent_uuid": _str(
                "Agent ID to route to, from digitalocean.genai.list_agents"
            ),
        },
        ["parent_agent_uuid", "child_agent_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_agent",
        "Get an AI agent",
        {"uuid": _GENAI_AGENT_ID},
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.update_agent",
        "Change an AI agent's model, instructions, and retrieval settings. "
        "Move it with digitalocean.genai.move_agents_to_workspace",
        {
            "uuid": _GENAI_AGENT_ID,
            "agent_log_insights_enabled": _bool("Collect agent log insights"),
            "allowed_domains": _arr(
                "Fully qualified domains allowed to embed the chatbot"
            ),
            "clear_mcp_servers": _bool("Remove all MCP servers from the agent"),
            "conversation_logs_enabled": _bool("Keep conversation logs"),
            "k": _int("Number of knowledge base results to consider"),
            "max_tokens": _int("Maximum tokens per input or output"),
            "provide_citations": _bool("Include citations in responses"),
            "retrieval_method": _str(
                "Knowledge base retrieval method",
                enum=[
                    "RETRIEVAL_METHOD_REWRITE",
                    "RETRIEVAL_METHOD_STEP_BACK",
                    "RETRIEVAL_METHOD_SUB_QUERIES",
                    "RETRIEVAL_METHOD_NONE",
                ],
            ),
            "temperature": {"type": "number", "description": "Creativity from 0 to 1"},
            "top_p": {
                "type": "number",
                "description": "Cumulative probability threshold from 0 to 1",
            },
            **{k: v for k, v in _GENAI_AGENT_PROPS.items() if k != "workspace_uuid"},
        },
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_agent",
        "Delete an AI agent",
        {"uuid": _GENAI_AGENT_ID},
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_child_agents",
        "List the child agent routes of an AI agent",
        {"uuid": _GENAI_AGENT_ID},
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.update_agent_visibility",
        "Change the deployment visibility of an AI agent",
        {
            "uuid": _GENAI_AGENT_ID,
            "visibility": _str(
                "Visibility",
                enum=[
                    "VISIBILITY_DISABLED",
                    "VISIBILITY_PLAYGROUND",
                    "VISIBILITY_PUBLIC",
                    "VISIBILITY_PRIVATE",
                ],
            ),
        },
        ["uuid", "visibility"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_agent_usage",
        "Get token usage of an AI agent",
        {
            "uuid": _GENAI_AGENT_ID,
            "start": _str("RFC3339 start of the usage window"),
            "stop": _str("RFC3339 end of the usage window, now by default"),
        },
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.list_agent_versions",
        "List versions of an AI agent",
        _paged(uuid=_GENAI_AGENT_ID),
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.rollback_agent_version",
        "Roll an AI agent back to an earlier version",
        {
            "uuid": _GENAI_AGENT_ID,
            "version_hash": _str(
                "Version hash from digitalocean.genai.list_agent_versions"
            ),
        },
        ["uuid", "version_hash"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_anthropic_api_keys",
        "List stored Anthropic API keys",
        _paged(),
    ),
    _cap(
        "digitalocean.genai.create_anthropic_api_key",
        "Store an Anthropic API key for agents",
        {**_GENAI_KEY_PROPS},
        ["api_key"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_anthropic_api_key",
        "Get a stored Anthropic API key",
        {"api_key_uuid": _GENAI_ANTHROPIC_KEY_ID},
        ["api_key_uuid"],
    ),
    _cap(
        "digitalocean.genai.update_anthropic_api_key",
        "Rename or replace a stored Anthropic API key",
        {"api_key_uuid": _GENAI_ANTHROPIC_KEY_ID, **_GENAI_KEY_PROPS},
        ["api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_anthropic_api_key",
        "Delete a stored Anthropic API key",
        {"api_key_uuid": _GENAI_ANTHROPIC_KEY_ID},
        ["api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_agents_by_anthropic_key",
        "List AI agents that use a stored Anthropic key",
        _paged(uuid=_GENAI_ANTHROPIC_KEY_ID),
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.list_openai_api_keys",
        "List stored OpenAI API keys",
        _paged(),
    ),
    _cap(
        "digitalocean.genai.create_openai_api_key",
        "Store an OpenAI API key for agents",
        {**_GENAI_KEY_PROPS},
        ["api_key"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_openai_api_key",
        "Get a stored OpenAI API key",
        {"api_key_uuid": _GENAI_OPENAI_KEY_ID},
        ["api_key_uuid"],
    ),
    _cap(
        "digitalocean.genai.update_openai_api_key",
        "Rename or replace a stored OpenAI API key",
        {"api_key_uuid": _GENAI_OPENAI_KEY_ID, **_GENAI_KEY_PROPS},
        ["api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_openai_api_key",
        "Delete a stored OpenAI API key",
        {"api_key_uuid": _GENAI_OPENAI_KEY_ID},
        ["api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_agents_by_openai_key",
        "List AI agents that use a stored OpenAI key",
        _paged(uuid=_GENAI_OPENAI_KEY_ID),
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.list_custom_models",
        "List imported custom models",
        _paged(
            status=_str(
                "Only include this status",
                enum=[
                    "STATUS_IMPORTING",
                    "STATUS_READY",
                    "STATUS_FAILED",
                    "STATUS_DELETED",
                ],
            )
        ),
    ),
    _cap(
        "digitalocean.genai.import_custom_model",
        "Import a custom model from Hugging Face or Spaces",
        {
            "name": _str("Name for the imported model"),
            "description": _str("Model description"),
            "source_type": _str(
                "Model source",
                enum=[
                    "SOURCE_TYPE_HUGGINGFACE",
                    "SOURCE_TYPE_SPACES_BUCKET",
                    "SOURCE_TYPE_SDK_UPLOAD",
                    "SOURCE_TYPE_FINE_TUNING",
                ],
            ),
            "source_ref": _obj(
                "Source reference, such as a Hugging Face repo or Spaces path"
            ),
            "preferred_gpu_region": _str("Preferred GPU region slug"),
            "accept_hf_token_storage": _bool(
                "Allow storing the Hugging Face token for gated models"
            ),
            "accept_terms_and_conditions": _bool("Accept the model import terms"),
            "tags": _obj("Tags as key and value pairs"),
        },
        ["name", "source_type", "source_ref"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_custom_model",
        "Get an imported custom model",
        {"uuid": _GENAI_CUSTOM_MODEL_ID},
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.delete_custom_model",
        "Delete an imported custom model",
        {"uuid": _GENAI_CUSTOM_MODEL_ID},
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.update_custom_model",
        "Change the metadata of an imported custom model",
        {
            "uuid": _GENAI_CUSTOM_MODEL_ID,
            "name": _str("Model name"),
            "description": _str("Model description"),
            "license": _str("Model license"),
            "parameters": _str("Parameter count label, such as 8B"),
            "input_modalities": _arr("Input modalities, replacing the current list"),
            "output_modalities": _arr("Output modalities, replacing the current list"),
            "tags": _obj("Tags as key and value pairs"),
        },
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_evaluation_datasets",
        "List uploaded datasets of prompts used by agent evaluations",
        {
            "dataset_type": _str(
                "Only include this dataset type",
                enum=[
                    "EVALUATION_DATASET_TYPE_UNKNOWN",
                    "EVALUATION_DATASET_TYPE_MODEL",
                ],
            ),
            "dataset_paradigm": _str(
                "Only include this row shape",
                enum=[
                    "EVALUATION_DATASET_PARADIGM_SINGLE_TURN",
                    "EVALUATION_DATASET_PARADIGM_MULTI_TURN",
                    "EVALUATION_DATASET_PARADIGM_CODING",
                    "EVALUATION_DATASET_PARADIGM_N_PLUS_1",
                ],
            ),
            "has_ground_truth": _bool(
                "Only include datasets with or without ground truth"
            ),
        },
    ),
    _cap(
        "digitalocean.genai.create_evaluation_dataset",
        "Create an evaluation dataset from an uploaded file",
        {
            "name": _str("Dataset name"),
            "dataset_type": _str(
                "Dataset type",
                enum=[
                    "EVALUATION_DATASET_TYPE_UNKNOWN",
                    "EVALUATION_DATASET_TYPE_MODEL",
                ],
            ),
            "dataset_paradigm": _str(
                "Row shape of the dataset",
                enum=[
                    "EVALUATION_DATASET_PARADIGM_SINGLE_TURN",
                    "EVALUATION_DATASET_PARADIGM_MULTI_TURN",
                    "EVALUATION_DATASET_PARADIGM_CODING",
                    "EVALUATION_DATASET_PARADIGM_N_PLUS_1",
                ],
            ),
            "file_upload_dataset": _obj(
                "Uploaded file with original_file_name, size_in_bytes, stored_object_key"
            ),
        },
        ["name", "file_upload_dataset"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_evaluation_dataset",
        "Delete an uploaded evaluation dataset of prompts",
        {"dataset_uuid": _GENAI_DATASET_ID},
        ["dataset_uuid"],
        write=True,
    ),
    _cap("digitalocean.genai.list_evaluation_metrics", "List agent evaluation metrics"),
    _cap(
        "digitalocean.genai.create_custom_evaluation_metric",
        "Create a custom LLM judged evaluation metric",
        {
            "metric_name": _str("Metric name"),
            "description": _str("Metric description"),
            "config": _obj("LLM judge settings, such as the prompt and score range"),
        },
        ["metric_name", "config"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.update_custom_evaluation_metric",
        "Change the name, prompt, or scoring of a custom evaluation metric",
        {
            "metric_uuid": _GENAI_CUSTOM_METRIC_ID,
            "metric_name": _str("Metric name"),
            "description": _str("Metric description"),
            "config": _obj("LLM judge settings, such as the prompt and score range"),
        },
        ["metric_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_custom_evaluation_metric",
        "Delete a custom evaluation metric from future evaluation runs",
        {"metric_uuid": _GENAI_CUSTOM_METRIC_ID},
        ["metric_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.run_evaluation_test_case",
        "Run an evaluation test case against agents",
        {
            "test_case_uuid": _str(
                "Test case ID from digitalocean.genai.list_evaluation_test_cases"
            ),
            "agent_uuids": _arr("Agent IDs from digitalocean.genai.list_agents"),
            "agent_deployment_names": _arr("Agent deployment names to run against"),
            "run_name": _str("Name of the run"),
        },
        ["test_case_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_evaluation_run",
        "Get an evaluation run's status, agent, and metric scores",
        {"evaluation_run_uuid": _GENAI_EVAL_RUN_ID},
        ["evaluation_run_uuid"],
    ),
    _cap(
        "digitalocean.genai.get_evaluation_run_results",
        "Get the per prompt results of an evaluation run",
        _paged(evaluation_run_uuid=_GENAI_EVAL_RUN_ID),
        ["evaluation_run_uuid"],
    ),
    _cap(
        "digitalocean.genai.get_evaluation_run_prompt_results",
        "Get the agent output and metric scores for one prompt in an evaluation run",
        {
            "evaluation_run_uuid": _GENAI_EVAL_RUN_ID,
            "prompt_id": _int(
                "Prompt ID from digitalocean.genai.get_evaluation_run_results"
            ),
        },
        ["evaluation_run_uuid", "prompt_id"],
    ),
    _cap(
        "digitalocean.genai.list_evaluation_test_cases",
        "List evaluation test cases with their dataset and metrics",
    ),
    _cap(
        "digitalocean.genai.create_evaluation_test_case",
        "Pair a dataset with metrics and a pass threshold to score agents against",
        {
            "name": _str("Test case name"),
            "description": _str("Test case description"),
            "dataset_uuid": _str(
                "Dataset ID from digitalocean.genai.list_evaluation_datasets"
            ),
            "star_metric": _obj(
                "Headline metric with metric_uuid and success_threshold"
            ),
            "metrics": _arr(
                "Metric IDs from digitalocean.genai.list_evaluation_metrics"
            ),
            "workspace_uuid": _str(
                "Workspace ID from digitalocean.genai.list_workspaces"
            ),
            "agent_workspace_name": _str("Agent workspace name"),
        },
        ["name", "dataset_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_evaluation_runs_by_test_case",
        "List past runs of an evaluation test case with status and scores",
        {
            "evaluation_test_case_uuid": _GENAI_TEST_CASE_ID,
            "evaluation_test_case_version": _GENAI_TEST_CASE_VERSION,
        },
        ["evaluation_test_case_uuid"],
    ),
    _cap(
        "digitalocean.genai.get_evaluation_test_case",
        "Get an evaluation test case's dataset, metrics, and star metric threshold",
        {
            "test_case_uuid": _GENAI_TEST_CASE_ID,
            "evaluation_test_case_version": _GENAI_TEST_CASE_VERSION,
        },
        ["test_case_uuid"],
    ),
    _cap(
        "digitalocean.genai.update_evaluation_test_case",
        "Change the dataset, metrics, or star metric threshold of an evaluation test case",
        {
            "test_case_uuid": _GENAI_TEST_CASE_ID,
            "name": _str("Test case name"),
            "description": _str("Test case description"),
            "dataset_uuid": _str(
                "Dataset ID from digitalocean.genai.list_evaluation_datasets"
            ),
            "star_metric": _obj(
                "Headline metric with metric_uuid and success_threshold"
            ),
            "metrics": _obj("Metric list with metric_uuids"),
        },
        ["test_case_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_indexing_jobs",
        "List knowledge base indexing jobs",
        _paged(),
    ),
    _cap(
        "digitalocean.genai.create_indexing_job",
        "Start indexing a knowledge base",
        {
            "knowledge_base_uuid": _str(
                "Knowledge base ID from digitalocean.genai.list_knowledge_bases"
            ),
            "data_source_uuids": _arr("Data source IDs to index, all when omitted"),
        },
        ["knowledge_base_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_indexing_job_data_sources",
        "List data sources an indexing job processed with per-source status",
        {"indexing_job_uuid": _GENAI_INDEXING_JOB_ID},
        ["indexing_job_uuid"],
    ),
    _cap(
        "digitalocean.genai.get_indexing_job",
        "Get the status of an indexing job",
        {"uuid": _GENAI_INDEXING_JOB_ID},
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.cancel_indexing_job",
        "Stop a running knowledge base indexing job",
        {"uuid": _GENAI_INDEXING_JOB_ID},
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_knowledge_bases",
        "List knowledge bases with embedding model, region, and last indexing job",
        _paged(),
    ),
    _cap(
        "digitalocean.genai.create_knowledge_base",
        "Create a knowledge base from data sources with an embedding model and database",
        {
            "name": _str("Knowledge base name"),
            "embedding_model_uuid": _str(
                "Embedding model ID from digitalocean.genai.list_models"
            ),
            "project_id": _str("Project ID from digitalocean.projects.list"),
            "region": _REGION,
            "database_id": _str(
                "OpenSearch cluster ID from digitalocean.databases.list, new when omitted"
            ),
            "datasources": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Data sources to attach, such as spaces_data_source",
            },
            "reranking_config": _obj("Cross encoder reranking settings"),
            "size": _str(
                "OpenSearch plan size",
                enum=[
                    "OPEN_SEARCH_PLAN_SIZE_SMALL",
                    "OPEN_SEARCH_PLAN_SIZE_MEDIUM",
                    "OPEN_SEARCH_PLAN_SIZE_LARGE",
                    "OPEN_SEARCH_PLAN_SIZE_EXTRA_LARGE",
                ],
            ),
            "tags": _TAGS,
            "vpc_uuid": _str("VPC ID from digitalocean.vpcs.list for the database"),
        },
        ["name", "embedding_model_uuid", "project_id", "region"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_knowledge_base_data_sources",
        "List Spaces, web, and file data sources indexed into a knowledge base",
        _paged(knowledge_base_uuid=_GENAI_KB_ID),
        ["knowledge_base_uuid"],
    ),
    _cap(
        "digitalocean.genai.create_knowledge_base_data_source",
        "Add a Spaces bucket, web crawl, or file source to a knowledge base",
        {
            "knowledge_base_uuid": _GENAI_KB_ID,
            "spaces_data_source": _obj(
                "Spaces source with bucket_name, region, and item_path"
            ),
            "aws_data_source": _obj("S3 source with bucket, region, and access keys"),
            "web_crawler_data_source": _obj(
                "Web crawler source with base_url and crawling_option"
            ),
            **_GENAI_CHUNKING,
        },
        ["knowledge_base_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.update_knowledge_base_data_source",
        "Change the chunking options of a data source",
        {
            "knowledge_base_uuid": _GENAI_KB_ID,
            "data_source_uuid": _GENAI_DATA_SOURCE_ID,
            **_GENAI_CHUNKING,
        },
        ["knowledge_base_uuid", "data_source_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_knowledge_base_data_source",
        "Remove a data source from a knowledge base. Reindex to drop its content",
        {
            "knowledge_base_uuid": _GENAI_KB_ID,
            "data_source_uuid": _GENAI_DATA_SOURCE_ID,
        },
        ["knowledge_base_uuid", "data_source_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_knowledge_base_indexing_jobs",
        "List indexing jobs of a knowledge base with status and token counts",
        {"knowledge_base_uuid": _GENAI_KB_ID},
        ["knowledge_base_uuid"],
    ),
    _cap(
        "digitalocean.genai.get_knowledge_base",
        "Get a knowledge base and its database status",
        {"uuid": _GENAI_KB_ID},
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.update_knowledge_base",
        "Change the name, tags, project, database, or reranking of a knowledge base",
        {
            "uuid": _GENAI_KB_ID,
            "name": _str("Knowledge base name"),
            "database_id": _str(
                "OpenSearch cluster ID from digitalocean.databases.list"
            ),
            "project_id": _str("Project ID from digitalocean.projects.list"),
            "reranking_config": _obj("Cross encoder reranking settings"),
            "tags": _TAGS,
        },
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_knowledge_base",
        "Delete a knowledge base. Agents attached to it lose its content",
        {"uuid": _GENAI_KB_ID},
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_model_evaluation_metrics",
        "List built-in metrics that model evaluation runs can score",
    ),
    _cap(
        "digitalocean.genai.list_model_evaluation_presets",
        "List saved model evaluation setups of models, dataset, and metrics",
    ),
    _cap(
        "digitalocean.genai.get_model_evaluation_preset",
        "Get a model evaluation preset's models, dataset, and metrics",
        {"eval_preset_uuid": _GENAI_PRESET_ID},
        ["eval_preset_uuid"],
    ),
    _cap(
        "digitalocean.genai.delete_model_evaluation_preset",
        "Delete a saved model evaluation preset",
        {"eval_preset_uuid": _GENAI_PRESET_ID},
        ["eval_preset_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_model_evaluation_runs",
        "List model evaluation runs with status and scores",
        _paged(
            eval_preset_uuid=_str("Only include runs of this preset ID"),
            status=_str(
                "Only include this status",
                enum=[
                    "MODEL_EVALUATION_RUN_QUEUED",
                    "MODEL_EVALUATION_RUN_RUNNING_DATASET",
                    "MODEL_EVALUATION_RUN_EVALUATING_RESULTS",
                    "MODEL_EVALUATION_RUN_CANCELLING",
                    "MODEL_EVALUATION_RUN_CANCELLED",
                    "MODEL_EVALUATION_RUN_SUCCESSFUL",
                    "MODEL_EVALUATION_RUN_PARTIALLY_SUCCESSFUL",
                    "MODEL_EVALUATION_RUN_FAILED",
                ],
            ),
            statuses=_arr("Only include these statuses"),
            candidate_types=_arr(
                "Only include these candidate sources, such as serverless"
            ),
            search=_str("Text to match in run, model, or dataset name"),
            sort_by=_str(
                "Sort field",
                enum=[
                    "MODEL_EVALUATION_RUN_SORT_FIELD_CREATED_AT",
                    "MODEL_EVALUATION_RUN_SORT_FIELD_STATUS",
                ],
            ),
            sort_direction=_SORT_DIRECTION,
        ),
    ),
    _cap(
        "digitalocean.genai.create_model_evaluation_run",
        "Start a model evaluation run",
        {
            "name": _str("Run name"),
            "dataset_uuid": _str(
                "Dataset ID from digitalocean.genai.list_evaluation_datasets"
            ),
            "candidate_model_uuid": _str(
                "Candidate model ID from digitalocean.genai.list_models"
            ),
            "candidate_model_name": _str("Model slug used to call the candidate model"),
            "candidate_model_source": _str(
                "Candidate source",
                enum=[
                    "CANDIDATE_MODEL_SOURCE_SERVERLESS",
                    "CANDIDATE_MODEL_SOURCE_DEDICATED",
                    "CANDIDATE_MODEL_SOURCE_ROUTER",
                    "CANDIDATE_MODEL_SOURCE_AGENT",
                ],
            ),
            "candidate_inference_config": _obj(
                "Inference settings, such as temperature and max_tokens"
            ),
            "judge_model_uuid": _str(
                "Judge model ID from digitalocean.genai.list_models"
            ),
            "metric_uuids": _arr(
                "Metric IDs from digitalocean.genai.list_model_evaluation_metrics"
            ),
            "star_metric": _obj(
                "Headline metric with metric_uuid and success_threshold"
            ),
            "epochs": _int("Times each row is evaluated, 1 to 10"),
            "eval_preset_uuid": _str(
                "Preset ID from digitalocean.genai.list_model_evaluation_presets"
            ),
            "preset_name": _str("Name for a preset saved from this run"),
            "preset_save_sections": _arr("Config sections to save as a preset"),
            "source": _str("Source of the run, such as api"),
        },
        None,
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_model_evaluation_run",
        "Get a model evaluation run and its results",
        _paged(eval_run_uuid=_GENAI_MODEL_EVAL_RUN_ID),
        ["eval_run_uuid"],
    ),
    _cap(
        "digitalocean.genai.delete_model_evaluation_run",
        "Delete a finished model evaluation run",
        {"eval_run_uuid": _GENAI_MODEL_EVAL_RUN_ID},
        ["eval_run_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.update_model_evaluation_run",
        "Rename a model evaluation run",
        {
            "eval_run_uuid": _GENAI_MODEL_EVAL_RUN_ID,
            "name": _str("New run name, up to 255 characters"),
        },
        ["eval_run_uuid", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.cancel_model_evaluation_run",
        "Stop a running model evaluation",
        {"eval_run_uuid": _GENAI_MODEL_EVAL_RUN_ID},
        ["eval_run_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_models",
        "List models available to AI agents",
        _paged(
            usecases=_arr(
                "Only include models for these use cases, such as MODEL_USECASE_AGENT"
            ),
            public_only=_bool("Only include publicly available models"),
        ),
    ),
    _cap("digitalocean.genai.list_model_api_keys", "List model access keys", _paged()),
    _cap(
        "digitalocean.genai.update_model_api_key",
        "Rename a model access key",
        {"api_key_uuid": _GENAI_MODEL_KEY_ID, "name": _str("New key name")},
        ["api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_model_api_key",
        "Delete a model access key",
        {"api_key_uuid": _GENAI_MODEL_KEY_ID},
        ["api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.regenerate_model_api_key",
        "Regenerate a model access key",
        {"api_key_uuid": _GENAI_MODEL_KEY_ID},
        ["api_key_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_model_catalog",
        "Browse the model catalog with filters",
        _paged(
            search=_str("Text to match in the model's display name"),
            model_type=_arr("Only include these types, such as chat or embedding"),
            provider=_arr("Only include models from these creators"),
            availability=_arr("Only include these availabilities, such as serverless"),
            badges=_arr("Only include these badges, such as featured"),
            sort_by=_str(
                "Sort field",
                enum=[
                    "MODEL_CATALOG_SORT_BY_CREATED_AT",
                    "MODEL_CATALOG_SORT_BY_NAME",
                    "MODEL_CATALOG_SORT_BY_PRICE",
                ],
            ),
            sort_direction=_SORT_DIRECTION,
            use_case=_str(
                "Only include this use case",
                enum=[
                    "MODEL_CATALOG_USE_CASE_CODING",
                    "MODEL_CATALOG_USE_CASE_AGENTS",
                    "MODEL_CATALOG_USE_CASE_AUDIO",
                    "MODEL_CATALOG_USE_CASE_IMAGE",
                    "MODEL_CATALOG_USE_CASE_VIDEO",
                    "MODEL_CATALOG_USE_CASE_EMBEDDING",
                ],
            ),
        ),
    ),
    _cap(
        "digitalocean.genai.get_model_catalog_card",
        "Get a model's catalog card with capabilities, context window, and pricing",
        {
            "id": _str("Model ID from digitalocean.genai.list_model_catalog"),
            "model_id": _str("Model slug for API calls, instead of the ID"),
        },
        ["id"],
    ),
    _cap(
        "digitalocean.genai.list_model_routers",
        "List model routers that pick a model per request",
        _paged(),
    ),
    _cap(
        "digitalocean.genai.create_model_router",
        "Create a router that picks a model per request by task policy, with fallbacks",
        {**_GENAI_ROUTER_PROPS},
        ["name", "fallback_models"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_model_router_presets",
        "List ready-made model router setups that agents can use by slug",
        _paged(),
    ),
    _cap(
        "digitalocean.genai.list_model_router_task_presets",
        "List task presets with the models and selection policy router policies can use",
        _paged(),
    ),
    _cap(
        "digitalocean.genai.get_model_router",
        "Get a model router's policies and fallback models",
        {"uuid": _GENAI_ROUTER_ID},
        ["uuid"],
    ),
    _cap(
        "digitalocean.genai.update_model_router",
        "Change the policies, fallback models, or name of a model router",
        {"uuid": _GENAI_ROUTER_ID, **_GENAI_ROUTER_PROPS},
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_model_router",
        "Delete a model router by ID from digitalocean.genai.list_model_routers",
        {"uuid": _GENAI_ROUTER_ID},
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_oauth2_url",
        "Get the OAuth URL that links Google Drive or Dropbox",
        {
            "type": _str("Provider", enum=["google", "dropbox"]),
            "redirect_url": _str("URL to return to after consent"),
        },
        ["type"],
    ),
    _cap(
        "digitalocean.genai.list_regions",
        "List regions that serve AI agents",
        {
            "serves_inference": _bool("Only include regions that serve inference"),
            "serves_batch": _bool("Only include regions that run batch jobs"),
        },
    ),
    _cap(
        "digitalocean.genai.list_scenario_library",
        "List the common scenario and goal library",
        _paged(
            category=_str("Only include this category"),
            search=_str("Text to match in name, description, or goal"),
            sort_by=_str(
                "Sort field",
                enum=[
                    "SCENARIO_LIBRARY_SORT_FIELD_NAME",
                    "SCENARIO_LIBRARY_SORT_FIELD_CREATED_AT",
                ],
            ),
            sort_direction=_SORT_DIRECTION,
        ),
    ),
    _cap(
        "digitalocean.genai.create_scenario_set_from_library",
        "Copy a library entry into a new scenario set",
        {
            "library_scenario_uuid": _GENAI_LIBRARY_ID,
            "name": _str("Name for the new set, the library entry's name by default"),
        },
        ["library_scenario_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_scenario_library_scenarios",
        "List the scenarios of a library entry",
        _paged(
            library_scenario_uuid=_GENAI_LIBRARY_ID,
            search=_str("Text to match in name, description, or persona"),
            sort_by=_str(
                "Sort field",
                enum=[
                    "SCENARIO_SORT_FIELD_FILE_ORDER",
                    "SCENARIO_SORT_FIELD_NAME",
                    "SCENARIO_SORT_FIELD_DESCRIPTION",
                ],
            ),
            sort_direction=_SORT_DIRECTION,
        ),
        ["library_scenario_uuid"],
    ),
    _cap(
        "digitalocean.genai.list_scenario_sets",
        "List scenario sets of simulated conversations used to test agents",
        _paged(
            statuses=_arr(
                "Only include these statuses, such as SCENARIO_SET_STATUS_READY"
            ),
            source_kinds=_arr("Only include these source kinds"),
            search=_str("Text to match in name or description"),
            sort_by=_str(
                "Sort field",
                enum=[
                    "SCENARIO_SET_SORT_FIELD_CREATED_AT",
                    "SCENARIO_SET_SORT_FIELD_NAME",
                    "SCENARIO_SET_SORT_FIELD_STATUS",
                    "SCENARIO_SET_SORT_FIELD_SCENARIO_COUNT",
                    "SCENARIO_SET_SORT_FIELD_UPDATED_AT",
                ],
            ),
            sort_direction=_SORT_DIRECTION,
        ),
    ),
    _cap(
        "digitalocean.genai.create_scenario_set",
        "Create a scenario set from inline scenarios",
        {
            "name": _str("Scenario set name"),
            "scenarios": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Scenarios with name, description, user_persona, and goal",
            },
            "file_upload_scenario_set": _obj(
                "Uploaded scenario file, instead of scenarios"
            ),
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.generate_scenario_set",
        "Generate a scenario set from a goal",
        {
            "name": _str("Scenario set name"),
            "goal_description": _str("Goal that drives scenario generation"),
            "num_scenarios": _int("Number of scenarios to generate, 1 by default"),
            "generator_model_uuid": _str(
                "Generator model ID from digitalocean.genai.list_models"
            ),
        },
        ["name", "goal_description"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_scenario_set",
        "Get a scenario set and its scenarios",
        {"scenario_set_uuid": _GENAI_SCENARIO_SET_ID},
        ["scenario_set_uuid"],
    ),
    _cap(
        "digitalocean.genai.update_scenario_set",
        "Rename a scenario set or replace its scenarios",
        {
            "scenario_set_uuid": _GENAI_SCENARIO_SET_ID,
            "name": _str("New scenario set name"),
            "scenarios": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Scenarios that replace the set contents",
            },
        },
        ["scenario_set_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_scenario_set",
        "Delete a scenario set and its scenarios",
        {"scenario_set_uuid": _GENAI_SCENARIO_SET_ID},
        ["scenario_set_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.duplicate_scenario_set",
        "Copy a ready scenario set and its scenarios into a new set",
        {"scenario_set_uuid": _GENAI_SCENARIO_SET_ID},
        ["scenario_set_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_scenarios",
        "List the scenarios of a scenario set",
        _paged(
            scenario_set_uuid=_GENAI_SCENARIO_SET_ID,
            search=_str("Text to match in name, description, or persona"),
            sort_by=_str(
                "Sort field",
                enum=[
                    "SCENARIO_SORT_FIELD_FILE_ORDER",
                    "SCENARIO_SORT_FIELD_NAME",
                    "SCENARIO_SORT_FIELD_DESCRIPTION",
                ],
            ),
            sort_direction=_SORT_DIRECTION,
        ),
        ["scenario_set_uuid"],
    ),
    _cap(
        "digitalocean.genai.create_scheduled_indexing",
        "Schedule recurring indexing of a knowledge base",
        {
            "knowledge_base_uuid": _str(
                "Knowledge base ID from digitalocean.genai.list_knowledge_bases"
            ),
            "days": _arr("Days to run, 0 for Sunday through 6", {"type": "integer"}),
            "time": _str("UTC time to run, as HH:MM"),
        },
        ["knowledge_base_uuid", "days", "time"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_scheduled_indexing",
        "Get the indexing schedule of a knowledge base",
        {"knowledge_base_uuid": _GENAI_KB_ID},
        ["knowledge_base_uuid"],
    ),
    _cap(
        "digitalocean.genai.delete_scheduled_indexing",
        "Delete an indexing schedule",
        {"uuid": _GENAI_SCHEDULE_ID},
        ["uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_simulation_runs",
        "List agent simulation runs",
        _paged(
            scenario_set_uuid=_str("Only include runs of this scenario set ID"),
            statuses=_arr(
                "Only include these statuses, such as SIMULATION_RUN_STATUS_PENDING"
            ),
            search=_str("Text to match in run or scenario set name"),
            sort_by=_str(
                "Sort field",
                enum=[
                    "SIMULATION_RUN_SORT_FIELD_CREATED_AT",
                    "SIMULATION_RUN_SORT_FIELD_NAME",
                    "SIMULATION_RUN_SORT_FIELD_STATUS",
                    "SIMULATION_RUN_SORT_FIELD_UPDATED_AT",
                ],
            ),
            sort_direction=_SORT_DIRECTION,
        ),
    ),
    _cap(
        "digitalocean.genai.create_simulation_run",
        "Start an agent simulation run over a scenario set",
        {
            "scenario_set_uuid": _str(
                "Ready scenario set ID from digitalocean.genai.list_scenario_sets"
            ),
            "agent_config": _obj("Agent under test, such as an agent_uuid"),
            "name": _str("Run name"),
            "evaluation_config": _obj("Evaluation settings to score the run"),
            "exploration_budget": _int(
                "Episodes per scenario, overriding each scenario"
            ),
            "max_turns": _int("Turn budget, overriding each scenario"),
            "judge_model_uuid": _str(
                "Judge model ID from digitalocean.genai.list_models"
            ),
            "user_simulator_model_uuid": _str(
                "User simulator model ID from digitalocean.genai.list_models"
            ),
            "user_simulator_config": _obj(
                "User simulator settings, such as temperature"
            ),
        },
        ["scenario_set_uuid", "agent_config"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_simulation_run",
        "Get an agent simulation run and its scenario results",
        {"run_uuid": _GENAI_SIM_RUN_ID},
        ["run_uuid"],
    ),
    _cap(
        "digitalocean.genai.update_simulation_run",
        "Rename an agent simulation run",
        {"run_uuid": _GENAI_SIM_RUN_ID, "name": _str("New run name")},
        ["run_uuid", "name"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_simulation_run",
        "Delete a finished agent simulation run",
        {"run_uuid": _GENAI_SIM_RUN_ID},
        ["run_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.cancel_simulation_run",
        "Cancel an agent simulation run",
        {"run_uuid": _GENAI_SIM_RUN_ID},
        ["run_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_simulation_episodes",
        "List episodes of an agent simulation run",
        _paged(
            run_uuid=_GENAI_SIM_RUN_ID,
            scenario_uuid=_str("Only include episodes of this scenario ID"),
            statuses=_arr(
                "Only include these statuses, such as SIMULATION_EPISODE_STATUS_RUNNING"
            ),
            verdicts=_arr(
                "Only include these verdicts, such as SIMULATION_EPISODE_VERDICT_SUCCESS"
            ),
            search=_str("Text to match in scenario_uuid or session_id"),
            sort_by=_str(
                "Sort field",
                enum=[
                    "SIMULATION_EPISODE_SORT_FIELD_SCENARIO",
                    "SIMULATION_EPISODE_SORT_FIELD_CREATED_AT",
                    "SIMULATION_EPISODE_SORT_FIELD_STATUS",
                    "SIMULATION_EPISODE_SORT_FIELD_VERDICT",
                ],
            ),
            sort_direction=_SORT_DIRECTION,
        ),
        ["run_uuid"],
    ),
    _cap(
        "digitalocean.genai.get_simulation_episode",
        "Get an episode of an agent simulation run",
        {"run_uuid": _GENAI_SIM_RUN_ID, "episode_uuid": _GENAI_EPISODE_ID},
        ["run_uuid", "episode_uuid"],
    ),
    _cap(
        "digitalocean.genai.get_simulation_episode_trajectory",
        "Get the turn by turn trajectory of an episode",
        {"run_uuid": _GENAI_SIM_RUN_ID, "episode_uuid": _GENAI_EPISODE_ID},
        ["run_uuid", "episode_uuid"],
    ),
    _cap("digitalocean.genai.list_workspaces", "List agent workspaces"),
    _cap(
        "digitalocean.genai.create_workspace",
        "Create an agent workspace",
        {
            "name": _str("Workspace name"),
            "description": _str("Workspace description"),
            "agent_uuids": _arr(
                "Agent IDs from digitalocean.genai.list_agents to move in"
            ),
        },
        ["name"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.get_workspace",
        "Get an agent workspace",
        {"workspace_uuid": _GENAI_WORKSPACE_ID},
        ["workspace_uuid"],
    ),
    _cap(
        "digitalocean.genai.update_workspace",
        "Rename or describe an agent workspace",
        {
            "workspace_uuid": _GENAI_WORKSPACE_ID,
            "name": _str("New workspace name"),
            "description": _str("New workspace description"),
        },
        ["workspace_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.delete_workspace",
        "Delete an agent workspace",
        {"workspace_uuid": _GENAI_WORKSPACE_ID},
        ["workspace_uuid"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_workspace_agents",
        "List AI agents in a workspace",
        _paged(
            workspace_uuid=_GENAI_WORKSPACE_ID,
            only_deployed=_bool("Only include deployed agents"),
        ),
        ["workspace_uuid"],
    ),
    _cap(
        "digitalocean.genai.move_agents_to_workspace",
        "Move AI agents into a workspace",
        {
            "workspace_uuid": _GENAI_WORKSPACE_ID,
            "agent_uuids": _arr("Agent IDs from digitalocean.genai.list_agents"),
        },
        ["workspace_uuid", "agent_uuids"],
        write=True,
    ),
    _cap(
        "digitalocean.genai.list_workspace_evaluation_test_cases",
        "List evaluation test cases that belong to a workspace",
        {"workspace_uuid": _GENAI_WORKSPACE_ID},
        ["workspace_uuid"],
    ),
]


def _attach_scope_options():
    by_id = {c["capability_id"]: c for c in CAPABILITIES}
    for anchor, scope in (
        ("digitalocean.droplets.list", "read"),
        ("digitalocean.droplets.create", "write"),
    ):
        option = by_id[anchor]["scope_options"][0]
        listed = set(option["capabilities"])
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            if cap["required_scopes"] == [scope] and cid not in listed:
                option["capabilities"].append(cid)
                listed.add(cid)


_attach_scope_options()
