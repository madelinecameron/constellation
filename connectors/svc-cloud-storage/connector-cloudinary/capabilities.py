"""Cloudinary connector capability declarations.

Cloudinary uses cloud_name + api_key + api_secret (FlowAPIKey). There are no
OAuth scopes — the cred either has account-level privileges or is restricted
at the provider via a "scoped key" (paid plans only). Capability-level deny is
the permissioning lever; ``required_scopes`` and ``scope_options`` are empty.
"""

_PUBLIC_ID_PROP = {
    "type": "string",
    "description": (
        "Cloudinary public_id (path-like, e.g. 'avatars/sub/asset'). "
        "Slashes are real folders."
    ),
}

_RESOURCE_TYPE_READ = {
    "type": "string",
    "enum": ["image", "video", "raw"],
    "default": "image",
    "description": "Cloudinary resource namespace; same public_id may exist in each",
}

_RESOURCE_TYPE_WRITE = {
    "type": "string",
    "enum": ["image", "video", "raw", "auto"],
    "default": "auto",
    "description": "Cloudinary resource namespace; 'auto' lets Cloudinary infer at upload",
}


_DELIVERY_TYPE = {
    "type": "string",
    "enum": ["upload", "private", "authenticated"],
    "default": "upload",
    "description": "Delivery type of the asset; most assets use 'upload'",
}

_ASSET_ID_PROP = {
    "type": "string",
    "description": "Immutable asset_id from list_resources, search, or get_asset results",
}

_ASSET_IDS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "maxItems": 100,
    "description": "asset_id values from list_resources, search, or get_asset results",
}

_PUBLIC_IDS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "maxItems": 100,
    "description": "public_id values from list_resources or search results",
}

_NEXT_CURSOR = {
    "type": "string",
    "description": "next_cursor value returned by the previous page of results",
}

_DELETE_NEXT_CURSOR = {
    "type": "string",
    "description": "next_cursor from a partial delete response; repeat until none is returned",
}


def _max_results(default: int) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 500,
        "default": default,
        "description": "Page size, up to 500",
    }


_LISTING_FLAG_PROPS = {
    "tags": {
        "type": "boolean",
        "default": False,
        "description": "Include each asset's tags in the results",
    },
    "context": {
        "type": "boolean",
        "default": False,
        "description": "Include each asset's context key/value pairs",
    },
    "metadata": {
        "type": "boolean",
        "default": False,
        "description": "Include each asset's structured metadata values",
    },
    "moderations": {
        "type": "boolean",
        "default": False,
        "description": "Include each asset's moderation status",
    },
    "fields": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only return these asset fields, e.g. ['secure_url', 'bytes']",
    },
}

_LISTING_PROPS = {
    **_LISTING_FLAG_PROPS,
    "direction": {
        "type": "string",
        "enum": ["asc", "desc"],
        "default": "desc",
        "description": "Sort order by creation time",
    },
    "max_results": _max_results(50),
    "next_cursor": _NEXT_CURSOR,
}

_TAG_PROP = {
    "type": "string",
    "description": "Tag name, as returned by list_tags",
    "x-enum-from": "cloudinary.list_tags",
    "x-enum-value-path": "$.tags[*]",
    "x-enum-label-path": "$.tags[*]",
}

_FOLDER_PATH_PROP = {
    "type": "string",
    "description": "Folder path from list_folders or search_folders, e.g. 'avatars/users'",
    "x-enum-from": "cloudinary.list_folders",
    "x-enum-value-path": "$.folders[*].path",
    "x-enum-label-path": "$.folders[*].path",
}

_METADATA_FIELD_ID = {
    "type": "string",
    "description": "Metadata field external_id from list_metadata_fields",
    "x-enum-from": "cloudinary.list_metadata_fields",
    "x-enum-value-path": "$.metadata_fields[*].external_id",
    "x-enum-label-path": "$.metadata_fields[*].label",
}

_METADATA_RULE_ID = {
    "type": "string",
    "description": "Metadata rule external_id from list_metadata_rules",
    "x-enum-from": "cloudinary.list_metadata_rules",
    "x-enum-value-path": "$.metadata_rules[*].external_id",
    "x-enum-label-path": "$.metadata_rules[*].name",
}

_UPLOAD_PRESET_NAME = {
    "type": "string",
    "description": "Upload preset name from list_upload_presets",
    "x-enum-from": "cloudinary.list_upload_presets",
    "x-enum-value-path": "$.presets[*].name",
    "x-enum-label-path": "$.presets[*].name",
}

_UPLOAD_MAPPING_FOLDER = {
    "type": "string",
    "description": "Mapped folder name from list_upload_mappings",
    "x-enum-from": "cloudinary.list_upload_mappings",
    "x-enum-value-path": "$.mappings[*].folder",
    "x-enum-label-path": "$.mappings[*].folder",
}

_TRANSFORMATION_NAME = {
    "type": "string",
    "description": "Named transformation or transformation string from list_transformations",
    "x-enum-from": "cloudinary.list_transformations",
    "x-enum-value-path": "$.transformations[*].name",
    "x-enum-label-path": "$.transformations[*].name",
}

_STREAMING_PROFILE_NAME = {
    "type": "string",
    "description": "Streaming profile name from list_streaming_profiles",
    "x-enum-from": "cloudinary.list_streaming_profiles",
    "x-enum-value-path": "$.data[*].name",
    "x-enum-label-path": "$.data[*].display_name",
}

_TRIGGER_ID = {
    "type": "string",
    "description": "Trigger id from list_triggers",
    "x-enum-from": "cloudinary.list_triggers",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].uri",
}

_TRIGGER_EVENT_TYPES = [
    "all",
    "access_control_changed",
    "bulk_refresh_auto_fetch",
    "create_folder",
    "delete",
    "delete_by_token",
    "delete_folder",
    "eager",
    "error",
    "explode",
    "generate_archive",
    "info",
    "invalidate_custom_cdn",
    "moderation",
    "moderation_summary",
    "move",
    "move_or_rename_asset_folder",
    "multi",
    "proof_status_changed",
    "publish",
    "rename",
    "report",
    "related_assets",
    "resource_context_changed",
    "resource_display_name_changed",
    "resource_metadata_changed",
    "resource_tags_changed",
    "restore_asset_version",
    "upload",
]

_CONTEXT_MAP = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "Context key/value pairs, e.g. {'alt': 'Profile photo'}",
}

_METADATA_MAP = {
    "type": "object",
    "description": "Structured metadata keyed by field external_id from list_metadata_fields",
}

_ASSET_UPDATE_PROPS = {
    "display_name": {
        "type": "string",
        "description": "New display name; no forward slashes",
    },
    "unique_display_name": {
        "type": "boolean",
        "description": "Add a random suffix if the display name is already taken",
    },
    "asset_folder": {
        "type": "string",
        "description": "Move the asset to this folder without changing its public_id",
    },
    "tags": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Replace all tags with this list; empty list clears them",
    },
    "context": _CONTEXT_MAP,
    "metadata": _METADATA_MAP,
    "clear_invalid": {
        "type": "boolean",
        "description": "Clear metadata values that conflict with field rules instead of failing",
    },
    "face_coordinates": {
        "type": "string",
        "description": "Faces as 'x,y,w,h' joined by '|', e.g. '10,20,150,130|213,345,82,61'",
    },
    "custom_coordinates": {
        "type": "string",
        "description": "Custom crop region as 'x,y,w,h'; join several with '|'",
    },
    "quality_override": {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "description": "Quality (1-100) used instead of q_auto for this asset",
    },
    "moderation_status": {
        "type": "string",
        "enum": ["approved", "rejected"],
        "description": "Approve or reject an asset pending manual moderation",
    },
    "auto_tagging": {
        "type": "number",
        "minimum": 0,
        "maximum": 1,
        "description": "Confidence threshold (0-1) for applying AI tags",
    },
    "detection": {
        "type": "string",
        "description": "Detection add-on to run, e.g. 'coco_v2' or 'captioning'",
    },
    "ocr": {
        "type": "string",
        "enum": ["adv_ocr"],
        "description": "Run the OCR text detection add-on",
    },
    "raw_convert": {
        "type": "string",
        "enum": ["aspose", "google_speech", "extract_text"],
        "description": "Conversion add-on to run on the asset",
    },
    "categorization": {
        "type": "string",
        "description": "Tagging add-ons, comma-separated, e.g. 'google_tagging'",
    },
    "background_removal": {
        "type": "string",
        "enum": ["cloudinary_ai"],
        "description": "Run the background removal add-on",
    },
}

_METADATA_FIELD_PROPS = {
    "external_id": {
        "type": "string",
        "description": "Optional stable id for the field; Cloudinary generates one if absent",
    },
    "default_value": {
        "description": "Default value; type must match the field type",
    },
    "validation": {
        "type": "object",
        "description": "Validation rule, e.g. {'type': 'strlen', 'max': 50}",
    },
    "restrictions": {
        "type": "object",
        "description": "Field restrictions, e.g. {'readonly_ui': true}",
    },
    "mandatory": {
        "type": "boolean",
        "description": "Require a value on every asset",
    },
    "default_disabled": {
        "type": "boolean",
        "description": "Hide the field from assets until enabled",
    },
    "allow_dynamic_list_values": {
        "type": "boolean",
        "description": "For enum or set fields, let users add new list values",
    },
    "datasource_values": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "value": {"type": "string"},
                "external_id": {"type": "string"},
            },
            "required": ["value"],
        },
        "description": "List options for enum or set fields",
    },
}

_UPLOAD_PRESET_PROPS = {
    "unsigned": {
        "type": "boolean",
        "description": "Allow unsigned uploads from browsers or apps with this preset",
    },
    "disallow_public_id": {
        "type": "boolean",
        "description": "Ignore any public_id the uploader supplies",
    },
    "live": {
        "type": "boolean",
        "description": "Make this a live preset for live streaming",
    },
    "folder": {
        "type": "string",
        "description": "Folder prefix applied to every upload",
    },
    "asset_folder": {
        "type": "string",
        "description": "Asset folder to place uploads in",
    },
    "use_asset_folder_as_public_id_prefix": {
        "type": "boolean",
        "description": "Prefix public_ids with the asset folder path",
    },
    "tags": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Tags applied to every upload",
    },
    "allowed_formats": {
        "type": "array",
        "items": {"type": "string"},
        "description": "File formats the preset accepts, e.g. ['jpg', 'png']",
    },
    "transformation": {
        "type": "string",
        "description": "Incoming transformation applied before storing, e.g. 'c_limit,w_2000'",
    },
    "eager": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Derived transformations generated at upload, e.g. ['w_200,c_fill']",
    },
    "overwrite": {
        "type": "boolean",
        "description": "Overwrite existing assets with the same public_id",
    },
    "use_filename": {
        "type": "boolean",
        "description": "Use the original file name as the public_id",
    },
    "unique_filename": {
        "type": "boolean",
        "description": "Append random characters to file name based public_ids",
    },
    "type": _DELIVERY_TYPE,
    "moderation": {
        "type": "string",
        "description": "Moderation to apply to uploads, e.g. 'manual'",
    },
    "categorization": {
        "type": "string",
        "description": "Tagging add-ons, comma-separated, e.g. 'google_tagging'",
    },
    "auto_tagging": {
        "type": "number",
        "minimum": 0,
        "maximum": 1,
        "description": "Confidence threshold (0-1) for applying AI tags",
    },
}

_STREAMING_PROFILE_PROPS = {
    "representations": {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1,
        "description": "One transformation per rendition, e.g. ['c_limit,w_1280,h_720,br_3500k']",
    },
    "display_name": {
        "type": "string",
        "description": "Human readable name shown in the console",
    },
}

_TRIGGER_PROPS = {
    "additive": {
        "type": "boolean",
        "description": "Keep URLs configured in console settings alongside this trigger",
    },
    "filter": {
        "type": "object",
        "description": "Only notify for matching events, e.g. {'resource_type': 'image'}",
    },
    "auth_scheme": {
        "type": "string",
        "enum": ["default", "legacy_hmac", "eddsa_v2"],
        "description": "Signature scheme Cloudinary uses on the notification",
    },
    "payload_template": {
        "description": "Custom payload template as an object or string",
    },
}


_PERSON_ID = {
    "type": "string",
    "description": "Person id from list_people",
    "x-enum-from": "cloudinary.list_people",
    "x-enum-value-path": "$.people[*].id",
    "x-enum-label-path": "$.people[*].name",
}

_LAST_ACCESS_REPORT_ID = {
    "type": "string",
    "description": "Report id from create_last_access_report or list_last_access_reports",
    "x-enum-from": "cloudinary.list_last_access_reports",
    "x-enum-value-path": "$.reports[*].id",
    "x-enum-label-path": "$.reports[*].created_at",
}

_FOLDER_EXTERNAL_ID = {
    "type": "string",
    "description": "Folder external_id from list_folders",
    "x-enum-from": "cloudinary.list_folders",
    "x-enum-value-path": "$.folders[*].external_id",
    "x-enum-label-path": "$.folders[*].path",
}

_LIVE_STREAM_ID = {
    "type": "string",
    "description": "Live stream id from list_live_streams",
    "x-enum-from": "cloudinary.list_live_streams",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].name",
}

_LIVE_OUTPUT_ID = {
    "type": "string",
    "description": "Output id from list_live_stream_outputs for the same live stream",
}

_TASK_ID = {
    "type": "string",
    "description": "task_id returned by an async request",
}

_EXPIRES_AT = {
    "type": "integer",
    "description": "Unix time when the URL stops working; Cloudinary default is one hour",
}

_ANALYSIS_TYPES = [
    "ai_vision_general",
    "ai_vision_moderation",
    "ai_vision_tagging",
    "captioning",
    "cld_fashion",
    "cld_text",
    "coco",
    "google_logo_detection",
    "google_tagging",
    "human_anatomy",
    "image_quality",
    "lvis",
    "shop_classifier",
    "unidet",
    "watermark_detection",
]

_LIVE_STREAM_PROPS = {
    "name": {"type": "string", "description": "Display name for the live stream"},
    "idle_timeout_sec": {
        "type": "integer",
        "minimum": 1,
        "description": "Seconds without input before the stream goes idle",
    },
    "max_runtime_sec": {
        "type": "integer",
        "minimum": 1,
        "description": "Maximum seconds the stream may run before it stops",
    },
}

_LIVE_OUTPUT_PROPS = {
    "name": {"type": "string", "description": "Display name for the output"},
    "uri": {
        "type": "string",
        "description": "rtmp://, rtmps:// or srt:// destination for simulcast, e.g. from YouTube",
    },
    "stream_key": {
        "type": "string",
        "description": "Stream key issued by the simulcast destination",
    },
    "public_id": {
        "type": "string",
        "description": "public_id for the archive video asset",
    },
}

_GENERATION_PROPS = {
    "prompt": {
        "type": "string",
        "description": "Text describing the image to generate",
    },
    "model_id": {
        "type": "string",
        "description": "Exact model id, e.g. 'flux-2-pro'; omit for Cloudinary's default",
    },
    "model_family": {
        "type": "string",
        "description": "Model family, e.g. 'nano-banana', 'flux', 'recraft', 'gpt-image'",
    },
    "model_tier": {
        "type": "string",
        "enum": ["standard", "premium"],
        "description": "Tier within model_family",
    },
    "auto_model": {
        "type": "boolean",
        "description": "Let Cloudinary choose the model for each request",
    },
    "model_preference": {
        "type": "string",
        "enum": [
            "balanced",
            "quality",
            "economy",
            "balanced_fast",
            "quality_fast",
            "economy_fast",
        ],
        "description": "Trade-off Cloudinary uses when auto_model is true",
    },
    "aspect_ratio": {
        "type": "string",
        "description": "Output aspect ratio, e.g. '16:9'",
    },
    "resolution": {
        "type": "string",
        "description": "Output resolution with aspect_ratio, e.g. '1K' or '2K'",
    },
    "width": {"type": "integer", "minimum": 1, "description": "Output width in pixels"},
    "height": {
        "type": "integer",
        "minimum": 1,
        "description": "Output height in pixels",
    },
    "format": {"type": "string", "description": "Requested output format, e.g. 'png'"},
    "target_type": {
        "type": "string",
        "enum": ["managed_asset", "temporary"],
        "default": "managed_asset",
        "description": "Store as a permanent asset or a temporary, expiring one",
    },
    "public_id": {"type": "string", "description": "public_id for the stored asset"},
    "upload_preset": _UPLOAD_PRESET_NAME,
    "seed": {
        "type": "integer",
        "description": "Seed for reproducible output on models that support it",
    },
    "async": {
        "type": "boolean",
        "default": False,
        "description": "Return a task_id to poll with get_generation_task instead of waiting",
    },
}


_ASSET_DETAIL_PROPS = {
    "type": _DELIVERY_TYPE,
    "include_media_metadata": {
        "type": "boolean",
        "default": False,
        "description": "Include IPTC, XMP, and Exif metadata",
    },
    "include_quality_analysis": {
        "type": "boolean",
        "default": False,
        "description": "Include image quality scores",
    },
    "include_accessibility_analysis": {
        "type": "boolean",
        "default": False,
        "description": "Include color accessibility scores",
    },
    "include_pages": {
        "type": "boolean",
        "default": False,
        "description": "Include the page count of multi-page documents",
    },
    "include_phash": {
        "type": "boolean",
        "default": False,
        "description": "Include the perceptual hash used for similarity checks",
    },
    "include_coordinates": {
        "type": "boolean",
        "default": False,
        "description": "Include saved custom and face crop coordinates",
    },
    "include_versions": {
        "type": "boolean",
        "default": False,
        "description": "Include backed-up versions; costs 10 extra rate-limit units",
    },
    "include_related": {
        "type": "boolean",
        "default": False,
        "description": "Include related assets",
    },
    "related_next_cursor": {
        "type": "string",
        "description": "related_next_cursor from a previous get_asset result",
    },
    "max_derived": {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "default": 10,
        "description": "Maximum derived assets to return, up to 100",
    },
    "derived_next_cursor": {
        "type": "string",
        "description": "derived_next_cursor from a previous get_asset result",
    },
}

CAPABILITIES = [
    {
        "capability_id": "cloudinary.upload",
        "provider": "cloudinary",
        "description": (
            "Upload an asset by remote URL or base64 inline. Cloudinary fetches "
            "the URL or ingests the inline data and returns canonical metadata + "
            "delivery URLs."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "type": "string",
                    "description": (
                        "Public URL, data: URI, or base64 string. Cloudinary "
                        "fetches if URL; ingests if inline."
                    ),
                },
                "resource_type": _RESOURCE_TYPE_WRITE,
                "public_id": {
                    "type": "string",
                    "description": "Optional; Cloudinary auto-generates if absent",
                },
                "folder": {
                    "type": "string",
                    "description": "Path-style folder prefix; created on demand",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Comma-joined on the wire",
                },
                "context": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Key/value metadata pairs; sent as 'k1=v1|k2=v2'",
                },
                "overwrite": {"type": "boolean", "default": False},
                "unique_filename": {"type": "boolean", "default": True},
                "use_filename": {"type": "boolean", "default": False},
                "transformation": {
                    "type": "string",
                    "description": (
                        "Eager transformation string applied at upload, e.g. "
                        "'c_fill,h_500,w_500'"
                    ),
                },
                "moderation": {
                    "type": "string",
                    "enum": [
                        "manual",
                        "metascan",
                        "webpurify",
                        "aws_rek",
                        "google_video_moderation",
                        "duplicate",
                    ],
                },
                "categorization": {
                    "type": "string",
                    "description": (
                        "AI tagging add-on, e.g. 'google_tagging' or "
                        "'aws_rek_tagging'. Requires the add-on to be enabled."
                    ),
                },
                "auto_tagging": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "Confidence threshold (0-1) for AI auto-tagging",
                },
            },
            "required": ["file"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_asset",
        "provider": "cloudinary",
        "description": "Read full metadata for one asset by public_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                "include_colors": {"type": "boolean", "default": False},
                "include_image_metadata": {"type": "boolean", "default": False},
                "include_faces": {"type": "boolean", "default": False},
                **_ASSET_DETAIL_PROPS,
            },
            "required": ["public_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_resources",
        "provider": "cloudinary",
        "description": (
            "List assets, optionally filtered by tag, prefix, or context. "
            "Paginates with next_cursor."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_type": _RESOURCE_TYPE_READ,
                "type": {
                    "type": "string",
                    "enum": ["upload", "private", "authenticated"],
                    "default": "upload",
                },
                "prefix": {
                    "type": "string",
                    "description": "Public_id prefix filter, e.g. 'avatars/'",
                },
                "tags": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include tags in results",
                },
                "context": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include context metadata in results",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 50,
                },
                "next_cursor": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.search",
        "provider": "cloudinary",
        "description": (
            "Search assets with Cloudinary's expression syntax "
            "(Lucene-like: 'tags:hero AND uploaded_at>2026-01-01')."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Search expression; empty string matches all",
                },
                "sort_by": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": {
                            "type": "string",
                            "enum": ["asc", "desc"],
                        },
                    },
                    "description": "e.g. [{'uploaded_at': 'desc'}]",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 50,
                },
                "next_cursor": {"type": "string"},
                "with_field": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "context",
                            "tags",
                            "image_metadata",
                            "image_analysis",
                        ],
                    },
                    "description": "Include these expensive fields in results",
                },
                "aggregate": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "resource_type",
                            "type",
                            "pixels",
                            "duration",
                            "format",
                            "bytes",
                        ],
                    },
                },
            },
            "required": ["expression"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_asset",
        "provider": "cloudinary",
        "description": (
            "Delete one or more assets by public_id. Destructive — requires "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 100,
                },
                "resource_type": _RESOURCE_TYPE_READ,
                "invalidate": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Invalidate CDN cache; counts against monthly "
                        "invalidation quota (usually 1000/month)"
                    ),
                },
            },
            "required": ["public_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_by_tag",
        "provider": "cloudinary",
        "description": (
            "Bulk delete all assets with the given tag. Destructive — requires "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {"type": "string"},
                "resource_type": _RESOURCE_TYPE_READ,
            },
            "required": ["tag"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.rename",
        "provider": "cloudinary",
        "description": (
            "Rename an asset's public_id (also moves between folders by "
            "changing the prefix)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_public_id": {"type": "string"},
                "to_public_id": {"type": "string"},
                "resource_type": _RESOURCE_TYPE_READ,
                "overwrite": {"type": "boolean", "default": False},
                "invalidate": {
                    "type": "boolean",
                    "default": False,
                    "description": "Invalidate CDN cache (counts against quota)",
                },
            },
            "required": ["from_public_id", "to_public_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_tags",
        "provider": "cloudinary",
        "description": "Add, remove, or replace tags on one or many assets.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {
                    "type": "string",
                    "description": "Single tag (use 'tags' for multiple)",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Joined comma-separated on the wire",
                },
                "public_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 1000,
                },
                "command": {
                    "type": "string",
                    "enum": [
                        "add",
                        "remove",
                        "replace",
                        "remove_all",
                        "set_exclusive",
                    ],
                    "default": "add",
                },
                "resource_type": _RESOURCE_TYPE_READ,
            },
            "required": ["public_ids", "command"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_context",
        "provider": "cloudinary",
        "description": "Add or remove context (key/value metadata) on assets.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "context": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Sent as 'k1=v1|k2=v2' on the wire",
                },
                "public_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 1000,
                },
                "command": {
                    "type": "string",
                    "enum": ["add", "remove_all"],
                    "default": "add",
                },
                "resource_type": _RESOURCE_TYPE_READ,
            },
            "required": ["public_ids", "command"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_folders",
        "provider": "cloudinary",
        "description": "List folders (root or under a parent path).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": (
                        "Empty (omit) = root; otherwise a folder path like "
                        "'avatars/users'"
                    ),
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 50,
                },
                "next_cursor": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_folder",
        "provider": "cloudinary",
        "description": (
            "Create an empty folder. Folders auto-exist when an asset is "
            "uploaded into them; use this only to declare empty paths."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Folder path to create",
                },
            },
            "required": ["path"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.transform_url",
        "provider": "cloudinary",
        "description": (
            "Generate a delivery URL for an asset with the requested "
            "transformation. Pure URL builder — no HTTP call."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                "transformation": {
                    "type": "string",
                    "description": (
                        "Cloudinary transform string, e.g. "
                        "'c_fill,w_500,h_500,f_auto,q_auto'"
                    ),
                },
                "format": {
                    "type": "string",
                    "description": "Output extension override, e.g. 'webp'",
                },
                "version": {
                    "type": "integer",
                    "description": "Optional asset version for cache busting",
                },
                "sign_url": {
                    "type": "boolean",
                    "default": False,
                    "description": "Sign URL for private/authenticated assets",
                },
            },
            "required": ["public_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_tags",
        "provider": "cloudinary",
        "description": "Enumerate tags currently in use on the account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_type": _RESOURCE_TYPE_READ,
                "prefix": {"type": "string"},
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "next_cursor": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.generate_archive",
        "provider": "cloudinary",
        "description": (
            "Generate a ZIP of assets selected by public_ids/tags/prefix; "
            "useful for bulk export."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_type": _RESOURCE_TYPE_READ,
                "mode": {
                    "type": "string",
                    "enum": ["create", "download"],
                    "default": "download",
                    "description": (
                        "'create' stores archive in account; 'download' returns "
                        "a transient URL"
                    ),
                },
                "tags": {"type": "array", "items": {"type": "string"}},
                "public_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 1000,
                },
                "prefixes": {"type": "array", "items": {"type": "string"}},
                "expires_at": {
                    "type": "integer",
                    "description": "For mode=download; URL TTL as unix seconds",
                },
                "target_format": {
                    "type": "string",
                    "enum": ["zip", "tgz"],
                    "default": "zip",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_usage",
        "provider": "cloudinary",
        "description": (
            "Account-level quota and usage (credits, storage, bandwidth, "
            "transformations)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.ping",
        "provider": "cloudinary",
        "description": "Health check; verifies credentials by hitting /ping.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_config",
        "provider": "cloudinary",
        "description": "Read the product environment's configuration, including folder mode.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_settings": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include settings such as folder_mode (dynamic or fixed)",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_resources_by_asset_folder",
        "provider": "cloudinary",
        "description": (
            "List assets directly inside one asset folder (dynamic folder mode only)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_folder": _FOLDER_PATH_PROP,
                **_LISTING_PROPS,
            },
            "required": ["asset_folder"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_resources_by_asset_ids",
        "provider": "cloudinary",
        "description": "Fetch several assets at once by their immutable asset_id values.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_ids": _ASSET_IDS_PROP,
                **_LISTING_FLAG_PROPS,
            },
            "required": ["asset_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_resources_by_tag",
        "provider": "cloudinary",
        "description": "List assets that carry a given tag. Paginates with next_cursor.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": _TAG_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                **_LISTING_PROPS,
            },
            "required": ["tag"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_resources_by_context",
        "provider": "cloudinary",
        "description": (
            "List assets that have a context key, optionally with a specific value."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Context key to match, e.g. 'alt'",
                },
                "value": {
                    "type": "string",
                    "description": "Only match assets where the key has this value",
                },
                "resource_type": _RESOURCE_TYPE_READ,
                **_LISTING_PROPS,
            },
            "required": ["key"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_resources_in_moderation",
        "provider": "cloudinary",
        "description": "List assets in a moderation queue with a given status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "moderation_kind": {
                    "type": "string",
                    "enum": [
                        "manual",
                        "webpurify",
                        "aws_rek",
                        "aws_rek_video",
                        "perception_point",
                        "google_video_moderation",
                        "duplicate",
                    ],
                    "description": "Moderation type the assets were submitted to",
                },
                "status": {
                    "type": "string",
                    "enum": ["pending", "approved", "rejected", "queued", "aborted"],
                    "description": "Moderation status to filter on",
                },
                "resource_type": _RESOURCE_TYPE_READ,
                **_LISTING_PROPS,
            },
            "required": ["moderation_kind", "status"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_asset_by_asset_id",
        "provider": "cloudinary",
        "description": "Read full metadata for one asset by its immutable asset_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_id": _ASSET_ID_PROP,
                "include_colors": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include predominant color analysis",
                },
                "include_image_metadata": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include embedded Exif, IPTC and XMP metadata",
                },
                "include_faces": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include detected face coordinates",
                },
                **{
                    k: _ASSET_DETAIL_PROPS[k]
                    for k in (
                        "include_quality_analysis",
                        "include_accessibility_analysis",
                        "include_pages",
                        "include_phash",
                        "include_coordinates",
                        "include_versions",
                        "max_derived",
                    )
                },
                "derived_next_cursor": {
                    "type": "string",
                    "description": "derived_next_cursor from a previous result for this asset",
                },
            },
            "required": ["asset_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.visual_search",
        "provider": "cloudinary",
        "description": "Find images that look like an image URL, an asset_id, or a text description. Needs Visual Search.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "image_url": {
                    "type": "string",
                    "description": "Public URL of a reference image",
                },
                "image_asset_id": {
                    "type": "string",
                    "description": "asset_id of a reference image from list_resources or search",
                },
                "text": {
                    "type": "string",
                    "description": "Text description to match, e.g. 'red shoes'",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_asset",
        "provider": "cloudinary",
        "description": "Update an asset's tags, context, metadata, name, folder, moderation or add-ons by public_id.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                **_ASSET_UPDATE_PROPS,
            },
            "required": ["public_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_asset_by_asset_id",
        "provider": "cloudinary",
        "description": "Update an asset's tags, context, metadata, name, folder, moderation or add-ons by asset_id.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_id": _ASSET_ID_PROP,
                **_ASSET_UPDATE_PROPS,
            },
            "required": ["asset_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.restore_assets",
        "provider": "cloudinary",
        "description": (
            "Restore deleted or overwritten assets from backup by public_id. "
            "Requires backups to be enabled."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_ids": _PUBLIC_IDS_PROP,
                "versions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Version ids from get_asset_by_asset_id, in public_ids order",
                },
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
            },
            "required": ["public_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.restore_assets_by_asset_id",
        "provider": "cloudinary",
        "description": (
            "Restore deleted or overwritten assets from backup by asset_id. "
            "Requires backups to be enabled."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_ids": _ASSET_IDS_PROP,
                "versions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Version ids from get_asset_by_asset_id, in asset_ids order",
                },
            },
            "required": ["asset_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.add_related_assets",
        "provider": "cloudinary",
        "description": "Relate an asset (by public_id) to up to 10 other assets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                "assets_to_relate": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10,
                    "description": "Assets as 'resource_type/type/public_id', e.g. 'image/upload/dog'",
                },
            },
            "required": ["public_id", "assets_to_relate"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_related_assets",
        "provider": "cloudinary",
        "description": "Remove relations between an asset (by public_id) and other assets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                "assets_to_unrelate": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10,
                    "description": "Assets as 'resource_type/type/public_id', e.g. 'image/upload/dog'",
                },
            },
            "required": ["public_id", "assets_to_unrelate"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.add_related_assets_by_asset_id",
        "provider": "cloudinary",
        "description": "Relate an asset (by asset_id) to up to 10 other assets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_id": _ASSET_ID_PROP,
                "assets_to_relate": {**_ASSET_IDS_PROP, "maxItems": 10},
            },
            "required": ["asset_id", "assets_to_relate"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_related_assets_by_asset_id",
        "provider": "cloudinary",
        "description": "Remove relations between an asset (by asset_id) and other assets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_id": _ASSET_ID_PROP,
                "assets_to_unrelate": {**_ASSET_IDS_PROP, "maxItems": 10},
            },
            "required": ["asset_id", "assets_to_unrelate"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_assets_by_asset_id",
        "provider": "cloudinary",
        "description": "Delete up to 100 assets by asset_id.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_ids": _ASSET_IDS_PROP,
                "keep_original": {
                    "type": "boolean",
                    "default": False,
                    "description": "Only delete derived versions and keep the original asset",
                },
                "invalidate": {
                    "type": "boolean",
                    "default": False,
                    "description": "Invalidate CDN cache; counts against the monthly invalidation quota",
                },
            },
            "required": ["asset_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_by_prefix",
        "provider": "cloudinary",
        "description": "Delete assets whose public_id starts with a prefix, up to 1000 per call.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prefix": {
                    "type": "string",
                    "description": "public_id prefix to delete, e.g. 'campaigns/2024/'",
                },
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                "invalidate": {
                    "type": "boolean",
                    "default": False,
                    "description": "Invalidate CDN cache; counts against the monthly invalidation quota",
                },
                "next_cursor": _DELETE_NEXT_CURSOR,
            },
            "required": ["prefix"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_derived_resources",
        "provider": "cloudinary",
        "description": "Delete derived (transformed) versions by derived resource id.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "derived_resource_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Derived ids from the 'derived' list of get_asset results",
                },
            },
            "required": ["derived_resource_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_backed_up_versions",
        "provider": "cloudinary",
        "description": "Permanently delete backed up versions of an asset.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_id": _ASSET_ID_PROP,
                "version_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Version ids from get_asset_by_asset_id with include_versions",
                },
            },
            "required": ["asset_id", "version_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.search_folders",
        "provider": "cloudinary",
        "description": "Search folders with Cloudinary's expression syntax, e.g. 'name:sample'.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Folder search expression, e.g. 'path:avatars/*'; omit to match all",
                },
                "sort_by": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": {
                            "type": "string",
                            "enum": ["asc", "desc"],
                        },
                    },
                    "description": "Sort order, e.g. [{'created_at': 'desc'}]",
                },
                "max_results": _max_results(50),
                "next_cursor": _NEXT_CURSOR,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.rename_folder",
        "provider": "cloudinary",
        "description": "Rename or move a folder (dynamic folder mode only).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": _FOLDER_PATH_PROP,
                "to_folder": {
                    "type": "string",
                    "description": "New full folder path, e.g. 'archive/avatars'",
                },
            },
            "required": ["path", "to_folder"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_folder",
        "provider": "cloudinary",
        "description": "Delete an empty folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "path": _FOLDER_PATH_PROP,
                "skip_backup": {
                    "type": "boolean",
                    "default": False,
                    "description": "Skip backing up assets that were in the folder",
                },
            },
            "required": ["path"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_metadata_fields",
        "provider": "cloudinary",
        "description": "List the structured metadata fields defined on the account.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_metadata_field",
        "provider": "cloudinary",
        "description": "Read one structured metadata field definition.",
        "parameter_schema": {
            "type": "object",
            "properties": {"external_id": _METADATA_FIELD_ID},
            "required": ["external_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_metadata_field",
        "provider": "cloudinary",
        "description": "Create a metadata field. Needs type and label; enum and set fields need datasource_values.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["string", "integer", "date", "enum", "set"],
                    "description": "Field type; enum is single select, set is multi select",
                },
                "label": {
                    "type": "string",
                    "description": "Field label shown in the console",
                },
                **_METADATA_FIELD_PROPS,
            },
            "required": ["type", "label"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_metadata_field",
        "provider": "cloudinary",
        "description": "Update a structured metadata field's label, rules, or default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": _METADATA_FIELD_ID,
                "label": {
                    "type": "string",
                    "description": "New field label",
                },
                **{
                    k: v for k, v in _METADATA_FIELD_PROPS.items() if k != "external_id"
                },
            },
            "required": ["external_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_metadata_field",
        "provider": "cloudinary",
        "description": "Delete a structured metadata field and its values on all assets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"external_id": _METADATA_FIELD_ID},
            "required": ["external_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_metadata_datasource",
        "provider": "cloudinary",
        "description": "Add or update list options of an enum or set metadata field.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": _METADATA_FIELD_ID,
                "values": {
                    **_METADATA_FIELD_PROPS["datasource_values"],
                    "minItems": 1,
                    "description": "Options to upsert; matching external_id entries are updated",
                },
            },
            "required": ["external_id", "values"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_metadata_datasource_entries",
        "provider": "cloudinary",
        "description": "Deactivate list options of an enum or set metadata field.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": _METADATA_FIELD_ID,
                "entry_external_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Option external_ids from get_metadata_field's datasource",
                },
            },
            "required": ["external_id", "entry_external_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.restore_metadata_datasource_entries",
        "provider": "cloudinary",
        "description": "Reactivate previously deleted list options of a metadata field.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": _METADATA_FIELD_ID,
                "entry_external_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Option external_ids from get_metadata_field's datasource",
                },
            },
            "required": ["external_id", "entry_external_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.reorder_metadata_datasource",
        "provider": "cloudinary",
        "description": "Sort the list options of an enum or set metadata field by value.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": _METADATA_FIELD_ID,
                "direction": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "asc",
                    "description": "Sort direction for the option values",
                },
            },
            "required": ["external_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.search_metadata_datasource",
        "provider": "cloudinary",
        "description": "Search list options across all enum and set metadata fields.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "term": {
                    "type": "string",
                    "description": "Text to match against option values",
                },
                "max_results": _max_results(100),
            },
            "required": ["term"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_metadata_rules",
        "provider": "cloudinary",
        "description": "List conditional metadata rules, active and inactive.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_metadata_rule",
        "provider": "cloudinary",
        "description": "Create a conditional metadata rule linking two fields.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "metadata_field_id": {
                    **_METADATA_FIELD_ID,
                    "description": "Dependent field external_id from list_metadata_fields",
                },
                "condition": {
                    "type": "object",
                    "description": "When to apply, e.g. {'metadata_field_id': 'brand', 'equals': 'x'}",
                },
                "result": {
                    "type": "object",
                    "description": "What to apply, e.g. {'enable': true, 'activate_values': 'all'}",
                },
                "name": {
                    "type": "string",
                    "description": "Optional rule name",
                },
            },
            "required": ["metadata_field_id", "condition", "result"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_metadata_rule",
        "provider": "cloudinary",
        "description": "Update or activate/deactivate a conditional metadata rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": _METADATA_RULE_ID,
                "metadata_field_id": {
                    **_METADATA_FIELD_ID,
                    "description": "Dependent field external_id from list_metadata_fields",
                },
                "condition": {
                    "type": "object",
                    "description": "When to apply, e.g. {'metadata_field_id': 'brand', 'equals': 'x'}",
                },
                "result": {
                    "type": "object",
                    "description": "What to apply, e.g. {'enable': true, 'activate_values': 'all'}",
                },
                "name": {"type": "string", "description": "New rule name"},
                "state": {
                    "type": "string",
                    "enum": ["active", "inactive"],
                    "description": "Turn the rule on or off",
                },
            },
            "required": ["external_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_metadata_rule",
        "provider": "cloudinary",
        "description": "Delete a conditional metadata rule. Its conditions stop applying to the fields it targets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"external_id": _METADATA_RULE_ID},
            "required": ["external_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_upload_presets",
        "provider": "cloudinary",
        "description": "List upload presets. Paginates with next_cursor.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": _max_results(50),
                "next_cursor": _NEXT_CURSOR,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_upload_preset",
        "provider": "cloudinary",
        "description": "Read one upload preset's settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {"name": _UPLOAD_PRESET_NAME},
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_upload_preset",
        "provider": "cloudinary",
        "description": "Create an upload preset that bundles upload options under a name.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Preset name; Cloudinary generates one if absent",
                },
                **_UPLOAD_PRESET_PROPS,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_upload_preset",
        "provider": "cloudinary",
        "description": "Change an upload preset. Later uploads that name it use the new settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _UPLOAD_PRESET_NAME,
                **_UPLOAD_PRESET_PROPS,
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_upload_preset",
        "provider": "cloudinary",
        "description": "Delete an upload preset. Uploads that name this preset start failing.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"name": _UPLOAD_PRESET_NAME},
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_upload_mappings",
        "provider": "cloudinary",
        "description": "List auto-upload folder mappings to remote URL prefixes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": _max_results(50),
                "next_cursor": _NEXT_CURSOR,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_upload_mapping",
        "provider": "cloudinary",
        "description": "Read the remote URL template for one auto-upload folder.",
        "parameter_schema": {
            "type": "object",
            "properties": {"folder": _UPLOAD_MAPPING_FOLDER},
            "required": ["folder"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_upload_mapping",
        "provider": "cloudinary",
        "description": "Map a folder to a remote URL prefix for lazy auto-upload.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder": {
                    "type": "string",
                    "description": "Folder name to map, e.g. 'remote_media'",
                },
                "template": {
                    "type": "string",
                    "description": "https URL prefix assets are fetched from, e.g. 'https://example.com/img/'",
                },
            },
            "required": ["folder", "template"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_upload_mapping",
        "provider": "cloudinary",
        "description": "Change the remote URL prefix of an auto-upload folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder": _UPLOAD_MAPPING_FOLDER,
                "template": {
                    "type": "string",
                    "description": "New https URL prefix assets are fetched from",
                },
            },
            "required": ["folder", "template"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_upload_mapping",
        "provider": "cloudinary",
        "description": "Remove an auto-upload folder mapping.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"folder": _UPLOAD_MAPPING_FOLDER},
            "required": ["folder"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_transformations",
        "provider": "cloudinary",
        "description": "List named and derived transformations. Paginates with next_cursor.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "named": {
                    "type": "boolean",
                    "description": "true for named only, false for unnamed only; omit for all",
                },
                "max_results": _max_results(100),
                "next_cursor": _NEXT_CURSOR,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_transformation",
        "provider": "cloudinary",
        "description": "Read one transformation and the derived assets that use it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transformation": _TRANSFORMATION_NAME,
                "max_results": _max_results(50),
                "next_cursor": _NEXT_CURSOR,
            },
            "required": ["transformation"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_transformation",
        "provider": "cloudinary",
        "description": "Create a named transformation usable as t_<name> in delivery URLs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name for the transformation, e.g. 'thumb_square'",
                },
                "definition": {
                    "type": "string",
                    "description": "Transformation string, e.g. 'c_fill,w_150,h_150,g_face'",
                },
                "allowed_for_strict": {
                    "type": "boolean",
                    "default": True,
                    "description": "Allow this transformation when strict transformations are on",
                },
            },
            "required": ["name", "definition"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_transformation",
        "provider": "cloudinary",
        "description": "Change a named transformation's definition or strict flag. Derived assets are not regenerated.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transformation": _TRANSFORMATION_NAME,
                "definition": {
                    "type": "string",
                    "description": "New transformation string, e.g. 'c_fill,w_200,h_200'",
                },
                "allowed_for_strict": {
                    "type": "boolean",
                    "description": "Allow this transformation when strict transformations are on",
                },
            },
            "required": ["transformation"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_transformation",
        "provider": "cloudinary",
        "description": "Delete a transformation and its derived assets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"transformation": _TRANSFORMATION_NAME},
            "required": ["transformation"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_streaming_profiles",
        "provider": "cloudinary",
        "description": "List built-in and custom adaptive streaming profiles.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_streaming_profile",
        "provider": "cloudinary",
        "description": "Read one adaptive streaming profile and its renditions.",
        "parameter_schema": {
            "type": "object",
            "properties": {"name": _STREAMING_PROFILE_NAME},
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_streaming_profile",
        "provider": "cloudinary",
        "description": "Create a custom adaptive streaming profile for HLS or MPEG-DASH.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Profile name used as sp_<name>, e.g. 'custom_hd'",
                },
                **_STREAMING_PROFILE_PROPS,
            },
            "required": ["name", "representations"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_streaming_profile",
        "provider": "cloudinary",
        "description": "Replace the renditions of a streaming profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _STREAMING_PROFILE_NAME,
                **_STREAMING_PROFILE_PROPS,
            },
            "required": ["name", "representations"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_streaming_profile",
        "provider": "cloudinary",
        "description": "Delete a custom streaming profile or revert a modified built-in one.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"name": _STREAMING_PROFILE_NAME},
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_triggers",
        "provider": "cloudinary",
        "description": "List webhook notification triggers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_type": {
                    "type": "string",
                    "enum": _TRIGGER_EVENT_TYPES,
                    "description": "Only list triggers for this event type",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_trigger",
        "provider": "cloudinary",
        "description": "Register an https webhook that Cloudinary calls with asset details when an event happens.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {
                    "type": "string",
                    "description": "https URL that receives the notifications",
                },
                "event_type": {
                    "type": "string",
                    "enum": _TRIGGER_EVENT_TYPES,
                    "description": "Event that fires the notification",
                },
                **_TRIGGER_PROPS,
            },
            "required": ["uri", "event_type"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_trigger",
        "provider": "cloudinary",
        "description": "Change a trigger's URL, filter, or signing scheme.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_id": _TRIGGER_ID,
                "new_uri": {
                    "type": "string",
                    "description": "New https URL that receives the notifications",
                },
                **_TRIGGER_PROPS,
            },
            "required": ["trigger_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_trigger",
        "provider": "cloudinary",
        "description": "Delete a webhook trigger. Cloudinary stops calling its URL for that event type.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"trigger_id": _TRIGGER_ID},
            "required": ["trigger_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.test_trigger",
        "provider": "cloudinary",
        "description": (
            "Check whether sample event data passes a trigger's filter. "
            "No notification is sent."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_id": _TRIGGER_ID,
                "sample_data": {
                    "type": "object",
                    "description": "Event fields to test, e.g. {'resource_type': 'image', 'folder': 'x'}",
                },
            },
            "required": ["trigger_id", "sample_data"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.destroy_asset",
        "provider": "cloudinary",
        "description": "Permanently delete a single asset by public_id via the Upload API.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                "invalidate": {
                    "type": "boolean",
                    "default": False,
                    "description": "Invalidate CDN cache; counts against the monthly invalidation quota",
                },
            },
            "required": ["public_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.explicit",
        "provider": "cloudinary",
        "description": "Rework an existing asset: build eager derivatives, retag, set context or metadata, or run add-ons.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                "eager": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Derived transformations to generate, e.g. ['w_400,c_scale']",
                },
                "eager_async": {
                    "type": "boolean",
                    "description": "Generate eager derivatives in the background",
                },
                "invalidate": {
                    "type": "boolean",
                    "description": "Invalidate CDN cache; counts against the monthly invalidation quota",
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Regenerate derivatives that already exist",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Replace the asset's tags with this list",
                },
                "context": _CONTEXT_MAP,
                "metadata": _METADATA_MAP,
                "display_name": _ASSET_UPDATE_PROPS["display_name"],
                "moderation": {
                    "type": "string",
                    "description": "Moderation to request, e.g. 'manual' or 'aws_rek'",
                },
                "categorization": _ASSET_UPDATE_PROPS["categorization"],
                "auto_tagging": _ASSET_UPDATE_PROPS["auto_tagging"],
                "detection": _ASSET_UPDATE_PROPS["detection"],
                "ocr": _ASSET_UPDATE_PROPS["ocr"],
                "raw_convert": _ASSET_UPDATE_PROPS["raw_convert"],
                "background_removal": _ASSET_UPDATE_PROPS["background_removal"],
                "face_coordinates": _ASSET_UPDATE_PROPS["face_coordinates"],
                "custom_coordinates": _ASSET_UPDATE_PROPS["custom_coordinates"],
                "quality_analysis": {
                    "type": "boolean",
                    "description": "Return a quality analysis score",
                },
                "accessibility_analysis": {
                    "type": "boolean",
                    "description": "Return a color accessibility analysis",
                },
            },
            "required": ["public_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.explode",
        "provider": "cloudinary",
        "description": "Create a derived image for every page of a PDF or frame of an animation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "transformation": {
                    "type": "string",
                    "description": "Transformation that includes pg_all, e.g. 'pg_all,w_800'",
                },
                "type": _DELIVERY_TYPE,
                "format": {
                    "type": "string",
                    "description": "Output format for each page, e.g. 'png'",
                },
            },
            "required": ["public_id", "transformation"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_multi",
        "provider": "cloudinary",
        "description": "Combine tagged images or image URLs into an animated GIF, video, or PDF.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {
                    **_TAG_PROP,
                    "description": "Combine all images with this tag, from list_tags",
                },
                "urls": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Combine these image URLs instead of a tag",
                },
                "transformation": {
                    "type": "string",
                    "description": "Transformation applied to every frame, e.g. 'w_500,c_fill/dl_200'",
                },
                "format": {
                    "type": "string",
                    "enum": ["gif", "png", "webp", "mp4", "webm", "pdf"],
                    "default": "gif",
                    "description": "Output format",
                },
                "async": {
                    "type": "boolean",
                    "description": "Generate the output in the background",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_text_image",
        "provider": "cloudinary",
        "description": "Generate and store an image that renders a text string.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to render"},
                "public_id": {
                    "type": "string",
                    "description": "Optional public_id; Cloudinary generates one if absent",
                },
                "font_family": {
                    "type": "string",
                    "description": "Font family, e.g. 'Arial'",
                },
                "font_size": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Font size in points; default 12",
                },
                "font_color": {
                    "type": "string",
                    "description": "Color name or hex, e.g. 'red' or '#FF0000'",
                },
                "font_weight": {
                    "type": "string",
                    "enum": ["normal", "bold"],
                    "description": "Font weight",
                },
                "font_style": {
                    "type": "string",
                    "enum": ["normal", "italic"],
                    "description": "Font style",
                },
                "background": {
                    "type": "string",
                    "description": "Background color name or hex; default transparent",
                },
                "opacity": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Text opacity from 0 to 100",
                },
                "text_decoration": {
                    "type": "string",
                    "enum": ["none", "underline"],
                    "description": "Text decoration",
                },
            },
            "required": ["text"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_metadata",
        "provider": "cloudinary",
        "description": "Set structured metadata values on one or many assets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_ids": {**_PUBLIC_IDS_PROP, "maxItems": 1000},
                "metadata": _METADATA_MAP,
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                "clear_invalid": _ASSET_UPDATE_PROPS["clear_invalid"],
            },
            "required": ["public_ids", "metadata"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_all_resources",
        "provider": "cloudinary",
        "description": "Delete every asset of one resource type and delivery type, up to 1000 per call.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                "keep_original": {
                    "type": "boolean",
                    "default": False,
                    "description": "Delete only derived assets and keep the originals",
                },
                "transformations": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only delete derived assets made with these transformations",
                },
                "invalidate": {
                    "type": "boolean",
                    "default": False,
                    "description": "Invalidate CDN cache; counts against the monthly invalidation quota",
                },
                "next_cursor": _DELETE_NEXT_CURSOR,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_last_access_report",
        "provider": "cloudinary",
        "description": "Start a report of assets by when they were last delivered. Enterprise plan, on request.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_date": {
                    "type": "string",
                    "description": "Include assets last accessed after this date (yyyy-mm-dd)",
                },
                "to_date": {
                    "type": "string",
                    "description": "Include assets last accessed before this date (yyyy-mm-dd)",
                },
                "resource_type": {
                    "type": "string",
                    "enum": ["image", "video", "raw"],
                    "description": "Only this resource type; omit for all types",
                },
                "type": {
                    "type": "string",
                    "description": "Only this delivery type, e.g. 'upload'; omit for all types",
                },
                "exclude_folders": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 50,
                    "description": "Folder paths from list_folders to leave out, up to 50",
                },
                "sort_by": {
                    "type": "string",
                    "enum": ["accessed_at", "resource_type", "created_at"],
                    "default": "accessed_at",
                    "description": "Field the report rows are sorted by",
                },
                "direction": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "asc",
                    "description": "Sort order of the report rows",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_last_access_reports",
        "provider": "cloudinary",
        "description": "List last access reports with their status. Enterprise plan, on request.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": _max_results(10),
                "next_cursor": _NEXT_CURSOR,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_last_access_report",
        "provider": "cloudinary",
        "description": "Read a last access report's status and filters. Rows come from list_last_access_report_resources.",
        "parameter_schema": {
            "type": "object",
            "properties": {"report_id": _LAST_ACCESS_REPORT_ID},
            "required": ["report_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_last_access_report_resources",
        "provider": "cloudinary",
        "description": "List the assets in a finished last access report, with each one's last_access time.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "report_id": _LAST_ACCESS_REPORT_ID,
                "max_results": _max_results(10),
                "next_cursor": _NEXT_CURSOR,
            },
            "required": ["report_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.destroy_asset_by_asset_id",
        "provider": "cloudinary",
        "description": "Permanently delete a single asset by asset_id via the Upload API.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_id": _ASSET_ID_PROP,
                "resource_type": _RESOURCE_TYPE_READ,
                "invalidate": {
                    "type": "boolean",
                    "default": False,
                    "description": "Invalidate CDN cache; counts against the monthly invalidation quota",
                },
            },
            "required": ["asset_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_slideshow",
        "provider": "cloudinary",
        "description": (
            "Create a new video asset from a slideshow manifest of images and videos."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "manifest_transformation": {
                    "type": "string",
                    "description": "Slideshow manifest as a transformation string, e.g. 'fn_render:w_500;h_500;...'",
                },
                "manifest_json": {
                    "type": "object",
                    "description": "Slideshow manifest as JSON with global settings and slides",
                },
                "public_id": {
                    "type": "string",
                    "description": "public_id for the new video; Cloudinary generates one if empty",
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Replace an existing video with the same public_id",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tags to add to the new video",
                },
                "transformation": {
                    "type": "string",
                    "description": "Transformation to apply to the generated video, e.g. 'q_auto'",
                },
                "upload_preset": _UPLOAD_PRESET_NAME,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.private_download_url",
        "provider": "cloudinary",
        "description": "Build a signed, expiring download URL for a private, authenticated, or upload asset.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "public_id": _PUBLIC_ID_PROP,
                "format": {
                    "type": "string",
                    "description": "File format to download, e.g. 'jpg' or 'pdf'",
                },
                "resource_type": _RESOURCE_TYPE_READ,
                "type": {**_DELIVERY_TYPE, "default": "private"},
                "attachment": {
                    "type": "boolean",
                    "default": False,
                    "description": "Make the browser save the file instead of showing it",
                },
                "expires_at": _EXPIRES_AT,
            },
            "required": ["public_id", "format"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.download_by_asset_id_url",
        "provider": "cloudinary",
        "description": (
            "Build a signed, expiring download URL for an asset by asset_id. "
            "No request is sent."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_id": _ASSET_ID_PROP,
                "format": {
                    "type": "string",
                    "description": "Convert to this format before download, e.g. 'png'",
                },
                "transformation": {
                    "type": "string",
                    "description": "Transformation to apply before download, e.g. 'w_500,c_scale'",
                },
                "target_filename": {
                    "type": "string",
                    "description": "File name the browser saves the download as",
                },
                "attachment": {
                    "type": "boolean",
                    "default": False,
                    "description": "Make the browser save the file instead of showing it",
                },
                "streaming_attachment": {
                    "type": "boolean",
                    "default": False,
                    "description": "Stream a video as an attachment; video assets only",
                },
                "expires_at": _EXPIRES_AT,
            },
            "required": ["asset_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.download_backup_url",
        "provider": "cloudinary",
        "description": "Build a signed URL that downloads one backed-up version of an asset without restoring it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "asset_id": _ASSET_ID_PROP,
                "version_id": {
                    "type": "string",
                    "description": "Backup version_id from get_asset with include_versions",
                },
            },
            "required": ["asset_id", "version_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.download_archive_url",
        "provider": "cloudinary",
        "description": "Build a signed URL that streams a ZIP or TGZ of matching assets when opened. Nothing is stored.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Include assets with any of these tags, from list_tags",
                },
                "public_ids": {
                    **_PUBLIC_IDS_PROP,
                    "maxItems": 1000,
                },
                "prefixes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Include assets whose public_id starts with any of these",
                },
                "resource_type": _RESOURCE_TYPE_READ,
                "type": _DELIVERY_TYPE,
                "target_format": {
                    "type": "string",
                    "enum": ["zip", "tgz"],
                    "default": "zip",
                    "description": "Archive format",
                },
                "flatten_folders": {
                    "type": "boolean",
                    "default": False,
                    "description": "Put every file at the archive root instead of in folders",
                },
                "expires_at": _EXPIRES_AT,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_people",
        "provider": "cloudinary",
        "description": "List people found by People Search face recognition. Needs the Assets Enterprise add-on.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name_prefix": {
                    "type": "string",
                    "description": "Only people whose first, middle, or last name starts with this",
                },
                "name_status": {
                    "type": "string",
                    "enum": ["named", "unnamed", "all"],
                    "description": "Filter by whether the person has a name",
                },
                "next_cursor": _NEXT_CURSOR,
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_person",
        "provider": "cloudinary",
        "description": "Read one person's name, status, and thumbnail from People Search.",
        "parameter_schema": {
            "type": "object",
            "properties": {"person_id": _PERSON_ID},
            "required": ["person_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_person_assets",
        "provider": "cloudinary",
        "description": "List assets in which a People Search person appears.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "person_id": _PERSON_ID,
                "expression": {
                    "type": "string",
                    "description": "Search expression to narrow results, e.g. 'folder:events'",
                },
                "next_cursor": _NEXT_CURSOR,
            },
            "required": ["person_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_person",
        "provider": "cloudinary",
        "description": "Rename, hide, or change the thumbnail of a People Search person.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "person_id": _PERSON_ID,
                "name": {"type": "string", "description": "New name for the person"},
                "status": {
                    "type": "string",
                    "enum": ["active", "hidden"],
                    "description": "Hide the person from People Search or show them again",
                },
                "thumbnail_asset_id": {
                    "type": "string",
                    "description": "asset_id from list_person_assets to use as the thumbnail",
                },
            },
            "required": ["person_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_folder_roles",
        "provider": "cloudinary",
        "description": "List the users, groups, and API keys that hold roles on a folder.",
        "parameter_schema": {
            "type": "object",
            "properties": {"folder_external_id": _FOLDER_EXTERNAL_ID},
            "required": ["folder_external_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_folder_roles",
        "provider": "cloudinary",
        "description": (
            "Grant or revoke folder roles for a user, group, or API key. "
            "Changes who can read or edit the folder."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_external_id": _FOLDER_EXTERNAL_ID,
                "principal_type": {
                    "type": "string",
                    "enum": ["user", "group", "apiKey"],
                    "description": "Kind of principal that gets or loses the roles",
                },
                "principal_id": {
                    "type": "string",
                    "description": "User or group id from the Console, or the API key itself",
                },
                "operation": {
                    "type": "string",
                    "enum": ["add", "remove"],
                    "description": "Grant or revoke the roles",
                },
                "roles": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Role ids, e.g. 'cld::role::folder::editor'",
                },
            },
            "required": [
                "folder_external_id",
                "principal_type",
                "principal_id",
                "operation",
                "roles",
            ],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.analyze_asset",
        "provider": "cloudinary",
        "description": "Run an Analyze API model, such as tagging, captioning or moderation, on an asset or URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "analysis_type": {
                    "type": "string",
                    "enum": _ANALYSIS_TYPES,
                    "description": "Analysis model to run",
                },
                "asset_id": {
                    **_ASSET_ID_PROP,
                    "description": "asset_id of a stored asset; use this or uri",
                },
                "uri": {
                    "type": "string",
                    "description": "https:// URL of an external asset; use this or asset_id",
                },
                "prompts": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10,
                    "description": "Questions to ask about the image; ai_vision_general only",
                },
                "rejection_questions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10,
                    "description": "Yes/no questions that flag the image; ai_vision_moderation only",
                },
                "tag_definitions": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "Tag name"},
                            "description": {
                                "type": "string",
                                "description": "When the tag applies",
                            },
                        },
                        "required": ["name", "description"],
                    },
                    "description": "Tags the model may apply; required for ai_vision_tagging",
                },
                "async": {
                    "type": "boolean",
                    "default": False,
                    "description": "Return a task_id to poll with get_analysis_task instead of waiting",
                },
            },
            "required": ["analysis_type"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_analysis_task",
        "provider": "cloudinary",
        "description": "Read the status and result of an async Analyze API request.",
        "parameter_schema": {
            "type": "object",
            "properties": {"task_id": _TASK_ID},
            "required": ["task_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.generate_image",
        "provider": "cloudinary",
        "description": "Generate an image from a text prompt and store it. Uses Image Generation add-on quota.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _GENERATION_PROPS,
            "required": ["prompt"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.generate_image_from_references",
        "provider": "cloudinary",
        "description": (
            "Generate an image from a prompt guided by up to 4 reference images "
            "and store it. Uses add-on quota."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_GENERATION_PROPS,
                "prompt": {
                    "type": "string",
                    "description": "Text describing the image; refer to references as [1], [2]",
                },
                "reference_images": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 4,
                    "items": {
                        "type": "object",
                        "properties": {
                            "url": {
                                "type": "string",
                                "description": "https:// URL of a reference image",
                            },
                            "asset_id": {
                                "type": "string",
                                "description": "asset_id of a stored reference image",
                            },
                        },
                    },
                    "description": "Reference images, each with exactly one of url or asset_id",
                },
            },
            "required": ["prompt", "reference_images"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_generation_task",
        "provider": "cloudinary",
        "description": "Read the status and result of an async image generation request.",
        "parameter_schema": {
            "type": "object",
            "properties": {"task_id": _TASK_ID},
            "required": ["task_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_live_streams",
        "provider": "cloudinary",
        "description": "List live streams with their input and outputs.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_live_stream",
        "provider": "cloudinary",
        "description": "Read one live stream, including its RTMP input and outputs.",
        "parameter_schema": {
            "type": "object",
            "properties": {"live_stream_id": _LIVE_STREAM_ID},
            "required": ["live_stream_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_live_stream",
        "provider": "cloudinary",
        "description": (
            "Create an idle live stream and return its ingest URL and stream key."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_LIVE_STREAM_PROPS,
                "input_type": {
                    "type": "string",
                    "default": "rtmp",
                    "description": "Ingest protocol for the stream input, e.g. 'rtmp'",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_live_stream",
        "provider": "cloudinary",
        "description": "Change a live stream's name or time limits.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"live_stream_id": _LIVE_STREAM_ID, **_LIVE_STREAM_PROPS},
            "required": ["live_stream_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_live_stream",
        "provider": "cloudinary",
        "description": "Delete a live stream and its outputs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"live_stream_id": _LIVE_STREAM_ID},
            "required": ["live_stream_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.activate_live_stream",
        "provider": "cloudinary",
        "description": "Start a live stream so it accepts input and feeds its outputs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"live_stream_id": _LIVE_STREAM_ID},
            "required": ["live_stream_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.idle_live_stream",
        "provider": "cloudinary",
        "description": "Stop a running live stream and return it to idle.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"live_stream_id": _LIVE_STREAM_ID},
            "required": ["live_stream_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.list_live_stream_outputs",
        "provider": "cloudinary",
        "description": "List the HLS, archive, and simulcast outputs of a live stream.",
        "parameter_schema": {
            "type": "object",
            "properties": {"live_stream_id": _LIVE_STREAM_ID},
            "required": ["live_stream_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.get_live_stream_output",
        "provider": "cloudinary",
        "description": "Read one output of a live stream.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_stream_id": _LIVE_STREAM_ID,
                "output_id": _LIVE_OUTPUT_ID,
            },
            "required": ["live_stream_id", "output_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.create_live_stream_output",
        "provider": "cloudinary",
        "description": "Add an HLS, archive, or simulcast output to a live stream. Simulcast pushes to another service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_stream_id": _LIVE_STREAM_ID,
                "type": {
                    "type": "string",
                    "enum": ["hls", "archive", "simulcast"],
                    "description": "Kind of output to add",
                },
                **_LIVE_OUTPUT_PROPS,
                "vendor": {
                    "type": "string",
                    "description": "Simulcast destination vendor, e.g. 'youtube'",
                },
            },
            "required": ["live_stream_id", "type"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.update_live_stream_output",
        "provider": "cloudinary",
        "description": "Change the name, destination, stream key, or public_id of an output.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_stream_id": _LIVE_STREAM_ID,
                "output_id": _LIVE_OUTPUT_ID,
                **_LIVE_OUTPUT_PROPS,
            },
            "required": ["live_stream_id", "output_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "cloudinary.delete_live_stream_output",
        "provider": "cloudinary",
        "description": "Remove an output from a live stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_stream_id": _LIVE_STREAM_ID,
                "output_id": _LIVE_OUTPUT_ID,
            },
            "required": ["live_stream_id", "output_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
]
