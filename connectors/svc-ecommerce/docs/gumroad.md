# Gumroad Connector Spec

**Provider ID:** `gumroad`
**Category:** `CategoryFinance`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** V=5 E=5 M=5 (Σ=15) — creator sales surface; the agent manages products, reads sales, ships license keys, tags subscribers
**Status:** Spec draft — 2026-05-29

## Summary
Manage a creator's Gumroad store: list and update products, read sales and resource subscriptions, look up customers, manage offer codes and variants, tag subscribers, and validate/issue license keys. Distinct from Stripe (raw payments) and eBay (auction marketplace) — Gumroad is the canonical "indie creator selling digital goods" lane. The agent can list a new product, run a sale, fulfill license keys, and triage refund requests.

## Provider config

```go
"gumroad": {
    ID:              "gumroad",
    DisplayName:     "Gumroad",
    Description:     "Manage Gumroad products, sales, subscribers, offer codes, and license keys",
    Category:        CategoryFinance,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://gumroad.com/oauth/authorize",
    TokenURL:        "https://api.gumroad.com/oauth/token",
    ClientIDEnv:     "GUMROAD_CLIENT_ID",
    ClientSecretEnv: "GUMROAD_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Sign in at https://app.gumroad.com → **Settings → Advanced → Applications**.
2. Click **Create application**. Set the redirect URI to `https://<constellation-host>/v1/integrations/gumroad/connect/callback`.
3. Note the **Application ID** and **Application Secret** — set `GUMROAD_CLIENT_ID` and `GUMROAD_CLIENT_SECRET`.
4. **Tokens are long-lived.** Gumroad's OAuth response is `{access_token, scope, token_type: 'bearer'}` — no `expires_in`, no `refresh_token`. The token works until the user revokes the app. The backend should NOT attempt a refresh; if a call returns 401, mark the integration as needing re-consent.
5. **Personal access tokens** are an alternative path: at https://app.gumroad.com/settings/advanced the creator can create a personal access token directly. Skip for v1 unless an operator without OAuth setup asks; OAuth is cleaner.

## Capabilities

### `gumroad.get_me`
- **Description:** Identity of the connected Gumroad creator.
- **HTTP:** `GET https://api.gumroad.com/v2/user`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["view_profile"]`
- **Returns:** `{ success, user: {id, name, email, twitter_handle, bio, url, profile_url, currency_type, display_name} }`

### `gumroad.get_profile_custom_html`
- **HTTP:** `GET https://api.gumroad.com/v2/user/custom_html`
- **Required scopes:** `["view_profile"]`
- **Returns:** `{ success, custom_html, rendered_html, has_landing_page, profile_url }`

### `gumroad.update_profile_custom_html`
- **Description:** Publish or clear (`""`/`null`) the storefront landing page. Destructive.
- **HTTP:** `PUT https://api.gumroad.com/v2/user/custom_html`
- **Parameters:** `custom_html` (string or null, max 500 KB)
- **Required scopes:** `["edit_profile"]` (an `account`-only token is refused)
- **Returns:** `{ success, custom_html, previous_custom_html, sanitization_report, profile_url, warning }`

### `gumroad.preview_profile_custom_html`
- **Description:** Dry-run sanitizer. Nothing is saved.
- **HTTP:** `POST https://api.gumroad.com/v2/user/preview_custom_html`
- **Parameters:** `custom_html`
- **Required scopes:** `["edit_profile"]`
- **Returns:** `{ success, custom_html, sanitization_report, warning }`

### `gumroad.list_media` / `gumroad.upload_media` / `gumroad.delete_media`
- **Description:** The seller's public image library (used by custom HTML pages).
- **HTTP:** `GET` / `POST https://api.gumroad.com/v2/media`, `DELETE .../media/{id}`
- **Parameters:** upload: `url` (Gumroad downloads it), optional `name`; delete: `media_id` (resolver: `list_media`)
- **Required scopes:** list `["view_profile"]`; upload/delete `["edit_profile"]`. Gumroad refuses `account`-only tokens here.
- **Destructive:** upload, delete
- **Returns:** `{ success, media }`

### `gumroad.list_products`
- **Description:** Resolver feed for the creator's products.
- **HTTP:** `GET https://api.gumroad.com/v2/products`
- **Parameter schema:** `{"type": "object", "properties": {"page_key": {"type": "string"}}}`
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, products: [{id, name, price, currency, formatted_price, short_url, preview_url, description, customizable_price, require_shipping, max_purchase_count, deleted, custom_summary, file_info, sales_count, sales_usd_cents, tags, published}], next_page_key, next_page_url }`

### `gumroad.get_product`
- **Description:** Read one product by ID.
- **HTTP:** `GET https://api.gumroad.com/v2/products/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      }
    },
    "required": ["product_id"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, product: {...} }`

### `gumroad.update_product`
- **Description:** Publish or unpublish a product. Use `edit_product` to change its fields. Destructive.
- **HTTP:** `PUT https://api.gumroad.com/v2/products/{id}/enable` or `/disable`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "action": {"type": "string", "enum": ["enable", "disable"], "default": "enable"}
    },
    "required": ["product_id", "action"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, product: {id, published} }`

### `gumroad.delete_product`
- **Description:** Delete a product permanently. Destructive.
- **HTTP:** `DELETE https://api.gumroad.com/v2/products/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      }
    },
    "required": ["product_id"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success }`

### `gumroad.list_categories`
- **Description:** Gumroad's product category list. Pass a category `path` as `category` on create/edit.
- **HTTP:** `GET https://api.gumroad.com/v2/categories`
- **Parameters:** none
- **Required scopes:** `["view_profile"]` (any read scope works)
- **Returns:** `{ success, categories: [{id, path, name, ...}] }`

### `gumroad.create_product`
- **Description:** Create a product. Publishes immediately unless `draft=true`. Destructive.
- **HTTP:** `POST https://api.gumroad.com/v2/products`
- **Parameters:** required `name`, `price` (minor units); optional `description` (HTML), `native_type` (`digital`, `course`, `ebook`, `membership`, `bundle`, `coffee`, `call`, `commission`), `custom_permalink`, `price_currency_type`, `subscription_duration` (memberships), `customizable_price`, `suggested_price_cents`, `max_purchase_count`, `category`, `tags[]`, `custom_summary`, `refund_period`, `refund_fine_print`, `draft`, `rich_content[]` (`{id?, title, description}` pages; `description` is a ProseMirror doc), `files[]` (`{url, display_name?, description?, position?, stream_only?}`; `url` from `complete_file_upload`)
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, product, warning }` (`warning` explains a draft fallback)

### `gumroad.edit_product`
- **Description:** Partial update of product fields. Destructive.
- **HTTP:** `PUT https://api.gumroad.com/v2/products/{id}`
- **Parameters:** required `product_id`; at least one of `name`, `description`, `custom_permalink`, `price`, `price_currency_type`, `customizable_price`, `suggested_price_cents`, `max_purchase_count`, `quantity_enabled`, `is_adult`, `display_product_reviews`, `should_show_sales_count`, `category`, `tags[]` (full replacement), `custom_receipt`, `custom_summary`, `refund_period`, `refund_fine_print`, `cover_ids[]`, `custom_html` (empty string clears), `rich_content[]` (full replacement), `has_same_rich_content_for_all_variants`, `files[]` (full replacement: files left out are deleted; resend `{id, url}` to keep one; new files may carry `external_id`)
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, product, warning, file_id_mappings }` (`file_id_mappings` maps each new file's `external_id` to its Gumroad file ID)

### `gumroad.presign_file_upload`
- **Description:** Start a multipart upload for a product file. Destructive.
- **HTTP:** `POST https://api.gumroad.com/v2/files/presign`
- **Parameters:** required `filename`, `file_size` (bytes, max 20 GB)
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, upload_id, key, file_url, parts: [{part_number, presigned_url}] }`. One part per 100 MB. The caller PUTs each part's bytes to its `presigned_url` (valid 15 minutes) outside the connector and keeps the `ETag` response header.

### `gumroad.complete_file_upload`
- **Description:** Finish the multipart upload. Destructive. The `upload_id` works once; if the response is lost, start a new upload.
- **HTTP:** `POST https://api.gumroad.com/v2/files/complete`
- **Parameters:** required `upload_id`, `key` (both from presign), `parts[]` (`{part_number, etag}`)
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, file_url }`. Pass `file_url` in `files[].url` on `create_product` / `edit_product`.

### `gumroad.abort_file_upload`
- **Description:** Cancel an unfinished upload. Destructive. Call again while `status` is `accepted`; stop at `already_gone`.
- **HTTP:** `POST https://api.gumroad.com/v2/files/abort`
- **Parameters:** required `upload_id`, `key`
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, status }`

### `gumroad.set_product_thumbnail` / `gumroad.delete_product_thumbnail`
- **HTTP:** `POST` / `DELETE https://api.gumroad.com/v2/products/{product_id}/thumbnail`
- **Parameters:** `product_id`; `url` (public image URL) on set
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, thumbnail }`

### `gumroad.add_product_cover` / `gumroad.delete_product_cover`
- **HTTP:** `POST https://api.gumroad.com/v2/products/{product_id}/covers`, `DELETE .../covers/{cover_id}`
- **Parameters:** `product_id`; `url` (image/video/YouTube/Vimeo) on add; `cover_id` on delete
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, covers, main_cover_id }`

### `gumroad.list_product_reviews`
- **HTTP:** `GET https://api.gumroad.com/v2/products/{product_id}/reviews`
- **Parameters:** `product_id`; optional `page_key`
- **Required scopes:** `["view_profile"]` (any read scope works)
- **Returns:** `{ success, product_reviews, next_page_key, next_page_url }`

### `gumroad.get_refund_policy` / `gumroad.update_refund_policy`
- **HTTP:** `GET` / `PUT https://api.gumroad.com/v2/refund_policy`
- **Parameters (update):** required `refund_period` (`none`, `7`, `14`, `30`, `183`); optional `fine_print` (max 3000 chars, empty clears)
- **Required scopes:** get `["view_profile"]` (any read scope works); update `["edit_products"]`
- **Returns:** `{ success, refund_policy }`

### `gumroad.list_sales`
- **Description:** Paginated list of recent sales. Cursor via `after` (date) and `page_key`.
- **HTTP:** `GET https://api.gumroad.com/v2/sales`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "after": {"type": "string", "format": "date", "description": "Only sales after this date (YYYY-MM-DD)"},
      "before": {"type": "string", "format": "date"},
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "email": {"type": "string", "format": "email", "description": "Filter to one buyer"},
      "order_id": {"type": "string"},
      "name": {"type": "string", "description": "Only sales whose customer name matches this text."},
      "license_key": {"type": "string", "description": "Only the sale that issued this license key."},
      "page_key": {"type": "string"}
    }
  }
  ```
- **Required scopes:** `["view_sales"]`
- **Returns:** `{ success, sales: [{id, email, seller_id, timestamp, daystamp, created_at, product_id, product_name, full_name, purchase_email, price: 999, currency, quantity, discover_fee_charged, can_contact, referrer, order_number, sale_id, sale_timestamp, formatted_display_price, formatted_total_price, currency_symbol, amount_refundable_in_currency, product_has_variants, license_key, is_multiseat_license, license_disabled, ip_country, recurrence, is_gift_receiver_purchase, refunded, disputed, dispute_won, subscription_id, variants}], next_page_url, next_page_key }`

### `gumroad.get_sale`
- **Description:** Read one sale by ID (full detail including refund status, variants, custom_fields).
- **HTTP:** `GET https://api.gumroad.com/v2/sales/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "sale_id": {"type": "string", "description": "Sale ID from list_sales"}
    },
    "required": ["sale_id"]
  }
  ```
- **Required scopes:** `["view_sales"]`
- **Returns:** `{ success, sale: {...} }`

### `gumroad.mark_sale_as_shipped`
- **Description:** Mark a physical-good sale shipped + provide tracking.
- **HTTP:** `PUT https://api.gumroad.com/v2/sales/{id}/mark_as_shipped`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "sale_id": {"type": "string"},
      "tracking_url": {"type": "string", "format": "uri"}
    },
    "required": ["sale_id"]
  }
  ```
- **Required scopes:** `["mark_sales_as_shipped"]`
- **Returns:** `{ success, sale: {...} }`

### `gumroad.refund_sale`
- **Description:** Refund a sale in full, or in part with `amount_cents`. Destructive (moves money). Not retried on a 5xx or timeout; check `get_sale` before trying again.
- **HTTP:** `PUT https://api.gumroad.com/v2/sales/{id}/refund`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "sale_id": {"type": "string"},
      "amount_cents": {"type": "integer", "minimum": 1, "format": "minor-units", "description": "Partial refund in minor units of the sale currency. Omit for a full refund."}
    },
    "required": ["sale_id"]
  }
  ```
- **Required scopes:** `["edit_sales"]` (Gumroad gates refunds on `edit_sales`; `view_sales` alone is refused)
- **Returns:** `{ success, sale: {refunded: true, amount_refundable_in_currency} }`

### `gumroad.revoke_sale_access`
- **Description:** Revoke the buyer's library/download access without refunding. Gumroad refuses this for refunded sales, physical products, and subscriptions. Destructive.
- **HTTP:** `PUT https://api.gumroad.com/v2/sales/{id}/revoke_access`
- **Parameter schema:** `{"type": "object", "properties": {"sale_id": {"type": "string"}}, "required": ["sale_id"]}`
- **Required scopes:** `["edit_sales"]`
- **Returns:** `{ success, sale: {...} }`

### `gumroad.restore_sale_access`
- **Description:** Undo a previous `revoke_sale_access`. Destructive (modifies buyer access).
- **HTTP:** `PUT https://api.gumroad.com/v2/sales/{id}/undo_revoke_access`
- **Parameter schema:** `{"type": "object", "properties": {"sale_id": {"type": "string"}}, "required": ["sale_id"]}`
- **Required scopes:** `["edit_sales"]`
- **Returns:** `{ success, sale: {...} }`

### `gumroad.resend_sale_receipt`
- **Description:** Email the purchase receipt to the buyer again. Destructive (sends email).
- **HTTP:** `POST https://api.gumroad.com/v2/sales/{id}/resend_receipt`
- **Parameter schema:** `{"type": "object", "properties": {"sale_id": {"type": "string"}}, "required": ["sale_id"]}`
- **Required scopes:** `["edit_sales"]`
- **Returns:** `{ success, sale: {} }`

### `gumroad.list_variants`
- **Description:** List variant categories (e.g. "Tier", "Size") and their options on a product.
- **HTTP:** `GET https://api.gumroad.com/v2/products/{product_id}/variant_categories`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      }
    },
    "required": ["product_id"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, variant_categories: [{id, title, variants: [{id, name, price_difference_cents, max_purchase_count}]}] }`

### `gumroad.create_variant_category` / `gumroad.get_variant_category` / `gumroad.update_variant_category` / `gumroad.delete_variant_category`
- **HTTP:** `POST /v2/products/{product_id}/variant_categories`; `GET` / `PUT` / `DELETE /v2/products/{product_id}/variant_categories/{id}`
- **Parameters:** `product_id`; `variant_category_id` (resolver: `list_variants`, depends on `product_id`) for get/update/delete; `title` on create/update
- **Required scopes:** get `["view_profile"]` (any read scope works); create/update/delete `["edit_products"]`
- **Destructive:** create, update, delete
- **Returns:** `{ success, variant_category: {id, title, variants} }`

### `gumroad.list_category_variants` / `gumroad.create_variant` / `gumroad.get_variant` / `gumroad.update_variant` / `gumroad.delete_variant`
- **HTTP:** `GET` / `POST /v2/products/{product_id}/variant_categories/{variant_category_id}/variants`; `GET` / `PUT` / `DELETE .../variants/{id}`
- **Parameters:** `product_id`, `variant_category_id`; `variant_id` (resolver: `list_category_variants`) for get/update/delete; `name` (required on create), `description`, `price_difference_cents`, `max_purchase_count` on create/update; `rich_content[]` on update (only when the product has `has_same_rich_content_for_all_variants=false`)
- **Required scopes:** list/get `["view_profile"]` (any read scope works); create/update/delete `["edit_products"]`
- **Destructive:** create, update, delete
- **Returns:** `{ success, variants }` / `{ success, variant: {id, name, price_difference_cents, max_purchase_count} }`

### `gumroad.create_offer_code`
- **Description:** Create a discount code for a product (or all products).
- **HTTP:** `POST https://api.gumroad.com/v2/products/{product_id}/offer_codes`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "name": {"type": "string", "description": "Display name and the discount code itself"},
      "amount_off": {"type": "integer", "description": "Percent off (1-100), or minor units of the product's currency when offer_type is cents"},
      "offer_type": {"type": "string", "enum": ["cents", "percent"], "default": "percent", "description": "Gumroad defaults to cents; this connector defaults to percent"},
      "max_purchase_count": {"type": "integer", "minimum": 1, "description": "Total uses across all buyers"},
      "universal": {"type": "boolean", "default": false, "description": "If true, the code applies to all products"},
      "minimum_amount_cents": {"type": "integer", "description": "Minimum order total in cents"},
      "auto_apply": {"type": "boolean", "description": "Apply automatically; requires universal"},
      "sale_label": {"type": "string", "maxLength": 32},
      "valid_at": {"type": ["string", "null"], "format": "date-time"},
      "expires_at": {"type": ["string", "null"], "format": "date-time"}
    },
    "required": ["product_id", "name", "amount_off"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, offer_code: {id, name, amount_cents, percent_off, max_purchase_count, universal, times_used} }`

### `gumroad.list_offer_codes`
- **Description:** List offer codes attached to a product.
- **HTTP:** `GET https://api.gumroad.com/v2/products/{product_id}/offer_codes`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      }
    },
    "required": ["product_id"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, offer_codes: [{id, name, amount_cents, percent_off, max_purchase_count, universal, times_used}] }`

### `gumroad.delete_offer_code`
- **Description:** Delete an offer code.
- **HTTP:** `DELETE https://api.gumroad.com/v2/products/{product_id}/offer_codes/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "offer_code_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_offer_codes",
        "x-enum-from-args": {"product_id": "$param:product_id"},
        "x-enum-value-path": "$.offer_codes[*].id",
        "x-enum-label-path": "$.offer_codes[*].name",
        "x-enum-depends-on": ["product_id"]
      }
    },
    "required": ["product_id", "offer_code_id"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success }`

### `gumroad.get_offer_code`
- **HTTP:** `GET https://api.gumroad.com/v2/products/{product_id}/offer_codes/{id}`
- **Parameters:** `product_id`, `offer_code_id`
- **Required scopes:** `["view_profile"]` (any read scope works)
- **Returns:** `{ success, offer_code }`

### `gumroad.update_offer_code`
- **Description:** Change limits and automatic-sale settings. The code name and discount amount are immutable. Destructive.
- **HTTP:** `PUT https://api.gumroad.com/v2/products/{product_id}/offer_codes/{id}` when `product_id` is passed, otherwise `PUT https://api.gumroad.com/v2/offer_codes/{id}`
- **Parameters:** required `offer_code_id` (resolver: `list_store_offer_codes`); optional `product_id`, `max_purchase_count`, `minimum_amount_cents`, `auto_apply`, `sale_label`, `valid_at`, `expires_at`; at least one field. Pass `valid_at` or `expires_at` as `null` (or `""`) to clear it.
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, offer_code }`

### `gumroad.list_store_offer_codes`
- **HTTP:** `GET https://api.gumroad.com/v2/offer_codes`
- **Parameters:** optional `auto_apply` (sent as `"true"`/`"false"`), `page_key`
- **Required scopes:** `["edit_products"]` (Gumroad also accepts `view_sales`)
- **Returns:** `{ success, offer_codes, next_page_key, next_page_url }`

### `gumroad.get_store_offer_code`
- **HTTP:** `GET https://api.gumroad.com/v2/offer_codes/{id}`
- **Parameters:** `offer_code_id`
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, offer_code }`

### `gumroad.list_custom_fields` / `gumroad.create_custom_field` / `gumroad.update_custom_field` / `gumroad.delete_custom_field`
- **Description:** Checkout questions on a product. Gumroad addresses a field by its `name`, so update/delete use the name in the path (percent-encoded).
- **HTTP:** `GET` / `POST /v2/products/{product_id}/custom_fields`; `PUT` / `DELETE /v2/products/{product_id}/custom_fields/{name}`
- **Parameters:** `product_id`; create: `name`, optional `required`, `type` (`text`, `long_text`, `checkbox`, `terms`); update: `name` (resolver: `list_custom_fields`), `required`; delete: `name`
- **Required scopes:** list `["view_profile"]` (any read scope works); create/update/delete `["edit_products"]`
- **Destructive:** create, update, delete
- **Returns:** `{ success, custom_fields }` / `{ success, custom_field }`
- **Note:** Gumroad compares `required` to the string `"true"`, so the adapter sends `"true"`/`"false"`.

### `gumroad.list_subscribers`
- **Description:** List subscribers (active recurring buyers) for a subscription product.
- **HTTP:** `GET https://api.gumroad.com/v2/products/{product_id}/subscribers`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "email": {"type": "string", "format": "email", "description": "Filter to one subscriber"},
      "paginated": {"type": "boolean", "description": "100 per page with next_page_key"},
      "page_key": {"type": "string"}
    },
    "required": ["product_id"]
  }
  ```
- **Required scopes:** `["view_sales"]`
- **Returns:** `{ success, subscribers: [{id, product_id, product_name, user_email, purchase_ids, created_at, user_requested_cancellation_at, charge_occurrence_count, recurrence, cancelled_at, ended_at, failed_at, free_trial_ends_at, status}], next_page_key, next_page_url }`

### `gumroad.get_subscriber`
- **Description:** Read one subscriber by ID.
- **HTTP:** `GET https://api.gumroad.com/v2/subscribers/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "subscriber_id": {"type": "string"}
    },
    "required": ["subscriber_id"]
  }
  ```
- **Required scopes:** `["view_sales"]`
- **Returns:** `{ success, subscriber: {...} }`

### `gumroad.verify_license`
- **Description:** Check a license key for a product (the canonical "is this customer entitled" check). Adds one to `uses` unless `increment_uses_count` is false, so it is marked destructive.
- **HTTP:** `POST https://api.gumroad.com/v2/licenses/verify`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "license_key": {"type": "string"},
      "increment_uses_count": {"type": "boolean", "default": true, "description": "Add one to the key's use count. Set false to check without using it."}
    },
    "required": ["product_id", "license_key"]
  }
  ```
- **Required scopes:** `["view_sales"]`
- **Returns:** `{ success, uses, purchase: {id, email, product_id, product_name, price, currency, quantity, refunded, disputed, license_key, license_disabled, subscription_id, recurrence} }`. Licenses of an imported customer return `purchase: {}` plus `imported_customer`; the same applies to the enable, disable, decrement, and rotate calls.

### `gumroad.enable_license`
- **Description:** Re-enable a previously disabled license.
- **HTTP:** `PUT https://api.gumroad.com/v2/licenses/enable`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "license_key": {"type": "string"}
    },
    "required": ["product_id", "license_key"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, purchase }`

### `gumroad.disable_license`
- **Description:** Disable a license key (e.g. for a refunded sale or piracy revoke).
- **HTTP:** `PUT https://api.gumroad.com/v2/licenses/disable`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "license_key": {"type": "string"}
    },
    "required": ["product_id", "license_key"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, purchase }`

### `gumroad.decrement_uses_count`
- **Description:** Decrement a license's `uses` counter (rollback if a verify was double-counted).
- **HTTP:** `PUT https://api.gumroad.com/v2/licenses/decrement_uses_count`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "product_id": {
        "type": "string",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name"
      },
      "license_key": {"type": "string"}
    },
    "required": ["product_id", "license_key"]
  }
  ```
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, uses }`

### `gumroad.rotate_license`
- **Description:** Replace a license key. The old key stops working immediately. Destructive.
- **HTTP:** `PUT https://api.gumroad.com/v2/licenses/rotate`
- **Parameters:** `product_id`, `license_key`
- **Required scopes:** `["edit_products"]`
- **Returns:** `{ success, uses, purchase: {license_key, ...} }` (new key in `purchase.license_key`; buyer entitlement data, not an API credential)

### `gumroad.list_payouts`
- **HTTP:** `GET https://api.gumroad.com/v2/payouts`
- **Parameters:** optional `after`, `before` (YYYY-MM-DD), `include_upcoming` (default true), `page_key`
- **Required scopes:** `["view_payouts"]`
- **Returns:** `{ success, payouts: [{id, amount, currency, status, created_at, processed_at, payment_processor, bank_account_visual, paypal_email}], next_page_key, next_page_url }`

### `gumroad.get_payout`
- **HTTP:** `GET https://api.gumroad.com/v2/payouts/{id}`
- **Parameters:** `payout_id` (resolver: `list_payouts`); optional `include_sales` (default true; needs `view_sales` too), `include_transactions` (default false)
- **Required scopes:** `["view_payouts"]`
- **Returns:** `{ success, payout }`

### `gumroad.list_upcoming_payouts`
- **HTTP:** `GET https://api.gumroad.com/v2/payouts/upcoming`
- **Parameters:** optional `include_sales`, `include_transactions`
- **Required scopes:** `["view_payouts"]`
- **Returns:** `{ success, payouts }` (up to 2)
- **Note:** `bank_account_visual` is Gumroad's masked account display, not account credentials, so it is returned as-is.

### `gumroad.list_emails` / `gumroad.get_email`
- **HTTP:** `GET https://api.gumroad.com/v2/emails`, `GET .../emails/{id}`
- **Parameters:** list: optional `type` (`published`, `scheduled`, `draft`), `page_key`; get: `email_id` (resolver: `list_emails`)
- **Required scopes:** `["edit_emails"]`
- **Returns:** `{ success, emails, next_page_key, next_page_url }` / `{ success, email }`

### `gumroad.create_email`
- **Description:** Create a draft audience email, or send it immediately with `publish=true`. Destructive.
- **HTTP:** `POST https://api.gumroad.com/v2/emails`
- **Parameters:** required `subject`, `body` (HTML); optional `audience` (`audience`, `customers`, `followers`, `product`), `product_id` (required for `product`), `publish`
- **Required scopes:** `["edit_emails"]`
- **Returns:** `{ success, email }`

### `gumroad.preview_email` / `gumroad.send_email` / `gumroad.schedule_email` / `gumroad.unschedule_email` / `gumroad.delete_email`
- **HTTP:** `POST .../emails/{id}/preview`, `/send`, `/schedule`, `/unschedule`; `DELETE .../emails/{id}`
- **Parameters:** `email_id`; `to_be_published_at` (seller timezone, e.g. `2026-07-01 14:00`) on schedule
- **Required scopes:** `["edit_emails"]`
- **Destructive:** all five (they send, schedule, or delete email)
- **Returns:** `{ success, email }` (preview adds `preview_url` and `message`; delete: `{ success }`)

### `gumroad.list_workflows` / `gumroad.get_workflow`
- **HTTP:** `GET https://api.gumroad.com/v2/workflows`, `GET .../workflows/{id}`
- **Parameters:** get: `workflow_id` (resolver: `list_workflows`)
- **Required scopes:** `["edit_emails"]`
- **Returns:** `{ success, workflows }` / `{ success, workflow: {..., emails} }`

### `gumroad.create_workflow_email` / `gumroad.update_workflow_email`
- **Description:** Add or change one email step without changing the workflow's publication state. Destructive.
- **HTTP:** `POST .../workflows/{workflow_id}/emails`, `PUT .../workflows/{workflow_id}/emails/{email_id}`
- **Parameters:** `workflow_id`; create requires `subject`, `body`, `delay_amount`, `delay_unit` (`hour`, `day`, `week`, `month`); update takes `email_id` plus any of those (delay pair together)
- **Required scopes:** `["edit_emails"]`
- **Returns:** `{ success, email }`

### `gumroad.list_tax_forms`
- **Description:** 1099-K / 1099-MISC forms. US sellers with the tax center enabled only.
- **HTTP:** `GET https://api.gumroad.com/v2/tax_forms`
- **Parameters:** optional `year`
- **Required scopes:** `["view_tax_data"]`
- **Returns:** `{ success, tax_forms: [{tax_year, tax_form_type, filed_at}] }`

### `gumroad.get_earnings`
- **HTTP:** `GET https://api.gumroad.com/v2/earnings?year={year}`
- **Parameters:** `year` (account-creation year through last calendar year; others return 404)
- **Required scopes:** `["view_tax_data"]`
- **Returns:** `{ success, year, currency: "usd", gross_cents, fees_cents, taxes_cents, affiliate_credit_cents, net_cents }`

### `gumroad.list_resource_subscriptions`
- **Description:** List webhook subscriptions for one event type.
- **HTTP:** `GET https://api.gumroad.com/v2/resource_subscriptions?resource_name={resource_name}`
- **Parameters:** optional `resource_name` (default `sale`; one of `sale`, `refund`, `dispute`, `dispute_won`, `cancellation`, `subscription_updated`, `subscription_ended`, `subscription_restarted`), `current_oauth_application_only`
- **Required scopes:** `["view_sales"]` (Gumroad gates all resource subscription endpoints on `view_sales`)
- **Returns:** `{ success, resource_subscriptions: [{id, resource_name, post_url}] }`

### `gumroad.create_resource_subscription`
- **Description:** Subscribe a URL to an event type. Destructive (Gumroad starts sending buyer data to the URL).
- **HTTP:** `PUT https://api.gumroad.com/v2/resource_subscriptions`
- **Parameters:** `resource_name`, `post_url`
- **Required scopes:** `["view_sales"]`
- **Returns:** `{ success, resource_subscription: {id, resource_name, post_url} }`

### `gumroad.delete_resource_subscription`
- **HTTP:** `DELETE https://api.gumroad.com/v2/resource_subscriptions/{id}`
- **Parameters:** `resource_subscription_id`
- **Required scopes:** `["view_sales"]`
- **Returns:** `{ success }`

### `gumroad.test_resource_subscription`
- **Description:** Queue a test event (`test: true`) to the subscription's URL. Only subscriptions created by this OAuth app can be tested. Marked destructive because it sends data to an external URL.
- **HTTP:** `POST https://api.gumroad.com/v2/resource_subscriptions/{id}/test_event`
- **Parameters:** `resource_subscription_id`
- **Required scopes:** `["view_sales"]`
- **Returns:** `{ success, message, source, payload }`

## Scope options (OAuth only)

| Scope | Label | Enables |
|---|---|---|
| `view_profile` | Read your profile, product reviews, variants, custom fields, and refund policy | `get_me`, `list_categories`, `get_profile_custom_html`, `list_media`, `list_product_reviews`, `get_refund_policy`, `get_variant_category`, `list_category_variants`, `get_variant`, `get_offer_code`, `list_custom_fields` |
| `edit_profile` | Edit your storefront landing page and media library | `update_profile_custom_html`, `preview_profile_custom_html`, `upload_media`, `delete_media` |
| `edit_products` | Manage products, variants, offer codes, licenses | `list_products`, `get_product`, `update_product`, `delete_product`, `list_variants`, `create_offer_code`, `list_offer_codes`, `delete_offer_code`, `update_offer_code`, `list_store_offer_codes`, `get_store_offer_code`, `create_custom_field`, `update_custom_field`, `delete_custom_field`, `enable_license`, `disable_license`, `decrement_uses_count`, `rotate_license`, `create_variant_category`, `update_variant_category`, `delete_variant_category`, `create_variant`, `update_variant`, `delete_variant`, `create_product`, `edit_product`, `presign_file_upload`, `complete_file_upload`, `abort_file_upload`, `set_product_thumbnail`, `delete_product_thumbnail`, `add_product_cover`, `delete_product_cover`, `update_refund_policy` |
| `view_sales` | Read sales, subscribers, and license verifications; manage sale webhooks | `list_sales`, `get_sale`, `list_subscribers`, `get_subscriber`, `verify_license`, `list_resource_subscriptions`, `create_resource_subscription`, `delete_resource_subscription`, `test_resource_subscription` |
| `mark_sales_as_shipped` | Mark physical-good sales as shipped | `mark_sale_as_shipped` |
| `edit_sales` | Refund sales, revoke or restore buyer access, resend receipts | `refund_sale`, `revoke_sale_access`, `restore_sale_access`, `resend_sale_receipt` |
| `view_payouts` | Read payouts and upcoming payouts | `list_payouts`, `get_payout`, `list_upcoming_payouts` |
| `view_tax_data` | Read tax forms and annual earnings (US sellers) | `list_tax_forms`, `get_earnings` |
| `edit_emails` | Write and send audience emails; read and edit workflow emails | `list_emails`, `get_email`, `create_email`, `preview_email`, `send_email`, `schedule_email`, `unschedule_email`, `delete_email`, `list_workflows`, `get_workflow`, `create_workflow_email`, `update_workflow_email` |

Gumroad scopes are space-delimited (default).

## Verify method

**Probe:** `gumroad.get_me` (`GET https://api.gumroad.com/v2/user`). One read-only call that returns the creator's identity. No other capability is tried if it fails. Works with the `view_profile` scope (defaulted on in the provider config).

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Gumroad does NOT issue refresh tokens, so the standard `FlowGenericOAuth2` refresh is a no-op — verify is the canonical detector of "user revoked the grant" and should mark the integration `RequiresReconnect` on the first 401.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect". (No refresh available; only a fresh OAuth round-trip recovers.)
- 429 → `RATE_LIMITED` (transient; Gumroad doesn't publish rate-limit headers but the adapter still treats 429 as retryable).
- 5xx → `UPSTREAM_ERROR` (transient).

GET requests are retried on 429, 5xx, and network errors. Writes (POST, PUT, DELETE) are sent once: Gumroad has no idempotency keys, so a retried `create_email`, `refund_sale`, or `complete_file_upload` could repeat its effect. A failed write returns a retryable `UPSTREAM_ERROR`; check the resource before trying again.

## Provider notes

- **No refresh tokens.** Gumroad OAuth returns a long-lived access token with no `expires_in` or `refresh_token`. Treat 401 as "needs reconnect" — surface `ErrInvalidToken` and the backend should mark the integration `RequiresReconnect` rather than attempting a refresh.
- **Money is integer cents on inputs, but read responses are inconsistent.** Some fields are `price` (integer cents), some are `formatted_price` ("$9.99") string, some are `amount_refundable_in_currency` (currency-aware string). Document each field carefully in returns; the agent will need to read the response shape, not assume.
- **Product files.** Upload with `presign_file_upload`, PUT the bytes to each presigned part URL yourself, then `complete_file_upload` and attach the returned `file_url` via `files[]`. Store the canonical `file_url`: `get_product` returns signed download URLs, not the canonical one. `files` on `edit_product` replaces the whole list.
- **License verification is the killer feature.** For creators selling software/digital goods, `verify_license` is the canonical entitlement check. `increment_uses_count` defaults to true, so each call adds a use and the capability is destructive. Set it false to check a key without using it.
- **Variants are fully writable.** Categories and their options support create/read/update/delete. `update_variant` sets per-variant content pages.
- **Errors are HTTP 200.** Most Gumroad failures come back as `200 {success: false, message}`. The adapter raises `NOT_FOUND` when the message says "not found" and `BAD_REQUEST` otherwise.
- **Path segments are escaped.** IDs end in `==`; the adapter percent-encodes every ID it puts in a path and rejects `.`/`..`.
- **Pagination on sales is cursor-based.** `next_page_key` echoed back as `page_key` on subsequent calls; `next_page_url` is also handy. Stop when `next_page_key` is null.
- **Sale ID vs purchase ID terminology.** Gumroad uses "sale" in the API path and "purchase" in some response fields (e.g. `purchase` on license verify). They refer to the same row.
- **Subscription products.** Recurring sales have a `subscription_id`; `list_subscribers` is the right surface to see who's currently entitled, distinct from one-time `list_sales` history.
- **No rate-limit headers documented.** Empirically lenient — hundreds of req/min works. Treat 429 as retryable; don't fixate on local rate limiting.
- **Personal access token alternative.** A non-OAuth path exists where creators issue themselves a long-lived token. If we ever want a `gumroad_pat` sibling provider, the API surface is identical.

## Not covered

- `GET /v2/tax_forms/{year}/{type}/download`: raw PDF body.
- `POST /v2/direct_uploads` and `signed_blob_id` on thumbnails/media: undocumented direct-upload reservation that needs a byte upload. Use the `url` forms instead.
- Redundant aliases: `published` (use `draft`) and `taxonomy_id` (use `category`) on products; `link_id` (use `product_id`) and `draft` (use `publish`) on `POST /v2/emails`.
- `gumroad.com/l/{permalink}.json` and `gumroad.com/{username}.json`: unauthenticated public pages on a different host.
- Routes that exist in Gumroad's source but are not in the public API reference (pages, upsells, UTM links, SKUs, bundle contents, product builds, marketing actions, help articles, theme/profile layout, `PUT /v2/user`, product custom HTML edit/preview, sales export/summary).
