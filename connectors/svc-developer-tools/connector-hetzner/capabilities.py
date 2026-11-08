"""Hetzner Cloud capability declarations.

Hetzner Cloud uses a per-project bearer token with no granular scopes; every
token is read-write at the project root. Capability-level deny is the only
permissioning lever, so destructive operations (create/delete/power/resize/
rebuild/attach/detach/assign/set_rules/protection/password) are flagged
``destructive: True`` to surface in the operator UI. The same token reaches
the Storage Box API at api.hetzner.com.
"""

_SERVER_ID = {
    "type": "integer",
    "description": "Server id from list_servers.",
    "x-enum-from": "hetzner.list_servers",
    "x-enum-value-path": "$.servers[*].id",
    "x-enum-label-path": "$.servers[*].name",
}
_SSH_KEY_ID = {
    "type": "integer",
    "description": "SSH key id from list_ssh_keys.",
    "x-enum-from": "hetzner.list_ssh_keys",
    "x-enum-value-path": "$.ssh_keys[*].id",
    "x-enum-label-path": "$.ssh_keys[*].name",
}
_VOLUME_ID = {
    "type": "integer",
    "description": "Volume id from list_volumes.",
    "x-enum-from": "hetzner.list_volumes",
    "x-enum-value-path": "$.volumes[*].id",
    "x-enum-label-path": "$.volumes[*].name",
}
_NETWORK_ID = {
    "type": "integer",
    "description": "Network id from list_networks.",
    "x-enum-from": "hetzner.list_networks",
    "x-enum-value-path": "$.networks[*].id",
    "x-enum-label-path": "$.networks[*].name",
}
_FIREWALL_ID = {
    "type": "integer",
    "description": "Firewall id from list_firewalls.",
    "x-enum-from": "hetzner.list_firewalls",
    "x-enum-value-path": "$.firewalls[*].id",
    "x-enum-label-path": "$.firewalls[*].name",
}
_FLOATING_IP_ID = {
    "type": "integer",
    "description": "Floating IP id from list_floating_ips.",
    "x-enum-from": "hetzner.list_floating_ips",
    "x-enum-value-path": "$.floating_ips[*].id",
    "x-enum-label-path": "$.floating_ips[*].name",
}
_SERVER_TYPE = {
    "type": "string",
    "description": "Server type name (e.g. cx22, cpx21, cax11).",
    "x-enum-from": "hetzner.list_server_types",
    "x-enum-value-path": "$.server_types[*].name",
    "x-enum-label-path": "$.server_types[*].description",
}
_LOCATION = {
    "type": "string",
    "description": "Hetzner location code (fsn1, nbg1, hel1, ash, hil, sin).",
    "x-enum-from": "hetzner.list_locations",
    "x-enum-value-path": "$.locations[*].name",
    "x-enum-label-path": "$.locations[*].description",
}
_IMAGE = {
    "type": "string",
    "description": "Image name like ubuntu-24.04, or a numeric image id.",
    "x-enum-from": "hetzner.list_images",
    "x-enum-from-args": {"type": "system"},
    "x-enum-value-path": "$.images[*].name",
    "x-enum-label-path": "$.images[*].description",
}
_LABELS = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "Key/value labels attached to the resource.",
}
_LABEL_SELECTOR = {
    "type": "string",
    "description": "Hetzner label selector, e.g. env=prod.",
}
_PAGE = {
    "type": "integer",
    "minimum": 1,
    "default": 1,
    "description": "1-based page number.",
}
_PER_PAGE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 50,
    "default": 25,
    "description": "Results per page (max 50).",
}
_NETWORK_ZONE = {
    "type": "string",
    "enum": ["eu-central", "us-east", "us-west", "ap-southeast"],
    "description": "Hetzner network zone.",
}
_SORT = {
    "type": "string",
    "enum": [
        "id",
        "id:asc",
        "id:desc",
        "name",
        "name:asc",
        "name:desc",
        "created",
        "created:asc",
        "created:desc",
    ],
    "description": "Sort field and direction.",
}


def _sort(*fields: str) -> dict:
    values = [v for f in fields for v in (f, f"{f}:asc", f"{f}:desc")]
    return {
        "type": "string",
        "enum": values,
        "description": "Sort field and direction.",
    }


_ACTION_SORT = {
    "type": "string",
    "enum": [
        "id",
        "id:asc",
        "id:desc",
        "command",
        "command:asc",
        "command:desc",
        "status",
        "status:asc",
        "status:desc",
        "started",
        "started:asc",
        "started:desc",
        "finished",
        "finished:asc",
        "finished:desc",
    ],
    "description": "Sort field and direction.",
}
_ACTION_STATUS = {
    "type": "string",
    "enum": ["running", "success", "error"],
    "description": "Filter by action status.",
}
_ACTION_IDS = {
    "type": "array",
    "items": {"type": "integer"},
    "description": "Action ids to fetch; ignored when a resource id is given.",
}
_NAME_FILTER = {"type": "string", "description": "Filter by exact name."}
_DELETE_PROTECTION = {
    "type": "boolean",
    "description": "Block deletion of the resource while true.",
}
_DNS_PTR_IP = {
    "type": "string",
    "description": "IP address of the resource to set the reverse DNS entry for.",
}
_DNS_PTR = {
    "type": ["string", "null"],
    "description": "Hostname the IP should resolve to; null resets it to the default.",
}
_METRICS_START = {
    "type": "string",
    "description": "Start of the period in RFC3339, e.g. 2026-01-01T00:00:00Z.",
}
_METRICS_END = {
    "type": "string",
    "description": "End of the period in RFC3339, e.g. 2026-01-02T00:00:00Z.",
}
_METRICS_STEP = {
    "type": "string",
    "description": "Resolution of the series in seconds, e.g. 60.",
}
_ISO_ID = {
    "type": "integer",
    "description": "ISO id from list_isos.",
    "x-enum-from": "hetzner.list_isos",
    "x-enum-value-path": "$.isos[*].id",
    "x-enum-label-path": "$.isos[*].name",
}
_IMAGE_ID = {
    "type": "integer",
    "description": "Image id from list_images.",
    "x-enum-from": "hetzner.list_images",
    "x-enum-value-path": "$.images[*].id",
    "x-enum-label-path": "$.images[*].description",
}
_SERVER_TYPE_ID = {
    "type": "integer",
    "description": "Server type id from list_server_types.",
    "x-enum-from": "hetzner.list_server_types",
    "x-enum-value-path": "$.server_types[*].id",
    "x-enum-label-path": "$.server_types[*].name",
}
_LOCATION_ID = {
    "type": "integer",
    "description": "Location id from list_locations.",
    "x-enum-from": "hetzner.list_locations",
    "x-enum-value-path": "$.locations[*].id",
    "x-enum-label-path": "$.locations[*].name",
}
_PLACEMENT_GROUP_REF = {
    "type": "integer",
    "description": "Placement group id from list_placement_groups.",
    "x-enum-from": "hetzner.list_placement_groups",
    "x-enum-value-path": "$.placement_groups[*].id",
    "x-enum-label-path": "$.placement_groups[*].name",
}
_NETWORK_REF = {
    "type": "integer",
    "description": "Network id from list_networks.",
    "x-enum-from": "hetzner.list_networks",
    "x-enum-value-path": "$.networks[*].id",
    "x-enum-label-path": "$.networks[*].name",
}
_ARCHITECTURE = {
    "type": "string",
    "enum": ["x86", "arm"],
    "description": "Filter by CPU architecture.",
}


def _cap(
    name: str,
    description: str,
    properties: dict | None = None,
    required: tuple[str, ...] = (),
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": f"hetzner.{name}",
        "provider": "hetzner",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _action_list_cap(name: str, description: str, id_param: str, ref: dict) -> dict:
    return _cap(
        name,
        description,
        {
            id_param: {
                **ref,
                "description": "Optional resource id; omit to list actions for all of them.",
            },
            "id": _ACTION_IDS,
            "status": _ACTION_STATUS,
            "sort": _ACTION_SORT,
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    )


CAPABILITIES = [
    # ---- servers ---------------------------------------------------------
    {
        "capability_id": "hetzner.list_servers",
        "provider": "hetzner",
        "description": "List servers in the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Filter by exact server name.",
                },
                "label_selector": _LABEL_SELECTOR,
                "status": {
                    "type": "string",
                    "enum": [
                        "initializing",
                        "starting",
                        "running",
                        "stopping",
                        "off",
                        "deleting",
                        "migrating",
                        "rebuilding",
                        "unknown",
                    ],
                    "description": "Filter by lifecycle status.",
                },
                "sort": {
                    "type": "string",
                    "enum": [
                        "id",
                        "id:asc",
                        "id:desc",
                        "name",
                        "name:asc",
                        "name:desc",
                        "created",
                        "created:asc",
                        "created:desc",
                    ],
                    "description": "Sort field and direction.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.get_server",
        "provider": "hetzner",
        "description": "Fetch a single server by id.",
        "parameter_schema": {
            "type": "object",
            "required": ["server_id"],
            "properties": {"server_id": _SERVER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.create_server",
        "provider": "hetzner",
        "description": "Provision a new server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "server_type", "image"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Hostname; must be a valid DNS label.",
                },
                "server_type": _SERVER_TYPE,
                "image": _IMAGE,
                "location": _LOCATION,
                "ssh_keys": {
                    "type": "array",
                    "description": "SSH key names to inject. Omit to receive a root password instead.",
                    "items": {
                        "type": "string",
                        "x-enum-from": "hetzner.list_ssh_keys",
                        "x-enum-value-path": "$.ssh_keys[*].name",
                        "x-enum-label-path": "$.ssh_keys[*].name",
                    },
                },
                "user_data": {
                    "type": "string",
                    "description": "cloud-init script run on first boot.",
                },
                "start_after_create": {
                    "type": "boolean",
                    "default": True,
                    "description": "Power on the server immediately after creation.",
                },
                "labels": _LABELS,
                "firewalls": {
                    "type": "array",
                    "description": "Firewalls to attach at create time.",
                    "items": {
                        "type": "object",
                        "properties": {"firewall": {"type": "integer"}},
                    },
                },
                "networks": {
                    "type": "array",
                    "description": "Private network ids to attach.",
                    "items": {"type": "integer"},
                },
                "volumes": {
                    "type": "array",
                    "description": "Existing volume ids to attach.",
                    "items": {"type": "integer"},
                },
                "placement_group": {
                    "type": "integer",
                    "description": "Placement group id for anti-affinity scheduling.",
                },
                "public_net": {
                    "type": "object",
                    "description": "Public network options: enable_ipv4, enable_ipv6, ipv4, ipv6 (Primary IP ids).",
                    "properties": {
                        "enable_ipv4": {"type": "boolean"},
                        "enable_ipv6": {"type": "boolean"},
                        "ipv4": {"type": ["integer", "null"]},
                        "ipv6": {"type": ["integer", "null"]},
                    },
                },
                "automount": {
                    "type": "boolean",
                    "description": "Auto-mount the volumes given in volumes after create.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.delete_server",
        "provider": "hetzner",
        "description": "Permanently delete a server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["server_id"],
            "properties": {"server_id": _SERVER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.power_on_server",
        "provider": "hetzner",
        "description": "Power on a server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["server_id"],
            "properties": {"server_id": _SERVER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.power_off_server",
        "provider": "hetzner",
        "description": "Force-stop a server (equivalent to pulling the plug).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["server_id"],
            "properties": {"server_id": _SERVER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.reboot_server",
        "provider": "hetzner",
        "description": "Soft reboot (ACPI).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["server_id"],
            "properties": {"server_id": _SERVER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.reset_server",
        "provider": "hetzner",
        "description": "Hard reset (equivalent to a power cycle).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["server_id"],
            "properties": {"server_id": _SERVER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.shutdown_server",
        "provider": "hetzner",
        "description": "Graceful ACPI shutdown.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["server_id"],
            "properties": {"server_id": _SERVER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.resize_server",
        "provider": "hetzner",
        "description": "Change server type. The server must already be powered off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["server_id", "server_type"],
            "properties": {
                "server_id": _SERVER_ID,
                "server_type": _SERVER_TYPE,
                "upgrade_disk": {
                    "type": "boolean",
                    "default": True,
                    "description": "Also grow the root disk. Required for permanent upgrades.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.rebuild_server",
        "provider": "hetzner",
        "description": "Wipe and reinstall a server from an image.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["server_id", "image"],
            "properties": {
                "server_id": _SERVER_ID,
                "image": _IMAGE,
                "user_data": {
                    "type": "string",
                    "description": "cloud-init script run on first boot after the rebuild.",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- catalog ---------------------------------------------------------
    {
        "capability_id": "hetzner.list_server_types",
        "provider": "hetzner",
        "description": "List available server types (cx22, cpx21, cax11, ...).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Filter by server type name.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.list_locations",
        "provider": "hetzner",
        "description": "List Hetzner locations (fsn1, nbg1, hel1, ash, hil, sin).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Filter by location name."},
                "sort": {
                    "type": "string",
                    "enum": [
                        "id",
                        "id:asc",
                        "id:desc",
                        "name",
                        "name:asc",
                        "name:desc",
                    ],
                    "description": "Sort field and direction.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.list_datacenters",
        "provider": "hetzner",
        "description": "Deprecated: Hetzner removed datacenters. Always fails; use list_locations.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.list_images",
        "provider": "hetzner",
        "description": "List system, snapshot, backup, or app images.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["system", "snapshot", "backup", "app"],
                    "description": "Filter by image category.",
                },
                "name": {
                    "type": "string",
                    "description": "Filter by exact image name.",
                },
                "label_selector": _LABEL_SELECTOR,
                "sort": _SORT,
                "status": {
                    "type": "string",
                    "enum": ["available", "creating", "unavailable"],
                    "description": "Filter by image status.",
                },
                "bound_to": {
                    "type": "string",
                    "description": "Server id from list_servers; returns only backups of that server.",
                },
                "include_deprecated": {
                    "type": "boolean",
                    "description": "Include images marked as deprecated.",
                },
                "architecture": _ARCHITECTURE,
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    # ---- SSH keys --------------------------------------------------------
    {
        "capability_id": "hetzner.list_ssh_keys",
        "provider": "hetzner",
        "description": "List SSH keys uploaded to the project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _NAME_FILTER,
                "fingerprint": {
                    "type": "string",
                    "description": "Filter by key fingerprint, e.g. b7:2f:30:a0:...",
                },
                "label_selector": _LABEL_SELECTOR,
                "sort": _sort("id", "name"),
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.create_ssh_key",
        "provider": "hetzner",
        "description": "Upload an SSH public key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "public_key"],
            "properties": {
                "name": {"type": "string", "description": "Label for the key."},
                "public_key": {
                    "type": "string",
                    "description": "OpenSSH public key string (e.g. 'ssh-ed25519 AAAA... user@host').",
                },
                "labels": _LABELS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.delete_ssh_key",
        "provider": "hetzner",
        "description": "Delete an SSH key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["ssh_key_id"],
            "properties": {"ssh_key_id": _SSH_KEY_ID},
        },
        "required_scopes": [],
    },
    # ---- volumes ---------------------------------------------------------
    {
        "capability_id": "hetzner.list_volumes",
        "provider": "hetzner",
        "description": "List block-storage volumes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Filter by exact volume name.",
                },
                "label_selector": _LABEL_SELECTOR,
                "status": {
                    "type": "string",
                    "enum": ["creating", "available"],
                    "description": "Filter by status.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.create_volume",
        "provider": "hetzner",
        "description": "Create a block-storage volume.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "size"],
            "properties": {
                "name": {"type": "string", "description": "Label for the volume."},
                "size": {
                    "type": "integer",
                    "minimum": 10,
                    "maximum": 10240,
                    "description": "Size in GiB (10 to 10240).",
                },
                "server": {
                    "type": "integer",
                    "description": "Optional server id to attach the volume to on creation.",
                    "x-enum-from": "hetzner.list_servers",
                    "x-enum-value-path": "$.servers[*].id",
                    "x-enum-label-path": "$.servers[*].name",
                },
                "location": _LOCATION,
                "automount": {
                    "type": "boolean",
                    "default": False,
                    "description": "Mount the volume automatically after attach.",
                },
                "format": {
                    "type": "string",
                    "enum": ["xfs", "ext4"],
                    "description": "Filesystem to create on the volume.",
                },
                "labels": _LABELS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.attach_volume",
        "provider": "hetzner",
        "description": "Attach a volume to a server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["volume_id", "server"],
            "properties": {
                "volume_id": _VOLUME_ID,
                "server": {
                    "type": "integer",
                    "description": "Server id to attach the volume to.",
                    "x-enum-from": "hetzner.list_servers",
                    "x-enum-value-path": "$.servers[*].id",
                    "x-enum-label-path": "$.servers[*].name",
                },
                "automount": {
                    "type": "boolean",
                    "default": False,
                    "description": "Mount the volume automatically after attach.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.detach_volume",
        "provider": "hetzner",
        "description": "Detach a volume from its server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["volume_id"],
            "properties": {"volume_id": _VOLUME_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.delete_volume",
        "provider": "hetzner",
        "description": "Delete a volume.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["volume_id"],
            "properties": {"volume_id": _VOLUME_ID},
        },
        "required_scopes": [],
    },
    # ---- networks --------------------------------------------------------
    {
        "capability_id": "hetzner.list_networks",
        "provider": "hetzner",
        "description": "List private networks.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Filter by exact network name.",
                },
                "label_selector": _LABEL_SELECTOR,
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.create_network",
        "provider": "hetzner",
        "description": "Create a private network with one or more subnets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "ip_range"],
            "properties": {
                "name": {"type": "string", "description": "Label for the network."},
                "ip_range": {
                    "type": "string",
                    "description": "CIDR for the whole network (e.g. 10.0.0.0/16).",
                },
                "subnets": {
                    "type": "array",
                    "description": "Subnet specs carved out of ip_range.",
                    "items": {
                        "type": "object",
                        "required": ["type", "network_zone"],
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["cloud", "vswitch"],
                            },
                            "ip_range": {"type": "string"},
                            "network_zone": {
                                "type": "string",
                                "enum": [
                                    "eu-central",
                                    "us-east",
                                    "us-west",
                                    "ap-southeast",
                                ],
                            },
                        },
                    },
                },
                "labels": _LABELS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.delete_network",
        "provider": "hetzner",
        "description": "Delete a network.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["network_id"],
            "properties": {"network_id": _NETWORK_ID},
        },
        "required_scopes": [],
    },
    # ---- firewalls -------------------------------------------------------
    {
        "capability_id": "hetzner.list_firewalls",
        "provider": "hetzner",
        "description": "List firewalls.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Filter by exact firewall name.",
                },
                "label_selector": _LABEL_SELECTOR,
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.create_firewall",
        "provider": "hetzner",
        "description": "Create a firewall with rules.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {"type": "string", "description": "Label for the firewall."},
                "rules": {
                    "type": "array",
                    "description": "Rule list. Each rule sets direction, protocol, ports, and source/destination CIDRs.",
                    "items": {
                        "type": "object",
                        "required": ["direction", "protocol"],
                        "properties": {
                            "direction": {"type": "string", "enum": ["in", "out"]},
                            "protocol": {
                                "type": "string",
                                "enum": ["tcp", "udp", "icmp", "esp", "gre"],
                            },
                            "port": {
                                "type": "string",
                                "description": "Single port or range, e.g. 80 or 80-8080.",
                            },
                            "source_ips": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "destination_ips": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "description": {"type": "string"},
                        },
                    },
                },
                "apply_to": {
                    "type": "array",
                    "description": "Optional resources (servers or label selectors) to attach the firewall to on create.",
                    "items": {"type": "object"},
                },
                "labels": _LABELS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.set_firewall_rules",
        "provider": "hetzner",
        "description": "Replace the entire rule list of a firewall.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["firewall_id", "rules"],
            "properties": {
                "firewall_id": _FIREWALL_ID,
                "rules": {
                    "type": "array",
                    "description": "Full replacement rule list (same shape as create_firewall.rules).",
                    "items": {"type": "object"},
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.apply_firewall_to_resources",
        "provider": "hetzner",
        "description": "Attach a firewall to servers or label selectors.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["firewall_id", "apply_to"],
            "properties": {
                "firewall_id": _FIREWALL_ID,
                "apply_to": {
                    "type": "array",
                    "description": "Targets to attach the firewall to.",
                    "items": {
                        "type": "object",
                        "required": ["type"],
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["server", "label_selector"],
                            },
                            "server": {
                                "type": "object",
                                "properties": {"id": {"type": "integer"}},
                            },
                            "label_selector": {
                                "type": "object",
                                "properties": {"selector": {"type": "string"}},
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.remove_firewall_from_resources",
        "provider": "hetzner",
        "description": "Detach a firewall from servers or label selectors.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["firewall_id", "apply_to"],
            "properties": {
                "firewall_id": _FIREWALL_ID,
                "apply_to": {
                    "type": "array",
                    "description": "Targets to detach the firewall from.",
                    "items": {
                        "type": "object",
                        "required": ["type"],
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["server", "label_selector"],
                            },
                            "server": {
                                "type": "object",
                                "properties": {"id": {"type": "integer"}},
                            },
                            "label_selector": {
                                "type": "object",
                                "properties": {"selector": {"type": "string"}},
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    # ---- floating IPs ----------------------------------------------------
    {
        "capability_id": "hetzner.list_floating_ips",
        "provider": "hetzner",
        "description": "List floating IPs.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Filter by exact name."},
                "label_selector": _LABEL_SELECTOR,
                "sort": _sort("id", "created"),
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.create_floating_ip",
        "provider": "hetzner",
        "description": "Allocate a floating IPv4 or IPv6.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["type"],
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["ipv4", "ipv6"],
                    "description": "IP family to allocate.",
                },
                "home_location": {
                    **_LOCATION,
                    "description": "Home location for the IP. Required when no target server is given.",
                },
                "server": {
                    "type": "integer",
                    "description": "Optional server id to assign the IP to on create.",
                    "x-enum-from": "hetzner.list_servers",
                    "x-enum-value-path": "$.servers[*].id",
                    "x-enum-label-path": "$.servers[*].name",
                },
                "name": {"type": "string", "description": "Label for the IP."},
                "description": {
                    "type": "string",
                    "description": "Free-form notes shown in the console.",
                },
                "labels": _LABELS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.assign_floating_ip",
        "provider": "hetzner",
        "description": "Move a floating IP to a server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["floating_ip_id", "server"],
            "properties": {
                "floating_ip_id": _FLOATING_IP_ID,
                "server": {
                    "type": "integer",
                    "description": "Target server id.",
                    "x-enum-from": "hetzner.list_servers",
                    "x-enum-value-path": "$.servers[*].id",
                    "x-enum-label-path": "$.servers[*].name",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.unassign_floating_ip",
        "provider": "hetzner",
        "description": "Detach a floating IP from its current server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["floating_ip_id"],
            "properties": {"floating_ip_id": _FLOATING_IP_ID},
        },
        "required_scopes": [],
    },
    # ---- load balancers --------------------------------------------------
    {
        "capability_id": "hetzner.list_load_balancers",
        "provider": "hetzner",
        "description": "List load balancers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Filter by exact name."},
                "label_selector": _LABEL_SELECTOR,
                "sort": _SORT,
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.create_load_balancer",
        "provider": "hetzner",
        "description": "Create a load balancer with services and targets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "load_balancer_type"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Label for the load balancer.",
                },
                "load_balancer_type": {
                    "type": "string",
                    "description": "Load balancer type (e.g. lb11, lb21, lb31).",
                },
                "location": _LOCATION,
                "network_zone": _NETWORK_ZONE,
                "algorithm": {
                    "type": "object",
                    "description": "Balancing algorithm (round_robin or least_connections).",
                    "properties": {
                        "type": {
                            "type": "string",
                            "enum": ["round_robin", "least_connections"],
                        },
                    },
                },
                "services": {
                    "type": "array",
                    "description": "Listener services (protocol, ports, health check).",
                    "items": {"type": "object"},
                },
                "targets": {
                    "type": "array",
                    "description": "Backend targets (servers, label selectors, IPs).",
                    "items": {"type": "object"},
                },
                "labels": _LABELS,
                "network": {
                    **_NETWORK_REF,
                    "description": "Network id from list_networks to attach the load balancer to.",
                },
                "public_interface": {
                    "type": "boolean",
                    "description": "Enable the public interface. Defaults to true.",
                },
                "public_net": {
                    "type": "object",
                    "description": "Unassigned primary IP ids from list_primary_ips; only settable at create.",
                    "properties": {
                        "ipv4": {
                            "type": "integer",
                            "description": "IPv4 primary IP id from list_primary_ips.",
                        },
                        "ipv6": {
                            "type": "integer",
                            "description": "IPv6 primary IP id from list_primary_ips.",
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    # ---- actions ---------------------------------------------------------
    {
        "capability_id": "hetzner.list_actions",
        "provider": "hetzner",
        "description": "Poll several actions by id; use list_<resource>_actions to browse.",
        "parameter_schema": {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Action ids returned by earlier create, resize or rebuild calls.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "hetzner.get_action",
        "provider": "hetzner",
        "description": "Poll a single action by id.",
        "parameter_schema": {
            "type": "object",
            "required": ["action_id"],
            "properties": {
                "action_id": {"type": "integer", "description": "Action id to fetch."},
            },
        },
        "required_scopes": [],
    },
]

# ---- servers (extended) ----------------------------------------------------
CAPABILITIES += [
    _cap(
        "update_server",
        "Rename a server or replace its labels.",
        {
            "server_id": _SERVER_ID,
            "name": {"type": "string", "description": "New hostname for the server."},
            "labels": {
                **_LABELS,
                "description": "Labels that replace all existing ones.",
            },
        },
        ("server_id",),
        destructive=True,
    ),
    _action_list_cap(
        "list_server_actions",
        "List actions for one server or for all servers.",
        "server_id",
        _SERVER_ID,
    ),
    _cap(
        "add_server_to_placement_group",
        "Add a powered-off server to a placement group.",
        {"server_id": _SERVER_ID, "placement_group": _PLACEMENT_GROUP_REF},
        ("server_id", "placement_group"),
        destructive=True,
    ),
    _cap(
        "remove_server_from_placement_group",
        "Remove a powered-off server from its placement group.",
        {"server_id": _SERVER_ID},
        ("server_id",),
        destructive=True,
    ),
    _cap(
        "attach_iso_to_server",
        "Insert an ISO into the virtual CD drive of a server.",
        {
            "server_id": _SERVER_ID,
            "iso": {
                **_ISO_ID,
                "type": ["integer", "string"],
                "description": "ISO id or name from list_isos.",
            },
        },
        ("server_id", "iso"),
        destructive=True,
    ),
    _cap(
        "detach_iso_from_server",
        "Eject the ISO from the virtual CD drive of a server.",
        {"server_id": _SERVER_ID},
        ("server_id",),
        destructive=True,
    ),
    _cap(
        "attach_server_to_network",
        "Add a private interface on the network; the IP is auto assigned unless ip is given.",
        {
            "server_id": _SERVER_ID,
            "network": _NETWORK_REF,
            "ip": {
                "type": "string",
                "description": "Private IP to assign; omit to pick one automatically.",
            },
            "alias_ips": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Additional private alias IPs for the server.",
            },
            "ip_range": {
                "type": "string",
                "description": "Subnet CIDR of the network to pick the IP from.",
            },
        },
        ("server_id", "network"),
        destructive=True,
    ),
    _cap(
        "detach_server_from_network",
        "Remove the server's interface on the network; its private IP is released.",
        {"server_id": _SERVER_ID, "network": _NETWORK_REF},
        ("server_id", "network"),
        destructive=True,
    ),
    _cap(
        "change_server_alias_ips",
        "Replace the alias IPs of a server in a private network.",
        {
            "server_id": _SERVER_ID,
            "network": _NETWORK_REF,
            "alias_ips": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Full list of alias IPs; an empty list removes all of them.",
            },
        },
        ("server_id", "network", "alias_ips"),
        destructive=True,
    ),
    _cap(
        "change_server_dns_ptr",
        "Set the reverse DNS entry for a public IP of a server.",
        {"server_id": _SERVER_ID, "ip": _DNS_PTR_IP, "dns_ptr": _DNS_PTR},
        ("server_id", "ip", "dns_ptr"),
        destructive=True,
    ),
    _cap(
        "change_server_protection",
        "Turn delete and rebuild protection on or off for a server.",
        {
            "server_id": _SERVER_ID,
            "delete": _DELETE_PROTECTION,
            "rebuild": {
                "type": "boolean",
                "description": "Block rebuilds of the server while true; must match delete.",
            },
        },
        ("server_id",),
        destructive=True,
    ),
    _cap(
        "create_server_image",
        "Create a snapshot or backup image from a server disk.",
        {
            "server_id": _SERVER_ID,
            "description": {
                "type": "string",
                "description": "Description shown for the new image.",
            },
            "type": {
                "type": "string",
                "enum": ["snapshot", "backup"],
                "default": "snapshot",
                "description": "Kind of image to create.",
            },
            "labels": _LABELS,
        },
        ("server_id",),
        destructive=True,
    ),
    _cap(
        "enable_server_backup",
        "Enable daily backups for a server (adds 20% to the server price).",
        {"server_id": _SERVER_ID},
        ("server_id",),
        destructive=True,
    ),
    _cap(
        "disable_server_backup",
        "Disable backups for a server and delete all its backup images.",
        {"server_id": _SERVER_ID},
        ("server_id",),
        destructive=True,
    ),
    _cap(
        "enable_server_rescue",
        "Boot a server into the rescue system on next reboot. The root password is not returned.",
        {
            "server_id": _SERVER_ID,
            "type": {
                "type": "string",
                "enum": ["linux64"],
                "default": "linux64",
                "description": "Rescue system type.",
            },
            "ssh_keys": {
                "type": "array",
                "items": {"type": "integer"},
                "description": "SSH key ids from list_ssh_keys to inject into the rescue system.",
            },
        },
        ("server_id",),
        destructive=True,
    ),
    _cap(
        "disable_server_rescue",
        "Turn off rescue mode for a server.",
        {"server_id": _SERVER_ID},
        ("server_id",),
        destructive=True,
    ),
    _cap(
        "get_server_metrics",
        "Fetch CPU, disk, or network metrics for a server over a time window.",
        {
            "server_id": _SERVER_ID,
            "type": {
                "type": "array",
                "items": {"type": "string", "enum": ["cpu", "disk", "network"]},
                "description": "Metric families to return.",
            },
            "start": _METRICS_START,
            "end": _METRICS_END,
            "step": _METRICS_STEP,
        },
        ("server_id", "type", "start", "end"),
    ),
    # ---- catalog (extended) ----------------------------------------------
    _cap(
        "get_server_type",
        "Fetch one server type with its prices and specs.",
        {"server_type_id": _SERVER_TYPE_ID},
        ("server_type_id",),
    ),
    _cap(
        "get_location",
        "Fetch one location by id.",
        {"location_id": _LOCATION_ID},
        ("location_id",),
    ),
    _cap("get_pricing", "Fetch prices for all resources in the project currency."),
    # ---- images ----------------------------------------------------------
    _cap("get_image", "Fetch one image by id.", {"image_id": _IMAGE_ID}, ("image_id",)),
    _cap(
        "update_image",
        "Change the description, labels, or type of a snapshot or backup image.",
        {
            "image_id": _IMAGE_ID,
            "description": {"type": "string", "description": "New image description."},
            "type": {
                "type": "string",
                "enum": ["snapshot"],
                "description": "Set to snapshot to turn a backup into a snapshot.",
            },
            "labels": {
                **_LABELS,
                "description": "Labels that replace all existing ones.",
            },
        },
        ("image_id",),
        destructive=True,
    ),
    _cap(
        "delete_image",
        "Delete a snapshot or backup image.",
        {"image_id": _IMAGE_ID},
        ("image_id",),
        destructive=True,
    ),
    _cap(
        "change_image_protection",
        "Turn delete protection on or off for an image.",
        {"image_id": _IMAGE_ID, "delete": _DELETE_PROTECTION},
        ("image_id", "delete"),
        destructive=True,
    ),
    _action_list_cap(
        "list_image_actions",
        "List actions for one image or for all images.",
        "image_id",
        _IMAGE_ID,
    ),
    # ---- isos ------------------------------------------------------------
    _cap(
        "list_isos",
        "List ISOs that can be inserted into a server.",
        {
            "name": _NAME_FILTER,
            "architecture": _ARCHITECTURE,
            "include_architecture_wildcard": {
                "type": "boolean",
                "description": "Also return ISOs without an architecture.",
            },
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    ),
    _cap("get_iso", "Fetch one ISO by id.", {"iso_id": _ISO_ID}, ("iso_id",)),
    # ---- ssh keys (extended) ---------------------------------------------
    _cap(
        "get_ssh_key",
        "Fetch one SSH key by id.",
        {"ssh_key_id": _SSH_KEY_ID},
        ("ssh_key_id",),
    ),
    _cap(
        "update_ssh_key",
        "Rename an SSH key or replace its labels.",
        {
            "ssh_key_id": _SSH_KEY_ID,
            "name": {"type": "string", "description": "New label for the key."},
            "labels": {
                **_LABELS,
                "description": "Labels that replace all existing ones.",
            },
        },
        ("ssh_key_id",),
        destructive=True,
    ),
]

_PRIMARY_IP_ID = {
    "type": "integer",
    "description": "Primary IP id from list_primary_ips.",
    "x-enum-from": "hetzner.list_primary_ips",
    "x-enum-value-path": "$.primary_ips[*].id",
    "x-enum-label-path": "$.primary_ips[*].name",
}
_RENAME_LABELS = {"type": "string", "description": "New name for the resource."}
_REPLACE_LABELS = {**_LABELS, "description": "Labels that replace all existing ones."}
_CIDR_DESTINATION = {
    "type": "string",
    "description": "Destination network CIDR of the route, e.g. 10.100.1.0/24.",
}
_ROUTE_GATEWAY = {
    "type": "string",
    "description": "Gateway IP inside the network that handles the route, e.g. 10.0.1.1.",
}

# ---- volumes (extended) ----------------------------------------------------
CAPABILITIES += [
    _cap(
        "get_volume",
        "Fetch one volume by id.",
        {"volume_id": _VOLUME_ID},
        ("volume_id",),
    ),
    _cap(
        "update_volume",
        "Rename a volume or replace its labels.",
        {"volume_id": _VOLUME_ID, "name": _RENAME_LABELS, "labels": _REPLACE_LABELS},
        ("volume_id",),
        destructive=True,
    ),
    _cap(
        "resize_volume",
        "Grow a volume to a larger size. Volumes cannot shrink.",
        {
            "volume_id": _VOLUME_ID,
            "size": {
                "type": "integer",
                "minimum": 10,
                "maximum": 10240,
                "description": "New size in GiB; must be larger than the current size.",
            },
        },
        ("volume_id", "size"),
        destructive=True,
    ),
    _cap(
        "change_volume_protection",
        "Turn delete protection on or off for a volume.",
        {"volume_id": _VOLUME_ID, "delete": _DELETE_PROTECTION},
        ("volume_id", "delete"),
        destructive=True,
    ),
    _action_list_cap(
        "list_volume_actions",
        "List actions for one volume or for all volumes.",
        "volume_id",
        _VOLUME_ID,
    ),
    # ---- networks (extended) ---------------------------------------------
    _cap(
        "get_network",
        "Fetch one private network with its subnets and routes.",
        {"network_id": _NETWORK_ID},
        ("network_id",),
    ),
    _cap(
        "update_network",
        "Rename a network, replace its labels, or toggle route export to vSwitch.",
        {
            "network_id": _NETWORK_ID,
            "name": _RENAME_LABELS,
            "labels": _REPLACE_LABELS,
            "expose_routes_to_vswitch": {
                "type": "boolean",
                "description": "Expose the network routes to the connected Robot vSwitch.",
            },
        },
        ("network_id",),
        destructive=True,
    ),
    _cap(
        "add_network_route",
        "Add a static route to a network.",
        {
            "network_id": _NETWORK_ID,
            "destination": _CIDR_DESTINATION,
            "gateway": _ROUTE_GATEWAY,
        },
        ("network_id", "destination", "gateway"),
        destructive=True,
    ),
    _cap(
        "delete_network_route",
        "Delete a static route from a network.",
        {
            "network_id": _NETWORK_ID,
            "destination": _CIDR_DESTINATION,
            "gateway": _ROUTE_GATEWAY,
        },
        ("network_id", "destination", "gateway"),
        destructive=True,
    ),
    _cap(
        "add_network_subnet",
        "Add a subnet; without ip_range Hetzner picks the first free /24 in the network.",
        {
            "network_id": _NETWORK_ID,
            "type": {
                "type": "string",
                "enum": ["cloud", "vswitch"],
                "description": "Subnet type; cloud for cloud servers, vswitch for a dedicated vSwitch.",
            },
            "network_zone": _NETWORK_ZONE,
            "ip_range": {
                "type": "string",
                "description": "Subnet CIDR inside the network range; omit to pick one automatically.",
            },
            "vswitch_id": {
                "type": "integer",
                "description": "Robot vSwitch id; required when type is vswitch.",
            },
        },
        ("network_id", "type", "network_zone"),
        destructive=True,
    ),
    _cap(
        "delete_network_subnet",
        "Delete a subnet from a network. It must have no attached resources.",
        {
            "network_id": _NETWORK_ID,
            "ip_range": {
                "type": "string",
                "description": "CIDR of the subnet to delete, from get_network.",
            },
        },
        ("network_id", "ip_range"),
        destructive=True,
    ),
    _cap(
        "change_network_ip_range",
        "Extend the IP range of a network. Ranges can only grow.",
        {
            "network_id": _NETWORK_ID,
            "ip_range": {
                "type": "string",
                "description": "New CIDR that contains the current range, e.g. 10.0.0.0/8.",
            },
        },
        ("network_id", "ip_range"),
        destructive=True,
    ),
    _cap(
        "change_network_protection",
        "Turn delete protection on or off for a network.",
        {"network_id": _NETWORK_ID, "delete": _DELETE_PROTECTION},
        ("network_id", "delete"),
        destructive=True,
    ),
    _cap(
        "list_network_members",
        "List servers and load balancers attached to a network.",
        {
            "network_id": _NETWORK_ID,
            "type": {
                "type": "string",
                "enum": ["server", "load_balancer"],
                "description": "Filter by member type.",
            },
            "subnet": {
                "type": "string",
                "description": "Filter by subnet CIDR, from get_network.",
            },
            "status": {
                "type": "string",
                "enum": ["ok", "attaching", "detaching", "updating", "error"],
                "description": "Filter by attachment status.",
            },
            "sort": {
                "type": "string",
                "enum": [
                    "id",
                    "id:asc",
                    "id:desc",
                    "type",
                    "type:asc",
                    "type:desc",
                    "status",
                    "status:asc",
                    "status:desc",
                    "ip",
                    "ip:asc",
                    "ip:desc",
                ],
                "description": "Sort field and direction.",
            },
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
        ("network_id",),
    ),
    _action_list_cap(
        "list_network_actions",
        "List actions for one network or for all networks.",
        "network_id",
        _NETWORK_ID,
    ),
    # ---- firewalls (extended) --------------------------------------------
    _cap(
        "get_firewall",
        "Fetch one firewall with its rules and targets.",
        {"firewall_id": _FIREWALL_ID},
        ("firewall_id",),
    ),
    _cap(
        "update_firewall",
        "Rename a firewall or replace its labels.",
        {
            "firewall_id": _FIREWALL_ID,
            "name": _RENAME_LABELS,
            "labels": _REPLACE_LABELS,
        },
        ("firewall_id",),
        destructive=True,
    ),
    _cap(
        "delete_firewall",
        "Delete a firewall. It must not be applied to any resource.",
        {"firewall_id": _FIREWALL_ID},
        ("firewall_id",),
        destructive=True,
    ),
    _action_list_cap(
        "list_firewall_actions",
        "List actions for one firewall or for all firewalls.",
        "firewall_id",
        _FIREWALL_ID,
    ),
    # ---- floating IPs (extended) -----------------------------------------
    _cap(
        "get_floating_ip",
        "Fetch one floating IP by id.",
        {"floating_ip_id": _FLOATING_IP_ID},
        ("floating_ip_id",),
    ),
    _cap(
        "update_floating_ip",
        "Change the name, description, or labels of a floating IP.",
        {
            "floating_ip_id": _FLOATING_IP_ID,
            "name": _RENAME_LABELS,
            "description": {
                "type": "string",
                "description": "New free-form description.",
            },
            "labels": _REPLACE_LABELS,
        },
        ("floating_ip_id",),
        destructive=True,
    ),
    _cap(
        "delete_floating_ip",
        "Release a floating IP. The address cannot be recovered.",
        {"floating_ip_id": _FLOATING_IP_ID},
        ("floating_ip_id",),
        destructive=True,
    ),
    _cap(
        "change_floating_ip_dns_ptr",
        "Set the reverse DNS entry for a floating IP.",
        {"floating_ip_id": _FLOATING_IP_ID, "ip": _DNS_PTR_IP, "dns_ptr": _DNS_PTR},
        ("floating_ip_id", "ip", "dns_ptr"),
        destructive=True,
    ),
    _cap(
        "change_floating_ip_protection",
        "Turn delete protection on or off for a floating IP.",
        {"floating_ip_id": _FLOATING_IP_ID, "delete": _DELETE_PROTECTION},
        ("floating_ip_id", "delete"),
        destructive=True,
    ),
    _action_list_cap(
        "list_floating_ip_actions",
        "List actions for one floating IP or for all floating IPs.",
        "floating_ip_id",
        _FLOATING_IP_ID,
    ),
    # ---- primary IPs -----------------------------------------------------
    _cap(
        "list_primary_ips",
        "List primary IPs with their address, type, assignee and auto_delete setting.",
        {
            "name": _NAME_FILTER,
            "label_selector": _LABEL_SELECTOR,
            "ip": {"type": "string", "description": "Filter by exact IP address."},
            "sort": {
                "type": "string",
                "enum": [
                    "id",
                    "id:asc",
                    "id:desc",
                    "created",
                    "created:asc",
                    "created:desc",
                ],
                "description": "Sort field and direction.",
            },
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    ),
    _cap(
        "get_primary_ip",
        "Fetch one primary IP by id.",
        {"primary_ip_id": _PRIMARY_IP_ID},
        ("primary_ip_id",),
    ),
    _cap(
        "create_primary_ip",
        "Allocate a primary IPv4 or IPv6, optionally assigned to a server.",
        {
            "name": {"type": "string", "description": "Name for the primary IP."},
            "type": {
                "type": "string",
                "enum": ["ipv4", "ipv6"],
                "description": "IP family to allocate.",
            },
            "assignee_type": {
                "type": "string",
                "enum": ["server"],
                "default": "server",
                "description": "Resource type to assign to; set with assignee_id.",
            },
            "assignee_id": {
                "type": "integer",
                "description": "Powered-off server id from list_servers to assign the IP to.",
                "x-enum-from": "hetzner.list_servers",
                "x-enum-value-path": "$.servers[*].id",
                "x-enum-label-path": "$.servers[*].name",
            },
            "location": {
                **_LOCATION,
                "description": "Location to bind the IP to; omit when assignee_id is set.",
            },
            "auto_delete": {
                "type": "boolean",
                "default": False,
                "description": "Delete the IP when the assigned server is deleted.",
            },
            "labels": _LABELS,
        },
        ("name", "type"),
        destructive=True,
    ),
    _cap(
        "update_primary_ip",
        "Change the name, labels, or auto delete setting of a primary IP.",
        {
            "primary_ip_id": _PRIMARY_IP_ID,
            "name": _RENAME_LABELS,
            "auto_delete": {
                "type": "boolean",
                "description": "Delete the IP when the assigned server is deleted.",
            },
            "labels": _REPLACE_LABELS,
        },
        ("primary_ip_id",),
        destructive=True,
    ),
    _cap(
        "delete_primary_ip",
        "Release a primary IP. It must not be assigned to a server.",
        {"primary_ip_id": _PRIMARY_IP_ID},
        ("primary_ip_id",),
        destructive=True,
    ),
    _cap(
        "assign_primary_ip",
        "Assign a primary IP to a powered-off server.",
        {
            "primary_ip_id": _PRIMARY_IP_ID,
            "assignee_id": {
                "type": "integer",
                "description": "Powered-off server id from list_servers.",
                "x-enum-from": "hetzner.list_servers",
                "x-enum-value-path": "$.servers[*].id",
                "x-enum-label-path": "$.servers[*].name",
            },
            "assignee_type": {
                "type": "string",
                "enum": ["server"],
                "default": "server",
                "description": "Resource type of the assignee.",
            },
        },
        ("primary_ip_id", "assignee_id"),
        destructive=True,
    ),
    _cap(
        "unassign_primary_ip",
        "Unassign a primary IP from its powered-off server.",
        {"primary_ip_id": _PRIMARY_IP_ID},
        ("primary_ip_id",),
        destructive=True,
    ),
    _cap(
        "change_primary_ip_dns_ptr",
        "Set the reverse DNS entry for a primary IP.",
        {"primary_ip_id": _PRIMARY_IP_ID, "ip": _DNS_PTR_IP, "dns_ptr": _DNS_PTR},
        ("primary_ip_id", "ip", "dns_ptr"),
        destructive=True,
    ),
    _cap(
        "change_primary_ip_protection",
        "Turn delete protection on or off for a primary IP.",
        {"primary_ip_id": _PRIMARY_IP_ID, "delete": _DELETE_PROTECTION},
        ("primary_ip_id", "delete"),
        destructive=True,
    ),
    _action_list_cap(
        "list_primary_ip_actions",
        "List actions for one primary IP or for all primary IPs.",
        "primary_ip_id",
        _PRIMARY_IP_ID,
    ),
    # ---- placement groups ------------------------------------------------
    _cap(
        "list_placement_groups",
        "List placement groups with their spread type and member server ids.",
        {
            "name": _NAME_FILTER,
            "label_selector": _LABEL_SELECTOR,
            "type": {
                "type": "string",
                "enum": ["spread"],
                "description": "Filter by placement group type.",
            },
            "sort": _SORT,
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    ),
    _cap(
        "get_placement_group",
        "Fetch one placement group with its servers.",
        {"placement_group_id": _PLACEMENT_GROUP_REF},
        ("placement_group_id",),
    ),
    _cap(
        "create_placement_group",
        "Create a spread placement group to keep servers on separate hosts.",
        {
            "name": {"type": "string", "description": "Name for the placement group."},
            "type": {
                "type": "string",
                "enum": ["spread"],
                "default": "spread",
                "description": "Placement strategy.",
            },
            "labels": _LABELS,
        },
        ("name",),
        destructive=True,
    ),
    _cap(
        "update_placement_group",
        "Rename a placement group or replace its labels.",
        {
            "placement_group_id": _PLACEMENT_GROUP_REF,
            "name": _RENAME_LABELS,
            "labels": _REPLACE_LABELS,
        },
        ("placement_group_id",),
        destructive=True,
    ),
    _cap(
        "delete_placement_group",
        "Permanently delete a placement group; completes at once with no action to poll.",
        {"placement_group_id": _PLACEMENT_GROUP_REF},
        ("placement_group_id",),
        destructive=True,
    ),
]

_LOAD_BALANCER_ID = {
    "type": "integer",
    "description": "Load balancer id from list_load_balancers.",
    "x-enum-from": "hetzner.list_load_balancers",
    "x-enum-value-path": "$.load_balancers[*].id",
    "x-enum-label-path": "$.load_balancers[*].name",
}
_LOAD_BALANCER_TYPE_ID = {
    "type": "integer",
    "description": "Load balancer type id from list_load_balancer_types.",
    "x-enum-from": "hetzner.list_load_balancer_types",
    "x-enum-value-path": "$.load_balancer_types[*].id",
    "x-enum-label-path": "$.load_balancer_types[*].name",
}
_LOAD_BALANCER_TYPE_NAME = {
    "type": "string",
    "description": "Load balancer type name from list_load_balancer_types, e.g. lb21.",
    "x-enum-from": "hetzner.list_load_balancer_types",
    "x-enum-value-path": "$.load_balancer_types[*].name",
    "x-enum-label-path": "$.load_balancer_types[*].description",
}
_CERTIFICATE_ID = {
    "type": "integer",
    "description": "Certificate id from list_certificates.",
    "x-enum-from": "hetzner.list_certificates",
    "x-enum-value-path": "$.certificates[*].id",
    "x-enum-label-path": "$.certificates[*].name",
}
_LB_PROTOCOL = {
    "type": "string",
    "enum": ["tcp", "http", "https"],
    "description": "Protocol the service listens on.",
}
_LB_LISTEN_PORT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 65535,
    "description": "Port the load balancer listens on; identifies the service.",
}
_LB_DESTINATION_PORT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 65535,
    "description": "Port traffic is forwarded to on the targets.",
}
_LB_PROXYPROTOCOL = {
    "type": "boolean",
    "description": "Send the PROXY protocol header to targets.",
}
_LB_HEALTH_CHECK = {
    "type": "object",
    "description": "Health check: protocol, port, interval, timeout, retries, optional http block.",
    "properties": {
        "protocol": {"type": "string", "enum": ["tcp", "http"]},
        "port": {"type": "integer"},
        "interval": {"type": "integer"},
        "timeout": {"type": "integer"},
        "retries": {"type": "integer"},
        "http": {"type": "object"},
    },
}
_LB_HTTP = {
    "type": "object",
    "description": "HTTP options: certificates, redirect_http, sticky_sessions, cookie settings.",
    "properties": {
        "certificates": {"type": "array", "items": {"type": "integer"}},
        "redirect_http": {"type": "boolean"},
        "sticky_sessions": {"type": "boolean"},
        "cookie_name": {"type": "string"},
        "cookie_lifetime": {"type": "integer"},
    },
}
_LB_TARGET_TYPE = {
    "type": "string",
    "enum": ["server", "label_selector", "ip"],
    "description": "Kind of target; set the matching server, label_selector, or ip field.",
}
_LB_TARGET_SERVER = {
    "type": "object",
    "description": "Server target as {id}, with the id from list_servers.",
    "properties": {"id": {"type": "integer"}},
}
_LB_TARGET_SELECTOR = {
    "type": "object",
    "description": "Label selector target as {selector}, e.g. {selector: role=web}.",
    "properties": {"selector": {"type": "string"}},
}
_LB_TARGET_IP = {
    "type": "object",
    "description": "IP target as {ip}; must be a Hetzner dedicated server IP.",
    "properties": {"ip": {"type": "string"}},
}

# ---- load balancers (extended) ---------------------------------------------
CAPABILITIES += [
    _cap(
        "get_load_balancer",
        "Fetch one load balancer with its services and targets.",
        {"load_balancer_id": _LOAD_BALANCER_ID},
        ("load_balancer_id",),
    ),
    _cap(
        "update_load_balancer",
        "Rename a load balancer or replace its labels.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "name": _RENAME_LABELS,
            "labels": _REPLACE_LABELS,
        },
        ("load_balancer_id",),
        destructive=True,
    ),
    _cap(
        "delete_load_balancer",
        "Permanently delete a load balancer.",
        {"load_balancer_id": _LOAD_BALANCER_ID},
        ("load_balancer_id",),
        destructive=True,
    ),
    _cap(
        "add_load_balancer_service",
        "Add a listener service to a load balancer.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "protocol": _LB_PROTOCOL,
            "listen_port": _LB_LISTEN_PORT,
            "destination_port": _LB_DESTINATION_PORT,
            "proxyprotocol": _LB_PROXYPROTOCOL,
            "health_check": _LB_HEALTH_CHECK,
            "http": _LB_HTTP,
        },
        ("load_balancer_id", "protocol"),
        destructive=True,
    ),
    _cap(
        "update_load_balancer_service",
        "Change a listener service of a load balancer.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "listen_port": _LB_LISTEN_PORT,
            "protocol": _LB_PROTOCOL,
            "destination_port": _LB_DESTINATION_PORT,
            "proxyprotocol": _LB_PROXYPROTOCOL,
            "health_check": _LB_HEALTH_CHECK,
            "http": _LB_HTTP,
        },
        ("load_balancer_id", "listen_port"),
        destructive=True,
    ),
    _cap(
        "delete_load_balancer_service",
        "Remove a listener service from a load balancer.",
        {"load_balancer_id": _LOAD_BALANCER_ID, "listen_port": _LB_LISTEN_PORT},
        ("load_balancer_id", "listen_port"),
        destructive=True,
    ),
    _cap(
        "add_load_balancer_target",
        "Add a server, label selector, or IP target to a load balancer.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "type": _LB_TARGET_TYPE,
            "server": _LB_TARGET_SERVER,
            "label_selector": _LB_TARGET_SELECTOR,
            "ip": _LB_TARGET_IP,
            "use_private_ip": {
                "type": "boolean",
                "description": "Reach the target over its private network IP.",
            },
        },
        ("load_balancer_id", "type"),
        destructive=True,
    ),
    _cap(
        "remove_load_balancer_target",
        "Stop routing traffic to a server, label selector or IP target; returns the action.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "type": _LB_TARGET_TYPE,
            "server": _LB_TARGET_SERVER,
            "label_selector": _LB_TARGET_SELECTOR,
            "ip": _LB_TARGET_IP,
        },
        ("load_balancer_id", "type"),
        destructive=True,
    ),
    _cap(
        "attach_load_balancer_to_network",
        "Give the load balancer a private IP on the network so it can reach private targets.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "network": _NETWORK_REF,
            "ip": {
                "type": "string",
                "description": "Private IP to use; omit to pick one automatically.",
            },
            "ip_range": {
                "type": "string",
                "description": "Subnet CIDR of the network to pick the IP from.",
            },
        },
        ("load_balancer_id", "network"),
        destructive=True,
    ),
    _cap(
        "detach_load_balancer_from_network",
        "Remove the load balancer's private IP on the network; returns the action to poll.",
        {"load_balancer_id": _LOAD_BALANCER_ID, "network": _NETWORK_REF},
        ("load_balancer_id", "network"),
        destructive=True,
    ),
    _cap(
        "change_load_balancer_algorithm",
        "Change the balancing algorithm of a load balancer.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "type": {
                "type": "string",
                "enum": ["round_robin", "least_connections"],
                "description": "Balancing algorithm.",
            },
        },
        ("load_balancer_id", "type"),
        destructive=True,
    ),
    _cap(
        "change_load_balancer_dns_ptr",
        "Set the reverse DNS entry for a public IP of a load balancer.",
        {"load_balancer_id": _LOAD_BALANCER_ID, "ip": _DNS_PTR_IP, "dns_ptr": _DNS_PTR},
        ("load_balancer_id", "ip", "dns_ptr"),
        destructive=True,
    ),
    _cap(
        "change_load_balancer_protection",
        "Turn delete protection on or off for a load balancer.",
        {"load_balancer_id": _LOAD_BALANCER_ID, "delete": _DELETE_PROTECTION},
        ("load_balancer_id", "delete"),
        destructive=True,
    ),
    _cap(
        "change_load_balancer_type",
        "Upgrade or downgrade a load balancer to another type.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "load_balancer_type": _LOAD_BALANCER_TYPE_NAME,
        },
        ("load_balancer_id", "load_balancer_type"),
        destructive=True,
    ),
    _cap(
        "enable_load_balancer_public_interface",
        "Turn on the public interface of a load balancer.",
        {"load_balancer_id": _LOAD_BALANCER_ID},
        ("load_balancer_id",),
        destructive=True,
    ),
    _cap(
        "disable_load_balancer_public_interface",
        "Turn off the public interface so the load balancer is reachable only privately.",
        {"load_balancer_id": _LOAD_BALANCER_ID},
        ("load_balancer_id",),
        destructive=True,
    ),
    _cap(
        "get_load_balancer_metrics",
        "Fetch connection, request, or bandwidth metrics for a load balancer.",
        {
            "load_balancer_id": _LOAD_BALANCER_ID,
            "type": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "open_connections",
                        "connections_per_second",
                        "requests_per_second",
                        "bandwidth",
                    ],
                },
                "description": "Metric families to return.",
            },
            "start": _METRICS_START,
            "end": _METRICS_END,
            "step": _METRICS_STEP,
        },
        ("load_balancer_id", "type", "start", "end"),
    ),
    _action_list_cap(
        "list_load_balancer_actions",
        "List actions for one load balancer or for all load balancers.",
        "load_balancer_id",
        _LOAD_BALANCER_ID,
    ),
    _cap(
        "list_load_balancer_types",
        "List available load balancer types with prices.",
        {
            "name": {
                "type": "string",
                "description": "Filter by type name, e.g. lb11.",
            },
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    ),
    _cap(
        "get_load_balancer_type",
        "Fetch one load balancer type by id.",
        {"load_balancer_type_id": _LOAD_BALANCER_TYPE_ID},
        ("load_balancer_type_id",),
    ),
    # ---- certificates ----------------------------------------------------
    _cap(
        "list_certificates",
        "List TLS certificates used by load balancers.",
        {
            "name": _NAME_FILTER,
            "label_selector": _LABEL_SELECTOR,
            "type": {
                "type": "string",
                "enum": ["uploaded", "managed"],
                "description": "Filter by certificate type.",
            },
            "sort": _SORT,
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    ),
    _cap(
        "get_certificate",
        "Fetch one certificate by id.",
        {"certificate_id": _CERTIFICATE_ID},
        ("certificate_id",),
    ),
    _cap(
        "create_certificate",
        "Upload a TLS certificate or request a managed Let's Encrypt certificate.",
        {
            "name": {"type": "string", "description": "Name for the certificate."},
            "type": {
                "type": "string",
                "enum": ["uploaded", "managed"],
                "default": "uploaded",
                "description": "uploaded needs certificate and private_key; managed needs domains.",
            },
            "certificate": {
                "type": "string",
                "description": "PEM certificate chain, leaf first; for uploaded certificates.",
            },
            "private_key": {
                "type": "string",
                "description": "PEM private key for the certificate; for uploaded certificates.",
            },
            "domain_names": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Domains for a managed certificate; their DNS must use Hetzner.",
            },
            "labels": _LABELS,
        },
        ("name",),
        destructive=True,
    ),
    _cap(
        "update_certificate",
        "Rename a certificate or replace its labels.",
        {
            "certificate_id": _CERTIFICATE_ID,
            "name": _RENAME_LABELS,
            "labels": _REPLACE_LABELS,
        },
        ("certificate_id",),
        destructive=True,
    ),
    _cap(
        "delete_certificate",
        "Permanently delete a TLS certificate; completes at once with no action to poll.",
        {"certificate_id": _CERTIFICATE_ID},
        ("certificate_id",),
        destructive=True,
    ),
    _cap(
        "retry_certificate",
        "Retry issuing a managed certificate after a failed attempt.",
        {"certificate_id": _CERTIFICATE_ID},
        ("certificate_id",),
        destructive=True,
    ),
    _action_list_cap(
        "list_certificate_actions",
        "List actions for one certificate or for all certificates.",
        "certificate_id",
        _CERTIFICATE_ID,
    ),
]

_ZONE_ID = {
    "type": "integer",
    "description": "DNS zone id from list_zones.",
    "x-enum-from": "hetzner.list_zones",
    "x-enum-value-path": "$.zones[*].id",
    "x-enum-label-path": "$.zones[*].name",
}
_RR_TYPES = [
    "A",
    "AAAA",
    "CAA",
    "CNAME",
    "DS",
    "HINFO",
    "HTTPS",
    "MX",
    "NS",
    "PTR",
    "RP",
    "SOA",
    "SRV",
    "SVCB",
    "TLSA",
    "TXT",
]
_RR_NAME = {
    "type": "string",
    "description": "Record name relative to the zone from list_zone_rrsets; @ for the apex.",
}
_RR_TYPE = {"type": "string", "enum": _RR_TYPES, "description": "Record type."}
_TTL = {
    "type": ["integer", "null"],
    "minimum": 60,
    "description": "TTL in seconds; null falls back to the zone default.",
}
_RECORDS = {
    "type": "array",
    "description": "Records as {value, comment}; TXT values must be quoted.",
    "items": {
        "type": "object",
        "required": ["value"],
        "properties": {"value": {"type": "string"}, "comment": {"type": "string"}},
    },
}
_PRIMARY_NAMESERVERS = {
    "type": "array",
    "description": "Primary nameservers for a secondary zone as {address, port, tsig_*}.",
    "items": {
        "type": "object",
        "required": ["address"],
        "properties": {
            "address": {"type": "string"},
            "port": {"type": "integer"},
            "tsig_algorithm": {
                "type": "string",
                "enum": ["hmac-md5", "hmac-sha1", "hmac-sha256"],
            },
            "tsig_key": {"type": "string"},
        },
    },
}
_RRSET_PATH = {"zone_id": _ZONE_ID, "rr_name": _RR_NAME, "rr_type": _RR_TYPE}
_RRSET_REQUIRED = ("zone_id", "rr_name", "rr_type")

# ---- dns zones -------------------------------------------------------------
CAPABILITIES += [
    _cap(
        "list_zones",
        "List DNS zones in the project.",
        {
            "name": {"type": "string", "description": "Filter by exact zone name."},
            "mode": {
                "type": "string",
                "enum": ["primary", "secondary"],
                "description": "Filter by zone mode.",
            },
            "label_selector": _LABEL_SELECTOR,
            "sort": _SORT,
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    ),
    _cap(
        "get_zone",
        "Fetch one DNS zone. TSIG keys are not returned.",
        {"zone_id": _ZONE_ID},
        ("zone_id",),
    ),
    _cap(
        "create_zone",
        "Create a primary or secondary DNS zone.",
        {
            "name": {
                "type": "string",
                "description": "Domain name of the zone, e.g. example.com.",
            },
            "mode": {
                "type": "string",
                "enum": ["primary", "secondary"],
                "default": "primary",
                "description": "primary is managed here; secondary pulls from primary_nameservers.",
            },
            "ttl": {
                "type": "integer",
                "minimum": 60,
                "description": "Default TTL in seconds for records in the zone.",
            },
            "labels": _LABELS,
            "primary_nameservers": _PRIMARY_NAMESERVERS,
            "rrsets": {
                "type": "array",
                "description": "Initial RRSets as {name, type, ttl, records}; primary zones only.",
                "items": {"type": "object"},
            },
            "zonefile": {
                "type": "string",
                "description": "BIND zone file to import; primary zones only, not with rrsets.",
            },
        },
        ("name",),
        destructive=True,
    ),
    _cap(
        "update_zone",
        "Replace the labels of a DNS zone.",
        {"zone_id": _ZONE_ID, "labels": _REPLACE_LABELS},
        ("zone_id",),
        destructive=True,
    ),
    _cap(
        "delete_zone",
        "Delete a DNS zone and all its records.",
        {"zone_id": _ZONE_ID},
        ("zone_id",),
        destructive=True,
    ),
    _cap(
        "export_zone_file",
        "Export a DNS zone as a BIND zone file.",
        {"zone_id": _ZONE_ID},
        ("zone_id",),
    ),
    _cap(
        "import_zone_file",
        "Replace all records of a primary zone from a BIND zone file.",
        {
            "zone_id": _ZONE_ID,
            "zonefile": {"type": "string", "description": "BIND zone file contents."},
        },
        ("zone_id", "zonefile"),
        destructive=True,
    ),
    _cap(
        "change_zone_primary_nameservers",
        "Replace the primary nameservers of a secondary zone.",
        {"zone_id": _ZONE_ID, "primary_nameservers": _PRIMARY_NAMESERVERS},
        ("zone_id", "primary_nameservers"),
        destructive=True,
    ),
    _cap(
        "change_zone_protection",
        "Turn delete protection on or off for a DNS zone.",
        {"zone_id": _ZONE_ID, "delete": _DELETE_PROTECTION},
        ("zone_id", "delete"),
        destructive=True,
    ),
    _cap(
        "change_zone_ttl",
        "Change the default TTL of a DNS zone.",
        {
            "zone_id": _ZONE_ID,
            "ttl": {
                "type": "integer",
                "minimum": 60,
                "description": "New default TTL in seconds.",
            },
        },
        ("zone_id", "ttl"),
        destructive=True,
    ),
    _action_list_cap(
        "list_zone_actions",
        "List actions for one DNS zone or for all zones.",
        "zone_id",
        _ZONE_ID,
    ),
    # ---- dns rrsets ------------------------------------------------------
    _cap(
        "list_zone_rrsets",
        "List record sets in a DNS zone.",
        {
            "zone_id": _ZONE_ID,
            "name": {
                "type": "string",
                "description": "Filter by record name, e.g. www.",
            },
            "type": {
                "type": "array",
                "items": {"type": "string", "enum": _RR_TYPES},
                "description": "Filter by one or more record types.",
            },
            "label_selector": _LABEL_SELECTOR,
            "sort": _SORT,
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
        ("zone_id",),
    ),
    _cap(
        "get_zone_rrset",
        "Fetch one record set by name and type.",
        _RRSET_PATH,
        _RRSET_REQUIRED,
    ),
    _cap(
        "create_zone_rrset",
        "Create a record set in a primary DNS zone.",
        {
            "zone_id": _ZONE_ID,
            "name": {
                "type": "string",
                "description": "Record name relative to the zone; @ for the apex.",
            },
            "type": _RR_TYPE,
            "ttl": _TTL,
            "records": _RECORDS,
            "labels": _LABELS,
        },
        ("zone_id", "name", "type", "records"),
        destructive=True,
    ),
    _cap(
        "update_zone_rrset",
        "Replace the labels of a record set.",
        {**_RRSET_PATH, "labels": _REPLACE_LABELS},
        _RRSET_REQUIRED,
        destructive=True,
    ),
    _cap(
        "delete_zone_rrset",
        "Delete a record set and all its records.",
        _RRSET_PATH,
        _RRSET_REQUIRED,
        destructive=True,
    ),
    _cap(
        "change_zone_rrset_protection",
        "Turn change protection on or off for a record set.",
        {
            **_RRSET_PATH,
            "change": {
                "type": "boolean",
                "description": "Block edits and deletion of the record set while true.",
            },
        },
        (*_RRSET_REQUIRED, "change"),
        destructive=True,
    ),
    _cap(
        "change_zone_rrset_ttl",
        "Change the TTL of a record set.",
        {**_RRSET_PATH, "ttl": _TTL},
        (*_RRSET_REQUIRED, "ttl"),
        destructive=True,
    ),
    _cap(
        "set_zone_rrset_records",
        "Replace all records of a record set.",
        {**_RRSET_PATH, "records": _RECORDS},
        (*_RRSET_REQUIRED, "records"),
        destructive=True,
    ),
    _cap(
        "add_zone_rrset_records",
        "Add records to a record set, creating it if needed.",
        {**_RRSET_PATH, "records": _RECORDS, "ttl": _TTL},
        (*_RRSET_REQUIRED, "records"),
        destructive=True,
    ),
    _cap(
        "remove_zone_rrset_records",
        "Remove records from a record set; an emptied set is deleted.",
        {**_RRSET_PATH, "records": _RECORDS},
        (*_RRSET_REQUIRED, "records"),
        destructive=True,
    ),
    _cap(
        "update_zone_rrset_records",
        "Update the comments of existing records, matched by value.",
        {**_RRSET_PATH, "records": _RECORDS},
        (*_RRSET_REQUIRED, "records"),
        destructive=True,
    ),
]

_STORAGE_BOX_ID = {
    "type": "integer",
    "description": "Storage Box id from list_storage_boxes.",
    "x-enum-from": "hetzner.list_storage_boxes",
    "x-enum-value-path": "$.storage_boxes[*].id",
    "x-enum-label-path": "$.storage_boxes[*].name",
}
_STORAGE_BOX_TYPE_ID = {
    "type": "integer",
    "description": "Storage Box type id from list_storage_box_types.",
    "x-enum-from": "hetzner.list_storage_box_types",
    "x-enum-value-path": "$.storage_box_types[*].id",
    "x-enum-label-path": "$.storage_box_types[*].name",
}
_STORAGE_BOX_TYPE_NAME = {
    "type": "string",
    "description": "Storage Box type name from list_storage_box_types, e.g. bx11.",
    "x-enum-from": "hetzner.list_storage_box_types",
    "x-enum-value-path": "$.storage_box_types[*].name",
    "x-enum-label-path": "$.storage_box_types[*].description",
}
_SUBACCOUNT_ID = {
    "type": "integer",
    "description": "Subaccount id from list_storage_box_subaccounts.",
}
_SNAPSHOT_ID = {
    "type": "integer",
    "description": "Snapshot id from list_storage_box_snapshots.",
}
_STORAGE_PASSWORD = {
    "type": "string",
    "description": "New password; 12 to 128 chars with upper, lower, digit, and special char.",
}
_ACCESS_FLAGS = {
    "reachable_externally": {
        "type": "boolean",
        "description": "Allow access from outside the Hetzner network.",
    },
    "samba_enabled": {"type": "boolean", "description": "Enable Samba/CIFS access."},
    "ssh_enabled": {
        "type": "boolean",
        "description": "Enable SSH, SFTP, and SCP access.",
    },
    "webdav_enabled": {"type": "boolean", "description": "Enable WebDAV access."},
}
_STORAGE_SORT = {
    "type": "string",
    "enum": ["id", "id:asc", "id:desc", "created", "created:asc", "created:desc"],
    "description": "Sort field and direction.",
}
_HOME_DIRECTORY = {
    "type": "string",
    "description": "Directory the subaccount is locked to, relative to the box root.",
}

# ---- storage boxes ---------------------------------------------------------
CAPABILITIES += [
    _cap(
        "list_storage_boxes",
        "List Storage Boxes with their type, location, status and access settings.",
        {
            "name": _NAME_FILTER,
            "label_selector": _LABEL_SELECTOR,
            "sort": _SORT,
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    ),
    _cap(
        "get_storage_box",
        "Fetch one Storage Box with its access settings and usage.",
        {"storage_box_id": _STORAGE_BOX_ID},
        ("storage_box_id",),
    ),
    _cap(
        "create_storage_box",
        "Order a new Storage Box. This starts billing.",
        {
            "name": {"type": "string", "description": "Name for the Storage Box."},
            "storage_box_type": _STORAGE_BOX_TYPE_NAME,
            "location": {
                **_LOCATION,
                "description": "Location name from list_locations, e.g. fsn1.",
            },
            "password": _STORAGE_PASSWORD,
            "ssh_keys": {
                "type": "array",
                "items": {"type": "string"},
                "description": "OpenSSH public keys to allow, e.g. ssh-ed25519 AAAA...",
            },
            "access_settings": {
                "type": "object",
                "description": "Initial access flags plus zfs_enabled to expose snapshots.",
                "properties": {
                    **_ACCESS_FLAGS,
                    "zfs_enabled": {"type": "boolean"},
                },
            },
            "labels": _LABELS,
        },
        ("name", "storage_box_type", "location", "password"),
        destructive=True,
    ),
    _cap(
        "update_storage_box",
        "Rename a Storage Box or replace its labels.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "name": _RENAME_LABELS,
            "labels": _REPLACE_LABELS,
        },
        ("storage_box_id",),
        destructive=True,
    ),
    _cap(
        "delete_storage_box",
        "Cancel and delete a Storage Box with all its data.",
        {"storage_box_id": _STORAGE_BOX_ID},
        ("storage_box_id",),
        destructive=True,
    ),
    _cap(
        "list_storage_box_folders",
        "List folders inside a Storage Box directory.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "path": {
                "type": "string",
                "description": "Directory relative to the box root; omit for the root.",
            },
        },
        ("storage_box_id",),
    ),
    _action_list_cap(
        "list_storage_box_actions",
        "List actions for one Storage Box or for all of them.",
        "storage_box_id",
        _STORAGE_BOX_ID,
    ),
    _cap(
        "get_storage_box_action",
        "Poll a single Storage Box action by id.",
        {
            "action_id": {
                "type": "integer",
                "description": "Action id returned by a Storage Box call.",
            }
        },
        ("action_id",),
    ),
    _cap(
        "change_storage_box_protection",
        "Turn delete protection on or off for a Storage Box.",
        {"storage_box_id": _STORAGE_BOX_ID, "delete": _DELETE_PROTECTION},
        ("storage_box_id", "delete"),
        destructive=True,
    ),
    _cap(
        "change_storage_box_type",
        "Upgrade or downgrade a Storage Box to another type.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "storage_box_type": _STORAGE_BOX_TYPE_NAME,
        },
        ("storage_box_id", "storage_box_type"),
        destructive=True,
    ),
    _cap(
        "reset_storage_box_password",
        "Set a new password for the main Storage Box account.",
        {"storage_box_id": _STORAGE_BOX_ID, "password": _STORAGE_PASSWORD},
        ("storage_box_id", "password"),
        destructive=True,
    ),
    _cap(
        "update_storage_box_access_settings",
        "Change which protocols can reach a Storage Box.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            **_ACCESS_FLAGS,
            "zfs_enabled": {
                "type": "boolean",
                "description": "Show the .zfs snapshot directory in the box root.",
            },
        },
        ("storage_box_id",),
        destructive=True,
    ),
    _cap(
        "rollback_storage_box_snapshot",
        "Restore a Storage Box to a snapshot. Newer data is lost.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "snapshot": {
                "type": "string",
                "description": "Snapshot id or name from list_storage_box_snapshots.",
            },
        },
        ("storage_box_id", "snapshot"),
        destructive=True,
    ),
    _cap(
        "enable_storage_box_snapshot_plan",
        "Schedule automatic snapshots for a Storage Box (times in UTC).",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "max_snapshots": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of automatic snapshots to keep.",
            },
            "minute": {
                "type": "integer",
                "minimum": 0,
                "maximum": 59,
                "description": "Minute of the hour to take the snapshot.",
            },
            "hour": {
                "type": "integer",
                "minimum": 0,
                "maximum": 23,
                "description": "Hour of the day to take the snapshot.",
            },
            "day_of_week": {
                "type": ["integer", "null"],
                "minimum": 1,
                "maximum": 7,
                "description": "Day of week, 1 is Monday; null means every day.",
            },
            "day_of_month": {
                "type": ["integer", "null"],
                "minimum": 1,
                "maximum": 31,
                "description": "Day of month; null means every day.",
            },
        },
        ("storage_box_id", "max_snapshots", "minute", "hour"),
        destructive=True,
    ),
    _cap(
        "disable_storage_box_snapshot_plan",
        "Stop automatic snapshots for a Storage Box.",
        {"storage_box_id": _STORAGE_BOX_ID},
        ("storage_box_id",),
        destructive=True,
    ),
    # ---- storage box subaccounts -----------------------------------------
    _cap(
        "list_storage_box_subaccounts",
        "List a Storage Box's subaccounts with their username, home directory and access flags.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "name": _NAME_FILTER,
            "username": {
                "type": "string",
                "description": "Filter by subaccount username.",
            },
            "label_selector": _LABEL_SELECTOR,
            "sort": _STORAGE_SORT,
        },
        ("storage_box_id",),
    ),
    _cap(
        "get_storage_box_subaccount",
        "Fetch one Storage Box subaccount.",
        {"storage_box_id": _STORAGE_BOX_ID, "subaccount_id": _SUBACCOUNT_ID},
        ("storage_box_id", "subaccount_id"),
    ),
    _cap(
        "create_storage_box_subaccount",
        "Create a subaccount locked to one directory of a Storage Box.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "home_directory": _HOME_DIRECTORY,
            "password": _STORAGE_PASSWORD,
            "name": {"type": "string", "description": "Name for the subaccount."},
            "description": {
                "type": "string",
                "description": "Free-form note about the subaccount.",
            },
            "access_settings": {
                "type": "object",
                "description": "Initial access flags plus readonly.",
                "properties": {**_ACCESS_FLAGS, "readonly": {"type": "boolean"}},
            },
            "labels": _LABELS,
        },
        ("storage_box_id", "home_directory", "password"),
        destructive=True,
    ),
    _cap(
        "update_storage_box_subaccount",
        "Change the name, description, or labels of a subaccount.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "subaccount_id": _SUBACCOUNT_ID,
            "name": _RENAME_LABELS,
            "description": {"type": "string", "description": "New free-form note."},
            "labels": _REPLACE_LABELS,
        },
        ("storage_box_id", "subaccount_id"),
        destructive=True,
    ),
    _cap(
        "delete_storage_box_subaccount",
        "Delete a Storage Box subaccount. Its files are kept.",
        {"storage_box_id": _STORAGE_BOX_ID, "subaccount_id": _SUBACCOUNT_ID},
        ("storage_box_id", "subaccount_id"),
        destructive=True,
    ),
    _cap(
        "change_storage_box_subaccount_home_directory",
        "Move a subaccount to another home directory.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "subaccount_id": _SUBACCOUNT_ID,
            "home_directory": _HOME_DIRECTORY,
        },
        ("storage_box_id", "subaccount_id", "home_directory"),
        destructive=True,
    ),
    _cap(
        "reset_storage_box_subaccount_password",
        "Set a new password for a Storage Box subaccount.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "subaccount_id": _SUBACCOUNT_ID,
            "password": _STORAGE_PASSWORD,
        },
        ("storage_box_id", "subaccount_id", "password"),
        destructive=True,
    ),
    _cap(
        "update_storage_box_subaccount_access_settings",
        "Change which protocols a subaccount can use, or make it read-only.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "subaccount_id": _SUBACCOUNT_ID,
            **_ACCESS_FLAGS,
            "readonly": {
                "type": "boolean",
                "description": "Allow only reads for the subaccount.",
            },
        },
        ("storage_box_id", "subaccount_id"),
        destructive=True,
    ),
    # ---- storage box snapshots -------------------------------------------
    _cap(
        "list_storage_box_snapshots",
        "List manual and snapshot plan snapshots of a Storage Box with their size and creation time.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "name": _NAME_FILTER,
            "is_automatic": {
                "type": "boolean",
                "description": "Filter to automatic or manual snapshots.",
            },
            "label_selector": _LABEL_SELECTOR,
            "sort": _sort("id", "name", "created"),
        },
        ("storage_box_id",),
    ),
    _cap(
        "get_storage_box_snapshot",
        "Fetch one Storage Box snapshot.",
        {"storage_box_id": _STORAGE_BOX_ID, "snapshot_id": _SNAPSHOT_ID},
        ("storage_box_id", "snapshot_id"),
    ),
    _cap(
        "create_storage_box_snapshot",
        "Take a manual snapshot of a Storage Box.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "description": {
                "type": "string",
                "description": "Description shown for the snapshot.",
            },
            "labels": _LABELS,
        },
        ("storage_box_id",),
        destructive=True,
    ),
    _cap(
        "update_storage_box_snapshot",
        "Change the description or labels of a Storage Box snapshot.",
        {
            "storage_box_id": _STORAGE_BOX_ID,
            "snapshot_id": _SNAPSHOT_ID,
            "description": {"type": "string", "description": "New description."},
            "labels": _REPLACE_LABELS,
        },
        ("storage_box_id", "snapshot_id"),
        destructive=True,
    ),
    _cap(
        "delete_storage_box_snapshot",
        "Permanently delete a Storage Box snapshot; returns the async action.",
        {"storage_box_id": _STORAGE_BOX_ID, "snapshot_id": _SNAPSHOT_ID},
        ("storage_box_id", "snapshot_id"),
        destructive=True,
    ),
    # ---- storage box types -----------------------------------------------
    _cap(
        "list_storage_box_types",
        "List Storage Box types with sizes and prices.",
        {
            "name": {
                "type": "string",
                "description": "Filter by type name, e.g. bx11.",
            },
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
    ),
    _cap(
        "get_storage_box_type",
        "Fetch one Storage Box type by id.",
        {"storage_box_type_id": _STORAGE_BOX_TYPE_ID},
        ("storage_box_type_id",),
    ),
]
