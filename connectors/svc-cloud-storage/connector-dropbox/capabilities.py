"""Dropbox connector capability declarations."""

CAPABILITIES = [
    {
        "capability_id": "dropbox.list_folder",
        "provider": "dropbox",
        "description": "List files and folders in a Dropbox directory",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Folder path (empty string or '/' for root)",
                    "default": "",
                },
                "recursive": {
                    "type": "boolean",
                    "description": "List contents recursively",
                    "default": False,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 2000,
                    "default": 100,
                    "description": "Maximum number of entries to return",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, other listing params are ignored",
                },
            },
        },
        "required_scopes": ["files.metadata.read"],
        "scope_options": [
            {
                "scope": "files.metadata.read",
                "label": "Read file and folder metadata",
                "capabilities": [
                    "dropbox.list_folder",
                    "dropbox.get_metadata",
                    "dropbox.search",
                    "dropbox.get_latest_cursor",
                    "dropbox.list_folder_longpoll",
                    "dropbox.list_revisions",
                    "dropbox.get_tags",
                    "dropbox.get_paper_doc_metadata",
                    "dropbox.list_property_templates",
                    "dropbox.get_property_template",
                    "dropbox.search_properties",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "dropbox.create_folder",
        "provider": "dropbox",
        "description": "Create a new folder in Dropbox.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the folder to create",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": False,
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.write"],
        "scope_options": [
            {
                "scope": "files.content.write",
                "label": "Create, modify, and delete files and folders",
                "capabilities": [
                    "dropbox.create_folder",
                    "dropbox.upload",
                    "dropbox.delete",
                    "dropbox.move",
                    "dropbox.copy",
                    "dropbox.restore",
                    "dropbox.create_folder_batch",
                    "dropbox.check_create_folder_batch",
                    "dropbox.delete_batch",
                    "dropbox.check_delete_batch",
                    "dropbox.copy_batch",
                    "dropbox.check_copy_batch",
                    "dropbox.move_batch",
                    "dropbox.check_move_batch",
                    "dropbox.get_copy_reference",
                    "dropbox.save_copy_reference",
                    "dropbox.get_temporary_upload_link",
                    "dropbox.save_url",
                    "dropbox.check_save_url_job",
                    "dropbox.lock_files",
                    "dropbox.unlock_files",
                    "dropbox.create_paper_doc",
                    "dropbox.update_paper_doc",
                    "dropbox.upload_session_start",
                    "dropbox.upload_session_append",
                    "dropbox.upload_session_append_batch",
                    "dropbox.upload_session_finish",
                    "dropbox.upload_session_start_batch",
                    "dropbox.upload_session_finish_batch",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "dropbox.get_metadata",
        "provider": "dropbox",
        "description": "Get metadata for a file or folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the file or folder",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.delete",
        "provider": "dropbox",
        "description": "Delete a file or folder from Dropbox (30-day undelete window).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the file or folder to delete",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.move",
        "provider": "dropbox",
        "description": "Move a file or folder to a new location.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_path": {
                    "type": "string",
                    "description": "Current path of the file or folder",
                },
                "to_path": {
                    "type": "string",
                    "description": "New path for the file or folder",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": False,
                },
            },
            "required": ["from_path", "to_path"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.copy",
        "provider": "dropbox",
        "description": "Copy a file or folder to a new location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_path": {
                    "type": "string",
                    "description": "Path of the file or folder to copy",
                },
                "to_path": {
                    "type": "string",
                    "description": "Destination path for the copy",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": False,
                },
            },
            "required": ["from_path", "to_path"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.search",
        "provider": "dropbox",
        "description": "Search for files and folders in Dropbox",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query string; required unless cursor is set",
                },
                "path": {
                    "type": "string",
                    "description": "Scope search to this folder path",
                    "default": "",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                    "description": "Maximum number of results to return",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, other params are ignored",
                },
            },
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.upload",
        "provider": "dropbox",
        "description": "Upload a file to Dropbox (up to 150MB).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Destination path including filename",
                },
                "content": {
                    "type": "string",
                    "description": "File content as a UTF-8 string, or base64 when content_encoding is base64",
                },
                "content_encoding": {
                    "type": "string",
                    "enum": ["utf-8", "base64"],
                    "default": "utf-8",
                    "description": "How content is encoded; use base64 for binary files",
                },
                "mode": {
                    "type": "string",
                    "enum": ["add", "overwrite"],
                    "default": "add",
                    "description": "Write mode: 'add' fails on conflict, 'overwrite' replaces",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": True,
                },
            },
            "required": ["path", "content"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.download",
        "provider": "dropbox",
        "description": "Download a file from Dropbox",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the file to download",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.read"],
        "scope_options": [
            {
                "scope": "files.content.read",
                "label": "Read file content",
                "capabilities": [
                    "dropbox.download",
                    "dropbox.download_zip",
                    "dropbox.get_temporary_link",
                    "dropbox.get_thumbnail",
                    "dropbox.get_thumbnail_batch",
                    "dropbox.get_preview",
                    "dropbox.export",
                    "dropbox.get_file_locks",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "dropbox.download_zip",
        "provider": "dropbox",
        "description": "Download a folder as a zip file. Best for small folders; the zip is returned inline.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Folder path or ID (id:...) from list_folder",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.read"],
    },
    {
        "capability_id": "dropbox.get_current_account",
        "provider": "dropbox",
        "description": "Get the connected user's Dropbox account profile",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["account_info.read"],
        "scope_options": [
            {
                "scope": "account_info.read",
                "label": "Read account profile and storage usage",
                "capabilities": [
                    "dropbox.get_current_account",
                    "dropbox.get_space_usage",
                    "dropbox.get_features",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "dropbox.get_space_usage",
        "provider": "dropbox",
        "description": "Get the connected user's used and allocated storage space",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["account_info.read"],
    },
    {
        "capability_id": "dropbox.get_features",
        "provider": "dropbox",
        "description": "Check which optional Dropbox features are enabled for the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "features": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "paper_as_files",
                            "file_locking",
                            "team_shared_dropbox",
                            "distinct_member_home",
                        ],
                    },
                    "description": "Features to look up; defaults to paper_as_files and file_locking",
                },
            },
        },
        "required_scopes": ["account_info.read"],
    },
    {
        "capability_id": "dropbox.get_account",
        "provider": "dropbox",
        "description": "Get the public profile of another Dropbox account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID (dbid:...) from a sharing member or file metadata",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.get_account_batch",
        "provider": "dropbox",
        "description": "Get public profiles for several Dropbox accounts at once",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 300,
                    "description": "Account IDs (dbid:...) from sharing members or file metadata",
                },
            },
            "required": ["account_ids"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.set_profile_photo",
        "provider": "dropbox",
        "description": "Set the connected user's profile photo (max 10 MB, at least 128x128).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "photo_base64": {
                    "type": "string",
                    "description": "Image file bytes encoded as base64",
                },
            },
            "required": ["photo_base64"],
        },
        "required_scopes": ["account_info.write"],
        "scope_options": [
            {
                "scope": "account_info.write",
                "label": "Change the account profile photo",
                "capabilities": [
                    "dropbox.set_profile_photo",
                    "dropbox.delete_profile_photo",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "dropbox.delete_profile_photo",
        "provider": "dropbox",
        "description": "Remove the connected user's profile photo.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["account_info.write"],
    },
    {
        "capability_id": "dropbox.delete_manual_contacts",
        "provider": "dropbox",
        "description": "Delete every contact the user added by hand to Dropbox.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["contacts.write"],
        "scope_options": [
            {
                "scope": "contacts.write",
                "label": "Delete manually added contacts",
                "capabilities": [
                    "dropbox.delete_manual_contacts",
                    "dropbox.delete_manual_contacts_batch",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "dropbox.delete_manual_contacts_batch",
        "provider": "dropbox",
        "description": "Delete specific manually added contacts by email address.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_addresses": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Email addresses of the contacts to delete",
                },
            },
            "required": ["email_addresses"],
        },
        "required_scopes": ["contacts.write"],
    },
    {
        "capability_id": "dropbox.get_latest_cursor",
        "provider": "dropbox",
        "description": "Get a folder cursor to pass to list_folder later to see only new changes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Folder path to watch (empty string or '/' for root)",
                    "default": "",
                },
                "recursive": {
                    "type": "boolean",
                    "description": "Include changes in subfolders",
                    "default": False,
                },
                "include_deleted": {
                    "type": "boolean",
                    "description": "Include deleted entries in later change listings",
                    "default": False,
                },
            },
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.list_folder_longpoll",
        "provider": "dropbox",
        "description": "Wait for changes after a folder cursor. If changes is true, call list_folder with it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cursor": {
                    "type": "string",
                    "description": "Cursor from get_latest_cursor or list_folder",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 30,
                    "maximum": 480,
                    "default": 30,
                    "description": "Seconds to wait; Dropbox may add up to 90 seconds",
                },
            },
            "required": ["cursor"],
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.list_revisions",
        "provider": "dropbox",
        "description": "List previous revisions of a file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "File path or ID (id:...) from list_folder or get_metadata",
                },
                "mode": {
                    "type": "string",
                    "enum": ["path", "id"],
                    "default": "path",
                    "description": "'path' lists revisions at this path; 'id' follows the file across moves",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                    "description": "Maximum number of revisions to return",
                },
                "before_rev": {
                    "type": "string",
                    "description": "Only return revisions older than this rev from a prior response",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.restore",
        "provider": "dropbox",
        "description": "Restore a file to a previous revision.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to restore the file to",
                },
                "rev": {
                    "type": "string",
                    "description": "Revision to restore, from list_revisions",
                },
            },
            "required": ["path", "rev"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.permanently_delete",
        "provider": "dropbox",
        "description": "Permanently delete a file or folder. This cannot be undone.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the file or folder to erase",
                },
                "parent_rev": {
                    "type": "string",
                    "description": "Only delete if the file's current rev matches this value",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.permanent_delete"],
        "scope_options": [
            {
                "scope": "files.permanent_delete",
                "label": "Permanently delete files and folders",
                "capabilities": ["dropbox.permanently_delete"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "dropbox.create_folder_batch",
        "provider": "dropbox",
        "description": "Create several folders at once; may return a job ID to poll.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10000,
                    "description": "Paths of the folders to create",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": False,
                },
                "force_async": {
                    "type": "boolean",
                    "description": "Always run as a background job and return a job ID",
                    "default": False,
                },
            },
            "required": ["paths"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.check_create_folder_batch",
        "provider": "dropbox",
        "description": "Check the status of a create_folder_batch job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "async_job_id": {
                    "type": "string",
                    "description": "Job ID returned by create_folder_batch",
                },
            },
            "required": ["async_job_id"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.delete_batch",
        "provider": "dropbox",
        "description": "Delete several files or folders at once (30-day undelete window).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 1000,
                    "description": "Paths or IDs of the files or folders to delete",
                },
            },
            "required": ["paths"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.check_delete_batch",
        "provider": "dropbox",
        "description": "Check the status of a delete_batch job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "async_job_id": {
                    "type": "string",
                    "description": "Job ID returned by delete_batch",
                },
            },
            "required": ["async_job_id"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.copy_batch",
        "provider": "dropbox",
        "description": "Copy several files or folders at once; may return a job ID to poll.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entries": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1000,
                    "items": {
                        "type": "object",
                        "properties": {
                            "from_path": {
                                "type": "string",
                                "description": "Path of the file or folder to copy",
                            },
                            "to_path": {
                                "type": "string",
                                "description": "Destination path for the copy",
                            },
                        },
                        "required": ["from_path", "to_path"],
                    },
                    "description": "Source and destination path pairs",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": False,
                },
            },
            "required": ["entries"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.check_copy_batch",
        "provider": "dropbox",
        "description": "Check the status of a copy_batch job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "async_job_id": {
                    "type": "string",
                    "description": "Job ID returned by copy_batch",
                },
            },
            "required": ["async_job_id"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.move_batch",
        "provider": "dropbox",
        "description": "Move several files or folders at once; may return a job ID to poll.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entries": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1000,
                    "items": {
                        "type": "object",
                        "properties": {
                            "from_path": {
                                "type": "string",
                                "description": "Current path of the file or folder",
                            },
                            "to_path": {
                                "type": "string",
                                "description": "New path for the file or folder",
                            },
                        },
                        "required": ["from_path", "to_path"],
                    },
                    "description": "Source and destination path pairs",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": False,
                },
                "allow_ownership_transfer": {
                    "type": "boolean",
                    "description": "Allow moves that change who owns the content",
                    "default": False,
                },
            },
            "required": ["entries"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.check_move_batch",
        "provider": "dropbox",
        "description": "Check the status of a move_batch job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "async_job_id": {
                    "type": "string",
                    "description": "Job ID returned by move_batch",
                },
            },
            "required": ["async_job_id"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.get_copy_reference",
        "provider": "dropbox",
        "description": "Get a copy reference that lets another Dropbox account copy this file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the file or folder",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.save_copy_reference",
        "provider": "dropbox",
        "description": "Save a copy reference from another account into this Dropbox.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "copy_reference": {
                    "type": "string",
                    "description": "Copy reference returned by get_copy_reference",
                },
                "path": {
                    "type": "string",
                    "description": "Destination path in this Dropbox",
                },
            },
            "required": ["copy_reference", "path"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.get_temporary_link",
        "provider": "dropbox",
        "description": "Get a 4-hour direct download link for a file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the file",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.read"],
    },
    {
        "capability_id": "dropbox.get_temporary_upload_link",
        "provider": "dropbox",
        "description": "Get a one-time link that lets anyone upload a file to a set path.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Destination path including filename",
                },
                "mode": {
                    "type": "string",
                    "enum": ["add", "overwrite"],
                    "default": "add",
                    "description": "Write mode: 'add' fails on conflict, 'overwrite' replaces",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": False,
                },
                "duration": {
                    "type": "number",
                    "minimum": 60,
                    "maximum": 14400,
                    "default": 14400,
                    "description": "Seconds the link stays valid",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.save_url",
        "provider": "dropbox",
        "description": "Have Dropbox download a public URL into a file; returns a job ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Destination path including filename",
                },
                "url": {
                    "type": "string",
                    "description": "Public http or https URL for Dropbox to fetch",
                },
            },
            "required": ["path", "url"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.check_save_url_job",
        "provider": "dropbox",
        "description": "Check the status of a save_url job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "async_job_id": {
                    "type": "string",
                    "description": "Job ID returned by save_url",
                },
            },
            "required": ["async_job_id"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.get_thumbnail",
        "provider": "dropbox",
        "description": "Get a thumbnail image for a photo or document, base64 encoded",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the image file",
                },
                "format": {
                    "type": "string",
                    "enum": ["jpeg", "png", "webp"],
                    "default": "jpeg",
                    "description": "Image format of the thumbnail",
                },
                "size": {
                    "type": "string",
                    "enum": [
                        "w32h32",
                        "w64h64",
                        "w128h128",
                        "w256h256",
                        "w480h320",
                        "w640h480",
                        "w960h640",
                        "w1024h768",
                        "w2048h1536",
                    ],
                    "default": "w64h64",
                    "description": "Thumbnail size as width x height in pixels",
                },
                "mode": {
                    "type": "string",
                    "enum": ["strict", "bestfit", "fitone_bestfit", "original"],
                    "default": "strict",
                    "description": "How to fit the image to the requested size",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.read"],
    },
    {
        "capability_id": "dropbox.get_thumbnail_batch",
        "provider": "dropbox",
        "description": "Get thumbnails for up to 25 images at once, base64 encoded",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 25,
                    "description": "Paths or IDs of the image files",
                },
                "format": {
                    "type": "string",
                    "enum": ["jpeg", "png", "webp"],
                    "default": "jpeg",
                    "description": "Image format of the thumbnails",
                },
                "size": {
                    "type": "string",
                    "enum": [
                        "w32h32",
                        "w64h64",
                        "w128h128",
                        "w256h256",
                        "w480h320",
                        "w640h480",
                        "w960h640",
                        "w1024h768",
                        "w2048h1536",
                    ],
                    "default": "w64h64",
                    "description": "Thumbnail size as width x height in pixels",
                },
                "mode": {
                    "type": "string",
                    "enum": ["strict", "bestfit", "fitone_bestfit", "original"],
                    "default": "strict",
                    "description": "How to fit each image to the requested size",
                },
            },
            "required": ["paths"],
        },
        "required_scopes": ["files.content.read"],
    },
    {
        "capability_id": "dropbox.get_preview",
        "provider": "dropbox",
        "description": "Get a PDF or HTML preview of a document, base64 encoded",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the document",
                },
                "rev": {
                    "type": "string",
                    "description": "Revision to preview, from list_revisions; defaults to latest",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.read"],
    },
    {
        "capability_id": "dropbox.export",
        "provider": "dropbox",
        "description": "Export a non-downloadable file (such as a Paper doc or gsheet), base64 encoded",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the file to export",
                },
                "export_format": {
                    "type": "string",
                    "description": "Format from the file's export_options in get_metadata; omit for default",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["files.content.read"],
    },
    {
        "capability_id": "dropbox.lock_files",
        "provider": "dropbox",
        "description": "Lock files so other users cannot edit them.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Paths or IDs of the files to lock",
                },
            },
            "required": ["paths"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.unlock_files",
        "provider": "dropbox",
        "description": "Release edit locks on files.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Paths or IDs of the files to unlock",
                },
            },
            "required": ["paths"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.get_file_locks",
        "provider": "dropbox",
        "description": "Get the edit lock status of files",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Paths or IDs of the files to check",
                },
            },
            "required": ["paths"],
        },
        "required_scopes": ["files.content.read"],
    },
    {
        "capability_id": "dropbox.get_tags",
        "provider": "dropbox",
        "description": "Get the tags on files and folders",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Paths of the files or folders",
                },
            },
            "required": ["paths"],
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.add_tag",
        "provider": "dropbox",
        "description": "Add a tag to a file or folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the file or folder",
                },
                "tag_text": {
                    "type": "string",
                    "description": "Tag text: lowercase letters, digits and underscores",
                },
            },
            "required": ["path", "tag_text"],
        },
        "required_scopes": ["files.metadata.write"],
        "scope_options": [
            {
                "scope": "files.metadata.write",
                "label": "Edit tags and custom properties on files",
                "capabilities": [
                    "dropbox.add_tag",
                    "dropbox.remove_tag",
                    "dropbox.add_property_template",
                    "dropbox.update_property_template",
                    "dropbox.remove_property_template",
                    "dropbox.add_properties",
                    "dropbox.overwrite_properties",
                    "dropbox.update_properties",
                    "dropbox.remove_properties",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "dropbox.remove_tag",
        "provider": "dropbox",
        "description": "Remove a tag from a file or folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the file or folder",
                },
                "tag_text": {
                    "type": "string",
                    "description": "Tag text to remove, from get_tags",
                },
            },
            "required": ["path", "tag_text"],
        },
        "required_scopes": ["files.metadata.write"],
    },
    {
        "capability_id": "dropbox.create_paper_doc",
        "provider": "dropbox",
        "description": "Create a Paper document from HTML, Markdown, or plain text.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the new doc, ending in .paper",
                },
                "content": {
                    "type": "string",
                    "description": "Document body in the chosen import format",
                },
                "import_format": {
                    "type": "string",
                    "enum": ["html", "markdown", "plain_text"],
                    "description": "Format of the content",
                },
            },
            "required": ["path", "content", "import_format"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.update_paper_doc",
        "provider": "dropbox",
        "description": "Replace, append to, or prepend to an existing Paper document.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the .paper doc",
                },
                "content": {
                    "type": "string",
                    "description": "Content in the chosen import format",
                },
                "import_format": {
                    "type": "string",
                    "enum": ["html", "markdown", "plain_text"],
                    "description": "Format of the content",
                },
                "doc_update_policy": {
                    "type": "string",
                    "enum": ["update", "overwrite", "prepend", "append"],
                    "default": "update",
                    "description": "How to apply the content to the existing doc",
                },
                "paper_revision": {
                    "type": "integer",
                    "description": "Current doc revision, from a prior create or update; required for 'update'",
                },
            },
            "required": ["path", "content", "import_format"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.get_paper_doc_metadata",
        "provider": "dropbox",
        "description": "Get the title, owner, status, and revision of a Paper doc.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "doc_id": {
                    "type": "string",
                    "description": "Legacy Paper doc ID, from the doc's paper.dropbox.com URL",
                },
                "file_id": {
                    "type": "string",
                    "description": "File ID (id:...) of a .paper file, from list_folder or get_metadata",
                },
            },
            "oneOf": [{"required": ["doc_id"]}, {"required": ["file_id"]}],
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.upload_session_start",
        "provider": "dropbox",
        "description": "Start a chunked upload session for files over 150 MB.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "content": {
                    "type": "string",
                    "description": "First chunk of file bytes, base64 encoded; may be empty",
                    "default": "",
                },
                "close": {
                    "type": "boolean",
                    "description": "Set true if this is the last chunk",
                    "default": False,
                },
                "session_type": {
                    "type": "string",
                    "enum": ["sequential", "concurrent"],
                    "description": "Concurrent sessions allow chunks in any order",
                },
            },
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.upload_session_append",
        "provider": "dropbox",
        "description": "Append a chunk to an upload session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session ID from upload_session_start",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Bytes uploaded so far, from the previous start or append response",
                },
                "content": {
                    "type": "string",
                    "description": "Chunk of file bytes, base64 encoded",
                },
                "close": {
                    "type": "boolean",
                    "description": "Set true if this is the last chunk",
                    "default": False,
                },
            },
            "required": ["session_id", "offset", "content"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.upload_session_append_batch",
        "provider": "dropbox",
        "description": "Append chunks to several upload sessions in one request.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entries": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 500,
                    "items": {
                        "type": "object",
                        "properties": {
                            "session_id": {
                                "type": "string",
                                "description": "Session ID from an upload session start call",
                            },
                            "offset": {
                                "type": "integer",
                                "minimum": 0,
                                "description": "Bytes uploaded so far, from the previous start or append response",
                            },
                            "content": {
                                "type": "string",
                                "description": "Chunk of file bytes, base64 encoded",
                            },
                            "close": {
                                "type": "boolean",
                                "description": "Set true if this is the last chunk for the session",
                                "default": False,
                            },
                        },
                        "required": ["session_id", "offset", "content"],
                    },
                    "description": "One chunk per session; all chunks together must be at most 150 MiB",
                },
            },
            "required": ["entries"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.upload_session_finish",
        "provider": "dropbox",
        "description": "Finish an upload session and save the file at a path.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session ID from upload_session_start",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Bytes uploaded so far, from the previous start or append response",
                },
                "path": {
                    "type": "string",
                    "description": "Destination path including filename",
                },
                "content": {
                    "type": "string",
                    "description": "Final chunk of file bytes, base64 encoded; may be empty",
                    "default": "",
                },
                "mode": {
                    "type": "string",
                    "enum": ["add", "overwrite"],
                    "default": "add",
                    "description": "Write mode: 'add' fails on conflict, 'overwrite' replaces",
                },
                "autorename": {
                    "type": "boolean",
                    "description": "Automatically rename if a conflict exists",
                    "default": False,
                },
                "mute": {
                    "type": "boolean",
                    "description": "Skip desktop notifications for this change",
                    "default": False,
                },
            },
            "required": ["session_id", "offset", "path"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.upload_session_start_batch",
        "provider": "dropbox",
        "description": "Start several empty upload sessions to finish together later.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "num_sessions": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Number of upload sessions to start",
                },
                "session_type": {
                    "type": "string",
                    "enum": ["sequential", "concurrent"],
                    "description": "Concurrent sessions allow chunks in any order",
                },
            },
            "required": ["num_sessions"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.upload_session_finish_batch",
        "provider": "dropbox",
        "description": "Finish several closed upload sessions and save each file. Returns per-entry results.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entries": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1000,
                    "items": {
                        "type": "object",
                        "properties": {
                            "session_id": {
                                "type": "string",
                                "description": "Session ID from an upload session start call",
                            },
                            "offset": {
                                "type": "integer",
                                "minimum": 0,
                                "description": "Total bytes uploaded to the session",
                            },
                            "path": {
                                "type": "string",
                                "description": "Destination path including filename",
                            },
                            "mode": {
                                "type": "string",
                                "enum": ["add", "overwrite"],
                                "default": "add",
                                "description": "Write mode: 'add' fails on conflict, 'overwrite' replaces",
                            },
                            "autorename": {
                                "type": "boolean",
                                "description": "Automatically rename if a conflict exists",
                                "default": False,
                            },
                        },
                        "required": ["session_id", "offset", "path"],
                    },
                    "description": "Sessions to commit, each closed with close=true",
                },
            },
            "required": ["entries"],
        },
        "required_scopes": ["files.content.write"],
    },
    {
        "capability_id": "dropbox.list_file_requests",
        "provider": "dropbox",
        "description": "List the user's file requests",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 1000,
                    "description": "Maximum number of file requests to return",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, limit is ignored",
                },
            },
        },
        "required_scopes": ["file_requests.read"],
        "scope_options": [
            {
                "scope": "file_requests.read",
                "label": "View file requests",
                "capabilities": [
                    "dropbox.list_file_requests",
                    "dropbox.get_file_request",
                    "dropbox.count_file_requests",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "dropbox.get_file_request",
        "provider": "dropbox",
        "description": "Get a file request by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "File request ID from list_file_requests",
                    "x-enum-from": "dropbox.list_file_requests",
                    "x-enum-value-path": "$.file_requests[*].id",
                    "x-enum-label-path": "$.file_requests[*].title",
                },
            },
            "required": ["id"],
        },
        "required_scopes": ["file_requests.read"],
    },
    {
        "capability_id": "dropbox.count_file_requests",
        "provider": "dropbox",
        "description": "Count the user's file requests",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["file_requests.read"],
    },
    {
        "capability_id": "dropbox.create_file_request",
        "provider": "dropbox",
        "description": "Create a file request so others can upload files into a folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Title shown to people uploading files",
                },
                "destination": {
                    "type": "string",
                    "description": "Folder path where uploaded files are saved",
                },
                "description": {
                    "type": "string",
                    "description": "Instructions shown to people uploading files",
                },
                "open": {
                    "type": "boolean",
                    "description": "Whether the request accepts uploads right away",
                    "default": True,
                },
                "deadline": {
                    "type": "string",
                    "format": "date-time",
                    "description": "UTC deadline such as 2026-12-31T23:59:59Z (Plus or Business plans)",
                },
                "allow_late_uploads": {
                    "type": "string",
                    "enum": [
                        "one_day",
                        "two_days",
                        "seven_days",
                        "thirty_days",
                        "always",
                    ],
                    "description": "Grace period after the deadline; requires deadline (Business plans only)",
                },
            },
            "required": ["title", "destination"],
            "dependentRequired": {"allow_late_uploads": ["deadline"]},
        },
        "required_scopes": ["file_requests.write"],
        "scope_options": [
            {
                "scope": "file_requests.write",
                "label": "Create, edit, and delete file requests",
                "capabilities": [
                    "dropbox.create_file_request",
                    "dropbox.update_file_request",
                    "dropbox.delete_file_requests",
                    "dropbox.delete_all_closed_file_requests",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "dropbox.update_file_request",
        "provider": "dropbox",
        "description": "Edit a file request's title, folder, deadline, or open state.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "File request ID from list_file_requests",
                    "x-enum-from": "dropbox.list_file_requests",
                    "x-enum-value-path": "$.file_requests[*].id",
                    "x-enum-label-path": "$.file_requests[*].title",
                },
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "description": "New title shown to people uploading files",
                },
                "destination": {
                    "type": "string",
                    "description": "New folder path where uploaded files are saved",
                },
                "description": {
                    "type": "string",
                    "description": "New instructions shown to people uploading files",
                },
                "open": {
                    "type": "boolean",
                    "description": "Set false to close the request, true to reopen it",
                },
                "deadline": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New UTC deadline such as 2026-12-31T23:59:59Z",
                },
                "allow_late_uploads": {
                    "type": "string",
                    "enum": [
                        "one_day",
                        "two_days",
                        "seven_days",
                        "thirty_days",
                        "always",
                    ],
                    "description": "Grace period after the new deadline; requires deadline (Business plans only)",
                },
                "clear_deadline": {
                    "type": "boolean",
                    "description": "Remove the current deadline",
                    "default": False,
                },
            },
            "required": ["id"],
            "dependentRequired": {"allow_late_uploads": ["deadline"]},
        },
        "required_scopes": ["file_requests.write"],
    },
    {
        "capability_id": "dropbox.delete_file_requests",
        "provider": "dropbox",
        "description": "Delete closed file requests by ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "IDs of closed file requests, from list_file_requests",
                },
            },
            "required": ["ids"],
        },
        "required_scopes": ["file_requests.write"],
    },
    {
        "capability_id": "dropbox.delete_all_closed_file_requests",
        "provider": "dropbox",
        "description": "Delete every closed file request the user owns.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["file_requests.write"],
    },
    {
        "capability_id": "dropbox.list_property_templates",
        "provider": "dropbox",
        "description": "List the user's custom file property templates",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.get_property_template",
        "provider": "dropbox",
        "description": "Get the name and fields of a file property template",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": {
                    "type": "string",
                    "description": "Template ID (ptid:...) from list_property_templates",
                    "x-enum-from": "dropbox.list_property_templates",
                    "x-enum-value-path": "$.templates[*].template_id",
                },
            },
            "required": ["template_id"],
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.add_property_template",
        "provider": "dropbox",
        "description": "Create a custom file property template with string fields.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Display name for the template",
                },
                "description": {
                    "type": "string",
                    "description": "What the template's properties describe",
                },
                "fields": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 32,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Field name used as the property key",
                            },
                            "description": {
                                "type": "string",
                                "description": "What the field holds",
                            },
                        },
                        "required": ["name"],
                    },
                    "description": "Fields to define; each holds a string value",
                },
            },
            "required": ["name", "description", "fields"],
        },
        "required_scopes": ["files.metadata.write"],
    },
    {
        "capability_id": "dropbox.update_property_template",
        "provider": "dropbox",
        "description": "Rename a property template or add fields to it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": {
                    "type": "string",
                    "description": "Template ID (ptid:...) from list_property_templates",
                    "x-enum-from": "dropbox.list_property_templates",
                    "x-enum-value-path": "$.templates[*].template_id",
                },
                "name": {
                    "type": "string",
                    "description": "New display name for the template",
                },
                "description": {
                    "type": "string",
                    "description": "New description for the template",
                },
                "add_fields": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Field name used as the property key",
                            },
                            "description": {
                                "type": "string",
                                "description": "What the field holds",
                            },
                        },
                        "required": ["name"],
                    },
                    "description": "New string fields to add to the template",
                },
            },
            "required": ["template_id"],
        },
        "required_scopes": ["files.metadata.write"],
    },
    {
        "capability_id": "dropbox.remove_property_template",
        "provider": "dropbox",
        "description": "Delete a property template and its properties from all files.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": {
                    "type": "string",
                    "description": "Template ID (ptid:...) from list_property_templates",
                    "x-enum-from": "dropbox.list_property_templates",
                    "x-enum-value-path": "$.templates[*].template_id",
                },
            },
            "required": ["template_id"],
        },
        "required_scopes": ["files.metadata.write"],
    },
    {
        "capability_id": "dropbox.add_properties",
        "provider": "dropbox",
        "description": "Attach custom property values to a file or folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the file or folder",
                },
                "property_groups": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "template_id": {
                                "type": "string",
                                "description": "Template ID (ptid:...) from list_property_templates",
                            },
                            "fields": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "name": {
                                            "type": "string",
                                            "description": "Field name from the template",
                                        },
                                        "value": {
                                            "type": "string",
                                            "description": "Value to store",
                                        },
                                    },
                                    "required": ["name", "value"],
                                },
                                "description": "Field values for this template",
                            },
                        },
                        "required": ["template_id", "fields"],
                    },
                    "description": "One group of field values per template",
                },
            },
            "required": ["path", "property_groups"],
        },
        "required_scopes": ["files.metadata.write"],
    },
    {
        "capability_id": "dropbox.overwrite_properties",
        "provider": "dropbox",
        "description": "Replace all custom property values for the given templates on a file.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the file or folder",
                },
                "property_groups": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "template_id": {
                                "type": "string",
                                "description": "Template ID (ptid:...) from list_property_templates",
                            },
                            "fields": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "name": {
                                            "type": "string",
                                            "description": "Field name from the template",
                                        },
                                        "value": {
                                            "type": "string",
                                            "description": "Value to store",
                                        },
                                    },
                                    "required": ["name", "value"],
                                },
                                "description": "Complete set of field values for this template",
                            },
                        },
                        "required": ["template_id", "fields"],
                    },
                    "description": "One group of field values per template",
                },
            },
            "required": ["path", "property_groups"],
        },
        "required_scopes": ["files.metadata.write"],
    },
    {
        "capability_id": "dropbox.update_properties",
        "provider": "dropbox",
        "description": "Add, change, or remove individual custom property fields on a file.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the file or folder",
                },
                "update_property_groups": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "template_id": {
                                "type": "string",
                                "description": "Template ID (ptid:...) from list_property_templates",
                            },
                            "add_or_update_fields": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "name": {
                                            "type": "string",
                                            "description": "Field name from the template",
                                        },
                                        "value": {
                                            "type": "string",
                                            "description": "Value to store",
                                        },
                                    },
                                    "required": ["name", "value"],
                                },
                                "description": "Fields to add or change",
                            },
                            "remove_fields": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Names of fields to remove",
                            },
                        },
                        "required": ["template_id"],
                    },
                    "description": "One update per template",
                },
            },
            "required": ["path", "update_property_groups"],
        },
        "required_scopes": ["files.metadata.write"],
    },
    {
        "capability_id": "dropbox.remove_properties",
        "provider": "dropbox",
        "description": "Remove all custom property values for templates from a file.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path or ID of the file or folder",
                },
                "property_template_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Template IDs (ptid:...) from list_property_templates",
                },
            },
            "required": ["path", "property_template_ids"],
        },
        "required_scopes": ["files.metadata.write"],
    },
    {
        "capability_id": "dropbox.search_properties",
        "provider": "dropbox",
        "description": "Find files whose custom property fields contain a value",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queries": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "field_name": {
                                "type": "string",
                                "description": "Property field name to search",
                            },
                            "query": {
                                "type": "string",
                                "description": "Value to look for in that field",
                            },
                        },
                        "required": ["field_name", "query"],
                    },
                    "description": "Field and value pairs; a file matching any pair is returned",
                },
                "template_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Limit to these template IDs from list_property_templates",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, other params are ignored",
                },
            },
        },
        "required_scopes": ["files.metadata.read"],
    },
    {
        "capability_id": "dropbox.list_shared_links",
        "provider": "dropbox",
        "description": "List shared links the user created, optionally for one path",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Only links for this file or folder path",
                },
                "direct_only": {
                    "type": "boolean",
                    "description": "Exclude links to parent folders of the path",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response",
                },
            },
        },
        "required_scopes": ["sharing.read"],
        "scope_options": [
            {
                "scope": "sharing.read",
                "label": "View sharing settings, members, and shared links",
                "capabilities": [
                    "dropbox.list_shared_links",
                    "dropbox.get_shared_link_metadata",
                    "dropbox.download_shared_link_file",
                    "dropbox.list_shared_folders",
                    "dropbox.list_mountable_folders",
                    "dropbox.get_shared_folder",
                    "dropbox.list_shared_folder_members",
                    "dropbox.get_shared_file",
                    "dropbox.get_shared_file_batch",
                    "dropbox.list_shared_file_members",
                    "dropbox.list_shared_file_members_batch",
                    "dropbox.list_received_files",
                    "dropbox.get_account",
                    "dropbox.get_account_batch",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "dropbox.get_shared_link_metadata",
        "provider": "dropbox",
        "description": "Get the file or folder behind a shared link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Shared link URL, from list_shared_links or someone else",
                    "x-enum-from": "dropbox.list_shared_links",
                    "x-enum-value-path": "$.links[*].url",
                    "x-enum-label-path": "$.links[*].name",
                },
                "path": {
                    "type": "string",
                    "description": "Path inside a shared folder link, starting with '/'",
                },
                "link_password": {
                    "type": "string",
                    "description": "Password if the link is protected",
                },
            },
            "required": ["url"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.download_shared_link_file",
        "provider": "dropbox",
        "description": "Download a file through a shared link, base64 encoded",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Shared link URL, from list_shared_links or someone else",
                    "x-enum-from": "dropbox.list_shared_links",
                    "x-enum-value-path": "$.links[*].url",
                    "x-enum-label-path": "$.links[*].name",
                },
                "path": {
                    "type": "string",
                    "description": "Path inside a shared folder link, starting with '/'",
                },
                "link_password": {
                    "type": "string",
                    "description": "Password if the link is protected",
                },
            },
            "required": ["url"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.list_shared_folders",
        "provider": "dropbox",
        "description": "List shared folders the user can access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum number of folders to return",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, other params are ignored",
                },
            },
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.list_mountable_folders",
        "provider": "dropbox",
        "description": "List shared folders the user can add to their Dropbox",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum number of folders to return",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, other params are ignored",
                },
            },
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.get_shared_folder",
        "provider": "dropbox",
        "description": "Get the settings and policies of a shared folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                }
            },
            "required": ["shared_folder_id"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.list_shared_folder_members",
        "provider": "dropbox",
        "description": "List users, groups, and invitees of a shared folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum number of members to return",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, other params are ignored",
                },
            },
            "required": ["shared_folder_id"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.get_shared_file",
        "provider": "dropbox",
        "description": "Get sharing details for a file shared with or by the user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Path or ID (id:...) of the shared file",
                }
            },
            "required": ["file"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.get_shared_file_batch",
        "provider": "dropbox",
        "description": "Get sharing details for up to 100 files at once",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "files": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Paths or IDs (id:...) of the shared files",
                }
            },
            "required": ["files"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.list_shared_file_members",
        "provider": "dropbox",
        "description": "List who a file is shared with",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Path or ID (id:...) of the shared file",
                },
                "include_inherited": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include members who get access through a parent folder",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 300,
                    "default": 100,
                    "description": "Maximum number of members to return",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, other params are ignored",
                },
            },
            "required": ["file"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.list_shared_file_members_batch",
        "provider": "dropbox",
        "description": "List who each of up to 100 files is shared with",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "files": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Paths or IDs (id:...) of the shared files",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 3000,
                    "default": 1000,
                    "description": "Maximum number of members per file to return",
                },
            },
            "required": ["files"],
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.list_received_files",
        "provider": "dropbox",
        "description": "List files other people have shared with the user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 300,
                    "default": 100,
                    "description": "Maximum number of files to return",
                },
                "cursor": {
                    "type": "string",
                    "description": "Continuation cursor from a prior response; when set, other params are ignored",
                },
            },
        },
        "required_scopes": ["sharing.read"],
    },
    {
        "capability_id": "dropbox.create_shared_link",
        "provider": "dropbox",
        "description": "Create a shared link to a file or folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the file or folder to share",
                },
                "audience": {
                    "type": "string",
                    "enum": ["public", "team", "no_one", "members"],
                    "description": "Who can open the link",
                },
                "access": {
                    "type": "string",
                    "enum": ["viewer", "editor", "max"],
                    "description": "Access level the link grants",
                },
                "allow_download": {
                    "type": "boolean",
                    "description": "Whether visitors can download the content",
                },
                "expires": {
                    "type": "string",
                    "format": "date-time",
                    "description": "UTC expiry such as 2026-12-31T23:59:59Z (paid plans)",
                },
                "link_password": {
                    "type": "string",
                    "description": "Password visitors must enter (paid plans)",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["sharing.write"],
        "scope_options": [
            {
                "scope": "sharing.write",
                "label": "Share files and folders and manage members and links",
                "capabilities": [
                    "dropbox.create_shared_link",
                    "dropbox.modify_shared_link",
                    "dropbox.revoke_shared_link",
                    "dropbox.share_folder",
                    "dropbox.check_share_job",
                    "dropbox.add_folder_member",
                    "dropbox.remove_folder_member",
                    "dropbox.update_folder_member",
                    "dropbox.update_folder_policy",
                    "dropbox.set_access_inheritance",
                    "dropbox.mount_folder",
                    "dropbox.unmount_folder",
                    "dropbox.relinquish_folder_membership",
                    "dropbox.transfer_folder",
                    "dropbox.unshare_folder",
                    "dropbox.check_sharing_job",
                    "dropbox.check_remove_member_job",
                    "dropbox.add_file_member",
                    "dropbox.remove_file_member",
                    "dropbox.update_file_member",
                    "dropbox.update_file_policy",
                    "dropbox.unshare_file",
                    "dropbox.relinquish_file_membership",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "dropbox.modify_shared_link",
        "provider": "dropbox",
        "description": "Change who can open a shared link, its expiry, or password.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Shared link URL from list_shared_links or create_shared_link",
                    "x-enum-from": "dropbox.list_shared_links",
                    "x-enum-value-path": "$.links[*].url",
                    "x-enum-label-path": "$.links[*].name",
                },
                "audience": {
                    "type": "string",
                    "enum": ["public", "team", "no_one", "members"],
                    "description": "Who can open the link",
                },
                "access": {
                    "type": "string",
                    "enum": ["viewer", "editor", "max"],
                    "description": "Access level the link grants",
                },
                "allow_download": {
                    "type": "boolean",
                    "description": "Whether visitors can download the content",
                },
                "expires": {
                    "type": "string",
                    "format": "date-time",
                    "description": "UTC expiry such as 2026-12-31T23:59:59Z (paid plans)",
                },
                "link_password": {
                    "type": "string",
                    "description": "Password visitors must enter (paid plans)",
                },
                "remove_expiration": {
                    "type": "boolean",
                    "default": False,
                    "description": "Remove the link's expiry date",
                },
            },
            "required": ["url"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.revoke_shared_link",
        "provider": "dropbox",
        "description": "Disable a shared link so it no longer works.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Shared link URL from list_shared_links or create_shared_link",
                    "x-enum-from": "dropbox.list_shared_links",
                    "x-enum-value-path": "$.links[*].url",
                    "x-enum-label-path": "$.links[*].name",
                }
            },
            "required": ["url"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.share_folder",
        "provider": "dropbox",
        "description": "Turn a folder into a shared folder; may return a job ID to poll.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the folder to share",
                },
                "member_policy": {
                    "type": "string",
                    "enum": ["team", "anyone"],
                    "description": "Who can be a member of the folder",
                },
                "acl_update_policy": {
                    "type": "string",
                    "enum": ["owner", "editors"],
                    "description": "Who can add and remove members",
                },
                "shared_link_policy": {
                    "type": "string",
                    "enum": ["anyone", "team", "members"],
                    "description": "Who can open shared links to the folder",
                },
                "viewer_info_policy": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Whether members see who viewed files",
                },
                "access_inheritance": {
                    "type": "string",
                    "enum": ["inherit", "no_inherit"],
                    "default": "inherit",
                    "description": "Whether members of parent folders keep access",
                },
                "force_async": {
                    "type": "boolean",
                    "default": False,
                    "description": "Always run as a background job and return a job ID",
                },
            },
            "required": ["path"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.check_share_job",
        "provider": "dropbox",
        "description": "Check the status of a share_folder job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "async_job_id": {
                    "type": "string",
                    "description": "Job ID returned by share_folder",
                }
            },
            "required": ["async_job_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.add_folder_member",
        "provider": "dropbox",
        "description": "Invite people to a shared folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "members": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Email addresses or Dropbox account IDs (dbid:...) to invite",
                },
                "access_level": {
                    "type": "string",
                    "enum": ["editor", "viewer", "viewer_no_comment"],
                    "default": "viewer",
                    "description": "Access level for every invited member",
                },
                "quiet": {
                    "type": "boolean",
                    "default": False,
                    "description": "Skip invitation emails and notifications",
                },
                "custom_message": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Message included in the invitation",
                },
            },
            "required": ["shared_folder_id", "members"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.remove_folder_member",
        "provider": "dropbox",
        "description": "Remove a member from a shared folder; returns a job ID to poll.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "member": {
                    "type": "string",
                    "description": "Member's email address or Dropbox account ID (dbid:...)",
                },
                "leave_a_copy": {
                    "type": "boolean",
                    "default": False,
                    "description": "Let the removed member keep a copy of the folder",
                },
            },
            "required": ["shared_folder_id", "member"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.update_folder_member",
        "provider": "dropbox",
        "description": "Change a shared folder member's access level.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "member": {
                    "type": "string",
                    "pattern": "^dbid:",
                    "description": "Member's Dropbox account ID (dbid:...) from list_shared_folder_members",
                },
                "access_level": {
                    "type": "string",
                    "enum": ["editor", "viewer", "viewer_no_comment"],
                    "description": "New access level for the member",
                },
            },
            "required": ["shared_folder_id", "member", "access_level"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.update_folder_policy",
        "provider": "dropbox",
        "description": "Change who can join, manage, or link to a shared folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "member_policy": {
                    "type": "string",
                    "enum": ["team", "anyone"],
                    "description": "Who can be a member of the folder",
                },
                "acl_update_policy": {
                    "type": "string",
                    "enum": ["owner", "editors"],
                    "description": "Who can add and remove members",
                },
                "shared_link_policy": {
                    "type": "string",
                    "enum": ["anyone", "team", "members"],
                    "description": "Who can open shared links to the folder",
                },
                "viewer_info_policy": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Whether members see who viewed files",
                },
            },
            "required": ["shared_folder_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.set_access_inheritance",
        "provider": "dropbox",
        "description": "Set whether a shared folder inherits members from its parent.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "access_inheritance": {
                    "type": "string",
                    "enum": ["inherit", "no_inherit"],
                    "description": "Whether members of parent folders keep access",
                },
            },
            "required": ["shared_folder_id", "access_inheritance"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.mount_folder",
        "provider": "dropbox",
        "description": "Add a shared folder the user was invited to into their Dropbox.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_mountable_folders",
                    "x-enum-from": "dropbox.list_mountable_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                }
            },
            "required": ["shared_folder_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.unmount_folder",
        "provider": "dropbox",
        "description": "Remove a shared folder from the user's Dropbox without leaving it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                }
            },
            "required": ["shared_folder_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.relinquish_folder_membership",
        "provider": "dropbox",
        "description": "Leave a shared folder; may return a job ID to poll.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "leave_a_copy": {
                    "type": "boolean",
                    "default": False,
                    "description": "Keep a private copy of the folder's contents",
                },
            },
            "required": ["shared_folder_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.transfer_folder",
        "provider": "dropbox",
        "description": "Transfer ownership of a shared folder to another member.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "to_dropbox_id": {
                    "type": "string",
                    "description": "New owner's account ID (dbid:...) from list_shared_folder_members",
                },
            },
            "required": ["shared_folder_id", "to_dropbox_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.unshare_folder",
        "provider": "dropbox",
        "description": "Stop sharing a folder and remove all members; returns a job ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shared_folder_id": {
                    "type": "string",
                    "description": "Shared folder ID from list_shared_folders",
                    "x-enum-from": "dropbox.list_shared_folders",
                    "x-enum-value-path": "$.shared_folders[*].shared_folder_id",
                    "x-enum-label-path": "$.shared_folders[*].name",
                },
                "leave_a_copy": {
                    "type": "boolean",
                    "default": False,
                    "description": "Let removed members keep a copy of the folder",
                },
            },
            "required": ["shared_folder_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.check_sharing_job",
        "provider": "dropbox",
        "description": "Check the status of an unshare_folder or relinquish job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "async_job_id": {
                    "type": "string",
                    "description": "Job ID returned by unshare_folder or relinquish_folder_membership",
                }
            },
            "required": ["async_job_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.check_remove_member_job",
        "provider": "dropbox",
        "description": "Check the status of a remove_folder_member job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "async_job_id": {
                    "type": "string",
                    "description": "Job ID returned by remove_folder_member",
                }
            },
            "required": ["async_job_id"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.add_file_member",
        "provider": "dropbox",
        "description": "Share a single file with people.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Path or ID (id:...) of the shared file",
                },
                "members": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Email addresses or Dropbox account IDs (dbid:...) to share with",
                },
                "access_level": {
                    "type": "string",
                    "enum": ["editor", "viewer", "viewer_no_comment"],
                    "default": "viewer",
                    "description": "Access level for every new member",
                },
                "quiet": {
                    "type": "boolean",
                    "default": False,
                    "description": "Skip notification emails",
                },
                "custom_message": {
                    "type": "string",
                    "description": "Message included in the notification",
                },
                "add_message_as_comment": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also post the message as a comment on the file",
                },
            },
            "required": ["file", "members"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.remove_file_member",
        "provider": "dropbox",
        "description": "Stop sharing a file with one member.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Path or ID (id:...) of the shared file",
                },
                "member": {
                    "type": "string",
                    "description": "Member's email address or Dropbox account ID (dbid:...)",
                },
            },
            "required": ["file", "member"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.update_file_member",
        "provider": "dropbox",
        "description": "Change a file member's access level.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Path or ID (id:...) of the shared file",
                },
                "member": {
                    "type": "string",
                    "description": "Member's email address or Dropbox account ID (dbid:...)",
                },
                "access_level": {
                    "type": "string",
                    "enum": ["editor", "viewer", "viewer_no_comment"],
                    "description": "New access level for the member",
                },
            },
            "required": ["file", "member", "access_level"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.update_file_policy",
        "provider": "dropbox",
        "description": "Change whether members of a shared file see who viewed it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Path or ID (id:...) of the shared file",
                },
                "viewer_info_policy": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Whether members see who viewed the file",
                },
            },
            "required": ["file", "viewer_info_policy"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.unshare_file",
        "provider": "dropbox",
        "description": "Stop sharing a file with everyone.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Path or ID (id:...) of the shared file",
                }
            },
            "required": ["file"],
        },
        "required_scopes": ["sharing.write"],
    },
    {
        "capability_id": "dropbox.relinquish_file_membership",
        "provider": "dropbox",
        "description": "Remove the user's own access to a file shared with them.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": "Path or ID (id:...) of the shared file",
                }
            },
            "required": ["file"],
        },
        "required_scopes": ["sharing.write"],
    },
]
