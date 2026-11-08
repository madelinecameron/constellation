"""Tailscale connector capability declarations.

Tailscale uses an API token (FlowAPIKey) — ``required_scopes`` /
``scope_options`` are left empty. Capability-level deny is the permissioning
lever. Tailnet is configured per-credential and embedded in the request URL
by the adapter, so it is NOT a per-call parameter.
"""

_DEVICE_ID_PROP = {
    "type": "string",
    "description": "Tailscale device id (numeric legacy id or string nodeId).",
    "x-enum-from": "tailscale.list_devices",
    "x-enum-value-path": "$.devices[*].id",
    "x-enum-label-path": "$.devices[*].name",
}


_KEY_ID_PROP = {
    "type": "string",
    "description": "Tailscale key id (API or auth key).",
    "x-enum-from": "tailscale.list_keys",
    "x-enum-value-path": "$.keys[*].id",
    "x-enum-label-path": "$.keys[*].description",
}


_FIELDS_PROP = {
    "type": "string",
    "enum": ["default", "all"],
    "default": "all",
    "description": "Projection breadth for device responses.",
}


_ATTRIBUTE_KEY_PROP = {
    "type": "string",
    "pattern": "^custom:[A-Za-z0-9_]+$",
    "maxLength": 128,
    "description": "Attribute name in the custom namespace, e.g. custom:compliant.",
}


_AUDIT_COMMENT_PROP = {
    "type": "string",
    "maxLength": 200,
    "description": "Optional reason recorded in the tailnet audit log.",
}


_USER_ID_PROP = {
    "type": "string",
    "description": "Tailscale user id from tailscale.list_users.",
    "x-enum-from": "tailscale.list_users",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].loginName",
}


_ROLE_PROP = {
    "type": "string",
    "enum": [
        "owner",
        "member",
        "admin",
        "it-admin",
        "network-admin",
        "billing-admin",
        "auditor",
    ],
    "description": "Tailnet user role.",
}


_INVITE_ROLE_PROP = {
    "type": "string",
    "enum": [
        "member",
        "admin",
        "it-admin",
        "network-admin",
        "billing-admin",
        "auditor",
    ],
    "default": "member",
    "description": "Role the invited user gets on joining. Owner cannot be invited.",
}


_USER_INVITE_ID_PROP = {
    "type": "string",
    "description": "User invite id from tailscale.list_user_invites.",
    "x-enum-from": "tailscale.list_user_invites",
    "x-enum-value-path": "$.invites[*].id",
    "x-enum-label-path": "$.invites[*].email",
}


_DEVICE_INVITE_ID_PROP = {
    "type": "string",
    "description": "Device invite id from tailscale.list_device_invites.",
}


_SPLIT_DNS_PROP = {
    "type": "object",
    "description": "Map of domain to nameserver IPs. A null value clears that domain.",
    "additionalProperties": {
        "type": ["array", "null"],
        "items": {"type": "string"},
    },
}


_RESOLVER_ITEM = {
    "type": "object",
    "properties": {
        "address": {
            "type": "string",
            "description": "IPv4 or IPv6 address of the resolver.",
        },
        "useWithExitNode": {
            "type": "boolean",
            "description": "Keep using this resolver while an exit node is active.",
        },
    },
    "required": ["address"],
}


_TRUST_SCOPES_PROP = {
    "type": "array",
    "minItems": 1,
    "items": {"type": "string"},
    "description": "Scopes to grant, e.g. devices:core or auth_keys. At least one is required.",
}


_TRUST_TAGS_PROP = {
    "type": "array",
    "items": {"type": "string", "pattern": "^tag:[a-z][a-z0-9-]*$"},
    "description": "Tags the credential owns. Required when scopes include devices:core or auth_keys.",
}


_KEY_DESCRIPTION_PROP = {
    "type": "string",
    "maxLength": 50,
    "description": "Short purpose label: up to 50 letters, digits, hyphens or spaces.",
}


_FEDERATED_PROPS = {
    "issuer": {
        "type": "string",
        "format": "uri",
        "description": "https:// issuer URL of the OIDC token, e.g. https://token.actions.githubusercontent.com.",
    },
    "subject": {
        "type": "string",
        "description": "Pattern matched against the token sub claim. * matches any characters.",
    },
    "audience": {
        "type": "string",
        "description": "Value matched against the token aud claim.",
    },
    "customClaimRules": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": "Map of claim name to pattern the claim must match.",
    },
}


_CONTACT_TYPE_PROP = {
    "type": "string",
    "enum": ["account", "support", "security"],
    "description": "Which tailnet contact to act on.",
}


_WEBHOOK_ID_PROP = {
    "type": "string",
    "description": "Webhook endpoint id from tailscale.list_webhooks.",
    "x-enum-from": "tailscale.list_webhooks",
    "x-enum-value-path": "$.webhooks[*].endpointId",
    "x-enum-label-path": "$.webhooks[*].endpointUrl",
}


_WEBHOOK_SUBSCRIPTIONS_PROP = {
    "type": "array",
    "minItems": 1,
    "description": "Events that trigger a POST to the endpoint.",
    "items": {
        "type": "string",
        "enum": [
            "nodeCreated",
            "nodeNeedsApproval",
            "nodeApproved",
            "nodeKeyExpiringInOneDay",
            "nodeKeyExpired",
            "nodeDeleted",
            "nodeSigned",
            "nodeNeedsSignature",
            "policyUpdate",
            "userCreated",
            "userNeedsApproval",
            "userSuspended",
            "userRestored",
            "userDeleted",
            "userApproved",
            "userRoleUpdated",
            "subnetIPForwardingNotEnabled",
            "exitNodeIPForwardingNotEnabled",
        ],
    },
}


_POSTURE_INTEGRATION_ID_PROP = {
    "type": "string",
    "description": "Posture integration id from tailscale.list_posture_integrations.",
    "x-enum-from": "tailscale.list_posture_integrations",
    "x-enum-value-path": "$.integrations[*].id",
    "x-enum-label-path": "$.integrations[*].provider",
}


_POSTURE_PROPS = {
    "provider": {
        "type": "string",
        "enum": ["falcon", "intune", "jamfpro", "kandji", "kolide", "sentinelone"],
        "description": "Device posture provider to integrate with.",
    },
    "cloudId": {
        "type": "string",
        "description": "Which of the provider's clouds to use, as shown in the provider console.",
    },
    "clientId": {
        "type": "string",
        "description": "API client id issued by the provider.",
    },
    "tenantId": {
        "type": "string",
        "description": "Microsoft Intune directory (tenant) id. Leave empty for other providers.",
    },
    "clientSecret": {
        "type": "string",
        "description": "API secret or token issued by the provider. Never returned.",
    },
}


_SERVICE_NAME_PROP = {
    "type": "string",
    "pattern": "^svc:[a-z0-9-]+$",
    "description": "Service name such as svc:web, from tailscale.list_services.",
    "x-enum-from": "tailscale.list_services",
    "x-enum-value-path": "$.services[*].name",
    "x-enum-label-path": "$.services[*].name",
}


_LOG_TYPE_PROP = {
    "type": "string",
    "enum": ["configuration", "network"],
    "description": "Log stream: configuration audit logs or network flow logs.",
}


_LOG_WINDOW_PROPS = {
    "start": {
        "type": "string",
        "format": "date-time",
        "description": "Start of the time window, RFC 3339, e.g. 2026-10-01T00:00:00Z.",
    },
    "end": {
        "type": "string",
        "format": "date-time",
        "description": "End of the time window, RFC 3339.",
    },
}


_OAUTH_APP_ID_PROP = {
    "type": "string",
    "description": "OAuth app id from tailscale.list_oauth_apps.",
    "x-enum-from": "tailscale.list_oauth_apps",
    "x-enum-value-path": "$.oauthApps[*].id",
    "x-enum-label-path": "$.oauthApps[*].name",
}


_OAUTH_APP_PROPS = {
    "name": {
        "type": "string",
        "minLength": 3,
        "maxLength": 50,
        "pattern": "^[a-zA-Z0-9._-]+$",
        "description": "App name: 3 to 50 letters, digits, dots, dashes or underscores.",
    },
    "description": {
        "type": "string",
        "maxLength": 300,
        "description": "Optional description shown to users who authorize the app.",
    },
    "redirectURIs": {
        "type": "array",
        "minItems": 1,
        "items": {"type": "string", "format": "uri"},
        "description": "Allowed redirect URIs. https only, except localhost.",
    },
    "scopes": {
        "type": "array",
        "minItems": 1,
        "items": {"type": "string"},
        "description": "OAuth scopes the app may request, e.g. devices:core:read.",
    },
    "allowedNodeAttributes": {
        "type": "array",
        "items": {"type": "string", "pattern": "^custom:"},
        "description": "Custom posture attributes the app may set, e.g. custom:compliant.",
    },
}


_ORGANIZATION_PROP = {
    "type": "string",
    "default": "-",
    "description": "Organization id. Leave as - for the token's own organization.",
}


_TAG_ITEM = {"type": "string", "pattern": "^tag:[a-z][a-z0-9-]*$"}


CAPABILITIES = [
    # ---- Devices -----------------------------------------------------------
    {
        "capability_id": "tailscale.list_devices",
        "provider": "tailscale",
        "description": "List devices in the configured tailnet.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fields": _FIELDS_PROP,
                "filters": {
                    "type": "object",
                    "additionalProperties": {
                        "type": ["string", "boolean", "number", "array"],
                        "items": {"type": "string"},
                    },
                    "description": "Device field filters, e.g. {tags: [tag:prod, tag:db]}. A list must match all.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "tailscale.get_device",
        "provider": "tailscale",
        "description": "Fetch a single device by id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "fields": _FIELDS_PROP,
            },
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_device",
        "provider": "tailscale",
        "description": "Permanently delete a device from the tailnet. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
            },
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.expire_device_key",
        "provider": "tailscale",
        "description": "Force a device's node key to expire (user must re-authenticate).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
            },
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.authorize_device",
        "provider": "tailscale",
        "description": "Approve or revoke approval of a device (tailnets with device approval enabled).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "authorized": {"type": "boolean"},
            },
            "required": ["device_id", "authorized"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_device_tags",
        "provider": "tailscale",
        "description": "Replace the device's ACL tags.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "tags": {"type": "array", "items": _TAG_ITEM},
            },
            "required": ["device_id", "tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_device_name",
        "provider": "tailscale",
        "description": "Rename a device.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "name": {"type": "string"},
            },
            "required": ["device_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_device_routes",
        "provider": "tailscale",
        "description": "Inspect the subnet routes a device advertises and which are enabled.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _DEVICE_ID_PROP},
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_device_routes",
        "provider": "tailscale",
        "description": "Approve which advertised routes are enabled on a device.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "routes": {
                    "type": "array",
                    "items": {"type": "string", "description": "CIDR (IPv4 or IPv6)."},
                },
            },
            "required": ["device_id", "routes"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_device_key_expiry",
        "provider": "tailscale",
        "description": "Disable or re-enable node key expiry for a device.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "keyExpiryDisabled": {
                    "type": "boolean",
                    "description": "True stops the key expiring; false restores the original expiry.",
                },
            },
            "required": ["device_id", "keyExpiryDisabled"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_device_ip",
        "provider": "tailscale",
        "description": "Replace a device's Tailscale IPv4 address. Breaks existing connections to it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "ipv4": {
                    "type": "string",
                    "format": "ipv4",
                    "description": "New address from the 100.64.0.0/10 range or the tailnet IP pool.",
                },
            },
            "required": ["device_id", "ipv4"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_device_posture_attributes",
        "provider": "tailscale",
        "description": "Fetch all posture attributes and their expiries for a device.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _DEVICE_ID_PROP},
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_device_posture_attribute",
        "provider": "tailscale",
        "description": "Create or update one custom posture attribute on a device.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "attribute_key": _ATTRIBUTE_KEY_PROP,
                "value": {
                    "type": ["string", "number", "boolean"],
                    "description": "Attribute value. Strings are up to 50 letters, digits, _ or . characters.",
                },
                "expiry": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Optional RFC 3339 time after which Tailscale removes the attribute.",
                },
                "comment": _AUDIT_COMMENT_PROP,
            },
            "required": ["device_id", "attribute_key", "value"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_device_posture_attribute",
        "provider": "tailscale",
        "description": "Remove one custom posture attribute from a device.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "attribute_key": _ATTRIBUTE_KEY_PROP,
            },
            "required": ["device_id", "attribute_key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.batch_update_device_posture_attributes",
        "provider": "tailscale",
        "description": "Set or clear custom posture attributes on many devices at once (JSON merge patch).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "nodes": {
                    "type": "object",
                    "description": "Map of device id to {custom:key: {value, expiry} or null to delete}.",
                    "additionalProperties": {
                        "type": "object",
                        "additionalProperties": {
                            "type": ["object", "null"],
                            "properties": {
                                "value": {"type": ["string", "number", "boolean"]},
                                "expiry": {"type": "string", "format": "date-time"},
                            },
                            "required": ["value"],
                        },
                    },
                },
                "comment": _AUDIT_COMMENT_PROP,
            },
            "required": ["nodes"],
        },
        "required_scopes": [],
    },
    # ---- ACL / policy ------------------------------------------------------
    {
        "capability_id": "tailscale.get_acl",
        "provider": "tailscale",
        "description": "Fetch the tailnet ACL/policy. Returns the body plus the current ETag for optimistic locking.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "format": {
                    "type": "string",
                    "enum": ["json", "hujson"],
                    "default": "json",
                    "description": "Response encoding. hujson preserves comments.",
                },
                "details": {
                    "type": "boolean",
                    "default": False,
                    "description": "True returns the policy as HuJSON text plus lint warnings and errors.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_acl",
        "provider": "tailscale",
        "description": "Replace the tailnet ACL. Optimistic-locked via If-Match etag; concurrent edits without a matching etag are rejected by Tailscale.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy": {
                    "type": "string",
                    "description": "Full policy document (HuJSON or JSON).",
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "hujson"],
                    "default": "hujson",
                },
                "etag": {
                    "type": "string",
                    "description": "ETag from tailscale.get_acl. Required to prevent silently clobbering concurrent admin edits.",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.validate_acl",
        "provider": "tailscale",
        "description": "Lint a policy document without applying it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy": {"type": "string"},
                "format": {
                    "type": "string",
                    "enum": ["json", "hujson"],
                    "default": "hujson",
                },
            },
            "required": ["policy"],
        },
        "required_scopes": [],
    },
    # ---- Keys --------------------------------------------------------------
    {
        "capability_id": "tailscale.list_keys",
        "provider": "tailscale",
        "description": "List API and auth keys created in the tailnet (metadata only; secrets are not returned).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "all": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include keys owned by every user, not just the token's user. Admins only.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_key",
        "provider": "tailscale",
        "description": "Fetch a key's metadata. The secret value is not returned.",
        "parameter_schema": {
            "type": "object",
            "properties": {"key_id": _KEY_ID_PROP},
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_auth_key",
        "provider": "tailscale",
        "description": "Mint a tailnet auth key. The secret is shown once in this response; the backend audit log redacts it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {"type": "string"},
                "reusable": {"type": "boolean", "default": False},
                "ephemeral": {"type": "boolean", "default": False},
                "preauthorized": {"type": "boolean", "default": False},
                "tags": {"type": "array", "items": _TAG_ITEM},
                "expirySeconds": {
                    "type": "integer",
                    "minimum": 60,
                    "maximum": 7776000,
                    "default": 7776000,
                    "description": "1 minute to 90 days.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.revoke_key",
        "provider": "tailscale",
        "description": "Revoke an API or auth key by id. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": _KEY_ID_PROP,
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    # ---- Users -------------------------------------------------------------
    {
        "capability_id": "tailscale.list_users",
        "provider": "tailscale",
        "description": "List tailnet users (people), optionally filtered by membership type or role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["member", "shared", "all"],
                    "default": "member",
                    "description": "member for your own users, shared for users of shared devices, or all.",
                },
                "role": {
                    "type": "string",
                    "enum": [
                        "owner",
                        "admin",
                        "it-admin",
                        "network-admin",
                        "billing-admin",
                        "member",
                        "auditor",
                        "all",
                    ],
                    "default": "all",
                    "description": "Only return users with this role. Defaults to all roles.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_user",
        "provider": "tailscale",
        "description": "Fetch a tailnet user's role, status, login name and device count.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID_PROP},
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_user_role",
        "provider": "tailscale",
        "description": "Change a user's tailnet role. A token cannot change its own user's role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID_PROP, "role": _ROLE_PROP},
            "required": ["user_id", "role"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.approve_user",
        "provider": "tailscale",
        "description": "Approve a pending user (tailnets with user approval enabled).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID_PROP},
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.suspend_user",
        "provider": "tailscale",
        "description": "Suspend a user. Their devices lose tailnet access until restored.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID_PROP},
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.restore_user",
        "provider": "tailscale",
        "description": "Restore a suspended user's access.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID_PROP},
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_user",
        "provider": "tailscale",
        "description": "Permanently delete a user and their devices from the tailnet.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID_PROP},
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    # ---- DNS ---------------------------------------------------------------
    {
        "capability_id": "tailscale.get_dns_settings",
        "provider": "tailscale",
        "description": "Fetch DNS configuration for the tailnet (nameservers, MagicDNS, search paths).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_dns_nameservers",
        "provider": "tailscale",
        "description": "Replace global DNS nameservers for the tailnet.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dns": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "description": "IPv4 or IPv6 address.",
                    },
                },
            },
            "required": ["dns"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_dns_preferences",
        "provider": "tailscale",
        "description": "Toggle MagicDNS for the tailnet.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"magicDNS": {"type": "boolean"}},
            "required": ["magicDNS"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_dns_search_paths",
        "provider": "tailscale",
        "description": "Replace the tailnet DNS search domains.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "searchPaths": {
                    "type": "array",
                    "items": {"type": "string", "format": "hostname"},
                },
            },
            "required": ["searchPaths"],
        },
        "required_scopes": [],
    },
    # ---- User invites ------------------------------------------------------
    {
        "capability_id": "tailscale.list_user_invites",
        "provider": "tailscale",
        "description": "List open (not yet accepted) user invites. Invite links are omitted.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_user_invites",
        "provider": "tailscale",
        "description": "Invite users to the tailnet. Returns invite links; emails them when an address is set.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invites": {
                    "type": "array",
                    "minItems": 1,
                    "description": "One entry per invite to create.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "role": _INVITE_ROLE_PROP,
                            "email": {
                                "type": "string",
                                "format": "email",
                                "description": "Address to email the invite to. Omit to only get a link.",
                            },
                        },
                    },
                },
            },
            "required": ["invites"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_user_invite",
        "provider": "tailscale",
        "description": "Fetch one user invite. The invite link is omitted.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_invite_id": _USER_INVITE_ID_PROP},
            "required": ["user_invite_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_user_invite",
        "provider": "tailscale",
        "description": "Cancel a user invite so its link stops working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_invite_id": _USER_INVITE_ID_PROP},
            "required": ["user_invite_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.resend_user_invite",
        "provider": "tailscale",
        "description": "Email a user invite again. Only for invites created with an email. Limited to once a minute.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_invite_id": _USER_INVITE_ID_PROP},
            "required": ["user_invite_id"],
        },
        "required_scopes": [],
    },
    # ---- Device invites ----------------------------------------------------
    {
        "capability_id": "tailscale.list_device_invites",
        "provider": "tailscale",
        "description": "List share invites for a device. Invite links are omitted.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _DEVICE_ID_PROP},
            "required": ["device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_device_invites",
        "provider": "tailscale",
        "description": "Create invites to share a device with users outside the tailnet. Returns invite links.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _DEVICE_ID_PROP,
                "invites": {
                    "type": "array",
                    "minItems": 1,
                    "description": "One entry per invite to create.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "multiUse": {
                                "type": "boolean",
                                "default": False,
                                "description": "Whether the invite can be accepted more than once.",
                            },
                            "allowExitNode": {
                                "type": "boolean",
                                "default": False,
                                "description": "Whether recipients may use the device as an exit node.",
                            },
                            "email": {
                                "type": "string",
                                "format": "email",
                                "description": "Address to email the invite to. Omit to only get a link.",
                            },
                        },
                    },
                },
            },
            "required": ["device_id", "invites"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_device_invite",
        "provider": "tailscale",
        "description": "Fetch one device share invite. The invite link is omitted.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_invite_id": _DEVICE_INVITE_ID_PROP},
            "required": ["device_invite_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_device_invite",
        "provider": "tailscale",
        "description": "Cancel a device share invite.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_invite_id": _DEVICE_INVITE_ID_PROP},
            "required": ["device_invite_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.resend_device_invite",
        "provider": "tailscale",
        "description": "Email a device share invite again. Only for invites created with an email.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_invite_id": _DEVICE_INVITE_ID_PROP},
            "required": ["device_invite_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.accept_device_invite",
        "provider": "tailscale",
        "description": "Accept a device share invite as the token's user, adding the device to their tailnet.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invite": {
                    "type": "string",
                    "description": "Invite URL (https://login.tailscale.com/admin/invite/...) or its code.",
                },
            },
            "required": ["invite"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_split_dns",
        "provider": "tailscale",
        "description": "Fetch split DNS: the map of domains to the nameservers that resolve them.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_split_dns",
        "provider": "tailscale",
        "description": "Change split DNS for the listed domains only. Other domains are left as is.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"splitDNS": _SPLIT_DNS_PROP},
            "required": ["splitDNS"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_split_dns",
        "provider": "tailscale",
        "description": "Replace all split DNS settings. An empty object clears every domain.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"splitDNS": _SPLIT_DNS_PROP},
            "required": ["splitDNS"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_dns_configuration",
        "provider": "tailscale",
        "description": "Fetch the full DNS configuration: nameservers, split DNS, search paths and preferences.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_dns_configuration",
        "provider": "tailscale",
        "description": "Replace the tailnet DNS configuration in one call. Omitted sections are reset.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "nameservers": {
                    "type": "array",
                    "items": _RESOLVER_ITEM,
                    "description": "Global resolvers, used when preferences.overrideLocalDNS is true.",
                },
                "splitDNS": {
                    "type": "object",
                    "description": "Map of domain to resolver objects. A null value clears that domain.",
                    "additionalProperties": {
                        "type": ["array", "null"],
                        "items": _RESOLVER_ITEM,
                    },
                },
                "searchPaths": {
                    "type": "array",
                    "items": {"type": "string", "format": "hostname"},
                    "description": "DNS search domains pushed to devices.",
                },
                "preferences": {
                    "type": "object",
                    "description": "DNS preference flags.",
                    "properties": {
                        "overrideLocalDNS": {
                            "type": "boolean",
                            "description": "True makes nameservers override each device's local DNS.",
                        },
                        "magicDNS": {
                            "type": "boolean",
                            "description": "True lets devices reach each other by machine name.",
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    # ---- Trust credentials -------------------------------------------------
    {
        "capability_id": "tailscale.create_oauth_client",
        "provider": "tailscale",
        "description": "Create an OAuth client trust credential. The client secret is not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": _KEY_DESCRIPTION_PROP,
                "scopes": _TRUST_SCOPES_PROP,
                "tags": _TRUST_TAGS_PROP,
            },
            "required": ["scopes"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_federated_identity",
        "provider": "tailscale",
        "description": "Create a workload identity federation credential that trusts an external OIDC issuer.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": _KEY_DESCRIPTION_PROP,
                "scopes": _TRUST_SCOPES_PROP,
                "tags": _TRUST_TAGS_PROP,
                **_FEDERATED_PROPS,
            },
            "required": ["scopes", "issuer", "subject"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_key",
        "provider": "tailscale",
        "description": "Replace the settings of an OAuth client or federated identity. Auth and API keys cannot be edited.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": _KEY_ID_PROP,
                "keyType": {
                    "type": "string",
                    "enum": ["client", "federated"],
                    "description": "Type of the credential being updated, from tailscale.get_key.",
                },
                "description": _KEY_DESCRIPTION_PROP,
                "scopes": _TRUST_SCOPES_PROP,
                "tags": _TRUST_TAGS_PROP,
                **_FEDERATED_PROPS,
            },
            "required": ["key_id", "keyType", "scopes"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.run_acl_tests",
        "provider": "tailscale",
        "description": "Run ACL tests against the current tailnet policy without changing it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tests": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Policy file test cases: objects with src, accept, deny, proto.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "src": {
                                "type": "string",
                                "description": "User email, group, tag or host to test from.",
                            },
                            "srcPostureAttrs": {
                                "type": "object",
                                "description": "Posture attributes to assume for the source device.",
                            },
                            "proto": {
                                "type": "string",
                                "description": "IP protocol, e.g. tcp. Omit to test TCP or UDP.",
                            },
                            "accept": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "host:port destinations that must be allowed.",
                            },
                            "deny": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "host:port destinations that must be blocked.",
                            },
                        },
                        "required": ["src"],
                    },
                },
            },
            "required": ["tests"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.preview_acl_rules",
        "provider": "tailscale",
        "description": "Show which rules of a draft policy apply to a user or IP:port, without saving it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy": {
                    "type": "string",
                    "description": "Draft policy document (HuJSON or JSON), e.g. from tailscale.get_acl.",
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "hujson"],
                    "default": "hujson",
                    "description": "Encoding of the policy document.",
                },
                "type": {
                    "type": "string",
                    "enum": ["user", "ipport"],
                    "description": "Whether previewFor is a user email or an IP:port.",
                },
                "previewFor": {
                    "type": "string",
                    "description": "User email with devices, or IP and port such as 100.64.0.1:80.",
                },
            },
            "required": ["policy", "type", "previewFor"],
        },
        "required_scopes": [],
    },
    # ---- Tailnet settings --------------------------------------------------
    {
        "capability_id": "tailscale.get_tailnet_settings",
        "provider": "tailscale",
        "description": "Fetch tailnet-wide settings such as device approval, key expiry and HTTPS.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_tailnet_settings",
        "provider": "tailscale",
        "description": "Change tailnet-wide settings. Only the fields you pass are changed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "aclsExternallyManagedOn": {
                    "type": "boolean",
                    "description": "Block policy edits in the admin console (for GitOps or Terraform).",
                },
                "aclsExternalLink": {
                    "type": "string",
                    "format": "uri",
                    "description": "Link to where the policy is managed externally.",
                },
                "adminConsoleSessionTimeoutMinutes": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 43200,
                    "description": "Admin console session timeout in minutes. 0 disables it.",
                },
                "devicesApprovalOn": {
                    "type": "boolean",
                    "description": "Require admin approval for new devices.",
                },
                "devicesAutoUpdatesOn": {
                    "type": "boolean",
                    "description": "Turn on automatic client updates for devices.",
                },
                "devicesKeyDurationDays": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 180,
                    "description": "Node key expiry in days.",
                },
                "usersApprovalOn": {
                    "type": "boolean",
                    "description": "Require admin approval for new users.",
                },
                "usersRoleAllowedToJoinExternalTailnets": {
                    "type": "string",
                    "enum": ["none", "admin", "member"],
                    "description": "Lowest role allowed to join other tailnets.",
                },
                "networkFlowLoggingOn": {
                    "type": "boolean",
                    "description": "Turn on network flow logs.",
                },
                "routeSelection": {
                    "type": "string",
                    "enum": [
                        "active-passive-failover",
                        "regional-routing",
                        "regional-routing-failover",
                        "magicroute",
                    ],
                    "description": "Algorithm for choosing between subnet routers and exit nodes.",
                },
                "postureIdentityCollectionOn": {
                    "type": "boolean",
                    "description": "Collect device identifiers such as serial numbers for posture checks.",
                },
                "httpsEnabled": {
                    "type": "boolean",
                    "description": "Allow provisioning HTTPS certificates for tailnet devices.",
                },
            },
        },
        "required_scopes": [],
    },
    # ---- Contacts ----------------------------------------------------------
    {
        "capability_id": "tailscale.get_contacts",
        "provider": "tailscale",
        "description": "Fetch the tailnet's account, support and security contact emails.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_contact",
        "provider": "tailscale",
        "description": "Change a tailnet contact email. Tailscale emails the new address to verify it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_type": _CONTACT_TYPE_PROP,
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "New contact email address.",
                },
            },
            "required": ["contact_type", "email"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.resend_contact_verification",
        "provider": "tailscale",
        "description": "Resend the verification email for a tailnet contact.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"contact_type": _CONTACT_TYPE_PROP},
            "required": ["contact_type"],
        },
        "required_scopes": [],
    },
    # ---- Webhooks ----------------------------------------------------------
    {
        "capability_id": "tailscale.list_webhooks",
        "provider": "tailscale",
        "description": "List webhook endpoints for the tailnet. Signing secrets are omitted.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_webhook",
        "provider": "tailscale",
        "description": "Fetch one webhook endpoint. The signing secret is omitted.",
        "parameter_schema": {
            "type": "object",
            "properties": {"endpoint_id": _WEBHOOK_ID_PROP},
            "required": ["endpoint_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_webhook",
        "provider": "tailscale",
        "description": "Create a webhook endpoint. The signing secret is not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "endpointUrl": {
                    "type": "string",
                    "format": "uri",
                    "description": "HTTPS URL Tailscale will POST events to.",
                },
                "providerType": {
                    "type": "string",
                    "enum": ["slack", "mattermost", "googlechat", "discord"],
                    "description": "Format events for this chat tool. Omit for plain JSON.",
                },
                "subscriptions": _WEBHOOK_SUBSCRIPTIONS_PROP,
            },
            "required": ["endpointUrl", "subscriptions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_webhook",
        "provider": "tailscale",
        "description": "Replace the event subscriptions of a webhook endpoint.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "endpoint_id": _WEBHOOK_ID_PROP,
                "subscriptions": _WEBHOOK_SUBSCRIPTIONS_PROP,
            },
            "required": ["endpoint_id", "subscriptions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_webhook",
        "provider": "tailscale",
        "description": "Delete a webhook endpoint. Tailscale stops sending events to its URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"endpoint_id": _WEBHOOK_ID_PROP},
            "required": ["endpoint_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.test_webhook",
        "provider": "tailscale",
        "description": "Send a test event to a webhook endpoint.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"endpoint_id": _WEBHOOK_ID_PROP},
            "required": ["endpoint_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.rotate_webhook_secret",
        "provider": "tailscale",
        "description": "Rotate a webhook's signing secret. The new secret is not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"endpoint_id": _WEBHOOK_ID_PROP},
            "required": ["endpoint_id"],
        },
        "required_scopes": [],
    },
    # ---- Posture integrations ----------------------------------------------
    {
        "capability_id": "tailscale.list_posture_integrations",
        "provider": "tailscale",
        "description": "List third-party device posture integrations and their sync status.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_posture_integration",
        "provider": "tailscale",
        "description": "Fetch one device posture integration and its sync status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"integration_id": _POSTURE_INTEGRATION_ID_PROP},
            "required": ["integration_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_posture_integration",
        "provider": "tailscale",
        "description": "Connect a device posture provider such as CrowdStrike, Intune or Kandji.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _POSTURE_PROPS,
            "required": ["provider"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_posture_integration",
        "provider": "tailscale",
        "description": "Change a device posture integration's settings or credentials.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "integration_id": _POSTURE_INTEGRATION_ID_PROP,
                **_POSTURE_PROPS,
            },
            "required": ["integration_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_posture_integration",
        "provider": "tailscale",
        "description": "Disconnect a device posture integration.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"integration_id": _POSTURE_INTEGRATION_ID_PROP},
            "required": ["integration_id"],
        },
        "required_scopes": [],
    },
    # ---- Services ----------------------------------------------------------
    {
        "capability_id": "tailscale.list_services",
        "provider": "tailscale",
        "description": "List Tailscale Services (virtual IP services) defined in the tailnet.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_service",
        "provider": "tailscale",
        "description": "Fetch a Tailscale Service's addresses, ports, tags and comment.",
        "parameter_schema": {
            "type": "object",
            "properties": {"service_name": _SERVICE_NAME_PROP},
            "required": ["service_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.upsert_service",
        "provider": "tailscale",
        "description": "Create a Tailscale Service, or replace an existing one's settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "pattern": "^svc:[a-z0-9-]+$",
                    "description": "Current or new Service name, e.g. svc:web.",
                },
                "name": {
                    "type": "string",
                    "pattern": "^svc:[a-z0-9-]+$",
                    "description": "New name to rename an existing Service. Defaults to service_name.",
                },
                "displayName": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "Optional label shown in the admin console and to clients.",
                },
                "addrs": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional IPv4 to assign. Existing Services keep their IPv6.",
                },
                "comment": {
                    "type": "string",
                    "description": "Optional free-text note.",
                },
                "ports": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "protocol:port pairs to expose, e.g. tcp:443.",
                },
                "tags": {
                    "type": "array",
                    "items": _TAG_ITEM,
                    "description": "Optional ACL tags for the Service.",
                },
            },
            "required": ["service_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_service",
        "provider": "tailscale",
        "description": "Delete a Tailscale Service. Clients can no longer reach it at its address.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"service_name": _SERVICE_NAME_PROP},
            "required": ["service_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.list_service_hosts",
        "provider": "tailscale",
        "description": "List devices hosting a Tailscale Service and their approval state.",
        "parameter_schema": {
            "type": "object",
            "properties": {"service_name": _SERVICE_NAME_PROP},
            "required": ["service_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_service_device_approval",
        "provider": "tailscale",
        "description": "Check whether a device is approved to host a Tailscale Service.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "service_name": _SERVICE_NAME_PROP,
                "device_id": _DEVICE_ID_PROP,
            },
            "required": ["service_name", "device_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_service_device_approval",
        "provider": "tailscale",
        "description": "Approve or revoke a device as a host of a Tailscale Service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "service_name": _SERVICE_NAME_PROP,
                "device_id": _DEVICE_ID_PROP,
                "approved": {
                    "type": "boolean",
                    "description": "True approves the device as a host; false revokes it.",
                },
            },
            "required": ["service_name", "device_id", "approved"],
        },
        "required_scopes": [],
    },
    # ---- Logging -----------------------------------------------------------
    {
        "capability_id": "tailscale.list_configuration_audit_logs",
        "provider": "tailscale",
        "description": "List configuration audit log entries in a time window, oldest first.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_LOG_WINDOW_PROPS,
                "actor": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Actor ids, or ~text to match login or display names.",
                },
                "target": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Substrings matched against log entry targets.",
                },
                "event": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Event names such as NODE.CREATE or POLICY.UPDATE.",
                },
            },
            "required": ["start", "end"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.list_network_flow_logs",
        "provider": "tailscale",
        "description": "List network flow log entries in a time window. Needs network flow logging on.",
        "parameter_schema": {
            "type": "object",
            "properties": _LOG_WINDOW_PROPS,
            "required": ["start", "end"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_log_streaming_status",
        "provider": "tailscale",
        "description": "Fetch delivery stats and the last error for a log stream.",
        "parameter_schema": {
            "type": "object",
            "properties": {"log_type": _LOG_TYPE_PROP},
            "required": ["log_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_log_streaming_configuration",
        "provider": "tailscale",
        "description": "Fetch a log stream's destination settings. Destination secrets are omitted.",
        "parameter_schema": {
            "type": "object",
            "properties": {"log_type": _LOG_TYPE_PROP},
            "required": ["log_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.set_log_streaming_configuration",
        "provider": "tailscale",
        "description": "Stream configuration or network logs to a SIEM or bucket. Replaces any existing stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_type": _LOG_TYPE_PROP,
                "destinationType": {
                    "type": "string",
                    "enum": [
                        "splunk",
                        "elastic",
                        "panther",
                        "cribl",
                        "crowdstrike",
                        "datadog",
                        "axiom",
                        "s3",
                        "gcs",
                    ],
                    "description": "System that receives the logs.",
                },
                "url": {
                    "type": "string",
                    "description": "Ingest URL of the destination. Optional for s3.",
                },
                "user": {
                    "type": "string",
                    "description": "Username for the destination, if it needs one.",
                },
                "token": {
                    "type": "string",
                    "description": "Token or password for the destination. Never returned.",
                },
                "uploadPeriodMinutes": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 1440,
                    "description": "Minutes to wait between uploads, up to 1440 (one day).",
                },
                "compressionFormat": {
                    "type": "string",
                    "enum": ["zstd", "gzip", "none"],
                    "description": "Compression for uploaded logs. Defaults to none.",
                },
                "s3Bucket": {
                    "type": "string",
                    "description": "Existing S3 bucket Tailscale writes logs to, e.g. acme-ts-logs.",
                },
                "s3Region": {"type": "string", "description": "S3 bucket region."},
                "s3KeyPrefix": {
                    "type": "string",
                    "description": "Optional prefix for S3 object keys.",
                },
                "s3AuthenticationType": {
                    "type": "string",
                    "enum": ["accesskey", "rolearn"],
                    "description": "How Tailscale signs in to S3. rolearn is recommended.",
                },
                "s3AccessKeyId": {
                    "type": "string",
                    "description": "AWS access key id, for accesskey authentication.",
                },
                "s3SecretAccessKey": {
                    "type": "string",
                    "description": "AWS secret access key, for accesskey authentication. Never returned.",
                },
                "s3RoleArn": {
                    "type": "string",
                    "description": "IAM role ARN to assume, for rolearn authentication.",
                },
                "gcsBucket": {
                    "type": "string",
                    "description": "Existing GCS bucket Tailscale writes logs to, e.g. acme-ts-logs.",
                },
                "gcsKeyPrefix": {
                    "type": "string",
                    "description": "Optional prefix for GCS object names.",
                },
                "gcsScopes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "GCS OAuth scopes needed to write to the bucket.",
                },
                "gcsCredentials": {
                    "type": "string",
                    "description": "GCS workload identity credentials JSON. Never returned.",
                },
            },
            "required": ["log_type", "destinationType"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.disable_log_streaming",
        "provider": "tailscale",
        "description": "Stop streaming a log type and delete its destination settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"log_type": _LOG_TYPE_PROP},
            "required": ["log_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_aws_external_id",
        "provider": "tailscale",
        "description": "Get an AWS external id for S3 role-based log streaming.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "reusable": {
                    "type": "boolean",
                    "default": True,
                    "description": "Return the same id on later calls until it is used.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.validate_aws_trust_policy",
        "provider": "tailscale",
        "description": "Check that an IAM role trusts Tailscale with the given external id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": {
                    "type": "string",
                    "description": "External id from tailscale.create_aws_external_id.",
                },
                "roleArn": {
                    "type": "string",
                    "description": "ARN of the IAM role to check.",
                },
            },
            "required": ["external_id", "roleArn"],
        },
        "required_scopes": [],
    },
    # ---- OAuth apps --------------------------------------------------------
    {
        "capability_id": "tailscale.list_oauth_apps",
        "provider": "tailscale",
        "description": "List OAuth apps (authorization code clients) in the tailnet. Secrets are omitted.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.get_oauth_app",
        "provider": "tailscale",
        "description": "Fetch one OAuth app. The client secret is omitted.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _OAUTH_APP_ID_PROP},
            "required": ["app_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_oauth_app",
        "provider": "tailscale",
        "description": "Create an OAuth app. The client secret is shown once in this response.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _OAUTH_APP_PROPS,
            "required": ["name", "redirectURIs", "scopes"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.update_oauth_app",
        "provider": "tailscale",
        "description": "Replace an OAuth app's settings. The client secret is not changed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _OAUTH_APP_ID_PROP, **_OAUTH_APP_PROPS},
            "required": ["app_id", "name", "redirectURIs", "scopes"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.delete_oauth_app",
        "provider": "tailscale",
        "description": "Delete an OAuth app. Tokens it issued stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _OAUTH_APP_ID_PROP},
            "required": ["app_id"],
        },
        "required_scopes": [],
    },
    # ---- Organizations -----------------------------------------------------
    {
        "capability_id": "tailscale.list_organization_tailnets",
        "provider": "tailscale",
        "description": "List tailnets in the organization, including API-only tailnets.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _ORGANIZATION_PROP,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                    "description": "Maximum tailnets per page.",
                },
                "cursor": {
                    "type": "string",
                    "description": "Pass the cursor from the previous response to get the next page.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "tailscale.create_organization_tailnet",
        "provider": "tailscale",
        "description": "Create an API-only tailnet. Its OAuth client secret is not returned. Max 10 tailnets per org.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _ORGANIZATION_PROP,
                "displayName": {
                    "type": "string",
                    "description": "Unique name: letters, digits, spaces, apostrophes and hyphens.",
                },
            },
            "required": ["displayName"],
        },
        "required_scopes": [],
    },
]
