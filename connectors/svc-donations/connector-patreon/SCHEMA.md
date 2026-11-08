# Patreon Connector — Target Schema Spec

Target `parameter_schema` for every Patreon capability, applying the conventions
in `clawband/docs/capability-schema-conventions.md` and the provider spec at
`../docs/patreon.md`.

## References

- Provider spec: `../docs/patreon.md`
- Build guide: `specs/connector-microservice-build-guide.md`
- Response scrubbing: `clawband/specs/connector-response-scrubbing.md`
- Provider docs: <https://docs.patreon.com/>

## Design decisions (settled)

1. **`campaign_id` resolver-binds to `patreon.list_my_campaigns`.** Most
   creators own a single campaign, but the binding still makes the value
   discoverable without the agent typing arbitrary IDs.
2. **`member_id` and `post_id` are runtime.** No resolver binding; they come
   from listing capabilities at the same scope. `webhook_id` resolver-binds to
   `patreon.list_webhooks`.
3. **API v2 only.** Base URL is `https://www.patreon.com/api/oauth2/v2`. The
   v1 surface is deprecated and intentionally not exposed.
4. **Sparse fieldsets are always sent.** Patreon ignores `include=` without a
   matching `fields[<type>]=`. The adapter centralizes per-type field lists
   as module constants and always sends them.
5. **`included` is folded into nested fields.** The adapter never returns the
   raw JSON:API shape. Members get `currently_entitled_tier_titles`; campaigns
   get `tiers[]` / `goals[]`; posts get `tier_ids[]`. Reviewer-grep target:
   `_index_included`.
6. **Cursor pagination is opaque.** `cursor` is whatever Patreon returned in
   `meta.pagination.cursors.next`; the adapter does not parse it.
7. **`patreon.delete_webhook` requires `confirm: true`.** Destructive op
   convention per build guide section 4a.
8. **`patreon.list_webhooks` scrubs the per-webhook `secret`.** Listing must
   not let an agent recover an HMAC key it didn't mint. `create_webhook`
   returns the secret to the immediate caller exactly once — see
   `connector-response-scrubbing.md`.
9. **OAuth scopes are space-delimited.** Patreon's `[email]` and
   `[creator]`-suffixed scopes are surfaced as separate `scope_option` rows
   so a user granting "members" can opt out of email access.
10. **Refresh tokens rotate on every refresh.** `OAuth2Client` returns the
    new refresh token via its on-refresh hook; the gRPC shell persists it.

## Per-capability target schemas

### `patreon.get_identity`

```python
{
    "type": "object",
    "properties": {
        "include_memberships": {"type": "boolean", "default": True},
    },
}
```

### `patreon.list_my_pledges`

```python
{"type": "object", "properties": {}}
```

### `patreon.list_my_campaigns`

```python
{"type": "object", "properties": {}}
```

Source for the `campaign_id` binding everywhere else.

### `patreon.get_campaign` / `list_tiers` / `list_goals`

```python
{
    "type": "object",
    "properties": {"campaign_id": _campaign_id_prop()},
    "required": ["campaign_id"],
}
```

### `patreon.list_benefits`

```python
{
    "type": "object",
    "properties": {"campaign_id": _campaign_id_prop()},
    "required": ["campaign_id"],
}
```

### `patreon.list_members`

```python
{
    "type": "object",
    "properties": {
        "campaign_id": _campaign_id_prop(),
        "patron_status": {
            "type": "string",
            "enum": ["active_patron", "declined_patron", "former_patron"],
        },
        "page_size": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
        "cursor": {"type": "string"},
        "include_pledge_history": {"type": "boolean", "default": False},
    },
    "required": ["campaign_id"],
}
```

With `include_pledge_history`, `page_size` is clamped to 500.

### `patreon.get_member`

```python
{
    "type": "object",
    "properties": {"member_id": {"type": "string"}},
    "required": ["member_id"],
}
```

### `patreon.list_posts`

```python
{
    "type": "object",
    "properties": {
        "campaign_id": _campaign_id_prop(),
        "page_size": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
        "cursor": {"type": "string"},
    },
    "required": ["campaign_id"],
}
```

### `patreon.get_post`

```python
{
    "type": "object",
    "properties": {"post_id": {"type": "string"}},
    "required": ["post_id"],
}
```

### `patreon.list_live_access_rules`

```python
{
    "type": "object",
    "properties": {"campaign_id": _campaign_id_prop()},
    "required": ["campaign_id"],
}
```

### `patreon.create_live`

```python
{
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "state": {
            "type": "string",
            "enum": ["pre_live", "live"],
            "default": "pre_live",
        },
        "scheduled_for": {"type": "string", "format": "date-time"},
        "live_access_rule_ids": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
        },
    },
    "required": ["title", "live_access_rule_ids"],
}
```

Destructive. `scheduled_for` is enforced by the adapter when `state` is
`pre_live`. Access rule IDs are runtime (the list needs a `campaign_id` that
`create_live` does not take). Returns the stream key once.

### `patreon.get_live`

```python
{
    "type": "object",
    "properties": {"live_id": {"type": "string"}},
    "required": ["live_id"],
}
```

`live_id` is runtime; Patreon has no lives listing. `stream_key` is masked.

### `patreon.update_live_state`

```python
{
    "type": "object",
    "properties": {
        "live_id": {"type": "string"},
        "state": {"type": "string", "enum": ["live", "live_ended"]},
    },
    "required": ["live_id", "state"],
}
```

Destructive. `stream_key` is dropped from the response.

### `patreon.list_webhooks`

```python
{"type": "object", "properties": {}}
```

### `patreon.create_webhook`

```python
{
    "type": "object",
    "properties": {
        "campaign_id": _campaign_id_prop(),
        "uri": {"type": "string", "format": "uri"},
        "triggers": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": [
                    "members:create",
                    "members:update",
                    "members:delete",
                    "members:pledge:create",
                    "members:pledge:update",
                    "members:pledge:delete",
                    "posts:publish",
                    "posts:update",
                    "posts:delete",
                ],
            },
            "minItems": 1,
        },
    },
    "required": ["campaign_id", "uri", "triggers"],
}
```

### `patreon.update_webhook`

```python
{
    "type": "object",
    "properties": {
        "webhook_id": _webhook_id_prop(),
        "triggers": {
            "type": "array",
            "items": {"type": "string", "enum": _WEBHOOK_TRIGGERS},
            "minItems": 1,
        },
        "uri": {"type": "string", "format": "uri"},
        "paused": {"type": "boolean"},
    },
    "required": ["webhook_id"],
}
```

Destructive. Sends only the attributes provided; the response drops the
webhook `secret` like `list_webhooks` does.

### `patreon.delete_webhook`

```python
{
    "type": "object",
    "properties": {
        "webhook_id": {"type": "string"},
        "confirm": {"type": "boolean", "enum": [True, False]},
    },
    "required": ["webhook_id", "confirm"],
}
```

## Validation checklist

- [x] No `$param:` references to runtime-only fields.
- [x] `campaign_id` resolver-binds to `patreon.list_my_campaigns`.
- [x] Destructive `delete_webhook` carries the standard `confirm` flag.
- [x] `list_webhooks` scrubs the per-hook signing secret.
- [x] Every `include=` request also sends `fields[<type>]=`.
- [x] `pytest -x` clean (HTTP-mocked, no network).

## Known follow-ups

1. **Post create/update.** v2 has no post mutation API. If Patreon publishes
   one, add `patreon.create_post` / `patreon.update_post` capabilities and
   re-frame the connector tagline as "both sides write".
2. **Pledge history endpoint.** The detailed per-pledge timeline only flows
   through webhook events in v2; `get_member.pledge_history` reflects what
   Patreon happens to return inline. If a dedicated `/pledges` endpoint
   returns, expose it.
3. **Multi-campaign creators.** `list_my_campaigns` already pages; rare in
   practice, no UX work needed today.
