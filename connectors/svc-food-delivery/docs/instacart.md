# Instacart Connector Spec

**Provider ID:** `instacart`
**Category:** `CategoryOther` (recommended; not yet registered in `providers.go`)
**Auth flow:** `FlowAPIKey`

> **Status:** Not in catalog (intentional). Microservice ships; provider entry not registered in `providers.go`. See [`_status.md`](./_status.md) for the full availability matrix and the move-in/move-out procedure.

## Summary
Targets the **Instacart Developer Platform (IDP)** — the public partner API used by meal-planner, recipe-site, and fitness-app integrations. Produces hosted Instacart "shoppable" landing pages (recipe pages or flat shopping lists) from agent-supplied ingredients/items. The shopper completes checkout on Instacart; this connector does not place orders, inspect carts, or move money. Also looks up retailers by postal code so agents can pick a store before generating a link.

## Provider config

```go
"instacart": {
    ID:          "instacart",
    DisplayName: "Instacart",
    Description: "Create Instacart shoppable recipe / shopping-list cart-handoff links",
    Category:    CategoryOther,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", HelpText: "Issued at platform.instacart.com. Sent as Authorization: Bearer.", DocURL: "https://platform.instacart.com"},
        {Name: "environment", HelpText: "'production' (default) or 'development'. Same key valid on both; dev is sandboxed."},
    },
},
```

Not currently registered in `src/backend/internal/integrations/providers.go`. Registration is a follow-up — connector code is shipped and tested.

## Auth setup (operator notes)

No platform setup required. Each partner:

1. Sign up at https://platform.instacart.com.
2. Generate an IDP key (format `keys.xxxxxxxx`).
3. Paste into the Connect modal as `api_key`; optionally select `environment: development` for sandbox.

The adapter sends `Authorization: Bearer <api_key>` to either `https://connect.instacart.com` (prod) or `https://connect.dev.instacart.tools` (dev).

## Capabilities

### `instacart.create_recipe_page`
- **HTTP:** `POST /idp/v1/products/recipe`
- **Schema:** `{title*, ingredients*: array<string|ingredient_object>, image_url, author, servings, cooking_time, instructions[], expires_in (days, max 365, default 30), partner_linkback_url (deprecated), external_reference_id, content_creator_credit_info, retailer_key, postal_code, country_code, landing_page_configuration}`
- **`retailer_key`:** not sent upstream. Instacart sets the default store through a `retailer_key` query parameter on the returned URL, so the adapter appends it (replacing any existing value, keeping all other query params). `postal_code` / `country_code` only feed the `x-enum-from` resolver against `list_retailers` and are not sent; both are listed in `x-enum-depends-on`.
- **`partner_linkback_url`:** Instacart only reads it inside `landing_page_configuration`. A top-level value is kept for compatibility and moved there; a value set in `landing_page_configuration` wins.
- **Ingredient object:** `{name*, display_text, upcs[] | product_ids[] (integers), measurements: [{quantity?, unit?}], filters: {brand_filters[], health_filters[]}}`. `upcs` and `product_ids` are mutually exclusive; the adapter rejects both on one item. Measurement fields are optional (Instacart defaults to 1 and `each`).
- **Returns:** `{products_link_url}`
- **Required scopes (internal):** `shoppable_links`

### `instacart.create_products_link_page`
- **HTTP:** `POST /idp/v1/products/products_link`
- **Schema:** `{title*, line_items*: array<string|line_item_object>, image_url, link_type default shopping_list, instructions[], expires_in (days, max 365; no default for shopping_list), partner_linkback_url (deprecated, moved into landing_page_configuration), landing_page_configuration}`
- **Line item object:** like ingredient but with `line_item_measurements` instead of `measurements`. Top-level `quantity` + `unit` are still accepted but Instacart deprecated them in favour of `line_item_measurements`.
- **Returns:** `{products_link_url}`
- **Required scopes (internal):** `shoppable_links`

### `instacart.list_retailers`
- **HTTP:** `GET /idp/v1/retailers`
- **Schema:** `{postal_code*, country_code: enum[US, CA] default US}`
- **Returns:** `{retailers: [{retailer_id, name, logo_url, distance, address}]}`
- **Required scopes (internal):** `retailer_lookup`

## Scope options

IDP issues a single per-partner API key with no per-call scoping. The `required_scopes` here exist for Constellation's policy layer (so an agent can be allowed `shoppable_links` but not `retailer_lookup`), not Instacart's auth model.

The `retailer_key` picker on `create_recipe_page` does not depend on the agent's grant. The Grants UI resolver calls `list_retailers` with the operator's credentials as `platform/policy-editor`, so it works for an agent that only holds `shoppable_links`. If that lookup fails, the field falls back to free text.

| Scope (internal) | Capabilities |
|---|---|
| `shoppable_links` | `create_recipe_page`, `create_products_link_page` |
| `retailer_lookup` | `list_retailers` |

## Verify method

**Probe:** `instacart.list_retailers` with fixed params `postal_code=94103`, `country_code=US` (`GET /idp/v1/retailers`), run once through `probe_verify`. No other capability is tried. Instacart Connect has no `/me`-style endpoint, so a fixed San Francisco postal code keeps the probe independent of operator data.

**Credentials exercised:** the stored API key in `Authorization: Bearer`.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (key valid but Instacart Connect access not granted to the developer account).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** the fixed `94103/US` pair lives in `VERIFY_RETAILER_QUERY` in the adapter. Keep it a postal code Instacart always serves.

## Provider notes

- **No order placement, by design.** IDP's contract is *cart handoff* — the agent generates a `products_link_url`, the shopper completes checkout on Instacart. Sidesteps PCI scope and fraud liability.
- **Two link types, two capabilities.** `create_recipe_page` carries recipe metadata; `create_products_link_page` is a flat list. Both land on the same Instacart hosted landing page family but want different upstream payloads.
- **`ingredient` and `line_item` accept string-or-object.** A bare string is name-only; richer callers pass measurements, brand/health filters, and UPC hints. Mirrors the `emails`/`phones` shape in `connector-google-contacts`.
- **`health_filters` left as free-text strings** rather than a closed enum because Instacart adds values over time (`ORGANIC`, `GLUTEN_FREE`, `FAT_FREE`, `VEGAN`, `KOSHER`, `SUGAR_FREE`, `LOW_FAT` documented; more land per release).
- **API surface is three endpoints.** The IDP reference (checked 2026-10) lists only create recipe page, create shopping list page, and get nearby retailers. Key creation, rotation and revocation are dashboard-only. Instacart Connect (carts, orders, fulfillment, webhooks) needs a separate partnership and credentials and is out of scope.
- **`landing_page_configuration` is allowlist-filtered.** Unknown keys are dropped server-side; the adapter pre-filters to the two documented keys, `partner_linkback_url` and `enable_pantry_items` (pantry items work only on recipe pages).
- **`retailer_id` is normalized.** Instacart returns `retailer_key`; the adapter renames to `retailer_id` for consistency with the rest of the surface.
- **No token refresh.** IDP keys are static; rotation is dashboard-only.
- **US/CA only.** Retailer coverage limited to US ZIP and Canadian postal codes as of 2026-05.

## Open questions

- **Register the provider in `providers.go`.** Connector code, tests, and Docker build are shipped; the backend provider entry is the missing piece. Follow-up.
- **Webhooks for order status.** Available on Instacart **Connect** (partnership-gated), not IDP. Not in scope here; tracked in `specs/service-integrations-TO-BUILD.md`.
- **Cart inspection post-link-creation.** Once the user lands on Instacart, Constellation has no visibility — by design. Re-evaluate if Connect access opens up.
- **`environment` as a credential vs parameter.** Currently a credential field. Multi-environment users (rare for IDP) would need two connector installs. Could move to a parameter; defer unless requested.
