# YouTube Connector — Target Schema Spec

Target `parameter_schema` for every YouTube Data API v3 capability, applying
the conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/youtube.md`](../docs/agent-permissioning/youtube.md)
- Provider docs: <https://developers.google.com/youtube/v3/docs>

## Design decisions (settled)

1. **Two auth modes.** OAuth 2.0 bearer (`credentials.access_token`) OR
   API key (`credentials.api_key`, passed as `?key=`). OAuth takes precedence
   when both present. Capabilities that need `mine=true` reject API-key
   credentials at runtime.
2. **`channel_id`, `video_id` are runtime opaque.** No resolver bindings —
   typically come from a prior `search` or `list_channels` call, or operator
   paste. There is no per-account channel/video allowlist source for general
   YouTube (an operator may want to read any channel).
3. **`playlist_id` resolver-binds to `youtube.list_playlists`.** Useful for
   operator-pinned playlist contexts; still accepts runtime IDs.
4. **`part` is array-of-strings, free-form.** Validating the enum per-resource
   would create a per-capability fan-out; documented as quota-cost-sensitive.
5. **`max_results` clamped 1-50** (YouTube cap).
6. **`page_token` opaque string.** YouTube's `nextPageToken` / `prevPageToken`.
7. **Five scope buckets.** Two `youtube.readonly` read buckets (public, and
   OAuth-only own resources), plus three off-by-default write buckets:
   manage account (`youtube`), comments and captions (`youtube.force-ssl`)
   and live streaming (`youtube`). See `docs/youtube.md`.
8. **`search.q` is unbounded free-text.** Documented as a broad read surface;
   flagged in permissioning doc for policy-layer rate limit.
9. **`search.list` cost (100 units) is documented per-capability.** All other
   reads are 1 unit. Composite `list_my_uploads` ~= 2 units.

## Shared property builders

```python
def _channel_id_prop():
    return {"type": "string", "description": "YouTube channel ID (runtime opaque)"}


def _video_id_prop():
    return {"type": "string", "description": "YouTube video ID (runtime opaque)"}


def _playlist_id_prop():
    return {
        "type": "string",
        "description": "YouTube playlist ID",
        "x-enum-from": "youtube.list_playlists",
        "x-enum-value-path": "$.playlists[*].id",
        "x-enum-label-path": "$.playlists[*].snippet.title",
    }
```

## Per-capability target schemas

### `youtube.search`

```python
{
    "type": "object",
    "properties": {
        "q": {"type": "string", "description": "Free-text query (broad surface)"},
        "part": {"type": "array", "items": {"type": "string"}},
        "type": {
            "type": "array",
            "items": {"type": "string", "enum": ["video", "channel", "playlist"]},
        },
        "channel_id": _channel_id_prop(),
        "order": {
            "type": "string",
            "enum": ["date", "rating", "relevance", "title", "videoCount", "viewCount"],
        },
        "region_code": {"type": "string"},
        "relevance_language": {"type": "string"},
        "safe_search": {"type": "string", "enum": ["none", "moderate", "strict"]},
        "published_after": {"type": "string", "format": "date-time"},
        "published_before": {"type": "string", "format": "date-time"},
        "video_duration": {
            "type": "string",
            "enum": ["any", "short", "medium", "long"],
        },
        "video_definition": {"type": "string", "enum": ["any", "high", "standard"]},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

Cost: **100 quota units** per call. Most expensive endpoint.

---

### `youtube.list_videos`

```python
{
    "type": "object",
    "properties": {
        "video_ids": {"type": "array", "items": _video_id_prop()},
        "chart": {"type": "string", "enum": ["mostPopular"]},
        "region_code": {"type": "string"},
        "video_category_id": {"type": "string"},
        "part": {"type": "array", "items": {"type": "string"}},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

Adapter requires `video_ids` OR `chart` at runtime (schema-level OR awkward).

---

### `youtube.get_video`

```python
{
    "type": "object",
    "properties": {
        "video_id": _video_id_prop(),
        "part": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["video_id"],
}
```

---

### `youtube.list_channels`

```python
{
    "type": "object",
    "properties": {
        "channel_ids": {"type": "array", "items": _channel_id_prop()},
        "for_handle": {"type": "string"},
        "for_username": {"type": "string"},
        "mine": {"type": "boolean"},
        "part": {"type": "array", "items": {"type": "string"}},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

Adapter requires exactly one of `mine`, `channel_ids`, `for_handle`,
`for_username`. `mine=true` requires OAuth.

---

### `youtube.get_my_channel`

```python
{
    "type": "object",
    "properties": {
        "part": {"type": "array", "items": {"type": "string"}},
    },
}
```

OAuth-only.

---

### `youtube.list_playlists`

```python
{
    "type": "object",
    "properties": {
        "channel_id": _channel_id_prop(),
        "playlist_ids": {"type": "array", "items": {"type": "string"}},
        "mine": {"type": "boolean"},
        "part": {"type": "array", "items": {"type": "string"}},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

Source for `playlist_id` binding.

---

### `youtube.list_playlist_items`

```python
{
    "type": "object",
    "properties": {
        "playlist_id": _playlist_id_prop(),
        "video_id": _video_id_prop(),
        "part": {"type": "array", "items": {"type": "string"}},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
        "page_token": {"type": "string"},
    },
    "required": ["playlist_id"],
}
```

---

### `youtube.list_subscriptions`

```python
{
    "type": "object",
    "properties": {
        "channel_id": _channel_id_prop(),
        "mine": {"type": "boolean"},
        "order": {"type": "string", "enum": ["alphabetical", "relevance", "unread"]},
        "part": {"type": "array", "items": {"type": "string"}},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

Adapter requires `mine` OR `channel_id`. `mine=true` requires OAuth.

---

### `youtube.list_comment_threads`

```python
{
    "type": "object",
    "properties": {
        "video_id": _video_id_prop(),
        "order": {"type": "string", "enum": ["time", "relevance"]},
        "search_terms": {"type": "string"},
        "text_format": {"type": "string", "enum": ["html", "plainText"]},
        "part": {"type": "array", "items": {"type": "string"}},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
        "page_token": {"type": "string"},
    },
    "required": ["video_id"],
}
```

---

### `youtube.list_my_uploads`

```python
{
    "type": "object",
    "properties": {
        "part": {"type": "array", "items": {"type": "string"}},
        "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
        "page_token": {"type": "string"},
    },
}
```

OAuth-only. Composite call: step 1 GET `/channels?mine=true&part=contentDetails`
to retrieve `contentDetails.relatedPlaylists.uploads`; step 2 GET
`/playlistItems?playlistId=<uploads>`.

## Validation checklist

- [ ] No `$param:` references to runtime-only fields.
- [ ] No runtime-only `video_id` / `channel_id` carries `x-enum-from`.
- [ ] `published_after`, `published_before` carry `format: date-time`.
- [ ] `max_results` always 1-50.
- [ ] `playlist_id` binding is the only resolver binding.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **Binary media uploads** (video, thumbnail, banner, watermark, playlist
   image) are not exposed; binary payloads do not fit the JSON contract. Write
   capabilities without media are listed in `docs/youtube.md`.
2. **Live chat streaming** (`liveChat.messages.stream`) is a server-streamed
   RPC and is not exposed; `list_live_chat_messages` polls instead.
3. **`channels.list` per-handle resolver** — could bind `channel_id` to a
   per-operator allowlist if/when operators want a fixed roster of channels.
4. **Quota tracking** — adapter does not track per-request quota cost; that's
   a policy-layer concern. Documented in adapter docstrings.
