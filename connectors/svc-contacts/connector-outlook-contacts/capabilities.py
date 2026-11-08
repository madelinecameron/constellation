"""Outlook Contacts capability declarations for the ConnectorService contract."""

SCOPE_CONTACTS_READ = "https://graph.microsoft.com/Contacts.Read"
SCOPE_CONTACTS_READWRITE = "https://graph.microsoft.com/Contacts.ReadWrite"
SCOPE_OFFLINE = "offline_access"
SCOPE_MAILBOX_SETTINGS_READ = "https://graph.microsoft.com/MailboxSettings.Read"
SCOPE_MAILBOX_SETTINGS_READWRITE = (
    "https://graph.microsoft.com/MailboxSettings.ReadWrite"
)
SCOPE_USER_READ = "https://graph.microsoft.com/User.Read"

_READ = [SCOPE_CONTACTS_READ, SCOPE_OFFLINE]
_RW = [SCOPE_CONTACTS_READWRITE, SCOPE_OFFLINE]
_CATEGORIES_READ = [SCOPE_MAILBOX_SETTINGS_READ, SCOPE_OFFLINE]
_CATEGORIES_RW = [SCOPE_MAILBOX_SETTINGS_READWRITE, SCOPE_OFFLINE]
_PROFILE = [SCOPE_USER_READ, SCOPE_OFFLINE]

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_CONTACTS_READ,
        "label": "Read your Outlook contacts",
        "capabilities": [
            "outlook_contacts.list_contacts",
            "outlook_contacts.get_contact",
            "outlook_contacts.list_folders",
            "outlook_contacts.delta_contacts",
            "outlook_contacts.get_contact_photo",
            "outlook_contacts.get_contact_photo_metadata",
            "outlook_contacts.get_folder",
            "outlook_contacts.list_child_folders",
            "outlook_contacts.delta_folders",
            "outlook_contacts.list_contact_extensions",
            "outlook_contacts.get_contact_extension",
            "outlook_contacts.get_contact_extended_property",
            "outlook_contacts.get_folder_extended_property",
            "outlook_contacts.create_subscription",
            "outlook_contacts.list_subscriptions",
            "outlook_contacts.get_subscription",
            "outlook_contacts.renew_subscription",
            "outlook_contacts.delete_subscription",
            "outlook_contacts.reauthorize_subscription",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CONTACTS_READWRITE,
        "label": "Create, edit, and delete Outlook contacts",
        "capabilities": [
            "outlook_contacts.create_contact",
            "outlook_contacts.update_contact",
            "outlook_contacts.delete_contact",
            "outlook_contacts.set_contact_photo",
            "outlook_contacts.permanent_delete_contact",
            "outlook_contacts.create_folder",
            "outlook_contacts.update_folder",
            "outlook_contacts.delete_folder",
            "outlook_contacts.permanent_delete_folder",
            "outlook_contacts.create_contact_extension",
            "outlook_contacts.update_contact_extension",
            "outlook_contacts.delete_contact_extension",
            "outlook_contacts.set_contact_extended_property",
            "outlook_contacts.set_folder_extended_property",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAILBOX_SETTINGS_READ,
        "label": "Read your Outlook category list",
        "capabilities": [
            "outlook_contacts.list_categories",
            "outlook_contacts.get_category",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAILBOX_SETTINGS_READWRITE,
        "label": "Create, recolor, and delete Outlook categories",
        "capabilities": [
            "outlook_contacts.create_category",
            "outlook_contacts.update_category",
            "outlook_contacts.delete_category",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USER_READ,
        "label": "Read your basic profile",
        "capabilities": [
            "outlook_contacts.get_me",
        ],
        "default": False,
    },
]

_CONTACT_ID = {
    "type": "string",
    "x-enum-from": "outlook_contacts.list_contacts",
}

_FOLDER_ID = {
    "type": "string",
    "x-enum-from": "outlook_contacts.list_folders",
}

_CONFIRM = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be true to dispatch a destructive capability.",
}

_ADDRESS_SCHEMA = {
    "type": "object",
    "properties": {
        "street": {"type": "string", "description": "Street address lines."},
        "city": {"type": "string", "description": "City or locality."},
        "state": {"type": "string", "description": "State, province or region."},
        "postal_code": {"type": "string", "description": "Postal or ZIP code."},
        "country": {"type": "string", "description": "Country or region name."},
    },
}

_EMAIL_OBJECT = {
    "type": "object",
    "properties": {
        "address": {"type": "string", "description": "Email address."},
        "name": {
            "type": "string",
            "description": "Display name shown with the address.",
        },
    },
    "required": ["address"],
}


def _email_slot(description: str) -> dict:
    return {"anyOf": [{"type": "string"}, _EMAIL_OBJECT], "description": description}


_CONTACT_FIELDS = {
    "display_name": {"type": "string", "description": "Name shown for the contact."},
    "given_name": {"type": "string", "description": "The contact's first name."},
    "surname": {"type": "string", "description": "The contact's last name."},
    "middle_name": {"type": "string", "description": "The contact's middle name."},
    "nickname": {"type": "string", "description": "The contact's nickname."},
    "company_name": {"type": "string", "description": "Company the contact works for."},
    "job_title": {"type": "string", "description": "The contact's job title."},
    "emails": {
        "type": "array",
        "items": {"anyOf": [{"type": "string"}, _EMAIL_OBJECT]},
        "description": "Email addresses, as plain strings or {address, name} objects.",
    },
    "primary_email": _email_slot("Primary email slot, as a string or {address, name}."),
    "secondary_email": _email_slot(
        "Secondary email slot, as a string or {address, name}."
    ),
    "tertiary_email": _email_slot(
        "Tertiary email slot, as a string or {address, name}."
    ),
    "business_phones": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Business phone numbers.",
    },
    "mobile_phone": {"type": "string", "description": "Mobile phone number."},
    "home_phones": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Home phone numbers.",
    },
    "home_address": {**_ADDRESS_SCHEMA, "description": "Home address."},
    "business_address": {**_ADDRESS_SCHEMA, "description": "Business address."},
    "other_address": {**_ADDRESS_SCHEMA, "description": "Other address."},
    "birthday": {"type": "string", "description": "ISO 8601 date or datetime"},
    "personal_notes": {
        "type": "string",
        "description": "Free-form notes about the contact.",
    },
    "categories": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Category names to tag the contact with, from list_categories.",
    },
    "title": {"type": "string", "description": "Courtesy title such as Dr. or Ms."},
    "generation": {"type": "string", "description": "Name suffix such as Jr. or III."},
    "initials": {"type": "string", "description": "The contact's initials."},
    "yomi_given_name": {
        "type": "string",
        "description": "Phonetic Japanese given name.",
    },
    "yomi_surname": {"type": "string", "description": "Phonetic Japanese surname."},
    "yomi_company_name": {
        "type": "string",
        "description": "Phonetic Japanese company name.",
    },
    "department": {"type": "string", "description": "Department the contact works in."},
    "office_location": {
        "type": "string",
        "description": "Office location of the contact.",
    },
    "profession": {"type": "string", "description": "The contact's profession."},
    "manager": {"type": "string", "description": "Name of the contact's manager."},
    "assistant_name": {
        "type": "string",
        "description": "Name of the contact's assistant.",
    },
    "spouse_name": {
        "type": "string",
        "description": "Name of the contact's spouse or partner.",
    },
    "children": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Names of the contact's children.",
    },
    "im_addresses": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Instant messaging addresses for the contact.",
    },
    "business_home_page": {
        "type": "string",
        "description": "URL of the contact's business web page.",
    },
    "file_as": {"type": "string", "description": "Name the contact is filed under."},
}

_EXTENSION_NAME = {
    "type": "string",
    "x-enum-from": "outlook_contacts.list_contact_extensions",
    "description": "Extension name such as Com.Contoso.Referral, from list_contact_extensions.",
}

_EXTENSION_DATA = {
    "type": "object",
    "additionalProperties": {
        "anyOf": [
            {"type": "string"},
            {"type": "number"},
            {"type": "boolean"},
            {"type": "array", "items": {"type": ["string", "number", "boolean"]}},
        ]
    },
    "description": "Custom key/value pairs to store. Values are strings, numbers, booleans or lists.",
}

_PROPERTY_ID = {
    "type": "string",
    "description": "MAPI property ID, e.g. String {GUID} Name MyProp, from your app's property set.",
}

_MULTI_VALUE = {
    "type": "boolean",
    "default": False,
    "description": "True to read a multi-value property instead of a single-value one.",
}

_XPROP_VALUE = {
    "type": "string",
    "description": "Value for a single-value property. Set exactly one of value or values.",
}

_XPROP_VALUES = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Values for a multi-value property. Set exactly one of value or values.",
}


def _contact_ref(description: str) -> dict:
    return {**_CONTACT_ID, "description": description}


def _folder_ref(description: str) -> dict:
    return {**_FOLDER_ID, "description": description}


_CATEGORY_ID = {
    "type": "string",
    "x-enum-from": "outlook_contacts.list_categories",
    "description": "Category to use, from list_categories.",
}

_CATEGORY_COLOR = {
    "type": "string",
    "enum": ["none"] + [f"preset{i}" for i in range(25)],
    "description": "Outlook color preset, preset0 to preset24, or none.",
}

_SUBSCRIPTION_ID = {
    "type": "string",
    "x-enum-from": "outlook_contacts.list_subscriptions",
    "description": "Subscription to use, from list_subscriptions or create_subscription.",
}

_EXPIRATION_MINUTES = {
    "type": "integer",
    "minimum": 1,
    "maximum": 10080,
    "default": 10080,
    "description": "Minutes until the subscription expires. Graph allows at most 10080 (7 days).",
}

_NEXT_LINK = {
    "type": "string",
    "description": "The next_link value from a previous page of this list.",
}


CAPABILITIES = [
    {
        "capability_id": "outlook_contacts.list_contacts",
        "provider": "outlook_contacts",
        "description": "List contacts in a folder (or all)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": _folder_ref(
                    "Folder to list, from list_folders. Omit for the default folder."
                ),
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                    "description": "Maximum number of contacts to return.",
                },
                "skip": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of contacts to skip before the first result.",
                },
                "filter": {
                    "type": "string",
                    "description": "OData filter, e.g. startswith(displayName,'A').",
                },
                "search": {
                    "type": "string",
                    "description": "Free-text search over names and email addresses.",
                },
                "orderby": {
                    "type": "string",
                    "description": "Sort order, e.g. displayName ASC. Ignored when search is set.",
                },
                "select": {
                    "type": "string",
                    "description": "Comma-separated Graph field names to return instead of the default set.",
                },
                "count": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to also return total_count, the number of matching contacts.",
                },
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_contact",
        "provider": "outlook_contacts",
        "description": "Fetch a single contact by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref("Contact to fetch, from list_contacts."),
            },
            "required": ["contact_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.list_folders",
        "provider": "outlook_contacts",
        "description": "List the user's contact folders",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Maximum number of folders to return.",
                },
                "skip": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of folders to skip before the first result.",
                },
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.create_contact",
        "provider": "outlook_contacts",
        "description": "Create a contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_CONTACT_FIELDS,
                "folder_id": _folder_ref(
                    "Folder to create the contact in, from list_folders. Omit for the default."
                ),
            },
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.update_contact",
        "provider": "outlook_contacts",
        "description": "Patch fields on a contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_CONTACT_FIELDS,
                "contact_id": _contact_ref("Contact to change, from list_contacts."),
            },
            "required": ["contact_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.delete_contact",
        "provider": "outlook_contacts",
        "description": "Delete a contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref("Contact to delete, from list_contacts."),
            },
            "required": ["contact_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_contact_photo",
        "provider": "outlook_contacts",
        "description": "Fetch a contact's photo as base64 bytes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref(
                    "Contact whose photo to fetch, from list_contacts."
                ),
            },
            "required": ["contact_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.set_contact_photo",
        "provider": "outlook_contacts",
        "description": "Set or replace a contact's photo",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref(
                    "Contact to set the photo on, from list_contacts."
                ),
                "photo_bytes_base64": {
                    "type": "string",
                    "description": "The image file's bytes, base64 encoded.",
                },
                "content_type": {
                    "type": "string",
                    "default": "image/jpeg",
                    "description": "Image media type, e.g. image/jpeg or image/png.",
                },
            },
            "required": ["contact_id", "photo_bytes_base64"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.delta_contacts",
        "provider": "outlook_contacts",
        "description": "Incremental sync of contacts via Graph delta query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "delta_link": {
                    "type": "string",
                    "description": "The next_delta_link from the previous sync. Omit for a full sync.",
                },
                "folder_id": {
                    **_FOLDER_ID,
                    "description": "Folder to sync, from list_folders. Set it; Graph documents delta per folder only.",
                },
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.permanent_delete_contact",
        "provider": "outlook_contacts",
        "description": "Permanently delete a contact so it cannot be recovered from Deleted Items",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": {
                    **_CONTACT_ID,
                    "description": "Contact to purge, from list_contacts.",
                },
            },
            "required": ["contact_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_contact_photo_metadata",
        "provider": "outlook_contacts",
        "description": "Get a contact photo's size and media type without downloading it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": {
                    **_CONTACT_ID,
                    "description": "Contact whose photo to inspect, from list_contacts.",
                },
            },
            "required": ["contact_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_folder",
        "provider": "outlook_contacts",
        "description": "Fetch a single contact folder by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    **_FOLDER_ID,
                    "description": "Folder to fetch, from list_folders.",
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.list_child_folders",
        "provider": "outlook_contacts",
        "description": "List the folders nested directly under a contact folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    **_FOLDER_ID,
                    "description": "Parent folder, from list_folders.",
                },
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Maximum number of folders to return.",
                },
                "skip": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of folders to skip before the first result.",
                },
                "next_link": _NEXT_LINK,
            },
            "required": ["folder_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.delta_folders",
        "provider": "outlook_contacts",
        "description": "Incremental sync of contact folders via Graph delta query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "delta_link": {
                    "type": "string",
                    "description": "The next_delta_link from the previous sync. Omit for a full sync.",
                },
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.create_folder",
        "provider": "outlook_contacts",
        "description": "Create a contact folder, optionally nested under another folder",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {
                    "type": "string",
                    "description": "Name for the new folder.",
                },
                "parent_folder_id": {
                    **_FOLDER_ID,
                    "description": "Folder to nest under, from list_folders. Omit for a top-level folder.",
                },
            },
            "required": ["display_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.update_folder",
        "provider": "outlook_contacts",
        "description": "Rename a contact folder or move it under another folder",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    **_FOLDER_ID,
                    "description": "Folder to change, from list_folders.",
                },
                "display_name": {
                    "type": "string",
                    "description": "New name for the folder.",
                },
                "parent_folder_id": {
                    **_FOLDER_ID,
                    "description": "New parent folder, from list_folders.",
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.delete_folder",
        "provider": "outlook_contacts",
        "description": "Delete a contact folder and the contacts in it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    **_FOLDER_ID,
                    "description": "Folder to delete, from list_folders.",
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.permanent_delete_folder",
        "provider": "outlook_contacts",
        "description": "Permanently delete a contact folder and its contacts with no recovery",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    **_FOLDER_ID,
                    "description": "Folder to purge, from list_folders.",
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.list_contact_extensions",
        "provider": "outlook_contacts",
        "description": "List the open extensions (custom app data) stored on a contact",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref("Contact to inspect, from list_contacts."),
            },
            "required": ["contact_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_contact_extension",
        "provider": "outlook_contacts",
        "description": "Fetch one open extension stored on a contact",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref(
                    "Contact that holds the extension, from list_contacts."
                ),
                "extension_name": _EXTENSION_NAME,
            },
            "required": ["contact_id", "extension_name"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.create_contact_extension",
        "provider": "outlook_contacts",
        "description": "Store custom app data on a contact as a new open extension",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref(
                    "Contact to attach data to, from list_contacts."
                ),
                "extension_name": {
                    "type": "string",
                    "description": "Unique reverse-DNS name for the extension, e.g. Com.Contoso.Referral.",
                },
                "data": _EXTENSION_DATA,
            },
            "required": ["contact_id", "extension_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.update_contact_extension",
        "provider": "outlook_contacts",
        "description": "Add or change keys in an open extension on a contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref(
                    "Contact that holds the extension, from list_contacts."
                ),
                "extension_name": _EXTENSION_NAME,
                "data": _EXTENSION_DATA,
            },
            "required": ["contact_id", "extension_name", "data"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.delete_contact_extension",
        "provider": "outlook_contacts",
        "description": "Remove an open extension and its data from a contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref(
                    "Contact that holds the extension, from list_contacts."
                ),
                "extension_name": _EXTENSION_NAME,
            },
            "required": ["contact_id", "extension_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_contact_extended_property",
        "provider": "outlook_contacts",
        "description": "Read a MAPI extended property on a contact",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref("Contact to read, from list_contacts."),
                "property_id": _PROPERTY_ID,
                "multi_value": _MULTI_VALUE,
            },
            "required": ["contact_id", "property_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.set_contact_extended_property",
        "provider": "outlook_contacts",
        "description": "Create or overwrite a MAPI extended property on a contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_ref("Contact to change, from list_contacts."),
                "property_id": _PROPERTY_ID,
                "value": _XPROP_VALUE,
                "values": _XPROP_VALUES,
            },
            "required": ["contact_id", "property_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_folder_extended_property",
        "provider": "outlook_contacts",
        "description": "Read a MAPI extended property on a contact folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": _folder_ref("Folder to read, from list_folders."),
                "property_id": _PROPERTY_ID,
                "multi_value": _MULTI_VALUE,
            },
            "required": ["folder_id", "property_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.set_folder_extended_property",
        "provider": "outlook_contacts",
        "description": "Create or overwrite a MAPI extended property on a contact folder",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": _folder_ref("Folder to change, from list_folders."),
                "property_id": _PROPERTY_ID,
                "value": _XPROP_VALUE,
                "values": _XPROP_VALUES,
            },
            "required": ["folder_id", "property_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.list_categories",
        "provider": "outlook_contacts",
        "description": "List the mailbox's master category list used to tag contacts",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _CATEGORIES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_category",
        "provider": "outlook_contacts",
        "description": "Fetch one category from the master category list",
        "parameter_schema": {
            "type": "object",
            "properties": {"category_id": _CATEGORY_ID},
            "required": ["category_id"],
        },
        "required_scopes": _CATEGORIES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.create_category",
        "provider": "outlook_contacts",
        "description": "Add a category to the master category list",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {
                    "type": "string",
                    "description": "Category name. It must be unique and cannot be renamed later.",
                },
                "color": {**_CATEGORY_COLOR, "default": "none"},
            },
            "required": ["display_name"],
        },
        "required_scopes": _CATEGORIES_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.update_category",
        "provider": "outlook_contacts",
        "description": "Change a category's color (names cannot be changed)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": _CATEGORY_ID,
                "color": _CATEGORY_COLOR,
            },
            "required": ["category_id", "color"],
        },
        "required_scopes": _CATEGORIES_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.delete_category",
        "provider": "outlook_contacts",
        "description": "Remove a category from the master category list",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"category_id": _CATEGORY_ID},
            "required": ["category_id"],
        },
        "required_scopes": _CATEGORIES_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_me",
        "provider": "outlook_contacts",
        "description": "Get the signed-in user's basic profile",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _PROFILE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.create_subscription",
        "provider": "outlook_contacts",
        "description": "Subscribe a webhook URL to contact change notifications",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "notification_url": {
                    "type": "string",
                    "description": "Your HTTPS endpoint that answers Graph's validation request.",
                },
                "folder_id": _folder_ref(
                    "Folder to watch, from list_folders. Omit for the default folder."
                ),
                "change_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["created", "updated", "deleted"],
                    },
                    "description": "Changes to be notified about. Defaults to all three.",
                },
                "expiration_minutes": _EXPIRATION_MINUTES,
                "client_state": {
                    "type": "string",
                    "maxLength": 128,
                    "description": "Secret Graph echoes in each notification so you can verify it.",
                },
                "lifecycle_notification_url": {
                    "type": "string",
                    "description": "Optional HTTPS endpoint for reauthorization and missed-event notices.",
                },
            },
            "required": ["notification_url"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.list_subscriptions",
        "provider": "outlook_contacts",
        "description": "List this app's active contact change-notification subscriptions",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.get_subscription",
        "provider": "outlook_contacts",
        "description": "Fetch one contact change-notification subscription",
        "parameter_schema": {
            "type": "object",
            "properties": {"subscription_id": _SUBSCRIPTION_ID},
            "required": ["subscription_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.renew_subscription",
        "provider": "outlook_contacts",
        "description": "Extend a contact subscription's expiration time",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": _SUBSCRIPTION_ID,
                "expiration_minutes": _EXPIRATION_MINUTES,
            },
            "required": ["subscription_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.delete_subscription",
        "provider": "outlook_contacts",
        "description": "Stop a contact change-notification subscription",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"subscription_id": _SUBSCRIPTION_ID},
            "required": ["subscription_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_contacts.reauthorize_subscription",
        "provider": "outlook_contacts",
        "description": "Reauthorize a contact subscription after a reauthorizationRequired notice",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"subscription_id": _SUBSCRIPTION_ID},
            "required": ["subscription_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
]
