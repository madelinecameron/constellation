"""ngrok connector capability declarations.

ngrok uses an API key (FlowAPIKey) — ``required_scopes`` /
``scope_options`` are left empty. Capability-level deny is the permissioning
lever. All requests need a ``Ngrok-Version: 2`` header which the adapter
adds automatically.
"""

_LIMIT_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 50,
    "description": "Page size (1-100).",
}

_BEFORE_ID_PROP = {
    "type": "string",
    "description": "Pagination cursor (id before which to fetch).",
}

_PAGE_PROPS = {"limit": _LIMIT_PROP, "before_id": _BEFORE_ID_PROP}

_FILTER_PROP = {
    "type": "string",
    "description": 'Optional CEL filter on list results, e.g. metadata == "prod".',
}

_FILTERED_PAGE_PROPS = {**_PAGE_PROPS, "filter": _FILTER_PROP}

_DESCRIPTION_PROP = {
    "type": "string",
    "maxLength": 255,
    "description": "Human-readable description, up to 255 bytes.",
}

_METADATA_PROP = {
    "type": "string",
    "maxLength": 4096,
    "description": "Arbitrary machine-readable metadata, up to 4096 bytes.",
}

_DM_PROPS = {"description": _DESCRIPTION_PROP, "metadata": _METADATA_PROP}

_OWNER_ID_PROP = {
    "type": "string",
    "description": "Bot or service user id that will own it. Defaults to the API key owner.",
}

_CERT_POLICY_PROP = {
    "type": "object",
    "description": "Automatic certificate settings for the domain.",
    "properties": {
        "authority": {
            "type": "string",
            "enum": ["letsencrypt"],
            "description": "Certificate authority to request certificates from.",
        },
        "private_key_type": {
            "type": "string",
            "enum": ["rsa", "ecdsa"],
            "description": "Private key type for issued certificates.",
        },
    },
}

_REGION_PROP = {
    "type": "string",
    "enum": ["us", "us-cal-1", "eu", "ap", "au", "sa", "jp", "in"],
    "description": "ngrok region for the resource.",
}

_TUNNEL_ID_PROP = {
    "type": "string",
    "description": "ngrok tunnel id (live agent connection).",
    "x-enum-from": "ngrok.list_tunnels",
    "x-enum-value-path": "$.tunnels[*].id",
    "x-enum-label-path": "$.tunnels[*].public_url",
}

_ENDPOINT_ID_PROP = {
    "type": "string",
    "description": "ngrok endpoint id (modern resource).",
    "x-enum-from": "ngrok.list_endpoints",
    "x-enum-value-path": "$.endpoints[*].id",
    "x-enum-label-path": "$.endpoints[*].url",
}

_DOMAIN_ID_PROP = {
    "type": "string",
    "description": "Reserved domain id (rd_...).",
    "x-enum-from": "ngrok.list_reserved_domains",
    "x-enum-value-path": "$.reserved_domains[*].id",
    "x-enum-label-path": "$.reserved_domains[*].domain",
}

_ADDR_ID_PROP = {
    "type": "string",
    "description": "Reserved TCP address id (ra_...).",
    "x-enum-from": "ngrok.list_reserved_addrs",
    "x-enum-value-path": "$.reserved_addrs[*].id",
    "x-enum-label-path": "$.reserved_addrs[*].addr",
}

_KEY_ID_PROP = {
    "type": "string",
    "description": "API key id (ak_...).",
    "x-enum-from": "ngrok.list_api_keys",
    "x-enum-value-path": "$.keys[*].id",
    "x-enum-label-path": "$.keys[*].description",
}

_CRED_ID_PROP = {
    "type": "string",
    "description": "Tunnel credential / authtoken id (cr_...).",
    "x-enum-from": "ngrok.list_authtokens",
    "x-enum-value-path": "$.credentials[*].id",
    "x-enum-label-path": "$.credentials[*].description",
}

_SESSION_ID_PROP = {
    "type": "string",
    "description": "Tunnel session / agent id (ts_...).",
    "x-enum-from": "ngrok.list_agents",
    "x-enum-value-path": "$.tunnel_sessions[*].id",
    "x-enum-label-path": "$.tunnel_sessions[*].id",
}

_IP_POLICY_ID_PROP = {
    "type": "string",
    "description": "IP policy id (ipp_...).",
    "x-enum-from": "ngrok.list_ip_policies",
    "x-enum-value-path": "$.ip_policies[*].id",
    "x-enum-label-path": "$.ip_policies[*].description",
}

_EDGE_TYPE_PROP = {
    "type": "string",
    "enum": ["https", "tcp", "tls"],
    "default": "https",
    "description": "Edge protocol family.",
}


def _ref(description: str, list_cap: str, list_key: str, label: str) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": list_cap,
        "x-enum-value-path": f"$.{list_key}[*].id",
        "x-enum-label-path": f"$.{list_key}[*].{label}",
    }


def _cap(
    capability_id: str,
    description: str,
    properties: dict | None = None,
    required: tuple[str, ...] = (),
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": dict(properties or {})}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "ngrok",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _string_list(description: str, item_description: str) -> dict:
    return {
        "type": "array",
        "description": description,
        "items": {"type": "string", "description": item_description},
    }


def _str(description: str) -> dict:
    return {"type": "string", "description": description}


_TLS_CERT_REF_PROP = _ref(
    "Uploaded TLS certificate id from list_tls_certificates.",
    "ngrok.list_tls_certificates",
    "tls_certificates",
    "subject_common_name",
)

_RESOLVES_TO_PROP = {
    "type": "array",
    "description": "Points of presence the domain resolves to. Defaults to global.",
    "items": {
        "type": "object",
        "properties": {
            "value": {
                "type": "string",
                "description": "A point-of-presence shortcode such as us or eu, or global.",
            }
        },
        "required": ["value"],
    },
}

_IP_POLICY_IDS_PROP = {
    "type": "array",
    "description": "IP policy ids to enforce, from list_ip_policies.",
    "items": _IP_POLICY_ID_PROP,
}

_IP_RESTRICTION_ID_PROP = _ref(
    "IP restriction id from list_ip_restrictions.",
    "ngrok.list_ip_restrictions",
    "ip_restrictions",
    "description",
)

_RULE_ID_PROP = _ref(
    "IP policy rule id (ipr_...) from list_ip_policy_rules.",
    "ngrok.list_ip_policy_rules",
    "ip_policy_rules",
    "cidr",
)

_INGRESS_ID_PROP = _ref(
    "Agent ingress id from list_agent_ingresses.",
    "ngrok.list_agent_ingresses",
    "ingresses",
    "domain",
)

_CA_ID_PROP = _ref(
    "Certificate authority id from list_certificate_authorities.",
    "ngrok.list_certificate_authorities",
    "certificate_authorities",
    "subject_common_name",
)

_SSH_CA_ID_PROP = _ref(
    "SSH certificate authority id from list_ssh_certificate_authorities.",
    "ngrok.list_ssh_certificate_authorities",
    "ssh_certificate_authorities",
    "description",
)

_SSH_CREDENTIAL_ID_PROP = _ref(
    "SSH credential id from list_ssh_credentials.",
    "ngrok.list_ssh_credentials",
    "ssh_credentials",
    "description",
)

_SSH_HOST_CERT_ID_PROP = _ref(
    "SSH host certificate id from list_ssh_host_certificates.",
    "ngrok.list_ssh_host_certificates",
    "ssh_host_certificates",
    "description",
)

_SSH_USER_CERT_ID_PROP = _ref(
    "SSH user certificate id from list_ssh_user_certificates.",
    "ngrok.list_ssh_user_certificates",
    "ssh_user_certificates",
    "description",
)

_EVENT_DESTINATION_ID_PROP = _ref(
    "Event destination id from list_event_destinations.",
    "ngrok.list_event_destinations",
    "event_destinations",
    "description",
)

_SUBSCRIPTION_ID_PROP = _ref(
    "Event subscription id from list_event_subscriptions.",
    "ngrok.list_event_subscriptions",
    "event_subscriptions",
    "description",
)

_SOURCE_TYPE_PROP = {
    "type": "string",
    "description": "Event type of the source, from list_event_sources.",
    "x-enum-from": "ngrok.list_event_sources",
    "x-enum-from-args": {"subscription_id": "$param:subscription_id"},
    "x-enum-value-path": "$.sources[*].type",
    "x-enum-label-path": "$.sources[*].type",
    "x-enum-depends-on": ["subscription_id"],
}

_EVENT_TYPE_PROP = {
    "type": "string",
    "description": "Event type to subscribe to, e.g. http_request_complete.v0.",
}

_VAULT_ID_PROP = _ref(
    "Vault id from list_vaults.",
    "ngrok.list_vaults",
    "vaults",
    "name",
)

_SECRET_ID_PROP = _ref(
    "Secret id from list_secrets.",
    "ngrok.list_secrets",
    "secrets",
    "name",
)

_SERVICE_USER_ID_PROP = _ref(
    "Service user id from list_service_users.",
    "ngrok.list_service_users",
    "service_users",
    "name",
)

_BOT_USER_ID_PROP = _ref(
    "Bot user id from list_bot_users.",
    "ngrok.list_bot_users",
    "bot_users",
    "name",
)

_APP_SESSION_ID_PROP = _ref(
    "Application session id from list_app_sessions.",
    "ngrok.list_app_sessions",
    "application_sessions",
    "public_url",
)

_APP_USER_ID_PROP = _ref(
    "Application user id from list_app_users.",
    "ngrok.list_app_users",
    "application_users",
    "email",
)

_AI_KEY_ID_PROP = _ref(
    "AI gateway API key id from list_ai_gateway_api_keys.",
    "ngrok.list_ai_gateway_api_keys",
    "ai_gateway_api_keys",
    "description",
)

_PROVIDER_KEY_ID_PROP = _ref(
    "AI gateway provider key id from list_ai_gateway_provider_keys.",
    "ngrok.list_ai_gateway_provider_keys",
    "ai_gateway_provider_keys",
    "provider_id",
)

_TRAFFIC_POLICY_PROP = {
    "type": "string",
    "description": "Traffic policy document as YAML or JSON text.",
}

_BINDINGS_PROP = {
    "type": "array",
    "description": "Endpoint binding. Use one of public, internal or kubernetes.",
    "items": {"type": "string", "enum": ["public", "internal", "kubernetes"]},
    "maxItems": 1,
}

_ACL_PROP = _string_list(
    "Bind rules that limit what the credential may use.",
    "Bind rule, e.g. bind:*.example.com.",
)

_SSH_CERT_CREATE_PROPS = {
    "ssh_certificate_authority_id": _SSH_CA_ID_PROP,
    "public_key": {
        "type": "string",
        "description": "Public key to sign, in OpenSSH authorized_keys format.",
    },
    "principals": _string_list(
        "Principals the certificate is valid for. Empty means any.",
        "Principal name, e.g. a hostname or username.",
    ),
    "valid_after": {
        "type": "string",
        "format": "date-time",
        "description": "RFC 3339 time the certificate becomes valid. Defaults to now.",
    },
    "valid_until": {
        "type": "string",
        "format": "date-time",
        "description": "RFC 3339 time the certificate expires. Defaults to 24 hours from now.",
    },
    **_DM_PROPS,
}

_AWS_AUTH_PROP = {
    "type": "object",
    "description": "How ngrok signs in to AWS. Set either role or creds.",
    "properties": {
        "role": {
            "type": "object",
            "description": "IAM role ngrok assumes to deliver events.",
            "properties": {
                "role_arn": _str("ARN of the IAM role, from the AWS IAM console."),
            },
            "required": ["role_arn"],
        },
        "creds": {
            "type": "object",
            "description": "Long-term AWS access key. The secret is never returned.",
            "properties": {
                "aws_access_key_id": _str(
                    "AWS access key id, from the AWS IAM console."
                ),
                "aws_secret_access_key": _str(
                    "AWS secret access key. It is write-only and never returned."
                ),
            },
            "required": ["aws_access_key_id", "aws_secret_access_key"],
        },
    },
    "maxProperties": 1,
}

_EVENT_TARGET_PROP = {
    "type": "object",
    "description": "Where to send events. Set exactly one target kind.",
    "properties": {
        "firehose": {
            "type": "object",
            "description": "Amazon Kinesis Data Firehose target.",
            "properties": {
                "auth": _AWS_AUTH_PROP,
                "delivery_stream_arn": _str("ARN of the Firehose delivery stream."),
            },
        },
        "kinesis": {
            "type": "object",
            "description": "Amazon Kinesis target.",
            "properties": {
                "auth": _AWS_AUTH_PROP,
                "stream_arn": _str("ARN of the Kinesis stream."),
            },
        },
        "cloudwatch_logs": {
            "type": "object",
            "description": "Amazon CloudWatch Logs target.",
            "properties": {
                "auth": _AWS_AUTH_PROP,
                "log_group_arn": _str("ARN of the CloudWatch Logs group."),
            },
        },
        "datadog": {
            "type": "object",
            "description": "Datadog logs target.",
            "properties": {
                "api_key": _str(
                    "Datadog API key. It is write-only and never returned."
                ),
                "ddsite": _str("Datadog site to send to, e.g. datadoghq.com."),
                "ddtags": _str("Tags to attach to each event, e.g. env:prod."),
                "service": _str("Service name to attach to each event."),
            },
        },
        "azure_logs_ingestion": {
            "type": "object",
            "description": "Azure Monitor logs ingestion target.",
            "properties": {
                "tenant_id": _str("Azure tenant id, from the Azure portal."),
                "client_id": _str("Client id of the Azure app registration."),
                "client_secret": _str(
                    "Client secret of the app registration. It is never returned."
                ),
                "logs_ingestion_uri": _str(
                    "Logs ingestion URI of the data collection endpoint."
                ),
                "data_collection_rule_id": _str(
                    "Immutable id of the data collection rule."
                ),
                "data_collection_stream_name": _str(
                    "Stream name inside the data collection rule."
                ),
            },
            "required": [
                "tenant_id",
                "client_id",
                "client_secret",
                "logs_ingestion_uri",
                "data_collection_rule_id",
                "data_collection_stream_name",
            ],
        },
    },
    "maxProperties": 1,
}

_EVENT_DESTINATION_PROPS = {
    **_DM_PROPS,
    "format": {
        "type": "string",
        "enum": ["json"],
        "description": "Serialization format for delivered events.",
    },
    "target": _EVENT_TARGET_PROP,
}

_EVENT_SUBSCRIPTION_PROPS = {
    **_DM_PROPS,
    "sources": {
        "type": "array",
        "description": "Event types that trigger this subscription.",
        "items": {
            "type": "object",
            "properties": {"type": _EVENT_TYPE_PROP},
            "required": ["type"],
        },
    },
    "destination_ids": {
        "type": "array",
        "description": "Event destination ids to deliver to, from list_event_destinations.",
        "items": _EVENT_DESTINATION_ID_PROP,
    },
}

_USER_PROPS = {
    "name": {"type": "string", "description": "Human-readable name for the user."},
    "active": {
        "type": "boolean",
        "description": "Whether the user is active. Inactive users cannot use credentials.",
    },
}

_SECRET_VALUE_PROP = {
    "type": "string",
    "description": "Secret value to store. It is write-only and never returned.",
}

CAPABILITIES = [
    # ---- Tunnels -----------------------------------------------------------
    {
        "capability_id": "ngrok.list_tunnels",
        "provider": "ngrok",
        "description": "List active ngrok tunnels (running agent connections).",
        "parameter_schema": {"type": "object", "properties": dict(_PAGE_PROPS)},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "ngrok.get_tunnel",
        "provider": "ngrok",
        "description": "Fetch a single tunnel by id.",
        "parameter_schema": {
            "type": "object",
            "properties": {"tunnel_id": _TUNNEL_ID_PROP},
            "required": ["tunnel_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.stop_tunnel",
        "provider": "ngrok",
        "description": "Not supported: the ngrok API cannot stop one tunnel. Use stop_agent or delete_endpoint.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tunnel_id": _TUNNEL_ID_PROP,
            },
            "required": ["tunnel_id"],
        },
        "required_scopes": [],
    },
    # ---- Endpoints ---------------------------------------------------------
    {
        "capability_id": "ngrok.list_endpoints",
        "provider": "ngrok",
        "description": "List endpoints (modern replacement for tunnels — includes ephemeral, edge, and cloud).",
        "parameter_schema": {
            "type": "object",
            "properties": dict(_FILTERED_PAGE_PROPS),
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.get_endpoint",
        "provider": "ngrok",
        "description": "Fetch a single endpoint by id.",
        "parameter_schema": {
            "type": "object",
            "properties": {"endpoint_id": _ENDPOINT_ID_PROP},
            "required": ["endpoint_id"],
        },
        "required_scopes": [],
    },
    # ---- Reserved domains --------------------------------------------------
    {
        "capability_id": "ngrok.list_reserved_domains",
        "provider": "ngrok",
        "description": "List reserved (custom) domains.",
        "parameter_schema": {
            "type": "object",
            "properties": dict(_FILTERED_PAGE_PROPS),
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.create_reserved_domain",
        "provider": "ngrok",
        "description": "Reserve a domain in the account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {"type": "string", "format": "hostname"},
                "region": _REGION_PROP,
                "description": {"type": "string"},
                "metadata": {"type": "string"},
                "certificate_id": _TLS_CERT_REF_PROP,
                "certificate_management_policy": _CERT_POLICY_PROP,
                "resolves_to": _RESOLVES_TO_PROP,
            },
            "required": ["domain"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.delete_reserved_domain",
        "provider": "ngrok",
        "description": "Release a reserved domain. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_id": _DOMAIN_ID_PROP,
            },
            "required": ["domain_id"],
        },
        "required_scopes": [],
    },
    # ---- Reserved TCP addresses --------------------------------------------
    {
        "capability_id": "ngrok.list_reserved_addrs",
        "provider": "ngrok",
        "description": "List reserved TCP addresses.",
        "parameter_schema": {
            "type": "object",
            "properties": dict(_FILTERED_PAGE_PROPS),
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.create_reserved_addr",
        "provider": "ngrok",
        "description": "Reserve a TCP address.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "region": _REGION_PROP,
                "description": {"type": "string"},
                "metadata": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.delete_reserved_addr",
        "provider": "ngrok",
        "description": "Release a reserved TCP address. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addr_id": _ADDR_ID_PROP,
            },
            "required": ["addr_id"],
        },
        "required_scopes": [],
    },
    # ---- API keys ----------------------------------------------------------
    {
        "capability_id": "ngrok.list_api_keys",
        "provider": "ngrok",
        "description": "List API keys in the account (metadata only; secrets are not returned).",
        "parameter_schema": {
            "type": "object",
            "properties": dict(_FILTERED_PAGE_PROPS),
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.create_api_key",
        "provider": "ngrok",
        "description": "Mint a new ngrok API key. The secret token is shown once in this response; the backend audit log redacts it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {"type": "string"},
                "metadata": {"type": "string"},
                "owner_id": _OWNER_ID_PROP,
            },
            "required": ["description"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.delete_api_key",
        "provider": "ngrok",
        "description": "Revoke an API key. Destructive.",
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
    # ---- Authtokens --------------------------------------------------------
    {
        "capability_id": "ngrok.list_authtokens",
        "provider": "ngrok",
        "description": "List agent authtokens (tunnel credentials) — metadata only.",
        "parameter_schema": {
            "type": "object",
            "properties": dict(_FILTERED_PAGE_PROPS),
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.create_authtoken",
        "provider": "ngrok",
        "description": "Mint an authtoken for the ngrok agent. Secret token is shown once; backend audit log redacts it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {"type": "string"},
                "metadata": {"type": "string"},
                "owner_id": _OWNER_ID_PROP,
                "acl": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "description": "Bind rule, e.g. 'bind:foo.example.com'.",
                    },
                },
            },
            "required": ["description"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.delete_authtoken",
        "provider": "ngrok",
        "description": "Revoke an authtoken. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cred_id": _CRED_ID_PROP,
            },
            "required": ["cred_id"],
        },
        "required_scopes": [],
    },
    # ---- Agents ------------------------------------------------------------
    {
        "capability_id": "ngrok.list_agents",
        "provider": "ngrok",
        "description": "List recent or currently-connected ngrok agent sessions.",
        "parameter_schema": {
            "type": "object",
            "properties": dict(_FILTERED_PAGE_PROPS),
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.restart_agent",
        "provider": "ngrok",
        "description": "Ask an agent to restart (graceful reconnect). Destructive (briefly drops live tunnels).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _SESSION_ID_PROP,
            },
            "required": ["session_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.stop_agent",
        "provider": "ngrok",
        "description": "Stop an agent session. Destructive (drops live tunnels).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _SESSION_ID_PROP,
            },
            "required": ["session_id"],
        },
        "required_scopes": [],
    },
    # ---- Edges -------------------------------------------------------------
    {
        "capability_id": "ngrok.list_edges",
        "provider": "ngrok",
        "description": "List ngrok edges (HTTPS, TCP, or TLS aggregates).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_type": _EDGE_TYPE_PROP,
                "limit": _LIMIT_PROP,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.get_edge",
        "provider": "ngrok",
        "description": "Fetch a single edge by id and protocol family.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_type": {
                    "type": "string",
                    "enum": ["https", "tcp", "tls"],
                },
                "edge_id": {
                    "type": "string",
                    "description": "Edge id.",
                    "x-enum-from": "ngrok.list_edges",
                    "x-enum-from-args": {"edge_type": "$param:edge_type"},
                    "x-enum-value-path": "$.edges[*].id",
                    "x-enum-label-path": "$.edges[*].description",
                    "x-enum-depends-on": ["edge_type"],
                },
            },
            "required": ["edge_type", "edge_id"],
        },
        "required_scopes": [],
    },
    # ---- IP policies -------------------------------------------------------
    {
        "capability_id": "ngrok.list_ip_policies",
        "provider": "ngrok",
        "description": "List IP allow/deny policies.",
        "parameter_schema": {
            "type": "object",
            "properties": dict(_FILTERED_PAGE_PROPS),
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.list_ip_policy_rules",
        "provider": "ngrok",
        "description": "List CIDR rules within an IP policy. Filtered client-side by ip_policy_id if provided.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ip_policy_id": _IP_POLICY_ID_PROP,
                "limit": _LIMIT_PROP,
                "before_id": _BEFORE_ID_PROP,
                "filter": _FILTER_PROP,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.add_ip_policy_rule",
        "provider": "ngrok",
        "description": "Add a CIDR rule to an IP policy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ip_policy_id": _IP_POLICY_ID_PROP,
                "cidr": {
                    "type": "string",
                    "description": "CIDR block, e.g. 10.0.0.0/24.",
                },
                "action": {"type": "string", "enum": ["allow", "deny"]},
                "description": {"type": "string"},
                "metadata": _METADATA_PROP,
            },
            "required": ["ip_policy_id", "cidr", "action"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "ngrok.delete_ip_policy_rule",
        "provider": "ngrok",
        "description": "Remove a CIDR rule from an IP policy. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_id": {
                    "type": "string",
                    "description": "IP policy rule id (ipr_...).",
                    "x-enum-from": "ngrok.list_ip_policy_rules",
                    "x-enum-value-path": "$.ip_policy_rules[*].id",
                    "x-enum-label-path": "$.ip_policy_rules[*].cidr",
                },
            },
            "required": ["rule_id"],
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    # ---- API keys ----------------------------------------------------------
    _cap(
        "ngrok.get_api_key",
        "Fetch one API key's metadata. The secret token is never returned.",
        {"key_id": _KEY_ID_PROP},
        required=("key_id",),
    ),
    _cap(
        "ngrok.update_api_key",
        "Update an API key's description or metadata.",
        {"key_id": _KEY_ID_PROP, **_DM_PROPS},
        required=("key_id",),
        destructive=True,
    ),
    # ---- Authtokens --------------------------------------------------------
    _cap(
        "ngrok.get_authtoken",
        "Fetch one authtoken's metadata. The secret token is never returned.",
        {"cred_id": _CRED_ID_PROP},
        required=("cred_id",),
    ),
    _cap(
        "ngrok.update_authtoken",
        "Update an authtoken's description, metadata or bind ACL.",
        {"cred_id": _CRED_ID_PROP, **_DM_PROPS, "acl": _ACL_PROP},
        required=("cred_id",),
        destructive=True,
    ),
    # ---- Agents ------------------------------------------------------------
    _cap(
        "ngrok.get_agent",
        "Fetch one agent session: version, IP, OS, region and credential.",
        {"session_id": _SESSION_ID_PROP},
        required=("session_id",),
    ),
    _cap(
        "ngrok.update_agent",
        "Tell an agent to update itself to the latest minor version. Restart it afterwards.",
        {"session_id": _SESSION_ID_PROP},
        required=("session_id",),
        destructive=True,
    ),
    # ---- Endpoints ---------------------------------------------------------
    _cap(
        "ngrok.create_endpoint",
        "Create a cloud endpoint with a traffic policy.",
        {
            "url": {
                "type": "string",
                "description": "Endpoint URL, e.g. https://api.example.com or tcp://1.tcp.ngrok.io:12345.",
            },
            "type": {
                "type": "string",
                "enum": ["cloud"],
                "default": "cloud",
                "description": "Endpoint type. Only cloud endpoints can be created by API.",
            },
            "traffic_policy": _TRAFFIC_POLICY_PROP,
            **_DM_PROPS,
            "bindings": _BINDINGS_PROP,
            "pooling_enabled": {
                "type": "boolean",
                "description": "Allow other endpoints with the same URL to share traffic.",
            },
        },
        required=("url", "traffic_policy"),
        destructive=True,
    ),
    _cap(
        "ngrok.update_endpoint",
        "Update a cloud endpoint's URL, traffic policy, bindings or labels.",
        {
            "endpoint_id": _ENDPOINT_ID_PROP,
            "url": {"type": "string", "description": "New endpoint URL."},
            "traffic_policy": _TRAFFIC_POLICY_PROP,
            **_DM_PROPS,
            "bindings": _BINDINGS_PROP,
            "pooling_enabled": {
                "type": "boolean",
                "description": "Allow other endpoints with the same URL to share traffic.",
            },
        },
        required=("endpoint_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_endpoint",
        "Delete a cloud endpoint. Traffic to its URL stops.",
        {"endpoint_id": _ENDPOINT_ID_PROP},
        required=("endpoint_id",),
        destructive=True,
    ),
    # ---- Reserved domains --------------------------------------------------
    _cap(
        "ngrok.get_reserved_domain",
        "Fetch one reserved domain, including its CNAME target and certificate.",
        {"domain_id": _DOMAIN_ID_PROP},
        required=("domain_id",),
    ),
    _cap(
        "ngrok.update_reserved_domain",
        "Update a reserved domain's labels, certificate, certificate policy or resolution.",
        {
            "domain_id": _DOMAIN_ID_PROP,
            **_DM_PROPS,
            "certificate_id": _TLS_CERT_REF_PROP,
            "certificate_management_policy": _CERT_POLICY_PROP,
            "resolves_to": _RESOLVES_TO_PROP,
        },
        required=("domain_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_reserved_domain_certificate",
        "Detach the uploaded TLS certificate from a reserved domain.",
        {"domain_id": _DOMAIN_ID_PROP},
        required=("domain_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_reserved_domain_certificate_management_policy",
        "Turn off automatic certificate management for a reserved domain.",
        {"domain_id": _DOMAIN_ID_PROP},
        required=("domain_id",),
        destructive=True,
    ),
    # ---- Reserved TCP addresses --------------------------------------------
    _cap(
        "ngrok.get_reserved_addr",
        "Fetch one reserved TCP address, including its host:port and region.",
        {"addr_id": _ADDR_ID_PROP},
        required=("addr_id",),
    ),
    _cap(
        "ngrok.update_reserved_addr",
        "Update a reserved TCP address's description or metadata.",
        {"addr_id": _ADDR_ID_PROP, **_DM_PROPS},
        required=("addr_id",),
        destructive=True,
    ),
    # ---- IP policies -------------------------------------------------------
    _cap(
        "ngrok.create_ip_policy",
        "Create an empty IP policy. Add CIDR rules with add_ip_policy_rule.",
        dict(_DM_PROPS),
        destructive=True,
    ),
    _cap(
        "ngrok.get_ip_policy",
        "Fetch one IP policy's description and metadata. Rules come from list_ip_policy_rules.",
        {"ip_policy_id": _IP_POLICY_ID_PROP},
        required=("ip_policy_id",),
    ),
    _cap(
        "ngrok.update_ip_policy",
        "Update an IP policy's description or metadata.",
        {"ip_policy_id": _IP_POLICY_ID_PROP, **_DM_PROPS},
        required=("ip_policy_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_ip_policy",
        "Delete an IP policy and its rules. Fails while an IP restriction uses it.",
        {"ip_policy_id": _IP_POLICY_ID_PROP},
        required=("ip_policy_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_ip_policy_rule",
        "Fetch one IP policy rule: its CIDR, allow or deny action and parent policy.",
        {"rule_id": _RULE_ID_PROP},
        required=("rule_id",),
    ),
    _cap(
        "ngrok.update_ip_policy_rule",
        "Update an IP policy rule's CIDR, description or metadata.",
        {
            "rule_id": _RULE_ID_PROP,
            "cidr": {
                "type": "string",
                "description": "New CIDR block, e.g. 10.0.0.0/24.",
            },
            **_DM_PROPS,
        },
        required=("rule_id",),
        destructive=True,
    ),
    # ---- IP restrictions ---------------------------------------------------
    _cap(
        "ngrok.list_ip_restrictions",
        "List IP restrictions that apply IP policies to the dashboard, API, agents or endpoints.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_ip_restriction",
        "Restrict dashboard, API, agent or endpoint access to the given IP policies.",
        {
            **_DM_PROPS,
            "type": {
                "type": "string",
                "enum": ["dashboard", "api", "agent", "endpoints"],
                "description": "Which traffic the restriction applies to.",
            },
            "ip_policy_ids": _IP_POLICY_IDS_PROP,
            "enforced": {
                "type": "boolean",
                "description": "Block traffic when true. When false, only warnings are issued.",
            },
        },
        required=("type", "ip_policy_ids"),
        destructive=True,
    ),
    _cap(
        "ngrok.get_ip_restriction",
        "Fetch one IP restriction: its type, enforcement and the IP policies it applies.",
        {"ip_restriction_id": _IP_RESTRICTION_ID_PROP},
        required=("ip_restriction_id",),
    ),
    _cap(
        "ngrok.update_ip_restriction",
        "Update an IP restriction's policies, enforcement or labels.",
        {
            "ip_restriction_id": _IP_RESTRICTION_ID_PROP,
            **_DM_PROPS,
            "ip_policy_ids": _IP_POLICY_IDS_PROP,
            "enforced": {
                "type": "boolean",
                "description": "Block traffic when true. When false, only warnings are issued.",
            },
        },
        required=("ip_restriction_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_ip_restriction",
        "Delete an IP restriction. Its IP policies stop applying to that traffic type.",
        {"ip_restriction_id": _IP_RESTRICTION_ID_PROP},
        required=("ip_restriction_id",),
        destructive=True,
    ),
    # ---- Agent ingresses ---------------------------------------------------
    _cap(
        "ngrok.list_agent_ingresses",
        "List agent ingresses (custom domains your agents connect through).",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_agent_ingress",
        "Create an agent ingress on a domain you own.",
        {
            "domain": {
                "type": "string",
                "format": "hostname",
                "description": "Domain agents will connect to, e.g. connect.example.com.",
            },
            **_DM_PROPS,
            "certificate_management_policy": _CERT_POLICY_PROP,
        },
        required=("domain",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_agent_ingress",
        "Fetch one agent ingress, including the NS targets to delegate.",
        {"ingress_id": _INGRESS_ID_PROP},
        required=("ingress_id",),
    ),
    _cap(
        "ngrok.update_agent_ingress",
        "Update an agent ingress's labels or certificate policy.",
        {
            "ingress_id": _INGRESS_ID_PROP,
            **_DM_PROPS,
            "certificate_management_policy": _CERT_POLICY_PROP,
        },
        required=("ingress_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_agent_ingress",
        "Delete an agent ingress. Agents using that domain can no longer connect.",
        {"ingress_id": _INGRESS_ID_PROP},
        required=("ingress_id",),
        destructive=True,
    ),
    # ---- TLS certificates --------------------------------------------------
    _cap(
        "ngrok.list_tls_certificates",
        "List uploaded TLS certificates with subject names and validity dates.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_tls_certificate",
        "Upload a TLS certificate and private key. The private key is never returned.",
        {
            "certificate_pem": {
                "type": "string",
                "description": "PEM certificate chain, leaf first.",
            },
            "private_key_pem": {
                "type": "string",
                "description": "PEM private key matching the leaf certificate.",
            },
            **_DM_PROPS,
        },
        required=("certificate_pem", "private_key_pem"),
        destructive=True,
    ),
    _cap(
        "ngrok.get_tls_certificate",
        "Fetch one TLS certificate: PEM chain, subject names, issuer and validity dates.",
        {"tls_certificate_id": _TLS_CERT_REF_PROP},
        required=("tls_certificate_id",),
    ),
    _cap(
        "ngrok.update_tls_certificate",
        "Update a TLS certificate's description or metadata.",
        {"tls_certificate_id": _TLS_CERT_REF_PROP, **_DM_PROPS},
        required=("tls_certificate_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_tls_certificate",
        "Delete an uploaded TLS certificate and the private key stored with it.",
        {"tls_certificate_id": _TLS_CERT_REF_PROP},
        required=("tls_certificate_id",),
        destructive=True,
    ),
    # ---- Certificate authorities -------------------------------------------
    _cap(
        "ngrok.list_certificate_authorities",
        "List certificate authorities uploaded for mutual TLS.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_certificate_authority",
        "Upload a CA certificate used to verify client certificates.",
        {
            "ca_pem": {
                "type": "string",
                "description": "PEM-encoded CA certificate.",
            },
            **_DM_PROPS,
        },
        required=("ca_pem",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_certificate_authority",
        "Fetch one certificate authority: CA PEM, subject name, key usages and validity.",
        {"ca_id": _CA_ID_PROP},
        required=("ca_id",),
    ),
    _cap(
        "ngrok.update_certificate_authority",
        "Update a certificate authority's description or metadata.",
        {"ca_id": _CA_ID_PROP, **_DM_PROPS},
        required=("ca_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_certificate_authority",
        "Delete an uploaded CA certificate used to verify mutual TLS clients.",
        {"ca_id": _CA_ID_PROP},
        required=("ca_id",),
        destructive=True,
    ),
    # ---- SSH certificate authorities ---------------------------------------
    _cap(
        "ngrok.list_ssh_certificate_authorities",
        "List SSH certificate authorities with their public keys and key types.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_ssh_certificate_authority",
        "Generate a new SSH certificate authority. ngrok keeps the private key.",
        {
            **_DM_PROPS,
            "private_key_type": {
                "type": "string",
                "enum": ["rsa", "ecdsa", "ed25519"],
                "description": "Type of private key to generate.",
            },
            "elliptic_curve": {
                "type": "string",
                "description": "Elliptic curve for an ECDSA key, e.g. p256.",
            },
            "key_size": {
                "type": "integer",
                "enum": [2048, 4096],
                "description": "Key size in bits for an RSA key.",
            },
        },
        destructive=True,
    ),
    _cap(
        "ngrok.get_ssh_certificate_authority",
        "Fetch one SSH certificate authority, including its public key.",
        {"ssh_ca_id": _SSH_CA_ID_PROP},
        required=("ssh_ca_id",),
    ),
    _cap(
        "ngrok.update_ssh_certificate_authority",
        "Update an SSH certificate authority's description or metadata.",
        {"ssh_ca_id": _SSH_CA_ID_PROP, **_DM_PROPS},
        required=("ssh_ca_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_ssh_certificate_authority",
        "Delete an SSH certificate authority and the private key ngrok holds for it.",
        {"ssh_ca_id": _SSH_CA_ID_PROP},
        required=("ssh_ca_id",),
        destructive=True,
    ),
    # ---- SSH credentials ---------------------------------------------------
    _cap(
        "ngrok.list_ssh_credentials",
        "List SSH public keys that can start agents over SSH.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_ssh_credential",
        "Register an SSH public key that can start tunnels over SSH.",
        {
            "public_key": {
                "type": "string",
                "description": "SSH public key in OpenSSH authorized_keys format.",
            },
            **_DM_PROPS,
            "acl": _ACL_PROP,
            "owner_id": _OWNER_ID_PROP,
        },
        required=("public_key",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_ssh_credential",
        "Fetch one SSH credential: its public key, bind ACL and owner.",
        {"ssh_credential_id": _SSH_CREDENTIAL_ID_PROP},
        required=("ssh_credential_id",),
    ),
    _cap(
        "ngrok.update_ssh_credential",
        "Update an SSH credential's description, metadata or bind ACL.",
        {"ssh_credential_id": _SSH_CREDENTIAL_ID_PROP, **_DM_PROPS, "acl": _ACL_PROP},
        required=("ssh_credential_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_ssh_credential",
        "Delete an SSH credential. That key can no longer start tunnels over SSH.",
        {"ssh_credential_id": _SSH_CREDENTIAL_ID_PROP},
        required=("ssh_credential_id",),
        destructive=True,
    ),
    # ---- SSH host certificates ---------------------------------------------
    _cap(
        "ngrok.list_ssh_host_certificates",
        "List SSH host certificates with their principals, signing CA and validity window.",
        dict(_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_ssh_host_certificate",
        "Sign an SSH host key with one of your SSH certificate authorities.",
        dict(_SSH_CERT_CREATE_PROPS),
        required=("ssh_certificate_authority_id", "public_key"),
        destructive=True,
    ),
    _cap(
        "ngrok.get_ssh_host_certificate",
        "Fetch one SSH host certificate, including the signed certificate text.",
        {"ssh_host_certificate_id": _SSH_HOST_CERT_ID_PROP},
        required=("ssh_host_certificate_id",),
    ),
    _cap(
        "ngrok.update_ssh_host_certificate",
        "Update an SSH host certificate's description or metadata.",
        {"ssh_host_certificate_id": _SSH_HOST_CERT_ID_PROP, **_DM_PROPS},
        required=("ssh_host_certificate_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_ssh_host_certificate",
        "Remove a signed SSH host certificate from the account.",
        {"ssh_host_certificate_id": _SSH_HOST_CERT_ID_PROP},
        required=("ssh_host_certificate_id",),
        destructive=True,
    ),
    # ---- SSH user certificates ---------------------------------------------
    _cap(
        "ngrok.list_ssh_user_certificates",
        "List SSH user certificates with their principals, signing CA and validity window.",
        dict(_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_ssh_user_certificate",
        "Sign an SSH user key with one of your SSH certificate authorities.",
        {
            **_SSH_CERT_CREATE_PROPS,
            "critical_options": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "SSH critical options, e.g. force-command or source-address.",
            },
            "extensions": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "SSH extensions such as permit-pty. Empty values are fine.",
            },
        },
        required=("ssh_certificate_authority_id", "public_key"),
        destructive=True,
    ),
    _cap(
        "ngrok.get_ssh_user_certificate",
        "Fetch one SSH user certificate, including the signed certificate text.",
        {"ssh_user_certificate_id": _SSH_USER_CERT_ID_PROP},
        required=("ssh_user_certificate_id",),
    ),
    _cap(
        "ngrok.update_ssh_user_certificate",
        "Update an SSH user certificate's description or metadata.",
        {"ssh_user_certificate_id": _SSH_USER_CERT_ID_PROP, **_DM_PROPS},
        required=("ssh_user_certificate_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_ssh_user_certificate",
        "Remove a signed SSH user certificate from the account.",
        {"ssh_user_certificate_id": _SSH_USER_CERT_ID_PROP},
        required=("ssh_user_certificate_id",),
        destructive=True,
    ),
    # ---- Event destinations ------------------------------------------------
    _cap(
        "ngrok.list_event_destinations",
        "List event destinations. Target credentials are removed from the response.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_event_destination",
        "Create an event destination such as Kinesis, CloudWatch, Datadog or Azure.",
        dict(_EVENT_DESTINATION_PROPS),
        required=("target",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_event_destination",
        "Fetch one event destination. Target credentials are removed.",
        {"event_destination_id": _EVENT_DESTINATION_ID_PROP},
        required=("event_destination_id",),
    ),
    _cap(
        "ngrok.update_event_destination",
        "Update an event destination's target, format or labels.",
        {
            "event_destination_id": _EVENT_DESTINATION_ID_PROP,
            **_EVENT_DESTINATION_PROPS,
        },
        required=("event_destination_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_event_destination",
        "Delete an event destination. Fails while a subscription uses it.",
        {"event_destination_id": _EVENT_DESTINATION_ID_PROP},
        required=("event_destination_id",),
        destructive=True,
    ),
    # ---- Event subscriptions -----------------------------------------------
    _cap(
        "ngrok.list_event_subscriptions",
        "List event subscriptions with their event types and destinations.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_event_subscription",
        "Subscribe event types to one or more event destinations.",
        dict(_EVENT_SUBSCRIPTION_PROPS),
        destructive=True,
    ),
    _cap(
        "ngrok.get_event_subscription",
        "Fetch one event subscription: its event types and the destinations they go to.",
        {"subscription_id": _SUBSCRIPTION_ID_PROP},
        required=("subscription_id",),
    ),
    _cap(
        "ngrok.update_event_subscription",
        "Replace an event subscription's sources, destinations or labels.",
        {"subscription_id": _SUBSCRIPTION_ID_PROP, **_EVENT_SUBSCRIPTION_PROPS},
        required=("subscription_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_event_subscription",
        "Delete an event subscription. Its events stop being delivered.",
        {"subscription_id": _SUBSCRIPTION_ID_PROP},
        required=("subscription_id",),
        destructive=True,
    ),
    # ---- Event sources -----------------------------------------------------
    _cap(
        "ngrok.list_event_sources",
        "List the event types attached to an event subscription.",
        {"subscription_id": _SUBSCRIPTION_ID_PROP},
        required=("subscription_id",),
    ),
    _cap(
        "ngrok.create_event_source",
        "Add an event type to an event subscription.",
        {"subscription_id": _SUBSCRIPTION_ID_PROP, "type": _EVENT_TYPE_PROP},
        required=("subscription_id", "type"),
        destructive=True,
    ),
    _cap(
        "ngrok.get_event_source",
        "Check that an event type is attached to an event subscription.",
        {"subscription_id": _SUBSCRIPTION_ID_PROP, "source_type": _SOURCE_TYPE_PROP},
        required=("subscription_id", "source_type"),
    ),
    _cap(
        "ngrok.delete_event_source",
        "Remove an event type from an event subscription.",
        {"subscription_id": _SUBSCRIPTION_ID_PROP, "source_type": _SOURCE_TYPE_PROP},
        required=("subscription_id", "source_type"),
        destructive=True,
    ),
    # ---- Vaults ------------------------------------------------------------
    _cap(
        "ngrok.list_vaults",
        "List secret vaults used by traffic policies.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_vault",
        "Create a vault to hold secrets for traffic policies.",
        {
            "name": {"type": "string", "description": "Unique vault name."},
            **_DM_PROPS,
        },
        required=("name",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_vault",
        "Fetch one vault: name, description and who created or last changed it.",
        {"vault_id": _VAULT_ID_PROP},
        required=("vault_id",),
    ),
    _cap(
        "ngrok.update_vault",
        "Rename a vault or change its description or metadata.",
        {
            "vault_id": _VAULT_ID_PROP,
            "name": {"type": "string", "description": "New vault name."},
            **_DM_PROPS,
        },
        required=("vault_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_vault",
        "Delete a vault and every secret in it.",
        {"vault_id": _VAULT_ID_PROP},
        required=("vault_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.list_vault_secrets",
        "List secrets in one vault. Secret values are never returned.",
        {"vault_id": _VAULT_ID_PROP, **_PAGE_PROPS},
        required=("vault_id",),
    ),
    # ---- Secrets -----------------------------------------------------------
    _cap(
        "ngrok.list_secrets",
        "List secrets across all vaults. Secret values are never returned.",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_secret",
        "Store a secret in a vault for use in traffic policies.",
        {
            "name": {
                "type": "string",
                "description": "Secret name, unique within the vault.",
            },
            "value": _SECRET_VALUE_PROP,
            "vault_id": _VAULT_ID_PROP,
            "vault_name": {
                "type": "string",
                "description": "Vault name to use instead of vault_id.",
            },
            **_DM_PROPS,
        },
        required=("name", "value"),
        destructive=True,
    ),
    _cap(
        "ngrok.get_secret",
        "Fetch one secret's metadata. The value is never returned.",
        {"secret_id": _SECRET_ID_PROP},
        required=("secret_id",),
    ),
    _cap(
        "ngrok.update_secret",
        "Change a secret's value, name, description or metadata.",
        {
            "secret_id": _SECRET_ID_PROP,
            "name": {"type": "string", "description": "New secret name."},
            "value": _SECRET_VALUE_PROP,
            **_DM_PROPS,
        },
        required=("secret_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_secret",
        "Delete a secret from its vault.",
        {"secret_id": _SECRET_ID_PROP},
        required=("secret_id",),
        destructive=True,
    ),
    # ---- Service users -----------------------------------------------------
    _cap(
        "ngrok.list_service_users",
        "List service users (non-human principals that own credentials).",
        dict(_FILTERED_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_service_user",
        "Create a service user to own API keys and authtokens.",
        dict(_USER_PROPS),
        required=("name",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_service_user",
        "Fetch one service user: name, active state and creation time.",
        {"service_user_id": _SERVICE_USER_ID_PROP},
        required=("service_user_id",),
    ),
    _cap(
        "ngrok.update_service_user",
        "Rename a service user or turn it on or off.",
        {"service_user_id": _SERVICE_USER_ID_PROP, **_USER_PROPS},
        required=("service_user_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_service_user",
        "Delete a service user and revoke the credentials it owns.",
        {"service_user_id": _SERVICE_USER_ID_PROP},
        required=("service_user_id",),
        destructive=True,
    ),
    # ---- Bot users ---------------------------------------------------------
    _cap(
        "ngrok.list_bot_users",
        "List bot users (non-human principals) with their active state.",
        dict(_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_bot_user",
        "Create a bot user to own API keys and authtokens.",
        dict(_USER_PROPS),
        required=("name",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_bot_user",
        "Fetch one bot user: name, active state and creation time.",
        {"bot_user_id": _BOT_USER_ID_PROP},
        required=("bot_user_id",),
    ),
    _cap(
        "ngrok.update_bot_user",
        "Rename a bot user or turn it on or off.",
        {"bot_user_id": _BOT_USER_ID_PROP, **_USER_PROPS},
        required=("bot_user_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_bot_user",
        "Delete a bot user and revoke the credentials it owns.",
        {"bot_user_id": _BOT_USER_ID_PROP},
        required=("bot_user_id",),
        destructive=True,
    ),
    # ---- Application sessions and users ------------------------------------
    _cap(
        "ngrok.list_app_sessions",
        "List browser sessions of users signed in through OAuth, OIDC or SAML on your endpoints.",
        dict(_PAGE_PROPS),
    ),
    _cap(
        "ngrok.get_app_session",
        "Fetch one application session: user, endpoint, last activity and expiry.",
        {"app_session_id": _APP_SESSION_ID_PROP},
        required=("app_session_id",),
    ),
    _cap(
        "ngrok.delete_app_session",
        "Sign out one application session.",
        {"app_session_id": _APP_SESSION_ID_PROP},
        required=("app_session_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.list_app_users",
        "List users who signed in through OAuth, OIDC or SAML on your endpoints.",
        dict(_PAGE_PROPS),
    ),
    _cap(
        "ngrok.get_app_user",
        "Fetch one application user: identity provider, email and last login.",
        {"app_user_id": _APP_USER_ID_PROP},
        required=("app_user_id",),
    ),
    _cap(
        "ngrok.delete_app_user",
        "Delete an application user and sign out all of their sessions.",
        {"app_user_id": _APP_USER_ID_PROP},
        required=("app_user_id",),
        destructive=True,
    ),
    # ---- AI gateway API keys -----------------------------------------------
    _cap(
        "ngrok.list_ai_gateway_api_keys",
        "List AI gateway API keys (metadata only; tokens are not returned).",
        dict(_PAGE_PROPS),
    ),
    _cap(
        "ngrok.create_ai_gateway_api_key",
        "Mint an AI gateway API key for an endpoint. The token is shown once in this response.",
        {
            "endpoint_id": _ENDPOINT_ID_PROP,
            **_DM_PROPS,
            "provider_keys": {
                "type": "array",
                "description": "Upstream provider keys to attach to the new key.",
                "items": {
                    "type": "object",
                    "properties": {
                        "provider_id": {
                            "type": "string",
                            "description": "AI provider, e.g. openai or anthropic.",
                        },
                        "name": {
                            "type": "string",
                            "description": "Label for this provider key.",
                        },
                        "value": {
                            "type": "string",
                            "description": "Provider API key. It is write-only and never returned.",
                        },
                        **_DM_PROPS,
                    },
                    "required": ["provider_id", "name", "value"],
                },
            },
        },
        required=("endpoint_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.get_ai_gateway_api_key",
        "Fetch one AI gateway API key's metadata. The token is not returned.",
        {"ai_gateway_api_key_id": _AI_KEY_ID_PROP},
        required=("ai_gateway_api_key_id",),
    ),
    _cap(
        "ngrok.update_ai_gateway_api_key",
        "Update an AI gateway API key's endpoint, description or metadata.",
        {
            "ai_gateway_api_key_id": _AI_KEY_ID_PROP,
            "endpoint_id": _ENDPOINT_ID_PROP,
            **_DM_PROPS,
        },
        required=("ai_gateway_api_key_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_ai_gateway_api_key",
        "Revoke an AI gateway API key.",
        {"ai_gateway_api_key_id": _AI_KEY_ID_PROP},
        required=("ai_gateway_api_key_id",),
        destructive=True,
    ),
    # ---- AI gateway provider keys ------------------------------------------
    _cap(
        "ngrok.list_ai_gateway_provider_keys",
        "List upstream AI provider keys. Values are never returned.",
        {"ai_gateway_api_key_id": _AI_KEY_ID_PROP, **_PAGE_PROPS},
    ),
    _cap(
        "ngrok.create_ai_gateway_provider_key",
        "Attach an upstream AI provider key to an AI gateway API key.",
        {
            "ai_gateway_api_key_id": _AI_KEY_ID_PROP,
            "provider_id": {
                "type": "string",
                "description": "AI provider, e.g. openai or anthropic.",
            },
            "value": {
                "type": "string",
                "description": "Provider API key. It is write-only and never returned.",
            },
            **_DM_PROPS,
        },
        required=("ai_gateway_api_key_id", "provider_id", "value"),
        destructive=True,
    ),
    _cap(
        "ngrok.get_ai_gateway_provider_key",
        "Fetch one AI provider key's metadata and redacted display name.",
        {"provider_key_id": _PROVIDER_KEY_ID_PROP},
        required=("provider_key_id",),
    ),
    _cap(
        "ngrok.update_ai_gateway_provider_key",
        "Update an AI provider key's description or metadata.",
        {"provider_key_id": _PROVIDER_KEY_ID_PROP, **_DM_PROPS},
        required=("provider_key_id",),
        destructive=True,
    ),
    _cap(
        "ngrok.delete_ai_gateway_provider_key",
        "Remove an AI provider key from its AI gateway API key.",
        {"provider_key_id": _PROVIDER_KEY_ID_PROP},
        required=("provider_key_id",),
        destructive=True,
    ),
]
