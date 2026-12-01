"""Effect and scope annotations for the Backblaze B2 capabilities."""

SCOPE_ROLES = [
    {
        "name": "bucket",
        "label": "B2 bucket name",
        "description": "Name of the bucket the call reads or changes. Give the same buckets under B2 bucket ID too: most file tools take only the ID",
        "case_insensitive": False,
    },
    {
        "name": "bucket_id",
        "label": "B2 bucket ID",
        "description": "ID of the bucket the call reads or changes, as list_buckets returns it. Give the same buckets under B2 bucket name too: the by-name download tools take only the name",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "backblaze_b2.cancel_large_file": {"effect": "destructive"},
    "backblaze_b2.copy_file": {"effect": "write"},
    "backblaze_b2.copy_part": {"effect": "write"},
    "backblaze_b2.create_application_key": {"effect": "write"},
    "backblaze_b2.create_bucket": {"effect": "write"},
    "backblaze_b2.delete_application_key": {"effect": "destructive"},
    "backblaze_b2.delete_bucket": {
        "effect": "destructive",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.delete_file_version": {"effect": "destructive"},
    "backblaze_b2.download_file_by_id": {"effect": "read"},
    "backblaze_b2.download_file_by_name": {
        "effect": "read",
        "scopes": {"bucket_name": "bucket"},
    },
    "backblaze_b2.finish_large_file": {"effect": "write"},
    "backblaze_b2.get_account_info": {"effect": "read", "unscoped": True},
    "backblaze_b2.get_bucket_notification_rules": {
        "effect": "read",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.get_download_authorization": {
        "effect": "write",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.get_file_info": {"effect": "read"},
    "backblaze_b2.get_file_info_by_name": {
        "effect": "read",
        "scopes": {"bucket_name": "bucket"},
    },
    "backblaze_b2.hide_file": {"effect": "write", "scopes": {"bucket_id": "bucket_id"}},
    "backblaze_b2.list_application_keys": {"effect": "read"},
    "backblaze_b2.list_buckets": {
        "effect": "read",
        "scopes": {"bucket_id": "bucket_id", "bucket_name": "bucket"},
    },
    "backblaze_b2.list_file_names": {
        "effect": "read",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.list_file_versions": {
        "effect": "read",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.list_parts": {"effect": "read"},
    "backblaze_b2.list_unfinished_large_files": {
        "effect": "read",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.set_bucket_notification_rules": {
        "effect": "destructive",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.start_large_file": {
        "effect": "write",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.update_bucket": {
        "effect": "destructive",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.update_file_legal_hold": {"effect": "write"},
    "backblaze_b2.update_file_retention": {"effect": "destructive"},
    "backblaze_b2.upload_file": {
        "effect": "write",
        "scopes": {"bucket_id": "bucket_id"},
    },
    "backblaze_b2.upload_part": {"effect": "write"},
}
