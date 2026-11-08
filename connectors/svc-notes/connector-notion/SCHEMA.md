# Notion Connector — Target Schema Spec

Target `parameter_schema` for every Notion capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/notion.md`](../docs/agent-permissioning/notion.md)
- Provider docs: <https://developers.notion.com/reference/intro>
- API version pin: `Notion-Version: 2022-06-28`

## Design decisions (settled)

1. **`database_id` resolver-binds to `notion.list_databases`.** Per-integration
   enum. Each workspace can expose many databases; mixing schemas across one
   allowlist is nonsense — operators must allowlist one database (or a small set
   sharing a schema) per agent.
2. **`page_id` and `block_id` are runtime.** Resolved from prior `search` /
   `query_database` / `get_block_children` calls. No bindings.
3. **`query_database.filter` stays free-form object.** The Notion filter object
   is recursive (`and` / `or` arrays of property filters), and per-property
   filter shapes vary by property type. Schema cannot encode the union.
   Documented inline as a broad read surface.
4. **`create_page.properties` / `update_page_properties.properties` stay
   free-form objects.** Property value shape depends on the database's property
   types (title / rich_text / select / multi_select / date / relation / people /
   formula / rollup / etc.). Schema cannot encode the union. Documented inline.
5. **`update_page_properties` does NOT take `database_id`** — Notion's REST API
   does not require it; the page determines its own parent. Documented as a
   permissioning gap (database-scoped allowlist does not transitively constrain
   updates).
6. **`children` arrays (initial blocks on create, append_block_children) stay
   free-form.** Block content uses Notion's rich_text arrays with annotations —
   a free-text write surface. Documented inline; recommend per-capability deny
   for sensitive workspaces.

## Shared property builders

```python
def _database_id_prop():
    return {
        "type": "string",
        "description": "Notion database ID",
        "x-enum-from": "notion.list_databases",
        "x-enum-value-path": "$.databases[*].id",
        "x-enum-label-path": "$.databases[*].title[0].plain_text",
    }
```

`page_id` and `block_id` are runtime-opaque (no resolver binding).

## Per-capability target schemas

### `notion.search`

Free-text title search across pages + databases the integration sees. `filter_value`
restricts to one object type. Pagination via `start_cursor` / `page_size` (max 100).

### `notion.list_databases`

Convenience wrapper over `/search` with `filter.value = "database"`. Source for
the `database_id` resolver binding.

### `notion.get_database`

```python
{
    "type": "object",
    "properties": {"database_id": _database_id_prop()},
    "required": ["database_id"],
}
```

### `notion.query_database`

```python
{
    "type": "object",
    "properties": {
        "database_id": _database_id_prop(),
        "filter": {
            "type": "object",
            "description": "Recursive AND/OR + per-property — unconstrained",
        },
        "sorts": {"type": "array", "items": {"type": "object"}},
        "page_size": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "start_cursor": {"type": "string"},
    },
    "required": ["database_id"],
}
```

### `notion.get_page`

Page properties only (no block children). `page_id` runtime.

### `notion.create_page`

```python
{
    "type": "object",
    "properties": {
        "parent": {
            "type": "object",
            "description": "{database_id:...}, {data_source_id:...} or {page_id:...}",
        },
        "properties": {
            "type": "object",
            "description": "Per-database union — unconstrained",
        },
        "children": {
            "type": "array",
            "items": {"type": "object"},
            "description": "Optional initial blocks — unconstrained rich_text",
        },
        "icon": {"type": "object"},
        "cover": {"type": "object"},
    },
    "required": ["parent"],
}
```

`properties` is optional in the schema; the adapter still requires it unless
`markdown` or a template is given.

### `notion.update_page_properties`

```python
{
    "type": "object",
    "properties": {
        "page_id": _page_id_runtime(),
        "properties": {
            "type": "object",
            "description": "Unconstrained — no database_id pin",
        },
    },
    "required": ["page_id", "properties"],
}
```

### `notion.archive_page`

`page_id` + `archived` (boolean, default true).

### `notion.get_block_children`

`block_id` (runtime; page_id works) + pagination.

### `notion.append_block_children`

```python
{
    "type": "object",
    "properties": {
        "block_id": _block_id_runtime(),
        "children": {
            "type": "array",
            "items": {"type": "object"},
            "description": "Free-form rich_text",
        },
        "after": {"type": "string"},
    },
    "required": ["block_id", "children"],
}
```

## Diff vs. current `capabilities.py`

This is the first version — `capabilities.py` matches this spec on day one.

## Cross-capability notes

- **`database_id`** is the only resolver-bound ID. Allowlist root.
- **`page_id` / `block_id`** are runtime opaque.
- **`filter`, `properties`, `children`** are all per-database / per-block free-form objects. Schema cannot constrain. Document risk in capability descriptions and recommend capability-level deny for sensitive cases.
- **`update_page_properties` and `archive_page` do not take a `database_id`** — Notion resolves the database from the page. A database-scoped allowlist does NOT transitively constrain these calls. Operators wanting full lock-down should deny these capabilities.

## Additional capabilities

All path IDs are validated (no `/`, `?`, `#`, or dot segments) and URL-escaped
before they are placed in the request path. Pagination params are the shared
`page_size` (1 to 100) and `start_cursor`.

### Blocks, pages, async tasks

- `notion.get_block`: `block_id`* (runtime).
- `notion.get_page` (additive): `filter_properties`, sent as repeated query params.
- `notion.update_page`: `page_id`*, plus any of `properties`, `icon`, `cover`,
  `is_locked`, `template_id` or `use_default_template` (exclusive),
  `erase_content`, `silent` (sends `notifications.mode=silent`). At least one
  field is required.
- `notion.move_page`: `page_id`*, exactly one of `parent_page_id` or
  `parent_data_source_id`.
- `notion.get_page_markdown`: `page_id`*, `include_transcript`, `markdown_version`.
- `notion.update_page_markdown`: `page_id`*, `operation`* enum. Fields per
  operation: `update_content` takes `content_updates`; `replace_content` takes
  `new_str`; `insert_content` takes `content` plus `after` or `position`;
  `replace_content_range` takes `content` and `content_range`.
  `allow_deleting_content`, `markdown_version`, `allow_async` are optional.
- `notion.get_async_task`: `task_id`*.
- `notion.create_page` (additive): `markdown` (exclusive with `children`),
  `markdown_version`, `allow_async` (needs `markdown`; the response is then an
  async task), `template_id` or `use_default_template` plus
  `template_timezone`, `position` (`page_start`/`page_end`) or
  `after_block_id` (sent as `position.after_block`), `silent`. `properties`
  can be omitted with `markdown` or a template.
- `notion.append_block_children` (additive): `position` (`start`/`end`,
  exclusive with `after`), `silent`.

### Databases and data sources

- `notion.create_database`: `parent_page_id`*, `properties`* (2022-06-28 shape),
  `title`, `description`, `is_inline`, `icon`, `cover`.
- `notion.update_database`: `database_id`* (resolver-bound), any of `title`,
  `description`, `properties`, `is_inline`, `icon`, `cover`, `archived`.
- `notion.list_data_sources`: `query`, pagination. Resolver for `data_source_id`.
- `notion.get_data_source`: `data_source_id`*.
- `notion.query_data_source`: `data_source_id`*, `filter`, `sorts`,
  `filter_properties` (sent as repeated query params), `result_type`,
  `is_archived`, pagination.
- `notion.create_data_source`: `database_id`*, `properties`*, `title`, `icon`.
- `notion.update_data_source`: `data_source_id`*, any of `title`, `icon`,
  `properties`, `in_trash`, `parent_database_id`.
- `notion.list_data_source_templates`: `data_source_id`*, `name`, pagination.

### Comments

- `notion.create_comment` (additive): exactly one of `rich_text` or
  `markdown` (`markdown_version` applies with `markdown`); `parent` also takes
  `{block_id}`; `attachment_file_upload_ids` (max 3);
  `display_name` (`integration`/`user`/`custom`) with `custom_display_name`.

- `notion.get_comment`, `notion.delete_comment`: `comment_id`* (runtime, from
  `list_comments`, which needs a `block_id`).
- `notion.update_comment`: `comment_id`*, exactly one of `rich_text` or
  `markdown`; `markdown_version` applies only with `markdown`. Notion returns
  404 for comments the integration did not create.

### Views

- `view_id` is runtime, from `notion.list_views`. It is not resolver-bound
  because `list_views` needs `database_id` or `data_source_id`.
- `notion.create_view`: `data_source_id`*, `name`*, `type`* enum, and exactly
  one placement target: `database_id` (new tab), `dashboard_view_id` (widget,
  sent as `view_id`), or `new_database_page_id` (sent as
  `create_database.parent.page_id`). `filter`, `sorts`, `quick_filters`,
  `configuration` stay free-form objects (per-type unions).
- `notion.update_view`: `view_id`*, any of `name`, `filter`, `sorts`,
  `quick_filters`, `configuration`; `clear_filter` / `clear_sorts` /
  `clear_quick_filters` send `null`.
- `notion.create_view_query`, `notion.get_view_query_results`,
  `notion.delete_view_query`: read-only; a query only caches results for 15 minutes,
  so they are not marked destructive.

### File uploads and custom emojis

- `notion.create_file_upload`: `external_url`* (must be `https://`),
  `filename`*, `content_type`. Always sends `mode=external_url`.
- `notion.get_file_upload`: `file_upload_id`* (resolver-bound to
  `list_file_uploads`, label `$.file_uploads[*].filename`).
- `notion.list_file_uploads`: `status` enum, pagination.
- `notion.list_custom_emojis`: `name`, pagination.

### Meeting notes

- `notion.create_meeting_note`: `source_type`* enum. `file_upload` needs
  `file_upload_id` and `page_id`; `block` needs `block_id` and rejects `page_id`.
  `title`, `language` enum, `kickoff_summary` (sent as `options`). Notion offers
  no idempotency key for this call, so the adapter sends it once with no
  automatic retry.
- `notion.query_meeting_notes`: `filter`, `sort`, `limit` (1 to 50, no
  pagination). Results are returned as `meeting_notes`.

### Custom Agents and sessions

All send `Notion-Version: 2026-03-11`.

- `agent_id` resolver-binds to `notion.query_agents` (`$.agents[*].id`) and
  does not offer `notion_ai`, which needs a personal access token;
  `session_id` to `notion.query_sessions` (`$.sessions[*].id`).
- `notion.query_agents`: `query`, `filter` (free-form, and/or), `sorts`
  (max 2), `verbose`, `include_deleted`, pagination. Results as `agents`.
- `notion.get_agent`: `agent_id`*, `verbose`. `notion.get_agent_insights`:
  `agent_id`*, `start_time` and `end_time` together or neither.
- `notion.update_agent_status`: `agent_id`*, `status`* enum.
  `notion.update_agent_credit_limit`: `agent_id`*, exactly one of
  `credit_limit` (integer >= 0) or `clear_credit_limit` (sends `null`).
  `notion.delete_agent`: `agent_id`*.
- `notion.batch_manage_agents`: `operations`* (1 to 100), each
  `{action, agent_id, status | credit_limit | clear_credit_limit}`; the
  adapter builds the `fields` object. Returns `task` (async).
- `notion.create_session`: `agent_id`*, `message`*, `prompt_context`,
  `attachment_file_upload_ids` (sent as `attachments`), `metadata`.
  `notion.send_session_message`: same, with `session_id`* instead of
  `agent_id`. `notion.submit_session_actions`: `session_id`*, `actions`*
  (`action_id`, `option_id` approve/reject), `metadata`. All three post to
  `/sessions` once with no automatic retry, because a 5xx or timeout can
  arrive after Notion accepted the turn. Streaming and `continue_from` are not
  exposed.
- `notion.get_session`, `notion.cancel_session` (`event_id` optional),
  `notion.query_sessions` (`query`, `filter`, `sorts`, pagination; results as
  `sessions`), `notion.query_session_events` (`session_id`*, `filter`, `sorts`,
  pagination; results as `events`).

### Agent skills

- `notion.list_plugins`: pagination. Results as `plugins`.
- `notion.get_plugin`: `plugin_id`* (resolver-bound to `list_plugins`).
- `notion.get_skill`: `skill_id`* (skill page id, runtime).
- Both return `{id, version_id, url}` where `url` is a temporary signed
  archive link.
