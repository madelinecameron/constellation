# Readwise + Reader Connector Spec

**Provider ID:** `readwise`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** U=5 A=4 S=5 (M=14) — highlights + reading queue; nothing else has it
**Status:** Spec draft — 2026-05-29

## Summary
One connector spans both Readwise (highlights from Kindle, Pocket, Instapaper, web, podcasts) and Readwise Reader (the read-later app: articles, PDFs, ePubs, RSS, tweets, YouTube). One token covers both surfaces. The agent gains a long-tail memory of what the user has read, highlighted, and queued.

## Provider config

```go
"readwise": {
    ID:          "readwise",
    DisplayName: "Readwise + Reader",
    Description: "Read your Readwise highlights and Readwise Reader saves; save new documents and highlights",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "access_token",
            Label:    "Access token",
            HelpText: "Get your token from readwise.io/access_token — the same token works for both Readwise and Reader.",
            DocURL:   "https://readwise.io/access_token",
            Secret:   true,
        },
    },
},
```

## Auth setup (operator notes)

No platform setup. Users supply their own token from https://readwise.io/access_token. The same token authorizes:

- Readwise v2 API at `https://readwise.io/api/v2/...`
- Readwise Reader API at `https://readwise.io/api/v3/...`

Pass as `Authorization: Token <token>` (note: `Token`, not `Bearer`).

## Capabilities

Two namespaces share one token. Readwise surfaces use v2; Reader uses v3.

---

### Readwise (highlights)

### `readwise.list_highlights`
- **Description:** List highlights with filtering on book, source, date range, and tags.
- **HTTP:** `GET https://readwise.io/api/v2/highlights/?page_size=1000`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "book_id": {
        "type": "integer",
        "x-enum-from": "readwise.list_books",
        "x-enum-value-path": "$.results[*].id",
        "x-enum-label-path": "$.results[*].title",
        "x-enum-has-more-path": "$.next",
        "x-enum-search-param": "search"
      },
      "updated_after": {"type": "string", "format": "date-time"},
      "highlighted_after": {"type": "string", "format": "date-time"},
      "page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 1000},
      "page": {"type": "integer", "minimum": 1, "default": 1}
    }
  }
  ```
- **Returns:** `{ count, next, previous, results: [{id, text, note, location, location_type, color, url, updated, book_id, tags: [{id, name}]}] }`

### `readwise.list_books`
- **Description:** List "books" (Readwise's name for any source: book, article, podcast, tweet). Resolver feed for `book_id`.
- **HTTP:** `GET https://readwise.io/api/v2/books/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"category": {"type": "string", "enum": ["books", "articles", "tweets", "supplementals", "podcasts"]}, "source": {"type": "string", "description": "e.g. 'kindle', 'instapaper', 'pocket', 'reader'"}, "updated_after": {"type": "string", "format": "date-time"}, "page_size": {"type": "integer", "default": 100, "maximum": 1000}, "page": {"type": "integer", "default": 1}, "search": {"type": "string"}}}
  ```
- **Returns:** `{ count, next, previous, results: [{id, title, author, category, source, num_highlights, last_highlight_at, updated, cover_image_url, highlights_url, source_url, asin, tags}] }`

### `readwise.get_book`
- **Description:** Get one book by ID.
- **HTTP:** `GET https://readwise.io/api/v2/books/{book_id}/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"book_id": {"type": "integer", "x-enum-from": "readwise.list_books", "x-enum-value-path": "$.results[*].id", "x-enum-label-path": "$.results[*].title"}}, "required": ["book_id"]}
  ```
- **Returns:** `{ id, title, author, num_highlights, ... }`

### `readwise.export_highlights`
- **Description:** Bulk-export all highlights since a cursor (the canonical sync endpoint; better than paging `/highlights/` for full syncs).
- **HTTP:** `GET https://readwise.io/api/v2/export/?updatedAfter={iso}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"updated_after": {"type": "string", "format": "date-time"}, "ids": {"type": "array", "items": {"type": "integer"}, "description": "Optional list of book IDs to export"}, "page_cursor": {"type": "string"}}}
  ```
- **Returns:** `{ count, nextPageCursor, results: [{user_book_id, title, author, category, source, cover_image_url, highlights: [...]}] }`

### `readwise.create_highlights`
- **Description:** Create one or more highlights. Auto-creates the book if `title`/`author` are passed and the book doesn't exist.
- **HTTP:** `POST https://readwise.io/api/v2/highlights/`
- **Parameter schema:**
  ```json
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
            "source_type": {"type": "string", "description": "Lowercase string identifying the source app (e.g. 'agent')"},
            "category": {"type": "string", "enum": ["books", "articles", "tweets", "podcasts"]},
            "note": {"type": "string"},
            "location": {"type": "integer"},
            "location_type": {"type": "string", "enum": ["page", "order", "time_offset"]},
            "highlighted_at": {"type": "string", "format": "date-time"},
            "image_url": {"type": "string", "format": "uri"},
            "highlight_url": {"type": "string", "format": "uri"}
          },
          "required": ["text"]
        }
      }
    },
    "required": ["highlights"]
  }
  ```
- **Returns:** `[{id, title, author, ...}]` (one entry per created/matched book)

### `readwise.update_highlight`
- **Description:** Update text, note, or location on an existing highlight.
- **HTTP:** `PATCH https://readwise.io/api/v2/highlights/{highlight_id}/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"highlight_id": {"type": "integer"}, "text": {"type": "string"}, "note": {"type": "string"}, "location": {"type": "integer"}, "url": {"type": "string", "format": "uri"}, "color": {"type": "string", "enum": ["yellow", "blue", "pink", "orange", "green", "purple"]}}, "required": ["highlight_id"]}
  ```
- **Returns:** `{ id, text, note, ... }`

### `readwise.delete_highlight`
- **Description:** Delete a highlight.
- **HTTP:** `DELETE https://readwise.io/api/v2/highlights/{highlight_id}/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"highlight_id": {"type": "integer"}}, "required": ["highlight_id"]}
  ```
- **Returns:** `{ ok: true }`

### `readwise.list_tags`
- **Description:** All tags on a specific book (Readwise tags are book-scoped, not global).
- **HTTP:** `GET https://readwise.io/api/v2/books/{book_id}/tags/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"book_id": {"type": "integer", "x-enum-from": "readwise.list_books", "x-enum-value-path": "$.results[*].id", "x-enum-label-path": "$.results[*].title"}}, "required": ["book_id"]}
  ```
- **Returns:** `{ count, next, previous, results: [{id, name}] }`

### `readwise.add_tag`
- **Description:** Add a tag to a highlight.
- **HTTP:** `POST https://readwise.io/api/v2/highlights/{highlight_id}/tags/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"highlight_id": {"type": "integer"}, "name": {"type": "string", "maxLength": 127}}, "required": ["highlight_id", "name"]}
  ```
- **Returns:** `{ id, name }`

### `readwise.daily_review`
- **Description:** Today's Daily Review highlights (Readwise's spaced-repetition surface).
- **HTTP:** `GET https://readwise.io/api/v2/review/`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ review_id, review_url, review_completed, highlights: [...] }`

### `readwise.get_highlight`
- **Description:** Get one highlight by ID.
- **HTTP:** `GET https://readwise.io/api/v2/highlights/{highlight_id}/`
- **Parameters:** `highlight_id` (integer, required).
- **Returns:** `{ highlight: {id, text, note, location, color, url, tags, ...} }`

### `readwise.list_highlight_tags`
- **Description:** List tags on a highlight.
- **HTTP:** `GET https://readwise.io/api/v2/highlights/{highlight_id}/tags/`
- **Parameters:** `highlight_id` (required), `page`, `page_size` (max 1000).
- **Returns:** `{ count, next, previous, results: [{id, name}] }`

### `readwise.get_highlight_tag` / `readwise.update_highlight_tag` / `readwise.delete_highlight_tag`
- **Description:** Read, rename, or remove one tag on a highlight. Update and delete are destructive.
- **HTTP:** `GET|PATCH|DELETE https://readwise.io/api/v2/highlights/{highlight_id}/tags/{tag_id}/`
- **Parameters:** `highlight_id`, `tag_id` (resolver: `readwise.list_highlight_tags`); `name` on update.
- **Returns:** `{ tag: {id, name} }`, or `{ ok: true }` on delete.

### `readwise.update_book`
- **Description:** Override a book's displayed title/author, move its category, or replace/reset its cover. Destructive.
- **HTTP:** `PATCH https://readwise.io/api/v2/books/{book_id}/`
- **Parameters:** `book_id` (required), `title_override`, `author_override`, `category` (`books|articles|tweets|podcasts`), `cover_image` (base64 or data URI), `reset_cover_image` (sends `cover_image: null`).
- **Returns:** `{ book: {...} }`

### `readwise.get_book_tag` / `readwise.add_book_tag` / `readwise.update_book_tag` / `readwise.delete_book_tag`
- **Description:** Read, add, rename, or remove a tag on a book. Writes are destructive.
- **HTTP:** `GET|PATCH|DELETE https://readwise.io/api/v2/books/{book_id}/tags/{tag_id}/`, `POST https://readwise.io/api/v2/books/{book_id}/tags/`
- **Parameters:** `book_id`, `tag_id` (resolver: `readwise.list_tags`), `name` on add/update (max 512 chars).
- **Returns:** `{ tag: {id, name} }`, or `{ ok: true }` on delete.

### `readwise.complete_daily_review`
- **Description:** Mark today's Daily Review complete. Destructive.
- **HTTP:** `POST https://readwise.io/api/v2/review/complete/`
- **Returns:** `{ review_id, review_completed: true }`

### Additive parameters on existing Readwise capabilities
- `list_highlights`: `updated_before` (`updated__lt`), `highlighted_before` (`highlighted_at__lt`).
- `list_books`: `updated_before`, `last_highlight_after`, `last_highlight_before`.
- `export_highlights`: `include_deleted` (`includeDeleted=true`).
- `list_tags`: `page`, `page_size`; response always includes `next` / `previous`.
- `create_highlights`: `location_type` also accepts `location`, `offset`, `none`.

---

### Reader (read-later, articles, PDFs)

### `readwise.list_documents`
- **Description:** List Reader documents with filtering on location, category, and date.
- **HTTP:** `GET https://readwise.io/api/v3/list/`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "id": {"type": "string", "description": "Filter to one document ID"},
      "updated_after": {"type": "string", "format": "date-time"},
      "location": {"type": "string", "enum": ["new", "later", "shortlist", "archive", "feed"]},
      "category": {"type": "string", "enum": ["article", "email", "rss", "highlight", "note", "pdf", "epub", "tweet", "video"]},
      "tag": {"type": "string", "description": "Tag key (not display name) from list_document_tags"},
      "page_cursor": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ count, nextPageCursor, results: [{id, url, source_url, title, author, source, category, location, tags: [{name, type}], site_name, word_count, created_at, updated_at, published_date, summary, image_url, content, source_url, notes, parent_id, reading_progress}] }`

### `readwise.get_document`
- **Description:** Fetch one Reader document by ID with optional `withHtmlContent=true` for the full article body.
- **HTTP:** `GET https://readwise.io/api/v3/list/?id={id}&withHtmlContent=true`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string"}, "with_html_content": {"type": "boolean", "default": false}}, "required": ["id"]}
  ```
- **Returns:** Single document object (same shape as `list_documents` entries) plus `html_content` when requested.

### `readwise.save_document`
- **Description:** Save a URL or HTML blob to Reader (the "Add to Reader" surface).
- **HTTP:** `POST https://readwise.io/api/v3/save/`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "url": {"type": "string", "format": "uri"},
      "html": {"type": "string", "description": "Pre-extracted HTML; if omitted, Reader fetches the URL"},
      "should_clean_html": {"type": "boolean", "default": false, "description": "Only valid with html"},
      "title": {"type": "string"},
      "author": {"type": "string"},
      "image_url": {"type": "string", "format": "uri"},
      "location": {"type": "string", "enum": ["new", "later", "archive", "feed"]},
      "category": {"type": "string", "enum": ["article", "email", "rss", "highlight", "pdf", "epub", "tweet", "video"]},
      "saved_using": {"type": "string", "default": "constellation"},
      "tags": {"type": "array", "items": {"type": "string"}},
      "notes": {"type": "string"},
      "summary": {"type": "string"},
      "published_date": {"type": "string", "format": "date"}
    },
    "required": ["url"]
  }
  ```
- **Returns:** `{ id, url }` (201 for new, 200 for existing-resaved)

### `readwise.update_document`
- **Description:** Move a document between locations or update its title/tags.
- **HTTP:** `PATCH https://readwise.io/api/v3/update/{id}/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string"}, "location": {"type": "string", "enum": ["new", "later", "archive", "feed"]}, "title": {"type": "string"}, "author": {"type": "string"}, "summary": {"type": "string"}, "published_date": {"type": "string", "format": "date"}, "image_url": {"type": "string", "format": "uri"}, "category": {"type": "string"}}, "required": ["id"]}
  ```
- **Returns:** `{ id, ... }`

### `readwise.delete_document`
- **Description:** Permanently delete a Reader document.
- **HTTP:** `DELETE https://readwise.io/api/v3/delete/{id}/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}
  ```
- **Returns:** `{ ok: true }`

### `readwise.list_document_tags`
- **Description:** All tags in the user's Reader library.
- **HTTP:** `GET https://readwise.io/api/v3/tags/`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"page_cursor": {"type": "string"}}}
  ```
- **Returns:** `{ count, nextPageCursor, results: [{key, name, type}] }`

### `readwise.bulk_update_documents`
- **Description:** Update up to 50 Reader documents in one call. Destructive. Rate limit: 20 requests / minute.
- **HTTP:** `PATCH https://readwise.io/api/v3/bulk_update/`
- **Parameters:** `updates` (1 to 50 items), each `{id, title?, author?, summary?, language?, published_date?, image_url?, seen?, location?, category?, tags?, notes?}`. Unknown keys are dropped; an item with only `id` is rejected.
- **Returns:** `{ status, all_succeeded, results: [{id, success, error?}] }`. Reader answers 207 when any item fails.

### Additive parameters on existing Reader capabilities
- `list_documents`: `tags` (up to 5, all must match), `untagged`, `limit` (1 to 100), `with_html_content`, `with_raw_source_url`.
- `get_document`: `with_raw_source_url` (one-hour S3 link to the original file).
- `save_document`: `language`, `parent_id` + `content` to save a highlight on an existing document; `url` is required only when `parent_id` is absent. With `parent_id`, only `category`, `content`, `notes`, `tags` are accepted; other fields are rejected with `BAD_REQUEST`.
- `update_document`: `language`, `seen`, `tags` (replaces all), `notes` (empty string clears).
- Reader document IDs are percent-encoded in paths; `.` and `..` are rejected.

## Excluded provider surfaces

- `GET /api/v2/auth/`: verify-only probe (see Verify method).
- Webhooks: configured in Readwise account settings; no API endpoint exists.

## Scope options (OAuth only)

N/A — `FlowAPIKey`. Single token, no scopes.

## Verify method

**Probe:** `readwise.list_books` with `page_size=1` (`GET https://readwise.io/api/v2/books/?page_size=1`), run once. A failed probe is the verify result; nothing else is tried.

**Credentials exercised:** the stored Readwise API token in `Authorization: Token <token>` (NOT `Bearer` — sending `Bearer` returns 401). The same token works for both v2 (highlights) and v3 (Reader); verify confirms it against v2.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; Readwise caps at ~240 req/min/token).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Auth header is `Token`, not `Bearer`.** `Authorization: Token <token>`. Sending `Bearer` returns 401.
- **One token, two API trees.** v2 = Readwise highlights; v3 = Reader. The adapter should switch base URLs by capability, not require the user to think about it.
- **Rate limits.**
  - Readwise v2: 240 requests / minute (general), 20 requests / minute on `GET /highlights/` and `GET /books/`.
  - Reader v3: 50 requests / minute on `save/` and `update/`; 20 requests / minute on `list/`, `tags/`, `bulk_update/` and `delete/`.
  - `Retry-After` set on 429.
- **Export endpoint is the canonical full sync.** `/api/v2/export/` is faster than paging `/highlights/` and groups highlights under their book. Use it for "fetch everything since last sync"; use `/highlights/` for granular paging.
- **`source_type` field on create_highlights.** Set this to a constant like `constellation` so users can filter agent-generated highlights from their own. Readwise creates a virtual source in the UI.
- **Pagination.**
  - v2 uses classic `next`/`previous` URLs.
  - v3 uses `nextPageCursor` (opaque, passed back as `pageCursor=...` query param).
- **`save_document` deduplication.** If the URL already exists in Reader, the endpoint returns the existing document ID with 200; new saves return 201. Surface the status to the agent so it knows whether it created or re-found.
- **HTML content cost.** `withHtmlContent=true` pulls the full extracted body — large payloads. Default off; opt-in.
- **Tags are book-scoped in Readwise** but library-wide in Reader. They are NOT the same surface; agents must not assume cross-reference.
- **No webhooks.** Polling `updated_after` is the only delta mechanism.

