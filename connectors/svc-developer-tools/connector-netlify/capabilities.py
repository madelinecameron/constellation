"""Netlify capability declarations for the Netlify REST API.

Netlify's public OAuth doesn't have granular scopes — tokens carry the full
account access of the authorizing user. We expose a single empty-scope
option so the generic OAuth builder emits ``scope=``, which Netlify ignores.
"""

_NETLIFY_SCOPE = {
    "scope": "",
    "label": "Manage Netlify sites, deploys, teams, DNS, and related resources",
    "capabilities": [],
    "default": True,
}
_SCOPE_OPTIONS = [_NETLIFY_SCOPE]


def _site_id() -> dict:
    return {
        "type": "string",
        "description": "Netlify site ID from netlify.sites.list",
        "x-enum-from": "netlify.sites.list",
    }


def _account_id() -> dict:
    return {
        "type": "string",
        "description": "Team ID from netlify.accounts.list",
        "x-enum-from": "netlify.accounts.list",
    }


def _account_slug() -> dict:
    return {
        "type": "string",
        "description": "Team slug or ID from netlify.accounts.list",
        "x-enum-from": "netlify.accounts.list",
    }


def _page() -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "default": 1,
        "description": "Page number of results, starting at 1",
    }


def _per_page() -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "default": 20,
        "description": "Number of results per page",
    }


CAPABILITIES = [
    # --- Identity / Verify ---
    {
        "capability_id": "netlify.get_user",
        "provider": "netlify",
        "description": "Get the authenticated Netlify user (GET /api/v1/user)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [""],
    },
    # --- Sites ---
    {
        "capability_id": "netlify.sites.list",
        "provider": "netlify",
        "description": "List sites in the Netlify account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": "Filter sites (e.g. 'all', 'owner', 'guest')",
                },
                "name": {
                    "type": "string",
                    "description": "Only return sites whose name matches this text",
                },
                "page": _page(),
                "per_page": _per_page(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.sites.get",
        "provider": "netlify",
        "description": "Get details of a specific Netlify site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID or custom domain",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    # --- Deploys ---
    {
        "capability_id": "netlify.deploys.list",
        "provider": "netlify",
        "description": "List deploys for a Netlify site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
                "production": {
                    "type": "boolean",
                    "description": "Only return production deploys",
                },
                "state": {
                    "type": "string",
                    "enum": [
                        "new",
                        "pending_review",
                        "accepted",
                        "rejected",
                        "enqueued",
                        "building",
                        "uploading",
                        "uploaded",
                        "preparing",
                        "prepared",
                        "processing",
                        "processed",
                        "ready",
                        "error",
                        "retrying",
                    ],
                    "description": "Only return deploys in this state, such as ready or error",
                },
                "branch": {
                    "type": "string",
                    "description": "Only return deploys built from this branch",
                },
                "deploy_previews": {
                    "type": "boolean",
                    "description": "Only return deploy previews",
                },
                "latest_published": {
                    "type": "boolean",
                    "description": "Only return the latest published deploy",
                },
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.deploys.get",
        "provider": "netlify",
        "description": "Get details of a specific deploy",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
                "deploy_id": {"type": "string", "description": "Deploy ID"},
            },
            "required": ["site_id", "deploy_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.deploys.rollback",
        "provider": "netlify",
        "description": "Publish a previous deploy again; same call as netlify.deploys.restore",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID to rollback to",
                },
            },
            "required": ["site_id", "deploy_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.deploys.lock",
        "provider": "netlify",
        "description": "Lock a deploy to prevent auto-publishing of new deploys",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deploy_id": {"type": "string", "description": "Deploy ID to lock"},
            },
            "required": ["deploy_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.deploys.unlock",
        "provider": "netlify",
        "description": "Unlock a deploy to resume auto-publishing",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deploy_id": {"type": "string", "description": "Deploy ID to unlock"},
            },
            "required": ["deploy_id"],
        },
        "required_scopes": [],
    },
    # --- Forms ---
    {
        "capability_id": "netlify.forms.list",
        "provider": "netlify",
        "description": "List forms for a Netlify site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.forms.list_submissions",
        "provider": "netlify",
        "description": "List submissions for a specific form",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "form_id": {"type": "string", "description": "Form ID"},
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["form_id"],
        },
        "required_scopes": [],
    },
    # --- Environment Variables ---
    {
        "capability_id": "netlify.env.list",
        "provider": "netlify",
        "description": "List environment variables for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.env.set",
        "provider": "netlify",
        "description": "Set an environment variable on a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
                "key": {"type": "string", "description": "Environment variable name"},
                "value": {
                    "type": "string",
                    "description": "Environment variable value",
                },
            },
            "required": ["site_id", "key", "value"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.env.delete",
        "provider": "netlify",
        "description": "Delete an environment variable from a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
                "key": {
                    "type": "string",
                    "description": "Environment variable name to delete",
                },
            },
            "required": ["site_id", "key"],
        },
        "required_scopes": [],
    },
    # --- Build Hooks ---
    {
        "capability_id": "netlify.hooks.list_build_hooks",
        "provider": "netlify",
        "description": "List build hooks for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.hooks.create_build_hook",
        "provider": "netlify",
        "description": "Create a new build hook for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {"type": "string", "description": "Netlify site ID"},
                "title": {"type": "string", "description": "Name for the build hook"},
                "branch": {
                    "type": "string",
                    "description": "Branch to build (defaults to production branch)",
                },
            },
            "required": ["site_id", "title"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.hooks.trigger_build",
        "provider": "netlify",
        "description": "Trigger a build via a build hook URL",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "build_hook_url": {
                    "type": "string",
                    "description": "The build hook URL to POST to",
                },
            },
            "required": ["build_hook_url"],
        },
        "required_scopes": [],
    },
    # --- Sites (write) ---
    {
        "capability_id": "netlify.sites.update",
        "provider": "netlify",
        "description": "Update site settings (build_settings, custom_domain, branch_deploy_custom_domain). Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID",
                    "x-enum-from": "netlify.sites.list",
                },
                "patch": {
                    "type": "object",
                    "description": "Partial site object with fields to update",
                },
            },
            "required": ["site_id", "patch"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.delete",
        "provider": "netlify",
        "description": "Delete a Netlify site. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID",
                    "x-enum-from": "netlify.sites.list",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    # --- Deploys (write) ---
    {
        "capability_id": "netlify.deploys.restore",
        "provider": "netlify",
        "description": "Restore (publish) a previous deploy. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID",
                    "x-enum-from": "netlify.sites.list",
                },
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID to restore",
                },
            },
            "required": ["site_id", "deploy_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.deploys.cancel",
        "provider": "netlify",
        "description": "Cancel a pending/building deploy. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID to cancel",
                },
            },
            "required": ["deploy_id"],
        },
        "required_scopes": [],
    },
    # --- Forms (write) ---
    {
        "capability_id": "netlify.forms.delete_submission",
        "provider": "netlify",
        "description": "Delete a form submission. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "submission_id": {
                    "type": "string",
                    "description": "Form submission ID",
                },
            },
            "required": ["submission_id"],
        },
        "required_scopes": [],
    },
    # --- Build hooks (write) ---
    {
        "capability_id": "netlify.hooks.delete_build_hook",
        "provider": "netlify",
        "description": "Delete a build hook. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID",
                    "x-enum-from": "netlify.sites.list",
                },
                "hook_id": {
                    "type": "string",
                    "description": "Build hook ID to delete",
                    "x-enum-from": "netlify.hooks.list_build_hooks",
                },
            },
            "required": ["site_id", "hook_id"],
        },
        "required_scopes": [],
    },
    # --- Functions ---
    {
        "capability_id": "netlify.functions.list",
        "provider": "netlify",
        "description": "List deployed Functions for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID",
                    "x-enum-from": "netlify.sites.list",
                },
                "filter": {
                    "type": "string",
                    "description": "Only return functions whose name matches this text",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    # --- DNS Zones ---
    {
        "capability_id": "netlify.dns_zones.list",
        "provider": "netlify",
        "description": "List DNS zones managed by Netlify",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_slug": {
                    "type": "string",
                    "description": "Only return zones owned by this team slug from netlify.accounts.list",
                    "x-enum-from": "netlify.accounts.list",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dns_zones.list_records",
        "provider": "netlify",
        "description": "List DNS records in a zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "zone_id": {
                    "type": "string",
                    "description": "DNS zone ID",
                    "x-enum-from": "netlify.dns_zones.list",
                },
            },
            "required": ["zone_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dns_zones.create_record",
        "provider": "netlify",
        "description": "Create a DNS record in a zone. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "zone_id": {
                    "type": "string",
                    "description": "DNS zone ID",
                    "x-enum-from": "netlify.dns_zones.list",
                },
                "type": {
                    "type": "string",
                    "enum": ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "CAA"],
                    "description": "Record type",
                },
                "hostname": {
                    "type": "string",
                    "description": "Record hostname",
                },
                "value": {
                    "type": "string",
                    "description": "Record value",
                },
                "ttl": {"type": "integer", "description": "TTL in seconds"},
                "priority": {
                    "type": "integer",
                    "description": "Priority (for MX/SRV records)",
                },
                "weight": {"type": "integer", "description": "Weight for SRV records"},
                "port": {
                    "type": "integer",
                    "description": "Target port for SRV records",
                },
                "flag": {
                    "type": "integer",
                    "description": "Flag for CAA records, usually 0",
                },
                "tag": {
                    "type": "string",
                    "description": "Tag for CAA records, such as issue or iodef",
                },
            },
            "required": ["zone_id", "type", "hostname", "value"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dns_zones.delete_record",
        "provider": "netlify",
        "description": "Delete a DNS record. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "zone_id": {
                    "type": "string",
                    "description": "DNS zone ID",
                    "x-enum-from": "netlify.dns_zones.list",
                },
                "record_id": {
                    "type": "string",
                    "description": "DNS record ID",
                    "x-enum-from": "netlify.dns_zones.list_records",
                },
            },
            "required": ["zone_id", "record_id"],
        },
        "required_scopes": [],
    },
    # --- Notifications ---
    {
        "capability_id": "netlify.notifications.list",
        "provider": "netlify",
        "description": "List outgoing notification hooks for a site (deploy/form events)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID",
                    "x-enum-from": "netlify.sites.list",
                },
                "form_id": {
                    "type": "string",
                    "description": "Only return hooks for this form ID from netlify.forms.list",
                },
                "event": {
                    "type": "string",
                    "description": "Only return hooks for this event, such as deploy_failed",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.notifications.create",
        "provider": "netlify",
        "description": "Create an outgoing notification hook. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID",
                    "x-enum-from": "netlify.sites.list",
                },
                "event": {
                    "type": "string",
                    "description": "Event name (e.g. deploy_succeeded, submission_created)",
                },
                "type": {
                    "type": "string",
                    "description": "Notification type (e.g. email, url, slack)",
                },
                "data": {
                    "type": "object",
                    "description": "Type-specific configuration (URL, email, channel, ...)",
                },
            },
            "required": ["site_id", "event", "type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.notifications.delete",
        "provider": "netlify",
        "description": "Delete an outgoing notification hook. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hook_id": {
                    "type": "string",
                    "description": "Notification hook ID",
                    "x-enum-from": "netlify.notifications.list",
                },
            },
            "required": ["hook_id"],
        },
        "required_scopes": [],
    },
    # --- Teams ---
    {
        "capability_id": "netlify.accounts.list",
        "provider": "netlify",
        "description": "List the teams (accounts) the authenticated user belongs to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "minimal": {
                    "type": "boolean",
                    "description": "Return a reduced team object for faster responses",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "netlify.accounts.get",
        "provider": "netlify",
        "description": "Get a Netlify team (account) by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id()},
            "required": ["account_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.accounts.create",
        "provider": "netlify",
        "description": "Create a new Netlify team on a plan; paid plans bill the payment method",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Display name for the new team",
                },
                "type_id": {
                    "type": "string",
                    "description": "Plan ID from netlify.accounts.list_types",
                },
                "payment_method_id": {
                    "type": "string",
                    "description": "Payment method ID from netlify.accounts.list_payment_methods",
                },
                "period": {
                    "type": "string",
                    "enum": ["monthly", "yearly"],
                    "description": "Billing period for paid plans",
                },
                "extra_seats_block": {
                    "type": "integer",
                    "description": "Number of extra seat blocks to purchase",
                },
            },
            "required": ["name", "type_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.accounts.update",
        "provider": "netlify",
        "description": "Update a team's name, slug, plan, or billing details",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "name": {
                    "type": "string",
                    "description": "New display name for the team",
                },
                "slug": {"type": "string", "description": "New URL slug for the team"},
                "type_id": {
                    "type": "string",
                    "description": "New plan ID from netlify.accounts.list_types",
                },
                "extra_seats_block": {
                    "type": "integer",
                    "description": "Number of extra seat blocks to purchase",
                },
                "billing_name": {
                    "type": "string",
                    "description": "Name shown on invoices",
                },
                "billing_email": {
                    "type": "string",
                    "description": "Email that receives invoices",
                },
                "billing_details": {
                    "type": "string",
                    "description": "Extra billing details such as address or VAT number",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.accounts.cancel",
        "provider": "netlify",
        "description": "Cancel (delete) a Netlify team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id()},
            "required": ["account_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.accounts.list_types",
        "provider": "netlify",
        "description": "List the plans available when creating a new team",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.accounts.list_audit_events",
        "provider": "netlify",
        "description": "List audit log events for a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "query": {
                    "type": "string",
                    "description": "Free-text search over audit events",
                },
                "log_type": {
                    "type": "string",
                    "description": "Only return events of this log type",
                },
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.accounts.list_payment_methods",
        "provider": "netlify",
        "description": "List the authenticated user's saved payment methods",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    # --- Team members ---
    {
        "capability_id": "netlify.members.list",
        "provider": "netlify",
        "description": "List members of a Netlify team",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_slug": _account_slug()},
            "required": ["account_slug"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.members.get",
        "provider": "netlify",
        "description": "Get one member of a Netlify team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_slug": _account_slug(),
                "member_id": {
                    "type": "string",
                    "description": "Member ID from netlify.members.list",
                    "x-enum-from": "netlify.members.list",
                },
            },
            "required": ["account_slug", "member_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.members.add",
        "provider": "netlify",
        "description": "Invite a person to a Netlify team by email",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_slug": _account_slug(),
                "email": {
                    "type": "string",
                    "description": "Email address of the person to invite",
                },
                "role": {
                    "type": "string",
                    "enum": ["Owner", "Developer", "Billing Admin", "Reviewer"],
                    "description": "Team role to grant",
                },
            },
            "required": ["account_slug", "email"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.members.update",
        "provider": "netlify",
        "description": "Change a team member's role or site access",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_slug": _account_slug(),
                "member_id": {
                    "type": "string",
                    "description": "Member ID from netlify.members.list",
                    "x-enum-from": "netlify.members.list",
                },
                "role": {
                    "type": "string",
                    "enum": ["Owner", "Developer", "Billing Admin", "Reviewer"],
                    "description": "New team role",
                },
                "site_access": {
                    "type": "string",
                    "enum": ["all", "none", "selected"],
                    "description": "Which sites the member can access",
                },
                "site_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Site IDs from netlify.sites.list when site_access is selected",
                },
            },
            "required": ["account_slug", "member_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.members.remove",
        "provider": "netlify",
        "description": "Remove a member from a Netlify team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_slug": _account_slug(),
                "member_id": {
                    "type": "string",
                    "description": "Member ID from netlify.members.list",
                    "x-enum-from": "netlify.members.list",
                },
            },
            "required": ["account_slug", "member_id"],
        },
        "required_scopes": [],
    },
    # --- Sites (lifecycle, files, DNS, TLS) ---
    {
        "capability_id": "netlify.sites.create",
        "provider": "netlify",
        "description": "Create a new Netlify site, optionally inside a specific team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Site name used in the netlify.app subdomain",
                },
                "account_slug": {
                    "type": "string",
                    "description": "Team slug from netlify.accounts.list; defaults to your personal team",
                    "x-enum-from": "netlify.accounts.list",
                },
                "custom_domain": {
                    "type": "string",
                    "description": "Custom domain to attach, such as www.example.com",
                },
                "repo": {
                    "type": "object",
                    "description": "Repo link settings: provider, repo_path, repo_branch, cmd, dir",
                },
                "configure_dns": {
                    "type": "boolean",
                    "description": "Also set up Netlify DNS for the custom domain",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.list_for_team",
        "provider": "netlify",
        "description": "List the sites that belong to one Netlify team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_slug": _account_slug(),
                "name": {
                    "type": "string",
                    "description": "Only return sites whose name matches",
                },
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["account_slug"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.enable",
        "provider": "netlify",
        "description": "Re-enable a disabled site",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.disable",
        "provider": "netlify",
        "description": "Disable a site so it stops serving traffic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "reason": {
                    "type": "string",
                    "description": "Why the site is being disabled",
                },
            },
            "required": ["site_id", "reason"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.unlink_repo",
        "provider": "netlify",
        "description": "Unlink the Git repository from a site so pushes stop building it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.rollback",
        "provider": "netlify",
        "description": "Roll the production deploy back to the previous published deploy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.purge_cache",
        "provider": "netlify",
        "description": "Purge a site's CDN cache, optionally only for specific cache tags",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "cache_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Cache tags to purge; omit to purge the whole site",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.get_metadata",
        "provider": "netlify",
        "description": "Get a site's custom metadata object",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.update_metadata",
        "provider": "netlify",
        "description": "Replace a site's custom metadata object",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "metadata": {
                    "type": "object",
                    "description": "Full metadata object to store on the site",
                },
            },
            "required": ["site_id", "metadata"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.list_deployed_branches",
        "provider": "netlify",
        "description": "List the branches that have a deploy on a site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.list_files",
        "provider": "netlify",
        "description": "List files in a site's current published deploy",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.get_file",
        "provider": "netlify",
        "description": "Get metadata for one file in a site's published deploy",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "file_path": {
                    "type": "string",
                    "description": "File path from netlify.sites.list_files, such as /index.html",
                },
            },
            "required": ["site_id", "file_path"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.get_dns",
        "provider": "netlify",
        "description": "Get the Netlify DNS zones that serve a site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.configure_dns",
        "provider": "netlify",
        "description": "Set up Netlify DNS zones for a site's custom domains",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.get_ssl",
        "provider": "netlify",
        "description": "Get the TLS certificate status for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.provision_ssl",
        "provider": "netlify",
        "description": "Provision a Let's Encrypt certificate, or upload your own, for a site",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "certificate": {
                    "type": "string",
                    "description": "PEM certificate to upload; omit to use Let's Encrypt",
                },
                "key": {
                    "type": "string",
                    "description": "PEM private key for the uploaded certificate; Netlify takes it in the URL query",
                },
                "ca_certificates": {
                    "type": "string",
                    "description": "PEM intermediate CA chain for the uploaded certificate",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.sites.list_certificates",
        "provider": "netlify",
        "description": "List TLS certificates that cover a domain on a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "domain": {
                    "type": "string",
                    "description": "Domain on the site, such as www.example.com",
                },
            },
            "required": ["site_id", "domain"],
        },
        "required_scopes": [],
    },
    # --- Deploys (by ID) and builds ---
    {
        "capability_id": "netlify.deploys.get_by_id",
        "provider": "netlify",
        "description": "Get a deploy by its ID without knowing the site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID from netlify.deploys.list",
                },
            },
            "required": ["deploy_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.deploys.delete",
        "provider": "netlify",
        "description": "Permanently delete a deploy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID from netlify.deploys.list",
                },
            },
            "required": ["deploy_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.builds.list",
        "provider": "netlify",
        "description": "List a site's builds with their commit SHA, deploy ID, done flag and error",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.builds.start",
        "provider": "netlify",
        "description": "Start a new build of a site from its linked repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch": {
                    "type": "string",
                    "description": "Branch to build; defaults to the production branch",
                },
                "clear_cache": {
                    "type": "boolean",
                    "description": "Clear the build cache before building",
                },
                "title": {
                    "type": "string",
                    "description": "Title to show for the deploy",
                },
                "draft": {
                    "type": "boolean",
                    "description": "Build a draft deploy that is not published",
                },
                "commit_sha": {
                    "type": "string",
                    "description": "Specific commit SHA to build",
                },
                "image": {
                    "type": "string",
                    "description": "Build image to use, such as noble",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.builds.get",
        "provider": "netlify",
        "description": "Get the status of one build",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "build_id": {
                    "type": "string",
                    "description": "Build ID from netlify.builds.list",
                    "x-enum-from": "netlify.builds.list",
                },
            },
            "required": ["build_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.builds.get_team_status",
        "provider": "netlify",
        "description": "Get a team's build concurrency, queue and minutes usage",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id()},
            "required": ["account_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.hooks.get_build_hook",
        "provider": "netlify",
        "description": "Get one build hook for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "hook_id": {
                    "type": "string",
                    "description": "Build hook ID from netlify.hooks.list_build_hooks",
                    "x-enum-from": "netlify.hooks.list_build_hooks",
                },
            },
            "required": ["site_id", "hook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.hooks.update_build_hook",
        "provider": "netlify",
        "description": "Rename a build hook or change the branch it builds",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "hook_id": {
                    "type": "string",
                    "description": "Build hook ID from netlify.hooks.list_build_hooks",
                    "x-enum-from": "netlify.hooks.list_build_hooks",
                },
                "title": {
                    "type": "string",
                    "description": "New name for the build hook",
                },
                "branch": {
                    "type": "string",
                    "description": "Branch the hook should build",
                },
            },
            "required": ["site_id", "hook_id"],
        },
        "required_scopes": [],
    },
    # --- Forms (site-level) and notification hooks ---
    {
        "capability_id": "netlify.forms.delete",
        "provider": "netlify",
        "description": "Delete a form and all of its submissions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "form_id": {
                    "type": "string",
                    "description": "Form ID from netlify.forms.list",
                    "x-enum-from": "netlify.forms.list",
                },
            },
            "required": ["site_id", "form_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.forms.list_site_submissions",
        "provider": "netlify",
        "description": "List form submissions across every form on a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.forms.get_submission",
        "provider": "netlify",
        "description": "Get one form submission by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "submission_id": {
                    "type": "string",
                    "description": "Submission ID from netlify.forms.list_submissions",
                },
            },
            "required": ["submission_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.notifications.get",
        "provider": "netlify",
        "description": "Get one outgoing notification hook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hook_id": {
                    "type": "string",
                    "description": "Notification hook ID from netlify.notifications.list",
                    "x-enum-from": "netlify.notifications.list",
                }
            },
            "required": ["hook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.notifications.update",
        "provider": "netlify",
        "description": "Update an outgoing notification hook's event, target or state",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hook_id": {
                    "type": "string",
                    "description": "Notification hook ID from netlify.notifications.list",
                    "x-enum-from": "netlify.notifications.list",
                },
                "type": {
                    "type": "string",
                    "description": "Hook type from netlify.notifications.list_types",
                },
                "event": {
                    "type": "string",
                    "description": "Event name from netlify.notifications.list_types",
                },
                "data": {
                    "type": "object",
                    "description": "Type-specific settings such as url or email",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Set true to pause the hook",
                },
            },
            "required": ["hook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.notifications.enable",
        "provider": "netlify",
        "description": "Re-enable an outgoing notification hook that was disabled",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hook_id": {
                    "type": "string",
                    "description": "Notification hook ID from netlify.notifications.list",
                    "x-enum-from": "netlify.notifications.list",
                }
            },
            "required": ["hook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.notifications.list_types",
        "provider": "netlify",
        "description": "List notification hook types and the events each one supports",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Netlify site ID from netlify.sites.list to scope the types",
                    "x-enum-from": "netlify.sites.list",
                },
            },
        },
        "required_scopes": [],
    },
    # --- Environment variables (team API) ---
    {
        "capability_id": "netlify.env.list_vars",
        "provider": "netlify",
        "description": "List team or site environment variables with per-context values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list to target site-level variables",
                    "x-enum-from": "netlify.sites.list",
                },
                "context_name": {
                    "type": "string",
                    "enum": [
                        "all",
                        "dev",
                        "dev-server",
                        "branch-deploy",
                        "deploy-preview",
                        "production",
                    ],
                    "description": "Only return values for this deploy context",
                },
                "scope": {
                    "type": "string",
                    "enum": ["builds", "functions", "runtime", "post-processing"],
                    "description": "Only return variables available in this scope",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.env.get_var",
        "provider": "netlify",
        "description": "Get one team or site environment variable",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "key": {
                    "type": "string",
                    "description": "Variable name from netlify.env.list_vars (case-sensitive)",
                },
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list to target site-level variables",
                    "x-enum-from": "netlify.sites.list",
                },
            },
            "required": ["account_id", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.env.create_vars",
        "provider": "netlify",
        "description": "Create one or more team or site environment variables",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list to target site-level variables",
                    "x-enum-from": "netlify.sites.list",
                },
                "env_vars": {
                    "type": "array",
                    "description": "Variables to create",
                    "items": {
                        "type": "object",
                        "properties": {
                            "key": {
                                "type": "string",
                                "description": "Variable name (case-sensitive)",
                            },
                            "scopes": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                    "enum": [
                                        "builds",
                                        "functions",
                                        "runtime",
                                        "post-processing",
                                    ],
                                },
                                "description": "Where the variable is available; Pro plans and above",
                            },
                            "values": {
                                "type": "array",
                                "description": "Values per deploy context",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "value": {
                                            "type": "string",
                                            "description": "Value for this context",
                                        },
                                        "context": {
                                            "type": "string",
                                            "enum": [
                                                "all",
                                                "dev",
                                                "dev-server",
                                                "branch-deploy",
                                                "deploy-preview",
                                                "production",
                                                "branch",
                                            ],
                                            "description": "Deploy context the value applies to",
                                        },
                                        "context_parameter": {
                                            "type": "string",
                                            "description": "Branch name when context is branch",
                                        },
                                    },
                                    "required": ["value", "context"],
                                },
                            },
                            "is_secret": {
                                "type": "boolean",
                                "description": "Hide values from the UI, API and CLI after saving",
                            },
                        },
                        "required": ["key"],
                    },
                },
            },
            "required": ["account_id", "env_vars"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.env.update_var",
        "provider": "netlify",
        "description": "Replace all values of an environment variable; values you leave out are deleted",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "key": {
                    "type": "string",
                    "description": "Variable name from netlify.env.list_vars (case-sensitive)",
                },
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list to target site-level variables",
                    "x-enum-from": "netlify.sites.list",
                },
                "new_key": {
                    "type": "string",
                    "description": "New name to rename the variable to",
                },
                "scopes": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["builds", "functions", "runtime", "post-processing"],
                    },
                    "description": "Where the variable is available; Pro plans and above",
                },
                "values": {
                    "type": "array",
                    "description": "Full list of values per deploy context; replaces every current value",
                    "items": {
                        "type": "object",
                        "properties": {
                            "value": {
                                "type": "string",
                                "description": "Value for this context",
                            },
                            "context": {
                                "type": "string",
                                "enum": [
                                    "all",
                                    "dev",
                                    "dev-server",
                                    "branch-deploy",
                                    "deploy-preview",
                                    "production",
                                    "branch",
                                ],
                                "description": "Deploy context the value applies to",
                            },
                            "context_parameter": {
                                "type": "string",
                                "description": "Branch name when context is branch",
                            },
                        },
                        "required": ["value", "context"],
                    },
                },
                "is_secret": {
                    "type": "boolean",
                    "description": "Hide values from the UI, API and CLI after saving",
                },
            },
            "required": ["account_id", "key", "values"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.env.set_var_value",
        "provider": "netlify",
        "description": "Set an environment variable's value for one deploy context",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "key": {
                    "type": "string",
                    "description": "Variable name from netlify.env.list_vars (case-sensitive)",
                },
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list to target site-level variables",
                    "x-enum-from": "netlify.sites.list",
                },
                "value": {
                    "type": "string",
                    "description": "New value for the variable",
                },
                "context": {
                    "type": "string",
                    "enum": [
                        "all",
                        "dev",
                        "dev-server",
                        "branch-deploy",
                        "deploy-preview",
                        "production",
                        "branch",
                    ],
                    "description": "Deploy context the value applies to",
                },
                "context_parameter": {
                    "type": "string",
                    "description": "Branch name when context is branch",
                },
            },
            "required": ["account_id", "key", "value"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.env.delete_var",
        "provider": "netlify",
        "description": "Delete a team or site environment variable and all its values",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "key": {
                    "type": "string",
                    "description": "Variable name from netlify.env.list_vars (case-sensitive)",
                },
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list to target site-level variables",
                    "x-enum-from": "netlify.sites.list",
                },
            },
            "required": ["account_id", "key"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.env.delete_var_value",
        "provider": "netlify",
        "description": "Delete one context value from an environment variable",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id(),
                "key": {
                    "type": "string",
                    "description": "Variable name from netlify.env.list_vars (case-sensitive)",
                },
                "value_id": {
                    "type": "string",
                    "description": "Value ID from the values list in netlify.env.get_var",
                },
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list to target site-level variables",
                    "x-enum-from": "netlify.sites.list",
                },
            },
            "required": ["account_id", "key", "value_id"],
        },
        "required_scopes": [],
    },
    # --- DNS zones (manage) ---
    {
        "capability_id": "netlify.dns_zones.create",
        "provider": "netlify",
        "description": "Create a Netlify DNS zone for a domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Domain name for the zone, such as example.com",
                },
                "account_slug": {
                    "type": "string",
                    "description": "Team slug from netlify.accounts.list that will own the zone",
                    "x-enum-from": "netlify.accounts.list",
                },
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list to link the zone to",
                    "x-enum-from": "netlify.sites.list",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dns_zones.get",
        "provider": "netlify",
        "description": "Get a DNS zone with its name servers and records",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "zone_id": {
                    "type": "string",
                    "description": "DNS zone ID from netlify.dns_zones.list",
                    "x-enum-from": "netlify.dns_zones.list",
                }
            },
            "required": ["zone_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dns_zones.delete",
        "provider": "netlify",
        "description": "Delete a DNS zone and all of its records",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "zone_id": {
                    "type": "string",
                    "description": "DNS zone ID from netlify.dns_zones.list",
                    "x-enum-from": "netlify.dns_zones.list",
                }
            },
            "required": ["zone_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dns_zones.transfer",
        "provider": "netlify",
        "description": "Transfer a DNS zone to another team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "zone_id": {
                    "type": "string",
                    "description": "DNS zone ID from netlify.dns_zones.list",
                    "x-enum-from": "netlify.dns_zones.list",
                },
                "account_id": {
                    "type": "string",
                    "description": "Current owning team ID from netlify.accounts.list",
                    "x-enum-from": "netlify.accounts.list",
                },
                "transfer_account_id": {
                    "type": "string",
                    "description": "Destination team ID, provided by the receiving team",
                },
                "transfer_user_id": {
                    "type": "string",
                    "description": "User ID in the destination team who receives the zone",
                },
            },
            "required": [
                "zone_id",
                "account_id",
                "transfer_account_id",
                "transfer_user_id",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dns_zones.get_record",
        "provider": "netlify",
        "description": "Get one DNS record in a zone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "zone_id": {
                    "type": "string",
                    "description": "DNS zone ID from netlify.dns_zones.list",
                    "x-enum-from": "netlify.dns_zones.list",
                },
                "record_id": {
                    "type": "string",
                    "description": "DNS record ID from netlify.dns_zones.list_records",
                    "x-enum-from": "netlify.dns_zones.list_records",
                },
            },
            "required": ["zone_id", "record_id"],
        },
        "required_scopes": [],
    },
    # --- Snippet injection ---
    {
        "capability_id": "netlify.snippets.list",
        "provider": "netlify",
        "description": "List the HTML snippets injected into a site's pages",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.snippets.get",
        "provider": "netlify",
        "description": "Get one injected HTML snippet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "snippet_id": {
                    "type": "string",
                    "description": "Snippet ID from netlify.snippets.list",
                    "x-enum-from": "netlify.snippets.list",
                },
            },
            "required": ["site_id", "snippet_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.snippets.create",
        "provider": "netlify",
        "description": "Add an HTML snippet that Netlify injects into a site's pages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "title": {
                    "type": "string",
                    "description": "Name shown for the snippet",
                },
                "general": {
                    "type": "string",
                    "description": "HTML to inject into every page",
                },
                "general_position": {
                    "type": "string",
                    "enum": ["head", "footer"],
                    "description": "Where to inject the general HTML",
                },
                "goal": {
                    "type": "string",
                    "description": "HTML to inject only on form success pages",
                },
                "goal_position": {
                    "type": "string",
                    "enum": ["head", "footer"],
                    "description": "Where to inject the goal HTML",
                },
            },
            "required": ["site_id", "title"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.snippets.update",
        "provider": "netlify",
        "description": "Replace an injected HTML snippet",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "snippet_id": {
                    "type": "string",
                    "description": "Snippet ID from netlify.snippets.list",
                    "x-enum-from": "netlify.snippets.list",
                },
                "title": {
                    "type": "string",
                    "description": "Name shown for the snippet",
                },
                "general": {
                    "type": "string",
                    "description": "HTML to inject into every page",
                },
                "general_position": {
                    "type": "string",
                    "enum": ["head", "footer"],
                    "description": "Where to inject the general HTML",
                },
                "goal": {
                    "type": "string",
                    "description": "HTML to inject only on form success pages",
                },
                "goal_position": {
                    "type": "string",
                    "enum": ["head", "footer"],
                    "description": "Where to inject the goal HTML",
                },
            },
            "required": ["site_id", "snippet_id", "title"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.snippets.delete",
        "provider": "netlify",
        "description": "Remove an injected HTML snippet from a site",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "snippet_id": {
                    "type": "string",
                    "description": "Snippet ID from netlify.snippets.list",
                    "x-enum-from": "netlify.snippets.list",
                },
            },
            "required": ["site_id", "snippet_id"],
        },
        "required_scopes": [],
    },
    # --- Deploy keys ---
    {
        "capability_id": "netlify.deploy_keys.list",
        "provider": "netlify",
        "description": "List SSH deploy keys Netlify uses to clone private repositories",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.deploy_keys.get",
        "provider": "netlify",
        "description": "Get the public half of one SSH deploy key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "Deploy key ID from netlify.deploy_keys.list",
                    "x-enum-from": "netlify.deploy_keys.list",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.deploy_keys.create",
        "provider": "netlify",
        "description": "Generate a new SSH deploy key and return its public key",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.deploy_keys.delete",
        "provider": "netlify",
        "description": "Delete an SSH deploy key; sites that pull private repos with it can no longer build",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "Deploy key ID from netlify.deploy_keys.list",
                    "x-enum-from": "netlify.deploy_keys.list",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": [],
    },
    # --- Split tests ---
    {
        "capability_id": "netlify.split_tests.list",
        "provider": "netlify",
        "description": "List branch split tests configured on a site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.split_tests.get",
        "provider": "netlify",
        "description": "Get a split test with its branch traffic shares and active state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "split_test_id": {
                    "type": "string",
                    "description": "Split test ID from netlify.split_tests.list",
                    "x-enum-from": "netlify.split_tests.list",
                },
            },
            "required": ["site_id", "split_test_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.split_tests.create",
        "provider": "netlify",
        "description": "Create a split test that divides traffic between deployed branches",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch_tests": {
                    "type": "object",
                    "description": 'Map of branch name to traffic percent, such as {"main": 80, "beta": 20}',
                    "additionalProperties": {"type": "number"},
                },
            },
            "required": ["site_id", "branch_tests"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.split_tests.update",
        "provider": "netlify",
        "description": "Change the branches or traffic percentages of a split test",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "split_test_id": {
                    "type": "string",
                    "description": "Split test ID from netlify.split_tests.list",
                    "x-enum-from": "netlify.split_tests.list",
                },
                "branch_tests": {
                    "type": "object",
                    "description": 'Map of branch name to traffic percent, such as {"main": 80, "beta": 20}',
                    "additionalProperties": {"type": "number"},
                },
            },
            "required": ["site_id", "split_test_id", "branch_tests"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.split_tests.publish",
        "provider": "netlify",
        "description": "Start a split test so live traffic is divided between branches",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "split_test_id": {
                    "type": "string",
                    "description": "Split test ID from netlify.split_tests.list",
                    "x-enum-from": "netlify.split_tests.list",
                },
            },
            "required": ["site_id", "split_test_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.split_tests.unpublish",
        "provider": "netlify",
        "description": "Stop a split test so all traffic goes to the production branch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "split_test_id": {
                    "type": "string",
                    "description": "Split test ID from netlify.split_tests.list",
                    "x-enum-from": "netlify.split_tests.list",
                },
            },
            "required": ["site_id", "split_test_id"],
        },
        "required_scopes": [],
    },
    # --- Large Media assets ---
    {
        "capability_id": "netlify.assets.list",
        "provider": "netlify",
        "description": "List uploaded assets stored for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.assets.get",
        "provider": "netlify",
        "description": "Get metadata for one uploaded site asset",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "asset_id": {
                    "type": "string",
                    "description": "Asset ID from netlify.assets.list",
                    "x-enum-from": "netlify.assets.list",
                },
            },
            "required": ["site_id", "asset_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.assets.delete",
        "provider": "netlify",
        "description": "Delete an uploaded site asset; its URL stops serving the file",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "asset_id": {
                    "type": "string",
                    "description": "Asset ID from netlify.assets.list",
                    "x-enum-from": "netlify.assets.list",
                },
            },
            "required": ["site_id", "asset_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.assets.get_public_url",
        "provider": "netlify",
        "description": "Get a signed URL that lets anyone download a private site asset",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "asset_id": {
                    "type": "string",
                    "description": "Asset ID from netlify.assets.list",
                    "x-enum-from": "netlify.assets.list",
                },
            },
            "required": ["site_id", "asset_id"],
        },
        "required_scopes": [],
    },
    # --- Add-on services ---
    {
        "capability_id": "netlify.services.list",
        "provider": "netlify",
        "description": "List add-on services available to install on sites",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "search": {
                    "type": "string",
                    "description": "Only return add-ons matching this text",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.services.get",
        "provider": "netlify",
        "description": "Get details of one add-on service",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addon": {
                    "type": "string",
                    "description": "Add-on slug from netlify.services.list",
                }
            },
            "required": ["addon"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.services.get_manifest",
        "provider": "netlify",
        "description": "Get the configuration manifest that describes an add-on's settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addon": {
                    "type": "string",
                    "description": "Add-on slug from netlify.services.list",
                }
            },
            "required": ["addon"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.service_instances.list",
        "provider": "netlify",
        "description": "List add-on instances installed on a site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.service_instances.get",
        "provider": "netlify",
        "description": "Get one add-on instance on a site, without its credentials",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "addon": {
                    "type": "string",
                    "description": "Add-on slug from netlify.services.list",
                },
                "instance_id": {
                    "type": "string",
                    "description": "Add-on instance ID from netlify.service_instances.list",
                    "x-enum-from": "netlify.service_instances.list",
                },
            },
            "required": ["site_id", "addon", "instance_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.service_instances.create",
        "provider": "netlify",
        "description": "Install an add-on on a site",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "addon": {
                    "type": "string",
                    "description": "Add-on slug from netlify.services.list",
                },
                "config": {
                    "type": "object",
                    "description": "Add-on settings defined by the add-on's manifest",
                },
            },
            "required": ["site_id", "addon"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.service_instances.update",
        "provider": "netlify",
        "description": "Change the settings of an installed add-on",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "addon": {
                    "type": "string",
                    "description": "Add-on slug from netlify.services.list",
                },
                "instance_id": {
                    "type": "string",
                    "description": "Add-on instance ID from netlify.service_instances.list",
                    "x-enum-from": "netlify.service_instances.list",
                },
                "config": {
                    "type": "object",
                    "description": "Add-on settings defined by the add-on's manifest",
                },
            },
            "required": ["site_id", "addon", "instance_id", "config"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.service_instances.delete",
        "provider": "netlify",
        "description": "Uninstall an add-on from a site",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "addon": {
                    "type": "string",
                    "description": "Add-on slug from netlify.services.list",
                },
                "instance_id": {
                    "type": "string",
                    "description": "Add-on instance ID from netlify.service_instances.list",
                    "x-enum-from": "netlify.service_instances.list",
                },
            },
            "required": ["site_id", "addon", "instance_id"],
        },
        "required_scopes": [],
    },
    # --- Dev servers ---
    {
        "capability_id": "netlify.dev_servers.list",
        "provider": "netlify",
        "description": "List hosted dev servers for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dev_servers.get",
        "provider": "netlify",
        "description": "Get the state and URL of one hosted dev server",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "dev_server_id": {
                    "type": "string",
                    "description": "Dev server ID from netlify.dev_servers.list",
                    "x-enum-from": "netlify.dev_servers.list",
                },
            },
            "required": ["site_id", "dev_server_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dev_servers.start",
        "provider": "netlify",
        "description": "Start a hosted dev server for a site branch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch": {
                    "type": "string",
                    "description": "Branch to run; defaults to the production branch",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dev_servers.stop_branch",
        "provider": "netlify",
        "description": "Stop every hosted dev server running for a branch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch": {
                    "type": "string",
                    "description": "Branch whose dev servers to stop",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dev_server_hooks.list",
        "provider": "netlify",
        "description": "List hooks that start or refresh dev servers for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {"site_id": _site_id()},
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dev_server_hooks.get",
        "provider": "netlify",
        "description": "Get one dev server hook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "hook_id": {
                    "type": "string",
                    "description": "Dev server hook ID from netlify.dev_server_hooks.list",
                    "x-enum-from": "netlify.dev_server_hooks.list",
                },
            },
            "required": ["site_id", "hook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dev_server_hooks.create",
        "provider": "netlify",
        "description": "Create a hook URL that starts or refreshes a dev server",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "title": {"type": "string", "description": "Name for the hook"},
                "branch": {
                    "type": "string",
                    "description": "Branch the dev server runs",
                },
                "type": {
                    "type": "string",
                    "enum": ["new_dev_server", "content_refresh"],
                    "description": "Start a new dev server, or refresh content in a running one",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dev_server_hooks.update",
        "provider": "netlify",
        "description": "Change a dev server hook's name, branch or type",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "hook_id": {
                    "type": "string",
                    "description": "Dev server hook ID from netlify.dev_server_hooks.list",
                    "x-enum-from": "netlify.dev_server_hooks.list",
                },
                "title": {"type": "string", "description": "Name for the hook"},
                "branch": {
                    "type": "string",
                    "description": "Branch the dev server runs",
                },
                "type": {
                    "type": "string",
                    "enum": ["new_dev_server", "content_refresh"],
                    "description": "Start a new dev server, or refresh content in a running one",
                },
            },
            "required": ["site_id", "hook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.dev_server_hooks.delete",
        "provider": "netlify",
        "description": "Delete a dev server hook; its URL no longer starts or refreshes a dev server",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "hook_id": {
                    "type": "string",
                    "description": "Dev server hook ID from netlify.dev_server_hooks.list",
                    "x-enum-from": "netlify.dev_server_hooks.list",
                },
            },
            "required": ["site_id", "hook_id"],
        },
        "required_scopes": [],
    },
    # --- Agent runners and AI Gateway ---
    {
        "capability_id": "netlify.agent_runners.list",
        "provider": "netlify",
        "description": "List Netlify Agent Runner runs for a site",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": {
                    "type": "string",
                    "description": "Site ID from netlify.sites.list",
                    "x-enum-from": "netlify.sites.list",
                },
                "account_id": {
                    "type": "string",
                    "description": "Team ID from netlify.accounts.list that owns the site",
                    "x-enum-from": "netlify.accounts.list",
                },
                "state": {
                    "type": "string",
                    "description": "Only return runs in this state",
                },
                "title": {
                    "type": "string",
                    "description": "Only return runs whose title matches",
                },
                "branch": {
                    "type": "string",
                    "description": "Only return runs based on this branch",
                },
                "result_branch": {
                    "type": "string",
                    "description": "Only return runs that produced this result branch",
                },
                "user_id": {
                    "type": "string",
                    "description": "Only return runs started by this user",
                },
                "from": {
                    "type": "integer",
                    "description": "Start of time range as a Unix timestamp",
                },
                "to": {
                    "type": "integer",
                    "description": "End of time range as a Unix timestamp",
                },
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["site_id", "account_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.get",
        "provider": "netlify",
        "description": "Get the state and results of one agent run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                }
            },
            "required": ["agent_runner_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.create",
        "provider": "netlify",
        "description": "Start an AI agent run that edits a site's code from a prompt; uses credits",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "prompt": {
                    "type": "string",
                    "description": "Instructions for the agent",
                },
                "branch": {
                    "type": "string",
                    "description": "Branch to base the run on",
                },
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID from netlify.deploys.list to base the run on",
                },
                "agent": {
                    "type": "string",
                    "description": "Agent to use, such as claude, codex or gemini",
                },
                "model": {
                    "type": "string",
                    "description": "Model name the agent should use",
                },
                "mode": {
                    "type": "string",
                    "enum": ["normal", "ask"],
                    "description": "normal edits code; ask only answers questions",
                },
                "effort": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                    "description": "How much reasoning effort the agent spends",
                },
            },
            "required": ["site_id", "prompt"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.stop",
        "provider": "netlify",
        "description": "Stop an agent run that is in progress",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                }
            },
            "required": ["agent_runner_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.archive",
        "provider": "netlify",
        "description": "Archive a finished agent run",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                }
            },
            "required": ["agent_runner_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.get_diff",
        "provider": "netlify",
        "description": "Get the code diff an agent run produced",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                },
                "strip_binary": {
                    "type": "boolean",
                    "description": "Leave binary file contents out of the diff",
                },
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["agent_runner_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.list_sessions",
        "provider": "netlify",
        "description": "List the prompt sessions of an agent run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                },
                "state": {
                    "type": "string",
                    "description": "Only return sessions in this state",
                },
                "from": {
                    "type": "integer",
                    "description": "Start of time range as a Unix timestamp",
                },
                "to": {
                    "type": "integer",
                    "description": "End of time range as a Unix timestamp",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort order, asc or desc",
                },
                "page": _page(),
                "per_page": _per_page(),
            },
            "required": ["agent_runner_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.get_session",
        "provider": "netlify",
        "description": "Get one agent run session with its steps, result and usage",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                },
                "session_id": {
                    "type": "string",
                    "description": "Session ID from netlify.agent_runners.list_sessions",
                    "x-enum-from": "netlify.agent_runners.list_sessions",
                },
            },
            "required": ["agent_runner_id", "session_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.create_session",
        "provider": "netlify",
        "description": "Send a follow-up prompt to an agent run; uses credits",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                },
                "prompt": {
                    "type": "string",
                    "description": "Follow-up instructions for the agent",
                },
                "agent": {
                    "type": "string",
                    "description": "Agent to use, such as claude, codex or gemini",
                },
                "model": {
                    "type": "string",
                    "description": "Model name the agent should use",
                },
                "mode": {
                    "type": "string",
                    "enum": ["normal", "ask"],
                    "description": "normal edits code; ask only answers questions",
                },
            },
            "required": ["agent_runner_id", "prompt"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.update_session",
        "provider": "netlify",
        "description": "Publish or unpublish an agent run session's deploy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                },
                "session_id": {
                    "type": "string",
                    "description": "Session ID from netlify.agent_runners.list_sessions",
                    "x-enum-from": "netlify.agent_runners.list_sessions",
                },
                "is_published": {
                    "type": "boolean",
                    "description": "true to publish the session's deploy, false to unpublish",
                },
            },
            "required": ["agent_runner_id", "session_id", "is_published"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.stop_session",
        "provider": "netlify",
        "description": "Stop an agent run session that is in progress",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                },
                "session_id": {
                    "type": "string",
                    "description": "Session ID from netlify.agent_runners.list_sessions",
                    "x-enum-from": "netlify.agent_runners.list_sessions",
                },
            },
            "required": ["agent_runner_id", "session_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.agent_runners.answer_session",
        "provider": "netlify",
        "description": "Answer a question an agent run session is waiting on",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_runner_id": {
                    "type": "string",
                    "description": "Agent run ID from netlify.agent_runners.list",
                    "x-enum-from": "netlify.agent_runners.list",
                },
                "session_id": {
                    "type": "string",
                    "description": "Session ID from netlify.agent_runners.list_sessions",
                    "x-enum-from": "netlify.agent_runners.list_sessions",
                },
                "ref_id": {
                    "type": "string",
                    "description": "Interaction ref ID from the session's interactions",
                },
                "response": {
                    "type": "array",
                    "items": {},
                    "description": "Answer values for the pending interaction",
                },
                "skipped": {
                    "type": "boolean",
                    "description": "Skip the question instead of answering",
                },
                "instruction": {
                    "type": "string",
                    "description": "Free-text guidance to send with the answer",
                },
            },
            "required": ["agent_runner_id", "session_id", "ref_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.ai_gateway.list_providers",
        "provider": "netlify",
        "description": "List AI Gateway providers and the models each one offers",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    # --- Netlify DB ---
    {
        "capability_id": "netlify.database.create",
        "provider": "netlify",
        "description": "Create a Netlify DB Postgres database for a site",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "region": {
                    "type": "string",
                    "description": "Region to host the database in, such as us-east-1",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.delete",
        "provider": "netlify",
        "description": "Delete a site's Netlify DB database and all its data",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.list_branches",
        "provider": "netlify",
        "description": "List branches of a site's Netlify DB database",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.get_branch",
        "provider": "netlify",
        "description": "Get metadata for one database branch, without its connection string",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch_id": {
                    "type": "string",
                    "description": "Database branch ID from netlify.database.list_branches",
                    "x-enum-from": "netlify.database.list_branches",
                },
            },
            "required": ["site_id", "branch_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.create_branch",
        "provider": "netlify",
        "description": "Create a database branch copied from a parent branch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch_id": {
                    "type": "string",
                    "description": "ID for the new branch, usually the Git branch name",
                },
                "parent_branch_id": {
                    "type": "string",
                    "description": "Branch ID from netlify.database.list_branches to copy from",
                },
                "metadata": {
                    "type": "object",
                    "description": "Custom metadata to store on the branch",
                },
            },
            "required": ["site_id", "branch_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.delete_branch",
        "provider": "netlify",
        "description": "Delete a database branch and its data",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch_id": {
                    "type": "string",
                    "description": "Database branch ID from netlify.database.list_branches",
                    "x-enum-from": "netlify.database.list_branches",
                },
            },
            "required": ["site_id", "branch_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.reset_branch",
        "provider": "netlify",
        "description": "Reset a database branch to the current state of its source branch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch_id": {
                    "type": "string",
                    "description": "Database branch ID from netlify.database.list_branches",
                    "x-enum-from": "netlify.database.list_branches",
                },
                "source_branch_id": {
                    "type": "string",
                    "description": "Branch ID from netlify.database.list_branches to reset from",
                },
                "force": {
                    "type": "boolean",
                    "description": "Reset even if the branch has unsaved changes",
                },
            },
            "required": ["site_id", "branch_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.get_compute_settings",
        "provider": "netlify",
        "description": "Get the autoscaling compute settings of a site's database",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.set_compute_settings",
        "provider": "netlify",
        "description": "Change the autoscaling compute settings of a site's database",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "min_cu": {
                    "type": "number",
                    "minimum": 0.25,
                    "maximum": 16,
                    "description": "Minimum compute units the database autoscales down to",
                },
                "max_cu": {
                    "type": "number",
                    "minimum": 0.25,
                    "maximum": 16,
                    "description": "Maximum compute units the database autoscales up to",
                },
                "sleep_timeout_seconds": {
                    "type": "integer",
                    "minimum": -1,
                    "description": "Idle seconds before compute suspends",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.reset_compute_settings",
        "provider": "netlify",
        "description": "Reset a site's database compute settings to the defaults",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.set_branch_compute_settings",
        "provider": "netlify",
        "description": "Change the autoscaling compute settings of one database branch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch_id": {
                    "type": "string",
                    "description": "Database branch ID from netlify.database.list_branches",
                    "x-enum-from": "netlify.database.list_branches",
                },
                "min_cu": {
                    "type": "number",
                    "minimum": 0.25,
                    "maximum": 16,
                    "description": "Minimum compute units the database autoscales down to",
                },
                "max_cu": {
                    "type": "number",
                    "minimum": 0.25,
                    "maximum": 16,
                    "description": "Maximum compute units the database autoscales up to",
                },
                "sleep_timeout_seconds": {
                    "type": "integer",
                    "minimum": -1,
                    "description": "Idle seconds before compute suspends",
                },
            },
            "required": ["site_id", "branch_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.list_migrations",
        "provider": "netlify",
        "description": "List database migrations and whether each has been applied",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch": {
                    "type": "string",
                    "description": "Database branch name; defaults to the main branch",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.get_migration",
        "provider": "netlify",
        "description": "Get the SQL content of one database migration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "name": {
                    "type": "string",
                    "description": "Migration name from netlify.database.list_migrations",
                },
                "branch": {
                    "type": "string",
                    "description": "Database branch name; defaults to the main branch",
                },
            },
            "required": ["site_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.run_migrations",
        "provider": "netlify",
        "description": "Apply the database migrations bundled in a deploy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID from netlify.deploys.list whose migrations to run",
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "Check the migrations without applying them",
                },
            },
            "required": ["site_id", "deploy_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.list_snapshots",
        "provider": "netlify",
        "description": "List point-in-time snapshots of a site's database",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.create_snapshot",
        "provider": "netlify",
        "description": "Take a manual snapshot of a database branch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "branch_id": {
                    "type": "string",
                    "description": "Branch ID from netlify.database.list_branches; defaults to main",
                },
                "name": {"type": "string", "description": "Label for the snapshot"},
                "metadata": {
                    "type": "object",
                    "description": "Custom metadata to store with the snapshot",
                },
            },
            "required": ["site_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.delete_snapshot",
        "provider": "netlify",
        "description": "Delete a database snapshot; it can no longer be restored",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "snapshot_id": {
                    "type": "string",
                    "description": "Snapshot ID from netlify.database.list_snapshots",
                    "x-enum-from": "netlify.database.list_snapshots",
                },
            },
            "required": ["site_id", "snapshot_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "netlify.database.restore_snapshot",
        "provider": "netlify",
        "description": "Restore a database branch from a snapshot, overwriting its data",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "site_id": _site_id(),
                "snapshot_id": {
                    "type": "string",
                    "description": "Snapshot ID from netlify.database.list_snapshots",
                    "x-enum-from": "netlify.database.list_snapshots",
                },
                "branch_id": {
                    "type": "string",
                    "description": "Branch ID from netlify.database.list_branches to restore into",
                },
            },
            "required": ["site_id", "snapshot_id"],
        },
        "required_scopes": [],
    },
]

_NETLIFY_SCOPE["capabilities"] = [cap["capability_id"] for cap in CAPABILITIES]
