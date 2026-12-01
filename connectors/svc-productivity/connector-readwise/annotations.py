"""Effect annotations for the Readwise and Reader capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "readwise.add_book_tag": {"effect": "write"},
    "readwise.add_tag": {"effect": "write"},
    "readwise.bulk_update_documents": {"effect": "destructive"},
    "readwise.complete_daily_review": {"effect": "write"},
    "readwise.create_highlights": {"effect": "write"},
    "readwise.daily_review": {"effect": "read"},
    "readwise.delete_book_tag": {"effect": "destructive"},
    "readwise.delete_document": {"effect": "destructive"},
    "readwise.delete_highlight": {"effect": "destructive"},
    "readwise.delete_highlight_tag": {"effect": "destructive"},
    "readwise.export_highlights": {"effect": "read"},
    "readwise.get_book": {"effect": "read"},
    "readwise.get_book_tag": {"effect": "read"},
    "readwise.get_document": {"effect": "read"},
    "readwise.get_highlight": {"effect": "read"},
    "readwise.get_highlight_tag": {"effect": "read"},
    "readwise.list_books": {"effect": "read"},
    "readwise.list_document_tags": {"effect": "read"},
    "readwise.list_documents": {"effect": "read"},
    "readwise.list_highlight_tags": {"effect": "read"},
    "readwise.list_highlights": {"effect": "read"},
    "readwise.list_tags": {"effect": "read"},
    "readwise.save_document": {"effect": "write"},
    "readwise.update_book": {"effect": "write"},
    "readwise.update_book_tag": {"effect": "write"},
    "readwise.update_document": {"effect": "destructive"},
    "readwise.update_highlight": {"effect": "write"},
    "readwise.update_highlight_tag": {"effect": "write"},
}
