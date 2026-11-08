"""SendGrid connector capability declarations."""


def _template_id_prop():
    return {
        "type": "string",
        "description": "SendGrid dynamic template ID",
        "x-enum-from": "sendgrid.list_templates",
        "x-enum-value-path": "$.templates[*].id",
        "x-enum-label-path": "$.templates[*].name",
    }


def _list_id_prop():
    return {
        "type": "string",
        "description": "SendGrid marketing list ID",
        "x-enum-from": "sendgrid.list_lists",
        "x-enum-value-path": "$.lists[*].id",
        "x-enum-label-path": "$.lists[*].name",
    }


def _from_email_prop():
    return {
        "type": "string",
        "format": "email",
        "description": (
            "Sender email address. Must be a verified sender "
            "(get one from sendgrid.list_senders)."
        ),
        "x-enum-from": "sendgrid.list_senders",
        "x-enum-value-path": "$.senders[*].from.email",
        "x-enum-label-path": "$.senders[*].from.email",
    }


CAPABILITIES = [
    {
        "capability_id": "sendgrid.send_mail",
        "provider": "sendgrid",
        "description": (
            "Send a transactional email via the SendGrid Mail Send API. "
            "Irreversible. Mails real recipients."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_email": _from_email_prop(),
                "from_name": {
                    "type": "string",
                    "description": "Display name shown to recipients",
                },
                "reply_to": {
                    "type": "string",
                    "format": "email",
                    "description": "Reply-to email address",
                },
                "to": {
                    "type": "array",
                    "items": {"type": "string", "format": "email"},
                    "minItems": 1,
                    "description": "Recipient email addresses.",
                },
                "subject": {
                    "type": "string",
                    "description": "Email subject. Required unless template_id is set.",
                },
                "content": {
                    "type": "string",
                    "description": "Email body. Required unless template_id is set.",
                },
                "content_type": {
                    "type": "string",
                    "enum": ["text/plain", "text/html"],
                    "default": "text/plain",
                },
                "template_id": _template_id_prop(),
                "dynamic_template_data": {
                    "type": "object",
                    "description": "Per-personalization handlebars data for dynamic templates.",
                },
                "batch_id": {
                    "type": "string",
                    "description": "Batch ID from create_mail_batch, so the send can be paused or cancelled",
                },
                "send_at": {
                    "type": "integer",
                    "description": "Unix timestamp to schedule delivery, up to 72 hours ahead",
                },
            },
            "required": ["from_email", "to"],
        },
        "required_scopes": ["mail.send"],
        "scope_options": [
            {
                "scope": "mail.send",
                "label": "Send transactional email",
                "capabilities": ["sendgrid.send_mail"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "sendgrid.list_templates",
        "provider": "sendgrid",
        "description": "List dynamic email templates in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "generations": {
                    "type": "string",
                    "enum": ["legacy", "dynamic", "legacy,dynamic"],
                    "default": "dynamic",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                },
            },
        },
        "required_scopes": ["templates.read"],
        "scope_options": [
            {
                "scope": "templates.read",
                "label": "Read templates",
                "capabilities": [
                    "sendgrid.list_templates",
                    "sendgrid.get_template",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "sendgrid.get_template",
        "provider": "sendgrid",
        "description": "Get details and active version for a specific template",
        "parameter_schema": {
            "type": "object",
            "properties": {"template_id": _template_id_prop()},
            "required": ["template_id"],
        },
        "required_scopes": ["templates.read"],
    },
    {
        "capability_id": "sendgrid.list_contacts",
        "provider": "sendgrid",
        "description": "List contacts in the Marketing Campaigns contact database",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["contacts.read"],
        "scope_options": [
            {
                "scope": "contacts.read",
                "label": "Read marketing contacts and lists",
                "capabilities": [
                    "sendgrid.list_contacts",
                    "sendgrid.list_lists",
                    "sendgrid.get_list",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "sendgrid.add_contacts",
        "provider": "sendgrid",
        "description": (
            "Upsert marketing contacts (PUT) and optionally add them to lists. "
            "Can grow the marketing audience quickly."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contacts": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "email": {"type": "string", "format": "email"},
                            "first_name": {"type": "string"},
                            "last_name": {"type": "string"},
                            "custom_fields": {"type": "object"},
                        },
                        "required": ["email"],
                    },
                    "description": "Contacts to upsert (max 30,000 per request).",
                },
                "list_ids": {
                    "type": "array",
                    "items": _list_id_prop(),
                    "description": "Lists to add these contacts to.",
                },
            },
            "required": ["contacts"],
        },
        "required_scopes": ["contacts.write"],
        "scope_options": [
            {
                "scope": "contacts.write",
                "label": "Add or update marketing contacts",
                "capabilities": ["sendgrid.add_contacts"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "sendgrid.list_lists",
        "provider": "sendgrid",
        "description": "List marketing contact lists",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
            },
        },
        "required_scopes": ["contacts.read"],
    },
    {
        "capability_id": "sendgrid.get_list",
        "provider": "sendgrid",
        "description": "Get details for a specific marketing list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "contact_sample": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include a sample of contacts in the response",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": ["contacts.read"],
    },
    {
        "capability_id": "sendgrid.list_suppressions",
        "provider": "sendgrid",
        "description": (
            "List global unsubscribe suppressions. Addresses on this list will "
            "not receive mail regardless of send_mail calls."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "start_time": {
                    "type": "integer",
                    "description": "Unix timestamp lower bound",
                },
                "end_time": {
                    "type": "integer",
                    "description": "Unix timestamp upper bound",
                },
            },
        },
        "required_scopes": ["suppressions.read"],
        "scope_options": [
            {
                "scope": "suppressions.read",
                "label": "Read suppression lists",
                "capabilities": ["sendgrid.list_suppressions"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "sendgrid.get_email_stats",
        "provider": "sendgrid",
        "description": "Get aggregated email send statistics over a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Start date (YYYY-MM-DD)",
                },
                "end_date": {
                    "type": "string",
                    "format": "date",
                    "description": "End date (YYYY-MM-DD); defaults to today",
                },
                "aggregated_by": {
                    "type": "string",
                    "enum": ["day", "week", "month"],
                    "default": "day",
                },
            },
            "required": ["start_date"],
        },
        "required_scopes": ["stats.read"],
        "scope_options": [
            {
                "scope": "stats.read",
                "label": "Read email statistics",
                "capabilities": ["sendgrid.get_email_stats"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "sendgrid.list_senders",
        "provider": "sendgrid",
        "description": (
            "List verified senders. Resolver source for the from_email "
            "allowlist on send_mail."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["senders.read"],
        "scope_options": [
            {
                "scope": "senders.read",
                "label": "Read verified senders",
                "capabilities": ["sendgrid.list_senders"],
                "default": True,
            },
        ],
    },
]


# ── Extended capabilities ────────────────────────────────────────────


def _cap(cap_id, description, scope, props, required=(), destructive=False):
    schema = {"type": "object", "properties": props}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": f"sendgrid.{cap_id}",
        "provider": "sendgrid",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


_EXTENDED = [
    _cap(
        "create_alert",
        "Create an email alert for usage limits or periodic stats notifications",
        "alerts.create",
        {
            "type": {
                "type": "string",
                "description": "Alert type to create",
                "enum": ["stats_notification", "usage_limit"],
            },
            "email_to": {
                "type": "string",
                "description": "The email address the alert will be sent to",
            },
            "frequency": {
                "type": "string",
                "description": "How often to send a stats_notification alert: daily, weekly, or monthly",
            },
            "percentage": {
                "type": "integer",
                "description": "Usage percent that triggers a usage_limit alert",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["type", "email_to"],
        destructive=True,
    ),
    _cap(
        "list_alerts",
        "List the account's usage and stats email alerts",
        "alerts.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "get_alert",
        "Get one alert's type, recipient and schedule",
        "alerts.read",
        {
            "alert_id": {
                "type": "integer",
                "description": "Alert ID from list_alerts",
                "x-enum-from": "sendgrid.list_alerts",
                "x-enum-value-path": "$.alerts[*].id",
                "x-enum-label-path": "$.alerts[*].type",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["alert_id"],
    ),
    _cap(
        "update_alert",
        "Change an alert's recipient, frequency or usage threshold",
        "alerts.update",
        {
            "alert_id": {
                "type": "integer",
                "description": "Alert ID from list_alerts",
                "x-enum-from": "sendgrid.list_alerts",
                "x-enum-value-path": "$.alerts[*].id",
                "x-enum-label-path": "$.alerts[*].type",
            },
            "email_to": {
                "type": "string",
                "description": "The new email address you want your alert to be sent to",
            },
            "frequency": {
                "type": "string",
                "description": "The new frequency at which to send the stats_notification alert",
            },
            "percentage": {
                "type": "integer",
                "description": "The new percentage threshold at which the usage_limit alert will be sent",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["alert_id"],
        destructive=True,
    ),
    _cap(
        "delete_alert",
        "Delete an alert so its emails stop",
        "alerts.delete",
        {
            "alert_id": {
                "type": "integer",
                "description": "Alert ID from list_alerts",
                "x-enum-from": "sendgrid.list_alerts",
                "x-enum-value-path": "$.alerts[*].id",
                "x-enum-label-path": "$.alerts[*].type",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["alert_id"],
        destructive=True,
    ),
    _cap(
        "list_api_keys",
        "Retrieve all API Keys belonging to the authenticated user",
        "api_keys.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "get_api_key",
        "Retrieve an existing API Key",
        "api_keys.read",
        {
            "api_key_id": {
                "type": "string",
                "description": "API key ID from list_api_keys",
                "x-enum-from": "sendgrid.list_api_keys",
                "x-enum-value-path": "$.api_keys[*].api_key_id",
                "x-enum-label-path": "$.api_keys[*].name",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["api_key_id"],
    ),
    _cap(
        "rename_api_key",
        "Change an API key's display name; its permissions stay the same",
        "api_keys.update",
        {
            "api_key_id": {
                "type": "string",
                "description": "API key ID from list_api_keys",
                "x-enum-from": "sendgrid.list_api_keys",
                "x-enum-value-path": "$.api_keys[*].api_key_id",
                "x-enum-label-path": "$.api_keys[*].name",
            },
            "name": {"type": "string", "description": "The new name of the API Key"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["api_key_id", "name"],
        destructive=True,
    ),
    _cap(
        "update_api_key",
        "Replace the name and scopes of an API key",
        "api_keys.update",
        {
            "api_key_id": {
                "type": "string",
                "description": "API key ID from list_api_keys",
                "x-enum-from": "sendgrid.list_api_keys",
                "x-enum-value-path": "$.api_keys[*].api_key_id",
                "x-enum-label-path": "$.api_keys[*].name",
            },
            "name": {
                "type": "string",
                "description": "API key name; pass the current name to change only scopes",
            },
            "scopes": {
                "type": "array",
                "description": "Full set of scopes for the key, as listed by list_scopes",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["api_key_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_api_key",
        "Revoke an API key; calls made with it fail immediately",
        "api_keys.delete",
        {
            "api_key_id": {
                "type": "string",
                "description": "API key ID from list_api_keys",
                "x-enum-from": "sendgrid.list_api_keys",
                "x-enum-value-path": "$.api_keys[*].api_key_id",
                "x-enum-label-path": "$.api_keys[*].name",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["api_key_id"],
        destructive=True,
    ),
    _cap(
        "list_authenticated_domains",
        "List authenticated sending domains with their DNS records and status",
        "whitelabel.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "exclude_subusers": {
                "type": "boolean",
                "description": "Exclude subuser domains from the result",
            },
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "domain": {"type": "string", "description": "Filter by domain name"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "create_authenticated_domain",
        "Start domain authentication and get the DNS records to publish",
        "whitelabel.create",
        {
            "domain": {"type": "string", "description": "Domain being authenticated"},
            "subdomain": {
                "type": "string",
                "description": "The subdomain or custom return-path to use for this authenticated domain",
            },
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "ips": {
                "type": "array",
                "description": "The IP addresses that will be included in the custom SPF record for this authenticated domain",
                "items": {"type": "string"},
            },
            "custom_spf": {
                "type": "boolean",
                "description": "Specify whether to use a custom SPF or allow SendGrid to manage your SPF",
            },
            "default": {
                "type": "boolean",
                "description": "Use this domain as the fallback when no other domain matches",
            },
            "automatic_security": {
                "type": "boolean",
                "description": "Whether to allow SendGrid to manage your SPF records, DKIM keys, and DKIM key rotation",
            },
            "custom_dkim_selector": {
                "type": "string",
                "description": "Add a custom DKIM selector",
            },
            "region": {"type": "string", "description": "Data region, us or eu"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "get_authenticated_domain",
        "Get one authenticated domain with its DNS records and validity",
        "whitelabel.read",
        {
            "domain_id": {
                "type": "string",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id"],
    ),
    _cap(
        "update_authenticated_domain",
        "Change an authenticated domain's default flag or custom SPF setting",
        "whitelabel.update",
        {
            "domain_id": {
                "type": "string",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "default": {
                "type": "boolean",
                "description": "Indicates whether this is the default authenticated domain",
            },
            "custom_spf": {
                "type": "boolean",
                "description": "Indicates whether to generate a custom SPF record for manual security",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id"],
        destructive=True,
    ),
    _cap(
        "delete_authenticated_domain",
        "Delete an authenticated domain and its DNS record set from the account",
        "whitelabel.delete",
        {
            "domain_id": {
                "type": "string",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id"],
        destructive=True,
    ),
    _cap(
        "validate_authenticated_domain",
        "Check the published DNS records and mark the domain valid if they match",
        "whitelabel.create",
        {
            "domain_id": {
                "type": "integer",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id"],
        destructive=True,
    ),
    _cap(
        "add_authenticated_domain_ip",
        "Add an IP to an authenticated domain",
        "whitelabel.create",
        {
            "domain_id": {
                "type": "integer",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id", "ip"],
        destructive=True,
    ),
    _cap(
        "remove_authenticated_domain_ip",
        "Remove an IP from an authenticated domain",
        "whitelabel.delete",
        {
            "domain_id": {
                "type": "integer",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id", "ip"],
        destructive=True,
    ),
    _cap(
        "get_default_authenticated_domain",
        "Get the default authenticated domain",
        "whitelabel.read",
        {
            "domain": {
                "type": "string",
                "description": "The domain to find a default authentication",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "associate_authenticated_domain_subuser",
        "Associate an authenticated domain with a subuser",
        "whitelabel.create",
        {
            "domain_id": {
                "type": "integer",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id", "username"],
        destructive=True,
    ),
    _cap(
        "associate_authenticated_domain_subusers",
        "Associate an authenticated domain with an additional subuser",
        "whitelabel.create",
        {
            "domain_id": {
                "type": "integer",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id", "username"],
        destructive=True,
    ),
    _cap(
        "disassociate_authenticated_domain_subuser",
        "Disassociate an authenticated domain from a subuser",
        "whitelabel.delete",
        {
            "domain_id": {
                "type": "integer",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain_id"],
        destructive=True,
    ),
    _cap(
        "get_subuser_authenticated_domain",
        "Get the authenticated domain associated with a subuser",
        "whitelabel.read",
        {
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
        ["username"],
    ),
    _cap(
        "list_subuser_authenticated_domains",
        "List all authenticated domains associated with a subuser",
        "whitelabel.read",
        {
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
        ["username"],
    ),
    _cap(
        "disassociate_subuser_authenticated_domains",
        "Disassociate all authenticated domains from a subuser",
        "whitelabel.delete",
        {
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
        destructive=True,
    ),
    _cap(
        "email_dns_records",
        "Email DNS records for a domain and link branding to a coworker",
        "whitelabel.create",
        {
            "link_id": {
                "type": "integer",
                "description": "Branded link ID from list_branded_links",
                "x-enum-from": "sendgrid.list_branded_links",
                "x-enum-value-path": "$.links[*].id",
                "x-enum-label-path": "$.links[*].domain",
            },
            "domain_id": {
                "type": "integer",
                "description": "Authenticated domain ID from list_authenticated_domains",
                "x-enum-from": "sendgrid.list_authenticated_domains",
                "x-enum-value-path": "$.domains[*].id",
                "x-enum-label-path": "$.domains[*].domain",
            },
            "email": {"type": "string", "description": "Email address to look up"},
            "message": {
                "type": "string",
                "description": "A custom text block to include in the email body sent with the records",
            },
        },
        ["link_id", "domain_id", "email"],
        destructive=True,
    ),
    _cap(
        "list_branded_links",
        "List branded link domains used to rewrite tracked links",
        "whitelabel.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "create_branded_link",
        "Create a branded link domain and get the DNS records to publish",
        "whitelabel.create",
        {
            "domain": {
                "type": "string",
                "description": "The root domain for the subdomain that you are creating the link branding for",
            },
            "subdomain": {
                "type": "string",
                "description": "The subdomain to create the link branding for",
            },
            "default": {
                "type": "boolean",
                "description": "Make this the default branded link",
            },
            "region": {
                "type": "string",
                "description": "Data region, us or eu",
                "enum": ["eu", "us"],
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["domain"],
        destructive=True,
    ),
    _cap(
        "get_branded_link",
        "Get one branded link with its DNS records and validity",
        "whitelabel.read",
        {
            "link_id": {
                "type": "integer",
                "description": "Branded link ID from list_branded_links",
                "x-enum-from": "sendgrid.list_branded_links",
                "x-enum-value-path": "$.links[*].id",
                "x-enum-label-path": "$.links[*].domain",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["link_id"],
    ),
    _cap(
        "update_branded_link",
        "Make a branded link the default for the account, or unset it",
        "whitelabel.update",
        {
            "link_id": {
                "type": "integer",
                "description": "Branded link ID from list_branded_links",
                "x-enum-from": "sendgrid.list_branded_links",
                "x-enum-value-path": "$.links[*].id",
                "x-enum-label-path": "$.links[*].domain",
            },
            "default": {
                "type": "boolean",
                "description": "Make this the default branded link",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["link_id"],
        destructive=True,
    ),
    _cap(
        "delete_branded_link",
        "Delete a branded link domain from the account",
        "whitelabel.delete",
        {
            "link_id": {
                "type": "integer",
                "description": "Branded link ID from list_branded_links",
                "x-enum-from": "sendgrid.list_branded_links",
                "x-enum-value-path": "$.links[*].id",
                "x-enum-label-path": "$.links[*].domain",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["link_id"],
        destructive=True,
    ),
    _cap(
        "validate_branded_link",
        "Check the branded link's DNS records and mark it valid if they match",
        "whitelabel.create",
        {
            "link_id": {
                "type": "integer",
                "description": "Branded link ID from list_branded_links",
                "x-enum-from": "sendgrid.list_branded_links",
                "x-enum-value-path": "$.links[*].id",
                "x-enum-label-path": "$.links[*].domain",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["link_id"],
        destructive=True,
    ),
    _cap(
        "get_default_branded_link",
        "Retrieve the default branded link",
        "whitelabel.read",
        {
            "domain": {
                "type": "string",
                "description": "The domain to match against when finding the default branded link",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "associate_branded_link_subuser",
        "Associate a branded link with a subuser",
        "whitelabel.create",
        {
            "link_id": {
                "type": "integer",
                "description": "Branded link ID from list_branded_links",
                "x-enum-from": "sendgrid.list_branded_links",
                "x-enum-value-path": "$.links[*].id",
                "x-enum-label-path": "$.links[*].domain",
            },
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["link_id"],
        destructive=True,
    ),
    _cap(
        "get_subuser_branded_link",
        "Retrieve a subuser's branded link",
        "whitelabel.read",
        {
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
        ["username"],
    ),
    _cap(
        "disassociate_branded_link_subuser",
        "Disassociate a branded link from a subuser",
        "whitelabel.delete",
        {
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
        ["username"],
        destructive=True,
    ),
    _cap(
        "list_reverse_dns",
        "Retrieve all reverse DNS records",
        "whitelabel.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "ip": {"type": "string", "description": "Filter by IP address substring"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "create_reverse_dns",
        "Set up reverse DNS for a dedicated IP and get the A record to publish",
        "whitelabel.create",
        {
            "ip": {
                "type": "string",
                "description": "Dedicated IP address to set up reverse DNS for",
            },
            "subdomain": {
                "type": "string",
                "description": "The subdomain that will be used to send emails from the IP address",
            },
            "domain": {
                "type": "string",
                "description": "The root, or sending, domain that will be used to send message from the IP address",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["ip", "domain"],
        destructive=True,
    ),
    _cap(
        "get_reverse_dns",
        "Retrieve a reverse DNS record",
        "whitelabel.read",
        {
            "reverse_dns_id": {
                "type": "string",
                "description": "Reverse DNS record ID from list_reverse_dns",
                "x-enum-from": "sendgrid.list_reverse_dns",
                "x-enum-value-path": "$.reverse_dns[*].id",
                "x-enum-label-path": "$.reverse_dns[*].ip",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["reverse_dns_id"],
    ),
    _cap(
        "delete_reverse_dns",
        "Delete a reverse DNS record",
        "whitelabel.delete",
        {
            "reverse_dns_id": {
                "type": "string",
                "description": "Reverse DNS record ID from list_reverse_dns",
                "x-enum-from": "sendgrid.list_reverse_dns",
                "x-enum-value-path": "$.reverse_dns[*].id",
                "x-enum-label-path": "$.reverse_dns[*].ip",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["reverse_dns_id"],
        destructive=True,
    ),
    _cap(
        "validate_reverse_dns",
        "Validate a reverse DNS record",
        "whitelabel.create",
        {
            "reverse_dns_id": {
                "type": "string",
                "description": "Reverse DNS record ID from list_reverse_dns",
                "x-enum-from": "sendgrid.list_reverse_dns",
                "x-enum-value-path": "$.reverse_dns[*].id",
                "x-enum-label-path": "$.reverse_dns[*].ip",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["reverse_dns_id"],
        destructive=True,
    ),
    _cap(
        "list_messages",
        "Filter email activity messages with a query",
        "email_activity.read",
        {
            "query": {
                "type": "string",
                "description": "Use the query syntax to filter your email activity",
            },
            "limit": {
                "type": "number",
                "description": "Maximum number of results to return",
                "minimum": 1,
                "maximum": 1000,
            },
        },
        ["query"],
    ),
    _cap(
        "get_message",
        "Get email activity details for a message",
        "email_activity.read",
        {
            "msg_id": {
                "type": "string",
                "description": "Message ID from list_messages",
                "x-enum-from": "sendgrid.list_messages",
                "x-enum-value-path": "$.messages[*].msg_id",
                "x-enum-label-path": "$.messages[*].subject",
            }
        },
        ["msg_id"],
    ),
    _cap(
        "request_messages_csv",
        "Request a CSV export of email activity, emailed to the account owner",
        "email_activity.read",
        {
            "query": {
                "type": "string",
                "description": "Uses a SQL like syntax to indicate which messages to include in the CSV",
            }
        },
        destructive=True,
    ),
    _cap(
        "get_messages_csv_download",
        "Get the download URL for an email activity CSV export",
        "email_activity.read",
        {
            "download_uuid": {
                "type": "string",
                "description": "Download UUID from the CSV export email link",
            }
        },
        ["download_uuid"],
    ),
    _cap(
        "search_email_logs",
        "Search Email Logs with a query",
        "email_activity.read",
        {
            "query": {
                "type": "string",
                "description": "Email Logs query, such as status IN ('delivered') AND to_email = 'a@b.com'",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 1,
                "maximum": 1000,
            },
            "subusers": {
                "type": "array",
                "description": "Subuser usernames whose messages to search, when calling as the parent",
                "items": {"type": "string"},
            },
        },
    ),
    _cap(
        "get_email_log",
        "Get all details for the specified message ID",
        "email_activity.read",
        {
            "sg_message_id": {
                "type": "string",
                "description": "SendGrid message ID from search_email_logs",
            },
            "subuser": {
                "type": "string",
                "description": "Subuser username that owns the message, when calling as the parent",
            },
        },
        ["sg_message_id"],
    ),
    _cap(
        "validate_email",
        "Check one address for deliverability and get a verdict and score",
        "validations.email.create",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "source": {
                "type": "string",
                "description": "A one-word classifier for where this validation originated",
            },
        },
        ["email"],
        destructive=True,
    ),
    _cap(
        "list_email_validation_jobs",
        "List bulk email validation jobs",
        "validations.email.read",
        {},
    ),
    _cap(
        "get_email_validation_job",
        "Get a bulk email validation job",
        "validations.email.read",
        {
            "job_id": {
                "type": "string",
                "description": "Validation job ID from list_email_validation_jobs",
                "x-enum-from": "sendgrid.list_email_validation_jobs",
                "x-enum-value-path": "$.jobs[*].id",
                "x-enum-label-path": "$.jobs[*].status",
            }
        },
        ["job_id"],
    ),
    _cap(
        "get_enforced_tls",
        "Retrieve current Enforced TLS settings",
        "user.settings.enforced_tls.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_enforced_tls",
        "Require TLS or a valid certificate from recipient mail servers",
        "user.settings.enforced_tls.update",
        {
            "require_tls": {
                "type": "boolean",
                "description": "Indicates if you want to require your recipients to support TLS",
            },
            "require_valid_cert": {
                "type": "boolean",
                "description": "Indicates if you want to require your recipients to have a valid certificate",
            },
            "version": {
                "type": "number",
                "description": "Minimum TLS version to require, such as 1.2",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "list_integrations",
        "List marketing event integrations, such as Segment",
        "marketing.read",
        {},
    ),
    _cap(
        "create_integration",
        "Create a marketing event integration",
        "marketing.write",
        {
            "destination": {
                "type": "string",
                "description": "Third-party destination for the integration",
                "enum": ["Segment"],
            },
            "filters": {
                "type": "object",
                "description": "The configurable filters for SendGrid to destination email event forwarding",
            },
            "properties": {
                "type": "object",
                "description": "The properties of an Integration required to send events to a specific third-party application",
            },
            "label": {
                "type": "string",
                "description": "The nickname for the Integration",
            },
        },
        ["destination", "filters", "properties"],
        destructive=True,
    ),
    _cap(
        "get_integration",
        "Get a marketing event integration",
        "marketing.read",
        {
            "integration_id": {
                "type": "string",
                "description": "Integration ID from list_integrations",
                "x-enum-from": "sendgrid.list_integrations",
                "x-enum-value-path": "$.integrations[*].integration_id",
                "x-enum-label-path": "$.integrations[*].label",
            }
        },
        ["integration_id"],
    ),
    _cap(
        "update_integration",
        "Update a marketing event integration",
        "marketing.write",
        {
            "integration_id": {
                "type": "string",
                "description": "Integration ID from list_integrations",
                "x-enum-from": "sendgrid.list_integrations",
                "x-enum-value-path": "$.integrations[*].integration_id",
                "x-enum-label-path": "$.integrations[*].label",
            },
            "destination": {
                "type": "string",
                "description": "Third-party destination for the integration",
                "enum": ["Segment"],
            },
            "filters": {
                "type": "object",
                "description": "The configurable filters for SendGrid to destination email event forwarding",
            },
            "properties": {
                "type": "object",
                "description": "The properties of an Integration required to send events to a specific third-party application",
            },
            "label": {
                "type": "string",
                "description": "The nickname for the Integration",
            },
        },
        ["integration_id"],
        destructive=True,
    ),
    _cap(
        "delete_integrations",
        "Delete marketing event integrations by ID",
        "marketing.write",
        {
            "ids": {
                "type": "array",
                "description": "Comma-delimited Integration IDs for the Integrations to delete",
                "items": {"type": "string"},
            }
        },
        ["ids"],
        destructive=True,
    ),
    _cap(
        "list_access_activity",
        "Retrieve all recent access attempts",
        "access_settings.activity.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "list_allowed_ips",
        "Retrieve a list of currently allowed IPs",
        "access_settings.whitelist.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "add_allowed_ips",
        "Add one or more IPs to the allow list",
        "access_settings.whitelist.create",
        {
            "ips": {
                "type": "array",
                "description": "An array containing the IP(s) you want to allow",
                "items": {"type": "object"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["ips"],
        destructive=True,
    ),
    _cap(
        "get_allowed_ip",
        "Retrieve a specific allowed IP",
        "access_settings.whitelist.read",
        {
            "rule_id": {
                "type": "string",
                "description": "Allowed IP rule ID from list_allowed_ips",
                "x-enum-from": "sendgrid.list_allowed_ips",
                "x-enum-value-path": "$.allowed_ips[*].id",
                "x-enum-label-path": "$.allowed_ips[*].ip",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["rule_id"],
    ),
    _cap(
        "delete_allowed_ips",
        "Remove one or more IPs from the allow list",
        "access_settings.whitelist.delete",
        {
            "ids": {
                "type": "array",
                "description": "An array of the IDs of the IP address that you want to remove from your allow list",
                "items": {"type": "integer"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "delete_allowed_ip",
        "Remove a specific IP from the allowed list",
        "access_settings.whitelist.delete",
        {
            "rule_id": {
                "type": "string",
                "description": "Allowed IP rule ID from list_allowed_ips",
                "x-enum-from": "sendgrid.list_allowed_ips",
                "x-enum-value-path": "$.allowed_ips[*].id",
                "x-enum-label-path": "$.allowed_ips[*].ip",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["rule_id"],
        destructive=True,
    ),
    _cap(
        "list_send_ips",
        "List IP addresses on the account",
        "ips.read",
        {
            "ip": {"type": "string", "description": "Filter by IP address substring"},
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "after_key": {
                "type": "integer",
                "description": "Pagination key from the previous response _metadata",
            },
            "before_key": {
                "type": "string",
                "description": "Pagination key for the previous page from _metadata",
            },
            "is_leased": {
                "type": "boolean",
                "description": "Indicates whether an IP address is leased from Twilio SendGrid",
            },
            "is_enabled": {
                "type": "boolean",
                "description": "Indicates if the IP address is billed and able to send email",
            },
            "is_parent_assigned": {
                "type": "boolean",
                "description": "Whether the parent account is assigned to the IP",
            },
            "pool": {
                "type": "string",
                "description": "Filter by IP pool ID from list_send_ip_pools",
            },
            "start_added_at": {
                "type": "integer",
                "description": "Only IPs added at or after this Unix timestamp",
            },
            "end_added_at": {
                "type": "integer",
                "description": "Only IPs added at or before this Unix timestamp",
            },
            "region": {
                "type": "string",
                "description": "Data region, us or eu",
                "enum": ["all", "eu", "us"],
            },
            "include_region": {
                "type": "boolean",
                "description": "Include the region for each IP in the response",
            },
        },
    ),
    _cap(
        "add_send_ip",
        "Add a dedicated IP to the account; this purchases an IP",
        "ips.create",
        {
            "is_auto_warmup": {
                "type": "boolean",
                "description": "Indicates if the IP address is set to automatically warmup",
            },
            "is_parent_assigned": {
                "type": "boolean",
                "description": "Whether the parent account is assigned to the IP",
            },
            "subusers": {
                "type": "array",
                "description": "An array of Subuser IDs the IP address will be assigned to",
                "items": {"type": "string"},
            },
            "region": {
                "type": "string",
                "description": "Data region, us or eu",
                "enum": ["eu", "us"],
            },
            "include_region": {
                "type": "boolean",
                "description": "Include the region for each IP in the response",
            },
        },
        ["is_auto_warmup", "is_parent_assigned"],
        destructive=True,
    ),
    _cap(
        "get_send_ip",
        "Get details for an IP address",
        "ips.read",
        {
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
            "include_region": {
                "type": "boolean",
                "description": "Include the region for each IP in the response",
            },
        },
        ["ip"],
    ),
    _cap(
        "update_send_ip",
        "Update settings for an IP address",
        "ips.update",
        {
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
            "is_auto_warmup": {
                "type": "boolean",
                "description": "Indicates if the IP address is set to automatically warmup",
            },
            "is_parent_assigned": {
                "type": "boolean",
                "description": "Whether the parent account is assigned to the IP",
            },
            "is_enabled": {
                "type": "boolean",
                "description": "Indicates if the IP address is billed and able to send email",
            },
        },
        ["ip"],
        destructive=True,
    ),
    _cap(
        "list_send_ip_subusers",
        "List subusers assigned to an IP address",
        "ips.read",
        {
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
            "after_key": {
                "type": "integer",
                "description": "Pagination key from the previous response _metadata",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "maximum": 100,
            },
        },
        ["ip"],
    ),
    _cap(
        "add_send_ip_subusers",
        "Assign subusers to an IP address",
        "ips.update",
        {
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
            "subusers": {
                "type": "array",
                "description": "An array of Subuser IDs to be assigned to the specified IP address",
                "items": {"type": "string"},
            },
        },
        ["ip", "subusers"],
        destructive=True,
    ),
    _cap(
        "remove_send_ip_subusers",
        "Remove subusers from an IP address",
        "ips.update",
        {
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
            "subusers": {
                "type": "array",
                "description": "An array of Subuser IDs to be removed from the specified IP address",
                "items": {"type": "string"},
            },
        },
        ["ip", "subusers"],
        destructive=True,
    ),
    _cap(
        "list_send_ip_pools",
        "List IP pools with their IP counts",
        "ips.pools.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "after_key": {
                "type": "integer",
                "description": "Pagination key from the previous response _metadata",
            },
            "ip": {
                "type": "string",
                "description": "Filter pools that contain this IP address",
            },
            "region": {
                "type": "string",
                "description": "Data region, us or eu",
                "enum": ["all", "eu", "us"],
            },
            "include_region": {
                "type": "boolean",
                "description": "Include the region for each IP in the response",
            },
        },
    ),
    _cap(
        "create_send_ip_pool",
        "Create an IP pool with a name and IPs",
        "ips.pools.create",
        {
            "name": {"type": "string", "description": "Name for the new IP pool"},
            "ips": {
                "type": "array",
                "description": "An array of IP addresses to assign to the IP Pool",
                "items": {"type": "string"},
            },
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "get_send_ip_pool",
        "Get details for an IP pool",
        "ips.pools.read",
        {
            "pool_id": {
                "type": "string",
                "description": "IP pool ID from list_send_ip_pools",
                "x-enum-from": "sendgrid.list_send_ip_pools",
                "x-enum-value-path": "$.pools[*].id",
                "x-enum-label-path": "$.pools[*].name",
            },
            "include_region": {
                "type": "boolean",
                "description": "Include the region for each IP in the response",
            },
        },
        ["pool_id"],
    ),
    _cap(
        "update_send_ip_pool",
        "Rename an IP pool",
        "ips.pools.update",
        {
            "pool_id": {
                "type": "string",
                "description": "IP pool ID from list_send_ip_pools",
                "x-enum-from": "sendgrid.list_send_ip_pools",
                "x-enum-value-path": "$.pools[*].id",
                "x-enum-label-path": "$.pools[*].name",
            },
            "name": {"type": "string", "description": "New name for the IP pool"},
        },
        ["pool_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_send_ip_pool",
        "Delete an IP pool; its IPs stay on the account",
        "ips.pools.delete",
        {
            "pool_id": {
                "type": "string",
                "description": "IP pool ID from list_send_ip_pools",
                "x-enum-from": "sendgrid.list_send_ip_pools",
                "x-enum-value-path": "$.pools[*].id",
                "x-enum-label-path": "$.pools[*].name",
            }
        },
        ["pool_id"],
        destructive=True,
    ),
    _cap(
        "list_send_ip_pool_ips",
        "List IPs assigned to an IP pool",
        "ips.pools.ips.read",
        {
            "pool_id": {
                "type": "string",
                "description": "IP pool ID from list_send_ip_pools",
                "x-enum-from": "sendgrid.list_send_ip_pools",
                "x-enum-value-path": "$.pools[*].id",
                "x-enum-label-path": "$.pools[*].name",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "after_key": {
                "type": "integer",
                "description": "Pagination key from the previous response _metadata",
            },
            "include_region": {
                "type": "boolean",
                "description": "Include the region for each IP in the response",
            },
        },
        ["pool_id"],
    ),
    _cap(
        "add_send_ip_pool_ips",
        "Add IPs to an IP pool",
        "ips.pools.ips.create",
        {
            "pool_id": {
                "type": "string",
                "description": "IP pool ID from list_send_ip_pools",
                "x-enum-from": "sendgrid.list_send_ip_pools",
                "x-enum-value-path": "$.pools[*].id",
                "x-enum-label-path": "$.pools[*].name",
            },
            "ips": {
                "type": "array",
                "description": "An array of IP addresses to assign to the specified IP Pool",
                "items": {"type": "string"},
            },
        },
        ["pool_id", "ips"],
        destructive=True,
    ),
    _cap(
        "remove_send_ip_pool_ips",
        "Remove IPs from an IP pool",
        "ips.pools.ips.delete",
        {
            "pool_id": {
                "type": "string",
                "description": "IP pool ID from list_send_ip_pools",
                "x-enum-from": "sendgrid.list_send_ip_pools",
                "x-enum-value-path": "$.pools[*].id",
                "x-enum-label-path": "$.pools[*].name",
            },
            "ips": {
                "type": "array",
                "description": "An array of IP addresses to remove from the specified IP Pool",
                "items": {"type": "string"},
            },
        },
        ["pool_id", "ips"],
        destructive=True,
    ),
    _cap(
        "list_ips",
        "List the account's IP addresses with pools, warmup and subuser assignment",
        "ips.read",
        {
            "ip": {"type": "string", "description": "Filter by IP address substring"},
            "exclude_whitelabels": {
                "type": "boolean",
                "description": "Exclude IPs that have reverse DNS records",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 1,
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "subuser": {
                "type": "string",
                "description": "Subuser username that owns the message, when calling as the parent",
            },
            "sort_by_direction": {
                "type": "string",
                "description": "Sort direction",
                "enum": ["desc", "asc"],
            },
        },
    ),
    _cap(
        "add_ips",
        "Purchase additional dedicated IPs for the account",
        "ips.create",
        {
            "count": {
                "type": "integer",
                "description": "The amount of IPs to add to the account",
            },
            "subusers": {
                "type": "array",
                "description": "Array of usernames to be assigned a send IP",
                "items": {"type": "string"},
            },
            "warmup": {
                "type": "boolean",
                "description": "Whether or not to warmup the IPs being added",
            },
        },
        ["count"],
        destructive=True,
    ),
    _cap(
        "get_ip",
        "Get details and pools for an IP address",
        "ips.read",
        {
            "ip_address": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            }
        },
        ["ip_address"],
    ),
    _cap(
        "list_assigned_ips",
        "List IPs assigned to the account and ready to send",
        "ips.assigned.read",
        {},
    ),
    _cap(
        "get_remaining_ip_count",
        "Get how many more dedicated IPs the plan allows and their price",
        "ips.read",
        {},
    ),
    _cap(
        "list_ip_pools",
        "List IP pool names",
        "ips.pools.read",
        {},
    ),
    _cap(
        "create_ip_pool",
        "Create an empty IP pool to group dedicated IPs",
        "ips.pools.create",
        {"name": {"type": "string", "description": "Name for the new IP pool"}},
        ["name"],
        destructive=True,
    ),
    _cap(
        "get_ip_pool",
        "Get the IPs in an IP pool",
        "ips.pools.read",
        {
            "pool_name": {
                "type": "string",
                "description": "The name of the IP pool that you want to retrieve the IP addresses for",
            }
        },
        ["pool_name"],
    ),
    _cap(
        "rename_ip_pool",
        "Rename an IP pool",
        "ips.pools.update",
        {
            "pool_name": {
                "type": "string",
                "description": "IP pool name from list_ip_pools",
                "x-enum-from": "sendgrid.list_ip_pools",
                "x-enum-value-path": "$.pools[*].name",
                "x-enum-label-path": "$.pools[*].name",
            },
            "name": {"type": "string", "description": "New name for the IP pool"},
        },
        ["pool_name"],
        destructive=True,
    ),
    _cap(
        "delete_ip_pool",
        "Delete an IP pool; its IPs stay on the account",
        "ips.pools.delete",
        {
            "pool_name": {
                "type": "string",
                "description": "IP pool name from list_ip_pools",
                "x-enum-from": "sendgrid.list_ip_pools",
                "x-enum-value-path": "$.pools[*].name",
                "x-enum-label-path": "$.pools[*].name",
            }
        },
        ["pool_name"],
        destructive=True,
    ),
    _cap(
        "add_ip_to_pool",
        "Add an IP address to a pool",
        "ips.pools.ips.create",
        {
            "pool_name": {
                "type": "string",
                "description": "IP pool name from list_ip_pools",
                "x-enum-from": "sendgrid.list_ip_pools",
                "x-enum-value-path": "$.pools[*].name",
                "x-enum-label-path": "$.pools[*].name",
            },
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
        },
        ["pool_name"],
        destructive=True,
    ),
    _cap(
        "remove_ip_from_pool",
        "Remove an IP address from a pool",
        "ips.pools.ips.delete",
        {
            "pool_name": {
                "type": "string",
                "description": "IP pool name from list_ip_pools",
                "x-enum-from": "sendgrid.list_ip_pools",
                "x-enum-value-path": "$.pools[*].name",
                "x-enum-label-path": "$.pools[*].name",
            },
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            },
        },
        ["pool_name", "ip"],
        destructive=True,
    ),
    _cap(
        "list_ip_warmups",
        "Retrieve all IPs currently in warmup",
        "ips.warmup.read",
        {},
    ),
    _cap(
        "start_ip_warmup",
        "Start warming up an IP address",
        "ips.warmup.create",
        {
            "ip": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            }
        },
        destructive=True,
    ),
    _cap(
        "get_ip_warmup",
        "Retrieve the warmup status for a specific IP address",
        "ips.warmup.read",
        {
            "ip_address": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            }
        },
        ["ip_address"],
    ),
    _cap(
        "stop_ip_warmup",
        "Stop warming up an IP address",
        "ips.warmup.delete",
        {
            "ip_address": {
                "type": "string",
                "description": "IP address from list_ips",
                "x-enum-from": "sendgrid.list_ips",
                "x-enum-value-path": "$.ips[*].ip",
                "x-enum-label-path": "$.ips[*].ip",
            }
        },
        ["ip_address"],
        destructive=True,
    ),
    _cap(
        "list_mail_settings",
        "List mail settings and whether each is enabled",
        "mail_settings.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "get_address_whitelist_setting",
        "Get the address allowlist mail setting",
        "mail_settings.address_whitelist.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_address_whitelist_setting",
        "Update the address allowlist mail setting",
        "mail_settings.address_whitelist.update",
        {
            "enabled": {
                "type": "boolean",
                "description": "Indicates if your email address whitelist is enabled",
            },
            "list": {
                "type": "array",
                "description": "Email addresses or domains to allowlist",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_bounce_purge_setting",
        "Retrieve Bounce Purge Mail Settings",
        "mail_settings.bounce_purge.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_bounce_purge_setting",
        "Update Bounce Purge Mail Settings",
        "mail_settings.bounce_purge.update",
        {
            "enabled": {
                "type": "boolean",
                "description": "Indicates if the Bounce Purge mail setting is enabled",
            },
            "soft_bounces": {
                "type": "integer",
                "description": "Days after which soft bounces are purged",
            },
            "hard_bounces": {
                "type": "integer",
                "description": "Days after which hard bounces are purged",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_footer_setting",
        "Get the footer added to every outgoing email",
        "mail_settings.footer.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_footer_setting",
        "Turn the footer on or off or change its HTML and text content",
        "mail_settings.footer.update",
        {
            "enabled": {
                "type": "boolean",
                "description": "Indicates if the Footer mail setting is currently enabled",
            },
            "html_content": {
                "type": "string",
                "description": "The custom HTML content of your email footer",
            },
            "plain_content": {
                "type": "string",
                "description": "The plain text content of your email footer",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_forward_bounce_setting",
        "Retrieve forward bounce mail settings",
        "mail_settings.forward_bounce.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_forward_bounce_setting",
        "Update forward bounce mail settings",
        "mail_settings.forward_bounce.update",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "enabled": {
                "type": "boolean",
                "description": "Indicates if the bounce forwarding mail setting is enabled",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_forward_spam_setting",
        "Retrieve forward spam mail settings",
        "mail_settings.forward_spam.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_forward_spam_setting",
        "Update forward spam mail settings",
        "mail_settings.forward_spam.update",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "enabled": {
                "type": "boolean",
                "description": "Indicates if the Forward Spam setting is enabled",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_template_setting",
        "Get the legacy email template mail setting",
        "mail_settings.template.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_template_setting",
        "Update the legacy email template mail setting",
        "mail_settings.template.update",
        {
            "enabled": {
                "type": "boolean",
                "description": "Indicates if you want to enable the legacy email template mail setting",
            },
            "html_content": {
                "type": "string",
                "description": "The new HTML content for your legacy email template",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "create_mail_batch",
        "Create a batch ID to group sends so they can be paused or cancelled",
        "mail.batch.create",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
        destructive=True,
    ),
    _cap(
        "get_mail_batch",
        "Check that a batch ID exists",
        "mail.batch.read",
        {
            "batch_id": {
                "type": "string",
                "description": "Batch ID from create_mail_batch or list_scheduled_sends",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["batch_id"],
    ),
    _cap(
        "list_scheduled_sends",
        "List batches that are paused or cancelled",
        "user.scheduled_sends.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "create_scheduled_send",
        "Cancel or pause a scheduled send batch",
        "user.scheduled_sends.create",
        {
            "batch_id": {
                "type": "string",
                "description": "Batch ID from create_mail_batch",
            },
            "status": {
                "type": "string",
                "description": "Whether to pause or cancel the batch",
                "enum": ["pause", "cancel"],
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["batch_id", "status"],
        destructive=True,
    ),
    _cap(
        "get_scheduled_send",
        "Get whether a batch is paused or cancelled",
        "user.scheduled_sends.read",
        {
            "batch_id": {
                "type": "string",
                "description": "Batch ID from create_mail_batch or list_scheduled_sends",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["batch_id"],
    ),
    _cap(
        "update_scheduled_send",
        "Switch a batch between paused and cancelled",
        "user.scheduled_sends.update",
        {
            "batch_id": {
                "type": "string",
                "description": "Batch ID from create_mail_batch or list_scheduled_sends",
            },
            "status": {
                "type": "string",
                "description": "Whether to pause or cancel the batch",
                "enum": ["cancel", "pause"],
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["batch_id", "status"],
        destructive=True,
    ),
    _cap(
        "delete_scheduled_send",
        "Delete a cancel or pause on a scheduled send",
        "user.scheduled_sends.delete",
        {
            "batch_id": {
                "type": "string",
                "description": "Batch ID from create_mail_batch or list_scheduled_sends",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["batch_id"],
        destructive=True,
    ),
    _cap(
        "get_contact",
        "Get a Contact by ID",
        "contacts.read",
        {
            "contact_id": {
                "type": "string",
                "description": "Contact ID from list_contacts or search_contacts",
                "x-enum-from": "sendgrid.list_contacts",
                "x-enum-value-path": "$.contacts[*].id",
                "x-enum-label-path": "$.contacts[*].email",
            }
        },
        ["contact_id"],
    ),
    _cap(
        "get_contacts_by_ids",
        "Get Batched Contacts by IDs",
        "contacts.read",
        {
            "ids": {
                "type": "array",
                "description": "Contact IDs to fetch, from list_contacts or search_contacts",
                "items": {"type": "string"},
            }
        },
        ["ids"],
    ),
    _cap(
        "search_contacts",
        "Find Marketing contacts with an SGQL query, up to 50 results",
        "contacts.read",
        {
            "query": {
                "type": "string",
                "description": "An SGQL search string or other pattern",
            }
        },
        ["query"],
    ),
    _cap(
        "search_contacts_by_emails",
        "Look up Marketing contacts by email or other identifiers",
        "contacts.read",
        {
            "emails": {
                "type": "array",
                "description": "Primary or alternate email addresses to find",
                "items": {"type": "string"},
            },
            "phone_number_id": {
                "type": "string",
                "description": "The contact's Phone Number ID",
            },
            "external_id": {
                "type": "string",
                "description": "The contact's External ID",
            },
            "anonymous_id": {
                "type": "string",
                "description": "The contact's Anonymous ID",
            },
        },
        ["emails"],
    ),
    _cap(
        "search_contacts_by_identifiers",
        "Look up Marketing contacts by one identifier type, such as phone",
        "contacts.read",
        {
            "identifier_type": {
                "type": "string",
                "description": "Contact identifier type to search by",
                "enum": ["email", "phone_number_id", "external_id", "anonymous_id"],
            },
            "identifiers": {
                "type": "array",
                "description": "Identifier values of the given type to find",
                "items": {"type": "string"},
            },
        },
        ["identifier_type", "identifiers"],
    ),
    _cap(
        "get_contact_count",
        "Get the total and billable marketing contact count",
        "contacts.read",
        {},
    ),
    _cap(
        "delete_contacts",
        "Delete Marketing contacts by ID, or every contact with delete_all_contacts",
        "contacts.write",
        {
            "delete_all_contacts": {
                "type": "string",
                "description": "Set to the string true to delete every contact; ignores ids",
            },
            "ids": {
                "type": "string",
                "description": "A comma-separated list of contact IDs",
            },
        },
        destructive=True,
    ),
    _cap(
        "delete_contact_identifier",
        "Remove one identifier, such as an email or phone, from a contact",
        "contacts.write",
        {
            "contact_id": {
                "type": "string",
                "description": "Contact ID from list_contacts or search_contacts",
                "x-enum-from": "sendgrid.list_contacts",
                "x-enum-value-path": "$.contacts[*].id",
                "x-enum-label-path": "$.contacts[*].email",
            },
            "identifier_type": {
                "type": "string",
                "description": "Type of identifier to remove",
                "enum": ["EMAIL", "PHONENUMBERID", "EXTERNALID", "ANONYMOUSID"],
            },
            "identifier_value": {
                "type": "string",
                "description": "The value of the identifier you want to remove from the contact",
            },
        },
        ["contact_id", "identifier_type", "identifier_value"],
        destructive=True,
    ),
    _cap(
        "export_contacts",
        "Start a CSV or JSON export of contacts from lists or segments",
        "contacts.write",
        {
            "list_ids": {
                "type": "array",
                "description": "IDs of the contact lists you want to export",
                "items": {"type": "string"},
            },
            "segment_ids": {
                "type": "array",
                "description": "IDs of the contact segments you want to export",
                "items": {"type": "string"},
            },
            "notifications": {
                "type": "object",
                "description": "Notification settings object, such as email set to true",
            },
            "file_type": {
                "type": "string",
                "description": "Export file format",
                "enum": ["csv", "json"],
            },
            "max_file_size": {
                "type": "integer",
                "description": "The maximum size of an export file in MB",
            },
        },
        destructive=True,
    ),
    _cap(
        "list_contact_exports",
        "List contact export jobs with their status and download URLs",
        "contacts.read",
        {},
    ),
    _cap(
        "get_contact_export",
        "Get a contact export job's status and download URLs",
        "contacts.read",
        {
            "export_id": {
                "type": "string",
                "description": "Export ID from list_contact_exports",
                "x-enum-from": "sendgrid.list_contact_exports",
                "x-enum-value-path": "$.exports[*].id",
                "x-enum-label-path": "$.exports[*].status",
            }
        },
        ["export_id"],
    ),
    _cap(
        "get_contact_import",
        "Get the status of a contact import or upsert job",
        "contacts.read",
        {
            "job_id": {
                "type": "string",
                "description": "Job ID returned by add_contacts or another contact job",
            }
        },
        ["job_id"],
    ),
    _cap(
        "list_field_definitions",
        "List reserved and custom contact fields",
        "contacts.read",
        {},
    ),
    _cap(
        "create_field_definition",
        "Add a custom contact field of type text, number or date",
        "contacts.write",
        {
            "name": {"type": "string", "description": "Name for the new custom field"},
            "field_type": {
                "type": "string",
                "description": "Data type of the custom field",
                "enum": ["Text", "Number", "Date"],
            },
        },
        ["name", "field_type"],
        destructive=True,
    ),
    _cap(
        "update_field_definition",
        "Rename a custom contact field",
        "contacts.write",
        {
            "custom_field_id": {
                "type": "string",
                "description": "Custom field ID from list_field_definitions",
                "x-enum-from": "sendgrid.list_field_definitions",
                "x-enum-value-path": "$.custom_fields[*].id",
                "x-enum-label-path": "$.custom_fields[*].name",
            },
            "name": {"type": "string", "description": "New name for the custom field"},
        },
        ["custom_field_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_field_definition",
        "Delete a custom contact field and its values on every contact",
        "contacts.write",
        {
            "custom_field_id": {
                "type": "string",
                "description": "Custom field ID from list_field_definitions",
                "x-enum-from": "sendgrid.list_field_definitions",
                "x-enum-value-path": "$.custom_fields[*].id",
                "x-enum-label-path": "$.custom_fields[*].name",
            }
        },
        ["custom_field_id"],
        destructive=True,
    ),
    _cap(
        "create_list",
        "Create an empty Marketing contact list",
        "contacts.write",
        {"name": {"type": "string", "description": "Your name for your list"}},
        ["name"],
        destructive=True,
    ),
    _cap(
        "update_list",
        "Rename a Marketing contact list",
        "contacts.write",
        {
            "list_id": {
                "type": "string",
                "description": "SendGrid marketing list ID",
                "x-enum-from": "sendgrid.list_lists",
                "x-enum-value-path": "$.lists[*].id",
                "x-enum-label-path": "$.lists[*].name",
            },
            "name": {"type": "string", "description": "Your name for your list"},
        },
        ["list_id"],
        destructive=True,
    ),
    _cap(
        "delete_list",
        "Delete a contact list; set delete_contacts to also delete its contacts",
        "contacts.write",
        {
            "list_id": {
                "type": "string",
                "description": "SendGrid marketing list ID",
                "x-enum-from": "sendgrid.list_lists",
                "x-enum-value-path": "$.lists[*].id",
                "x-enum-label-path": "$.lists[*].name",
            },
            "delete_contacts": {
                "type": "boolean",
                "description": "Flag indicates that all contacts on the list are also to be deleted",
            },
        },
        ["list_id"],
        destructive=True,
    ),
    _cap(
        "remove_list_contacts",
        "Remove Contacts from a List",
        "contacts.write",
        {
            "list_id": {
                "type": "string",
                "description": "SendGrid marketing list ID",
                "x-enum-from": "sendgrid.list_lists",
                "x-enum-value-path": "$.lists[*].id",
                "x-enum-label-path": "$.lists[*].name",
            },
            "contact_ids": {
                "type": "string",
                "description": "Comma separated list of contact IDs that you want to remove from the specified contacts list",
            },
        },
        ["list_id", "contact_ids"],
        destructive=True,
    ),
    _cap(
        "get_list_contact_count",
        "Get how many contacts are on a list",
        "contacts.read",
        {
            "list_id": {
                "type": "string",
                "description": "SendGrid marketing list ID",
                "x-enum-from": "sendgrid.list_lists",
                "x-enum-value-path": "$.lists[*].id",
                "x-enum-label-path": "$.lists[*].name",
            }
        },
        ["list_id"],
    ),
    _cap(
        "list_segments",
        "List Marketing segments, optionally filtered by ID or parent list",
        "contacts.read",
        {
            "ids": {
                "type": "array",
                "description": "A list of segment IDs to retrieve",
                "items": {"type": "string"},
            },
            "parent_list_ids": {
                "type": "string",
                "description": "A comma separated list up to 50 in size, to filter segments on",
            },
            "no_parent_list_id": {
                "type": "boolean",
                "description": "If set to true, segments with an empty value of parent_list_id will be returned in the filter",
            },
        },
    ),
    _cap(
        "create_segment",
        "Create a segment that matches contacts with an SGQL query",
        "contacts.write",
        {
            "name": {"type": "string", "description": "Name of the segment"},
            "parent_list_ids": {
                "type": "array",
                "description": "The array of list ids to filter contacts on when building this segment",
                "items": {"type": "string"},
            },
            "query_dsl": {
                "type": "string",
                "description": "SQL query which will filter contacts based on the conditions provided",
            },
        },
        ["name", "query_dsl"],
        destructive=True,
    ),
    _cap(
        "get_segment",
        "Get a segment's query, contact count and an optional contact sample",
        "contacts.read",
        {
            "segment_id": {
                "type": "string",
                "description": "Segment ID from list_segments",
                "x-enum-from": "sendgrid.list_segments",
                "x-enum-value-path": "$.segments[*].id",
                "x-enum-label-path": "$.segments[*].name",
            },
            "contacts_sample": {
                "type": "boolean",
                "description": "Include a sample of matching contacts; defaults to true",
            },
        },
        ["segment_id"],
    ),
    _cap(
        "update_segment",
        "Change a segment's name or query",
        "contacts.write",
        {
            "segment_id": {
                "type": "string",
                "description": "Segment ID from list_segments",
                "x-enum-from": "sendgrid.list_segments",
                "x-enum-value-path": "$.segments[*].id",
                "x-enum-label-path": "$.segments[*].name",
            },
            "name": {"type": "string", "description": "Name of the segment"},
            "query_dsl": {
                "type": "string",
                "description": "SQL query which will filter contacts based on the conditions provided",
            },
        },
        ["segment_id"],
        destructive=True,
    ),
    _cap(
        "delete_segment",
        "Delete a segment; its contacts are kept",
        "contacts.write",
        {
            "segment_id": {
                "type": "string",
                "description": "Segment ID from list_segments",
                "x-enum-from": "sendgrid.list_segments",
                "x-enum-value-path": "$.segments[*].id",
                "x-enum-label-path": "$.segments[*].name",
            }
        },
        ["segment_id"],
        destructive=True,
    ),
    _cap(
        "refresh_segment",
        "Recalculate a segment's membership now instead of on the schedule",
        "contacts.write",
        {
            "segment_id": {
                "type": "string",
                "description": "Segment ID from list_segments",
                "x-enum-from": "sendgrid.list_segments",
                "x-enum-value-path": "$.segments[*].id",
                "x-enum-label-path": "$.segments[*].name",
            },
            "user_time_zone": {"type": "string", "description": "The user's timezone"},
        },
        ["segment_id", "user_time_zone"],
        destructive=True,
    ),
    _cap(
        "create_sender",
        "Create a Marketing sender identity; SendGrid emails a verification link",
        "senders.write",
        {
            "nickname": {
                "type": "string",
                "description": "Label for this sender, shown only in SendGrid",
            },
            "from": {
                "type": "object",
                "description": "From address object with email and name",
            },
            "reply_to": {
                "type": "object",
                "description": "Reply-to object with email and name",
            },
            "address": {
                "type": "string",
                "description": "Street address of the sender",
            },
            "address_2": {
                "type": "string",
                "description": "Second line of the street address",
            },
            "city": {"type": "string", "description": "City"},
            "state": {"type": "string", "description": "State or region"},
            "zip": {"type": "string", "description": "Postal code"},
            "country": {"type": "string", "description": "Country"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["nickname", "from", "reply_to", "address", "city", "country"],
        destructive=True,
    ),
    _cap(
        "get_sender",
        "Get one Marketing sender identity and its verification status",
        "senders.read",
        {
            "sender_id": {
                "type": "integer",
                "description": "Sender ID from list_senders",
                "x-enum-from": "sendgrid.list_senders",
                "x-enum-value-path": "$.senders[*].id",
                "x-enum-label-path": "$.senders[*].nickname",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["sender_id"],
    ),
    _cap(
        "update_sender",
        "Change a Marketing sender's from, reply-to or postal address details",
        "senders.write",
        {
            "sender_id": {
                "type": "integer",
                "description": "Sender ID from list_senders",
                "x-enum-from": "sendgrid.list_senders",
                "x-enum-value-path": "$.senders[*].id",
                "x-enum-label-path": "$.senders[*].nickname",
            },
            "nickname": {
                "type": "string",
                "description": "Label for this sender, shown only in SendGrid",
            },
            "from": {
                "type": "object",
                "description": "From address object with email and name",
            },
            "reply_to": {
                "type": "object",
                "description": "Reply-to object with email and name",
            },
            "address": {
                "type": "string",
                "description": "Street address of the sender",
            },
            "address_2": {
                "type": "string",
                "description": "Second line of the street address",
            },
            "city": {"type": "string", "description": "City"},
            "state": {"type": "string", "description": "State or region"},
            "zip": {"type": "string", "description": "Postal code"},
            "country": {"type": "string", "description": "Country"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["sender_id"],
        destructive=True,
    ),
    _cap(
        "delete_sender",
        "Delete a Marketing sender identity",
        "senders.write",
        {
            "sender_id": {
                "type": "integer",
                "description": "Sender ID from list_senders",
                "x-enum-from": "sendgrid.list_senders",
                "x-enum-value-path": "$.senders[*].id",
                "x-enum-label-path": "$.senders[*].nickname",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["sender_id"],
        destructive=True,
    ),
    _cap(
        "resend_sender_verification",
        "Email the sender's verification link again",
        "senders.write",
        {
            "sender_id": {
                "type": "integer",
                "description": "Sender ID from list_senders",
                "x-enum-from": "sendgrid.list_senders",
                "x-enum-value-path": "$.senders[*].id",
                "x-enum-label-path": "$.senders[*].nickname",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["sender_id"],
        destructive=True,
    ),
    _cap(
        "list_verified_senders",
        "List single sender identities with their verification status",
        "senders.read",
        {
            "limit": {
                "type": "number",
                "description": "Maximum number of results to return",
            },
            "lastSeenID": {
                "type": "number",
                "description": "Return senders with IDs after this one, for pagination",
            },
            "id": {
                "type": "integer",
                "description": "Return only this verified sender ID",
            },
        },
    ),
    _cap(
        "create_verified_sender",
        "Add a single sender identity; SendGrid emails a verification link",
        "senders.write",
        {
            "nickname": {
                "type": "string",
                "description": "Label for this sender, shown only in SendGrid",
            },
            "from_email": {"type": "string", "description": "Sender email address"},
            "from_name": {"type": "string", "description": "Sender display name"},
            "reply_to": {"type": "string", "description": "Reply-to email address"},
            "reply_to_name": {"type": "string", "description": "Reply-to display name"},
            "address": {
                "type": "string",
                "description": "Street address of the sender",
            },
            "address2": {
                "type": "string",
                "description": "Second line of the street address",
            },
            "state": {"type": "string", "description": "State or region"},
            "city": {"type": "string", "description": "City"},
            "zip": {"type": "string", "description": "Postal code"},
            "country": {"type": "string", "description": "Country"},
        },
        ["nickname", "from_email", "reply_to"],
        destructive=True,
    ),
    _cap(
        "update_verified_sender",
        "Change a single sender's from, reply-to or postal address details",
        "senders.write",
        {
            "verified_sender_id": {
                "type": "string",
                "description": "Verified sender ID from list_verified_senders",
                "x-enum-from": "sendgrid.list_verified_senders",
                "x-enum-value-path": "$.verified_senders[*].id",
                "x-enum-label-path": "$.verified_senders[*].nickname",
            },
            "nickname": {
                "type": "string",
                "description": "Label for this sender, shown only in SendGrid",
            },
            "from_email": {"type": "string", "description": "Sender email address"},
            "from_name": {"type": "string", "description": "Sender display name"},
            "reply_to": {"type": "string", "description": "Reply-to email address"},
            "reply_to_name": {"type": "string", "description": "Reply-to display name"},
            "address": {
                "type": "string",
                "description": "Street address of the sender",
            },
            "address2": {
                "type": "string",
                "description": "Second line of the street address",
            },
            "state": {"type": "string", "description": "State or region"},
            "city": {"type": "string", "description": "City"},
            "zip": {"type": "string", "description": "Postal code"},
            "country": {"type": "string", "description": "Country"},
        },
        ["verified_sender_id", "nickname", "from_email", "reply_to"],
        destructive=True,
    ),
    _cap(
        "delete_verified_sender",
        "Delete a single sender identity",
        "senders.write",
        {
            "verified_sender_id": {
                "type": "string",
                "description": "Verified sender ID from list_verified_senders",
                "x-enum-from": "sendgrid.list_verified_senders",
                "x-enum-value-path": "$.verified_senders[*].id",
                "x-enum-label-path": "$.verified_senders[*].nickname",
            }
        },
        ["verified_sender_id"],
        destructive=True,
    ),
    _cap(
        "resend_verified_sender",
        "Email the single sender's verification link again",
        "senders.write",
        {
            "verified_sender_id": {
                "type": "string",
                "description": "Verified sender ID from list_verified_senders",
                "x-enum-from": "sendgrid.list_verified_senders",
                "x-enum-value-path": "$.verified_senders[*].id",
                "x-enum-label-path": "$.verified_senders[*].nickname",
            }
        },
        ["verified_sender_id"],
        destructive=True,
    ),
    _cap(
        "list_verified_sender_domains",
        "List domains that cannot be used for verified senders",
        "senders.read",
        {},
    ),
    _cap(
        "get_verified_sender_steps",
        "Get which sender verification steps are complete",
        "senders.read",
        {},
    ),
    _cap(
        "verify_sender_token",
        "Complete sender verification with the token from the verification email",
        "senders.write",
        {
            "token": {
                "type": "string",
                "description": "Verification token from the sender verification email link",
            }
        },
        ["token"],
        destructive=True,
    ),
    _cap(
        "list_designs",
        "List Design Library email designs",
        "design_library.read",
        {
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
                "minimum": 0,
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
            "summary": {
                "type": "boolean",
                "description": "Set to false to return all fields",
            },
        },
    ),
    _cap(
        "create_design",
        "Save a new email design to the Design Library",
        "design_library.create",
        {
            "name": {"type": "string", "description": "The name of the new design"},
            "editor": {
                "type": "string",
                "description": "Editor used to build the content",
                "enum": ["code", "design"],
            },
            "html_content": {
                "type": "string",
                "description": "The HTML content of the Design",
            },
            "plain_content": {
                "type": "string",
                "description": "Plain text content of the Design",
            },
        },
        ["html_content"],
        destructive=True,
    ),
    _cap(
        "get_design",
        "Get a design with its HTML and plain text content",
        "design_library.read",
        {
            "design_id": {
                "type": "string",
                "description": "Design ID from list_designs",
                "x-enum-from": "sendgrid.list_designs",
                "x-enum-value-path": "$.designs[*].id",
                "x-enum-label-path": "$.designs[*].name",
            }
        },
        ["design_id"],
    ),
    _cap(
        "update_design",
        "Change a design's name, subject, categories or content",
        "design_library.update",
        {
            "design_id": {
                "type": "string",
                "description": "Design ID from list_designs",
                "x-enum-from": "sendgrid.list_designs",
                "x-enum-value-path": "$.designs[*].id",
                "x-enum-label-path": "$.designs[*].name",
            },
            "name": {"type": "string", "description": "Name of the Design"},
            "html_content": {
                "type": "string",
                "description": "The HTML content of the Design",
            },
            "plain_content": {
                "type": "string",
                "description": "Plain text content of the Design",
            },
            "generate_plain_content": {
                "type": "boolean",
                "description": "If true, plain_content is always generated from html_content",
            },
            "subject": {"type": "string", "description": "Subject of the Design"},
            "categories": {
                "type": "array",
                "description": "The list of categories applied to the design",
                "items": {"type": "string"},
            },
        },
        ["design_id"],
        destructive=True,
    ),
    _cap(
        "duplicate_design",
        "Copy a design into a new Design Library entry",
        "design_library.create",
        {
            "design_id": {
                "type": "string",
                "description": "Design ID from list_designs",
                "x-enum-from": "sendgrid.list_designs",
                "x-enum-value-path": "$.designs[*].id",
                "x-enum-label-path": "$.designs[*].name",
            },
            "name": {"type": "string", "description": "The name of the new design"},
            "editor": {
                "type": "string",
                "description": "Editor used to build the content",
                "enum": ["code", "design"],
            },
        },
        ["design_id"],
        destructive=True,
    ),
    _cap(
        "delete_design",
        "Delete a design from the Design Library",
        "design_library.delete",
        {
            "design_id": {
                "type": "string",
                "description": "Design ID from list_designs",
                "x-enum-from": "sendgrid.list_designs",
                "x-enum-value-path": "$.designs[*].id",
                "x-enum-label-path": "$.designs[*].name",
            }
        },
        ["design_id"],
        destructive=True,
    ),
    _cap(
        "list_prebuilt_designs",
        "List SendGrid's pre-built email designs",
        "design_library.read",
        {
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
                "minimum": 0,
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
            "summary": {
                "type": "boolean",
                "description": "Set to false to return all fields",
            },
        },
    ),
    _cap(
        "get_prebuilt_design",
        "Get a pre-built design with its HTML content",
        "design_library.read",
        {
            "prebuilt_design_id": {
                "type": "string",
                "description": "Pre-built design ID from list_prebuilt_designs",
                "x-enum-from": "sendgrid.list_prebuilt_designs",
                "x-enum-value-path": "$.designs[*].id",
                "x-enum-label-path": "$.designs[*].name",
            }
        },
        ["prebuilt_design_id"],
    ),
    _cap(
        "duplicate_prebuilt_design",
        "Copy a pre-built design into the account's Design Library",
        "design_library.create",
        {
            "prebuilt_design_id": {
                "type": "string",
                "description": "Pre-built design ID from list_prebuilt_designs",
                "x-enum-from": "sendgrid.list_prebuilt_designs",
                "x-enum-value-path": "$.designs[*].id",
                "x-enum-label-path": "$.designs[*].name",
            },
            "name": {"type": "string", "description": "The name of the new design"},
            "editor": {
                "type": "string",
                "description": "Editor used to build the content",
                "enum": ["code", "design"],
            },
        },
        ["prebuilt_design_id"],
        destructive=True,
    ),
    _cap(
        "list_single_sends",
        "List Single Sends with their status and schedule",
        "marketing.read",
        {
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
        },
    ),
    _cap(
        "create_single_send",
        "Create a draft Single Send; nothing is sent until it is scheduled",
        "marketing.write",
        {
            "name": {"type": "string", "description": "The name of the Single Send"},
            "categories": {
                "type": "array",
                "description": "The categories to associate with this Single Send",
                "items": {"type": "string"},
            },
            "send_at": {
                "type": "string",
                "description": "Set this property to an ISO 8601 formatted date-time when you would like to send the Single Send",
            },
            "send_to": {
                "type": "object",
                "description": "Recipients object with list_ids, segment_ids, or all",
            },
            "email_config": {
                "type": "object",
                "description": "Email settings object with subject, html_content, sender_id, and more",
            },
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "get_single_send",
        "Get Single Send by ID",
        "marketing.read",
        {
            "single_send_id": {
                "type": "string",
                "description": "Single Send ID from list_single_sends",
                "x-enum-from": "sendgrid.list_single_sends",
                "x-enum-value-path": "$.single_sends[*].id",
                "x-enum-label-path": "$.single_sends[*].name",
            }
        },
        ["single_send_id"],
    ),
    _cap(
        "update_single_send",
        "Change a draft Single Send's content, recipients or send time",
        "marketing.write",
        {
            "single_send_id": {
                "type": "string",
                "description": "Single Send ID from list_single_sends",
                "x-enum-from": "sendgrid.list_single_sends",
                "x-enum-value-path": "$.single_sends[*].id",
                "x-enum-label-path": "$.single_sends[*].name",
            },
            "name": {"type": "string", "description": "The name of the Single Send"},
            "categories": {
                "type": "array",
                "description": "The categories to associate with this Single Send",
                "items": {"type": "string"},
            },
            "send_at": {
                "type": "string",
                "description": "Set this property to an ISO 8601 formatted date-time when you would like to send the Single Send",
            },
            "send_to": {
                "type": "object",
                "description": "Recipients object with list_ids, segment_ids, or all",
            },
            "email_config": {
                "type": "object",
                "description": "Email settings object with subject, html_content, sender_id, and more",
            },
        },
        ["single_send_id", "name"],
        destructive=True,
    ),
    _cap(
        "duplicate_single_send",
        "Copy a Single Send into a new draft",
        "marketing.write",
        {
            "single_send_id": {
                "type": "string",
                "description": "Single Send ID from list_single_sends",
                "x-enum-from": "sendgrid.list_single_sends",
                "x-enum-value-path": "$.single_sends[*].id",
                "x-enum-label-path": "$.single_sends[*].name",
            },
            "name": {
                "type": "string",
                "description": "The name of the duplicate Single Send",
            },
        },
        ["single_send_id"],
        destructive=True,
    ),
    _cap(
        "delete_single_send",
        "Delete Single Send by ID",
        "marketing.write",
        {
            "single_send_id": {
                "type": "string",
                "description": "Single Send ID from list_single_sends",
                "x-enum-from": "sendgrid.list_single_sends",
                "x-enum-value-path": "$.single_sends[*].id",
                "x-enum-label-path": "$.single_sends[*].name",
            }
        },
        ["single_send_id"],
        destructive=True,
    ),
    _cap(
        "delete_single_sends",
        "Bulk delete Single Sends by ID",
        "marketing.write",
        {
            "ids": {
                "type": "array",
                "description": "Single Send IDs from list_single_sends, up to 50",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 50,
            }
        },
        ["ids"],
        destructive=True,
    ),
    _cap(
        "schedule_single_send",
        "Schedule or immediately send a Single Send to its recipients. Irreversible.",
        "marketing.write",
        {
            "single_send_id": {
                "type": "string",
                "description": "Single Send ID from list_single_sends",
                "x-enum-from": "sendgrid.list_single_sends",
                "x-enum-value-path": "$.single_sends[*].id",
                "x-enum-label-path": "$.single_sends[*].name",
            },
            "send_at": {
                "type": "string",
                "description": "The ISO 8601 time at which to send the Single Send",
            },
        },
        ["single_send_id", "send_at"],
        destructive=True,
    ),
    _cap(
        "unschedule_single_send",
        "Cancel the schedule of a Single Send",
        "marketing.write",
        {
            "single_send_id": {
                "type": "string",
                "description": "Single Send ID from list_single_sends",
                "x-enum-from": "sendgrid.list_single_sends",
                "x-enum-value-path": "$.single_sends[*].id",
                "x-enum-label-path": "$.single_sends[*].name",
            }
        },
        ["single_send_id"],
        destructive=True,
    ),
    _cap(
        "list_single_send_categories",
        "List the categories used on Single Sends",
        "marketing.read",
        {},
    ),
    _cap(
        "search_single_sends",
        "Find Single Sends by name, status or category",
        "marketing.read",
        {
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
            "name": {
                "type": "string",
                "description": "Leading and trailing wildcard search on name of the Single Send",
            },
            "status": {
                "type": "array",
                "description": "Match Single Sends in any of these statuses",
                "items": {
                    "type": "string",
                    "enum": ["draft", "scheduled", "triggered"],
                },
            },
            "categories": {
                "type": "array",
                "description": "Match Single Sends that have any of these categories",
                "items": {"type": "string"},
            },
        },
    ),
    _cap(
        "send_test_marketing_email",
        "Send a test marketing email to up to 10 addresses",
        "marketing.write",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "version_id_override": {
                "type": "string",
                "description": "Template version ID to use instead of the active version",
            },
            "sender_id": {
                "type": "integer",
                "description": "Sender ID from list_senders",
                "x-enum-from": "sendgrid.list_senders",
                "x-enum-value-path": "$.senders[*].id",
                "x-enum-label-path": "$.senders[*].nickname",
            },
            "custom_unsubscribe_url": {
                "type": "string",
                "description": "A custom unsubscribe URL",
            },
            "suppression_group_id": {
                "type": "integer",
                "description": "Unsubscribe group ID from list_unsubscribe_groups",
                "x-enum-from": "sendgrid.list_unsubscribe_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            },
            "emails": {
                "type": "array",
                "description": "An array of email addresses you want to send the test message to",
                "items": {"type": "string"},
            },
            "from_address": {
                "type": "string",
                "description": "You can either specify this address or specify a verified sender ID",
            },
        },
        ["template_id", "emails"],
        destructive=True,
    ),
    _cap(
        "list_automation_stats",
        "List delivery and engagement stats for Marketing automations",
        "marketing.read",
        {
            "automation_ids": {
                "type": "array",
                "description": "Automation IDs to include; omit for all",
                "items": {"type": "string"},
            },
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
                "minimum": 1,
                "maximum": 50,
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
        },
    ),
    _cap(
        "get_automation_stats",
        "Get Automation Stats by ID",
        "marketing.read",
        {
            "automation_id": {
                "type": "string",
                "description": "Automation ID from list_automation_stats",
                "x-enum-from": "sendgrid.list_automation_stats",
                "x-enum-value-path": "$.automations[*].id",
                "x-enum-label-path": "$.automations[*].id",
            },
            "group_by": {
                "type": "array",
                "description": "Break stats down by automation step",
                "items": {"type": "string", "enum": ["step_id"]},
            },
            "step_ids": {
                "type": "array",
                "description": "Comma-separated list of step_ids that you want the link stats for",
                "items": {"type": "string"},
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "total"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "timezone": {
                "type": "string",
                "description": "IANA time zone name used to bucket stats, such as America/Chicago",
            },
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
                "minimum": 1,
                "maximum": 50,
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
        },
        ["automation_id"],
    ),
    _cap(
        "list_automation_link_stats",
        "Get Automation Click Tracking Stats by ID",
        "marketing.read",
        {
            "automation_id": {
                "type": "string",
                "description": "Automation ID from list_automation_stats",
                "x-enum-from": "sendgrid.list_automation_stats",
                "x-enum-value-path": "$.automations[*].id",
                "x-enum-label-path": "$.automations[*].id",
            },
            "group_by": {
                "type": "array",
                "description": "Break link stats down by automation step",
                "items": {"type": "string", "enum": ["step_id"]},
            },
            "step_ids": {
                "type": "array",
                "description": "Comma-separated list of step_ids that you want the link stats for",
                "items": {"type": "string"},
            },
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
                "minimum": 1,
                "maximum": 50,
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
        },
        ["automation_id"],
    ),
    _cap(
        "export_automation_stats",
        "Export automation stats as CSV",
        "marketing.read",
        {
            "ids": {
                "type": "array",
                "description": "The IDs of Single Sends for which to export stats",
                "items": {"type": "string"},
            },
            "timezone": {
                "type": "string",
                "description": "IANA time zone name used to bucket stats, such as America/Chicago",
            },
        },
    ),
    _cap(
        "list_single_send_stats",
        "Get All Single Sends Stats",
        "marketing.read",
        {
            "singlesend_ids": {
                "type": "array",
                "description": "Single Send IDs to include; omit for all",
                "items": {"type": "string"},
            },
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
                "minimum": 1,
                "maximum": 50,
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
        },
    ),
    _cap(
        "get_single_send_stats",
        "Get Single Send Stats by ID",
        "marketing.read",
        {
            "single_send_id": {
                "type": "string",
                "description": "Single Send ID from list_single_sends",
                "x-enum-from": "sendgrid.list_single_sends",
                "x-enum-value-path": "$.single_sends[*].id",
                "x-enum-label-path": "$.single_sends[*].name",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "total"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "timezone": {
                "type": "string",
                "description": "IANA time zone name used to bucket stats, such as America/Chicago",
            },
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
                "minimum": 1,
                "maximum": 50,
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
            "group_by": {
                "type": "array",
                "description": "Break stats down by A/B variation or phase",
                "items": {"type": "string", "enum": ["ab_variation", "ab_phase"]},
            },
        },
        ["single_send_id"],
    ),
    _cap(
        "list_single_send_link_stats",
        "Get Single Send Click Tracking Stats by ID",
        "marketing.read",
        {
            "single_send_id": {
                "type": "string",
                "description": "Single Send ID from list_single_sends",
                "x-enum-from": "sendgrid.list_single_sends",
                "x-enum-value-path": "$.single_sends[*].id",
                "x-enum-label-path": "$.single_sends[*].name",
            },
            "page_size": {
                "type": "integer",
                "description": "Number of results per page",
                "minimum": 1,
                "maximum": 50,
            },
            "page_token": {
                "type": "string",
                "description": "Page token from the previous response _metadata",
            },
            "group_by": {
                "type": "array",
                "description": "Break link stats down by A/B variation or phase",
                "items": {"type": "string", "enum": ["ab_variation", "ab_phase"]},
            },
            "ab_variation_id": {
                "type": "string",
                "description": "Only stats for this A/B variation ID",
            },
            "ab_phase_id": {
                "type": "string",
                "description": "Only stats for this A/B phase",
                "enum": ["test", "send"],
            },
        },
        ["single_send_id"],
    ),
    _cap(
        "export_single_send_stats",
        "Export Single Send stats as CSV",
        "marketing.read",
        {
            "ids": {
                "type": "array",
                "description": "The IDs of Single Sends for which to export stats",
                "items": {"type": "string"},
            },
            "timezone": {
                "type": "string",
                "description": "IANA time zone name used to bucket stats, such as America/Chicago",
            },
        },
    ),
    _cap(
        "list_browser_stats",
        "Retrieve email statistics by browser",
        "browsers.stats.read",
        {
            "browsers": {
                "type": "string",
                "description": "The browsers to get statistics for",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["start_date"],
    ),
    _cap(
        "list_categories",
        "List the categories used to tag sent email",
        "categories.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 1,
            },
            "category": {
                "type": "string",
                "description": "Allows you to perform a prefix search on this particular category",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "list_category_stats",
        "Retrieve Email Statistics for Categories",
        "categories.stats.read",
        {
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "categories": {
                "type": "string",
                "description": "The individual categories that you want to retrieve statistics for",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["start_date", "categories"],
    ),
    _cap(
        "get_category_stat_sums",
        "Retrieve sums of email stats for each category",
        "categories.stats.sums.read",
        {
            "sort_by_metric": {
                "type": "string",
                "description": "Metric to sort results by",
            },
            "sort_by_direction": {
                "type": "string",
                "description": "Sort direction",
                "enum": ["desc", "asc"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["start_date"],
    ),
    _cap(
        "list_client_stats",
        "Retrieve email statistics by client type",
        "clients.stats.read",
        {
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["start_date"],
    ),
    _cap(
        "list_client_type_stats",
        "Retrieve stats by a specific client type",
        "clients.stats.read",
        {
            "client_type": {
                "type": "string",
                "description": "Email client type",
                "enum": ["phone", "tablet", "webmail", "desktop"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["client_type", "start_date"],
    ),
    _cap(
        "list_device_stats",
        "Retrieve email statistics by device type",
        "devices.stats.read",
        {
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["start_date"],
    ),
    _cap(
        "list_geo_stats",
        "Retrieve email statistics by country and state/province",
        "geo.stats.read",
        {
            "country": {
                "type": "string",
                "description": "Country",
                "enum": ["US", "CA"],
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["start_date"],
    ),
    _cap(
        "list_mailbox_provider_stats",
        "Retrieve email statistics by mailbox provider",
        "mailbox_providers.stats.read",
        {
            "mailbox_providers": {
                "type": "string",
                "description": "The mail box providers to get statistics for",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["start_date"],
    ),
    _cap(
        "list_engagement_quality_scores",
        "Get Engagement Quality scores for the account",
        "stats.read",
        {
            "from": {
                "type": "string",
                "description": "The starting date in YYYY-MM-DD format (UTC) for which you want to retrieve scores",
            },
            "to": {
                "type": "string",
                "description": "The ending date in YYYY-MM-DD format (UTC) for which you want to retrieve scores",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["from", "to"],
    ),
    _cap(
        "list_subuser_engagement_quality_scores",
        "Get Engagement Quality scores for subusers",
        "stats.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 0,
                "maximum": 1000,
            },
            "date": {"type": "string", "description": "Score date in UTC (YYYY-MM-DD)"},
            "after_key": {
                "type": "integer",
                "description": "Pagination key from the previous response _metadata",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["date"],
    ),
    _cap(
        "list_parse_stats",
        "Get Inbound Parse Webhook statistics",
        "user.webhooks.parse.stats.read",
        {
            "limit": {
                "type": "string",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "string",
                "description": "Number of results to skip for pagination",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["start_date"],
    ),
    _cap(
        "list_partner_settings",
        "List partner integration settings and whether each is enabled",
        "partner_settings.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "list_scopes",
        "List the permission scopes granted to the connected API key",
        "scopes.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "erase_recipient_data",
        "Permanently erase stored data for recipient email addresses. Irreversible.",
        "recipients.erasejob.create",
        {
            "email_addresses": {
                "type": "array",
                "description": "List of unique recipient email addresses whose PII will be erased",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email_addresses"],
        destructive=True,
    ),
    _cap(
        "list_sso_integrations",
        "List SAML single sign-on integrations",
        "sso.settings.read",
        {
            "si": {
                "type": "boolean",
                "description": "If this parameter is set to true, the response will include the completed_integration field",
            }
        },
    ),
    _cap(
        "create_sso_integration",
        "Add a SAML single sign-on integration for teammates",
        "sso.settings.create",
        {
            "name": {"type": "string", "description": "The name of your integration"},
            "enabled": {
                "type": "boolean",
                "description": "Indicates if the integration is enabled",
            },
            "signin_url": {
                "type": "string",
                "description": "The IdP's SAML POST endpoint",
            },
            "signout_url": {
                "type": "string",
                "description": "This URL is relevant only for an IdP-initiated authentication flow",
            },
            "entity_id": {
                "type": "string",
                "description": "An identifier provided by your IdP to identify Twilio SendGrid in the SAML interaction",
            },
            "completed_integration": {
                "type": "boolean",
                "description": "Indicates if the integration is complete",
            },
        },
        ["name", "enabled", "signin_url", "signout_url", "entity_id"],
        destructive=True,
    ),
    _cap(
        "get_sso_integration",
        "Get one SSO integration's sign-in URLs and status",
        "sso.settings.read",
        {
            "sso_integration_id": {
                "type": "string",
                "description": "SSO integration ID from list_sso_integrations",
                "x-enum-from": "sendgrid.list_sso_integrations",
                "x-enum-value-path": "$.integrations[*].id",
                "x-enum-label-path": "$.integrations[*].name",
            },
            "si": {
                "type": "boolean",
                "description": "If this parameter is set to true, the response will include the completed_integration field",
            },
        },
        ["sso_integration_id"],
    ),
    _cap(
        "update_sso_integration",
        "Change an SSO integration's URLs, entity ID or enabled state",
        "sso.settings.update",
        {
            "sso_integration_id": {
                "type": "string",
                "description": "SSO integration ID from list_sso_integrations",
                "x-enum-from": "sendgrid.list_sso_integrations",
                "x-enum-value-path": "$.integrations[*].id",
                "x-enum-label-path": "$.integrations[*].name",
            },
            "si": {
                "type": "boolean",
                "description": "If this parameter is set to true, the response will include the completed_integration field",
            },
            "name": {"type": "string", "description": "The name of your integration"},
            "enabled": {
                "type": "boolean",
                "description": "Indicates if the integration is enabled",
            },
            "signin_url": {
                "type": "string",
                "description": "The IdP's SAML POST endpoint",
            },
            "signout_url": {
                "type": "string",
                "description": "This URL is relevant only for an IdP-initiated authentication flow",
            },
            "entity_id": {
                "type": "string",
                "description": "An identifier provided by your IdP to identify Twilio SendGrid in the SAML interaction",
            },
            "completed_integration": {
                "type": "boolean",
                "description": "Indicates if the integration is complete",
            },
        },
        [
            "sso_integration_id",
            "name",
            "enabled",
            "signin_url",
            "signout_url",
            "entity_id",
        ],
        destructive=True,
    ),
    _cap(
        "delete_sso_integration",
        "Delete an SSO integration",
        "sso.settings.delete",
        {
            "sso_integration_id": {
                "type": "string",
                "description": "SSO integration ID from list_sso_integrations",
                "x-enum-from": "sendgrid.list_sso_integrations",
                "x-enum-value-path": "$.integrations[*].id",
                "x-enum-label-path": "$.integrations[*].name",
            }
        },
        ["sso_integration_id"],
        destructive=True,
    ),
    _cap(
        "list_sso_integration_certificates",
        "Get All SSO Certificates by Integration",
        "sso.settings.read",
        {
            "sso_integration_id": {
                "type": "string",
                "description": "SSO integration ID from list_sso_integrations",
                "x-enum-from": "sendgrid.list_sso_integrations",
                "x-enum-value-path": "$.integrations[*].id",
                "x-enum-label-path": "$.integrations[*].name",
            }
        },
        ["sso_integration_id"],
    ),
    _cap(
        "create_sso_certificate",
        "Upload an identity provider certificate for an SSO integration",
        "sso.settings.create",
        {
            "public_certificate": {
                "type": "string",
                "description": "IdP public certificate used to verify signed SAML requests",
            },
            "enabled": {
                "type": "boolean",
                "description": "Indicates if the certificate is enabled",
            },
            "sso_integration_id": {
                "type": "string",
                "description": "SSO integration ID from list_sso_integrations",
                "x-enum-from": "sendgrid.list_sso_integrations",
                "x-enum-value-path": "$.integrations[*].id",
                "x-enum-label-path": "$.integrations[*].name",
            },
        },
        ["public_certificate", "sso_integration_id"],
        destructive=True,
    ),
    _cap(
        "get_sso_certificate",
        "Get an SSO certificate and its integration",
        "sso.settings.read",
        {
            "cert_id": {
                "type": "string",
                "description": "SSO certificate ID from list_sso_integration_certificates",
            }
        },
        ["cert_id"],
    ),
    _cap(
        "update_sso_certificate",
        "Replace an SSO certificate or turn it on or off",
        "sso.settings.update",
        {
            "cert_id": {
                "type": "string",
                "description": "SSO certificate ID from list_sso_integration_certificates",
            },
            "public_certificate": {
                "type": "string",
                "description": "IdP public certificate used to verify signed SAML requests",
            },
            "enabled": {
                "type": "boolean",
                "description": "Indicates whether or not the certificate is enabled",
            },
            "sso_integration_id": {
                "type": "string",
                "description": "SSO integration ID from list_sso_integrations",
                "x-enum-from": "sendgrid.list_sso_integrations",
                "x-enum-value-path": "$.integrations[*].id",
                "x-enum-label-path": "$.integrations[*].name",
            },
        },
        ["cert_id"],
        destructive=True,
    ),
    _cap(
        "delete_sso_certificate",
        "Delete an SSO certificate",
        "sso.settings.delete",
        {
            "cert_id": {
                "type": "string",
                "description": "SSO certificate ID from list_sso_integration_certificates",
            }
        },
        ["cert_id"],
        destructive=True,
    ),
    _cap(
        "create_sso_teammate",
        "Add a teammate who signs in through SSO, with their permissions",
        "sso.teammates.create",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "first_name": {
                "type": "string",
                "description": "Set this property to the Teammate's first name",
            },
            "last_name": {
                "type": "string",
                "description": "Set this property to the Teammate's last name",
            },
            "is_admin": {
                "type": "boolean",
                "description": "Set this property to true if the Teammate has admin permissions",
            },
            "persona": {
                "type": "string",
                "description": "Preset permission set for the teammate",
                "enum": ["accountant", "developer", "marketer", "observer"],
            },
            "scopes": {
                "type": "array",
                "description": "Add or remove permissions from a Teammate using this scopes property",
                "items": {"type": "string"},
            },
            "has_restricted_subuser_access": {
                "type": "boolean",
                "description": "Set this property to true to give the Teammate permissions to operate only on behalf of a Subuser",
            },
            "subuser_access": {
                "type": "array",
                "description": "Specify which Subusers the Teammate may access and act on behalf of with this property",
                "items": {"type": "object"},
            },
        },
        ["email", "first_name", "last_name"],
        destructive=True,
    ),
    _cap(
        "update_sso_teammate",
        "Change an SSO teammate's name, admin flag or permissions",
        "sso.teammates.update",
        {
            "username": {
                "type": "string",
                "description": "Teammate username from list_teammates",
                "x-enum-from": "sendgrid.list_teammates",
                "x-enum-value-path": "$.teammates[*].username",
                "x-enum-label-path": "$.teammates[*].email",
            },
            "first_name": {
                "type": "string",
                "description": "Set this property to the Teammate's first name",
            },
            "last_name": {
                "type": "string",
                "description": "Set this property to the Teammate's last name",
            },
            "is_admin": {
                "type": "boolean",
                "description": "Set this property to true if the Teammate has admin permissions",
            },
            "persona": {
                "type": "string",
                "description": "Preset permission set for the teammate",
                "enum": ["accountant", "developer", "marketer", "observer"],
            },
            "scopes": {
                "type": "array",
                "description": "Add or remove permissions from a Teammate using this scopes property",
                "items": {"type": "string"},
            },
            "has_restricted_subuser_access": {
                "type": "boolean",
                "description": "Set this property to true to give the Teammate permissions to operate only on behalf of a Subuser",
            },
            "subuser_access": {
                "type": "array",
                "description": "Specify which Subusers the Teammate may access and act on behalf of with this property",
                "items": {"type": "object"},
            },
        },
        ["username", "first_name", "last_name"],
        destructive=True,
    ),
    _cap(
        "list_subusers",
        "List subusers with their email and enabled state",
        "subusers.read",
        {
            "username": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "region": {
                "type": "string",
                "description": "Data region, us or eu",
                "enum": ["all", "global", "eu"],
            },
            "include_region": {
                "type": "boolean",
                "description": "Include the region for each IP in the response",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
        },
    ),
    _cap(
        "create_subuser",
        "Create a subuser account with its own login and sending IPs",
        "subusers.create",
        {
            "username": {
                "type": "string",
                "description": "Username for the new subuser",
            },
            "email": {"type": "string", "description": "Email address to look up"},
            "password": {
                "type": "string",
                "description": "Password for the new subuser login",
            },
            "ips": {
                "type": "array",
                "description": "The IP addresses that should be assigned to this subuser",
                "items": {"type": "string"},
            },
            "region": {
                "type": "string",
                "description": "Data region, us or eu",
                "enum": ["global", "eu"],
            },
            "include_region": {
                "type": "boolean",
                "description": "Include the region for each IP in the response",
            },
        },
        ["username", "email", "password", "ips"],
        destructive=True,
    ),
    _cap(
        "update_subuser",
        "Enable or disable a subuser",
        "subusers.update",
        {
            "subuser_name": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "disabled": {
                "type": "boolean",
                "description": "Whether or not this subuser is disabled",
            },
        },
        ["subuser_name"],
        destructive=True,
    ),
    _cap(
        "delete_subuser",
        "Permanently delete a subuser and its data",
        "subusers.delete",
        {
            "subuser_name": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
        ["subuser_name"],
        destructive=True,
    ),
    _cap(
        "update_subuser_website_access",
        "Enable or disable website access for a subuser",
        "subusers.update",
        {
            "subuser_name": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "disabled": {
                "type": "boolean",
                "description": "Whether or not to disable website access to the Subuser",
            },
        },
        ["subuser_name"],
        destructive=True,
    ),
    _cap(
        "get_subuser_credits",
        "Get the Credits for a Subuser",
        "subusers.credits.read",
        {
            "subuser_name": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
        ["subuser_name"],
    ),
    _cap(
        "update_subuser_credits",
        "Update the Credits for a Subuser",
        "subusers.credits.update",
        {
            "subuser_name": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "type": {
                "type": "string",
                "description": "Credit allocation type",
                "enum": ["unlimited", "recurring", "nonrecurring"],
            },
            "reset_frequency": {
                "type": "string",
                "description": "How often credits reset, for recurring allocations",
                "enum": ["monthly", "weekly", "daily"],
            },
            "total": {
                "type": "integer",
                "description": "Total number of credits to which the Subuser is to be reset",
                "minimum": 1,
            },
        },
        ["subuser_name", "type"],
        destructive=True,
    ),
    _cap(
        "update_subuser_remaining_credits",
        "Update the remaining credits for a Subuser",
        "subusers.credits.remaining.update",
        {
            "subuser_name": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "allocation_update": {
                "type": "integer",
                "description": "The number of credits to add to or subtract from the current remaining credits for the Subuser",
            },
        },
        ["subuser_name", "allocation_update"],
        destructive=True,
    ),
    _cap(
        "update_subuser_ips",
        "Update IPs assigned to a subuser",
        "subusers.update",
        {
            "subuser_name": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "ips": {
                "type": "array",
                "description": "The IP addresses you would like to assign to the subuser",
                "items": {"type": "string"},
            },
        },
        ["subuser_name", "ips"],
        destructive=True,
    ),
    _cap(
        "get_subuser_monthly_stats",
        "Retrieve the monthly email statistics for a single subuser",
        "subusers.stats.monthly.read",
        {
            "subuser_name": {
                "type": "string",
                "description": "Subuser username from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
            "date": {
                "type": "string",
                "description": "Any date in the month to report on (YYYY-MM-DD)",
            },
            "sort_by_metric": {
                "type": "string",
                "description": "Metric to sort results by",
            },
            "sort_by_direction": {
                "type": "string",
                "description": "Sort direction",
                "enum": ["desc", "asc"],
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
            },
        },
        ["subuser_name", "date"],
    ),
    _cap(
        "list_subuser_reputations",
        "Get the sender reputation score of each subuser",
        "subusers.reputations.read",
        {
            "usernames": {
                "type": "string",
                "description": "Subuser usernames to look up, from list_subusers",
            }
        },
    ),
    _cap(
        "list_subuser_stats",
        "Retrieve email statistics for your subusers",
        "subusers.stats.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
            },
            "aggregated_by": {
                "type": "string",
                "description": "How to group stats",
                "enum": ["day", "week", "month"],
            },
            "subusers": {
                "type": "string",
                "description": "The subuser you want to retrieve statistics for",
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
        },
        ["subusers", "start_date"],
    ),
    _cap(
        "list_subusers_monthly_stats",
        "Retrieve monthly stats for all subusers",
        "subusers.stats.monthly.read",
        {
            "date": {
                "type": "string",
                "description": "Any date in the month to report on (YYYY-MM-DD)",
            },
            "subuser": {
                "type": "string",
                "description": "Subuser username that owns the message, when calling as the parent",
            },
            "sort_by_metric": {
                "type": "string",
                "description": "Metric to sort results by",
                "enum": [
                    "blocks",
                    "bounces",
                    "clicks",
                    "delivered",
                    "opens",
                    "requests",
                    "unique_clicks",
                    "unique_opens",
                    "unsubscribes",
                ],
            },
            "sort_by_direction": {
                "type": "string",
                "description": "Sort direction",
                "enum": ["desc", "asc"],
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
            },
        },
        ["date"],
    ),
    _cap(
        "get_subuser_stat_sums",
        "Retrieve the totals for each email statistic metric for all subusers",
        "subusers.stats.sums.read",
        {
            "sort_by_direction": {
                "type": "string",
                "description": "Sort direction",
                "enum": ["desc", "asc"],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
            },
            "aggregated_by": {"type": "string", "description": "How to group stats"},
            "sort_by_metric": {
                "type": "string",
                "description": "Metric to sort results by",
            },
        },
        ["start_date"],
    ),
    _cap(
        "list_unsubscribe_groups",
        "List unsubscribe groups recipients can opt out of",
        "asm.groups.read",
        {
            "id": {
                "type": "integer",
                "description": "The ID of the suppression group(s) you want to retrieve",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "create_unsubscribe_group",
        "Create an unsubscribe group recipients can opt out of",
        "asm.groups.create",
        {
            "name": {
                "type": "string",
                "description": "The name of your suppression group",
            },
            "description": {
                "type": "string",
                "description": "A brief description of your suppression group",
            },
            "is_default": {
                "type": "boolean",
                "description": "Indicates if you would like this to be your default suppression group",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_unsubscribe_group",
        "Get one unsubscribe group and its unsubscribe count",
        "asm.groups.read",
        {
            "group_id": {
                "type": "string",
                "description": "Unsubscribe group ID from list_unsubscribe_groups",
                "x-enum-from": "sendgrid.list_unsubscribe_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["group_id"],
    ),
    _cap(
        "update_unsubscribe_group",
        "Change an unsubscribe group's name, description or default flag",
        "asm.groups.update",
        {
            "group_id": {
                "type": "string",
                "description": "Unsubscribe group ID from list_unsubscribe_groups",
                "x-enum-from": "sendgrid.list_unsubscribe_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            },
            "name": {
                "type": "string",
                "description": "The name of your suppression group",
            },
            "description": {
                "type": "string",
                "description": "A brief description of your suppression group",
            },
            "is_default": {
                "type": "boolean",
                "description": "Indicates if you would like this to be your default suppression group",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "delete_unsubscribe_group",
        "Delete an unsubscribe group; its suppressed addresses can get mail again",
        "asm.groups.delete",
        {
            "group_id": {
                "type": "string",
                "description": "Unsubscribe group ID from list_unsubscribe_groups",
                "x-enum-from": "sendgrid.list_unsubscribe_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["group_id"],
        destructive=True,
    ),
    _cap(
        "list_group_suppressions",
        "List email addresses suppressed in an unsubscribe group",
        "asm.groups.suppressions.read",
        {
            "group_id": {
                "type": "string",
                "description": "Unsubscribe group ID from list_unsubscribe_groups",
                "x-enum-from": "sendgrid.list_unsubscribe_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["group_id"],
    ),
    _cap(
        "add_group_suppressions",
        "Add email addresses to an unsubscribe group",
        "asm.groups.suppressions.create",
        {
            "group_id": {
                "type": "string",
                "description": "Unsubscribe group ID from list_unsubscribe_groups",
                "x-enum-from": "sendgrid.list_unsubscribe_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            },
            "recipient_emails": {
                "type": "array",
                "description": "The array of email addresses to add or find",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["group_id", "recipient_emails"],
        destructive=True,
    ),
    _cap(
        "search_group_suppressions",
        "Check which email addresses are suppressed in an unsubscribe group",
        "asm.groups.suppressions.read",
        {
            "group_id": {
                "type": "string",
                "description": "Unsubscribe group ID from list_unsubscribe_groups",
                "x-enum-from": "sendgrid.list_unsubscribe_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            },
            "recipient_emails": {
                "type": "array",
                "description": "The array of email addresses to add or find",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["group_id", "recipient_emails"],
    ),
    _cap(
        "delete_group_suppression",
        "Remove an email address from an unsubscribe group",
        "asm.groups.suppressions.delete",
        {
            "group_id": {
                "type": "string",
                "description": "Unsubscribe group ID from list_unsubscribe_groups",
                "x-enum-from": "sendgrid.list_unsubscribe_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            },
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["group_id", "email"],
        destructive=True,
    ),
    _cap(
        "list_all_group_suppressions",
        "List all unsubscribe group suppressions",
        "asm.groups.suppressions.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "get_email_group_suppressions",
        "List unsubscribe groups and whether an email address is suppressed in each",
        "asm.groups.suppressions.read",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
    ),
    _cap(
        "add_global_suppressions",
        "Add recipient addresses to the global suppression group",
        "asm.suppressions.global.create",
        {
            "recipient_emails": {
                "type": "array",
                "description": "The array of email addresses to add or find",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["recipient_emails"],
        destructive=True,
    ),
    _cap(
        "get_global_suppression",
        "Check whether an address is globally unsubscribed",
        "asm.suppressions.global.read",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
    ),
    _cap(
        "delete_global_suppression",
        "Remove an address from global unsubscribes so it can get mail again",
        "asm.suppressions.global.delete",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
        destructive=True,
    ),
    _cap(
        "list_global_unsubscribes",
        "List addresses that unsubscribed from all email",
        "suppression.unsubscribes.read",
        {
            "start_time": {
                "type": "integer",
                "description": "Unix timestamp lower bound",
            },
            "end_time": {
                "type": "integer",
                "description": "Unix timestamp upper bound",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 1,
                "maximum": 500,
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "list_blocks",
        "List addresses whose mail was blocked by the receiving server",
        "suppression.blocks.read",
        {
            "start_time": {
                "type": "integer",
                "description": "Unix timestamp lower bound",
            },
            "end_time": {
                "type": "integer",
                "description": "Unix timestamp upper bound",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 1,
                "maximum": 500,
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "get_block",
        "Get the block record and reason for one address",
        "suppression.blocks.read",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
    ),
    _cap(
        "delete_blocks",
        "Remove addresses from the block list, or clear it with delete_all",
        "suppression.blocks.delete",
        {
            "delete_all": {
                "type": "boolean",
                "description": "Set true to delete every entry; ignores emails",
            },
            "emails": {
                "type": "array",
                "description": "The specific blocked email addresses that you want to delete",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "delete_block",
        "Remove one address from the block list",
        "suppression.blocks.delete",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
        destructive=True,
    ),
    _cap(
        "list_bounces",
        "List addresses that bounced",
        "suppression.bounces.read",
        {
            "start_time": {
                "type": "integer",
                "description": "Unix timestamp lower bound",
            },
            "end_time": {
                "type": "integer",
                "description": "Unix timestamp upper bound",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 1,
                "maximum": 500,
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "get_bounce",
        "Get the bounce record and reason for one address",
        "suppression.bounces.read",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
    ),
    _cap(
        "delete_bounces",
        "Remove addresses from the bounce list, or clear it with delete_all",
        "suppression.bounces.delete",
        {
            "delete_all": {
                "type": "boolean",
                "description": "Set true to delete every entry; ignores emails",
            },
            "emails": {
                "type": "array",
                "description": "Delete multiple emails from your bounce list at the same time",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "delete_bounce",
        "Remove one address from the bounce list so it can get mail again",
        "suppression.bounces.delete",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
        destructive=True,
    ),
    _cap(
        "list_bounce_classifications",
        "Get bounce totals grouped by classification",
        "suppression.bounces.read",
        {
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "get_bounce_classification",
        "Retrieve bounce classification over time by domain stats",
        "suppression.bounces.read",
        {
            "classification": {
                "type": "string",
                "description": "Bounce classification to report on",
                "enum": [
                    "Content",
                    "Frequency or Volume Too High",
                    "Invalid Address",
                    "Mailbox Unavailable",
                    "Reputation",
                    "Technical Failure",
                    "Unclassified",
                ],
            },
            "start_date": {"type": "string", "description": "Start date (YYYY-MM-DD)"},
            "end_date": {
                "type": "string",
                "description": "End date (YYYY-MM-DD); defaults to today",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["classification"],
    ),
    _cap(
        "list_invalid_emails",
        "List addresses rejected as invalid",
        "suppression.invalid_emails.read",
        {
            "start_time": {
                "type": "integer",
                "description": "Unix timestamp lower bound",
            },
            "end_time": {
                "type": "integer",
                "description": "Unix timestamp upper bound",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 1,
                "maximum": 500,
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "get_invalid_email",
        "Retrieve a specific invalid email",
        "suppression.invalid_emails.read",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
    ),
    _cap(
        "delete_invalid_emails",
        "Remove addresses from the invalid list, or clear it with delete_all",
        "suppression.invalid_emails.delete",
        {
            "delete_all": {
                "type": "boolean",
                "description": "Set true to delete every entry; ignores emails",
            },
            "emails": {
                "type": "array",
                "description": "The list of specific email addresses that you want to remove",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "delete_invalid_email",
        "Delete a specific invalid email",
        "suppression.invalid_emails.delete",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
        destructive=True,
    ),
    _cap(
        "list_spam_reports",
        "List addresses that reported mail as spam",
        "suppression.spam_reports.read",
        {
            "start_time": {
                "type": "integer",
                "description": "Unix timestamp lower bound",
            },
            "end_time": {
                "type": "integer",
                "description": "Unix timestamp upper bound",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 1,
                "maximum": 500,
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "get_spam_report",
        "Retrieve a specific spam report",
        "suppression.spam_reports.read",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
    ),
    _cap(
        "delete_spam_reports",
        "Remove addresses from spam reports, or clear the list with delete_all",
        "suppression.spam_reports.delete",
        {
            "delete_all": {
                "type": "boolean",
                "description": "Set true to delete every entry; ignores emails",
            },
            "emails": {
                "type": "array",
                "description": "A list of specific email addresses that you want to remove from the spam report list",
                "items": {"type": "string"},
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "delete_spam_report",
        "Delete a specific spam report",
        "suppression.spam_reports.delete",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email"],
        destructive=True,
    ),
    _cap(
        "list_teammates",
        "List teammates with their admin flag and user type",
        "teammates.read",
        {
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
                "minimum": 0,
                "maximum": 500,
            },
            "offset": {
                "type": "integer",
                "description": "Number of results to skip for pagination",
                "minimum": 0,
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "invite_teammate",
        "Email an invitation to join the account with the given permissions",
        "teammates.create",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "scopes": {
                "type": "array",
                "description": "Set to specify list of scopes that teammate should have",
                "items": {"type": "string"},
            },
            "is_admin": {
                "type": "boolean",
                "description": "Set to true if teammate should be an admin user",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["email", "scopes", "is_admin"],
        destructive=True,
    ),
    _cap(
        "get_teammate",
        "Get a teammate's details and permissions",
        "teammates.read",
        {
            "username": {
                "type": "string",
                "description": "Teammate username from list_teammates",
                "x-enum-from": "sendgrid.list_teammates",
                "x-enum-value-path": "$.teammates[*].username",
                "x-enum-label-path": "$.teammates[*].email",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["username"],
    ),
    _cap(
        "update_teammate",
        "Change a teammate's permissions or admin flag",
        "teammates.update",
        {
            "username": {
                "type": "string",
                "description": "Teammate username from list_teammates",
                "x-enum-from": "sendgrid.list_teammates",
                "x-enum-value-path": "$.teammates[*].username",
                "x-enum-label-path": "$.teammates[*].email",
            },
            "scopes": {
                "type": "array",
                "description": "Provide list of scopes that should be given to teammate",
                "items": {"type": "string"},
            },
            "is_admin": {
                "type": "boolean",
                "description": "Set to True if this teammate should be promoted to an admin user",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["username", "scopes", "is_admin"],
        destructive=True,
    ),
    _cap(
        "delete_teammate",
        "Remove a teammate from the account",
        "teammates.delete",
        {
            "username": {
                "type": "string",
                "description": "Teammate username from list_teammates",
                "x-enum-from": "sendgrid.list_teammates",
                "x-enum-value-path": "$.teammates[*].username",
                "x-enum-label-path": "$.teammates[*].email",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["username"],
        destructive=True,
    ),
    _cap(
        "list_teammate_subuser_access",
        "List the subusers a teammate can access",
        "teammates.read",
        {
            "username": {
                "type": "string",
                "description": "Teammate username from list_teammates",
                "x-enum-from": "sendgrid.list_teammates",
                "x-enum-value-path": "$.teammates[*].username",
                "x-enum-label-path": "$.teammates[*].email",
            },
            "after_subuser_id": {
                "type": "integer",
                "description": "The Subuser ID from which the API request will begin retrieving Subusers",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return",
            },
            "username_filter": {
                "type": "string",
                "description": "Filter by subuser username",
            },
        },
        ["username"],
    ),
    _cap(
        "list_pending_teammates",
        "List teammate invitations not yet accepted",
        "teammates.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "delete_pending_teammate",
        "Cancel a pending teammate invitation",
        "teammates.delete",
        {
            "token": {
                "type": "string",
                "description": "Pending invite token from list_pending_teammates",
                "x-enum-from": "sendgrid.list_pending_teammates",
                "x-enum-value-path": "$.pending_teammates[*].token",
                "x-enum-label-path": "$.pending_teammates[*].email",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["token"],
        destructive=True,
    ),
    _cap(
        "resend_teammate_invite",
        "Email a pending teammate invitation again",
        "teammates.update",
        {
            "token": {
                "type": "string",
                "description": "Pending invite token from list_pending_teammates",
                "x-enum-from": "sendgrid.list_pending_teammates",
                "x-enum-value-path": "$.pending_teammates[*].token",
                "x-enum-label-path": "$.pending_teammates[*].email",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["token"],
        destructive=True,
    ),
    _cap(
        "create_template",
        "Create an empty transactional template, legacy or dynamic",
        "templates.create",
        {
            "name": {
                "type": "string",
                "description": "The name for the new transactional template",
            },
            "generation": {
                "type": "string",
                "description": "Template generation; dynamic supports handlebars",
                "enum": ["legacy", "dynamic"],
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "duplicate_template",
        "Copy a transactional template and its versions under a new name",
        "templates.create",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "name": {
                "type": "string",
                "description": "The name for the new transactional template",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "update_template",
        "Rename a transactional template",
        "templates.update",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "name": {
                "type": "string",
                "description": "The name of the transactional template",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "delete_template",
        "Delete a transactional template and all its versions",
        "templates.delete",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "create_template_version",
        "Create a new transactional template version",
        "templates.versions.create",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "active": {
                "type": "integer",
                "description": "Set 1 to make this the active version",
                "enum": [0, 1],
            },
            "name": {
                "type": "string",
                "description": "Name of the transactional template version",
            },
            "html_content": {
                "type": "string",
                "description": "The HTML content of the version",
            },
            "plain_content": {
                "type": "string",
                "description": "Text/plain content of the transactional template version",
            },
            "generate_plain_content": {
                "type": "boolean",
                "description": "If true, plain_content is always generated from html_content",
            },
            "subject": {
                "type": "string",
                "description": "Subject of the new transactional template version",
            },
            "editor": {
                "type": "string",
                "description": "Editor used to build the content",
                "enum": ["code", "design"],
            },
            "test_data": {
                "type": "string",
                "description": "For dynamic templates only, the mock json data that will be used for template preview and test sends",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["template_id", "name", "subject"],
        destructive=True,
    ),
    _cap(
        "get_template_version",
        "Retrieve a specific transactional template version",
        "templates.versions.read",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "version_id": {
                "type": "string",
                "description": "Template version ID from get_template",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["template_id", "version_id"],
    ),
    _cap(
        "update_template_version",
        "Edit a transactional template version",
        "templates.versions.update",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "version_id": {
                "type": "string",
                "description": "Template version ID from get_template",
            },
            "active": {
                "type": "integer",
                "description": "Set 1 to make this the active version",
                "enum": [0, 1],
            },
            "name": {
                "type": "string",
                "description": "Name of the transactional template version",
            },
            "html_content": {
                "type": "string",
                "description": "The HTML content of the version",
            },
            "plain_content": {
                "type": "string",
                "description": "Text/plain content of the transactional template version",
            },
            "generate_plain_content": {
                "type": "boolean",
                "description": "If true, plain_content is always generated from html_content",
            },
            "subject": {
                "type": "string",
                "description": "Subject of the new transactional template version",
            },
            "editor": {
                "type": "string",
                "description": "Editor used to build the content",
                "enum": ["code", "design"],
            },
            "test_data": {
                "type": "string",
                "description": "For dynamic templates only, the mock json data that will be used for template preview and test sends",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["template_id", "version_id", "name", "subject"],
        destructive=True,
    ),
    _cap(
        "delete_template_version",
        "Delete a transactional template version",
        "templates.versions.delete",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "version_id": {
                "type": "string",
                "description": "Template version ID from get_template",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["template_id", "version_id"],
        destructive=True,
    ),
    _cap(
        "activate_template_version",
        "Activate a transactional template version",
        "templates.versions.activate.create",
        {
            "template_id": {
                "type": "string",
                "description": "SendGrid dynamic template ID",
                "x-enum-from": "sendgrid.list_templates",
                "x-enum-value-path": "$.templates[*].id",
                "x-enum-label-path": "$.templates[*].name",
            },
            "version_id": {
                "type": "string",
                "description": "Template version ID from get_template",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["template_id", "version_id"],
        destructive=True,
    ),
    _cap(
        "list_tracking_settings",
        "List tracking settings and whether each is enabled",
        "tracking_settings.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "get_click_tracking_setting",
        "Get whether links are rewritten for click tracking",
        "tracking_settings.click.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_click_tracking_setting",
        "Turn click tracking on or off",
        "tracking_settings.click.update",
        {
            "enabled": {
                "type": "boolean",
                "description": "The setting you want to use for click tracking",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_google_analytics_setting",
        "Get the Google Analytics UTM parameters added to links",
        "tracking_settings.google_analytics.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_google_analytics_setting",
        "Turn Google Analytics tracking on or off or change its UTM values",
        "tracking_settings.google_analytics.update",
        {
            "enabled": {
                "type": "boolean",
                "description": "Indicates if Google Analytics is enabled",
            },
            "utm_campaign": {"type": "string", "description": "UTM campaign name"},
            "utm_content": {
                "type": "string",
                "description": "UTM content value, used to tell ads apart",
            },
            "utm_medium": {
                "type": "string",
                "description": "UTM medium, such as email",
            },
            "utm_source": {
                "type": "string",
                "description": "UTM source, such as the referrer",
            },
            "utm_term": {"type": "string", "description": "UTM term for paid keywords"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_open_tracking_setting",
        "Get whether a tracking pixel is added to detect opens",
        "tracking_settings.open.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_open_tracking_setting",
        "Turn open tracking on or off",
        "tracking_settings.open.update",
        {
            "enabled": {
                "type": "boolean",
                "description": "The new status that you want to set for open tracking",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_subscription_tracking_setting",
        "Get the unsubscribe link settings added to email",
        "tracking_settings.subscription.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_subscription_tracking_setting",
        "Change the unsubscribe link content, landing page or enabled state",
        "tracking_settings.subscription.update",
        {
            "enabled": {
                "type": "boolean",
                "description": "Indicates if subscription tracking is enabled",
            },
            "html_content": {
                "type": "string",
                "description": "The information and HTML for your unsubscribe link",
            },
            "landing": {
                "type": "string",
                "description": "HTML shown on the page recipients see after unsubscribing",
            },
            "plain_content": {
                "type": "string",
                "description": "The information in plain text for your unsubscribe link",
            },
            "replace": {
                "type": "string",
                "description": "Your custom defined replacement tag for your templates",
            },
            "url": {
                "type": "string",
                "description": "The URL where you would like your users sent to unsubscribe",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_account",
        "Get a user's account information",
        "user.account.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "get_credits",
        "Get the account's email credit balance and reset schedule",
        "user.credits.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "get_user_email",
        "Retrieve your account email address",
        "user.email.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_user_email",
        "Update your account email address",
        "user.email.update",
        {
            "email": {"type": "string", "description": "Email address to look up"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_user_profile",
        "Get the account's name, company and address details",
        "user.profile.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_user_profile",
        "Change the account's name, company or address details",
        "user.profile.update",
        {
            "address": {
                "type": "string",
                "description": "Street address of the sender",
            },
            "address2": {
                "type": "string",
                "description": "Second line of the street address",
            },
            "city": {"type": "string", "description": "City"},
            "company": {"type": "string", "description": "Company name on the profile"},
            "country": {"type": "string", "description": "Country on the profile"},
            "first_name": {
                "type": "string",
                "description": "The first name of the user",
            },
            "last_name": {"type": "string", "description": "The last name of the user"},
            "phone": {"type": "string", "description": "The phone number for the user"},
            "state": {"type": "string", "description": "State or region"},
            "website": {
                "type": "string",
                "description": "The website associated with this user",
            },
            "zip": {"type": "string", "description": "Postal code"},
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_username",
        "Get the account's username and user ID",
        "user.username.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "update_username",
        "Change the account's login username",
        "user.username.update",
        {
            "username": {
                "type": "string",
                "description": "New username for the account",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "list_event_webhooks",
        "Retrieve all of your Event Webhooks",
        "user.webhooks.event.settings.read",
        {
            "include": {
                "type": "string",
                "description": "Optional fields to include, such as account_status_change",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
    ),
    _cap(
        "create_event_webhook",
        "Create a new Event Webhook",
        "user.webhooks.event.settings.create",
        {
            "enabled": {
                "type": "boolean",
                "description": "Set this property to true to enable the Event Webhook or false to disable it",
            },
            "url": {
                "type": "string",
                "description": "Set this property to the URL where you want the Event Webhook to send event data",
            },
            "group_resubscribe": {
                "type": "boolean",
                "description": "Set this property to true to receive group resubscribe events",
            },
            "delivered": {
                "type": "boolean",
                "description": "Set this property to true to receive delivered events",
            },
            "group_unsubscribe": {
                "type": "boolean",
                "description": "Set this property to true to receive group unsubscribe events",
            },
            "spam_report": {
                "type": "boolean",
                "description": "Set this property to true to receive spam report events",
            },
            "bounce": {
                "type": "boolean",
                "description": "Set this property to true to receive bounce events",
            },
            "deferred": {
                "type": "boolean",
                "description": "Set this property to true to receive deferred events",
            },
            "unsubscribe": {
                "type": "boolean",
                "description": "Set this property to true to receive unsubscribe events",
            },
            "processed": {
                "type": "boolean",
                "description": "Set this property to true to receive processed events",
            },
            "open": {
                "type": "boolean",
                "description": "Set this property to true to receive open events",
            },
            "click": {
                "type": "boolean",
                "description": "Set this property to true to receive click events",
            },
            "dropped": {
                "type": "boolean",
                "description": "Set this property to true to receive dropped events",
            },
            "friendly_name": {
                "type": "string",
                "description": "Optionally set this property to a friendly name for the Event Webhook",
            },
            "oauth_client_id": {
                "type": "string",
                "description": "OAuth client ID SendGrid uses to get an access token for the webhook",
            },
            "oauth_client_secret": {
                "type": "string",
                "description": "OAuth client secret SendGrid uses to get an access token",
            },
            "oauth_token_url": {
                "type": "string",
                "description": "OAuth token URL SendGrid calls to get an access token",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["url"],
        destructive=True,
    ),
    _cap(
        "get_event_webhook",
        "Get the settings for a single Event Webhook",
        "user.webhooks.event.settings.read",
        {
            "webhook_id": {
                "type": "string",
                "description": "Event Webhook ID from list_event_webhooks",
                "x-enum-from": "sendgrid.list_event_webhooks",
                "x-enum-value-path": "$.webhooks[*].id",
                "x-enum-label-path": "$.webhooks[*].url",
            },
            "include": {
                "type": "string",
                "description": "Optional fields to include, such as account_status_change",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["webhook_id"],
    ),
    _cap(
        "update_event_webhook",
        "Update a single Event Webhook by ID",
        "user.webhooks.event.settings.update",
        {
            "webhook_id": {
                "type": "string",
                "description": "Event Webhook ID from list_event_webhooks",
                "x-enum-from": "sendgrid.list_event_webhooks",
                "x-enum-value-path": "$.webhooks[*].id",
                "x-enum-label-path": "$.webhooks[*].url",
            },
            "include": {
                "type": "string",
                "description": "Optional fields to include, such as account_status_change",
            },
            "enabled": {
                "type": "boolean",
                "description": "Set this property to true to enable the Event Webhook or false to disable it",
            },
            "url": {
                "type": "string",
                "description": "Set this property to the URL where you want the Event Webhook to send event data",
            },
            "group_resubscribe": {
                "type": "boolean",
                "description": "Set this property to true to receive group resubscribe events",
            },
            "delivered": {
                "type": "boolean",
                "description": "Set this property to true to receive delivered events",
            },
            "group_unsubscribe": {
                "type": "boolean",
                "description": "Set this property to true to receive group unsubscribe events",
            },
            "spam_report": {
                "type": "boolean",
                "description": "Set this property to true to receive spam report events",
            },
            "bounce": {
                "type": "boolean",
                "description": "Set this property to true to receive bounce events",
            },
            "deferred": {
                "type": "boolean",
                "description": "Set this property to true to receive deferred events",
            },
            "unsubscribe": {
                "type": "boolean",
                "description": "Set this property to true to receive unsubscribe events",
            },
            "processed": {
                "type": "boolean",
                "description": "Set this property to true to receive processed events",
            },
            "open": {
                "type": "boolean",
                "description": "Set this property to true to receive open events",
            },
            "click": {
                "type": "boolean",
                "description": "Set this property to true to receive click events",
            },
            "dropped": {
                "type": "boolean",
                "description": "Set this property to true to receive dropped events",
            },
            "friendly_name": {
                "type": "string",
                "description": "Optionally set this property to a friendly name for the Event Webhook",
            },
            "oauth_client_id": {
                "type": "string",
                "description": "OAuth client ID SendGrid uses to get an access token for the webhook",
            },
            "oauth_client_secret": {
                "type": "string",
                "description": "OAuth client secret SendGrid uses to get an access token",
            },
            "oauth_token_url": {
                "type": "string",
                "description": "OAuth token URL SendGrid calls to get an access token",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["webhook_id", "url"],
        destructive=True,
    ),
    _cap(
        "delete_event_webhook",
        "Delete a single Event Webhook by ID",
        "user.webhooks.event.settings.delete",
        {
            "webhook_id": {
                "type": "string",
                "description": "Event Webhook ID from list_event_webhooks",
                "x-enum-from": "sendgrid.list_event_webhooks",
                "x-enum-value-path": "$.webhooks[*].id",
                "x-enum-label-path": "$.webhooks[*].url",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["webhook_id"],
        destructive=True,
    ),
    _cap(
        "get_signed_event_webhook",
        "Get the public verification key for a signed Event Webhook",
        "user.webhooks.event.settings.read",
        {
            "webhook_id": {
                "type": "string",
                "description": "Event Webhook ID from list_event_webhooks",
                "x-enum-from": "sendgrid.list_event_webhooks",
                "x-enum-value-path": "$.webhooks[*].id",
                "x-enum-label-path": "$.webhooks[*].url",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["webhook_id"],
    ),
    _cap(
        "update_signed_event_webhook",
        "Enable or disable signature verification on an Event Webhook",
        "user.webhooks.event.settings.update",
        {
            "webhook_id": {
                "type": "string",
                "description": "Event Webhook ID from list_event_webhooks",
                "x-enum-from": "sendgrid.list_event_webhooks",
                "x-enum-value-path": "$.webhooks[*].id",
                "x-enum-label-path": "$.webhooks[*].url",
            },
            "enabled": {
                "type": "boolean",
                "description": "Enable or disable the webhook by setting this property to true or false, respectively",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["webhook_id", "enabled"],
        destructive=True,
    ),
    _cap(
        "test_event_webhook",
        "Send a fake event notification to an Event Webhook URL",
        "user.webhooks.event.test.create",
        {
            "webhook_id": {
                "type": "string",
                "description": "Event Webhook ID from list_event_webhooks",
                "x-enum-from": "sendgrid.list_event_webhooks",
                "x-enum-value-path": "$.webhooks[*].id",
                "x-enum-label-path": "$.webhooks[*].url",
            },
            "url": {
                "type": "string",
                "description": "The URL where you would like the test notification to be sent",
            },
            "oauth_client_id": {
                "type": "string",
                "description": "OAuth client ID SendGrid uses to get an access token for the webhook",
            },
            "oauth_client_secret": {
                "type": "string",
                "description": "OAuth client secret SendGrid uses to get an access token",
            },
            "oauth_token_url": {
                "type": "string",
                "description": "OAuth token URL SendGrid calls to get an access token",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["url"],
        destructive=True,
    ),
    _cap(
        "list_parse_settings",
        "List Inbound Parse hostnames and the URLs they post to",
        "user.webhooks.parse.settings.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "create_parse_setting",
        "Route inbound mail for a hostname to a URL as a webhook",
        "user.webhooks.parse.settings.create",
        {
            "url": {
                "type": "string",
                "description": "The public URL where you would like SendGrid to POST the data parsed from your email",
            },
            "hostname": {
                "type": "string",
                "description": "Hostname to receive inbound mail on",
            },
            "spam_check": {
                "type": "boolean",
                "description": "Check parsed content for spam before posting it to your URL",
            },
            "send_raw": {
                "type": "boolean",
                "description": "Indicates if you would like SendGrid to post the original MIME-type content of your parsed email",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_parse_setting",
        "Retrieve a specific parse setting",
        "user.webhooks.parse.settings.read",
        {
            "hostname": {
                "type": "string",
                "description": "Inbound Parse hostname from list_parse_settings",
                "x-enum-from": "sendgrid.list_parse_settings",
                "x-enum-value-path": "$.parse_settings[*].hostname",
                "x-enum-label-path": "$.parse_settings[*].hostname",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["hostname"],
    ),
    _cap(
        "update_parse_setting",
        "Change an Inbound Parse hostname's URL or spam and raw options",
        "user.webhooks.parse.settings.update",
        {
            "hostname": {
                "type": "string",
                "description": "Inbound Parse hostname from list_parse_settings",
                "x-enum-from": "sendgrid.list_parse_settings",
                "x-enum-value-path": "$.parse_settings[*].hostname",
                "x-enum-label-path": "$.parse_settings[*].hostname",
            },
            "url": {
                "type": "string",
                "description": "The public URL where you would like SendGrid to POST the data parsed from your email",
            },
            "new_hostname": {
                "type": "string",
                "description": "New hostname to receive inbound mail on",
            },
            "spam_check": {
                "type": "boolean",
                "description": "Check parsed content for spam before posting it to your URL",
            },
            "send_raw": {
                "type": "boolean",
                "description": "Indicates if you would like SendGrid to post the original MIME-type content of your parsed email",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["hostname"],
        destructive=True,
    ),
    _cap(
        "delete_parse_setting",
        "Stop forwarding inbound mail for a hostname",
        "user.webhooks.parse.settings.delete",
        {
            "hostname": {
                "type": "string",
                "description": "Inbound Parse hostname from list_parse_settings",
                "x-enum-from": "sendgrid.list_parse_settings",
                "x-enum-value-path": "$.parse_settings[*].hostname",
                "x-enum-label-path": "$.parse_settings[*].hostname",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["hostname"],
        destructive=True,
    ),
    _cap(
        "list_webhook_security_policies",
        "Retrieve all webhook security policies for your account",
        "user.webhooks.event.settings.read",
        {
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            }
        },
    ),
    _cap(
        "create_webhook_security_policy",
        "Create a new webhook security policy",
        "user.webhooks.event.settings.create",
        {
            "name": {"type": "string", "description": "User-defined policy name"},
            "oauth": {
                "type": "object",
                "description": "OAuth settings object with client_id, client_secret, token_url, and scopes",
            },
            "signature": {
                "type": "object",
                "description": "Signature settings object, such as enabled set to true",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        destructive=True,
    ),
    _cap(
        "get_webhook_security_policy",
        "Retrieve a specific webhook security policy",
        "user.webhooks.event.settings.read",
        {
            "policy_id": {
                "type": "string",
                "description": "Security policy ID from list_webhook_security_policies",
                "x-enum-from": "sendgrid.list_webhook_security_policies",
                "x-enum-value-path": "$.policies[*].id",
                "x-enum-label-path": "$.policies[*].name",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["policy_id"],
    ),
    _cap(
        "update_webhook_security_policy",
        "Update an existing webhook security policy",
        "user.webhooks.event.settings.update",
        {
            "policy_id": {
                "type": "string",
                "description": "Security policy ID from list_webhook_security_policies",
                "x-enum-from": "sendgrid.list_webhook_security_policies",
                "x-enum-value-path": "$.policies[*].id",
                "x-enum-label-path": "$.policies[*].name",
            },
            "name": {"type": "string", "description": "User-defined policy name"},
            "oauth": {
                "type": "object",
                "description": "OAuth settings object with client_id, client_secret, token_url, and scopes",
            },
            "signature": {
                "type": "object",
                "description": "Signature settings object, such as enabled set to true",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["policy_id"],
        destructive=True,
    ),
    _cap(
        "delete_webhook_security_policy",
        "Delete a specific webhook security policy",
        "user.webhooks.event.settings.delete",
        {
            "policy_id": {
                "type": "string",
                "description": "Security policy ID from list_webhook_security_policies",
                "x-enum-from": "sendgrid.list_webhook_security_policies",
                "x-enum-value-path": "$.policies[*].id",
                "x-enum-label-path": "$.policies[*].name",
            },
            "force": {
                "type": "boolean",
                "description": "Delete even if the policy is attached to a webhook",
            },
            "on_behalf_of": {
                "type": "string",
                "description": "Subuser username to act as, from list_subusers",
                "x-enum-from": "sendgrid.list_subusers",
                "x-enum-value-path": "$.subusers[*].username",
                "x-enum-label-path": "$.subusers[*].username",
            },
        },
        ["policy_id"],
        destructive=True,
    ),
]

CAPABILITIES.extend(_EXTENDED)

_SCOPE_LABELS = {
    "access_settings.activity.read": ("Read IP access activity", True),
    "access_settings.whitelist.create": ("Create IP access allow list", False),
    "access_settings.whitelist.delete": ("Delete IP access allow list", False),
    "access_settings.whitelist.read": ("Read IP access allow list", True),
    "alerts.create": ("Create alerts", False),
    "alerts.delete": ("Delete alerts", False),
    "alerts.read": ("Read alerts", True),
    "alerts.update": ("Update alerts", False),
    "api_keys.delete": ("Delete API keys", False),
    "api_keys.read": ("Read API keys", True),
    "api_keys.update": ("Update API keys", False),
    "asm.groups.create": ("Create unsubscribe groups", False),
    "asm.groups.delete": ("Delete unsubscribe groups", False),
    "asm.groups.read": ("Read unsubscribe groups", True),
    "asm.groups.suppressions.create": ("Create unsubscribe group suppressions", False),
    "asm.groups.suppressions.delete": ("Delete unsubscribe group suppressions", False),
    "asm.groups.suppressions.read": ("Read unsubscribe group suppressions", True),
    "asm.groups.update": ("Update unsubscribe groups", False),
    "asm.suppressions.global.create": ("Create global suppressions", False),
    "asm.suppressions.global.delete": ("Delete global suppressions", False),
    "asm.suppressions.global.read": ("Read global suppressions", True),
    "browsers.stats.read": ("Read browser stats", True),
    "categories.read": ("Read categories", True),
    "categories.stats.read": ("Read category stats", True),
    "categories.stats.sums.read": ("Read category stat sums", True),
    "clients.stats.read": ("Read email client stats", True),
    "design_library.create": ("Create Design Library designs", False),
    "design_library.delete": ("Delete Design Library designs", False),
    "design_library.read": ("Read Design Library designs", True),
    "design_library.update": ("Update Design Library designs", False),
    "devices.stats.read": ("Read device stats", True),
    "email_activity.read": ("Read email activity and logs", False),
    "geo.stats.read": ("Read geographic stats", True),
    "ips.assigned.read": ("Read assigned IPs", True),
    "ips.create": ("Create dedicated IPs", False),
    "ips.pools.create": ("Create IP pools", False),
    "ips.pools.delete": ("Delete IP pools", False),
    "ips.pools.ips.create": ("Create IPs in IP pools", False),
    "ips.pools.ips.delete": ("Delete IPs in IP pools", False),
    "ips.pools.ips.read": ("Read IPs in IP pools", True),
    "ips.pools.read": ("Read IP pools", True),
    "ips.pools.update": ("Update IP pools", False),
    "ips.read": ("Read dedicated IPs", True),
    "ips.update": ("Update dedicated IPs", False),
    "ips.warmup.create": ("Create IP warmup", False),
    "ips.warmup.delete": ("Delete IP warmup", False),
    "ips.warmup.read": ("Read IP warmup", True),
    "mail.batch.create": ("Create mail batch IDs", False),
    "mail.batch.read": ("Read mail batch IDs", True),
    "mail_settings.address_whitelist.read": ("Read address allowlist setting", True),
    "mail_settings.address_whitelist.update": (
        "Update address allowlist setting",
        False,
    ),
    "mail_settings.bounce_purge.read": ("Read bounce purge setting", True),
    "mail_settings.bounce_purge.update": ("Update bounce purge setting", False),
    "mail_settings.footer.read": ("Read footer setting", True),
    "mail_settings.footer.update": ("Update footer setting", False),
    "mail_settings.forward_bounce.read": ("Read forward bounce setting", True),
    "mail_settings.forward_bounce.update": ("Update forward bounce setting", False),
    "mail_settings.forward_spam.read": ("Read forward spam setting", True),
    "mail_settings.forward_spam.update": ("Update forward spam setting", False),
    "mail_settings.read": ("Read mail settings", True),
    "mail_settings.template.read": ("Read legacy template setting", True),
    "mail_settings.template.update": ("Update legacy template setting", False),
    "mailbox_providers.stats.read": ("Read mailbox provider stats", True),
    "marketing.read": ("Read marketing Single Sends, stats, and integrations", True),
    "marketing.write": (
        "Create, edit, and delete marketing Single Sends, stats, and integrations",
        False,
    ),
    "partner_settings.read": ("Read partner settings", True),
    "recipients.erasejob.create": ("Erase recipient data", False),
    "scopes.read": ("Read API key scopes", True),
    "senders.write": ("Create, edit, and delete senders and verified senders", False),
    "sso.settings.create": ("Create SSO integrations and certificates", False),
    "sso.settings.delete": ("Delete SSO integrations and certificates", False),
    "sso.settings.read": ("Read SSO integrations and certificates", True),
    "sso.settings.update": ("Update SSO integrations and certificates", False),
    "sso.teammates.create": ("Create SSO teammates", False),
    "sso.teammates.update": ("Update SSO teammates", False),
    "subusers.create": ("Create subusers", False),
    "subusers.credits.read": ("Read subuser credits", True),
    "subusers.credits.remaining.update": ("Update subuser remaining credits", False),
    "subusers.credits.update": ("Update subuser credits", False),
    "subusers.delete": ("Delete subusers", False),
    "subusers.read": ("Read subusers", True),
    "subusers.reputations.read": ("Read subuser reputations", True),
    "subusers.stats.monthly.read": ("Read subuser monthly stats", True),
    "subusers.stats.read": ("Read subuser stats", True),
    "subusers.stats.sums.read": ("Read subuser stat sums", True),
    "subusers.update": ("Update subusers", False),
    "suppression.blocks.delete": ("Delete blocks", False),
    "suppression.blocks.read": ("Read blocks", True),
    "suppression.bounces.delete": ("Delete bounces", False),
    "suppression.bounces.read": ("Read bounces", True),
    "suppression.invalid_emails.delete": ("Delete invalid emails", False),
    "suppression.invalid_emails.read": ("Read invalid emails", True),
    "suppression.spam_reports.delete": ("Delete spam reports", False),
    "suppression.spam_reports.read": ("Read spam reports", True),
    "suppression.unsubscribes.read": ("Read global unsubscribes", True),
    "teammates.create": ("Create teammates", False),
    "teammates.delete": ("Delete teammates", False),
    "teammates.read": ("Read teammates", True),
    "teammates.update": ("Update teammates", False),
    "templates.create": ("Create templates", False),
    "templates.delete": ("Delete templates", False),
    "templates.update": ("Update templates", False),
    "templates.versions.activate.create": ("Activate template versions", False),
    "templates.versions.create": ("Create template versions", False),
    "templates.versions.delete": ("Delete template versions", False),
    "templates.versions.read": ("Read template versions", True),
    "templates.versions.update": ("Update template versions", False),
    "tracking_settings.click.read": ("Read click tracking", True),
    "tracking_settings.click.update": ("Update click tracking", False),
    "tracking_settings.google_analytics.read": ("Read Google Analytics tracking", True),
    "tracking_settings.google_analytics.update": (
        "Update Google Analytics tracking",
        False,
    ),
    "tracking_settings.open.read": ("Read open tracking", True),
    "tracking_settings.open.update": ("Update open tracking", False),
    "tracking_settings.read": ("Read tracking settings", True),
    "tracking_settings.subscription.read": ("Read subscription tracking", True),
    "tracking_settings.subscription.update": ("Update subscription tracking", False),
    "user.account.read": ("Read account details", True),
    "user.credits.read": ("Read account credits", True),
    "user.email.read": ("Read account email", True),
    "user.email.update": ("Update account email", False),
    "user.profile.read": ("Read account profile", True),
    "user.profile.update": ("Update account profile", False),
    "user.scheduled_sends.create": (
        "Create scheduled send cancellations and pauses",
        False,
    ),
    "user.scheduled_sends.delete": (
        "Delete scheduled send cancellations and pauses",
        False,
    ),
    "user.scheduled_sends.read": ("Read scheduled send cancellations and pauses", True),
    "user.scheduled_sends.update": (
        "Update scheduled send cancellations and pauses",
        False,
    ),
    "user.settings.enforced_tls.read": ("Read enforced TLS settings", True),
    "user.settings.enforced_tls.update": ("Update enforced TLS settings", False),
    "user.username.read": ("Read account username", True),
    "user.username.update": ("Update account username", False),
    "user.webhooks.event.settings.create": (
        "Create Event Webhooks and security policies",
        False,
    ),
    "user.webhooks.event.settings.delete": (
        "Delete Event Webhooks and security policies",
        False,
    ),
    "user.webhooks.event.settings.read": (
        "Read Event Webhooks and security policies",
        True,
    ),
    "user.webhooks.event.settings.update": (
        "Update Event Webhooks and security policies",
        False,
    ),
    "user.webhooks.event.test.create": ("Send Event Webhook tests", False),
    "user.webhooks.parse.settings.create": ("Create Inbound Parse settings", False),
    "user.webhooks.parse.settings.delete": ("Delete Inbound Parse settings", False),
    "user.webhooks.parse.settings.read": ("Read Inbound Parse settings", True),
    "user.webhooks.parse.settings.update": ("Update Inbound Parse settings", False),
    "user.webhooks.parse.stats.read": ("Read Inbound Parse stats", True),
    "validations.email.create": ("Create email address validations", False),
    "validations.email.read": ("Read email address validations", True),
    "whitelabel.create": (
        "Create sender authentication (domains, links, reverse DNS)",
        False,
    ),
    "whitelabel.delete": (
        "Delete sender authentication (domains, links, reverse DNS)",
        False,
    ),
    "whitelabel.read": (
        "Read sender authentication (domains, links, reverse DNS)",
        True,
    ),
    "whitelabel.update": (
        "Update sender authentication (domains, links, reverse DNS)",
        False,
    ),
}


def _register_scope_options():
    by_scope = {}
    for cap in CAPABILITIES:
        for opt in cap.get("scope_options", []):
            by_scope[opt["scope"]] = opt
    for cap in CAPABILITIES:
        scope = cap["required_scopes"][0]
        opt = by_scope.get(scope)
        if opt is None:
            label, default = _SCOPE_LABELS[scope]
            opt = {
                "scope": scope,
                "label": label,
                "capabilities": [],
                "default": default,
            }
            cap.setdefault("scope_options", []).append(opt)
            by_scope[scope] = opt
        if cap["capability_id"] not in opt["capabilities"]:
            opt["capabilities"].append(cap["capability_id"])


_register_scope_options()
