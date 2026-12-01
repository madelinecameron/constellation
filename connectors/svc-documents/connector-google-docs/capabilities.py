"""Google Docs capability declarations."""

from constellation_connector.google import SCOPE_DOCUMENTS, SCOPE_DOCUMENTS_READONLY

_READ = [SCOPE_DOCUMENTS_READONLY]
_RW = [SCOPE_DOCUMENTS]

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_DOCUMENTS_READONLY,
        "label": "Read your Google Docs",
        "capabilities": [
            "google_docs.get_token_info",
            "google_docs.get_document",
            "google_docs.get_text",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_DOCUMENTS,
        "label": "Create and edit Google Docs",
        "capabilities": [
            "google_docs.create_document",
            "google_docs.append_text",
            "google_docs.replace_text",
            "google_docs.batch_update",
        ],
        "default": False,
    },
]


def _document_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Document ID from the doc URL or create_document.",
    }


def _doc_scoped_enum(
    description: str, source: str, value_path: str, label_path: str
) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-from-args": {"document_id": "$param:document_id"},
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
        "x-enum-depends-on": ["document_id"],
    }


def _tab_id_prop(
    description: str = "Tab ID from list_tabs. Defaults to the first tab.",
) -> dict:
    return _doc_scoped_enum(
        description, "google_docs.list_tabs", "$.tabs[*].tab_id", "$.tabs[*].title"
    )


def _segment_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Header, footer or footnote ID from list_segments. Omit for the body.",
    }


def _index_prop(description: str) -> dict:
    return {"type": "integer", "minimum": 0, "description": description}


_INSERT_INDEX = _index_prop(
    "Index to insert at, from get_document. Omit to insert at the end."
)


def _revision_prop() -> dict:
    return {
        "type": "string",
        "description": "Revision ID from get_document. The write fails if the doc changed since.",
    }


def _fields_prop() -> dict:
    return {
        "type": "string",
        "description": "Comma separated field mask. Defaults to the top level keys you set.",
    }


def _range_props() -> dict:
    return {
        "start_index": _index_prop("Range start index, from get_document."),
        "end_index": _index_prop("Range end index (exclusive), from get_document."),
        "segment_id": _segment_id_prop(),
        "tab_id": _tab_id_prop(),
    }


def _insert_props() -> dict:
    return {
        "index": _INSERT_INDEX,
        "segment_id": _segment_id_prop(),
        "tab_id": _tab_id_prop(),
    }


def _table_start_props() -> dict:
    return {
        "table_start_index": _index_prop(
            "Start index of the table, from get_document."
        ),
        "segment_id": _segment_id_prop(),
        "tab_id": _tab_id_prop(),
    }


def _cell_props() -> dict:
    return {
        **_table_start_props(),
        "row_index": _index_prop("Zero based row index of the reference cell."),
        "column_index": _index_prop("Zero based column index of the reference cell."),
    }


def _table_range_props() -> dict:
    return {
        **_cell_props(),
        "row_span": {
            "type": "integer",
            "minimum": 1,
            "description": "Number of rows the range covers.",
        },
        "column_span": {
            "type": "integer",
            "minimum": 1,
            "description": "Number of columns the range covers.",
        },
    }


def _style_prop(description: str) -> dict:
    return {"type": "object", "description": description}


def _comment_id_prop() -> dict:
    return _doc_scoped_enum(
        "Comment thread ID from list_comments.",
        "google_docs.list_comments",
        "$.comments[*].commentId",
        "$.comments[*].plainTextQuote",
    )


def _suggestion_id_prop(
    description: str = "Suggestion ID from list_suggestions.",
) -> dict:
    return _doc_scoped_enum(
        description,
        "google_docs.list_suggestions",
        "$.suggestions[*].suggestionId",
        "$.suggestions[*].suggestionId",
    )


def _named_range_id_prop() -> dict:
    return _doc_scoped_enum(
        "Named range ID from list_named_ranges.",
        "google_docs.list_named_ranges",
        "$.named_ranges[*].named_range_id",
        "$.named_ranges[*].name",
    )


def _dropdown_definition_id_prop() -> dict:
    return _doc_scoped_enum(
        "Dropdown definition ID from list_dropdown_definitions.",
        "google_docs.list_dropdown_definitions",
        "$.dropdown_definitions[*].dropdown_definition_id",
        "$.dropdown_definitions[*].title",
    )


def _object_id_prop(description: str, collection: str) -> dict:
    return _doc_scoped_enum(
        description,
        "google_docs.list_objects",
        f"$.{collection}[*].object_id",
        f"$.{collection}[*].title",
    )


def _dropdown_options(description: str) -> dict:
    return {**_DROPDOWN_OPTIONS, "description": description}


_DROPDOWN_OPTIONS = {
    "type": "array",
    "minItems": 2,
    "maxItems": 50,
    "description": "2 to 50 options to show, in order. Each needs a display_value.",
    "items": {
        "type": "object",
        "properties": {
            "display_value": {
                "type": "string",
                "description": "Text shown for the option.",
            },
            "option_id": {
                "type": "string",
                "description": "Existing option ID from list_dropdown_definitions, to keep it.",
            },
        },
        "required": ["display_value"],
    },
}


def _read_cap(capability_id: str, description: str, properties: dict) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "google_docs",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": {"document_id": _document_id_prop(), **properties},
            "required": ["document_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    }


def _write_cap(
    capability_id: str,
    description: str,
    properties: dict,
    required: list[str],
) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "google_docs",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "document_id": _document_id_prop(),
                **properties,
                "required_revision_id": _revision_prop(),
            },
            "required": ["document_id", *required],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    }


CAPABILITIES = [
    {
        "capability_id": "google_docs.get_token_info",
        "provider": "google_docs",
        "description": "Check the connected Google token: audience, granted scopes and seconds until expiry",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_docs.create_document",
        "provider": "google_docs",
        "description": "Create a new Google Doc (returns documentId)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
            },
            "required": ["title"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_docs.get_document",
        "provider": "google_docs",
        "description": "Fetch the full document model (paragraphs, tables, images, etc.)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "document_id": {"type": "string"},
                "include_tabs_content": {
                    "type": "boolean",
                    "description": "Return every tab under tabs instead of only the first tab.",
                },
                "suggestions_view_mode": {
                    "type": "string",
                    "enum": [
                        "DEFAULT_FOR_CURRENT_ACCESS",
                        "SUGGESTIONS_INLINE",
                        "PREVIEW_WITHOUT_SUGGESTIONS",
                        "PREVIEW_SUGGESTIONS_ACCEPTED",
                    ],
                    "description": "How suggested edits appear in the returned content.",
                },
                "comments_view_mode": {
                    "type": "string",
                    "enum": [
                        "COMMENTS_VIEW_MODE_OMITTED",
                        "COMMENTS_VIEW_MODE_INCLUDED",
                        "COMMENTS_VIEW_MODE_DEFAULT_FOR_CURRENT_ACCESS",
                    ],
                    "description": "Whether comment threads are returned. Sets tab content and inline suggestions.",
                },
            },
            "required": ["document_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_docs.get_text",
        "provider": "google_docs",
        "description": "Extract plain text from a doc",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "document_id": {"type": "string"},
                "tab_id": _tab_id_prop(),
            },
            "required": ["document_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_docs.append_text",
        "provider": "google_docs",
        "description": "Append text to the end of a document",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "document_id": {"type": "string"},
                "text": {"type": "string"},
                "ensure_trailing_newline": {"type": "boolean", "default": True},
            },
            "required": ["document_id", "text"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_docs.replace_text",
        "provider": "google_docs",
        "description": "Replace all occurrences of a string in a document",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "document_id": {"type": "string"},
                "find": {"type": "string"},
                "replace": {"type": "string", "default": ""},
                "match_case": {"type": "boolean", "default": False},
                "tab_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tab IDs from list_tabs to limit the replace to. Defaults to all tabs.",
                },
            },
            "required": ["document_id", "find"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_docs.batch_update",
        "provider": "google_docs",
        "description": "Run a raw batchUpdate (insertText, deleteContentRange, etc.)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "document_id": {"type": "string"},
                "requests": {
                    "type": "array",
                    "items": {"type": "object"},
                    "minItems": 1,
                    "description": "Each item is a Docs batchUpdate request object",
                },
                "write_control": {"type": "object"},
                "confirm": {
                    "type": "boolean",
                    "enum": [True, False],
                    "description": (
                        "Required true gate — raw batchUpdate can delete, "
                        "replace, or rewrite arbitrary doc content."
                    ),
                },
            },
            "required": ["document_id", "requests", "confirm"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
]

_TAB_ONLY = {"tab_id": _tab_id_prop()}

_READ_CAPABILITIES = [
    _read_cap(
        "google_docs.list_tabs",
        "List every tab in a document, including nested child tabs",
        {},
    ),
    _read_cap(
        "google_docs.list_comments",
        "List comment threads in a document with their replies",
        {},
    ),
    _read_cap(
        "google_docs.list_suggestions",
        "List suggestion threads (suggested edits) in a document",
        {},
    ),
    _read_cap(
        "google_docs.list_named_ranges",
        "List named ranges in a tab with their IDs, names and index ranges",
        _TAB_ONLY,
    ),
    _read_cap(
        "google_docs.list_segments",
        "List header, footer and footnote IDs in a document tab",
        _TAB_ONLY,
    ),
    _read_cap(
        "google_docs.list_objects",
        "List inline and positioned objects in a tab, also split into positioned_objects and images",
        _TAB_ONLY,
    ),
    _read_cap(
        "google_docs.list_dropdown_definitions",
        "List dropdown definitions and their options in a document tab",
        _TAB_ONLY,
    ),
]

_WRITE_CAPABILITIES = [
    # -- Text --------------------------------------------------------------
    _write_cap(
        "google_docs.insert_text",
        "Insert text at an index, or at the end of the body, header or footer",
        {
            "text": {"type": "string", "description": "Text to insert."},
            **_insert_props(),
        },
        ["text"],
    ),
    _write_cap(
        "google_docs.delete_content_range",
        "Delete the text and elements between two indexes in the body, header or footer",
        _range_props(),
        ["start_index", "end_index"],
    ),
    _write_cap(
        "google_docs.update_text_style",
        "Set character formatting (bold, font, color, link) on an index range",
        {
            **_range_props(),
            "text_style": _style_prop(
                'Docs TextStyle object, for example {"bold": true}.'
            ),
            "fields": _fields_prop(),
        },
        ["start_index", "end_index", "text_style"],
    ),
    _write_cap(
        "google_docs.update_paragraph_style",
        "Set paragraph formatting (heading, alignment, spacing) on an index range",
        {
            **_range_props(),
            "paragraph_style": _style_prop(
                'Docs ParagraphStyle object, for example {"namedStyleType": "HEADING_1"}.'
            ),
            "fields": _fields_prop(),
        },
        ["start_index", "end_index", "paragraph_style"],
    ),
    _write_cap(
        "google_docs.create_paragraph_bullets",
        "Turn the paragraphs in a range into a bulleted or numbered list",
        {
            **_range_props(),
            "bullet_preset": {
                "type": "string",
                "enum": [
                    "BULLET_DISC_CIRCLE_SQUARE",
                    "BULLET_DIAMONDX_ARROW3D_SQUARE",
                    "BULLET_CHECKBOX",
                    "BULLET_ARROW_DIAMOND_DISC",
                    "BULLET_STAR_CIRCLE_SQUARE",
                    "BULLET_ARROW3D_CIRCLE_SQUARE",
                    "BULLET_LEFTTRIANGLE_DIAMOND_DISC",
                    "BULLET_DIAMONDX_HOLLOWDIAMOND_SQUARE",
                    "BULLET_DIAMOND_CIRCLE_SQUARE",
                    "NUMBERED_DECIMAL_ALPHA_ROMAN",
                    "NUMBERED_DECIMAL_ALPHA_ROMAN_PARENS",
                    "NUMBERED_DECIMAL_NESTED",
                    "NUMBERED_UPPERALPHA_ALPHA_ROMAN",
                    "NUMBERED_UPPERROMAN_UPPERALPHA_DECIMAL",
                    "NUMBERED_ZERODECIMAL_ALPHA_ROMAN",
                ],
                "default": "BULLET_DISC_CIRCLE_SQUARE",
                "description": "Bullet or numbering style to apply.",
            },
        },
        ["start_index", "end_index"],
    ),
    _write_cap(
        "google_docs.delete_paragraph_bullets",
        "Remove bullets from the paragraphs in a range",
        _range_props(),
        ["start_index", "end_index"],
    ),
    # -- Named ranges ------------------------------------------------------
    _write_cap(
        "google_docs.create_named_range",
        "Name an index range so it can be found and replaced later",
        {
            "name": {"type": "string", "description": "Name for the range."},
            **_range_props(),
        },
        ["name", "start_index", "end_index"],
    ),
    _write_cap(
        "google_docs.delete_named_range",
        "Delete a named range by ID, or every named range with a given name",
        {
            "named_range_id": _named_range_id_prop(),
            "name": {
                "type": "string",
                "description": "Range name from list_named_ranges. Use instead of named_range_id.",
            },
            "tab_id": _tab_id_prop("Tab ID from list_tabs. Defaults to all tabs."),
        },
        [],
    ),
    _write_cap(
        "google_docs.replace_named_range_content",
        "Replace the content of a named range with new text",
        {
            "named_range_id": _named_range_id_prop(),
            "named_range_name": {
                "type": "string",
                "description": "Range name from list_named_ranges. Use instead of named_range_id.",
            },
            "text": {"type": "string", "description": "Replacement text."},
            "tab_id": _tab_id_prop("Tab ID from list_tabs. Defaults to all tabs."),
        },
        ["text"],
    ),
    # -- Images and objects ------------------------------------------------
    _write_cap(
        "google_docs.insert_inline_image",
        "Insert an image from a public URL (PNG, JPEG or GIF, under 50 MB)",
        {
            "uri": {
                "type": "string",
                "description": "Public image URL, up to 2 kB long.",
            },
            "width_pt": {
                "type": "number",
                "minimum": 0,
                "description": "Image width in points. Omit to keep the natural size.",
            },
            "height_pt": {
                "type": "number",
                "minimum": 0,
                "description": "Image height in points. Omit to keep the natural size.",
            },
            **_insert_props(),
        },
        ["uri"],
    ),
    _write_cap(
        "google_docs.replace_image",
        "Replace an existing image with one from a public URL",
        {
            "image_object_id": _object_id_prop(
                "Image object ID from list_objects images.", "images"
            ),
            "uri": {"type": "string", "description": "Public URL of the new image."},
            "tab_id": _tab_id_prop(),
        },
        ["image_object_id", "uri"],
    ),
    _write_cap(
        "google_docs.delete_positioned_object",
        "Delete a positioned object (floating image or drawing)",
        {
            "object_id": _object_id_prop(
                "Object ID from list_objects positioned_objects.", "positioned_objects"
            ),
            "tab_id": _tab_id_prop(),
        },
        ["object_id"],
    ),
    # -- Tables ------------------------------------------------------------
    _write_cap(
        "google_docs.insert_table",
        "Insert an empty table at an index or at the end of the body",
        {
            "rows": {"type": "integer", "minimum": 1, "description": "Row count."},
            "columns": {
                "type": "integer",
                "minimum": 1,
                "description": "Column count.",
            },
            **_insert_props(),
        },
        ["rows", "columns"],
    ),
    _write_cap(
        "google_docs.insert_table_row",
        "Insert an empty table row above or below a reference cell",
        {
            **_cell_props(),
            "insert_below": {
                "type": "boolean",
                "default": True,
                "description": "Insert below the reference cell row. False inserts above.",
            },
        },
        ["table_start_index", "row_index"],
    ),
    _write_cap(
        "google_docs.insert_table_column",
        "Insert an empty table column left or right of a reference cell",
        {
            **_cell_props(),
            "insert_right": {
                "type": "boolean",
                "default": True,
                "description": "Insert right of the reference cell column. False inserts left.",
            },
        },
        ["table_start_index", "column_index"],
    ),
    _write_cap(
        "google_docs.delete_table_row",
        "Delete the table row that contains a reference cell",
        _cell_props(),
        ["table_start_index", "row_index"],
    ),
    _write_cap(
        "google_docs.delete_table_column",
        "Delete the table column that contains a reference cell",
        _cell_props(),
        ["table_start_index", "column_index"],
    ),
    _write_cap(
        "google_docs.update_table_column_properties",
        "Set column width on some or all columns of a table",
        {
            **_table_start_props(),
            "column_indices": {
                "type": "array",
                "items": {"type": "integer", "minimum": 0},
                "description": "Zero based column indexes to update. Omit for all columns.",
            },
            "table_column_properties": _style_prop(
                "Docs TableColumnProperties object, for example widthType and width."
            ),
            "fields": _fields_prop(),
        },
        ["table_start_index", "table_column_properties"],
    ),
    _write_cap(
        "google_docs.update_table_cell_style",
        "Set cell style (background, borders, padding) on a cell range or table",
        {
            **_table_range_props(),
            "table_cell_style": _style_prop(
                "Docs TableCellStyle object, for example backgroundColor."
            ),
            "fields": _fields_prop(),
        },
        ["table_start_index", "table_cell_style"],
    ),
    _write_cap(
        "google_docs.update_table_row_style",
        "Set row style (minimum height, header row) on some or all table rows",
        {
            **_table_start_props(),
            "row_indices": {
                "type": "array",
                "items": {"type": "integer", "minimum": 0},
                "description": "Zero based row indexes to update. Omit for all rows.",
            },
            "table_row_style": _style_prop(
                "Docs TableRowStyle object, for example minRowHeight."
            ),
            "fields": _fields_prop(),
        },
        ["table_start_index", "table_row_style"],
    ),
    _write_cap(
        "google_docs.merge_table_cells",
        "Merge a rectangular range of table cells into one cell",
        _table_range_props(),
        ["table_start_index", "row_index", "column_index", "row_span", "column_span"],
    ),
    _write_cap(
        "google_docs.unmerge_table_cells",
        "Split merged cells in a rectangular table range",
        _table_range_props(),
        ["table_start_index", "row_index", "column_index", "row_span", "column_span"],
    ),
    _write_cap(
        "google_docs.pin_table_header_rows",
        "Set how many top rows repeat as the table header",
        {
            **_table_start_props(),
            "pinned_header_rows_count": {
                "type": "integer",
                "minimum": 0,
                "description": "Number of rows to pin. 0 unpins all rows.",
            },
        },
        ["table_start_index", "pinned_header_rows_count"],
    ),
    # -- Layout ------------------------------------------------------------
    _write_cap(
        "google_docs.insert_page_break",
        "Insert a page break in the body at an index or at the end",
        {"index": _INSERT_INDEX, "tab_id": _tab_id_prop()},
        [],
    ),
    _write_cap(
        "google_docs.insert_section_break",
        "Insert a section break in the body at an index or at the end",
        {
            "section_type": {
                "type": "string",
                "enum": ["NEXT_PAGE", "CONTINUOUS"],
                "default": "NEXT_PAGE",
                "description": "Start the new section on a new page or continue on the same page.",
            },
            "index": _INSERT_INDEX,
            "tab_id": _tab_id_prop(),
        },
        [],
    ),
    _write_cap(
        "google_docs.update_section_style",
        "Set section style (columns, margins, page orientation) on a body range",
        {
            "start_index": _index_prop("Range start index, from get_document."),
            "end_index": _index_prop("Range end index (exclusive), from get_document."),
            "tab_id": _tab_id_prop(),
            "section_style": _style_prop(
                "Docs SectionStyle object, for example columnProperties."
            ),
            "fields": _fields_prop(),
        },
        ["start_index", "end_index", "section_style"],
    ),
    _write_cap(
        "google_docs.update_document_style",
        "Set document style (page size, margins, background) for a tab",
        {
            "document_style": _style_prop(
                "Docs DocumentStyle object, for example marginTop or pageSize."
            ),
            "fields": _fields_prop(),
            "tab_id": _tab_id_prop(),
        },
        ["document_style"],
    ),
    _write_cap(
        "google_docs.update_named_style",
        "Redefine a named style such as HEADING_1 or NORMAL_TEXT for a tab",
        {
            "named_style_type": {
                "type": "string",
                "enum": [
                    "NORMAL_TEXT",
                    "TITLE",
                    "SUBTITLE",
                    "HEADING_1",
                    "HEADING_2",
                    "HEADING_3",
                    "HEADING_4",
                    "HEADING_5",
                    "HEADING_6",
                ],
                "description": "Named style to change.",
            },
            "text_style": _style_prop("Docs TextStyle object for the named style."),
            "paragraph_style": _style_prop(
                "Docs ParagraphStyle object for the named style."
            ),
            "fields": {
                "type": "string",
                "description": "Comma separated field mask. Defaults to namedStyleType plus the keys you set.",
            },
            "tab_id": _tab_id_prop(),
        },
        ["named_style_type"],
    ),
    # -- Headers, footers, footnotes ----------------------------------------
    _write_cap(
        "google_docs.create_header",
        "Create the default header for the document or a section",
        {
            "section_break_index": _index_prop(
                "Index of a section break from get_document. Omit for the whole doc."
            ),
            "tab_id": _tab_id_prop(),
        },
        [],
    ),
    _write_cap(
        "google_docs.create_footer",
        "Create the default footer for the document or a section",
        {
            "section_break_index": _index_prop(
                "Index of a section break from get_document. Omit for the whole doc."
            ),
            "tab_id": _tab_id_prop(),
        },
        [],
    ),
    _write_cap(
        "google_docs.delete_header",
        "Delete a header from the document or section that uses it",
        {
            "header_id": _doc_scoped_enum(
                "Header ID from list_segments.",
                "google_docs.list_segments",
                "$.headers[*].header_id",
                "$.headers[*].header_id",
            ),
            "tab_id": _tab_id_prop(),
        },
        ["header_id"],
    ),
    _write_cap(
        "google_docs.delete_footer",
        "Delete a footer from the document or section that uses it",
        {
            "footer_id": _doc_scoped_enum(
                "Footer ID from list_segments.",
                "google_docs.list_segments",
                "$.footers[*].footer_id",
                "$.footers[*].footer_id",
            ),
            "tab_id": _tab_id_prop(),
        },
        ["footer_id"],
    ),
    _write_cap(
        "google_docs.create_footnote",
        "Insert a footnote reference in the body and create its footnote",
        {"index": _INSERT_INDEX, "tab_id": _tab_id_prop()},
        [],
    ),
    # -- Tabs --------------------------------------------------------------
    _write_cap(
        "google_docs.add_tab",
        "Create a top level or child tab, with optional title, position and emoji",
        {
            "title": {"type": "string", "description": "Tab title."},
            "parent_tab_id": _tab_id_prop(
                "Parent tab ID from list_tabs. Omit for a top level tab."
            ),
            "index": _index_prop("Zero based position among sibling tabs."),
            "icon_emoji": {
                "type": "string",
                "description": "Single emoji shown next to the tab title.",
            },
        },
        [],
    ),
    _write_cap(
        "google_docs.delete_tab",
        "Delete a tab and all of its child tabs",
        {"tab_id": _tab_id_prop("Tab ID from list_tabs.")},
        ["tab_id"],
    ),
    _write_cap(
        "google_docs.update_tab_properties",
        "Rename, move or change the icon of a tab",
        {
            "tab_id": _tab_id_prop("Tab ID from list_tabs."),
            "title": {"type": "string", "description": "New tab title."},
            "parent_tab_id": _tab_id_prop("New parent tab ID from list_tabs."),
            "index": _index_prop("New zero based position among sibling tabs."),
            "icon_emoji": {
                "type": "string",
                "description": "Single emoji shown next to the tab title.",
            },
        },
        ["tab_id"],
    ),
    # -- Smart chips -------------------------------------------------------
    _write_cap(
        "google_docs.insert_person",
        "Insert a person chip (mention) for an email address",
        {
            "email": {"type": "string", "description": "Email address of the person."},
            "name": {"type": "string", "description": "Display name for the chip."},
            **_insert_props(),
        },
        ["email"],
    ),
    _write_cap(
        "google_docs.insert_rich_link",
        "Insert a rich link chip for a Google resource URL",
        {
            "uri": {
                "type": "string",
                "description": "URL of a Google Drive, YouTube or Calendar resource.",
            },
            **_insert_props(),
        },
        ["uri"],
    ),
    _write_cap(
        "google_docs.insert_date",
        "Insert a date chip from an RFC 3339 timestamp, with optional format and time zone",
        {
            "timestamp": {
                "type": "string",
                "description": "RFC 3339 timestamp, for example 2026-01-31T09:00:00Z.",
            },
            "time_zone_id": {
                "type": "string",
                "description": "IANA time zone, for example America/New_York.",
            },
            "locale": {"type": "string", "description": "Locale code, for example en."},
            "date_format": {
                "type": "string",
                "enum": [
                    "DATE_FORMAT_MONTH_DAY_ABBREVIATED",
                    "DATE_FORMAT_MONTH_DAY_FULL",
                    "DATE_FORMAT_MONTH_DAY_YEAR_ABBREVIATED",
                    "DATE_FORMAT_ISO8601",
                ],
                "description": "How the date is displayed.",
            },
            "time_format": {
                "type": "string",
                "enum": [
                    "TIME_FORMAT_DISABLED",
                    "TIME_FORMAT_HOUR_MINUTE",
                    "TIME_FORMAT_HOUR_MINUTE_TIMEZONE",
                ],
                "description": "Whether and how the time is displayed.",
            },
            **_insert_props(),
        },
        ["timestamp"],
    ),
    # -- Comments and suggestions -------------------------------------------
    _write_cap(
        "google_docs.insert_comment",
        "Add a comment thread anchored to an index range",
        {
            "content": {
                "type": "string",
                "maxLength": 2048,
                "description": "Plain text comment, up to 2048 characters.",
            },
            "assignee_email": {
                "type": "string",
                "description": "Email of a collaborator to assign the comment to.",
            },
            **_range_props(),
        },
        ["content", "start_index", "end_index"],
    ),
    _write_cap(
        "google_docs.reply_to_comment",
        "Reply to a comment or suggestion thread, optionally resolving or reopening it",
        {
            "comment_id": _comment_id_prop(),
            "suggestion_id": _suggestion_id_prop(
                "Suggestion ID from list_suggestions. Use instead of comment_id."
            ),
            "content": {
                "type": "string",
                "maxLength": 2048,
                "description": "Reply text. Optional when resolving or reopening.",
            },
            "comment_action": {
                "type": "string",
                "enum": ["RESOLVE", "REOPEN"],
                "description": "Resolve or reopen the comment thread with this reply.",
            },
            "assignee_email": {
                "type": "string",
                "description": "Email of a collaborator to assign the thread to.",
            },
        },
        [],
    ),
    _write_cap(
        "google_docs.update_comment_post",
        "Edit a comment or reply you wrote. Not the head post of a suggestion thread",
        {
            "comment_id": _comment_id_prop(),
            "suggestion_id": _suggestion_id_prop(
                "Suggestion ID from list_suggestions. Use instead of comment_id."
            ),
            "post_id": {
                "type": "string",
                "description": "Post ID of the comment or reply, from list_comments or list_suggestions.",
            },
            "content": {
                "type": "string",
                "maxLength": 2048,
                "description": "New plain text content.",
            },
        },
        ["post_id", "content"],
    ),
    _write_cap(
        "google_docs.delete_comment",
        "Delete a comment thread and its replies. Only the thread author can do this",
        {"comment_id": _comment_id_prop()},
        ["comment_id"],
    ),
    _write_cap(
        "google_docs.delete_comment_reply",
        "Delete a reply you wrote that has no resolve action or assignee",
        {
            "comment_id": _comment_id_prop(),
            "suggestion_id": _suggestion_id_prop(
                "Suggestion ID from list_suggestions. Use instead of comment_id."
            ),
            "post_id": {
                "type": "string",
                "description": "Post ID of the reply, from list_comments or list_suggestions.",
            },
        },
        ["post_id"],
    ),
    _write_cap(
        "google_docs.accept_suggestion",
        "Accept a suggested edit so it becomes part of the document",
        {"suggestion_id": _suggestion_id_prop()},
        ["suggestion_id"],
    ),
    _write_cap(
        "google_docs.reject_suggestion",
        "Reject a suggested edit and discard it",
        {"suggestion_id": _suggestion_id_prop()},
        ["suggestion_id"],
    ),
    _write_cap(
        "google_docs.delete_suggestion",
        "Delete a suggestion you made",
        {"suggestion_id": _suggestion_id_prop()},
        ["suggestion_id"],
    ),
    # -- Dropdowns ---------------------------------------------------------
    _write_cap(
        "google_docs.create_dropdown_definition",
        "Create a reusable dropdown definition with a list of options",
        {
            "title": {"type": "string", "description": "Dropdown title."},
            "options": _DROPDOWN_OPTIONS,
            "tab_id": _tab_id_prop(),
        },
        ["options"],
    ),
    _write_cap(
        "google_docs.update_dropdown_definition",
        "Change the title or options of a dropdown definition",
        {
            "dropdown_definition_id": _dropdown_definition_id_prop(),
            "title": {"type": "string", "description": "New dropdown title."},
            "options": _dropdown_options(
                "Full list of options. Omitted options are deleted. Keep existing ones with option_id."
            ),
            "selected_option_id_replacements": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "Map of removed option ID to the option ID that replaces it.",
            },
            "tab_id": _tab_id_prop(),
        },
        ["dropdown_definition_id"],
    ),
    _write_cap(
        "google_docs.delete_dropdown_definition",
        "Delete a dropdown definition that no dropdown chip uses. Remove the chips first",
        {
            "dropdown_definition_id": _dropdown_definition_id_prop(),
            "tab_id": _tab_id_prop(),
        },
        ["dropdown_definition_id"],
    ),
    _write_cap(
        "google_docs.insert_dropdown",
        "Insert a dropdown chip that uses an existing dropdown definition",
        {
            "dropdown_definition_id": _dropdown_definition_id_prop(),
            "selected_option_id": {
                "type": "string",
                "description": "Option ID from list_dropdown_definitions. Defaults to the first.",
            },
            **_insert_props(),
        },
        ["dropdown_definition_id"],
    ),
    _write_cap(
        "google_docs.update_dropdown",
        "Change the selected option of a dropdown chip",
        {
            "dropdown_id": {
                "type": "string",
                "description": "Dropdown element ID, from the dropdown in get_document.",
            },
            "selected_option_id": {
                "type": "string",
                "description": "Option ID from list_dropdown_definitions.",
            },
            "tab_id": _tab_id_prop(),
        },
        ["dropdown_id", "selected_option_id"],
    ),
]

CAPABILITIES += _READ_CAPABILITIES + _WRITE_CAPABILITIES

_SCOPE_OPTIONS[0]["capabilities"] += [c["capability_id"] for c in _READ_CAPABILITIES]
_SCOPE_OPTIONS[1]["capabilities"] += [c["capability_id"] for c in _WRITE_CAPABILITIES]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
