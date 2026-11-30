"""Effect and scope annotations for the Google Contacts capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "google_contacts.batch_create_contacts": {"effect": "write"},
    "google_contacts.batch_delete_contacts": {"effect": "destructive"},
    "google_contacts.batch_get_contacts": {"effect": "read"},
    "google_contacts.batch_get_groups": {"effect": "read"},
    "google_contacts.batch_update_contacts": {"effect": "write"},
    "google_contacts.copy_other_contact": {"effect": "write"},
    "google_contacts.create_contact": {"effect": "write"},
    "google_contacts.create_group": {"effect": "write"},
    "google_contacts.delete_contact": {"effect": "destructive"},
    "google_contacts.delete_contact_photo": {"effect": "destructive"},
    "google_contacts.delete_group": {"effect": "destructive"},
    "google_contacts.get_contact": {"effect": "read"},
    "google_contacts.get_group": {"effect": "read"},
    "google_contacts.get_me": {"effect": "read", "unscoped": True},
    "google_contacts.list_contacts": {"effect": "read"},
    "google_contacts.list_directory_people": {"effect": "read"},
    "google_contacts.list_groups": {"effect": "read"},
    "google_contacts.list_other_contacts": {"effect": "read"},
    "google_contacts.modify_group_members": {"effect": "write"},
    "google_contacts.search_contacts": {"effect": "read"},
    "google_contacts.search_directory_people": {"effect": "read"},
    "google_contacts.search_other_contacts": {"effect": "read"},
    "google_contacts.update_contact": {"effect": "write"},
    "google_contacts.update_contact_photo": {"effect": "destructive"},
    "google_contacts.update_group": {"effect": "write"},
}
