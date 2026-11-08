"""Google Contacts capability declarations."""

from clawband_connector.google import (
    SCOPE_CONTACTS,
    SCOPE_CONTACTS_READONLY,
    SCOPE_PROFILE,
)

SCOPE_CONTACTS_OTHER_RO = "https://www.googleapis.com/auth/contacts.other.readonly"
SCOPE_DIRECTORY_RO = "https://www.googleapis.com/auth/directory.readonly"
SCOPE_USER_EMAILS_RO = "https://www.googleapis.com/auth/user.emails.read"
SCOPE_USER_PHONES_RO = "https://www.googleapis.com/auth/user.phonenumbers.read"
SCOPE_USER_ADDRESSES_RO = "https://www.googleapis.com/auth/user.addresses.read"
SCOPE_USER_BIRTHDAY_RO = "https://www.googleapis.com/auth/user.birthday.read"
SCOPE_USER_ORGANIZATION_RO = "https://www.googleapis.com/auth/user.organization.read"

_READ = [SCOPE_CONTACTS_READONLY]
_RW = [SCOPE_CONTACTS]
_OTHER_RO = [SCOPE_CONTACTS_OTHER_RO]
_DIRECTORY = [SCOPE_DIRECTORY_RO]
_PROFILE = [SCOPE_PROFILE]

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_CONTACTS_READONLY,
        "label": "Read your Google contacts",
        "capabilities": [
            "google_contacts.list_contacts",
            "google_contacts.get_contact",
            "google_contacts.list_groups",
            "google_contacts.get_group",
            "google_contacts.search_contacts",
            "google_contacts.batch_get_contacts",
            "google_contacts.batch_get_groups",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CONTACTS,
        "label": "Create, update, and delete Google contacts",
        "capabilities": [
            "google_contacts.create_contact",
            "google_contacts.update_contact",
            "google_contacts.delete_contact",
            "google_contacts.create_group",
            "google_contacts.update_group",
            "google_contacts.delete_group",
            "google_contacts.modify_group_members",
            "google_contacts.batch_create_contacts",
            "google_contacts.batch_update_contacts",
            "google_contacts.batch_delete_contacts",
            "google_contacts.update_contact_photo",
            "google_contacts.delete_contact_photo",
            "google_contacts.copy_other_contact",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CONTACTS_OTHER_RO,
        "label": "Read Google 'Other contacts' (auto-derived from Gmail)",
        "capabilities": [
            "google_contacts.list_other_contacts",
            "google_contacts.search_other_contacts",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_DIRECTORY_RO,
        "label": "Read your organization's Google Workspace directory",
        "capabilities": [
            "google_contacts.list_directory_people",
            "google_contacts.search_directory_people",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PROFILE,
        "label": "Read your own Google profile",
        "capabilities": ["google_contacts.get_me"],
        "default": False,
    },
    {
        "scope": SCOPE_USER_EMAILS_RO,
        "label": "Read your own email addresses",
        "capabilities": ["google_contacts.get_me"],
        "default": False,
    },
    {
        "scope": SCOPE_USER_PHONES_RO,
        "label": "Read your own phone numbers",
        "capabilities": ["google_contacts.get_me"],
        "default": False,
    },
    {
        "scope": SCOPE_USER_ADDRESSES_RO,
        "label": "Read your own street addresses",
        "capabilities": ["google_contacts.get_me"],
        "default": False,
    },
    {
        "scope": SCOPE_USER_BIRTHDAY_RO,
        "label": "Read your own birthday",
        "capabilities": ["google_contacts.get_me"],
        "default": False,
    },
    {
        "scope": SCOPE_USER_ORGANIZATION_RO,
        "label": "Read your own work and education history",
        "capabilities": ["google_contacts.get_me"],
        "default": False,
    },
]

_CONFIRM = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be true to dispatch a destructive capability.",
}

_RESOURCE_NAME_CONTACT = {
    "type": "string",
    "description": "e.g. people/c1234...",
    "x-enum-from": "google_contacts.list_contacts",
}

_RESOURCE_NAME_GROUP = {
    "type": "string",
    "description": "e.g. contactGroups/abc",
    "x-enum-from": "google_contacts.list_groups",
}

_RESOURCE_NAME_OTHER_CONTACT = {
    "type": "string",
    "description": "Other contact resource name from list_other_contacts, e.g. otherContacts/c123.",
    "x-enum-from": "google_contacts.list_other_contacts",
}

_PERSON_FIELDS = {
    "type": "string",
    "description": "Comma-separated person fields to return, e.g. names,emailAddresses.",
}

_DIRECTORY_SOURCES = {
    "type": "array",
    "description": "Directory sources to read. Defaults to both domain contacts and profiles.",
    "items": {
        "type": "string",
        "enum": [
            "DIRECTORY_SOURCE_TYPE_DOMAIN_CONTACT",
            "DIRECTORY_SOURCE_TYPE_DOMAIN_PROFILE",
        ],
    },
}

_MERGE_CONTACTS = {
    "type": "boolean",
    "description": "Merge in the user's own contact data for matching directory people.",
}

_PERSON_FIELDS_PROPS = {
    "given_name": {"type": "string"},
    "family_name": {"type": "string"},
    "middle_name": {"type": "string"},
    "display_name": {"type": "string"},
    "emails": {
        "type": "array",
        "items": {
            "anyOf": [
                {"type": "string"},
                {
                    "type": "object",
                    "properties": {
                        "address": {"type": "string"},
                        "type": {
                            "type": "string",
                            "description": "e.g. home, work, other",
                        },
                    },
                    "required": ["address"],
                },
            ],
        },
    },
    "phones": {
        "type": "array",
        "items": {
            "anyOf": [
                {"type": "string"},
                {
                    "type": "object",
                    "properties": {
                        "number": {"type": "string"},
                        "type": {"type": "string"},
                    },
                    "required": ["number"],
                },
            ],
        },
    },
    "addresses": {
        "type": "array",
        "items": {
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
        },
    },
    "organizations": {
        "type": "array",
        "items": {
            "anyOf": [
                {"type": "string"},
                {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "title": {"type": "string"},
                        "department": {"type": "string"},
                    },
                },
            ],
        },
    },
    "biography": {"type": "string"},
}


CAPABILITIES = [
    {
        "capability_id": "google_contacts.list_contacts",
        "provider": "google_contacts",
        "description": "List the user's Google contacts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "page_token": {"type": "string"},
                "sync_token": {"type": "string"},
                "request_sync_token": {"type": "boolean", "default": True},
                "person_fields": {"type": "string"},
                "sort_order": {
                    "type": "string",
                    "enum": [
                        "FIRST_NAME_ASCENDING",
                        "LAST_NAME_ASCENDING",
                        "LAST_MODIFIED_ASCENDING",
                        "LAST_MODIFIED_DESCENDING",
                    ],
                },
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.get_contact",
        "provider": "google_contacts",
        "description": "Fetch a single contact by resourceName",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_CONTACT,
                "person_fields": {"type": "string"},
            },
            "required": ["resource_name"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.list_groups",
        "provider": "google_contacts",
        "description": "List the user's contact groups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "page_token": {"type": "string"},
                "sync_token": {
                    "type": "string",
                    "description": "next_sync_token from a previous list_groups call, for changes only.",
                },
                "group_fields": {
                    "type": "string",
                    "description": "Comma-separated group fields, e.g. name,memberCount,clientData.",
                },
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.search_contacts",
        "provider": "google_contacts",
        "description": "Search contacts by query string",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "person_fields": {"type": "string"},
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 30,
                    "default": 30,
                },
            },
            "required": ["query"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.create_contact",
        "provider": "google_contacts",
        "description": "Create a new contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _PERSON_FIELDS_PROPS,
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.update_contact",
        "provider": "google_contacts",
        "description": "Update fields on a contact (etag required from latest read)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_PERSON_FIELDS_PROPS,
                "resource_name": _RESOURCE_NAME_CONTACT,
                "etag": {"type": "string"},
                "update_person_fields": {
                    "type": "string",
                    "description": "Comma-separated list (auto-derived from supplied fields if omitted)",
                },
            },
            "required": ["resource_name", "etag"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.delete_contact",
        "provider": "google_contacts",
        "description": "Delete a contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_CONTACT,
            },
            "required": ["resource_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.batch_get_contacts",
        "provider": "google_contacts",
        "description": "Fetch up to 200 contacts by resource name in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 200,
                },
                "person_fields": {"type": "string"},
            },
            "required": ["resource_names"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.get_group",
        "provider": "google_contacts",
        "description": "Fetch a single contact group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_GROUP,
                "max_members": {"type": "integer", "minimum": 0},
                "group_fields": {
                    "type": "string",
                    "description": "Comma-separated group fields, e.g. name,memberCount,clientData.",
                },
            },
            "required": ["resource_name"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.create_group",
        "provider": "google_contacts",
        "description": "Create a contact group (label)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "client_data": {"type": "array"},
            },
            "required": ["name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.update_group",
        "provider": "google_contacts",
        "description": "Rename a contact group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_GROUP,
                "name": {"type": "string"},
                "client_data": {"type": "array"},
            },
            "required": ["resource_name", "name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.delete_group",
        "provider": "google_contacts",
        "description": "Delete a contact group (user-defined only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_GROUP,
                "delete_contacts": {"type": "boolean", "default": False},
            },
            "required": ["resource_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.modify_group_members",
        "provider": "google_contacts",
        "description": "Add or remove contacts from a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_GROUP,
                "resource_names_to_add": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 1000,
                },
                "resource_names_to_remove": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 500,
                },
            },
            "required": ["resource_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.list_other_contacts",
        "provider": "google_contacts",
        "description": "Enumerate 'Other contacts' (auto-derived from Gmail interactions)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "page_token": {"type": "string"},
                "read_mask": {"type": "string"},
                "sync_token": {"type": "string"},
                "request_sync_token": {"type": "boolean"},
            },
        },
        "required_scopes": _OTHER_RO,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.search_other_contacts",
        "provider": "google_contacts",
        "description": "Search 'Other contacts' by name, email, or phone prefix",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Prefix to match against names, emails, and phone numbers.",
                },
                "read_mask": {
                    "type": "string",
                    "description": "Comma-separated fields to return. Only names, emailAddresses, phoneNumbers, metadata.",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 30,
                    "default": 30,
                    "description": "Maximum results to return, up to 30.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": _OTHER_RO,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.copy_other_contact",
        "provider": "google_contacts",
        "description": "Copy an 'Other contact' into the user's My Contacts group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_OTHER_CONTACT,
                "copy_mask": {
                    "type": "string",
                    "description": "Fields to copy: any of names, emailAddresses, phoneNumbers. Defaults to all three.",
                },
                "read_mask": {
                    "type": "string",
                    "description": "Comma-separated fields to return on the new contact.",
                },
            },
            "required": ["resource_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.get_me",
        "provider": "google_contacts",
        "description": "Fetch the signed-in user's own Google profile",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "person_fields": {
                    "type": "string",
                    "description": "Comma-separated fields. Defaults to names,photos,metadata.",
                },
            },
        },
        "required_scopes": _PROFILE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.list_directory_people",
        "provider": "google_contacts",
        "description": "List people in the user's Google Workspace directory",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "read_mask": {
                    "type": "string",
                    "description": "Comma-separated person fields to return, e.g. names,emailAddresses.",
                },
                "sources": _DIRECTORY_SOURCES,
                "merge_contacts": _MERGE_CONTACTS,
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum people per page, up to 1000.",
                },
                "page_token": {
                    "type": "string",
                    "description": "next_page_token from the previous call.",
                },
                "sync_token": {
                    "type": "string",
                    "description": "next_sync_token from a previous full listing, for changes only.",
                },
                "request_sync_token": {
                    "type": "boolean",
                    "description": "Return a next_sync_token on the last page for later delta syncs.",
                },
            },
        },
        "required_scopes": _DIRECTORY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.search_directory_people",
        "provider": "google_contacts",
        "description": "Prefix search of Workspace domain profiles and contacts (Workspace accounts only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Prefix to match against directory names, emails, and phones.",
                },
                "read_mask": {
                    "type": "string",
                    "description": "Comma-separated person fields to return, e.g. names,emailAddresses.",
                },
                "sources": _DIRECTORY_SOURCES,
                "merge_contacts": _MERGE_CONTACTS,
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                    "description": "Maximum people per page, up to 500.",
                },
                "page_token": {
                    "type": "string",
                    "description": "next_page_token from the previous call with the same query.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": _DIRECTORY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.batch_create_contacts",
        "provider": "google_contacts",
        "description": "Create up to 200 contacts in one call",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contacts": {
                    "type": "array",
                    "description": "Contacts to create, each with the same fields as create_contact.",
                    "items": {"type": "object", "properties": _PERSON_FIELDS_PROPS},
                    "minItems": 1,
                    "maxItems": 200,
                },
                "read_mask": {
                    "type": "string",
                    "description": "Comma-separated person fields to return for each created contact.",
                },
            },
            "required": ["contacts"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.batch_update_contacts",
        "provider": "google_contacts",
        "description": "Update up to 200 contacts in one call (etag required per contact)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contacts": {
                    "type": "array",
                    "description": "Contacts to update, each with resource_name, etag, and new field values.",
                    "items": {
                        "type": "object",
                        "properties": {
                            **_PERSON_FIELDS_PROPS,
                            "resource_name": _RESOURCE_NAME_CONTACT,
                            "etag": {
                                "type": "string",
                                "description": "etag from the latest read of this contact.",
                            },
                        },
                        "required": ["resource_name", "etag"],
                    },
                    "minItems": 1,
                    "maxItems": 200,
                },
                "update_person_fields": {
                    "type": "string",
                    "description": "Comma-separated fields to overwrite. Derived from supplied fields if omitted.",
                },
                "read_mask": {
                    "type": "string",
                    "description": "Comma-separated person fields to return for each updated contact.",
                },
            },
            "required": ["contacts"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.batch_delete_contacts",
        "provider": "google_contacts",
        "description": "Delete up to 500 contacts in one call",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_names": {
                    "type": "array",
                    "description": "Contact resource names from list_contacts, e.g. people/c123.",
                    "items": _RESOURCE_NAME_CONTACT,
                    "minItems": 1,
                    "maxItems": 500,
                },
            },
            "required": ["resource_names"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.update_contact_photo",
        "provider": "google_contacts",
        "description": "Set or replace a contact's photo",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_CONTACT,
                "photo_bytes_base64": {
                    "type": "string",
                    "description": "JPEG or PNG image bytes, base64 encoded.",
                },
                "person_fields": _PERSON_FIELDS,
            },
            "required": ["resource_name", "photo_bytes_base64"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.delete_contact_photo",
        "provider": "google_contacts",
        "description": "Clear a contact's photo and return the updated contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _RESOURCE_NAME_CONTACT,
                "person_fields": _PERSON_FIELDS,
            },
            "required": ["resource_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_contacts.batch_get_groups",
        "provider": "google_contacts",
        "description": "Fetch up to 200 contact groups by resource name in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_names": {
                    "type": "array",
                    "description": "Group resource names from list_groups, e.g. contactGroups/abc.",
                    "items": _RESOURCE_NAME_GROUP,
                    "minItems": 1,
                    "maxItems": 200,
                },
                "max_members": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Maximum member resource names to return per group.",
                },
                "group_fields": {
                    "type": "string",
                    "description": "Comma-separated group fields, e.g. name,memberCount,clientData.",
                },
            },
            "required": ["resource_names"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
]
