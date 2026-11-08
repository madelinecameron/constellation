# Splitwise Connector — Target Schema Spec

Target `parameter_schema` for every Splitwise capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`../docs/splitwise.md`](../docs/splitwise.md)
- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Response scrubbing: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Provider docs: <https://dev.splitwise.com/>

## Design decisions (settled)

1. **OAuth 2.0, no scopes.** Splitwise's OAuth grants full account access.
   We expose a single virtual scope `splitwise:full` so consent UX still
   surfaces a knob; the gateway's per-capability allow/deny remains the
   real permissioning lever.
2. **No refresh tokens.** Splitwise tokens are long-lived. A 401 from the
   provider surfaces as `INVALID_TOKEN`, which forces re-auth — the
   adapter does **not** attempt refresh.
3. **Currency = USD only (write path).** Per Clawband v1 platform policy.
   `currency_code` on writes is an enum pinned to `["USD"]`; reads pass
   the upstream value through unchanged so existing non-USD groups are
   still browsable.
4. **Cost / share fields are decimal strings.** `"23.45"` not `23.45`.
   Splitwise validates server-side; the adapter additionally pre-checks
   `sum(paid_share) == sum(owed_share) == cost` on `create_expense` so
   the agent gets a fast local error rather than a cryptic 422.
5. **`group_id == 0` is allowed** (Splitwise's "non-group friend
   expense" sentinel). The `group_id` resolver prop sets
   `x-enum-extra-values: [{value: 0, label: "No group (friends only)"}]`
   so the UI surfaces it.
6. **`group_id`, `friend_id`, `category_id` are resolver-bound.**
   - `group_id` → `splitwise.list_groups`
   - `friend_id` → `splitwise.list_friends`
   - `category_id` → `splitwise.list_categories`
7. **`list_categories` flattens nested categories.** Splitwise returns
   `[{id, name, subcategories:[{id, name}, ...]}, ...]`. The adapter
   flattens to `[{id, name: "Parent / Child", parent_id}, ...]` so the
   resolver enum is a flat picker with no recursion.
8. **Writes and deletes are `destructive: True`.** There is no `confirm`
   parameter; approval of destructive calls happens at the grant layer.
9. **`splitwise.record_payment` is a wrapper.** Splitwise has no
   dedicated payment endpoint — the convention is `create_expense` with
   `payment: true` and a two-user split where one party paid the full
   cost and the other owes the full cost. We expose `record_payment` as
   first-class so the agent doesn't have to construct that body.
10. **Update is partial.** `update_expense` omits the `cost`/`description`
    `required` constraint that `create_expense` carries, and the adapter
    only forwards fields actually present in `params`.
11. **No response scrubbing needed.** Splitwise never echoes the bearer
    token (or any provider-side credential / webhook secret) in API
    responses. Walked every capability — only IDs, names, balances,
    emails of group members, and URLs are returned. Nothing here would
    let an agent reconstruct credentials. If Splitwise ever introduces a
    `me.api_token` field (Toggl-style), revisit `get_current_user`.
12. **No receipt upload.** Out of scope for v1 — the upstream call
    requires `multipart/form-data` with a file part. Agents pass a URL
    via `details` instead.

## Resolver-bound property builders

```python
def _group_id_prop(*, allow_zero=False):
    prop = {
        "type": "integer",
        "x-enum-from": "splitwise.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name",
    }
    if allow_zero:
        prop["x-enum-extra-values"] = [{"value": 0, "label": "No group (friends only)"}]
    return prop


def _friend_id_prop():
    return {
        "type": "integer",
        "x-enum-from": "splitwise.list_friends",
        "x-enum-value-path": "$.friends[*].id",
        "x-enum-label-path": "$.friends[*].first_name",
    }


def _category_id_prop():
    return {
        "type": "integer",
        "x-enum-from": "splitwise.list_categories",
        "x-enum-value-path": "$.categories[*].id",
        "x-enum-label-path": "$.categories[*].name",
    }
```

## Per-capability target schemas

The full set of resolved schemas lives in `capabilities.py`. Highlights:

### `splitwise.create_expense`

Either-or shape: provide `split_equally: true` with a `group_id`, **or**
provide `users[]` with explicit `paid_share` / `owed_share` strings whose
sums each equal `cost`. JSON Schema can't enforce the either-or cleanly,
so the adapter does it at runtime.

### `splitwise.update_expense`

Same field set as `create_expense` but `expense_id` is the only required
key. Any subset is forwarded as a partial update.

### `splitwise.record_payment`

```python
{
    "type": "object",
    "properties": {
        "from_user_id": {"type": "integer"},  # paid
        "to_user_id": {"type": "integer"},  # received
        "cost": {"type": "string"},
        "description": {"type": "string", "default": "Payment"},
        "currency_code": {"type": "string", "enum": ["USD"], "default": "USD"},
        "group_id": _group_id_prop(allow_zero=True),
        "date": {"type": "string", "format": "date-time"},
    },
    "required": ["from_user_id", "to_user_id", "cost"],
}
```

Adapter wraps to `create_expense` with `payment: true`.

### `splitwise.create_friends`

`users[]` of `{email, first_name?, last_name?}`. The adapter flattens it
into Splitwise's `users__{index}__{field}` body keys and rejects any
entry without an email before calling upstream.

### `splitwise.update_user`

`user_id` plus at least one of `first_name`, `last_name`, `email`,
`locale`, `default_currency` (pinned to `["USD"]`). Splitwise's
`password` field is deliberately not exposed or forwarded.

## Auth credentials shape

`{"access_token": "<long-lived bearer>"}`.

Optional standard OAuth2 fields (`expires_in`, `token_type`, etc.) are
accepted but unused — Splitwise tokens do not expire.

## Validation checklist

- [x] All `id` fields that have a list capability carry `x-enum-from`.
- [x] `group_id` carries `x-enum-extra-values` for the `0 = no group` sentinel
      on write capabilities that accept it.
- [x] `currency_code` enum pinned to `["USD"]` everywhere it appears on
      a write capability.
- [x] Every write or delete capability sets `destructive: True`.
- [x] `cost`, `paid_share`, `owed_share` typed as `string` with a clear
      "decimal string" description.
- [x] No `scrub.*` calls — none of the response shapes leak credentials.
- [x] `pytest -x` clean.

## Known follow-ups

1. **Receipt upload** — `multipart/form-data` POST to `/create_expense`
   with a `receipt` file part. Defer until file-blob credentials are a
   first-class concept in the platform.
2. **`splitwise.search_expenses`** — Splitwise has no documented search
   endpoint, but `list_expenses` with date filters covers the common
   case. Revisit if agents start pulling huge windows for grep-style
   workflows.
3. **Webhook surrogate** — Splitwise has no webhooks. Polling
   `get_notifications` is the only option; consider a thin "since cursor"
   helper if the agent ends up doing this often.
4. **Multi-currency policy** — current adapter pins writes to USD. If
   the platform lifts the USD-only constraint, broaden the
   `currency_code` enum to the values returned by `list_currencies`.
