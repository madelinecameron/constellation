"""Readwise + Reader connector capability declarations.

One token (FlowAPIKey) spans both surfaces — no scopes. ``required_scopes`` and
``scope_options`` are left empty everywhere; capability-level deny is the
permissioning lever.
"""


def _book_id_prop():
    return {
        "type": "integer",
        "description": "Readwise book ID (any source: book, article, podcast, tweet)",
        "x-enum-from": "readwise.list_books",
        "x-enum-value-path": "$.results[*].id",
        "x-enum-label-path": "$.results[*].title",
        "x-enum-has-more-path": "$.next",
        "x-enum-search-param": "search",
    }


def _document_tag_prop():
    return {
        "type": "string",
        "description": "Reader tag key from list_document_tags (library-wide)",
        "x-enum-from": "readwise.list_document_tags",
        "x-enum-value-path": "$.results[*].key",
        "x-enum-label-path": "$.results[*].name",
    }


def _highlight_id_prop():
    return {
        "type": "integer",
        "description": "Readwise highlight ID from list_highlights or export_highlights",
    }


def _highlight_tag_id_prop():
    return {
        "type": "integer",
        "description": "Highlight tag ID from list_highlight_tags",
        "x-enum-from": "readwise.list_highlight_tags",
        "x-enum-from-args": {"highlight_id": "$param:highlight_id"},
        "x-enum-value-path": "$.results[*].id",
        "x-enum-label-path": "$.results[*].name",
        "x-enum-has-more-path": "$.next",
        "x-enum-depends-on": ["highlight_id"],
    }


def _book_tag_id_prop():
    return {
        "type": "integer",
        "description": "Book tag ID from list_tags",
        "x-enum-from": "readwise.list_tags",
        "x-enum-from-args": {"book_id": "$param:book_id"},
        "x-enum-value-path": "$.results[*].id",
        "x-enum-label-path": "$.results[*].name",
        "x-enum-has-more-path": "$.next",
        "x-enum-depends-on": ["book_id"],
    }


def _page_props(default_size: int = 100):
    return {
        "page_size": {
            "type": "integer",
            "minimum": 1,
            "maximum": 1000,
            "default": default_size,
            "description": "Results per page, up to 1000",
        },
        "page": {
            "type": "integer",
            "minimum": 1,
            "default": 1,
            "description": "Page number, starting at 1",
        },
    }


def _tag_name_prop(description: str = "Tag name to apply"):
    return {"type": "string", "maxLength": 127, "description": description}


def _book_tag_name_prop(description: str = "Tag name to apply"):
    return {"type": "string", "maxLength": 512, "description": description}


_LOCATION_ENUM = ["new", "later", "shortlist", "archive", "feed"]
_DOC_CATEGORY_ENUM = [
    "article",
    "email",
    "rss",
    "highlight",
    "note",
    "pdf",
    "epub",
    "tweet",
    "video",
]
_BOOK_CATEGORY_ENUM = [
    "books",
    "articles",
    "tweets",
    "supplementals",
    "podcasts",
]
_HIGHLIGHT_CATEGORY_ENUM = ["books", "articles", "tweets", "podcasts"]
_HIGHLIGHT_COLOR_ENUM = [
    "yellow",
    "blue",
    "pink",
    "orange",
    "green",
    "purple",
]
_LOCATION_TYPE_ENUM = [
    "page",
    "order",
    "time_offset",
    "location",
    "offset",
    "none",
]
_WRITE_LOCATION_ENUM = ["new", "later", "archive", "feed"]
_SAVE_CATEGORY_ENUM = [c for c in _DOC_CATEGORY_ENUM if c != "note"]
_LANGUAGE_PROP = {
    "type": "string",
    "description": "Language code such as en or de-DE; Reader detects it when omitted",
}

_BULK_UPDATE_ITEM = {
    "type": "object",
    "properties": {
        "id": {
            "type": "string",
            "description": "Reader document ID from list_documents",
        },
        "title": {"type": "string", "description": "New title"},
        "author": {"type": "string", "description": "New author"},
        "summary": {"type": "string", "description": "New summary"},
        "language": _LANGUAGE_PROP,
        "published_date": {
            "type": "string",
            "format": "date",
            "description": "Publish date in ISO 8601",
        },
        "image_url": {
            "type": "string",
            "format": "uri",
            "description": "Cover image URL",
        },
        "seen": {
            "type": "boolean",
            "description": "true marks the document opened; false marks it unseen",
        },
        "location": {
            "type": "string",
            "enum": _WRITE_LOCATION_ENUM,
            "description": "Reader location to move the document to",
        },
        "category": {
            "type": "string",
            "enum": [c for c in _DOC_CATEGORY_ENUM if c not in ("highlight", "note")],
            "description": "Document category",
        },
        "tags": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Tag names that replace the document's current tags",
        },
        "notes": {
            "type": "string",
            "description": "Note that replaces the current one; an empty string clears it",
        },
    },
    "required": ["id"],
}


CAPABILITIES = [
    # -- Readwise v2: highlights --------------------------------------------
    {
        "capability_id": "readwise.list_highlights",
        "provider": "readwise",
        "description": "List highlights, optionally filtered by book, date, or page",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "book_id": _book_id_prop(),
                "updated_after": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return highlights updated after this ISO 8601 timestamp",
                },
                "highlighted_after": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return highlights captured after this ISO 8601 timestamp",
                },
                "updated_before": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return highlights updated before this ISO 8601 timestamp",
                },
                "highlighted_before": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return highlights captured before this ISO 8601 timestamp",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 1000,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.list_books",
        "provider": "readwise",
        "description": "List Readwise books (any source: book, article, podcast, tweet)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": _BOOK_CATEGORY_ENUM,
                    "description": "Filter by source category",
                },
                "source": {
                    "type": "string",
                    "description": "Source app slug (e.g. 'kindle', 'instapaper', 'pocket', 'reader')",
                },
                "updated_after": {"type": "string", "format": "date-time"},
                "updated_before": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return books updated before this ISO 8601 timestamp",
                },
                "last_highlight_after": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return books last highlighted after this ISO 8601 timestamp",
                },
                "last_highlight_before": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return books last highlighted before this ISO 8601 timestamp",
                },
                "search": {
                    "type": "string",
                    "description": "Free-text search on title / author",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.get_book",
        "provider": "readwise",
        "description": "Get one Readwise book by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"book_id": _book_id_prop()},
            "required": ["book_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.export_highlights",
        "provider": "readwise",
        "description": "Bulk-export all highlights since a cursor (canonical full-sync surface)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "updated_after": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return books / highlights updated after this ISO 8601 timestamp",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Optional list of book IDs to export",
                },
                "include_deleted": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also return highlights that were deleted",
                },
                "page_cursor": {
                    "type": "string",
                    "description": "Opaque cursor from previous response's nextPageCursor",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.create_highlights",
        "provider": "readwise",
        "destructive": True,
        "description": "Create one or more highlights (auto-creates the book by title/author if absent)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "highlights": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "maxLength": 8191},
                            "title": {"type": "string"},
                            "author": {"type": "string"},
                            "source_url": {"type": "string", "format": "uri"},
                            "source_type": {
                                "type": "string",
                                "description": "Source-app slug shown in the UI; defaults to 'clawband'",
                            },
                            "category": {
                                "type": "string",
                                "enum": _HIGHLIGHT_CATEGORY_ENUM,
                            },
                            "note": {"type": "string"},
                            "location": {"type": "integer"},
                            "location_type": {
                                "type": "string",
                                "enum": _LOCATION_TYPE_ENUM,
                            },
                            "highlighted_at": {
                                "type": "string",
                                "format": "date-time",
                            },
                            "image_url": {"type": "string", "format": "uri"},
                            "highlight_url": {
                                "type": "string",
                                "format": "uri",
                            },
                        },
                        "required": ["text"],
                    },
                },
            },
            "required": ["highlights"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.update_highlight",
        "provider": "readwise",
        "destructive": True,
        "description": "Update text, note, location, url, or color on an existing highlight",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "highlight_id": {"type": "integer"},
                "text": {"type": "string"},
                "note": {"type": "string"},
                "location": {"type": "integer"},
                "url": {"type": "string", "format": "uri"},
                "color": {"type": "string", "enum": _HIGHLIGHT_COLOR_ENUM},
            },
            "required": ["highlight_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.delete_highlight",
        "provider": "readwise",
        "destructive": True,
        "description": "Delete a highlight (destructive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "highlight_id": {"type": "integer"},
            },
            "required": ["highlight_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.list_tags",
        "provider": "readwise",
        "description": "List tags on a Readwise book (Readwise tags are book-scoped)",
        "parameter_schema": {
            "type": "object",
            "properties": {"book_id": _book_id_prop(), **_page_props()},
            "required": ["book_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.add_tag",
        "provider": "readwise",
        "destructive": True,
        "description": "Add a tag to a highlight",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "highlight_id": {"type": "integer"},
                "name": _tag_name_prop(),
            },
            "required": ["highlight_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.daily_review",
        "provider": "readwise",
        "description": "Get today's Daily Review highlights (Readwise's spaced-repetition surface)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.complete_daily_review",
        "provider": "readwise",
        "destructive": True,
        "description": "Mark today's Daily Review as complete",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.get_highlight",
        "provider": "readwise",
        "description": "Get one Readwise highlight by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"highlight_id": _highlight_id_prop()},
            "required": ["highlight_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.list_highlight_tags",
        "provider": "readwise",
        "description": "List tags on a Readwise highlight",
        "parameter_schema": {
            "type": "object",
            "properties": {"highlight_id": _highlight_id_prop(), **_page_props()},
            "required": ["highlight_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.get_highlight_tag",
        "provider": "readwise",
        "description": "Get one tag on a Readwise highlight",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "highlight_id": _highlight_id_prop(),
                "tag_id": _highlight_tag_id_prop(),
            },
            "required": ["highlight_id", "tag_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.update_highlight_tag",
        "provider": "readwise",
        "destructive": True,
        "description": "Rename a tag on a Readwise highlight",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "highlight_id": _highlight_id_prop(),
                "tag_id": _highlight_tag_id_prop(),
                "name": _tag_name_prop("New tag name"),
            },
            "required": ["highlight_id", "tag_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.delete_highlight_tag",
        "provider": "readwise",
        "destructive": True,
        "description": "Remove a tag from a Readwise highlight (destructive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "highlight_id": _highlight_id_prop(),
                "tag_id": _highlight_tag_id_prop(),
            },
            "required": ["highlight_id", "tag_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.update_book",
        "provider": "readwise",
        "destructive": True,
        "description": "Override a Readwise book's title, author, category, or cover image",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "book_id": _book_id_prop(),
                "title_override": {
                    "type": "string",
                    "description": "Title to show instead of the original one",
                },
                "author_override": {
                    "type": "string",
                    "description": "Author to show instead of the original one",
                },
                "category": {
                    "type": "string",
                    "enum": _HIGHLIGHT_CATEGORY_ENUM,
                    "description": "Category to move the book into",
                },
                "cover_image": {
                    "type": "string",
                    "contentEncoding": "base64",
                    "description": "New cover as base64 or a data URI (JPEG, PNG, GIF, or WebP)",
                },
                "reset_cover_image": {
                    "type": "boolean",
                    "default": False,
                    "description": "Restore the book's default cover",
                },
            },
            "required": ["book_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.get_book_tag",
        "provider": "readwise",
        "description": "Get one tag on a Readwise book",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "book_id": _book_id_prop(),
                "tag_id": _book_tag_id_prop(),
            },
            "required": ["book_id", "tag_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.add_book_tag",
        "provider": "readwise",
        "destructive": True,
        "description": "Add a tag to a Readwise book",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "book_id": _book_id_prop(),
                "name": _book_tag_name_prop(),
            },
            "required": ["book_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.update_book_tag",
        "provider": "readwise",
        "destructive": True,
        "description": "Rename a tag on a Readwise book",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "book_id": _book_id_prop(),
                "tag_id": _book_tag_id_prop(),
                "name": _book_tag_name_prop("New tag name"),
            },
            "required": ["book_id", "tag_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.delete_book_tag",
        "provider": "readwise",
        "destructive": True,
        "description": "Remove a tag from a Readwise book (destructive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "book_id": _book_id_prop(),
                "tag_id": _book_tag_id_prop(),
            },
            "required": ["book_id", "tag_id"],
        },
        "required_scopes": [],
    },
    # -- Reader v3: documents -----------------------------------------------
    {
        "capability_id": "readwise.list_documents",
        "provider": "readwise",
        "description": "List Reader documents with filtering on location, category, tag, or date",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Filter to one Reader document ID",
                },
                "updated_after": {"type": "string", "format": "date-time"},
                "location": {
                    "type": "string",
                    "enum": _LOCATION_ENUM,
                },
                "category": {
                    "type": "string",
                    "enum": _DOC_CATEGORY_ENUM,
                },
                "tag": _document_tag_prop(),
                "tags": {
                    "type": "array",
                    "maxItems": 5,
                    "items": _document_tag_prop(),
                    "description": "Up to 5 Reader tags; documents must carry all of them",
                },
                "untagged": {
                    "type": "boolean",
                    "default": False,
                    "description": "Return only documents with no tags",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                    "description": "Documents per page, up to 100",
                },
                "with_html_content": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include each document's full HTML body (large payload)",
                },
                "with_raw_source_url": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include a one-hour download link to each original source file",
                },
                "page_cursor": {
                    "type": "string",
                    "description": "Opaque cursor from previous response's nextPageCursor",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.get_document",
        "provider": "readwise",
        "description": "Fetch one Reader document by ID, optionally with full HTML content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "with_html_content": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include the full extracted article body (large payload; opt-in)",
                },
                "with_raw_source_url": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include a one-hour download link to the original source file",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.save_document",
        "provider": "readwise",
        "destructive": True,
        "description": (
            "Save a URL (or pre-extracted HTML) to Reader, or a highlight on a "
            "document. Pass url, or parent_id with content"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "format": "uri"},
                "html": {
                    "type": "string",
                    "description": "Pre-extracted HTML; if omitted, Reader fetches the URL",
                },
                "should_clean_html": {
                    "type": "boolean",
                    "default": False,
                    "description": "Let Reader clean up the supplied html; only valid with html",
                },
                "title": {"type": "string"},
                "author": {"type": "string"},
                "image_url": {"type": "string", "format": "uri"},
                "location": {
                    "type": "string",
                    "enum": _WRITE_LOCATION_ENUM,
                    "description": "Reader location to save into; Reader uses new when omitted",
                },
                "category": {
                    "type": "string",
                    "enum": _SAVE_CATEGORY_ENUM,
                    "description": "Document category; use highlight together with parent_id",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "notes": {"type": "string"},
                "summary": {"type": "string"},
                "published_date": {"type": "string", "format": "date"},
                "language": _LANGUAGE_PROP,
                "parent_id": {
                    "type": "string",
                    "description": "Document ID from list_documents to highlight; then only category, content, notes, tags apply",
                },
                "content": {
                    "type": "string",
                    "description": "Highlighted passage text as it appears in the parent document",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.update_document",
        "provider": "readwise",
        "destructive": True,
        "description": "Update a Reader document: move location, retitle, retag, or add notes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "location": {
                    "type": "string",
                    "enum": _WRITE_LOCATION_ENUM,
                },
                "title": {"type": "string"},
                "author": {"type": "string"},
                "summary": {"type": "string"},
                "published_date": {"type": "string", "format": "date"},
                "image_url": {"type": "string", "format": "uri"},
                "category": {
                    "type": "string",
                    "enum": _DOC_CATEGORY_ENUM,
                },
                "language": _LANGUAGE_PROP,
                "seen": {
                    "type": "boolean",
                    "description": "true marks the document opened; false marks it unseen",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag names that replace the document's current tags",
                },
                "notes": {
                    "type": "string",
                    "description": "Note that replaces the current one; an empty string clears it",
                },
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.delete_document",
        "provider": "readwise",
        "destructive": True,
        "description": "Permanently delete a Reader document (destructive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
            },
            "required": ["id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.list_document_tags",
        "provider": "readwise",
        "description": "List all tags in the user's Reader library",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_cursor": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "readwise.bulk_update_documents",
        "provider": "readwise",
        "destructive": True,
        "description": "Update up to 50 Reader documents in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "updates": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 50,
                    "items": _BULK_UPDATE_ITEM,
                    "description": "One entry per document, each with its id and fields to change",
                },
            },
            "required": ["updates"],
        },
        "required_scopes": [],
    },
]
