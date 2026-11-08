"""Stripe capability declarations.

Stripe Connect's authorize endpoint accepts only two scopes: read_only and
read_write. Granular splits (charge, refund, webhook) aren't part of the
OAuth grammar — finer-grained restrictions live on restricted API keys
issued from the dashboard.
"""

SCOPE_STRIPE_READ_ONLY = "read_only"
SCOPE_STRIPE_READ_WRITE = "read_write"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_STRIPE_READ_ONLY,
        "label": "View Stripe payments, customers, billing, payouts, Connect accounts and reports",
        "capabilities": [
            "stripe.list_charges",
            "stripe.get_charge",
            "stripe.list_payment_intents",
            "stripe.get_payment_intent",
            "stripe.list_customers",
            "stripe.get_customer",
            "stripe.list_subscriptions",
            "stripe.get_subscription",
            "stripe.list_invoices",
            "stripe.get_invoice",
            "stripe.list_invoice_items",
            "stripe.list_refunds",
            "stripe.get_refund",
            "stripe.list_disputes",
            "stripe.get_dispute",
            "stripe.list_payouts",
            "stripe.get_payout",
            "stripe.list_balance_transactions",
            "stripe.get_balance",
            "stripe.list_products",
            "stripe.get_product",
            "stripe.list_prices",
            "stripe.get_price",
            "stripe.list_checkout_sessions",
            "stripe.list_payment_methods",
            "stripe.get_payment_method",
            "stripe.list_setup_intents",
            "stripe.list_events",
            "stripe.get_event",
            "stripe.verify_webhook",
            "stripe.search_charges",
            "stripe.search_payment_intents",
            "stripe.get_setup_intent",
            "stripe.list_setup_attempts",
            "stripe.get_customer_payment_method",
            "stripe.get_mandate",
            "stripe.get_confirmation_token",
            "stripe.list_payment_method_domains",
            "stripe.get_payment_method_domain",
            "stripe.search_customers",
            "stripe.list_customer_balance_transactions",
            "stripe.get_customer_balance_transaction",
            "stripe.get_customer_cash_balance",
            "stripe.list_customer_cash_balance_transactions",
            "stripe.get_customer_cash_balance_transaction",
            "stripe.list_customer_tax_ids",
            "stripe.get_customer_tax_id",
            "stripe.search_subscriptions",
            "stripe.list_subscription_items",
            "stripe.get_subscription_item",
            "stripe.list_subscription_schedules",
            "stripe.get_subscription_schedule",
            "stripe.search_invoices",
            "stripe.list_invoice_lines",
            "stripe.list_invoice_payments",
            "stripe.get_invoice_payment",
            "stripe.get_invoice_item",
            "stripe.list_credit_notes",
            "stripe.get_credit_note",
            "stripe.preview_credit_note",
            "stripe.list_credit_note_lines",
            "stripe.list_credit_note_preview_lines",
            "stripe.list_quotes",
            "stripe.get_quote",
            "stripe.list_quote_line_items",
            "stripe.list_quote_upfront_line_items",
            "stripe.search_products",
            "stripe.list_product_features",
            "stripe.get_product_feature",
            "stripe.search_prices",
            "stripe.list_coupons",
            "stripe.get_coupon",
            "stripe.list_promotion_codes",
            "stripe.get_promotion_code",
            "stripe.list_tax_rates",
            "stripe.get_tax_rate",
            "stripe.list_tax_codes",
            "stripe.get_tax_code",
            "stripe.list_shipping_rates",
            "stripe.get_shipping_rate",
            "stripe.get_checkout_session",
            "stripe.list_checkout_session_line_items",
            "stripe.list_payment_links",
            "stripe.get_payment_link",
            "stripe.list_payment_link_line_items",
            "stripe.list_billing_portal_configurations",
            "stripe.list_billing_feedback_options",
            "stripe.get_billing_feedback_option",
            "stripe.get_billing_portal_configuration",
            "stripe.get_balance_transaction",
            "stripe.list_transfers",
            "stripe.get_transfer",
            "stripe.list_transfer_reversals",
            "stripe.get_transfer_reversal",
            "stripe.list_application_fees",
            "stripe.get_application_fee",
            "stripe.list_application_fee_refunds",
            "stripe.get_application_fee_refund",
            "stripe.list_topups",
            "stripe.get_topup",
            "stripe.get_account",
            "stripe.list_connected_accounts",
            "stripe.get_connected_account",
            "stripe.list_country_specs",
            "stripe.get_country_spec",
            "stripe.list_early_fraud_warnings",
            "stripe.get_early_fraud_warning",
            "stripe.list_reviews",
            "stripe.get_review",
            "stripe.list_value_lists",
            "stripe.get_value_list",
            "stripe.list_value_list_items",
            "stripe.get_value_list_item",
            "stripe.list_webhook_endpoints",
            "stripe.get_webhook_endpoint",
            "stripe.list_files",
            "stripe.get_file",
            "stripe.list_file_links",
            "stripe.get_file_link",
            "stripe.list_billing_meters",
            "stripe.get_billing_meter",
            "stripe.list_billing_meter_event_summaries",
            "stripe.list_billing_credit_grants",
            "stripe.get_billing_credit_grant",
            "stripe.get_billing_credit_balance_summary",
            "stripe.list_billing_credit_balance_transactions",
            "stripe.get_billing_credit_balance_transaction",
            "stripe.list_billing_alerts",
            "stripe.get_billing_alert",
            "stripe.list_test_clocks",
            "stripe.get_test_clock",
            "stripe.list_entitlement_features",
            "stripe.get_entitlement_feature",
            "stripe.list_active_entitlements",
            "stripe.get_active_entitlement",
            "stripe.list_invoice_rendering_templates",
            "stripe.get_invoice_rendering_template",
            "stripe.list_payment_method_configurations",
            "stripe.get_payment_method_configuration",
            "stripe.list_payment_intent_amount_details_line_items",
            "stripe.get_tax_calculation",
            "stripe.list_tax_calculation_line_items",
            "stripe.get_tax_transaction",
            "stripe.list_tax_transaction_line_items",
            "stripe.list_tax_registrations",
            "stripe.get_tax_registration",
            "stripe.list_tax_locations",
            "stripe.get_tax_location",
            "stripe.get_tax_settings",
            "stripe.list_tax_ids",
            "stripe.get_tax_id",
            "stripe.list_identity_verification_sessions",
            "stripe.get_identity_verification_session",
            "stripe.list_identity_verification_reports",
            "stripe.get_identity_verification_report",
            "stripe.list_report_types",
            "stripe.get_report_type",
            "stripe.list_report_runs",
            "stripe.get_report_run",
            "stripe.list_scheduled_query_runs",
            "stripe.get_scheduled_query_run",
            "stripe.list_terminal_locations",
            "stripe.get_terminal_location",
            "stripe.list_terminal_readers",
            "stripe.get_terminal_reader",
            "stripe.list_terminal_configurations",
            "stripe.get_terminal_configuration",
            "stripe.list_financial_connections_accounts",
            "stripe.get_financial_connections_account",
            "stripe.list_financial_connections_account_owners",
            "stripe.list_financial_connections_transactions",
            "stripe.get_financial_connections_transaction",
            "stripe.get_financial_connections_session",
            "stripe.list_climate_orders",
            "stripe.get_climate_order",
            "stripe.list_climate_products",
            "stripe.get_climate_product",
            "stripe.list_climate_suppliers",
            "stripe.get_climate_supplier",
            "stripe.list_account_capabilities",
            "stripe.get_account_capability",
            "stripe.list_account_persons",
            "stripe.get_account_person",
            "stripe.list_external_accounts",
            "stripe.get_external_account",
            "stripe.get_balance_settings",
            "stripe.list_v2_events",
            "stripe.get_v2_event",
            "stripe.list_event_destinations",
            "stripe.get_event_destination",
            "stripe.list_plans",
            "stripe.get_plan",
            "stripe.list_payment_records",
            "stripe.get_payment_record",
            "stripe.list_payment_attempt_records",
            "stripe.get_payment_attempt_record",
            "stripe.list_v2_accounts",
            "stripe.get_v2_account",
            "stripe.list_v2_account_persons",
            "stripe.get_v2_account_person",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_STRIPE_READ_WRITE,
        "label": "Create, change and delete Stripe objects, move money, and manage Connect accounts",
        "capabilities": [
            "stripe.create_payment_intent",
            "stripe.confirm_payment_intent",
            "stripe.cancel_payment_intent",
            "stripe.create_customer",
            "stripe.update_customer",
            "stripe.cancel_subscription",
            "stripe.create_invoice",
            "stripe.finalize_invoice",
            "stripe.create_refund",
            "stripe.create_payout",
            "stripe.create_transfer",
            "stripe.submit_dispute_evidence",
            "stripe.create_checkout_session",
            "stripe.create_setup_intent",
            "stripe.update_charge",
            "stripe.capture_charge",
            "stripe.update_payment_intent",
            "stripe.capture_payment_intent",
            "stripe.increment_payment_intent_authorization",
            "stripe.apply_payment_intent_customer_balance",
            "stripe.verify_payment_intent_microdeposits",
            "stripe.update_setup_intent",
            "stripe.confirm_setup_intent",
            "stripe.cancel_setup_intent",
            "stripe.verify_setup_intent_microdeposits",
            "stripe.attach_payment_method",
            "stripe.detach_payment_method",
            "stripe.update_payment_method",
            "stripe.update_refund",
            "stripe.cancel_refund",
            "stripe.create_payment_method_domain",
            "stripe.update_payment_method_domain",
            "stripe.validate_payment_method_domain",
            "stripe.delete_customer",
            "stripe.create_customer_balance_transaction",
            "stripe.update_customer_balance_transaction",
            "stripe.update_customer_cash_balance",
            "stripe.create_customer_funding_instructions",
            "stripe.create_customer_tax_id",
            "stripe.delete_customer_tax_id",
            "stripe.delete_customer_discount",
            "stripe.create_subscription",
            "stripe.update_subscription",
            "stripe.resume_subscription",
            "stripe.delete_subscription_discount",
            "stripe.create_subscription_item",
            "stripe.update_subscription_item",
            "stripe.delete_subscription_item",
            "stripe.create_subscription_schedule",
            "stripe.update_subscription_schedule",
            "stripe.cancel_subscription_schedule",
            "stripe.release_subscription_schedule",
            "stripe.update_invoice",
            "stripe.delete_invoice",
            "stripe.pay_invoice",
            "stripe.send_invoice",
            "stripe.void_invoice",
            "stripe.mark_invoice_uncollectible",
            "stripe.create_invoice_preview",
            "stripe.add_invoice_lines",
            "stripe.update_invoice_lines",
            "stripe.remove_invoice_lines",
            "stripe.create_invoice_item",
            "stripe.update_invoice_item",
            "stripe.delete_invoice_item",
            "stripe.create_credit_note",
            "stripe.update_credit_note",
            "stripe.void_credit_note",
            "stripe.create_quote",
            "stripe.update_quote",
            "stripe.finalize_quote",
            "stripe.accept_quote",
            "stripe.cancel_quote",
            "stripe.create_product",
            "stripe.update_product",
            "stripe.delete_product",
            "stripe.create_product_feature",
            "stripe.delete_product_feature",
            "stripe.create_price",
            "stripe.update_price",
            "stripe.create_coupon",
            "stripe.update_coupon",
            "stripe.delete_coupon",
            "stripe.create_promotion_code",
            "stripe.update_promotion_code",
            "stripe.create_tax_rate",
            "stripe.update_tax_rate",
            "stripe.create_shipping_rate",
            "stripe.update_shipping_rate",
            "stripe.update_checkout_session",
            "stripe.expire_checkout_session",
            "stripe.create_payment_link",
            "stripe.update_payment_link",
            "stripe.create_billing_portal_session",
            "stripe.create_billing_portal_configuration",
            "stripe.update_billing_portal_configuration",
            "stripe.create_billing_feedback_option",
            "stripe.update_billing_feedback_option",
            "stripe.deactivate_billing_feedback_option",
            "stripe.update_payout",
            "stripe.cancel_payout",
            "stripe.reverse_payout",
            "stripe.update_transfer",
            "stripe.create_transfer_reversal",
            "stripe.update_transfer_reversal",
            "stripe.create_application_fee_refund",
            "stripe.update_application_fee_refund",
            "stripe.create_topup",
            "stripe.update_topup",
            "stripe.cancel_topup",
            "stripe.close_dispute",
            "stripe.approve_review",
            "stripe.create_value_list",
            "stripe.update_value_list",
            "stripe.delete_value_list",
            "stripe.create_value_list_item",
            "stripe.delete_value_list_item",
            "stripe.create_webhook_endpoint",
            "stripe.update_webhook_endpoint",
            "stripe.delete_webhook_endpoint",
            "stripe.create_file_link",
            "stripe.update_file_link",
            "stripe.create_billing_meter",
            "stripe.update_billing_meter",
            "stripe.deactivate_billing_meter",
            "stripe.reactivate_billing_meter",
            "stripe.create_billing_meter_event",
            "stripe.create_billing_meter_event_adjustment",
            "stripe.create_billing_credit_grant",
            "stripe.update_billing_credit_grant",
            "stripe.expire_billing_credit_grant",
            "stripe.void_billing_credit_grant",
            "stripe.create_billing_alert",
            "stripe.activate_billing_alert",
            "stripe.deactivate_billing_alert",
            "stripe.archive_billing_alert",
            "stripe.create_test_clock",
            "stripe.advance_test_clock",
            "stripe.delete_test_clock",
            "stripe.create_entitlement_feature",
            "stripe.update_entitlement_feature",
            "stripe.archive_invoice_rendering_template",
            "stripe.unarchive_invoice_rendering_template",
            "stripe.update_invoice_line",
            "stripe.attach_invoice_payment",
            "stripe.create_payment_method_configuration",
            "stripe.update_payment_method_configuration",
            "stripe.create_tax_calculation",
            "stripe.create_tax_transaction_from_calculation",
            "stripe.create_tax_transaction_reversal",
            "stripe.create_tax_registration",
            "stripe.update_tax_registration",
            "stripe.create_tax_location",
            "stripe.update_tax_settings",
            "stripe.create_tax_id",
            "stripe.delete_tax_id",
            "stripe.create_identity_verification_session",
            "stripe.update_identity_verification_session",
            "stripe.cancel_identity_verification_session",
            "stripe.redact_identity_verification_session",
            "stripe.create_report_run",
            "stripe.create_terminal_location",
            "stripe.update_terminal_location",
            "stripe.delete_terminal_location",
            "stripe.create_terminal_reader",
            "stripe.update_terminal_reader",
            "stripe.delete_terminal_reader",
            "stripe.process_terminal_payment_intent",
            "stripe.process_terminal_setup_intent",
            "stripe.collect_terminal_payment_method",
            "stripe.confirm_terminal_payment_intent",
            "stripe.refund_terminal_payment",
            "stripe.set_terminal_reader_display",
            "stripe.collect_terminal_inputs",
            "stripe.cancel_terminal_reader_action",
            "stripe.create_terminal_configuration",
            "stripe.update_terminal_configuration",
            "stripe.delete_terminal_configuration",
            "stripe.disconnect_financial_connections_account",
            "stripe.refresh_financial_connections_account",
            "stripe.subscribe_financial_connections_account",
            "stripe.unsubscribe_financial_connections_account",
            "stripe.create_climate_order",
            "stripe.update_climate_order",
            "stripe.cancel_climate_order",
            "stripe.create_connected_account",
            "stripe.update_connected_account",
            "stripe.delete_connected_account",
            "stripe.reject_connected_account",
            "stripe.unreject_connected_account",
            "stripe.update_account_capability",
            "stripe.create_account_person",
            "stripe.update_account_person",
            "stripe.delete_account_person",
            "stripe.create_external_account",
            "stripe.update_external_account",
            "stripe.delete_external_account",
            "stripe.create_account_link",
            "stripe.create_login_link",
            "stripe.update_balance_settings",
            "stripe.create_event_destination",
            "stripe.update_event_destination",
            "stripe.delete_event_destination",
            "stripe.disable_event_destination",
            "stripe.enable_event_destination",
            "stripe.ping_event_destination",
            "stripe.fund_test_customer_cash_balance",
            "stripe.expire_test_refund",
            "stripe.present_test_terminal_payment_method",
            "stripe.create_test_confirmation_token",
            "stripe.create_plan",
            "stripe.update_plan",
            "stripe.delete_plan",
            "stripe.pause_subscription",
            "stripe.migrate_subscription",
            "stripe.create_terminal_onboarding_link",
            "stripe.succeed_test_terminal_input_collection",
            "stripe.timeout_test_terminal_input_collection",
            "stripe.report_payment",
            "stripe.report_payment_attempt",
            "stripe.report_payment_attempt_canceled",
            "stripe.report_payment_attempt_failed",
            "stripe.report_payment_attempt_guaranteed",
            "stripe.report_payment_attempt_informational",
            "stripe.report_payment_refund",
            "stripe.create_v2_account",
            "stripe.update_v2_account",
            "stripe.close_v2_account",
            "stripe.create_v2_account_person",
            "stripe.update_v2_account_person",
            "stripe.delete_v2_account_person",
            "stripe.create_v2_account_link",
            "stripe.create_v2_billing_meter_event",
            "stripe.create_v2_billing_meter_event_adjustment",
        ],
        "default": False,
    },
]


_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 10,
    "description": "Max results per page, 1 to 100.",
}
_PAGING = {
    "limit": _LIMIT,
    "starting_after": {
        "type": "string",
        "description": "Last object ID from the previous page, to fetch the next page.",
    },
    "ending_before": {
        "type": "string",
        "description": "First object ID from the current page, to fetch the page before it.",
    },
}
_CREATED = {
    "type": "object",
    "description": "Creation time filter with gt, gte, lt or lte Unix timestamps.",
}
_METADATA = {
    "type": "object",
    "description": "Key-value pairs to store on the object; send an empty value to unset a key.",
}
_IDEMPOTENCY_KEY = {
    "type": "string",
    "description": "Dedup token; UUID4 auto-generated when omitted. Max 255 chars.",
    "maxLength": 255,
}
_RETRY_KEY = {
    "type": "string",
    "description": "Optional dedup token that makes retries safe. Max 255 chars.",
    "maxLength": 255,
}


def _s(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _i(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _b(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _o(description: str) -> dict:
    return {"type": "object", "description": description}


def _a(description: str, item_type: str = "object") -> dict:
    return {"type": "array", "items": {"type": item_type}, "description": description}


def _ref(target: str, description: str) -> dict:
    return {"type": "string", "description": description, "x-enum-from": target}


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    required: tuple = (),
    destructive: bool = False,
) -> dict:
    cap: dict = {
        "capability_id": capability_id,
        "provider": "stripe",
        "description": description,
    }
    if destructive:
        cap["destructive"] = True
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(required)
    cap["parameter_schema"] = schema
    cap["required_scopes"] = []
    cap["scope_options"] = _SCOPE_OPTIONS
    return cap


def _list_cap(
    capability_id: str,
    description: str,
    properties: dict | None = None,
    required: tuple = (),
) -> dict:
    return _cap(capability_id, description, {**(properties or {}), **_PAGING}, required)


def _search_cap(capability_id: str, description: str, example: str) -> dict:
    return _cap(
        capability_id,
        description,
        {
            "query": _s(f"Stripe search query language, e.g. {example}"),
            "limit": _LIMIT,
            "page": _s("next_page token from a previous search result."),
        },
        ("query",),
    )


CAPABILITIES = [
    {
        "capability_id": "stripe.list_charges",
        "provider": "stripe",
        "description": "List recent charges",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "starting_after": {"type": "string"},
                "ending_before": {"type": "string"},
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_charge",
        "provider": "stripe",
        "description": "Fetch a single charge",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "charge_id": {"type": "string", "x-enum-from": "stripe.list_charges"},
            },
            "required": ["charge_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.create_payment_intent",
        "provider": "stripe",
        "description": "Create a PaymentIntent",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "amount": {
                    "type": "integer",
                    "description": "Smallest currency unit, e.g. cents",
                },
                "currency": {"type": "string"},
                "customer": {
                    "type": "string",
                    "x-enum-from": "stripe.list_customers",
                },
                "description": {"type": "string"},
                "receipt_email": {"type": "string"},
                "statement_descriptor": {"type": "string"},
                "automatic_payment_methods": {"type": "object"},
                "payment_method": {"type": "string"},
                "metadata": {"type": "object"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["amount", "currency"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_payment_intent",
        "provider": "stripe",
        "description": "Fetch a single PaymentIntent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payment_intent_id": {
                    "type": "string",
                    "x-enum-from": "stripe.list_payment_intents",
                },
            },
            "required": ["payment_intent_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_payment_intents",
        "provider": "stripe",
        "description": "List PaymentIntents",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.confirm_payment_intent",
        "provider": "stripe",
        "description": "Confirm a PaymentIntent",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payment_intent_id": {
                    "type": "string",
                    "x-enum-from": "stripe.list_payment_intents",
                },
                "payment_method": {"type": "string"},
                "return_url": {"type": "string"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["payment_intent_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.cancel_payment_intent",
        "provider": "stripe",
        "description": "Cancel a PaymentIntent",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payment_intent_id": {
                    "type": "string",
                    "x-enum-from": "stripe.list_payment_intents",
                },
                "cancellation_reason": {"type": "string"},
            },
            "required": ["payment_intent_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_customers",
        "provider": "stripe",
        "description": "List customers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "email": {"type": "string"},
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_customer",
        "provider": "stripe",
        "description": "Fetch a single customer",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "x-enum-from": "stripe.list_customers",
                },
            },
            "required": ["customer_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.create_customer",
        "provider": "stripe",
        "description": "Create a customer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {"type": "string"},
                "name": {"type": "string"},
                "phone": {"type": "string"},
                "description": {"type": "string"},
                "metadata": {"type": "object"},
                "address": {"type": "object"},
                "idempotency_key": {"type": "string"},
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.update_customer",
        "provider": "stripe",
        "description": "Update a customer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "x-enum-from": "stripe.list_customers",
                },
                "email": {"type": "string"},
                "name": {"type": "string"},
                "phone": {"type": "string"},
                "description": {"type": "string"},
                "metadata": {"type": "object"},
                "address": {"type": "object"},
            },
            "required": ["customer_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_subscriptions",
        "provider": "stripe",
        "description": "List subscriptions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "status": {"type": "string"},
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_subscription",
        "provider": "stripe",
        "description": "Fetch a single subscription",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "x-enum-from": "stripe.list_subscriptions",
                },
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.cancel_subscription",
        "provider": "stripe",
        "description": "Cancel a subscription",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "x-enum-from": "stripe.list_subscriptions",
                },
                "invoice_now": {"type": "boolean"},
                "prorate": {"type": "boolean"},
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_invoices",
        "provider": "stripe",
        "description": "List invoices",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "status": {"type": "string"},
                "subscription": {
                    "type": "string",
                    "x-enum-from": "stripe.list_subscriptions",
                },
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_invoice",
        "provider": "stripe",
        "description": "Fetch a single invoice",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invoice_id": {"type": "string", "x-enum-from": "stripe.list_invoices"},
            },
            "required": ["invoice_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.create_invoice",
        "provider": "stripe",
        "description": "Create a draft invoice",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "description": {"type": "string"},
                "metadata": {"type": "object"},
                "auto_advance": {"type": "boolean"},
                "collection_method": {"type": "string"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["customer"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.finalize_invoice",
        "provider": "stripe",
        "description": "Finalize a draft invoice",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invoice_id": {"type": "string", "x-enum-from": "stripe.list_invoices"},
                "auto_advance": {"type": "boolean"},
            },
            "required": ["invoice_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_invoice_items",
        "provider": "stripe",
        "description": "List invoice line items",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invoice": {"type": "string", "x-enum-from": "stripe.list_invoices"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "starting_after": {"type": "string"},
            },
            "required": ["invoice"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.create_refund",
        "provider": "stripe",
        "description": "Refund a charge or PaymentIntent",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "charge": {"type": "string", "x-enum-from": "stripe.list_charges"},
                "payment_intent": {
                    "type": "string",
                    "x-enum-from": "stripe.list_payment_intents",
                },
                "amount": {"type": "integer"},
                "reason": {
                    "type": "string",
                    "enum": ["duplicate", "fraudulent", "requested_by_customer"],
                },
                "metadata": {"type": "object"},
                "idempotency_key": {"type": "string"},
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_refunds",
        "provider": "stripe",
        "description": "List refunds",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "charge": {"type": "string", "x-enum-from": "stripe.list_charges"},
                "payment_intent": {
                    "type": "string",
                    "x-enum-from": "stripe.list_payment_intents",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_refund",
        "provider": "stripe",
        "description": "Fetch a single refund",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "refund_id": {"type": "string", "x-enum-from": "stripe.list_refunds"},
            },
            "required": ["refund_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_disputes",
        "provider": "stripe",
        "description": "List disputes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "charge": {"type": "string", "x-enum-from": "stripe.list_charges"},
                "payment_intent": {
                    "type": "string",
                    "x-enum-from": "stripe.list_payment_intents",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_dispute",
        "provider": "stripe",
        "description": "Fetch a single dispute",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dispute_id": {"type": "string", "x-enum-from": "stripe.list_disputes"},
            },
            "required": ["dispute_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.submit_dispute_evidence",
        "provider": "stripe",
        "description": "Submit evidence on a dispute",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dispute_id": {"type": "string", "x-enum-from": "stripe.list_disputes"},
                "evidence": {"type": "object"},
                "submit": {"type": "boolean"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["dispute_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_balance",
        "provider": "stripe",
        "description": "Get the account's available balance",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.create_payout",
        "provider": "stripe",
        "description": "Create a payout to bank",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "amount": {"type": "integer"},
                "currency": {"type": "string"},
                "method": {"type": "string", "enum": ["standard", "instant"]},
                "destination": {"type": "string"},
                "statement_descriptor": {"type": "string"},
                "metadata": {"type": "object"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["amount", "currency"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_payouts",
        "provider": "stripe",
        "description": "List payouts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "arrival_date": {"type": "string"},
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_payout",
        "provider": "stripe",
        "description": "Fetch a single payout",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payout_id": {"type": "string", "x-enum-from": "stripe.list_payouts"},
            },
            "required": ["payout_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.create_transfer",
        "provider": "stripe",
        "description": "Create a transfer between Connect accounts",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "amount": {"type": "integer"},
                "currency": {"type": "string"},
                "destination": {"type": "string"},
                "transfer_group": {"type": "string"},
                "source_transaction": {"type": "string"},
                "metadata": {"type": "object"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["amount", "currency", "destination"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_balance_transactions",
        "provider": "stripe",
        "description": "List balance transactions (ledger)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "type": {"type": "string"},
                "payout": {"type": "string", "x-enum-from": "stripe.list_payouts"},
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_products",
        "provider": "stripe",
        "description": "List products",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "active": {"type": "boolean"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_product",
        "provider": "stripe",
        "description": "Fetch a single product",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string", "x-enum-from": "stripe.list_products"},
            },
            "required": ["product_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_prices",
        "provider": "stripe",
        "description": "List prices",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product": {"type": "string", "x-enum-from": "stripe.list_products"},
                "active": {"type": "boolean"},
                "currency": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_price",
        "provider": "stripe",
        "description": "Fetch a single price",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "price_id": {"type": "string", "x-enum-from": "stripe.list_prices"},
            },
            "required": ["price_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_checkout_sessions",
        "provider": "stripe",
        "description": "List Checkout Sessions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "payment_intent": {
                    "type": "string",
                    "x-enum-from": "stripe.list_payment_intents",
                },
                "subscription": {
                    "type": "string",
                    "x-enum-from": "stripe.list_subscriptions",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.create_checkout_session",
        "provider": "stripe",
        "description": "Create a Checkout Session",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": ["payment", "subscription", "setup"],
                },
                "line_items": {"type": "array"},
                "success_url": {"type": "string"},
                "cancel_url": {"type": "string"},
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "metadata": {"type": "object"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["mode"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_payment_methods",
        "provider": "stripe",
        "description": "List a customer's payment methods",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "type": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
            },
            "required": ["customer"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_payment_method",
        "provider": "stripe",
        "description": "Fetch a single payment method",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payment_method_id": {"type": "string"},
            },
            "required": ["payment_method_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_setup_intents",
        "provider": "stripe",
        "description": "List SetupIntents",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.create_setup_intent",
        "provider": "stripe",
        "description": "Create a SetupIntent (save card off-session)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer": {"type": "string", "x-enum-from": "stripe.list_customers"},
                "payment_method_types": {
                    "type": "array",
                    "description": "Payment method types for API versions before 2026-09-30.",
                },
                "allowed_payment_method_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Payment method types to allow, e.g. card.",
                },
                "excluded_payment_method_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Payment method types to leave out, e.g. klarna.",
                },
                "usage": {"type": "string"},
                "metadata": {"type": "object"},
                "idempotency_key": {"type": "string"},
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.list_events",
        "provider": "stripe",
        "description": "List Stripe events (webhook backfill)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {"type": "string"},
                "created": {"type": "object"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "starting_after": {"type": "string"},
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.get_event",
        "provider": "stripe",
        "description": "Fetch a single event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {"type": "string", "x-enum-from": "stripe.list_events"},
            },
            "required": ["event_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "stripe.verify_webhook",
        "provider": "stripe",
        "description": "Verify a Stripe-Signature header against a webhook payload",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payload": {"type": "string"},
                "signature_header": {"type": "string"},
                "webhook_secret": {"type": "string"},
                "tolerance": {"type": "number", "default": 300},
            },
            "required": ["payload", "signature_header"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]

# ---- Payments: charges, PaymentIntents, SetupIntents, methods, refunds -----

_CHARGE_ID = _ref("stripe.list_charges", "Charge ID (ch_...) from list_charges.")
_PI_ID = _ref(
    "stripe.list_payment_intents",
    "PaymentIntent ID (pi_...) from list_payment_intents.",
)
_SETI_ID = _ref(
    "stripe.list_setup_intents", "SetupIntent ID (seti_...) from list_setup_intents."
)
_PM_ID = _s("PaymentMethod ID (pm_...) from list_payment_methods.")
_CUSTOMER = _ref("stripe.list_customers", "Customer ID (cus_...) from list_customers.")
_PMD_ID = _ref(
    "stripe.list_payment_method_domains",
    "Payment method domain ID (pmd_...) from list_payment_method_domains.",
)
_MICRODEPOSITS = {
    "amounts": _a(
        "The two microdeposit amounts in cents, from the bank statement.", "integer"
    ),
    "descriptor_code": _s(
        "Six character code starting with SM, from the bank statement."
    ),
}

CAPABILITIES += [
    _cap(
        "stripe.update_charge",
        "Update a charge's description, metadata, receipt email or shipping",
        {
            "charge_id": _CHARGE_ID,
            "description": _s("Free-text description shown in the Dashboard."),
            "metadata": _METADATA,
            "receipt_email": _s("Email address to send the receipt to."),
            "shipping": _o(
                "Shipping details: name, address, carrier, tracking_number."
            ),
            "fraud_details": _o(
                "Set user_report to fraudulent or safe to report fraud."
            ),
            "transfer_group": _s("Groups the charge with related transfers."),
        },
        ("charge_id",),
        destructive=True,
    ),
    _cap(
        "stripe.capture_charge",
        "Capture an authorized, uncaptured charge",
        {
            "charge_id": _CHARGE_ID,
            "amount": _i(
                "Amount to capture in the smallest currency unit; default is all."
            ),
            "receipt_email": _s("Email address to send the receipt to."),
            "statement_descriptor": _s(
                "Text on the customer's card statement, max 22 chars."
            ),
            "statement_descriptor_suffix": _s(
                "Suffix added to the account's statement descriptor."
            ),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("charge_id", "idempotency_key"),
        destructive=True,
    ),
    _search_cap(
        "stripe.search_charges",
        "Search charges with Stripe's search query language",
        "status:'succeeded' AND amount>1000",
    ),
    _cap(
        "stripe.update_payment_intent",
        "Update an unconfirmed PaymentIntent",
        {
            "payment_intent_id": _PI_ID,
            "amount": _i("New amount in the smallest currency unit, e.g. cents."),
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "customer": _CUSTOMER,
            "description": _s("Free-text description shown in the Dashboard."),
            "metadata": _METADATA,
            "payment_method": _PM_ID,
            "allowed_payment_method_types": _a(
                "Payment method types to allow, e.g. card.", "string"
            ),
            "excluded_payment_method_types": _a(
                "Payment method types to leave out, e.g. klarna.", "string"
            ),
            "receipt_email": _s("Email address to send the receipt to."),
            "setup_future_usage": _s(
                "Save the method for later use.", enum=["on_session", "off_session", ""]
            ),
            "shipping": _o(
                "Shipping details: name, address, carrier, tracking_number."
            ),
            "statement_descriptor": _s(
                "Text on the customer's statement, max 22 chars."
            ),
            "statement_descriptor_suffix": _s(
                "Suffix added to the account's statement descriptor."
            ),
        },
        ("payment_intent_id",),
        destructive=True,
    ),
    _cap(
        "stripe.capture_payment_intent",
        "Capture the funds of an authorized PaymentIntent",
        {
            "payment_intent_id": _PI_ID,
            "amount_to_capture": _i(
                "Amount to capture; defaults to the full authorized amount."
            ),
            "final_capture": _b("Set false to allow more partial captures later."),
            "metadata": _METADATA,
            "statement_descriptor": _s(
                "Text on the customer's statement, max 22 chars."
            ),
            "statement_descriptor_suffix": _s(
                "Suffix added to the account's statement descriptor."
            ),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("payment_intent_id", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.increment_payment_intent_authorization",
        "Increase the authorized amount on an uncaptured card PaymentIntent",
        {
            "payment_intent_id": _PI_ID,
            "amount": _i(
                "New total amount to authorize, in the smallest currency unit."
            ),
            "description": _s("Free-text description shown in the Dashboard."),
            "metadata": _METADATA,
            "statement_descriptor": _s(
                "Text on the customer's statement, max 22 chars."
            ),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("payment_intent_id", "amount", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.apply_payment_intent_customer_balance",
        "Pay a PaymentIntent from the customer's cash balance",
        {
            "payment_intent_id": _PI_ID,
            "amount": _i("Amount to apply; defaults to the full remaining amount."),
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("payment_intent_id", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.verify_payment_intent_microdeposits",
        "Verify a bank account on a PaymentIntent with microdeposits",
        {"payment_intent_id": _PI_ID, **_MICRODEPOSITS},
        ("payment_intent_id",),
        destructive=True,
    ),
    _search_cap(
        "stripe.search_payment_intents",
        "Search PaymentIntents with Stripe's search query language",
        "status:'requires_payment_method'",
    ),
    _cap(
        "stripe.get_setup_intent",
        "Fetch a single SetupIntent",
        {"setup_intent_id": _SETI_ID},
        ("setup_intent_id",),
    ),
    _cap(
        "stripe.update_setup_intent",
        "Update a SetupIntent",
        {
            "setup_intent_id": _SETI_ID,
            "customer": _CUSTOMER,
            "description": _s("Free-text description shown in the Dashboard."),
            "metadata": _METADATA,
            "payment_method": _PM_ID,
            "allowed_payment_method_types": _a(
                "Payment method types to allow, e.g. card.", "string"
            ),
            "excluded_payment_method_types": _a(
                "Payment method types to leave out, e.g. klarna.", "string"
            ),
            "flow_directions": _a(
                "Money flow directions: inbound and/or outbound.", "string"
            ),
        },
        ("setup_intent_id",),
        destructive=True,
    ),
    _cap(
        "stripe.confirm_setup_intent",
        "Confirm a SetupIntent to save the payment method",
        {
            "setup_intent_id": _SETI_ID,
            "payment_method": _PM_ID,
            "return_url": _s("URL to send the customer back to after any redirect."),
            "mandate_data": _o(
                "Mandate acceptance details required by some payment methods."
            ),
        },
        ("setup_intent_id",),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_setup_intent",
        "Cancel a SetupIntent",
        {
            "setup_intent_id": _SETI_ID,
            "cancellation_reason": _s(
                "Why the SetupIntent is canceled.",
                enum=["abandoned", "requested_by_customer", "duplicate"],
            ),
        },
        ("setup_intent_id",),
        destructive=True,
    ),
    _cap(
        "stripe.verify_setup_intent_microdeposits",
        "Verify a bank account on a SetupIntent with microdeposits",
        {"setup_intent_id": _SETI_ID, **_MICRODEPOSITS},
        ("setup_intent_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_setup_attempts",
        "List the confirmation attempts of a SetupIntent",
        {"setup_intent": _SETI_ID, "created": _CREATED},
        ("setup_intent",),
    ),
    _cap(
        "stripe.attach_payment_method",
        "Attach a PaymentMethod to a customer",
        {"payment_method_id": _PM_ID, "customer": _CUSTOMER},
        ("payment_method_id", "customer"),
        destructive=True,
    ),
    _cap(
        "stripe.detach_payment_method",
        "Detach a PaymentMethod from its customer",
        {"payment_method_id": _PM_ID},
        ("payment_method_id",),
        destructive=True,
    ),
    _cap(
        "stripe.update_payment_method",
        "Update a PaymentMethod's billing details, expiry or metadata",
        {
            "payment_method_id": _PM_ID,
            "billing_details": _o("Billing name, email, phone and address."),
            "metadata": _METADATA,
            "card": _o("Card fields to change: exp_month, exp_year."),
            "allow_redisplay": _s(
                "Whether the method can be shown again in checkout.",
                enum=["always", "limited", "unspecified"],
            ),
        },
        ("payment_method_id",),
        destructive=True,
    ),
    _cap(
        "stripe.get_customer_payment_method",
        "Fetch one of a customer's payment methods",
        {"customer_id": _CUSTOMER, "payment_method_id": _PM_ID},
        ("customer_id", "payment_method_id"),
    ),
    _cap(
        "stripe.update_refund",
        "Update a refund's metadata",
        {
            "refund_id": _ref(
                "stripe.list_refunds", "Refund ID (re_...) from list_refunds."
            ),
            "metadata": _METADATA,
        },
        ("refund_id", "metadata"),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_refund",
        "Cancel a refund that still requires action",
        {
            "refund_id": _ref(
                "stripe.list_refunds", "Refund ID (re_...) from list_refunds."
            )
        },
        ("refund_id",),
        destructive=True,
    ),
    _cap(
        "stripe.get_mandate",
        "Fetch a mandate",
        {
            "mandate_id": _s(
                "Mandate ID (mandate_...) from a PaymentIntent or SetupIntent."
            )
        },
        ("mandate_id",),
    ),
    _cap(
        "stripe.get_confirmation_token",
        "Fetch a ConfirmationToken created by Stripe.js",
        {
            "confirmation_token_id": _s(
                "ConfirmationToken ID (ctoken_...) from your client."
            )
        },
        ("confirmation_token_id",),
    ),
    _list_cap(
        "stripe.list_payment_method_domains",
        "List domains registered for wallets like Apple Pay",
        {
            "domain_name": _s("Only return the domain with this exact name."),
            "enabled": _b("Only return enabled or disabled domains."),
        },
    ),
    _cap(
        "stripe.get_payment_method_domain",
        "Fetch a payment method domain",
        {"payment_method_domain_id": _PMD_ID},
        ("payment_method_domain_id",),
    ),
    _cap(
        "stripe.create_payment_method_domain",
        "Register a domain for wallet payment methods",
        {
            "domain_name": _s("Domain to register, e.g. shop.example.com."),
            "enabled": _b("Whether the domain is enabled for payment methods."),
            "idempotency_key": _RETRY_KEY,
        },
        ("domain_name",),
        destructive=True,
    ),
    _cap(
        "stripe.update_payment_method_domain",
        "Enable or disable a payment method domain",
        {
            "payment_method_domain_id": _PMD_ID,
            "enabled": _b("Whether the domain is enabled for payment methods."),
        },
        ("payment_method_domain_id", "enabled"),
        destructive=True,
    ),
    _cap(
        "stripe.validate_payment_method_domain",
        "Re-run domain verification for wallet payment methods",
        {"payment_method_domain_id": _PMD_ID},
        ("payment_method_domain_id",),
        destructive=True,
    ),
]

# ---- Customers: delete, search, balances, tax IDs ---------------------------

_CUSTOMER_TXN_ID = _s(
    "Transaction ID (cbtxn_ or ccsbtxn_...) from the customer's transaction list."
)
_TAX_ID = _s("Tax ID object ID (txi_...) from list_customer_tax_ids.")

CAPABILITIES += [
    _cap(
        "stripe.delete_customer",
        "Permanently delete a customer and cancel their subscriptions",
        {"customer_id": _CUSTOMER},
        ("customer_id",),
        destructive=True,
    ),
    _search_cap(
        "stripe.search_customers",
        "Search customers with Stripe's search query language",
        "email:'jane@example.com'",
    ),
    _cap(
        "stripe.delete_customer_discount",
        "Remove the discount currently applied to a customer",
        {"customer_id": _CUSTOMER},
        ("customer_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_customer_balance_transactions",
        "List credit balance adjustments on a customer",
        {
            "customer_id": _CUSTOMER,
            "invoice": _ref(
                "stripe.list_invoices", "Only adjustments tied to this invoice ID."
            ),
            "created": _CREATED,
        },
        ("customer_id",),
    ),
    _cap(
        "stripe.get_customer_balance_transaction",
        "Fetch one credit balance adjustment on a customer",
        {"customer_id": _CUSTOMER, "transaction_id": _CUSTOMER_TXN_ID},
        ("customer_id", "transaction_id"),
    ),
    _cap(
        "stripe.create_customer_balance_transaction",
        "Credit or debit a customer's invoice balance",
        {
            "customer_id": _CUSTOMER,
            "amount": _i(
                "Negative credits the customer, positive debits; smallest currency unit."
            ),
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "description": _s("Free-text reason shown on the transaction."),
            "metadata": _METADATA,
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("customer_id", "amount", "currency", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.update_customer_balance_transaction",
        "Update the description or metadata of a balance adjustment",
        {
            "customer_id": _CUSTOMER,
            "transaction_id": _CUSTOMER_TXN_ID,
            "description": _s("Free-text reason shown on the transaction."),
            "metadata": _METADATA,
        },
        ("customer_id", "transaction_id"),
        destructive=True,
    ),
    _cap(
        "stripe.get_customer_cash_balance",
        "Get a customer's cash balance from bank transfers",
        {"customer_id": _CUSTOMER},
        ("customer_id",),
    ),
    _cap(
        "stripe.update_customer_cash_balance",
        "Change how a customer's cash balance is reconciled",
        {
            "customer_id": _CUSTOMER,
            "settings": _o(
                "Settings object, e.g. reconciliation_mode set to automatic or manual."
            ),
        },
        ("customer_id", "settings"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_customer_cash_balance_transactions",
        "List movements in a customer's cash balance",
        {"customer_id": _CUSTOMER},
        ("customer_id",),
    ),
    _cap(
        "stripe.get_customer_cash_balance_transaction",
        "Fetch one movement in a customer's cash balance",
        {"customer_id": _CUSTOMER, "transaction_id": _CUSTOMER_TXN_ID},
        ("customer_id", "transaction_id"),
    ),
    _cap(
        "stripe.create_customer_funding_instructions",
        "Get or create bank transfer details a customer can pay into",
        {
            "customer_id": _CUSTOMER,
            "bank_transfer": _o(
                "Bank transfer settings: type, e.g. us_bank_transfer, and country."
            ),
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "funding_type": _s(
                "How the customer funds the balance.", enum=["bank_transfer"]
            ),
        },
        ("customer_id", "bank_transfer", "currency", "funding_type"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_customer_tax_ids",
        "List a customer's tax IDs",
        {"customer_id": _CUSTOMER},
        ("customer_id",),
    ),
    _cap(
        "stripe.get_customer_tax_id",
        "Fetch one of a customer's tax IDs",
        {"customer_id": _CUSTOMER, "tax_id": _TAX_ID},
        ("customer_id", "tax_id"),
    ),
    _cap(
        "stripe.create_customer_tax_id",
        "Add a tax ID such as a VAT number to a customer",
        {
            "customer_id": _CUSTOMER,
            "type": _s("Tax ID type, e.g. eu_vat, us_ein or gb_vat."),
            "value": _s("The tax ID value, e.g. DE123456789."),
        },
        ("customer_id", "type", "value"),
        destructive=True,
    ),
    _cap(
        "stripe.delete_customer_tax_id",
        "Remove a tax ID from a customer",
        {"customer_id": _CUSTOMER, "tax_id": _TAX_ID},
        ("customer_id", "tax_id"),
        destructive=True,
    ),
]

# ---- Subscriptions: lifecycle, items, schedules -----------------------------

_SUB_ID = _ref(
    "stripe.list_subscriptions", "Subscription ID (sub_...) from list_subscriptions."
)
_SUB_ITEM_ID = _s("Subscription item ID (si_...) from list_subscription_items.")
_SCHEDULE_ID = _ref(
    "stripe.list_subscription_schedules",
    "Schedule ID (sub_sched_...) from list_subscription_schedules.",
)
_PRORATION = _s(
    "How to prorate the change.", enum=["create_prorations", "none", "always_invoice"]
)
_PAYMENT_BEHAVIOR = _s(
    "What to do when the first payment needs action or fails.",
    enum=[
        "allow_incomplete",
        "default_incomplete",
        "error_if_incomplete",
        "pending_if_incomplete",
    ],
)
_SUBSCRIPTION_PROPS = {
    "add_invoice_items": _a(
        "One-off items to add to the next invoice: price and quantity."
    ),
    "automatic_tax": _o("Set enabled true to calculate tax with Stripe Tax."),
    "billing_cycle_anchor": _i("Unix timestamp that anchors future billing dates."),
    "cancel_at": _i("Unix timestamp at which to cancel the subscription."),
    "cancel_at_period_end": _b(
        "Cancel at the end of the current period instead of now."
    ),
    "collection_method": _s(
        "Charge the saved method or email an invoice.",
        enum=["charge_automatically", "send_invoice"],
    ),
    "days_until_due": _i(
        "Days the customer has to pay when collection_method is send_invoice."
    ),
    "default_payment_method": _s("PaymentMethod ID (pm_...) to charge by default."),
    "default_tax_rates": _a("Tax rate IDs (txr_...) from list_tax_rates.", "string"),
    "description": _s("Free-text description shown to the customer."),
    "discounts": _a("Discounts to apply, each with a coupon or promotion_code ID."),
    "metadata": _METADATA,
    "off_session": _b(
        "Set true when the customer is not present to authorize payment."
    ),
    "payment_behavior": _PAYMENT_BEHAVIOR,
    "payment_settings": _o("Payment method options and types used for invoices."),
    "proration_behavior": _PRORATION,
    "trial_end": _i("Unix timestamp when the trial ends."),
    "trial_from_plan": _b(
        "Apply the plan's trial_period_days; not allowed with trial_end."
    ),
    "trial_settings": _o("What happens when the trial ends without a payment method."),
}
_ITEM_PROPS = {
    "price": _ref("stripe.list_prices", "Price ID (price_...) from list_prices."),
    "price_data": _o("Inline price: currency, product, unit_amount and recurring."),
    "quantity": _i("Quantity of the price to bill."),
    "metadata": _METADATA,
    "discounts": _a("Discounts to apply, each with a coupon or promotion_code ID."),
    "tax_rates": _a("Tax rate IDs (txr_...) from list_tax_rates.", "string"),
    "payment_behavior": _PAYMENT_BEHAVIOR,
    "proration_behavior": _PRORATION,
    "proration_date": _i("Unix timestamp used to calculate prorations."),
}

CAPABILITIES += [
    _cap(
        "stripe.create_subscription",
        "Start a subscription for a customer",
        {
            "customer": _CUSTOMER,
            "items": _a(
                "Items to bill, each with price (price_...) and optional quantity."
            ),
            "currency": _s("Three-letter ISO currency code, lowercase."),
            **_SUBSCRIPTION_PROPS,
            "trial_period_days": _i("Number of trial days before the first charge."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("customer", "items", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.update_subscription",
        "Change a subscription's items, trial, payment or cancellation settings",
        {
            "subscription_id": _SUB_ID,
            "items": _a(
                "Items to add or change; include id to change an existing item."
            ),
            "pause_collection": _o(
                "Pause payment collection: behavior and optional resumes_at."
            ),
            "proration_date": _i("Unix timestamp used to calculate prorations."),
            **_SUBSCRIPTION_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        ("subscription_id",),
        destructive=True,
    ),
    _cap(
        "stripe.resume_subscription",
        "Resume a paused subscription",
        {
            "subscription_id": _SUB_ID,
            "billing_cycle_anchor": _s(
                "Reset the billing cycle now or keep it.", enum=["now", "unchanged"]
            ),
            "proration_behavior": _PRORATION,
            "proration_date": _i("Unix timestamp used to calculate prorations."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("subscription_id", "idempotency_key"),
        destructive=True,
    ),
    _search_cap(
        "stripe.search_subscriptions",
        "Search subscriptions with Stripe's search query language",
        "status:'active' AND metadata['plan']:'pro'",
    ),
    _cap(
        "stripe.delete_subscription_discount",
        "Remove the discount applied to a subscription",
        {"subscription_id": _SUB_ID},
        ("subscription_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_subscription_items",
        "List the items on a subscription",
        {"subscription": _SUB_ID},
        ("subscription",),
    ),
    _cap(
        "stripe.get_subscription_item",
        "Fetch a subscription item",
        {"subscription_item_id": _SUB_ITEM_ID},
        ("subscription_item_id",),
    ),
    _cap(
        "stripe.create_subscription_item",
        "Add a price to an existing subscription",
        {"subscription": _SUB_ID, **_ITEM_PROPS, "idempotency_key": _RETRY_KEY},
        ("subscription",),
        destructive=True,
    ),
    _cap(
        "stripe.update_subscription_item",
        "Change the price or quantity of a subscription item",
        {
            "subscription_item_id": _SUB_ITEM_ID,
            **_ITEM_PROPS,
            "off_session": _b(
                "Set true when the customer is not present to authorize payment."
            ),
        },
        ("subscription_item_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_subscription_item",
        "Remove an item from a subscription",
        {
            "subscription_item_id": _SUB_ITEM_ID,
            "proration_behavior": _PRORATION,
            "proration_date": _i("Unix timestamp used to calculate prorations."),
            "clear_usage": _b("Delete usage for this item in the current period."),
        },
        ("subscription_item_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_subscription_schedules",
        "List subscription schedules, filtered by customer, scheduled state or creation time",
        {
            "customer": _CUSTOMER,
            "scheduled": _b("Only schedules that have not started yet."),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_subscription_schedule",
        "Fetch a subscription schedule",
        {"schedule_id": _SCHEDULE_ID},
        ("schedule_id",),
    ),
    _cap(
        "stripe.create_subscription_schedule",
        "Create a schedule of future subscription phases",
        {
            "customer": _CUSTOMER,
            "from_subscription": _SUB_ID,
            "start_date": _s("Unix timestamp as a string, or now."),
            "end_behavior": _s(
                "What happens after the last phase.",
                enum=["cancel", "none", "release", "renew"],
            ),
            "phases": _a("Phases, each with items and an end_date or duration."),
            "default_settings": _o(
                "Settings applied to every phase unless overridden."
            ),
            "metadata": _METADATA,
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("idempotency_key",),
        destructive=True,
    ),
    _cap(
        "stripe.update_subscription_schedule",
        "Change the phases or settings of a subscription schedule",
        {
            "schedule_id": _SCHEDULE_ID,
            "phases": _a(
                "Full list of phases; past phases must be repeated unchanged."
            ),
            "end_behavior": _s(
                "What happens after the last phase.",
                enum=["cancel", "none", "release", "renew"],
            ),
            "default_settings": _o(
                "Settings applied to every phase unless overridden."
            ),
            "metadata": _METADATA,
            "proration_behavior": _PRORATION,
        },
        ("schedule_id",),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_subscription_schedule",
        "Cancel a schedule and its subscription",
        {
            "schedule_id": _SCHEDULE_ID,
            "invoice_now": _b("Invoice pending usage and prorations immediately."),
            "prorate": _b("Credit unused time back to the customer."),
        },
        ("schedule_id",),
        destructive=True,
    ),
    _cap(
        "stripe.release_subscription_schedule",
        "Release a schedule and leave its subscription running",
        {
            "schedule_id": _SCHEDULE_ID,
            "preserve_cancel_date": _b(
                "Keep the subscription's scheduled cancel date."
            ),
        },
        ("schedule_id",),
        destructive=True,
    ),
]

# ---- Invoicing: invoices, invoice items, credit notes, quotes ---------------

_INVOICE_ID = _ref("stripe.list_invoices", "Invoice ID (in_...) from list_invoices.")
_INVOICE_ITEM_ID = _s("Invoice item ID (ii_...) from list_invoice_items.")
_CREDIT_NOTE_ID = _ref(
    "stripe.list_credit_notes", "Credit note ID (cn_...) from list_credit_notes."
)
_QUOTE_ID = _ref("stripe.list_quotes", "Quote ID (qt_...) from list_quotes.")
_INVOICE_LINES = _a("Line objects; see Stripe's invoice line item docs for the fields.")
_INVOICE_ITEM_PROPS = {
    "amount": _i("Total amount in the smallest currency unit; use instead of pricing."),
    "description": _s("Text shown on the invoice line."),
    "discountable": _b("Whether invoice-level discounts apply to this item."),
    "discounts": _a("Discounts to apply, each with a coupon or promotion_code ID."),
    "metadata": _METADATA,
    "period": _o("Service period with start and end Unix timestamps."),
    "pricing": _o("Set price to a Price ID (price_...) to bill a catalog price."),
    "price_data": _o("Inline price: currency, product and unit_amount."),
    "quantity": _i("Quantity of the price to bill."),
    "tax_behavior": _s(
        "Whether the amount includes tax.",
        enum=["inclusive", "exclusive", "unspecified"],
    ),
    "tax_rates": _a("Tax rate IDs (txr_...) from list_tax_rates.", "string"),
    "unit_amount_decimal": _s("Unit amount with up to 12 decimal places, as a string."),
}
_CREDIT_NOTE_PROPS = {
    "invoice": _INVOICE_ID,
    "lines": _a(
        "Lines to credit, each with type, invoice_line_item or amount, and quantity."
    ),
    "credit_amount": _i("Amount to add to the customer's credit balance."),
    "refund_amount": _i("Amount to refund to the original payment method."),
    "out_of_band_amount": _i("Amount credited outside of Stripe."),
    "effective_at": _i("Unix timestamp when the credit note takes effect."),
    "email_type": _s("Whether to email the customer.", enum=["credit_note", "none"]),
    "memo": _s("Memo shown on the credit note PDF."),
    "metadata": _METADATA,
    "reason": _s(
        "Why the invoice is credited.",
        enum=["duplicate", "fraudulent", "order_change", "product_unsatisfactory"],
    ),
    "refunds": _a("Existing refunds to link, each with a refund ID."),
    "shipping_cost": _o("Shipping rate to credit: shipping_rate ID."),
}
_QUOTE_PROPS = {
    "customer": _CUSTOMER,
    "line_items": _a("Items to quote, each with price (price_...) and quantity."),
    "automatic_tax": _o("Set enabled true to calculate tax with Stripe Tax."),
    "collection_method": _s(
        "How the resulting invoice is paid.",
        enum=["charge_automatically", "send_invoice"],
    ),
    "default_tax_rates": _a("Tax rate IDs (txr_...) from list_tax_rates.", "string"),
    "description": _s("Text shown on the quote PDF."),
    "discounts": _a("Discounts to apply, each with a coupon or promotion_code ID."),
    "expires_at": _i("Unix timestamp after which the quote can no longer be accepted."),
    "footer": _s("Footer text shown on the quote PDF."),
    "header": _s("Header text shown on the quote PDF."),
    "invoice_settings": _o("Invoice settings, e.g. days_until_due."),
    "metadata": _METADATA,
    "subscription_data": _o(
        "Subscription settings, e.g. trial_period_days and effective_date."
    ),
}

CAPABILITIES += [
    _cap(
        "stripe.update_invoice",
        "Update an invoice's terms, footer, metadata or payment settings",
        {
            "invoice_id": _INVOICE_ID,
            "auto_advance": _b(
                "Let Stripe finalize and collect the invoice automatically."
            ),
            "automatic_tax": _o("Set enabled true to calculate tax with Stripe Tax."),
            "collection_method": _s(
                "Charge the saved method or email the invoice.",
                enum=["charge_automatically", "send_invoice"],
            ),
            "custom_fields": _a(
                "Up to four name and value pairs shown on the invoice."
            ),
            "days_until_due": _i(
                "Days the customer has to pay a send_invoice invoice."
            ),
            "default_payment_method": _s("PaymentMethod ID (pm_...) to charge."),
            "default_tax_rates": _a(
                "Tax rate IDs (txr_...) from list_tax_rates.", "string"
            ),
            "description": _s("Memo shown on the invoice."),
            "discounts": _a(
                "Discounts to apply, each with a coupon or promotion_code ID."
            ),
            "due_date": _i("Unix timestamp when payment is due."),
            "footer": _s("Footer text shown on the invoice."),
            "metadata": _METADATA,
            "payment_settings": _o(
                "Payment method types and options for this invoice."
            ),
            "shipping_details": _o("Shipping name, address and phone."),
            "statement_descriptor": _s(
                "Text on the customer's statement, max 22 chars."
            ),
        },
        ("invoice_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_invoice",
        "Delete a draft invoice",
        {"invoice_id": _INVOICE_ID},
        ("invoice_id",),
        destructive=True,
    ),
    _cap(
        "stripe.pay_invoice",
        "Collect payment on an open invoice now",
        {
            "invoice_id": _INVOICE_ID,
            "forgive": _b(
                "Mark paid even if the payment covers less than the amount due."
            ),
            "mandate": _s(
                "Mandate ID (mandate_...) for the payment method, if required."
            ),
            "off_session": _b(
                "Set false when the customer is present to authenticate."
            ),
            "paid_out_of_band": _b("Record the invoice as paid outside of Stripe."),
            "payment_method": _s("PaymentMethod ID (pm_...) to charge."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("invoice_id", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.send_invoice",
        "Email a finalized invoice to the customer",
        {"invoice_id": _INVOICE_ID},
        ("invoice_id",),
        destructive=True,
    ),
    _cap(
        "stripe.void_invoice",
        "Void a finalized invoice",
        {"invoice_id": _INVOICE_ID},
        ("invoice_id",),
        destructive=True,
    ),
    _cap(
        "stripe.mark_invoice_uncollectible",
        "Mark an open invoice as uncollectible",
        {"invoice_id": _INVOICE_ID},
        ("invoice_id",),
        destructive=True,
    ),
    _cap(
        "stripe.create_invoice_preview",
        "Preview the next invoice for a customer, subscription or schedule",
        {
            "customer": _CUSTOMER,
            "subscription": _SUB_ID,
            "schedule": _SCHEDULE_ID,
            "subscription_details": _o(
                "Proposed subscription changes: items, proration_behavior."
            ),
            "schedule_details": _o("Proposed schedule changes: phases, end_behavior."),
            "invoice_items": _a("Extra one-off items to include in the preview."),
            "automatic_tax": _o("Set enabled true to calculate tax with Stripe Tax."),
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "discounts": _a(
                "Discounts to apply, each with a coupon or promotion_code ID."
            ),
            "customer_details": _o(
                "Address and tax details when previewing without a customer."
            ),
            "preview_mode": _s(
                "Preview the next invoice or the recurring one.",
                enum=["next", "recurring"],
            ),
        },
    ),
    _cap(
        "stripe.add_invoice_lines",
        "Add lines to a draft invoice",
        {
            "invoice_id": _INVOICE_ID,
            "lines": _INVOICE_LINES,
            "invoice_metadata": _o("Metadata to set on the invoice itself."),
        },
        ("invoice_id", "lines"),
        destructive=True,
    ),
    _cap(
        "stripe.update_invoice_lines",
        "Update lines on a draft invoice",
        {
            "invoice_id": _INVOICE_ID,
            "lines": _a("Lines to change, each with its id (il_...) and new fields."),
            "invoice_metadata": _o("Metadata to set on the invoice itself."),
        },
        ("invoice_id", "lines"),
        destructive=True,
    ),
    _cap(
        "stripe.remove_invoice_lines",
        "Remove lines from a draft invoice",
        {
            "invoice_id": _INVOICE_ID,
            "lines": _a(
                "Lines to remove, each with id (il_...) and behavior delete or unassign."
            ),
            "invoice_metadata": _o("Metadata to set on the invoice itself."),
        },
        ("invoice_id", "lines"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_invoice_lines",
        "List the line items on an invoice",
        {"invoice_id": _INVOICE_ID},
        ("invoice_id",),
    ),
    _search_cap(
        "stripe.search_invoices",
        "Search invoices with Stripe's search query language",
        "status:'open' AND total>10000",
    ),
    _list_cap(
        "stripe.list_invoice_payments",
        "List payments applied to invoices",
        {
            "invoice": _INVOICE_ID,
            "status": _s("Payment status.", enum=["canceled", "open", "paid"]),
            "payment": _o("Filter by payment: type and payment_intent ID."),
        },
    ),
    _cap(
        "stripe.get_invoice_payment",
        "Fetch an invoice payment",
        {
            "invoice_payment_id": _ref(
                "stripe.list_invoice_payments",
                "Invoice payment ID (inpay_...) from list_invoice_payments.",
            )
        },
        ("invoice_payment_id",),
    ),
    _cap(
        "stripe.get_invoice_item",
        "Fetch an invoice item",
        {"invoice_item_id": _INVOICE_ITEM_ID},
        ("invoice_item_id",),
    ),
    _cap(
        "stripe.create_invoice_item",
        "Add a pending charge or credit to a customer's next invoice",
        {
            "customer": _CUSTOMER,
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "invoice": _ref(
                "stripe.list_invoices", "Draft invoice ID (in_...) to add the item to."
            ),
            "subscription": _SUB_ID,
            **_INVOICE_ITEM_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        ("customer",),
        destructive=True,
    ),
    _cap(
        "stripe.update_invoice_item",
        "Update a pending invoice item",
        {"invoice_item_id": _INVOICE_ITEM_ID, **_INVOICE_ITEM_PROPS},
        ("invoice_item_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_invoice_item",
        "Delete an invoice item that is not on a finalized invoice",
        {"invoice_item_id": _INVOICE_ITEM_ID},
        ("invoice_item_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_credit_notes",
        "List credit notes, filtered by customer, invoice or creation time",
        {"customer": _CUSTOMER, "invoice": _INVOICE_ID, "created": _CREATED},
    ),
    _cap(
        "stripe.get_credit_note",
        "Fetch a credit note",
        {"credit_note_id": _CREDIT_NOTE_ID},
        ("credit_note_id",),
    ),
    _cap(
        "stripe.preview_credit_note",
        "Preview a credit note without creating it",
        _CREDIT_NOTE_PROPS,
        ("invoice",),
    ),
    _list_cap(
        "stripe.list_credit_note_lines",
        "List the lines on a credit note",
        {"credit_note_id": _CREDIT_NOTE_ID},
        ("credit_note_id",),
    ),
    _list_cap(
        "stripe.list_credit_note_preview_lines",
        "Page through the lines a previewed credit note would have",
        _CREDIT_NOTE_PROPS,
        ("invoice",),
    ),
    _cap(
        "stripe.create_credit_note",
        "Issue a credit note that refunds or credits a finalized invoice",
        {**_CREDIT_NOTE_PROPS, "idempotency_key": _IDEMPOTENCY_KEY},
        ("invoice", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.update_credit_note",
        "Update a credit note's memo or metadata",
        {
            "credit_note_id": _CREDIT_NOTE_ID,
            "memo": _s("Memo shown on the credit note PDF."),
            "metadata": _METADATA,
        },
        ("credit_note_id",),
        destructive=True,
    ),
    _cap(
        "stripe.void_credit_note",
        "Void a credit note",
        {"credit_note_id": _CREDIT_NOTE_ID},
        ("credit_note_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_quotes",
        "List quotes, filtered by customer or status",
        {
            "customer": _CUSTOMER,
            "status": _s(
                "Quote status.", enum=["draft", "open", "accepted", "canceled"]
            ),
        },
    ),
    _cap("stripe.get_quote", "Fetch a quote", {"quote_id": _QUOTE_ID}, ("quote_id",)),
    _list_cap(
        "stripe.list_quote_line_items",
        "List the line items on a quote",
        {"quote_id": _QUOTE_ID},
        ("quote_id",),
    ),
    _list_cap(
        "stripe.list_quote_upfront_line_items",
        "List the computed upfront line items on a quote",
        {"quote_id": _QUOTE_ID},
        ("quote_id",),
    ),
    _cap(
        "stripe.create_quote",
        "Create a draft quote",
        {
            **_QUOTE_PROPS,
            "from_quote": _o(
                "Clone an existing quote: quote ID and optional is_revision."
            ),
            "idempotency_key": _RETRY_KEY,
        },
        destructive=True,
    ),
    _cap(
        "stripe.update_quote",
        "Update a draft quote",
        {"quote_id": _QUOTE_ID, **_QUOTE_PROPS},
        ("quote_id",),
        destructive=True,
    ),
    _cap(
        "stripe.finalize_quote",
        "Finalize a draft quote so it can be sent and accepted",
        {
            "quote_id": _QUOTE_ID,
            "expires_at": _i(
                "Unix timestamp after which the quote can no longer be accepted."
            ),
        },
        ("quote_id",),
        destructive=True,
    ),
    _cap(
        "stripe.accept_quote",
        "Accept a quote, creating its invoice or subscription",
        {"quote_id": _QUOTE_ID, "idempotency_key": _IDEMPOTENCY_KEY},
        ("quote_id", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_quote",
        "Cancel a quote",
        {"quote_id": _QUOTE_ID},
        ("quote_id",),
        destructive=True,
    ),
]

# ---- Catalog: products, prices, coupons, promotion codes, tax, shipping -----

_PRODUCT_ID = _ref("stripe.list_products", "Product ID (prod_...) from list_products.")
_PRICE_ID = _ref("stripe.list_prices", "Price ID (price_...) from list_prices.")
_COUPON_ID = _ref("stripe.list_coupons", "Coupon ID from list_coupons.")
_PROMO_ID = _ref(
    "stripe.list_promotion_codes",
    "Promotion code ID (promo_...) from list_promotion_codes.",
)
_TAX_RATE_ID = _ref(
    "stripe.list_tax_rates", "Tax rate ID (txr_...) from list_tax_rates."
)
_SHIPPING_RATE_ID = _ref(
    "stripe.list_shipping_rates", "Shipping rate ID (shr_...) from list_shipping_rates."
)
_PRODUCT_FEATURE_ID = _s("Product feature ID from list_product_features.")
_TAX_BEHAVIOR = _s(
    "Whether prices include tax.", enum=["inclusive", "exclusive", "unspecified"]
)
_PRODUCT_PROPS = {
    "active": _b("Whether the product can be sold."),
    "description": _s("Product description shown to customers."),
    "images": _a("Up to eight public image URLs.", "string"),
    "marketing_features": _a("Feature list for pricing tables, each with a name."),
    "metadata": _METADATA,
    "package_dimensions": _o("Height, length, weight and width of the package."),
    "shippable": _b("Whether the product is shipped."),
    "statement_descriptor": _s("Text on the customer's statement, max 22 chars."),
    "tax_code": _ref(
        "stripe.list_tax_codes", "Tax code ID (txcd_...) from list_tax_codes."
    ),
    "unit_label": _s("Unit name shown on receipts and invoices, e.g. seat."),
    "url": _s("Public web page for the product."),
}
_TAX_RATE_PROPS = {
    "active": _b("Whether the rate can be applied to new objects."),
    "country": _s("Two-letter ISO country code."),
    "description": _s("Internal description, not shown to customers."),
    "display_name": _s("Name shown to customers, e.g. VAT or Sales Tax."),
    "jurisdiction": _s("Jurisdiction label shown on invoices."),
    "metadata": _METADATA,
    "state": _s("ISO 3166-2 subdivision code without country prefix, e.g. CA."),
    "tax_type": _s("Tax type, e.g. vat, sales_tax or gst."),
}

CAPABILITIES += [
    _cap(
        "stripe.create_product",
        "Create a product",
        {
            "name": _s("Product name shown to customers."),
            "id": _s("Optional custom product ID; generated when omitted."),
            "default_price_data": _o(
                "Create a default price inline: currency and unit_amount."
            ),
            **_PRODUCT_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        ("name",),
        destructive=True,
    ),
    _cap(
        "stripe.update_product",
        "Update a product",
        {
            "product_id": _PRODUCT_ID,
            "name": _s("Product name shown to customers."),
            "default_price": _PRICE_ID,
            **_PRODUCT_PROPS,
        },
        ("product_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_product",
        "Delete a product that has no prices",
        {"product_id": _PRODUCT_ID},
        ("product_id",),
        destructive=True,
    ),
    _search_cap(
        "stripe.search_products",
        "Search products with Stripe's search query language",
        "active:'true' AND name~'pro'",
    ),
    _list_cap(
        "stripe.list_product_features",
        "List the entitlement features attached to a product",
        {"product_id": _PRODUCT_ID},
        ("product_id",),
    ),
    _cap(
        "stripe.get_product_feature",
        "Fetch a product feature",
        {"product_id": _PRODUCT_ID, "product_feature_id": _PRODUCT_FEATURE_ID},
        ("product_id", "product_feature_id"),
    ),
    _cap(
        "stripe.create_product_feature",
        "Attach an entitlement feature to a product",
        {
            "product_id": _PRODUCT_ID,
            "entitlement_feature": _s("Entitlement feature ID (feat_...) to attach."),
        },
        ("product_id", "entitlement_feature"),
        destructive=True,
    ),
    _cap(
        "stripe.delete_product_feature",
        "Detach an entitlement feature from a product",
        {"product_id": _PRODUCT_ID, "product_feature_id": _PRODUCT_FEATURE_ID},
        ("product_id", "product_feature_id"),
        destructive=True,
    ),
    _cap(
        "stripe.create_price",
        "Create a one-off or recurring price",
        {
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "product": _PRODUCT_ID,
            "product_data": _o("Create a product inline: name and optional metadata."),
            "unit_amount": _i("Price in the smallest currency unit, e.g. cents."),
            "unit_amount_decimal": _s(
                "Unit amount with up to 12 decimal places, as a string."
            ),
            "recurring": _o(
                "Recurring settings: interval (day, week, month, year), interval_count."
            ),
            "billing_scheme": _s(
                "Price per unit or by tiers.", enum=["per_unit", "tiered"]
            ),
            "tiers": _a("Tiers, each with up_to and unit_amount or flat_amount."),
            "tiers_mode": _s(
                "How tiers apply to quantity.", enum=["graduated", "volume"]
            ),
            "transform_quantity": _o(
                "Divide quantity before billing: divide_by and round."
            ),
            "custom_unit_amount": _o(
                "Let customers choose the amount: enabled, minimum, maximum."
            ),
            "currency_options": _o(
                "Prices in other currencies, keyed by currency code."
            ),
            "active": _b("Whether the price can be used for new purchases."),
            "nickname": _s("Internal name, not shown to customers."),
            "lookup_key": _s("Stable key to look the price up by."),
            "transfer_lookup_key": _b(
                "Move the lookup_key from another price to this one."
            ),
            "tax_behavior": _TAX_BEHAVIOR,
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("currency",),
        destructive=True,
    ),
    _cap(
        "stripe.update_price",
        "Update a price's active flag, nickname, lookup key or metadata",
        {
            "price_id": _PRICE_ID,
            "active": _b("Whether the price can be used for new purchases."),
            "nickname": _s("Internal name, not shown to customers."),
            "lookup_key": _s("Stable key to look the price up by."),
            "transfer_lookup_key": _b(
                "Move the lookup_key from another price to this one."
            ),
            "tax_behavior": _TAX_BEHAVIOR,
            "currency_options": _o(
                "Prices in other currencies, keyed by currency code."
            ),
            "metadata": _METADATA,
        },
        ("price_id",),
        destructive=True,
    ),
    _search_cap(
        "stripe.search_prices",
        "Search prices with Stripe's search query language",
        "active:'true' AND currency:'usd'",
    ),
    _list_cap(
        "stripe.list_coupons",
        "List coupons and their discount terms, filtered by creation time",
        {"created": _CREATED},
    ),
    _cap(
        "stripe.get_coupon", "Fetch a coupon", {"coupon_id": _COUPON_ID}, ("coupon_id",)
    ),
    _cap(
        "stripe.create_coupon",
        "Create a percent or amount off coupon",
        {
            "id": _s("Optional custom coupon code; generated when omitted."),
            "name": _s("Name shown to customers on invoices and receipts."),
            "percent_off": {
                "type": "number",
                "description": "Percent discount, 0 to 100.",
            },
            "amount_off": _i("Fixed discount in the smallest currency unit."),
            "currency": _s("Currency of amount_off, three-letter ISO code."),
            "currency_options": _o(
                "amount_off in other currencies, keyed by currency code."
            ),
            "duration": _s(
                "How long the discount lasts.", enum=["once", "repeating", "forever"]
            ),
            "duration_in_months": _i(
                "Months the discount lasts when duration is repeating."
            ),
            "max_redemptions": _i("Maximum total redemptions."),
            "redeem_by": _i("Unix timestamp after which the coupon can't be redeemed."),
            "applies_to": _o("Limit to products: products list of product IDs."),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        destructive=True,
    ),
    _cap(
        "stripe.update_coupon",
        "Update a coupon's name or metadata",
        {
            "coupon_id": _COUPON_ID,
            "name": _s("Name shown to customers on invoices and receipts."),
            "currency_options": _o(
                "amount_off in other currencies, keyed by currency code."
            ),
            "metadata": _METADATA,
        },
        ("coupon_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_coupon",
        "Delete a coupon so it can no longer be redeemed",
        {"coupon_id": _COUPON_ID},
        ("coupon_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_promotion_codes",
        "List promotion codes, filtered by code, coupon, customer or active state",
        {
            "code": _s("Only return the code with this customer-facing text."),
            "coupon": _COUPON_ID,
            "customer": _CUSTOMER,
            "active": _b("Only active or inactive codes."),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_promotion_code",
        "Fetch a promotion code",
        {"promotion_code_id": _PROMO_ID},
        ("promotion_code_id",),
    ),
    _cap(
        "stripe.create_promotion_code",
        "Create a customer-facing promotion code for a coupon",
        {
            "coupon": _COUPON_ID,
            "code": _s(
                "Customer-facing code; letters, digits and hyphens. Generated if omitted."
            ),
            "active": _b("Whether the code can be redeemed."),
            "customer": _CUSTOMER,
            "expires_at": _i("Unix timestamp when the code expires."),
            "max_redemptions": _i("Maximum total redemptions."),
            "restrictions": _o(
                "first_time_transaction, minimum_amount, minimum_amount_currency."
            ),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("coupon",),
        destructive=True,
    ),
    _cap(
        "stripe.update_promotion_code",
        "Activate, deactivate or update a promotion code",
        {
            "promotion_code_id": _PROMO_ID,
            "active": _b("Whether the code can be redeemed."),
            "restrictions": _o("Currency options for minimum_amount."),
            "metadata": _METADATA,
        },
        ("promotion_code_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_tax_rates",
        "List tax rates, filtered by active, inclusive or creation time",
        {
            "active": _b("Only active or archived rates."),
            "inclusive": _b("Only inclusive or exclusive rates."),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_tax_rate",
        "Fetch a tax rate",
        {"tax_rate_id": _TAX_RATE_ID},
        ("tax_rate_id",),
    ),
    _cap(
        "stripe.create_tax_rate",
        "Create a manual tax rate",
        {
            "percentage": {
                "type": "number",
                "description": "Tax rate percentage, e.g. 19.5.",
            },
            "inclusive": _b("Whether the rate is included in the price."),
            **_TAX_RATE_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        ("display_name", "inclusive", "percentage"),
        destructive=True,
    ),
    _cap(
        "stripe.update_tax_rate",
        "Update or archive a tax rate",
        {"tax_rate_id": _TAX_RATE_ID, **_TAX_RATE_PROPS},
        ("tax_rate_id",),
        destructive=True,
    ),
    _list_cap("stripe.list_tax_codes", "List Stripe product tax codes"),
    _cap(
        "stripe.get_tax_code",
        "Fetch a product tax code",
        {
            "tax_code_id": _ref(
                "stripe.list_tax_codes", "Tax code ID (txcd_...) from list_tax_codes."
            )
        },
        ("tax_code_id",),
    ),
    _list_cap(
        "stripe.list_shipping_rates",
        "List shipping rates, filtered by currency, active state or creation time",
        {
            "currency": _s("Only rates in this three-letter currency code."),
            "active": _b("Only active or archived rates."),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_shipping_rate",
        "Fetch a shipping rate",
        {"shipping_rate_id": _SHIPPING_RATE_ID},
        ("shipping_rate_id",),
    ),
    _cap(
        "stripe.create_shipping_rate",
        "Create a shipping rate for Checkout and invoices",
        {
            "display_name": _s("Name shown to customers, e.g. Ground shipping."),
            "type": _s("Rate type.", enum=["fixed_amount"]),
            "fixed_amount": _o("Price of the rate: amount and currency."),
            "delivery_estimate": _o(
                "Delivery window: minimum and maximum, each with unit and value."
            ),
            "tax_behavior": _TAX_BEHAVIOR,
            "tax_code": _ref(
                "stripe.list_tax_codes", "Tax code ID (txcd_...) from list_tax_codes."
            ),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("display_name",),
        destructive=True,
    ),
    _cap(
        "stripe.update_shipping_rate",
        "Update or archive a shipping rate",
        {
            "shipping_rate_id": _SHIPPING_RATE_ID,
            "active": _b("Whether the rate can be used for new purchases."),
            "fixed_amount": _o("Currency options for the amount."),
            "tax_behavior": _TAX_BEHAVIOR,
            "metadata": _METADATA,
        },
        ("shipping_rate_id",),
        destructive=True,
    ),
]

# ---- Checkout, payment links, customer portal -------------------------------

_CHECKOUT_SESSION_ID = _ref(
    "stripe.list_checkout_sessions",
    "Checkout Session ID (cs_...) from list_checkout_sessions.",
)
_PAYMENT_LINK_ID = _ref(
    "stripe.list_payment_links", "Payment link ID (plink_...) from list_payment_links."
)
_PORTAL_CONFIG_ID = _ref(
    "stripe.list_billing_portal_configurations",
    "Portal configuration ID (bpc_...) from list_billing_portal_configurations.",
)
_PAYMENT_LINK_PROPS = {
    "after_completion": _o(
        "What happens after payment: type redirect or hosted_confirmation."
    ),
    "allow_promotion_codes": _b("Let customers enter promotion codes."),
    "automatic_tax": _o("Set enabled true to calculate tax with Stripe Tax."),
    "billing_address_collection": _s(
        "When to collect a billing address.", enum=["auto", "required"]
    ),
    "custom_fields": _a(
        "Up to three extra fields to collect, each with key, label and type."
    ),
    "custom_text": _o(
        "Extra text shown at submit, shipping address or terms of service."
    ),
    "customer_creation": _s(
        "When to create a Customer for one-time payments.",
        enum=["always", "if_required"],
    ),
    "inactive_message": _s("Message shown when the link is deactivated."),
    "invoice_creation": _o(
        "Set enabled true to create an invoice for one-time payments."
    ),
    "metadata": _METADATA,
    "payment_method_collection": _s(
        "Whether a payment method is required for free trials.",
        enum=["always", "if_required"],
    ),
    "payment_method_types": _a("Payment method types to offer, e.g. card.", "string"),
    "phone_number_collection": _o("Set enabled true to collect a phone number."),
    "restrictions": _o("Limit completions: completed_sessions with a limit."),
    "shipping_address_collection": _o(
        "allowed_countries list of two-letter country codes."
    ),
    "submit_type": _s(
        "Label of the pay button.", enum=["auto", "book", "donate", "pay", "subscribe"]
    ),
    "subscription_data": _o(
        "Subscription settings, e.g. trial_period_days, description."
    ),
    "tax_id_collection": _o("Set enabled true to collect customer tax IDs."),
}
_FEEDBACK_OPTION_ID = _ref(
    "stripe.list_billing_feedback_options",
    "Feedback option ID from list_billing_feedback_options.",
)
_FEEDBACK_TEXT = _s("Text customers see when canceling, max 100 chars.", maxLength=100)
_PORTAL_PROPS = {
    "business_profile": _o("headline, privacy_policy_url and terms_of_service_url."),
    "default_return_url": _s("URL customers return to when leaving the portal."),
    "login_page": _o("Set enabled true for a shareable portal login link."),
    "metadata": _METADATA,
    "name": _s("Internal name for the configuration."),
}

CAPABILITIES += [
    _cap(
        "stripe.get_checkout_session",
        "Fetch a Checkout Session",
        {"checkout_session_id": _CHECKOUT_SESSION_ID},
        ("checkout_session_id",),
    ),
    _list_cap(
        "stripe.list_checkout_session_line_items",
        "List the line items of a Checkout Session",
        {"checkout_session_id": _CHECKOUT_SESSION_ID},
        ("checkout_session_id",),
    ),
    _cap(
        "stripe.update_checkout_session",
        "Update an open Checkout Session",
        {
            "checkout_session_id": _CHECKOUT_SESSION_ID,
            "metadata": _METADATA,
            "line_items": _a(
                "Line items to change, each with id or price, and quantity."
            ),
            "shipping_options": _a("Shipping options, each with a shipping_rate ID."),
            "collected_information": _o(
                "Shipping details collected from the customer."
            ),
        },
        ("checkout_session_id",),
        destructive=True,
    ),
    _cap(
        "stripe.expire_checkout_session",
        "Expire an open Checkout Session so it can't be paid",
        {"checkout_session_id": _CHECKOUT_SESSION_ID},
        ("checkout_session_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_payment_links",
        "List payment links, filtered by active state",
        {"active": _b("Only active or deactivated links.")},
    ),
    _cap(
        "stripe.get_payment_link",
        "Fetch a payment link",
        {"payment_link_id": _PAYMENT_LINK_ID},
        ("payment_link_id",),
    ),
    _list_cap(
        "stripe.list_payment_link_line_items",
        "List the line items of a payment link",
        {"payment_link_id": _PAYMENT_LINK_ID},
        ("payment_link_id",),
    ),
    _cap(
        "stripe.create_payment_link",
        "Create a shareable payment link",
        {
            "line_items": _a(
                "Items to sell, each with price (price_...) and quantity."
            ),
            "currency": _s("Three-letter ISO currency code for multi-currency prices."),
            "shipping_options": _a("Shipping options, each with a shipping_rate ID."),
            **_PAYMENT_LINK_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        ("line_items",),
        destructive=True,
    ),
    _cap(
        "stripe.update_payment_link",
        "Update or deactivate a payment link",
        {
            "payment_link_id": _PAYMENT_LINK_ID,
            "active": _b("Set false to deactivate the link."),
            "line_items": _a("Line items to change, each with id and quantity."),
            **_PAYMENT_LINK_PROPS,
        },
        ("payment_link_id",),
        destructive=True,
    ),
    _cap(
        "stripe.create_billing_portal_session",
        "Create a customer portal link for a customer to manage billing",
        {
            "customer": _CUSTOMER,
            "return_url": _s("URL the customer returns to when leaving the portal."),
            "configuration": _PORTAL_CONFIG_ID,
            "flow_data": _o("Deep link into a flow, e.g. type payment_method_update."),
            "locale": _s("IETF language tag for the portal, e.g. en or auto."),
        },
        ("customer",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_billing_portal_configurations",
        "List customer portal configurations",
        {
            "active": _b("Only active or inactive configurations."),
            "is_default": _b("Only the default configuration."),
        },
    ),
    _cap(
        "stripe.get_billing_portal_configuration",
        "Fetch a customer portal configuration",
        {"configuration_id": _PORTAL_CONFIG_ID},
        ("configuration_id",),
    ),
    _cap(
        "stripe.create_billing_portal_configuration",
        "Create a customer portal configuration",
        {
            "features": _o(
                "Portal features, e.g. invoice_history, subscription_cancel."
            ),
            **_PORTAL_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        ("features",),
        destructive=True,
    ),
    _cap(
        "stripe.update_billing_portal_configuration",
        "Update a customer portal configuration",
        {
            "configuration_id": _PORTAL_CONFIG_ID,
            "active": _b("Whether the configuration can be used for new sessions."),
            "features": _o(
                "Portal features, e.g. invoice_history, subscription_cancel."
            ),
            **_PORTAL_PROPS,
        },
        ("configuration_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_billing_feedback_options",
        "List the reasons customers can pick when canceling in the portal",
        {"status": _s("Option status.", enum=["active", "inactive"])},
    ),
    _cap(
        "stripe.get_billing_feedback_option",
        "Fetch a portal cancellation feedback option",
        {"feedback_option_id": _FEEDBACK_OPTION_ID},
        ("feedback_option_id",),
    ),
    _cap(
        "stripe.create_billing_feedback_option",
        "Add a reason customers can pick when canceling in the portal",
        {
            "description": _FEEDBACK_TEXT,
            "idempotency_key": _RETRY_KEY,
        },
        ("description",),
        destructive=True,
    ),
    _cap(
        "stripe.update_billing_feedback_option",
        "Change the text of a portal cancellation feedback option",
        {"feedback_option_id": _FEEDBACK_OPTION_ID, "description": _FEEDBACK_TEXT},
        ("feedback_option_id", "description"),
        destructive=True,
    ),
    _cap(
        "stripe.deactivate_billing_feedback_option",
        "Deactivate a feedback option so portal configurations can no longer use it",
        {"feedback_option_id": _FEEDBACK_OPTION_ID},
        ("feedback_option_id",),
        destructive=True,
    ),
]

# ---- Money movement: payouts, transfers, fees, top-ups, accounts ------------

_PAYOUT_ID = _ref("stripe.list_payouts", "Payout ID (po_...) from list_payouts.")
_TRANSFER_ID = _ref(
    "stripe.list_transfers", "Transfer ID (tr_...) from list_transfers."
)
_REVERSAL_ID = _s("Transfer reversal ID (trr_...) from list_transfer_reversals.")
_FEE_ID = _ref(
    "stripe.list_application_fees",
    "Application fee ID (fee_...) from list_application_fees.",
)
_FEE_REFUND_ID = _s("Fee refund ID (fr_...) from list_application_fee_refunds.")
_TOPUP_ID = _ref("stripe.list_topups", "Top-up ID (tu_...) from list_topups.")
_ACCOUNT_ID = _ref(
    "stripe.list_connected_accounts",
    "Connected account ID (acct_...) from list_connected_accounts.",
)

CAPABILITIES += [
    _cap(
        "stripe.update_payout",
        "Update a payout's metadata",
        {"payout_id": _PAYOUT_ID, "metadata": _METADATA},
        ("payout_id", "metadata"),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_payout",
        "Cancel a pending payout and return the funds to the balance",
        {"payout_id": _PAYOUT_ID},
        ("payout_id",),
        destructive=True,
    ),
    _cap(
        "stripe.reverse_payout",
        "Reverse a paid payout back into the Stripe balance",
        {
            "payout_id": _PAYOUT_ID,
            "metadata": _METADATA,
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("payout_id", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.get_balance_transaction",
        "Fetch a single balance transaction",
        {
            "balance_transaction_id": _ref(
                "stripe.list_balance_transactions",
                "Balance transaction ID (txn_...) from list_balance_transactions.",
            )
        },
        ("balance_transaction_id",),
    ),
    _list_cap(
        "stripe.list_transfers",
        "List transfers to connected accounts",
        {
            "destination": _ACCOUNT_ID,
            "transfer_group": _s("Only transfers in this transfer group."),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_transfer",
        "Fetch a transfer",
        {"transfer_id": _TRANSFER_ID},
        ("transfer_id",),
    ),
    _cap(
        "stripe.update_transfer",
        "Update a transfer's description or metadata",
        {
            "transfer_id": _TRANSFER_ID,
            "description": _s("Free-text description of the transfer."),
            "metadata": _METADATA,
        },
        ("transfer_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_transfer_reversals",
        "List reversals of a transfer",
        {"transfer_id": _TRANSFER_ID},
        ("transfer_id",),
    ),
    _cap(
        "stripe.get_transfer_reversal",
        "Fetch a transfer reversal",
        {"transfer_id": _TRANSFER_ID, "reversal_id": _REVERSAL_ID},
        ("transfer_id", "reversal_id"),
    ),
    _cap(
        "stripe.create_transfer_reversal",
        "Pull funds back from a connected account by reversing a transfer",
        {
            "transfer_id": _TRANSFER_ID,
            "amount": _i(
                "Amount to reverse in the smallest currency unit; default is all."
            ),
            "description": _s("Free-text description of the reversal."),
            "metadata": _METADATA,
            "refund_application_fee": _b(
                "Also refund the application fee proportionally."
            ),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("transfer_id", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.update_transfer_reversal",
        "Update a transfer reversal's metadata",
        {
            "transfer_id": _TRANSFER_ID,
            "reversal_id": _REVERSAL_ID,
            "metadata": _METADATA,
        },
        ("transfer_id", "reversal_id", "metadata"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_application_fees",
        "List application fees collected from connected accounts",
        {
            "charge": _ref(
                "stripe.list_charges", "Only fees on this charge ID (ch_...)."
            ),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_application_fee",
        "Fetch an application fee",
        {"application_fee_id": _FEE_ID},
        ("application_fee_id",),
    ),
    _list_cap(
        "stripe.list_application_fee_refunds",
        "List refunds of an application fee",
        {"application_fee_id": _FEE_ID},
        ("application_fee_id",),
    ),
    _cap(
        "stripe.get_application_fee_refund",
        "Fetch an application fee refund",
        {"application_fee_id": _FEE_ID, "refund_id": _FEE_REFUND_ID},
        ("application_fee_id", "refund_id"),
    ),
    _cap(
        "stripe.create_application_fee_refund",
        "Refund an application fee to the connected account",
        {
            "application_fee_id": _FEE_ID,
            "amount": _i(
                "Amount to refund in the smallest currency unit; default is all."
            ),
            "metadata": _METADATA,
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("application_fee_id", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.update_application_fee_refund",
        "Update an application fee refund's metadata",
        {
            "application_fee_id": _FEE_ID,
            "refund_id": _FEE_REFUND_ID,
            "metadata": _METADATA,
        },
        ("application_fee_id", "refund_id", "metadata"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_topups",
        "List top-ups to the Stripe balance",
        {
            "status": _s(
                "Top-up status.", enum=["canceled", "failed", "pending", "succeeded"]
            ),
            "amount": _o("Amount filter with gt, gte, lt or lte."),
            "created": _CREATED,
        },
    ),
    _cap("stripe.get_topup", "Fetch a top-up", {"topup_id": _TOPUP_ID}, ("topup_id",)),
    _cap(
        "stripe.create_topup",
        "Add funds to the Stripe balance from a bank account",
        {
            "amount": _i("Amount in the smallest currency unit, e.g. cents."),
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "description": _s("Free-text description of the top-up."),
            "metadata": _METADATA,
            "source": _s(
                "Bank source ID to pull funds from; default source when omitted."
            ),
            "statement_descriptor": _s("Text on the bank statement, max 15 chars."),
            "transfer_group": _s("Groups the top-up with related transfers."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("amount", "currency", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.update_topup",
        "Update a top-up's description or metadata",
        {
            "topup_id": _TOPUP_ID,
            "description": _s("Free-text description of the top-up."),
            "metadata": _METADATA,
        },
        ("topup_id",),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_topup",
        "Cancel a pending top-up",
        {"topup_id": _TOPUP_ID},
        ("topup_id",),
        destructive=True,
    ),
    _cap("stripe.get_account", "Get the connected Stripe account's details", {}),
    _list_cap(
        "stripe.list_connected_accounts",
        "List accounts connected to this platform account",
        {"created": _CREATED},
    ),
    _cap(
        "stripe.get_connected_account",
        "Fetch a connected account",
        {"account_id": _ACCOUNT_ID},
        ("account_id",),
    ),
    _list_cap("stripe.list_country_specs", "List supported countries and their rules"),
    _cap(
        "stripe.get_country_spec",
        "Get payment methods, currencies and verification fields for a country",
        {
            "country": _ref(
                "stripe.list_country_specs", "Two-letter ISO country code, e.g. US."
            )
        },
        ("country",),
    ),
]

# ---- Disputes, Radar, webhook endpoints, files ------------------------------

_REVIEW_ID = _ref("stripe.list_reviews", "Review ID (prv_...) from list_reviews.")
_VALUE_LIST_ID = _ref(
    "stripe.list_value_lists", "Value list ID (rsl_...) from list_value_lists."
)
_VALUE_LIST_ITEM_ID = _s("Value list item ID (rsli_...) from list_value_list_items.")
_WEBHOOK_ENDPOINT_ID = _ref(
    "stripe.list_webhook_endpoints",
    "Webhook endpoint ID (we_...) from list_webhook_endpoints.",
)
_FILE_ID = _ref("stripe.list_files", "File ID (file_...) from list_files.")
_FILE_LINK_ID = _ref(
    "stripe.list_file_links", "File link ID (link_...) from list_file_links."
)
_ENABLED_EVENTS = _a(
    "Event types to send, e.g. charge.succeeded, or * for all.", "string"
)

CAPABILITIES += [
    _cap(
        "stripe.close_dispute",
        "Close a dispute and accept the loss",
        {
            "dispute_id": _ref(
                "stripe.list_disputes", "Dispute ID (dp_ or du_...) from list_disputes."
            )
        },
        ("dispute_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_early_fraud_warnings",
        "List early fraud warnings from card issuers",
        {
            "charge": _ref(
                "stripe.list_charges", "Only warnings for this charge ID (ch_...)."
            ),
            "payment_intent": _ref(
                "stripe.list_payment_intents",
                "Only warnings for this PaymentIntent ID (pi_...).",
            ),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_early_fraud_warning",
        "Fetch an early fraud warning",
        {
            "early_fraud_warning_id": _ref(
                "stripe.list_early_fraud_warnings",
                "Warning ID (issfr_...) from list_early_fraud_warnings.",
            )
        },
        ("early_fraud_warning_id",),
    ),
    _list_cap("stripe.list_reviews", "List open Radar reviews", {"created": _CREATED}),
    _cap(
        "stripe.get_review",
        "Fetch a Radar review",
        {"review_id": _REVIEW_ID},
        ("review_id",),
    ),
    _cap(
        "stripe.approve_review",
        "Approve a payment held for Radar review",
        {"review_id": _REVIEW_ID},
        ("review_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_value_lists",
        "List Radar allow and block lists",
        {
            "alias": _s("Only the list with this alias."),
            "contains": _s("Only lists that contain this value."),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_value_list",
        "Fetch a Radar value list",
        {"value_list_id": _VALUE_LIST_ID},
        ("value_list_id",),
    ),
    _cap(
        "stripe.create_value_list",
        "Create a Radar value list for rules",
        {
            "alias": _s("Name used in Radar rules, letters, digits and underscores."),
            "name": _s("Human-readable name of the list."),
            "item_type": _s(
                "Type of values in the list.",
                enum=[
                    "account",
                    "card_bin",
                    "card_fingerprint",
                    "case_sensitive_string",
                    "country",
                    "crypto_fingerprint",
                    "customer_id",
                    "email",
                    "ip_address",
                    "sepa_debit_fingerprint",
                    "string",
                    "us_bank_account_fingerprint",
                ],
            ),
            "metadata": _METADATA,
        },
        ("alias", "name"),
        destructive=True,
    ),
    _cap(
        "stripe.update_value_list",
        "Rename a Radar value list or change its metadata",
        {
            "value_list_id": _VALUE_LIST_ID,
            "alias": _s("Name used in Radar rules, letters, digits and underscores."),
            "name": _s("Human-readable name of the list."),
            "metadata": _METADATA,
        },
        ("value_list_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_value_list",
        "Delete a Radar value list not used in any rule",
        {"value_list_id": _VALUE_LIST_ID},
        ("value_list_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_value_list_items",
        "List the values in a Radar value list",
        {
            "value_list": _VALUE_LIST_ID,
            "value": _s("Only items with this exact value."),
            "created": _CREATED,
        },
        ("value_list",),
    ),
    _cap(
        "stripe.get_value_list_item",
        "Fetch a Radar value list item",
        {"value_list_item_id": _VALUE_LIST_ITEM_ID},
        ("value_list_item_id",),
    ),
    _cap(
        "stripe.create_value_list_item",
        "Add a value to a Radar value list",
        {
            "value_list": _VALUE_LIST_ID,
            "value": _s("Value to add, matching the list's item_type."),
        },
        ("value", "value_list"),
        destructive=True,
    ),
    _cap(
        "stripe.delete_value_list_item",
        "Remove a value from a Radar value list",
        {"value_list_item_id": _VALUE_LIST_ITEM_ID},
        ("value_list_item_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_webhook_endpoints",
        "List webhook endpoints (signing secrets removed)",
    ),
    _cap(
        "stripe.get_webhook_endpoint",
        "Fetch a webhook endpoint (signing secret removed)",
        {"webhook_endpoint_id": _WEBHOOK_ENDPOINT_ID},
        ("webhook_endpoint_id",),
    ),
    _cap(
        "stripe.create_webhook_endpoint",
        "Register a webhook endpoint; the signing secret is not returned",
        {
            "url": _s("HTTPS URL that receives the events."),
            "enabled_events": _ENABLED_EVENTS,
            "api_version": _s("API version for event payloads, e.g. 2025-03-31.basil."),
            "connect": _b(
                "Receive events from connected accounts instead of this account."
            ),
            "description": _s("Free-text description of the endpoint."),
            "metadata": _METADATA,
        },
        ("url", "enabled_events"),
        destructive=True,
    ),
    _cap(
        "stripe.update_webhook_endpoint",
        "Change a webhook endpoint's URL, events or enabled state",
        {
            "webhook_endpoint_id": _WEBHOOK_ENDPOINT_ID,
            "url": _s("HTTPS URL that receives the events."),
            "enabled_events": _ENABLED_EVENTS,
            "disabled": _b("Set true to stop sending events to this endpoint."),
            "description": _s("Free-text description of the endpoint."),
            "metadata": _METADATA,
        },
        ("webhook_endpoint_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_webhook_endpoint",
        "Delete a webhook endpoint",
        {"webhook_endpoint_id": _WEBHOOK_ENDPOINT_ID},
        ("webhook_endpoint_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_files",
        "List uploaded files such as dispute evidence and identity documents",
        {
            "purpose": _s("Only files with this purpose, e.g. dispute_evidence."),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_file",
        "Fetch a file's metadata",
        {"file_id": _FILE_ID},
        ("file_id",),
    ),
    _list_cap(
        "stripe.list_file_links",
        "List shareable file links",
        {
            "file": _FILE_ID,
            "expired": _b("Only expired or unexpired links."),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_file_link",
        "Fetch a file link",
        {"file_link_id": _FILE_LINK_ID},
        ("file_link_id",),
    ),
    _cap(
        "stripe.create_file_link",
        "Create a public URL for a file",
        {
            "file": _FILE_ID,
            "expires_at": _i("Unix timestamp when the link stops working."),
            "metadata": _METADATA,
        },
        ("file",),
        destructive=True,
    ),
    _cap(
        "stripe.update_file_link",
        "Change a file link's expiry or metadata",
        {
            "file_link_id": _FILE_LINK_ID,
            "expires_at": _s(
                "Unix timestamp as a string, or now to expire it immediately."
            ),
            "metadata": _METADATA,
        },
        ("file_link_id",),
        destructive=True,
    ),
]

# ---- Billing meters, credits and alerts ------------------------------------

_METER_ID = _ref(
    "stripe.list_billing_meters", "Meter ID (mtr_...) from list_billing_meters."
)
_CREDIT_GRANT_ID = _ref(
    "stripe.list_billing_credit_grants",
    "Credit grant ID (credgr_...) from list_billing_credit_grants.",
)
_CREDIT_TXN_ID = _ref(
    "stripe.list_billing_credit_balance_transactions",
    "Credit balance transaction ID (cbtxn_...) from the transactions list.",
)
_ALERT_ID = _ref(
    "stripe.list_billing_alerts",
    "Billing alert ID (alrt_...) from list_billing_alerts.",
)

CAPABILITIES += [
    _list_cap(
        "stripe.list_billing_meters",
        "List usage meters",
        {"status": _s("Meter status.", enum=["active", "inactive"])},
    ),
    _cap(
        "stripe.get_billing_meter",
        "Fetch a usage meter",
        {"meter_id": _METER_ID},
        ("meter_id",),
    ),
    _cap(
        "stripe.create_billing_meter",
        "Create a usage meter that aggregates meter events",
        {
            "display_name": _s("Name shown in the Dashboard."),
            "event_name": _s(
                "Event name your meter events will send, e.g. api_requests."
            ),
            "default_aggregation": _o(
                "How to aggregate events: formula sum, count or last."
            ),
            "customer_mapping": _o(
                "Payload key that holds the customer ID: event_payload_key, type."
            ),
            "event_time_window": _s("Pre-aggregation window.", enum=["day", "hour"]),
            "value_settings": _o(
                "Payload key that holds the usage value: event_payload_key."
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("display_name", "event_name", "default_aggregation"),
        destructive=True,
    ),
    _cap(
        "stripe.update_billing_meter",
        "Rename a usage meter",
        {"meter_id": _METER_ID, "display_name": _s("Name shown in the Dashboard.")},
        ("meter_id", "display_name"),
        destructive=True,
    ),
    _cap(
        "stripe.deactivate_billing_meter",
        "Deactivate a usage meter so it stops accepting events",
        {"meter_id": _METER_ID},
        ("meter_id",),
        destructive=True,
    ),
    _cap(
        "stripe.reactivate_billing_meter",
        "Reactivate a deactivated usage meter",
        {"meter_id": _METER_ID},
        ("meter_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_billing_meter_event_summaries",
        "List aggregated usage for a customer on a meter over a time range",
        {
            "meter_id": _METER_ID,
            "customer": _CUSTOMER,
            "start_time": _i(
                "Start of the range, Unix timestamp aligned to the window."
            ),
            "end_time": _i("End of the range, Unix timestamp aligned to the window."),
            "value_grouping_window": _s(
                "Return one summary per window.", enum=["day", "hour"]
            ),
        },
        ("meter_id", "customer", "start_time", "end_time"),
    ),
    _cap(
        "stripe.create_billing_meter_event",
        "Report billable usage for a customer on a meter",
        {
            "event_name": _s("Event name of the meter, from list_billing_meters."),
            "payload": _o(
                "Event body: stripe_customer_id and value, keyed as the meter maps them."
            ),
            "identifier": _s("Unique event ID; Stripe drops repeats within 24 hours."),
            "timestamp": _i("When the usage happened, Unix timestamp; default is now."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("event_name", "payload", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.create_billing_meter_event_adjustment",
        "Cancel a previously reported meter event",
        {
            "event_name": _s("Event name of the meter, from list_billing_meters."),
            "cancel": _o("Event to cancel, as an object with its identifier."),
            "type": _s(
                "Adjustment type; defaults to cancel, the only type.",
                enum=["cancel"],
                default="cancel",
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("event_name", "cancel"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_billing_credit_grants",
        "List credit grants with their amounts and expiry, filtered by customer",
        {"customer": _CUSTOMER},
    ),
    _cap(
        "stripe.get_billing_credit_grant",
        "Fetch a billing credit grant",
        {"credit_grant_id": _CREDIT_GRANT_ID},
        ("credit_grant_id",),
    ),
    _cap(
        "stripe.create_billing_credit_grant",
        "Grant billing credits a customer can spend on usage",
        {
            "customer": _CUSTOMER,
            "amount": _o(
                "Credit amount: type monetary with monetary currency and value."
            ),
            "applicability_config": _o(
                "Which prices the credit applies to: scope with price_type."
            ),
            "category": _s("Credit category.", enum=["paid", "promotional"]),
            "effective_at": _i("When the credit becomes usable, Unix timestamp."),
            "expires_at": _i("When the credit expires, Unix timestamp."),
            "metadata": _METADATA,
            "name": _s("Short label shown on invoices."),
            "priority": _i("Spend order, 0 to 100; lower spends first."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("customer", "amount", "applicability_config", "category", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.update_billing_credit_grant",
        "Change a credit grant's expiry or metadata",
        {
            "credit_grant_id": _CREDIT_GRANT_ID,
            "expires_at": _i("When the credit expires, Unix timestamp."),
            "metadata": _METADATA,
        },
        ("credit_grant_id",),
        destructive=True,
    ),
    _cap(
        "stripe.expire_billing_credit_grant",
        "Expire a credit grant now",
        {"credit_grant_id": _CREDIT_GRANT_ID},
        ("credit_grant_id",),
        destructive=True,
    ),
    _cap(
        "stripe.void_billing_credit_grant",
        "Void a credit grant so its remaining credit can't be used",
        {"credit_grant_id": _CREDIT_GRANT_ID},
        ("credit_grant_id",),
        destructive=True,
    ),
    _cap(
        "stripe.get_billing_credit_balance_summary",
        "Fetch a customer's available credit balance",
        {
            "customer": _CUSTOMER,
            "filter": _o(
                "Which credits to sum: type applicability_scope or credit_grant."
            ),
        },
        ("customer", "filter"),
    ),
    _list_cap(
        "stripe.list_billing_credit_balance_transactions",
        "List credit balance transactions for a customer",
        {"customer": _CUSTOMER, "credit_grant": _CREDIT_GRANT_ID},
        ("customer",),
    ),
    _cap(
        "stripe.get_billing_credit_balance_transaction",
        "Fetch a credit balance transaction",
        {"credit_balance_transaction_id": _CREDIT_TXN_ID},
        ("credit_balance_transaction_id",),
    ),
    _list_cap(
        "stripe.list_billing_alerts",
        "List billing usage alerts",
        {"alert_type": _s("Alert type.", enum=["usage_threshold"]), "meter": _METER_ID},
    ),
    _cap(
        "stripe.get_billing_alert",
        "Fetch a billing usage alert",
        {"alert_id": _ALERT_ID},
        ("alert_id",),
    ),
    _cap(
        "stripe.create_billing_alert",
        "Create an alert that fires when metered usage crosses a threshold",
        {
            "alert_type": _s("Alert type.", enum=["usage_threshold"]),
            "title": _s("Name shown in the Dashboard and in the alert event."),
            "usage_threshold": _o(
                "Threshold: gte, meter, recurrence one_time, optional filters."
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("alert_type", "title", "usage_threshold"),
        destructive=True,
    ),
    _cap(
        "stripe.activate_billing_alert",
        "Activate a billing alert",
        {"alert_id": _ALERT_ID},
        ("alert_id",),
        destructive=True,
    ),
    _cap(
        "stripe.deactivate_billing_alert",
        "Pause a billing alert",
        {"alert_id": _ALERT_ID},
        ("alert_id",),
        destructive=True,
    ),
    _cap(
        "stripe.archive_billing_alert",
        "Archive a billing alert permanently",
        {"alert_id": _ALERT_ID},
        ("alert_id",),
        destructive=True,
    ),
]

# ---- Test clocks, entitlements, invoice templates --------------------------

_TEST_CLOCK_ID = _ref(
    "stripe.list_test_clocks", "Test clock ID (clock_...) from list_test_clocks."
)
_FEATURE_ID = _ref(
    "stripe.list_entitlement_features",
    "Feature ID (feat_...) from list_entitlement_features.",
)
_ACTIVE_ENTITLEMENT_ID = _ref(
    "stripe.list_active_entitlements",
    "Active entitlement ID (ent_...) from list_active_entitlements.",
)
_TEMPLATE_ID = _ref(
    "stripe.list_invoice_rendering_templates",
    "Template ID (inrtem_...) from list_invoice_rendering_templates.",
)
_INVOICE_LINE_ID = _s("Invoice line item ID (il_...) from list_invoice_lines.")

CAPABILITIES += [
    _list_cap("stripe.list_test_clocks", "List test clocks (test mode)", {}),
    _cap(
        "stripe.get_test_clock",
        "Fetch a test clock (test mode)",
        {"test_clock_id": _TEST_CLOCK_ID},
        ("test_clock_id",),
    ),
    _cap(
        "stripe.create_test_clock",
        "Create a test clock to simulate billing over time (test mode)",
        {
            "frozen_time": _i("Starting time of the clock, Unix timestamp."),
            "name": _s("Label for the clock."),
        },
        ("frozen_time",),
        destructive=True,
    ),
    _cap(
        "stripe.advance_test_clock",
        "Move a test clock forward, running billing events in between (test mode)",
        {
            "test_clock_id": _TEST_CLOCK_ID,
            "frozen_time": _i(
                "Time to advance to, Unix timestamp later than the current one."
            ),
        },
        ("test_clock_id", "frozen_time"),
        destructive=True,
    ),
    _cap(
        "stripe.delete_test_clock",
        "Delete a test clock and its test objects (test mode)",
        {"test_clock_id": _TEST_CLOCK_ID},
        ("test_clock_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_entitlement_features",
        "List features products can grant, filtered by lookup_key or archived",
        {
            "lookup_key": _s("Only the feature with this lookup key."),
            "archived": _b("Only archived (true) or active (false) features."),
        },
    ),
    _cap(
        "stripe.get_entitlement_feature",
        "Fetch an entitlement feature",
        {"feature_id": _FEATURE_ID},
        ("feature_id",),
    ),
    _cap(
        "stripe.create_entitlement_feature",
        "Create a feature that products can grant to customers",
        {
            "lookup_key": _s("Stable key your code checks, e.g. sso."),
            "name": _s("Name shown to customers."),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("lookup_key", "name"),
        destructive=True,
    ),
    _cap(
        "stripe.update_entitlement_feature",
        "Rename, archive or restore an entitlement feature",
        {
            "feature_id": _FEATURE_ID,
            "active": _b("Set false to archive the feature, true to restore it."),
            "metadata": _METADATA,
            "name": _s("Name shown to customers."),
        },
        ("feature_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_active_entitlements",
        "List the features a customer is currently entitled to",
        {"customer": _CUSTOMER},
        ("customer",),
    ),
    _cap(
        "stripe.get_active_entitlement",
        "Fetch an active entitlement",
        {"active_entitlement_id": _ACTIVE_ENTITLEMENT_ID},
        ("active_entitlement_id",),
    ),
    _list_cap(
        "stripe.list_invoice_rendering_templates",
        "List invoice PDF templates, filtered by status",
        {"status": _s("Template status.", enum=["active", "archived"])},
    ),
    _cap(
        "stripe.get_invoice_rendering_template",
        "Fetch an invoice rendering template",
        {
            "template_id": _TEMPLATE_ID,
            "version": _i("Template version to fetch; default is the latest."),
        },
        ("template_id",),
    ),
    _cap(
        "stripe.archive_invoice_rendering_template",
        "Archive an invoice rendering template",
        {"template_id": _TEMPLATE_ID},
        ("template_id",),
        destructive=True,
    ),
    _cap(
        "stripe.unarchive_invoice_rendering_template",
        "Restore an archived invoice rendering template",
        {"template_id": _TEMPLATE_ID},
        ("template_id",),
        destructive=True,
    ),
    _cap(
        "stripe.update_invoice_line",
        "Update one line item on a draft invoice",
        {
            "invoice_id": _INVOICE_ID,
            "line_item_id": _INVOICE_LINE_ID,
            "amount": _i("Line amount in the smallest currency unit."),
            "description": _s("Line description shown on the invoice."),
            "discountable": _b("Whether invoice-level discounts apply to this line."),
            "discounts": _a(
                "Discounts for this line, each with a coupon or discount ID."
            ),
            "metadata": _METADATA,
            "period": _o("Service period with start and end Unix timestamps."),
            "price_data": _o("Inline price: currency, product, unit_amount."),
            "pricing": _o("Price to use, as an object with a price ID."),
            "quantity": _i("Quantity of the line item."),
            "tax_amounts": _a("Tax amounts for this line, when not using Stripe Tax."),
            "tax_rates": _a("Tax rate IDs from list_tax_rates.", "string"),
        },
        ("invoice_id", "line_item_id"),
        destructive=True,
    ),
    _cap(
        "stripe.attach_invoice_payment",
        "Attach an existing PaymentIntent payment to an invoice",
        {
            "invoice_id": _INVOICE_ID,
            "payment_intent": _PI_ID,
            "payment_record": _s(
                "Payment record ID (prec_...) for a payment made outside Stripe."
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("invoice_id",),
        destructive=True,
    ),
]

# ---- Payment method configurations, amount details -------------------------

_PMC_ID = _ref(
    "stripe.list_payment_method_configurations",
    "Configuration ID (pmc_...) from list_payment_method_configurations.",
)
_PMC_METHODS = _o(
    "Per-method settings, e.g. {card: {display_preference: {preference: on}}}."
)

CAPABILITIES += [
    _list_cap(
        "stripe.list_payment_method_configurations",
        "List payment method configurations, filtered by Connect application",
        {
            "application": _s(
                "Only configurations for this Connect application ID (ca_...)."
            )
        },
    ),
    _cap(
        "stripe.get_payment_method_configuration",
        "Fetch a payment method configuration",
        {"payment_method_configuration_id": _PMC_ID},
        ("payment_method_configuration_id",),
    ),
    _cap(
        "stripe.create_payment_method_configuration",
        "Create a payment method configuration for checkout and elements",
        {
            "name": _s("Configuration name shown in the Dashboard."),
            "parent": _s("Parent configuration ID (pmc_...) for connected accounts."),
            "payment_methods": _PMC_METHODS,
            "idempotency_key": _RETRY_KEY,
        },
        destructive=True,
    ),
    _cap(
        "stripe.update_payment_method_configuration",
        "Turn payment methods on or off in a configuration",
        {
            "payment_method_configuration_id": _PMC_ID,
            "active": _b("Set false to deactivate the configuration."),
            "name": _s("Configuration name shown in the Dashboard."),
            "payment_methods": _PMC_METHODS,
        },
        ("payment_method_configuration_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_payment_intent_amount_details_line_items",
        "List the line items recorded in a PaymentIntent's amount details",
        {"payment_intent_id": _PI_ID},
        ("payment_intent_id",),
    ),
]

# ---- Stripe Tax ------------------------------------------------------------

_TAX_CALC_ID = _s("Tax calculation ID (taxcalc_...) from create_tax_calculation.")
_TAX_TXN_ID = _s("Tax transaction ID (tax_...) from a create_tax_transaction call.")
_TAX_REGISTRATION_ID = _ref(
    "stripe.list_tax_registrations",
    "Tax registration ID (taxreg_...) from list_tax_registrations.",
)
_ACCOUNT_TAX_ID = _ref(
    "stripe.list_tax_ids", "Tax ID object ID (txi_...) from list_tax_ids."
)
_TAX_LOCATION_ID = _ref(
    "stripe.list_tax_locations", "Tax location ID from list_tax_locations."
)
_TAX_LOCATION_TYPE = _s(
    "Location type; defaults to performance, the only type.",
    enum=["performance"],
    default="performance",
)
_TAX_REFERENCE = _s(
    "Your unique reference, e.g. an order number; Stripe rejects repeats."
)

CAPABILITIES += [
    _cap(
        "stripe.create_tax_calculation",
        "Calculate tax for a cart with Stripe Tax; the result expires after 90 days",
        {
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "line_items": _a(
                "Items to tax, each with amount, reference and optional tax_code."
            ),
            "customer": _CUSTOMER,
            "customer_details": _o(
                "Customer address and address_source when no customer ID is given."
            ),
            "ship_from_details": _o(
                "Origin address, when it differs from the head office."
            ),
            "shipping_cost": _o("Shipping amount or shipping_rate ID to include."),
            "tax_date": _i("Unix timestamp the tax rates apply at; default is now."),
            "idempotency_key": _RETRY_KEY,
        },
        ("currency", "line_items"),
        destructive=True,
    ),
    _cap(
        "stripe.get_tax_calculation",
        "Fetch a tax calculation",
        {"calculation_id": _TAX_CALC_ID},
        ("calculation_id",),
    ),
    _list_cap(
        "stripe.list_tax_calculation_line_items",
        "List the taxed line items of a tax calculation",
        {"calculation_id": _TAX_CALC_ID},
        ("calculation_id",),
    ),
    _cap(
        "stripe.create_tax_transaction_from_calculation",
        "Record a tax calculation as a tax transaction for reporting",
        {
            "calculation": _TAX_CALC_ID,
            "reference": _TAX_REFERENCE,
            "metadata": _METADATA,
            "posted_at": _i(
                "Unix timestamp the transaction counts toward reports; default is now."
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("calculation", "reference"),
        destructive=True,
    ),
    _cap(
        "stripe.create_tax_transaction_reversal",
        "Reverse all or part of a tax transaction after a refund",
        {
            "mode": _s("Reverse everything or only part.", enum=["full", "partial"]),
            "original_transaction": _TAX_TXN_ID,
            "reference": _TAX_REFERENCE,
            "flat_amount": _i(
                "Partial mode: negative amount to reverse, spread across lines."
            ),
            "line_items": _a(
                "Partial mode: lines to reverse with amount and original_line_item."
            ),
            "metadata": _METADATA,
            "shipping_cost": _o("Partial mode: shipping amount to reverse."),
            "idempotency_key": _RETRY_KEY,
        },
        ("mode", "original_transaction", "reference"),
        destructive=True,
    ),
    _cap(
        "stripe.get_tax_transaction",
        "Fetch a tax transaction",
        {"transaction_id": _TAX_TXN_ID},
        ("transaction_id",),
    ),
    _list_cap(
        "stripe.list_tax_transaction_line_items",
        "List the line items of a tax transaction",
        {"transaction_id": _TAX_TXN_ID},
        ("transaction_id",),
    ),
    _list_cap(
        "stripe.list_tax_registrations",
        "List the places the account is registered to collect tax",
        {
            "status": _s(
                "Registration status.", enum=["active", "all", "expired", "scheduled"]
            )
        },
    ),
    _cap(
        "stripe.get_tax_registration",
        "Fetch a tax registration",
        {"registration_id": _TAX_REGISTRATION_ID},
        ("registration_id",),
    ),
    _cap(
        "stripe.create_tax_registration",
        "Register to collect tax in a country or state",
        {
            "active_from": _s(
                "now, or a Unix timestamp as a string, when collection starts."
            ),
            "country": _s("Two-letter ISO country code, e.g. US."),
            "country_options": _o(
                "Per-country details keyed by country code, e.g. {us: {state, type}}."
            ),
            "expires_at": _i("Unix timestamp when collection stops."),
            "idempotency_key": _RETRY_KEY,
        },
        ("active_from", "country", "country_options"),
        destructive=True,
    ),
    _cap(
        "stripe.update_tax_registration",
        "Change when a tax registration starts or ends",
        {
            "registration_id": _TAX_REGISTRATION_ID,
            "active_from": _s(
                "now, or a Unix timestamp as a string, when collection starts."
            ),
            "expires_at": _s(
                "now, or a Unix timestamp as a string, when collection stops."
            ),
        },
        ("registration_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_tax_locations",
        "List venues used to tax services or tickets by where they happen",
        {"type": _TAX_LOCATION_TYPE},
    ),
    _cap(
        "stripe.get_tax_location",
        "Fetch a tax location and its address",
        {"location_id": _TAX_LOCATION_ID},
        ("location_id",),
    ),
    _cap(
        "stripe.create_tax_location",
        "Create a venue to tax a service or ticket by its location",
        {
            "address": _o(
                "Venue address; country is required, plus line1, city, state."
            ),
            "type": _TAX_LOCATION_TYPE,
            "description": _s(
                "What the venue is, e.g. a concert hall for large events."
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("address",),
        destructive=True,
    ),
    _cap("stripe.get_tax_settings", "Fetch the account's Stripe Tax settings", {}),
    _cap(
        "stripe.update_tax_settings",
        "Update the account's default tax code, tax behavior or head office",
        {
            "defaults": _o("Default tax_behavior and tax_code for products."),
            "head_office": _o("Head office location, as an object with an address."),
        },
        destructive=True,
    ),
    _list_cap(
        "stripe.list_tax_ids",
        "List tax IDs for the account or for any owner",
        {
            "owner": _o(
                "Owner filter: type account, application, customer or self, and its ID."
            )
        },
    ),
    _cap(
        "stripe.get_tax_id", "Fetch a tax ID", {"tax_id": _ACCOUNT_TAX_ID}, ("tax_id",)
    ),
    _cap(
        "stripe.create_tax_id",
        "Add a tax ID for the account or another owner",
        {
            "type": _s("Tax ID type, e.g. eu_vat or us_ein."),
            "value": _s("The tax ID number."),
            "owner": _o(
                "Owner: type account, application, customer or self, and its ID."
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("type", "value"),
        destructive=True,
    ),
    _cap(
        "stripe.delete_tax_id",
        "Delete a tax ID",
        {"tax_id": _ACCOUNT_TAX_ID},
        ("tax_id",),
        destructive=True,
    ),
]

# ---- Identity --------------------------------------------------------------

_VERIFICATION_SESSION_ID = _ref(
    "stripe.list_identity_verification_sessions",
    "Verification session ID (vs_...) from list_identity_verification_sessions.",
)
_VERIFICATION_REPORT_ID = _ref(
    "stripe.list_identity_verification_reports",
    "Verification report ID (vr_...) from list_identity_verification_reports.",
)
_VERIFICATION_TYPE = _s("What to verify.", enum=["document", "id_number"])

CAPABILITIES += [
    _list_cap(
        "stripe.list_identity_verification_sessions",
        "List Identity verification sessions (client secrets removed)",
        {
            "status": _s(
                "Session status.",
                enum=["canceled", "processing", "requires_input", "verified"],
            ),
            "client_reference_id": _s(
                "Only sessions with this reference from your system."
            ),
            "related_customer": _CUSTOMER,
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_identity_verification_session",
        "Fetch an Identity verification session (client secret removed)",
        {"verification_session_id": _VERIFICATION_SESSION_ID},
        ("verification_session_id",),
    ),
    _cap(
        "stripe.create_identity_verification_session",
        "Start an Identity verification; share the returned url with the person",
        {
            "type": _VERIFICATION_TYPE,
            "verification_flow": _s(
                "Verification flow ID (vf_...) from the Dashboard."
            ),
            "client_reference_id": _s(
                "Your reference for this person, e.g. a user ID."
            ),
            "metadata": _METADATA,
            "options": _o(
                "Checks to run, e.g. {document: {require_matching_selfie: true}}."
            ),
            "provided_details": _o("Email and phone to prefill and verify."),
            "related_customer": _CUSTOMER,
            "related_person": _o("Connect person to link: account and person IDs."),
            "return_url": _s("URL the person returns to after the hosted flow."),
            "idempotency_key": _RETRY_KEY,
        },
        destructive=True,
    ),
    _cap(
        "stripe.update_identity_verification_session",
        "Change the checks of an unfinished verification session",
        {
            "verification_session_id": _VERIFICATION_SESSION_ID,
            "type": _s("What to verify.", enum=["document", "id_number"]),
            "metadata": _METADATA,
            "options": _o(
                "Checks to run, e.g. {document: {require_matching_selfie: true}}."
            ),
            "provided_details": _o("Email and phone to prefill and verify."),
        },
        ("verification_session_id",),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_identity_verification_session",
        "Cancel an unfinished verification session",
        {"verification_session_id": _VERIFICATION_SESSION_ID},
        ("verification_session_id",),
        destructive=True,
    ),
    _cap(
        "stripe.redact_identity_verification_session",
        "Permanently delete the personal data collected by a verification session",
        {
            "verification_session_id": _VERIFICATION_SESSION_ID,
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("verification_session_id", "idempotency_key"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_identity_verification_reports",
        "List Identity verification results, filtered by session, type or reference",
        {
            "verification_session": _VERIFICATION_SESSION_ID,
            "type": _s("Report type.", enum=["document", "id_number"]),
            "client_reference_id": _s(
                "Only reports with this reference from your system."
            ),
            "created": _CREATED,
        },
    ),
    _cap(
        "stripe.get_identity_verification_report",
        "Fetch an Identity verification report with its check results",
        {"verification_report_id": _VERIFICATION_REPORT_ID},
        ("verification_report_id",),
    ),
]

# ---- Reporting and Sigma ---------------------------------------------------

_REPORT_TYPE_ID = _ref(
    "stripe.list_report_types",
    "Report type ID, e.g. balance.summary.1, from list_report_types.",
)
_REPORT_RUN_ID = _ref(
    "stripe.list_report_runs", "Report run ID (frr_...) from list_report_runs."
)
_SQR_ID = _ref(
    "stripe.list_scheduled_query_runs",
    "Scheduled query run ID (sqr_...) from list_scheduled_query_runs.",
)

CAPABILITIES += [
    _cap(
        "stripe.list_report_types",
        "List the financial report types available to the account",
        {},
    ),
    _cap(
        "stripe.get_report_type",
        "Fetch a report type with its available date range and columns",
        {"report_type_id": _REPORT_TYPE_ID},
        ("report_type_id",),
    ),
    _list_cap(
        "stripe.list_report_runs", "List financial report runs", {"created": _CREATED}
    ),
    _cap(
        "stripe.get_report_run",
        "Fetch a report run; when it succeeds, result holds the report file",
        {"report_run_id": _REPORT_RUN_ID},
        ("report_run_id",),
    ),
    _cap(
        "stripe.create_report_run",
        "Start a financial report run; poll get_report_run for the result",
        {
            "report_type": _REPORT_TYPE_ID,
            "parameters": _o(
                "Report options such as interval_start, interval_end and columns."
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("report_type",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_scheduled_query_runs", "List Sigma scheduled query runs", {}
    ),
    _cap(
        "stripe.get_scheduled_query_run",
        "Fetch a Sigma scheduled query run and its result file",
        {"scheduled_query_run_id": _SQR_ID},
        ("scheduled_query_run_id",),
    ),
]

# ---- Terminal --------------------------------------------------------------

_TERMINAL_LOCATION_ID = _ref(
    "stripe.list_terminal_locations",
    "Terminal location ID (tml_...) from list_terminal_locations.",
)
_TERMINAL_READER_ID = _ref(
    "stripe.list_terminal_readers", "Reader ID (tmr_...) from list_terminal_readers."
)
_TERMINAL_CONFIG_ID = _ref(
    "stripe.list_terminal_configurations",
    "Terminal configuration ID (tmc_...) from list_terminal_configurations.",
)
_TERMINAL_CONFIG_PROPS = {
    "name": _s("Configuration name shown in the Dashboard."),
    "bbpos_wisepad3": _o("WisePad 3 settings, e.g. splashscreen file ID."),
    "bbpos_wisepos_e": _o("WisePOS E settings, e.g. splashscreen file ID."),
    "offline": _o("Offline mode settings: enabled true or false."),
    "reboot_window": _o("Daily reboot window with start_hour and end_hour, 0 to 23."),
    "stripe_s700": _o("Stripe S700 settings, e.g. splashscreen file ID."),
    "tipping": _o("Tipping options per currency, e.g. {usd: {percentages: [15, 20]}}."),
    "verifone_p400": _o("Verifone P400 settings, e.g. splashscreen file ID."),
    "wifi": _o("Wi-Fi settings: type and the matching credentials object."),
}

CAPABILITIES += [
    _list_cap(
        "stripe.list_terminal_locations",
        "List Terminal locations with their addresses",
        {},
    ),
    _cap(
        "stripe.get_terminal_location",
        "Fetch a Terminal location",
        {"location_id": _TERMINAL_LOCATION_ID},
        ("location_id",),
    ),
    _cap(
        "stripe.create_terminal_location",
        "Create a Terminal location to group readers",
        {
            "display_name": _s("Location name shown in the Dashboard."),
            "address": _o(
                "Street address with line1, city, postal_code, state, country."
            ),
            "configuration_overrides": _TERMINAL_CONFIG_ID,
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("display_name", "address"),
        destructive=True,
    ),
    _cap(
        "stripe.update_terminal_location",
        "Update a Terminal location",
        {
            "location_id": _TERMINAL_LOCATION_ID,
            "address": _o(
                "Street address with line1, city, postal_code, state, country."
            ),
            "configuration_overrides": _TERMINAL_CONFIG_ID,
            "display_name": _s("Location name shown in the Dashboard."),
            "metadata": _METADATA,
        },
        ("location_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_terminal_location",
        "Delete a Terminal location",
        {"location_id": _TERMINAL_LOCATION_ID},
        ("location_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_terminal_readers",
        "List Terminal card readers",
        {
            "device_type": _s("Reader model, e.g. bbpos_wisepos_e or stripe_s700."),
            "location": _TERMINAL_LOCATION_ID,
            "serial_number": _s("Only the reader with this serial number."),
            "status": _s("Network status.", enum=["offline", "online"]),
        },
    ),
    _cap(
        "stripe.get_terminal_reader",
        "Fetch a Terminal reader and its current action",
        {"reader_id": _TERMINAL_READER_ID},
        ("reader_id",),
    ),
    _cap(
        "stripe.create_terminal_reader",
        "Register a smart reader using the code it displays",
        {
            "registration_code": _s("Pairing code shown on the reader screen."),
            "label": _s("Name for the reader."),
            "location": _TERMINAL_LOCATION_ID,
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("registration_code",),
        destructive=True,
    ),
    _cap(
        "stripe.update_terminal_reader",
        "Rename a Terminal reader or change its metadata",
        {
            "reader_id": _TERMINAL_READER_ID,
            "label": _s("Name for the reader."),
            "metadata": _METADATA,
        },
        ("reader_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_terminal_reader",
        "Delete a Terminal reader",
        {"reader_id": _TERMINAL_READER_ID},
        ("reader_id",),
        destructive=True,
    ),
    _cap(
        "stripe.process_terminal_payment_intent",
        "Hand a PaymentIntent to a reader to collect and process the card",
        {
            "reader_id": _TERMINAL_READER_ID,
            "payment_intent": _PI_ID,
            "process_config": _o(
                "Options such as skip_tipping and tipping amount_eligible."
            ),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("reader_id", "payment_intent", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.process_terminal_setup_intent",
        "Hand a SetupIntent to a reader to save a card",
        {
            "reader_id": _TERMINAL_READER_ID,
            "setup_intent": _SETI_ID,
            "allow_redisplay": _s(
                "Whether the saved card can be shown again.",
                enum=["always", "limited", "unspecified"],
            ),
            "process_config": _o("Options such as enable_customer_cancellation."),
            "idempotency_key": _RETRY_KEY,
        },
        ("reader_id", "setup_intent", "allow_redisplay"),
        destructive=True,
    ),
    _cap(
        "stripe.collect_terminal_payment_method",
        "Collect a card on a reader for a PaymentIntent without confirming it",
        {
            "reader_id": _TERMINAL_READER_ID,
            "payment_intent": _PI_ID,
            "collect_config": _o("Options such as skip_tipping and allow_redisplay."),
            "idempotency_key": _RETRY_KEY,
        },
        ("reader_id", "payment_intent"),
        destructive=True,
    ),
    _cap(
        "stripe.confirm_terminal_payment_intent",
        "Confirm a PaymentIntent whose card was collected on the reader",
        {
            "reader_id": _TERMINAL_READER_ID,
            "payment_intent": _PI_ID,
            "confirm_config": _o("Options such as return_url."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("reader_id", "payment_intent", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.refund_terminal_payment",
        "Refund an in-person payment on the reader (Interac and similar)",
        {
            "reader_id": _TERMINAL_READER_ID,
            "charge": _CHARGE_ID,
            "payment_intent": _PI_ID,
            "amount": _i(
                "Amount to refund in the smallest currency unit; default is all."
            ),
            "metadata": _METADATA,
            "refund_application_fee": _b("Also refund the application fee (Connect)."),
            "refund_payment_config": _o(
                "Options such as enable_customer_cancellation."
            ),
            "reverse_transfer": _b(
                "Also reverse the transfer to the connected account."
            ),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("reader_id", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.set_terminal_reader_display",
        "Show a cart on a reader's screen",
        {
            "reader_id": _TERMINAL_READER_ID,
            "type": _s("Display type.", enum=["cart"]),
            "cart": _o("Cart with currency, line_items, tax and total."),
        },
        ("reader_id", "type", "cart"),
        destructive=True,
    ),
    _cap(
        "stripe.collect_terminal_inputs",
        "Ask the customer for text, email, signature or selections on the reader",
        {
            "reader_id": _TERMINAL_READER_ID,
            "inputs": _a("Inputs to collect, each with type and custom_text."),
            "metadata": _METADATA,
        },
        ("reader_id", "inputs"),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_terminal_reader_action",
        "Cancel the action the reader is running",
        {"reader_id": _TERMINAL_READER_ID},
        ("reader_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_terminal_configurations",
        "List Terminal reader configurations",
        {"is_account_default": _b("Only the account default configuration.")},
    ),
    _cap(
        "stripe.get_terminal_configuration",
        "Fetch a Terminal reader configuration",
        {"configuration_id": _TERMINAL_CONFIG_ID},
        ("configuration_id",),
    ),
    _cap(
        "stripe.create_terminal_configuration",
        "Create a Terminal reader configuration",
        {
            **_TERMINAL_CONFIG_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        destructive=True,
    ),
    _cap(
        "stripe.update_terminal_configuration",
        "Update a Terminal reader configuration",
        {
            "configuration_id": _TERMINAL_CONFIG_ID,
            **_TERMINAL_CONFIG_PROPS,
        },
        ("configuration_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_terminal_configuration",
        "Delete a Terminal reader configuration",
        {"configuration_id": _TERMINAL_CONFIG_ID},
        ("configuration_id",),
        destructive=True,
    ),
]

# ---- Financial Connections -------------------------------------------------

_FC_ACCOUNT_ID = _ref(
    "stripe.list_financial_connections_accounts",
    "Linked account ID (fca_...) from list_financial_connections_accounts.",
)
_FC_TXN_ID = _ref(
    "stripe.list_financial_connections_transactions",
    "Transaction ID (fctxn_...) from list_financial_connections_transactions.",
)
_FC_FEATURES = _a("Data to fetch: balance, ownership or transactions.", "string")

CAPABILITIES += [
    _list_cap(
        "stripe.list_financial_connections_accounts",
        "List bank accounts linked through Financial Connections",
        {
            "account_holder": _o("Owner filter: customer or account ID."),
            "session": _s("Only accounts linked in this session (fcsess_...)."),
        },
    ),
    _cap(
        "stripe.get_financial_connections_account",
        "Fetch a linked bank account with its balance and ownership state",
        {"account_id": _FC_ACCOUNT_ID},
        ("account_id",),
    ),
    _cap(
        "stripe.disconnect_financial_connections_account",
        "Disconnect a linked bank account so Stripe stops reading its data",
        {"account_id": _FC_ACCOUNT_ID},
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.refresh_financial_connections_account",
        "Ask the bank for fresh balance, ownership or transaction data",
        {"account_id": _FC_ACCOUNT_ID, "features": _FC_FEATURES},
        ("account_id", "features"),
        destructive=True,
    ),
    _cap(
        "stripe.subscribe_financial_connections_account",
        "Subscribe to daily transaction refreshes for a linked account",
        {
            "account_id": _FC_ACCOUNT_ID,
            "features": _a(
                "Data to keep fresh; only transactions is supported.", "string"
            ),
        },
        ("account_id", "features"),
        destructive=True,
    ),
    _cap(
        "stripe.unsubscribe_financial_connections_account",
        "Stop daily transaction refreshes for a linked account",
        {
            "account_id": _FC_ACCOUNT_ID,
            "features": _a(
                "Data to stop refreshing; only transactions is supported.", "string"
            ),
        },
        ("account_id", "features"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_financial_connections_account_owners",
        "List the owners Stripe found for a linked account",
        {
            "account_id": _FC_ACCOUNT_ID,
            "ownership": _s(
                "Ownership object ID (fcaowns_...) from the account ownership field."
            ),
        },
        ("account_id", "ownership"),
    ),
    _list_cap(
        "stripe.list_financial_connections_transactions",
        "List transactions Stripe fetched for a linked account",
        {
            "account": _FC_ACCOUNT_ID,
            "transacted_at": _o(
                "Transaction time filter with gt, gte, lt or lte Unix timestamps."
            ),
            "transaction_refresh": _o(
                "Only transactions from a refresh: after, a refresh ID."
            ),
        },
        ("account",),
    ),
    _cap(
        "stripe.get_financial_connections_transaction",
        "Fetch a linked account transaction",
        {"transaction_id": _FC_TXN_ID},
        ("transaction_id",),
    ),
    _cap(
        "stripe.get_financial_connections_session",
        "Fetch a Financial Connections session and the accounts it linked",
        {"session_id": _s("Session ID (fcsess_...) from your frontend integration.")},
        ("session_id",),
    ),
]

# ---- Climate ---------------------------------------------------------------

_CLIMATE_ORDER_ID = _ref(
    "stripe.list_climate_orders",
    "Climate order ID (climorder_...) from list_climate_orders.",
)
_CLIMATE_PRODUCT_ID = _ref(
    "stripe.list_climate_products", "Climate product ID from list_climate_products."
)
_CLIMATE_SUPPLIER_ID = _ref(
    "stripe.list_climate_suppliers", "Climate supplier ID from list_climate_suppliers."
)
_BENEFICIARY = _o("Name to credit for the removal, as {public_name: ...}.")

CAPABILITIES += [
    _list_cap(
        "stripe.list_climate_orders", "List Stripe Climate carbon removal orders", {}
    ),
    _cap(
        "stripe.get_climate_order",
        "Fetch a Climate order",
        {"order_id": _CLIMATE_ORDER_ID},
        ("order_id",),
    ),
    _cap(
        "stripe.create_climate_order",
        "Buy carbon removal by amount or tonnes; paid from the Stripe balance",
        {
            "product": _CLIMATE_PRODUCT_ID,
            "amount": _i(
                "Spend in the smallest currency unit; use this or metric_tons."
            ),
            "currency": _s("Three-letter ISO currency code, lowercase, for amount."),
            "metric_tons": _s("Tonnes to buy as a decimal string, e.g. 0.5."),
            "beneficiary": _BENEFICIARY,
            "metadata": _METADATA,
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("product", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.update_climate_order",
        "Change a Climate order's beneficiary or metadata",
        {
            "order_id": _CLIMATE_ORDER_ID,
            "beneficiary": _BENEFICIARY,
            "metadata": _METADATA,
        },
        ("order_id",),
        destructive=True,
    ),
    _cap(
        "stripe.cancel_climate_order",
        "Cancel a Climate order before it is confirmed; funds are refunded",
        {"order_id": _CLIMATE_ORDER_ID},
        ("order_id",),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_climate_products",
        "List carbon removal products and their prices",
        {},
    ),
    _cap(
        "stripe.get_climate_product",
        "Fetch a carbon removal product",
        {"product_id": _CLIMATE_PRODUCT_ID},
        ("product_id",),
    ),
    _list_cap("stripe.list_climate_suppliers", "List carbon removal suppliers", {}),
    _cap(
        "stripe.get_climate_supplier",
        "Fetch a carbon removal supplier",
        {"supplier_id": _CLIMATE_SUPPLIER_ID},
        ("supplier_id",),
    ),
]

# ---- Connect account management, balance settings --------------------------

_PERSON_ID = _s("Person ID (person_...) from list_account_persons.")
_EXTERNAL_ACCOUNT_ID = _s(
    "Bank account (ba_...) or card (card_...) ID from list_external_accounts."
)
_CAPABILITY_NAME = _s(
    "Capability name, e.g. card_payments or transfers, from the list."
)
_ACCOUNT_PROPS = {
    "business_profile": _o("Public business details: name, url, mcc, support_email."),
    "business_type": _s(
        "Legal entity type.",
        enum=["company", "government_entity", "individual", "non_profit"],
    ),
    "capabilities": _o(
        "Capabilities to request, e.g. {card_payments: {requested: true}}."
    ),
    "company": _o("Company details: name, tax_id, address, phone."),
    "default_currency": _s("Three-letter ISO currency code for payouts, lowercase."),
    "email": _s("Email address of the account holder."),
    "external_account": _s("Bank account or card token (btok_ or tok_) for payouts."),
    "individual": _o("Individual details: first_name, last_name, dob, address."),
    "metadata": _METADATA,
    "settings": _o(
        "Account settings such as payouts schedule and statement descriptor."
    ),
    "tos_acceptance": _o("Terms acceptance: date, ip and service_agreement."),
}
_PERSON_PROPS = {
    "first_name": _s("Person's first name."),
    "last_name": _s("Person's last name."),
    "email": _s("Person's email address."),
    "phone": _s("Person's phone number."),
    "dob": _o("Date of birth with day, month and year."),
    "address": _o("Home address with line1, city, postal_code, state, country."),
    "relationship": _o(
        "Role flags such as owner, director, executive, representative."
    ),
    "id_number": _s("Government ID number, e.g. full SSN in the US."),
    "ssn_last_4": _s("Last four digits of the US Social Security number."),
    "metadata": _METADATA,
}

CAPABILITIES += [
    _cap(
        "stripe.create_connected_account",
        "Create a connected account on the platform",
        {
            "type": _s(
                "Account type; omit when using controller.",
                enum=["custom", "express", "standard"],
            ),
            "country": _s("Two-letter ISO country code of the account, e.g. US."),
            "controller": _o(
                "Who controls fees, losses, requirements and the dashboard."
            ),
            **_ACCOUNT_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        destructive=True,
    ),
    _cap(
        "stripe.update_connected_account",
        "Update a connected account's details or settings",
        {
            "account_id": _ACCOUNT_ID,
            **_ACCOUNT_PROPS,
        },
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_connected_account",
        "Delete a connected account (only accounts with zero balance)",
        {"account_id": _ACCOUNT_ID},
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.reject_connected_account",
        "Reject a connected account so it can no longer charge or pay out",
        {
            "account_id": _ACCOUNT_ID,
            "reason": _s(
                "Why the platform rejects the account; fraud_* values name the fraud type.",
                enum=[
                    "credit",
                    "fraud_no_intent_to_fulfill",
                    "fraud_other",
                    "fraud_payment_method_casher",
                    "fraud_payment_method_tester",
                    "other",
                    "terms_of_service",
                ],
            ),
        },
        ("account_id", "reason"),
        destructive=True,
    ),
    _cap(
        "stripe.unreject_connected_account",
        "Reverse a rejection your platform made so the account can be used again",
        {"account_id": _ACCOUNT_ID},
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.list_account_capabilities",
        "List a connected account's capabilities and their status",
        {"account_id": _ACCOUNT_ID},
        ("account_id",),
    ),
    _cap(
        "stripe.get_account_capability",
        "Fetch one capability of a connected account",
        {"account_id": _ACCOUNT_ID, "capability": _CAPABILITY_NAME},
        ("account_id", "capability"),
    ),
    _cap(
        "stripe.update_account_capability",
        "Request or remove a capability on a connected account",
        {
            "account_id": _ACCOUNT_ID,
            "capability": _CAPABILITY_NAME,
            "requested": _b("True to request the capability, false to remove it."),
        },
        ("account_id", "capability", "requested"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_account_persons",
        "List the people tied to a connected account",
        {
            "account_id": _ACCOUNT_ID,
            "relationship": _o("Role filter, e.g. {owner: true}."),
        },
        ("account_id",),
    ),
    _cap(
        "stripe.get_account_person",
        "Fetch a person tied to a connected account",
        {"account_id": _ACCOUNT_ID, "person_id": _PERSON_ID},
        ("account_id", "person_id"),
    ),
    _cap(
        "stripe.create_account_person",
        "Add a person, such as an owner or representative, to a connected account",
        {
            "account_id": _ACCOUNT_ID,
            **_PERSON_PROPS,
            "idempotency_key": _RETRY_KEY,
        },
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.update_account_person",
        "Update a person on a connected account",
        {
            "account_id": _ACCOUNT_ID,
            "person_id": _PERSON_ID,
            **_PERSON_PROPS,
        },
        ("account_id", "person_id"),
        destructive=True,
    ),
    _cap(
        "stripe.delete_account_person",
        "Remove a person from a connected account",
        {"account_id": _ACCOUNT_ID, "person_id": _PERSON_ID},
        ("account_id", "person_id"),
        destructive=True,
    ),
    _list_cap(
        "stripe.list_external_accounts",
        "List a connected account's payout bank accounts and cards",
        {
            "account_id": _ACCOUNT_ID,
            "object": _s("Only this kind.", enum=["bank_account", "card"]),
        },
        ("account_id",),
    ),
    _cap(
        "stripe.get_external_account",
        "Fetch a connected account's payout bank account or card",
        {"account_id": _ACCOUNT_ID, "external_account_id": _EXTERNAL_ACCOUNT_ID},
        ("account_id", "external_account_id"),
    ),
    _cap(
        "stripe.create_external_account",
        "Add a payout bank account or debit card to a connected account",
        {
            "account_id": _ACCOUNT_ID,
            "external_account": _s(
                "Bank account or debit card token (btok_ or tok_) from Stripe.js."
            ),
            "default_for_currency": _b(
                "Make it the default payout destination for its currency."
            ),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("account_id", "external_account"),
        destructive=True,
    ),
    _cap(
        "stripe.update_external_account",
        "Update a connected account's payout bank account or card",
        {
            "account_id": _ACCOUNT_ID,
            "external_account_id": _EXTERNAL_ACCOUNT_ID,
            "account_holder_name": _s("Name on the bank account."),
            "account_holder_type": _s("Holder type.", enum=["company", "individual"]),
            "default_for_currency": _b(
                "Make it the default payout destination for its currency."
            ),
            "metadata": _METADATA,
        },
        ("account_id", "external_account_id"),
        destructive=True,
    ),
    _cap(
        "stripe.delete_external_account",
        "Remove a payout bank account or card from a connected account",
        {"account_id": _ACCOUNT_ID, "external_account_id": _EXTERNAL_ACCOUNT_ID},
        ("account_id", "external_account_id"),
        destructive=True,
    ),
    _cap(
        "stripe.create_account_link",
        "Create a short-lived Stripe-hosted onboarding or update link for an account",
        {
            "account": _ACCOUNT_ID,
            "type": _s("Link purpose.", enum=["account_onboarding", "account_update"]),
            "refresh_url": _s("URL Stripe sends the user to if the link expires."),
            "return_url": _s("URL Stripe sends the user to when they finish."),
            "collection_options": _o(
                "What to collect: fields currently_due or eventually_due."
            ),
        },
        ("account", "type"),
        destructive=True,
    ),
    _cap(
        "stripe.create_login_link",
        "Create a single-use Express Dashboard login link for a connected account",
        {"account_id": _ACCOUNT_ID},
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.get_balance_settings",
        "Fetch payout schedule and negative balance settings",
        {},
    ),
    _cap(
        "stripe.update_balance_settings",
        "Change the payout schedule and negative balance settings",
        {
            "payments": _o(
                "Settings: payouts schedule, settlement_timing, debit_negative_balances."
            )
        },
        ("payments",),
        destructive=True,
    ),
]

# ---- v2 events and event destinations --------------------------------------

_V2_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 10,
    "description": "Max results per page, 1 to 100.",
}
_V2_PAGE = _s("next_page token from a previous result.")
_V2_TIME = _s("RFC 3339 time, e.g. 2026-10-01T00:00:00Z.")
_V2_CREATED = {
    "type": "object",
    "description": "Creation time filter with gt, gte, lt or lte RFC 3339 times.",
    "properties": {"gt": _V2_TIME, "gte": _V2_TIME, "lt": _V2_TIME, "lte": _V2_TIME},
    "additionalProperties": False,
}
_V2_EVENT_ID = _ref("stripe.list_v2_events", "Event ID (evt_...) from list_v2_events.")
_EVENT_DESTINATION_ID = _ref(
    "stripe.list_event_destinations",
    "Event destination ID (ed_...) from list_event_destinations.",
)
_INCLUDE_URL = _a("Set to [webhook_endpoint.url] to return the webhook URL.", "string")
_INCLUDE_URL["items"]["enum"] = ["webhook_endpoint.url"]
_V2_EVENTS = _a(
    "Event types to deliver, e.g. v1.billing.meter.error_report_triggered.", "string"
)

CAPABILITIES += [
    _cap(
        "stripe.list_v2_events",
        "List v2 thin events from the last 30 days",
        {
            "object_id": _s("Only events about this object ID, e.g. a meter ID."),
            "types": _a("Up to 20 event types to include.", "string"),
            "created": _V2_CREATED,
            "limit": _V2_LIMIT,
            "page": _V2_PAGE,
        },
    ),
    _cap(
        "stripe.get_v2_event",
        "Fetch a v2 event",
        {"event_id": _V2_EVENT_ID},
        ("event_id",),
    ),
    _cap(
        "stripe.list_event_destinations",
        "List event destinations (signing secrets removed)",
        {"include": _INCLUDE_URL, "limit": _V2_LIMIT, "page": _V2_PAGE},
    ),
    _cap(
        "stripe.get_event_destination",
        "Fetch an event destination (signing secret removed)",
        {"event_destination_id": _EVENT_DESTINATION_ID, "include": _INCLUDE_URL},
        ("event_destination_id",),
    ),
    _cap(
        "stripe.create_event_destination",
        "Create an event destination for webhooks, EventBridge or Event Grid",
        {
            "name": _s("Label for the destination."),
            "type": _s(
                "Delivery transport.",
                enum=["amazon_eventbridge", "azure_event_grid", "webhook_endpoint"],
            ),
            "event_payload": _s(
                "Deliver thin or snapshot events.", enum=["snapshot", "thin"]
            ),
            "enabled_events": _V2_EVENTS,
            "webhook_endpoint": _o(
                "Webhook target as {url: ...}, when type is webhook_endpoint."
            ),
            "amazon_eventbridge": _o("AWS target: aws_account_id and aws_region."),
            "azure_event_grid": _o(
                "Azure target: azure_region, azure_resource_group_name, azure_subscription_id."
            ),
            "description": _s("What the destination is for."),
            "events_from": _a("Event sources, e.g. @self or @accounts.", "string"),
            "include": _INCLUDE_URL,
            "metadata": _METADATA,
            "snapshot_api_version": _s(
                "API version for snapshot payloads; omit for thin events."
            ),
        },
        ("name", "type", "event_payload", "enabled_events"),
        destructive=True,
    ),
    _cap(
        "stripe.update_event_destination",
        "Change an event destination's events, target or labels",
        {
            "event_destination_id": _EVENT_DESTINATION_ID,
            "name": _s("Label for the destination."),
            "description": _s("What the destination is for."),
            "enabled_events": _V2_EVENTS,
            "webhook_endpoint": _o(
                "Webhook target as {url: ...}, when type is webhook_endpoint."
            ),
            "include": _INCLUDE_URL,
            "metadata": _METADATA,
        },
        ("event_destination_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_event_destination",
        "Delete an event destination",
        {"event_destination_id": _EVENT_DESTINATION_ID},
        ("event_destination_id",),
        destructive=True,
    ),
    _cap(
        "stripe.disable_event_destination",
        "Stop delivering events to a destination",
        {"event_destination_id": _EVENT_DESTINATION_ID},
        ("event_destination_id",),
        destructive=True,
    ),
    _cap(
        "stripe.enable_event_destination",
        "Resume delivering events to a destination",
        {"event_destination_id": _EVENT_DESTINATION_ID},
        ("event_destination_id",),
        destructive=True,
    ),
    _cap(
        "stripe.ping_event_destination",
        "Send a test ping event to a destination to check delivery",
        {"event_destination_id": _EVENT_DESTINATION_ID},
        ("event_destination_id",),
        destructive=True,
    ),
]

# ---- Test helpers ----------------------------------------------------------

CAPABILITIES += [
    _cap(
        "stripe.fund_test_customer_cash_balance",
        "Simulate a bank transfer into a customer's cash balance (test mode)",
        {
            "customer_id": _CUSTOMER,
            "amount": _i("Amount in the smallest currency unit, e.g. cents."),
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "reference": _s("Transfer reference, used to match it to a payment."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("customer_id", "amount", "currency", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.expire_test_refund",
        "Expire a pending refund that requires customer action (test mode)",
        {
            "refund_id": _ref(
                "stripe.list_refunds", "Refund ID (re_...) from list_refunds."
            )
        },
        ("refund_id",),
        destructive=True,
    ),
    _cap(
        "stripe.present_test_terminal_payment_method",
        "Simulate tapping or inserting a card on a simulated reader (test mode)",
        {
            "reader_id": _TERMINAL_READER_ID,
            "amount_tip": _i("Tip amount in the smallest currency unit."),
            "card_present": _o("Simulated card, e.g. {number: 4242424242424242}."),
            "interac_present": _o("Simulated Interac card, as {number: ...}."),
            "type": _s(
                "Simulated method type.", enum=["card_present", "interac_present"]
            ),
        },
        ("reader_id",),
        destructive=True,
    ),
    _cap(
        "stripe.create_test_confirmation_token",
        "Create a confirmation token from a test PaymentMethod (test mode)",
        {
            "payment_method": _s("Test PaymentMethod ID, e.g. pm_card_visa."),
            "payment_method_options": _o(
                "Method options, e.g. {card: {installments: ...}}."
            ),
            "return_url": _s("URL to return to after redirect-based authentication."),
            "setup_future_usage": _s(
                "Save the method for later.", enum=["off_session", "on_session"]
            ),
            "shipping": _o("Shipping name and address."),
        },
        ("payment_method",),
        destructive=True,
    ),
]

# ---- Legacy plans and subscription pause/migrate ---------------------------

_PLAN_ID = _ref("stripe.list_plans", "Plan ID from list_plans.")
_PLAN_INTERVAL = _s("Billing frequency.", enum=["day", "week", "month", "year"])

CAPABILITIES += [
    _list_cap(
        "stripe.list_plans",
        "List legacy plans (Prices replace Plans)",
        {
            "active": _b("Only active (true) or inactive (false) plans."),
            "product": _PRODUCT_ID,
            "created": _CREATED,
        },
    ),
    _cap("stripe.get_plan", "Fetch a legacy plan", {"plan_id": _PLAN_ID}, ("plan_id",)),
    _cap(
        "stripe.create_plan",
        "Create a legacy recurring plan for a product",
        {
            "currency": _s("Three-letter ISO currency code, lowercase."),
            "interval": _PLAN_INTERVAL,
            "product": _PRODUCT_ID,
            "amount": _i(
                "Amount per period in the smallest currency unit; 0 for free."
            ),
            "amount_decimal": _s("Amount as a decimal string; use instead of amount."),
            "active": _b("Whether new subscriptions can use the plan."),
            "billing_scheme": _s(
                "How to price per period.", enum=["per_unit", "tiered"]
            ),
            "id": _s("Custom plan ID; Stripe generates one when omitted."),
            "interval_count": _i(
                "Intervals between billings, e.g. 3 with month bills quarterly."
            ),
            "meter": _ref(
                "stripe.list_billing_meters",
                "Meter ID (mtr_...) for a metered plan, from list_billing_meters.",
            ),
            "nickname": _s("Internal label, hidden from customers."),
            "tiers": _a(
                "Pricing tiers, each with up_to and unit_amount or flat_amount."
            ),
            "tiers_mode": _s("Tier pricing style.", enum=["graduated", "volume"]),
            "transform_usage": _o(
                "Usage transform as {divide_by: n, round: up or down}."
            ),
            "trial_period_days": _i("Default trial length in days."),
            "usage_type": _s("Quantity source.", enum=["licensed", "metered"]),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("currency", "interval", "product"),
        destructive=True,
    ),
    _cap(
        "stripe.update_plan",
        "Change a legacy plan's name, status or trial length",
        {
            "plan_id": _PLAN_ID,
            "active": _b("Whether new subscriptions can use the plan."),
            "nickname": _s("Internal label, hidden from customers."),
            "product": _PRODUCT_ID,
            "trial_period_days": _i("Default trial length in days."),
            "metadata": _METADATA,
        },
        ("plan_id",),
        destructive=True,
    ),
    _cap(
        "stripe.delete_plan",
        "Delete a legacy plan; existing subscribers keep it",
        {"plan_id": _PLAN_ID},
        ("plan_id",),
        destructive=True,
    ),
    _cap(
        "stripe.pause_subscription",
        "Pause a subscription so it stops invoicing until resumed",
        {
            "subscription_id": _SUB_ID,
            "bill_for": _o(
                "What to bill for when pausing, e.g. {outstanding_usage: true}."
            ),
            "invoicing_behavior": _s(
                "Invoice now or leave pending items.",
                enum=["invoice", "pending_invoice_item"],
            ),
            "type": _s(
                "Pause type; subscription pauses billing and service.",
                enum=["subscription"],
            ),
            "idempotency_key": _RETRY_KEY,
        },
        ("subscription_id",),
        destructive=True,
    ),
    _cap(
        "stripe.migrate_subscription",
        "Upgrade a subscription's billing mode, e.g. to flexible",
        {
            "subscription_id": _SUB_ID,
            "billing_mode": _o("Target billing mode, e.g. {type: flexible}."),
            "idempotency_key": _RETRY_KEY,
        },
        ("subscription_id", "billing_mode"),
        destructive=True,
    ),
]

# ---- Terminal onboarding links and input test helpers ----------------------

_ON_BEHALF_OF = _ref(
    "stripe.list_connected_accounts",
    "Connected account ID (acct_...) to act for, from list_connected_accounts.",
)

CAPABILITIES += [
    _cap(
        "stripe.create_terminal_onboarding_link",
        "Create a Tap to Pay on iPhone onboarding link",
        {
            "link_type": _s("Link to generate.", enum=["apple_terms_and_conditions"]),
            "link_options": _o(
                "Options per type, e.g. {apple_terms_and_conditions: {merchant_display_name: ...}}."
            ),
            "on_behalf_of": _ON_BEHALF_OF,
        },
        ("link_options", "link_type"),
        destructive=True,
    ),
    _cap(
        "stripe.succeed_test_terminal_input_collection",
        "Simulate a customer completing collect_inputs on a simulated reader (test mode)",
        {
            "reader_id": _TERMINAL_READER_ID,
            "skip_non_required_inputs": _s(
                "Which optional inputs to skip.", enum=["all", "none"]
            ),
        },
        ("reader_id",),
        destructive=True,
    ),
    _cap(
        "stripe.timeout_test_terminal_input_collection",
        "Simulate collect_inputs timing out on a simulated reader (test mode)",
        {"reader_id": _TERMINAL_READER_ID},
        ("reader_id",),
        destructive=True,
    ),
]

# ---- Payment Records -------------------------------------------------------

_PAYMENT_RECORD_ID = _ref(
    "stripe.list_payment_records",
    "Payment Record ID (pr_...) from list_payment_records or report_payment.",
)
_PAYMENT_OUTCOME = _s(
    "Final state, when reporting it now.", enum=["canceled", "failed", "guaranteed"]
)
_RECORD_PROPS = {
    "canceled": _o(
        "Cancel details as {canceled_at: unix seconds}, with outcome canceled."
    ),
    "customer_details": _o("Payer details: customer, email, name, phone."),
    "description": _s("Free-text description shown to users."),
    "failed": _o("Failure details as {failed_at: unix seconds}, with outcome failed."),
    "guaranteed": _o(
        "Success details as {guaranteed_at: unix seconds}, with outcome guaranteed."
    ),
    "initiated_at": _i("When the payment started, as a Unix timestamp in seconds."),
    "metadata": _METADATA,
    "payment_method_details": _o(
        "Method used, e.g. {type: custom, custom: {display_name: ...}}."
    ),
    "shipping_details": _o("Shipping name, phone and address."),
}

CAPABILITIES += [
    _list_cap(
        "stripe.list_payment_records",
        "List Payment Records for on- and off-Stripe payments, filtered by creation time",
        {
            "created_after": _i("Only records created after this Unix timestamp."),
            "created_before": _i("Only records created before this Unix timestamp."),
        },
    ),
    _cap(
        "stripe.get_payment_record",
        "Fetch a Payment Record for an on- or off-Stripe payment",
        {"payment_record_id": _PAYMENT_RECORD_ID},
        ("payment_record_id",),
    ),
    _cap(
        "stripe.report_payment",
        "Record a payment made outside Stripe, e.g. to mark an invoice paid",
        {
            "amount_requested": _o(
                "Amount as {currency: usd, value: 1000}, in the smallest unit."
            ),
            "processor_details": _o(
                "Processor info, e.g. {type: custom, custom: {payment_reference: ...}}."
            ),
            "customer_presence": _s(
                "Whether the customer was in the checkout flow.",
                enum=["off_session", "on_session"],
            ),
            "outcome": _PAYMENT_OUTCOME,
            "initiated_at": _RECORD_PROPS["initiated_at"],
            "payment_method_details": _RECORD_PROPS["payment_method_details"],
            "canceled": _RECORD_PROPS["canceled"],
            "customer_details": _RECORD_PROPS["customer_details"],
            "description": _RECORD_PROPS["description"],
            "failed": _RECORD_PROPS["failed"],
            "guaranteed": _RECORD_PROPS["guaranteed"],
            "metadata": _RECORD_PROPS["metadata"],
            "shipping_details": _RECORD_PROPS["shipping_details"],
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        (
            "amount_requested",
            "initiated_at",
            "payment_method_details",
            "processor_details",
            "idempotency_key",
        ),
        destructive=True,
    ),
    _cap(
        "stripe.report_payment_attempt",
        "Record a new attempt on a Payment Record after earlier ones failed",
        {
            "payment_record_id": _PAYMENT_RECORD_ID,
            "outcome": _PAYMENT_OUTCOME,
            "initiated_at": _RECORD_PROPS["initiated_at"],
            "canceled": _RECORD_PROPS["canceled"],
            "description": _RECORD_PROPS["description"],
            "failed": _RECORD_PROPS["failed"],
            "guaranteed": _RECORD_PROPS["guaranteed"],
            "metadata": _RECORD_PROPS["metadata"],
            "payment_method_details": _RECORD_PROPS["payment_method_details"],
            "shipping_details": _RECORD_PROPS["shipping_details"],
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("payment_record_id", "initiated_at", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.report_payment_attempt_canceled",
        "Mark the latest attempt on a Payment Record as canceled",
        {
            "payment_record_id": _PAYMENT_RECORD_ID,
            "canceled_at": _i("When it was canceled, as a Unix timestamp in seconds."),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("payment_record_id", "canceled_at"),
        destructive=True,
    ),
    _cap(
        "stripe.report_payment_attempt_failed",
        "Mark the latest attempt on a Payment Record as failed",
        {
            "payment_record_id": _PAYMENT_RECORD_ID,
            "failed_at": _i("When it failed, as a Unix timestamp in seconds."),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("payment_record_id", "failed_at"),
        destructive=True,
    ),
    _cap(
        "stripe.report_payment_attempt_guaranteed",
        "Mark the latest attempt on a Payment Record as guaranteed (paid)",
        {
            "payment_record_id": _PAYMENT_RECORD_ID,
            "guaranteed_at": _i(
                "When funds were guaranteed, as a Unix timestamp in seconds."
            ),
            "metadata": _METADATA,
            "idempotency_key": _RETRY_KEY,
        },
        ("payment_record_id", "guaranteed_at"),
        destructive=True,
    ),
    _cap(
        "stripe.report_payment_attempt_informational",
        "Update a Payment Record's description, customer or shipping details",
        {
            "payment_record_id": _PAYMENT_RECORD_ID,
            "customer_details": _RECORD_PROPS["customer_details"],
            "description": _RECORD_PROPS["description"],
            "metadata": _RECORD_PROPS["metadata"],
            "shipping_details": _RECORD_PROPS["shipping_details"],
            "idempotency_key": _RETRY_KEY,
        },
        ("payment_record_id",),
        destructive=True,
    ),
    _cap(
        "stripe.report_payment_refund",
        "Record that the latest attempt on a Payment Record was refunded",
        {
            "payment_record_id": _PAYMENT_RECORD_ID,
            "outcome": _s("Refund outcome.", enum=["refunded"]),
            "processor_details": _o(
                "Processor info, e.g. {type: custom, custom: {refund_reference: ...}}."
            ),
            "amount": _o(
                "Refunded amount as {currency: usd, value: 1000}; defaults to the rest."
            ),
            "initiated_at": _i(
                "When the refund started, as a Unix timestamp in seconds."
            ),
            "refunded": _o("Refund details as {refunded_at: unix seconds}."),
            "metadata": _METADATA,
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("payment_record_id", "outcome", "processor_details", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.list_payment_attempt_records",
        "List the attempts on a Payment Record",
        {
            "payment_record": _PAYMENT_RECORD_ID,
            "limit": _LIMIT,
            "starting_after": _PAGING["starting_after"],
        },
        ("payment_record",),
    ),
    _cap(
        "stripe.get_payment_attempt_record",
        "Fetch one attempt on a Payment Record",
        {
            "payment_attempt_record_id": _s(
                "Attempt ID (par_...) from list_payment_attempt_records."
            )
        },
        ("payment_attempt_record_id",),
    ),
]

# ---- Accounts v2 -----------------------------------------------------------

_V2_ACCOUNT_ID = _ref(
    "stripe.list_v2_accounts", "Account ID (acct_...) from list_v2_accounts."
)
_V2_PERSON_ID = _s("Person ID (person_...) from list_v2_account_persons.")
_V2_CONFIGS = _a("Configurations: customer, merchant or recipient.", "string")
_V2_CONFIGS["items"]["enum"] = ["customer", "merchant", "recipient"]
_V2_ACCOUNT_INCLUDE = _a(
    "Extra sections to return, e.g. identity or requirements.", "string"
)
_V2_ACCOUNT_INCLUDE["items"]["enum"] = [
    "configuration.customer",
    "configuration.merchant",
    "configuration.recipient",
    "defaults",
    "future_requirements",
    "identity",
    "requirements",
]
_V2_ACCOUNT_PROPS = {
    "account_token": _s("Account token from Stripe.js, required in some countries."),
    "configuration": _o(
        "Configurations to apply, e.g. {merchant: {capabilities: ...}}."
    ),
    "contact_email": _s("Primary contact email for the account."),
    "contact_phone": _s("Primary contact phone for the account."),
    "dashboard": _s("Stripe Dashboard access.", enum=["express", "full", "none"]),
    "defaults": _o("Defaults such as currency, locales, profile and responsibilities."),
    "display_name": _s("Name shown in the Dashboard and on invoices."),
    "identity": _o("Country, entity_type and business or individual details."),
    "include": _V2_ACCOUNT_INCLUDE,
    "metadata": _METADATA,
}
_V2_PERSON_PROPS = {
    "additional_addresses": _a(
        "Other addresses, each with a purpose and address fields."
    ),
    "additional_names": _a("Other names such as aliases, each with a purpose."),
    "additional_terms_of_service": _o("Terms of service the person accepted."),
    "address": _o("Residential address: line1, city, postal_code, state, country."),
    "date_of_birth": _o("Date of birth as {day, month, year}."),
    "documents": _o("File IDs proving identity or address, by document type."),
    "email": _s("The person's email address."),
    "given_name": _s("The person's first name."),
    "id_numbers": _a("ID numbers, each as {type, value}, e.g. us_ssn_last_4."),
    "legal_gender": _s("Legal gender.", enum=["female", "male"]),
    "metadata": _METADATA,
    "nationalities": _a(
        "Two-letter country codes of the person's nationalities.", "string"
    ),
    "person_token": _s("Person token from Stripe.js, required in some countries."),
    "phone": _s("The person's phone number."),
    "political_exposure": _s("Political exposure.", enum=["existing", "none"]),
    "relationship": _o("Role, e.g. {owner: true, percent_ownership: 0.8, title: CEO}."),
    "script_addresses": _o("Addresses in non-Latin scripts, e.g. kana or kanji."),
    "script_names": _o("Names in non-Latin scripts, e.g. kana or kanji."),
    "surname": _s("The person's last name."),
}

CAPABILITIES += [
    _cap(
        "stripe.list_v2_accounts",
        "List Accounts v2 (connected accounts, customers and recipients)",
        {
            "applied_configurations": _V2_CONFIGS,
            "closed": _b("Return closed (true) instead of open accounts."),
            "limit": _V2_LIMIT,
            "page": _V2_PAGE,
        },
    ),
    _cap(
        "stripe.get_v2_account",
        "Fetch an Account v2 with optional sections",
        {"account_id": _V2_ACCOUNT_ID, "include": _V2_ACCOUNT_INCLUDE},
        ("account_id",),
    ),
    _cap(
        "stripe.create_v2_account",
        "Create an Account v2 as a merchant, customer or recipient",
        {
            "account_token": _V2_ACCOUNT_PROPS["account_token"],
            "configuration": _V2_ACCOUNT_PROPS["configuration"],
            "contact_email": _V2_ACCOUNT_PROPS["contact_email"],
            "contact_phone": _V2_ACCOUNT_PROPS["contact_phone"],
            "dashboard": _V2_ACCOUNT_PROPS["dashboard"],
            "defaults": _V2_ACCOUNT_PROPS["defaults"],
            "display_name": _V2_ACCOUNT_PROPS["display_name"],
            "identity": _V2_ACCOUNT_PROPS["identity"],
            "include": _V2_ACCOUNT_PROPS["include"],
            "metadata": _V2_ACCOUNT_PROPS["metadata"],
            "idempotency_key": _RETRY_KEY,
        },
        destructive=True,
    ),
    _cap(
        "stripe.update_v2_account",
        "Change an Account v2's identity, configurations or defaults",
        {
            "account_id": _V2_ACCOUNT_ID,
            "account_token": _V2_ACCOUNT_PROPS["account_token"],
            "configuration": _V2_ACCOUNT_PROPS["configuration"],
            "contact_email": _V2_ACCOUNT_PROPS["contact_email"],
            "contact_phone": _V2_ACCOUNT_PROPS["contact_phone"],
            "dashboard": _V2_ACCOUNT_PROPS["dashboard"],
            "defaults": _V2_ACCOUNT_PROPS["defaults"],
            "display_name": _V2_ACCOUNT_PROPS["display_name"],
            "identity": _V2_ACCOUNT_PROPS["identity"],
            "include": _V2_ACCOUNT_PROPS["include"],
            "metadata": _V2_ACCOUNT_PROPS["metadata"],
        },
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.close_v2_account",
        "Close an Account v2; it can no longer be used",
        {
            "account_id": _V2_ACCOUNT_ID,
            "applied_configurations": _a(
                "Every configuration on the account; all must be listed.", "string"
            ),
        },
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.list_v2_account_persons",
        "List the persons on an Account v2",
        {"account_id": _V2_ACCOUNT_ID, "limit": _V2_LIMIT, "page": _V2_PAGE},
        ("account_id",),
    ),
    _cap(
        "stripe.get_v2_account_person",
        "Fetch a person on an Account v2",
        {"account_id": _V2_ACCOUNT_ID, "person_id": _V2_PERSON_ID},
        ("account_id", "person_id"),
    ),
    _cap(
        "stripe.create_v2_account_person",
        "Add an owner, director or representative to an Account v2",
        {
            "account_id": _V2_ACCOUNT_ID,
            "additional_addresses": _V2_PERSON_PROPS["additional_addresses"],
            "additional_names": _V2_PERSON_PROPS["additional_names"],
            "additional_terms_of_service": _V2_PERSON_PROPS[
                "additional_terms_of_service"
            ],
            "address": _V2_PERSON_PROPS["address"],
            "date_of_birth": _V2_PERSON_PROPS["date_of_birth"],
            "documents": _V2_PERSON_PROPS["documents"],
            "email": _V2_PERSON_PROPS["email"],
            "given_name": _V2_PERSON_PROPS["given_name"],
            "id_numbers": _V2_PERSON_PROPS["id_numbers"],
            "legal_gender": _V2_PERSON_PROPS["legal_gender"],
            "metadata": _V2_PERSON_PROPS["metadata"],
            "nationalities": _V2_PERSON_PROPS["nationalities"],
            "person_token": _V2_PERSON_PROPS["person_token"],
            "phone": _V2_PERSON_PROPS["phone"],
            "political_exposure": _V2_PERSON_PROPS["political_exposure"],
            "relationship": _V2_PERSON_PROPS["relationship"],
            "script_addresses": _V2_PERSON_PROPS["script_addresses"],
            "script_names": _V2_PERSON_PROPS["script_names"],
            "surname": _V2_PERSON_PROPS["surname"],
            "idempotency_key": _RETRY_KEY,
        },
        ("account_id",),
        destructive=True,
    ),
    _cap(
        "stripe.update_v2_account_person",
        "Change a person's details on an Account v2",
        {
            "account_id": _V2_ACCOUNT_ID,
            "person_id": _V2_PERSON_ID,
            "additional_addresses": _V2_PERSON_PROPS["additional_addresses"],
            "additional_names": _V2_PERSON_PROPS["additional_names"],
            "additional_terms_of_service": _V2_PERSON_PROPS[
                "additional_terms_of_service"
            ],
            "address": _V2_PERSON_PROPS["address"],
            "date_of_birth": _V2_PERSON_PROPS["date_of_birth"],
            "documents": _V2_PERSON_PROPS["documents"],
            "email": _V2_PERSON_PROPS["email"],
            "given_name": _V2_PERSON_PROPS["given_name"],
            "id_numbers": _V2_PERSON_PROPS["id_numbers"],
            "legal_gender": _V2_PERSON_PROPS["legal_gender"],
            "metadata": _V2_PERSON_PROPS["metadata"],
            "nationalities": _V2_PERSON_PROPS["nationalities"],
            "person_token": _V2_PERSON_PROPS["person_token"],
            "phone": _V2_PERSON_PROPS["phone"],
            "political_exposure": _V2_PERSON_PROPS["political_exposure"],
            "relationship": _V2_PERSON_PROPS["relationship"],
            "script_addresses": _V2_PERSON_PROPS["script_addresses"],
            "script_names": _V2_PERSON_PROPS["script_names"],
            "surname": _V2_PERSON_PROPS["surname"],
        },
        ("account_id", "person_id"),
        destructive=True,
    ),
    _cap(
        "stripe.delete_v2_account_person",
        "Remove a person from an Account v2",
        {"account_id": _V2_ACCOUNT_ID, "person_id": _V2_PERSON_ID},
        ("account_id", "person_id"),
        destructive=True,
    ),
    _cap(
        "stripe.create_v2_account_link",
        "Create a single-use onboarding or update link for an Account v2",
        {
            "account": _V2_ACCOUNT_ID,
            "use_case": _o(
                "Flow as {type: account_onboarding, account_onboarding: {refresh_url: ...}}."
            ),
        },
        ("account", "use_case"),
        destructive=True,
    ),
]

# ---- v2 billing meter events -----------------------------------------------

CAPABILITIES += [
    _cap(
        "stripe.create_v2_billing_meter_event",
        "Report usage to a meter with synchronous validation (v2)",
        {
            "event_name": _s(
                "Meter event name; matches event_name on a meter from list_billing_meters."
            ),
            "payload": _o("Usage as {stripe_customer_id: cus_..., value: '25'}."),
            "identifier": _s(
                "Unique event ID, deduplicated over 24 hours; generated if omitted."
            ),
            "timestamp": _s(
                "RFC 3339 event time within the last 35 days; defaults to now."
            ),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("event_name", "payload", "idempotency_key"),
        destructive=True,
    ),
    _cap(
        "stripe.create_v2_billing_meter_event_adjustment",
        "Cancel a previously reported v2 meter event",
        {
            "event_name": _s(
                "Meter event name; matches event_name on a meter from list_billing_meters."
            ),
            "type": _s("Adjustment type.", enum=["cancel"]),
            "cancel": _o("Event to cancel as {identifier: ...}."),
            "idempotency_key": _IDEMPOTENCY_KEY,
        },
        ("event_name", "type", "cancel", "idempotency_key"),
        destructive=True,
    ),
]
