"""Google Drive capability declarations."""

from typing import Any, Optional

from clawband_connector.google import (
    SCOPE_DRIVE,
    SCOPE_DRIVE_FILE,
    SCOPE_DRIVE_READONLY,
)

SCOPE_DRIVE_APPS_READONLY = "https://www.googleapis.com/auth/drive.apps.readonly"

_READ = [SCOPE_DRIVE_READONLY]
_FILE = [SCOPE_DRIVE_FILE]  # only files this app created/opened
_RW = [SCOPE_DRIVE]
_APPS = [SCOPE_DRIVE_APPS_READONLY]


def _ref(description: str, source: str, value_path: str, label_path: str) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
    }


def _file_ref(description: str = "File ID from list_files.") -> dict:
    return _ref(
        description, "google_drive.list_files", "$.files[*].id", "$.files[*].name"
    )


def _str(description: str, **extra: Any) -> dict:
    return {"type": "string", "description": description, **extra}


def _bool(description: str, **extra: Any) -> dict:
    return {"type": "boolean", "description": description, **extra}


def _page_size(maximum: int, default: int) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "default": default,
        "description": "Maximum results per page.",
    }


def _drive_ref(description: str = "Shared drive ID from list_drives.") -> dict:
    return _ref(
        description, "google_drive.list_drives", "$.drives[*].id", "$.drives[*].name"
    )


_ADMIN_ACCESS = _bool("Act as a domain admin on drives you are not a member of.")

_ROLES = ["reader", "commenter", "writer", "fileOrganizer", "organizer", "owner"]


def _permission_ref() -> dict:
    return _ref(
        "Permission ID from list_permissions.",
        "google_drive.list_permissions",
        "$.permissions[*].id",
        "$.permissions[*].email_address",
    )


def _proposal_ref() -> dict:
    return _ref(
        "Access request ID from list_access_proposals.",
        "google_drive.list_access_proposals",
        "$.access_proposals[*].proposal_id",
        "$.access_proposals[*].requester_email",
    )


def _approval_ref() -> dict:
    return _ref(
        "Approval ID from list_approvals.",
        "google_drive.list_approvals",
        "$.approvals[*].approval_id",
        "$.approvals[*].status",
    )


def _approval_action_props(
    message: str = "Optional note for the approval activity log.",
) -> dict:
    return {
        "file_id": _file_ref(),
        "approval_id": _approval_ref(),
        "message": _str(message),
    }


def _comment_ref() -> dict:
    return _ref(
        "Comment ID from list_comments.",
        "google_drive.list_comments",
        "$.comments[*].id",
        "$.comments[*].content",
    )


def _reply_ref() -> dict:
    return _ref(
        "Reply ID from list_replies.",
        "google_drive.list_replies",
        "$.replies[*].id",
        "$.replies[*].content",
    )


def _revision_ref(
    description: str = "Revision ID from list_revisions.",
) -> dict:
    return _ref(
        description,
        "google_drive.list_revisions",
        "$.revisions[*].id",
        "$.revisions[*].modified_at",
    )


def _channel_props() -> dict:
    return {
        "address": _str("https URL of your webhook that will receive notifications."),
        "channel_id": _str("Your unique ID for this channel. Generated when omitted."),
        "token": _str("Secret echoed in each notification so you can verify it."),
        "expiration_ms": {
            "type": "integer",
            "minimum": 1,
            "description": "When the channel stops, in Unix milliseconds.",
        },
    }


_PAGE_TOKEN = _str("next_page_token from the previous page of this listing.")


def _cap(
    capability_id: str,
    description: str,
    properties: Optional[dict] = None,
    required: tuple = (),
    scopes: Optional[list] = None,
    destructive: bool = False,
) -> dict:
    schema: dict[str, Any] = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = list(required)
    cap: dict[str, Any] = {
        "capability_id": f"google_drive.{capability_id}",
        "provider": "google_drive",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": scopes if scopes is not None else _READ,
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_DRIVE_READONLY,
        "label": "Read your Google Drive files",
        "capabilities": [
            "google_drive.list_files",
            "google_drive.get_file",
            "google_drive.download",
            "google_drive.start_changes",
            "google_drive.list_changes",
            "google_drive.list_labels",
            "google_drive.get_operation",
            "google_drive.start_download",
            "google_drive.list_drives",
            "google_drive.get_drive",
            "google_drive.get_about",
            "google_drive.list_permissions",
            "google_drive.get_permission",
            "google_drive.list_access_proposals",
            "google_drive.get_access_proposal",
            "google_drive.list_approvals",
            "google_drive.get_approval",
            "google_drive.list_comments",
            "google_drive.get_comment",
            "google_drive.list_replies",
            "google_drive.get_reply",
            "google_drive.list_revisions",
            "google_drive.get_revision",
            "google_drive.download_revision",
            "google_drive.watch_changes",
            "google_drive.watch_file",
            "google_drive.stop_channel",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_DRIVE_FILE,
        "label": "Modify only files this app creates or opens",
        "capabilities": [
            "google_drive.create_folder",
            "google_drive.upload_small",
            "google_drive.create_upload_session",
            "google_drive.upload_chunk",
            "google_drive.move_file",
            "google_drive.delete_file",
            "google_drive.share",
            "google_drive.create_file",
            "google_drive.create_shortcut",
            "google_drive.copy_file",
            "google_drive.update_file",
            "google_drive.update_file_content",
            "google_drive.create_update_session",
            "google_drive.trash_file",
            "google_drive.untrash_file",
            "google_drive.generate_ids",
            "google_drive.modify_labels",
            "google_drive.update_permission",
            "google_drive.delete_permission",
            "google_drive.resolve_access_proposal",
            "google_drive.start_approval",
            "google_drive.approve_approval",
            "google_drive.decline_approval",
            "google_drive.cancel_approval",
            "google_drive.comment_on_approval",
            "google_drive.reassign_approval",
            "google_drive.create_comment",
            "google_drive.update_comment",
            "google_drive.delete_comment",
            "google_drive.create_reply",
            "google_drive.update_reply",
            "google_drive.delete_reply",
            "google_drive.update_revision",
            "google_drive.delete_revision",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_DRIVE,
        "label": "Full access to all your Drive files (use sparingly)",
        "capabilities": [
            "google_drive.empty_trash",
            "google_drive.create_drive",
            "google_drive.update_drive",
            "google_drive.delete_drive",
            "google_drive.hide_drive",
            "google_drive.unhide_drive",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_DRIVE_APPS_READONLY,
        "label": "See which Drive apps you have installed",
        "capabilities": [
            "google_drive.list_apps",
            "google_drive.get_app",
        ],
        "default": False,
    },
]


_WRITE_OPTIONS = {
    "ocr_language": _str(
        "ISO 639-1 language hint for OCR when importing images, e.g. en."
    ),
    "keep_revision_forever": _bool(
        "Keep the new revision permanently instead of letting it expire."
    ),
}

_NEW_FILE_OPTIONS = {
    "reserved_id": _str("ID from generate_ids to give the new item."),
    "properties": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": "Public key-value properties visible to all apps.",
    },
    "app_properties": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": "Private key-value properties visible to this app only.",
    },
}

_DOWNLOAD_RESTRICTION_OPTIONS = {
    "download_restricted_for_readers": _bool(
        "Block readers and commenters from downloading or copying."
    ),
    "download_restricted_for_writers": _bool(
        "Block editors from downloading or copying. Also blocks readers."
    ),
}

_IGNORE_DEFAULT_VISIBILITY = _bool(
    "Skip the domain's default sharing settings for the new file."
)

_CONVERT_TO = _str(
    "Workspace MIME type to convert into, e.g. application/vnd.google-apps.document."
)

_INCLUDE_LABELS = _str(
    "Comma-separated label IDs from list_labels to return with each file."
)

_ACKNOWLEDGE_ABUSE = _bool(
    "Download even though Drive flagged the file as abusive. Owners only."
)

_UPLOAD_OPTIONS = {
    "description": _str("Short description shown in Drive."),
    "convert_to_mime_type": _CONVERT_TO,
    **_NEW_FILE_OPTIONS,
    **_WRITE_OPTIONS,
    "use_content_as_indexable_text": _bool(
        "Index the uploaded content as searchable text."
    ),
    "ignore_default_visibility": _IGNORE_DEFAULT_VISIBILITY,
}


def _change_options() -> dict:
    return {
        "drive_id": _drive_ref("Shared drive ID from list_drives to read changes for."),
        "include_items_from_all_drives": _bool(
            "Include changes to shared drive items."
        ),
        "spaces": _str("Comma-separated spaces to read: drive, appDataFolder."),
        "include_removed": _bool(
            "Include changes for removed items. Defaults to true."
        ),
        "include_corpus_removals": _bool(
            "Return the file for removals when you can still access it."
        ),
        "restrict_to_my_drive": _bool("Only changes inside the My Drive hierarchy."),
        "include_labels": _INCLUDE_LABELS,
    }


CAPABILITIES = [
    _cap(
        "list_files",
        "List Drive files (with optional q filter)",
        {
            "q": _str(
                "Drive query, e.g. \"'parent-id' in parents and trashed = false\""
            ),
            "page_size": _page_size(1000, 50),
            "page_token": _PAGE_TOKEN,
            "order_by": _str("Sort keys, e.g. modifiedTime desc,name."),
            "fields": _str("File fields to return, in Drive fields syntax."),
            "drive_id": _drive_ref("Shared drive ID from list_drives to search in."),
            "corpora": _str(
                "Which bodies of files to search.",
                enum=["user", "drive", "domain", "allDrives"],
            ),
            "include_items_from_all_drives": _bool(
                "Include shared drive items in results."
            ),
            "spaces": _str("Comma-separated spaces to search: drive, appDataFolder."),
            "include_labels": _INCLUDE_LABELS,
        },
    ),
    _cap(
        "get_file",
        "Fetch metadata for a single file",
        {
            "file_id": _file_ref(),
            "fields": _str("File fields to return, in Drive fields syntax."),
            "include_labels": _INCLUDE_LABELS,
        },
        required=("file_id",),
    ),
    _cap(
        "create_folder",
        "Create a folder.",
        {
            "name": _str("Name for the new folder."),
            "parent_id": _file_ref("Parent folder ID from list_files."),
            "description": _str("Short description shown in Drive."),
            "folder_color_rgb": _str("Folder color as a hex string like #4986e7."),
            **_NEW_FILE_OPTIONS,
        },
        required=("name",),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "upload_small",
        (
            "Multipart upload <=5 MiB. Use create_upload_session + upload_chunk "
            "for larger files."
        ),
        {
            "name": _str("Name for the new file."),
            "content_b64": _str("File bytes, base64-encoded."),
            "parent_id": _file_ref("Parent folder ID from list_files."),
            "mime_type": _str("MIME type of the uploaded bytes, e.g. text/csv."),
            **_UPLOAD_OPTIONS,
        },
        required=("name", "content_b64"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "create_upload_session",
        "Start a resumable upload session. Returns an upload_url to PUT chunks to.",
        {
            "name": _str("Name for the new file."),
            "total_size": {
                "type": "integer",
                "minimum": 1,
                "description": "Size of the whole file in bytes.",
            },
            "mime_type": _str("MIME type of the uploaded bytes, e.g. video/mp4."),
            "parent_id": _file_ref("Parent folder ID from list_files."),
            **_UPLOAD_OPTIONS,
        },
        required=("name", "total_size"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "upload_chunk",
        (
            "Upload one chunk to a resumable session. Non-final chunks must be "
            "multiples of 256 KiB."
        ),
        {
            "upload_url": _str("upload_url returned by create_upload_session."),
            "content_b64": _str("Chunk bytes, base64-encoded."),
            "start_offset": {
                "type": "integer",
                "minimum": 0,
                "description": "Byte offset of this chunk in the whole file.",
            },
            "total_size": {
                "type": "integer",
                "minimum": 1,
                "description": "Size of the whole file in bytes.",
            },
        },
        required=("upload_url", "content_b64", "start_offset", "total_size"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "download",
        "Download file bytes (Workspace docs are exported, default to PDF)",
        {
            "file_id": _file_ref(),
            "export_mime_type": _str("Override target MIME for Workspace files"),
            "acknowledge_abuse": _ACKNOWLEDGE_ABUSE,
        },
        required=("file_id",),
    ),
    _cap(
        "delete_file",
        "Permanently delete a file.",
        {"file_id": _file_ref()},
        required=("file_id",),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "move_file",
        "Move and/or rename a file.",
        {
            "file_id": _file_ref(),
            "new_name": _str("New file name."),
            "parent_id": _file_ref("Destination folder ID from list_files."),
            "current_parent_id": _str(
                "Folder ID to move the file out of, from parents."
            ),
        },
        required=("file_id",),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "share",
        "Add a permission to a file (sharing).",
        {
            "file_id": _file_ref(),
            "type": _str(
                "Who the grant is for.", enum=["user", "group", "domain", "anyone"]
            ),
            "role": _str("Access level to grant.", enum=_ROLES),
            "email_address": _str(
                "Email of the user or group. Required for those types."
            ),
            "domain": _str("Domain to share with. Required when type is domain."),
            "allow_file_discovery": _bool(
                "Let people find the file in search. Domain and anyone grants only."
            ),
            "expiration_time": _str("When access ends, as an RFC 3339 timestamp."),
            "send_notification_email": _bool(
                "Email the user or group about the share. Always on for ownership transfers.",
                default=False,
            ),
            "email_message": _str(
                "Note for the notification email. Needs send_notification_email."
            ),
            "transfer_ownership": _bool(
                "Confirm an ownership transfer when role is owner.", default=False
            ),
            "move_to_new_owners_root": _bool(
                "On ownership transfer, move the file to the new owner's My Drive."
            ),
            "use_domain_admin_access": _ADMIN_ACCESS,
        },
        required=("file_id", "type", "role"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "start_changes",
        "Get a startPageToken to begin tracking changes",
        {
            "drive_id": _drive_ref(
                "Shared drive ID from list_drives to track instead of My Drive."
            ),
        },
    ),
    _cap(
        "list_changes",
        "List changes since a page token (incremental sync)",
        {
            "page_token": _str(
                "start_page_token or next_page_token from a prior call."
            ),
            "page_size": _page_size(1000, 100),
            **_change_options(),
        },
        required=("page_token",),
    ),
    _cap(
        "create_file",
        "Create a metadata-only file, such as an empty Google Doc or Sheet.",
        {
            "name": _str("Name for the new file."),
            "mime_type": _str(
                "MIME type, e.g. application/vnd.google-apps.document for a Doc."
            ),
            "parent_id": _file_ref("Parent folder ID from list_files."),
            "description": _str("Short description shown in Drive."),
            "starred": _bool("Star the file after creating it."),
            **_NEW_FILE_OPTIONS,
            "ignore_default_visibility": _IGNORE_DEFAULT_VISIBILITY,
        },
        required=("name",),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "create_shortcut",
        "Create a shortcut that points at another file or folder.",
        {
            "name": _str("Name for the shortcut."),
            "target_id": _file_ref(
                "ID of the file the shortcut opens, from list_files."
            ),
            "parent_id": _file_ref(
                "Folder ID from list_files to place the shortcut in."
            ),
            "description": _str("Short description shown in Drive."),
            "reserved_id": _NEW_FILE_OPTIONS["reserved_id"],
        },
        required=("name", "target_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "copy_file",
        "Copy a file. Folders cannot be copied.",
        {
            "file_id": _file_ref("ID of the file to copy, from list_files."),
            "name": _str("Name for the copy. Defaults to Copy of the original name."),
            "parent_id": _file_ref("Folder ID from list_files to put the copy in."),
            "description": _str("Description for the copy."),
            "convert_to_mime_type": _CONVERT_TO,
            "starred": _bool("Star the copy."),
            **_NEW_FILE_OPTIONS,
            **_WRITE_OPTIONS,
            "ignore_default_visibility": _IGNORE_DEFAULT_VISIBILITY,
            "copy_comments": _bool("Copy the original's open comments."),
        },
        required=("file_id",),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "update_file",
        "Update file metadata such as name, description, star or sharing rules.",
        {
            "file_id": _file_ref(),
            "name": _str("New file name."),
            "description": _str("New description."),
            "starred": _bool("Star or unstar the file."),
            "folder_color_rgb": _str("Folder color as a hex string like #4986e7."),
            "writers_can_share": _bool("Let editors change sharing settings."),
            "copy_requires_writer_permission": _bool(
                "Block readers and commenters from copying, printing or downloading."
            ),
            "properties": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "Public key-value properties visible to all apps.",
            },
            "app_properties": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "Private key-value properties visible to this app only.",
            },
            "content_read_only": _bool(
                "Lock the file so its content cannot be edited."
            ),
            "content_restriction_reason": _str(
                "Why the file is locked. Shown to users; needs content_read_only."
            ),
            "inherited_permissions_disabled": _bool(
                "Stop the item inheriting access from its parent folder."
            ),
            **_DOWNLOAD_RESTRICTION_OPTIONS,
        },
        required=("file_id",),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "update_file_content",
        "Replace a file's bytes with new content of up to 5 MiB.",
        {
            "file_id": _file_ref(),
            "content_b64": _str("New file bytes, base64-encoded."),
            "mime_type": _str("MIME type of the new content."),
            **_WRITE_OPTIONS,
            "use_content_as_indexable_text": _bool(
                "Index the uploaded content as searchable text."
            ),
        },
        required=("file_id", "content_b64"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "trash_file",
        "Move a file to the trash. It can be restored with untrash_file.",
        {"file_id": _file_ref()},
        required=("file_id",),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "untrash_file",
        "Restore a file from the trash.",
        {"file_id": _file_ref("ID of a trashed file, from list_files.")},
        required=("file_id",),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "empty_trash",
        "Permanently delete every file in the trash.",
        {
            "drive_id": _drive_ref(
                "Shared drive ID from list_drives. Omit to empty your own trash."
            ),
        },
        scopes=_RW,
        destructive=True,
    ),
    _cap(
        "generate_ids",
        "Reserve file IDs to use when creating files later.",
        {
            "count": {
                "type": "integer",
                "minimum": 1,
                "maximum": 1000,
                "default": 10,
                "description": "How many IDs to generate.",
            },
            "space": _str("Space the IDs are for.", enum=["drive", "appDataFolder"]),
            "type": _str("Kind of item the IDs are for.", enum=["files", "shortcuts"]),
        },
        scopes=_FILE,
    ),
    _cap(
        "list_labels",
        "List the Drive labels applied to a file.",
        {
            "file_id": _file_ref(),
            "page_size": _page_size(100, 100),
            "page_token": _PAGE_TOKEN,
        },
        required=("file_id",),
    ),
    _cap(
        "modify_labels",
        "Apply, change or remove Drive labels on a file.",
        {
            "file_id": _file_ref(),
            "label_modifications": {
                "type": "array",
                "description": "Label changes to apply together; all succeed or fail.",
                "items": {
                    "type": "object",
                    "properties": {
                        "label_id": _str(
                            "Label ID from list_labels or the Labels API."
                        ),
                        "remove_label": _bool("Remove this label from the file."),
                        "field_modifications": {
                            "type": "array",
                            "description": "Field values to set or clear.",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "field_id": _str("Label field ID to change."),
                                    "set_text_values": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                        "description": "Values for a text field.",
                                    },
                                    "set_integer_values": {
                                        "type": "array",
                                        "items": {"type": "integer"},
                                        "description": "Values for an integer field.",
                                    },
                                    "set_date_values": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                        "description": "Dates as YYYY-MM-DD.",
                                    },
                                    "set_selection_values": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                        "description": "Choice IDs for a selection field.",
                                    },
                                    "set_user_values": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                        "description": "Email addresses for a user field.",
                                    },
                                    "unset_values": _bool("Clear the field's values."),
                                },
                                "required": ["field_id"],
                            },
                        },
                    },
                    "required": ["label_id"],
                },
            },
        },
        required=("file_id", "label_modifications"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "start_download",
        "Start a server-side download job, needed for Google Vids. Poll get_operation.",
        {
            "file_id": _file_ref(),
            "mime_type": _str("Export MIME type for Workspace files."),
            "revision_id": _revision_ref(
                "Revision ID from list_revisions to download instead of the latest."
            ),
        },
        required=("file_id",),
    ),
    _cap(
        "get_operation",
        "Check a download job from start_download and get its download_uri.",
        {"name": _str("Operation name returned by start_download.")},
        required=("name",),
    ),
    _cap(
        "list_drives",
        "List the shared drives you are a member of.",
        {
            "q": _str("Shared drive query, e.g. name contains 'Finance'."),
            "page_size": _page_size(100, 50),
            "page_token": _PAGE_TOKEN,
            "use_domain_admin_access": _ADMIN_ACCESS,
        },
    ),
    _cap(
        "get_drive",
        "Fetch one shared drive.",
        {"drive_id": _drive_ref(), "use_domain_admin_access": _ADMIN_ACCESS},
        required=("drive_id",),
    ),
    _cap(
        "create_drive",
        "Create a shared drive.",
        {
            "name": _str("Name for the new shared drive."),
            "request_id": _str(
                "Unique key such as a UUID; retrying with it never makes a second drive."
            ),
            "theme_id": _str(
                "Theme ID from get_about drive themes. Set a color later with update_drive."
            ),
        },
        required=("name", "request_id"),
        scopes=_RW,
        destructive=True,
    ),
    _cap(
        "update_drive",
        "Rename a shared drive or change its color, theme or restrictions.",
        {
            "drive_id": _drive_ref(),
            "name": _str("New shared drive name."),
            "color_rgb": _str("Color as a hex string like #4986e7. Not with theme_id."),
            "theme_id": _str(
                "Theme ID from get_about drive themes. Not with color_rgb."
            ),
            "admin_managed_restrictions": _bool(
                "Only admins can change these restrictions."
            ),
            "copy_requires_writer_permission": _bool(
                "Block readers and commenters from copying, printing or downloading."
            ),
            "domain_users_only": _bool("Limit access to users in the drive's domain."),
            "drive_members_only": _bool("Limit item access to drive members."),
            "sharing_folders_requires_organizer_permission": _bool(
                "Only organizers can share folders."
            ),
            **_DOWNLOAD_RESTRICTION_OPTIONS,
            "use_domain_admin_access": _ADMIN_ACCESS,
        },
        required=("drive_id",),
        scopes=_RW,
        destructive=True,
    ),
    _cap(
        "delete_drive",
        "Permanently delete a shared drive.",
        {
            "drive_id": _drive_ref(),
            "allow_item_deletion": _bool(
                "Also delete the drive's items. Needs use_domain_admin_access."
            ),
            "use_domain_admin_access": _ADMIN_ACCESS,
        },
        required=("drive_id",),
        scopes=_RW,
        destructive=True,
    ),
    _cap(
        "hide_drive",
        "Hide a shared drive from your default view.",
        {"drive_id": _drive_ref()},
        required=("drive_id",),
        scopes=_RW,
        destructive=True,
    ),
    _cap(
        "unhide_drive",
        "Show a hidden shared drive in your default view again.",
        {"drive_id": _drive_ref()},
        required=("drive_id",),
        scopes=_RW,
        destructive=True,
    ),
    _cap(
        "get_about",
        "Get your Drive account info: user, storage quota and supported formats.",
    ),
    _cap(
        "list_apps",
        "List the Drive apps you have installed.",
        {
            "file_extensions": _str("Comma-separated extensions the app must open."),
            "mime_types": _str("Comma-separated MIME types the app must open."),
            "language_code": _str("BCP 47 language code for app names, e.g. en-US."),
        },
        scopes=_APPS,
    ),
    _cap(
        "get_app",
        "Fetch one installed Drive app.",
        {
            "app_id": _ref(
                "App ID from list_apps.",
                "google_drive.list_apps",
                "$.apps[*].id",
                "$.apps[*].name",
            ),
        },
        required=("app_id",),
        scopes=_APPS,
    ),
    _cap(
        "list_permissions",
        "List who a file is shared with.",
        {
            "file_id": _file_ref(),
            "page_size": _page_size(100, 100),
            "page_token": _PAGE_TOKEN,
            "include_published_view": _bool(
                "Also include permissions on the file's published view."
            ),
            "use_domain_admin_access": _ADMIN_ACCESS,
        },
        required=("file_id",),
    ),
    _cap(
        "get_permission",
        "Fetch one sharing permission on a file.",
        {
            "file_id": _file_ref(),
            "permission_id": _permission_ref(),
            "use_domain_admin_access": _ADMIN_ACCESS,
        },
        required=("file_id", "permission_id"),
    ),
    _cap(
        "update_permission",
        "Change a sharing permission's role or expiry.",
        {
            "file_id": _file_ref(),
            "permission_id": _permission_ref(),
            "role": _str("New role for this permission.", enum=_ROLES),
            "expiration_time": _str("When access ends, as an RFC 3339 timestamp."),
            "remove_expiration": _bool("Clear the permission's expiry."),
            "transfer_ownership": _bool(
                "Confirm an ownership transfer when role is owner.", default=False
            ),
            "use_domain_admin_access": _ADMIN_ACCESS,
        },
        required=("file_id", "permission_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "delete_permission",
        "Remove someone's access to a file.",
        {
            "file_id": _file_ref(),
            "permission_id": _permission_ref(),
            "use_domain_admin_access": _ADMIN_ACCESS,
        },
        required=("file_id", "permission_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "list_access_proposals",
        "List pending requests for access to a file. Only approvers can list them.",
        {
            "file_id": _file_ref(),
            "page_size": _page_size(100, 50),
            "page_token": _PAGE_TOKEN,
        },
        required=("file_id",),
    ),
    _cap(
        "get_access_proposal",
        "Fetch one request for access to a file.",
        {"file_id": _file_ref(), "proposal_id": _proposal_ref()},
        required=("file_id", "proposal_id"),
    ),
    _cap(
        "resolve_access_proposal",
        "Accept or deny a request for access to a file.",
        {
            "file_id": _file_ref(),
            "proposal_id": _proposal_ref(),
            "action": _str(
                "Whether to grant or refuse access.", enum=["ACCEPT", "DENY"]
            ),
            "roles": {
                "type": "array",
                "items": {"type": "string", "enum": _ROLES},
                "description": "Roles to grant. Required when action is ACCEPT.",
            },
            "view": _str("Set to published only when the request is for that view."),
            "send_notification": _bool(
                "Email the requester about the decision.", default=False
            ),
        },
        required=("file_id", "proposal_id", "action"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "list_approvals",
        "List approval requests on a file.",
        {
            "file_id": _file_ref(),
            "page_size": _page_size(100, 100),
            "page_token": _PAGE_TOKEN,
        },
        required=("file_id",),
    ),
    _cap(
        "get_approval",
        "Fetch one approval request on a file.",
        {"file_id": _file_ref(), "approval_id": _approval_ref()},
        required=("file_id", "approval_id"),
    ),
    _cap(
        "start_approval",
        "Ask reviewers to approve a file. Reviewers are emailed.",
        {
            "file_id": _file_ref(),
            "reviewer_emails": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Email addresses of the reviewers.",
            },
            "due_time": _str("When the approval is due, as an RFC 3339 timestamp."),
            "lock_file": _bool("Lock the file while the approval is open."),
            "message": _str("Note sent to reviewers with the request."),
            "file_content_change_behavior": _str(
                "What happens to approvals when the file changes.",
                enum=["RESET_APPROVAL", "NO_APPROVAL_ACTION"],
            ),
        },
        required=("file_id", "reviewer_emails"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "approve_approval",
        "Approve a file as one of its reviewers.",
        _approval_action_props(),
        required=("file_id", "approval_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "decline_approval",
        "Decline a file as one of its reviewers.",
        _approval_action_props(),
        required=("file_id", "approval_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "cancel_approval",
        "Cancel an approval request you started.",
        _approval_action_props(),
        required=("file_id", "approval_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "comment_on_approval",
        "Add a comment to an approval request.",
        _approval_action_props("Comment text."),
        required=("file_id", "approval_id", "message"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "reassign_approval",
        "Add reviewers to an approval request or swap one reviewer for another.",
        {
            "file_id": _file_ref(),
            "approval_id": _approval_ref(),
            "add_reviewer_emails": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Email addresses of reviewers to add.",
            },
            "replace_reviewers": {
                "type": "array",
                "description": "Reviewer swaps to make.",
                "items": {
                    "type": "object",
                    "properties": {
                        "added_reviewer_email": _str("Email of the new reviewer."),
                        "removed_reviewer_email": _str(
                            "Email of the reviewer being replaced."
                        ),
                    },
                    "required": ["added_reviewer_email", "removed_reviewer_email"],
                },
            },
            "message": _str("Note sent to the new reviewers."),
        },
        required=("file_id", "approval_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "list_comments",
        "List comments on a file, with their replies.",
        {
            "file_id": _file_ref(),
            "page_size": _page_size(100, 20),
            "page_token": _PAGE_TOKEN,
            "include_deleted": _bool("Include deleted comments and replies."),
            "start_modified_time": _str(
                "Only comments changed after this RFC 3339 timestamp."
            ),
        },
        required=("file_id",),
    ),
    _cap(
        "get_comment",
        "Fetch one comment and its replies.",
        {
            "file_id": _file_ref(),
            "comment_id": _comment_ref(),
            "include_deleted": _bool("Return the comment even if it was deleted."),
        },
        required=("file_id", "comment_id"),
    ),
    _cap(
        "create_comment",
        "Add a comment to a file.",
        {
            "file_id": _file_ref(),
            "content": _str("Comment text. Plain text; mentions use +email."),
            "quoted_text": _str("Text in the file the comment refers to."),
            "anchor": _str("JSON anchor for a region of a non-Workspace file."),
        },
        required=("file_id", "content"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "update_comment",
        "Edit the text of a comment you wrote.",
        {
            "file_id": _file_ref(),
            "comment_id": _comment_ref(),
            "content": _str("New comment text."),
        },
        required=("file_id", "comment_id", "content"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "delete_comment",
        "Delete a comment.",
        {"file_id": _file_ref(), "comment_id": _comment_ref()},
        required=("file_id", "comment_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "list_replies",
        "List replies to a comment.",
        {
            "file_id": _file_ref(),
            "comment_id": _comment_ref(),
            "page_size": _page_size(100, 20),
            "page_token": _PAGE_TOKEN,
            "include_deleted": _bool("Include deleted replies."),
        },
        required=("file_id", "comment_id"),
    ),
    _cap(
        "get_reply",
        "Fetch one reply to a comment.",
        {
            "file_id": _file_ref(),
            "comment_id": _comment_ref(),
            "reply_id": _reply_ref(),
            "include_deleted": _bool("Return the reply even if it was deleted."),
        },
        required=("file_id", "comment_id", "reply_id"),
    ),
    _cap(
        "create_reply",
        "Reply to a comment, or resolve or reopen its thread.",
        {
            "file_id": _file_ref(),
            "comment_id": _comment_ref(),
            "content": _str("Reply text. Optional when action is set."),
            "action": _str(
                "Resolve or reopen the comment thread.", enum=["resolve", "reopen"]
            ),
        },
        required=("file_id", "comment_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "update_reply",
        "Edit the text of a reply you wrote.",
        {
            "file_id": _file_ref(),
            "comment_id": _comment_ref(),
            "reply_id": _reply_ref(),
            "content": _str("New reply text."),
        },
        required=("file_id", "comment_id", "reply_id", "content"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "delete_reply",
        "Delete a reply to a comment.",
        {
            "file_id": _file_ref(),
            "comment_id": _comment_ref(),
            "reply_id": _reply_ref(),
        },
        required=("file_id", "comment_id", "reply_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "list_revisions",
        "List a file's saved versions.",
        {
            "file_id": _file_ref(),
            "page_size": _page_size(1000, 200),
            "page_token": _PAGE_TOKEN,
        },
        required=("file_id",),
    ),
    _cap(
        "get_revision",
        "Fetch metadata for one version of a file.",
        {"file_id": _file_ref(), "revision_id": _revision_ref()},
        required=("file_id", "revision_id"),
    ),
    _cap(
        "update_revision",
        "Pin a version so it never expires, or change how it is published.",
        {
            "file_id": _file_ref(),
            "revision_id": _revision_ref(),
            "keep_forever": _bool("Keep this version permanently. Binary files only."),
            "published": _bool("Publish this version to the web. Docs Editors only."),
            "publish_auto": _bool("Auto-publish later versions. Docs Editors only."),
            "published_outside_domain": _bool(
                "Make the published version visible outside your domain."
            ),
        },
        required=("file_id", "revision_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "delete_revision",
        "Permanently delete one version of a binary file.",
        {"file_id": _file_ref(), "revision_id": _revision_ref()},
        required=("file_id", "revision_id"),
        scopes=_FILE,
        destructive=True,
    ),
    _cap(
        "download_revision",
        "Download the bytes of one version of a binary file, base64-encoded.",
        {
            "file_id": _file_ref(),
            "revision_id": _revision_ref(),
            "acknowledge_abuse": _ACKNOWLEDGE_ABUSE,
        },
        required=("file_id", "revision_id"),
    ),
    _cap(
        "watch_changes",
        "Send change notifications for your Drive to an https webhook you run.",
        {
            "page_token": _str("start_page_token from start_changes to watch from."),
            **_channel_props(),
            **_change_options(),
            "drive_id": _drive_ref("Shared drive ID from list_drives to watch."),
        },
        required=("page_token", "address"),
        destructive=True,
    ),
    _cap(
        "watch_file",
        "Send change notifications for one file to an https webhook you run.",
        {"file_id": _file_ref(), **_channel_props()},
        required=("file_id", "address"),
        destructive=True,
    ),
    _cap(
        "stop_channel",
        "Stop a notification channel made by watch_changes or watch_file.",
        {
            "channel_id": _str("channel.id returned by watch_changes or watch_file."),
            "resource_id": _str(
                "channel.resource_id returned by watch_changes or watch_file."
            ),
        },
        required=("channel_id", "resource_id"),
        destructive=True,
    ),
    _cap(
        "create_update_session",
        "Start a resumable upload that replaces a file's content. Send chunks with upload_chunk.",
        {
            "file_id": _file_ref("ID of the file to overwrite, from list_files."),
            "total_size": {
                "type": "integer",
                "minimum": 1,
                "description": "Size of the new content in bytes.",
            },
            "mime_type": _str("MIME type of the new content."),
            **_WRITE_OPTIONS,
            "use_content_as_indexable_text": _bool(
                "Index the uploaded content as searchable text."
            ),
        },
        required=("file_id", "total_size"),
        scopes=_FILE,
        destructive=True,
    ),
]
