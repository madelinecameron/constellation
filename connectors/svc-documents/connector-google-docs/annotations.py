"""Effect and scope annotations for the Google Docs capabilities."""

SCOPE_ROLES = [
    {
        "name": "document",
        "label": "Google Doc",
        "description": "Document ID from the doc's URL that the call acts on",
        "case_insensitive": False,
    }
]

ANNOTATIONS = {
    "google_docs.accept_suggestion": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.add_tab": {"effect": "write", "scopes": {"document_id": "document"}},
    "google_docs.append_text": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.batch_update": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.create_document": {"effect": "write"},
    "google_docs.create_dropdown_definition": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.create_footer": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.create_footnote": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.create_header": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.create_named_range": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.create_paragraph_bullets": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_comment": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_comment_reply": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_content_range": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_dropdown_definition": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_footer": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_header": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_named_range": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_paragraph_bullets": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_positioned_object": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_suggestion": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_tab": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_table_column": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.delete_table_row": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.get_document": {
        "effect": "read",
        "scopes": {"document_id": "document"},
    },
    "google_docs.get_text": {"effect": "read", "scopes": {"document_id": "document"}},
    "google_docs.get_token_info": {"effect": "read", "unscoped": True},
    "google_docs.insert_comment": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_date": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_dropdown": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_inline_image": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_page_break": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_person": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_rich_link": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_section_break": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_table": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_table_column": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_table_row": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.insert_text": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.list_comments": {
        "effect": "read",
        "scopes": {"document_id": "document"},
    },
    "google_docs.list_dropdown_definitions": {
        "effect": "read",
        "scopes": {"document_id": "document"},
    },
    "google_docs.list_named_ranges": {
        "effect": "read",
        "scopes": {"document_id": "document"},
    },
    "google_docs.list_objects": {
        "effect": "read",
        "scopes": {"document_id": "document"},
    },
    "google_docs.list_segments": {
        "effect": "read",
        "scopes": {"document_id": "document"},
    },
    "google_docs.list_suggestions": {
        "effect": "read",
        "scopes": {"document_id": "document"},
    },
    "google_docs.list_tabs": {"effect": "read", "scopes": {"document_id": "document"}},
    "google_docs.merge_table_cells": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.pin_table_header_rows": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.reject_suggestion": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.replace_image": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.replace_named_range_content": {
        "effect": "destructive",
        "scopes": {"document_id": "document"},
    },
    "google_docs.replace_text": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.reply_to_comment": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.unmerge_table_cells": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_comment_post": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_document_style": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_dropdown": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_dropdown_definition": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_named_style": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_paragraph_style": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_section_style": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_tab_properties": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_table_cell_style": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_table_column_properties": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_table_row_style": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
    "google_docs.update_text_style": {
        "effect": "write",
        "scopes": {"document_id": "document"},
    },
}
