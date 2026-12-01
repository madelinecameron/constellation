# eBay Connector Spec

**Provider ID:** `ebay`
**Category:** `CategoryMarketing`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** V=5 E=5 M=5 (Σ=15) — user listings + orders; broad seller audience the agent can manage end-to-end
**Status:** Spec draft — 2026-05-29

## Summary
Manage the seller's eBay business: search and browse the catalog, inspect inventory items and offers, list and update items, read and fulfill orders, message buyers, and look up seller account state. Covers the eBay REST APIs a seller's user token can reach: Sell (Inventory, Fulfillment, Account v1 and v2, Finances, Marketing, Analytics, Metadata, Negotiation, Recommendation, Feed, Stores), Buy (Browse), Commerce (Identity, Taxonomy, Catalog, Charity, Translation, Media, Message, Feedback, Notification), and Post-Order (cancellations, returns, inquiries, cases). See "Not covered" for what is left out and why.

## Provider config

```go
"ebay": {
    ID:              "ebay",
    DisplayName:     "eBay",
    Description:     "Manage eBay listings, inventory, offers, orders, and buyer messaging via the Sell APIs",
    Category:        CategoryMarketing,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://auth.ebay.com/oauth2/authorize",
    TokenURL:        "https://api.ebay.com/identity/v1/oauth2/token",
    ClientIDEnv:     "EBAY_CLIENT_ID",
    ClientSecretEnv: "EBAY_CLIENT_SECRET",
    // eBay separates production and sandbox completely (auth.sandbox.ebay.com
    // / api.sandbox.ebay.com). Spec targets production; sandbox is a separate
    // provider config if/when we need it.
},
```

## Auth setup (operator notes)

1. Sign in at https://developer.ebay.com → **My Account → Application Keysets**.
2. Create a **Production** keyset (do not use Sandbox keys with the production URLs above; they're separate environments).
3. Set the OAuth **redirect URI** (eBay calls this "Auth Accepted URL") to `https://<constellation-host>/v1/integrations/ebay/connect/callback`. The redirect URI must be HTTPS and must be added on the keyset's **User Tokens** page or eBay refuses the consent screen.
4. Populate `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET` from the keyset.
5. **Scope grants are per-API-area.** eBay's scopes are long URI strings like `https://api.ebay.com/oauth/api_scope/sell.inventory`. The operator (during the consent flow) sees each requested scope. Request only what the agent will use; eBay rejects calls outside the granted set with `1001 invalid_token` (mappable to `ErrBadRequest`).
6. **Sandbox vs production.** They share nothing — different users, different listings, different keys. Don't try to test against production. If sandbox is needed, ship a separate `ebay_sandbox` provider with `AuthorizeURL=https://auth.sandbox.ebay.com/oauth2/authorize` and `TokenURL=https://api.sandbox.ebay.com/identity/v1/oauth2/token`.
7. Send `X-EBAY-C-MARKETPLACE-ID: EBAY_US` (or the operator's marketplace, e.g. `EBAY_GB`, `EBAY_DE`) on every Sell/Browse call; marketplace defaults to US.

## Capabilities

### `ebay.get_me`
- **Description:** Identity of the OAuth'd seller account.
- **HTTP:** `GET https://apiz.ebay.com/commerce/identity/v1/user/`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/commerce.identity.readonly"]`
- **Returns:** `{ userId, username, accountType, registrationMarketplaceId, status, email }`

### `ebay.list_inventory_items`
- **Description:** Resolver feed for inventory items (the seller's SKUs).
- **HTTP:** `GET https://api.ebay.com/sell/inventory/v1/inventory_item?limit={limit}&offset={offset}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
      "offset": {"type": "integer", "minimum": 0, "default": 0}
    }
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory.readonly"]`
- **Returns:** `{ inventoryItems: [{sku, product: {title, brand, mpn, imageUrls}, availability: {shipToLocationAvailability: {quantity}}, condition}], total, size, href, next }`

### `ebay.get_inventory_item`
- **Description:** Product details, condition, and stock of one SKU; from ebay.list_inventory_items.
- **HTTP:** `GET https://api.ebay.com/sell/inventory/v1/inventory_item/{sku}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "inventory_item_sku": {
        "type": "string",
        "x-enum-from": "ebay.list_inventory_items",
        "x-enum-value-path": "$.inventoryItems[*].sku",
        "x-enum-label-path": "$.inventoryItems[*].product.title"
      }
    },
    "required": ["inventory_item_sku"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory.readonly"]`
- **Returns:** `{ sku, product: {title, description, aspects, brand, mpn, imageUrls}, availability, condition, conditionDescription, packageWeightAndSize }`

### `ebay.create_or_update_inventory_item`
- **Description:** Create or fully replace an inventory item by SKU. Omitted fields are cleared.
- **HTTP:** `PUT https://api.ebay.com/sell/inventory/v1/inventory_item/{sku}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "sku": {"type": "string", "description": "Seller's stable SKU (≤50 chars)"},
      "product": {
        "type": "object",
        "properties": {
          "title": {"type": "string", "maxLength": 80},
          "description": {"type": "string"},
          "aspects": {"type": "object", "additionalProperties": {"type": "array", "items": {"type": "string"}}, "description": "Item specifics, e.g. {Brand: ['Apple'], Color: ['Black']}"},
          "brand": {"type": "string"},
          "mpn": {"type": "string"},
          "imageUrls": {"type": "array", "items": {"type": "string", "format": "uri"}}
        },
        "required": ["title", "imageUrls"]
      },
      "condition": {"type": "string", "enum": ["NEW", "NEW_OTHER", "USED_EXCELLENT", "USED_VERY_GOOD", "USED_GOOD", "USED_ACCEPTABLE", "FOR_PARTS_OR_NOT_WORKING"]},
      "availability": {
        "type": "object",
        "properties": {
          "shipToLocationAvailability": {"type": "object", "properties": {"quantity": {"type": "integer", "minimum": 0}}}
        }
      },
      "packageWeightAndSize": {
        "type": "object",
        "properties": {
          "weight": {"type": "object", "properties": {"value": {"type": "number"}, "unit": {"type": "string", "enum": ["POUND", "KILOGRAM", "OUNCE", "GRAM"]}}},
          "dimensions": {"type": "object", "properties": {"length": {"type": "number"}, "width": {"type": "number"}, "height": {"type": "number"}, "unit": {"type": "string", "enum": ["INCH", "CENTIMETER", "FEET", "METER"]}}}
        }
      }
    },
    "required": ["sku", "product", "condition"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory"]`
- **Returns:** `{ sku }`

### `ebay.delete_inventory_item`
- **Description:** Delete a SKU, its unpublished offers, and its single-variation listings.
- **HTTP:** `DELETE https://api.ebay.com/sell/inventory/v1/inventory_item/{sku}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "inventory_item_sku": {
        "type": "string",
        "x-enum-from": "ebay.list_inventory_items",
        "x-enum-value-path": "$.inventoryItems[*].sku",
        "x-enum-label-path": "$.inventoryItems[*].product.title"
      }
    },
    "required": ["inventory_item_sku"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory"]`
- **Returns:** `{ ok: true }`

### `ebay.list_offers`
- **Description:** List offers (live or draft listings) for a SKU.
- **HTTP:** `GET https://api.ebay.com/sell/inventory/v1/offer?sku={sku}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "inventory_item_sku": {
        "type": "string",
        "x-enum-from": "ebay.list_inventory_items",
        "x-enum-value-path": "$.inventoryItems[*].sku",
        "x-enum-label-path": "$.inventoryItems[*].product.title",
        "x-enum-depends-on": []
      },
      "limit": {"type": "integer", "maximum": 100, "default": 50},
      "offset": {"type": "integer", "default": 0}
    },
    "required": ["inventory_item_sku"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory.readonly"]`
- **Returns:** `{ offers: [{offerId, sku, marketplaceId, format, listingId, status, pricingSummary: {price: {value, currency}}, listingDescription, categoryId}], total }`

### `ebay.create_offer`
- **Description:** Create a draft offer for an inventory item. ebay.publish_offer makes it live.
- **HTTP:** `POST https://api.ebay.com/sell/inventory/v1/offer`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "sku": {
        "type": "string",
        "x-enum-from": "ebay.list_inventory_items",
        "x-enum-value-path": "$.inventoryItems[*].sku",
        "x-enum-label-path": "$.inventoryItems[*].product.title"
      },
      "marketplaceId": {"type": "string", "enum": ["EBAY_US", "EBAY_GB", "EBAY_DE", "EBAY_FR", "EBAY_IT", "EBAY_ES", "EBAY_AU", "EBAY_CA"], "default": "EBAY_US"},
      "format": {"type": "string", "enum": ["FIXED_PRICE", "AUCTION"], "default": "FIXED_PRICE"},
      "availableQuantity": {"type": "integer", "minimum": 1},
      "categoryId": {"type": "string", "description": "eBay leaf category ID (resolved via taxonomy API; static for now)"},
      "listingDescription": {"type": "string"},
      "listingPolicies": {
        "type": "object",
        "properties": {
          "fulfillmentPolicyId": {"type": "string"},
          "paymentPolicyId": {"type": "string"},
          "returnPolicyId": {"type": "string"}
        },
        "required": ["fulfillmentPolicyId", "paymentPolicyId", "returnPolicyId"]
      },
      "pricingSummary": {
        "type": "object",
        "properties": {
          "price": {
            "type": "object",
            "properties": {
              "value": {"type": "string", "description": "Decimal as string, e.g. '24.99'"},
              "currency": {"type": "string", "enum": ["USD", "GBP", "EUR", "CAD", "AUD"]}
            },
            "required": ["value", "currency"]
          }
        }
      },
      "merchantLocationKey": {"type": "string", "description": "Identifies which seller location ships from"}
    },
    "required": ["sku", "marketplaceId", "format", "availableQuantity", "categoryId", "listingPolicies", "pricingSummary", "merchantLocationKey"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory"]`
- **Returns:** `{ offerId }`

### `ebay.publish_offer`
- **Description:** Publish a draft offer as a live eBay listing. Returns the listing ID.
- **HTTP:** `POST https://api.ebay.com/sell/inventory/v1/offer/{offerId}/publish`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "offer_id": {"type": "string"}
    },
    "required": ["offer_id"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory"]`
- **Returns:** `{ listingId }`

### `ebay.withdraw_offer`
- **Description:** End the live listing of a published offer. The offer is kept as unpublished.
- **HTTP:** `POST https://api.ebay.com/sell/inventory/v1/offer/{offerId}/withdraw`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "offer_id": {"type": "string"}
    },
    "required": ["offer_id"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory"]`
- **Returns:** `{ listingId, ok: true }`

### `ebay.list_orders`
- **Description:** List the seller's orders. Supports filtering by fulfillment status, creation date, and last modified date. A `_to` date needs its `_from` date. When both date ranges are set, eBay uses only the creation range.
- **HTTP:** `GET https://api.ebay.com/sell/fulfillment/v1/order?filter=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "order_status": {"type": "string", "enum": ["UNFULFILLED", "FULFILLED"]},
      "creation_date_from": {"type": "string", "format": "date-time"},
      "creation_date_to": {"type": "string", "format": "date-time"},
      "last_modified_date_from": {"type": "string", "format": "date-time"},
      "last_modified_date_to": {"type": "string", "format": "date-time"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
      "offset": {"type": "integer", "default": 0}
    }
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.fulfillment.readonly"]`
- **Returns:** `{ orders: [{orderId, creationDate, orderFulfillmentStatus, orderPaymentStatus, pricingSummary: {total: {value, currency}}, buyer: {username}, lineItems: [{sku, quantity, title}]}], total, next, prev }`

### `ebay.get_order`
- **Description:** Read full detail for one order (line items, shipping address, payments).
- **HTTP:** `GET https://api.ebay.com/sell/fulfillment/v1/order/{orderId}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "order_id": {
        "type": "string",
        "x-enum-from": "ebay.list_orders",
        "x-enum-value-path": "$.orders[*].orderId",
        "x-enum-label-path": "$.orders[*].orderId"
      }
    },
    "required": ["order_id"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.fulfillment.readonly"]`
- **Returns:** `{ orderId, creationDate, orderFulfillmentStatus, fulfillmentStartInstructions: [{shippingStep: {shipTo: {fullName, contactAddress}}}], lineItems, pricingSummary, payments, buyer: {username, email} }`

### `ebay.ship_order`
- **Description:** Mark order line items shipped with carrier and tracking number.
- **HTTP:** `POST https://api.ebay.com/sell/fulfillment/v1/order/{orderId}/shipping_fulfillment`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "order_id": {
        "type": "string",
        "x-enum-from": "ebay.list_orders",
        "x-enum-value-path": "$.orders[*].orderId",
        "x-enum-label-path": "$.orders[*].orderId"
      },
      "lineItems": {"type": "array", "items": {"type": "object", "properties": {"lineItemId": {"type": "string"}, "quantity": {"type": "integer"}}}},
      "shippedDate": {"type": "string", "format": "date-time"},
      "shippingCarrierCode": {"type": "string", "description": "USPS, UPS, FEDEX, DHL, etc."},
      "trackingNumber": {"type": "string"}
    },
    "required": ["order_id", "lineItems", "shippingCarrierCode", "trackingNumber"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.fulfillment"]`
- **Returns:** `{ fulfillmentId }`

### `ebay.issue_refund`
- **Description:** Refund a buyer in full or in part. Moves money and cannot be undone.
- **HTTP:** `POST https://api.ebay.com/sell/fulfillment/v1/order/{orderId}/issue_refund`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "order_id": {
        "type": "string",
        "x-enum-from": "ebay.list_orders",
        "x-enum-value-path": "$.orders[*].orderId",
        "x-enum-label-path": "$.orders[*].orderId"
      },
      "reasonForRefund": {"type": "string", "enum": ["BUYER_RETURN", "ITEM_NOT_AS_DESCRIBED", "ITEM_NOT_RECEIVED", "SHIPPING_DAMAGE", "OTHER"]},
      "comment": {"type": "string"},
      "refundItems": {"type": "array", "items": {"type": "object", "properties": {"lineItemId": {"type": "string"}, "refundAmount": {"type": "object", "properties": {"value": {"type": "string"}, "currency": {"type": "string"}}}}}},
      "totalAmount": {"type": "object", "properties": {"value": {"type": "string", "description": "Decimal as string"}, "currency": {"type": "string"}}}
    },
    "required": ["order_id", "reasonForRefund"]
  }
  ```
- **Optional:** `orderLevelRefundAmount` refunds the whole order in one amount.
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.finances"]` (eBay requires the finances scope for refunds)
- **Returns:** `{ refundId }`

### `ebay.browse_search`
- **Description:** Search the eBay catalog (public listings). Useful for competitive pricing or sourcing.
- **HTTP:** `GET https://api.ebay.com/buy/browse/v1/item_summary/search`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "q": {"type": "string", "description": "Free-text query"},
      "category_ids": {"type": "array", "items": {"type": "string"}},
      "filter": {"type": "string", "description": "Field filter expression, e.g. 'price:[10..100],conditions:{NEW}'"},
      "sort": {"type": "string", "enum": ["price", "-price", "newlyListed", "endingSoonest", "distance"], "default": "newlyListed"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
      "offset": {"type": "integer", "default": 0}
    },
    "required": ["q"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope"]`
- **Returns:** `{ total, itemSummaries: [{itemId, title, price: {value, currency}, condition, image: {imageUrl}, itemWebUrl, seller: {username}, shippingOptions}], next }`

### `ebay.browse_get_item`
- **Description:** Read full detail of a public listing.
- **HTTP:** `GET https://api.ebay.com/buy/browse/v1/item/{item_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "item_id": {"type": "string", "description": "Globally-unique item ID (starts with v1|)"},
      "fieldgroups": {"type": "string", "enum": ["PRODUCT", "ADDITIONAL_SELLER_DETAILS", "COMPACT"], "description": "Add detail set"}
    },
    "required": ["item_id"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope"]`
- **Returns:** `{ itemId, title, description, price, condition, seller, shippingOptions, itemLocation, itemWebUrl, image, additionalImages, estimatedAvailabilities }`

### `ebay.get_fulfillment_policies`
- **Description:** List the seller's shipping policies. ebay.create_offer needs one.
- **HTTP:** `GET https://api.ebay.com/sell/account/v1/fulfillment_policy?marketplace_id={marketplace_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "marketplace_id": {"type": "string", "enum": ["EBAY_US", "EBAY_GB", "EBAY_DE", "EBAY_FR", "EBAY_IT", "EBAY_ES", "EBAY_AU", "EBAY_CA"], "default": "EBAY_US"}
    }
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.account.readonly"]`
- **Returns:** `{ fulfillmentPolicies: [{fulfillmentPolicyId, name, marketplaceId, handlingTime, shippingOptions}] }`

### `ebay.get_payment_policies`
- **Description:** List the seller's payment policies. ebay.create_offer needs one.
- **HTTP:** `GET https://api.ebay.com/sell/account/v1/payment_policy?marketplace_id={marketplace_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "marketplace_id": {"type": "string", "enum": ["EBAY_US", "EBAY_GB", "EBAY_DE", "EBAY_FR", "EBAY_IT", "EBAY_ES", "EBAY_AU", "EBAY_CA"], "default": "EBAY_US"}
    }
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.account.readonly"]`
- **Returns:** `{ paymentPolicies: [{paymentPolicyId, name, marketplaceId, immediatePay, paymentMethods}] }`

### `ebay.get_return_policies`
- **Description:** List the seller's return policies.
- **HTTP:** `GET https://api.ebay.com/sell/account/v1/return_policy?marketplace_id={marketplace_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "marketplace_id": {"type": "string", "enum": ["EBAY_US", "EBAY_GB", "EBAY_DE", "EBAY_FR", "EBAY_IT", "EBAY_ES", "EBAY_AU", "EBAY_CA"], "default": "EBAY_US"}
    }
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.account.readonly"]`
- **Returns:** `{ returnPolicies: [{returnPolicyId, name, marketplaceId, returnsAccepted, returnPeriod, refundMethod}] }`

### `ebay.get_locations`
- **Description:** List the seller's inventory locations. ebay.create_offer needs a merchantLocationKey.
- **HTTP:** `GET https://api.ebay.com/sell/inventory/v1/location`
- **Parameter schema:** `{"type": "object", "properties": {"limit": {"type": "integer", "default": 50}, "offset": {"type": "integer", "default": 0}}}`
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope/sell.inventory.readonly"]`
- **Returns:** `{ locations: [{merchantLocationKey, name, location: {address: {city, stateOrProvince, country, postalCode}}, locationTypes}], total }`

### `ebay.get_taxonomy_category_suggestions`
- **Description:** Suggest a leaf category ID for a given product title (uses eBay's Taxonomy API).
- **HTTP:** `GET https://api.ebay.com/commerce/taxonomy/v1/category_tree/{categoryTreeId}/get_category_suggestions?q={q}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "category_tree_id": {"type": "string", "enum": ["0", "3", "77", "100", "186", "203", "205", "210"], "default": "0", "description": "0=US, 3=UK, 77=DE, 100=eBay Motors US, 186=IT, 203=AU, 205=ES, 210=CA"},
      "q": {"type": "string", "description": "Product title or description"}
    },
    "required": ["q"]
  }
  ```
- **Required scopes:** `["https://api.ebay.com/oauth/api_scope"]`
- **Returns:** `{ categorySuggestions: [{category: {categoryId, categoryName}, categoryTreeNodeAncestors: [{categoryName, categoryId}], relevancy}] }`

## Route-backed capabilities

Generated from `ROUTES` in `adapter.py` and `CAPABILITIES` in
`capabilities.py`. Each row is one REST call. Host is `api.ebay.com`
unless the HTTP column says otherwise. Scope names drop the
`https://api.ebay.com/oauth/api_scope/` prefix.

### Sell: Inventory

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.bulk_create_or_replace_inventory_items` | `POST /sell/inventory/v1/bulk_create_or_replace_inventory_item` | `sell.inventory` | yes | Create or replace up to 25 inventory items in one call. |
| `ebay.bulk_get_inventory_items` | `POST /sell/inventory/v1/bulk_get_inventory_item` | `sell.inventory.readonly` | no | Read up to 25 inventory items by SKU in one call. |
| `ebay.bulk_update_price_quantity` | `POST /sell/inventory/v1/bulk_update_price_quantity` | `sell.inventory` | yes | Update price and quantity for up to 25 SKUs and their offers. |
| `ebay.get_product_compatibility` | `GET /sell/inventory/v1/inventory_item/{inventory_item_sku}/product_compatibility` | `sell.inventory.readonly` | no | Read the parts compatibility list for an inventory item. |
| `ebay.create_or_replace_product_compatibility` | `PUT /sell/inventory/v1/inventory_item/{inventory_item_sku}/product_compatibility` | `sell.inventory` | yes | Create or replace the parts compatibility list for an inventory item. |
| `ebay.delete_product_compatibility` | `DELETE /sell/inventory/v1/inventory_item/{inventory_item_sku}/product_compatibility` | `sell.inventory` | yes | Delete the parts compatibility list for an inventory item. |
| `ebay.get_inventory_item_group` | `GET /sell/inventory/v1/inventory_item_group/{inventory_item_group_key}` | `sell.inventory.readonly` | no | Read a multi-variation inventory item group. |
| `ebay.create_or_replace_inventory_item_group` | `PUT /sell/inventory/v1/inventory_item_group/{inventory_item_group_key}` | `sell.inventory` | yes | Create or replace a multi-variation inventory item group (full replace). |
| `ebay.delete_inventory_item_group` | `DELETE /sell/inventory/v1/inventory_item_group/{inventory_item_group_key}` | `sell.inventory` | yes | Delete an inventory item group. Member items are kept. |
| `ebay.bulk_migrate_listings` | `POST /sell/inventory/v1/bulk_migrate_listing` | `sell.inventory` | yes | Convert up to 5 legacy listings into inventory items and offers. |
| `ebay.get_sku_location_mapping` | `GET /sell/inventory/v1/listing/{listing_id}/sku/{inventory_item_sku}/locations` | `sell.inventory.readonly` | no | Read the fulfillment locations mapped to a listing SKU. |
| `ebay.create_or_replace_sku_location_mapping` | `PUT /sell/inventory/v1/listing/{listing_id}/sku/{inventory_item_sku}/locations` | `sell.inventory` | yes | Map fulfillment locations to a listing SKU (full replace). |
| `ebay.delete_sku_location_mapping` | `DELETE /sell/inventory/v1/listing/{listing_id}/sku/{inventory_item_sku}/locations` | `sell.inventory` | yes | Remove all fulfillment location mappings from a listing SKU. |
| `ebay.bulk_create_offers` | `POST /sell/inventory/v1/bulk_create_offer` | `sell.inventory` | yes | Create up to 25 draft offers in one call. |
| `ebay.bulk_publish_offers` | `POST /sell/inventory/v1/bulk_publish_offer` | `sell.inventory` | yes | Publish up to 25 draft offers as live listings. |
| `ebay.get_offer` | `GET /sell/inventory/v1/offer/{offer_id}` | `sell.inventory.readonly` | no | Price, quantity, policies, and listing status of one offer. |
| `ebay.update_offer` | `PUT /sell/inventory/v1/offer/{offer_id}` | `sell.inventory` | yes | Replace an offer. Fields left out are cleared, so send the full offer. |
| `ebay.delete_offer` | `DELETE /sell/inventory/v1/offer/{offer_id}` | `sell.inventory` | yes | Delete an offer. A published offer also ends its listing. |
| `ebay.get_listing_fees` | `POST /sell/inventory/v1/offer/get_listing_fees` | `sell.inventory.readonly` | no | Estimate listing fees for up to 250 unpublished offers. |
| `ebay.publish_offer_by_inventory_item_group` | `POST /sell/inventory/v1/offer/publish_by_inventory_item_group` | `sell.inventory` | yes | Publish all offers of an inventory item group as one variation listing. |
| `ebay.withdraw_offer_by_inventory_item_group` | `POST /sell/inventory/v1/offer/withdraw_by_inventory_item_group` | `sell.inventory` | yes | End the variation listing of an inventory item group. |
| `ebay.get_location` | `GET /sell/inventory/v1/location/{merchant_location_key}` | `sell.inventory.readonly` | no | Address, hours, and status of one inventory location. |
| `ebay.create_location` | `POST /sell/inventory/v1/location/{merchant_location_key}` | `sell.inventory` | yes | Create an inventory location (warehouse, store, or fulfillment center). |
| `ebay.update_location` | `POST /sell/inventory/v1/location/{merchant_location_key}/update_location_details` | `sell.inventory` | yes | Update the details of an inventory location. |
| `ebay.delete_location` | `DELETE /sell/inventory/v1/location/{merchant_location_key}` | `sell.inventory` | yes | Delete an inventory location. Live listings stay but their offers can no longer be edited. |
| `ebay.disable_location` | `POST /sell/inventory/v1/location/{merchant_location_key}/disable` | `sell.inventory` | yes | Disable an inventory location so it no longer fulfills orders. |
| `ebay.enable_location` | `POST /sell/inventory/v1/location/{merchant_location_key}/enable` | `sell.inventory` | yes | Re-enable a disabled inventory location. |

### Sell: Account

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.create_fulfillment_policy` | `POST /sell/account/v1/fulfillment_policy/` | `sell.account` | yes | Create a fulfillment business policy to reference from offers. |
| `ebay.get_fulfillment_policy` | `GET /sell/account/v1/fulfillment_policy/{fulfillment_policy_id}` | `sell.account.readonly` | no | Read one fulfillment business policy by ID. |
| `ebay.get_fulfillment_policy_by_name` | `GET /sell/account/v1/fulfillment_policy/get_by_policy_name` | `sell.account.readonly` | no | Read one fulfillment business policy by its name. |
| `ebay.update_fulfillment_policy` | `PUT /sell/account/v1/fulfillment_policy/{fulfillment_policy_id}` | `sell.account` | yes | Replace a fulfillment business policy. Send the full policy. |
| `ebay.delete_fulfillment_policy` | `DELETE /sell/account/v1/fulfillment_policy/{fulfillment_policy_id}` | `sell.account` | yes | Delete a fulfillment business policy not used by any listing. |
| `ebay.create_payment_policy` | `POST /sell/account/v1/payment_policy` | `sell.account` | yes | Create a payment business policy to reference from offers. |
| `ebay.get_payment_policy` | `GET /sell/account/v1/payment_policy/{payment_policy_id}` | `sell.account.readonly` | no | Read one payment business policy by ID. |
| `ebay.get_payment_policy_by_name` | `GET /sell/account/v1/payment_policy/get_by_policy_name` | `sell.account.readonly` | no | Read one payment business policy by its name. |
| `ebay.update_payment_policy` | `PUT /sell/account/v1/payment_policy/{payment_policy_id}` | `sell.account` | yes | Replace a payment business policy. Send the full policy. |
| `ebay.delete_payment_policy` | `DELETE /sell/account/v1/payment_policy/{payment_policy_id}` | `sell.account` | yes | Delete a payment business policy not used by any listing. |
| `ebay.create_return_policy` | `POST /sell/account/v1/return_policy` | `sell.account` | yes | Create a return business policy to reference from offers. |
| `ebay.get_return_policy` | `GET /sell/account/v1/return_policy/{return_policy_id}` | `sell.account.readonly` | no | Read one return business policy by ID. |
| `ebay.get_return_policy_by_name` | `GET /sell/account/v1/return_policy/get_by_policy_name` | `sell.account.readonly` | no | Read one return business policy by its name. |
| `ebay.update_return_policy` | `PUT /sell/account/v1/return_policy/{return_policy_id}` | `sell.account` | yes | Replace a return business policy. Send the full policy. |
| `ebay.delete_return_policy` | `DELETE /sell/account/v1/return_policy/{return_policy_id}` | `sell.account` | yes | Delete a return business policy not used by any listing. |
| `ebay.list_custom_policies` | `GET /sell/account/v1/custom_policy/` | `sell.account.readonly` | no | List the seller's custom policies (product compliance and takeback). |
| `ebay.get_custom_policy` | `GET /sell/account/v1/custom_policy/{custom_policy_id}` | `sell.account.readonly` | no | Read the name, label, and description of one custom policy. |
| `ebay.create_custom_policy` | `POST /sell/account/v1/custom_policy/` | `sell.account` | yes | Create a custom policy (product compliance or takeback). |
| `ebay.update_custom_policy` | `PUT /sell/account/v1/custom_policy/{custom_policy_id}` | `sell.account` | yes | Replace the name, label, and terms of a custom policy. |
| `ebay.get_payments_program` | `GET /sell/account/v1/payments_program/{marketplace_id}/{payments_program_type}` | `sell.account.readonly` | no | Read whether the seller is opted in to eBay managed payments. |
| `ebay.get_payments_program_onboarding` | `GET /sell/account/v1/payments_program/{marketplace_id}/{payments_program_type}/onboarding` | `sell.account.readonly` | no | Read the seller's onboarding status for eBay managed payments. |
| `ebay.get_privileges` | `GET /sell/account/v1/privilege` | `sell.account.readonly` | no | Read the seller's selling limits and registration status. |
| `ebay.get_opted_in_programs` | `GET /sell/account/v1/program/get_opted_in_programs` | `sell.account.readonly` | no | List the seller programs the account is opted in to. |
| `ebay.opt_in_to_program` | `POST /sell/account/v1/program/opt_in` | `sell.account` | yes | Opt the seller in to a seller program. |
| `ebay.opt_out_of_program` | `POST /sell/account/v1/program/opt_out` | `sell.account` | yes | Opt the seller out of a seller program. |
| `ebay.get_rate_tables` | `GET /sell/account/v1/rate_table` | `sell.account.readonly` | no | List the seller's shipping rate tables. |
| `ebay.list_sales_taxes` | `GET /sell/account/v1/sales_tax` | `sell.account.readonly` | no | List the seller's sales tax table for a country. |
| `ebay.get_sales_tax` | `GET /sell/account/v1/sales_tax/{country_code}/{jurisdiction_id}` | `sell.account.readonly` | no | Read the sales tax rate for one tax jurisdiction. |
| `ebay.create_or_replace_sales_tax` | `PUT /sell/account/v1/sales_tax/{country_code}/{jurisdiction_id}` | `sell.account` | yes | Set the sales tax rate for one tax jurisdiction. |
| `ebay.delete_sales_tax` | `DELETE /sell/account/v1/sales_tax/{country_code}/{jurisdiction_id}` | `sell.account` | yes | Remove the sales tax rate for one tax jurisdiction. |
| `ebay.bulk_create_or_replace_sales_tax` | `POST /sell/account/v1/bulk_create_or_replace_sales_tax` | `sell.account` | yes | Set sales tax rates for many jurisdictions in one call. |
| `ebay.get_selling_subscriptions` | `GET /sell/account/v1/subscription` | `sell.account.readonly` | no | List the seller's eBay Store and other selling subscriptions. |
| `ebay.get_kyc` | `GET /sell/account/v1/kyc` | `sell.account.readonly` | no | List Know Your Customer checks the seller must complete. |
| `ebay.get_advertising_eligibility` | `GET /sell/account/v1/advertising_eligibility` | `sell.account.readonly` | no | Check the seller's eligibility for eBay advertising programs. |
| `ebay.get_rate_table` | `GET /sell/account/v2/rate_table/{rate_table_id}` | `sell.account.readonly` | no | Read one shipping rate table with its rates. |
| `ebay.update_rate_table_shipping_cost` | `POST /sell/account/v2/rate_table/{rate_table_id}/update_shipping_cost` | `sell.account` | yes | Change shipping and additional costs of rates in a rate table. |
| `ebay.get_payout_settings` | `GET /sell/account/v2/payout_settings` | `sell.finances` | no | Read the split-payout instruments and percentages (mainland China sellers). |
| `ebay.update_payout_percentage` | `POST /sell/account/v2/payout_settings/update_percentage` | `sell.finances` | yes | Change how payouts split between instruments (mainland China sellers). |
| `ebay.get_combined_shipping_rules` | `GET /sell/account/v2/combined_shipping_rules` | `sell.account.readonly` | no | List the seller's combined shipping rules (calculated, flat, promotional). |
| `ebay.create_calculated_shipping_rules` | `POST /sell/account/v2/combined_shipping_rules/create_calculated_shipping_rules` | `sell.account` | yes | Create combined shipping rules for calculated shipping listings. |
| `ebay.update_calculated_shipping_rules` | `POST /sell/account/v2/combined_shipping_rules/update_calculated_shipping_rules` | `sell.account` | yes | Update combined shipping rules for calculated shipping listings. |
| `ebay.create_flat_shipping_rules` | `POST /sell/account/v2/combined_shipping_rules/create_flat_shipping_rules` | `sell.account` | yes | Create flat-rate combined shipping rules. |
| `ebay.update_flat_shipping_rules` | `POST /sell/account/v2/combined_shipping_rules/update_flat_shipping_rules` | `sell.account` | yes | Update flat-rate combined shipping rules. |
| `ebay.create_promotional_shipping_rule` | `POST /sell/account/v2/combined_shipping_rules/create_promotional_shipping_rule` | `sell.account` | yes | Create a promotional shipping discount rule for combined orders. |
| `ebay.update_promotional_shipping_rule` | `POST /sell/account/v2/combined_shipping_rules/update_promotional_shipping_rule` | `sell.account` | yes | Update the promotional shipping discount rule for combined orders. |
| `ebay.update_combined_payments` | `POST /sell/account/v2/combined_shipping_rules/update_combined_payments` | `sell.account` | yes | Set how long unpaid orders can be combined into one payment. |
| `ebay.get_user_preferences` | `GET /sell/account/v2/user_preferences` | `sell.account.readonly` | no | Read the seller's selling preferences for a marketplace. |
| `ebay.set_user_preferences` | `PATCH /sell/account/v2/user_preferences` | `sell.account` | yes | Change one or more of the seller's selling preferences. |

### Sell: Payment disputes

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.list_payment_disputes` | `GET apiz.ebay.com /sell/fulfillment/v1/payment_dispute_summary` | `sell.payment.dispute` | no | List payment disputes filed against the seller. |
| `ebay.get_payment_dispute` | `GET apiz.ebay.com /sell/fulfillment/v1/payment_dispute/{payment_dispute_id}` | `sell.payment.dispute` | no | Read full detail of one payment dispute. |
| `ebay.get_payment_dispute_activities` | `GET apiz.ebay.com /sell/fulfillment/v1/payment_dispute/{payment_dispute_id}/activity` | `sell.payment.dispute` | no | List the activity history of a payment dispute. |
| `ebay.accept_payment_dispute` | `POST apiz.ebay.com /sell/fulfillment/v1/payment_dispute/{payment_dispute_id}/accept` | `sell.payment.dispute` | yes | Accept a payment dispute. The buyer keeps the refund; this is final. |
| `ebay.contest_payment_dispute` | `POST apiz.ebay.com /sell/fulfillment/v1/payment_dispute/{payment_dispute_id}/contest` | `sell.payment.dispute` | yes | Contest a payment dispute after adding evidence. |
| `ebay.add_payment_dispute_evidence` | `POST apiz.ebay.com /sell/fulfillment/v1/payment_dispute/{payment_dispute_id}/add_evidence` | `sell.payment.dispute` | yes | Attach an evidence set to a payment dispute. |
| `ebay.update_payment_dispute_evidence` | `POST apiz.ebay.com /sell/fulfillment/v1/payment_dispute/{payment_dispute_id}/update_evidence` | `sell.payment.dispute` | yes | Add files to an existing evidence set of a payment dispute. |

### Sell: Fulfillment

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.list_shipping_fulfillments` | `GET /sell/fulfillment/v1/order/{order_id}/shipping_fulfillment` | `sell.fulfillment.readonly` | no | List the shipping fulfillments (packages and tracking) of an order. |
| `ebay.get_shipping_fulfillment` | `GET /sell/fulfillment/v1/order/{order_id}/shipping_fulfillment/{fulfillment_id}` | `sell.fulfillment.readonly` | no | Read one shipping fulfillment of an order. |

### Sell: Finances

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.list_transactions` | `GET apiz.ebay.com /sell/finances/v1/transaction` | `sell.finances` | no | List monetary transactions: sales, refunds, credits, fees, and more. |
| `ebay.get_transaction_summary` | `GET apiz.ebay.com /sell/finances/v1/transaction_summary` | `sell.finances` | no | Summarize transaction totals by type for a filter. |
| `ebay.list_payouts` | `GET apiz.ebay.com /sell/finances/v1/payout` | `sell.finances` | no | List payouts sent to the seller's bank account. |
| `ebay.get_payout` | `GET apiz.ebay.com /sell/finances/v1/payout/{payout_id}` | `sell.finances` | no | Amount, status, bank account, and date of one payout. |
| `ebay.get_payout_summary` | `GET apiz.ebay.com /sell/finances/v1/payout_summary` | `sell.finances` | no | Summarize payout count and total amount for a filter. |
| `ebay.get_seller_funds_summary` | `GET apiz.ebay.com /sell/finances/v1/seller_funds_summary` | `sell.finances` | no | Read the seller's available, processing, and on-hold funds. |
| `ebay.get_transfer` | `GET apiz.ebay.com /sell/finances/v1/transfer/{transfer_id}` | `sell.finances` | no | Read one transfer (a reimbursement charge to the seller). |
| `ebay.list_billing_activities` | `GET apiz.ebay.com /sell/finances/v1/billing_activity` | `sell.finances` | no | List billing activities such as fees and charges. |
| `ebay.list_order_earnings` | `GET apiz.ebay.com /sell/finances/v1/order_earnings` | `sell.finances.earnings.read` | no | List order-level earnings: gross, expenses, refunds, and net. |
| `ebay.get_order_earnings` | `GET apiz.ebay.com /sell/finances/v1/order_earnings/{order_id}` | `sell.finances.earnings.read` | no | Read the earnings breakdown of one order. |
| `ebay.get_order_earnings_summary` | `GET apiz.ebay.com /sell/finances/v1/order_earnings_summary` | `sell.finances.earnings.read` | no | Summarize order earnings totals for a filter. |

### Sell: Marketing

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.list_campaigns` | `GET /sell/marketing/v1/ad_campaign` | `sell.marketing.readonly` | no | List Promoted Listings campaigns. |
| `ebay.get_campaign` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}` | `sell.marketing.readonly` | no | Campaign status, budget, funding model, and criteria. |
| `ebay.get_campaign_by_name` | `GET /sell/marketing/v1/ad_campaign/get_campaign_by_name` | `sell.marketing.readonly` | no | Read one campaign by its name. |
| `ebay.find_campaign_by_ad_reference` | `GET /sell/marketing/v1/ad_campaign/find_campaign_by_ad_reference` | `sell.marketing.readonly` | no | Find the campaigns that promote a listing or SKU. |
| `ebay.create_campaign` | `POST /sell/marketing/v1/ad_campaign` | `sell.marketing` | yes | Create a Promoted Listings campaign. Ads cost money once it runs. |
| `ebay.clone_campaign` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/clone` | `sell.marketing` | yes | Copy an ended campaign into a new campaign. |
| `ebay.delete_campaign` | `DELETE /sell/marketing/v1/ad_campaign/{campaign_id}` | `sell.marketing` | yes | Delete an ended campaign. |
| `ebay.end_campaign` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/end` | `sell.marketing` | yes | End a running or paused campaign. It cannot be restarted. |
| `ebay.pause_campaign` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/pause` | `sell.marketing` | yes | Pause a running campaign. |
| `ebay.resume_campaign` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/resume` | `sell.marketing` | yes | Resume a paused campaign. |
| `ebay.update_campaign_identification` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/update_campaign_identification` | `sell.marketing` | yes | Rename a campaign or change its start and end dates. |
| `ebay.update_campaign_budget` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/update_campaign_budget` | `sell.marketing` | yes | Change the daily budget of a cost-per-click campaign. |
| `ebay.update_ad_rate_strategy` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/update_ad_rate_strategy` | `sell.marketing` | yes | Change the ad rate strategy of a cost-per-sale campaign. |
| `ebay.update_bidding_strategy` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/update_bidding_strategy` | `sell.marketing` | yes | Change the bidding strategy of a cost-per-click campaign. |
| `ebay.suggest_budget` | `GET /sell/marketing/v1/ad_campaign/suggest_budget` | `sell.marketing` | no | Get eBay's suggested daily budget for a new cost-per-click campaign. |
| `ebay.suggest_items` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}/suggest_items` | `sell.marketing` | no | Get listings eBay suggests adding to a campaign. |
| `ebay.suggest_max_cpc` | `POST /sell/marketing/v1/ad_campaign/suggest_max_cpc` | `sell.marketing` | no | Get suggested maximum cost-per-click bids for listings. |
| `ebay.list_ads` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}/ad` | `sell.marketing.readonly` | no | List the ads in a campaign. |
| `ebay.get_ad` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}/ad/{ad_id}` | `sell.marketing.readonly` | no | Read one ad in a campaign. |
| `ebay.create_ad` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/ad` | `sell.marketing` | yes | Promote a listing in a campaign. |
| `ebay.create_ads_by_inventory_reference` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/create_ads_by_inventory_reference` | `sell.marketing` | yes | Promote a SKU or item group in a campaign. |
| `ebay.delete_ad` | `DELETE /sell/marketing/v1/ad_campaign/{campaign_id}/ad/{ad_id}` | `sell.marketing` | yes | Remove an ad from a campaign. |
| `ebay.delete_ads_by_inventory_reference` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/delete_ads_by_inventory_reference` | `sell.marketing` | yes | Remove the ads for a SKU or item group from a campaign. |
| `ebay.get_ads_by_inventory_reference` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}/get_ads_by_inventory_reference` | `sell.marketing.readonly` | no | Read the ads for a SKU or item group in a campaign. |
| `ebay.update_ad_bid` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/ad/{ad_id}/update_bid` | `sell.marketing` | yes | Change the ad rate of one ad. |
| `ebay.bulk_create_ads_by_inventory_reference` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_create_ads_by_inventory_reference` | `sell.marketing` | yes | Promote up to 500 SKUs or item groups in a campaign. |
| `ebay.bulk_create_ads_by_listing_id` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_create_ads_by_listing_id` | `sell.marketing` | yes | Promote up to 500 listings in a campaign. |
| `ebay.bulk_delete_ads_by_inventory_reference` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_delete_ads_by_inventory_reference` | `sell.marketing` | yes | Remove up to 500 SKU or item group ads from a campaign. |
| `ebay.bulk_delete_ads_by_listing_id` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_delete_ads_by_listing_id` | `sell.marketing` | yes | Remove up to 500 listing ads from a campaign. |
| `ebay.bulk_update_ads_bid_by_inventory_reference` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_update_ads_bid_by_inventory_reference` | `sell.marketing` | yes | Change the ad rate of up to 500 SKU or item group ads. |
| `ebay.bulk_update_ads_bid_by_listing_id` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_update_ads_bid_by_listing_id` | `sell.marketing` | yes | Change the ad rate of up to 500 listing ads. |
| `ebay.bulk_update_ads_status` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_update_ads_status` | `sell.marketing` | yes | Change the status of up to 500 ads by ad ID. |
| `ebay.bulk_update_ads_status_by_listing_id` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_update_ads_status_by_listing_id` | `sell.marketing` | yes | Change the status of up to 500 ads by listing ID. |
| `ebay.list_ad_groups` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}/ad_group` | `sell.marketing.readonly` | no | List the ad groups in a cost-per-click campaign. |
| `ebay.get_ad_group` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}/ad_group/{ad_group_id}` | `sell.marketing.readonly` | no | Name, status, and default bid of one ad group in a campaign. |
| `ebay.create_ad_group` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/ad_group` | `sell.marketing` | yes | Create an ad group in a cost-per-click campaign. |
| `ebay.update_ad_group` | `PUT /sell/marketing/v1/ad_campaign/{campaign_id}/ad_group/{ad_group_id}` | `sell.marketing` | yes | Rename an ad group or change its status or default bid. |
| `ebay.suggest_bids` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/ad_group/{ad_group_id}/suggest_bids` | `sell.marketing` | no | Get suggested bids for keywords in an ad group. |
| `ebay.suggest_keywords` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/ad_group/{ad_group_id}/suggest_keywords` | `sell.marketing` | no | Get keyword suggestions for an ad group. |
| `ebay.list_keywords` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}/keyword` | `sell.marketing.readonly` | no | List the keywords in a campaign. |
| `ebay.get_keyword` | `GET /sell/marketing/v1/ad_campaign/{campaign_id}/keyword/{keyword_id}` | `sell.marketing.readonly` | no | Read one keyword in a campaign. |
| `ebay.create_keyword` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/keyword` | `sell.marketing` | yes | Add a keyword to an ad group. |
| `ebay.update_keyword` | `PUT /sell/marketing/v1/ad_campaign/{campaign_id}/keyword/{keyword_id}` | `sell.marketing` | yes | Change the bid or status of a keyword. |
| `ebay.bulk_create_keywords` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_create_keyword` | `sell.marketing` | yes | Add up to 500 keywords to a campaign. |
| `ebay.bulk_update_keywords` | `POST /sell/marketing/v1/ad_campaign/{campaign_id}/bulk_update_keyword` | `sell.marketing` | yes | Change the bid or status of up to 500 keywords. |
| `ebay.list_negative_keywords` | `GET /sell/marketing/v1/negative_keyword` | `sell.marketing.readonly` | no | List keywords that block ads from showing in priority strategy campaigns. |
| `ebay.get_negative_keyword` | `GET /sell/marketing/v1/negative_keyword/{negative_keyword_id}` | `sell.marketing.readonly` | no | Text, match type, and status of one negative keyword. |
| `ebay.create_negative_keyword` | `POST /sell/marketing/v1/negative_keyword` | `sell.marketing` | yes | Add a negative keyword to a campaign or ad group. |
| `ebay.update_negative_keyword` | `PUT /sell/marketing/v1/negative_keyword/{negative_keyword_id}` | `sell.marketing` | yes | Change the status of a negative keyword. |
| `ebay.bulk_create_negative_keywords` | `POST /sell/marketing/v1/bulk_create_negative_keyword` | `sell.marketing` | yes | Add up to 500 negative keywords. |
| `ebay.bulk_update_negative_keywords` | `POST /sell/marketing/v1/bulk_update_negative_keyword` | `sell.marketing` | yes | Change the status of up to 500 negative keywords. |
| `ebay.get_ad_report_metadata` | `GET /sell/marketing/v1/ad_report_metadata` | `api_scope` | no | List the ad report types with their dimensions and metrics. |
| `ebay.get_ad_report_metadata_for_type` | `GET /sell/marketing/v1/ad_report_metadata/{report_type}` | `api_scope` | no | Read the dimensions and metrics of one ad report type. |
| `ebay.list_ad_report_tasks` | `GET /sell/marketing/v1/ad_report_task` | `sell.marketing` | no | List ad report tasks and their status. |
| `ebay.create_ad_report_task` | `POST /sell/marketing/v1/ad_report_task` | `sell.marketing` | yes | Request an ad performance report. The task ID is returned as resourceId. |
| `ebay.get_ad_report_task` | `GET /sell/marketing/v1/ad_report_task/{report_task_id}` | `sell.marketing` | no | Read one ad report task, including its report download link. |
| `ebay.delete_ad_report_task` | `DELETE /sell/marketing/v1/ad_report_task/{report_task_id}` | `sell.marketing` | yes | Delete an ad report task and the report it produced. |
| `ebay.list_promotions` | `GET /sell/marketing/v1/promotion` | `sell.marketing.readonly` | no | List the seller's discount promotions. |
| `ebay.get_promotion_listing_set` | `GET /sell/marketing/v1/promotion/{promotion_id}/get_listing_set` | `sell.marketing` | no | List the listings included in a promotion. |
| `ebay.pause_promotion` | `POST /sell/marketing/v1/promotion/{promotion_id}/pause` | `sell.marketing` | yes | Pause a running promotion. |
| `ebay.resume_promotion` | `POST /sell/marketing/v1/promotion/{promotion_id}/resume` | `sell.marketing` | yes | Resume a paused promotion. |
| `ebay.list_promotion_reports` | `GET /sell/marketing/v1/promotion_report` | `sell.marketing.readonly` | no | List per-promotion performance reports. |
| `ebay.get_promotion_summary_report` | `GET /sell/marketing/v1/promotion_summary_report` | `sell.marketing.readonly` | no | Read the summary performance report for all promotions. |
| `ebay.create_item_promotion` | `POST /sell/marketing/v1/item_promotion` | `sell.marketing` | yes | Create a threshold, volume, or coded coupon promotion. |
| `ebay.get_item_promotion` | `GET /sell/marketing/v1/item_promotion/{promotion_id}` | `sell.marketing.readonly` | no | Read one threshold, volume, or coded coupon promotion. |
| `ebay.update_item_promotion` | `PUT /sell/marketing/v1/item_promotion/{promotion_id}` | `sell.marketing` | yes | Replace a threshold, volume, or coded coupon promotion. |
| `ebay.delete_item_promotion` | `DELETE /sell/marketing/v1/item_promotion/{promotion_id}` | `sell.marketing` | yes | Delete a threshold, volume, or coded coupon promotion. |
| `ebay.create_item_price_markdown_promotion` | `POST /sell/marketing/v1/item_price_markdown` | `sell.marketing` | yes | Create a markdown sale that lowers listing prices. |
| `ebay.get_item_price_markdown_promotion` | `GET /sell/marketing/v1/item_price_markdown/{promotion_id}` | `sell.marketing` | no | Discount, dates, and selected listings of one markdown sale. |
| `ebay.update_item_price_markdown_promotion` | `PUT /sell/marketing/v1/item_price_markdown/{promotion_id}` | `sell.marketing` | yes | Replace a markdown sale. |
| `ebay.delete_item_price_markdown_promotion` | `DELETE /sell/marketing/v1/item_price_markdown/{promotion_id}` | `sell.marketing` | yes | Delete a markdown sale. Running sales must be ended first. |
| `ebay.list_email_campaigns` | `GET /sell/marketing/v1/email_campaign` | `sell.marketing` | no | List the seller's eBay Store email campaigns. |
| `ebay.get_email_campaign` | `GET /sell/marketing/v1/email_campaign/{email_campaign_id}` | `sell.marketing` | no | Subject, audience, status, and schedule of one email campaign. |
| `ebay.create_email_campaign` | `POST /sell/marketing/v1/email_campaign` | `sell.marketing` | yes | Create an email campaign to the seller's Store subscribers. |
| `ebay.update_email_campaign` | `PUT /sell/marketing/v1/email_campaign/{email_campaign_id}` | `sell.marketing` | yes | Update an email campaign that has not been sent. |
| `ebay.delete_email_campaign` | `DELETE /sell/marketing/v1/email_campaign/{email_campaign_id}` | `sell.marketing` | yes | Delete an email campaign; ID from ebay.list_email_campaigns. |
| `ebay.get_email_campaign_audiences` | `GET /sell/marketing/v1/email_campaign/audience` | `sell.marketing` | no | List the subscriber audiences available for an email campaign type. |
| `ebay.get_email_preview` | `GET /sell/marketing/v1/email_campaign/{email_campaign_id}/email_preview` | `sell.marketing` | no | Render the HTML preview of an email campaign. |
| `ebay.get_email_report` | `GET /sell/marketing/v1/email_campaign/report` | `sell.marketing` | no | Read email campaign performance for a date range. |

### Sell: Analytics

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.get_customer_service_metric` | `GET /sell/analytics/v1/customer_service_metric/{customer_service_metric_type}/{evaluation_type}` | `sell.analytics.readonly` | no | Read the seller's customer service metric rating against peers. |
| `ebay.list_seller_standards_profiles` | `GET /sell/analytics/v1/seller_standards_profile` | `sell.analytics.readonly` | no | List the seller's standards profiles (Top Rated, Above Standard, etc.). |
| `ebay.get_seller_standards_profile` | `GET /sell/analytics/v1/seller_standards_profile/{program}/{cycle}` | `sell.analytics.readonly` | no | Read one seller standards profile for a program and cycle. |
| `ebay.get_traffic_report` | `GET /sell/analytics/v1/traffic_report` | `sell.analytics.readonly` | no | Read listing traffic: impressions, page views, and conversion. |

### Sell: Recommendation

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.find_listing_recommendations` | `POST /sell/recommendation/v1/find` | `sell.inventory` | no | Get eBay's ad rate recommendations for the seller's listings. |

### Sell: Negotiation

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.find_eligible_items` | `GET /sell/negotiation/v1/find_eligible_items` | `sell.inventory.readonly` | no | List listings with interested buyers who can receive a seller offer. |
| `ebay.send_offer_to_interested_buyers` | `POST /sell/negotiation/v1/send_offer_to_interested_buyers` | `sell.inventory` | yes | Send a discount offer to buyers watching a listing. |

### Sell: Metadata

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.get_marketplace_automotive_parts_compatibility_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_automotive_parts_compatibility_policies` | `api_scope` | no | List how parts compatibility can be listed in each category. |
| `ebay.get_marketplace_category_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_category_policies` | `api_scope` | no | List category-level listing rules. |
| `ebay.get_marketplace_classified_ad_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_classified_ad_policies` | `api_scope` | no | List classified ad rules per category. |
| `ebay.get_marketplace_currencies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_currencies` | `api_scope` | no | Read the default currency of a marketplace. |
| `ebay.get_marketplace_extended_producer_responsibility_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_extended_producer_responsibility_policies` | `api_scope` | no | List extended producer responsibility rules per category. |
| `ebay.get_marketplace_hazardous_materials_labels` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_hazardous_materials_labels` | `api_scope` | no | List hazardous materials signal words, statements, and pictograms. |
| `ebay.get_marketplace_item_condition_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_item_condition_policies` | `api_scope` | no | List the item conditions allowed per category. |
| `ebay.get_marketplace_listing_structure_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_listing_structure_policies` | `api_scope` | no | List whether categories allow multi-variation listings. |
| `ebay.get_marketplace_listing_type_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_listing_type_policies` | `api_scope` | no | List allowed listing formats and durations. |
| `ebay.get_marketplace_motors_listing_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_motors_listing_policies` | `api_scope` | no | List eBay Motors listing rules per category. |
| `ebay.get_marketplace_negotiated_price_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_negotiated_price_policies` | `api_scope` | no | List Best Offer support per category. |
| `ebay.get_marketplace_product_safety_labels` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_product_safety_labels` | `api_scope` | no | List product safety pictograms and statements. |
| `ebay.get_marketplace_regulatory_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_regulatory_policies` | `api_scope` | no | List regulatory requirements per category. |
| `ebay.get_marketplace_return_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_return_policies` | `api_scope` | no | List whether categories require a return policy. |
| `ebay.get_marketplace_shipping_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_shipping_policies` | `api_scope` | no | List shipping rules per category. |
| `ebay.get_marketplace_site_visibility_policies` | `GET /sell/metadata/v1/marketplace/{marketplace_id}/get_site_visibility_policies` | `api_scope` | no | List international site visibility rules per category. |
| `ebay.get_exclude_shipping_locations` | `GET /sell/metadata/v1/shipping/marketplace/{marketplace_id}/get_exclude_shipping_locations` | `api_scope` | no | List regions a seller can exclude from shipping. |
| `ebay.get_handling_times` | `GET /sell/metadata/v1/shipping/marketplace/{marketplace_id}/get_handling_times` | `api_scope` | no | List the handling times a marketplace supports. |
| `ebay.get_shipping_carriers` | `GET /sell/metadata/v1/shipping/marketplace/{marketplace_id}/get_shipping_carriers` | `api_scope` | no | List the shipping carriers a marketplace supports. |
| `ebay.get_shipping_locations` | `GET /sell/metadata/v1/shipping/marketplace/{marketplace_id}/get_shipping_locations` | `api_scope` | no | List the shipping regions and countries a marketplace supports. |
| `ebay.get_shipping_services` | `GET /sell/metadata/v1/shipping/marketplace/{marketplace_id}/get_shipping_services` | `api_scope` | no | List the shipping services a marketplace supports. |
| `ebay.get_sales_tax_jurisdictions` | `GET /sell/metadata/v1/country/{country_code}/sales_tax_jurisdiction` | `api_scope` | no | List the sales tax jurisdictions (states, provinces) of a country. |
| `ebay.get_compatibilities_by_specification` | `POST /sell/metadata/v1/compatibilities/get_compatibilities_by_specification` | `api_scope` | no | Find vehicles or devices compatible with a part's specifications. |
| `ebay.get_compatibility_property_names` | `POST /sell/metadata/v1/compatibilities/get_compatibility_property_names` | `api_scope` | no | List compatibility property names (Make, Model, Year) for a category. |
| `ebay.get_compatibility_property_values` | `POST /sell/metadata/v1/compatibilities/get_compatibility_property_values` | `api_scope` | no | List the values of one compatibility property for a category. |
| `ebay.get_multi_compatibility_property_values` | `POST /sell/metadata/v1/compatibilities/get_multi_compatibility_property_values` | `api_scope` | no | List the values of several compatibility properties for a category. |
| `ebay.get_product_compatibilities` | `POST /sell/metadata/v1/compatibilities/get_product_compatibilities` | `api_scope` | no | List the vehicles or devices compatible with a catalog product. |

### Sell: Feed

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.list_order_tasks` | `GET /sell/feed/v1/order_task` | `sell.fulfillment` | no | List order report tasks (LMS_ORDER_REPORT). |
| `ebay.create_order_task` | `POST /sell/feed/v1/order_task` | `sell.fulfillment` | yes | Request an order report file. The task ID is returned as resourceId. |
| `ebay.get_order_task` | `GET /sell/feed/v1/order_task/{task_id}` | `sell.fulfillment` | no | Read the status of an order report task. |
| `ebay.list_inventory_tasks` | `GET /sell/feed/v1/inventory_task` | `sell.inventory` | no | List active inventory report tasks. |
| `ebay.create_inventory_task` | `POST /sell/feed/v1/inventory_task` | `sell.inventory` | yes | Request an active inventory report file. Returns the task as resourceId. |
| `ebay.get_inventory_task` | `GET /sell/feed/v1/inventory_task/{task_id}` | `sell.inventory` | no | Read the status of an inventory report task. |
| `ebay.list_customer_service_metric_tasks` | `GET /sell/feed/v1/customer_service_metric_task` | `sell.analytics.readonly` | no | List customer service metric report tasks. |
| `ebay.create_customer_service_metric_task` | `POST /sell/feed/v1/customer_service_metric_task` | `sell.analytics.readonly` | yes | Request a customer service metric report. Returns the task as resourceId. |
| `ebay.get_customer_service_metric_task` | `GET /sell/feed/v1/customer_service_metric_task/{task_id}` | `sell.analytics.readonly` | no | Read the status of a customer service metric report task. |
| `ebay.list_feed_tasks` | `GET /sell/feed/v1/task` | `sell.inventory` | no | List feed tasks of any type, including those created by schedules. |
| `ebay.get_feed_task` | `GET /sell/feed/v1/task/{task_id}` | `sell.inventory` | no | Read the status and summary of a feed task. |
| `ebay.list_feed_schedule_templates` | `GET /sell/feed/v1/schedule_template` | `sell.fulfillment` | no | List the templates available for scheduled order reports. |
| `ebay.get_feed_schedule_template` | `GET /sell/feed/v1/schedule_template/{schedule_template_id}` | `sell.fulfillment` | no | Read a schedule template's frequency and supported settings. |
| `ebay.list_feed_schedules` | `GET /sell/feed/v1/schedule` | `sell.fulfillment` | no | List the seller's scheduled report feeds. |
| `ebay.get_feed_schedule` | `GET /sell/feed/v1/schedule/{schedule_id}` | `sell.fulfillment` | no | Read one scheduled report feed. |
| `ebay.create_feed_schedule` | `POST /sell/feed/v1/schedule` | `sell.fulfillment` | yes | Schedule a recurring order report. The schedule ID is returned as resourceId. |
| `ebay.update_feed_schedule` | `PUT /sell/feed/v1/schedule/{schedule_id}` | `sell.fulfillment` | yes | Change the name, timing, or end date of a report schedule. |
| `ebay.delete_feed_schedule` | `DELETE /sell/feed/v1/schedule/{schedule_id}` | `sell.fulfillment` | yes | Delete a report schedule so eBay stops creating its reports. |

### Sell: Stores

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.get_store` | `GET /sell/stores/v1/store` | `sell.stores` | no | Read the seller's eBay Store details. |
| `ebay.get_store_categories` | `GET /sell/stores/v1/store/categories` | `sell.stores` | no | Read the eBay Store category tree. |
| `ebay.add_store_category` | `POST /sell/stores/v1/store/categories` | `sell.stores` | yes | Add an eBay Store category. Runs as a store task. |
| `ebay.rename_store_category` | `PUT /sell/stores/v1/store/categories/{category_id}` | `sell.stores` | yes | Change the display name of a store category; ID from ebay.get_store_categories. |
| `ebay.delete_store_category` | `DELETE /sell/stores/v1/store/categories/{category_id}` | `sell.stores` | yes | Delete an eBay Store category and move its listings. |
| `ebay.move_store_category` | `POST /sell/stores/v1/store/categories/move_category` | `sell.stores` | yes | Move an eBay Store category under a new parent. |
| `ebay.list_store_tasks` | `GET /sell/stores/v1/store/tasks` | `sell.stores` | no | List recent eBay Store category tasks and their status. |
| `ebay.get_store_task` | `GET /sell/stores/v1/store/tasks/{task_id}` | `sell.stores` | no | Read one eBay Store category task. |

### Buy: Browse

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.browse_get_item_by_legacy_id` | `GET /buy/browse/v1/item/get_item_by_legacy_id` | `api_scope` | no | Read a public listing by its legacy item ID. |
| `ebay.browse_get_items_by_item_group` | `GET /buy/browse/v1/item/get_items_by_item_group` | `api_scope` | no | Read all variations of a public multi-variation listing. |
| `ebay.browse_check_compatibility` | `POST /buy/browse/v1/item/{item_id}/check_compatibility` | `api_scope` | no | Check whether a public parts listing fits a vehicle. |

### Commerce: Taxonomy

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.get_default_category_tree_id` | `GET /commerce/taxonomy/v1/get_default_category_tree_id` | `api_scope` | no | Read the default category tree ID of a marketplace. |
| `ebay.get_taxonomy_category_subtree` | `GET /commerce/taxonomy/v1/category_tree/{category_tree_id}/get_category_subtree` | `api_scope` | no | Read the category subtree under one category. |
| `ebay.get_taxonomy_item_aspects` | `GET /commerce/taxonomy/v1/category_tree/{category_tree_id}/get_item_aspects_for_category` | `api_scope` | no | List the item aspects (specifics) a leaf category supports or requires. |
| `ebay.get_taxonomy_compatibility_properties` | `GET /commerce/taxonomy/v1/category_tree/{category_tree_id}/get_compatibility_properties` | `api_scope` | no | List the compatibility properties of a parts category. |
| `ebay.get_taxonomy_compatibility_property_values` | `GET /commerce/taxonomy/v1/category_tree/{category_tree_id}/get_compatibility_property_values` | `api_scope` | no | List values of one compatibility property in a parts category. |
| `ebay.get_taxonomy_expired_categories` | `GET /commerce/taxonomy/v1/category_tree/{category_tree_id}/get_expired_categories` | `api_scope` | no | List categories that expired and the categories that replaced them. |

### Commerce: Catalog

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.search_catalog_products` | `GET /commerce/catalog/v1_beta/product_summary/search` | `sell.inventory` | no | Search the eBay product catalog by keywords, GTIN, or MPN. |
| `ebay.get_catalog_product` | `GET /commerce/catalog/v1_beta/product/{epid}` | `sell.inventory` | no | Read one eBay catalog product by ePID. |

### Commerce: Charity

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.list_charity_orgs` | `GET /commerce/charity/v1/charity_org` | `api_scope` | no | Search the charities sellers can donate listing proceeds to. |
| `ebay.get_charity_org` | `GET /commerce/charity/v1/charity_org/{charity_org_id}` | `api_scope` | no | Name, mission, logo, and registration of one charity on eBay for Charity. |

### Commerce: Translation

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.translate` | `POST /commerce/translation/v1_beta/translate` | `api_scope` | no | Machine-translate listing titles or descriptions between languages. |

### Commerce: Media

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.create_image_from_url` | `POST apim.ebay.com /commerce/media/v1_beta/image/create_image_from_url` | `sell.inventory` | yes | Upload a self-hosted image to eBay Picture Services from its URL. |
| `ebay.get_image` | `GET apim.ebay.com /commerce/media/v1_beta/image/{image_id}` | `sell.inventory` | no | Read the eBay-hosted URL and expiry of an uploaded image. |
| `ebay.get_video` | `GET apim.ebay.com /commerce/media/v1_beta/video/{video_id}` | `sell.inventory` | no | Read the status and playback details of an uploaded video. |
| `ebay.create_document_from_url` | `POST apim.ebay.com /commerce/media/v1_beta/document/create_document_from_url` | `sell.inventory` | yes | Upload a regulatory document (manual, safety sheet) from its URL. |
| `ebay.get_document` | `GET apim.ebay.com /commerce/media/v1_beta/document/{document_id}` | `sell.inventory` | no | Read the status of an uploaded regulatory document. |

### Commerce: Message

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.list_conversations` | `GET /commerce/message/v1/conversation` | `commerce.message` | no | List the seller's eBay message conversations. |
| `ebay.get_conversation` | `GET /commerce/message/v1/conversation/{conversation_id}` | `commerce.message` | no | Read the messages in one conversation. |
| `ebay.send_message` | `POST /commerce/message/v1/send_message` | `commerce.message` | yes | Send a message to a buyer or another eBay member. |
| `ebay.update_conversation` | `POST /commerce/message/v1/update_conversation` | `commerce.message` | yes | Mark a conversation read or unread, or archive or delete it. |
| `ebay.bulk_update_conversations` | `POST /commerce/message/v1/bulk_update_conversation` | `commerce.message` | yes | Change the status of up to 10 conversations. |

### Commerce: Feedback

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.get_items_awaiting_feedback` | `GET /commerce/feedback/v1/awaiting_feedback` | `commerce.feedback` | no | List order line items the seller has not left feedback for yet. |
| `ebay.get_feedback` | `GET /commerce/feedback/v1/feedback` | `commerce.feedback.readonly` | no | List feedback received or sent by an eBay user. |
| `ebay.get_feedback_rating_summary` | `GET /commerce/feedback/v1/feedback_rating_summary` | `commerce.feedback.readonly` | no | Read a user's feedback score and detailed seller ratings. |
| `ebay.leave_feedback` | `POST /commerce/feedback/v1/feedback` | `commerce.feedback` | yes | Leave feedback for a buyer on an order line item. |
| `ebay.respond_to_feedback` | `POST /commerce/feedback/v1/respond_to_feedback` | `commerce.feedback` | yes | Reply to feedback the seller received. |

### Commerce: Notification

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.list_notification_subscriptions` | `GET /commerce/notification/v1/subscription` | `commerce.notification.subscription.readonly` | no | List the user's eBay notification subscriptions. |
| `ebay.get_notification_subscription` | `GET /commerce/notification/v1/subscription/{subscription_id}` | `commerce.notification.subscription.readonly` | no | Topic, destination, status, and filter of one notification subscription. |
| `ebay.create_notification_subscription` | `POST /commerce/notification/v1/subscription` | `commerce.notification.subscription` | yes | Subscribe a destination to a notification topic. |
| `ebay.update_notification_subscription` | `PUT /commerce/notification/v1/subscription/{subscription_id}` | `commerce.notification.subscription` | yes | Change the destination, payload, or status of a subscription. |
| `ebay.delete_notification_subscription` | `DELETE /commerce/notification/v1/subscription/{subscription_id}` | `commerce.notification.subscription` | yes | Delete a notification subscription. eBay stops sending its events. |
| `ebay.enable_notification_subscription` | `POST /commerce/notification/v1/subscription/{subscription_id}/enable` | `commerce.notification.subscription` | yes | Resume event delivery for a subscription paused by ebay.disable_notification_subscription. |
| `ebay.disable_notification_subscription` | `POST /commerce/notification/v1/subscription/{subscription_id}/disable` | `commerce.notification.subscription` | yes | Pause event delivery for a subscription without deleting it. |
| `ebay.test_notification_subscription` | `POST /commerce/notification/v1/subscription/{subscription_id}/test` | `commerce.notification.subscription` | yes | Send a test notification to a subscription's destination. |
| `ebay.create_notification_subscription_filter` | `POST /commerce/notification/v1/subscription/{subscription_id}/filter` | `commerce.notification.subscription` | yes | Attach a JSON Schema filter to a subscription. |
| `ebay.get_notification_subscription_filter` | `GET /commerce/notification/v1/subscription/{subscription_id}/filter/{filter_id}` | `commerce.notification.subscription.readonly` | no | Read the filter attached to a subscription. |
| `ebay.delete_notification_subscription_filter` | `DELETE /commerce/notification/v1/subscription/{subscription_id}/filter/{filter_id}` | `commerce.notification.subscription` | yes | Remove the filter from a subscription. |

### Post-Order

| Capability | HTTP | Scope | Destructive | Description |
|---|---|---|---|---|
| `ebay.check_cancellation_eligibility` | `POST /post-order/v2/cancellation/check_eligibility` | `sell.fulfillment` | no | Check whether an order can still be cancelled. |
| `ebay.create_cancellation` | `POST /post-order/v2/cancellation` | `sell.fulfillment` | yes | Cancel an order, or request cancellation. EU/UK sellers need digital signatures. |
| `ebay.search_cancellations` | `GET /post-order/v2/cancellation/search` | `sell.fulfillment` | no | Search order cancellation requests. |
| `ebay.get_cancellation` | `GET /post-order/v2/cancellation/{cancel_id}` | `sell.fulfillment` | no | Status, reason, and refund detail of one order cancellation request. |
| `ebay.approve_cancellation` | `POST /post-order/v2/cancellation/{cancel_id}/approve` | `sell.fulfillment` | yes | Approve a buyer's cancellation request. EU/UK sellers need digital signatures. |
| `ebay.reject_cancellation` | `POST /post-order/v2/cancellation/{cancel_id}/reject` | `sell.fulfillment` | yes | Reject a buyer's cancellation request because the order shipped. |
| `ebay.search_cases` | `GET /post-order/v2/casemanagement/search` | `sell.fulfillment` | no | Search eBay Money Back Guarantee cases. |
| `ebay.get_case` | `GET /post-order/v2/casemanagement/{case_id}` | `sell.fulfillment` | no | Read one case with its history. |
| `ebay.appeal_case` | `POST /post-order/v2/casemanagement/{case_id}/appeal` | `sell.fulfillment` | yes | Appeal eBay's decision on a closed case. |
| `ebay.search_inquiries` | `GET /post-order/v2/inquiry/search` | `sell.fulfillment` | no | Search item not received inquiries. |
| `ebay.get_inquiry` | `GET /post-order/v2/inquiry/{inquiry_id}` | `sell.fulfillment` | no | Read one item not received inquiry with its history. |
| `ebay.escalate_inquiry` | `POST /post-order/v2/inquiry/{inquiry_id}/escalate` | `sell.fulfillment` | yes | Escalate an item not received inquiry into a case. |
| `ebay.issue_inquiry_refund` | `POST /post-order/v2/inquiry/{inquiry_id}/issue_refund` | `sell.fulfillment` | yes | Refund the buyer in full for an inquiry. EU/UK sellers need digital signatures. |
| `ebay.provide_inquiry_shipment_info` | `POST /post-order/v2/inquiry/{inquiry_id}/provide_shipment_info` | `sell.fulfillment` | yes | Answer an inquiry with shipment and tracking details. |
| `ebay.send_inquiry_message` | `POST /post-order/v2/inquiry/{inquiry_id}/send_message` | `sell.fulfillment` | yes | Send a message to the buyer on an inquiry. |
| `ebay.create_return` | `POST /post-order/v2/return` | `sell.fulfillment` | yes | Open a return request as the buyer of an order line item. |
| `ebay.search_returns` | `GET /post-order/v2/return/search` | `sell.fulfillment` | no | Search return requests. |
| `ebay.get_return` | `GET /post-order/v2/return/{return_id}` | `sell.fulfillment` | no | Read one return request with its history. |
| `ebay.get_return_preferences` | `GET /post-order/v2/return/preference` | `sell.fulfillment` | no | Read whether the seller requires an RMA number for returns. |
| `ebay.set_return_preferences` | `POST /post-order/v2/return/preference` | `sell.fulfillment` | yes | Set whether buyers must get an RMA number before returning. |
| `ebay.decide_return` | `POST /post-order/v2/return/{return_id}/decide` | `sell.fulfillment` | yes | Approve, decline, or offer a partial refund on a return. EU/UK need signatures. |
| `ebay.issue_return_refund` | `POST /post-order/v2/return/{return_id}/issue_refund` | `sell.fulfillment` | yes | Refund the buyer for a return. EU/UK sellers need digital signatures. |
| `ebay.mark_return_received` | `POST /post-order/v2/return/{return_id}/mark_as_received` | `sell.fulfillment` | yes | Mark the returned item as received. |
| `ebay.escalate_return` | `POST /post-order/v2/return/{return_id}/escalate` | `sell.fulfillment` | yes | Escalate a return request into a case. |
| `ebay.send_return_message` | `POST /post-order/v2/return/{return_id}/send_message` | `sell.fulfillment` | yes | Send a message to the buyer on a return. |
| `ebay.add_return_shipping_label` | `POST /post-order/v2/return/{return_id}/add_shipping_label` | `sell.fulfillment` | yes | Give the buyer a return label, tracking, or state that no label is provided. |
| `ebay.get_return_tracking` | `GET /post-order/v2/return/{return_id}/tracking` | `sell.fulfillment` | no | Read carrier tracking events for a return shipment. |
| `ebay.get_return_files` | `GET /post-order/v2/return/{return_id}/files` | `sell.fulfillment` | no | List files attached to a return, with their base64 content. |
| `ebay.upload_return_file` | `POST /post-order/v2/return/{return_id}/file/upload` | `sell.fulfillment` | yes | Attach a small image or label file to a return as base64. |

## Scope options (OAuth only)

| Scope | Label | Default | Capabilities |
|---|---|---|---|
| `https://api.ebay.com/oauth/api_scope/commerce.identity.readonly` | Read seller account identity | true | 1: get_me |
| `https://api.ebay.com/oauth/api_scope/sell.inventory.readonly` | Read inventory, offers, and locations | true | 12: list_inventory_items, get_inventory_item, list_offers, get_locations, bulk_get_inventory_items, get_product_compatibility, get_inventory_item_group, get_sku_location_mapping, get_offer, get_listing_fees, get_location, find_eligible_items |
| `https://api.ebay.com/oauth/api_scope/sell.inventory` | Create, update, and remove listings | false | 39: create_or_update_inventory_item, delete_inventory_item, create_offer, publish_offer, withdraw_offer, bulk_create_or_replace_inventory_items, bulk_update_price_quantity, create_or_replace_product_compatibility, delete_product_compatibility, create_or_replace_inventory_item_group, delete_inventory_item_group, bulk_migrate_listings, create_or_replace_sku_location_mapping, delete_sku_location_mapping, bulk_create_offers, bulk_publish_offers, update_offer, delete_offer, publish_offer_by_inventory_item_group, withdraw_offer_by_inventory_item_group, create_location, update_location, delete_location, disable_location, enable_location, find_listing_recommendations, send_offer_to_interested_buyers, search_catalog_products, get_catalog_product, create_image_from_url, get_image, get_video, create_document_from_url, get_document, list_inventory_tasks, create_inventory_task, get_inventory_task, list_feed_tasks, get_feed_task |
| `https://api.ebay.com/oauth/api_scope/sell.fulfillment.readonly` | Read orders | true | 4: list_orders, get_order, list_shipping_fulfillments, get_shipping_fulfillment |
| `https://api.ebay.com/oauth/api_scope/sell.fulfillment` | Ship orders and handle cancellations, returns, and cases | false | 40: ship_order, list_order_tasks, create_order_task, get_order_task, list_feed_schedule_templates, get_feed_schedule_template, list_feed_schedules, get_feed_schedule, create_feed_schedule, update_feed_schedule, delete_feed_schedule, check_cancellation_eligibility, create_cancellation, search_cancellations, get_cancellation, approve_cancellation, reject_cancellation, search_cases, get_case, appeal_case, search_inquiries, get_inquiry, escalate_inquiry, issue_inquiry_refund, provide_inquiry_shipment_info, send_inquiry_message, create_return, search_returns, get_return, get_return_preferences, set_return_preferences, decide_return, issue_return_refund, mark_return_received, escalate_return, send_return_message, add_return_shipping_label, get_return_tracking, get_return_files, upload_return_file |
| `https://api.ebay.com/oauth/api_scope/sell.account.readonly` | Read seller account policies | true | 24: get_fulfillment_policies, get_payment_policies, get_return_policies, get_fulfillment_policy, get_fulfillment_policy_by_name, get_payment_policy, get_payment_policy_by_name, get_return_policy, get_return_policy_by_name, list_custom_policies, get_custom_policy, get_payments_program, get_payments_program_onboarding, get_privileges, get_opted_in_programs, get_rate_tables, list_sales_taxes, get_sales_tax, get_selling_subscriptions, get_kyc, get_advertising_eligibility, get_rate_table, get_combined_shipping_rules, get_user_preferences |
| `https://api.ebay.com/oauth/api_scope` | Read public eBay catalog | true | 44: browse_search, browse_get_item, get_taxonomy_category_suggestions, get_ad_report_metadata, get_ad_report_metadata_for_type, get_marketplace_automotive_parts_compatibility_policies, get_marketplace_category_policies, get_marketplace_classified_ad_policies, get_marketplace_currencies, get_marketplace_extended_producer_responsibility_policies, get_marketplace_hazardous_materials_labels, get_marketplace_item_condition_policies, get_marketplace_listing_structure_policies, get_marketplace_listing_type_policies, get_marketplace_motors_listing_policies, get_marketplace_negotiated_price_policies, get_marketplace_product_safety_labels, get_marketplace_regulatory_policies, get_marketplace_return_policies, get_marketplace_shipping_policies, get_marketplace_site_visibility_policies, get_exclude_shipping_locations, get_handling_times, get_shipping_carriers, get_shipping_locations, get_shipping_services, get_sales_tax_jurisdictions, get_compatibilities_by_specification, get_compatibility_property_names, get_compatibility_property_values, get_multi_compatibility_property_values, get_product_compatibilities, get_default_category_tree_id, get_taxonomy_category_subtree, get_taxonomy_item_aspects, get_taxonomy_compatibility_properties, get_taxonomy_compatibility_property_values, get_taxonomy_expired_categories, list_charity_orgs, get_charity_org, translate, browse_get_item_by_legacy_id, browse_get_items_by_item_group, browse_check_compatibility |
| `https://api.ebay.com/oauth/api_scope/sell.account` | Create and update seller account policies and settings | false | 25: create_fulfillment_policy, update_fulfillment_policy, delete_fulfillment_policy, create_payment_policy, update_payment_policy, delete_payment_policy, create_return_policy, update_return_policy, delete_return_policy, create_custom_policy, update_custom_policy, opt_in_to_program, opt_out_of_program, create_or_replace_sales_tax, delete_sales_tax, bulk_create_or_replace_sales_tax, update_rate_table_shipping_cost, create_calculated_shipping_rules, update_calculated_shipping_rules, create_flat_shipping_rules, update_flat_shipping_rules, create_promotional_shipping_rule, update_promotional_shipping_rule, update_combined_payments, set_user_preferences |
| `https://api.ebay.com/oauth/api_scope/sell.payment.dispute` | Read and respond to payment disputes | false | 7: list_payment_disputes, get_payment_dispute, get_payment_dispute_activities, accept_payment_dispute, contest_payment_dispute, add_payment_dispute_evidence, update_payment_dispute_evidence |
| `https://api.ebay.com/oauth/api_scope/sell.finances` | Read finances and issue refunds | false | 11: issue_refund, list_transactions, get_transaction_summary, list_payouts, get_payout, get_payout_summary, get_seller_funds_summary, get_transfer, list_billing_activities, get_payout_settings, update_payout_percentage |
| `https://api.ebay.com/oauth/api_scope/sell.finances.earnings.read` | Read order-level earnings | false | 3: list_order_earnings, get_order_earnings, get_order_earnings_summary |
| `https://api.ebay.com/oauth/api_scope/sell.marketing.readonly` | Read Promoted Listings campaigns and promotions | true | 17: list_campaigns, get_campaign, get_campaign_by_name, find_campaign_by_ad_reference, list_ads, get_ad, get_ads_by_inventory_reference, list_ad_groups, get_ad_group, list_keywords, get_keyword, list_negative_keywords, get_negative_keyword, list_promotions, list_promotion_reports, get_promotion_summary_report, get_item_promotion |
| `https://api.ebay.com/oauth/api_scope/sell.marketing` | Manage campaigns, promotions, and email marketing | false | 60: create_campaign, clone_campaign, delete_campaign, end_campaign, pause_campaign, resume_campaign, update_campaign_identification, update_campaign_budget, update_ad_rate_strategy, update_bidding_strategy, suggest_budget, suggest_items, suggest_max_cpc, create_ad, create_ads_by_inventory_reference, delete_ad, delete_ads_by_inventory_reference, update_ad_bid, bulk_create_ads_by_inventory_reference, bulk_create_ads_by_listing_id, bulk_delete_ads_by_inventory_reference, bulk_delete_ads_by_listing_id, bulk_update_ads_bid_by_inventory_reference, bulk_update_ads_bid_by_listing_id, bulk_update_ads_status, bulk_update_ads_status_by_listing_id, create_ad_group, update_ad_group, suggest_bids, suggest_keywords, create_keyword, update_keyword, bulk_create_keywords, bulk_update_keywords, create_negative_keyword, update_negative_keyword, bulk_create_negative_keywords, bulk_update_negative_keywords, list_ad_report_tasks, create_ad_report_task, get_ad_report_task, delete_ad_report_task, get_promotion_listing_set, pause_promotion, resume_promotion, create_item_promotion, update_item_promotion, delete_item_promotion, create_item_price_markdown_promotion, get_item_price_markdown_promotion, update_item_price_markdown_promotion, delete_item_price_markdown_promotion, list_email_campaigns, get_email_campaign, create_email_campaign, update_email_campaign, delete_email_campaign, get_email_campaign_audiences, get_email_preview, get_email_report |
| `https://api.ebay.com/oauth/api_scope/sell.analytics.readonly` | Read seller performance and traffic analytics | true | 7: get_customer_service_metric, list_seller_standards_profiles, get_seller_standards_profile, get_traffic_report, list_customer_service_metric_tasks, create_customer_service_metric_task, get_customer_service_metric_task |
| `https://api.ebay.com/oauth/api_scope/commerce.message` | Read and send buyer messages | false | 5: list_conversations, get_conversation, send_message, update_conversation, bulk_update_conversations |
| `https://api.ebay.com/oauth/api_scope/commerce.feedback.readonly` | Read feedback | true | 2: get_feedback, get_feedback_rating_summary |
| `https://api.ebay.com/oauth/api_scope/commerce.feedback` | Leave and respond to feedback | false | 3: get_items_awaiting_feedback, leave_feedback, respond_to_feedback |
| `https://api.ebay.com/oauth/api_scope/commerce.notification.subscription.readonly` | Read notification subscriptions | true | 3: list_notification_subscriptions, get_notification_subscription, get_notification_subscription_filter |
| `https://api.ebay.com/oauth/api_scope/commerce.notification.subscription` | Manage notification subscriptions | false | 8: create_notification_subscription, update_notification_subscription, delete_notification_subscription, enable_notification_subscription, disable_notification_subscription, test_notification_subscription, create_notification_subscription_filter, delete_notification_subscription_filter |
| `https://api.ebay.com/oauth/api_scope/sell.stores` | Read and manage the eBay Store and its categories | false | 8: get_store, get_store_categories, add_store_category, rename_store_category, delete_store_category, move_store_category, list_store_tasks, get_store_task |

eBay scopes are space-delimited (default).

## Verify method

**Probe:** `ebay.get_me` (`GET https://apiz.ebay.com/commerce/identity/v1/user/`). Exposed as a tool capability and reused as the verify hook — returns seller username + account status.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify; eBay access tokens last 2h, so verify-during-sweep will frequently refresh.

**Required scope:** `commerce.identity.readonly` (defaulted to true in the provider config so the user-grant always covers this).

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect". 403 with the `commerce.identity.readonly` scope missing means the user revoked the consent or downgraded the app permissions; either way, reconnect is the fix.
- 429 → `RATE_LIMITED` (transient; eBay's per-call-name daily caps usually surface here as 218050 instead).
- 218050 (`Resource_limit_exceeded`) → `RATE_LIMITED` non-retryable until UTC midnight.
- 5xx → `UPSTREAM_ERROR` (transient).

Note the host: identity lives on `apiz.ebay.com`, not `api.ebay.com`. Verify is the only call the adapter routes to `apiz` by default.

## Provider notes

- **Sandbox vs production are entirely separate.** Different keys, different users, different listings. The spec covers production. Sandbox lives at `auth.sandbox.ebay.com` / `api.sandbox.ebay.com` with the same shapes. Ship as a sibling `ebay_sandbox` provider if needed.
- **Multiple API surfaces.** Modern REST: Sell (Inventory, Fulfillment, Account, Marketing, Finances, Compliance), Buy (Browse, Marketing, Feed), Commerce (Taxonomy, Identity, Translation). Legacy XML/SOAP: Trading API (skipped — verbose, deprecated path). This connector targets the REST surface and skips Trading.
- **Marketplace header required.** `X-EBAY-C-MARKETPLACE-ID: EBAY_US` (or the seller's marketplace) on every Sell/Browse call. Without it, eBay defaults to US which may not match the seller's actual marketplace and produces confusing failures.
- **Category ID is structural.** Listings must specify a `categoryId` (leaf node in eBay's taxonomy tree). The taxonomy is static (changes a few times a year); we expose `get_taxonomy_category_suggestions` as a runtime resolver but it's also a free-text string. Don't try to enum-resolve the full tree (~20k leaf categories).
- **Listing policies are prerequisites.** Sellers must have at least one fulfillment, payment, and return policy configured in their account before any offer can be created. The `get_*_policies` capabilities serve double duty: read for the agent + sanity-check setup at connect time.
- **PUT semantics for inventory item.** `create_or_update_inventory_item` is a full replace — fields not present are deleted. Surface this clearly in the description.
- **Pricing as strings.** All money values are `{value: "12.99", currency: "USD"}` with `value` as a decimal STRING (not number) for precision. Matches the `decimal-string` format convention.
- **Token lifetimes.** Access tokens last 2 hours; refresh tokens last 18 months but require user re-consent when they expire. Backend handles refresh via the standard FlowGenericOAuth2 path.
- **Rate limits.** Per-app, per-call-name, per-day (e.g. 5000 calls/day for `getOrders` on a default contract). 429 is rare; you typically hit a daily cap, which returns `Resource_limit_exceeded` with code 218050. Surface as `ErrRateLimited` non-retryable (waiting won't help until UTC midnight).
- **Buyer messaging** uses the Commerce Message API (`list_conversations`, `send_message`). Returns, cancellations, inquiries, and cases have their own message calls in the Post-Order API.
- **Post-Order auth.** The Post-Order API takes the same OAuth user token, sent as `Authorization: IAF <token>` instead of `Bearer`. eBay does not publish a per-call OAuth scope for it, so the connector gates every Post-Order capability on `sell.fulfillment` (the base `api_scope` is requested by default as well).
- **Digital signatures.** eBay requires HTTP message signatures on refunds and some Post-Order actions (`create_cancellation`, `approve_cancellation`, `decide_return`, `issue_return_refund`, `issue_inquiry_refund`, `issue_refund`, Finances calls) for EU and UK sellers. The connector does not sign requests, so those calls fail for EU/UK accounts.
- **Feed scopes.** Generic feed tasks (`list_feed_tasks`, `get_feed_task`) accept any of the Feed API scopes; the connector gates them on `sell.inventory`. Feed schedules only exist for `LMS_ORDER_REPORT`, so they are gated on `sell.fulfillment`.
- **Split payouts.** `get_payout_settings` and `update_payout_percentage` only work for mainland China sellers.
- **Hosts.** Finances and payment disputes live on `apiz.ebay.com`; Media images, videos, and documents on `apim.ebay.com`. The route table records the host per call.
- **No idempotency keys.** eBay's REST APIs do not accept an idempotency key header. Refunds and dispute accept/contest are one-shot calls; dispute calls carry the dispute `revision` so a stale retry is rejected.
- **Created resource IDs.** Calls that answer 201/202 with an empty body and a `Location` header return `{ok: true, resourceId}` with the last path segment of that URL (campaign, report task, feed task, subscription, store task).
- **Hosts vary.** Most APIs are on `api.ebay.com`; Identity is on `apiz.ebay.com`. The adapter must select per call. Don't hard-code one base URL.

## Roadmap

- **`ebay_sandbox` sibling provider** when first operator asks; sandbox auth shapes are identical (config-only addition).

## Not covered

| Area | Endpoints | Reason |
|---|---|---|
| Buy: Browse | `GET /item/` (getItems) | Needs the restricted `buy.item.bulk` scope |
| Buy: Browse | `POST /item_summary/search_by_image` | Base64 image upload; the connector carries no binary payloads |
| Buy: Order, Offer, Deal, Feed, Marketing, Marketplace Insights | all | Restricted Buy APIs that need eBay partner approval |
| Commerce: Taxonomy | `getCategoryTree`, `fetchItemAspects` | Multi-megabyte (gzip) payloads beyond the JSON contract |
| Commerce: Notification | config, destinations, topics, public keys | Need an application (client credentials) token |
| Commerce: Media | `createImageFromFile`, `createVideo` + `uploadVideo`, `createDocument` + `uploadDocument` | Binary uploads |
| Commerce: Media | post-order documents | Needs the limited `commerce.post_order.document` scope |
| Commerce: VeRO | all | Only for VeRO program rights owners |
| Sell: Fulfillment | `uploadEvidenceFile`, `fetchEvidenceContent` | Binary file transfer |
| Sell: Marketing | `getReport` | Downloads a TSV_GZIP file |
| Sell: Feed | task and schedule file upload/download | Binary file transfer |
| Sell: Feed | `POST /task` (createTask) | Every generic task feed type is an upload feed that needs `upload_file` (binary); report tasks use `create_order_task` and `create_inventory_task` |
| Sell: Logistics, eDelivery | all | Limited release, needs eBay approval |
| Sell: Compliance | all | API decommissioned by eBay |
| Trading API | all | Legacy XML/SOAP surface |
