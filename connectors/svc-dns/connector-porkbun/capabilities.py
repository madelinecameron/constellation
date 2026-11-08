"""Porkbun connector capability declarations.

Porkbun uses an API key + secret key pair (FlowAPIKey) — no OAuth scopes.
``required_scopes`` and ``scope_options`` are left empty; capability-level
deny is the permissioning lever. Destructive operations are flagged via
``destructive: True`` (advisory metadata for the agent).
"""

DNS_RECORD_TYPES = [
    "A",
    "AAAA",
    "CNAME",
    "MX",
    "TXT",
    "NS",
    "SRV",
    "TLSA",
    "CAA",
    "ALIAS",
    "HTTPS",
    "SVCB",
    "SSHFP",
    "DS",
]


def _domain_prop():
    return {
        "type": "string",
        "description": "Porkbun-managed domain (FQDN, e.g. example.com)",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain",
    }


def _record_id_prop():
    return {
        "type": "string",
        "description": "DNS record ID (per-domain)",
        "x-enum-from": "porkbun.list_dns_records",
        "x-enum-from-args": {"domain": "$param:domain"},
        "x-enum-value-path": "$.records[*].id",
        "x-enum-label-path": "$.records[*].name",
        "x-enum-depends-on": ["domain"],
    }


def _forward_id_prop():
    return {
        "type": "string",
        "description": "URL forwarding rule ID (per-domain)",
        "x-enum-from": "porkbun.get_url_forward",
        "x-enum-from-args": {"domain": "$param:domain"},
        "x-enum-value-path": "$.forwards[*].id",
        "x-enum-label-path": "$.forwards[*].subdomain",
        "x-enum-depends-on": ["domain"],
    }


_RECORD_TYPE_PROP = {
    "type": "string",
    "enum": DNS_RECORD_TYPES,
    "description": "DNS record type",
}


def _external_domain_prop(description):
    return {"type": "string", "description": description}


def _cost_prop(description):
    return {"type": "integer", "minimum": 0, "description": description}


def _idempotency_prop():
    return {
        "type": "string",
        "minLength": 1,
        "maxLength": 255,
        "description": "Unique key such as a UUID; reuse it only to retry this exact request",
    }


def _webhook_id_prop():
    return {
        "type": "integer",
        "description": "Webhook endpoint ID from porkbun.list_webhooks",
        "x-enum-from": "porkbun.list_webhooks",
        "x-enum-value-path": "$.endpoints[*].id",
        "x-enum-label-path": "$.endpoints[*].url",
    }


def _hosting_path_prop(description):
    return {"type": "string", "minLength": 1, "description": description}


def _cap(capability_id, description, properties=None, required=None, destructive=False):
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "porkbun",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _snapshot_id_prop():
    return {
        "type": "integer",
        "description": "Restore point ID from porkbun.list_dns_restore_points",
        "x-enum-from": "porkbun.list_dns_restore_points",
        "x-enum-from-args": {"domain": "$param:domain"},
        "x-enum-value-path": "$.restore_points[*].id",
        "x-enum-label-path": "$.restore_points[*].takenAt",
        "x-enum-depends-on": ["domain"],
    }


def _mailbox_id_prop():
    return {
        "type": "integer",
        "description": "Mailbox ID from porkbun.list_mailboxes",
        "x-enum-from": "porkbun.list_mailboxes",
        "x-enum-from-args": {"domain": "$param:domain"},
        "x-enum-value-path": "$.mailboxes[*].id",
        "x-enum-label-path": "$.mailboxes[*].status",
        "x-enum-depends-on": ["domain"],
    }


def _delivery_id_prop():
    return {
        "type": "integer",
        "description": "Delivery ID from porkbun.list_webhook_deliveries",
        "x-enum-from": "porkbun.list_webhook_deliveries",
        "x-enum-value-path": "$.deliveries[*].id",
        "x-enum-label-path": "$.deliveries[*].eventType",
    }


def _webhook_events_prop():
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": "Event types from porkbun.list_webhook_event_types; omit or use * for all",
    }


_DRY_RUN_PROP = {
    "type": "boolean",
    "description": "Validate and preview only; nothing is changed or charged",
}

_NOTES_PROP = {
    "type": "string",
    "description": "Private note stored with the record, not served in DNS",
}

_AGREE_TERMS_PROP = {
    "type": "string",
    "enum": ["yes"],
    "description": "Set to yes to accept the Porkbun terms for this purchase",
}

_DATE_PROP = {
    "type": "string",
    "description": "Date or date-time in UTC, such as 2026-01-31",
}

_LIST_DOMAINS_FILTERS = {
    "domain": {"type": "string", "description": "Exact domain name to match"},
    "nameContains": {
        "type": "string",
        "description": "Case-insensitive substring of the domain",
    },
    "tlds": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only these TLDs, without the leading dot",
    },
    "expiringWithinDays": {
        "type": "integer",
        "minimum": 0,
        "description": "Only domains expiring within this many days",
    },
    "addedAfter": {
        **_DATE_PROP,
        "description": "Only domains added to Porkbun on or after this UTC date",
    },
    "addedBefore": {
        **_DATE_PROP,
        "description": "Only domains added to Porkbun before this UTC date",
    },
    "createdAfter": {
        **_DATE_PROP,
        "description": "Only domains created at the registry on or after this UTC date",
    },
    "createdBefore": {
        **_DATE_PROP,
        "description": "Only domains created at the registry before this UTC date",
    },
    "expiresAfter": {
        **_DATE_PROP,
        "description": "Only domains expiring on or after this UTC date",
    },
    "expiresBefore": {
        **_DATE_PROP,
        "description": "Only domains expiring before this UTC date",
    },
    "autoRenew": {
        "type": "string",
        "enum": ["yes", "no"],
        "description": "Only domains with auto-renew on (yes) or off (no)",
    },
    "apiAccess": {
        "type": "string",
        "enum": ["yes", "no"],
        "description": "Only domains with API access on (yes) or off (no)",
    },
    "sortName": {
        "type": "string",
        "enum": ["domain", "tld", "create_date", "added_date", "expire_date"],
        "description": "Field to sort by; defaults to expire_date",
    },
    "sortDirection": {
        "type": "string",
        "enum": ["asc", "desc"],
        "description": "Sort direction; defaults to asc",
    },
}

_GLUE_SUBDOMAIN_PROP = {
    "type": "string",
    "description": "Nameserver label under the domain, such as ns1 for ns1.example.com",
}

_GLUE_IPS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "description": "IPv4 and IPv6 addresses for the nameserver host",
}

_CONTACT_PROP = {
    "type": "object",
    "description": "Contact fields as returned by porkbun.get_domain_contacts",
    "additionalProperties": True,
}

_MAILBOX_ADDRESS_PROP = {
    "type": "string",
    "description": "Mailbox name before the @, or the full address at this domain",
}

_MAILBOX_PASSWORD_PROP = {
    "type": "string",
    "minLength": 12,
    "maxLength": 72,
    "description": "Mailbox password with upper, lower, digit and symbol; generated if omitted",
}

_CONFIRM_DNS_PROP = {
    "type": "boolean",
    "description": "Accept the MX and SPF changes a previous DNS_CHANGE_CONFIRMATION_REQUIRED error listed",
}


_ON_OFF_PROP = {
    "type": "string",
    "enum": ["on", "off"],
    "description": "Turn the setting on or off",
}

_CLOUDFLARE_RECORD_ID_PROP = {
    "type": "string",
    "description": "Cloudflare record ID from porkbun.cloudflare_list_records",
}

_CLOUDFLARE_RECORD_PROPS = {
    "type": {
        "type": "string",
        "description": "Record type, such as A, AAAA, CNAME, TXT, MX, NS, SRV or CAA",
    },
    "name": {
        "type": "string",
        "description": "@ for the apex, a label such as www, or a full hostname",
    },
    "content": {
        "type": "string",
        "description": "Record value for plain types such as A or TXT",
    },
    "ttl": {
        "type": "integer",
        "minimum": 1,
        "maximum": 86400,
        "description": "1 for automatic, else 60 to 86400 seconds",
    },
    "priority": {
        "type": "integer",
        "minimum": 0,
        "description": "MX priority; lower is preferred",
    },
    "proxied": {
        "type": "boolean",
        "description": "Proxy through Cloudflare; A, AAAA and CNAME only",
    },
    "comment": {
        "type": "string",
        "maxLength": 100,
        "description": "Note stored on the record",
    },
    "data": {
        "type": "object",
        "additionalProperties": True,
        "description": "Structured value for SRV, CAA, TLSA and similar types instead of content",
    },
    "dryRun": _DRY_RUN_PROP,
}


CAPABILITIES = [
    {
        "capability_id": "porkbun.ping",
        "provider": "porkbun",
        "description": "Verify Porkbun credentials and return the caller's public IP",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "porkbun.list_domains",
        "provider": "porkbun",
        "description": "List domains in the Porkbun account (1000 per page)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Pagination cursor (0-indexed)",
                },
                "includeLabels": {
                    "type": "string",
                    "enum": ["yes", "no"],
                    "description": "Include user-defined labels on each domain",
                },
                **_LIST_DOMAINS_FILTERS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.get_domain_nameservers",
        "provider": "porkbun",
        "description": "Fetch the nameservers configured on a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {"domain": _domain_prop()},
            "required": ["domain"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.update_domain_nameservers",
        "provider": "porkbun",
        "description": "Replace the nameserver list on a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "ns": {
                    "type": "array",
                    "items": {"type": "string", "format": "hostname"},
                    "minItems": 2,
                    "maxItems": 13,
                    "description": "Replacement nameserver hostnames (2-13)",
                },
                "dryRun": _DRY_RUN_PROP,
            },
            "required": ["domain", "ns"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.list_dns_records",
        "provider": "porkbun",
        "description": "List all DNS records on a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {"domain": _domain_prop()},
            "required": ["domain"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.get_dns_record",
        "provider": "porkbun",
        "description": "Fetch a single DNS record by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "record_id": _record_id_prop(),
            },
            "required": ["domain", "record_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.list_dns_records_by_type",
        "provider": "porkbun",
        "description": "List DNS records filtered by type (and optional subdomain)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "type": _RECORD_TYPE_PROP,
                "subdomain": {
                    "type": "string",
                    "description": "Optional subdomain label (omit for apex)",
                },
            },
            "required": ["domain", "type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.create_dns_record",
        "provider": "porkbun",
        "description": "Create a DNS record on a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "name": {
                    "type": "string",
                    "description": "Subdomain without the apex. Empty/omitted = apex.",
                },
                "type": _RECORD_TYPE_PROP,
                "content": {"type": "string", "description": "Record value"},
                "ttl": {
                    "type": "integer",
                    "minimum": 600,
                    "default": 600,
                    "description": "TTL in seconds (Porkbun minimum is 600)",
                },
                "prio": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "MX/SRV priority",
                },
                "notes": _NOTES_PROP,
                "dryRun": _DRY_RUN_PROP,
            },
            "required": ["domain", "type", "content"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.update_dns_record",
        "provider": "porkbun",
        "description": "Update a DNS record by ID (full replacement)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "record_id": _record_id_prop(),
                "name": {"type": "string"},
                "type": _RECORD_TYPE_PROP,
                "content": {"type": "string"},
                "ttl": {"type": "integer", "minimum": 600, "default": 600},
                "prio": {"type": "integer", "minimum": 0},
                "notes": _NOTES_PROP,
                "dryRun": _DRY_RUN_PROP,
            },
            "required": ["domain", "record_id", "type", "content"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.update_dns_records_by_type",
        "provider": "porkbun",
        "description": "Update every record matching (name, type) on a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "type": _RECORD_TYPE_PROP,
                "subdomain": {"type": "string"},
                "content": {"type": "string"},
                "ttl": {"type": "integer", "minimum": 600, "default": 600},
                "prio": {"type": "integer", "minimum": 0},
                "notes": _NOTES_PROP,
                "dryRun": _DRY_RUN_PROP,
            },
            "required": ["domain", "type", "content"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.delete_dns_record",
        "provider": "porkbun",
        "description": "Delete a DNS record by ID (destructive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "record_id": _record_id_prop(),
                "dryRun": _DRY_RUN_PROP,
            },
            "required": ["domain", "record_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "porkbun.delete_dns_records_by_type",
        "provider": "porkbun",
        "description": "Delete every record matching (name, type) on a domain (destructive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "type": _RECORD_TYPE_PROP,
                "subdomain": {"type": "string"},
                "dryRun": _DRY_RUN_PROP,
            },
            "required": ["domain", "type"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "porkbun.get_url_forward",
        "provider": "porkbun",
        "description": "List HTTP URL forwarding rules on a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {"domain": _domain_prop()},
            "required": ["domain"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.add_url_forward",
        "provider": "porkbun",
        "description": "Create an HTTP URL forwarding rule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "subdomain": {
                    "type": "string",
                    "description": "Optional subdomain (omit/empty for apex)",
                },
                "location": {
                    "type": "string",
                    "format": "uri",
                    "description": "Destination URL",
                },
                "type": {
                    "type": "string",
                    "enum": ["temporary", "permanent", "masked"],
                    "description": "Redirect type",
                },
                "redirectType": {
                    "type": "string",
                    "enum": ["301", "302", "307", "masked"],
                    "description": "Exact redirect code; overrides type when set",
                },
                "includePath": {
                    "type": "string",
                    "enum": ["yes", "no"],
                    "description": "Append the original request path to the destination",
                },
                "wildcard": {
                    "type": "string",
                    "enum": ["yes", "no"],
                    "description": "Match all subdomains",
                },
            },
            "required": [
                "domain",
                "location",
                "type",
                "includePath",
                "wildcard",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.delete_url_forward",
        "provider": "porkbun",
        "description": "Delete a URL forwarding rule by ID (destructive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "forward_id": _forward_id_prop(),
            },
            "required": ["domain", "forward_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "porkbun.list_dnssec_records",
        "provider": "porkbun",
        "description": "Fetch DNSSEC DS records on a domain (only meaningful for external DNS)",
        "parameter_schema": {
            "type": "object",
            "properties": {"domain": _domain_prop()},
            "required": ["domain"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.create_dnssec_record",
        "provider": "porkbun",
        "description": "Add a DNSSEC DS record for a domain using external DNS",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "keyTag": {"type": "string"},
                "alg": {"type": "string"},
                "digestType": {"type": "string"},
                "digest": {"type": "string"},
                "maxSigLife": {"type": "string"},
                "keyDataFlags": {"type": "string"},
                "keyDataProtocol": {"type": "string"},
                "keyDataAlgo": {"type": "string"},
                "keyDataPubKey": {"type": "string"},
            },
            "required": ["domain", "keyTag", "alg", "digestType", "digest"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.delete_dnssec_record",
        "provider": "porkbun",
        "description": "Delete a DNSSEC DS record by key tag (destructive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": _domain_prop(),
                "keyTag": {
                    "type": "string",
                    "description": "Key tag of the DS record to delete (from porkbun.list_dnssec_records)",
                    "x-enum-from": "porkbun.list_dnssec_records",
                    "x-enum-from-args": {"domain": "$param:domain"},
                    "x-enum-value-path": "$.records[*].keyTag",
                    "x-enum-label-path": "$.records[*].keyTag",
                    "x-enum-depends-on": ["domain"],
                },
            },
            "required": ["domain", "keyTag"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "porkbun.get_ssl_bundle",
        "provider": "porkbun",
        "description": "Retrieve Porkbun's free Let's Encrypt SSL bundle for a domain (privileged data)",
        "parameter_schema": {
            "type": "object",
            "properties": {"domain": _domain_prop()},
            "required": ["domain"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.get_tld_pricing",
        "provider": "porkbun",
        "description": "Look up Porkbun's per-TLD registration/renewal/transfer pricing (USD)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tld": {
                    "type": "string",
                    "description": "Single TLD to price, such as io. Omit for all TLDs.",
                },
                "tlds": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Several TLDs to price, such as com and net. Omit for all TLDs.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "porkbun.check_domain_availability",
        "provider": "porkbun",
        "description": "Check whether a domain is registrable and at what price (USD)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Full FQDN to check, e.g. example.com",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": [],
    },
    _cap(
        "porkbun.get_ip",
        "Return the caller's public IP address as Porkbun sees it",
    ),
    _cap(
        "porkbun.get_domain",
        "Fetch one domain's metadata (expiry, lock, privacy, auto-renew, API access)",
        {
            "domain": _domain_prop(),
            "includeLabels": {
                "type": "string",
                "enum": ["yes", "no"],
                "description": "Include user-defined labels on the domain",
            },
        },
        ["domain"],
    ),
    _cap(
        "porkbun.update_auto_renew",
        "Turn auto-renew on or off for one or more domains",
        {
            "domain": _domain_prop(),
            "status": {
                "type": "string",
                "enum": ["on", "off"],
                "description": "Auto-renew setting to apply",
            },
            "domains": {
                "type": "array",
                "items": {"type": "string"},
                "description": "More domains from porkbun.list_domains to update in the same call",
            },
        },
        ["domain", "status"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_glue_records",
        "List glue records (nameserver host objects) registered under a domain",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.create_glue_record",
        "Create a glue record so a nameserver can live under the domain itself",
        {
            "domain": _domain_prop(),
            "subdomain": _GLUE_SUBDOMAIN_PROP,
            "ips": _GLUE_IPS_PROP,
        },
        ["domain", "subdomain", "ips"],
        destructive=True,
    ),
    _cap(
        "porkbun.update_glue_record",
        "Replace the IP addresses on a glue record",
        {
            "domain": _domain_prop(),
            "subdomain": {
                **_GLUE_SUBDOMAIN_PROP,
                "description": "Glue host label from porkbun.list_glue_records, such as ns1",
            },
            "ips": _GLUE_IPS_PROP,
        },
        ["domain", "subdomain", "ips"],
        destructive=True,
    ),
    _cap(
        "porkbun.delete_glue_record",
        "Delete a glue record (destructive)",
        {
            "domain": _domain_prop(),
            "subdomain": {
                **_GLUE_SUBDOMAIN_PROP,
                "description": "Glue host label from porkbun.list_glue_records, such as ns1",
            },
        },
        ["domain", "subdomain"],
        destructive=True,
    ),
    _cap(
        "porkbun.get_domain_contacts",
        "Fetch a domain's registrant, admin, tech and billing contacts",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.update_domain_contacts",
        "Edit a domain's contacts; registrant changes may start a registry lock",
        {
            "domain": _domain_prop(),
            "contacts": {
                "type": "object",
                "description": "Roles to change (registrant, admin, tech, billing), each a contact object",
                "properties": {
                    "registrant": _CONTACT_PROP,
                    "admin": _CONTACT_PROP,
                    "tech": _CONTACT_PROP,
                    "billing": _CONTACT_PROP,
                },
                "additionalProperties": False,
            },
            "contact": {
                **_CONTACT_PROP,
                "description": "One contact applied to all four roles; use instead of contacts",
            },
            "addressValidationChoice": {
                "type": "string",
                "enum": ["accept_suggestion", "use_as_entered"],
                "description": "Answer to an ADDRESS_VALIDATION_REQUIRED error from a previous call",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.check_domains",
        "Check availability and pricing for up to 25 domains at once",
        {
            "domains": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 25,
                "description": "Full domain names to check, such as example.com",
            },
        },
        ["domains"],
    ),
    _cap(
        "porkbun.get_registration_requirements",
        "Show whether a TLD can be registered over the API and what it requires",
        {
            "tld": {
                "type": "string",
                "description": "TLD without the leading dot, such as com or us",
            },
        },
        ["tld"],
    ),
    _cap(
        "porkbun.register_domain",
        "Register a new domain, paid from Porkbun account credit (charges money)",
        {
            "domain": _external_domain_prop("Domain to register, such as example.com"),
            "cost": _cost_prop(
                "Cents: check_domain_availability price x 100 x minDuration; 0 only with dryRun"
            ),
            "agreeToTerms": _AGREE_TERMS_PROP,
            "idnLanguage": {
                "type": "string",
                "description": "IDN language code from an IDN_LANGUAGE_REQUIRED error",
            },
            "whoisPrivacy": {
                "type": "boolean",
                "description": "Override the account's default WHOIS privacy setting",
            },
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["domain", "cost", "agreeToTerms", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "porkbun.renew_domain",
        "Renew a domain for its minimum term, paid from account credit (charges money)",
        {
            "domain": _domain_prop(),
            "cost": _cost_prop(
                "Cents: check_domain_availability additional.renewal.price x 100; 0 only with dryRun"
            ),
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["domain", "cost", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "porkbun.transfer_domain",
        "Start an inbound transfer to Porkbun, paid from account credit (charges money)",
        {
            "domain": _external_domain_prop(
                "Domain to transfer in, such as example.com"
            ),
            "authCode": {
                "type": "string",
                "description": "EPP auth code issued by the current registrar",
            },
            "cost": _cost_prop(
                "Cents: check_domain_availability additional.transfer.price x 100; 0 only with dryRun"
            ),
            "holdForDnsSetup": {
                "type": "boolean",
                "description": "Hold the transfer so DNS can be loaded first; release with start_transfer",
            },
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["domain", "authCode", "cost", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_transfers",
        "List the account's active inbound domain transfers",
    ),
    _cap(
        "porkbun.get_transfer",
        "Fetch the latest transfer record for a domain",
        {
            "domain": {
                "type": "string",
                "description": "Domain being transferred, from porkbun.list_transfers",
                "x-enum-from": "porkbun.list_transfers",
                "x-enum-value-path": "$.transfers[*].domain",
                "x-enum-label-path": "$.transfers[*].domain",
            },
        },
        ["domain"],
    ),
    _cap(
        "porkbun.get_transfer_setup",
        "Show where a held transfer stands and the next step to take",
        {
            "domain": _external_domain_prop(
                "Domain being transferred, from porkbun.list_transfers"
            ),
        },
        ["domain"],
    ),
    _cap(
        "porkbun.prepare_transfer",
        "Create the Porkbun DNS zone for a transfer held for DNS setup",
        {
            "domain": _external_domain_prop(
                "Domain being transferred, from porkbun.list_transfers"
            ),
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.start_transfer",
        "Release a held transfer to the registry",
        {
            "domain": _external_domain_prop(
                "Domain being transferred, from porkbun.list_transfers"
            ),
            "force": {
                "type": "boolean",
                "description": "Release even though the Porkbun DNS zone is empty",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.cancel_transfer",
        "Cancel a pending inbound transfer and refund it (destructive)",
        {
            "domain": _external_domain_prop(
                "Domain being transferred, from porkbun.list_transfers"
            ),
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.update_transfer_auth_code",
        "Replace the auth code on a stalled inbound transfer and re-queue it",
        {
            "domain": _external_domain_prop(
                "Domain being transferred, from porkbun.list_transfers"
            ),
            "authCode": {
                "type": "string",
                "description": "New EPP auth code issued by the current registrar",
            },
        },
        ["domain", "authCode"],
        destructive=True,
    ),
    _cap(
        "porkbun.preflight_dns",
        "Check whether a nameserver move, transfer out or DNSSEC change will break a domain",
        {
            "domain": _domain_prop(),
            "intent": {
                "type": "string",
                "enum": [
                    "general",
                    "move-nameservers",
                    "transfer-out",
                    "enable-dnssec",
                ],
                "description": "The change you are about to make; defaults to general",
            },
        },
        ["domain"],
    ),
    _cap(
        "porkbun.scan_dns",
        "Read the records a domain's live nameservers publish, without writing anything",
        {"domain": _external_domain_prop("Domain to scan, such as example.com")},
        ["domain"],
    ),
    _cap(
        "porkbun.import_dns_records",
        "Bulk-create DNS records; omit records to import what a DNS scan finds",
        {
            "domain": _domain_prop(),
            "records": {
                "type": "array",
                "minItems": 1,
                "maxItems": 500,
                "description": "Records to create, each with name, type, content, ttl and prio",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Subdomain, empty for apex",
                        },
                        "type": _RECORD_TYPE_PROP,
                        "content": {"type": "string", "description": "Record value"},
                        "ttl": {"type": "integer", "description": "TTL in seconds"},
                        "prio": {"type": "integer", "description": "MX/SRV priority"},
                    },
                    "required": ["type", "content"],
                },
            },
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_dns_restore_points",
        "List saved restore points for a domain's DNS zone, newest first",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.diff_dns_restore_point",
        "Compare a DNS restore point with the live zone",
        {"domain": _domain_prop(), "snapshot_id": _snapshot_id_prop()},
        ["domain", "snapshot_id"],
    ),
    _cap(
        "porkbun.restore_dns",
        "Put back records from a DNS restore point; prune also deletes newer records",
        {
            "domain": _domain_prop(),
            "snapshot_id": _snapshot_id_prop(),
            "prune": {
                "type": "boolean",
                "description": "Also delete live records that are not in the restore point",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain", "snapshot_id"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_email_forwards",
        "List email forwards on a domain and the forwarding limits",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.add_email_forward",
        "Forward an address at the domain to another mailbox; may set MX and SPF",
        {
            "domain": _domain_prop(),
            "address": {
                "type": "string",
                "description": "Address to forward: the part before the @ or the full address",
            },
            "forwardTo": {
                "type": "string",
                "format": "email",
                "description": "Mailbox that receives the forwarded mail",
            },
            "confirmDnsChanges": _CONFIRM_DNS_PROP,
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain", "address", "forwardTo"],
        destructive=True,
    ),
    _cap(
        "porkbun.delete_email_forward",
        "Delete one email forward (destructive)",
        {
            "domain": _domain_prop(),
            "address": {
                "type": "string",
                "description": "Forwarded address from porkbun.list_email_forwards",
                "x-enum-from": "porkbun.list_email_forwards",
                "x-enum-from-args": {"domain": "$param:domain"},
                "x-enum-value-path": "$.forwards[*].address",
                "x-enum-label-path": "$.forwards[*].address",
                "x-enum-depends-on": ["domain"],
            },
            "forwardTo": {
                "type": "string",
                "description": "Destination mailbox of that forward, from porkbun.list_email_forwards",
            },
        },
        ["domain", "address", "forwardTo"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_mailboxes",
        "List email hosting mailboxes on a domain, with price and client settings",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.setup_mailbox",
        "Give a paid or trial mailbox its address; generated passwords are not returned",
        {
            "domain": _domain_prop(),
            "address": _MAILBOX_ADDRESS_PROP,
            "password": _MAILBOX_PASSWORD_PROP,
            "mailboxId": _mailbox_id_prop(),
            "confirmDnsChanges": _CONFIRM_DNS_PROP,
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain", "address"],
        destructive=True,
    ),
    _cap(
        "porkbun.create_mailbox",
        "Buy and set up an email hosting mailbox for a year (charges money)",
        {
            "domain": _domain_prop(),
            "address": _MAILBOX_ADDRESS_PROP,
            "password": _MAILBOX_PASSWORD_PROP,
            "cost": _cost_prop(
                "Exact price in US cents from porkbun.list_mailboxes; 0 only with dryRun"
            ),
            "agreeToTerms": _AGREE_TERMS_PROP,
            "confirmDnsChanges": _CONFIRM_DNS_PROP,
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["domain", "address", "cost", "agreeToTerms", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "porkbun.renew_mailbox",
        "Add a year to an email hosting mailbox now (charges money)",
        {
            "domain": _domain_prop(),
            "mailboxId": _mailbox_id_prop(),
            "address": {
                **_MAILBOX_ADDRESS_PROP,
                "description": "Mailbox address from porkbun.list_mailboxes; use instead of mailboxId",
            },
            "cost": _cost_prop(
                "Exact price in US cents from porkbun.list_mailboxes; 0 only with dryRun"
            ),
            "agreeToTerms": _AGREE_TERMS_PROP,
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["domain", "cost", "agreeToTerms", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "porkbun.set_email_password",
        "Set the password of an email hosting mailbox",
        {
            "emailAddress": {
                "type": "string",
                "format": "email",
                "description": "Full mailbox address from porkbun.list_mailboxes",
            },
            "password": {
                **_MAILBOX_PASSWORD_PROP,
                "description": "New password with upper, lower, digit and symbol",
            },
        },
        ["emailAddress", "password"],
        destructive=True,
    ),
    _cap(
        "porkbun.get_account_balance",
        "Get the account's prepaid credit balance in US cents",
    ),
    _cap(
        "porkbun.get_api_settings",
        "Get API spend limits and this month's API spend",
    ),
    _cap(
        "porkbun.list_invoices",
        "List the account's invoices, newest first",
        {
            "year": {
                "type": "integer",
                "description": "Only invoices from this year, such as 2026",
            },
            "start": {
                "type": "integer",
                "minimum": 0,
                "description": "Offset for paging",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "description": "Invoices per page",
            },
        },
    ),
    _cap(
        "porkbun.get_invoice",
        "Fetch one invoice with its lines and totals",
        {
            "order_id": {
                "type": "integer",
                "description": "Invoice (order) ID from porkbun.list_invoices",
                "x-enum-from": "porkbun.list_invoices",
                "x-enum-value-path": "$.invoices[*].id",
                "x-enum-label-path": "$.invoices[*].date",
            },
        },
        ["order_id"],
    ),
    _cap(
        "porkbun.get_auto_topup",
        "Read the account's auto top-up settings",
    ),
    _cap(
        "porkbun.update_auto_topup",
        "Set the top-up amount and turn automatic top-up of credit on or off",
        {
            "enabled": {
                "type": "boolean",
                "description": "Turn automatic top-up on or off",
            },
            "threshold": {
                "type": "integer",
                "minimum": 0,
                "description": "Balance in US cents below which a top-up fires; needed to enable",
            },
            "amount": {
                "type": "integer",
                "minimum": 500,
                "maximum": 50000,
                "description": "Amount each top-up adds, in US cents",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        destructive=True,
    ),
    _cap(
        "porkbun.topup_account",
        "Charge the saved payment method and add account credit (charges money)",
        {
            "amount": {
                "type": "integer",
                "minimum": 500,
                "maximum": 50000,
                "description": "Amount in US cents; omit to use the configured top-up amount",
            },
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["idempotency_key"],
        destructive=True,
    ),
    _cap(
        "porkbun.create_crypto_topup",
        "Open a Coinbase USDC checkout to add account credit; nothing is charged yet",
        {
            "amount": {
                "type": "integer",
                "minimum": 100,
                "maximum": 50000,
                "description": "Checkout amount in US cents",
            },
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["amount"],
        destructive=True,
    ),
    _cap(
        "porkbun.get_crypto_topup_status",
        "Check whether a USDC top-up checkout was paid and credited",
        {
            "checkout_id": {
                "type": "string",
                "description": "checkoutId returned by porkbun.create_crypto_topup",
            },
        },
        ["checkout_id"],
    ),
    _cap(
        "porkbun.create_account_invite",
        "Create a one-time invite link for someone to open a Porkbun account",
        {
            "email": {
                "type": "string",
                "format": "email",
                "description": "Email to pre-fill on the sign-up form",
            },
            "returnUrl": {
                "type": "string",
                "format": "uri",
                "description": "HTTPS URL to send the user to after sign-up",
            },
        },
        destructive=True,
    ),
    _cap(
        "porkbun.get_account_invite_status",
        "Check whether an account invite was used",
        {
            "token": {
                "type": "string",
                "description": "invite_token returned by porkbun.create_account_invite",
            },
        },
        ["token"],
    ),
    _cap(
        "porkbun.send_phone_verification",
        "Text or call a verification code to the account's phone number",
        {
            "channel": {
                "type": "string",
                "enum": ["sms", "call"],
                "description": "How to deliver the code; defaults to sms",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        destructive=True,
    ),
    _cap(
        "porkbun.confirm_phone_verification",
        "Confirm the account's phone number with the code that was sent",
        {
            "code": {
                "type": "string",
                "description": "Code the account holder received by phone",
            }
        },
        ["code"],
        destructive=True,
    ),
    _cap(
        "porkbun.send_email_verification",
        "Email a verification code to the account's email address",
        destructive=True,
    ),
    _cap(
        "porkbun.confirm_email_verification",
        "Confirm the account's email address with the emailed code",
        {
            "code": {
                "type": "string",
                "description": "Code from the Porkbun verification email",
            }
        },
        ["code"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_webhook_event_types",
        "List the event types a webhook can subscribe to",
    ),
    _cap(
        "porkbun.list_webhooks",
        "List webhook endpoints and their delivery health (signing secrets removed)",
    ),
    _cap(
        "porkbun.get_webhook",
        "Fetch one webhook endpoint (signing secret removed)",
        {"webhook_id": _webhook_id_prop()},
        ["webhook_id"],
    ),
    _cap(
        "porkbun.create_webhook",
        "Register an HTTPS webhook endpoint; read its secret on porkbun.com",
        {
            "url": {
                "type": "string",
                "format": "uri",
                "description": "Public HTTPS URL on port 443 that receives signed events",
            },
            "events": _webhook_events_prop(),
        },
        ["url"],
        destructive=True,
    ),
    _cap(
        "porkbun.update_webhook",
        "Change a webhook's URL, events or status",
        {
            "webhook_id": _webhook_id_prop(),
            "url": {
                "type": "string",
                "format": "uri",
                "description": "New public HTTPS URL on port 443",
            },
            "events": _webhook_events_prop(),
            "status": {
                "type": "string",
                "enum": ["ACTIVE", "DISABLED"],
                "description": "DISABLED pauses deliveries; ACTIVE resumes them",
            },
        },
        ["webhook_id"],
        destructive=True,
    ),
    _cap(
        "porkbun.rotate_webhook_secret",
        "Replace a webhook's signing secret; the new one is not returned (destructive)",
        {"webhook_id": _webhook_id_prop()},
        ["webhook_id"],
        destructive=True,
    ),
    _cap(
        "porkbun.test_webhook",
        "Send a webhook.test event to an active endpoint",
        {"webhook_id": _webhook_id_prop()},
        ["webhook_id"],
        destructive=True,
    ),
    _cap(
        "porkbun.delete_webhook",
        "Delete a webhook endpoint (destructive)",
        {"webhook_id": _webhook_id_prop()},
        ["webhook_id"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_webhook_deliveries",
        "List recent webhook delivery attempts, newest first",
        {
            "endpointId": {
                **_webhook_id_prop(),
                "description": "Only deliveries for this endpoint, from porkbun.list_webhooks",
            },
            "status": {
                "type": "string",
                "enum": ["PENDING", "PROCESSING", "DELIVERED", "FAILED"],
                "description": "Only deliveries in this state",
            },
            "start": {
                "type": "integer",
                "minimum": 0,
                "description": "Offset for paging",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 200,
                "description": "Deliveries per page, default 50",
            },
        },
    ),
    _cap(
        "porkbun.get_webhook_delivery",
        "Fetch one webhook delivery with its full event payload",
        {"delivery_id": _delivery_id_prop()},
        ["delivery_id"],
    ),
    _cap(
        "porkbun.resend_webhook_delivery",
        "Queue a past webhook delivery again under its original event ID",
        {"delivery_id": _delivery_id_prop()},
        ["delivery_id"],
        destructive=True,
    ),
    _cap(
        "porkbun.search_closeouts",
        "Search expired-domain closeouts sold at a fixed price",
        {
            "query": {
                "type": "string",
                "description": "Keyword to match in the domain name",
            },
            "tld": {"type": "string", "description": "Only this TLD, such as com"},
            "nameLength": {
                "type": "integer",
                "minimum": 1,
                "description": "Exact name length",
            },
            "ageMin": {
                "type": "integer",
                "minimum": 0,
                "description": "Minimum domain age in years",
            },
            "ageMax": {
                "type": "integer",
                "minimum": 0,
                "description": "Maximum domain age in years",
            },
            "priceMin": {
                "type": "integer",
                "minimum": 0,
                "description": "Minimum price in US cents",
            },
            "priceMax": {
                "type": "integer",
                "minimum": 0,
                "description": "Maximum price in US cents",
            },
            "sortName": {
                "type": "string",
                "enum": [
                    "domain",
                    "endTime",
                    "price",
                    "revenue",
                    "visitors",
                    "inboundLinks",
                    "registrationDate",
                ],
                "description": "Field to sort by",
            },
            "sortDirection": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort direction",
            },
            "start": {
                "type": "integer",
                "minimum": 0,
                "description": "Offset for paging",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 500,
                "description": "Rows per page, default 100",
            },
        },
    ),
    _cap(
        "porkbun.get_closeout",
        "Fetch one closeout and the total price buying it costs",
        {
            "domain": _external_domain_prop(
                "Closeout domain from porkbun.search_closeouts"
            )
        },
        ["domain"],
    ),
    _cap(
        "porkbun.buy_closeout",
        "Buy a closeout domain at its current price from account credit (charges money)",
        {
            "domain": _external_domain_prop(
                "Closeout domain from porkbun.search_closeouts"
            ),
            "cost": _cost_prop(
                "Exact price in US cents from porkbun.get_closeout totalPrice; 0 only with dryRun"
            ),
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["domain", "cost", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "porkbun.search_aftermarket",
        "Search registered domains listed for sale on aftermarkets and auctions",
        {
            "query": {
                "type": "string",
                "description": "Keyword or full domain to search for",
            },
            "tld": {
                "type": "string",
                "description": "Only listings on this TLD, such as com",
            },
            "saleType": {
                "type": "string",
                "enum": ["buy_now", "make_offer", "auction"],
                "description": "Only this kind of listing",
            },
            "priceMin": {
                "type": "integer",
                "minimum": 0,
                "description": "Minimum price in US cents",
            },
            "priceMax": {
                "type": "integer",
                "minimum": 0,
                "description": "Maximum price in US cents",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 200,
                "description": "Listings to return, default 50",
            },
        },
        ["query"],
    ),
    _cap(
        "porkbun.list_marketplace_domains",
        "List or search domains for sale on the Porkbun marketplace",
        {
            "start": {
                "type": "integer",
                "minimum": 0,
                "description": "Offset for paging (unfiltered only)",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 5000,
                "description": "Domains per page, default 1000 (unfiltered only)",
            },
            "query": {
                "type": "string",
                "description": "Space-separated name terms; prefix a term with - to exclude it",
            },
            "tlds": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only these TLDs, without the leading dot",
            },
            "sldLengthMin": {
                "type": "integer",
                "minimum": 1,
                "description": "Minimum name length",
            },
            "sldLengthMax": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum name length",
            },
            "sortName": {
                "type": "string",
                "enum": ["domain", "tld", "price", "sld_length"],
                "description": "Field to sort filtered results by",
            },
            "sortDirection": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort direction",
            },
        },
    ),
    _cap(
        "porkbun.list_hosting_plans",
        "List hosting plans that can be provisioned, with prices and trials",
    ),
    _cap(
        "porkbun.get_hosting",
        "Get a domain's hosting status, plan and expiry",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.create_hosting",
        "Provision hosting for a domain; auto-renews at the plan price (charges money)",
        {
            "domain": _domain_prop(),
            "sku": {
                "type": "string",
                "description": "Plan SKU from porkbun.list_hosting_plans",
                "x-enum-from": "porkbun.list_hosting_plans",
                "x-enum-value-path": "$.plans[*].sku",
                "x-enum-label-path": "$.plans[*].name",
            },
            "acknowledgedCost": {
                "type": "integer",
                "minimum": 0,
                "description": "Plan price in US cents from porkbun.list_hosting_plans",
            },
            "agreeToTerms": _AGREE_TERMS_PROP,
            "agreeToNameserverChange": {
                "type": "boolean",
                "description": "Allow switching the domain to Porkbun nameservers",
            },
            "dryRun": _DRY_RUN_PROP,
            "idempotency_key": _idempotency_prop(),
        },
        ["domain", "sku", "acknowledgedCost", "agreeToTerms", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "porkbun.delete_hosting",
        "Cancel hosting on a domain; the free trial cannot be reused (destructive)",
        {"domain": _domain_prop()},
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_hosting_files",
        "List files and folders in a static hosting site",
        {
            "domain": _domain_prop(),
            "path": {
                "type": "string",
                "description": "Folder to list, such as assets; omit for the root",
            },
        },
        ["domain"],
    ),
    _cap(
        "porkbun.deploy_hosting_files",
        "Upload static site files (base64, up to 10 MB per call); overwrites files",
        {
            "domain": _domain_prop(),
            "files": {
                "type": "array",
                "minItems": 1,
                "description": "Files to upload, each a site path and base64 content",
                "items": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Site path, such as index.html",
                        },
                        "content": {
                            "type": "string",
                            "description": "Base64-encoded file contents",
                        },
                    },
                    "required": ["path", "content"],
                },
            },
        },
        ["domain", "files"],
        destructive=True,
    ),
    _cap(
        "porkbun.make_hosting_directory",
        "Create a folder, and any missing parents, in a static hosting site",
        {
            "domain": _domain_prop(),
            "path": _hosting_path_prop("Folder to create, such as assets/img"),
        },
        ["domain", "path"],
        destructive=True,
    ),
    _cap(
        "porkbun.delete_hosting_file",
        "Delete a file or folder from a static hosting site (destructive)",
        {
            "domain": _domain_prop(),
            "path": _hosting_path_prop(
                "File or folder path from porkbun.list_hosting_files"
            ),
            "recursive": {
                "type": "boolean",
                "description": "Delete a folder together with everything in it",
            },
        },
        ["domain", "path"],
        destructive=True,
    ),
    _cap(
        "porkbun.list_wp_credentials",
        "List WordPress application passwords on a site (metadata only)",
        {
            "domain": _domain_prop(),
            "wpUser": {
                "type": "string",
                "description": "WordPress user; defaults to the porkbun-agent user",
            },
        },
        ["domain"],
    ),
    _cap(
        "porkbun.revoke_wp_credentials",
        "Revoke a WordPress application password, or all of them (destructive)",
        {
            "domain": _domain_prop(),
            "uuid": {
                "type": "string",
                "description": "Application password uuid from porkbun.list_wp_credentials",
            },
            "all": {
                "type": "boolean",
                "description": "Revoke every application password for the user",
            },
            "wpUser": {
                "type": "string",
                "description": "WordPress user; defaults to the porkbun-agent user",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_get_connection",
        "Check whether the account has an active Cloudflare authorization",
    ),
    _cap(
        "porkbun.cloudflare_list_inventory",
        "List every domain with its eligibility to move to Cloudflare",
    ),
    _cap(
        "porkbun.cloudflare_connect",
        "Queue domains to move into the owner's Cloudflare account (repoints nameservers)",
        {
            "domains": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 500,
                "description": "Domains from porkbun.cloudflare_list_inventory to move",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        ["domains"],
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_list_moves",
        "List every Cloudflare move the account has requested, with status",
    ),
    _cap(
        "porkbun.cloudflare_get_move",
        "Get the Cloudflare move status for one domain",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.cloudflare_retry_move",
        "Queue a failed or skipped Cloudflare move again",
        {"domain": _domain_prop(), "dryRun": _DRY_RUN_PROP},
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_rollback_move",
        "Undo a Cloudflare move by restoring Porkbun nameservers",
        {"domain": _domain_prop(), "dryRun": _DRY_RUN_PROP},
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_disconnect",
        "Revoke the stored Cloudflare authorization (destructive)",
        {"dryRun": _DRY_RUN_PROP},
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_preview_move",
        "Preview which DNS records a Cloudflare move would copy or drop",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.cloudflare_get_zone",
        "Get Cloudflare's live zone state for a moved domain",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.cloudflare_get_zone_settings",
        "Read SSL, HTTPS, TLS, cache and dev-mode settings of a Cloudflare zone",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.cloudflare_update_zone_settings",
        "Change allowlisted Cloudflare zone settings for a moved domain",
        {
            "domain": _domain_prop(),
            "ssl": {
                "type": "string",
                "enum": ["off", "flexible", "full", "strict"],
                "description": "SSL mode; full or strict is safer than flexible",
            },
            "always_use_https": _ON_OFF_PROP,
            "automatic_https_rewrites": _ON_OFF_PROP,
            "min_tls_version": {
                "type": "string",
                "enum": ["1.0", "1.1", "1.2", "1.3"],
                "description": "Minimum TLS version visitors may use",
            },
            "development_mode": _ON_OFF_PROP,
            "cache_level": {
                "type": "string",
                "enum": ["aggressive", "basic", "simplified"],
                "description": "Cloudflare cache level",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_set_proxy",
        "Turn the Cloudflare proxy (orange cloud) on or off for a domain's records",
        {
            "domain": _domain_prop(),
            "enabled": {
                "type": "boolean",
                "description": "true proxies through Cloudflare; false makes records DNS-only",
            },
            "records": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only these names; @ is the apex. Omit for all records.",
            },
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain", "enabled"],
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_list_records",
        "List a moved domain's live DNS records at Cloudflare",
        {"domain": _domain_prop()},
        ["domain"],
    ),
    _cap(
        "porkbun.cloudflare_create_record",
        "Create a DNS record in a moved domain's Cloudflare zone",
        {"domain": _domain_prop(), **_CLOUDFLARE_RECORD_PROPS},
        ["domain", "type"],
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_update_record",
        "Update a DNS record in a moved domain's Cloudflare zone; omitted fields stay",
        {
            "domain": _domain_prop(),
            "record_id": _CLOUDFLARE_RECORD_ID_PROP,
            **_CLOUDFLARE_RECORD_PROPS,
        },
        ["domain", "record_id"],
        destructive=True,
    ),
    _cap(
        "porkbun.cloudflare_delete_record",
        "Delete a DNS record from a moved domain's Cloudflare zone (destructive)",
        {
            "domain": _domain_prop(),
            "record_id": _CLOUDFLARE_RECORD_ID_PROP,
            "dryRun": _DRY_RUN_PROP,
        },
        ["domain", "record_id"],
        destructive=True,
    ),
]
