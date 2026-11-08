# Gumroad Connector — Target Schema Spec

Target `parameter_schema` for every Gumroad capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`../docs/gumroad.md`](../docs/gumroad.md)
- Provider docs: <https://app.gumroad.com/api>

## Design decisions (settled)

1. **OAuth tokens are long-lived.** Gumroad returns
   `{access_token, scope, token_type}` — no `expires_in`, no `refresh_token`.
   The adapter does not use `OAuth2Client`; it holds the bearer raw and lets
   a 401 surface as `INVALID_TOKEN` so the backend marks the integration
   "needs reconnect" instead of attempting a refresh that can't succeed.
2. **Writes are flagged, not gated.** Every capability that creates,
   changes, deletes, sends, or moves money carries `destructive: true`,
   including `verify_license` (it adds a use by default). There is no
   `confirm` parameter. Only GET requests are retried: Gumroad has no
   idempotency keys, so a write that fails with a 5xx or timeout returns a
   retryable `UPSTREAM_ERROR` instead of being sent again.
3. **`product_id` resolver-binds to `gumroad.list_products`** —
   `$.products[*].id` as value, `$.products[*].name` as label. Used by every
   product-scoped capability.
4. **`offer_code_id` resolver-binds to `gumroad.list_offer_codes`** with
   `x-enum-depends-on: ["product_id"]` and `x-enum-from-args:
   {"product_id": "$param:product_id"}` — offer codes are per-product, so
   the enum needs the product picked first.
5. **Minor units of the object's currency.** `amount_cents` on a partial
   refund is read in the sale's currency. `amount_off` with
   `offer_type=cents` is read in the product's currency. There are no
   `currency` enums to collapse on the request side.
6. **Variants.** Categories and options are full CRUD.
   `variant_category_id` resolver-binds to `gumroad.list_variants`
   (depends on `product_id`); `variant_id` resolver-binds to
   `gumroad.list_category_variants` (depends on both).
7. **Product mutation.** `update_product` toggles `enable`/`disable`;
   `edit_product` changes fields, including `files[]` and `rich_content[]`
   (both full replacements). Files upload through `presign_file_upload`,
   a caller-side PUT to each presigned part URL, then
   `complete_file_upload`.
8. **Pagination** — `list_sales` returns `next_page_key` and `next_page_url`
   echoed from the upstream payload. Pass `page_key` to fetch the next page;
   stop when `next_page_key` is null.
9. **Webhooks.** Resource subscriptions can be listed, created, deleted,
   and sent a test event. Gumroad gates all of them on `view_sales`.
   `resource_subscription_id` has no resolver because the list endpoint
   needs a `resource_name` the resolver cannot vary.

## Shared property builders

```python
def _product_id_prop():
    return {
        "type": "string",
        "description": "Gumroad product ID",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name",
    }


def _offer_code_id_prop():
    return {
        "type": "string",
        "description": "Gumroad offer code ID (scoped to a product)",
        "x-enum-from": "gumroad.list_offer_codes",
        "x-enum-from-args": {"product_id": "$param:product_id"},
        "x-enum-value-path": "$.offer_codes[*].id",
        "x-enum-label-path": "$.offer_codes[*].name",
        "x-enum-depends-on": ["product_id"],
    }
```

## Per-capability target schemas

### `gumroad.get_me`

No parameters. Routes to `GET /v2/user`.

### Storefront profile and media

`get_profile_custom_html`: no parameters. `update_profile_custom_html`:
`custom_html` (string or null; null/empty clears). Destructive.
`preview_profile_custom_html`: `custom_html` (dry run). `list_media`: no
parameters. `upload_media`: `url`, optional `name`. `delete_media`:
`media_id` (resolver: `list_media`). Upload/delete are destructive.

### `gumroad.list_products`

Optional: `page_key`. Source for `product_id` resolver. Returns `next_page_key` / `next_page_url`.

### `gumroad.list_categories`

No parameters. Category `path` values feed `category` on create/edit.

### `gumroad.create_product`

Required: `name`, `price` (minor units). Optional scalar fields (see
`docs/gumroad.md`), `native_type`, `subscription_duration`, `draft`,
`rich_content[]`, `files[]` (`url` from `complete_file_upload`).
Destructive.

### `gumroad.edit_product`

Required: `product_id` plus at least one field. Partial update. Destructive.
`files[]` replaces the file list; returns `file_id_mappings`.

### `gumroad.presign_file_upload` / `gumroad.complete_file_upload` / `gumroad.abort_file_upload`

Presign: `filename`, `file_size`; returns `upload_id`, `key`, `file_url`,
`parts[{part_number, presigned_url}]`. Complete: `upload_id`, `key`,
`parts[{part_number, etag}]`; returns `file_url`. Abort: `upload_id`, `key`;
returns `status`. All destructive, all `edit_products`.

### `gumroad.set_product_thumbnail` / `gumroad.delete_product_thumbnail` / `gumroad.add_product_cover` / `gumroad.delete_product_cover`

Required: `product_id`; `url` on set/add; `cover_id` on cover delete.
Destructive. Images are fetched by Gumroad from a public URL.

### `gumroad.list_product_reviews`

Required: `product_id`. Optional: `page_key`.

### `gumroad.get_refund_policy` / `gumroad.update_refund_policy`

Update requires `refund_period` (`none`, `7`, `14`, `30`, `183`); optional
`fine_print`. Update is destructive.

### `gumroad.get_product`

Required: `product_id` (resolver-bound).

### `gumroad.update_product`

Required: `product_id`, `action` (`enable` | `disable`, default `enable`).
Adapter rejects other action values with `BAD_REQUEST`. Use
`edit_product` to change fields.

### `gumroad.delete_product`

Required: `product_id`. Destructive.

### `gumroad.list_sales`

Optional: `after` / `before` (YYYY-MM-DD), `product_id` (resolver-bound),
`email`, `order_id`, `name`, `license_key`, `page_key`. Returns `next_page_key` / `next_page_url`.

### `gumroad.get_sale`

Required: `sale_id`.

### `gumroad.mark_sale_as_shipped`

Required: `sale_id`. Optional: `tracking_url`.

### `gumroad.refund_sale`

Required: `sale_id`. Optional: `amount_cents` (minor units of the sale
currency for a partial refund; omit for a full refund). Destructive.

### `gumroad.revoke_sale_access` / `gumroad.restore_sale_access` / `gumroad.resend_sale_receipt`

Required: `sale_id`. All three need the `edit_sales` scope and are marked
destructive (access change or outbound email).

### `gumroad.list_variants`

Required: `product_id` (resolver-bound). Source for `variant_category_id`.

### Variant categories and variants

`create_variant_category` / `update_variant_category`: `product_id`, `title`
(plus `variant_category_id` on update). `get_` / `delete_variant_category`:
`product_id`, `variant_category_id`. `list_category_variants`: same pair.
`create_variant`: pair plus `name`; optional `description`,
`price_difference_cents`, `max_purchase_count`. `get_` / `update_` /
`delete_variant`: pair plus `variant_id`; `update_variant` also takes
`rich_content[]`. Writes are destructive.

### `gumroad.create_offer_code`

Required: `product_id`, `name`, `amount_off`. Optional: `offer_type`
(`cents` | `percent`; the connector defaults to `percent`, Gumroad itself
to `cents`), `max_purchase_count`, `universal`
(default `false`), `minimum_amount_cents`, `auto_apply`, `sale_label`,
`valid_at`, `expires_at`.

### `gumroad.get_offer_code`

Required: `product_id`, `offer_code_id`.

### `gumroad.update_offer_code`

Required: `offer_code_id` (resolver: `list_store_offer_codes`). Optional
`product_id` picks the product-scoped path; omitted uses `/v2/offer_codes/{id}`.
At least one of `max_purchase_count`, `minimum_amount_cents`, `auto_apply`,
`sale_label`, `valid_at`, `expires_at`. Pass `valid_at` or `expires_at`
as null to clear it. Destructive.

### `gumroad.list_store_offer_codes` / `gumroad.get_store_offer_code`

List: optional `auto_apply`, `page_key`. Get: `offer_code_id`.

### `gumroad.list_offer_codes`

Required: `product_id`. Source for `offer_code_id` resolver.

### `gumroad.delete_offer_code`

Required: `product_id`, `offer_code_id` (depends on `product_id`).
Destructive.

### Custom fields

`list_custom_fields`: `product_id`. `create_custom_field`: `product_id`,
`name`; optional `required` (default `false`), `type` (`text`, `long_text`,
`checkbox`, `terms`). `update_custom_field`: `product_id`, `name`
(resolver: `list_custom_fields`), `required`. `delete_custom_field`:
`product_id`, `name`. Writes are destructive.

### `gumroad.list_subscribers`

Required: `product_id`. Optional: `email`, `paginated` (sent as
`"true"`/`"false"`), `page_key`. Returns `next_page_key` / `next_page_url`.

### `gumroad.get_subscriber`

Required: `subscriber_id`.

### `gumroad.verify_license`

Required: `product_id`, `license_key`. Optional: `increment_uses_count`
(default `true`, which adds one use). The canonical entitlement check for
software products. Destructive because the default call changes the use
count.

### `gumroad.enable_license`

Required: `product_id`, `license_key`.

### `gumroad.disable_license`

Required: `product_id`, `license_key`. Destructive: the buyer can no
longer use the license.

### `gumroad.decrement_uses_count`

Required: `product_id`, `license_key`. Rollback path for a double-counted
verify.

### `gumroad.rotate_license`

Required: `product_id`, `license_key`. Destructive (the old key stops
working).

All license capabilities return `{success, uses, purchase}`. Licenses that
belong to an imported customer have no purchase; those responses carry
`imported_customer` instead.

### `gumroad.list_payouts` / `gumroad.get_payout` / `gumroad.list_upcoming_payouts`

List: optional `after`, `before`, `include_upcoming`, `page_key`. Get:
`payout_id` (resolver: `list_payouts`). Get and upcoming: optional
`include_sales`, `include_transactions`. Booleans are sent as
`"true"`/`"false"` query strings.

### Audience emails

`list_emails`: optional `type`, `page_key`. `get_` / `preview_` / `send_` /
`unschedule_` / `delete_email`: `email_id` (resolver: `list_emails`).
`preview_email` also returns `preview_url` and `message`.
`schedule_email`: `email_id`, `to_be_published_at`. `create_email`:
`subject`, `body`; optional `audience`, `product_id` (required for the
`product` audience), `publish` (sent as `"true"`/`"false"`). Every write is
destructive.

### Workflows

`get_workflow`: `workflow_id` (resolver: `list_workflows`).
`create_workflow_email`: `workflow_id`, `subject`, `body`, `delay_amount`,
`delay_unit`. `update_workflow_email`: `workflow_id`, `email_id`, plus any
of those; the delay pair must travel together.

### `gumroad.list_tax_forms` / `gumroad.get_earnings`

`list_tax_forms`: optional `year`. `get_earnings`: required `year`. Tax form
PDF download is not carried (binary body).

### `gumroad.list_resource_subscriptions`

Optional: `resource_name` (default `sale`; one of `sale`, `refund`,
`dispute`, `dispute_won`, `cancellation`, `subscription_updated`,
`subscription_ended`, `subscription_restarted`), `current_oauth_application_only`.

### `gumroad.create_resource_subscription`

Required: `resource_name`, `post_url`. Destructive.

### `gumroad.delete_resource_subscription` / `gumroad.test_resource_subscription`

Required: `resource_subscription_id`. Both destructive (removal, or an
outbound test POST).

## Scope options

Gumroad's OAuth scopes are space-delimited:

| Scope                  | Label                                                          | Default |
| ---------------------- | -------------------------------------------------------------- | ------- |
| `view_profile`         | Read your profile, product reviews, variants, custom fields, and refund policy | true |
| `edit_profile`         | Edit your storefront landing page and media library            | false   |
| `edit_products`        | Manage products, variants, offer codes, and licenses           | true    |
| `view_sales`           | Read sales, subscribers, and license verifications; manage sale webhooks | true |
| `mark_sales_as_shipped` | Mark physical-good sales as shipped                           | false   |
| `edit_sales`           | Refund sales, revoke or restore buyer access, and resend receipts | false |
| `view_payouts`         | Read payouts and upcoming payouts                              | false   |
| `view_tax_data`        | Read tax forms and annual earnings (US sellers)                | false   |
| `edit_emails`          | Write and send audience emails; read and edit workflow emails  | false   |

## Response scrubbing

No fields in the current capability set echo credential material.
Gumroad's `/v2/user` returns the creator's profile (id, name, email, bio,
URL) — the email is the product the agent was granted access to, not a
credential. `/v2/sales[*].purchase_email` is the buyer's email, again the
product. No API keys, refresh tokens, or webhook signing secrets are
returned by the endpoints in scope. `presign_file_upload` returns
`parts[].presigned_url`: 15-minute S3 write URLs for one object, which the
caller needs to upload the bytes. They grant no access to the account and
are passed through.

Gumroad accepts any read scope for product reviews, the refund policy,
variant categories, variants, product offer codes, and custom fields. Those
reads require `view_profile`, the default scope, so a connection does not
need product write access to read them.

## Diff vs. spec

Initial implementation. Spec gaps filled by the implementation:

1. **Destructive flags.** Every write capability carries
   `destructive: true`, including `update_product`, `mark_sale_as_shipped`,
   `create_offer_code`, `enable_license`, `decrement_uses_count`, and
   `verify_license`.
2. **No `OAuth2Client`.** Spec correctly notes Gumroad tokens are
   long-lived. Confirmed by the implementation — the shared `OAuth2Client`
   is bypassed entirely; bearer token is held raw and 401 → `INVALID_TOKEN`
   surfaces "needs reconnect" to the backend.
3. **`update_product` rejects unknown actions.** Spec enum is
   `["enable", "disable"]`; adapter raises `BAD_REQUEST` if other values
   reach it (defense-in-depth in case schema validation lags).
4. **Currency of amount fields.** Gumroad's amount fields are raw
   integers with no currency enum. `amount_cents` on a refund is in the
   sale's currency; `amount_off` with `offer_type=cents` is in the
   product's currency.
