"""PrintNode connector capability declarations.

PrintNode uses a static API key (FlowAPIKey) — no OAuth scopes. ``required_scopes``
and ``scope_options`` are left empty everywhere; capability-level deny is the
permissioning lever (notably ``create_print_job`` / ``cancel_print_job``, which
are metered).
"""


def _computer_id_prop():
    return {
        "type": "string",
        "description": "PrintNode computer (workstation) ID",
        "x-enum-from": "printnode.list_computers",
        "x-enum-value-path": "$.computers[*].id",
        "x-enum-label-path": "$.computers[*].name",
    }


def _printer_id_prop():
    return {
        "type": "string",
        "description": "PrintNode printer ID",
        "x-enum-from": "printnode.list_printers",
        "x-enum-value-path": "$.printers[*].id",
        "x-enum-label-path": "$.printers[*].name",
    }


def _child_account_props() -> dict:
    return {
        "child_account_id": {
            "type": "string",
            "description": "Optional child account ID (sets X-Child-Account-By-Id header to act on behalf of a sub-account).",
            "x-enum-from": "printnode.list_child_accounts",
            "x-enum-value-path": "$.child_accounts[*].Account.id",
            "x-enum-label-path": "$.child_accounts[*].Account.email",
        },
        "child_account_email": {
            "type": "string",
            "description": "Optional child account email (sets X-Child-Account-By-Email header; ignored if child_account_id is set).",
        },
    }


_LIMIT_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 500,
    "default": 100,
    "description": "Maximum number of items to return (PrintNode caps at 500)",
}

_PAGE_PROPS = {
    "limit": _LIMIT_PROP,
    "dir": {
        "type": "string",
        "enum": ["asc", "desc"],
        "description": "Sort direction by ID. PrintNode defaults to desc (newest first).",
    },
    "after": {
        "type": "string",
        "description": "Pagination cursor: an ID from the previous page. Returns items past this ID.",
    },
}


def _webhook_id_prop():
    return {
        "type": "string",
        "description": "PrintNode webhook ID",
        "x-enum-from": "printnode.list_webhooks",
        "x-enum-value-path": "$.webhooks[*].webhookId",
        "x-enum-label-path": "$.webhooks[*].url",
    }


_WEBHOOK_MESSAGES_PROP = {
    "type": "array",
    "items": {"type": "string", "enum": ["*", "computer state", "print job state"]},
    "minItems": 1,
    "description": "Events that trigger the webhook. Use '*' alone for all events.",
}


def _download_id_prop():
    return {
        "type": "string",
        "description": "PrintNode client download ID",
        "x-enum-from": "printnode.list_client_downloads",
        "x-enum-value-path": "$.downloads[*].id",
        "x-enum-label-path": "$.downloads[*].filename",
    }


_TAG_NAME_PROP = {
    "type": "string",
    "pattern": "^[A-Za-z0-9._-]{1,64}$",
    "description": "Tag name: up to 64 letters, digits, '.', '-' or '_'. Existing tags are in get_account.",
}

_CHILD_ONLY = " Needs a child account credential."


CAPABILITIES = [
    {
        "capability_id": "printnode.list_computers",
        "provider": "printnode",
        "description": "List computers (workstations running the PrintNode client) attached to the account",
        "parameter_schema": {
            "type": "object",
            "properties": {**_PAGE_PROPS, **_child_account_props()},
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "printnode.get_computer",
        "provider": "printnode",
        "description": "Get a single computer's details (hostname, client version, connection state)",
        "parameter_schema": {
            "type": "object",
            "properties": {"computer_id": _computer_id_prop()},
            "required": ["computer_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.delete_computer",
        "provider": "printnode",
        "description": "Remove a computer and its printers from the account. The client re-registers if it reconnects.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"computer_id": _computer_id_prop()},
            "required": ["computer_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.list_printers",
        "provider": "printnode",
        "description": "List printers across all computers, or filter by computer_id",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_PAGE_PROPS,
                "computer_id": _computer_id_prop(),
                **_child_account_props(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.get_printer",
        "provider": "printnode",
        "description": "Get a single printer's full details (capabilities, status, etc.)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "printer_id": _printer_id_prop(),
                **_child_account_props(),
            },
            "required": ["printer_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.list_print_jobs",
        "provider": "printnode",
        "description": "List print jobs (most recent first by default)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "printer_id": {
                    **_printer_id_prop(),
                    "description": "Only list jobs sent to this printer. Pick one from list_printers.",
                },
                "limit": _LIMIT_PROP,
                "dir": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort direction by job ID",
                },
                "after": {
                    "type": "string",
                    "description": "Pagination cursor. Return jobs with id greater than this value.",
                },
                **_child_account_props(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.list_print_job_states",
        "provider": "printnode",
        "description": "List the state history of print jobs (new, sent_to_client, done, error, expired)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "job_id": {
                    "type": "string",
                    "description": "Only show states for this job. ID from list_print_jobs or create_print_job.",
                },
                **_PAGE_PROPS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.get_print_job",
        "provider": "printnode",
        "description": "Get a single print job's details and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "job_id": {
                    "type": "string",
                    "description": "Print job ID from a prior list_print_jobs or create_print_job result.",
                },
                **_child_account_props(),
            },
            "required": ["job_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.create_print_job",
        "provider": "printnode",
        "description": "Submit a print job to a printer. Every job is metered and billed against the account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "printer_id": _printer_id_prop(),
                "title": {
                    "type": "string",
                    "description": "Job title shown in the queue",
                },
                "content_type": {
                    "type": "string",
                    "enum": ["pdf_uri", "pdf_base64", "raw_uri", "raw_base64"],
                    "description": "How `content` is encoded: URL to fetch or inline base64; PDF or raw printer language",
                },
                "content": {
                    "type": "string",
                    "description": "Job payload: URL or base64-encoded body matching content_type.",
                },
                "source": {
                    "type": "string",
                    "default": "clawband",
                    "description": "Free-text source label shown in the PrintNode dashboard",
                },
                "qty": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Number of copies",
                },
                "expire_after": {
                    "type": "integer",
                    "description": "Seconds the job remains valid in the queue before expiring",
                },
                "idempotency_key": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Key that stops a retried job printing twice within 24 hours. Generated if omitted.",
                },
                "content_authentication": {
                    "type": "object",
                    "description": "Login PrintNode uses to fetch a *_uri content URL that needs HTTP auth.",
                    "properties": {
                        "type": {
                            "type": "string",
                            "enum": ["BasicAuth", "DigestAuth"],
                            "description": "HTTP auth scheme the content URL expects.",
                        },
                        "user": {
                            "type": "string",
                            "description": "Username for the content URL.",
                        },
                        "password": {
                            "type": "string",
                            "description": "Password for the content URL. Not echoed back in the result.",
                        },
                    },
                    "required": ["type"],
                },
                "options": {
                    "type": "object",
                    "description": "Printer options such as paper, bin, duplex or copies. Valid values are in get_printer capabilities.",
                },
                **_child_account_props(),
            },
            "required": [
                "printer_id",
                "title",
                "content_type",
                "content",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.cancel_print_job",
        "provider": "printnode",
        "description": "Cancel a queued or in-progress print job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "job_id": {
                    "type": "string",
                    "description": "Print job ID from a prior list_print_jobs or create_print_job result.",
                },
                **_child_account_props(),
            },
            "required": ["job_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.cancel_printer_jobs",
        "provider": "printnode",
        "description": "Cancel every print job queued on one printer that has not yet reached the client",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"printer_id": _printer_id_prop()},
            "required": ["printer_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.list_scales",
        "provider": "printnode",
        "description": "List USB scales connected via the PrintNode client (weight readings)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_name": {
                    "type": "string",
                    "description": "Only list scales with this device name, as shown in list_scales. Needs computer_id.",
                },
                "computer_id": _computer_id_prop(),
                **_child_account_props(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.get_scale",
        "provider": "printnode",
        "description": "Get the latest reading from one scale. Not found if it sent no data in the last 45 seconds.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "computer_id": _computer_id_prop(),
                "device_name": {
                    "type": "string",
                    "description": "Scale device name, from the deviceName field in list_scales.",
                },
                "device_number": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Scale device number, from the deviceNum field in list_scales.",
                },
            },
            "required": ["computer_id", "device_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.list_webhooks",
        "provider": "printnode",
        "description": "List webhooks with their target URL, events and delivery counts. Secrets are not returned.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.create_webhook",
        "provider": "printnode",
        "description": "Create a webhook that posts computer or print job state events to a URL (max 5)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "HTTP(S) URL that receives the event posts.",
                },
                "secret": {
                    "type": "string",
                    "description": "Shared secret PrintNode sends with each post so the receiver can verify it.",
                },
                "messages": _WEBHOOK_MESSAGES_PROP,
            },
            "required": ["url", "secret", "messages"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.update_webhook",
        "provider": "printnode",
        "description": "Change a webhook's URL, secret or events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _webhook_id_prop(),
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "New HTTP(S) URL that receives the event posts.",
                },
                "secret": {
                    "type": "string",
                    "description": "New shared secret sent with each post.",
                },
                "messages": _WEBHOOK_MESSAGES_PROP,
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.delete_webhook",
        "provider": "printnode",
        "description": "Delete a webhook. Events already queued for it are still delivered.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"webhook_id": _webhook_id_prop()},
            "required": ["webhook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.get_latest_client_download",
        "provider": "printnode",
        "description": "Get the newest enabled PrintNode client installer for an operating system",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "os": {
                    "type": "string",
                    "enum": ["osx", "windows"],
                    "description": "Operating system the installer is for.",
                },
            },
            "required": ["os"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.list_client_downloads",
        "provider": "printnode",
        "description": "List PrintNode client versions available to the account, with enabled flags",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "download_id": {
                    "type": "string",
                    "description": "Only return this download. ID from a previous list_client_downloads result.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.set_client_download_enabled",
        "provider": "printnode",
        "description": "Enable or disable a PrintNode client version for the account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "download_id": _download_id_prop(),
                "enabled": {
                    "type": "boolean",
                    "description": "true to offer this client version, false to withdraw it.",
                },
            },
            "required": ["download_id", "enabled"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.get_account",
        "provider": "printnode",
        "description": "Get the authenticated account (whoami): credits, plan, and identity.",
        "parameter_schema": {
            "type": "object",
            "properties": _child_account_props(),
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.list_child_accounts",
        "provider": "printnode",
        "description": "List child accounts under a partner/parent account",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.list_controllable_accounts",
        "provider": "printnode",
        "description": "List the accounts this API key can act as (itself and any child accounts)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.create_child_account",
        "provider": "printnode",
        "description": "Create a child account under an Integrator account. API keys in the result are scrubbed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Login email for the new child account.",
                },
                "password": {
                    "type": "string",
                    "minLength": 8,
                    "description": "Login password for the new child account, at least 8 bytes.",
                },
                "creator_ref": {
                    "type": "string",
                    "description": "Your own unique reference for the account, such as a customer ID.",
                },
                "firstname": {
                    "type": "string",
                    "description": "Deprecated by PrintNode. Defaults to '-'.",
                },
                "lastname": {
                    "type": "string",
                    "description": "Deprecated by PrintNode. Defaults to '-'.",
                },
                "tags": {
                    "type": "object",
                    "additionalProperties": {"type": "string", "maxLength": 1024},
                    "description": "Tags to set on the new account, as name to value.",
                },
            },
            "required": ["email", "password"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.update_child_account",
        "provider": "printnode",
        "description": "Change a child account's email, password or reference."
        + _CHILD_ONLY,
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "New login email.",
                },
                "password": {
                    "type": "string",
                    "minLength": 8,
                    "description": "New login password, at least 8 bytes.",
                },
                "creator_ref": {
                    "type": "string",
                    "description": "New unique reference for the account, such as a customer ID.",
                },
                "firstname": {
                    "type": "string",
                    "description": "Deprecated by PrintNode.",
                },
                "lastname": {
                    "type": "string",
                    "description": "Deprecated by PrintNode.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.delete_child_account",
        "provider": "printnode",
        "description": "Permanently delete a child account." + _CHILD_ONLY,
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.get_child_account_state",
        "provider": "printnode",
        "description": "Get whether a child account is active or suspended."
        + _CHILD_ONLY,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.set_child_account_state",
        "provider": "printnode",
        "description": "Suspend or reactivate a child account." + _CHILD_ONLY,
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state": {
                    "type": "string",
                    "enum": ["active", "suspended"],
                    "description": "State to put the child account in.",
                },
            },
            "required": ["state"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.get_account_tag",
        "provider": "printnode",
        "description": "Get a tag's value. Tag names are listed under Tags in get_account.",
        "parameter_schema": {
            "type": "object",
            "properties": {"name": _TAG_NAME_PROP},
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.set_account_tag",
        "provider": "printnode",
        "description": "Create or overwrite a tag on the account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _TAG_NAME_PROP,
                "value": {
                    "type": "string",
                    "maxLength": 1024,
                    "description": "Tag value, at most 1024 bytes.",
                },
            },
            "required": ["name", "value"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.delete_account_tag",
        "provider": "printnode",
        "description": "Remove a tag and its value. Tag names are listed under Tags in get_account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"name": _TAG_NAME_PROP},
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "printnode.delete_api_key",
        "provider": "printnode",
        "description": "Revoke a child account's API key by its description."
        + _CHILD_ONLY,
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "maxLength": 16,
                    "description": "The key's description (its name), as set when the key was created.",
                },
            },
            "required": ["description"],
        },
        "required_scopes": [],
    },
]
