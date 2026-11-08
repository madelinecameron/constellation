# eBay Connector — Target Schema Spec

Target `parameter_schema` for every eBay capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`../docs/ebay.md`](../docs/ebay.md)
- Provider docs:
  - Sell APIs (Inventory + Fulfillment + Account): <https://developer.ebay.com/api-docs/sell/static/overview.html>
  - Buy APIs (Browse): <https://developer.ebay.com/api-docs/buy/browse/static/overview.html>
  - Commerce (Identity + Taxonomy): <https://developer.ebay.com/api-docs/commerce/static/overview.html>

## Design decisions (settled)

1. **Three hosts.** Most calls land on `api.ebay.com`. Identity, Finances,
   and payment disputes live on `apiz.ebay.com`; Media images, videos, and
   documents on `apim.ebay.com`. The adapter selects the host per call and
   the host is not part of the capability surface.
2. **`X-EBAY-C-MARKETPLACE-ID` is per-call.** Capabilities expose an optional
   `marketplace_id` parameter (default `EBAY_US`). Operators with non-US
   accounts pass `EBAY_GB` / `EBAY_DE` / etc. eBay defaults to `EBAY_US`
   silently when the header is missing, which produces confusing failures.
3. **Destructive ops are flagged, not confirmed in-band.** Every call that
   creates, changes, deletes, or moves money sets `destructive: True`. No
   capability takes a `confirm` parameter.
4. **USD only** for `pricingSummary.price.currency`, `totalAmount.currency`,
   and `refundItems[*].refundAmount.currency`. The spec's multi-currency
   enum is collapsed to a single-value `["USD"]` enum per platform
   convention. Non-US marketplaces (EBAY_GB, EBAY_DE, …) are still
   supported via the marketplace header — the constraint is on the price
   string's currency, not the operator's marketplace.
5. **`sku` resolver-binds to `ebay.list_inventory_items`.** Every capability
   that takes a SKU sources its enum from `$.inventoryItems[*].sku` with
   `$.inventoryItems[*].product.title` as the label.
6. **`order_id` resolver-binds to `ebay.list_orders`** (label = `orderId`
   since eBay doesn't ship a stable short-name).
7. **No resolver for `offer_id`, `categoryId`, or `merchantLocationKey`.**
   - `offer_id` is short-lived; usually the caller has it from a recent
     `create_offer` / `list_offers` result and passes it in directly.
   - `categoryId` comes from `get_taxonomy_category_suggestions` — that's
     a one-shot lookup, not a list capability we'd enum from.
   - `merchantLocationKey` is in scope for `get_locations`, but the spec
     explicitly recommends requiring it explicitly (ambiguity worse than
     friction). Leave as plain string for now.
8. **REST surface only.** Trading (legacy XML) is not covered. Buyer
   messaging uses the Commerce Message API. Post-Order calls (returns,
   cancellations, inquiries, cases) send the user token as `IAF <token>`.
9. **PUT semantics for `create_or_update_inventory_item`** — documented
   inline in the capability description. Fields not present are deleted.
10. **Pricing as strings.** `price.value`, `refundAmount.value`, and
    `totalAmount.value` are decimal strings (e.g. `"24.99"`), matching the
    `decimal-string` convention used across the platform for money.

## Shared property builders

```python
def _sku_prop():
    return {
        "type": "string",
        "description": "Seller SKU",
        "x-enum-from": "ebay.list_inventory_items",
        "x-enum-value-path": "$.inventoryItems[*].sku",
        "x-enum-label-path": "$.inventoryItems[*].product.title",
    }


def _order_id_prop():
    return {
        "type": "string",
        "description": "eBay order ID",
        "x-enum-from": "ebay.list_orders",
        "x-enum-value-path": "$.orders[*].orderId",
        "x-enum-label-path": "$.orders[*].orderId",
    }


def _marketplace_prop():
    return {
        "type": "string",
        "enum": [
            "EBAY_US",
            "EBAY_GB",
            "EBAY_DE",
            "EBAY_FR",
            "EBAY_IT",
            "EBAY_ES",
            "EBAY_AU",
            "EBAY_CA",
        ],
        "default": "EBAY_US",
    }


_CONFIRM_PROP = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be explicitly set to true to perform this destructive operation.",
}
```

## Per-capability target schemas

### `ebay.get_me`

No parameters. Returns `{ userId, username, accountType,
registrationMarketplaceId, status, email }`. Routes to `apiz.ebay.com`.

### `ebay.list_inventory_items`

Optional: `limit` (1-200, default 50), `offset`, `marketplace_id`. Source for
`sku` resolver.

### `ebay.get_inventory_item`

Required: `inventory_item_sku` (resolver-bound).

### `ebay.create_or_update_inventory_item`

Required: `sku`, `product` (with `title` + `imageUrls`), `condition`.
Optional: `availability`, `packageWeightAndSize`, `marketplace_id`. PUT
semantics — full replace.

### `ebay.delete_inventory_item`

Required: `inventory_item_sku`.

### `ebay.list_offers`

Required: `inventory_item_sku`. Optional: `format` (`FIXED_PRICE` /
`AUCTION`), `limit` (1-100), `offset`, `marketplace_id`.

### `ebay.create_offer`

Required: `sku`, `marketplaceId`, `format`, `availableQuantity`,
`categoryId`, `listingPolicies` (fulfillment + payment + return), and
`pricingSummary` (USD), `merchantLocationKey`. Optional:
`listingDescription`.

### `ebay.publish_offer`

Required: `offer_id`.

### `ebay.withdraw_offer`

Required: `offer_id`.

### `ebay.list_orders`

Optional: `order_status`, `creation_date_from`, `creation_date_to`,
`last_modified_date_from`, `last_modified_date_to`, `order_ids` (sent as
`orderIds`), `field_groups` (sent as `fieldGroups`), `limit` (1-200),
`offset`, `marketplace_id`. Adapter builds eBay's filter expression from
`order_status` + date ranges. `order_status` is `UNFULFILLED`
(`{NOT_STARTED|IN_PROGRESS}`) or `FULFILLED` (`{FULFILLED|IN_PROGRESS}`),
the only combinations eBay supports. A `_to` date without its `_from` date
is rejected with `BAD_REQUEST`. When both ranges are set eBay uses only the
creation range. Source for `order_id` resolver.

### `ebay.get_order`

Required: `order_id` (resolver-bound). Optional: `field_groups`
(`TAX_BREAKDOWN`, sent as `fieldGroups`).

### `ebay.ship_order`

Required: `order_id`, `lineItems` (array of `{lineItemId, quantity}`),
`shippingCarrierCode`, `trackingNumber`. Optional: `shippedDate`. Adapter
extracts `fulfillmentId` from either the body or the `Location` response
header.

### `ebay.issue_refund`

Required: `order_id`, `reasonForRefund`. Optional:
`comment`, `refundItems`, `totalAmount` (USD).

### `ebay.browse_search`

Required: `q`. Optional: `category_ids` (joined to comma-separated string by
the adapter), `filter` (free-form eBay expression), `sort`, `limit` (1-200),
`offset`, `aspect_filter`, `auto_correct`, `charity_ids`,
`compatibility_filter`, `epid`, `fieldgroups`, `gtin`, `marketplace_id`.

### `ebay.browse_get_item`

Required: `item_id` (globally-unique, starts with `v1|`). Optional:
`fieldgroups`, `quantity_for_shipping_estimate`, `marketplace_id`.

### `ebay.get_fulfillment_policies` / `get_payment_policies` / `get_return_policies`

Optional: `marketplace_id`. Each returns a `{<name>Policies: [...]}` payload.

### `ebay.get_locations`

Optional: `limit` (1-200), `offset`, `marketplace_id`.

### `ebay.get_taxonomy_category_suggestions`

Required: `q`. Optional: `category_tree_id` (default `"0"` = US).

## Route-backed capability parameters

Path parameters are URL-encoded by the adapter. `marketplace_id`
(default `EBAY_US`) is accepted by every capability and sets
`X-EBAY-C-MARKETPLACE-ID`.

### Sell: Inventory

| Capability | Required | Optional |
|---|---|---|
| `ebay.bulk_create_or_replace_inventory_items` | `requests` | - |
| `ebay.bulk_get_inventory_items` | `requests` | - |
| `ebay.bulk_update_price_quantity` | `requests` | - |
| `ebay.get_product_compatibility` | `inventory_item_sku` | - |
| `ebay.create_or_replace_product_compatibility` | `inventory_item_sku`, `compatibleProducts` | - |
| `ebay.delete_product_compatibility` | `inventory_item_sku` | - |
| `ebay.get_inventory_item_group` | `inventory_item_group_key` | - |
| `ebay.create_or_replace_inventory_item_group` | `inventory_item_group_key`, `title`, `variantSKUs` | `description`, `subtitle`, `aspects`, `imageUrls`, `variesBy`, `videoIds` |
| `ebay.delete_inventory_item_group` | `inventory_item_group_key` | - |
| `ebay.bulk_migrate_listings` | `requests` | - |
| `ebay.get_sku_location_mapping` | `listing_id`, `inventory_item_sku` | - |
| `ebay.create_or_replace_sku_location_mapping` | `listing_id`, `inventory_item_sku`, `locations` | - |
| `ebay.delete_sku_location_mapping` | `listing_id`, `inventory_item_sku` | - |
| `ebay.bulk_create_offers` | `requests` | - |
| `ebay.bulk_publish_offers` | `requests` | - |
| `ebay.get_offer` | `offer_id` | - |
| `ebay.update_offer` | `offer_id`, `availableQuantity`, `pricingSummary` | `categoryId`, `charity`, `extendedProducerResponsibility`, `hideBuyerDetails`, `includeCatalogProductDetails`, `listingDescription`, `listingDuration`, `listingPolicies`, `listingStartDate`, `lotSize`, `merchantLocationKey`, `quantityLimitPerBuyer`, `regulatory`, `secondaryCategoryId`, `storeCategoryNames`, `tax` |
| `ebay.delete_offer` | `offer_id` | - |
| `ebay.get_listing_fees` | `offers` | - |
| `ebay.publish_offer_by_inventory_item_group` | `inventoryItemGroupKey` | `marketplaceId` |
| `ebay.withdraw_offer_by_inventory_item_group` | `inventoryItemGroupKey` | `marketplaceId` |
| `ebay.get_location` | `merchant_location_key` | - |
| `ebay.create_location` | `merchant_location_key`, `location` | `locationAdditionalInformation`, `locationInstructions`, `locationTypes`, `locationWebUrl`, `name`, `operatingHours`, `phone`, `specialHours`, `timeZoneId`, `fulfillmentCenterSpecifications`, `merchantLocationStatus` |
| `ebay.update_location` | `merchant_location_key` | `location`, `locationAdditionalInformation`, `locationInstructions`, `locationTypes`, `locationWebUrl`, `name`, `operatingHours`, `phone`, `specialHours`, `timeZoneId`, `fulfillmentCenterSpecifications` |
| `ebay.delete_location` | `merchant_location_key` | - |
| `ebay.disable_location` | `merchant_location_key` | - |
| `ebay.enable_location` | `merchant_location_key` | - |

### Sell: Account

| Capability | Required | Optional |
|---|---|---|
| `ebay.create_fulfillment_policy` | `name` | `description`, `marketplaceId`, `categoryTypes`, `freightShipping`, `globalShipping`, `handlingTime`, `localPickup`, `pickupDropOff`, `shippingOptions`, `shipToLocations` |
| `ebay.get_fulfillment_policy` | `fulfillment_policy_id` | - |
| `ebay.get_fulfillment_policy_by_name` | `name` | - |
| `ebay.update_fulfillment_policy` | `fulfillment_policy_id`, `name` | `description`, `marketplaceId`, `categoryTypes`, `freightShipping`, `globalShipping`, `handlingTime`, `localPickup`, `pickupDropOff`, `shippingOptions`, `shipToLocations` |
| `ebay.delete_fulfillment_policy` | `fulfillment_policy_id` | - |
| `ebay.create_payment_policy` | `name` | `description`, `marketplaceId`, `categoryTypes`, `deposit`, `fullPaymentDueIn`, `immediatePay`, `paymentInstructions`, `paymentMethods` |
| `ebay.get_payment_policy` | `payment_policy_id` | - |
| `ebay.get_payment_policy_by_name` | `name` | - |
| `ebay.update_payment_policy` | `payment_policy_id`, `name` | `description`, `marketplaceId`, `categoryTypes`, `deposit`, `fullPaymentDueIn`, `immediatePay`, `paymentInstructions`, `paymentMethods` |
| `ebay.delete_payment_policy` | `payment_policy_id` | - |
| `ebay.create_return_policy` | `name` | `description`, `marketplaceId`, `categoryTypes`, `returnsAccepted`, `returnPeriod`, `returnShippingCostPayer`, `refundMethod`, `returnMethod`, `returnInstructions`, `restockingFeePercentage`, `extendedHolidayReturnsOffered`, `internationalOverride` |
| `ebay.get_return_policy` | `return_policy_id` | - |
| `ebay.get_return_policy_by_name` | `name` | - |
| `ebay.update_return_policy` | `return_policy_id`, `name` | `description`, `marketplaceId`, `categoryTypes`, `returnsAccepted`, `returnPeriod`, `returnShippingCostPayer`, `refundMethod`, `returnMethod`, `returnInstructions`, `restockingFeePercentage`, `extendedHolidayReturnsOffered`, `internationalOverride` |
| `ebay.delete_return_policy` | `return_policy_id` | - |
| `ebay.list_custom_policies` | - | `policy_types` |
| `ebay.get_custom_policy` | `custom_policy_id` | - |
| `ebay.create_custom_policy` | `name`, `label`, `description`, `policyType` | - |
| `ebay.update_custom_policy` | `custom_policy_id`, `name`, `label`, `description` | - |
| `ebay.get_payments_program` | - | `payments_program_type` |
| `ebay.get_payments_program_onboarding` | - | `payments_program_type` |
| `ebay.get_privileges` | - | - |
| `ebay.get_opted_in_programs` | - | - |
| `ebay.opt_in_to_program` | `programType` | - |
| `ebay.opt_out_of_program` | `programType` | - |
| `ebay.get_rate_tables` | - | `country_code` |
| `ebay.list_sales_taxes` | `country_code` | - |
| `ebay.get_sales_tax` | `country_code`, `jurisdiction_id` | - |
| `ebay.create_or_replace_sales_tax` | `country_code`, `jurisdiction_id`, `salesTaxPercentage` | `shippingAndHandlingTaxed` |
| `ebay.delete_sales_tax` | `country_code`, `jurisdiction_id` | - |
| `ebay.bulk_create_or_replace_sales_tax` | `salesTaxInputList` | - |
| `ebay.get_selling_subscriptions` | - | `limit`, `continuation_token` |
| `ebay.get_kyc` | - | - |
| `ebay.get_advertising_eligibility` | - | `program_types` |
| `ebay.get_rate_table` | `rate_table_id` | - |
| `ebay.update_rate_table_shipping_cost` | `rate_table_id`, `rates` | - |
| `ebay.get_payout_settings` | - | - |
| `ebay.update_payout_percentage` | `payoutInstruments` | - |
| `ebay.get_combined_shipping_rules` | - | - |
| `ebay.create_calculated_shipping_rules` | - | `calculatedHandlingRule`, `calculatedShippingRule`, `combinedDuration` |
| `ebay.update_calculated_shipping_rules` | - | `calculatedHandlingRule`, `calculatedShippingRule`, `combinedDuration` |
| `ebay.create_flat_shipping_rules` | `flatShippingRule` | `combinedDuration` |
| `ebay.update_flat_shipping_rules` | `flatShippingRule` | `combinedDuration` |
| `ebay.create_promotional_shipping_rule` | `promotionalShippingRule` | `combinedDuration` |
| `ebay.update_promotional_shipping_rule` | `promotionalShippingRule` | `combinedDuration` |
| `ebay.update_combined_payments` | `combinedDuration` | - |
| `ebay.get_user_preferences` | - | `fieldgroups` |
| `ebay.set_user_preferences` | - | `combinedPaymentPreferences`, `dispatchCutoffTimePreference`, `emailShipmentTrackingNumberPreference`, `endOfAuctionEmailPreferences`, `globalShippingProgramListingPreference`, `itemsAwaitingPaymentPreferences`, `offerGlobalShippingProgramPreference`, `outOfStockControlPreference`, `overrideGspServiceWithIntlServicePreference`, `pickupDropoffSellerPreference`, `purchaseReminderEmailPreferences`, `requiredShipPhoneNumberPreference`, `sellerProfilePreferences`, `shippingCarrierRatePreferences` |

### Sell: Payment disputes

| Capability | Required | Optional |
|---|---|---|
| `ebay.list_payment_disputes` | - | `order_id`, `buyer_username`, `open_date_from`, `open_date_to`, `payment_dispute_status`, `limit`, `offset` |
| `ebay.get_payment_dispute` | `payment_dispute_id` | - |
| `ebay.get_payment_dispute_activities` | `payment_dispute_id` | - |
| `ebay.accept_payment_dispute` | `payment_dispute_id`, `revision` | `returnAddress` |
| `ebay.contest_payment_dispute` | `payment_dispute_id`, `revision` | `note`, `returnAddress` |
| `ebay.add_payment_dispute_evidence` | `payment_dispute_id`, `evidenceType`, `files`, `lineItems` | - |
| `ebay.update_payment_dispute_evidence` | `payment_dispute_id`, `evidenceId`, `evidenceType`, `files`, `lineItems` | - |

### Sell: Fulfillment

| Capability | Required | Optional |
|---|---|---|
| `ebay.list_shipping_fulfillments` | `order_id` | - |
| `ebay.get_shipping_fulfillment` | `order_id`, `fulfillment_id` | - |

### Sell: Finances

| Capability | Required | Optional |
|---|---|---|
| `ebay.list_transactions` | - | `filter`, `sort`, `limit`, `offset` |
| `ebay.get_transaction_summary` | - | `filter` |
| `ebay.list_payouts` | - | `filter`, `sort`, `limit`, `offset` |
| `ebay.get_payout` | `payout_id` | - |
| `ebay.get_payout_summary` | - | `filter` |
| `ebay.get_seller_funds_summary` | - | - |
| `ebay.get_transfer` | `transfer_id` | - |
| `ebay.list_billing_activities` | - | `filter`, `sort`, `limit`, `offset` |
| `ebay.list_order_earnings` | - | `filter`, `sort`, `limit`, `offset` |
| `ebay.get_order_earnings` | `order_id` | - |
| `ebay.get_order_earnings_summary` | - | `filter` |

### Sell: Marketing

| Capability | Required | Optional |
|---|---|---|
| `ebay.list_campaigns` | - | `campaign_name`, `campaign_status`, `campaign_targeting_types`, `channels`, `funding_strategy`, `start_date_range`, `end_date_range`, `limit`, `offset` |
| `ebay.get_campaign` | `campaign_id` | - |
| `ebay.get_campaign_by_name` | `campaign_name` | - |
| `ebay.find_campaign_by_ad_reference` | - | `listing_id`, `inventory_reference_id`, `inventory_reference_type` |
| `ebay.create_campaign` | `campaignName`, `fundingStrategy`, `startDate` | `endDate`, `marketplaceId`, `budget`, `campaignCriterion`, `campaignTargetingType`, `channels` |
| `ebay.clone_campaign` | `campaign_id`, `campaignName`, `startDate` | `endDate`, `fundingStrategy` |
| `ebay.delete_campaign` | `campaign_id` | - |
| `ebay.end_campaign` | `campaign_id` | - |
| `ebay.pause_campaign` | `campaign_id` | - |
| `ebay.resume_campaign` | `campaign_id` | - |
| `ebay.update_campaign_identification` | `campaign_id` | `campaignName`, `startDate`, `endDate` |
| `ebay.update_campaign_budget` | `campaign_id`, `daily` | - |
| `ebay.update_ad_rate_strategy` | `campaign_id`, `adRateStrategy` | `bidPercentage`, `dynamicAdRatePreferences` |
| `ebay.update_bidding_strategy` | `campaign_id`, `biddingStrategy` | `bidPreferences` |
| `ebay.suggest_budget` | - | - |
| `ebay.suggest_items` | `campaign_id` | `category_ids`, `limit`, `offset` |
| `ebay.suggest_max_cpc` | `listingIds` | `marketplaceId` |
| `ebay.list_ads` | `campaign_id` | `ad_group_ids`, `ad_status`, `listing_ids`, `limit`, `offset` |
| `ebay.get_ad` | `campaign_id`, `ad_id` | - |
| `ebay.create_ad` | `campaign_id`, `listingId` | `bidPercentage`, `adGroupId` |
| `ebay.create_ads_by_inventory_reference` | `campaign_id`, `inventoryReferenceId`, `inventoryReferenceType` | `bidPercentage`, `adGroupId` |
| `ebay.delete_ad` | `campaign_id`, `ad_id` | - |
| `ebay.delete_ads_by_inventory_reference` | `campaign_id`, `inventoryReferenceId`, `inventoryReferenceType` | - |
| `ebay.get_ads_by_inventory_reference` | `campaign_id`, `inventory_reference_id`, `inventory_reference_type` | - |
| `ebay.update_ad_bid` | `campaign_id`, `ad_id`, `bidPercentage` | - |
| `ebay.bulk_create_ads_by_inventory_reference` | `campaign_id`, `requests` | - |
| `ebay.bulk_create_ads_by_listing_id` | `campaign_id`, `requests` | - |
| `ebay.bulk_delete_ads_by_inventory_reference` | `campaign_id`, `requests` | - |
| `ebay.bulk_delete_ads_by_listing_id` | `campaign_id`, `requests` | - |
| `ebay.bulk_update_ads_bid_by_inventory_reference` | `campaign_id`, `requests` | - |
| `ebay.bulk_update_ads_bid_by_listing_id` | `campaign_id`, `requests` | - |
| `ebay.bulk_update_ads_status` | `campaign_id`, `requests` | - |
| `ebay.bulk_update_ads_status_by_listing_id` | `campaign_id`, `requests` | - |
| `ebay.list_ad_groups` | `campaign_id` | `ad_group_status`, `limit`, `offset` |
| `ebay.get_ad_group` | `campaign_id`, `ad_group_id` | - |
| `ebay.create_ad_group` | `campaign_id`, `name` | `defaultBid` |
| `ebay.update_ad_group` | `campaign_id`, `ad_group_id` | `name`, `adGroupStatus`, `defaultBid` |
| `ebay.suggest_bids` | `campaign_id`, `ad_group_id`, `keywords` | - |
| `ebay.suggest_keywords` | `campaign_id`, `ad_group_id` | `listingIds`, `additionalInfo`, `exclusions`, `matchType` |
| `ebay.list_keywords` | `campaign_id` | `ad_group_ids`, `keyword_status`, `limit`, `offset` |
| `ebay.get_keyword` | `campaign_id`, `keyword_id` | - |
| `ebay.create_keyword` | `campaign_id`, `adGroupId`, `keywordText`, `matchType` | `bid` |
| `ebay.update_keyword` | `campaign_id`, `keyword_id` | `bid`, `keywordStatus` |
| `ebay.bulk_create_keywords` | `campaign_id`, `requests` | - |
| `ebay.bulk_update_keywords` | `campaign_id`, `requests` | - |
| `ebay.list_negative_keywords` | - | `campaign_ids`, `ad_group_ids`, `negative_keyword_status`, `limit`, `offset` |
| `ebay.get_negative_keyword` | `negative_keyword_id` | - |
| `ebay.create_negative_keyword` | `campaignId`, `negativeKeywordText`, `negativeKeywordMatchType` | `adGroupId` |
| `ebay.update_negative_keyword` | `negative_keyword_id`, `negativeKeywordStatus` | - |
| `ebay.bulk_create_negative_keywords` | `requests` | - |
| `ebay.bulk_update_negative_keywords` | `requests` | - |
| `ebay.get_ad_report_metadata` | - | `funding_model`, `channel` |
| `ebay.get_ad_report_metadata_for_type` | `report_type` | `funding_model`, `channel` |
| `ebay.list_ad_report_tasks` | - | `report_task_statuses`, `limit`, `offset` |
| `ebay.create_ad_report_task` | `reportType`, `dateFrom`, `dateTo`, `metricKeys` | `dimensions`, `reportFormat`, `marketplaceId`, `campaignIds`, `channels`, `fundingModels`, `listingIds`, `inventoryReferences`, `additionalRecords` |
| `ebay.get_ad_report_task` | `report_task_id` | - |
| `ebay.delete_ad_report_task` | `report_task_id` | - |
| `ebay.list_promotions` | - | `promotion_status`, `promotion_type`, `q`, `sort`, `limit`, `offset` |
| `ebay.get_promotion_listing_set` | `promotion_id` | `q`, `sort`, `status`, `limit`, `offset` |
| `ebay.pause_promotion` | `promotion_id` | - |
| `ebay.resume_promotion` | `promotion_id` | - |
| `ebay.list_promotion_reports` | - | `promotion_status`, `promotion_type`, `q`, `limit`, `offset` |
| `ebay.get_promotion_summary_report` | - | - |
| `ebay.create_item_promotion` | `name`, `promotionType`, `startDate`, `endDate` | `description`, `marketplaceId`, `promotionStatus`, `priority`, `promotionImageUrl`, `discountRules`, `inventoryCriterion`, `couponConfiguration`, `budget`, `applyDiscountToSingleItemOnly` |
| `ebay.get_item_promotion` | `promotion_id` | - |
| `ebay.update_item_promotion` | `promotion_id` | `name`, `description`, `marketplaceId`, `promotionType`, `promotionStatus`, `startDate`, `endDate`, `priority`, `promotionImageUrl`, `discountRules`, `inventoryCriterion`, `couponConfiguration`, `budget`, `applyDiscountToSingleItemOnly` |
| `ebay.delete_item_promotion` | `promotion_id` | - |
| `ebay.create_item_price_markdown_promotion` | `name`, `startDate`, `endDate`, `selectedInventoryDiscounts` | `description`, `marketplaceId`, `promotionStatus`, `priority`, `promotionImageUrl`, `applyFreeShipping`, `autoSelectFutureInventory`, `blockPriceIncreaseInItemRevision` |
| `ebay.get_item_price_markdown_promotion` | `promotion_id` | - |
| `ebay.update_item_price_markdown_promotion` | `promotion_id` | `name`, `description`, `marketplaceId`, `promotionStatus`, `startDate`, `endDate`, `priority`, `promotionImageUrl`, `selectedInventoryDiscounts`, `applyFreeShipping`, `autoSelectFutureInventory`, `blockPriceIncreaseInItemRevision` |
| `ebay.delete_item_price_markdown_promotion` | `promotion_id` | - |
| `ebay.list_email_campaigns` | - | `q`, `sort`, `limit`, `offset` |
| `ebay.get_email_campaign` | `email_campaign_id` | - |
| `ebay.create_email_campaign` | `emailCampaignType`, `audienceCodes`, `subject` | `personalizedMessage`, `scheduleDate`, `itemSelectMode`, `itemIds`, `categoryId`, `categoryType`, `priceRange`, `sort`, `promotionId`, `promotionSelectModeEnum` |
| `ebay.update_email_campaign` | `email_campaign_id` | `audienceCodes`, `subject`, `personalizedMessage`, `scheduleDate`, `itemSelectMode`, `itemIds`, `categoryId`, `categoryType`, `priceRange`, `sort`, `promotionId`, `promotionSelectModeEnum` |
| `ebay.delete_email_campaign` | `email_campaign_id` | - |
| `ebay.get_email_campaign_audiences` | `emailCampaignType` | `limit`, `offset` |
| `ebay.get_email_preview` | `email_campaign_id` | - |
| `ebay.get_email_report` | `startDate`, `endDate` | - |

### Sell: Analytics

| Capability | Required | Optional |
|---|---|---|
| `ebay.get_customer_service_metric` | `customer_service_metric_type`, `evaluation_type` | `evaluation_marketplace_id` |
| `ebay.list_seller_standards_profiles` | - | - |
| `ebay.get_seller_standards_profile` | `program`, `cycle` | - |
| `ebay.get_traffic_report` | `dimension`, `filter`, `metric` | `sort` |

### Sell: Recommendation

| Capability | Required | Optional |
|---|---|---|
| `ebay.find_listing_recommendations` | - | `listingIds`, `filter`, `limit`, `offset` |

### Sell: Negotiation

| Capability | Required | Optional |
|---|---|---|
| `ebay.find_eligible_items` | - | `limit`, `offset` |
| `ebay.send_offer_to_interested_buyers` | `offeredItems` | `message`, `allowCounterOffer`, `offerDuration` |

### Sell: Metadata

| Capability | Required | Optional |
|---|---|---|
| `ebay.get_marketplace_automotive_parts_compatibility_policies` | - | `filter` |
| `ebay.get_marketplace_category_policies` | - | `filter` |
| `ebay.get_marketplace_classified_ad_policies` | - | `filter` |
| `ebay.get_marketplace_currencies` | - | - |
| `ebay.get_marketplace_extended_producer_responsibility_policies` | - | `filter` |
| `ebay.get_marketplace_hazardous_materials_labels` | - | - |
| `ebay.get_marketplace_item_condition_policies` | - | `filter` |
| `ebay.get_marketplace_listing_structure_policies` | - | `filter` |
| `ebay.get_marketplace_listing_type_policies` | - | `filter` |
| `ebay.get_marketplace_motors_listing_policies` | - | `filter` |
| `ebay.get_marketplace_negotiated_price_policies` | - | `filter` |
| `ebay.get_marketplace_product_safety_labels` | - | - |
| `ebay.get_marketplace_regulatory_policies` | - | `filter` |
| `ebay.get_marketplace_return_policies` | - | `filter` |
| `ebay.get_marketplace_shipping_policies` | - | `filter` |
| `ebay.get_marketplace_site_visibility_policies` | - | `filter` |
| `ebay.get_exclude_shipping_locations` | - | - |
| `ebay.get_handling_times` | - | - |
| `ebay.get_shipping_carriers` | - | - |
| `ebay.get_shipping_locations` | - | - |
| `ebay.get_shipping_services` | - | - |
| `ebay.get_sales_tax_jurisdictions` | `country_code` | - |
| `ebay.get_compatibilities_by_specification` | `categoryId`, `specifications` | `compatibilityPropertyFilters`, `dataset`, `datasetPropertyName`, `exactMatch`, `paginationInput`, `sortOrders` |
| `ebay.get_compatibility_property_names` | `categoryId` | `dataset` |
| `ebay.get_compatibility_property_values` | `categoryId`, `propertyName` | `propertyFilters`, `sortOrder` |
| `ebay.get_multi_compatibility_property_values` | `categoryId`, `propertyNames` | `propertyFilters` |
| `ebay.get_product_compatibilities` | `productIdentifier` | `applicationPropertyFilters`, `dataset`, `datasetPropertyName`, `disabledProductFilter`, `paginationInput`, `sortOrders` |

### Sell: Feed

| Capability | Required | Optional |
|---|---|---|
| `ebay.list_order_tasks` | - | `feed_type`, `schedule_id`, `date_range`, `look_back_days`, `limit`, `offset` |
| `ebay.create_order_task` | `filterCriteria` | `feedType`, `schemaVersion` |
| `ebay.get_order_task` | `task_id` | - |
| `ebay.list_inventory_tasks` | - | `feed_type`, `schedule_id`, `date_range`, `look_back_days`, `limit`, `offset` |
| `ebay.create_inventory_task` | - | `feedType`, `schemaVersion`, `filterCriteria` |
| `ebay.get_inventory_task` | `task_id` | - |
| `ebay.list_customer_service_metric_tasks` | - | `feed_type`, `date_range`, `look_back_days`, `limit`, `offset` |
| `ebay.create_customer_service_metric_task` | `filterCriteria` | `feedType`, `schemaVersion` |
| `ebay.get_customer_service_metric_task` | `task_id` | - |
| `ebay.list_feed_tasks` | - | `feed_type`, `schedule_id`, `date_range`, `look_back_days`, `limit`, `offset` |
| `ebay.get_feed_task` | `task_id` | - |
| `ebay.list_feed_schedule_templates` | - | `feed_type`, `limit`, `offset` |
| `ebay.get_feed_schedule_template` | `schedule_template_id` | - |
| `ebay.list_feed_schedules` | - | `feed_type`, `limit`, `offset` |
| `ebay.get_feed_schedule` | `schedule_id` | - |
| `ebay.create_feed_schedule` | `scheduleTemplateId` | `feedType`, `scheduleName`, `scheduleStartDate`, `scheduleEndDate`, `preferredTriggerHour`, `preferredTriggerDayOfWeek`, `preferredTriggerDayOfMonth`, `schemaVersion` |
| `ebay.update_feed_schedule` | `schedule_id` | `scheduleName`, `scheduleStartDate`, `scheduleEndDate`, `preferredTriggerHour`, `preferredTriggerDayOfWeek`, `preferredTriggerDayOfMonth`, `schemaVersion` |
| `ebay.delete_feed_schedule` | `schedule_id` | - |

### Sell: Stores

| Capability | Required | Optional |
|---|---|---|
| `ebay.get_store` | - | - |
| `ebay.get_store_categories` | - | - |
| `ebay.add_store_category` | `categoryName` | `destinationParentCategoryId`, `listingDestinationCategoryId` |
| `ebay.rename_store_category` | `category_id`, `categoryName` | - |
| `ebay.delete_store_category` | `category_id` | `listingDestinationCategoryId` |
| `ebay.move_store_category` | `categoryId` | `destinationParentCategoryId`, `listingDestinationCategoryId` |
| `ebay.list_store_tasks` | - | - |
| `ebay.get_store_task` | `task_id` | - |

### Buy: Browse

| Capability | Required | Optional |
|---|---|---|
| `ebay.browse_get_item_by_legacy_id` | `legacy_item_id` | `legacy_variation_id`, `legacy_variation_sku`, `fieldgroups`, `quantity_for_shipping_estimate` |
| `ebay.browse_get_items_by_item_group` | `item_group_id` | `fieldgroups`, `quantity_for_shipping_estimate` |
| `ebay.browse_check_compatibility` | `item_id`, `compatibilityProperties` | - |

### Commerce: Taxonomy

| Capability | Required | Optional |
|---|---|---|
| `ebay.get_default_category_tree_id` | - | - |
| `ebay.get_taxonomy_category_subtree` | `category_id` | `category_tree_id` |
| `ebay.get_taxonomy_item_aspects` | `category_id` | `category_tree_id` |
| `ebay.get_taxonomy_compatibility_properties` | `category_id` | `category_tree_id` |
| `ebay.get_taxonomy_compatibility_property_values` | `category_id`, `compatibility_property` | `category_tree_id`, `filter` |
| `ebay.get_taxonomy_expired_categories` | - | `category_tree_id` |

### Commerce: Catalog

| Capability | Required | Optional |
|---|---|---|
| `ebay.search_catalog_products` | - | `q`, `gtin`, `mpn`, `category_ids`, `aspect_filter`, `fieldgroups`, `limit`, `offset` |
| `ebay.get_catalog_product` | `epid` | - |

### Commerce: Charity

| Capability | Required | Optional |
|---|---|---|
| `ebay.list_charity_orgs` | - | `q`, `registration_ids`, `limit`, `offset` |
| `ebay.get_charity_org` | `charity_org_id` | - |

### Commerce: Translation

| Capability | Required | Optional |
|---|---|---|
| `ebay.translate` | `from`, `to`, `text`, `translationContext` | - |

### Commerce: Media

| Capability | Required | Optional |
|---|---|---|
| `ebay.create_image_from_url` | `imageUrl` | - |
| `ebay.get_image` | `image_id` | - |
| `ebay.get_video` | `video_id` | - |
| `ebay.create_document_from_url` | `documentType`, `documentUrl`, `languages` | - |
| `ebay.get_document` | `document_id` | - |

### Commerce: Message

| Capability | Required | Optional |
|---|---|---|
| `ebay.list_conversations` | `conversation_type` | `conversation_status`, `other_party_username`, `reference_id`, `reference_type`, `start_time`, `end_time`, `limit`, `offset` |
| `ebay.get_conversation` | `conversation_id`, `conversation_type` | `limit`, `offset` |
| `ebay.send_message` | `messageText` | `conversationId`, `otherPartyUsername`, `reference`, `messageMedia`, `emailCopyToSender` |
| `ebay.update_conversation` | `conversationId`, `conversationType` | `conversationStatus`, `read` |
| `ebay.bulk_update_conversations` | `conversations` | - |

### Commerce: Feedback

| Capability | Required | Optional |
|---|---|---|
| `ebay.get_items_awaiting_feedback` | - | `filter`, `sort`, `limit`, `offset` |
| `ebay.get_feedback` | `user_id`, `feedback_type` | `feedback_id`, `listing_id`, `order_line_item_id`, `transaction_id`, `filter`, `sort`, `limit`, `offset` |
| `ebay.get_feedback_rating_summary` | `user_id`, `filter` | - |
| `ebay.leave_feedback` | `listingId`, `commentType` | `orderLineItemId`, `transactionId`, `commentText`, `images`, `sellerRatings` |
| `ebay.respond_to_feedback` | `feedbackId`, `recipientUserId`, `responseText`, `responseType` | - |

### Commerce: Notification

| Capability | Required | Optional |
|---|---|---|
| `ebay.list_notification_subscriptions` | - | `limit`, `continuation_token` |
| `ebay.get_notification_subscription` | `subscription_id` | - |
| `ebay.create_notification_subscription` | `topicId`, `destinationId`, `payload` | `status` |
| `ebay.update_notification_subscription` | `subscription_id`, `destinationId`, `payload`, `status` | - |
| `ebay.delete_notification_subscription` | `subscription_id` | - |
| `ebay.enable_notification_subscription` | `subscription_id` | - |
| `ebay.disable_notification_subscription` | `subscription_id` | - |
| `ebay.test_notification_subscription` | `subscription_id` | - |
| `ebay.create_notification_subscription_filter` | `subscription_id`, `filterSchema` | - |
| `ebay.get_notification_subscription_filter` | `subscription_id`, `filter_id` | - |
| `ebay.delete_notification_subscription_filter` | `subscription_id`, `filter_id` | - |

### Post-Order

| Capability | Required | Optional |
|---|---|---|
| `ebay.check_cancellation_eligibility` | `legacyOrderId` | - |
| `ebay.create_cancellation` | `legacyOrderId` | `cancelReason`, `buyerPaid`, `buyerPaidDate` |
| `ebay.search_cancellations` | - | `cancel_id`, `legacy_order_id`, `creation_date_range_from`, `creation_date_range_to`, `role`, `sort`, `limit`, `item_id`, `transaction_id`, `offset` |
| `ebay.get_cancellation` | `cancel_id` | `fieldgroups` |
| `ebay.approve_cancellation` | `cancel_id` | - |
| `ebay.reject_cancellation` | `cancel_id` | `shipmentDate`, `trackingNumber` |
| `ebay.search_cases` | - | `order_id`, `return_id`, `case_status_filter`, `case_creation_date_range_from`, `case_creation_date_range_to`, `sort`, `limit`, `item_id`, `transaction_id`, `offset` |
| `ebay.get_case` | `case_id` | - |
| `ebay.appeal_case` | `case_id` | `comments` |
| `ebay.search_inquiries` | - | `order_id`, `inquiry_status`, `inquiry_creation_date_range_from`, `inquiry_creation_date_range_to`, `sort`, `limit`, `item_id`, `transaction_id`, `offset` |
| `ebay.get_inquiry` | `inquiry_id` | - |
| `ebay.escalate_inquiry` | `inquiry_id`, `comments`, `escalateInquiryReason` | - |
| `ebay.issue_inquiry_refund` | `inquiry_id` | `comments` |
| `ebay.provide_inquiry_shipment_info` | `inquiry_id` | `proofOfShipmentUploaded`, `sellerComments`, `shippedWithTracking`, `shippingCarrierName`, `shippingDate`, `trackingNumber` |
| `ebay.send_inquiry_message` | `inquiry_id`, `message` | - |
| `ebay.create_return` | `returnRequest` | `draftId`, `fieldgroups` |
| `ebay.search_returns` | - | `return_id`, `order_id`, `return_state`, `states`, `role`, `creation_date_range_from`, `creation_date_range_to`, `sort`, `limit`, `item_id`, `transaction_id`, `offset` |
| `ebay.get_return` | `return_id` | `fieldgroups` |
| `ebay.get_return_preferences` | - | - |
| `ebay.set_return_preferences` | `rmaRequired` | - |
| `ebay.decide_return` | `return_id`, `decision` | `comments`, `keepOriginalItem`, `partialRefundAmount`, `RMANumber`, `rMAProvided` |
| `ebay.issue_return_refund` | `return_id`, `refundDetail` | `comments`, `relistItem` |
| `ebay.mark_return_received` | `return_id` | `comments` |
| `ebay.escalate_return` | `return_id` | `reason`, `comments` |
| `ebay.send_return_message` | `return_id`, `message` | - |
| `ebay.add_return_shipping_label` | `return_id`, `labelAction` | `carrierEnum`, `carrierName`, `trackingNumber`, `fileId`, `noLabelReason`, `forwardShippingLabelProvided`, `labelSentDate`, `returnLabelCost`, `comments` |
| `ebay.get_return_tracking` | `return_id`, `carrier_used`, `tracking_number` | - |
| `ebay.get_return_files` | `return_id` | - |
| `ebay.upload_return_file` | `return_id`, `data`, `fileName`, `filePurpose` | - |

## Scope options

eBay's scopes are long URI strings, grouped here for the operator-facing
connect screen (see `capabilities.py:SCOPE_OPTIONS`):

| Scope                                  | Label                             | Default |
| -------------------------------------- | --------------------------------- | ------- |
| `…/api_scope/commerce.identity.readonly` | Read seller account identity     | true    |
| `…/api_scope/sell.inventory.readonly`  | Read inventory, offers, locations | true    |
| `…/api_scope/sell.inventory`           | Create, update, remove listings   | false   |
| `…/api_scope/sell.fulfillment.readonly` | Read orders                      | true    |
| `…/api_scope/sell.fulfillment`         | Ship orders / issue refunds       | false   |
| `…/api_scope/sell.account.readonly`    | Read seller account policies      | true    |
| `…/api_scope`                          | Read public eBay catalog          | true    |

## Response scrubbing

No fields in the current capability set echo back credential material
(API tokens, refresh tokens, webhook secrets). `commerce.identity`'s
`/user/` response includes the seller's account `email` — that's the
product, not a credential. `scrub` is imported in the adapter so future
endpoints (e.g. application key listings, webhook descriptors) have an
obvious in-file precedent to follow.

## Diff vs. spec

Initial implementation. Spec gaps filled by the implementation:

1. Spec's currency enums (USD/GBP/EUR/CAD/AUD) collapsed to `["USD"]` per
   platform convention.
2. Spec didn't mention `Content-Language` — eBay's Sell write APIs require
   it to match the marketplace (`en-US` for `EBAY_US`, etc.). Adapter sets
   it automatically.
3. Spec's `list_orders` example showed `filter=...` opaquely; the adapter
   constructs `orderfulfillmentstatus:{...}` + `creationdate:[..]` from
   user-friendly `order_status` / `creation_date_*` params.
4. Spec didn't say where `fulfillmentId` comes back on `ship_order`. eBay
   actually returns it in the `Location` header (201 with empty body);
   adapter extracts it as a fallback when the body is empty.
