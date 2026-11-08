# Readwise + Reader Connector — Target Schema Spec

Target `parameter_schema` for every Readwise/Reader capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`../docs/readwise.md`](../docs/readwise.md)
- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Provider docs: <https://readwise.io/api_deets> / <https://readwise.io/reader_api>

## Design decisions (settled)

1. **One token, two API hosts.** The adapter holds two HTTPClient factories
   bound to `https://readwise.io/api/v2` (Readwise) and
   `https://readwise.io/api/v3` (Reader). Capability dispatch routes to the
   correct surface; callers never think about it.
2. **Auth header is literal `Token`, not `Bearer`.** Test asserts the exact
   header value so a future refactor can't silently regress.
3. **`book_id` resolver-binds to `readwise.list_books`** with
   `x-enum-has-more-path: $.next` (paginated source) and
   `x-enum-search-param: search` (large libraries — `list_books` accepts a
   search string for resolver narrowing). Used by `list_highlights`,
   `get_book`, and `list_tags` (book-scoped).
4. **`tag` on `list_documents` resolver-binds to `readwise.list_document_tags`.**
   Reader tags are library-wide, so a flat enum makes sense. Readwise tags
   are book-scoped (different surface — `readwise.list_tags`).
5. **`document_id` / `highlight_id` are runtime.** No resolver bindings —
   they come from `list_documents` / `list_highlights` results.
6. **`source_type` defaults to `"clawband"`** on `create_highlights`. The
   adapter stamps it when the caller omits it; if the caller passes a value,
   it's preserved. Spec recommendation §provider-notes.
7. **`saved_using` defaults to `"clawband"`** on `save_document`. Same
   pattern — adapter stamps it when omitted, caller can override.
8. **Deletes carry no `confirm` param.** Every delete and write capability
   is flagged `destructive: True`, and the platform gates destructive calls.
   The adapter does no extra local confirm check.
9. **Pagination is surface-specific.** v2 returns `{count, next, previous,
   results}`; v3 returns `{count, nextPageCursor, results}`. Adapter passes
   both shapes through — callers feed `page_cursor` back into the next call.
10. **`export_highlights` is the canonical full-sync surface.** Faster than
    paging `/highlights/` and groups highlights under their book. Returns
    `nextPageCursor` for resumption.
11. **`save_document` exposes 200 vs 201.** 201 = new save; 200 = URL already
    existed in Reader (dedupe). Adapter surfaces both the raw `status` and a
    `deduplicated: bool` so agents can branch.
12. **No webhooks; no SSRF surface.** All API calls go to `readwise.io`
    (HTTPClient-default behavior). User-supplied `url` on `save_document` is
    sent as request *data* to Readwise — Readwise fetches it server-side, so
    no SSRF concern lands on us.
13. **No response scrubbing required.** No Readwise endpoint echoes the
    caller's `access_token`, webhook secret, or other credentials. The
    auth surface is "you already had the token to make this call." Reviewed
    per `specs/connector-response-scrubbing.md`.
14. **Auth credentials shape:** `{"access_token": "<token>"}`.

## Shared property builders

```python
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
```

## Per-capability target schemas

### `readwise.list_highlights`

```python
{
    "type": "object",
    "properties": {
        "book_id": _book_id_prop(),
        "updated_after": {"type": "string", "format": "date-time"},
        "highlighted_after": {"type": "string", "format": "date-time"},
        "page_size": {
            "type": "integer",
            "minimum": 1,
            "maximum": 1000,
            "default": 1000,
        },
        "page": {"type": "integer", "minimum": 1, "default": 1},
    },
}
```

Source for `book_id` everywhere else.

### `readwise.list_books`

```python
{
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "enum": ["books", "articles", "tweets", "supplementals", "podcasts"],
        },
        "source": {"type": "string"},
        "updated_after": {"type": "string", "format": "date-time"},
        "search": {"type": "string"},
        "page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
        "page": {"type": "integer", "minimum": 1, "default": 1},
    },
}
```

### `readwise.get_book`

```python
{"type": "object", "properties": {"book_id": _book_id_prop()}, "required": ["book_id"]}
```

### `readwise.export_highlights`

```python
{
    "type": "object",
    "properties": {
        "updated_after": {"type": "string", "format": "date-time"},
        "ids": {"type": "array", "items": {"type": "integer"}},
        "page_cursor": {"type": "string"},
    },
}
```

### `readwise.create_highlights`

```python
{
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
                    "source_type": {"type": "string"},
                    "category": {
                        "type": "string",
                        "enum": ["books", "articles", "tweets", "podcasts"],
                    },
                    "note": {"type": "string"},
                    "location": {"type": "integer"},
                    "location_type": {
                        "type": "string",
                        "enum": ["page", "order", "time_offset"],
                    },
                    "highlighted_at": {"type": "string", "format": "date-time"},
                    "image_url": {"type": "string", "format": "uri"},
                    "highlight_url": {"type": "string", "format": "uri"},
                },
                "required": ["text"],
            },
        },
    },
    "required": ["highlights"],
}
```

Adapter stamps `source_type: "clawband"` when the caller omits it.

### `readwise.update_highlight`

```python
{
    "type": "object",
    "properties": {
        "highlight_id": {"type": "integer"},
        "text": {"type": "string"},
        "note": {"type": "string"},
        "location": {"type": "integer"},
        "url": {"type": "string", "format": "uri"},
        "color": {
            "type": "string",
            "enum": ["yellow", "blue", "pink", "orange", "green", "purple"],
        },
    },
    "required": ["highlight_id"],
}
```

Adapter requires at least one updatable field at runtime.

### `readwise.delete_highlight`

```python
{
    "type": "object",
    "properties": {
        "highlight_id": {"type": "integer"},
    },
    "required": ["highlight_id"],
}
```

### `readwise.list_tags`

```python
{"type": "object", "properties": {"book_id": _book_id_prop()}, "required": ["book_id"]}
```

Book-scoped — different surface from `list_document_tags`.

### `readwise.add_tag`

```python
{
    "type": "object",
    "properties": {
        "highlight_id": {"type": "integer"},
        "name": {"type": "string", "maxLength": 127},
    },
    "required": ["highlight_id", "name"],
}
```

### `readwise.daily_review`

```python
{"type": "object", "properties": {}}
```

### `readwise.list_documents`

```python
{
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "updated_after": {"type": "string", "format": "date-time"},
        "location": {
            "type": "string",
            "enum": ["new", "later", "shortlist", "archive", "feed"],
        },
        "category": {
            "type": "string",
            "enum": [
                "article",
                "email",
                "rss",
                "highlight",
                "note",
                "pdf",
                "epub",
                "tweet",
                "video",
            ],
        },
        "tag": _document_tag_prop(),
        "page_cursor": {"type": "string"},
    },
}
```

### `readwise.get_document`

```python
{
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "with_html_content": {"type": "boolean", "default": False},
    },
    "required": ["id"],
}
```

### `readwise.save_document`

```python
{
    "type": "object",
    "properties": {
        "url": {"type": "string", "format": "uri"},
        "html": {"type": "string"},
        "should_clean_html": {"type": "boolean", "default": False},
        "title": {"type": "string"},
        "author": {"type": "string"},
        "image_url": {"type": "string", "format": "uri"},
        "location": {
            "type": "string",
            "enum": ["new", "later", "archive", "feed"],
        },
        "category": {
            "type": "string",
            "enum": [
                "article",
                "email",
                "rss",
                "highlight",
                "pdf",
                "epub",
                "tweet",
                "video",
            ],
        },
        "tags": {"type": "array", "items": {"type": "string"}},
        "notes": {"type": "string"},
        "summary": {"type": "string"},
        "published_date": {"type": "string", "format": "date"},
    },
    "required": ["url"],
}
```

Adapter stamps `saved_using: "clawband"` when caller omits it. Reader fetches
the URL server-side (no SSRF concern on us).

### `readwise.update_document`

```python
{
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "location": {
            "type": "string",
            "enum": ["new", "later", "archive", "feed"],
        },
        "title": {"type": "string"},
        "author": {"type": "string"},
        "summary": {"type": "string"},
        "published_date": {"type": "string", "format": "date"},
        "image_url": {"type": "string", "format": "uri"},
        "category": {"type": "string"},
    },
    "required": ["id"],
}
```

Adapter requires at least one updatable field at runtime.

### `readwise.delete_document`

```python
{
    "type": "object",
    "properties": {
        "id": {"type": "string"},
    },
    "required": ["id"],
}
```

### `readwise.list_document_tags`

```python
{"type": "object", "properties": {"page_cursor": {"type": "string"}}}
```

Source for the Reader `tag` binding on `list_documents`.

### Coverage additions

New capabilities follow the same builders. Tag IDs resolver-bind to the
list for their parent:

```python
def _highlight_tag_id_prop():
    return {
        "type": "integer",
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
        "x-enum-from": "readwise.list_tags",
        "x-enum-from-args": {"book_id": "$param:book_id"},
        "x-enum-value-path": "$.results[*].id",
        "x-enum-label-path": "$.results[*].name",
        "x-enum-has-more-path": "$.next",
        "x-enum-depends-on": ["book_id"],
    }
```

| Capability | Destructive | Required params |
|---|---|---|
| `readwise.get_highlight` | no | `highlight_id` |
| `readwise.list_highlight_tags` | no | `highlight_id` |
| `readwise.get_highlight_tag` | no | `highlight_id`, `tag_id` |
| `readwise.update_highlight_tag` | yes | `highlight_id`, `tag_id`, `name` |
| `readwise.delete_highlight_tag` | yes | `highlight_id`, `tag_id` |
| `readwise.update_book` | yes | `book_id` + one field |
| `readwise.get_book_tag` | no | `book_id`, `tag_id` |
| `readwise.add_book_tag` | yes | `book_id`, `name` |
| `readwise.update_book_tag` | yes | `book_id`, `tag_id`, `name` |
| `readwise.delete_book_tag` | yes | `book_id`, `tag_id` |
| `readwise.complete_daily_review` | yes | none |
| `readwise.bulk_update_documents` | yes | `updates` (1 to 50, each with `id`) |

`save_document` no longer lists `url` as schema-required: it is required
unless `parent_id` is set, in which case `content` is required. With
`parent_id`, Reader accepts only `category`, `content`, `notes`, `tags` (plus
`saved_using`); the adapter rejects any other field with `BAD_REQUEST`. The
rule is not expressed as `anyOf` because some tool clients reject top-level
combinators in input schemas.

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] `highlight_id`, `id` (Reader document) carry no `x-enum-from`.
- [ ] All date / date-time fields carry `format`.
- [ ] Every write and delete capability is flagged `destructive: True`.
- [ ] Adapter never logs `access_token`.
- [ ] `pytest -x` clean.

## Known follow-ups / spec gaps

1. **Daily Review completion** is exposed as `readwise.complete_daily_review`.
2. **Bulk-write throttle on `create_highlights`** — spec recommends honoring
   `Retry-After` on 429 rather than client-side rate-limiting (the shared
   HTTPClient retries automatically). No explicit throttle implemented.
3. **`update_document` category field** — Reader's `category` enum on
   update is undocumented for restrictions; schema leaves it open as a
   string. If Readwise rejects values, narrow to `_DOC_CATEGORY_ENUM`.
4. **`should_clean_html` semantics when `html` is omitted** — adapter
   passes the flag through to Reader; Reader's behavior when `should_clean_html`
   is set without `html` is undocumented. Treated as opaque.
5. **Reader pagination on `list_documents`** — `page_cursor` is opaque; no
   `has_more` indicator beyond non-null `nextPageCursor`. Followed Reader
   convention.
