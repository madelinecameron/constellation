"""Square (REST API v2) provider adapter — pure business logic.

Capability map:
    square.list_locations -> GET /v2/locations
    square.list_payments -> GET /v2/payments
    square.get_payment -> GET /v2/payments/{payment_id}
    square.refund_payment -> POST /v2/refunds
    square.list_orders -> POST /v2/orders/search
    square.get_order -> GET /v2/orders/{order_id}
    square.list_customers -> GET /v2/customers
    square.create_customer -> POST /v2/customers
    square.search_catalog_items -> POST /v2/catalog/search-catalog-items
    square.list_invoices -> GET /v2/invoices
    square.get_location -> GET /v2/locations/{location_id}
    square.create_location -> POST /v2/locations
    square.update_location -> PUT /v2/locations/{location_id}
    square.list_merchants -> GET /v2/merchants
    square.get_merchant -> GET /v2/merchants/{merchant_id}
    square.get_token_status -> POST /oauth2/token/status
    square.create_payment -> POST /v2/payments
    square.update_payment -> PUT /v2/payments/{payment_id}
    square.cancel_payment -> POST /v2/payments/{payment_id}/cancel
    square.complete_payment -> POST /v2/payments/{payment_id}/complete
    square.cancel_payment_by_idempotency_key -> POST /v2/payments/cancel
    square.list_refunds -> GET /v2/refunds
    square.get_refund -> GET /v2/refunds/{refund_id}
    square.list_cards -> GET /v2/cards
    square.get_card -> GET /v2/cards/{card_id}
    square.create_card -> POST /v2/cards
    square.disable_card -> POST /v2/cards/{card_id}/disable
    square.list_payouts -> GET /v2/payouts
    square.get_payout -> GET /v2/payouts/{payout_id}
    square.list_payout_entries -> GET /v2/payouts/{payout_id}/payout-entries
    square.list_bank_accounts -> GET /v2/bank-accounts
    square.get_bank_account -> GET /v2/bank-accounts/{bank_account_id}
    square.get_bank_account_by_v1_id -> GET /v2/bank-accounts/by-v1-id/{v1_bank_account_id}
    square.list_disputes -> GET /v2/disputes
    square.get_dispute -> GET /v2/disputes/{dispute_id}
    square.list_dispute_evidence -> GET /v2/disputes/{dispute_id}/evidence
    square.get_dispute_evidence -> GET /v2/disputes/{dispute_id}/evidence/{evidence_id}
    square.accept_dispute -> POST /v2/disputes/{dispute_id}/accept
    square.create_dispute_evidence_text -> POST /v2/disputes/{dispute_id}/evidence-text
    square.delete_dispute_evidence -> DELETE /v2/disputes/{dispute_id}/evidence/{evidence_id}
    square.submit_dispute_evidence -> POST /v2/disputes/{dispute_id}/submit-evidence
    square.list_cash_drawer_shifts -> GET /v2/cash-drawers/shifts
    square.get_cash_drawer_shift -> GET /v2/cash-drawers/shifts/{shift_id}
    square.list_cash_drawer_shift_events -> GET /v2/cash-drawers/shifts/{shift_id}/events
    square.create_order -> POST /v2/orders
    square.batch_get_orders -> POST /v2/orders/batch-retrieve
    square.calculate_order -> POST /v2/orders/calculate
    square.clone_order -> POST /v2/orders/clone
    square.update_order -> PUT /v2/orders/{order_id}
    square.pay_order -> POST /v2/orders/{order_id}/pay
    square.list_payment_links -> GET /v2/online-checkout/payment-links
    square.get_payment_link -> GET /v2/online-checkout/payment-links/{payment_link_id}
    square.create_payment_link -> POST /v2/online-checkout/payment-links
    square.update_payment_link -> PUT /v2/online-checkout/payment-links/{payment_link_id}
    square.delete_payment_link -> DELETE /v2/online-checkout/payment-links/{payment_link_id}
    square.get_location_checkout_settings -> GET /v2/online-checkout/location-settings/{location_id}
    square.update_location_checkout_settings -> PUT /v2/online-checkout/location-settings/{location_id}
    square.get_merchant_checkout_settings -> GET /v2/online-checkout/merchant-settings
    square.update_merchant_checkout_settings -> PUT /v2/online-checkout/merchant-settings
    square.get_invoice -> GET /v2/invoices/{invoice_id}
    square.search_invoices -> POST /v2/invoices/search
    square.create_invoice -> POST /v2/invoices
    square.update_invoice -> PUT /v2/invoices/{invoice_id}
    square.delete_invoice -> DELETE /v2/invoices/{invoice_id}
    square.cancel_invoice -> POST /v2/invoices/{invoice_id}/cancel
    square.publish_invoice -> POST /v2/invoices/{invoice_id}/publish
    square.delete_invoice_attachment -> DELETE /v2/invoices/{invoice_id}/attachments/{attachment_id}
    square.list_subscriptions -> POST /v2/subscriptions/search
    square.get_subscription -> GET /v2/subscriptions/{subscription_id}
    square.list_subscription_events -> GET /v2/subscriptions/{subscription_id}/events
    square.create_subscription -> POST /v2/subscriptions
    square.update_subscription -> PUT /v2/subscriptions/{subscription_id}
    square.cancel_subscription -> POST /v2/subscriptions/{subscription_id}/cancel
    square.pause_subscription -> POST /v2/subscriptions/{subscription_id}/pause
    square.resume_subscription -> POST /v2/subscriptions/{subscription_id}/resume
    square.swap_subscription_plan -> POST /v2/subscriptions/{subscription_id}/swap-plan
    square.change_subscription_billing_anchor -> POST /v2/subscriptions/{subscription_id}/billing-anchor
    square.delete_subscription_action -> DELETE /v2/subscriptions/{subscription_id}/actions/{action_id}
    square.bulk_swap_subscription_plan -> POST /v2/subscriptions/bulk-swap-plan
    square.get_customer -> GET /v2/customers/{customer_id}
    square.search_customers -> POST /v2/customers/search
    square.update_customer -> PUT /v2/customers/{customer_id}
    square.delete_customer -> DELETE /v2/customers/{customer_id}
    square.bulk_create_customers -> POST /v2/customers/bulk-create
    square.bulk_update_customers -> POST /v2/customers/bulk-update
    square.bulk_delete_customers -> POST /v2/customers/bulk-delete
    square.bulk_get_customers -> POST /v2/customers/bulk-retrieve
    square.list_customer_groups -> GET /v2/customers/groups
    square.get_customer_group -> GET /v2/customers/groups/{group_id}
    square.create_customer_group -> POST /v2/customers/groups
    square.update_customer_group -> PUT /v2/customers/groups/{group_id}
    square.delete_customer_group -> DELETE /v2/customers/groups/{group_id}
    square.add_customer_to_group -> PUT /v2/customers/{customer_id}/groups/{group_id}
    square.remove_customer_from_group -> DELETE /v2/customers/{customer_id}/groups/{group_id}
    square.list_customer_segments -> GET /v2/customers/segments
    square.get_customer_segment -> GET /v2/customers/segments/{segment_id}
    square.list_catalog -> GET /v2/catalog/list
    square.get_catalog_object -> GET /v2/catalog/object/{object_id}
    square.batch_get_catalog_objects -> POST /v2/catalog/batch-retrieve
    square.search_catalog_objects -> POST /v2/catalog/search
    square.get_catalog_info -> GET /v2/catalog/info
    square.upsert_catalog_object -> POST /v2/catalog/object
    square.batch_upsert_catalog_objects -> POST /v2/catalog/batch-upsert
    square.delete_catalog_object -> DELETE /v2/catalog/object/{object_id}
    square.batch_delete_catalog_objects -> POST /v2/catalog/batch-delete
    square.update_item_taxes -> POST /v2/catalog/update-item-taxes
    square.update_item_modifier_lists -> POST /v2/catalog/update-item-modifier-lists
    square.batch_retrieve_inventory_counts -> POST /v2/inventory/counts/batch-retrieve
    square.get_inventory_count -> GET /v2/inventory/{catalog_object_id}
    square.batch_retrieve_inventory_changes -> POST /v2/inventory/changes/batch-retrieve
    square.batch_change_inventory -> POST /v2/inventory/changes/batch-create
    square.get_inventory_adjustment -> GET /v2/inventory/adjustments/{adjustment_id}
    square.get_inventory_physical_count -> GET /v2/inventory/physical-counts/{physical_count_id}
    square.create_terminal_checkout -> POST /v2/terminals/checkouts
    square.search_terminal_checkouts -> POST /v2/terminals/checkouts/search
    square.get_terminal_checkout -> GET /v2/terminals/checkouts/{checkout_id}
    square.cancel_terminal_checkout -> POST /v2/terminals/checkouts/{checkout_id}/cancel
    square.dismiss_terminal_checkout -> POST /v2/terminals/checkouts/{checkout_id}/dismiss
    square.create_terminal_refund -> POST /v2/terminals/refunds
    square.search_terminal_refunds -> POST /v2/terminals/refunds/search
    square.get_terminal_refund -> GET /v2/terminals/refunds/{terminal_refund_id}
    square.cancel_terminal_refund -> POST /v2/terminals/refunds/{terminal_refund_id}/cancel
    square.dismiss_terminal_refund -> POST /v2/terminals/refunds/{terminal_refund_id}/dismiss
    square.create_terminal_action -> POST /v2/terminals/actions
    square.search_terminal_actions -> POST /v2/terminals/actions/search
    square.get_terminal_action -> GET /v2/terminals/actions/{action_id}
    square.cancel_terminal_action -> POST /v2/terminals/actions/{action_id}/cancel
    square.dismiss_terminal_action -> POST /v2/terminals/actions/{action_id}/dismiss
    square.list_devices -> GET /v2/devices
    square.get_device -> GET /v2/devices/{device_id}
    square.list_device_codes -> GET /v2/devices/codes
    square.get_device_code -> GET /v2/devices/codes/{id}
    square.create_device_code -> POST /v2/devices/codes
    square.list_gift_cards -> GET /v2/gift-cards
    square.get_gift_card -> GET /v2/gift-cards/{id}
    square.get_gift_card_from_gan -> POST /v2/gift-cards/from-gan
    square.get_gift_card_from_nonce -> POST /v2/gift-cards/from-nonce
    square.create_gift_card -> POST /v2/gift-cards
    square.link_customer_to_gift_card -> POST /v2/gift-cards/{gift_card_id}/link-customer
    square.unlink_customer_from_gift_card -> POST /v2/gift-cards/{gift_card_id}/unlink-customer
    square.list_gift_card_activities -> GET /v2/gift-cards/activities
    square.create_gift_card_activity -> POST /v2/gift-cards/activities
    square.create_loyalty_account -> POST /v2/loyalty/accounts
    square.search_loyalty_accounts -> POST /v2/loyalty/accounts/search
    square.get_loyalty_account -> GET /v2/loyalty/accounts/{account_id}
    square.accumulate_loyalty_points -> POST /v2/loyalty/accounts/{account_id}/accumulate
    square.adjust_loyalty_points -> POST /v2/loyalty/accounts/{account_id}/adjust
    square.search_loyalty_events -> POST /v2/loyalty/events/search
    square.get_loyalty_program -> GET /v2/loyalty/programs/{program_id}
    square.calculate_loyalty_points -> POST /v2/loyalty/programs/{program_id}/calculate
    square.list_loyalty_promotions -> GET /v2/loyalty/programs/{program_id}/promotions
    square.get_loyalty_promotion -> GET /v2/loyalty/programs/{program_id}/promotions/{promotion_id}
    square.create_loyalty_promotion -> POST /v2/loyalty/programs/{program_id}/promotions
    square.cancel_loyalty_promotion -> POST /v2/loyalty/programs/{program_id}/promotions/{promotion_id}/cancel
    square.create_loyalty_reward -> POST /v2/loyalty/rewards
    square.search_loyalty_rewards -> POST /v2/loyalty/rewards/search
    square.get_loyalty_reward -> GET /v2/loyalty/rewards/{reward_id}
    square.delete_loyalty_reward -> DELETE /v2/loyalty/rewards/{reward_id}
    square.redeem_loyalty_reward -> POST /v2/loyalty/rewards/{reward_id}/redeem
    square.search_team_members -> POST /v2/team-members/search
    square.get_team_member -> GET /v2/team-members/{team_member_id}
    square.create_team_member -> POST /v2/team-members
    square.update_team_member -> PUT /v2/team-members/{team_member_id}
    square.bulk_create_team_members -> POST /v2/team-members/bulk-create
    square.bulk_update_team_members -> POST /v2/team-members/bulk-update
    square.list_jobs -> GET /v2/team-members/jobs
    square.get_job -> GET /v2/team-members/jobs/{job_id}
    square.create_job -> POST /v2/team-members/jobs
    square.update_job -> PUT /v2/team-members/jobs/{job_id}
    square.get_wage_setting -> GET /v2/team-members/{team_member_id}/wage-setting
    square.update_wage_setting -> PUT /v2/team-members/{team_member_id}/wage-setting
    square.list_break_types -> GET /v2/labor/break-types
    square.get_break_type -> GET /v2/labor/break-types/{id}
    square.create_break_type -> POST /v2/labor/break-types
    square.update_break_type -> PUT /v2/labor/break-types/{id}
    square.delete_break_type -> DELETE /v2/labor/break-types/{id}
    square.list_team_member_wages -> GET /v2/labor/team-member-wages
    square.get_team_member_wage -> GET /v2/labor/team-member-wages/{id}
    square.list_workweek_configs -> GET /v2/labor/workweek-configs
    square.update_workweek_config -> PUT /v2/labor/workweek-configs/{id}
    square.search_timecards -> POST /v2/labor/timecards/search
    square.get_timecard -> GET /v2/labor/timecards/{id}
    square.create_timecard -> POST /v2/labor/timecards
    square.update_timecard -> PUT /v2/labor/timecards/{id}
    square.delete_timecard -> DELETE /v2/labor/timecards/{id}
    square.search_scheduled_shifts -> POST /v2/labor/scheduled-shifts/search
    square.get_scheduled_shift -> GET /v2/labor/scheduled-shifts/{id}
    square.create_scheduled_shift -> POST /v2/labor/scheduled-shifts
    square.update_scheduled_shift -> PUT /v2/labor/scheduled-shifts/{id}
    square.publish_scheduled_shift -> POST /v2/labor/scheduled-shifts/{id}/publish
    square.bulk_publish_scheduled_shifts -> POST /v2/labor/scheduled-shifts/bulk-publish
    square.list_bookings -> GET /v2/bookings
    square.get_booking -> GET /v2/bookings/{booking_id}
    square.bulk_get_bookings -> POST /v2/bookings/bulk-retrieve
    square.search_booking_availability -> POST /v2/bookings/availability/search
    square.create_booking -> POST /v2/bookings
    square.update_booking -> PUT /v2/bookings/{booking_id}
    square.cancel_booking -> POST /v2/bookings/{booking_id}/cancel
    square.get_business_booking_profile -> GET /v2/bookings/business-booking-profile
    square.list_location_booking_profiles -> GET /v2/bookings/location-booking-profiles
    square.get_location_booking_profile -> GET /v2/bookings/location-booking-profiles/{location_id}
    square.list_team_member_booking_profiles -> GET /v2/bookings/team-member-booking-profiles
    square.bulk_get_team_member_booking_profiles -> POST /v2/bookings/team-member-booking-profiles/bulk-retrieve
    square.get_team_member_booking_profile -> GET /v2/bookings/team-member-booking-profiles/{team_member_id}
    square.search_vendors -> POST /v2/vendors/search
    square.get_vendor -> GET /v2/vendors/{vendor_id}
    square.bulk_get_vendors -> POST /v2/vendors/bulk-retrieve
    square.create_vendor -> POST /v2/vendors/create
    square.update_vendor -> PUT /v2/vendors/{vendor_id}
    square.bulk_create_vendors -> POST /v2/vendors/bulk-create
    square.bulk_update_vendors -> PUT /v2/vendors/bulk-update
    square.search_transfer_orders -> POST /v2/transfer-orders/search
    square.get_transfer_order -> GET /v2/transfer-orders/{transfer_order_id}
    square.create_transfer_order -> POST /v2/transfer-orders
    square.update_transfer_order -> PUT /v2/transfer-orders/{transfer_order_id}
    square.delete_transfer_order -> DELETE /v2/transfer-orders/{transfer_order_id}
    square.start_transfer_order -> POST /v2/transfer-orders/{transfer_order_id}/start
    square.receive_transfer_order -> POST /v2/transfer-orders/{transfer_order_id}/receive
    square.cancel_transfer_order -> POST /v2/transfer-orders/{transfer_order_id}/cancel
    square.list_inventory_adjustment_reasons -> GET /v2/inventory/adjustment-reasons
    square.get_inventory_adjustment_reason -> POST /v2/inventory/adjustment-reasons/retrieve
    square.create_inventory_adjustment_reason -> POST /v2/inventory/adjustment-reasons/create
    square.update_inventory_adjustment_reason -> PUT /v2/inventory/adjustment-reasons/update
    square.delete_inventory_adjustment_reason -> POST /v2/inventory/adjustment-reasons/delete
    square.restore_inventory_adjustment_reason -> POST /v2/inventory/adjustment-reasons/restore
    square.update_inventory_adjustment -> PUT /v2/inventory/adjustments/update
    square.search_events -> POST /v2/events
    square.list_event_types -> GET /v2/events/types
    square.enable_events -> PUT /v2/events/enable
    square.disable_events -> PUT /v2/events/disable
    square.list_sites -> GET /v2/sites
    square.get_snippet -> GET /v2/sites/{site_id}/snippet
    square.upsert_snippet -> POST /v2/sites/{site_id}/snippet
    square.delete_snippet -> DELETE /v2/sites/{site_id}/snippet
    square.list_channels -> GET /v2/channels
    square.get_channel -> GET /v2/channels/{channel_id}
    square.bulk_get_channels -> POST /v2/channels/bulk-retrieve
    square.create_bank_account -> POST /v2/bank-accounts
    square.disable_bank_account -> POST /v2/bank-accounts/{bank_account_id}/disable
    square.register_apple_pay_domain -> POST /v2/apple-pay/domains
    square.list_location_custom_attribute_definitions -> GET /v2/locations/custom-attribute-definitions
    square.get_location_custom_attribute_definition -> GET /v2/locations/custom-attribute-definitions/{key}
    square.create_location_custom_attribute_definition -> POST /v2/locations/custom-attribute-definitions
    square.update_location_custom_attribute_definition -> PUT /v2/locations/custom-attribute-definitions/{key}
    square.delete_location_custom_attribute_definition -> DELETE /v2/locations/custom-attribute-definitions/{key}
    square.list_location_custom_attributes -> GET /v2/locations/{location_id}/custom-attributes
    square.get_location_custom_attribute -> GET /v2/locations/{location_id}/custom-attributes/{key}
    square.upsert_location_custom_attribute -> POST /v2/locations/{location_id}/custom-attributes/{key}
    square.delete_location_custom_attribute -> DELETE /v2/locations/{location_id}/custom-attributes/{key}
    square.bulk_upsert_location_custom_attributes -> POST /v2/locations/custom-attributes/bulk-upsert
    square.bulk_delete_location_custom_attributes -> POST /v2/locations/custom-attributes/bulk-delete
    square.list_merchant_custom_attribute_definitions -> GET /v2/merchants/custom-attribute-definitions
    square.get_merchant_custom_attribute_definition -> GET /v2/merchants/custom-attribute-definitions/{key}
    square.create_merchant_custom_attribute_definition -> POST /v2/merchants/custom-attribute-definitions
    square.update_merchant_custom_attribute_definition -> PUT /v2/merchants/custom-attribute-definitions/{key}
    square.delete_merchant_custom_attribute_definition -> DELETE /v2/merchants/custom-attribute-definitions/{key}
    square.list_merchant_custom_attributes -> GET /v2/merchants/{merchant_id}/custom-attributes
    square.get_merchant_custom_attribute -> GET /v2/merchants/{merchant_id}/custom-attributes/{key}
    square.upsert_merchant_custom_attribute -> POST /v2/merchants/{merchant_id}/custom-attributes/{key}
    square.delete_merchant_custom_attribute -> DELETE /v2/merchants/{merchant_id}/custom-attributes/{key}
    square.bulk_upsert_merchant_custom_attributes -> POST /v2/merchants/custom-attributes/bulk-upsert
    square.bulk_delete_merchant_custom_attributes -> POST /v2/merchants/custom-attributes/bulk-delete
    square.list_order_custom_attribute_definitions -> GET /v2/orders/custom-attribute-definitions
    square.get_order_custom_attribute_definition -> GET /v2/orders/custom-attribute-definitions/{key}
    square.create_order_custom_attribute_definition -> POST /v2/orders/custom-attribute-definitions
    square.update_order_custom_attribute_definition -> PUT /v2/orders/custom-attribute-definitions/{key}
    square.delete_order_custom_attribute_definition -> DELETE /v2/orders/custom-attribute-definitions/{key}
    square.list_order_custom_attributes -> GET /v2/orders/{order_id}/custom-attributes
    square.get_order_custom_attribute -> GET /v2/orders/{order_id}/custom-attributes/{custom_attribute_key}
    square.upsert_order_custom_attribute -> POST /v2/orders/{order_id}/custom-attributes/{custom_attribute_key}
    square.delete_order_custom_attribute -> DELETE /v2/orders/{order_id}/custom-attributes/{custom_attribute_key}
    square.bulk_upsert_order_custom_attributes -> POST /v2/orders/custom-attributes/bulk-upsert
    square.bulk_delete_order_custom_attributes -> POST /v2/orders/custom-attributes/bulk-delete
    square.list_customer_custom_attribute_definitions -> GET /v2/customers/custom-attribute-definitions
    square.get_customer_custom_attribute_definition -> GET /v2/customers/custom-attribute-definitions/{key}
    square.create_customer_custom_attribute_definition -> POST /v2/customers/custom-attribute-definitions
    square.update_customer_custom_attribute_definition -> PUT /v2/customers/custom-attribute-definitions/{key}
    square.delete_customer_custom_attribute_definition -> DELETE /v2/customers/custom-attribute-definitions/{key}
    square.list_customer_custom_attributes -> GET /v2/customers/{customer_id}/custom-attributes
    square.get_customer_custom_attribute -> GET /v2/customers/{customer_id}/custom-attributes/{key}
    square.upsert_customer_custom_attribute -> POST /v2/customers/{customer_id}/custom-attributes/{key}
    square.delete_customer_custom_attribute -> DELETE /v2/customers/{customer_id}/custom-attributes/{key}
    square.bulk_upsert_customer_custom_attributes -> POST /v2/customers/custom-attributes/bulk-upsert
    square.list_booking_custom_attribute_definitions -> GET /v2/bookings/custom-attribute-definitions
    square.get_booking_custom_attribute_definition -> GET /v2/bookings/custom-attribute-definitions/{key}
    square.create_booking_custom_attribute_definition -> POST /v2/bookings/custom-attribute-definitions
    square.update_booking_custom_attribute_definition -> PUT /v2/bookings/custom-attribute-definitions/{key}
    square.delete_booking_custom_attribute_definition -> DELETE /v2/bookings/custom-attribute-definitions/{key}
    square.list_booking_custom_attributes -> GET /v2/bookings/{booking_id}/custom-attributes
    square.get_booking_custom_attribute -> GET /v2/bookings/{booking_id}/custom-attributes/{key}
    square.upsert_booking_custom_attribute -> PUT /v2/bookings/{booking_id}/custom-attributes/{key}
    square.delete_booking_custom_attribute -> DELETE /v2/bookings/{booking_id}/custom-attributes/{key}
    square.bulk_upsert_booking_custom_attributes -> POST /v2/bookings/custom-attributes/bulk-upsert
    square.bulk_delete_booking_custom_attributes -> POST /v2/bookings/custom-attributes/bulk-delete

Notes:
    - Auth: ``Authorization: Bearer <access_token>``. Personal access tokens
      and OAuth bearer tokens both work; the adapter doesn't refresh.
    - ``Square-Version`` header is required; defaults to 2024-10-17 and can be
      overridden per-call via ``params.api_version`` or per-credential.
      Capabilities in ``MIN_API_VERSIONS``, and the params listed in
      ``PARAM_MIN_API_VERSIONS``, raise an older pinned version to the first
      one that serves them unless ``params.api_version`` is set.
    - Mutations accept an ``idempotency_key`` (<=45 chars). The adapter
      generates a UUID4 when the caller omits it.
      ``cancel_payment_by_idempotency_key`` is the exception: its key names
      the original payment, so it is required.
    - Path segments built from params go through ``_seg``, which rejects
      ``/``, ``?``, ``#``, ``\\`` and dot segments and percent-encodes the rest.
    - Environment toggle: ``production`` (default) vs ``sandbox`` — passed via
      ``params.environment`` or ``credentials.environment``.
    - ``amount_money`` shape is ``{"amount": int_cents, "currency": "USD"}``;
      adapter validates positive int + 3-letter ISO 4217.
"""

import uuid
from functools import partial
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

PRODUCTION_BASE = "https://connect.squareup.com"
SANDBOX_BASE = "https://connect.squareupsandbox.com"
DEFAULT_API_VERSION = "2024-10-17"
IDEMPOTENCY_KEY_MAX = 45
_JOBS_VERSION = "2024-12-18"
_LABOR_VERSION = "2025-05-21"
_TRANSFER_ORDERS_VERSION = "2025-10-16"
_CHANNELS_VERSION = "2025-10-16"
_ADJUSTMENT_REASONS_VERSION = "2026-09-16"
_BANK_ACCOUNT_WRITES_VERSION = "2026-09-16"
CUSTOM_ATTRIBUTE_OWNERS = {
    "location": {
        "base": "/v2/locations",
        "owner_id": "location_id",
        "upsert_method": "POST",
        "bulk_delete": True,
        "visibility_filter": True,
    },
    "merchant": {
        "base": "/v2/merchants",
        "owner_id": "merchant_id",
        "upsert_method": "POST",
        "bulk_delete": True,
        "visibility_filter": True,
    },
    "order": {
        "base": "/v2/orders",
        "owner_id": "order_id",
        "upsert_method": "POST",
        "bulk_delete": True,
        "visibility_filter": True,
    },
    "customer": {
        "base": "/v2/customers",
        "owner_id": "customer_id",
        "upsert_method": "POST",
        "bulk_delete": False,
        "visibility_filter": False,
    },
    "booking": {
        "base": "/v2/bookings",
        "owner_id": "booking_id",
        "upsert_method": "PUT",
        "bulk_delete": True,
        "visibility_filter": False,
    },
}
MIN_API_VERSIONS = {
    "square.list_jobs": _JOBS_VERSION,
    "square.get_job": _JOBS_VERSION,
    "square.create_job": _JOBS_VERSION,
    "square.update_job": _JOBS_VERSION,
    "square.search_timecards": _LABOR_VERSION,
    "square.get_timecard": _LABOR_VERSION,
    "square.create_timecard": _LABOR_VERSION,
    "square.update_timecard": _LABOR_VERSION,
    "square.delete_timecard": _LABOR_VERSION,
    "square.search_scheduled_shifts": _LABOR_VERSION,
    "square.get_scheduled_shift": _LABOR_VERSION,
    "square.create_scheduled_shift": _LABOR_VERSION,
    "square.update_scheduled_shift": _LABOR_VERSION,
    "square.publish_scheduled_shift": _LABOR_VERSION,
    "square.bulk_publish_scheduled_shifts": _LABOR_VERSION,
    "square.search_transfer_orders": _TRANSFER_ORDERS_VERSION,
    "square.get_transfer_order": _TRANSFER_ORDERS_VERSION,
    "square.create_transfer_order": _TRANSFER_ORDERS_VERSION,
    "square.update_transfer_order": _TRANSFER_ORDERS_VERSION,
    "square.delete_transfer_order": _TRANSFER_ORDERS_VERSION,
    "square.start_transfer_order": _TRANSFER_ORDERS_VERSION,
    "square.receive_transfer_order": _TRANSFER_ORDERS_VERSION,
    "square.cancel_transfer_order": _TRANSFER_ORDERS_VERSION,
    "square.list_channels": _CHANNELS_VERSION,
    "square.get_channel": _CHANNELS_VERSION,
    "square.bulk_get_channels": _CHANNELS_VERSION,
    "square.list_inventory_adjustment_reasons": _ADJUSTMENT_REASONS_VERSION,
    "square.get_inventory_adjustment_reason": _ADJUSTMENT_REASONS_VERSION,
    "square.create_inventory_adjustment_reason": _ADJUSTMENT_REASONS_VERSION,
    "square.update_inventory_adjustment_reason": _ADJUSTMENT_REASONS_VERSION,
    "square.delete_inventory_adjustment_reason": _ADJUSTMENT_REASONS_VERSION,
    "square.restore_inventory_adjustment_reason": _ADJUSTMENT_REASONS_VERSION,
    "square.update_inventory_adjustment": _ADJUSTMENT_REASONS_VERSION,
    "square.create_bank_account": _BANK_ACCOUNT_WRITES_VERSION,
    "square.disable_bank_account": _BANK_ACCOUNT_WRITES_VERSION,
}
_UPDATED_AT_FILTERS = ("sort_field", "updated_at_begin_time", "updated_at_end_time")
PARAM_MIN_API_VERSIONS = {
    "square.list_payments": (_UPDATED_AT_FILTERS, "2024-12-18"),
    "square.list_refunds": (_UPDATED_AT_FILTERS, "2025-02-20"),
}

_CUSTOMER_FIELDS = (
    "given_name",
    "family_name",
    "company_name",
    "nickname",
    "email_address",
    "address",
    "phone_number",
    "reference_id",
    "note",
    "birthday",
    "tax_ids",
)

_PAYMENT_FIELDS = (
    "tip_money",
    "app_fee_money",
    "delay_duration",
    "delay_action",
    "autocomplete",
    "order_id",
    "customer_id",
    "location_id",
    "team_member_id",
    "reference_id",
    "verification_token",
    "accept_partial_authorization",
    "buyer_email_address",
    "buyer_phone_number",
    "billing_address",
    "shipping_address",
    "note",
    "statement_description_identifier",
    "cash_details",
    "external_details",
    "customer_details",
)


class SquareAdapter:
    def __init__(self):
        self._http_factory = lambda base, session=None: HTTPClient(
            base_url=base, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "square.list_locations", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "square.list_locations": self._list_locations,
            "square.list_payments": self._list_payments,
            "square.get_payment": self._get_payment,
            "square.refund_payment": self._refund_payment,
            "square.list_orders": self._list_orders,
            "square.get_order": self._get_order,
            "square.list_customers": self._list_customers,
            "square.create_customer": self._create_customer,
            "square.search_catalog_items": self._search_catalog_items,
            "square.list_invoices": self._list_invoices,
            "square.get_location": self._get_location,
            "square.create_location": self._create_location,
            "square.update_location": self._update_location,
            "square.list_merchants": self._list_merchants,
            "square.get_merchant": self._get_merchant,
            "square.get_token_status": self._get_token_status,
            "square.create_payment": self._create_payment,
            "square.update_payment": self._update_payment,
            "square.cancel_payment": self._cancel_payment,
            "square.complete_payment": self._complete_payment,
            "square.cancel_payment_by_idempotency_key": (
                self._cancel_payment_by_idempotency_key
            ),
            "square.list_refunds": self._list_refunds,
            "square.get_refund": self._get_refund,
            "square.list_cards": self._list_cards,
            "square.get_card": self._get_card,
            "square.create_card": self._create_card,
            "square.disable_card": self._disable_card,
            "square.list_payouts": self._list_payouts,
            "square.get_payout": self._get_payout,
            "square.list_payout_entries": self._list_payout_entries,
            "square.list_bank_accounts": self._list_bank_accounts,
            "square.get_bank_account": self._get_bank_account,
            "square.get_bank_account_by_v1_id": self._get_bank_account_by_v1_id,
            "square.list_disputes": self._list_disputes,
            "square.get_dispute": self._get_dispute,
            "square.accept_dispute": self._accept_dispute,
            "square.list_dispute_evidence": self._list_dispute_evidence,
            "square.get_dispute_evidence": self._get_dispute_evidence,
            "square.create_dispute_evidence_text": self._create_dispute_evidence_text,
            "square.delete_dispute_evidence": self._delete_dispute_evidence,
            "square.submit_dispute_evidence": self._submit_dispute_evidence,
            "square.list_cash_drawer_shifts": self._list_cash_drawer_shifts,
            "square.get_cash_drawer_shift": self._get_cash_drawer_shift,
            "square.list_cash_drawer_shift_events": (
                self._list_cash_drawer_shift_events
            ),
            "square.create_order": self._create_order,
            "square.batch_get_orders": self._batch_get_orders,
            "square.calculate_order": self._calculate_order,
            "square.clone_order": self._clone_order,
            "square.update_order": self._update_order,
            "square.pay_order": self._pay_order,
            "square.list_payment_links": self._list_payment_links,
            "square.get_payment_link": self._get_payment_link,
            "square.create_payment_link": self._create_payment_link,
            "square.update_payment_link": self._update_payment_link,
            "square.delete_payment_link": self._delete_payment_link,
            "square.get_location_checkout_settings": (
                self._get_location_checkout_settings
            ),
            "square.update_location_checkout_settings": (
                self._update_location_checkout_settings
            ),
            "square.get_merchant_checkout_settings": (
                self._get_merchant_checkout_settings
            ),
            "square.update_merchant_checkout_settings": (
                self._update_merchant_checkout_settings
            ),
            "square.get_invoice": self._get_invoice,
            "square.search_invoices": self._search_invoices,
            "square.create_invoice": self._create_invoice,
            "square.update_invoice": self._update_invoice,
            "square.delete_invoice": self._delete_invoice,
            "square.cancel_invoice": self._cancel_invoice,
            "square.publish_invoice": self._publish_invoice,
            "square.delete_invoice_attachment": self._delete_invoice_attachment,
            "square.list_subscriptions": self._list_subscriptions,
            "square.get_subscription": self._get_subscription,
            "square.create_subscription": self._create_subscription,
            "square.update_subscription": self._update_subscription,
            "square.cancel_subscription": self._cancel_subscription,
            "square.pause_subscription": self._pause_subscription,
            "square.resume_subscription": self._resume_subscription,
            "square.swap_subscription_plan": self._swap_subscription_plan,
            "square.change_subscription_billing_anchor": (
                self._change_subscription_billing_anchor
            ),
            "square.delete_subscription_action": self._delete_subscription_action,
            "square.list_subscription_events": self._list_subscription_events,
            "square.bulk_swap_subscription_plan": self._bulk_swap_subscription_plan,
            "square.get_customer": self._get_customer,
            "square.search_customers": self._search_customers,
            "square.update_customer": self._update_customer,
            "square.delete_customer": self._delete_customer,
            "square.bulk_create_customers": self._bulk_create_customers,
            "square.bulk_update_customers": self._bulk_update_customers,
            "square.bulk_delete_customers": self._bulk_delete_customers,
            "square.bulk_get_customers": self._bulk_get_customers,
            "square.list_customer_groups": self._list_customer_groups,
            "square.get_customer_group": self._get_customer_group,
            "square.create_customer_group": self._create_customer_group,
            "square.update_customer_group": self._update_customer_group,
            "square.delete_customer_group": self._delete_customer_group,
            "square.add_customer_to_group": self._add_customer_to_group,
            "square.remove_customer_from_group": self._remove_customer_from_group,
            "square.list_customer_segments": self._list_customer_segments,
            "square.get_customer_segment": self._get_customer_segment,
            "square.list_catalog": self._list_catalog,
            "square.get_catalog_object": self._get_catalog_object,
            "square.batch_get_catalog_objects": self._batch_get_catalog_objects,
            "square.search_catalog_objects": self._search_catalog_objects,
            "square.get_catalog_info": self._get_catalog_info,
            "square.upsert_catalog_object": self._upsert_catalog_object,
            "square.batch_upsert_catalog_objects": self._batch_upsert_catalog_objects,
            "square.delete_catalog_object": self._delete_catalog_object,
            "square.batch_delete_catalog_objects": self._batch_delete_catalog_objects,
            "square.update_item_taxes": self._update_item_taxes,
            "square.update_item_modifier_lists": self._update_item_modifier_lists,
            "square.batch_retrieve_inventory_counts": (
                self._batch_retrieve_inventory_counts
            ),
            "square.get_inventory_count": self._get_inventory_count,
            "square.batch_retrieve_inventory_changes": (
                self._batch_retrieve_inventory_changes
            ),
            "square.batch_change_inventory": self._batch_change_inventory,
            "square.get_inventory_adjustment": self._get_inventory_adjustment,
            "square.get_inventory_physical_count": self._get_inventory_physical_count,
            "square.create_terminal_checkout": self._create_terminal_checkout,
            "square.search_terminal_checkouts": self._search_terminal_checkouts,
            "square.get_terminal_checkout": self._get_terminal_checkout,
            "square.cancel_terminal_checkout": self._cancel_terminal_checkout,
            "square.dismiss_terminal_checkout": self._dismiss_terminal_checkout,
            "square.create_terminal_refund": self._create_terminal_refund,
            "square.search_terminal_refunds": self._search_terminal_refunds,
            "square.get_terminal_refund": self._get_terminal_refund,
            "square.cancel_terminal_refund": self._cancel_terminal_refund,
            "square.dismiss_terminal_refund": self._dismiss_terminal_refund,
            "square.create_terminal_action": self._create_terminal_action,
            "square.search_terminal_actions": self._search_terminal_actions,
            "square.get_terminal_action": self._get_terminal_action,
            "square.cancel_terminal_action": self._cancel_terminal_action,
            "square.dismiss_terminal_action": self._dismiss_terminal_action,
            "square.list_devices": self._list_devices,
            "square.get_device": self._get_device,
            "square.list_device_codes": self._list_device_codes,
            "square.get_device_code": self._get_device_code,
            "square.create_device_code": self._create_device_code,
            "square.list_gift_cards": self._list_gift_cards,
            "square.get_gift_card": self._get_gift_card,
            "square.get_gift_card_from_gan": self._get_gift_card_from_gan,
            "square.get_gift_card_from_nonce": self._get_gift_card_from_nonce,
            "square.create_gift_card": self._create_gift_card,
            "square.link_customer_to_gift_card": self._link_customer_to_gift_card,
            "square.unlink_customer_from_gift_card": (
                self._unlink_customer_from_gift_card
            ),
            "square.list_gift_card_activities": self._list_gift_card_activities,
            "square.create_gift_card_activity": self._create_gift_card_activity,
            "square.create_loyalty_account": self._create_loyalty_account,
            "square.search_loyalty_accounts": self._search_loyalty_accounts,
            "square.get_loyalty_account": self._get_loyalty_account,
            "square.accumulate_loyalty_points": self._accumulate_loyalty_points,
            "square.adjust_loyalty_points": self._adjust_loyalty_points,
            "square.search_loyalty_events": self._search_loyalty_events,
            "square.get_loyalty_program": self._get_loyalty_program,
            "square.calculate_loyalty_points": self._calculate_loyalty_points,
            "square.list_loyalty_promotions": self._list_loyalty_promotions,
            "square.get_loyalty_promotion": self._get_loyalty_promotion,
            "square.create_loyalty_promotion": self._create_loyalty_promotion,
            "square.cancel_loyalty_promotion": self._cancel_loyalty_promotion,
            "square.create_loyalty_reward": self._create_loyalty_reward,
            "square.search_loyalty_rewards": self._search_loyalty_rewards,
            "square.get_loyalty_reward": self._get_loyalty_reward,
            "square.delete_loyalty_reward": self._delete_loyalty_reward,
            "square.redeem_loyalty_reward": self._redeem_loyalty_reward,
            "square.search_team_members": self._search_team_members,
            "square.get_team_member": self._get_team_member,
            "square.create_team_member": self._create_team_member,
            "square.update_team_member": self._update_team_member,
            "square.bulk_create_team_members": self._bulk_create_team_members,
            "square.bulk_update_team_members": self._bulk_update_team_members,
            "square.list_jobs": self._list_jobs,
            "square.get_job": self._get_job,
            "square.create_job": self._create_job,
            "square.update_job": self._update_job,
            "square.get_wage_setting": self._get_wage_setting,
            "square.update_wage_setting": self._update_wage_setting,
            "square.list_break_types": self._list_break_types,
            "square.get_break_type": self._get_break_type,
            "square.create_break_type": self._create_break_type,
            "square.update_break_type": self._update_break_type,
            "square.delete_break_type": self._delete_break_type,
            "square.list_team_member_wages": self._list_team_member_wages,
            "square.get_team_member_wage": self._get_team_member_wage,
            "square.list_workweek_configs": self._list_workweek_configs,
            "square.update_workweek_config": self._update_workweek_config,
            "square.search_timecards": self._search_timecards,
            "square.get_timecard": self._get_timecard,
            "square.create_timecard": self._create_timecard,
            "square.update_timecard": self._update_timecard,
            "square.delete_timecard": self._delete_timecard,
            "square.search_scheduled_shifts": self._search_scheduled_shifts,
            "square.get_scheduled_shift": self._get_scheduled_shift,
            "square.create_scheduled_shift": self._create_scheduled_shift,
            "square.update_scheduled_shift": self._update_scheduled_shift,
            "square.publish_scheduled_shift": self._publish_scheduled_shift,
            "square.bulk_publish_scheduled_shifts": (
                self._bulk_publish_scheduled_shifts
            ),
            "square.list_bookings": self._list_bookings,
            "square.get_booking": self._get_booking,
            "square.bulk_get_bookings": self._bulk_get_bookings,
            "square.search_booking_availability": self._search_booking_availability,
            "square.create_booking": self._create_booking,
            "square.update_booking": self._update_booking,
            "square.cancel_booking": self._cancel_booking,
            "square.get_business_booking_profile": (self._get_business_booking_profile),
            "square.list_location_booking_profiles": (
                self._list_location_booking_profiles
            ),
            "square.get_location_booking_profile": (self._get_location_booking_profile),
            "square.list_team_member_booking_profiles": (
                self._list_team_member_booking_profiles
            ),
            "square.bulk_get_team_member_booking_profiles": (
                self._bulk_get_team_member_booking_profiles
            ),
            "square.get_team_member_booking_profile": (
                self._get_team_member_booking_profile
            ),
            "square.search_vendors": self._search_vendors,
            "square.get_vendor": self._get_vendor,
            "square.bulk_get_vendors": self._bulk_get_vendors,
            "square.create_vendor": self._create_vendor,
            "square.update_vendor": self._update_vendor,
            "square.bulk_create_vendors": self._bulk_create_vendors,
            "square.bulk_update_vendors": self._bulk_update_vendors,
            "square.search_transfer_orders": self._search_transfer_orders,
            "square.get_transfer_order": self._get_transfer_order,
            "square.create_transfer_order": self._create_transfer_order,
            "square.update_transfer_order": self._update_transfer_order,
            "square.delete_transfer_order": self._delete_transfer_order,
            "square.start_transfer_order": self._start_transfer_order,
            "square.receive_transfer_order": self._receive_transfer_order,
            "square.cancel_transfer_order": self._cancel_transfer_order,
            "square.list_inventory_adjustment_reasons": (
                self._list_inventory_adjustment_reasons
            ),
            "square.get_inventory_adjustment_reason": (
                self._get_inventory_adjustment_reason
            ),
            "square.create_inventory_adjustment_reason": (
                self._create_inventory_adjustment_reason
            ),
            "square.update_inventory_adjustment_reason": (
                self._update_inventory_adjustment_reason
            ),
            "square.delete_inventory_adjustment_reason": (
                self._delete_inventory_adjustment_reason
            ),
            "square.restore_inventory_adjustment_reason": (
                self._restore_inventory_adjustment_reason
            ),
            "square.update_inventory_adjustment": self._update_inventory_adjustment,
            "square.search_events": self._search_events,
            "square.list_event_types": self._list_event_types,
            "square.enable_events": self._enable_events,
            "square.disable_events": self._disable_events,
            "square.list_sites": self._list_sites,
            "square.get_snippet": self._get_snippet,
            "square.upsert_snippet": self._upsert_snippet,
            "square.delete_snippet": self._delete_snippet,
            "square.list_channels": self._list_channels,
            "square.get_channel": self._get_channel,
            "square.bulk_get_channels": self._bulk_get_channels,
            "square.create_bank_account": self._create_bank_account,
            "square.disable_bank_account": self._disable_bank_account,
            "square.register_apple_pay_domain": self._register_apple_pay_domain,
        }
        handlers.update(self._custom_attribute_handlers())
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        minimum = _min_api_version(capability, params)
        if minimum and not params.get("api_version"):
            pinned = credentials.get("api_version") or DEFAULT_API_VERSION
            if pinned < minimum:
                params = {**params, "api_version": minimum}
        return handler(params, credentials)

    def _http(self, params: dict, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        env = (
            params.get("environment") or credentials.get("environment") or "production"
        ).lower()
        base = SANDBOX_BASE if env == "sandbox" else PRODUCTION_BASE
        http = self._http_factory(base)
        api_version = (
            params.get("api_version")
            or credentials.get("api_version")
            or DEFAULT_API_VERSION
        )
        headers = {
            "Authorization": f"Bearer {token}",
            "Square-Version": api_version,
            "Accept": "application/json",
        }
        return http, headers

    def _post_json(
        self, http: HTTPClient, headers: dict, path: str, body: dict
    ) -> dict:
        return http.post(
            path,
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()

    def _fetch(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        query: dict | None = None,
    ) -> dict:
        http, headers = self._http(params, credentials)
        resp = http.get_json(path, params=query or None, headers=headers)
        return {key: resp.get(key, resp)}

    def _list(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        query: dict | None = None,
    ) -> dict:
        http, headers = self._http(params, credentials)
        resp = http.get_json(path, params=query or None, headers=headers)
        return {key: resp.get(key, []), "cursor": resp.get("cursor")}

    def _send(
        self,
        method: str,
        params: dict,
        credentials: dict,
        path: str,
        body: dict | None,
        query: dict | None = None,
    ) -> dict:
        http, headers = self._http(params, credentials)
        kwargs: dict = {"headers": headers}
        if body is not None:
            kwargs["json"] = body
            kwargs["headers"] = {**headers, "Content-Type": "application/json"}
        if query:
            kwargs["params"] = query
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else {}

    # -- Locations ------------------------------------------------------------

    def _list_locations(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v2/locations", headers=headers)
        return {"locations": resp.get("locations", [])}

    def _get_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._fetch(
            params, credentials, f"/v2/locations/{location_id}", "location"
        )

    def _create_location(self, params: dict, credentials: dict) -> dict:
        location = _required_object(params, "location")
        resp = self._send(
            "POST", params, credentials, "/v2/locations", {"location": location}
        )
        return {"location": resp.get("location", resp)}

    def _update_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        location = _required_object(params, "location")
        resp = self._send(
            "PUT",
            params,
            credentials,
            f"/v2/locations/{location_id}",
            {"location": location},
        )
        return {"location": resp.get("location", resp)}

    # -- Merchants ------------------------------------------------------------

    def _list_merchants(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor",))
        return self._list(params, credentials, "/v2/merchants", "merchant", query)

    def _get_merchant(self, params: dict, credentials: dict) -> dict:
        merchant_id = _seg(params, "merchant_id")
        return self._fetch(
            params, credentials, f"/v2/merchants/{merchant_id}", "merchant"
        )

    # -- OAuth ----------------------------------------------------------------

    def _get_token_status(self, params: dict, credentials: dict) -> dict:
        resp = self._send("POST", params, credentials, "/oauth2/token/status", {})
        return {
            "scopes": resp.get("scopes", []),
            "expires_at": resp.get("expires_at"),
            "client_id": resp.get("client_id"),
            "merchant_id": resp.get("merchant_id"),
        }

    # -- Payments -------------------------------------------------------------

    def _list_payments(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {}
        for src in (
            "begin_time",
            "end_time",
            "location_id",
            "sort_order",
            "cursor",
            "sort_field",
            "last_4",
            "card_brand",
            "offline_begin_time",
            "offline_end_time",
            "updated_at_begin_time",
            "updated_at_end_time",
        ):
            if params.get(src):
                query[src] = params[src]
        if params.get("total") is not None:
            query["total"] = str(params["total"])
        if params.get("is_offline_payment") is not None:
            query["is_offline_payment"] = (
                "true" if params["is_offline_payment"] else "false"
            )
        if params.get("limit") is not None:
            query["limit"] = str(_clamp(params["limit"], 1, 100))
        resp = http.get_json("/v2/payments", params=query, headers=headers)
        return {
            "payments": resp.get("payments", []),
            "cursor": resp.get("cursor"),
        }

    def _get_payment(self, params: dict, credentials: dict) -> dict:
        payment_id = _seg(params, "payment_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v2/payments/{payment_id}", headers=headers)
        return {"payment": resp.get("payment", resp)}

    def _create_payment(self, params: dict, credentials: dict) -> dict:
        source_id = _required(params, "source_id")
        amount_money = _required(params, "amount_money")
        _validate_money(amount_money)
        for name in ("tip_money", "app_fee_money"):
            if params.get(name) is not None:
                _validate_money(params[name], name)
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "source_id": source_id,
            "amount_money": amount_money,
            **_pick(params, _PAYMENT_FIELDS),
        }
        resp = self._send("POST", params, credentials, "/v2/payments", body)
        return {"payment": resp.get("payment", resp)}

    def _update_payment(self, params: dict, credentials: dict) -> dict:
        payment_id = _seg(params, "payment_id")
        payment = _required_object(params, "payment")
        body = {"idempotency_key": _idempotency_key(params), "payment": payment}
        resp = self._send(
            "PUT", params, credentials, f"/v2/payments/{payment_id}", body
        )
        return {"payment": resp.get("payment", resp)}

    def _cancel_payment(self, params: dict, credentials: dict) -> dict:
        payment_id = _seg(params, "payment_id")
        resp = self._send(
            "POST", params, credentials, f"/v2/payments/{payment_id}/cancel", {}
        )
        return {"payment": resp.get("payment", resp)}

    def _complete_payment(self, params: dict, credentials: dict) -> dict:
        payment_id = _seg(params, "payment_id")
        body = _pick(params, ("version_token",))
        resp = self._send(
            "POST", params, credentials, f"/v2/payments/{payment_id}/complete", body
        )
        return {"payment": resp.get("payment", resp)}

    def _cancel_payment_by_idempotency_key(
        self, params: dict, credentials: dict
    ) -> dict:
        key = _required(params, "idempotency_key")
        resp = self._send(
            "POST",
            params,
            credentials,
            "/v2/payments/cancel",
            {"idempotency_key": key},
        )
        return {"canceled": True, "errors": resp.get("errors", [])}

    # -- Refunds (money mover; deny-by-default in low-trust grants) ----------

    def _list_refunds(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                "begin_time",
                "end_time",
                "sort_order",
                "cursor",
                "location_id",
                "status",
                "source_type",
                "sort_field",
                "updated_at_begin_time",
                "updated_at_end_time",
            ),
            limit_max=100,
        )
        return self._list(params, credentials, "/v2/refunds", "refunds", query)

    def _get_refund(self, params: dict, credentials: dict) -> dict:
        refund_id = _seg(params, "refund_id")
        return self._fetch(params, credentials, f"/v2/refunds/{refund_id}", "refund")

    def _refund_payment(self, params: dict, credentials: dict) -> dict:
        payment_id = _required(params, "payment_id")
        amount_money = _required(params, "amount_money")
        _validate_money(amount_money)
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "payment_id": payment_id,
            "amount_money": amount_money,
        }
        if params.get("reason"):
            body["reason"] = params["reason"]
        if params.get("app_fee_money"):
            _validate_money(params["app_fee_money"])
            body["app_fee_money"] = params["app_fee_money"]
        if params.get("team_member_id"):
            body["team_member_id"] = params["team_member_id"]
        body.update(
            _pick(
                params,
                (
                    "payment_version_token",
                    "location_id",
                    "customer_id",
                    "cash_details",
                    "external_details",
                ),
            )
        )
        http, headers = self._http(params, credentials)
        resp = self._post_json(http, headers, "/v2/refunds", body)
        return {"refund": resp.get("refund", resp)}

    # -- Cards on file --------------------------------------------------------

    def _list_cards(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            ("cursor", "customer_id", "include_disabled", "reference_id", "sort_order"),
        )
        return self._list(params, credentials, "/v2/cards", "cards", query)

    def _get_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        return self._fetch(params, credentials, f"/v2/cards/{card_id}", "card")

    def _create_card(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "source_id": _required(params, "source_id"),
            "card": _required_object(params, "card"),
            **_pick(params, ("verification_token",)),
        }
        resp = self._send("POST", params, credentials, "/v2/cards", body)
        return {"card": resp.get("card", resp)}

    def _disable_card(self, params: dict, credentials: dict) -> dict:
        card_id = _seg(params, "card_id")
        resp = self._send(
            "POST", params, credentials, f"/v2/cards/{card_id}/disable", {}
        )
        return {"card": resp.get("card", resp)}

    # -- Payouts / bank accounts ----------------------------------------------

    def _list_payouts(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            ("location_id", "status", "begin_time", "end_time", "sort_order", "cursor"),
            limit_max=100,
        )
        return self._list(params, credentials, "/v2/payouts", "payouts", query)

    def _get_payout(self, params: dict, credentials: dict) -> dict:
        payout_id = _seg(params, "payout_id")
        return self._fetch(params, credentials, f"/v2/payouts/{payout_id}", "payout")

    def _list_payout_entries(self, params: dict, credentials: dict) -> dict:
        payout_id = _seg(params, "payout_id")
        query = _query(params, ("sort_order", "cursor"), limit_max=100)
        return self._list(
            params,
            credentials,
            f"/v2/payouts/{payout_id}/payout-entries",
            "payout_entries",
            query,
        )

    def _list_bank_accounts(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor", "location_id", "customer_id"), limit_max=1000)
        return self._list(
            params, credentials, "/v2/bank-accounts", "bank_accounts", query
        )

    def _get_bank_account(self, params: dict, credentials: dict) -> dict:
        bank_account_id = _seg(params, "bank_account_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/bank-accounts/{bank_account_id}",
            "bank_account",
        )

    def _get_bank_account_by_v1_id(self, params: dict, credentials: dict) -> dict:
        v1_id = _seg(params, "v1_bank_account_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/bank-accounts/by-v1-id/{v1_id}",
            "bank_account",
        )

    # -- Disputes -------------------------------------------------------------

    def _list_disputes(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor", "states", "location_id"))
        return self._list(params, credentials, "/v2/disputes", "disputes", query)

    def _get_dispute(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        return self._fetch(params, credentials, f"/v2/disputes/{dispute_id}", "dispute")

    def _accept_dispute(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        resp = self._send(
            "POST", params, credentials, f"/v2/disputes/{dispute_id}/accept", {}
        )
        return {"dispute": resp.get("dispute", resp)}

    def _list_dispute_evidence(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        query = _query(params, ("cursor",))
        return self._list(
            params,
            credentials,
            f"/v2/disputes/{dispute_id}/evidence",
            "evidence",
            query,
        )

    def _get_dispute_evidence(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        evidence_id = _seg(params, "evidence_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/disputes/{dispute_id}/evidence/{evidence_id}",
            "evidence",
        )

    def _create_dispute_evidence_text(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "evidence_text": _required(params, "evidence_text"),
            **_pick(params, ("evidence_type",)),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/disputes/{dispute_id}/evidence-text",
            body,
        )
        return {"evidence": resp.get("evidence", resp)}

    def _delete_dispute_evidence(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        evidence_id = _seg(params, "evidence_id")
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/disputes/{dispute_id}/evidence/{evidence_id}",
            None,
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _submit_dispute_evidence(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/disputes/{dispute_id}/submit-evidence",
            {},
        )
        return {"dispute": resp.get("dispute", resp)}

    # -- Cash drawers ---------------------------------------------------------

    def _list_cash_drawer_shifts(self, params: dict, credentials: dict) -> dict:
        _required(params, "location_id")
        query = _query(
            params,
            ("location_id", "sort_order", "begin_time", "end_time", "cursor"),
            limit_max=1000,
        )
        return self._list(
            params,
            credentials,
            "/v2/cash-drawers/shifts",
            "cash_drawer_shifts",
            query,
        )

    def _get_cash_drawer_shift(self, params: dict, credentials: dict) -> dict:
        shift_id = _seg(params, "shift_id")
        query = {"location_id": str(_required(params, "location_id"))}
        return self._fetch(
            params,
            credentials,
            f"/v2/cash-drawers/shifts/{shift_id}",
            "cash_drawer_shift",
            query,
        )

    def _list_cash_drawer_shift_events(self, params: dict, credentials: dict) -> dict:
        shift_id = _seg(params, "shift_id")
        _required(params, "location_id")
        query = _query(params, ("location_id", "cursor"), limit_max=1000)
        return self._list(
            params,
            credentials,
            f"/v2/cash-drawers/shifts/{shift_id}/events",
            "cash_drawer_shift_events",
            query,
        )

    # -- Orders ---------------------------------------------------------------

    def _list_orders(self, params: dict, credentials: dict) -> dict:
        location_ids = params.get("location_ids")
        if not location_ids:
            single = params.get("location_id")
            if not single:
                raise ExecutionError(
                    BAD_REQUEST, "list_orders requires location_ids or location_id"
                )
            location_ids = [single]
        if not isinstance(location_ids, list):
            raise ExecutionError(BAD_REQUEST, "location_ids must be an array")
        body: dict = {"location_ids": location_ids}
        if params.get("cursor"):
            body["cursor"] = params["cursor"]
        if params.get("limit") is not None:
            body["limit"] = _clamp(params["limit"], 1, 500)
        if params.get("query"):
            body["query"] = params["query"]
        if params.get("return_entries"):
            body["return_entries"] = bool(params["return_entries"])
        http, headers = self._http(params, credentials)
        resp = self._post_json(http, headers, "/v2/orders/search", body)
        return {
            "orders": resp.get("orders", []),
            "order_entries": resp.get("order_entries", []),
            "cursor": resp.get("cursor"),
        }

    def _get_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v2/orders/{order_id}", headers=headers)
        return {"order": resp.get("order", resp)}

    def _create_order(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "order": _required_object(params, "order"),
        }
        resp = self._send("POST", params, credentials, "/v2/orders", body)
        return {"order": resp.get("order", resp)}

    def _batch_get_orders(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "order_ids": _required_list(params, "order_ids"),
            **_pick(params, ("location_id",)),
        }
        resp = self._send(
            "POST", params, credentials, "/v2/orders/batch-retrieve", body
        )
        return {"orders": resp.get("orders", [])}

    def _calculate_order(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "order": _required_object(params, "order"),
            **_pick(params, ("proposed_rewards",)),
        }
        resp = self._send("POST", params, credentials, "/v2/orders/calculate", body)
        return {"order": resp.get("order", resp)}

    def _clone_order(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "order_id": _required(params, "order_id"),
            **_pick(params, ("version",)),
        }
        resp = self._send("POST", params, credentials, "/v2/orders/clone", body)
        return {"order": resp.get("order", resp)}

    def _update_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "order": _required_object(params, "order"),
            **_pick(params, ("fields_to_clear",)),
        }
        resp = self._send("PUT", params, credentials, f"/v2/orders/{order_id}", body)
        return {"order": resp.get("order", resp)}

    def _pay_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            **_pick(params, ("order_version", "payment_ids")),
        }
        resp = self._send(
            "POST", params, credentials, f"/v2/orders/{order_id}/pay", body
        )
        return {"order": resp.get("order", resp)}

    # -- Checkout -------------------------------------------------------------

    def _list_payment_links(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor",), limit_max=1000)
        return self._list(
            params,
            credentials,
            "/v2/online-checkout/payment-links",
            "payment_links",
            query,
        )

    def _get_payment_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/online-checkout/payment-links/{link_id}",
            "payment_link",
        )

    def _create_payment_link(self, params: dict, credentials: dict) -> dict:
        if not params.get("order") and not params.get("quick_pay"):
            raise ExecutionError(
                BAD_REQUEST, "create_payment_link requires order or quick_pay"
            )
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            **_pick(
                params,
                (
                    "description",
                    "quick_pay",
                    "order",
                    "checkout_options",
                    "pre_populated_data",
                    "payment_note",
                ),
            ),
        }
        resp = self._send(
            "POST", params, credentials, "/v2/online-checkout/payment-links", body
        )
        return {
            "payment_link": resp.get("payment_link", resp),
            "related_resources": resp.get("related_resources", {}),
        }

    def _update_payment_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        body = {"payment_link": _required_object(params, "payment_link")}
        resp = self._send(
            "PUT",
            params,
            credentials,
            f"/v2/online-checkout/payment-links/{link_id}",
            body,
        )
        return {"payment_link": resp.get("payment_link", resp)}

    def _delete_payment_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/online-checkout/payment-links/{link_id}",
            None,
        )
        return {
            "id": resp.get("id"),
            "cancelled_order_id": resp.get("cancelled_order_id"),
        }

    def _get_location_checkout_settings(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/online-checkout/location-settings/{location_id}",
            "location_settings",
        )

    def _update_location_checkout_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        location_id = _seg(params, "location_id")
        body = {"location_settings": _required_object(params, "location_settings")}
        resp = self._send(
            "PUT",
            params,
            credentials,
            f"/v2/online-checkout/location-settings/{location_id}",
            body,
        )
        return {"location_settings": resp.get("location_settings", resp)}

    def _get_merchant_checkout_settings(self, params: dict, credentials: dict) -> dict:
        return self._fetch(
            params,
            credentials,
            "/v2/online-checkout/merchant-settings",
            "merchant_settings",
        )

    def _update_merchant_checkout_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {"merchant_settings": _required_object(params, "merchant_settings")}
        resp = self._send(
            "PUT", params, credentials, "/v2/online-checkout/merchant-settings", body
        )
        return {"merchant_settings": resp.get("merchant_settings", resp)}

    # -- Customers ------------------------------------------------------------

    def _list_customers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {}
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        if params.get("limit") is not None:
            query["limit"] = str(_clamp(params["limit"], 1, 100))
        if params.get("sort_field"):
            query["sort_field"] = params["sort_field"]
        if params.get("sort_order"):
            query["sort_order"] = params["sort_order"]
        if params.get("count"):
            query["count"] = "true"
        resp = http.get_json("/v2/customers", params=query, headers=headers)
        result = {
            "customers": resp.get("customers", []),
            "cursor": resp.get("cursor"),
        }
        if "count" in resp:
            result["count"] = resp["count"]
        return result

    def _create_customer(self, params: dict, credentials: dict) -> dict:
        body: dict = {"idempotency_key": _idempotency_key(params)}
        for src in _CUSTOMER_FIELDS:
            if src in params:
                body[src] = params[src]
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST, "create_customer requires at least one profile field"
            )
        http, headers = self._http(params, credentials)
        resp = self._post_json(http, headers, "/v2/customers", body)
        return {"customer": resp.get("customer", resp)}

    def _get_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._fetch(
            params, credentials, f"/v2/customers/{customer_id}", "customer"
        )

    def _search_customers(self, params: dict, credentials: dict) -> dict:
        body: dict = _pick(params, ("query", "cursor", "count"))
        if params.get("limit") is not None:
            body["limit"] = _clamp(params["limit"], 1, 100)
        resp = self._send("POST", params, credentials, "/v2/customers/search", body)
        return {
            "customers": resp.get("customers", []),
            "cursor": resp.get("cursor"),
            "count": resp.get("count"),
        }

    def _update_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        body = _pick(params, (*_CUSTOMER_FIELDS, "version"))
        if not set(body) - {"version"}:
            raise ExecutionError(
                BAD_REQUEST, "update_customer requires at least one profile field"
            )
        resp = self._send(
            "PUT", params, credentials, f"/v2/customers/{customer_id}", body
        )
        return {"customer": resp.get("customer", resp)}

    def _delete_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/customers/{customer_id}",
            None,
            _query(params, ("version",)),
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _bulk_customers(
        self, params: dict, credentials: dict, action: str, body: dict
    ) -> dict:
        resp = self._send("POST", params, credentials, f"/v2/customers/{action}", body)
        return {"responses": resp.get("responses", {})}

    def _bulk_create_customers(self, params: dict, credentials: dict) -> dict:
        customers = _required_object(params, "customers")
        if not customers:
            raise ExecutionError(BAD_REQUEST, "customers must not be empty")
        return self._bulk_customers(
            params, credentials, "bulk-create", {"customers": customers}
        )

    def _bulk_update_customers(self, params: dict, credentials: dict) -> dict:
        customers = _required_object(params, "customers")
        if not customers:
            raise ExecutionError(BAD_REQUEST, "customers must not be empty")
        return self._bulk_customers(
            params, credentials, "bulk-update", {"customers": customers}
        )

    def _bulk_delete_customers(self, params: dict, credentials: dict) -> dict:
        body = {"customer_ids": _required_list(params, "customer_ids")}
        return self._bulk_customers(params, credentials, "bulk-delete", body)

    def _bulk_get_customers(self, params: dict, credentials: dict) -> dict:
        body = {"customer_ids": _required_list(params, "customer_ids")}
        return self._bulk_customers(params, credentials, "bulk-retrieve", body)

    def _list_customer_groups(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor",), limit_max=50)
        return self._list(params, credentials, "/v2/customers/groups", "groups", query)

    def _get_customer_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._fetch(
            params, credentials, f"/v2/customers/groups/{group_id}", "group"
        )

    def _create_customer_group(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "group": {"name": _required(params, "name")},
        }
        resp = self._send("POST", params, credentials, "/v2/customers/groups", body)
        return {"group": resp.get("group", resp)}

    def _update_customer_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        body = {"group": {"name": _required(params, "name")}}
        resp = self._send(
            "PUT", params, credentials, f"/v2/customers/groups/{group_id}", body
        )
        return {"group": resp.get("group", resp)}

    def _delete_customer_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        resp = self._send(
            "DELETE", params, credentials, f"/v2/customers/groups/{group_id}", None
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _add_customer_to_group(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        group_id = _seg(params, "group_id")
        resp = self._send(
            "PUT",
            params,
            credentials,
            f"/v2/customers/{customer_id}/groups/{group_id}",
            None,
        )
        return {"added": True, "errors": resp.get("errors", [])}

    def _remove_customer_from_group(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        group_id = _seg(params, "group_id")
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/customers/{customer_id}/groups/{group_id}",
            None,
        )
        return {"removed": True, "errors": resp.get("errors", [])}

    def _list_customer_segments(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor",), limit_max=50)
        return self._list(
            params, credentials, "/v2/customers/segments", "segments", query
        )

    def _get_customer_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(params, "segment_id")
        return self._fetch(
            params, credentials, f"/v2/customers/segments/{segment_id}", "segment"
        )

    # -- Catalog --------------------------------------------------------------

    def _search_catalog_items(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        for src in (
            "text_filter",
            "category_ids",
            "stock_levels",
            "enabled_location_ids",
            "cursor",
            "product_types",
            "custom_attribute_filters",
            "archived_state",
            "sort_order",
            "include_options",
        ):
            if src in params:
                body[src] = params[src]
        if params.get("limit") is not None:
            body["limit"] = _clamp(params["limit"], 1, 100)
        http, headers = self._http(params, credentials)
        resp = self._post_json(http, headers, "/v2/catalog/search-catalog-items", body)
        return {
            "items": resp.get("items", []),
            "cursor": resp.get("cursor"),
            "matched_variation_ids": resp.get("matched_variation_ids", []),
            "included_resources": resp.get("included_resources", {}),
        }

    def _list_catalog(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor", "types", "catalog_version"))
        return self._list(params, credentials, "/v2/catalog/list", "objects", query)

    def _get_catalog_object(self, params: dict, credentials: dict) -> dict:
        object_id = _seg(params, "object_id")
        query = _query(
            params,
            (
                "include_related_objects",
                "catalog_version",
                "include_category_path_to_root",
            ),
        )
        http, headers = self._http(params, credentials)
        resp = http.get_json(
            f"/v2/catalog/object/{object_id}", params=query or None, headers=headers
        )
        return {
            "object": resp.get("object", resp),
            "related_objects": resp.get("related_objects", []),
        }

    def _batch_get_catalog_objects(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "object_ids": _required_list(params, "object_ids"),
            **_pick(
                params,
                (
                    "include_related_objects",
                    "catalog_version",
                    "include_deleted_objects",
                    "include_category_path_to_root",
                    "include_options",
                ),
            ),
        }
        resp = self._send(
            "POST", params, credentials, "/v2/catalog/batch-retrieve", body
        )
        return {
            "objects": resp.get("objects", []),
            "related_objects": resp.get("related_objects", []),
            "included_resources": resp.get("included_resources", {}),
        }

    def _search_catalog_objects(self, params: dict, credentials: dict) -> dict:
        body: dict = _pick(
            params,
            (
                "cursor",
                "object_types",
                "include_deleted_objects",
                "include_related_objects",
                "begin_time",
                "query",
                "include_category_path_to_root",
                "include_options",
            ),
        )
        if params.get("limit") is not None:
            body["limit"] = _clamp(params["limit"], 1, 1000)
        resp = self._send("POST", params, credentials, "/v2/catalog/search", body)
        return {
            "objects": resp.get("objects", []),
            "related_objects": resp.get("related_objects", []),
            "cursor": resp.get("cursor"),
            "latest_time": resp.get("latest_time"),
            "included_resources": resp.get("included_resources", {}),
        }

    def _get_catalog_info(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v2/catalog/info", headers=headers)
        return {
            "limits": resp.get("limits", {}),
            "standard_unit_description_group": resp.get(
                "standard_unit_description_group"
            ),
        }

    def _upsert_catalog_object(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "object": _required_object(params, "object"),
        }
        resp = self._send("POST", params, credentials, "/v2/catalog/object", body)
        return {
            "catalog_object": resp.get("catalog_object", resp),
            "id_mappings": resp.get("id_mappings", []),
        }

    def _batch_upsert_catalog_objects(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "batches": _required_list(params, "batches"),
        }
        resp = self._send("POST", params, credentials, "/v2/catalog/batch-upsert", body)
        return {
            "objects": resp.get("objects", []),
            "id_mappings": resp.get("id_mappings", []),
        }

    def _delete_catalog_object(self, params: dict, credentials: dict) -> dict:
        object_id = _seg(params, "object_id")
        resp = self._send(
            "DELETE", params, credentials, f"/v2/catalog/object/{object_id}", None
        )
        return {
            "deleted_object_ids": resp.get("deleted_object_ids", []),
            "deleted_at": resp.get("deleted_at"),
        }

    def _batch_delete_catalog_objects(self, params: dict, credentials: dict) -> dict:
        body = {"object_ids": _required_list(params, "object_ids")}
        resp = self._send("POST", params, credentials, "/v2/catalog/batch-delete", body)
        return {
            "deleted_object_ids": resp.get("deleted_object_ids", []),
            "deleted_at": resp.get("deleted_at"),
        }

    def _update_item_taxes(self, params: dict, credentials: dict) -> dict:
        body = {
            "item_ids": _required_list(params, "item_ids"),
            **_pick(params, ("taxes_to_enable", "taxes_to_disable")),
        }
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST, "update_item_taxes requires taxes_to_enable or disable"
            )
        resp = self._send(
            "POST", params, credentials, "/v2/catalog/update-item-taxes", body
        )
        return {"updated_at": resp.get("updated_at")}

    def _update_item_modifier_lists(self, params: dict, credentials: dict) -> dict:
        body = {
            "item_ids": _required_list(params, "item_ids"),
            **_pick(params, ("modifier_lists_to_enable", "modifier_lists_to_disable")),
        }
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST,
                "update_item_modifier_lists requires modifier lists to enable or disable",
            )
        resp = self._send(
            "POST",
            params,
            credentials,
            "/v2/catalog/update-item-modifier-lists",
            body,
        )
        return {"updated_at": resp.get("updated_at")}

    # -- Inventory ------------------------------------------------------------

    def _batch_retrieve_inventory_counts(self, params: dict, credentials: dict) -> dict:
        body: dict = _pick(
            params,
            ("catalog_object_ids", "location_ids", "updated_after", "cursor", "states"),
        )
        if params.get("limit") is not None:
            body["limit"] = _clamp(params["limit"], 1, 1000)
        resp = self._send(
            "POST", params, credentials, "/v2/inventory/counts/batch-retrieve", body
        )
        return {"counts": resp.get("counts", []), "cursor": resp.get("cursor")}

    def _get_inventory_count(self, params: dict, credentials: dict) -> dict:
        object_id = _seg(params, "catalog_object_id")
        query = _query(params, ("location_ids", "cursor"))
        return self._list(
            params, credentials, f"/v2/inventory/{object_id}", "counts", query
        )

    def _batch_retrieve_inventory_changes(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict = _pick(
            params,
            (
                "catalog_object_ids",
                "location_ids",
                "types",
                "states",
                "updated_after",
                "updated_before",
                "cursor",
                "reason_ids",
            ),
        )
        if params.get("limit") is not None:
            body["limit"] = _clamp(params["limit"], 1, 1000)
        resp = self._send(
            "POST", params, credentials, "/v2/inventory/changes/batch-retrieve", body
        )
        return {"changes": resp.get("changes", []), "cursor": resp.get("cursor")}

    def _batch_change_inventory(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "changes": _required_list(params, "changes"),
            **_pick(params, ("ignore_unchanged_counts",)),
        }
        resp = self._send(
            "POST", params, credentials, "/v2/inventory/changes/batch-create", body
        )
        return {"counts": resp.get("counts", []), "changes": resp.get("changes", [])}

    def _get_inventory_adjustment(self, params: dict, credentials: dict) -> dict:
        adjustment_id = _seg(params, "adjustment_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/inventory/adjustments/{adjustment_id}",
            "adjustment",
        )

    def _get_inventory_physical_count(self, params: dict, credentials: dict) -> dict:
        count_id = _seg(params, "physical_count_id")
        return self._fetch(
            params, credentials, f"/v2/inventory/physical-counts/{count_id}", "count"
        )

    # -- Invoices -------------------------------------------------------------

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        location_id = _required(params, "location_id")
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {"location_id": location_id}
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        if params.get("limit") is not None:
            query["limit"] = str(_clamp(params["limit"], 1, 200))
        resp = http.get_json("/v2/invoices", params=query, headers=headers)
        return {
            "invoices": resp.get("invoices", []),
            "cursor": resp.get("cursor"),
        }

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._fetch(params, credentials, f"/v2/invoices/{invoice_id}", "invoice")

    def _search_invoices(self, params: dict, credentials: dict) -> dict:
        query_filter: dict = {"location_ids": _required_list(params, "location_ids")}
        if params.get("customer_ids"):
            query_filter["customer_ids"] = params["customer_ids"]
        query: dict = {"filter": query_filter}
        if params.get("sort_order"):
            query["sort"] = {
                "field": "INVOICE_SORT_DATE",
                "order": params["sort_order"],
            }
        body: dict = {"query": query, **_pick(params, ("cursor",))}
        if params.get("limit") is not None:
            body["limit"] = _clamp(params["limit"], 1, 200)
        resp = self._send("POST", params, credentials, "/v2/invoices/search", body)
        return {"invoices": resp.get("invoices", []), "cursor": resp.get("cursor")}

    def _create_invoice(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "invoice": _required_object(params, "invoice"),
        }
        resp = self._send("POST", params, credentials, "/v2/invoices", body)
        return {"invoice": resp.get("invoice", resp)}

    def _update_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "invoice": _required_object(params, "invoice"),
            **_pick(params, ("fields_to_clear",)),
        }
        resp = self._send(
            "PUT", params, credentials, f"/v2/invoices/{invoice_id}", body
        )
        return {"invoice": resp.get("invoice", resp)}

    def _delete_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        query = _query(params, ("version",))
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/invoices/{invoice_id}",
            None,
            query,
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _cancel_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        body = {"version": _required(params, "version")}
        resp = self._send(
            "POST", params, credentials, f"/v2/invoices/{invoice_id}/cancel", body
        )
        return {"invoice": resp.get("invoice", resp)}

    def _publish_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            "version": _required(params, "version"),
        }
        resp = self._send(
            "POST", params, credentials, f"/v2/invoices/{invoice_id}/publish", body
        )
        return {"invoice": resp.get("invoice", resp)}

    def _delete_invoice_attachment(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        attachment_id = _seg(params, "attachment_id")
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/invoices/{invoice_id}/attachments/{attachment_id}",
            None,
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    # -- Subscriptions --------------------------------------------------------

    def _list_subscriptions(self, params: dict, credentials: dict) -> dict:
        body: dict = _pick(params, ("cursor", "include"))
        query = params.get("query")
        if query is None:
            query_filter = _pick(
                params, ("customer_ids", "location_ids", "source_names")
            )
            if query_filter:
                query = {"filter": query_filter}
        if query:
            body["query"] = query
        if params.get("limit") is not None:
            body["limit"] = _clamp(params["limit"], 1, 200)
        resp = self._send("POST", params, credentials, "/v2/subscriptions/search", body)
        return {
            "subscriptions": resp.get("subscriptions", []),
            "cursor": resp.get("cursor"),
        }

    def _get_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_id = _seg(params, "subscription_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/subscriptions/{subscription_id}",
            "subscription",
            _query(params, ("include",)),
        )

    def _create_subscription(self, params: dict, credentials: dict) -> dict:
        if params.get("price_override_money") is not None:
            _validate_money(params["price_override_money"], "price_override_money")
        body: dict = {
            "idempotency_key": _idempotency_key(params),
            "location_id": _required(params, "location_id"),
            "customer_id": _required(params, "customer_id"),
            **_pick(
                params,
                (
                    "plan_variation_id",
                    "start_date",
                    "canceled_date",
                    "tax_percentage",
                    "price_override_money",
                    "card_id",
                    "timezone",
                    "source",
                    "monthly_billing_anchor_date",
                    "phases",
                ),
            ),
        }
        resp = self._send("POST", params, credentials, "/v2/subscriptions", body)
        return {"subscription": resp.get("subscription", resp)}

    def _update_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_id = _seg(params, "subscription_id")
        body = {"subscription": _required_object(params, "subscription")}
        resp = self._send(
            "PUT", params, credentials, f"/v2/subscriptions/{subscription_id}", body
        )
        return {"subscription": resp.get("subscription", resp)}

    def _subscription_action(
        self, params: dict, credentials: dict, action: str, body: dict
    ) -> dict:
        subscription_id = _seg(params, "subscription_id")
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/subscriptions/{subscription_id}/{action}",
            body,
        )
        return {
            "subscription": resp.get("subscription", resp),
            "actions": resp.get("actions", []),
        }

    def _cancel_subscription(self, params: dict, credentials: dict) -> dict:
        return self._subscription_action(params, credentials, "cancel", {})

    def _pause_subscription(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            (
                "pause_effective_date",
                "pause_cycle_duration",
                "resume_effective_date",
                "resume_change_timing",
                "pause_reason",
            ),
        )
        return self._subscription_action(params, credentials, "pause", body)

    def _resume_subscription(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("resume_effective_date", "resume_change_timing"))
        return self._subscription_action(params, credentials, "resume", body)

    def _swap_subscription_plan(self, params: dict, credentials: dict) -> dict:
        body = {
            "new_plan_variation_id": _required(params, "new_plan_variation_id"),
            **_pick(params, ("phases",)),
        }
        return self._subscription_action(params, credentials, "swap-plan", body)

    def _change_subscription_billing_anchor(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {
            "monthly_billing_anchor_date": _required(
                params, "monthly_billing_anchor_date"
            ),
            **_pick(params, ("effective_date",)),
        }
        return self._subscription_action(params, credentials, "billing-anchor", body)

    def _delete_subscription_action(self, params: dict, credentials: dict) -> dict:
        subscription_id = _seg(params, "subscription_id")
        action_id = _seg(params, "action_id")
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/subscriptions/{subscription_id}/actions/{action_id}",
            None,
        )
        return {"subscription": resp.get("subscription", resp)}

    def _list_subscription_events(self, params: dict, credentials: dict) -> dict:
        subscription_id = _seg(params, "subscription_id")
        query = _query(params, ("cursor",), limit_max=200)
        return self._list(
            params,
            credentials,
            f"/v2/subscriptions/{subscription_id}/events",
            "subscription_events",
            query,
        )

    def _bulk_swap_subscription_plan(self, params: dict, credentials: dict) -> dict:
        body = {
            "new_plan_variation_id": _required(params, "new_plan_variation_id"),
            "old_plan_variation_id": _required(params, "old_plan_variation_id"),
            "location_id": _required(params, "location_id"),
        }
        resp = self._send(
            "POST", params, credentials, "/v2/subscriptions/bulk-swap-plan", body
        )
        return {"affected_subscriptions": resp.get("affected_subscriptions", 0)}

    # -- Terminal -------------------------------------------------------------

    def _terminal_search(
        self, params: dict, credentials: dict, kind: str, filters: tuple[str, ...]
    ) -> dict:
        body = _paged_body(params, 100)
        query = _terminal_query(params, filters)
        if query:
            body["query"] = query
        return self._send(
            "POST", params, credentials, f"/v2/terminals/{kind}/search", body
        )

    def _terminal_step(
        self, params: dict, credentials: dict, kind: str, id_param: str, step: str
    ) -> dict:
        object_id = _seg(params, id_param)
        return self._send(
            "POST",
            params,
            credentials,
            f"/v2/terminals/{kind}/{object_id}/{step}",
            {},
        )

    def _create_terminal_checkout(self, params: dict, credentials: dict) -> dict:
        checkout = _required_object(params, "checkout")
        _validate_money(checkout.get("amount_money"), "checkout.amount_money")
        body = {"idempotency_key": _idempotency_key(params), "checkout": checkout}
        resp = self._send("POST", params, credentials, "/v2/terminals/checkouts", body)
        return {"checkout": resp.get("checkout", resp)}

    def _search_terminal_checkouts(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_search(
            params, credentials, "checkouts", ("device_id", "status")
        )
        return {"checkouts": resp.get("checkouts", []), "cursor": resp.get("cursor")}

    def _get_terminal_checkout(self, params: dict, credentials: dict) -> dict:
        checkout_id = _seg(params, "checkout_id")
        return self._fetch(
            params, credentials, f"/v2/terminals/checkouts/{checkout_id}", "checkout"
        )

    def _cancel_terminal_checkout(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_step(
            params, credentials, "checkouts", "checkout_id", "cancel"
        )
        return {"checkout": resp.get("checkout", resp)}

    def _dismiss_terminal_checkout(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_step(
            params, credentials, "checkouts", "checkout_id", "dismiss"
        )
        return {"checkout": resp.get("checkout", resp)}

    def _create_terminal_refund(self, params: dict, credentials: dict) -> dict:
        refund = _required_object(params, "refund")
        _validate_money(refund.get("amount_money"), "refund.amount_money")
        body = {"idempotency_key": _idempotency_key(params), "refund": refund}
        resp = self._send("POST", params, credentials, "/v2/terminals/refunds", body)
        return {"refund": resp.get("refund", resp)}

    def _search_terminal_refunds(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_search(
            params, credentials, "refunds", ("device_id", "status")
        )
        return {"refunds": resp.get("refunds", []), "cursor": resp.get("cursor")}

    def _get_terminal_refund(self, params: dict, credentials: dict) -> dict:
        refund_id = _seg(params, "terminal_refund_id")
        return self._fetch(
            params, credentials, f"/v2/terminals/refunds/{refund_id}", "refund"
        )

    def _cancel_terminal_refund(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_step(
            params, credentials, "refunds", "terminal_refund_id", "cancel"
        )
        return {"refund": resp.get("refund", resp)}

    def _dismiss_terminal_refund(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_step(
            params, credentials, "refunds", "terminal_refund_id", "dismiss"
        )
        return {"refund": resp.get("refund", resp)}

    def _create_terminal_action(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "action": _required_object(params, "action"),
        }
        resp = self._send("POST", params, credentials, "/v2/terminals/actions", body)
        return {"action": resp.get("action", resp)}

    def _search_terminal_actions(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_search(
            params, credentials, "actions", ("device_id", "status", "type")
        )
        return {"actions": resp.get("action", []), "cursor": resp.get("cursor")}

    def _get_terminal_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        return self._fetch(
            params, credentials, f"/v2/terminals/actions/{action_id}", "action"
        )

    def _cancel_terminal_action(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_step(
            params, credentials, "actions", "action_id", "cancel"
        )
        return {"action": resp.get("action", resp)}

    def _dismiss_terminal_action(self, params: dict, credentials: dict) -> dict:
        resp = self._terminal_step(
            params, credentials, "actions", "action_id", "dismiss"
        )
        return {"action": resp.get("action", resp)}

    # -- Devices --------------------------------------------------------------

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor", "sort_order", "location_id"), limit_max=100)
        return self._list(params, credentials, "/v2/devices", "devices", query)

    def _get_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._fetch(params, credentials, f"/v2/devices/{device_id}", "device")

    def _list_device_codes(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor", "location_id", "product_type", "status"))
        return self._list(
            params, credentials, "/v2/devices/codes", "device_codes", query
        )

    def _get_device_code(self, params: dict, credentials: dict) -> dict:
        code_id = _seg(params, "device_code_id")
        return self._fetch(
            params, credentials, f"/v2/devices/codes/{code_id}", "device_code"
        )

    def _create_device_code(self, params: dict, credentials: dict) -> dict:
        device_code = {
            "product_type": "TERMINAL_API",
            **_pick(params, ("name", "location_id")),
        }
        body = {
            "idempotency_key": _idempotency_key(params),
            "device_code": device_code,
        }
        resp = self._send("POST", params, credentials, "/v2/devices/codes", body)
        return {"device_code": resp.get("device_code", resp)}

    # -- Gift cards -----------------------------------------------------------

    def _list_gift_cards(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params, ("type", "state", "cursor", "customer_id"), limit_max=200
        )
        return self._list(params, credentials, "/v2/gift-cards", "gift_cards", query)

    def _get_gift_card(self, params: dict, credentials: dict) -> dict:
        gift_card_id = _seg(params, "gift_card_id")
        return self._fetch(
            params, credentials, f"/v2/gift-cards/{gift_card_id}", "gift_card"
        )

    def _get_gift_card_from_gan(self, params: dict, credentials: dict) -> dict:
        body = {"gan": _required(params, "gan")}
        resp = self._send("POST", params, credentials, "/v2/gift-cards/from-gan", body)
        return {"gift_card": resp.get("gift_card", resp)}

    def _get_gift_card_from_nonce(self, params: dict, credentials: dict) -> dict:
        body = {"nonce": _required(params, "nonce")}
        resp = self._send(
            "POST", params, credentials, "/v2/gift-cards/from-nonce", body
        )
        return {"gift_card": resp.get("gift_card", resp)}

    def _create_gift_card(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "location_id": _required(params, "location_id"),
            "gift_card": _required_object(params, "gift_card"),
        }
        resp = self._send("POST", params, credentials, "/v2/gift-cards", body)
        return {"gift_card": resp.get("gift_card", resp)}

    def _gift_card_customer(self, params: dict, credentials: dict, action: str) -> dict:
        gift_card_id = _seg(params, "gift_card_id")
        body = {"customer_id": _required(params, "customer_id")}
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/gift-cards/{gift_card_id}/{action}",
            body,
        )
        return {"gift_card": resp.get("gift_card", resp)}

    def _link_customer_to_gift_card(self, params: dict, credentials: dict) -> dict:
        return self._gift_card_customer(params, credentials, "link-customer")

    def _unlink_customer_from_gift_card(self, params: dict, credentials: dict) -> dict:
        return self._gift_card_customer(params, credentials, "unlink-customer")

    def _list_gift_card_activities(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                "gift_card_id",
                "type",
                "location_id",
                "begin_time",
                "end_time",
                "cursor",
                "sort_order",
            ),
            limit_max=100,
        )
        return self._list(
            params,
            credentials,
            "/v2/gift-cards/activities",
            "gift_card_activities",
            query,
        )

    def _create_gift_card_activity(self, params: dict, credentials: dict) -> dict:
        activity = _required_object(params, "gift_card_activity")
        body = {
            "idempotency_key": _idempotency_key(params),
            "gift_card_activity": activity,
        }
        resp = self._send(
            "POST", params, credentials, "/v2/gift-cards/activities", body
        )
        return {"gift_card_activity": resp.get("gift_card_activity", resp)}

    # -- Loyalty --------------------------------------------------------------

    def _create_loyalty_account(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "loyalty_account": _required_object(params, "loyalty_account"),
        }
        resp = self._send("POST", params, credentials, "/v2/loyalty/accounts", body)
        return {"loyalty_account": resp.get("loyalty_account", resp)}

    def _search_loyalty_accounts(self, params: dict, credentials: dict) -> dict:
        body = _paged_body(params, 200)
        query = params.get("query")
        if query is None and params.get("customer_ids"):
            query = {"customer_ids": params["customer_ids"]}
        if query:
            body["query"] = query
        resp = self._send(
            "POST", params, credentials, "/v2/loyalty/accounts/search", body
        )
        return {
            "loyalty_accounts": resp.get("loyalty_accounts", []),
            "cursor": resp.get("cursor"),
        }

    def _get_loyalty_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/loyalty/accounts/{account_id}",
            "loyalty_account",
        )

    def _accumulate_loyalty_points(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            "location_id": _required(params, "location_id"),
            "accumulate_points": _required_object(params, "accumulate_points"),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/loyalty/accounts/{account_id}/accumulate",
            body,
        )
        return {"event": resp.get("event"), "events": resp.get("events", [])}

    def _adjust_loyalty_points(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            "adjust_points": _required_object(params, "adjust_points"),
            **_pick(params, ("allow_negative_balance",)),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/loyalty/accounts/{account_id}/adjust",
            body,
        )
        return {"event": resp.get("event", resp)}

    def _search_loyalty_events(self, params: dict, credentials: dict) -> dict:
        body = _paged_body(params, 30, ("cursor", "query"))
        resp = self._send(
            "POST", params, credentials, "/v2/loyalty/events/search", body
        )
        return {"events": resp.get("events", []), "cursor": resp.get("cursor")}

    def _get_loyalty_program(self, params: dict, credentials: dict) -> dict:
        program_id = _seg(params, "program_id")
        return self._fetch(
            params, credentials, f"/v2/loyalty/programs/{program_id}", "program"
        )

    def _calculate_loyalty_points(self, params: dict, credentials: dict) -> dict:
        program_id = _seg(params, "program_id")
        body = _pick(
            params, ("order_id", "transaction_amount_money", "loyalty_account_id")
        )
        if "order_id" not in body and "transaction_amount_money" not in body:
            raise ExecutionError(
                BAD_REQUEST,
                "calculate_loyalty_points requires order_id or transaction_amount_money",
            )
        if "transaction_amount_money" in body:
            _validate_money(
                body["transaction_amount_money"], "transaction_amount_money"
            )
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/loyalty/programs/{program_id}/calculate",
            body,
        )
        return {
            "points": resp.get("points", 0),
            "promotion_points": resp.get("promotion_points", 0),
        }

    def _list_loyalty_promotions(self, params: dict, credentials: dict) -> dict:
        program_id = _seg(params, "program_id")
        query = _query(params, ("status", "cursor"), limit_max=30)
        return self._list(
            params,
            credentials,
            f"/v2/loyalty/programs/{program_id}/promotions",
            "loyalty_promotions",
            query,
        )

    def _get_loyalty_promotion(self, params: dict, credentials: dict) -> dict:
        program_id = _seg(params, "program_id")
        promotion_id = _seg(params, "promotion_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/loyalty/programs/{program_id}/promotions/{promotion_id}",
            "loyalty_promotion",
        )

    def _create_loyalty_promotion(self, params: dict, credentials: dict) -> dict:
        program_id = _seg(params, "program_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            "loyalty_promotion": _required_object(params, "loyalty_promotion"),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/loyalty/programs/{program_id}/promotions",
            body,
        )
        return {"loyalty_promotion": resp.get("loyalty_promotion", resp)}

    def _cancel_loyalty_promotion(self, params: dict, credentials: dict) -> dict:
        program_id = _seg(params, "program_id")
        promotion_id = _seg(params, "promotion_id")
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/loyalty/programs/{program_id}/promotions/{promotion_id}/cancel",
            {},
        )
        return {"loyalty_promotion": resp.get("loyalty_promotion", resp)}

    def _create_loyalty_reward(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "reward": _required_object(params, "reward"),
        }
        resp = self._send("POST", params, credentials, "/v2/loyalty/rewards", body)
        return {"reward": resp.get("reward", resp)}

    def _search_loyalty_rewards(self, params: dict, credentials: dict) -> dict:
        body = _paged_body(params, 30)
        query = params.get("query")
        if query is None:
            query = _pick(params, ("loyalty_account_id", "status"))
        if query:
            body["query"] = query
        resp = self._send(
            "POST", params, credentials, "/v2/loyalty/rewards/search", body
        )
        return {"rewards": resp.get("rewards", []), "cursor": resp.get("cursor")}

    def _get_loyalty_reward(self, params: dict, credentials: dict) -> dict:
        reward_id = _seg(params, "reward_id")
        return self._fetch(
            params, credentials, f"/v2/loyalty/rewards/{reward_id}", "reward"
        )

    def _delete_loyalty_reward(self, params: dict, credentials: dict) -> dict:
        reward_id = _seg(params, "reward_id")
        resp = self._send(
            "DELETE", params, credentials, f"/v2/loyalty/rewards/{reward_id}", None
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _redeem_loyalty_reward(self, params: dict, credentials: dict) -> dict:
        reward_id = _seg(params, "reward_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            "location_id": _required(params, "location_id"),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/loyalty/rewards/{reward_id}/redeem",
            body,
        )
        return {"event": resp.get("event", resp)}

    # -- Team -----------------------------------------------------------------

    def _search_team_members(self, params: dict, credentials: dict) -> dict:
        body = _paged_body(params, 200)
        query = params.get("query")
        if query is None:
            query_filter = _pick(params, ("location_ids", "status", "is_owner"))
            if query_filter:
                query = {"filter": query_filter}
        if query:
            body["query"] = query
        resp = self._send("POST", params, credentials, "/v2/team-members/search", body)
        return {
            "team_members": resp.get("team_members", []),
            "cursor": resp.get("cursor"),
        }

    def _get_team_member(self, params: dict, credentials: dict) -> dict:
        team_member_id = _seg(params, "team_member_id")
        return self._fetch(
            params, credentials, f"/v2/team-members/{team_member_id}", "team_member"
        )

    def _create_team_member(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "team_member": _required_object(params, "team_member"),
        }
        resp = self._send("POST", params, credentials, "/v2/team-members", body)
        return {"team_member": resp.get("team_member", resp)}

    def _update_team_member(self, params: dict, credentials: dict) -> dict:
        team_member_id = _seg(params, "team_member_id")
        body = {"team_member": _required_object(params, "team_member")}
        resp = self._send(
            "PUT", params, credentials, f"/v2/team-members/{team_member_id}", body
        )
        return {"team_member": resp.get("team_member", resp)}

    def _bulk_create_team_members(self, params: dict, credentials: dict) -> dict:
        body = {"team_members": _required_object(params, "team_members")}
        resp = self._send(
            "POST", params, credentials, "/v2/team-members/bulk-create", body
        )
        return {"team_members": resp.get("team_members", {})}

    def _bulk_update_team_members(self, params: dict, credentials: dict) -> dict:
        body = {"team_members": _required_object(params, "team_members")}
        resp = self._send(
            "POST", params, credentials, "/v2/team-members/bulk-update", body
        )
        return {"team_members": resp.get("team_members", {})}

    def _list_jobs(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor",))
        return self._list(params, credentials, "/v2/team-members/jobs", "jobs", query)

    def _get_job(self, params: dict, credentials: dict) -> dict:
        job_id = _seg(params, "job_id")
        return self._fetch(
            params, credentials, f"/v2/team-members/jobs/{job_id}", "job"
        )

    def _create_job(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "job": _required_object(params, "job"),
        }
        resp = self._send("POST", params, credentials, "/v2/team-members/jobs", body)
        return {"job": resp.get("job", resp)}

    def _update_job(self, params: dict, credentials: dict) -> dict:
        job_id = _seg(params, "job_id")
        body = {"job": _required_object(params, "job")}
        resp = self._send(
            "PUT", params, credentials, f"/v2/team-members/jobs/{job_id}", body
        )
        return {"job": resp.get("job", resp)}

    def _get_wage_setting(self, params: dict, credentials: dict) -> dict:
        team_member_id = _seg(params, "team_member_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/team-members/{team_member_id}/wage-setting",
            "wage_setting",
        )

    def _update_wage_setting(self, params: dict, credentials: dict) -> dict:
        team_member_id = _seg(params, "team_member_id")
        body = {"wage_setting": _required_object(params, "wage_setting")}
        resp = self._send(
            "PUT",
            params,
            credentials,
            f"/v2/team-members/{team_member_id}/wage-setting",
            body,
        )
        return {"wage_setting": resp.get("wage_setting", resp)}

    # -- Labor ----------------------------------------------------------------

    def _list_break_types(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("location_id", "cursor"), limit_max=200)
        return self._list(
            params, credentials, "/v2/labor/break-types", "break_types", query
        )

    def _get_break_type(self, params: dict, credentials: dict) -> dict:
        break_type_id = _seg(params, "break_type_id")
        return self._fetch(
            params, credentials, f"/v2/labor/break-types/{break_type_id}", "break_type"
        )

    def _create_break_type(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "break_type": _required_object(params, "break_type"),
        }
        resp = self._send("POST", params, credentials, "/v2/labor/break-types", body)
        return {"break_type": resp.get("break_type", resp)}

    def _update_break_type(self, params: dict, credentials: dict) -> dict:
        break_type_id = _seg(params, "break_type_id")
        body = {"break_type": _required_object(params, "break_type")}
        resp = self._send(
            "PUT", params, credentials, f"/v2/labor/break-types/{break_type_id}", body
        )
        return {"break_type": resp.get("break_type", resp)}

    def _delete_break_type(self, params: dict, credentials: dict) -> dict:
        break_type_id = _seg(params, "break_type_id")
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/labor/break-types/{break_type_id}",
            None,
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _list_team_member_wages(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("team_member_id", "cursor"), limit_max=200)
        return self._list(
            params,
            credentials,
            "/v2/labor/team-member-wages",
            "team_member_wages",
            query,
        )

    def _get_team_member_wage(self, params: dict, credentials: dict) -> dict:
        wage_id = _seg(params, "wage_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/labor/team-member-wages/{wage_id}",
            "team_member_wage",
        )

    def _list_workweek_configs(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor",), limit_max=200)
        return self._list(
            params,
            credentials,
            "/v2/labor/workweek-configs",
            "workweek_configs",
            query,
        )

    def _update_workweek_config(self, params: dict, credentials: dict) -> dict:
        config_id = _seg(params, "workweek_config_id")
        body = {"workweek_config": _required_object(params, "workweek_config")}
        resp = self._send(
            "PUT",
            params,
            credentials,
            f"/v2/labor/workweek-configs/{config_id}",
            body,
        )
        return {"workweek_config": resp.get("workweek_config", resp)}

    def _search_timecards(self, params: dict, credentials: dict) -> dict:
        body = _paged_body(params, 200, ("cursor", "query"))
        resp = self._send(
            "POST", params, credentials, "/v2/labor/timecards/search", body
        )
        return {"timecards": resp.get("timecards", []), "cursor": resp.get("cursor")}

    def _get_timecard(self, params: dict, credentials: dict) -> dict:
        timecard_id = _seg(params, "timecard_id")
        return self._fetch(
            params, credentials, f"/v2/labor/timecards/{timecard_id}", "timecard"
        )

    def _create_timecard(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "timecard": _required_object(params, "timecard"),
        }
        resp = self._send("POST", params, credentials, "/v2/labor/timecards", body)
        return {"timecard": resp.get("timecard", resp)}

    def _update_timecard(self, params: dict, credentials: dict) -> dict:
        timecard_id = _seg(params, "timecard_id")
        body = {"timecard": _required_object(params, "timecard")}
        resp = self._send(
            "PUT", params, credentials, f"/v2/labor/timecards/{timecard_id}", body
        )
        return {"timecard": resp.get("timecard", resp)}

    def _delete_timecard(self, params: dict, credentials: dict) -> dict:
        timecard_id = _seg(params, "timecard_id")
        resp = self._send(
            "DELETE", params, credentials, f"/v2/labor/timecards/{timecard_id}", None
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _search_scheduled_shifts(self, params: dict, credentials: dict) -> dict:
        body = _paged_body(params, 50, ("cursor", "query"))
        resp = self._send(
            "POST", params, credentials, "/v2/labor/scheduled-shifts/search", body
        )
        return {
            "scheduled_shifts": resp.get("scheduled_shifts", []),
            "cursor": resp.get("cursor"),
        }

    def _get_scheduled_shift(self, params: dict, credentials: dict) -> dict:
        shift_id = _seg(params, "scheduled_shift_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/labor/scheduled-shifts/{shift_id}",
            "scheduled_shift",
        )

    def _create_scheduled_shift(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "scheduled_shift": _required_object(params, "scheduled_shift"),
        }
        resp = self._send(
            "POST", params, credentials, "/v2/labor/scheduled-shifts", body
        )
        return {"scheduled_shift": resp.get("scheduled_shift", resp)}

    def _update_scheduled_shift(self, params: dict, credentials: dict) -> dict:
        shift_id = _seg(params, "scheduled_shift_id")
        body = {"scheduled_shift": _required_object(params, "scheduled_shift")}
        resp = self._send(
            "PUT",
            params,
            credentials,
            f"/v2/labor/scheduled-shifts/{shift_id}",
            body,
        )
        return {"scheduled_shift": resp.get("scheduled_shift", resp)}

    def _publish_scheduled_shift(self, params: dict, credentials: dict) -> dict:
        shift_id = _seg(params, "scheduled_shift_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            **_pick(params, ("version", "scheduled_shift_notification_audience")),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/labor/scheduled-shifts/{shift_id}/publish",
            body,
        )
        return {"scheduled_shift": resp.get("scheduled_shift", resp)}

    def _bulk_publish_scheduled_shifts(self, params: dict, credentials: dict) -> dict:
        body = {
            "scheduled_shifts": _required_object(params, "scheduled_shifts"),
            **_pick(params, ("scheduled_shift_notification_audience",)),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            "/v2/labor/scheduled-shifts/bulk-publish",
            body,
        )
        return {"responses": resp.get("responses", {})}

    # -- Bookings -------------------------------------------------------------

    def _list_bookings(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                "cursor",
                "customer_id",
                "team_member_id",
                "location_id",
                "start_at_min",
                "start_at_max",
            ),
            limit_max=100,
        )
        return self._list(params, credentials, "/v2/bookings", "bookings", query)

    def _get_booking(self, params: dict, credentials: dict) -> dict:
        booking_id = _seg(params, "booking_id")
        return self._fetch(params, credentials, f"/v2/bookings/{booking_id}", "booking")

    def _bulk_get_bookings(self, params: dict, credentials: dict) -> dict:
        body = {"booking_ids": _required_list(params, "booking_ids")}
        resp = self._send(
            "POST", params, credentials, "/v2/bookings/bulk-retrieve", body
        )
        return {"bookings": resp.get("bookings", {})}

    def _search_booking_availability(self, params: dict, credentials: dict) -> dict:
        body = {"query": _required_object(params, "query")}
        resp = self._send(
            "POST", params, credentials, "/v2/bookings/availability/search", body
        )
        return {"availabilities": resp.get("availabilities", [])}

    def _create_booking(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "booking": _required_object(params, "booking"),
        }
        resp = self._send("POST", params, credentials, "/v2/bookings", body)
        return {"booking": resp.get("booking", resp)}

    def _update_booking(self, params: dict, credentials: dict) -> dict:
        booking_id = _seg(params, "booking_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            "booking": _required_object(params, "booking"),
        }
        resp = self._send(
            "PUT", params, credentials, f"/v2/bookings/{booking_id}", body
        )
        return {"booking": resp.get("booking", resp)}

    def _cancel_booking(self, params: dict, credentials: dict) -> dict:
        booking_id = _seg(params, "booking_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            **_pick(params, ("booking_version",)),
        }
        resp = self._send(
            "POST", params, credentials, f"/v2/bookings/{booking_id}/cancel", body
        )
        return {"booking": resp.get("booking", resp)}

    def _get_business_booking_profile(self, params: dict, credentials: dict) -> dict:
        return self._fetch(
            params,
            credentials,
            "/v2/bookings/business-booking-profile",
            "business_booking_profile",
        )

    def _list_location_booking_profiles(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("cursor",), limit_max=100)
        return self._list(
            params,
            credentials,
            "/v2/bookings/location-booking-profiles",
            "location_booking_profiles",
            query,
        )

    def _get_location_booking_profile(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/bookings/location-booking-profiles/{location_id}",
            "location_booking_profile",
        )

    def _list_team_member_booking_profiles(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _query(
            params, ("bookable_only", "cursor", "location_id"), limit_max=100
        )
        return self._list(
            params,
            credentials,
            "/v2/bookings/team-member-booking-profiles",
            "team_member_booking_profiles",
            query,
        )

    def _bulk_get_team_member_booking_profiles(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {"team_member_ids": _required_list(params, "team_member_ids")}
        resp = self._send(
            "POST",
            params,
            credentials,
            "/v2/bookings/team-member-booking-profiles/bulk-retrieve",
            body,
        )
        return {
            "team_member_booking_profiles": resp.get("team_member_booking_profiles", {})
        }

    def _get_team_member_booking_profile(self, params: dict, credentials: dict) -> dict:
        team_member_id = _seg(params, "team_member_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/bookings/team-member-booking-profiles/{team_member_id}",
            "team_member_booking_profile",
        )

    # -- Vendors --------------------------------------------------------------

    def _search_vendors(self, params: dict, credentials: dict) -> dict:
        body: dict = _pick(params, ("cursor",))
        query_filter = _pick(params, ("name", "status"))
        if query_filter:
            body["filter"] = query_filter
        sort = {}
        if params.get("sort_field"):
            sort["field"] = params["sort_field"]
        if params.get("sort_order"):
            sort["order"] = params["sort_order"]
        if sort:
            body["sort"] = sort
        resp = self._send("POST", params, credentials, "/v2/vendors/search", body)
        return {"vendors": resp.get("vendors", []), "cursor": resp.get("cursor")}

    def _get_vendor(self, params: dict, credentials: dict) -> dict:
        vendor_id = _seg(params, "vendor_id")
        return self._fetch(params, credentials, f"/v2/vendors/{vendor_id}", "vendor")

    def _bulk_get_vendors(self, params: dict, credentials: dict) -> dict:
        body = {"vendor_ids": _required_list(params, "vendor_ids")}
        resp = self._send(
            "POST", params, credentials, "/v2/vendors/bulk-retrieve", body
        )
        return {"responses": resp.get("responses", {})}

    def _create_vendor(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "vendor": _required_object(params, "vendor"),
        }
        resp = self._send("POST", params, credentials, "/v2/vendors/create", body)
        return {"vendor": resp.get("vendor", resp)}

    def _update_vendor(self, params: dict, credentials: dict) -> dict:
        vendor_id = _seg(params, "vendor_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            "vendor": _required_object(params, "vendor"),
        }
        resp = self._send("PUT", params, credentials, f"/v2/vendors/{vendor_id}", body)
        return {"vendor": resp.get("vendor", resp)}

    def _bulk_create_vendors(self, params: dict, credentials: dict) -> dict:
        body = {"vendors": _required_object(params, "vendors")}
        resp = self._send("POST", params, credentials, "/v2/vendors/bulk-create", body)
        return {"responses": resp.get("responses", {})}

    def _bulk_update_vendors(self, params: dict, credentials: dict) -> dict:
        body = {"vendors": _required_object(params, "vendors")}
        resp = self._send("PUT", params, credentials, "/v2/vendors/bulk-update", body)
        return {"responses": resp.get("responses", {})}

    # -- Transfer orders ------------------------------------------------------

    def _search_transfer_orders(self, params: dict, credentials: dict) -> dict:
        body = _paged_body(params, 100)
        query = params.get("query")
        if query is None:
            query_filter = _pick(
                params, ("source_location_ids", "destination_location_ids", "statuses")
            )
            if query_filter:
                query = {"filter": query_filter}
        if query:
            body["query"] = query
        resp = self._send(
            "POST", params, credentials, "/v2/transfer-orders/search", body
        )
        return {
            "transfer_orders": resp.get("transfer_orders", []),
            "cursor": resp.get("cursor"),
        }

    def _get_transfer_order(self, params: dict, credentials: dict) -> dict:
        transfer_order_id = _seg(params, "transfer_order_id")
        return self._fetch(
            params,
            credentials,
            f"/v2/transfer-orders/{transfer_order_id}",
            "transfer_order",
        )

    def _create_transfer_order(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "transfer_order": _required_object(params, "transfer_order"),
        }
        resp = self._send("POST", params, credentials, "/v2/transfer-orders", body)
        return {"transfer_order": resp.get("transfer_order", resp)}

    def _update_transfer_order(self, params: dict, credentials: dict) -> dict:
        transfer_order_id = _seg(params, "transfer_order_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            "transfer_order": _required_object(params, "transfer_order"),
            **_pick(params, ("version",)),
        }
        resp = self._send(
            "PUT",
            params,
            credentials,
            f"/v2/transfer-orders/{transfer_order_id}",
            body,
        )
        return {"transfer_order": resp.get("transfer_order", resp)}

    def _delete_transfer_order(self, params: dict, credentials: dict) -> dict:
        transfer_order_id = _seg(params, "transfer_order_id")
        resp = self._send(
            "DELETE",
            params,
            credentials,
            f"/v2/transfer-orders/{transfer_order_id}",
            None,
            _query(params, ("version",)),
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _transfer_order_step(
        self, params: dict, credentials: dict, step: str, extra: dict
    ) -> dict:
        transfer_order_id = _seg(params, "transfer_order_id")
        body = {
            "idempotency_key": _idempotency_key(params),
            **extra,
            **_pick(params, ("version",)),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/transfer-orders/{transfer_order_id}/{step}",
            body,
        )
        return {"transfer_order": resp.get("transfer_order", resp)}

    def _start_transfer_order(self, params: dict, credentials: dict) -> dict:
        return self._transfer_order_step(params, credentials, "start", {})

    def _receive_transfer_order(self, params: dict, credentials: dict) -> dict:
        receipt = {"receipt": _required_object(params, "receipt")}
        return self._transfer_order_step(params, credentials, "receive", receipt)

    def _cancel_transfer_order(self, params: dict, credentials: dict) -> dict:
        return self._transfer_order_step(params, credentials, "cancel", {})

    # -- Inventory adjustment reasons ----------------------------------------

    def _list_inventory_adjustment_reasons(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _query(params, ("include_deleted", "include_system_codes"))
        return self._fetch(
            params,
            credentials,
            "/v2/inventory/adjustment-reasons",
            "adjustment_reasons",
            query,
        )

    def _adjustment_reason_call(
        self, method: str, params: dict, credentials: dict, action: str, body: dict
    ) -> dict:
        resp = self._send(
            method,
            params,
            credentials,
            f"/v2/inventory/adjustment-reasons/{action}",
            {"reason_id": _adjustment_reason_id(params), **body},
        )
        return {"adjustment_reason": resp.get("adjustment_reason", resp)}

    def _get_inventory_adjustment_reason(self, params: dict, credentials: dict) -> dict:
        return self._adjustment_reason_call("POST", params, credentials, "retrieve", {})

    def _create_inventory_adjustment_reason(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "adjustment_reason": _required_object(params, "adjustment_reason"),
        }
        resp = self._send(
            "POST",
            params,
            credentials,
            "/v2/inventory/adjustment-reasons/create",
            body,
        )
        return {"adjustment_reason": resp.get("adjustment_reason", resp)}

    def _update_inventory_adjustment_reason(
        self, params: dict, credentials: dict
    ) -> dict:
        _required(params, "custom_reason_id")
        body = {"adjustment_reason": _required_object(params, "adjustment_reason")}
        return self._adjustment_reason_call("PUT", params, credentials, "update", body)

    def _delete_inventory_adjustment_reason(
        self, params: dict, credentials: dict
    ) -> dict:
        _required(params, "custom_reason_id")
        return self._adjustment_reason_call("POST", params, credentials, "delete", {})

    def _restore_inventory_adjustment_reason(
        self, params: dict, credentials: dict
    ) -> dict:
        _required(params, "custom_reason_id")
        return self._adjustment_reason_call("POST", params, credentials, "restore", {})

    def _update_inventory_adjustment(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "adjustment": _required_object(params, "adjustment"),
        }
        resp = self._send(
            "PUT", params, credentials, "/v2/inventory/adjustments/update", body
        )
        return {"adjustment": resp.get("adjustment", resp)}

    # -- Events ---------------------------------------------------------------

    def _search_events(self, params: dict, credentials: dict) -> dict:
        body = _paged_body(params, 100)
        query = params.get("query")
        if query is None:
            query_filter = _pick(
                params, ("event_types", "location_ids", "merchant_ids")
            )
            if _time_range(params):
                query_filter["created_at"] = _time_range(params)
            query = {}
            if query_filter:
                query["filter"] = query_filter
            if params.get("sort_order"):
                query["sort"] = {"field": "DEFAULT", "order": params["sort_order"]}
        if query:
            body["query"] = query
        resp = self._send("POST", params, credentials, "/v2/events", body)
        return {
            "events": resp.get("events", []),
            "metadata": resp.get("metadata", []),
            "cursor": resp.get("cursor"),
        }

    def _list_event_types(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("event_api_version"):
            query["api_version"] = str(params["event_api_version"])
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v2/events/types", params=query or None, headers=headers)
        return {
            "event_types": resp.get("event_types", []),
            "metadata": resp.get("metadata", []),
        }

    def _enable_events(self, params: dict, credentials: dict) -> dict:
        resp = self._send("PUT", params, credentials, "/v2/events/enable", None)
        return {"enabled": True, "errors": resp.get("errors", [])}

    def _disable_events(self, params: dict, credentials: dict) -> dict:
        resp = self._send("PUT", params, credentials, "/v2/events/disable", None)
        return {"disabled": True, "errors": resp.get("errors", [])}

    # -- Sites / snippets -----------------------------------------------------

    def _list_sites(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v2/sites", headers=headers)
        return {"sites": resp.get("sites", [])}

    def _get_snippet(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        return self._fetch(
            params, credentials, f"/v2/sites/{site_id}/snippet", "snippet"
        )

    def _upsert_snippet(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        body = {"snippet": {"content": _required(params, "content")}}
        resp = self._send(
            "POST", params, credentials, f"/v2/sites/{site_id}/snippet", body
        )
        return {"snippet": resp.get("snippet", resp)}

    def _delete_snippet(self, params: dict, credentials: dict) -> dict:
        site_id = _seg(params, "site_id")
        resp = self._send(
            "DELETE", params, credentials, f"/v2/sites/{site_id}/snippet", None
        )
        return {"deleted": True, "errors": resp.get("errors", [])}

    # -- Channels -------------------------------------------------------------

    def _list_channels(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            ("reference_type", "reference_id", "status", "cursor"),
            limit_max=100,
        )
        return self._list(params, credentials, "/v2/channels", "channels", query)

    def _get_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _seg(params, "channel_id")
        return self._fetch(params, credentials, f"/v2/channels/{channel_id}", "channel")

    def _bulk_get_channels(self, params: dict, credentials: dict) -> dict:
        body = {"channel_ids": _required_list(params, "channel_ids")}
        resp = self._send(
            "POST", params, credentials, "/v2/channels/bulk-retrieve", body
        )
        return {"responses": resp.get("responses", {})}

    # -- Bank account writes / Apple Pay ------------------------------------

    def _create_bank_account(self, params: dict, credentials: dict) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "source_id": _required(params, "source_id"),
            **_pick(params, ("customer_id",)),
        }
        resp = self._send("POST", params, credentials, "/v2/bank-accounts", body)
        return {"bank_account": resp.get("bank_account", resp)}

    def _disable_bank_account(self, params: dict, credentials: dict) -> dict:
        bank_account_id = _seg(params, "bank_account_id")
        resp = self._send(
            "POST",
            params,
            credentials,
            f"/v2/bank-accounts/{bank_account_id}/disable",
            {},
        )
        return {"bank_account": resp.get("bank_account", resp)}

    def _register_apple_pay_domain(self, params: dict, credentials: dict) -> dict:
        body = {"domain_name": _required(params, "domain_name")}
        resp = self._send("POST", params, credentials, "/v2/apple-pay/domains", body)
        return {"status": resp.get("status")}

    # -- Custom attributes ----------------------------------------------------

    def _custom_attribute_handlers(self) -> dict:
        handlers = {}
        for owner, spec in CUSTOM_ATTRIBUTE_OWNERS.items():
            actions = {
                f"list_{owner}_custom_attribute_definitions": self._list_ca_definitions,
                f"get_{owner}_custom_attribute_definition": self._get_ca_definition,
                f"create_{owner}_custom_attribute_definition": (
                    self._create_ca_definition
                ),
                f"update_{owner}_custom_attribute_definition": (
                    self._update_ca_definition
                ),
                f"delete_{owner}_custom_attribute_definition": (
                    self._delete_ca_definition
                ),
                f"list_{owner}_custom_attributes": self._list_custom_attributes,
                f"get_{owner}_custom_attribute": self._get_custom_attribute,
                f"upsert_{owner}_custom_attribute": self._upsert_custom_attribute,
                f"delete_{owner}_custom_attribute": self._delete_custom_attribute,
                f"bulk_upsert_{owner}_custom_attributes": (
                    self._bulk_upsert_custom_attributes
                ),
            }
            if spec["bulk_delete"]:
                actions[f"bulk_delete_{owner}_custom_attributes"] = (
                    self._bulk_delete_custom_attributes
                )
            for name, method in actions.items():
                handlers[f"square.{name}"] = partial(method, spec)
        return handlers

    def _ca_definitions_path(self, spec: dict, params: dict | None = None) -> str:
        path = f"{spec['base']}/custom-attribute-definitions"
        return f"{path}/{_seg(params, 'key')}" if params is not None else path

    def _ca_path(self, spec: dict, params: dict, with_key: bool = True) -> str:
        owner_id = _seg(params, spec["owner_id"])
        path = f"{spec['base']}/{owner_id}/custom-attributes"
        return f"{path}/{_seg(params, 'key')}" if with_key else path

    def _list_ca_definitions(self, spec: dict, params: dict, credentials: dict) -> dict:
        keys = (
            ("visibility_filter", "cursor")
            if spec["visibility_filter"]
            else ("cursor",)
        )
        query = _query(params, keys, limit_max=100)
        return self._list(
            params,
            credentials,
            self._ca_definitions_path(spec),
            "custom_attribute_definitions",
            query,
        )

    def _get_ca_definition(self, spec: dict, params: dict, credentials: dict) -> dict:
        return self._fetch(
            params,
            credentials,
            self._ca_definitions_path(spec, params),
            "custom_attribute_definition",
            _query(params, ("version",)),
        )

    def _create_ca_definition(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        body = {
            "idempotency_key": _idempotency_key(params),
            "custom_attribute_definition": _required_object(
                params, "custom_attribute_definition"
            ),
        }
        resp = self._send(
            "POST", params, credentials, self._ca_definitions_path(spec), body
        )
        return {
            "custom_attribute_definition": resp.get("custom_attribute_definition", resp)
        }

    def _update_ca_definition(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        path = self._ca_definitions_path(spec, params)
        body = {
            "idempotency_key": _idempotency_key(params),
            "custom_attribute_definition": _required_object(
                params, "custom_attribute_definition"
            ),
        }
        resp = self._send("PUT", params, credentials, path, body)
        return {
            "custom_attribute_definition": resp.get("custom_attribute_definition", resp)
        }

    def _delete_ca_definition(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        path = self._ca_definitions_path(spec, params)
        resp = self._send("DELETE", params, credentials, path, None)
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _list_custom_attributes(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        keys: tuple[str, ...] = ("cursor", "with_definitions")
        if spec["visibility_filter"]:
            keys = ("visibility_filter", *keys)
        query = _query(params, keys, limit_max=100)
        return self._list(
            params,
            credentials,
            self._ca_path(spec, params, with_key=False),
            "custom_attributes",
            query,
        )

    def _get_custom_attribute(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        return self._fetch(
            params,
            credentials,
            self._ca_path(spec, params),
            "custom_attribute",
            _query(params, ("with_definition", "version")),
        )

    def _upsert_custom_attribute(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        path = self._ca_path(spec, params)
        body = {
            "idempotency_key": _idempotency_key(params),
            "custom_attribute": _required_object(params, "custom_attribute"),
        }
        resp = self._send(spec["upsert_method"], params, credentials, path, body)
        return {"custom_attribute": resp.get("custom_attribute", resp)}

    def _delete_custom_attribute(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        path = self._ca_path(spec, params)
        resp = self._send("DELETE", params, credentials, path, None)
        return {"deleted": True, "errors": resp.get("errors", [])}

    def _bulk_custom_attributes(
        self, spec: dict, params: dict, credentials: dict, action: str
    ) -> dict:
        body = {"values": _required_object(params, "values")}
        resp = self._send(
            "POST",
            params,
            credentials,
            f"{spec['base']}/custom-attributes/{action}",
            body,
        )
        return {"values": resp.get("values", {})}

    def _bulk_upsert_custom_attributes(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        return self._bulk_custom_attributes(spec, params, credentials, "bulk-upsert")

    def _bulk_delete_custom_attributes(
        self, spec: dict, params: dict, credentials: dict
    ) -> dict:
        return self._bulk_custom_attributes(spec, params, credentials, "bulk-delete")


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str) -> str:
    value = _required(params, name)
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a string")
    text = str(value)
    if text in (".", "..") or any(c in text for c in "/?#\\"):
        raise ExecutionError(BAD_REQUEST, f"{name} contains invalid characters")
    return quote(text, safe="")


def _required_object(params: dict, name: str) -> dict:
    value = _required(params, name)
    if not isinstance(value, dict):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an object")
    return value


def _required_list(params: dict, name: str) -> list:
    value = _required(params, name)
    if not isinstance(value, list) or not value:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    return value


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _query(
    params: dict,
    keys: tuple[str, ...],
    limit_max: int | None = None,
) -> dict[str, str]:
    query: dict[str, str] = {}
    for key in keys:
        value = params.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, bool):
            query[key] = "true" if value else "false"
        elif isinstance(value, list):
            query[key] = ",".join(str(v) for v in value)
        else:
            query[key] = str(value)
    if limit_max is not None and params.get("limit") is not None:
        query["limit"] = str(_clamp(params["limit"], 1, limit_max))
    return query


def _paged_body(
    params: dict, limit_max: int, keys: tuple[str, ...] = ("cursor",)
) -> dict:
    body = _pick(params, keys)
    if params.get("limit") is not None:
        body["limit"] = _clamp(params["limit"], 1, limit_max)
    return body


def _time_range(params: dict) -> dict:
    window = {}
    if params.get("begin_time"):
        window["start_at"] = params["begin_time"]
    if params.get("end_time"):
        window["end_at"] = params["end_time"]
    return window


def _terminal_query(params: dict, filters: tuple[str, ...]) -> dict | None:
    if params.get("query") is not None:
        return params["query"]
    query_filter = _pick(params, filters)
    if _time_range(params):
        query_filter["created_at"] = _time_range(params)
    query: dict = {}
    if query_filter:
        query["filter"] = query_filter
    if params.get("sort_order"):
        query["sort"] = {"sort_order": params["sort_order"]}
    return query or None


def _adjustment_reason_id(params: dict) -> dict:
    if params.get("custom_reason_id"):
        return {"type": "CUSTOM", "custom_reason_id": params["custom_reason_id"]}
    if params.get("reason_type") and params["reason_type"] != "CUSTOM":
        return {"type": params["reason_type"]}
    raise ExecutionError(BAD_REQUEST, "custom_reason_id or reason_type is required")


def _min_api_version(capability: str, params: dict) -> str | None:
    minimum = MIN_API_VERSIONS.get(capability)
    names, version = PARAM_MIN_API_VERSIONS.get(capability, ((), None))
    if version and any(params.get(name) is not None for name in names):
        minimum = max(minimum or version, version)
    return minimum


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _idempotency_key(params: dict) -> str:
    key = params.get("idempotency_key")
    if key is None:
        return str(uuid.uuid4())
    if not isinstance(key, str) or not key:
        raise ExecutionError(BAD_REQUEST, "idempotency_key must be a non-empty string")
    if len(key) > IDEMPOTENCY_KEY_MAX:
        raise ExecutionError(
            BAD_REQUEST,
            f"idempotency_key exceeds {IDEMPOTENCY_KEY_MAX} chars",
        )
    return key


def _validate_money(money: Any, name: str = "amount_money") -> None:
    if not isinstance(money, dict):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an object")
    amount = money.get("amount")
    currency = money.get("currency")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise ExecutionError(
            BAD_REQUEST, f"{name}.amount must be a positive integer (cents)"
        )
    if not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha():
        raise ExecutionError(
            BAD_REQUEST, f"{name}.currency must be a 3-letter ISO 4217 code"
        )
