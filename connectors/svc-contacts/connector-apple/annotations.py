"""Effect and scope annotations for the Apple Contacts capabilities."""

SCOPE_ROLES = [
    {
        "name": "addressbook",
        "label": "iCloud address book",
        "description": "Address book URL, as list_addressbooks returns it",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "apple_contacts.create_contact": {
        "effect": "write",
        "scopes": {"addressbook_url": "addressbook"},
    },
    "apple_contacts.create_group": {
        "effect": "write",
        "scopes": {"addressbook_url": "addressbook"},
    },
    "apple_contacts.delete_contact": {"effect": "destructive"},
    "apple_contacts.delete_group": {"effect": "destructive"},
    "apple_contacts.get_addressbook": {
        "effect": "read",
        "scopes": {"addressbook_url": "addressbook"},
    },
    "apple_contacts.get_contact": {"effect": "read"},
    "apple_contacts.get_contact_photo": {"effect": "read"},
    "apple_contacts.get_group": {"effect": "read"},
    "apple_contacts.get_me_card": {"effect": "read"},
    "apple_contacts.get_principal": {"effect": "read", "unscoped": True},
    "apple_contacts.list_addressbooks": {"effect": "read"},
    "apple_contacts.list_contacts": {
        "effect": "read",
        "scopes": {"addressbook_url": "addressbook"},
    },
    "apple_contacts.list_groups": {
        "effect": "read",
        "scopes": {"addressbook_url": "addressbook"},
    },
    "apple_contacts.modify_group_members": {"effect": "destructive"},
    "apple_contacts.multiget_contacts": {
        "effect": "read",
        "scopes": {"addressbook_url": "addressbook"},
    },
    "apple_contacts.remove_contact_photo": {"effect": "destructive"},
    "apple_contacts.search_contacts": {
        "effect": "read",
        "scopes": {"addressbook_url": "addressbook"},
    },
    "apple_contacts.set_contact_photo": {"effect": "destructive"},
    "apple_contacts.sync_contacts": {
        "effect": "read",
        "scopes": {"addressbook_url": "addressbook"},
    },
    "apple_contacts.update_contact": {"effect": "write"},
    "apple_contacts.update_group": {"effect": "write"},
}
