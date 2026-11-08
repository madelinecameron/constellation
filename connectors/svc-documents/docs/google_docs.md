# Google Docs Connector Spec

**Provider ID:** `google_docs`
**Category:** `CategoryStorage`
**Auth flow:** `FlowGoogleOAuth`
**Status:** Spec draft — 2026-05-29

## Summary

Read and edit Google Docs as structured documents: create new docs, fetch the full document model (paragraphs, runs, tables, images), extract plain text, append text, replace strings, and run raw `batchUpdate` request lists for arbitrary mutations. File-level operations (create-in-folder, move, share, delete) are out of scope here and live in the Drive connector — Docs API only exposes the document body.

## Provider config

```go
"google_docs": {
    ID:              "google_docs",
    DisplayName:     "Google Docs",
    Description:     "Create and edit Google Docs",
    Category:        CategoryStorage,
    AuthFlow:        FlowGoogleOAuth,
    ClientIDEnv:     "GOOGLE_CLIENT_ID",
    ClientSecretEnv: "GOOGLE_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Reuse the shared Google OAuth client (`GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`) — same client backs `google_drive`, `gmail`, `google_calendar`, etc.
2. Enable the **Google Docs API** in the Cloud project.
3. Add the OAuth redirect URI: `{host}/v1/integrations/google_docs/connect/callback`.
4. Declare scopes on the consent screen — `documents` and `documents.readonly` are NOT restricted scopes (unlike Drive's `drive`/`drive.file`), so they don't need CASA verification. They do still warn unverified-app users until the brand review completes.
5. New docs created via this connector land in the user's Drive root unless created via Drive's `create_folder` flow first. Surface this in the UI; users expect to choose the folder.

## Capabilities

Single API surface: Docs v1 at `https://docs.googleapis.com/v1/...`. All writes funnel through `documents/{id}:batchUpdate` — even high-level helpers like `append_text` and `replace_text` are just curated request templates.

| Capability | Method/Path | Scope | Notes |
|---|---|---|---|
| `google_docs.create_document` | `POST /documents` | `documents` | Body: `{title}`. Returns `{document_id, title, revision_id}`. Doc lands in Drive root. |
| `google_docs.get_token_info` | `GET oauth2.googleapis.com/tokeninfo` | `documents.readonly` | Audience, granted scopes and seconds until expiry. Used by verify. |
| `google_docs.get_document` | `GET /documents/{id}` | `documents.readonly` | Returns full Docs document model: body, lists, named ranges, suggestions, etc. Optional `include_tabs_content`, `suggestions_view_mode`, `comments_view_mode`. Any `comments_view_mode` forces `includeTabsContent=true`; `COMMENTS_VIEW_MODE_INCLUDED` defaults `suggestionsViewMode` to `SUGGESTIONS_INLINE` and rejects any other mode; `PREVIEW_*` suggestion modes are rejected with `COMMENTS_VIEW_MODE_DEFAULT_FOR_CURRENT_ACCESS`. |
| `google_docs.get_text` | `GET /documents/{id}` + walk | `documents.readonly` | Convenience: extracts plain text by walking paragraphs and table cells. Returns `{document_id, title, text, revision_id}`. Optional `tab_id` reads one tab. |
| `google_docs.append_text` | `GET /documents/{id}` then `POST :batchUpdate` | `documents` | Looks up the doc's end index (1-based, minus the implicit trailing newline), inserts at end. `ensure_trailing_newline` defaults true. |
| `google_docs.replace_text` | `POST /documents/{id}:batchUpdate` | `documents` | Wraps `replaceAllText`. Returns `occurrences_changed`. `match_case` defaults false. Optional `tab_ids` limits the tabs. |
| `google_docs.batch_update` | `POST /documents/{id}:batchUpdate` | `documents` | Escape hatch — caller supplies the full `requests: [...]` array. Supports `write_control` for revision-locked writes. |

### Read views

All use `GET /documents/{id}?includeTabsContent=true` and shape one part of the model. `tab_id` defaults to the first tab. Scope `documents.readonly`.

| Capability | Returns |
|---|---|
| `google_docs.list_tabs` | `tabs[]` flattened, with `tab_id`, `title`, `parent_tab_id`, `index`, `nesting_level`, `icon_emoji`. |
| `google_docs.list_comments` | `comments[]` comment threads (also sends `commentsViewMode=COMMENTS_VIEW_MODE_INCLUDED`, `suggestionsViewMode=SUGGESTIONS_INLINE`). |
| `google_docs.list_suggestions` | `suggestions[]` suggestion threads (same view modes as `list_comments`). |
| `google_docs.list_named_ranges` | `named_ranges[]` with `named_range_id`, `name`, `ranges`. |
| `google_docs.list_segments` | `headers[]`, `footers[]`, `footnotes[]` IDs plus `default_header_id` / `default_footer_id`. |
| `google_docs.list_objects` | `objects[]` inline and positioned objects, plus the same entries filtered into `positioned_objects[]` (for `delete_positioned_object`) and `images[]` (for `replace_image`). The short-lived signed `contentUri` is left out. |
| `google_docs.list_dropdown_definitions` | `dropdown_definitions[]` with `title` and `options[]`. |

### Typed writes

Each sends one request to `POST /documents/{id}:batchUpdate` and returns `{document_id, reply, write_revision_id}`. All are `destructive`, need scope `documents`, and accept optional `required_revision_id` (sent as `writeControl.requiredRevisionId`). Location params: `index` (omit to use `endOfSegmentLocation`), `segment_id` (header/footer/footnote), `tab_id`. Ranges use `start_index` / `end_index`. Style params take the Docs style object; `fields` defaults to its top level keys.

| Capability | batchUpdate request |
|---|---|
| `google_docs.insert_text` | `insertText` |
| `google_docs.delete_content_range` | `deleteContentRange` |
| `google_docs.update_text_style` | `updateTextStyle` |
| `google_docs.update_paragraph_style` | `updateParagraphStyle` |
| `google_docs.create_paragraph_bullets` | `createParagraphBullets` |
| `google_docs.delete_paragraph_bullets` | `deleteParagraphBullets` |
| `google_docs.create_named_range` | `createNamedRange` |
| `google_docs.delete_named_range` | `deleteNamedRange` (by `named_range_id` or `name`) |
| `google_docs.replace_named_range_content` | `replaceNamedRangeContent` |
| `google_docs.insert_inline_image` | `insertInlineImage` (public URL, optional size in points) |
| `google_docs.replace_image` | `replaceImage` (`CENTER_CROP`) |
| `google_docs.delete_positioned_object` | `deletePositionedObject` |
| `google_docs.insert_table` | `insertTable` |
| `google_docs.insert_table_row` | `insertTableRow` |
| `google_docs.insert_table_column` | `insertTableColumn` |
| `google_docs.delete_table_row` | `deleteTableRow` |
| `google_docs.delete_table_column` | `deleteTableColumn` |
| `google_docs.update_table_column_properties` | `updateTableColumnProperties` |
| `google_docs.update_table_cell_style` | `updateTableCellStyle` (cell range, or whole table without spans) |
| `google_docs.update_table_row_style` | `updateTableRowStyle` |
| `google_docs.merge_table_cells` | `mergeTableCells` |
| `google_docs.unmerge_table_cells` | `unmergeTableCells` |
| `google_docs.pin_table_header_rows` | `pinTableHeaderRows` |
| `google_docs.insert_page_break` | `insertPageBreak` (body only) |
| `google_docs.insert_section_break` | `insertSectionBreak` (body only) |
| `google_docs.update_section_style` | `updateSectionStyle` |
| `google_docs.update_document_style` | `updateDocumentStyle` |
| `google_docs.update_named_style` | `updateNamedStyle` (`fields` defaults to `namedStyleType` plus `textStyle` / `paragraphStyle` and each nested key you set) |
| `google_docs.create_header` | `createHeader` (`DEFAULT`) |
| `google_docs.create_footer` | `createFooter` (`DEFAULT`) |
| `google_docs.delete_header` | `deleteHeader` |
| `google_docs.delete_footer` | `deleteFooter` |
| `google_docs.create_footnote` | `createFootnote` (body only) |
| `google_docs.add_tab` | `addDocumentTab` |
| `google_docs.delete_tab` | `deleteTab` |
| `google_docs.update_tab_properties` | `updateDocumentTabProperties` |
| `google_docs.insert_person` | `insertPerson` |
| `google_docs.insert_rich_link` | `insertRichLink` |
| `google_docs.insert_date` | `insertDate` |
| `google_docs.insert_comment` | `insertComment` |
| `google_docs.reply_to_comment` | `addCommentReply` (optional `comment_action` `RESOLVE` / `REOPEN`) |
| `google_docs.update_comment_post` | `updateCommentPost` (author only; not the head post of a suggestion thread) |
| `google_docs.delete_comment` | `deleteComment` (head post author only) |
| `google_docs.delete_comment_reply` | `deleteCommentReply` (author only; reply must have no action or assignee) |
| `google_docs.accept_suggestion` | `acceptSuggestion` |
| `google_docs.reject_suggestion` | `rejectSuggestion` |
| `google_docs.delete_suggestion` | `deleteSuggestion` |
| `google_docs.create_dropdown_definition` | `createDropdownDefinition` (2 to 50 options) |
| `google_docs.update_dropdown_definition` | `updateDropdownDefinitionProperties` (`options` is the full list; omitted options are deleted and selected ones need `selected_option_id_replacements`) |
| `google_docs.delete_dropdown_definition` | `deleteDropdownDefinition` (fails while any dropdown chip uses it) |
| `google_docs.insert_dropdown` | `insertDropdown` |
| `google_docs.update_dropdown` | `updateDropdownProperties` |

ID params (`tab_id`, `comment_id`, `suggestion_id`, `named_range_id`, `header_id`, `footer_id`, object IDs, `dropdown_definition_id`) carry `x-enum-from` bindings to the matching `list_*` capability, keyed on `document_id`. `document_id` must match `[A-Za-z0-9_-]+`.

### Not covered

- Drive file operations (copy, move, share, delete, list docs, export): Drive API and Drive scopes, handled by the `google_drive` connector.
- Drive comments API (`drive/v3/comments`): Drive scope. Docs comment threads are covered above through `batchUpdate`.

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `https://www.googleapis.com/auth/documents.readonly` | yes | `get_document`, `get_text`, every `list_*` |
| `https://www.googleapis.com/auth/documents` | no | `create_document`, `append_text`, `replace_text`, `batch_update`, every typed write |

Granting `documents` implicitly covers `documents.readonly`. Neither scope is on Google's restricted list — both can ship unverified to up to 100 testers without CASA review.

## Verify method

**Probe:** `google_docs.get_token_info`, run once with no params. It refreshes the access token if it has expired, then calls `GET https://oauth2.googleapis.com/tokeninfo?access_token=<token>`. Every other Docs capability needs a `document_id`, so this is the only safe probe. It never reads document content.

**Status mapping:**
- 200: `verified=true`.
- 400 or 401 from `tokeninfo`, or `invalid_grant` on refresh: `INVALID_TOKEN`. Mark the integration "needs reconnect".
- 429: `RATE_LIMITED`.
- 5xx: `UPSTREAM_ERROR`.

Nothing else is tried when the probe fails.

## Provider notes

- **batchUpdate is the only write path.** Docs has no PUT/PATCH on the document — every mutation (insert, delete, replace, formatting, table ops, image ops) is a request object inside a `batchUpdate.requests[]` array. The connector's helpers (`append_text`, `replace_text`) are just opinionated wrappers.
- **Indexes are 1-based and shift.** Document indexes start at 1, not 0. Each `insertText` shifts every subsequent index by `len(text)`; each `deleteContentRange` shifts negatively. When composing multiple ops in one `batch_update`, order them back-to-front or use `Location.segmentId` with named ranges. The high-level helpers avoid this by issuing one request per call.
- **End index has an implicit trailing `\n`.** The doc body always ends with a structural newline at index `N`. Inserting at `N` errors with `Invalid index N`; the adapter inserts at `N-1` via `_document_end_index`. Empty docs use index 1.
- **`ensure_trailing_newline`.** `append_text` appends `\n` if the input doesn't end with one, so subsequent appends start on a new paragraph. Defaults true — disable for inline appends.
- **Plain-text extraction is paragraph + table only.** `_extract_text` walks paragraphs (and one level of tables) but ignores headers, footers, footnotes, and equation elements. Good enough for "what does this doc say" but lossy for structured docs.
- **`revision_id` for optimistic concurrency.** `batch_update.write_control.requiredRevisionId` rejects the write if the doc has changed since the caller's last read. Surface in the UI when multiple agents/users might edit concurrently.
- **No file-level ops here.** Move/copy/share/delete/list go through `google_drive`. The Docs connector doesn't know about folders, owners, or sharing — it only reads/writes the document body.
- **Suggestions mode.** If the user has Drive sharing set to "Suggesting", `batchUpdate` writes still apply directly (not as suggestions) because the API treats the OAuth client as the doc owner equivalent. There's no toggle for "make this a suggestion."
- **Headers/footers/sections.** Use `create_header` / `create_footer`, then `insert_text` with `segment_id` set to the header ID from `list_segments`.
- **Rate limits.** 60 read requests / minute / user, 60 write requests / minute / user, plus a 300 req / 100 s / user write limit. Cheap on a per-doc basis; will throttle quickly under bulk edits.

