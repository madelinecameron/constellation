# Buffer Connector — Target Schema Spec

Target `parameter_schema` for every Buffer capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Connector spec: [`../docs/buffer.md`](../docs/buffer.md)
- Provider docs: <https://developers.buffer.com>

## Design decisions (settled)

1. **`channel_id` resolver-binds to `buffer.list_channels`.** Per-account enum.
   The same property is used in array form for `create_post.channel_ids`.
2. **`organization_id` resolver-binds to `buffer.list_organizations`.** Per-account enum.
3. **`post_id` is a runtime input, not resolver-bound.** A single agent-side
   "post" maps to N Buffer posts (one per channel), so resolving from
   `list_posts` would produce per-channel ambiguity. Agents pass the ID
   returned by `create_post` or `list_posts` directly.
4. **Real Buffer OAuth scopes.** Every capability declares the Buffer scope
   it needs (`account:read`, `posts:read`, `posts:write`, `ideas:read`,
   `ideas:write`, `snippets:read`, `snippets:write`, `account:write`), and
   each scope has one `scope_options` entry. An `offline_access` entry,
   on by default, lists every capability so the grant gets a refresh token.
5. **Irreversible operations are flagged `destructive`.** Anything that
   creates, edits, moves, sends or deletes is marked, so the platform can
   ask for confirmation. There is no `confirm` parameter.
6. **`update_post` requires at least one editable field.** A no-op edit
   is refused by Buffer; the adapter raises `BAD_REQUEST` upfront.
7. **Per-network text overrides stay flat on `create_post`.** `facebook_text`,
   `linkedin_text`, `instagram_text`, `tiktok_text` are siblings of the base
   `text`. No nested map — the agent reasons about one shape per network.
8. **`media[*]` is a flat array.** Reels vs Stories disambiguation is left to
   Buffer (it infers from MIME type today). Documented as an open question.
9. **`status` on `list_posts` defaults to `scheduled`.** That's the surface
   agents care about most; `sent` is reachable via `list_post_analytics`.
10. **No credential fields are selected.** `buffer.get_account` selects
    account, organization and limit fields only. `connectedApps` (which
    carries OAuth client IDs) is never requested.
11. **Capabilities with no Buffer operation stay declared.** `approve_post`
    and `update_posting_schedule` are referenced by grants, so they keep
    their schemas but return `BAD_REQUEST` without calling Buffer.

## Shared property builders

```python
def _channel_id_prop():
    return {
        "type": "string",
        "description": "Buffer channel ID (one social account on one network).",
        "x-enum-from": "buffer.list_channels",
        "x-enum-value-path": "$.channels[*].id",
        "x-enum-label-path": "$.channels[*].name",
    }


def _channel_ids_array_prop():
    return {
        "type": "array",
        "minItems": 1,
        "items": {"type": "string"},
        "description": "One or more channel IDs to fan out to.",
        "x-enum-from": "buffer.list_channels",
        "x-enum-value-path": "$.channels[*].id",
        "x-enum-label-path": "$.channels[*].name",
    }


def _organization_id_prop(required: bool = False):
    return {
        "type": "string",
        "description": "Buffer organization (workspace) ID.",
        "x-enum-from": "buffer.list_organizations",
        "x-enum-value-path": "$.organizations[*].id",
        "x-enum-label-path": "$.organizations[*].name",
    }
```

## Per-capability target schemas

See `capabilities.py` for the canonical, exhaustive list — this document
covers only the cases where the schema deviates from a straight read of
the spec or applies a convention.

### `create_post.media` and `create_post.twitter_thread[*].media`

Same media-item schema everywhere:

```python
{
    "type": "object",
    "properties": {
        "url": {"type": "string", "format": "uri"},
        "type": {"type": "string", "enum": ["image", "video"]},
        "alt_text": {"type": "string"},
        "thumbnail_url": {"type": "string", "format": "uri"},
    },
    "required": ["url"],
}
```

Each item becomes a Buffer `AssetInput`. `type` defaults to `video` for
`.mp4`, `.mov`, `.m4v`, `.webm` and `.avi` URLs and to `image` otherwise.
`thumbnail_url` is kept for compatibility but ignored: Buffer rejects
custom video thumbnails.

### `update_posting_schedule.schedules[*]`

```python
{
    "type": "object",
    "properties": {
        "days": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
            },
        },
        "times": {
            "type": "array",
            "items": {"type": "string", "description": "HH:mm in channel timezone"},
        },
    },
    "required": ["days", "times"],
}
```

Buffer's API has no mutation for posting schedules, so this capability
always returns `BAD_REQUEST`. `get_posting_schedule` reads
`channel.postingSchedule` and returns one `{days: [day], times, paused}`
entry per weekday.

## GraphQL capabilities

Shared builders in `capabilities.py`:

- `_required_org_prop()` binds `organization_id` to `buffer.list_organizations`.
- `_tag_id_prop()` / `_tag_ids_prop()` bind to `buffer.list_tags` (`$.tags[*].id`).
- `_snippet_id_prop()` binds to `buffer.list_snippets` (`$.snippets[*].id`).
- `_content_item_id_prop()` binds to `buffer.list_content_items` (`$.content_items[*].id`).
- `_template_id_prop()` binds to `buffer.list_post_templates` (`$.templates[*].id`).
- `_POST_VARIANT_SCHEMA` is one channel post inside a content item. It maps to
  Buffer's `CreatePostInput` (`channel_id` to `channelId`, `due_at` to `dueAt`, and so on).
- `_ASSET_SCHEMA` is `{type, url, alt_text, title, thumbnail_url}` and maps to
  Buffer's `AssetInput` (`image`, `video` or `document`).

Paginated lists take `limit` (1 to 100, default 25) and `cursor`, and return
`cursor` only when `pageInfo.hasNextPage` is true.

Instagram audio capabilities take `channel_id` (an Instagram channel
connected with Facebook Login) and, where Buffer needs it, `audio_type`
(`music` or `originalSound`) and `query`.

## Notes

- **One API.** Buffer's public API is the GraphQL endpoint
  `https://api.buffer.com`. The legacy REST v1 at `api.bufferapp.com` is
  deprecated and closed to new apps.
- **Access tokens last one hour.** The adapter sends the access token it is
  given and never refreshes. Buffer refresh tokens are single use, so only
  the platform refreshes, and it stores the rotated token.
- **Fan-out.** `create_post` to N channels sends N `createPost` mutations
  and returns `{"posts": [...]}` with one entry per channel. A failure after
  the first channel names the posts already created.
- **Disconnected channels.** Posting to an `isDisconnected: true` channel
  returns a typed mutation error inside the 200, which becomes
  `BAD_REQUEST` with Buffer's message.
- **Rate limits** map to `RATE_LIMITED` (retryable) from both HTTP 429 and
  GraphQL `RATE_LIMIT_EXCEEDED`.
- **No webhooks** in the public API. Polling only.
- **Metrics** need Buffer's `insightsRead` permission, which OAuth app
  clients cannot request. `list_post_analytics` returns posts with
  `metrics: null` in that case; `aggregatedPostMetrics` is not exposed.
