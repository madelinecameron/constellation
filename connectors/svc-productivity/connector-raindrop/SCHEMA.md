# Raindrop.io Connector — Target Schema Spec

Target `parameter_schema` for every Raindrop capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Capability spec: [`../docs/raindrop.md`](../docs/raindrop.md)
- Response scrubbing: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Platform changes: [`clawband/specs/connectors/_platform-changes.md`](../../clawband/specs/connectors/_platform-changes.md)
- Provider docs: <https://developer.raindrop.io/>

## Design decisions (settled)

1. **OAuth 2.0 with auto-refresh.** Auth flow `FlowGenericOAuth2`.
   `AuthorizeURL=https://raindrop.io/oauth/authorize`,
   `TokenURL=https://raindrop.io/oauth/access_token`. Adapter uses
   `OAuth2Client(token_endpoint=TOKEN_URL, client_id=$RAINDROP_CLIENT_ID,
   client_secret=$RAINDROP_CLIENT_SECRET)` so the SDK refreshes on expiry.
   Access TTL is 14 days; refresh tokens **rotate** on each refresh — the SDK
   surfaces the new value via the standard `on_refresh` hook (platform-side
   persistence path).
2. **No fine-grained scopes.** Raindrop's OAuth is all-or-nothing. A single
   virtual `raindrop:full` ScopeOption is declared on `raindrop.get_user` so
   the platform's scope renderer has something to show. Per-capability
   allowlist is the operator-side permission lever.
3. **`collection_id` resolver-binds to `raindrop.list_collections`.** Top-of-
   tree pinning hinge. `x-enum-extra-values` adds the special IDs Raindrop
   recognizes (`0`/-1/-99 on list endpoints; -1/-99 on bulk update and bulk
   delete, which Raindrop says do not accept `0`; `-1` only on creation
   targets) so operators can pin "Unsorted" without inventing a fake item.
4. **`raindrop_id` is runtime.** No resolver — comes from
   `list_raindrops` / `search` / `create_raindrop` etc.
5. **Destructive ops carry `confirm`** per the platform convention.
   Capabilities: `delete_collection`, `delete_raindrop`, `delete_tag`.
   The adapter enforces `params.get("confirm") is not True` — JSON Schema's
   `enum:[true,false]` is satisfied by `false`, so the strict identity check
   in the adapter is the actual reject path.
   - `update_raindrops_bulk` is marked destructive: `tags: []` or
     `media: []` clears that field on every matched bookmark.
6. **Raindrop API envelope.** Every response is `{result: bool, ...}`.
   `_unwrap()` raises `BAD_REQUEST` with the upstream `errorMessage` when
   `result: false`. All capabilities funnel through it.
7. **`pleaseParse` normalization.** Spec models this as a boolean; Raindrop's
   actual API expects an empty object `{}` to mean "yes, parse". Adapter
   accepts either `pleaseParse` or `please_parse` from the agent and converts
   truthy to `{}`.
8. **`parent_id` / `collection_id` -> `{"$id": N}`.** Raindrop's body shape
   uses the legacy DBRef-ish `$id` wrapper everywhere a collection ref
   appears. Adapter wraps; the schema exposes the integer to the agent.
9. **`update_raindrops_bulk.target_collection_id`** is renamed from spec's
   nested `collection.$id` to keep the parameter surface flat for the agent.
10. **`delete_collection.permanent` is surfaced but advisory.** Raindrop's
    HTTP `DELETE /collection/{id}` moves to Trash regardless; there is no
    documented "permanent" flag on this endpoint. The adapter passes the
    intent back in the response (`permanent_requested`) but does not invent
    a follow-up call. Callers who want the items gone for good run
    `raindrop.empty_trash` afterwards.
11. **Auth credentials shape:** `{"access_token": "<t>", "refresh_token":
    "<r>", "expires_at": <epoch>}` (or `expires_in`). Built via
    `from_credentials(creds)`.

## Scrubbing surface

| Capability | Field | Why |
|---|---|---|
| `raindrop.get_user` | `apiKey`, `api_key`, `token`, `password` | Defensive. Raindrop user payloads on some legacy accounts have surfaced an `apiKey`-style field; dropping it ensures an agent holding only `get_user` cannot read out a long-lived credential and call the provider outside the gateway. |
| `raindrop.update_user` | `apiKey`, `api_key`, `token`, `password` | Same user object as `get_user`; the same fields are dropped from the PUT response. |

Other endpoints do not echo credential material. The OAuth `access_token` is
not echoed in any documented Raindrop response. List/get endpoints return
bookmarks/collections/tags only.

## SSRF

Not applicable. Raindrop is a centrally hosted SaaS; no user-supplied URLs
are routed through the connector's HTTP client. `link`/`cover` URLs on
create_raindrop are stored by Raindrop, not fetched by the adapter.
`parse_url`, `suggest_for_link` and `check_urls_exist` send URLs to Raindrop,
which fetches them on its side. `get_raindrop_cache` requests with
`allow_redirects=False` and returns the `Location` header; the adapter never
follows it.

## Path segments

Integer IDs (`collection_id`, `raindrop_id`, `user_id`) go through `_int()`,
which raises `BAD_REQUEST` on a non-integer. Free-text segments
(`get_public_user.name`, `search_collection_covers.text`) are percent-encoded,
and values made only of dots are rejected: `quote()` leaves `.` and `..` as
they are, and the HTTP client would resolve them to a parent path such as
`/user/` (the caller's private profile). Other segments are checked against an enum
(`disconnect_social_account.provider`, export/backup `format`), or matched to
`^[A-Za-z0-9]{1,64}$` (`download_backup.backup_id`).

## Webhook lifecycle

Not applicable. Raindrop has no webhook surface; polling only.

## Per-capability target schemas

### `raindrop.get_user`

```python
{"type": "object", "properties": {}}
```

Returns `{user}` with `apiKey`, `api_key`, `token` and `password` dropped.

### `raindrop.list_collections`

```python
{
    "type": "object",
    "properties": {
        "include_nested": {"type": "boolean", "default": True},
    },
}
```

Source for the `collection_id` enum binding everywhere else. The adapter
merges `/collections` (root) and `/collections/childrens` (nested) into one
`items[]`.

### `raindrop.get_collection` / `raindrop.update_collection`

```python
{
    "type": "object",
    "properties": {
        "collection_id": _collection_id_prop(extras=[]),
        ...
    },
    "required": ["collection_id"],
}
```

`extras=[]` strips the special-ID entries (0/-1/-99) — those aren't valid
get/update targets.

### `raindrop.create_collection`

`title` required; optional `parent_id`, `view`, `public`, `cover`, `sort`.

### `raindrop.delete_collection` (destructive)

```python
{
    "type": "object",
    "properties": {
        "collection_id": _collection_id_prop(extras=[]),
        "permanent": {"type": "boolean", "default": False},
        "confirm": _CONFIRM_PROP,
    },
    "required": ["collection_id", "confirm"],
}
```

### `raindrop.list_raindrops`

Special IDs are valid here, so `_collection_id_prop(with_default=True)` keeps
the 0/-1/-99 extras. Pagination is `page` (0-indexed) + `perpage` (max 50).

### `raindrop.get_raindrop`

```python
{
    "type": "object",
    "properties": {"raindrop_id": {"type": "integer"}},
    "required": ["raindrop_id"],
}
```

### `raindrop.create_raindrop`

`link` required. `collection_id` allows `-1` (Unsorted) as an extra value.
`pleaseParse` normalized to `{}` upstream when truthy.

### `raindrop.create_raindrops_bulk`

`items` array, max 100. Items use Raindrop's native `collection: {$id: N}`
shape to match the bulk endpoint.

### `raindrop.update_raindrop`

Any combination of `title`/`link`/`excerpt`/`note`/`tags`/`collection_id`/
`important`/`cover`. Adapter requires at least one mutation.

### `raindrop.update_raindrops_bulk` (destructive)

```python
{
    "type": "object",
    "properties": {
        "collection_id": _described_collection_id(..., extras=_BULK_COLLECTION_EXTRAS),
        "ids": {"type": "array", "items": {"type": "integer"}},
        "search": {"type": "string"},
        "important": {"type": "boolean"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "media": {"type": "array"},
        "cover": {"type": "string", "format": "uri"},
        "target_collection_id": _collection_id_prop(extras=[{"value": -1, ...}]),
        "nested": {"type": "boolean"},
    },
    "required": ["collection_id"],
}
```

### `raindrop.delete_raindrop` (destructive)

```python
{
    "type": "object",
    "properties": {
        "raindrop_id": {"type": "integer"},
        "confirm": _CONFIRM_PROP,
    },
    "required": ["raindrop_id", "confirm"],
}
```

### `raindrop.search`

Adapter-side sugar: composes free-text + `#tag` + `domain:` + `type:` +
`important:true` into a single Raindrop search string and forwards to
`list_raindrops(collection_id=0)`. Sort enum adds `score`.

### `raindrop.list_tags` / `raindrop.rename_tag` / `raindrop.delete_tag`

Tag id == tag name (string). `rename_tag` PUTs `{replace: new, tags: [old]}`.
`delete_tag` is destructive — requires confirm.

### `raindrop.list_highlights`

Pro-tier; Raindrop returns 402 for non-Pro accounts which HTTPClient maps to
BAD_REQUEST. Surfaced as-is per spec recommendation.

### Collection management, sharing, import, export, backups

Full endpoint and parameter list lives in `../docs/raindrop.md`. Schema
rules applied to these capabilities:

- Collection ID params reuse `_collection_id_prop` (with a per-field
  `description`). Special IDs appear only where Raindrop accepts them
  (`export_raindrops`, `get_filters`). Bulk update and bulk delete offer
  only -1 and -99, and the adapter rejects `0` with `BAD_REQUEST`.
- `export_raindrops.sort` uses only the documented values (`-created`,
  `created`, `-sort`, `title`, `-title`, `domain`, `-domain`).
  `list_raindrops` and `search` gain `-sort` and keep their existing
  `last_update` values.
- `reminder_date` is sent as `reminder: {date}`. The API reference names the
  field `reminder.data`, but Raindrop's own web app
  (`raindropio/app`, `src/data/helpers/bookmarks/index.js`) sends
  `reminder.date`, so the reference is treated as a typo.
- Highlights: `delete_highlight` sends `{_id, text: ""}`. `update_highlight`
  sends `{_id, note?, color?}` and omits `text`. The reference lists
  `text: "should be empty string"` under update too, but that block is a copy
  of the remove block (its `_id` says "you want to remove"), and sending an
  empty `text` on update would match the remove shape.
- `update_collaborator.user_id` / `remove_collaborator.user_id` bind to
  `list_collaborators` with `x-enum-depends-on: ["collection_id"]`.
- `update_highlight.highlight_id` / `delete_highlight.highlight_id` bind to
  `list_raindrop_highlights` with `x-enum-depends-on: ["raindrop_id"]`.
- `download_backup.backup_id` binds to `list_backups`; `merge_tags.tags`
  items bind to `list_tags`.
- `delete_raindrops_bulk` requires `ids` or `search`. Raindrop would
  otherwise delete everything in the collection.
- `export_raindrops` and `download_backup` return the CSV/HTML body as the
  `content` string. ZIP export is not exposed.
- Effects live in `annotations.py`. Creates, updates, invites, highlight
  writes and `create_backup` are `write`. Deletes, merges, `empty_trash`,
  `sort_collections`, `update_raindrops_bulk` and `update_user` (it can
  change the account email and replace sidebar groups) are `destructive`.
  There are no scope roles: collection IDs are integers.

## Open questions deferred

- Custom `type` values beyond the documented enum (spec defers).
- Non-Pro `list_highlights` UX (spec recommends surface as-is — done).
