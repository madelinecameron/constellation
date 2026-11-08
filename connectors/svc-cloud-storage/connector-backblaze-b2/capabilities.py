"""Backblaze B2 connector capability declarations.

Backblaze B2 uses an application key pair (FlowAPIKey) — no OAuth scopes.
``required_scopes`` and ``scope_options`` are left empty everywhere;
capability-level deny is the permissioning lever.
"""


def _bucket_id_prop(description: str = "Backblaze B2 bucket ID") -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "backblaze_b2.list_buckets",
        "x-enum-value-path": "$.buckets[*].bucketId",
        "x-enum-label-path": "$.buckets[*].bucketName",
    }


def _bucket_name_prop(description: str = "Backblaze B2 bucket name") -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "backblaze_b2.list_buckets",
        "x-enum-value-path": "$.buckets[*].bucketName",
        "x-enum-label-path": "$.buckets[*].bucketName",
    }


_KEY_CAPABILITIES = [
    "listKeys",
    "writeKeys",
    "deleteKeys",
    "listAllBucketNames",
    "listBuckets",
    "readBuckets",
    "writeBuckets",
    "deleteBuckets",
    "readBucketRetentions",
    "writeBucketRetentions",
    "readBucketEncryption",
    "writeBucketEncryption",
    "listFiles",
    "readFiles",
    "shareFiles",
    "writeFiles",
    "deleteFiles",
    "readFileLegalHolds",
    "writeFileLegalHolds",
    "readFileRetentions",
    "writeFileRetentions",
    "bypassGovernance",
    "readBucketReplications",
    "writeBucketReplications",
    "readBucketNotifications",
    "writeBucketNotifications",
    "readBucketLogging",
    "writeBucketLogging",
]


def _file_id_prop(description: str) -> dict:
    return {"type": "string", "description": description}


_REPLICATION_CONFIGURATION = {
    "type": "object",
    "properties": {
        "asReplicationSource": {
            "type": "object",
            "description": "Source-side rules and the key used to read from this bucket",
        },
        "asReplicationDestination": {
            "type": "object",
            "description": "Maps source key IDs to destination key IDs",
        },
    },
    "description": "Cloud Replication config in B2 wire format; replaces the current config",
}

_SSE_PROP = {
    "type": "object",
    "properties": {
        "mode": {
            "type": "string",
            "enum": ["SSE-B2", "SSE-C"],
            "description": "SSE-B2 for B2-managed keys or SSE-C for a key you supply",
        },
        "algorithm": {
            "type": "string",
            "enum": ["AES256"],
            "description": "Encryption algorithm; only AES256 is supported",
        },
        "customer_key": {
            "type": "string",
            "description": "Base64 AES-256 key, required for SSE-C",
        },
        "customer_key_md5": {
            "type": "string",
            "description": "Base64 MD5 digest of the SSE-C key, required for SSE-C",
        },
    },
    "description": "Server-side encryption with a B2-managed key (SSE-B2) or your own key (SSE-C)",
}

_SSE_C_PROP = {
    "type": "object",
    "properties": {
        "mode": {
            "type": "string",
            "enum": ["SSE-C"],
            "description": "Set to SSE-C when the file was encrypted with your own key",
        },
        "algorithm": {
            "type": "string",
            "enum": ["AES256"],
            "description": "Encryption algorithm; only AES256 is supported",
        },
        "customer_key": {
            "type": "string",
            "description": "Base64 AES-256 key the file was uploaded with",
        },
        "customer_key_md5": {
            "type": "string",
            "description": "Base64 MD5 digest of the SSE-C key",
        },
    },
    "description": "SSE-C key, needed only for files encrypted with a customer key",
}

_FILE_RETENTION_PROP = {
    "type": "object",
    "properties": {
        "mode": {
            "type": "string",
            "enum": ["governance", "compliance"],
            "description": "Object Lock mode for the new file",
        },
        "retain_until_timestamp": {
            "type": "integer",
            "description": "Retain until this time, in epoch milliseconds",
        },
    },
    "required": ["mode", "retain_until_timestamp"],
    "description": "Object Lock retention; bucket must have Object Lock on",
}

_LEGAL_HOLD_PROP = {
    "type": "string",
    "enum": ["on", "off"],
    "description": "Object Lock legal hold for the new file",
}

_EVENT_TYPES = [
    "b2:ObjectCreated:*",
    "b2:ObjectCreated:Upload",
    "b2:ObjectCreated:MultipartUpload",
    "b2:ObjectCreated:Copy",
    "b2:ObjectCreated:Replica",
    "b2:ObjectCreated:MultipartReplica",
    "b2:ObjectDeleted:*",
    "b2:ObjectDeleted:Delete",
    "b2:ObjectDeleted:LifecycleRule",
    "b2:HideMarkerCreated:*",
    "b2:HideMarkerCreated:Hide",
    "b2:HideMarkerCreated:LifecycleRule",
    "b2:MultipartUploadCreated:*",
    "b2:MultipartUploadCreated:LiveRead",
]


CAPABILITIES = [
    {
        "capability_id": "backblaze_b2.list_buckets",
        "provider": "backblaze_b2",
        "description": "List buckets in the account (or those the key can see)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": {
                    "type": "string",
                    "description": "Filter to a single bucket by ID",
                },
                "bucket_name": {
                    "type": "string",
                    "description": "Filter to a single bucket by name",
                },
                "bucket_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "allPublic",
                            "allPrivate",
                            "snapshot",
                            "restricted",
                            "shared",
                            "all",
                        ],
                    },
                    "description": "Bucket types to list; 'all' lists every type and cannot be combined",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "backblaze_b2.create_bucket",
        "provider": "backblaze_b2",
        "description": "Create a new Backblaze B2 bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_name": {
                    "type": "string",
                    "description": "Globally unique bucket name (3-63 chars, [a-z0-9-])",
                },
                "bucket_type": {
                    "type": "string",
                    "enum": ["allPublic", "allPrivate"],
                    "description": "allPublic: anyone can download; allPrivate: requires authorization",
                },
                "bucket_info": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Up to 10 custom key-value pairs stored on the bucket",
                },
                "cors_rules": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "CORS rule objects (see B2 docs for sub-field shape)",
                },
                "lifecycle_rules": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Lifecycle rule objects (see B2 docs for sub-field shape)",
                },
                "file_lock_enabled": {
                    "type": "boolean",
                    "default": False,
                    "description": "Enable Object Lock; cannot be turned off later",
                },
                "default_server_side_encryption": {
                    "type": "object",
                    "properties": {
                        "mode": {
                            "type": "string",
                            "enum": ["SSE-B2", "none"],
                        },
                        "algorithm": {"type": "string", "enum": ["AES256"]},
                    },
                    "description": "Default SSE applied to new file versions",
                },
                "replication_configuration": _REPLICATION_CONFIGURATION,
            },
            "required": ["bucket_name", "bucket_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.update_bucket",
        "provider": "backblaze_b2",
        "description": "Update bucket type, info, CORS rules, lifecycle rules, or default encryption",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
                "bucket_type": {
                    "type": "string",
                    "enum": ["allPublic", "allPrivate"],
                },
                "bucket_info": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                },
                "cors_rules": {"type": "array", "items": {"type": "object"}},
                "lifecycle_rules": {"type": "array", "items": {"type": "object"}},
                "default_server_side_encryption": {"type": "object"},
                "if_revision_is": {
                    "type": "integer",
                    "description": "Optimistic concurrency: only apply if revision matches",
                },
                "file_lock_enabled": {
                    "type": "boolean",
                    "description": "Turn on Object Lock; once on it cannot be turned off",
                },
                "default_retention": {
                    "type": "object",
                    "properties": {
                        "mode": {
                            "type": "string",
                            "enum": ["governance", "compliance", "none"],
                            "description": "Default Object Lock mode; none clears it",
                        },
                        "period": {
                            "type": "object",
                            "properties": {
                                "duration": {
                                    "type": "integer",
                                    "minimum": 1,
                                    "description": "Number of units to retain new files",
                                },
                                "unit": {
                                    "type": "string",
                                    "enum": ["days", "years"],
                                    "description": "Unit for the retention duration",
                                },
                            },
                            "description": "Retention period; required unless mode is none",
                        },
                    },
                    "description": "Default Object Lock retention for new files in the bucket",
                },
                "replication_configuration": _REPLICATION_CONFIGURATION,
            },
            "required": ["bucket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.delete_bucket",
        "provider": "backblaze_b2",
        "description": "Delete an empty Backblaze B2 bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
            },
            "required": ["bucket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.list_file_names",
        "provider": "backblaze_b2",
        "description": "List current file versions in a bucket (alphabetical)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
                "start_file_name": {
                    "type": "string",
                    "description": "Start listing at this file name (pagination cursor)",
                },
                "max_file_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 100,
                },
                "prefix": {
                    "type": "string",
                    "description": "Only list files starting with this prefix",
                },
                "delimiter": {
                    "type": "string",
                    "description": "Single character used to group keys (S3-style virtual folders)",
                },
            },
            "required": ["bucket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.list_file_versions",
        "provider": "backblaze_b2",
        "description": "List all versions of files in a bucket (current + historical)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
                "start_file_name": {"type": "string"},
                "start_file_id": {"type": "string"},
                "max_file_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 100,
                },
                "prefix": {"type": "string"},
                "delimiter": {"type": "string"},
            },
            "required": ["bucket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.get_file_info",
        "provider": "backblaze_b2",
        "description": "Get metadata for a file by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "Runtime input"},
            },
            "required": ["file_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.get_file_info_by_name",
        "provider": "backblaze_b2",
        "description": "Get metadata for the current version of a file by bucket and file name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_name": _bucket_name_prop("Bucket that holds the file"),
                "file_name": {
                    "type": "string",
                    "description": "File name, from list_file_names",
                },
                "server_side_encryption": _SSE_C_PROP,
            },
            "required": ["bucket_name", "file_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.upload_file",
        "provider": "backblaze_b2",
        "description": "Upload a file to a bucket (small files only; large files use a different flow)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
                "file_name": {
                    "type": "string",
                    "description": "Object key (path-like); sent literally in JSON body",
                },
                "content": {
                    "type": "string",
                    "description": "File body; UTF-8 by default, or base64-decoded when content_encoding=base64",
                },
                "content_encoding": {
                    "type": "string",
                    "enum": ["utf8", "base64"],
                    "default": "utf8",
                },
                "content_type": {
                    "type": "string",
                    "default": "b2/x-auto",
                    "description": "MIME type; b2/x-auto lets B2 sniff",
                },
                "file_info": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Custom X-Bz-Info-* metadata pairs",
                },
                "server_side_encryption": _SSE_PROP,
                "file_retention": _FILE_RETENTION_PROP,
                "legal_hold": _LEGAL_HOLD_PROP,
            },
            "required": ["bucket_id", "file_name", "content"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.download_file_by_name",
        "provider": "backblaze_b2",
        "description": "Download a file by bucket name + file name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_name": _bucket_name_prop(),
                "file_name": {"type": "string"},
                "as": {
                    "type": "string",
                    "enum": ["text", "base64"],
                    "default": "text",
                    "description": "How to encode the response body",
                },
                "range_bytes": {
                    "type": "string",
                    "description": "HTTP Range header value, e.g. 'bytes=0-1023'",
                },
                "server_side_encryption": _SSE_C_PROP,
            },
            "required": ["bucket_name", "file_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.download_file_by_id",
        "provider": "backblaze_b2",
        "description": "Download a file by ID (works for non-current versions)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "Runtime input"},
                "as": {
                    "type": "string",
                    "enum": ["text", "base64"],
                    "default": "text",
                },
                "range_bytes": {"type": "string"},
                "server_side_encryption": _SSE_C_PROP,
            },
            "required": ["file_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.delete_file_version",
        "provider": "backblaze_b2",
        "description": "Delete a single version of a file.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "Runtime input"},
                "file_name": {"type": "string"},
                "bypass_governance": {
                    "type": "boolean",
                    "default": False,
                    "description": "Bypass File Lock governance-mode retention",
                },
            },
            "required": ["file_id", "file_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.hide_file",
        "provider": "backblaze_b2",
        "description": "Write a 'hide' marker so the current GET-by-name 404s (soft delete)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
                "file_name": {"type": "string"},
            },
            "required": ["bucket_id", "file_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.copy_file",
        "provider": "backblaze_b2",
        "description": "Server-side copy a file, optionally to a different bucket",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_file_id": {
                    "type": "string",
                    "description": "Runtime input",
                },
                "destination_bucket_id": _bucket_id_prop(
                    "Destination bucket ID (omit to copy within the source bucket)"
                ),
                "file_name": {
                    "type": "string",
                    "description": "Destination object key",
                },
                "range_bytes": {"type": "string"},
                "metadata_directive": {
                    "type": "string",
                    "enum": ["COPY", "REPLACE"],
                    "default": "COPY",
                },
                "content_type": {"type": "string"},
                "file_info": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                },
                "file_retention": _FILE_RETENTION_PROP,
                "legal_hold": _LEGAL_HOLD_PROP,
                "source_server_side_encryption": _SSE_PROP,
                "destination_server_side_encryption": _SSE_PROP,
            },
            "required": ["source_file_id", "file_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.get_download_authorization",
        "provider": "backblaze_b2",
        "description": "Generate a time-limited download token for files matching a prefix (signed URL equivalent)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
                "file_name_prefix": {"type": "string"},
                "valid_duration_in_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 604800,
                    "description": "Token lifetime; max 7 days",
                },
                "b2_content_disposition": {"type": "string"},
                "b2_content_language": {"type": "string"},
            },
            "required": [
                "bucket_id",
                "file_name_prefix",
                "valid_duration_in_seconds",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.list_application_keys",
        "provider": "backblaze_b2",
        "description": "List application keys on the account (secret material is scrubbed)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_key_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "default": 100,
                },
                "start_application_key_id": {"type": "string"},
                "include_multi_bucket_keys": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include multi-bucket keys (v4 listing with bucketIds); false uses v3",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.create_application_key",
        "provider": "backblaze_b2",
        "description": "Create a new application key. The applicationKey secret is returned once.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_name": {
                    "type": "string",
                    "description": "Human-readable name (up to 100 chars)",
                },
                "capabilities": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "enum": _KEY_CAPABILITIES},
                    "description": "B2 capability strings granted to the new key",
                },
                "valid_duration_in_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000 * 24 * 3600,
                    "description": "Optional expiration; max 1000 days",
                },
                "bucket_id": _bucket_id_prop("Restrict the new key to a single bucket"),
                "bucket_ids": {
                    "type": "array",
                    "minItems": 1,
                    "items": _bucket_id_prop("Bucket the new key may access"),
                    "description": "Restrict the new key to these buckets; cannot be used with bucket_id",
                },
                "name_prefix": {
                    "type": "string",
                    "description": "Restrict the new key to file names with this prefix",
                },
            },
            "required": ["key_name", "capabilities"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.delete_application_key",
        "provider": "backblaze_b2",
        "description": "Delete an application key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "application_key_id": {
                    "type": "string",
                    "x-enum-from": "backblaze_b2.list_application_keys",
                    "x-enum-value-path": "$.keys[*].applicationKeyId",
                    "x-enum-label-path": "$.keys[*].keyName",
                },
                "multi_bucket_key": {
                    "type": "boolean",
                    "default": False,
                    "description": "Skip the v3 attempt; multi-bucket keys are detected automatically",
                },
            },
            "required": ["application_key_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.update_file_legal_hold",
        "provider": "backblaze_b2",
        "description": "Set or remove a File Lock legal hold on a file version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "Runtime input"},
                "file_name": {"type": "string"},
                "legal_hold": {"type": "string", "enum": ["on", "off"]},
            },
            "required": ["file_id", "file_name", "legal_hold"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.update_file_retention",
        "provider": "backblaze_b2",
        "description": "Set or remove File Lock retention on a file version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "Runtime input"},
                "file_name": {"type": "string"},
                "file_retention": {
                    "type": "object",
                    "properties": {
                        "mode": {
                            "type": "string",
                            "enum": ["governance", "compliance", "none"],
                        },
                        "retain_until_timestamp": {
                            "type": "integer",
                            "description": "Epoch milliseconds",
                        },
                    },
                    "description": "compliance mode is irreversible during the retention period",
                },
                "bypass_governance": {
                    "type": "boolean",
                    "default": False,
                },
            },
            "required": ["file_id", "file_name", "file_retention"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.get_account_info",
        "provider": "backblaze_b2",
        "description": "Show the connected key's account ID, allowed capabilities, bucket limits and API URLs",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.start_large_file",
        "provider": "backblaze_b2",
        "description": "Start a multipart large file upload and return its file ID",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop("Bucket the large file is uploaded into"),
                "file_name": {
                    "type": "string",
                    "description": "Object key for the finished file",
                },
                "content_type": {
                    "type": "string",
                    "default": "b2/x-auto",
                    "description": "MIME type; b2/x-auto lets B2 pick one from the file name",
                },
                "file_info": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Custom metadata pairs stored with the file (up to 10)",
                },
                "file_retention": _FILE_RETENTION_PROP,
                "legal_hold": _LEGAL_HOLD_PROP,
                "server_side_encryption": _SSE_PROP,
            },
            "required": ["bucket_id", "file_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.upload_part",
        "provider": "backblaze_b2",
        "description": "Upload one part of a large file started with start_large_file",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": _file_id_prop("Large file ID returned by start_large_file"),
                "part_number": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Part position, starting at 1",
                },
                "content": {
                    "type": "string",
                    "description": "Part bytes; base64 by default, or UTF-8 text when content_encoding=utf8",
                },
                "content_encoding": {
                    "type": "string",
                    "enum": ["base64", "utf8"],
                    "default": "base64",
                    "description": "How content is encoded",
                },
                "server_side_encryption": {
                    **_SSE_C_PROP,
                    "description": "SSE-C key given to start_large_file; SSE-B2 parts need nothing",
                },
            },
            "required": ["file_id", "part_number", "content"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.copy_part",
        "provider": "backblaze_b2",
        "description": "Server-side copy a byte range of an existing file into a large file part",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_file_id": _file_id_prop(
                    "File ID to copy from, from list_file_names or get_file_info"
                ),
                "large_file_id": _file_id_prop(
                    "Large file ID returned by start_large_file"
                ),
                "part_number": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Part position, starting at 1",
                },
                "range_bytes": {
                    "type": "string",
                    "description": "Byte range of the source to copy, e.g. 'bytes=0-5242879'",
                },
                "source_server_side_encryption": _SSE_PROP,
                "destination_server_side_encryption": _SSE_PROP,
            },
            "required": ["source_file_id", "large_file_id", "part_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.finish_large_file",
        "provider": "backblaze_b2",
        "description": "Assemble uploaded parts into the finished large file",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": _file_id_prop("Large file ID returned by start_large_file"),
                "part_sha1_array": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "contentSha1 of each part in part order, from upload_part",
                },
            },
            "required": ["file_id", "part_sha1_array"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.cancel_large_file",
        "provider": "backblaze_b2",
        "description": "Cancel an unfinished large file and delete its uploaded parts",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": _file_id_prop(
                    "Large file ID from start_large_file or list_unfinished_large_files"
                ),
            },
            "required": ["file_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.list_parts",
        "provider": "backblaze_b2",
        "description": "List the parts uploaded so far for an unfinished large file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": _file_id_prop(
                    "Large file ID from start_large_file or list_unfinished_large_files"
                ),
                "start_part_number": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "First part to return; nextPartNumber from a prior call, null on the last page",
                },
                "max_part_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum parts to return",
                },
            },
            "required": ["file_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.list_unfinished_large_files",
        "provider": "backblaze_b2",
        "description": "List large files in a bucket that were started but not finished or canceled",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
                "name_prefix": {
                    "type": "string",
                    "description": "Only list files whose names start with this prefix",
                },
                "start_file_id": {
                    "type": "string",
                    "description": "Resume listing here; use nextFileId from a prior call",
                },
                "max_file_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                    "description": "Maximum files to return",
                },
            },
            "required": ["bucket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.get_bucket_notification_rules",
        "provider": "backblaze_b2",
        "description": (
            "List a bucket's event notification rules; secrets and header values are "
            "replaced by hasSigningSecret and customHeaderNames"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
            },
            "required": ["bucket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "backblaze_b2.set_bucket_notification_rules",
        "provider": "backblaze_b2",
        "description": (
            "Replace all notification rules on a bucket; omitted secrets and headers "
            "carry over by rule name"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bucket_id": _bucket_id_prop(),
                "event_notification_rules": {
                    "type": "array",
                    "maxItems": 25,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Rule name, unique within the bucket",
                            },
                            "event_types": {
                                "type": "array",
                                "minItems": 1,
                                "items": {"type": "string", "enum": _EVENT_TYPES},
                                "description": "Event types that trigger the webhook",
                            },
                            "object_name_prefix": {
                                "type": "string",
                                "default": "",
                                "description": "Only notify for files with this prefix; empty matches all",
                            },
                            "is_enabled": {
                                "type": "boolean",
                                "default": True,
                                "description": "Whether the rule sends notifications",
                            },
                            "target_configuration": {
                                "type": "object",
                                "properties": {
                                    "url": {
                                        "type": "string",
                                        "description": "HTTPS webhook URL that receives events",
                                    },
                                    "custom_headers": {
                                        "type": "array",
                                        "maxItems": 10,
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "name": {
                                                    "type": "string",
                                                    "description": "Header name",
                                                },
                                                "value": {
                                                    "type": "string",
                                                    "description": "Header value",
                                                },
                                            },
                                            "required": ["name", "value"],
                                        },
                                        "description": "Extra webhook headers; omit to keep current, [] to remove",
                                    },
                                    "hmac_sha256_signing_secret": {
                                        "type": "string",
                                        "description": "32-char signing secret; omit to keep current, empty to remove",
                                    },
                                    "max_events_per_batch": {
                                        "type": "integer",
                                        "minimum": 1,
                                        "maximum": 50,
                                        "description": "Maximum events per webhook call",
                                    },
                                },
                                "required": ["url"],
                            },
                        },
                        "required": ["name", "event_types", "target_configuration"],
                    },
                    "description": "Full set of rules for the bucket; replaces existing rules",
                },
            },
            "required": ["bucket_id", "event_notification_rules"],
        },
        "required_scopes": [],
    },
]
