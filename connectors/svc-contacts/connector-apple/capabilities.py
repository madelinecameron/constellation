"""Apple Contacts (iCloud CardDAV) capability declarations."""

_READ_SCOPE = "contacts_read"
_WRITE_SCOPE = "contacts_write"

_SCOPE_OPTIONS = [
    {
        "scope": _READ_SCOPE,
        "label": "Read your iCloud contacts",
        "capabilities": [
            "apple_contacts.list_addressbooks",
            "apple_contacts.list_contacts",
            "apple_contacts.get_contact",
            "apple_contacts.search_contacts",
            "apple_contacts.sync_contacts",
            "apple_contacts.multiget_contacts",
            "apple_contacts.get_principal",
            "apple_contacts.get_addressbook",
            "apple_contacts.get_me_card",
            "apple_contacts.get_contact_photo",
            "apple_contacts.list_groups",
            "apple_contacts.get_group",
        ],
        "default": True,
    },
    {
        "scope": _WRITE_SCOPE,
        "label": "Create, modify, and delete iCloud contacts",
        "capabilities": [
            "apple_contacts.create_contact",
            "apple_contacts.update_contact",
            "apple_contacts.delete_contact",
            "apple_contacts.set_contact_photo",
            "apple_contacts.remove_contact_photo",
            "apple_contacts.create_group",
            "apple_contacts.update_group",
            "apple_contacts.delete_group",
            "apple_contacts.modify_group_members",
        ],
        "default": False,
    },
]

_URL = {"type": "string", "description": "Absolute CardDAV resource URL"}

_ADDRESSBOOK_URL = {
    "type": "string",
    "description": "Absolute CardDAV addressbook URL",
    "x-enum-from": "apple_contacts.list_addressbooks",
}

_CONTACT_URL = {
    "type": "string",
    "description": "Absolute CardDAV contact (vCard) URL",
    "x-enum-from": "apple_contacts.list_contacts",
}

_GROUP_URL = {
    "type": "string",
    "description": "Group vCard URL from list_groups.",
    "x-enum-from": "apple_contacts.list_groups",
}

_ETAG = {
    "type": "string",
    "description": "ETag from a prior read; the write fails if the card changed since.",
}

_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 1000,
}

_SEARCH_PROP_ENUM = [
    "FN",
    "EMAIL",
    "TEL",
    "N",
    "ORG",
    "NICKNAME",
    "TITLE",
    "NOTE",
    "ADR",
    "URL",
    "UID",
]

_MATCH_TYPE_ENUM = ["equals", "contains", "starts-with", "ends-with"]

_MEMBER_UIDS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Contact UIDs from list_contacts.",
}

_CONFIRM = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be true to dispatch a destructive capability.",
}

_EMAIL = {
    "anyOf": [
        {"type": "string"},
        {
            "type": "object",
            "properties": {
                "address": {"type": "string"},
                "type": {"type": "string", "description": "e.g. home, work, other"},
            },
            "required": ["address"],
        },
    ],
}
_PHONE = {
    "anyOf": [
        {"type": "string"},
        {
            "type": "object",
            "properties": {
                "number": {"type": "string"},
                "type": {"type": "string", "description": "e.g. cell, home, work"},
            },
            "required": ["number"],
        },
    ],
}
_ADDRESS = {
    "type": "object",
    "properties": {
        "type": {"type": "string"},
        "street": {"type": "string"},
        "city": {"type": "string"},
        "region": {"type": "string"},
        "state": {"type": "string"},
        "postal_code": {"type": "string"},
        "country": {"type": "string"},
    },
}

_CONTACT_FIELDS = {
    "full_name": {"type": "string"},
    "given_name": {"type": "string"},
    "family_name": {"type": "string"},
    "middle_name": {"type": "string"},
    "emails": {"type": "array", "items": _EMAIL},
    "phones": {"type": "array", "items": _PHONE},
    "addresses": {"type": "array", "items": _ADDRESS},
    "organization": {"type": "string"},
    "title": {"type": "string"},
    "note": {"type": "string"},
    "department": {
        "type": "string",
        "description": "Department within the organization.",
    },
    "nickname": {"type": "string", "description": "Nickname shown on the card."},
    "birthday": {
        "type": "string",
        "description": "Birthday as YYYY-MM-DD, or --MM-DD when the year is unknown.",
    },
    "urls": {
        "type": "array",
        "description": "Web addresses for the contact.",
        "items": {
            "anyOf": [
                {"type": "string"},
                {
                    "type": "object",
                    "properties": {
                        "url": {"type": "string"},
                        "type": {"type": "string", "description": "e.g. home, work"},
                    },
                    "required": ["url"],
                },
            ],
        },
    },
}


CAPABILITIES = [
    {
        "capability_id": "apple_contacts.list_addressbooks",
        "provider": "apple_contacts",
        "description": "Discover and list iCloud address books for the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addressbook_home_set": {
                    "type": "string",
                    "description": "Pre-resolved addressbook-home-set URL. Skips discovery when present.",
                },
            },
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.list_contacts",
        "provider": "apple_contacts",
        "description": "List contacts in an address book (REPORT addressbook-query)",
        "parameter_schema": {
            "type": "object",
            "properties": {"addressbook_url": _URL},
            "required": ["addressbook_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.get_contact",
        "provider": "apple_contacts",
        "description": "Fetch a single contact (vCard 3.0) by URL",
        "parameter_schema": {
            "type": "object",
            "properties": {"contact_url": _URL},
            "required": ["contact_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.create_contact",
        "provider": "apple_contacts",
        "description": "Create a new contact via PUT of a vCard 3.0 body",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addressbook_url": _ADDRESSBOOK_URL,
                "uid": {
                    "type": "string",
                    "description": "Override UID; auto-generated if omitted",
                },
                **_CONTACT_FIELDS,
            },
            "required": ["addressbook_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.update_contact",
        "provider": "apple_contacts",
        "description": "Update a contact by fetching, mutating, and PUT-ing back with If-Match",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_url": _CONTACT_URL,
                "etag": {"type": "string"},
                **_CONTACT_FIELDS,
            },
            "required": ["contact_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.delete_contact",
        "provider": "apple_contacts",
        "description": "Delete a contact via DELETE (optionally If-Match an etag)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_url": _CONTACT_URL,
                "etag": {"type": "string"},
            },
            "required": ["contact_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.search_contacts",
        "provider": "apple_contacts",
        "description": "Search contacts via addressbook-query prop-filter (FN/EMAIL/TEL)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addressbook_url": _ADDRESSBOOK_URL,
                "query": {
                    "type": "string",
                    "description": "Text to look for in the prop field. Optional when filters is set.",
                },
                "prop": {
                    "type": "string",
                    "enum": ["FN", "EMAIL", "TEL", "N", "ORG"],
                    "default": "FN",
                },
                "match_type": {
                    "type": "string",
                    "enum": ["equals", "contains", "starts-with", "ends-with"],
                    "default": "contains",
                },
                "filters": {
                    "type": "array",
                    "description": "Extra field matches, combined using test. Use instead of or with query.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "prop": {
                                "type": "string",
                                "enum": _SEARCH_PROP_ENUM,
                                "default": "FN",
                                "description": "vCard field to match, such as FN for name or EMAIL.",
                            },
                            "query": {
                                "type": "string",
                                "description": "Text to look for in that field.",
                            },
                            "match_type": {
                                "type": "string",
                                "enum": _MATCH_TYPE_ENUM,
                                "default": "contains",
                                "description": "How the text must match the field value.",
                            },
                            "negate": {
                                "type": "boolean",
                                "default": False,
                                "description": "Match cards where the field does NOT match the text.",
                            },
                        },
                        "required": ["query"],
                    },
                },
                "test": {
                    "type": "string",
                    "enum": ["anyof", "allof"],
                    "default": "anyof",
                    "description": "anyof returns cards matching any filter; allof needs all of them.",
                },
                "limit": {
                    **_LIMIT,
                    "description": "Most cards to return; truncated is true when more matched.",
                },
            },
            "required": ["addressbook_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.multiget_contacts",
        "provider": "apple_contacts",
        "description": "Batch-fetch contacts by URL list via REPORT addressbook-multiget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addressbook_url": _ADDRESSBOOK_URL,
                "contact_urls": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
            },
            "required": ["addressbook_url", "contact_urls"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.sync_contacts",
        "provider": "apple_contacts",
        "description": "Incremental sync via REPORT sync-collection",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addressbook_url": _ADDRESSBOOK_URL,
                "sync_token": {
                    "type": "string",
                    "description": "Token from a previous sync_contacts call. Omit for an initial sync.",
                },
                "limit": {
                    **_LIMIT,
                    "description": "Most changes per call; when truncated, call again with the new sync_token.",
                },
                "include_vcards": {
                    "type": "boolean",
                    "default": False,
                    "description": "Return each changed card's vCard data, not only its URL and ETag.",
                },
            },
            "required": ["addressbook_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.get_principal",
        "provider": "apple_contacts",
        "description": "Show the signed-in iCloud account's CardDAV principal and address book home",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.get_addressbook",
        "provider": "apple_contacts",
        "description": "Fetch address book details: name, ctag, sync token, size limits, privileges",
        "parameter_schema": {
            "type": "object",
            "properties": {"addressbook_url": _ADDRESSBOOK_URL},
            "required": ["addressbook_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.get_me_card",
        "provider": "apple_contacts",
        "description": "Find the contact card marked as the account owner's own card (me card)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addressbook_home_set": {
                    "type": "string",
                    "description": "Address book home URL from get_principal. Skips discovery when set.",
                },
            },
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.get_contact_photo",
        "provider": "apple_contacts",
        "description": "Fetch a contact's photo as base64 bytes from its vCard",
        "parameter_schema": {
            "type": "object",
            "properties": {"contact_url": _CONTACT_URL},
            "required": ["contact_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.set_contact_photo",
        "provider": "apple_contacts",
        "description": "Set or replace a contact's photo (embedded in the vCard, max 1 MiB)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_url": _CONTACT_URL,
                "photo_bytes_base64": {
                    "type": "string",
                    "description": "Image file contents, base64 encoded.",
                },
                "content_type": {
                    "type": "string",
                    "enum": ["image/jpeg", "image/png", "image/gif"],
                    "default": "image/jpeg",
                    "description": "Image format of photo_bytes_base64.",
                },
                "etag": _ETAG,
            },
            "required": ["contact_url", "photo_bytes_base64"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.remove_contact_photo",
        "provider": "apple_contacts",
        "description": "Drop the PHOTO line from a contact's vCard; no write when it has no photo",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"contact_url": _CONTACT_URL, "etag": _ETAG},
            "required": ["contact_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.list_groups",
        "provider": "apple_contacts",
        "description": "List contact groups in an address book with their member UIDs",
        "parameter_schema": {
            "type": "object",
            "properties": {"addressbook_url": _ADDRESSBOOK_URL},
            "required": ["addressbook_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.get_group",
        "provider": "apple_contacts",
        "description": "Fetch a single contact group and its member UIDs",
        "parameter_schema": {
            "type": "object",
            "properties": {"group_url": _GROUP_URL},
            "required": ["group_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.create_group",
        "provider": "apple_contacts",
        "description": "Create a contact group, optionally with initial members",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "addressbook_url": _ADDRESSBOOK_URL,
                "name": {"type": "string", "description": "Group name to show."},
                "member_uids": _MEMBER_UIDS,
                "uid": {
                    "type": "string",
                    "description": "Group UID to use; derived from the name when omitted.",
                },
            },
            "required": ["addressbook_url", "name"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.update_group",
        "provider": "apple_contacts",
        "description": "Change a group's display name; its URL, UID and members stay the same",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_url": _GROUP_URL,
                "name": {"type": "string", "description": "New group name."},
                "etag": _ETAG,
            },
            "required": ["group_url", "name"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.delete_group",
        "provider": "apple_contacts",
        "description": "Delete a contact group; its member contacts are kept",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"group_url": _GROUP_URL, "etag": _ETAG},
            "required": ["group_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_contacts.modify_group_members",
        "provider": "apple_contacts",
        "description": "Add and remove member UIDs on a group card; no write when nothing changes",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_url": _GROUP_URL,
                "add_member_uids": {
                    **_MEMBER_UIDS,
                    "description": "Contact UIDs from list_contacts to add.",
                },
                "remove_member_uids": {
                    **_MEMBER_UIDS,
                    "description": "Member UIDs from get_group to remove.",
                },
                "etag": _ETAG,
            },
            "required": ["group_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
]

from annotations import ANNOTATIONS
from clawband_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
