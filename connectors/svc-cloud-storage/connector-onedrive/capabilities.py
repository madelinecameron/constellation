"""OneDrive capability declarations for the ConnectorService contract."""

from typing import Any

SCOPE_FILES_READ = "https://graph.microsoft.com/Files.Read"
SCOPE_FILES_READ_ALL = "https://graph.microsoft.com/Files.Read.All"
SCOPE_FILES_READWRITE = "https://graph.microsoft.com/Files.ReadWrite"
SCOPE_FILES_READWRITE_ALL = "https://graph.microsoft.com/Files.ReadWrite.All"
SCOPE_OFFLINE = "offline_access"

_READ = [SCOPE_FILES_READ, SCOPE_OFFLINE]
_RW = [SCOPE_FILES_READWRITE, SCOPE_OFFLINE]
_RW_ALL = [SCOPE_FILES_READWRITE_ALL, SCOPE_OFFLINE]
_READ_ALL = [SCOPE_FILES_READ_ALL, SCOPE_OFFLINE]


_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_FILES_READ,
        "label": "Read your OneDrive files",
        "capabilities": [
            "onedrive.list_children",
            "onedrive.get_item",
            "onedrive.download",
            "onedrive.search",
            "onedrive.delta",
            "onedrive.get_drive",
            "onedrive.list_drives",
            "onedrive.get_special_folder",
            "onedrive.list_followed",
            "onedrive.list_activities",
            "onedrive.preview_item",
            "onedrive.list_thumbnails",
            "onedrive.follow_item",
            "onedrive.unfollow_item",
            "onedrive.get_item_analytics",
            "onedrive.get_activities_by_interval",
            "onedrive.list_versions",
            "onedrive.get_version",
            "onedrive.download_version",
            "onedrive.list_permissions",
            "onedrive.get_permission",
            "onedrive.list_bundles",
            "onedrive.get_bundle",
            "onedrive.create_subscription",
            "onedrive.list_subscriptions",
            "onedrive.get_subscription",
            "onedrive.renew_subscription",
            "onedrive.delete_subscription",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_FILES_READWRITE,
        "label": "Modify, upload, share, and delete OneDrive files",
        "capabilities": [
            "onedrive.create_folder",
            "onedrive.upload_small",
            "onedrive.create_upload_session",
            "onedrive.upload_chunk",
            "onedrive.cancel_upload_session",
            "onedrive.delete_item",
            "onedrive.move_item",
            "onedrive.create_share_link",
            "onedrive.copy_item",
            "onedrive.get_copy_status",
            "onedrive.upload_from_url",
            "onedrive.update_item",
            "onedrive.update_content",
            "onedrive.checkout_item",
            "onedrive.checkin_item",
            "onedrive.discard_checkout",
            "onedrive.restore_version",
            "onedrive.update_permission",
            "onedrive.delete_permission",
            "onedrive.revoke_grants",
            "onedrive.invite",
            "onedrive.get_shared_item",
            "onedrive.grant_share_access",
            "onedrive.create_bundle",
            "onedrive.add_to_bundle",
            "onedrive.remove_from_bundle",
            "onedrive.update_bundle",
            "onedrive.delete_bundle",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_FILES_READWRITE_ALL,
        "label": "Modify all files you can access and restore deleted items",
        "capabilities": [
            "onedrive.restore_item",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_FILES_READ_ALL,
        "label": "Read all files you can access and watch work or school drives",
        "capabilities": [
            "onedrive.search_all",
            "onedrive.create_subscription",
            "onedrive.list_subscriptions",
            "onedrive.get_subscription",
            "onedrive.renew_subscription",
            "onedrive.delete_subscription",
        ],
        "default": False,
    },
]


def _ref(description: str, source: str, value_path: str, label_path: str) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
    }


def _str(description: str, **extra: Any) -> dict:
    return {"type": "string", "description": description, **extra}


def _bool(description: str, **extra: Any) -> dict:
    return {"type": "boolean", "description": description, **extra}


def _top(default: int = 50) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 200,
        "default": default,
        "description": "Maximum results per page.",
    }


def _item_ref(description: str = "Drive item ID from list_children.") -> dict:
    return _ref(
        description, "onedrive.list_children", "$.items[*].id", "$.items[*].name"
    )


def _drive_ref(
    description: str = "Drive ID from list_drives. Defaults to your own OneDrive.",
) -> dict:
    return _ref(
        description, "onedrive.list_drives", "$.drives[*].id", "$.drives[*].name"
    )


def _version_ref() -> dict:
    return _ref(
        "Version ID from list_versions.",
        "onedrive.list_versions",
        "$.versions[*].id",
        "$.versions[*].modified_at",
    )


def _permission_ref() -> dict:
    return _ref(
        "Permission ID from list_permissions.",
        "onedrive.list_permissions",
        "$.permissions[*].id",
        "$.permissions[*].id",
    )


def _emails(description: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": description}


def _roles(description: str, values: tuple = ("read", "write")) -> dict:
    return {
        "type": "array",
        "items": {"type": "string", "enum": list(values)},
        "description": description,
    }


_SHARE_TARGET = {
    "share_url": _str("Sharing link URL someone sent you."),
    "share_id": _str(
        "Share ID, such as share_id from create_share_link or a permission."
    ),
}


def _bundle_ref() -> dict:
    return _ref(
        "Bundle or album ID from list_bundles.",
        "onedrive.list_bundles",
        "$.bundles[*].id",
        "$.bundles[*].name",
    )


def _subscription_ref() -> dict:
    return _ref(
        "Subscription ID from list_subscriptions.",
        "onedrive.list_subscriptions",
        "$.subscriptions[*].id",
        "$.subscriptions[*].resource",
    )


_NEXT_LINK = _str(
    "nextLink URL from a prior response. Other listing params are ignored."
)

_ITEM_PATH_PROPS = {
    "item_id": {"type": "string", "description": "Drive item ID"},
    "path": {"type": "string", "description": "Drive path like /Documents/notes.md"},
    "drive_id": _drive_ref(),
}

_ITEM_TARGET = {
    "item_id": _item_ref(),
    "path": _str("Drive path like /Documents/notes.md, used when item_id is not set."),
    "drive_id": _drive_ref(),
}


CAPABILITIES = [
    {
        "capability_id": "onedrive.list_children",
        "provider": "onedrive",
        "description": "List files and folders inside a folder (or root)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_PATH_PROPS,
                "top": _top(),
                "select": _str(
                    "Comma-separated driveItem fields to return, like id,name,size."
                ),
                "orderby": _str("Sort order, like name or lastModifiedDateTime desc."),
                "next_link": {
                    "type": "string",
                    "description": "Absolute @odata.nextLink from a prior response; when set, other listing params are ignored",
                },
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_item",
        "provider": "onedrive",
        "description": "Fetch a single drive item by ID or path",
        "parameter_schema": {
            "type": "object",
            "properties": _ITEM_PATH_PROPS,
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.search",
        "provider": "onedrive",
        "description": "Search the drive for items matching a query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": _str(
                    "Text to match against file names, metadata, and content."
                ),
                "item_id": _item_ref(
                    "Folder to search within, from list_children. Defaults to the root."
                ),
                "path": _str(
                    "Folder path to search within, used when item_id is not set."
                ),
                "drive_id": _drive_ref(),
                "top": _top(),
                "next_link": {
                    "type": "string",
                    "description": "Absolute @odata.nextLink from a prior response; when set, query is not required",
                },
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.search_all",
        "provider": "onedrive",
        "description": "Search files in every drive you can access, including shared (work or school)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": _str("Search text. KQL works too, like budget filetype:xlsx."),
                "top": _top(25),
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Results to skip. Use next_offset from a prior response.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": _READ_ALL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.create_folder",
        "provider": "onedrive",
        "description": "Create a folder under a parent.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _str("Name of the new folder."),
                "parent_id": _str(
                    "Parent folder ID from list_children. Defaults to the drive root."
                ),
                "parent_path": {
                    "type": "string",
                    "description": "Parent folder path like /Documents. Defaults to drive root.",
                },
                "drive_id": _drive_ref(),
                "conflict_behavior": {
                    "type": "string",
                    "enum": ["fail", "rename", "replace"],
                    "default": "fail",
                    "description": "What to do if the name is already taken.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.upload_small",
        "provider": "onedrive",
        "description": (
            "Upload a file <=4 MiB in one call. Use create_upload_session + "
            "upload_chunk for larger files."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _str("File name to create, like notes.txt."),
                "content_b64": {
                    "type": "string",
                    "description": "Base64-encoded file bytes",
                },
                "parent_id": _str(
                    "Parent folder ID from list_children. Defaults to the drive root."
                ),
                "parent_path": _str(
                    "Parent folder path like /Documents, used when parent_id is not set."
                ),
                "drive_id": _drive_ref(),
                "conflict_behavior": _str(
                    "What to do if the name is already taken. OneDrive replaces by default.",
                    enum=["fail", "rename", "replace"],
                ),
            },
            "required": ["name", "content_b64"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.create_upload_session",
        "provider": "onedrive",
        "description": (
            "Open a resumable upload session. Returns an uploadUrl for "
            "subsequent upload_chunk calls."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _str("File name to create, like video.mp4."),
                "parent_id": _str(
                    "Parent folder ID from list_children. Defaults to the drive root."
                ),
                "parent_path": _str(
                    "Parent folder path like /Documents, used when parent_id is not set."
                ),
                "drive_id": _drive_ref(),
                "conflict_behavior": {
                    "type": "string",
                    "enum": ["fail", "rename", "replace"],
                    "default": "fail",
                    "description": "What to do if the name is already taken.",
                },
                "description": _str("Item description. Personal OneDrive only."),
                "file_system_info": {
                    "type": "object",
                    "description": "Client timestamps: createdDateTime and lastModifiedDateTime.",
                },
                "defer_commit": {
                    "type": "boolean",
                    "description": "If true, upload completes in a separate commit step",
                },
            },
            "required": ["name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.upload_chunk",
        "provider": "onedrive",
        "description": (
            "Upload one chunk to an upload session; uploading=false and the item "
            "come back on the last chunk"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "upload_url": _str("upload_url returned by create_upload_session."),
                "content_b64": _str(
                    "Chunk bytes, base64-encoded. Non-final chunks must be multiples of 320 KiB."
                ),
                "start_offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Byte offset of this chunk within the full file",
                },
                "total_size": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Total file size in bytes",
                },
            },
            "required": [
                "upload_url",
                "content_b64",
                "start_offset",
                "total_size",
            ],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.cancel_upload_session",
        "provider": "onedrive",
        "description": ("Abort a pending upload session."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "upload_url": _str("upload_url returned by create_upload_session."),
            },
            "required": ["upload_url"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.download",
        "provider": "onedrive",
        "description": "Download a file's bytes (returned base64-encoded)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_PATH_PROPS,
                "name": {
                    "type": "string",
                    "description": "Optional filename echoed in the response",
                },
                "format": _str(
                    "Convert the file to this format on download.",
                    enum=["pdf", "html", "jpg", "glb"],
                ),
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.delete_item",
        "provider": "onedrive",
        "description": "Delete a drive item.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_PATH_PROPS,
                "permanent": _bool(
                    "Skip the recycle bin and delete for good. Cannot be undone.",
                    default=False,
                ),
            },
            "required": [],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.move_item",
        "provider": "onedrive",
        "description": ("Move and/or rename a drive item."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_PATH_PROPS,
                "new_name": _str("New name for the item."),
                "parent_id": _str("Destination folder ID from list_children."),
                "parent_path": _str(
                    "Destination folder path like /Archive, used when parent_id is not set."
                ),
            },
            "required": [],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.create_share_link",
        "provider": "onedrive",
        "description": "Create a sharing link for a drive item",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_PATH_PROPS,
                "type": {
                    "type": "string",
                    "enum": ["view", "edit", "embed"],
                    "default": "view",
                    "description": "What the link lets people do.",
                },
                "scope": {
                    "type": "string",
                    "enum": ["anonymous", "organization", "users"],
                    "default": "anonymous",
                    "description": "Who can use the link.",
                },
                "password": _str(
                    "Password required to open the link. Personal OneDrive only."
                ),
                "expiration_datetime": _str(
                    "When the link stops working, ISO 8601 like 2026-12-31T00:00:00Z."
                ),
                "recipients": _emails(
                    "Email addresses allowed to use a users-scope link."
                ),
                "retain_inherited_permissions": _bool(
                    "Keep inherited permissions when the link breaks inheritance."
                ),
            },
            "required": [],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.delta",
        "provider": "onedrive",
        "description": "Incremental sync of drive items via Graph delta query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "delta_link": _str(
                    "next_delta_link from a prior delta response. Omit for a full first sync."
                ),
                "token": _str(
                    "Use latest to get only a fresh delta_link, or a timestamp to start from."
                ),
                "drive_id": _drive_ref(),
                "item_id": _item_ref(
                    "Folder to sync, from list_children. Personal OneDrive only."
                ),
                "path": _str("Folder path to sync, used when item_id is not set."),
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_drive",
        "provider": "onedrive",
        "description": "Get drive metadata: owner, type, and storage quota",
        "parameter_schema": {
            "type": "object",
            "properties": {"drive_id": _drive_ref()},
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.list_drives",
        "provider": "onedrive",
        "description": "List the drives available to you",
        "parameter_schema": {
            "type": "object",
            "properties": {"next_link": _NEXT_LINK},
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_special_folder",
        "provider": "onedrive",
        "description": "Get a special folder such as Documents or Photos by its name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _str(
                    "Special folder name.",
                    enum=[
                        "documents",
                        "photos",
                        "cameraroll",
                        "approot",
                        "music",
                        "recordings",
                    ],
                ),
                "drive_id": _drive_ref(),
            },
            "required": ["name"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.list_followed",
        "provider": "onedrive",
        "description": "List items you follow (OneDrive for work or school only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "drive_id": _drive_ref(),
                "top": _top(),
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.list_activities",
        "provider": "onedrive",
        "description": (
            "List recent activity on a drive or item (OneDrive for work or school only)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.copy_item",
        "provider": "onedrive",
        "description": (
            "Copy a file or folder. Runs in the background; poll get_copy_status "
            "with the returned monitor_url"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "parent_id": _item_ref("Destination folder ID from list_children."),
                "parent_drive_id": _drive_ref(
                    "Destination drive ID from list_drives. Needed to copy into another drive."
                ),
                "name": _str("New name for the copy. Defaults to the original name."),
                "conflict_behavior": _str(
                    "What to do if the name is taken. Not supported on personal OneDrive.",
                    enum=["fail", "replace", "rename"],
                ),
                "children_only": _bool(
                    "Copy only the folder's contents, not the folder."
                ),
                "include_all_version_history": _bool(
                    "Copy every version of the file, not just the latest."
                ),
            },
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_copy_status",
        "provider": "onedrive",
        "description": "Check progress of a copy started with copy_item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "monitor_url": _str(
                    "monitor_url returned by copy_item or upload_from_url."
                ),
            },
            "required": ["monitor_url"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.upload_from_url",
        "provider": "onedrive",
        "description": (
            "Have OneDrive fetch a public URL into a folder (personal only); "
            "poll get_copy_status"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_url": _str("Public http or https URL OneDrive should fetch."),
                "name": _str("File name to create, like photo.jpg."),
                "parent_id": _item_ref(
                    "Destination folder ID from list_children. Defaults to the root."
                ),
                "parent_path": _str(
                    "Destination folder path like /Pictures, used when parent_id is not set."
                ),
                "drive_id": _drive_ref(),
            },
            "required": ["source_url", "name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.update_item",
        "provider": "onedrive",
        "description": "Rename an item or change its description or file timestamps",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "name": _str("New file or folder name."),
                "description": _str("Item description. Personal OneDrive only."),
                "created_at": _str(
                    "Client created time, ISO 8601 like 2026-01-31T09:00:00Z."
                ),
                "modified_at": _str(
                    "Client modified time, ISO 8601 like 2026-01-31T09:00:00Z."
                ),
                "if_match": _str(
                    "Only update if the item etag still matches this value."
                ),
            },
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.update_content",
        "provider": "onedrive",
        "description": "Replace an existing file's contents in one call (up to 4 MiB)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "content_b64": _str("New file bytes, base64-encoded."),
                "if_match": _str(
                    "Only replace if the item etag still matches this value."
                ),
            },
            "required": ["content_b64"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.restore_item",
        "provider": "onedrive",
        "description": "Restore a deleted item from the recycle bin (personal OneDrive only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": _str(
                    "ID of the deleted item, from delta or an earlier listing."
                ),
                "parent_id": _item_ref(
                    "Folder to restore into. Defaults to the original."
                ),
                "name": _str("New name for the restored item."),
            },
            "required": ["item_id"],
        },
        "required_scopes": _RW_ALL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.preview_item",
        "provider": "onedrive",
        "description": (
            "Get short-lived embeddable preview URLs for an item (work or school only)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "page": _str("Page number to open the preview at."),
                "zoom": {"type": "number", "description": "Zoom level to open at."},
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.list_thumbnails",
        "provider": "onedrive",
        "description": "List thumbnail image URLs for an item",
        "parameter_schema": {"type": "object", "properties": _ITEM_TARGET},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.follow_item",
        "provider": "onedrive",
        "description": "Follow an item (work or school only)",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": _ITEM_TARGET},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.unfollow_item",
        "provider": "onedrive",
        "description": "Stop following an item (work or school only)",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": _ITEM_TARGET},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.checkout_item",
        "provider": "onedrive",
        "description": "Check out a file so others cannot edit it (work or school only)",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": _ITEM_TARGET},
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.checkin_item",
        "provider": "onedrive",
        "description": "Check in a checked-out file (work or school only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "comment": _str("Check-in comment shown in version history."),
                "check_in_as": _str(
                    "Publish the version after check-in.",
                    enum=["published", "unspecified"],
                ),
            },
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.discard_checkout",
        "provider": "onedrive",
        "description": "Discard a checkout and its unsaved changes (work or school only)",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": _ITEM_TARGET},
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_item_analytics",
        "provider": "onedrive",
        "description": "Get view counts for an item (work or school only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "period": _str(
                    "Time window for the counts.",
                    enum=["all_time", "last_seven_days"],
                    default="all_time",
                ),
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_activities_by_interval",
        "provider": "onedrive",
        "description": (
            "Get activity counts for an item split by day, week, or month "
            "(work or school only)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "start": _str("Start date, ISO 8601 like 2026-01-01."),
                "end": _str("End date, ISO 8601 like 2026-01-31."),
                "interval": _str(
                    "Bucket size.", enum=["day", "week", "month"], default="day"
                ),
                "next_link": _NEXT_LINK,
            },
            "required": ["start", "end"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.list_versions",
        "provider": "onedrive",
        "description": "List previous versions of a file",
        "parameter_schema": {
            "type": "object",
            "properties": {**_ITEM_TARGET, "next_link": _NEXT_LINK},
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_version",
        "provider": "onedrive",
        "description": "Get one version of a file",
        "parameter_schema": {
            "type": "object",
            "properties": {**_ITEM_TARGET, "version_id": _version_ref()},
            "required": ["version_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.download_version",
        "provider": "onedrive",
        "description": "Download the bytes of a previous file version (returned base64-encoded)",
        "parameter_schema": {
            "type": "object",
            "properties": {**_ITEM_TARGET, "version_id": _version_ref()},
            "required": ["version_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.restore_version",
        "provider": "onedrive",
        "description": "Make a previous version the current version of a file",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {**_ITEM_TARGET, "version_id": _version_ref()},
            "required": ["version_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.list_permissions",
        "provider": "onedrive",
        "description": "List who has access to an item and through which links",
        "parameter_schema": {
            "type": "object",
            "properties": {**_ITEM_TARGET, "next_link": _NEXT_LINK},
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_permission",
        "provider": "onedrive",
        "description": "Get one sharing permission on an item",
        "parameter_schema": {
            "type": "object",
            "properties": {**_ITEM_TARGET, "permission_id": _permission_ref()},
            "required": ["permission_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.update_permission",
        "provider": "onedrive",
        "description": "Change the role of a sharing permission",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "permission_id": _permission_ref(),
                "roles": {
                    **_roles(
                        "New roles for this permission.", ("read", "write", "owner")
                    ),
                    "minItems": 1,
                },
            },
            "required": ["permission_id", "roles"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.delete_permission",
        "provider": "onedrive",
        "description": "Remove a sharing permission or link from an item",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {**_ITEM_TARGET, "permission_id": _permission_ref()},
            "required": ["permission_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.revoke_grants",
        "provider": "onedrive",
        "description": "Remove specific people from a users-scoped sharing link (work or school only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "permission_id": _permission_ref(),
                "emails": _emails("Email addresses to remove from the link."),
            },
            "required": ["permission_id", "emails"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.invite",
        "provider": "onedrive",
        "description": "Share an item with people by email, optionally sending an invite",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_ITEM_TARGET,
                "emails": _emails("Email addresses to share with."),
                "roles": _roles("Access to grant. Defaults to read."),
                "message": _str("Message included in the invitation email."),
                "require_sign_in": _bool(
                    "Recipients must sign in to open the item.", default=True
                ),
                "send_invitation": _bool(
                    "Send an invitation email. When false, only the link is created.",
                    default=True,
                ),
                "expiration_datetime": _str(
                    "When access ends, ISO 8601 like 2026-12-31T00:00:00Z."
                ),
                "password": _str(
                    "Password for the shared link. Personal OneDrive only."
                ),
                "retain_inherited_permissions": _bool(
                    "Keep inherited permissions when sharing breaks inheritance."
                ),
            },
            "required": ["emails"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_shared_item",
        "provider": "onedrive",
        "description": "Open an item from a sharing link or share ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_SHARE_TARGET,
                "redeem": _bool(
                    "Redeem the link for this request if you do not already have access."
                ),
            },
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.grant_share_access",
        "provider": "onedrive",
        "description": "Give people access to an item through an existing sharing link",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_SHARE_TARGET,
                "emails": _emails("Email addresses to grant access to."),
                "roles": _roles("Access to grant. Defaults to read."),
            },
            "required": ["emails"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.list_bundles",
        "provider": "onedrive",
        "description": "List bundles and photo albums (personal OneDrive only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "albums_only": _bool("Return only photo albums."),
                "top": _top(),
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_bundle",
        "provider": "onedrive",
        "description": "Get a bundle or album, optionally with its items (personal OneDrive only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bundle_id": _bundle_ref(),
                "include_children": _bool("Also return the items in the bundle."),
            },
            "required": ["bundle_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.create_bundle",
        "provider": "onedrive",
        "description": "Group items into a new bundle or photo album (personal OneDrive only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _str("Name of the new bundle."),
                "item_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "IDs of items to include, from list_children.",
                },
                "album": _bool("Create a photo album instead of a plain bundle."),
                "conflict_behavior": _str(
                    "What to do if the name is taken.",
                    enum=["fail", "rename", "replace"],
                    default="fail",
                ),
            },
            "required": ["name", "item_ids"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.add_to_bundle",
        "provider": "onedrive",
        "description": "Add an item to a bundle (personal OneDrive only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"bundle_id": _bundle_ref(), "item_id": _item_ref()},
            "required": ["bundle_id", "item_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.remove_from_bundle",
        "provider": "onedrive",
        "description": "Remove an item from a bundle without deleting it (personal OneDrive only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bundle_id": _bundle_ref(),
                "item_id": _str("ID of the item to remove, from get_bundle children."),
            },
            "required": ["bundle_id", "item_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.update_bundle",
        "provider": "onedrive",
        "description": "Rename a bundle (personal OneDrive only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bundle_id": _bundle_ref(),
                "name": _str("New name for the bundle."),
            },
            "required": ["bundle_id", "name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.delete_bundle",
        "provider": "onedrive",
        "description": "Delete a bundle. The items in it are kept (personal OneDrive only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"bundle_id": _bundle_ref()},
            "required": ["bundle_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.create_subscription",
        "provider": "onedrive",
        "description": "Webhook on file changes under the drive root or a folder",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "notification_url": _str(
                    "Your https endpoint. It must answer Graph's validation request."
                ),
                "expiration_datetime": _str(
                    "When the subscription ends, ISO 8601. At most about 29 days out."
                ),
                "item_id": _item_ref(
                    "Folder to watch, from list_children. Defaults to the drive root."
                ),
                "drive_id": _drive_ref(),
                "client_state": _str(
                    "Secret Graph echoes in each notification so you can verify it."
                ),
                "include_security_webhooks": _bool(
                    "Also notify on permission changes. Work or school only."
                ),
            },
            "required": ["notification_url", "expiration_datetime"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.list_subscriptions",
        "provider": "onedrive",
        "description": "List active drive change subscriptions",
        "parameter_schema": {
            "type": "object",
            "properties": {"next_link": _NEXT_LINK},
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.get_subscription",
        "provider": "onedrive",
        "description": "Get one drive change subscription",
        "parameter_schema": {
            "type": "object",
            "properties": {"subscription_id": _subscription_ref()},
            "required": ["subscription_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.renew_subscription",
        "provider": "onedrive",
        "description": "Extend a drive change subscription before it expires",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": _subscription_ref(),
                "expiration_datetime": _str(
                    "New end time, ISO 8601 like 2026-12-01T00:00:00Z."
                ),
            },
            "required": ["subscription_id", "expiration_datetime"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "onedrive.delete_subscription",
        "provider": "onedrive",
        "description": "Stop a drive change subscription",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"subscription_id": _subscription_ref()},
            "required": ["subscription_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
]
