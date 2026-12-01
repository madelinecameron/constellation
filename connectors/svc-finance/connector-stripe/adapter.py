"""Stripe (REST API v1) provider adapter — pure business logic.

Capability map (see docs/stripe.md for every capability):
    Payments:       charges, PaymentIntents, SetupIntents, setup attempts,
                    payment methods, mandates, confirmation tokens,
                    payment method domains, refunds
    Customers:      customers, balance and cash balance transactions,
                    funding instructions, tax IDs, discounts
    Billing:        subscriptions, subscription items and schedules,
                    invoices and lines, invoice items and payments,
                    credit notes, quotes
    Catalog:        products and features, prices, coupons, promotion
                    codes, tax rates, tax codes, shipping rates
    Usage billing:  meters and meter events, credit grants and balances,
                    alerts, entitlements, test clocks, invoice templates
    Tax:            calculations, transactions, registrations, locations,
                    settings, tax IDs
    Checkout:       Checkout Sessions, payment links, customer portal and
                    its feedback options, payment method configurations
    Money movement: balance, balance settings, balance transactions,
                    payouts, transfers and reversals, application fees
                    and refunds, top-ups, Climate orders
    Connect:        own account, connected accounts, capabilities,
                    persons, external accounts, account and login links,
                    country specs
    In person:      Terminal locations, readers, reader actions, configs
    Identity:       verification sessions and reports
    Data:           Financial Connections accounts and transactions,
                    Reporting report runs, Sigma scheduled query runs
    Risk:           disputes, early fraud warnings, reviews, value lists
    Platform:       events, v2 events and event destinations, webhook
                    endpoints, files and file links, test helpers,
                    verify_webhook (no API call)
    Search:         charges, customers, invoices, PaymentIntents, prices,
                    products, subscriptions

Notes:
    - Stripe's API uses form-encoded POST bodies with bracket notation for
      nested fields. ``_form()`` flattens dicts into the right shape.
    - Auth: ``Authorization: Bearer <secret_key>``. Optionally pin a version
      with ``Stripe-Version`` header.
    - Idempotency: pass ``idempotency_key`` for safe retries on POSTs.
    - Webhook verification uses the shared ``webhooks.verify_stripe`` helper.
"""

import uuid
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)
from constellation_connector.webhooks import verify_stripe

API_BASE = "https://api.stripe.com"
IDEMPOTENCY_KEY_MAX = 255
V2_API_VERSION = "2026-09-30.endive"


class StripeAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "stripe.get_balance", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "stripe.list_charges": self._list_charges,
            "stripe.get_charge": self._get_charge,
            "stripe.create_payment_intent": self._create_payment_intent,
            "stripe.get_payment_intent": self._get_payment_intent,
            "stripe.list_payment_intents": self._list_payment_intents,
            "stripe.confirm_payment_intent": self._confirm_payment_intent,
            "stripe.cancel_payment_intent": self._cancel_payment_intent,
            "stripe.list_customers": self._list_customers,
            "stripe.get_customer": self._get_customer,
            "stripe.create_customer": self._create_customer,
            "stripe.update_customer": self._update_customer,
            "stripe.list_subscriptions": self._list_subscriptions,
            "stripe.get_subscription": self._get_subscription,
            "stripe.cancel_subscription": self._cancel_subscription,
            "stripe.list_invoices": self._list_invoices,
            "stripe.get_invoice": self._get_invoice,
            "stripe.create_invoice": self._create_invoice,
            "stripe.finalize_invoice": self._finalize_invoice,
            "stripe.list_invoice_items": self._list_invoice_items,
            "stripe.create_refund": self._create_refund,
            "stripe.list_refunds": self._list_refunds,
            "stripe.get_refund": self._get_refund,
            "stripe.list_disputes": self._list_disputes,
            "stripe.get_dispute": self._get_dispute,
            "stripe.submit_dispute_evidence": self._submit_dispute_evidence,
            "stripe.get_balance": self._get_balance,
            "stripe.list_balance_transactions": self._list_balance_transactions,
            "stripe.create_payout": self._create_payout,
            "stripe.list_payouts": self._list_payouts,
            "stripe.get_payout": self._get_payout,
            "stripe.create_transfer": self._create_transfer,
            "stripe.list_products": self._list_products,
            "stripe.get_product": self._get_product,
            "stripe.list_prices": self._list_prices,
            "stripe.get_price": self._get_price,
            "stripe.list_checkout_sessions": self._list_checkout_sessions,
            "stripe.create_checkout_session": self._create_checkout_session,
            "stripe.list_payment_methods": self._list_payment_methods,
            "stripe.get_payment_method": self._get_payment_method,
            "stripe.list_setup_intents": self._list_setup_intents,
            "stripe.create_setup_intent": self._create_setup_intent,
            "stripe.list_events": self._list_events,
            "stripe.get_event": self._get_event,
            "stripe.search_charges": self._search_charges,
            "stripe.search_payment_intents": self._search_payment_intents,
            "stripe.get_setup_intent": self._get_setup_intent,
            "stripe.list_setup_attempts": self._list_setup_attempts,
            "stripe.get_customer_payment_method": self._get_customer_payment_method,
            "stripe.get_mandate": self._get_mandate,
            "stripe.get_confirmation_token": self._get_confirmation_token,
            "stripe.list_payment_method_domains": self._list_payment_method_domains,
            "stripe.get_payment_method_domain": self._get_payment_method_domain,
            "stripe.update_charge": self._update_charge,
            "stripe.capture_charge": self._capture_charge,
            "stripe.update_payment_intent": self._update_payment_intent,
            "stripe.capture_payment_intent": self._capture_payment_intent,
            "stripe.increment_payment_intent_authorization": self._increment_payment_intent_authorization,
            "stripe.apply_payment_intent_customer_balance": self._apply_payment_intent_customer_balance,
            "stripe.verify_payment_intent_microdeposits": self._verify_payment_intent_microdeposits,
            "stripe.update_setup_intent": self._update_setup_intent,
            "stripe.confirm_setup_intent": self._confirm_setup_intent,
            "stripe.cancel_setup_intent": self._cancel_setup_intent,
            "stripe.verify_setup_intent_microdeposits": self._verify_setup_intent_microdeposits,
            "stripe.attach_payment_method": self._attach_payment_method,
            "stripe.detach_payment_method": self._detach_payment_method,
            "stripe.update_payment_method": self._update_payment_method,
            "stripe.update_refund": self._update_refund,
            "stripe.cancel_refund": self._cancel_refund,
            "stripe.create_payment_method_domain": self._create_payment_method_domain,
            "stripe.update_payment_method_domain": self._update_payment_method_domain,
            "stripe.validate_payment_method_domain": self._validate_payment_method_domain,
            "stripe.search_customers": self._search_customers,
            "stripe.list_customer_balance_transactions": self._list_customer_balance_transactions,
            "stripe.get_customer_balance_transaction": self._get_customer_balance_transaction,
            "stripe.get_customer_cash_balance": self._get_customer_cash_balance,
            "stripe.list_customer_cash_balance_transactions": self._list_customer_cash_balance_transactions,
            "stripe.get_customer_cash_balance_transaction": self._get_customer_cash_balance_transaction,
            "stripe.list_customer_tax_ids": self._list_customer_tax_ids,
            "stripe.get_customer_tax_id": self._get_customer_tax_id,
            "stripe.delete_customer": self._delete_customer,
            "stripe.create_customer_balance_transaction": self._create_customer_balance_transaction,
            "stripe.update_customer_balance_transaction": self._update_customer_balance_transaction,
            "stripe.update_customer_cash_balance": self._update_customer_cash_balance,
            "stripe.create_customer_funding_instructions": self._create_customer_funding_instructions,
            "stripe.create_customer_tax_id": self._create_customer_tax_id,
            "stripe.delete_customer_tax_id": self._delete_customer_tax_id,
            "stripe.delete_customer_discount": self._delete_customer_discount,
            "stripe.search_subscriptions": self._search_subscriptions,
            "stripe.list_subscription_items": self._list_subscription_items,
            "stripe.get_subscription_item": self._get_subscription_item,
            "stripe.list_subscription_schedules": self._list_subscription_schedules,
            "stripe.get_subscription_schedule": self._get_subscription_schedule,
            "stripe.create_subscription": self._create_subscription,
            "stripe.update_subscription": self._update_subscription,
            "stripe.resume_subscription": self._resume_subscription,
            "stripe.delete_subscription_discount": self._delete_subscription_discount,
            "stripe.create_subscription_item": self._create_subscription_item,
            "stripe.update_subscription_item": self._update_subscription_item,
            "stripe.delete_subscription_item": self._delete_subscription_item,
            "stripe.create_subscription_schedule": self._create_subscription_schedule,
            "stripe.update_subscription_schedule": self._update_subscription_schedule,
            "stripe.cancel_subscription_schedule": self._cancel_subscription_schedule,
            "stripe.release_subscription_schedule": self._release_subscription_schedule,
            "stripe.search_invoices": self._search_invoices,
            "stripe.list_invoice_lines": self._list_invoice_lines,
            "stripe.list_invoice_payments": self._list_invoice_payments,
            "stripe.get_invoice_payment": self._get_invoice_payment,
            "stripe.get_invoice_item": self._get_invoice_item,
            "stripe.list_credit_notes": self._list_credit_notes,
            "stripe.get_credit_note": self._get_credit_note,
            "stripe.preview_credit_note": self._preview_credit_note,
            "stripe.list_credit_note_lines": self._list_credit_note_lines,
            "stripe.list_credit_note_preview_lines": self._list_credit_note_preview_lines,
            "stripe.list_quotes": self._list_quotes,
            "stripe.get_quote": self._get_quote,
            "stripe.list_quote_line_items": self._list_quote_line_items,
            "stripe.list_quote_upfront_line_items": self._list_quote_upfront_line_items,
            "stripe.update_invoice": self._update_invoice,
            "stripe.delete_invoice": self._delete_invoice,
            "stripe.pay_invoice": self._pay_invoice,
            "stripe.send_invoice": self._send_invoice,
            "stripe.void_invoice": self._void_invoice,
            "stripe.mark_invoice_uncollectible": self._mark_invoice_uncollectible,
            "stripe.create_invoice_preview": self._create_invoice_preview,
            "stripe.add_invoice_lines": self._add_invoice_lines,
            "stripe.update_invoice_lines": self._update_invoice_lines,
            "stripe.remove_invoice_lines": self._remove_invoice_lines,
            "stripe.create_invoice_item": self._create_invoice_item,
            "stripe.update_invoice_item": self._update_invoice_item,
            "stripe.delete_invoice_item": self._delete_invoice_item,
            "stripe.create_credit_note": self._create_credit_note,
            "stripe.update_credit_note": self._update_credit_note,
            "stripe.void_credit_note": self._void_credit_note,
            "stripe.create_quote": self._create_quote,
            "stripe.update_quote": self._update_quote,
            "stripe.finalize_quote": self._finalize_quote,
            "stripe.accept_quote": self._accept_quote,
            "stripe.cancel_quote": self._cancel_quote,
            "stripe.search_products": self._search_products,
            "stripe.list_product_features": self._list_product_features,
            "stripe.get_product_feature": self._get_product_feature,
            "stripe.search_prices": self._search_prices,
            "stripe.list_coupons": self._list_coupons,
            "stripe.get_coupon": self._get_coupon,
            "stripe.list_promotion_codes": self._list_promotion_codes,
            "stripe.get_promotion_code": self._get_promotion_code,
            "stripe.list_tax_rates": self._list_tax_rates,
            "stripe.get_tax_rate": self._get_tax_rate,
            "stripe.list_tax_codes": self._list_tax_codes,
            "stripe.get_tax_code": self._get_tax_code,
            "stripe.list_shipping_rates": self._list_shipping_rates,
            "stripe.get_shipping_rate": self._get_shipping_rate,
            "stripe.create_product": self._create_product,
            "stripe.update_product": self._update_product,
            "stripe.delete_product": self._delete_product,
            "stripe.create_product_feature": self._create_product_feature,
            "stripe.delete_product_feature": self._delete_product_feature,
            "stripe.create_price": self._create_price,
            "stripe.update_price": self._update_price,
            "stripe.create_coupon": self._create_coupon,
            "stripe.update_coupon": self._update_coupon,
            "stripe.delete_coupon": self._delete_coupon,
            "stripe.create_promotion_code": self._create_promotion_code,
            "stripe.update_promotion_code": self._update_promotion_code,
            "stripe.create_tax_rate": self._create_tax_rate,
            "stripe.update_tax_rate": self._update_tax_rate,
            "stripe.create_shipping_rate": self._create_shipping_rate,
            "stripe.update_shipping_rate": self._update_shipping_rate,
            "stripe.get_checkout_session": self._get_checkout_session,
            "stripe.list_checkout_session_line_items": self._list_checkout_session_line_items,
            "stripe.list_payment_links": self._list_payment_links,
            "stripe.get_payment_link": self._get_payment_link,
            "stripe.list_payment_link_line_items": self._list_payment_link_line_items,
            "stripe.list_billing_portal_configurations": self._list_billing_portal_configurations,
            "stripe.get_billing_portal_configuration": self._get_billing_portal_configuration,
            "stripe.update_checkout_session": self._update_checkout_session,
            "stripe.expire_checkout_session": self._expire_checkout_session,
            "stripe.create_payment_link": self._create_payment_link,
            "stripe.update_payment_link": self._update_payment_link,
            "stripe.create_billing_portal_session": self._create_billing_portal_session,
            "stripe.create_billing_portal_configuration": self._create_billing_portal_configuration,
            "stripe.update_billing_portal_configuration": self._update_billing_portal_configuration,
            "stripe.list_billing_feedback_options": self._list_billing_feedback_options,
            "stripe.get_billing_feedback_option": self._get_billing_feedback_option,
            "stripe.create_billing_feedback_option": self._create_billing_feedback_option,
            "stripe.update_billing_feedback_option": self._update_billing_feedback_option,
            "stripe.deactivate_billing_feedback_option": self._deactivate_billing_feedback_option,
            "stripe.get_balance_transaction": self._get_balance_transaction,
            "stripe.list_transfers": self._list_transfers,
            "stripe.get_transfer": self._get_transfer,
            "stripe.list_transfer_reversals": self._list_transfer_reversals,
            "stripe.get_transfer_reversal": self._get_transfer_reversal,
            "stripe.list_application_fees": self._list_application_fees,
            "stripe.get_application_fee": self._get_application_fee,
            "stripe.list_application_fee_refunds": self._list_application_fee_refunds,
            "stripe.get_application_fee_refund": self._get_application_fee_refund,
            "stripe.list_topups": self._list_topups,
            "stripe.get_topup": self._get_topup,
            "stripe.get_account": self._get_account,
            "stripe.list_connected_accounts": self._list_connected_accounts,
            "stripe.get_connected_account": self._get_connected_account,
            "stripe.list_country_specs": self._list_country_specs,
            "stripe.get_country_spec": self._get_country_spec,
            "stripe.update_payout": self._update_payout,
            "stripe.cancel_payout": self._cancel_payout,
            "stripe.reverse_payout": self._reverse_payout,
            "stripe.update_transfer": self._update_transfer,
            "stripe.create_transfer_reversal": self._create_transfer_reversal,
            "stripe.update_transfer_reversal": self._update_transfer_reversal,
            "stripe.create_application_fee_refund": self._create_application_fee_refund,
            "stripe.update_application_fee_refund": self._update_application_fee_refund,
            "stripe.create_topup": self._create_topup,
            "stripe.update_topup": self._update_topup,
            "stripe.cancel_topup": self._cancel_topup,
            "stripe.list_early_fraud_warnings": self._list_early_fraud_warnings,
            "stripe.get_early_fraud_warning": self._get_early_fraud_warning,
            "stripe.list_reviews": self._list_reviews,
            "stripe.get_review": self._get_review,
            "stripe.list_value_lists": self._list_value_lists,
            "stripe.get_value_list": self._get_value_list,
            "stripe.list_value_list_items": self._list_value_list_items,
            "stripe.get_value_list_item": self._get_value_list_item,
            "stripe.list_webhook_endpoints": self._list_webhook_endpoints,
            "stripe.get_webhook_endpoint": self._get_webhook_endpoint,
            "stripe.list_files": self._list_files,
            "stripe.get_file": self._get_file,
            "stripe.list_file_links": self._list_file_links,
            "stripe.get_file_link": self._get_file_link,
            "stripe.close_dispute": self._close_dispute,
            "stripe.approve_review": self._approve_review,
            "stripe.create_value_list": self._create_value_list,
            "stripe.update_value_list": self._update_value_list,
            "stripe.delete_value_list": self._delete_value_list,
            "stripe.create_value_list_item": self._create_value_list_item,
            "stripe.delete_value_list_item": self._delete_value_list_item,
            "stripe.create_webhook_endpoint": self._create_webhook_endpoint,
            "stripe.update_webhook_endpoint": self._update_webhook_endpoint,
            "stripe.delete_webhook_endpoint": self._delete_webhook_endpoint,
            "stripe.create_file_link": self._create_file_link,
            "stripe.update_file_link": self._update_file_link,
            "stripe.list_billing_meters": self._list_billing_meters,
            "stripe.get_billing_meter": self._get_billing_meter,
            "stripe.create_billing_meter": self._create_billing_meter,
            "stripe.update_billing_meter": self._update_billing_meter,
            "stripe.deactivate_billing_meter": self._deactivate_billing_meter,
            "stripe.reactivate_billing_meter": self._reactivate_billing_meter,
            "stripe.list_billing_meter_event_summaries": self._list_billing_meter_event_summaries,
            "stripe.create_billing_meter_event": self._create_billing_meter_event,
            "stripe.create_billing_meter_event_adjustment": self._create_billing_meter_event_adjustment,
            "stripe.list_billing_credit_grants": self._list_billing_credit_grants,
            "stripe.get_billing_credit_grant": self._get_billing_credit_grant,
            "stripe.create_billing_credit_grant": self._create_billing_credit_grant,
            "stripe.update_billing_credit_grant": self._update_billing_credit_grant,
            "stripe.expire_billing_credit_grant": self._expire_billing_credit_grant,
            "stripe.void_billing_credit_grant": self._void_billing_credit_grant,
            "stripe.get_billing_credit_balance_summary": self._get_billing_credit_balance_summary,
            "stripe.list_billing_credit_balance_transactions": self._list_billing_credit_balance_transactions,
            "stripe.get_billing_credit_balance_transaction": self._get_billing_credit_balance_transaction,
            "stripe.list_billing_alerts": self._list_billing_alerts,
            "stripe.get_billing_alert": self._get_billing_alert,
            "stripe.create_billing_alert": self._create_billing_alert,
            "stripe.activate_billing_alert": self._activate_billing_alert,
            "stripe.deactivate_billing_alert": self._deactivate_billing_alert,
            "stripe.archive_billing_alert": self._archive_billing_alert,
            "stripe.list_test_clocks": self._list_test_clocks,
            "stripe.get_test_clock": self._get_test_clock,
            "stripe.create_test_clock": self._create_test_clock,
            "stripe.advance_test_clock": self._advance_test_clock,
            "stripe.delete_test_clock": self._delete_test_clock,
            "stripe.list_entitlement_features": self._list_entitlement_features,
            "stripe.get_entitlement_feature": self._get_entitlement_feature,
            "stripe.create_entitlement_feature": self._create_entitlement_feature,
            "stripe.update_entitlement_feature": self._update_entitlement_feature,
            "stripe.list_active_entitlements": self._list_active_entitlements,
            "stripe.get_active_entitlement": self._get_active_entitlement,
            "stripe.list_invoice_rendering_templates": self._list_invoice_rendering_templates,
            "stripe.get_invoice_rendering_template": self._get_invoice_rendering_template,
            "stripe.archive_invoice_rendering_template": self._archive_invoice_rendering_template,
            "stripe.unarchive_invoice_rendering_template": self._unarchive_invoice_rendering_template,
            "stripe.update_invoice_line": self._update_invoice_line,
            "stripe.attach_invoice_payment": self._attach_invoice_payment,
            "stripe.list_payment_method_configurations": self._list_payment_method_configurations,
            "stripe.get_payment_method_configuration": self._get_payment_method_configuration,
            "stripe.create_payment_method_configuration": self._create_payment_method_configuration,
            "stripe.update_payment_method_configuration": self._update_payment_method_configuration,
            "stripe.list_payment_intent_amount_details_line_items": self._list_payment_intent_amount_details_line_items,
            "stripe.create_tax_calculation": self._create_tax_calculation,
            "stripe.get_tax_calculation": self._get_tax_calculation,
            "stripe.list_tax_calculation_line_items": self._list_tax_calculation_line_items,
            "stripe.create_tax_transaction_from_calculation": self._create_tax_transaction_from_calculation,
            "stripe.create_tax_transaction_reversal": self._create_tax_transaction_reversal,
            "stripe.get_tax_transaction": self._get_tax_transaction,
            "stripe.list_tax_transaction_line_items": self._list_tax_transaction_line_items,
            "stripe.list_tax_registrations": self._list_tax_registrations,
            "stripe.get_tax_registration": self._get_tax_registration,
            "stripe.list_tax_locations": self._list_tax_locations,
            "stripe.get_tax_location": self._get_tax_location,
            "stripe.create_tax_location": self._create_tax_location,
            "stripe.create_tax_registration": self._create_tax_registration,
            "stripe.update_tax_registration": self._update_tax_registration,
            "stripe.get_tax_settings": self._get_tax_settings,
            "stripe.update_tax_settings": self._update_tax_settings,
            "stripe.list_tax_ids": self._list_tax_ids,
            "stripe.get_tax_id": self._get_tax_id,
            "stripe.create_tax_id": self._create_tax_id,
            "stripe.delete_tax_id": self._delete_tax_id,
            "stripe.list_identity_verification_sessions": self._list_identity_verification_sessions,
            "stripe.get_identity_verification_session": self._get_identity_verification_session,
            "stripe.create_identity_verification_session": self._create_identity_verification_session,
            "stripe.update_identity_verification_session": self._update_identity_verification_session,
            "stripe.cancel_identity_verification_session": self._cancel_identity_verification_session,
            "stripe.redact_identity_verification_session": self._redact_identity_verification_session,
            "stripe.list_identity_verification_reports": self._list_identity_verification_reports,
            "stripe.get_identity_verification_report": self._get_identity_verification_report,
            "stripe.list_report_types": self._list_report_types,
            "stripe.get_report_type": self._get_report_type,
            "stripe.list_report_runs": self._list_report_runs,
            "stripe.get_report_run": self._get_report_run,
            "stripe.create_report_run": self._create_report_run,
            "stripe.list_scheduled_query_runs": self._list_scheduled_query_runs,
            "stripe.get_scheduled_query_run": self._get_scheduled_query_run,
            "stripe.list_terminal_locations": self._list_terminal_locations,
            "stripe.get_terminal_location": self._get_terminal_location,
            "stripe.create_terminal_location": self._create_terminal_location,
            "stripe.update_terminal_location": self._update_terminal_location,
            "stripe.delete_terminal_location": self._delete_terminal_location,
            "stripe.list_terminal_readers": self._list_terminal_readers,
            "stripe.get_terminal_reader": self._get_terminal_reader,
            "stripe.create_terminal_reader": self._create_terminal_reader,
            "stripe.update_terminal_reader": self._update_terminal_reader,
            "stripe.delete_terminal_reader": self._delete_terminal_reader,
            "stripe.process_terminal_payment_intent": self._process_terminal_payment_intent,
            "stripe.process_terminal_setup_intent": self._process_terminal_setup_intent,
            "stripe.collect_terminal_payment_method": self._collect_terminal_payment_method,
            "stripe.confirm_terminal_payment_intent": self._confirm_terminal_payment_intent,
            "stripe.refund_terminal_payment": self._refund_terminal_payment,
            "stripe.set_terminal_reader_display": self._set_terminal_reader_display,
            "stripe.collect_terminal_inputs": self._collect_terminal_inputs,
            "stripe.cancel_terminal_reader_action": self._cancel_terminal_reader_action,
            "stripe.list_terminal_configurations": self._list_terminal_configurations,
            "stripe.get_terminal_configuration": self._get_terminal_configuration,
            "stripe.create_terminal_configuration": self._create_terminal_configuration,
            "stripe.update_terminal_configuration": self._update_terminal_configuration,
            "stripe.delete_terminal_configuration": self._delete_terminal_configuration,
            "stripe.list_financial_connections_accounts": self._list_financial_connections_accounts,
            "stripe.get_financial_connections_account": self._get_financial_connections_account,
            "stripe.disconnect_financial_connections_account": self._disconnect_financial_connections_account,
            "stripe.refresh_financial_connections_account": self._refresh_financial_connections_account,
            "stripe.subscribe_financial_connections_account": self._subscribe_financial_connections_account,
            "stripe.unsubscribe_financial_connections_account": self._unsubscribe_financial_connections_account,
            "stripe.list_financial_connections_account_owners": self._list_financial_connections_account_owners,
            "stripe.list_financial_connections_transactions": self._list_financial_connections_transactions,
            "stripe.get_financial_connections_transaction": self._get_financial_connections_transaction,
            "stripe.get_financial_connections_session": self._get_financial_connections_session,
            "stripe.list_climate_orders": self._list_climate_orders,
            "stripe.get_climate_order": self._get_climate_order,
            "stripe.create_climate_order": self._create_climate_order,
            "stripe.update_climate_order": self._update_climate_order,
            "stripe.cancel_climate_order": self._cancel_climate_order,
            "stripe.list_climate_products": self._list_climate_products,
            "stripe.get_climate_product": self._get_climate_product,
            "stripe.list_climate_suppliers": self._list_climate_suppliers,
            "stripe.get_climate_supplier": self._get_climate_supplier,
            "stripe.create_connected_account": self._create_connected_account,
            "stripe.update_connected_account": self._update_connected_account,
            "stripe.delete_connected_account": self._delete_connected_account,
            "stripe.reject_connected_account": self._reject_connected_account,
            "stripe.unreject_connected_account": self._unreject_connected_account,
            "stripe.list_account_capabilities": self._list_account_capabilities,
            "stripe.get_account_capability": self._get_account_capability,
            "stripe.update_account_capability": self._update_account_capability,
            "stripe.list_account_persons": self._list_account_persons,
            "stripe.get_account_person": self._get_account_person,
            "stripe.create_account_person": self._create_account_person,
            "stripe.update_account_person": self._update_account_person,
            "stripe.delete_account_person": self._delete_account_person,
            "stripe.list_external_accounts": self._list_external_accounts,
            "stripe.get_external_account": self._get_external_account,
            "stripe.create_external_account": self._create_external_account,
            "stripe.update_external_account": self._update_external_account,
            "stripe.delete_external_account": self._delete_external_account,
            "stripe.create_account_link": self._create_account_link,
            "stripe.create_login_link": self._create_login_link,
            "stripe.get_balance_settings": self._get_balance_settings,
            "stripe.update_balance_settings": self._update_balance_settings,
            "stripe.list_v2_events": self._list_v2_events,
            "stripe.get_v2_event": self._get_v2_event,
            "stripe.list_event_destinations": self._list_event_destinations,
            "stripe.get_event_destination": self._get_event_destination,
            "stripe.create_event_destination": self._create_event_destination,
            "stripe.update_event_destination": self._update_event_destination,
            "stripe.delete_event_destination": self._delete_event_destination,
            "stripe.disable_event_destination": self._disable_event_destination,
            "stripe.enable_event_destination": self._enable_event_destination,
            "stripe.ping_event_destination": self._ping_event_destination,
            "stripe.fund_test_customer_cash_balance": self._fund_test_customer_cash_balance,
            "stripe.expire_test_refund": self._expire_test_refund,
            "stripe.present_test_terminal_payment_method": self._present_test_terminal_payment_method,
            "stripe.create_test_confirmation_token": self._create_test_confirmation_token,
            "stripe.list_plans": self._list_plans,
            "stripe.get_plan": self._get_plan,
            "stripe.create_plan": self._create_plan,
            "stripe.update_plan": self._update_plan,
            "stripe.delete_plan": self._delete_plan,
            "stripe.pause_subscription": self._pause_subscription,
            "stripe.migrate_subscription": self._migrate_subscription,
            "stripe.create_terminal_onboarding_link": self._create_terminal_onboarding_link,
            "stripe.succeed_test_terminal_input_collection": self._succeed_test_terminal_input_collection,
            "stripe.timeout_test_terminal_input_collection": self._timeout_test_terminal_input_collection,
            "stripe.list_payment_records": self._list_payment_records,
            "stripe.get_payment_record": self._get_payment_record,
            "stripe.report_payment": self._report_payment,
            "stripe.report_payment_attempt": self._report_payment_attempt,
            "stripe.report_payment_attempt_canceled": self._report_payment_attempt_canceled,
            "stripe.report_payment_attempt_failed": self._report_payment_attempt_failed,
            "stripe.report_payment_attempt_guaranteed": self._report_payment_attempt_guaranteed,
            "stripe.report_payment_attempt_informational": self._report_payment_attempt_informational,
            "stripe.report_payment_refund": self._report_payment_refund,
            "stripe.list_payment_attempt_records": self._list_payment_attempt_records,
            "stripe.get_payment_attempt_record": self._get_payment_attempt_record,
            "stripe.list_v2_accounts": self._list_v2_accounts,
            "stripe.get_v2_account": self._get_v2_account,
            "stripe.create_v2_account": self._create_v2_account,
            "stripe.update_v2_account": self._update_v2_account,
            "stripe.close_v2_account": self._close_v2_account,
            "stripe.list_v2_account_persons": self._list_v2_account_persons,
            "stripe.get_v2_account_person": self._get_v2_account_person,
            "stripe.create_v2_account_person": self._create_v2_account_person,
            "stripe.update_v2_account_person": self._update_v2_account_person,
            "stripe.delete_v2_account_person": self._delete_v2_account_person,
            "stripe.create_v2_account_link": self._create_v2_account_link,
            "stripe.create_v2_billing_meter_event": self._create_v2_billing_meter_event,
            "stripe.create_v2_billing_meter_event_adjustment": self._create_v2_billing_meter_event_adjustment,
            "stripe.verify_webhook": self._verify_webhook,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(
        self, params: dict, credentials: dict, idempotent: bool = False
    ) -> tuple[HTTPClient, dict]:
        secret = credentials.get("access_token") or credentials.get("secret_key")
        if not secret:
            raise ExecutionError(
                BAD_REQUEST, "missing secret_key (access_token) in credentials"
            )
        http = self._http_factory()
        headers = {"Authorization": f"Bearer {secret}"}
        api_version = credentials.get("api_version") or params.get("api_version")
        if api_version:
            headers["Stripe-Version"] = api_version
        if idempotent:
            headers["Idempotency-Key"] = _idempotency_key(params)
        elif params.get("idempotency_key"):
            headers["Idempotency-Key"] = params["idempotency_key"]
        return http, headers

    def _post_form(
        self, http: HTTPClient, headers: dict, path: str, body: dict
    ) -> dict:
        return http.post(
            path,
            data=_form(body),
            headers={**headers, "Content-Type": "application/x-www-form-urlencoded"},
        ).json()

    def _limit_query(self, params: dict) -> dict[str, str]:
        return {"limit": str(_clamp(params.get("limit", 10), 1, 100))}

    def _list_resource(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        filters: tuple = (),
        flags: tuple = (),
        ranges: tuple = (),
    ) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("starting_after", "ending_before", *filters):
            if params.get(src):
                query[src] = params[src]
        for src in flags:
            if src in params:
                query[src] = "true" if params[src] else "false"
        for src in ranges:
            if params.get(src):
                query.update(_form({src: params[src]}))
        resp = http.get_json(path, params=query, headers=headers)
        return {key: resp.get("data", []), "has_more": resp.get("has_more")}

    def _search_resource(
        self, params: dict, credentials: dict, path: str, key: str
    ) -> dict:
        search = _required(params, "query")
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        query["query"] = search
        if params.get("page"):
            query["page"] = params["page"]
        resp = http.get_json(path, params=query, headers=headers)
        return {
            key: resp.get("data", []),
            "has_more": resp.get("has_more"),
            "next_page": resp.get("next_page"),
        }

    def _get_resource(
        self, params: dict, credentials: dict, path: str, key: str, query=None
    ) -> dict:
        http, headers = self._http(params, credentials)
        return {key: http.get_json(path, params=query or {}, headers=headers)}

    def _write_resource(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        fields: tuple = (),
        required: tuple = (),
        idempotent: bool = False,
        require_any: bool = False,
    ) -> dict:
        body: dict = {name: _required(params, name) for name in required}
        for src in fields:
            if src in params:
                body[src] = params[src]
        if require_any and not body:
            raise ExecutionError(BAD_REQUEST, f"{key} update requires a field")
        http, headers = self._http(params, credentials, idempotent=idempotent)
        return {key: self._post_form(http, headers, path, body)}

    def _delete_resource(
        self, params: dict, credentials: dict, path: str, key: str
    ) -> dict:
        http, headers = self._http(params, credentials)
        return {key: http.delete(path, headers=headers).json()}

    # -- Charges --------------------------------------------------------------

    def _list_charges(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("starting_after", "ending_before", "customer"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/charges", params=query, headers=headers)
        return {"charges": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_charge(self, params: dict, credentials: dict) -> dict:
        charge_id = _seg(params, "charge_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/charges/{charge_id}", headers=headers)
        return {"charge": resp}

    # -- Payment intents ------------------------------------------------------

    def _create_payment_intent(self, params: dict, credentials: dict) -> dict:
        amount = _required(params, "amount")
        currency = _required(params, "currency")
        http, headers = self._http(params, credentials, idempotent=True)
        body: dict = {"amount": int(amount), "currency": currency}
        for src in (
            "customer",
            "description",
            "receipt_email",
            "statement_descriptor",
            "confirm",
            "automatic_payment_methods",
            "payment_method",
            "metadata",
        ):
            if src in params:
                body[src] = params[src]
        resp = self._post_form(http, headers, "/v1/payment_intents", body)
        return {"payment_intent": resp}

    def _get_payment_intent(self, params: dict, credentials: dict) -> dict:
        pi_id = _seg(params, "payment_intent_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/payment_intents/{pi_id}", headers=headers)
        return {"payment_intent": resp}

    def _list_payment_intents(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("starting_after", "customer"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/payment_intents", params=query, headers=headers)
        return {
            "payment_intents": resp.get("data", []),
            "has_more": resp.get("has_more"),
        }

    def _confirm_payment_intent(self, params: dict, credentials: dict) -> dict:
        pi_id = _seg(params, "payment_intent_id")
        http, headers = self._http(params, credentials, idempotent=True)
        body: dict = {}
        for src in ("payment_method", "return_url"):
            if params.get(src):
                body[src] = params[src]
        resp = self._post_form(
            http, headers, f"/v1/payment_intents/{pi_id}/confirm", body
        )
        return {"payment_intent": resp}

    def _cancel_payment_intent(self, params: dict, credentials: dict) -> dict:
        pi_id = _seg(params, "payment_intent_id")
        http, headers = self._http(params, credentials)
        body: dict = {}
        if params.get("cancellation_reason"):
            body["cancellation_reason"] = params["cancellation_reason"]
        resp = self._post_form(
            http, headers, f"/v1/payment_intents/{pi_id}/cancel", body
        )
        return {"payment_intent": resp}

    # -- Customers ------------------------------------------------------------

    def _list_customers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        if params.get("email"):
            query["email"] = params["email"]
        if params.get("starting_after"):
            query["starting_after"] = params["starting_after"]
        resp = http.get_json("/v1/customers", params=query, headers=headers)
        return {"customers": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/customers/{customer_id}", headers=headers)
        return {"customer": resp}

    def _create_customer(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        body = {
            k: params[k]
            for k in ("email", "name", "phone", "description", "metadata", "address")
            if k in params
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "create_customer requires at least one field"
            )
        resp = self._post_form(http, headers, "/v1/customers", body)
        return {"customer": resp}

    def _update_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        http, headers = self._http(params, credentials)
        body = {
            k: params[k]
            for k in ("email", "name", "phone", "description", "metadata", "address")
            if k in params
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_customer requires at least one field"
            )
        resp = self._post_form(http, headers, f"/v1/customers/{customer_id}", body)
        return {"customer": resp}

    # -- Subscriptions --------------------------------------------------------

    def _list_subscriptions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("customer", "status", "starting_after"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/subscriptions", params=query, headers=headers)
        return {"subscriptions": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/subscriptions/{sub_id}", headers=headers)
        return {"subscription": resp}

    def _cancel_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        http, headers = self._http(params, credentials)
        query: dict[str, str] = {}
        for src in ("invoice_now", "prorate"):
            if src in params:
                query[src] = "true" if params[src] else "false"
        resp = http.delete(
            f"/v1/subscriptions/{sub_id}", params=query, headers=headers
        ).json()
        return {"subscription": resp}

    # -- Invoices -------------------------------------------------------------

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("customer", "status", "subscription", "starting_after"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/invoices", params=query, headers=headers)
        return {"invoices": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/invoices/{invoice_id}", headers=headers)
        return {"invoice": resp}

    def _create_invoice(self, params: dict, credentials: dict) -> dict:
        customer = _required(params, "customer")
        http, headers = self._http(params, credentials)
        body: dict = {"customer": customer}
        for src in ("description", "metadata", "auto_advance", "collection_method"):
            if src in params:
                body[src] = params[src]
        resp = self._post_form(http, headers, "/v1/invoices", body)
        return {"invoice": resp}

    def _finalize_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        http, headers = self._http(params, credentials)
        body: dict = {}
        if "auto_advance" in params:
            body["auto_advance"] = params["auto_advance"]
        resp = self._post_form(
            http, headers, f"/v1/invoices/{invoice_id}/finalize", body
        )
        return {"invoice": resp}

    def _list_invoice_items(self, params: dict, credentials: dict) -> dict:
        invoice = _required(params, "invoice")
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        query["invoice"] = invoice
        if params.get("starting_after"):
            query["starting_after"] = params["starting_after"]
        resp = http.get_json("/v1/invoiceitems", params=query, headers=headers)
        return {
            "invoice_items": resp.get("data", []),
            "has_more": resp.get("has_more"),
        }

    # -- Refunds --------------------------------------------------------------

    def _create_refund(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials, idempotent=True)
        body: dict = {}
        if params.get("charge"):
            body["charge"] = params["charge"]
        elif params.get("payment_intent"):
            body["payment_intent"] = params["payment_intent"]
        else:
            raise ExecutionError(
                BAD_REQUEST, "create_refund requires charge or payment_intent"
            )
        if "amount" in params:
            body["amount"] = int(params["amount"])
        if "reason" in params:
            body["reason"] = params["reason"]
        if "metadata" in params:
            body["metadata"] = params["metadata"]
        resp = self._post_form(http, headers, "/v1/refunds", body)
        return {"refund": resp}

    def _list_refunds(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("charge", "payment_intent", "starting_after"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/refunds", params=query, headers=headers)
        return {"refunds": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_refund(self, params: dict, credentials: dict) -> dict:
        refund_id = _seg(params, "refund_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/refunds/{refund_id}", headers=headers)
        return {"refund": resp}

    # -- Disputes -------------------------------------------------------------

    def _list_disputes(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("charge", "payment_intent", "starting_after"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/disputes", params=query, headers=headers)
        return {"disputes": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_dispute(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/disputes/{dispute_id}", headers=headers)
        return {"dispute": resp}

    def _submit_dispute_evidence(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        http, headers = self._http(params, credentials)
        body: dict = {}
        if params.get("evidence"):
            body["evidence"] = params["evidence"]
        if "submit" in params:
            body["submit"] = bool(params["submit"])
        resp = self._post_form(http, headers, f"/v1/disputes/{dispute_id}", body)
        return {"dispute": resp}

    # -- Balance / balance transactions --------------------------------------

    def _get_balance(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v1/balance", headers=headers)
        return {"balance": resp}

    def _list_balance_transactions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("type", "payout", "starting_after"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/balance_transactions", params=query, headers=headers)
        return {
            "balance_transactions": resp.get("data", []),
            "has_more": resp.get("has_more"),
        }

    # -- Payouts / transfers --------------------------------------------------

    def _create_payout(self, params: dict, credentials: dict) -> dict:
        amount = _required(params, "amount")
        currency = _required(params, "currency")
        http, headers = self._http(params, credentials, idempotent=True)
        body: dict = {"amount": int(amount), "currency": currency}
        for src in ("method", "destination", "statement_descriptor"):
            if params.get(src):
                body[src] = params[src]
        if params.get("metadata"):
            body["metadata"] = params["metadata"]
        resp = self._post_form(http, headers, "/v1/payouts", body)
        return {"payout": resp}

    def _list_payouts(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("status", "arrival_date", "starting_after"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/payouts", params=query, headers=headers)
        return {"payouts": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_payout(self, params: dict, credentials: dict) -> dict:
        payout_id = _seg(params, "payout_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/payouts/{payout_id}", headers=headers)
        return {"payout": resp}

    def _create_transfer(self, params: dict, credentials: dict) -> dict:
        amount = _required(params, "amount")
        currency = _required(params, "currency")
        destination = _required(params, "destination")
        http, headers = self._http(params, credentials, idempotent=True)
        body: dict = {
            "amount": int(amount),
            "currency": currency,
            "destination": destination,
        }
        for src in ("transfer_group", "source_transaction"):
            if params.get(src):
                body[src] = params[src]
        if params.get("metadata"):
            body["metadata"] = params["metadata"]
        resp = self._post_form(http, headers, "/v1/transfers", body)
        return {"transfer": resp}

    # -- Products / prices ---------------------------------------------------

    def _list_products(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        if "active" in params:
            query["active"] = "true" if params["active"] else "false"
        if params.get("starting_after"):
            query["starting_after"] = params["starting_after"]
        resp = http.get_json("/v1/products", params=query, headers=headers)
        return {"products": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/products/{product_id}", headers=headers)
        return {"product": resp}

    def _list_prices(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        if params.get("product"):
            query["product"] = params["product"]
        if "active" in params:
            query["active"] = "true" if params["active"] else "false"
        if params.get("currency"):
            query["currency"] = params["currency"]
        if params.get("starting_after"):
            query["starting_after"] = params["starting_after"]
        resp = http.get_json("/v1/prices", params=query, headers=headers)
        return {"prices": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_price(self, params: dict, credentials: dict) -> dict:
        price_id = _seg(params, "price_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/prices/{price_id}", headers=headers)
        return {"price": resp}

    # -- Checkout sessions ---------------------------------------------------

    def _list_checkout_sessions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("customer", "payment_intent", "subscription"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/checkout/sessions", params=query, headers=headers)
        return {
            "checkout_sessions": resp.get("data", []),
            "has_more": resp.get("has_more"),
        }

    def _create_checkout_session(self, params: dict, credentials: dict) -> dict:
        mode = _required(params, "mode")
        http, headers = self._http(params, credentials)
        body: dict = {"mode": mode}
        for src in ("success_url", "cancel_url", "customer", "metadata", "line_items"):
            if src in params:
                body[src] = params[src]
        resp = self._post_form(http, headers, "/v1/checkout/sessions", body)
        return {"checkout_session": resp}

    # -- Payment methods -----------------------------------------------------

    def _list_payment_methods(self, params: dict, credentials: dict) -> dict:
        customer = _required(params, "customer")
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        query["customer"] = customer
        if params.get("type"):
            query["type"] = params["type"]
        resp = http.get_json("/v1/payment_methods", params=query, headers=headers)
        return {
            "payment_methods": resp.get("data", []),
            "has_more": resp.get("has_more"),
        }

    def _get_payment_method(self, params: dict, credentials: dict) -> dict:
        pm_id = _seg(params, "payment_method_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/payment_methods/{pm_id}", headers=headers)
        return {"payment_method": resp}

    # -- Setup intents -------------------------------------------------------

    def _list_setup_intents(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("customer", "starting_after"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get_json("/v1/setup_intents", params=query, headers=headers)
        return {
            "setup_intents": resp.get("data", []),
            "has_more": resp.get("has_more"),
        }

    def _create_setup_intent(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        body: dict = {}
        for src in (
            "customer",
            "payment_method_types",
            "allowed_payment_method_types",
            "excluded_payment_method_types",
            "usage",
            "metadata",
        ):
            if src in params:
                body[src] = params[src]
        resp = self._post_form(http, headers, "/v1/setup_intents", body)
        return {"setup_intent": resp}

    # -- Events --------------------------------------------------------------

    def _list_events(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        query = self._limit_query(params)
        for src in ("type", "starting_after"):
            if params.get(src):
                query[src] = params[src]
        if params.get("created"):
            for k, v in _form({"created": params["created"]}).items():
                query[k] = v
        resp = http.get_json("/v1/events", params=query, headers=headers)
        return {"events": resp.get("data", []), "has_more": resp.get("has_more")}

    def _get_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/events/{event_id}", headers=headers)
        return {"event": resp}

    # -- Charges: update / capture / search ---------------------------------

    def _update_charge(self, params: dict, credentials: dict) -> dict:
        charge_id = _seg(params, "charge_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/charges/{charge_id}",
            "charge",
            (
                "description",
                "metadata",
                "receipt_email",
                "shipping",
                "fraud_details",
                "transfer_group",
            ),
            require_any=True,
        )

    def _capture_charge(self, params: dict, credentials: dict) -> dict:
        charge_id = _seg(params, "charge_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/charges/{charge_id}/capture",
            "charge",
            (
                "amount",
                "receipt_email",
                "statement_descriptor",
                "statement_descriptor_suffix",
            ),
            idempotent=True,
        )

    def _search_charges(self, params: dict, credentials: dict) -> dict:
        return self._search_resource(
            params, credentials, "/v1/charges/search", "charges"
        )

    # -- Payment intents: update / capture / authorization / search ---------

    def _update_payment_intent(self, params: dict, credentials: dict) -> dict:
        pi_id = _seg(params, "payment_intent_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_intents/{pi_id}",
            "payment_intent",
            (
                "amount",
                "currency",
                "customer",
                "description",
                "metadata",
                "payment_method",
                "allowed_payment_method_types",
                "excluded_payment_method_types",
                "receipt_email",
                "setup_future_usage",
                "shipping",
                "statement_descriptor",
                "statement_descriptor_suffix",
            ),
            require_any=True,
        )

    def _capture_payment_intent(self, params: dict, credentials: dict) -> dict:
        pi_id = _seg(params, "payment_intent_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_intents/{pi_id}/capture",
            "payment_intent",
            (
                "amount_to_capture",
                "final_capture",
                "metadata",
                "statement_descriptor",
                "statement_descriptor_suffix",
            ),
            idempotent=True,
        )

    def _increment_payment_intent_authorization(
        self, params: dict, credentials: dict
    ) -> dict:
        pi_id = _seg(params, "payment_intent_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_intents/{pi_id}/increment_authorization",
            "payment_intent",
            ("description", "metadata", "statement_descriptor"),
            required=("amount",),
            idempotent=True,
        )

    def _apply_payment_intent_customer_balance(
        self, params: dict, credentials: dict
    ) -> dict:
        pi_id = _seg(params, "payment_intent_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_intents/{pi_id}/apply_customer_balance",
            "payment_intent",
            ("amount", "currency"),
            idempotent=True,
        )

    def _verify_payment_intent_microdeposits(
        self, params: dict, credentials: dict
    ) -> dict:
        pi_id = _seg(params, "payment_intent_id")
        _require_one_of(params, "amounts", "descriptor_code")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_intents/{pi_id}/verify_microdeposits",
            "payment_intent",
            ("amounts", "descriptor_code"),
        )

    def _search_payment_intents(self, params: dict, credentials: dict) -> dict:
        return self._search_resource(
            params, credentials, "/v1/payment_intents/search", "payment_intents"
        )

    # -- Setup intents: get / update / confirm / cancel / attempts ----------

    def _get_setup_intent(self, params: dict, credentials: dict) -> dict:
        seti_id = _seg(params, "setup_intent_id")
        return self._get_resource(
            params, credentials, f"/v1/setup_intents/{seti_id}", "setup_intent"
        )

    def _update_setup_intent(self, params: dict, credentials: dict) -> dict:
        seti_id = _seg(params, "setup_intent_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/setup_intents/{seti_id}",
            "setup_intent",
            (
                "customer",
                "description",
                "metadata",
                "payment_method",
                "allowed_payment_method_types",
                "excluded_payment_method_types",
                "flow_directions",
            ),
            require_any=True,
        )

    def _confirm_setup_intent(self, params: dict, credentials: dict) -> dict:
        seti_id = _seg(params, "setup_intent_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/setup_intents/{seti_id}/confirm",
            "setup_intent",
            ("payment_method", "return_url", "mandate_data"),
        )

    def _cancel_setup_intent(self, params: dict, credentials: dict) -> dict:
        seti_id = _seg(params, "setup_intent_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/setup_intents/{seti_id}/cancel",
            "setup_intent",
            ("cancellation_reason",),
        )

    def _verify_setup_intent_microdeposits(
        self, params: dict, credentials: dict
    ) -> dict:
        seti_id = _seg(params, "setup_intent_id")
        _require_one_of(params, "amounts", "descriptor_code")
        return self._write_resource(
            params,
            credentials,
            f"/v1/setup_intents/{seti_id}/verify_microdeposits",
            "setup_intent",
            ("amounts", "descriptor_code"),
        )

    def _list_setup_attempts(self, params: dict, credentials: dict) -> dict:
        _required(params, "setup_intent")
        return self._list_resource(
            params,
            credentials,
            "/v1/setup_attempts",
            "setup_attempts",
            filters=("setup_intent",),
            ranges=("created",),
        )

    # -- Payment methods: attach / detach / update --------------------------

    def _attach_payment_method(self, params: dict, credentials: dict) -> dict:
        pm_id = _seg(params, "payment_method_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_methods/{pm_id}/attach",
            "payment_method",
            required=("customer",),
        )

    def _detach_payment_method(self, params: dict, credentials: dict) -> dict:
        pm_id = _seg(params, "payment_method_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_methods/{pm_id}/detach",
            "payment_method",
        )

    def _update_payment_method(self, params: dict, credentials: dict) -> dict:
        pm_id = _seg(params, "payment_method_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_methods/{pm_id}",
            "payment_method",
            ("billing_details", "metadata", "card", "allow_redisplay"),
            require_any=True,
        )

    def _get_customer_payment_method(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        pm_id = _seg(params, "payment_method_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/payment_methods/{pm_id}",
            "payment_method",
        )

    # -- Refunds: update / cancel -------------------------------------------

    def _update_refund(self, params: dict, credentials: dict) -> dict:
        refund_id = _seg(params, "refund_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/refunds/{refund_id}",
            "refund",
            required=("metadata",),
        )

    def _cancel_refund(self, params: dict, credentials: dict) -> dict:
        refund_id = _seg(params, "refund_id")
        return self._write_resource(
            params, credentials, f"/v1/refunds/{refund_id}/cancel", "refund"
        )

    # -- Mandates / confirmation tokens -------------------------------------

    def _get_mandate(self, params: dict, credentials: dict) -> dict:
        mandate_id = _seg(params, "mandate_id")
        return self._get_resource(
            params, credentials, f"/v1/mandates/{mandate_id}", "mandate"
        )

    def _get_confirmation_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "confirmation_token_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/confirmation_tokens/{token_id}",
            "confirmation_token",
        )

    # -- Payment method domains ---------------------------------------------

    def _list_payment_method_domains(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/payment_method_domains",
            "payment_method_domains",
            filters=("domain_name",),
            flags=("enabled",),
        )

    def _get_payment_method_domain(self, params: dict, credentials: dict) -> dict:
        pmd_id = _seg(params, "payment_method_domain_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/payment_method_domains/{pmd_id}",
            "payment_method_domain",
        )

    def _create_payment_method_domain(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/payment_method_domains",
            "payment_method_domain",
            ("enabled",),
            required=("domain_name",),
        )

    def _update_payment_method_domain(self, params: dict, credentials: dict) -> dict:
        pmd_id = _seg(params, "payment_method_domain_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_method_domains/{pmd_id}",
            "payment_method_domain",
            required=("enabled",),
        )

    def _validate_payment_method_domain(self, params: dict, credentials: dict) -> dict:
        pmd_id = _seg(params, "payment_method_domain_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_method_domains/{pmd_id}/validate",
            "payment_method_domain",
        )

    # -- Customers: delete / search / balance / cash balance / tax IDs ------

    def _delete_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._delete_resource(
            params, credentials, f"/v1/customers/{customer_id}", "customer"
        )

    def _search_customers(self, params: dict, credentials: dict) -> dict:
        return self._search_resource(
            params, credentials, "/v1/customers/search", "customers"
        )

    def _delete_customer_discount(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._delete_resource(
            params, credentials, f"/v1/customers/{customer_id}/discount", "discount"
        )

    def _list_customer_balance_transactions(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/balance_transactions",
            "balance_transactions",
            filters=("invoice",),
            ranges=("created",),
        )

    def _get_customer_balance_transaction(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_id = _seg(params, "customer_id")
        txn_id = _seg(params, "transaction_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/balance_transactions/{txn_id}",
            "balance_transaction",
        )

    def _create_customer_balance_transaction(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/balance_transactions",
            "balance_transaction",
            ("description", "metadata"),
            required=("amount", "currency"),
            idempotent=True,
        )

    def _update_customer_balance_transaction(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_id = _seg(params, "customer_id")
        txn_id = _seg(params, "transaction_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/balance_transactions/{txn_id}",
            "balance_transaction",
            ("description", "metadata"),
            require_any=True,
        )

    def _get_customer_cash_balance(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/cash_balance",
            "cash_balance",
        )

    def _update_customer_cash_balance(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/cash_balance",
            "cash_balance",
            required=("settings",),
        )

    def _list_customer_cash_balance_transactions(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/cash_balance_transactions",
            "cash_balance_transactions",
        )

    def _get_customer_cash_balance_transaction(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_id = _seg(params, "customer_id")
        txn_id = _seg(params, "transaction_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/cash_balance_transactions/{txn_id}",
            "cash_balance_transaction",
        )

    def _create_customer_funding_instructions(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/funding_instructions",
            "funding_instructions",
            required=("bank_transfer", "currency", "funding_type"),
        )

    def _list_customer_tax_ids(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._list_resource(
            params, credentials, f"/v1/customers/{customer_id}/tax_ids", "tax_ids"
        )

    def _get_customer_tax_id(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        tax_id = _seg(params, "tax_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/tax_ids/{tax_id}",
            "tax_id",
        )

    def _create_customer_tax_id(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/tax_ids",
            "tax_id",
            required=("type", "value"),
        )

    def _delete_customer_tax_id(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        tax_id = _seg(params, "tax_id")
        return self._delete_resource(
            params,
            credentials,
            f"/v1/customers/{customer_id}/tax_ids/{tax_id}",
            "tax_id",
        )

    # -- Subscriptions: create / update / resume / search -------------------

    _SUBSCRIPTION_FIELDS = (
        "add_invoice_items",
        "automatic_tax",
        "billing_cycle_anchor",
        "cancel_at",
        "cancel_at_period_end",
        "collection_method",
        "days_until_due",
        "default_payment_method",
        "default_tax_rates",
        "description",
        "discounts",
        "metadata",
        "off_session",
        "payment_behavior",
        "payment_settings",
        "proration_behavior",
        "trial_end",
        "trial_from_plan",
        "trial_settings",
    )

    def _create_subscription(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/subscriptions",
            "subscription",
            (*self._SUBSCRIPTION_FIELDS, "currency", "trial_period_days"),
            required=("customer", "items"),
            idempotent=True,
        )

    def _update_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/subscriptions/{sub_id}",
            "subscription",
            (*self._SUBSCRIPTION_FIELDS, "items", "pause_collection", "proration_date"),
            require_any=True,
        )

    def _resume_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/subscriptions/{sub_id}/resume",
            "subscription",
            ("billing_cycle_anchor", "proration_behavior", "proration_date"),
            idempotent=True,
        )

    def _search_subscriptions(self, params: dict, credentials: dict) -> dict:
        return self._search_resource(
            params, credentials, "/v1/subscriptions/search", "subscriptions"
        )

    def _delete_subscription_discount(self, params: dict, credentials: dict) -> dict:
        sub_id = _seg(params, "subscription_id")
        return self._delete_resource(
            params, credentials, f"/v1/subscriptions/{sub_id}/discount", "discount"
        )

    # -- Subscription items -------------------------------------------------

    def _list_subscription_items(self, params: dict, credentials: dict) -> dict:
        _required(params, "subscription")
        return self._list_resource(
            params,
            credentials,
            "/v1/subscription_items",
            "subscription_items",
            filters=("subscription",),
        )

    def _get_subscription_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "subscription_item_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/subscription_items/{item_id}",
            "subscription_item",
        )

    def _create_subscription_item(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/subscription_items",
            "subscription_item",
            (
                "price",
                "price_data",
                "quantity",
                "metadata",
                "discounts",
                "tax_rates",
                "payment_behavior",
                "proration_behavior",
                "proration_date",
            ),
            required=("subscription",),
        )

    def _update_subscription_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "subscription_item_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/subscription_items/{item_id}",
            "subscription_item",
            (
                "price",
                "price_data",
                "quantity",
                "metadata",
                "discounts",
                "tax_rates",
                "off_session",
                "payment_behavior",
                "proration_behavior",
                "proration_date",
            ),
            require_any=True,
        )

    def _delete_subscription_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "subscription_item_id")
        http, headers = self._http(params, credentials)
        query = _form(
            {
                k: params[k]
                for k in ("proration_behavior", "proration_date", "clear_usage")
                if k in params
            }
        )
        resp = http.delete(
            f"/v1/subscription_items/{item_id}", params=query, headers=headers
        ).json()
        return {"subscription_item": resp}

    # -- Subscription schedules ---------------------------------------------

    def _list_subscription_schedules(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/subscription_schedules",
            "subscription_schedules",
            filters=("customer",),
            flags=("scheduled",),
            ranges=("created",),
        )

    def _get_subscription_schedule(self, params: dict, credentials: dict) -> dict:
        sched_id = _seg(params, "schedule_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/subscription_schedules/{sched_id}",
            "subscription_schedule",
        )

    def _create_subscription_schedule(self, params: dict, credentials: dict) -> dict:
        _require_one_of(params, "customer", "from_subscription")
        return self._write_resource(
            params,
            credentials,
            "/v1/subscription_schedules",
            "subscription_schedule",
            (
                "customer",
                "from_subscription",
                "start_date",
                "end_behavior",
                "phases",
                "default_settings",
                "metadata",
            ),
            idempotent=True,
        )

    def _update_subscription_schedule(self, params: dict, credentials: dict) -> dict:
        sched_id = _seg(params, "schedule_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/subscription_schedules/{sched_id}",
            "subscription_schedule",
            (
                "phases",
                "end_behavior",
                "default_settings",
                "metadata",
                "proration_behavior",
            ),
            require_any=True,
        )

    def _cancel_subscription_schedule(self, params: dict, credentials: dict) -> dict:
        sched_id = _seg(params, "schedule_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/subscription_schedules/{sched_id}/cancel",
            "subscription_schedule",
            ("invoice_now", "prorate"),
        )

    def _release_subscription_schedule(self, params: dict, credentials: dict) -> dict:
        sched_id = _seg(params, "schedule_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/subscription_schedules/{sched_id}/release",
            "subscription_schedule",
            ("preserve_cancel_date",),
        )

    # -- Invoices: update / lifecycle / lines / preview / search ------------

    def _update_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoices/{invoice_id}",
            "invoice",
            (
                "auto_advance",
                "automatic_tax",
                "collection_method",
                "custom_fields",
                "days_until_due",
                "default_payment_method",
                "default_tax_rates",
                "description",
                "discounts",
                "due_date",
                "footer",
                "metadata",
                "payment_settings",
                "shipping_details",
                "statement_descriptor",
            ),
            require_any=True,
        )

    def _delete_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._delete_resource(
            params, credentials, f"/v1/invoices/{invoice_id}", "invoice"
        )

    def _pay_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoices/{invoice_id}/pay",
            "invoice",
            ("forgive", "mandate", "off_session", "paid_out_of_band", "payment_method"),
            idempotent=True,
        )

    def _send_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._write_resource(
            params, credentials, f"/v1/invoices/{invoice_id}/send", "invoice"
        )

    def _void_invoice(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._write_resource(
            params, credentials, f"/v1/invoices/{invoice_id}/void", "invoice"
        )

    def _mark_invoice_uncollectible(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoices/{invoice_id}/mark_uncollectible",
            "invoice",
        )

    def _create_invoice_preview(self, params: dict, credentials: dict) -> dict:
        _require_one_of(params, "customer", "subscription", "schedule")
        return self._write_resource(
            params,
            credentials,
            "/v1/invoices/create_preview",
            "invoice",
            (
                "customer",
                "subscription",
                "schedule",
                "subscription_details",
                "schedule_details",
                "invoice_items",
                "automatic_tax",
                "currency",
                "discounts",
                "customer_details",
                "preview_mode",
            ),
        )

    def _add_invoice_lines(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoices/{invoice_id}/add_lines",
            "invoice",
            ("invoice_metadata",),
            required=("lines",),
        )

    def _update_invoice_lines(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoices/{invoice_id}/update_lines",
            "invoice",
            ("invoice_metadata",),
            required=("lines",),
        )

    def _remove_invoice_lines(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoices/{invoice_id}/remove_lines",
            "invoice",
            ("invoice_metadata",),
            required=("lines",),
        )

    def _list_invoice_lines(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        return self._list_resource(
            params, credentials, f"/v1/invoices/{invoice_id}/lines", "lines"
        )

    def _search_invoices(self, params: dict, credentials: dict) -> dict:
        return self._search_resource(
            params, credentials, "/v1/invoices/search", "invoices"
        )

    # -- Invoice payments ---------------------------------------------------

    def _list_invoice_payments(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/invoice_payments",
            "invoice_payments",
            filters=("invoice", "status"),
            ranges=("payment",),
        )

    def _get_invoice_payment(self, params: dict, credentials: dict) -> dict:
        payment_id = _seg(params, "invoice_payment_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/invoice_payments/{payment_id}",
            "invoice_payment",
        )

    # -- Invoice items ------------------------------------------------------

    _INVOICE_ITEM_FIELDS = (
        "amount",
        "description",
        "discountable",
        "discounts",
        "metadata",
        "period",
        "pricing",
        "price_data",
        "quantity",
        "tax_behavior",
        "tax_rates",
        "unit_amount_decimal",
    )

    def _get_invoice_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "invoice_item_id")
        return self._get_resource(
            params, credentials, f"/v1/invoiceitems/{item_id}", "invoice_item"
        )

    def _create_invoice_item(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/invoiceitems",
            "invoice_item",
            (*self._INVOICE_ITEM_FIELDS, "currency", "invoice", "subscription"),
            required=("customer",),
        )

    def _update_invoice_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "invoice_item_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoiceitems/{item_id}",
            "invoice_item",
            self._INVOICE_ITEM_FIELDS,
            require_any=True,
        )

    def _delete_invoice_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "invoice_item_id")
        return self._delete_resource(
            params, credentials, f"/v1/invoiceitems/{item_id}", "invoice_item"
        )

    # -- Credit notes -------------------------------------------------------

    _CREDIT_NOTE_FIELDS = (
        "lines",
        "credit_amount",
        "refund_amount",
        "out_of_band_amount",
        "effective_at",
        "email_type",
        "memo",
        "metadata",
        "reason",
        "refunds",
        "shipping_cost",
    )

    def _list_credit_notes(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/credit_notes",
            "credit_notes",
            filters=("customer", "invoice"),
            ranges=("created",),
        )

    def _get_credit_note(self, params: dict, credentials: dict) -> dict:
        cn_id = _seg(params, "credit_note_id")
        return self._get_resource(
            params, credentials, f"/v1/credit_notes/{cn_id}", "credit_note"
        )

    def _preview_credit_note(self, params: dict, credentials: dict) -> dict:
        invoice = _required(params, "invoice")
        query = _form({k: params[k] for k in self._CREDIT_NOTE_FIELDS if k in params})
        query["invoice"] = invoice
        return self._get_resource(
            params, credentials, "/v1/credit_notes/preview", "credit_note", query
        )

    def _list_credit_note_lines(self, params: dict, credentials: dict) -> dict:
        cn_id = _seg(params, "credit_note_id")
        return self._list_resource(
            params, credentials, f"/v1/credit_notes/{cn_id}/lines", "lines"
        )

    def _list_credit_note_preview_lines(self, params: dict, credentials: dict) -> dict:
        _required(params, "invoice")
        return self._list_resource(
            params,
            credentials,
            "/v1/credit_notes/preview/lines",
            "lines",
            filters=("invoice",),
            ranges=self._CREDIT_NOTE_FIELDS,
        )

    def _create_credit_note(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/credit_notes",
            "credit_note",
            self._CREDIT_NOTE_FIELDS,
            required=("invoice",),
            idempotent=True,
        )

    def _update_credit_note(self, params: dict, credentials: dict) -> dict:
        cn_id = _seg(params, "credit_note_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/credit_notes/{cn_id}",
            "credit_note",
            ("memo", "metadata"),
            require_any=True,
        )

    def _void_credit_note(self, params: dict, credentials: dict) -> dict:
        cn_id = _seg(params, "credit_note_id")
        return self._write_resource(
            params, credentials, f"/v1/credit_notes/{cn_id}/void", "credit_note"
        )

    # -- Quotes -------------------------------------------------------------

    _QUOTE_FIELDS = (
        "line_items",
        "automatic_tax",
        "collection_method",
        "default_tax_rates",
        "description",
        "discounts",
        "expires_at",
        "footer",
        "header",
        "invoice_settings",
        "metadata",
        "subscription_data",
    )

    def _list_quotes(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/quotes",
            "quotes",
            filters=("customer", "status"),
        )

    def _get_quote(self, params: dict, credentials: dict) -> dict:
        quote_id = _seg(params, "quote_id")
        return self._get_resource(
            params, credentials, f"/v1/quotes/{quote_id}", "quote"
        )

    def _list_quote_line_items(self, params: dict, credentials: dict) -> dict:
        quote_id = _seg(params, "quote_id")
        return self._list_resource(
            params, credentials, f"/v1/quotes/{quote_id}/line_items", "line_items"
        )

    def _list_quote_upfront_line_items(self, params: dict, credentials: dict) -> dict:
        quote_id = _seg(params, "quote_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/quotes/{quote_id}/computed_upfront_line_items",
            "line_items",
        )

    def _create_quote(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/quotes",
            "quote",
            (*self._QUOTE_FIELDS, "customer", "from_quote"),
        )

    def _update_quote(self, params: dict, credentials: dict) -> dict:
        quote_id = _seg(params, "quote_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/quotes/{quote_id}",
            "quote",
            (*self._QUOTE_FIELDS, "customer"),
            require_any=True,
        )

    def _finalize_quote(self, params: dict, credentials: dict) -> dict:
        quote_id = _seg(params, "quote_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/quotes/{quote_id}/finalize",
            "quote",
            ("expires_at",),
        )

    def _accept_quote(self, params: dict, credentials: dict) -> dict:
        quote_id = _seg(params, "quote_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/quotes/{quote_id}/accept",
            "quote",
            idempotent=True,
        )

    def _cancel_quote(self, params: dict, credentials: dict) -> dict:
        quote_id = _seg(params, "quote_id")
        return self._write_resource(
            params, credentials, f"/v1/quotes/{quote_id}/cancel", "quote"
        )

    # -- Products: create / update / delete / search / features -------------

    _PRODUCT_FIELDS = (
        "active",
        "description",
        "images",
        "marketing_features",
        "metadata",
        "package_dimensions",
        "shippable",
        "statement_descriptor",
        "tax_code",
        "unit_label",
        "url",
    )

    def _create_product(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/products",
            "product",
            (*self._PRODUCT_FIELDS, "id", "default_price_data"),
            required=("name",),
        )

    def _update_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/products/{product_id}",
            "product",
            (*self._PRODUCT_FIELDS, "name", "default_price"),
            require_any=True,
        )

    def _delete_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        return self._delete_resource(
            params, credentials, f"/v1/products/{product_id}", "product"
        )

    def _search_products(self, params: dict, credentials: dict) -> dict:
        return self._search_resource(
            params, credentials, "/v1/products/search", "products"
        )

    def _list_product_features(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/products/{product_id}/features",
            "product_features",
        )

    def _get_product_feature(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        feature_id = _seg(params, "product_feature_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/products/{product_id}/features/{feature_id}",
            "product_feature",
        )

    def _create_product_feature(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/products/{product_id}/features",
            "product_feature",
            required=("entitlement_feature",),
        )

    def _delete_product_feature(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        feature_id = _seg(params, "product_feature_id")
        return self._delete_resource(
            params,
            credentials,
            f"/v1/products/{product_id}/features/{feature_id}",
            "product_feature",
        )

    # -- Prices: create / update / search -----------------------------------

    def _create_price(self, params: dict, credentials: dict) -> dict:
        _require_one_of(params, "product", "product_data")
        return self._write_resource(
            params,
            credentials,
            "/v1/prices",
            "price",
            (
                "product",
                "product_data",
                "unit_amount",
                "unit_amount_decimal",
                "recurring",
                "billing_scheme",
                "tiers",
                "tiers_mode",
                "transform_quantity",
                "custom_unit_amount",
                "currency_options",
                "active",
                "nickname",
                "lookup_key",
                "transfer_lookup_key",
                "tax_behavior",
                "metadata",
            ),
            required=("currency",),
        )

    def _update_price(self, params: dict, credentials: dict) -> dict:
        price_id = _seg(params, "price_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/prices/{price_id}",
            "price",
            (
                "active",
                "nickname",
                "lookup_key",
                "transfer_lookup_key",
                "tax_behavior",
                "currency_options",
                "metadata",
            ),
            require_any=True,
        )

    def _search_prices(self, params: dict, credentials: dict) -> dict:
        return self._search_resource(params, credentials, "/v1/prices/search", "prices")

    # -- Coupons ------------------------------------------------------------

    def _list_coupons(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/coupons", "coupons", ranges=("created",)
        )

    def _get_coupon(self, params: dict, credentials: dict) -> dict:
        coupon_id = _seg(params, "coupon_id")
        return self._get_resource(
            params, credentials, f"/v1/coupons/{coupon_id}", "coupon"
        )

    def _create_coupon(self, params: dict, credentials: dict) -> dict:
        _require_one_of(params, "percent_off", "amount_off")
        return self._write_resource(
            params,
            credentials,
            "/v1/coupons",
            "coupon",
            (
                "id",
                "name",
                "percent_off",
                "amount_off",
                "currency",
                "currency_options",
                "duration",
                "duration_in_months",
                "max_redemptions",
                "redeem_by",
                "applies_to",
                "metadata",
            ),
        )

    def _update_coupon(self, params: dict, credentials: dict) -> dict:
        coupon_id = _seg(params, "coupon_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/coupons/{coupon_id}",
            "coupon",
            ("name", "metadata", "currency_options"),
            require_any=True,
        )

    def _delete_coupon(self, params: dict, credentials: dict) -> dict:
        coupon_id = _seg(params, "coupon_id")
        return self._delete_resource(
            params, credentials, f"/v1/coupons/{coupon_id}", "coupon"
        )

    # -- Promotion codes ----------------------------------------------------

    def _list_promotion_codes(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/promotion_codes",
            "promotion_codes",
            filters=("code", "coupon", "customer"),
            flags=("active",),
            ranges=("created",),
        )

    def _get_promotion_code(self, params: dict, credentials: dict) -> dict:
        promo_id = _seg(params, "promotion_code_id")
        return self._get_resource(
            params, credentials, f"/v1/promotion_codes/{promo_id}", "promotion_code"
        )

    def _create_promotion_code(self, params: dict, credentials: dict) -> dict:
        coupon = _required(params, "coupon")
        body: dict = {"promotion": {"type": "coupon", "coupon": coupon}}
        for src in (
            "code",
            "active",
            "customer",
            "expires_at",
            "max_redemptions",
            "restrictions",
            "metadata",
        ):
            if src in params:
                body[src] = params[src]
        http, headers = self._http(params, credentials)
        resp = self._post_form(http, headers, "/v1/promotion_codes", body)
        return {"promotion_code": resp}

    def _update_promotion_code(self, params: dict, credentials: dict) -> dict:
        promo_id = _seg(params, "promotion_code_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/promotion_codes/{promo_id}",
            "promotion_code",
            ("active", "metadata", "restrictions"),
            require_any=True,
        )

    # -- Tax rates / tax codes ----------------------------------------------

    _TAX_RATE_FIELDS = (
        "active",
        "country",
        "description",
        "display_name",
        "jurisdiction",
        "metadata",
        "state",
        "tax_type",
    )

    def _list_tax_rates(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/tax_rates",
            "tax_rates",
            flags=("active", "inclusive"),
            ranges=("created",),
        )

    def _get_tax_rate(self, params: dict, credentials: dict) -> dict:
        rate_id = _seg(params, "tax_rate_id")
        return self._get_resource(
            params, credentials, f"/v1/tax_rates/{rate_id}", "tax_rate"
        )

    def _create_tax_rate(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/tax_rates",
            "tax_rate",
            self._TAX_RATE_FIELDS,
            required=("display_name", "inclusive", "percentage"),
        )

    def _update_tax_rate(self, params: dict, credentials: dict) -> dict:
        rate_id = _seg(params, "tax_rate_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/tax_rates/{rate_id}",
            "tax_rate",
            self._TAX_RATE_FIELDS,
            require_any=True,
        )

    def _list_tax_codes(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(params, credentials, "/v1/tax_codes", "tax_codes")

    def _get_tax_code(self, params: dict, credentials: dict) -> dict:
        code_id = _seg(params, "tax_code_id")
        return self._get_resource(
            params, credentials, f"/v1/tax_codes/{code_id}", "tax_code"
        )

    # -- Shipping rates -----------------------------------------------------

    def _list_shipping_rates(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/shipping_rates",
            "shipping_rates",
            filters=("currency",),
            flags=("active",),
            ranges=("created",),
        )

    def _get_shipping_rate(self, params: dict, credentials: dict) -> dict:
        rate_id = _seg(params, "shipping_rate_id")
        return self._get_resource(
            params, credentials, f"/v1/shipping_rates/{rate_id}", "shipping_rate"
        )

    def _create_shipping_rate(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/shipping_rates",
            "shipping_rate",
            (
                "type",
                "fixed_amount",
                "delivery_estimate",
                "tax_behavior",
                "tax_code",
                "metadata",
            ),
            required=("display_name",),
        )

    def _update_shipping_rate(self, params: dict, credentials: dict) -> dict:
        rate_id = _seg(params, "shipping_rate_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/shipping_rates/{rate_id}",
            "shipping_rate",
            ("active", "fixed_amount", "tax_behavior", "metadata"),
            require_any=True,
        )

    # -- Checkout sessions: get / update / expire / line items --------------

    def _get_checkout_session(self, params: dict, credentials: dict) -> dict:
        cs_id = _seg(params, "checkout_session_id")
        return self._get_resource(
            params, credentials, f"/v1/checkout/sessions/{cs_id}", "checkout_session"
        )

    def _update_checkout_session(self, params: dict, credentials: dict) -> dict:
        cs_id = _seg(params, "checkout_session_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/checkout/sessions/{cs_id}",
            "checkout_session",
            ("metadata", "line_items", "shipping_options", "collected_information"),
            require_any=True,
        )

    def _expire_checkout_session(self, params: dict, credentials: dict) -> dict:
        cs_id = _seg(params, "checkout_session_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/checkout/sessions/{cs_id}/expire",
            "checkout_session",
        )

    def _list_checkout_session_line_items(
        self, params: dict, credentials: dict
    ) -> dict:
        cs_id = _seg(params, "checkout_session_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/checkout/sessions/{cs_id}/line_items",
            "line_items",
        )

    # -- Payment links ------------------------------------------------------

    _PAYMENT_LINK_FIELDS = (
        "after_completion",
        "allow_promotion_codes",
        "automatic_tax",
        "billing_address_collection",
        "custom_fields",
        "custom_text",
        "customer_creation",
        "inactive_message",
        "invoice_creation",
        "metadata",
        "payment_method_collection",
        "payment_method_types",
        "phone_number_collection",
        "restrictions",
        "shipping_address_collection",
        "submit_type",
        "subscription_data",
        "tax_id_collection",
    )

    def _list_payment_links(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/payment_links",
            "payment_links",
            flags=("active",),
        )

    def _get_payment_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        return self._get_resource(
            params, credentials, f"/v1/payment_links/{link_id}", "payment_link"
        )

    def _list_payment_link_line_items(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/payment_links/{link_id}/line_items",
            "line_items",
        )

    def _create_payment_link(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/payment_links",
            "payment_link",
            (*self._PAYMENT_LINK_FIELDS, "currency", "shipping_options"),
            required=("line_items",),
        )

    def _update_payment_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "payment_link_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_links/{link_id}",
            "payment_link",
            (*self._PAYMENT_LINK_FIELDS, "active", "line_items"),
            require_any=True,
        )

    # -- Billing portal -----------------------------------------------------

    def _create_billing_portal_session(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/billing_portal/sessions",
            "billing_portal_session",
            ("return_url", "configuration", "flow_data", "locale"),
            required=("customer",),
        )

    def _list_billing_portal_configurations(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/billing_portal/configurations",
            "configurations",
            flags=("active", "is_default"),
        )

    def _get_billing_portal_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        conf_id = _seg(params, "configuration_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/billing_portal/configurations/{conf_id}",
            "configuration",
        )

    def _create_billing_portal_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/billing_portal/configurations",
            "configuration",
            (
                "business_profile",
                "default_return_url",
                "login_page",
                "metadata",
                "name",
            ),
            required=("features",),
        )

    def _update_billing_portal_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        conf_id = _seg(params, "configuration_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/billing_portal/configurations/{conf_id}",
            "configuration",
            (
                "active",
                "business_profile",
                "default_return_url",
                "features",
                "login_page",
                "metadata",
                "name",
            ),
            require_any=True,
        )

    def _list_billing_feedback_options(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/billing/feedback_options",
            "feedback_options",
            filters=("status",),
        )

    def _get_billing_feedback_option(self, params: dict, credentials: dict) -> dict:
        option_id = _seg(params, "feedback_option_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/billing/feedback_options/{option_id}",
            "feedback_option",
        )

    def _create_billing_feedback_option(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/billing/feedback_options",
            "feedback_option",
            required=("description",),
        )

    def _update_billing_feedback_option(self, params: dict, credentials: dict) -> dict:
        option_id = _seg(params, "feedback_option_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/billing/feedback_options/{option_id}",
            "feedback_option",
            required=("description",),
        )

    def _deactivate_billing_feedback_option(
        self, params: dict, credentials: dict
    ) -> dict:
        option_id = _seg(params, "feedback_option_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/billing/feedback_options/{option_id}/deactivate",
            "feedback_option",
        )

    # -- Payouts: update / cancel / reverse; balance transaction ------------

    def _update_payout(self, params: dict, credentials: dict) -> dict:
        payout_id = _seg(params, "payout_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payouts/{payout_id}",
            "payout",
            required=("metadata",),
        )

    def _cancel_payout(self, params: dict, credentials: dict) -> dict:
        payout_id = _seg(params, "payout_id")
        return self._write_resource(
            params, credentials, f"/v1/payouts/{payout_id}/cancel", "payout"
        )

    def _reverse_payout(self, params: dict, credentials: dict) -> dict:
        payout_id = _seg(params, "payout_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payouts/{payout_id}/reverse",
            "payout",
            ("metadata",),
            idempotent=True,
        )

    def _get_balance_transaction(self, params: dict, credentials: dict) -> dict:
        txn_id = _seg(params, "balance_transaction_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/balance_transactions/{txn_id}",
            "balance_transaction",
        )

    # -- Transfers / reversals ----------------------------------------------

    def _list_transfers(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/transfers",
            "transfers",
            filters=("destination", "transfer_group"),
            ranges=("created",),
        )

    def _get_transfer(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        return self._get_resource(
            params, credentials, f"/v1/transfers/{transfer_id}", "transfer"
        )

    def _update_transfer(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/transfers/{transfer_id}",
            "transfer",
            ("description", "metadata"),
            require_any=True,
        )

    def _list_transfer_reversals(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/transfers/{transfer_id}/reversals",
            "reversals",
        )

    def _get_transfer_reversal(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        reversal_id = _seg(params, "reversal_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/transfers/{transfer_id}/reversals/{reversal_id}",
            "reversal",
        )

    def _create_transfer_reversal(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/transfers/{transfer_id}/reversals",
            "reversal",
            ("amount", "description", "metadata", "refund_application_fee"),
            idempotent=True,
        )

    def _update_transfer_reversal(self, params: dict, credentials: dict) -> dict:
        transfer_id = _seg(params, "transfer_id")
        reversal_id = _seg(params, "reversal_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/transfers/{transfer_id}/reversals/{reversal_id}",
            "reversal",
            required=("metadata",),
        )

    # -- Application fees / refunds -----------------------------------------

    def _list_application_fees(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/application_fees",
            "application_fees",
            filters=("charge",),
            ranges=("created",),
        )

    def _get_application_fee(self, params: dict, credentials: dict) -> dict:
        fee_id = _seg(params, "application_fee_id")
        return self._get_resource(
            params, credentials, f"/v1/application_fees/{fee_id}", "application_fee"
        )

    def _list_application_fee_refunds(self, params: dict, credentials: dict) -> dict:
        fee_id = _seg(params, "application_fee_id")
        return self._list_resource(
            params, credentials, f"/v1/application_fees/{fee_id}/refunds", "refunds"
        )

    def _get_application_fee_refund(self, params: dict, credentials: dict) -> dict:
        fee_id = _seg(params, "application_fee_id")
        refund_id = _seg(params, "refund_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/application_fees/{fee_id}/refunds/{refund_id}",
            "refund",
        )

    def _create_application_fee_refund(self, params: dict, credentials: dict) -> dict:
        fee_id = _seg(params, "application_fee_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/application_fees/{fee_id}/refunds",
            "refund",
            ("amount", "metadata"),
            idempotent=True,
        )

    def _update_application_fee_refund(self, params: dict, credentials: dict) -> dict:
        fee_id = _seg(params, "application_fee_id")
        refund_id = _seg(params, "refund_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/application_fees/{fee_id}/refunds/{refund_id}",
            "refund",
            required=("metadata",),
        )

    # -- Top-ups ------------------------------------------------------------

    def _list_topups(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/topups",
            "topups",
            filters=("status",),
            ranges=("amount", "created"),
        )

    def _get_topup(self, params: dict, credentials: dict) -> dict:
        topup_id = _seg(params, "topup_id")
        return self._get_resource(
            params, credentials, f"/v1/topups/{topup_id}", "topup"
        )

    def _create_topup(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/topups",
            "topup",
            (
                "description",
                "metadata",
                "source",
                "statement_descriptor",
                "transfer_group",
            ),
            required=("amount", "currency"),
            idempotent=True,
        )

    def _update_topup(self, params: dict, credentials: dict) -> dict:
        topup_id = _seg(params, "topup_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/topups/{topup_id}",
            "topup",
            ("description", "metadata"),
            require_any=True,
        )

    def _cancel_topup(self, params: dict, credentials: dict) -> dict:
        topup_id = _seg(params, "topup_id")
        return self._write_resource(
            params, credentials, f"/v1/topups/{topup_id}/cancel", "topup"
        )

    # -- Accounts / country specs (read) ------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(params, credentials, "/v1/account", "account")

    def _list_connected_accounts(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/accounts", "accounts", ranges=("created",)
        )

    def _get_connected_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._get_resource(
            params, credentials, f"/v1/accounts/{account_id}", "account"
        )

    def _list_country_specs(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/country_specs", "country_specs"
        )

    def _get_country_spec(self, params: dict, credentials: dict) -> dict:
        country = _seg(params, "country")
        return self._get_resource(
            params, credentials, f"/v1/country_specs/{country}", "country_spec"
        )

    # -- Disputes: close ----------------------------------------------------

    def _close_dispute(self, params: dict, credentials: dict) -> dict:
        dispute_id = _seg(params, "dispute_id")
        return self._write_resource(
            params, credentials, f"/v1/disputes/{dispute_id}/close", "dispute"
        )

    # -- Radar: early fraud warnings / reviews / value lists ----------------

    def _list_early_fraud_warnings(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/radar/early_fraud_warnings",
            "early_fraud_warnings",
            filters=("charge", "payment_intent"),
            ranges=("created",),
        )

    def _get_early_fraud_warning(self, params: dict, credentials: dict) -> dict:
        warning_id = _seg(params, "early_fraud_warning_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/radar/early_fraud_warnings/{warning_id}",
            "early_fraud_warning",
        )

    def _list_reviews(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/reviews", "reviews", ranges=("created",)
        )

    def _get_review(self, params: dict, credentials: dict) -> dict:
        review_id = _seg(params, "review_id")
        return self._get_resource(
            params, credentials, f"/v1/reviews/{review_id}", "review"
        )

    def _approve_review(self, params: dict, credentials: dict) -> dict:
        review_id = _seg(params, "review_id")
        return self._write_resource(
            params, credentials, f"/v1/reviews/{review_id}/approve", "review"
        )

    def _list_value_lists(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/radar/value_lists",
            "value_lists",
            filters=("alias", "contains"),
            ranges=("created",),
        )

    def _get_value_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(params, "value_list_id")
        return self._get_resource(
            params, credentials, f"/v1/radar/value_lists/{list_id}", "value_list"
        )

    def _create_value_list(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/radar/value_lists",
            "value_list",
            ("item_type", "metadata"),
            required=("alias", "name"),
        )

    def _update_value_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(params, "value_list_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/radar/value_lists/{list_id}",
            "value_list",
            ("alias", "name", "metadata"),
            require_any=True,
        )

    def _delete_value_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(params, "value_list_id")
        return self._delete_resource(
            params, credentials, f"/v1/radar/value_lists/{list_id}", "value_list"
        )

    def _list_value_list_items(self, params: dict, credentials: dict) -> dict:
        _required(params, "value_list")
        return self._list_resource(
            params,
            credentials,
            "/v1/radar/value_list_items",
            "value_list_items",
            filters=("value_list", "value"),
            ranges=("created",),
        )

    def _get_value_list_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "value_list_item_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/radar/value_list_items/{item_id}",
            "value_list_item",
        )

    def _create_value_list_item(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/radar/value_list_items",
            "value_list_item",
            required=("value", "value_list"),
        )

    def _delete_value_list_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(params, "value_list_item_id")
        return self._delete_resource(
            params,
            credentials,
            f"/v1/radar/value_list_items/{item_id}",
            "value_list_item",
        )

    # -- Webhook endpoints --------------------------------------------------

    def _list_webhook_endpoints(self, params: dict, credentials: dict) -> dict:
        result = self._list_resource(
            params, credentials, "/v1/webhook_endpoints", "webhook_endpoints"
        )
        result["webhook_endpoints"] = [
            _drop_webhook_secret(e) for e in result["webhook_endpoints"]
        ]
        return result

    def _get_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        we_id = _seg(params, "webhook_endpoint_id")
        result = self._get_resource(
            params, credentials, f"/v1/webhook_endpoints/{we_id}", "webhook_endpoint"
        )
        return {"webhook_endpoint": _drop_webhook_secret(result["webhook_endpoint"])}

    def _create_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            name: _required(params, name) for name in ("url", "enabled_events")
        }
        for src in ("api_version", "connect", "description", "metadata"):
            if src in params:
                body[src] = params[src]
        request_params = {k: v for k, v in params.items() if k != "api_version"}
        http, headers = self._http(request_params, credentials)
        resp = self._post_form(http, headers, "/v1/webhook_endpoints", body)
        return {"webhook_endpoint": _drop_webhook_secret(resp)}

    def _update_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        we_id = _seg(params, "webhook_endpoint_id")
        result = self._write_resource(
            params,
            credentials,
            f"/v1/webhook_endpoints/{we_id}",
            "webhook_endpoint",
            ("url", "enabled_events", "disabled", "description", "metadata"),
            require_any=True,
        )
        return {"webhook_endpoint": _drop_webhook_secret(result["webhook_endpoint"])}

    def _delete_webhook_endpoint(self, params: dict, credentials: dict) -> dict:
        we_id = _seg(params, "webhook_endpoint_id")
        return self._delete_resource(
            params, credentials, f"/v1/webhook_endpoints/{we_id}", "webhook_endpoint"
        )

    # -- Files / file links -------------------------------------------------

    def _list_files(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/files",
            "files",
            filters=("purpose",),
            ranges=("created",),
        )

    def _get_file(self, params: dict, credentials: dict) -> dict:
        file_id = _seg(params, "file_id")
        return self._get_resource(params, credentials, f"/v1/files/{file_id}", "file")

    def _list_file_links(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/file_links",
            "file_links",
            filters=("file",),
            flags=("expired",),
            ranges=("created",),
        )

    def _get_file_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "file_link_id")
        return self._get_resource(
            params, credentials, f"/v1/file_links/{link_id}", "file_link"
        )

    def _create_file_link(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/file_links",
            "file_link",
            ("expires_at", "metadata"),
            required=("file",),
        )

    def _update_file_link(self, params: dict, credentials: dict) -> dict:
        link_id = _seg(params, "file_link_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/file_links/{link_id}",
            "file_link",
            ("expires_at", "metadata"),
            require_any=True,
        )

    # -- Billing meters, credits and alerts ------------------------------------

    def _list_billing_meters(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/billing/meters", "meters", filters=("status",)
        )

    def _get_billing_meter(self, params: dict, credentials: dict) -> dict:
        meter_id = _seg(params, "meter_id")
        return self._get_resource(
            params, credentials, f"/v1/billing/meters/{meter_id}", "meter"
        )

    def _create_billing_meter(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/billing/meters",
            "meter",
            ("customer_mapping", "event_time_window", "value_settings"),
            required=("display_name", "event_name", "default_aggregation"),
        )

    def _update_billing_meter(self, params: dict, credentials: dict) -> dict:
        meter_id = _seg(params, "meter_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/billing/meters/{meter_id}",
            "meter",
            required=("display_name",),
        )

    def _deactivate_billing_meter(self, params: dict, credentials: dict) -> dict:
        meter_id = _seg(params, "meter_id")
        return self._write_resource(
            params, credentials, f"/v1/billing/meters/{meter_id}/deactivate", "meter"
        )

    def _reactivate_billing_meter(self, params: dict, credentials: dict) -> dict:
        meter_id = _seg(params, "meter_id")
        return self._write_resource(
            params, credentials, f"/v1/billing/meters/{meter_id}/reactivate", "meter"
        )

    def _list_billing_meter_event_summaries(
        self, params: dict, credentials: dict
    ) -> dict:
        meter_id = _seg(params, "meter_id")
        _required(params, "customer")
        _required(params, "start_time")
        _required(params, "end_time")
        return self._list_resource(
            params,
            credentials,
            f"/v1/billing/meters/{meter_id}/event_summaries",
            "event_summaries",
            filters=("customer", "start_time", "end_time", "value_grouping_window"),
        )

    def _create_billing_meter_event(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/billing/meter_events",
            "meter_event",
            ("identifier", "timestamp"),
            required=("event_name", "payload"),
            idempotent=True,
        )

    def _create_billing_meter_event_adjustment(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._write_resource(
            {"type": "cancel", **params},
            credentials,
            "/v1/billing/meter_event_adjustments",
            "meter_event_adjustment",
            required=("event_name", "type", "cancel"),
        )

    def _list_billing_credit_grants(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/billing/credit_grants",
            "credit_grants",
            filters=("customer",),
        )

    def _get_billing_credit_grant(self, params: dict, credentials: dict) -> dict:
        credit_grant_id = _seg(params, "credit_grant_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/billing/credit_grants/{credit_grant_id}",
            "credit_grant",
        )

    def _create_billing_credit_grant(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/billing/credit_grants",
            "credit_grant",
            ("effective_at", "expires_at", "metadata", "name", "priority"),
            required=("customer", "amount", "applicability_config", "category"),
            idempotent=True,
        )

    def _update_billing_credit_grant(self, params: dict, credentials: dict) -> dict:
        credit_grant_id = _seg(params, "credit_grant_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/billing/credit_grants/{credit_grant_id}",
            "credit_grant",
            ("expires_at", "metadata"),
            require_any=True,
        )

    def _expire_billing_credit_grant(self, params: dict, credentials: dict) -> dict:
        credit_grant_id = _seg(params, "credit_grant_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/billing/credit_grants/{credit_grant_id}/expire",
            "credit_grant",
        )

    def _void_billing_credit_grant(self, params: dict, credentials: dict) -> dict:
        credit_grant_id = _seg(params, "credit_grant_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/billing/credit_grants/{credit_grant_id}/void",
            "credit_grant",
        )

    def _get_billing_credit_balance_summary(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _form(
            {
                "customer": _required(params, "customer"),
                "filter": _required(params, "filter"),
            }
        )
        return self._get_resource(
            params,
            credentials,
            "/v1/billing/credit_balance_summary",
            "credit_balance_summary",
            query,
        )

    def _list_billing_credit_balance_transactions(
        self, params: dict, credentials: dict
    ) -> dict:
        _required(params, "customer")
        return self._list_resource(
            params,
            credentials,
            "/v1/billing/credit_balance_transactions",
            "credit_balance_transactions",
            filters=("customer", "credit_grant"),
        )

    def _get_billing_credit_balance_transaction(
        self, params: dict, credentials: dict
    ) -> dict:
        credit_balance_transaction_id = _seg(params, "credit_balance_transaction_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/billing/credit_balance_transactions/{credit_balance_transaction_id}",
            "credit_balance_transaction",
        )

    def _list_billing_alerts(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/billing/alerts",
            "alerts",
            filters=("alert_type", "meter"),
        )

    def _get_billing_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = _seg(params, "alert_id")
        return self._get_resource(
            params, credentials, f"/v1/billing/alerts/{alert_id}", "alert"
        )

    def _create_billing_alert(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/billing/alerts",
            "alert",
            required=("alert_type", "title", "usage_threshold"),
        )

    def _activate_billing_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = _seg(params, "alert_id")
        return self._write_resource(
            params, credentials, f"/v1/billing/alerts/{alert_id}/activate", "alert"
        )

    def _deactivate_billing_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = _seg(params, "alert_id")
        return self._write_resource(
            params, credentials, f"/v1/billing/alerts/{alert_id}/deactivate", "alert"
        )

    def _archive_billing_alert(self, params: dict, credentials: dict) -> dict:
        alert_id = _seg(params, "alert_id")
        return self._write_resource(
            params, credentials, f"/v1/billing/alerts/{alert_id}/archive", "alert"
        )

    # -- Test clocks, entitlements, invoice templates --------------------------

    def _list_test_clocks(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/test_helpers/test_clocks", "test_clocks"
        )

    def _get_test_clock(self, params: dict, credentials: dict) -> dict:
        test_clock_id = _seg(params, "test_clock_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/test_helpers/test_clocks/{test_clock_id}",
            "test_clock",
        )

    def _create_test_clock(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/test_helpers/test_clocks",
            "test_clock",
            ("name",),
            required=("frozen_time",),
        )

    def _advance_test_clock(self, params: dict, credentials: dict) -> dict:
        test_clock_id = _seg(params, "test_clock_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/test_helpers/test_clocks/{test_clock_id}/advance",
            "test_clock",
            required=("frozen_time",),
        )

    def _delete_test_clock(self, params: dict, credentials: dict) -> dict:
        test_clock_id = _seg(params, "test_clock_id")
        return self._delete_resource(
            params,
            credentials,
            f"/v1/test_helpers/test_clocks/{test_clock_id}",
            "test_clock",
        )

    def _list_entitlement_features(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/entitlements/features",
            "features",
            filters=("lookup_key",),
            flags=("archived",),
        )

    def _get_entitlement_feature(self, params: dict, credentials: dict) -> dict:
        feature_id = _seg(params, "feature_id")
        return self._get_resource(
            params, credentials, f"/v1/entitlements/features/{feature_id}", "feature"
        )

    def _create_entitlement_feature(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/entitlements/features",
            "feature",
            ("metadata",),
            required=("lookup_key", "name"),
        )

    def _update_entitlement_feature(self, params: dict, credentials: dict) -> dict:
        feature_id = _seg(params, "feature_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/entitlements/features/{feature_id}",
            "feature",
            ("active", "metadata", "name"),
            require_any=True,
        )

    def _list_active_entitlements(self, params: dict, credentials: dict) -> dict:
        _required(params, "customer")
        return self._list_resource(
            params,
            credentials,
            "/v1/entitlements/active_entitlements",
            "active_entitlements",
            filters=("customer",),
        )

    def _get_active_entitlement(self, params: dict, credentials: dict) -> dict:
        active_entitlement_id = _seg(params, "active_entitlement_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/entitlements/active_entitlements/{active_entitlement_id}",
            "active_entitlement",
        )

    def _list_invoice_rendering_templates(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/invoice_rendering_templates",
            "invoice_rendering_templates",
            filters=("status",),
        )

    def _get_invoice_rendering_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        query = {}
        if params.get("version") is not None:
            query["version"] = str(int(params["version"]))
        return self._get_resource(
            params,
            credentials,
            f"/v1/invoice_rendering_templates/{template_id}",
            "invoice_rendering_template",
            query,
        )

    def _archive_invoice_rendering_template(
        self, params: dict, credentials: dict
    ) -> dict:
        template_id = _seg(params, "template_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoice_rendering_templates/{template_id}/archive",
            "invoice_rendering_template",
        )

    def _unarchive_invoice_rendering_template(
        self, params: dict, credentials: dict
    ) -> dict:
        template_id = _seg(params, "template_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoice_rendering_templates/{template_id}/unarchive",
            "invoice_rendering_template",
        )

    def _update_invoice_line(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        line_item_id = _seg(params, "line_item_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoices/{invoice_id}/lines/{line_item_id}",
            "line_item",
            (
                "amount",
                "description",
                "discountable",
                "discounts",
                "metadata",
                "period",
                "price_data",
                "pricing",
                "quantity",
                "tax_amounts",
                "tax_rates",
            ),
            require_any=True,
        )

    def _attach_invoice_payment(self, params: dict, credentials: dict) -> dict:
        invoice_id = _seg(params, "invoice_id")
        _require_one_of(params, "payment_intent", "payment_record")
        return self._write_resource(
            params,
            credentials,
            f"/v1/invoices/{invoice_id}/attach_payment",
            "invoice",
            ("payment_intent", "payment_record"),
        )

    # -- Payment method configurations, amount details -------------------------

    def _list_payment_method_configurations(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/payment_method_configurations",
            "payment_method_configurations",
            filters=("application",),
        )

    def _get_payment_method_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        payment_method_configuration_id = _seg(
            params, "payment_method_configuration_id"
        )
        return self._get_resource(
            params,
            credentials,
            f"/v1/payment_method_configurations/{payment_method_configuration_id}",
            "payment_method_configuration",
        )

    def _create_payment_method_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _pmc_body(params, ("name", "parent"))
        http, headers = self._http(params, credentials)
        resp = self._post_form(http, headers, "/v1/payment_method_configurations", body)
        return {"payment_method_configuration": resp}

    def _update_payment_method_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        pmc_id = _seg(params, "payment_method_configuration_id")
        body = _pmc_body(params, ("active", "name"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "payment_method_configuration update requires a field"
            )
        http, headers = self._http(params, credentials)
        resp = self._post_form(
            http, headers, f"/v1/payment_method_configurations/{pmc_id}", body
        )
        return {"payment_method_configuration": resp}

    def _list_payment_intent_amount_details_line_items(
        self, params: dict, credentials: dict
    ) -> dict:
        payment_intent_id = _seg(params, "payment_intent_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/payment_intents/{payment_intent_id}/amount_details_line_items",
            "line_items",
        )

    # -- Stripe Tax ------------------------------------------------------------

    def _create_tax_calculation(self, params: dict, credentials: dict) -> dict:
        _require_one_of(params, "customer", "customer_details")
        return self._write_resource(
            params,
            credentials,
            "/v1/tax/calculations",
            "calculation",
            (
                "customer",
                "customer_details",
                "ship_from_details",
                "shipping_cost",
                "tax_date",
            ),
            required=("currency", "line_items"),
        )

    def _get_tax_calculation(self, params: dict, credentials: dict) -> dict:
        calculation_id = _seg(params, "calculation_id")
        return self._get_resource(
            params, credentials, f"/v1/tax/calculations/{calculation_id}", "calculation"
        )

    def _list_tax_calculation_line_items(self, params: dict, credentials: dict) -> dict:
        calculation_id = _seg(params, "calculation_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/tax/calculations/{calculation_id}/line_items",
            "line_items",
        )

    def _create_tax_transaction_from_calculation(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/tax/transactions/create_from_calculation",
            "transaction",
            ("metadata", "posted_at"),
            required=("calculation", "reference"),
        )

    def _create_tax_transaction_reversal(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/tax/transactions/create_reversal",
            "transaction",
            ("flat_amount", "line_items", "metadata", "shipping_cost"),
            required=("mode", "original_transaction", "reference"),
        )

    def _get_tax_transaction(self, params: dict, credentials: dict) -> dict:
        transaction_id = _seg(params, "transaction_id")
        return self._get_resource(
            params, credentials, f"/v1/tax/transactions/{transaction_id}", "transaction"
        )

    def _list_tax_transaction_line_items(self, params: dict, credentials: dict) -> dict:
        transaction_id = _seg(params, "transaction_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/tax/transactions/{transaction_id}/line_items",
            "line_items",
        )

    def _list_tax_registrations(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/tax/registrations",
            "registrations",
            filters=("status",),
        )

    def _get_tax_registration(self, params: dict, credentials: dict) -> dict:
        registration_id = _seg(params, "registration_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/tax/registrations/{registration_id}",
            "registration",
        )

    def _create_tax_registration(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/tax/registrations",
            "registration",
            ("expires_at",),
            required=("active_from", "country", "country_options"),
        )

    def _update_tax_registration(self, params: dict, credentials: dict) -> dict:
        registration_id = _seg(params, "registration_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/tax/registrations/{registration_id}",
            "registration",
            ("active_from", "expires_at"),
            require_any=True,
        )

    def _list_tax_locations(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            {"type": "performance", **params},
            credentials,
            "/v1/tax/locations",
            "locations",
            filters=("type",),
        )

    def _get_tax_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._get_resource(
            params, credentials, f"/v1/tax/locations/{location_id}", "location"
        )

    def _create_tax_location(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            {"type": "performance", **params},
            credentials,
            "/v1/tax/locations",
            "location",
            ("description",),
            required=("address", "type"),
        )

    def _get_tax_settings(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(params, credentials, "/v1/tax/settings", "settings")

    def _update_tax_settings(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/tax/settings",
            "settings",
            ("defaults", "head_office"),
            require_any=True,
        )

    def _list_tax_ids(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/tax_ids", "tax_ids", ranges=("owner",)
        )

    def _get_tax_id(self, params: dict, credentials: dict) -> dict:
        tax_id = _seg(params, "tax_id")
        return self._get_resource(
            params, credentials, f"/v1/tax_ids/{tax_id}", "tax_id"
        )

    def _create_tax_id(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/tax_ids",
            "tax_id",
            ("owner",),
            required=("type", "value"),
        )

    def _delete_tax_id(self, params: dict, credentials: dict) -> dict:
        tax_id = _seg(params, "tax_id")
        return self._delete_resource(
            params, credentials, f"/v1/tax_ids/{tax_id}", "tax_id"
        )

    # -- Identity --------------------------------------------------------------

    def _list_identity_verification_sessions(
        self, params: dict, credentials: dict
    ) -> dict:
        result = self._list_resource(
            params,
            credentials,
            "/v1/identity/verification_sessions",
            "verification_sessions",
            filters=("status", "client_reference_id", "related_customer"),
            ranges=("created",),
        )
        result["verification_sessions"] = [
            _drop_client_secret(o) for o in result["verification_sessions"]
        ]
        return result

    def _get_identity_verification_session(
        self, params: dict, credentials: dict
    ) -> dict:
        verification_session_id = _seg(params, "verification_session_id")
        result = self._get_resource(
            params,
            credentials,
            f"/v1/identity/verification_sessions/{verification_session_id}",
            "verification_session",
        )
        return {
            "verification_session": _drop_client_secret(result["verification_session"])
        }

    def _create_identity_verification_session(
        self, params: dict, credentials: dict
    ) -> dict:
        _require_one_of(params, "type", "verification_flow")
        result = self._write_resource(
            params,
            credentials,
            "/v1/identity/verification_sessions",
            "verification_session",
            (
                "type",
                "verification_flow",
                "client_reference_id",
                "metadata",
                "options",
                "provided_details",
                "related_customer",
                "related_person",
                "return_url",
            ),
        )
        return {
            "verification_session": _drop_client_secret(result["verification_session"])
        }

    def _update_identity_verification_session(
        self, params: dict, credentials: dict
    ) -> dict:
        verification_session_id = _seg(params, "verification_session_id")
        result = self._write_resource(
            params,
            credentials,
            f"/v1/identity/verification_sessions/{verification_session_id}",
            "verification_session",
            ("type", "metadata", "options", "provided_details"),
            require_any=True,
        )
        return {
            "verification_session": _drop_client_secret(result["verification_session"])
        }

    def _cancel_identity_verification_session(
        self, params: dict, credentials: dict
    ) -> dict:
        verification_session_id = _seg(params, "verification_session_id")
        result = self._write_resource(
            params,
            credentials,
            f"/v1/identity/verification_sessions/{verification_session_id}/cancel",
            "verification_session",
        )
        return {
            "verification_session": _drop_client_secret(result["verification_session"])
        }

    def _redact_identity_verification_session(
        self, params: dict, credentials: dict
    ) -> dict:
        verification_session_id = _seg(params, "verification_session_id")
        result = self._write_resource(
            params,
            credentials,
            f"/v1/identity/verification_sessions/{verification_session_id}/redact",
            "verification_session",
            idempotent=True,
        )
        return {
            "verification_session": _drop_client_secret(result["verification_session"])
        }

    def _list_identity_verification_reports(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/identity/verification_reports",
            "verification_reports",
            filters=("verification_session", "type", "client_reference_id"),
            ranges=("created",),
        )

    def _get_identity_verification_report(
        self, params: dict, credentials: dict
    ) -> dict:
        verification_report_id = _seg(params, "verification_report_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/identity/verification_reports/{verification_report_id}",
            "verification_report",
        )

    # -- Reporting and Sigma ---------------------------------------------------

    def _list_report_types(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(params, credentials)
        resp = http.get_json("/v1/reporting/report_types", headers=headers)
        return {"report_types": resp.get("data", [])}

    def _get_report_type(self, params: dict, credentials: dict) -> dict:
        report_type_id = _seg(params, "report_type_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/reporting/report_types/{report_type_id}",
            "report_type",
        )

    def _list_report_runs(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/reporting/report_runs",
            "report_runs",
            ranges=("created",),
        )

    def _get_report_run(self, params: dict, credentials: dict) -> dict:
        report_run_id = _seg(params, "report_run_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/reporting/report_runs/{report_run_id}",
            "report_run",
        )

    def _create_report_run(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/reporting/report_runs",
            "report_run",
            ("parameters",),
            required=("report_type",),
        )

    def _list_scheduled_query_runs(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/sigma/scheduled_query_runs",
            "scheduled_query_runs",
        )

    def _get_scheduled_query_run(self, params: dict, credentials: dict) -> dict:
        scheduled_query_run_id = _seg(params, "scheduled_query_run_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/sigma/scheduled_query_runs/{scheduled_query_run_id}",
            "scheduled_query_run",
        )

    # -- Terminal --------------------------------------------------------------

    def _list_terminal_locations(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/terminal/locations", "locations"
        )

    def _get_terminal_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._get_resource(
            params, credentials, f"/v1/terminal/locations/{location_id}", "location"
        )

    def _create_terminal_location(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/terminal/locations",
            "location",
            ("configuration_overrides", "metadata"),
            required=("display_name", "address"),
        )

    def _update_terminal_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/locations/{location_id}",
            "location",
            ("address", "configuration_overrides", "display_name", "metadata"),
            require_any=True,
        )

    def _delete_terminal_location(self, params: dict, credentials: dict) -> dict:
        location_id = _seg(params, "location_id")
        return self._delete_resource(
            params, credentials, f"/v1/terminal/locations/{location_id}", "location"
        )

    def _list_terminal_readers(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/terminal/readers",
            "readers",
            filters=("device_type", "location", "serial_number", "status"),
        )

    def _get_terminal_reader(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._get_resource(
            params, credentials, f"/v1/terminal/readers/{reader_id}", "reader"
        )

    def _create_terminal_reader(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/terminal/readers",
            "reader",
            ("label", "location", "metadata"),
            required=("registration_code",),
        )

    def _update_terminal_reader(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}",
            "reader",
            ("label", "metadata"),
            require_any=True,
        )

    def _delete_terminal_reader(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._delete_resource(
            params, credentials, f"/v1/terminal/readers/{reader_id}", "reader"
        )

    def _process_terminal_payment_intent(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}/process_payment_intent",
            "reader",
            ("process_config",),
            required=("payment_intent",),
            idempotent=True,
        )

    def _process_terminal_setup_intent(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}/process_setup_intent",
            "reader",
            ("process_config",),
            required=("setup_intent", "allow_redisplay"),
        )

    def _collect_terminal_payment_method(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}/collect_payment_method",
            "reader",
            ("collect_config",),
            required=("payment_intent",),
        )

    def _confirm_terminal_payment_intent(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}/confirm_payment_intent",
            "reader",
            ("confirm_config",),
            required=("payment_intent",),
            idempotent=True,
        )

    def _refund_terminal_payment(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        _require_one_of(params, "charge", "payment_intent")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}/refund_payment",
            "reader",
            (
                "charge",
                "payment_intent",
                "amount",
                "metadata",
                "refund_application_fee",
                "refund_payment_config",
                "reverse_transfer",
            ),
            idempotent=True,
        )

    def _set_terminal_reader_display(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}/set_reader_display",
            "reader",
            required=("type", "cart"),
        )

    def _collect_terminal_inputs(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}/collect_inputs",
            "reader",
            ("metadata",),
            required=("inputs",),
        )

    def _cancel_terminal_reader_action(self, params: dict, credentials: dict) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/readers/{reader_id}/cancel_action",
            "reader",
        )

    def _list_terminal_configurations(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/terminal/configurations",
            "configurations",
            flags=("is_account_default",),
        )

    def _get_terminal_configuration(self, params: dict, credentials: dict) -> dict:
        configuration_id = _seg(params, "configuration_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/terminal/configurations/{configuration_id}",
            "configuration",
        )

    def _create_terminal_configuration(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/terminal/configurations",
            "configuration",
            (
                "name",
                "bbpos_wisepad3",
                "bbpos_wisepos_e",
                "offline",
                "reboot_window",
                "stripe_s700",
                "tipping",
                "verifone_p400",
                "wifi",
            ),
        )

    def _update_terminal_configuration(self, params: dict, credentials: dict) -> dict:
        configuration_id = _seg(params, "configuration_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/terminal/configurations/{configuration_id}",
            "configuration",
            (
                "name",
                "bbpos_wisepad3",
                "bbpos_wisepos_e",
                "offline",
                "reboot_window",
                "stripe_s700",
                "tipping",
                "verifone_p400",
                "wifi",
            ),
            require_any=True,
        )

    def _delete_terminal_configuration(self, params: dict, credentials: dict) -> dict:
        configuration_id = _seg(params, "configuration_id")
        return self._delete_resource(
            params,
            credentials,
            f"/v1/terminal/configurations/{configuration_id}",
            "configuration",
        )

    # -- Financial Connections -------------------------------------------------

    def _list_financial_connections_accounts(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/financial_connections/accounts",
            "accounts",
            filters=("session",),
            ranges=("account_holder",),
        )

    def _get_financial_connections_account(
        self, params: dict, credentials: dict
    ) -> dict:
        account_id = _seg(params, "account_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/financial_connections/accounts/{account_id}",
            "account",
        )

    def _disconnect_financial_connections_account(
        self, params: dict, credentials: dict
    ) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/financial_connections/accounts/{account_id}/disconnect",
            "account",
        )

    def _refresh_financial_connections_account(
        self, params: dict, credentials: dict
    ) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/financial_connections/accounts/{account_id}/refresh",
            "account",
            required=("features",),
        )

    def _subscribe_financial_connections_account(
        self, params: dict, credentials: dict
    ) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/financial_connections/accounts/{account_id}/subscribe",
            "account",
            required=("features",),
        )

    def _unsubscribe_financial_connections_account(
        self, params: dict, credentials: dict
    ) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/financial_connections/accounts/{account_id}/unsubscribe",
            "account",
            required=("features",),
        )

    def _list_financial_connections_account_owners(
        self, params: dict, credentials: dict
    ) -> dict:
        account_id = _seg(params, "account_id")
        _required(params, "ownership")
        return self._list_resource(
            params,
            credentials,
            f"/v1/financial_connections/accounts/{account_id}/owners",
            "owners",
            filters=("ownership",),
        )

    def _list_financial_connections_transactions(
        self, params: dict, credentials: dict
    ) -> dict:
        _required(params, "account")
        return self._list_resource(
            params,
            credentials,
            "/v1/financial_connections/transactions",
            "transactions",
            filters=("account",),
            ranges=("transacted_at", "transaction_refresh"),
        )

    def _get_financial_connections_transaction(
        self, params: dict, credentials: dict
    ) -> dict:
        transaction_id = _seg(params, "transaction_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/financial_connections/transactions/{transaction_id}",
            "transaction",
        )

    def _get_financial_connections_session(
        self, params: dict, credentials: dict
    ) -> dict:
        session_id = _seg(params, "session_id")
        result = self._get_resource(
            params,
            credentials,
            f"/v1/financial_connections/sessions/{session_id}",
            "session",
        )
        return {"session": _drop_client_secret(result["session"])}

    # -- Climate ---------------------------------------------------------------

    def _list_climate_orders(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(params, credentials, "/v1/climate/orders", "orders")

    def _get_climate_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        return self._get_resource(
            params, credentials, f"/v1/climate/orders/{order_id}", "order"
        )

    def _create_climate_order(self, params: dict, credentials: dict) -> dict:
        _require_one_of(params, "amount", "metric_tons")
        return self._write_resource(
            params,
            credentials,
            "/v1/climate/orders",
            "order",
            ("amount", "currency", "metric_tons", "beneficiary", "metadata"),
            required=("product",),
            idempotent=True,
        )

    def _update_climate_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/climate/orders/{order_id}",
            "order",
            ("beneficiary", "metadata"),
            require_any=True,
        )

    def _cancel_climate_order(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        return self._write_resource(
            params, credentials, f"/v1/climate/orders/{order_id}/cancel", "order"
        )

    def _list_climate_products(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/climate/products", "products"
        )

    def _get_climate_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        return self._get_resource(
            params, credentials, f"/v1/climate/products/{product_id}", "product"
        )

    def _list_climate_suppliers(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params, credentials, "/v1/climate/suppliers", "suppliers"
        )

    def _get_climate_supplier(self, params: dict, credentials: dict) -> dict:
        supplier_id = _seg(params, "supplier_id")
        return self._get_resource(
            params, credentials, f"/v1/climate/suppliers/{supplier_id}", "supplier"
        )

    # -- Connect account management, balance settings --------------------------

    def _create_connected_account(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/accounts",
            "account",
            (
                "type",
                "country",
                "controller",
                "business_profile",
                "business_type",
                "capabilities",
                "company",
                "default_currency",
                "email",
                "external_account",
                "individual",
                "metadata",
                "settings",
                "tos_acceptance",
            ),
        )

    def _update_connected_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}",
            "account",
            (
                "business_profile",
                "business_type",
                "capabilities",
                "company",
                "default_currency",
                "email",
                "external_account",
                "individual",
                "metadata",
                "settings",
                "tos_acceptance",
            ),
            require_any=True,
        )

    def _delete_connected_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._delete_resource(
            params, credentials, f"/v1/accounts/{account_id}", "account"
        )

    def _reject_connected_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/reject",
            "account",
            required=("reason",),
        )

    def _unreject_connected_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params, credentials, f"/v1/accounts/{account_id}/unreject", "account"
        )

    def _list_account_capabilities(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        http, headers = self._http(params, credentials)
        resp = http.get_json(f"/v1/accounts/{account_id}/capabilities", headers=headers)
        return {"capabilities": resp.get("data", [])}

    def _get_account_capability(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        capability = _seg(params, "capability")
        return self._get_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/capabilities/{capability}",
            "capability",
        )

    def _update_account_capability(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        capability = _seg(params, "capability")
        return self._write_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/capabilities/{capability}",
            "capability",
            required=("requested",),
        )

    def _list_account_persons(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/persons",
            "persons",
            ranges=("relationship",),
        )

    def _get_account_person(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        person_id = _seg(params, "person_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/persons/{person_id}",
            "person",
        )

    def _create_account_person(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/persons",
            "person",
            (
                "first_name",
                "last_name",
                "email",
                "phone",
                "dob",
                "address",
                "relationship",
                "id_number",
                "ssn_last_4",
                "metadata",
            ),
        )

    def _update_account_person(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        person_id = _seg(params, "person_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/persons/{person_id}",
            "person",
            (
                "first_name",
                "last_name",
                "email",
                "phone",
                "dob",
                "address",
                "relationship",
                "id_number",
                "ssn_last_4",
                "metadata",
            ),
            require_any=True,
        )

    def _delete_account_person(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        person_id = _seg(params, "person_id")
        return self._delete_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/persons/{person_id}",
            "person",
        )

    def _list_external_accounts(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._list_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/external_accounts",
            "external_accounts",
            filters=("object",),
        )

    def _get_external_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        external_account_id = _seg(params, "external_account_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/external_accounts/{external_account_id}",
            "external_account",
        )

    def _create_external_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/external_accounts",
            "external_account",
            ("default_for_currency", "metadata"),
            required=("external_account",),
        )

    def _update_external_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        external_account_id = _seg(params, "external_account_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/external_accounts/{external_account_id}",
            "external_account",
            (
                "account_holder_name",
                "account_holder_type",
                "default_for_currency",
                "metadata",
            ),
            require_any=True,
        )

    def _delete_external_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        external_account_id = _seg(params, "external_account_id")
        return self._delete_resource(
            params,
            credentials,
            f"/v1/accounts/{account_id}/external_accounts/{external_account_id}",
            "external_account",
        )

    def _create_account_link(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/account_links",
            "account_link",
            ("refresh_url", "return_url", "collection_options"),
            required=("account", "type"),
        )

    def _create_login_link(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._write_resource(
            params, credentials, f"/v1/accounts/{account_id}/login_links", "login_link"
        )

    def _get_balance_settings(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            params, credentials, "/v1/balance_settings", "balance_settings"
        )

    def _update_balance_settings(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/balance_settings",
            "balance_settings",
            required=("payments",),
        )

    # -- v2 events and event destinations --------------------------------------

    def _v2_http(
        self, params: dict, credentials: dict, idempotent: bool = False
    ) -> tuple[HTTPClient, dict]:
        http, headers = self._http(params, credentials, idempotent=idempotent)
        headers["Stripe-Version"] = credentials.get("v2_api_version") or V2_API_VERSION
        return http, headers

    def _v2_list(
        self, params: dict, credentials: dict, path: str, key: str, query: dict
    ) -> dict:
        http, headers = self._v2_http(params, credentials)
        query = {**query, **self._limit_query(params)}
        if params.get("page"):
            query["page"] = params["page"]
        resp = http.get_json(path, params=query, headers=headers)
        return {
            key: resp.get("data", []),
            "next_page": _v2_page_token(resp.get("next_page_url")),
        }

    def _v2_send(
        self,
        params: dict,
        credentials: dict,
        method: str,
        path: str,
        body=None,
        idempotent: bool = False,
    ) -> dict:
        http, headers = self._v2_http(params, credentials, idempotent=idempotent)
        if body is None:
            return http.request(method, path, headers=headers).json()
        return http.request(method, path, json=body, headers=headers).json()

    def _list_v2_events(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        if params.get("object_id"):
            query["object_id"] = params["object_id"]
        if params.get("types"):
            query["types"] = list(params["types"])
        if params.get("created"):
            query.update(_form({"created": params["created"]}))
        return self._v2_list(params, credentials, "/v2/core/events", "events", query)

    def _get_v2_event(self, params: dict, credentials: dict) -> dict:
        event_id = _seg(params, "event_id")
        http, headers = self._v2_http(params, credentials)
        return {"event": http.get_json(f"/v2/core/events/{event_id}", headers=headers)}

    def _list_event_destinations(self, params: dict, credentials: dict) -> dict:
        query = {"include": list(params["include"])} if params.get("include") else {}
        result = self._v2_list(
            params,
            credentials,
            "/v2/core/event_destinations",
            "event_destinations",
            query,
        )
        result["event_destinations"] = [
            _drop_signing_secret(d) for d in result["event_destinations"]
        ]
        return result

    def _get_event_destination(self, params: dict, credentials: dict) -> dict:
        dest_id = _seg(params, "event_destination_id")
        http, headers = self._v2_http(params, credentials)
        query = {"include": list(params["include"])} if params.get("include") else {}
        resp = http.get_json(
            f"/v2/core/event_destinations/{dest_id}", params=query, headers=headers
        )
        return {"event_destination": _drop_signing_secret(resp)}

    def _create_event_destination(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            name: _required(params, name)
            for name in ("name", "type", "event_payload", "enabled_events")
        }
        for src in _EVENT_DESTINATION_FIELDS:
            if src in params:
                body[src] = params[src]
        _check_include(body)
        resp = self._v2_send(
            params, credentials, "POST", "/v2/core/event_destinations", body
        )
        return {"event_destination": _drop_signing_secret(resp)}

    def _update_event_destination(self, params: dict, credentials: dict) -> dict:
        dest_id = _seg(params, "event_destination_id")
        body = {
            src: params[src]
            for src in (
                "description",
                "enabled_events",
                "include",
                "metadata",
                "name",
                "webhook_endpoint",
            )
            if src in params
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "event_destination update requires a field"
            )
        _check_include(body)
        resp = self._v2_send(
            params, credentials, "POST", f"/v2/core/event_destinations/{dest_id}", body
        )
        return {"event_destination": _drop_signing_secret(resp)}

    def _delete_event_destination(self, params: dict, credentials: dict) -> dict:
        dest_id = _seg(params, "event_destination_id")
        resp = self._v2_send(
            params, credentials, "DELETE", f"/v2/core/event_destinations/{dest_id}"
        )
        return {"event_destination": resp}

    def _disable_event_destination(self, params: dict, credentials: dict) -> dict:
        dest_id = _seg(params, "event_destination_id")
        resp = self._v2_send(
            params,
            credentials,
            "POST",
            f"/v2/core/event_destinations/{dest_id}/disable",
            {},
        )
        return {"event_destination": _drop_signing_secret(resp)}

    def _enable_event_destination(self, params: dict, credentials: dict) -> dict:
        dest_id = _seg(params, "event_destination_id")
        resp = self._v2_send(
            params,
            credentials,
            "POST",
            f"/v2/core/event_destinations/{dest_id}/enable",
            {},
        )
        return {"event_destination": _drop_signing_secret(resp)}

    def _ping_event_destination(self, params: dict, credentials: dict) -> dict:
        dest_id = _seg(params, "event_destination_id")
        resp = self._v2_send(
            params,
            credentials,
            "POST",
            f"/v2/core/event_destinations/{dest_id}/ping",
            {},
        )
        return {"event": resp}

    # -- Test helpers ----------------------------------------------------------

    def _fund_test_customer_cash_balance(self, params: dict, credentials: dict) -> dict:
        customer_id = _seg(params, "customer_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/test_helpers/customers/{customer_id}/fund_cash_balance",
            "customer_cash_balance_transaction",
            ("reference",),
            required=("amount", "currency"),
            idempotent=True,
        )

    def _expire_test_refund(self, params: dict, credentials: dict) -> dict:
        refund_id = _seg(params, "refund_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/test_helpers/refunds/{refund_id}/expire",
            "refund",
        )

    def _present_test_terminal_payment_method(
        self, params: dict, credentials: dict
    ) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/test_helpers/terminal/readers/{reader_id}/present_payment_method",
            "reader",
            ("amount_tip", "card_present", "interac_present", "type"),
        )

    def _create_test_confirmation_token(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/test_helpers/confirmation_tokens",
            "confirmation_token",
            ("payment_method_options", "return_url", "setup_future_usage", "shipping"),
            required=("payment_method",),
        )

    # -- Legacy plans and subscription pause/migrate ---------------------------

    def _list_plans(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/plans",
            "plans",
            filters=("product",),
            flags=("active",),
            ranges=("created",),
        )

    def _get_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _seg(params, "plan_id")
        return self._get_resource(params, credentials, f"/v1/plans/{plan_id}", "plan")

    def _create_plan(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/plans",
            "plan",
            (
                "active",
                "amount",
                "amount_decimal",
                "billing_scheme",
                "id",
                "interval_count",
                "metadata",
                "meter",
                "nickname",
                "tiers",
                "tiers_mode",
                "transform_usage",
                "trial_period_days",
                "usage_type",
            ),
            required=("currency", "interval", "product"),
        )

    def _update_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _seg(params, "plan_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/plans/{plan_id}",
            "plan",
            ("active", "metadata", "nickname", "product", "trial_period_days"),
            require_any=True,
        )

    def _delete_plan(self, params: dict, credentials: dict) -> dict:
        plan_id = _seg(params, "plan_id")
        return self._delete_resource(
            params, credentials, f"/v1/plans/{plan_id}", "plan"
        )

    def _pause_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_id = _seg(params, "subscription_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/subscriptions/{subscription_id}/pause",
            "subscription",
            ("bill_for", "invoicing_behavior", "type"),
        )

    def _migrate_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_id = _seg(params, "subscription_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/subscriptions/{subscription_id}/migrate",
            "subscription",
            required=("billing_mode",),
        )

    # -- Terminal onboarding links and input test helpers ---------------------

    def _create_terminal_onboarding_link(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/terminal/onboarding_links",
            "onboarding_link",
            ("on_behalf_of",),
            required=("link_options", "link_type"),
        )

    def _succeed_test_terminal_input_collection(
        self, params: dict, credentials: dict
    ) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/test_helpers/terminal/readers/{reader_id}/succeed_input_collection",
            "reader",
            ("skip_non_required_inputs",),
        )

    def _timeout_test_terminal_input_collection(
        self, params: dict, credentials: dict
    ) -> dict:
        reader_id = _seg(params, "reader_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/test_helpers/terminal/readers/{reader_id}/timeout_input_collection",
            "reader",
        )

    # -- Payment Records -------------------------------------------------------

    def _list_payment_records(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/v1/payment_records",
            "payment_records",
            filters=("created_after", "created_before"),
        )

    def _get_payment_record(self, params: dict, credentials: dict) -> dict:
        payment_record_id = _seg(params, "payment_record_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/payment_records/{payment_record_id}",
            "payment_record",
        )

    def _report_payment(self, params: dict, credentials: dict) -> dict:
        return self._write_resource(
            params,
            credentials,
            "/v1/payment_records/report_payment",
            "payment_record",
            (
                "canceled",
                "customer_details",
                "customer_presence",
                "description",
                "failed",
                "guaranteed",
                "metadata",
                "outcome",
                "shipping_details",
            ),
            required=(
                "amount_requested",
                "initiated_at",
                "payment_method_details",
                "processor_details",
            ),
            idempotent=True,
        )

    def _report_payment_attempt(self, params: dict, credentials: dict) -> dict:
        payment_record_id = _seg(params, "payment_record_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_records/{payment_record_id}/report_payment_attempt",
            "payment_record",
            (
                "canceled",
                "description",
                "failed",
                "guaranteed",
                "metadata",
                "outcome",
                "payment_method_details",
                "shipping_details",
            ),
            required=("initiated_at",),
            idempotent=True,
        )

    def _report_payment_attempt_canceled(self, params: dict, credentials: dict) -> dict:
        payment_record_id = _seg(params, "payment_record_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_records/{payment_record_id}/report_payment_attempt_canceled",
            "payment_record",
            ("metadata",),
            required=("canceled_at",),
        )

    def _report_payment_attempt_failed(self, params: dict, credentials: dict) -> dict:
        payment_record_id = _seg(params, "payment_record_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_records/{payment_record_id}/report_payment_attempt_failed",
            "payment_record",
            ("metadata",),
            required=("failed_at",),
        )

    def _report_payment_attempt_guaranteed(
        self, params: dict, credentials: dict
    ) -> dict:
        payment_record_id = _seg(params, "payment_record_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_records/{payment_record_id}/report_payment_attempt_guaranteed",
            "payment_record",
            ("metadata",),
            required=("guaranteed_at",),
        )

    def _report_payment_attempt_informational(
        self, params: dict, credentials: dict
    ) -> dict:
        payment_record_id = _seg(params, "payment_record_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_records/{payment_record_id}/report_payment_attempt_informational",
            "payment_record",
            ("customer_details", "description", "metadata", "shipping_details"),
            require_any=True,
        )

    def _report_payment_refund(self, params: dict, credentials: dict) -> dict:
        payment_record_id = _seg(params, "payment_record_id")
        return self._write_resource(
            params,
            credentials,
            f"/v1/payment_records/{payment_record_id}/report_refund",
            "payment_record",
            ("amount", "initiated_at", "metadata", "refunded"),
            required=("outcome", "processor_details"),
            idempotent=True,
        )

    def _list_payment_attempt_records(self, params: dict, credentials: dict) -> dict:
        _required(params, "payment_record")
        return self._list_resource(
            {k: v for k, v in params.items() if k != "ending_before"},
            credentials,
            "/v1/payment_attempt_records",
            "payment_attempt_records",
            filters=("payment_record",),
        )

    def _get_payment_attempt_record(self, params: dict, credentials: dict) -> dict:
        payment_attempt_record_id = _seg(params, "payment_attempt_record_id")
        return self._get_resource(
            params,
            credentials,
            f"/v1/payment_attempt_records/{payment_attempt_record_id}",
            "payment_attempt_record",
        )

    # -- Accounts v2 -----------------------------------------------------------

    def _v2_write(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        fields: tuple = (),
        required: tuple = (),
        require_any: bool = False,
    ) -> dict:
        body: dict = {name: _required(params, name) for name in required}
        for src in fields:
            if src in params:
                body[src] = params[src]
        if require_any and not body:
            raise ExecutionError(BAD_REQUEST, f"{key} update requires a field")
        return {key: self._v2_send(params, credentials, "POST", path, body)}

    def _list_v2_accounts(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        if params.get("applied_configurations"):
            query["applied_configurations"] = list(params["applied_configurations"])
        if "closed" in params:
            query["closed"] = "true" if params["closed"] else "false"
        return self._v2_list(
            params, credentials, "/v2/core/accounts", "accounts", query
        )

    def _get_v2_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        http, headers = self._v2_http(params, credentials)
        query = {"include": list(params["include"])} if params.get("include") else {}
        resp = http.get_json(
            f"/v2/core/accounts/{account_id}", params=query, headers=headers
        )
        return {"account": resp}

    def _create_v2_account(self, params: dict, credentials: dict) -> dict:
        return self._v2_write(
            params, credentials, "/v2/core/accounts", "account", _V2_ACCOUNT_FIELDS
        )

    def _update_v2_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._v2_write(
            params,
            credentials,
            f"/v2/core/accounts/{account_id}",
            "account",
            _V2_ACCOUNT_FIELDS,
            require_any=True,
        )

    def _close_v2_account(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._v2_write(
            params,
            credentials,
            f"/v2/core/accounts/{account_id}/close",
            "account",
            ("applied_configurations",),
        )

    def _list_v2_account_persons(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._v2_list(
            params,
            credentials,
            f"/v2/core/accounts/{account_id}/persons",
            "persons",
            {},
        )

    def _get_v2_account_person(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        person_id = _seg(params, "person_id")
        http, headers = self._v2_http(params, credentials)
        resp = http.get_json(
            f"/v2/core/accounts/{account_id}/persons/{person_id}", headers=headers
        )
        return {"person": resp}

    def _create_v2_account_person(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        return self._v2_write(
            params,
            credentials,
            f"/v2/core/accounts/{account_id}/persons",
            "person",
            _V2_PERSON_FIELDS,
        )

    def _update_v2_account_person(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        person_id = _seg(params, "person_id")
        return self._v2_write(
            params,
            credentials,
            f"/v2/core/accounts/{account_id}/persons/{person_id}",
            "person",
            _V2_PERSON_FIELDS,
            require_any=True,
        )

    def _delete_v2_account_person(self, params: dict, credentials: dict) -> dict:
        account_id = _seg(params, "account_id")
        person_id = _seg(params, "person_id")
        resp = self._v2_send(
            params,
            credentials,
            "DELETE",
            f"/v2/core/accounts/{account_id}/persons/{person_id}",
        )
        return {"person": resp}

    def _create_v2_account_link(self, params: dict, credentials: dict) -> dict:
        return self._v2_write(
            params,
            credentials,
            "/v2/core/account_links",
            "account_link",
            required=("account", "use_case"),
        )

    # -- v2 billing meter events -----------------------------------------------

    def _create_v2_billing_meter_event(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            name: _required(params, name) for name in ("event_name", "payload")
        }
        for src in ("identifier", "timestamp"):
            if src in params:
                body[src] = params[src]
        resp = self._v2_send(
            params,
            credentials,
            "POST",
            "/v2/billing/meter_events",
            body,
            idempotent=True,
        )
        return {"meter_event": resp}

    def _create_v2_billing_meter_event_adjustment(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {
            name: _required(params, name) for name in ("event_name", "type", "cancel")
        }
        resp = self._v2_send(
            params,
            credentials,
            "POST",
            "/v2/billing/meter_event_adjustments",
            body,
            idempotent=True,
        )
        return {"meter_event_adjustment": resp}

    # -- Webhook verification (no network call) -----------------------------

    def _verify_webhook(self, params: dict, credentials: dict) -> dict:
        secret = credentials.get("webhook_secret") or params.get("webhook_secret")
        if not secret:
            raise ExecutionError(BAD_REQUEST, "missing webhook_secret")
        body = _required(params, "payload")
        sig = _required(params, "signature_header")
        tolerance = float(params.get("tolerance", 300))
        valid = verify_stripe(secret, body, sig, tolerance=tolerance)
        return {"valid": bool(valid)}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _idempotency_key(params: dict) -> str:
    """Dedup token for money movers; generated when the caller omits one."""
    key = params.get("idempotency_key")
    if key is None:
        return str(uuid.uuid4())
    if not isinstance(key, str) or not key:
        raise ExecutionError(BAD_REQUEST, "idempotency_key must be a non-empty string")
    if len(key) > IDEMPOTENCY_KEY_MAX:
        raise ExecutionError(
            BAD_REQUEST, f"idempotency_key exceeds {IDEMPOTENCY_KEY_MAX} chars"
        )
    return key


def _require_one_of(params: dict, *names: str) -> None:
    if not any(params.get(n) not in (None, "", []) for n in names):
        raise ExecutionError(BAD_REQUEST, f"one of {', '.join(names)} is required")


def _seg(params: dict, name: str) -> str:
    """Required ID param, percent-encoded so it stays one path segment."""
    value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return quote(value, safe="")


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _form(d: Any, prefix: str = "") -> dict:
    """Flatten a dict (with nested dicts and lists) into Stripe's bracketed form."""
    out: dict[str, str] = {}
    if isinstance(d, dict):
        for k, v in d.items():
            key = f"{prefix}[{k}]" if prefix else k
            out.update(_form(v, key))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            key = f"{prefix}[{i}]"
            out.update(_form(v, key))
    elif d is None:
        pass
    elif isinstance(d, bool):
        out[prefix] = "true" if d else "false"
    else:
        out[prefix] = str(d)
    return out


def _pmc_body(params: dict, fields: tuple) -> dict:
    """Top-level fields plus per-payment-method settings keyed by method type."""
    body = {name: params[name] for name in fields if name in params}
    methods = params.get("payment_methods") or {}
    if not isinstance(methods, dict):
        raise ExecutionError(BAD_REQUEST, "payment_methods must be an object")
    for method, settings in methods.items():
        if method in body or method in ("active", "name", "parent", "expand"):
            raise ExecutionError(BAD_REQUEST, f"invalid payment method: {method}")
        body[method] = settings
    return body


_EVENT_DESTINATION_FIELDS = (
    "amazon_eventbridge",
    "azure_event_grid",
    "description",
    "events_from",
    "include",
    "metadata",
    "snapshot_api_version",
    "webhook_endpoint",
)


def _v2_page_token(next_page_url: str | None) -> str | None:
    if not next_page_url:
        return None
    values = parse_qs(urlsplit(next_page_url).query).get("page")
    return values[0] if values else None


def _check_include(body: dict) -> None:
    if any(item != "webhook_endpoint.url" for item in body.get("include") or []):
        raise ExecutionError(BAD_REQUEST, "include only accepts webhook_endpoint.url")


def _drop_webhook_secret(endpoint: Any) -> Any:
    # secret: the webhook endpoint's whsec_ signing secret
    return scrub.drop(endpoint, ["secret"])


def _drop_client_secret(session: Any) -> Any:
    # client_secret: the Stripe.js credential for an Identity or FC session
    return scrub.drop(session, ["client_secret"])


def _drop_signing_secret(destination: Any) -> Any:
    if not isinstance(destination, dict):
        return destination
    endpoint = destination.get("webhook_endpoint")
    if not isinstance(endpoint, dict):
        return destination
    # webhook_endpoint.signing_secret: the destination's whsec_ signing secret
    return {**destination, "webhook_endpoint": scrub.drop(endpoint, ["signing_secret"])}


_V2_ACCOUNT_FIELDS = (
    "account_token",
    "configuration",
    "contact_email",
    "contact_phone",
    "dashboard",
    "defaults",
    "display_name",
    "identity",
    "include",
    "metadata",
)

_V2_PERSON_FIELDS = (
    "additional_addresses",
    "additional_names",
    "additional_terms_of_service",
    "address",
    "date_of_birth",
    "documents",
    "email",
    "given_name",
    "id_numbers",
    "legal_gender",
    "metadata",
    "nationalities",
    "person_token",
    "phone",
    "political_exposure",
    "relationship",
    "script_addresses",
    "script_names",
    "surname",
)
