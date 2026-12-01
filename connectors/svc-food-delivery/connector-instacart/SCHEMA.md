# Instacart Connector — Schema Spec

Capability surface targets the **Instacart Developer Platform (IDP)** — the
public-key-issued API used by meal-planner, recipe-site, and fitness-app
partners. This is distinct from Instacart Connect (the partner program for
retailers embedding Instacart) and from the internal `instacart.com/graphql`
endpoints used by Instacart's own app.

## References

- Provider docs: <https://docs.instacart.com/developer_platform_api/>
- Specific endpoints:
  - `POST /idp/v1/products/recipe` — <https://docs.instacart.com/developer_platform_api/api/recipe_create/>
  - `POST /idp/v1/products/products_link` — <https://docs.instacart.com/developer_platform_api/api/products_link_create/>
  - `GET /idp/v1/retailers` — <https://docs.instacart.com/developer_platform_api/api/retailers/>
- Service-integration spec: [`../specs/service-integrations-TO-BUILD.md`](../specs/service-integrations-TO-BUILD.md)

## Hosts

| Environment | Host |
|---|---|
| `production` (default) | `https://connect.instacart.com` |
| `development` | `https://connect.dev.instacart.tools` |

## Credentials

```json
{
  "api_key": "keys.xxxxxxxx",
  "environment": "production"
}
```

- `api_key` — required; sent as `Authorization: Bearer <api_key>`. Issued via
  <https://platform.instacart.com>.
- `environment` — optional; `production` (default) or `development`. Same key
  is valid against both hosts but development data is sandboxed.

There is no token refresh. Instacart returns `401` if the key is revoked;
`HTTPClient` maps that to `INVALID_TOKEN`.

## Design decisions

1. **No order-placement capability.** IDP's contract is *cart handoff*: we
   produce a `products_link_url`, the shopper completes checkout on Instacart.
   That is the integration shape Instacart supports for non-retailer partners,
   and it sidesteps PCI scope and fraud liability on the Constellation side.
2. **Two link types, two capabilities.** `create_recipe_page` carries recipe
   metadata (title, image, servings, instructions, ingredients). `create_products_link_page`
   is a flat shopping list — use it for weekly groceries with no recipe context.
   Both end up at the same Instacart-hosted landing page family but accept
   different payload shapes upstream.
3. **`ingredient` and `line_item` accept string-or-object.** A bare string is
   a name-only entry; richer callers pass measurements, brand/health filters,
   and UPC hints. Mirrors the `emails`/`phones` convention in
   `connector-google-contacts`.
4. **No `country_code` enum beyond US/CA.** IDP retailers are US/CA only as of
   2026-05. Revisit if Instacart launches in other markets.
5. **`health_filters` left as free-text strings.** The supported set is
   enumerated in the description rather than as a JSON-schema `enum` because
   Instacart adds values over time (ORGANIC, GLUTEN_FREE, KOSHER, VEGAN, etc.).
6. **`landing_page_configuration` is a flat allowlist.** Unknown keys are
   dropped server-side. The adapter filters to a documented allowlist so policy
   review has a finite surface to reason about.
7. **`required_scopes` is an internal Constellation allowlist.** IDP issues a single
   per-partner API key with no per-call scoping. Scope strings here exist for
   the policy layer (so an agent can be allowed `shoppable_links` but not
   `retailer_lookup`, for example), not Instacart's auth model.

## Per-capability schemas

### `instacart.create_recipe_page`

```python
{
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "image_url": {"type": "string", "format": "uri"},
        "author": {"type": "string"},
        "servings": {"type": "integer", "minimum": 1},
        "cooking_time": {"type": "integer"},
        "instructions": {"type": "array", "items": {"type": "string"}},
        "ingredients": {
            "type": "array",
            "minItems": 1,
            "items": {"anyOf": [{"type": "string"}, INGREDIENT_OBJECT]},
        },
        "expires_in": {"type": "integer"},
        "partner_linkback_url": {"type": "string", "format": "uri"},  # deprecated
        "external_reference_id": {"type": "string"},
        "content_creator_credit_info": {"type": "string"},
        "retailer_key": {"type": "string"},  # x-enum-from instacart.list_retailers
        "postal_code": {"type": "string"},  # resolver input only
        "country_code": {"type": "string", "enum": ["US", "CA"], "default": "US"},
        "landing_page_configuration": LANDING_PAGE_OBJECT,
    },
    "required": ["title", "ingredients"],
}
```

Returns:

```json
{"products_link_url": "https://www.instacart.com/store/recipes/..."}
```

`expires_in` is in days (max 365, default 30). `retailer_key` is not part
of the upstream body: Instacart reads it as a query parameter on the recipe
URL, so the adapter appends `retailer_key=<value>` to `products_link_url`.
`postal_code` and `country_code` exist only so the UI can resolve
`retailer_key` options from `instacart.list_retailers`; they are not sent.

Instacart reads `partner_linkback_url` only inside
`landing_page_configuration`. A top-level value is moved there unless the
configuration already sets one. `landing_page_configuration` accepts
`partner_linkback_url` and `enable_pantry_items`.

On ingredients and line items, `product_ids` are integers and cannot be
combined with `upcs`. Measurement `quantity` and `unit` are optional;
Instacart defaults them to 1 and `each`.

### `instacart.create_products_link_page`

Same envelope as `create_recipe_page` but with `line_items` instead of
`ingredients`, plus `link_type` (default `shopping_list`). `line_items` items
take `line_item_measurements`; top-level `quantity` + `unit` still work but
Instacart has deprecated them. `expires_in` has no default for shopping lists.

### `instacart.list_retailers`

```python
{
    "type": "object",
    "properties": {
        "postal_code": {"type": "string"},
        "country_code": {"type": "string", "enum": ["US", "CA"], "default": "US"},
    },
    "required": ["postal_code"],
}
```

Returns:

```json
{
  "retailers": [
    {"retailer_id": "publix", "name": "Publix", "logo_url": "...", "distance": 1.4, "address": {...}}
  ]
}
```

`retailer_id` is normalized from Instacart's `retailer_key` field.

## Out of scope (intentionally)

- **Order placement / checkout.** Not offered on IDP. The handoff URL is the
  contract.
- **Cart inspection / mutation post-link-creation.** Once the user is on
  Instacart, Constellation has no visibility — by design.
- **Product search.** IDP exposes link-creation, not a generic product-search
  endpoint. Instacart's product matcher runs server-side from the
  ingredient/line-item names and UPC hints we pass in.
- **Webhooks for order status.** Available on Instacart **Connect**
  (partnership-gated), not IDP. Tracked separately; see
  `specs/service-integrations-TO-BUILD.md`.
