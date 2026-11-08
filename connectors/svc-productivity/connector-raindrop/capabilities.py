"""Raindrop.io connector capability declarations.

Raindrop OAuth has no fine-grained scopes — the token is all-or-nothing.
A single virtual ``raindrop:full`` ScopeOption is declared so the platform
has something to render; per-capability allowlists are the real permission
lever. See spec ``../docs/raindrop.md``.
"""


def _collection_id_prop(extras: list | None = None, with_default: bool = False):
    prop = {
        "type": "integer",
        "description": "Raindrop collection ID",
        "x-enum-from": "raindrop.list_collections",
        "x-enum-value-path": "$.items[*]._id",
        "x-enum-label-path": "$.items[*].title",
    }
    if with_default:
        prop["default"] = 0
    extra_values = [
        {"value": 0, "label": "All bookmarks"},
        {"value": -1, "label": "Unsorted"},
        {"value": -99, "label": "Trash"},
    ]
    if extras is not None:
        extra_values = extras
    prop["x-enum-extra-values"] = extra_values
    return prop


_VIEW_ENUM = ["list", "simple", "grid", "masonry"]
_TYPE_ENUM = ["link", "article", "image", "video", "document", "audio"]
_SORT_ENUM = [
    "-created",
    "created",
    "-sort",
    "-last_update",
    "last_update",
    "domain",
    "-domain",
    "title",
    "-title",
]
_SEARCH_SORT_ENUM = _SORT_ENUM + ["score"]
_EXPORT_SORT_ENUM = [
    "-created",
    "created",
    "-sort",
    "title",
    "-title",
    "domain",
    "-domain",
]
_BULK_COLLECTION_EXTRAS = [
    {"value": -1, "label": "Unsorted"},
    {"value": -99, "label": "Trash"},
]
_COLLECTIONS_SORT_ENUM = ["title", "-title", "-count"]
_ROLE_ENUM = ["member", "viewer"]
_HIGHLIGHT_COLOR_ENUM = [
    "blue",
    "brown",
    "cyan",
    "gray",
    "green",
    "indigo",
    "orange",
    "pink",
    "purple",
    "red",
    "teal",
    "yellow",
]
_SOCIAL_PROVIDER_ENUM = [
    "facebook",
    "google",
    "twitter",
    "vkontakte",
    "dropbox",
    "gdrive",
]
_SCOPE_COLLECTION_ID = "Limit to one collection from list_collections; omit for all"


def _described_collection_id(description: str, **kwargs) -> dict:
    prop = _collection_id_prop(**kwargs)
    prop["description"] = description
    return prop


def _raindrop_id_prop() -> dict:
    return {
        "type": "integer",
        "description": "Bookmark ID from list_raindrops or search",
    }


def _tag_list_prop(description: str) -> dict:
    return {
        "type": "array",
        "minItems": 1,
        "items": {
            "type": "string",
            "x-enum-from": "raindrop.list_tags",
            "x-enum-value-path": "$.items[*]._id",
            "x-enum-label-path": "$.items[*]._id",
        },
        "description": description,
    }


def _collaborator_id_prop() -> dict:
    return {
        "type": "integer",
        "description": "Collaborator user ID from list_collaborators",
        "x-enum-from": "raindrop.list_collaborators",
        "x-enum-from-args": {"collection_id": "$param:collection_id"},
        "x-enum-value-path": "$.items[*]._id",
        "x-enum-label-path": "$.items[*].fullName",
        "x-enum-depends-on": ["collection_id"],
    }


def _highlight_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Highlight ID from list_raindrop_highlights",
        "x-enum-from": "raindrop.list_raindrop_highlights",
        "x-enum-from-args": {"raindrop_id": "$param:raindrop_id"},
        "x-enum-value-path": "$.items[*]._id",
        "x-enum-label-path": "$.items[*].text",
        "x-enum-depends-on": ["raindrop_id"],
    }


_FULL_SCOPE = {
    "scope": "raindrop:full",
    "label": "Full access (Raindrop does not offer scopes)",
    "capabilities": [
        "raindrop.get_user",
        "raindrop.list_collections",
        "raindrop.get_collection",
        "raindrop.create_collection",
        "raindrop.update_collection",
        "raindrop.delete_collection",
        "raindrop.list_raindrops",
        "raindrop.get_raindrop",
        "raindrop.create_raindrop",
        "raindrop.create_raindrops_bulk",
        "raindrop.update_raindrop",
        "raindrop.update_raindrops_bulk",
        "raindrop.delete_raindrop",
        "raindrop.search",
        "raindrop.list_tags",
        "raindrop.rename_tag",
        "raindrop.delete_tag",
        "raindrop.list_highlights",
        "raindrop.get_public_user",
        "raindrop.update_user",
        "raindrop.get_user_stats",
        "raindrop.disconnect_social_account",
        "raindrop.delete_collections_bulk",
        "raindrop.sort_collections",
        "raindrop.expand_collections",
        "raindrop.merge_collections",
        "raindrop.delete_empty_collections",
        "raindrop.empty_trash",
        "raindrop.search_collection_covers",
        "raindrop.list_featured_covers",
        "raindrop.share_collection",
        "raindrop.list_collaborators",
        "raindrop.unshare_collection",
        "raindrop.update_collaborator",
        "raindrop.remove_collaborator",
        "raindrop.accept_collection_invite",
        "raindrop.delete_raindrops_bulk",
        "raindrop.suggest_for_link",
        "raindrop.suggest_for_raindrop",
        "raindrop.get_raindrop_cache",
        "raindrop.export_raindrops",
        "raindrop.merge_tags",
        "raindrop.get_filters",
        "raindrop.list_raindrop_highlights",
        "raindrop.add_highlight",
        "raindrop.update_highlight",
        "raindrop.delete_highlight",
        "raindrop.parse_url",
        "raindrop.check_urls_exist",
        "raindrop.list_backups",
        "raindrop.create_backup",
        "raindrop.download_backup",
    ],
    "default": True,
}


CAPABILITIES = [
    {
        "capability_id": "raindrop.get_user",
        "provider": "raindrop",
        "description": "Identity of the signed-in Raindrop user.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [_FULL_SCOPE],
    },
    {
        "capability_id": "raindrop.list_collections",
        "provider": "raindrop",
        "description": "List collections (root + nested). Resolver feed for collection_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_nested": {
                    "type": "boolean",
                    "default": True,
                    "description": "Merge /collections and /collections/childrens into one list",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.get_collection",
        "provider": "raindrop",
        "description": "Fetch one collection's metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _collection_id_prop(extras=[]),
            },
            "required": ["collection_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.create_collection",
        "provider": "raindrop",
        "destructive": True,
        "description": "Create a new collection (optionally nested under parent_id).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "parent_id": _collection_id_prop(extras=[]),
                "view": {
                    "type": "string",
                    "enum": _VIEW_ENUM,
                    "default": "list",
                },
                "public": {"type": "boolean", "default": False},
                "cover": {
                    "type": "array",
                    "items": {"type": "string", "format": "uri"},
                    "description": "Cover image URLs",
                },
                "sort": {"type": "integer", "description": "Sort weight"},
            },
            "required": ["title"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.update_collection",
        "provider": "raindrop",
        "destructive": True,
        "description": "Rename, move, or reconfigure a collection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _collection_id_prop(extras=[]),
                "title": {"type": "string"},
                "parent_id": _collection_id_prop(extras=[]),
                "view": {"type": "string", "enum": _VIEW_ENUM},
                "public": {"type": "boolean"},
                "expanded": {"type": "boolean"},
                "sort": {
                    "type": "integer",
                    "description": "Position among sibling collections",
                },
                "cover": {
                    "type": "array",
                    "items": {"type": "string", "format": "uri"},
                    "description": "Cover image URLs, for example from search_collection_covers",
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.delete_collection",
        "provider": "raindrop",
        "destructive": True,
        "description": (
            "Delete a collection (items move to Trash). Pass permanent=true "
            "to request skipping Trash. Destructive."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _collection_id_prop(extras=[]),
                "permanent": {
                    "type": "boolean",
                    "default": False,
                    "description": "Surface intent only; Raindrop's DELETE moves to Trash",
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.list_raindrops",
        "provider": "raindrop",
        "description": (
            "List bookmarks in a collection. Special IDs: 0=all, -1=unsorted, "
            "-99=trash. Supports Raindrop search syntax (#tag, type:, domain:, ...)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _collection_id_prop(with_default=True),
                "search": {
                    "type": "string",
                    "description": "Raindrop search syntax — #tag, type:, created:, domain:, match:exact",
                },
                "sort": {
                    "type": "string",
                    "enum": _SORT_ENUM,
                    "default": "-created",
                },
                "page": {"type": "integer", "minimum": 0, "default": 0},
                "perpage": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 25,
                },
                "nested": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include sub-collections",
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.get_raindrop",
        "provider": "raindrop",
        "description": "Fetch one bookmark by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "raindrop_id": {"type": "integer"},
            },
            "required": ["raindrop_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.create_raindrop",
        "provider": "raindrop",
        "destructive": True,
        "description": "Save a new bookmark.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "link": {"type": "string", "format": "uri"},
                "collection_id": _collection_id_prop(
                    extras=[{"value": -1, "label": "Unsorted"}]
                ),
                "title": {"type": "string"},
                "excerpt": {
                    "type": "string",
                    "description": "Short summary; auto-extracted if omitted",
                },
                "note": {"type": "string", "description": "Personal note"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "important": {"type": "boolean", "default": False},
                "cover": {"type": "string", "format": "uri"},
                "type": {"type": "string", "enum": _TYPE_ENUM},
                "order": {
                    "type": "integer",
                    "description": "Sort position within the collection",
                },
                "created": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Override the saved date, ISO 8601",
                },
                "reminder_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "When Raindrop should remind the user, ISO 8601",
                },
                "pleaseParse": {
                    "type": "boolean",
                    "default": True,
                    "description": "Ask Raindrop to fetch title/excerpt/cover from the URL",
                },
            },
            "required": ["link"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.create_raindrops_bulk",
        "provider": "raindrop",
        "destructive": True,
        "description": "Create up to 100 bookmarks in one call.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {
                        "type": "object",
                        "properties": {
                            "link": {"type": "string", "format": "uri"},
                            "title": {"type": "string"},
                            "excerpt": {"type": "string"},
                            "note": {"type": "string"},
                            "tags": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "collection": {
                                "type": "object",
                                "properties": {
                                    "$id": {"type": "integer"},
                                },
                            },
                            "important": {"type": "boolean"},
                        },
                        "required": ["link"],
                    },
                },
            },
            "required": ["items"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.update_raindrop",
        "provider": "raindrop",
        "destructive": True,
        "description": "Edit title, tags, collection, note, or excerpt on one bookmark.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "raindrop_id": {"type": "integer"},
                "title": {"type": "string"},
                "link": {"type": "string", "format": "uri"},
                "excerpt": {"type": "string"},
                "note": {"type": "string"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "collection_id": _collection_id_prop(
                    extras=[{"value": -1, "label": "Unsorted"}]
                ),
                "important": {"type": "boolean"},
                "cover": {"type": "string", "format": "uri"},
                "order": {
                    "type": "integer",
                    "description": "Sort position within the collection",
                },
                "created": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Override the saved date, ISO 8601",
                },
                "reminder_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "When Raindrop should remind the user, ISO 8601",
                },
            },
            "required": ["raindrop_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.update_raindrops_bulk",
        "provider": "raindrop",
        "destructive": True,
        "description": (
            "Update many bookmarks in one collection via an explicit id list "
            "or a search filter. Powerful: retag everything matching a search."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections, or -1 unsorted, -99 Trash",
                    extras=_BULK_COLLECTION_EXTRAS,
                ),
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Filter — only update these raindrop IDs",
                },
                "search": {
                    "type": "string",
                    "description": "Or filter by Raindrop search syntax",
                },
                "important": {"type": "boolean"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "media": {
                    "type": "array",
                    "items": {"type": "object"},
                },
                "cover": {"type": "string", "format": "uri"},
                "target_collection_id": _collection_id_prop(
                    extras=[{"value": -1, "label": "Unsorted"}]
                ),
                "nested": {"type": "boolean"},
            },
            "required": ["collection_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.delete_raindrop",
        "provider": "raindrop",
        "destructive": True,
        "description": (
            "Delete a bookmark. Moves to Trash from a normal collection; "
            "permanently deletes if already in Trash. Destructive."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "raindrop_id": {"type": "integer"},
            },
            "required": ["raindrop_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.search",
        "provider": "raindrop",
        "description": (
            "Search bookmarks across all collections. Convenience wrapper "
            "over list_raindrops with collection_id=0."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "tag": {"type": "string"},
                "domain": {"type": "string"},
                "type": {"type": "string", "enum": _TYPE_ENUM},
                "important": {"type": "boolean"},
                "sort": {"type": "string", "enum": _SEARCH_SORT_ENUM},
                "page": {"type": "integer", "minimum": 0, "default": 0},
                "perpage": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 25,
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.list_tags",
        "provider": "raindrop",
        "description": "All tags in the user's library (or one collection).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _collection_id_prop(extras=[]),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.rename_tag",
        "provider": "raindrop",
        "destructive": True,
        "description": "Rename a tag everywhere it's used.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "old": {"type": "string"},
                "new": {"type": "string"},
                "collection_id": _described_collection_id(
                    _SCOPE_COLLECTION_ID, extras=[]
                ),
            },
            "required": ["old", "new"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.delete_tag",
        "provider": "raindrop",
        "destructive": True,
        "description": "Remove one or more tags from all bookmarks. Destructive.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "collection_id": _described_collection_id(
                    _SCOPE_COLLECTION_ID, extras=[]
                ),
            },
            "required": ["tags"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.list_highlights",
        "provider": "raindrop",
        "description": (
            "Pro-tier: text highlights on saved articles. "
            "Non-Pro accounts: Raindrop returns 402; surfaced as BAD_REQUEST."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": {"type": "integer", "minimum": 0, "default": 0},
                "perpage": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 50,
                },
                "collection_id": _described_collection_id(
                    _SCOPE_COLLECTION_ID, extras=[]
                ),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.get_public_user",
        "provider": "raindrop",
        "description": "Public profile of a Raindrop user by username.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Raindrop username, as shown in the user's public profile URL",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.update_user",
        "provider": "raindrop",
        "destructive": True,
        "description": "Update account name, email, app settings, or sidebar groups.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "full_name": {
                    "type": "string",
                    "description": "Name shown on the profile and to collaborators",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "New account email address",
                },
                "config": {
                    "type": "object",
                    "description": "Settings to change, same keys as user.config from get_user",
                },
                "groups": {
                    "type": "array",
                    "description": "Full sidebar groups list, same shape as user.groups from get_user",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "Group name"},
                            "hidden": {
                                "type": "boolean",
                                "description": "Hide the group in the sidebar",
                            },
                            "sort": {
                                "type": "integer",
                                "description": "Group position in the sidebar",
                            },
                            "collections": {
                                "type": "array",
                                "items": {"type": "integer"},
                                "description": "Root collection IDs from list_collections, in display order",
                            },
                        },
                        "required": ["title", "collections"],
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.get_user_stats",
        "provider": "raindrop",
        "description": "Bookmark counts per system collection plus broken and duplicate totals.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.disconnect_social_account",
        "provider": "raindrop",
        "destructive": True,
        "description": "Unlink a social sign-in or cloud storage account from Raindrop.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "enum": _SOCIAL_PROVIDER_ENUM,
                    "description": "Linked service to disconnect",
                },
            },
            "required": ["provider"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.delete_collections_bulk",
        "provider": "raindrop",
        "destructive": True,
        "description": "Delete several collections at once. Their bookmarks move to Trash.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "minItems": 1,
                    "items": _collection_id_prop(extras=[]),
                    "description": "Collection IDs from list_collections; nested ones stay unless listed",
                },
            },
            "required": ["ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.sort_collections",
        "provider": "raindrop",
        "destructive": True,
        "description": "Reorder all root collections by title or bookmark count.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sort": {
                    "type": "string",
                    "enum": _COLLECTIONS_SORT_ENUM,
                    "description": "title sorts A to Z, -title Z to A, -count by most bookmarks first",
                },
            },
            "required": ["sort"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.expand_collections",
        "provider": "raindrop",
        "destructive": True,
        "description": "Expand or collapse every collection in the sidebar.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expanded": {
                    "type": "boolean",
                    "description": "True expands all collections, false collapses them",
                },
            },
            "required": ["expanded"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.merge_collections",
        "provider": "raindrop",
        "destructive": True,
        "description": "Move all bookmarks from several collections into one and remove the sources.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "to": _described_collection_id(
                    "Target collection ID from list_collections", extras=[]
                ),
                "ids": {
                    "type": "array",
                    "minItems": 1,
                    "items": _collection_id_prop(extras=[]),
                    "description": "Source collection IDs from list_collections",
                },
            },
            "required": ["to", "ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.delete_empty_collections",
        "provider": "raindrop",
        "destructive": True,
        "description": "Remove every collection that has no bookmarks.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.empty_trash",
        "provider": "raindrop",
        "destructive": True,
        "description": "Permanently delete every bookmark in Trash. Cannot be undone.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.search_collection_covers",
        "provider": "raindrop",
        "description": "Search Raindrop's icon library for collection cover images.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Keyword to search icons for, such as a topic name",
                },
            },
            "required": ["text"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.list_featured_covers",
        "provider": "raindrop",
        "description": "Featured icon sets usable as collection covers.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.share_collection",
        "provider": "raindrop",
        "destructive": True,
        "description": "Invite people by email to collaborate on a collection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections", extras=[]
                ),
                "role": {
                    "type": "string",
                    "enum": _ROLE_ENUM,
                    "description": "Access level: member can edit, viewer can only read",
                },
                "emails": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10,
                    "items": {"type": "string", "format": "email"},
                    "description": "Email addresses to invite, up to 10",
                },
            },
            "required": ["collection_id", "role", "emails"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.list_collaborators",
        "provider": "raindrop",
        "description": "People who have access to a shared collection, with their roles.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections", extras=[]
                ),
            },
            "required": ["collection_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.unshare_collection",
        "provider": "raindrop",
        "destructive": True,
        "description": "As owner, remove all collaborators. As collaborator, leave the collection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections", extras=[]
                ),
            },
            "required": ["collection_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.update_collaborator",
        "provider": "raindrop",
        "destructive": True,
        "description": "Change a collaborator's access level on a shared collection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections", extras=[]
                ),
                "user_id": _collaborator_id_prop(),
                "role": {
                    "type": "string",
                    "enum": _ROLE_ENUM,
                    "description": "New access level: member can edit, viewer can only read",
                },
            },
            "required": ["collection_id", "user_id", "role"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.remove_collaborator",
        "provider": "raindrop",
        "destructive": True,
        "description": "Remove one collaborator from a shared collection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections", extras=[]
                ),
                "user_id": _collaborator_id_prop(),
            },
            "required": ["collection_id", "user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.accept_collection_invite",
        "provider": "raindrop",
        "destructive": True,
        "description": "Join a shared collection using the token from an invitation email.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": {
                    "type": "integer",
                    "description": "Collection ID from the invitation link",
                },
                "token": {
                    "type": "string",
                    "description": "Secret token from the invitation email link",
                },
            },
            "required": ["collection_id", "token"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.delete_raindrops_bulk",
        "provider": "raindrop",
        "destructive": True,
        "description": (
            "Delete bookmarks in a collection by ID list or search. "
            "Permanent when run on Trash."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections, or -1 unsorted, -99 Trash",
                    extras=_BULK_COLLECTION_EXTRAS,
                ),
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Bookmark IDs from list_raindrops or search",
                },
                "search": {
                    "type": "string",
                    "description": "Raindrop search syntax that selects bookmarks to delete",
                },
                "nested": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also match bookmarks in sub-collections",
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.suggest_for_link",
        "provider": "raindrop",
        "description": "Suggested collections and tags for a URL before saving it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "link": {
                    "type": "string",
                    "format": "uri",
                    "description": "URL of the page you plan to bookmark",
                },
            },
            "required": ["link"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.suggest_for_raindrop",
        "provider": "raindrop",
        "description": "Suggested collections and tags for an existing bookmark.",
        "parameter_schema": {
            "type": "object",
            "properties": {"raindrop_id": _raindrop_id_prop()},
            "required": ["raindrop_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.get_raindrop_cache",
        "provider": "raindrop",
        "description": "Pro-tier: URL of the permanent copy Raindrop stored for a bookmark.",
        "parameter_schema": {
            "type": "object",
            "properties": {"raindrop_id": _raindrop_id_prop()},
            "required": ["raindrop_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.export_raindrops",
        "provider": "raindrop",
        "description": "Export bookmarks in a collection as CSV or HTML text.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections, or 0 for all bookmarks",
                    with_default=True,
                ),
                "format": {
                    "type": "string",
                    "enum": ["csv", "html"],
                    "description": "csv for spreadsheets, html for the Netscape bookmarks file browsers import",
                },
                "search": {
                    "type": "string",
                    "description": "Raindrop search syntax to limit which bookmarks are exported",
                },
                "sort": {
                    "type": "string",
                    "enum": _EXPORT_SORT_ENUM,
                    "description": "Sort order of exported bookmarks; -sort keeps the manual order",
                },
            },
            "required": ["format"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.merge_tags",
        "provider": "raindrop",
        "destructive": True,
        "description": "Merge several tags into one name across bookmarks.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tags": _tag_list_prop("Tag names from list_tags to merge"),
                "replace": {
                    "type": "string",
                    "description": "Tag name the merged tags become",
                },
                "collection_id": _described_collection_id(
                    _SCOPE_COLLECTION_ID, extras=[]
                ),
            },
            "required": ["tags", "replace"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.get_filters",
        "provider": "raindrop",
        "description": "Tag, type, favorite, untagged, broken, and duplicate counts for a collection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _described_collection_id(
                    "Collection ID from list_collections, or 0 for all bookmarks",
                    with_default=True,
                ),
                "tags_sort": {
                    "type": "string",
                    "enum": ["-count", "_id"],
                    "description": "Sort tags by count (-count) or by name (_id)",
                },
                "search": {
                    "type": "string",
                    "description": "Raindrop search syntax to narrow the counted bookmarks",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.list_raindrop_highlights",
        "provider": "raindrop",
        "description": "Highlights saved on one bookmark.",
        "parameter_schema": {
            "type": "object",
            "properties": {"raindrop_id": _raindrop_id_prop()},
            "required": ["raindrop_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.add_highlight",
        "provider": "raindrop",
        "destructive": True,
        "description": "Add a text highlight to a bookmark.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "raindrop_id": _raindrop_id_prop(),
                "text": {
                    "type": "string",
                    "description": "Highlighted passage copied from the page",
                },
                "note": {
                    "type": "string",
                    "description": "Optional note attached to the highlight",
                },
                "color": {
                    "type": "string",
                    "enum": _HIGHLIGHT_COLOR_ENUM,
                    "description": "Marker color shown in Raindrop; defaults to yellow",
                },
            },
            "required": ["raindrop_id", "text"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.update_highlight",
        "provider": "raindrop",
        "destructive": True,
        "description": "Change the note or color of an existing highlight.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "raindrop_id": _raindrop_id_prop(),
                "highlight_id": _highlight_id_prop(),
                "note": {"type": "string", "description": "New note text"},
                "color": {
                    "type": "string",
                    "enum": _HIGHLIGHT_COLOR_ENUM,
                    "description": "New highlight color",
                },
            },
            "required": ["raindrop_id", "highlight_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.delete_highlight",
        "provider": "raindrop",
        "destructive": True,
        "description": "Remove a highlight from a bookmark.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "raindrop_id": _raindrop_id_prop(),
                "highlight_id": _highlight_id_prop(),
            },
            "required": ["raindrop_id", "highlight_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.parse_url",
        "provider": "raindrop",
        "description": "Title, excerpt, type, and media Raindrop detects for a URL.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Web page URL to parse",
                },
            },
            "required": ["url"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.check_urls_exist",
        "provider": "raindrop",
        "description": "Find which URLs are already saved, returning matching bookmark IDs.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "urls": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "format": "uri"},
                    "description": "URLs to look up in the library",
                },
            },
            "required": ["urls"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.list_backups",
        "provider": "raindrop",
        "description": "Backups Raindrop has generated for this account.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.create_backup",
        "provider": "raindrop",
        "destructive": True,
        "description": "Start a new backup. Raindrop emails the user when it is ready.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "raindrop.download_backup",
        "provider": "raindrop",
        "description": "Download a backup as CSV or HTML text.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "backup_id": {
                    "type": "string",
                    "description": "Backup ID from list_backups",
                    "x-enum-from": "raindrop.list_backups",
                    "x-enum-value-path": "$.items[*]._id",
                    "x-enum-label-path": "$.items[*].created",
                },
                "format": {
                    "type": "string",
                    "enum": ["csv", "html"],
                    "description": "csv for spreadsheets, html for the Netscape bookmarks file browsers import",
                },
            },
            "required": ["backup_id", "format"],
        },
        "required_scopes": [],
    },
]
