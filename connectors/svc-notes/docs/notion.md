# Notion Connector Spec

**Provider ID:** `notion`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Search and edit Notion pages, databases, and block content. Global search; list databases; query database with filter/sort objects; get/create/update page properties; archive pages; read and append block children (page content).

## Provider config

```go
"notion": {
    ID:              "notion",
    DisplayName:     "Notion",
    Description:     "Search and edit Notion pages, databases, and block content",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://api.notion.com/v1/oauth/authorize",
    TokenURL:        "https://api.notion.com/v1/oauth/token",
    ClientIDEnv:     "NOTION_CLIENT_ID",
    ClientSecretEnv: "NOTION_CLIENT_SECRET",
    AdditionalAuthParams: map[string]string{
        "owner": "user",
    },
},
```

## Auth setup (operator notes)

OAuth2 (public integration). The operator registers a public integration in the Notion integrations dashboard at <https://www.notion.so/my-integrations>:

1. Create a new integration set to "Public".
2. Add redirect URI: `{host}/v1/integrations/notion/connect/callback`.
3. Copy Client ID / Client Secret into `NOTION_CLIENT_ID` / `NOTION_CLIENT_SECRET`.
4. The provider config injects `owner=user` (required by Notion's authorize endpoint to indicate user-install vs workspace-install). Without it Notion returns `invalid_request`.
5. At install, the user picks specific pages/databases to share with the integration — the integration has zero access to anything not explicitly shared.

Notion also supports internal integrations (bot-token-only, no OAuth) — out of scope here.

## Capabilities

API base: `https://api.notion.com/v1`. Headers: `Notion-Version: 2022-06-28`, `Authorization: Bearer <token>`.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `notion.search` | Global search across shared pages/databases | — | query, filter, sort, start_cursor, page_size | no |
| `notion.list_databases` | Search filtered to databases (convenience wrapper) | — | query, start_cursor, page_size | no |
| `notion.get_database` | Database schema (properties, title, parent) | — | database_id* | no |
| `notion.query_database` | Query pages in a database with `filter` (recursive AND/OR) and `sorts` | — | database_id*, filter, sorts, start_cursor, page_size | no |
| `notion.get_page` | Page properties (NOT block content) | — | page_id*, filter_properties | no |
| `notion.get_page_property` | Retrieve a single page property item (paginated for rollups/relations) | — | page_id*, property_id* | no |
| `notion.get_block_children` | Immediate child blocks of a block or page | — | block_id*, start_cursor, page_size | no |
| `notion.create_page` | Create page under database or page parent, optionally from markdown or a template | — | parent*, properties (optional with markdown or a template), children or markdown, markdown_version, allow_async, template_id or use_default_template, template_timezone, position or after_block_id, icon, cover, silent | yes |
| `notion.update_page_properties` | Update page properties (not block content) | — | page_id*, properties* | yes |
| `notion.archive_page` | Archive (`archived=true`) or restore | — | page_id*, archived | yes |
| `notion.append_block_children` | Append blocks to a block/page, at the `start`/`end` or `after` a specific block_id | — | block_id*, children*, after or position, silent | yes |
| `notion.update_block` | Update an existing block's content | — | block_id*, type fields | yes |
| `notion.delete_block` | Delete a block (archives it) | — | block_id*, confirm | yes |
| `notion.list_users` | List workspace users (paginated) | — | start_cursor, page_size | no |
| `notion.get_user` | Get a single user by ID | — | user_id* | no |
| `notion.get_me` | Get the bot user (also serves as verify probe) | — | — | no |
| `notion.list_comments` | List comments on a block or page | — | block_id*, start_cursor, page_size | no |
| `notion.create_comment` | Add a comment to a page, block, or existing discussion thread | — | parent or discussion_id*, rich_text or markdown*, markdown_version, attachment_file_upload_ids, display_name, custom_display_name | yes |
| `notion.get_block` | Get a single block by ID | — | block_id* | no |
| `notion.update_page` | Update properties, icon, cover, lock state, or apply a template (optionally erasing content) | — | page_id*, properties, icon, cover, is_locked, template_id, use_default_template, erase_content, silent | yes |
| `notion.move_page` | Move a page under a new parent page or data source | — | page_id*, parent_page_id or parent_data_source_id* | yes |
| `notion.get_page_markdown` | Page content rendered as markdown | — | page_id*, include_transcript, markdown_version | no |
| `notion.update_page_markdown` | Edit page content with markdown (`update_content`, `replace_content`, `insert_content`, `replace_content_range`) | — | page_id*, operation*, content_updates, new_str, content, after, position, content_range, allow_deleting_content, markdown_version, allow_async | yes |
| `notion.get_async_task` | Poll an async task returned by a markdown write sent with `allow_async` | — | task_id* | no |
| `notion.create_database` | Create a database under a page with its property schema | — | parent_page_id*, properties*, title, description, is_inline, icon, cover | yes |
| `notion.update_database` | Update a database's title, description, schema, display, or trash state | — | database_id*, title, description, properties, is_inline, icon, cover, archived | yes |
| `notion.list_data_sources` | Search filtered to data sources (resolver for `data_source_id`) | — | query, start_cursor, page_size | no |
| `notion.get_data_source` | Data source schema, title, and parent database | — | data_source_id* | no |
| `notion.query_data_source` | Query pages in a data source with `filter` and `sorts` | — | data_source_id*, filter, sorts, filter_properties, result_type, is_archived, start_cursor, page_size | no |
| `notion.create_data_source` | Add a data source with its own schema to an existing database | — | database_id*, properties*, title, icon | yes |
| `notion.update_data_source` | Update a data source's title, icon, schema, trash state, or parent database | — | data_source_id*, title, icon, properties, in_trash, parent_database_id | yes |
| `notion.list_data_source_templates` | List page templates in a data source (feeds `update_page.template_id`) | — | data_source_id*, name, start_cursor, page_size | no |
| `notion.get_comment` | Get a single comment by ID | — | comment_id* | no |
| `notion.update_comment` | Edit a comment this integration created | — | comment_id*, rich_text or markdown*, markdown_version | yes |
| `notion.delete_comment` | Delete a comment this integration created | — | comment_id* | yes |
| `notion.list_views` | List views of a database or data source | — | database_id or data_source_id*, start_cursor, page_size | no |
| `notion.get_view` | View type, filter, sorts, and layout configuration | — | view_id* | no |
| `notion.create_view` | Create a view tab, dashboard widget, or linked database view | — | data_source_id*, name*, type*, one of database_id / dashboard_view_id / new_database_page_id*, filter, sorts, quick_filters, configuration, position, placement | yes |
| `notion.update_view` | Rename a view or change filter, sorts, quick filters, layout | — | view_id*, name, filter, sorts, quick_filters, configuration, clear_filter, clear_sorts, clear_quick_filters | yes |
| `notion.delete_view` | Delete a view | — | view_id* | yes |
| `notion.create_view_query` | Run a view's filter/sorts; returns first page plus a `query_id` | — | view_id*, page_size | no |
| `notion.get_view_query_results` | Page through a cached view query (15 minute cache) | — | view_id*, query_id*, start_cursor, page_size | no |
| `notion.delete_view_query` | Discard a cached view query | — | view_id*, query_id* | no |
| `notion.create_file_upload` | Import a file from a public HTTPS URL (`mode=external_url`) | — | external_url*, filename*, content_type | yes |
| `notion.get_file_upload` | File upload status, name, size | — | file_upload_id* | no |
| `notion.list_file_uploads` | List this integration's file uploads | — | status, start_cursor, page_size | no |
| `notion.list_custom_emojis` | List workspace custom emojis | — | name, start_cursor, page_size | no |
| `notion.create_meeting_note` | Create AI meeting notes from an uploaded file or existing audio/video block (not idempotent) | — | source_type*, file_upload_id + page_id, or block_id, title, language, kickoff_summary | yes |
| `notion.query_meeting_notes` | Find meeting notes by title, attendees, or date | — | filter, sort, limit (1 to 50, no pagination) | no |
| `notion.query_agents` | Find Custom Agents shared with the connection (resolver for `agent_id`) | — | query, filter, sorts, verbose, include_deleted, start_cursor, page_size | no |
| `notion.get_agent` | Custom Agent metadata, model, triggers, status | — | agent_id*, verbose | no |
| `notion.get_agent_insights` | Credits used and runs completed in a window | — | agent_id*, start_time + end_time | no |
| `notion.update_agent_status` | Enable or disable a Custom Agent | — | agent_id*, status* | yes |
| `notion.update_agent_credit_limit` | Set or clear a Custom Agent's credit limit | — | agent_id*, credit_limit or clear_credit_limit* | yes |
| `notion.delete_agent` | Soft-delete a Custom Agent | — | agent_id* | yes |
| `notion.batch_manage_agents` | Up to 100 status / credit limit / delete operations, returns an async task | — | operations* | yes |
| `notion.create_session` | Start a chat session with a Custom Agent (not idempotent) | — | agent_id*, message*, prompt_context, attachment_file_upload_ids, metadata | yes |
| `notion.send_session_message` | Send a follow-up message to a session the connection created | — | session_id*, message*, prompt_context, attachment_file_upload_ids, metadata | yes |
| `notion.submit_session_actions` | Approve or reject a session's required actions | — | session_id*, actions*, metadata | yes |
| `notion.get_session` | Session status, usage, required actions, error | — | session_id* | no |
| `notion.query_sessions` | Find readable agent sessions (resolver for `session_id`) | — | query, filter, sorts, start_cursor, page_size | no |
| `notion.query_session_events` | Session messages, tool calls, and status events | — | session_id*, filter, sorts, start_cursor, page_size | no |
| `notion.cancel_session` | Cancel the running turn of a session the connection created | — | session_id*, event_id | yes |
| `notion.list_plugins` | List skill plugins from shared skills databases | — | start_cursor, page_size | no |
| `notion.get_plugin` | Temporary download URL for a plugin archive | — | plugin_id* | no |
| `notion.get_skill` | Temporary download URL for one skill directory archive | — | skill_id* | no |

\* required

Resolver bindings: `database_id` ← list_databases (label from `$.databases[*].title[0].plain_text`). `data_source_id` ← list_data_sources (label from `$.data_sources[*].title[0].plain_text`). `user_id` ← list_users. `agent_id` ← query_agents (label `$.agents[*].name`). `session_id` ← query_sessions (label `$.sessions[*].title`). `plugin_id` ← list_plugins (label `$.plugins[*].name`). `page_id`, `block_id` are runtime inputs (with the note: a page_id is a valid block_id — the page's root block).

## Scope options

Notion has no `scope` parameter on authorize. The connector emits an empty-scope option (the generic OAuth builder emits `scope=`, which Notion ignores):

| Scope | Label | Capabilities | Default |
|---|---|---|---|
| `` (empty) | Access Notion pages and databases shared with this integration | all | on |

Permissioning lever is twofold: (1) the user picks which pages/databases to share at install time (Notion's UI), and (2) capability-level deny on writes.

## Verify method

**Probe:** `notion.get_me` (`GET https://api.notion.com/v1/users/me`), run once through `probe_verify`. No other capability is tried. Returns the bot user.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer` (Notion's internal-integration tokens use the same Bearer scheme). The static `Notion-Version` header must also be sent — verify is a useful place to catch wedged adapter configs where the version was bumped but capabilities weren't updated.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (workspace owner revoked the integration — Notion integrations are workspace-scoped).
- 429 → `RATE_LIMITED` (transient; Notion returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Sharing is the permission model.** The token can only see pages/databases the user shared with the integration during install (or later, via the page's "Add connections" menu). There's no API to enumerate shared resources without searching — `search` is the canonical discovery path.
- **Page properties vs block content.** Notion splits a page into structured `properties` (per database schema) and freeform `children` (blocks). `get_page` returns properties only; you need `get_block_children` to read body content. `update_page_properties` does not modify content; use `append_block_children` for content.
- **`properties` shape is per-database.** Title, rich_text, select, multi_select, date, people, files, checkbox, url, email, phone, formula, relation, rollup, created_time, etc. — each has a distinct write shape. Schema cannot encode the union. Granting `create_page` or `update_page_properties` is full database write.
- **`filter` and `sorts` are Notion's structured query language.** `filter` supports recursive `and`/`or` composition with per-property filters (`{property: "Status", select: {equals: "Done"}}`). Documented inline; not a SQL/JQL surface.
- **Pagination via `start_cursor`** opaque token. Stop when `has_more` is false.
- **Notion-Version header is mandatory.** The default is `2022-06-28`; the calls listed in the next bullet override it per request. Changing the default breaks `properties` shapes — coordinate version bumps with capability schema changes.
- **Data sources run on a newer version.** Data source and view endpoints only exist from `2025-09-03`, so the view and meeting note capabilities, `list_data_sources`, `get_data_source`, `query_data_source`, `create_data_source`, `update_data_source` and `list_data_source_templates` send `Notion-Version: 2026-03-11` per request. On that version `archived` is named `in_trash`. Other new endpoints are additive and stay on the pinned version. `create_database` and `update_database` use the pinned `2022-06-28` shape (schema in top-level `properties`).
- **`object_not_found` is body-level.** Notion returns 400 with body `{"code": "object_not_found", "message": "..."}` for missing resources instead of 404. The adapter has a custom `_NotionHTTPClient` that promotes this to `NOT_FOUND`.
- **Pages and blocks are only archived.** `archive_page` toggles `archived` and `delete_block` moves the block to the trash. Notion has no hard delete for pages or blocks. Comments, views and view queries are deleted; `delete_agent` is a soft delete.
- **`create_page` parents.** `parent` takes `{database_id}`, `{data_source_id}` or `{page_id}`. Use `{data_source_id}` for databases with several data sources, where a database parent fails. `properties` can be left out when `markdown` or a template is given.
- **`comment_id` and `view_id` are runtime.** Their list calls need a `block_id` or a database / data source, so they cannot fill a picker. Take the ids from `list_comments` or `list_views`.
- **`page_id` is a valid `block_id`.** The page's "root block" is its page_id. Useful for `get_block_children` and `append_block_children`.
- **File uploads are URL imports only.** `create_file_upload` uses `mode=external_url`, so Notion fetches the file. The binary `send` (multipart form) and `complete` (multi-part only) endpoints are not exposed. Use the returned `id` as `{type: "file_upload", file_upload: {id}}` in a file block or files property once `status` is `uploaded`.
- **Custom Agents need a connection capability.** Agent and session capabilities need the connection's **View sessions and interact with agents** capability and only see agents shared with the connection. Status changes and deletes need edit access to the agent; credit limits need full access, otherwise `credit_limit` reads as `"hidden"`. A connection can only send to, act on, or cancel sessions it created; reading other sessions needs **Edit selected agents**. `notion_ai` (personal agent) only works with personal access tokens, so it returns 404 here, and the agent_id params do not offer it. These calls send `Notion-Version: 2026-03-11`.
- **Sessions are not idempotent.** `create_session` and `send_session_message` spend agent credits and Notion has no idempotency key, so the connector sends `create_session`, `send_session_message`, `submit_session_actions` and `create_meeting_note` once with no automatic retry. A 5xx or network error comes back as retryable `UPSTREAM_ERROR` even though Notion may have accepted the request, so check `get_session` / `query_sessions` (or `query_meeting_notes`) before trying again. Poll `get_session` for the result and read replies from `agent.message` events via `query_session_events`. SSE streaming (`Accept: text/event-stream`) and `continue_from` replay are not exposed.
- **`batch_manage_agents` is async and non-atomic.** It returns an `async_task`; poll it with `get_async_task`. Each operation succeeds or fails on its own.
- **Skill archives are signed URLs.** `get_plugin` and `get_skill` return a temporary signed `url` to a gzipped tar archive; the connector returns the URL and does not download it. `version_id` changes only when the content changes. Skills need the **Read content** capability and `Notion-Version: 2026-03-11`. Skill upload (`POST /v1/ai/skills/{id}/upload`) takes a multipart archive up to 20 MiB and is not exposed.
- **`owner=user` authorize param.** Without it Notion rejects with `invalid_request`. The provider config injects it.

