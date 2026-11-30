"""Effect and scope annotations for the PayPal capabilities."""

SCOPE_ROLES = [
    {
        "name": "environment",
        "label": "PayPal environment",
        "description": "Sandbox or live PayPal environment the call acts in",
        "case_insensitive": True,
    }
]

ANNOTATIONS = {
    "paypal.accept_dispute_claim": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.accept_dispute_offer": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.acknowledge_dispute_return": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.activate_plan": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.activate_subscription": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.add_order_tracking": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.add_shipping_tracker": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.add_shipping_trackers": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.appeal_dispute": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.authorize_order": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.cancel_invoice": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.cancel_payout_item": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.cancel_subscription": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.capture_authorization": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.capture_order": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.capture_subscription": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.confirm_order_payment_source": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_invoice": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_invoice_template": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_order": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_payment_link": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_payment_token": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_payout": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_plan": {"effect": "write", "scopes": {"environment": "environment"}},
    "paypal.create_product": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_setup_token": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_subscription": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_webhook": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.create_webhook_lookup": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.deactivate_plan": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.delete_invoice": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.delete_invoice_payment": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.delete_invoice_refund": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.delete_invoice_template": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.delete_payment_link": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.delete_payment_token": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.delete_webhook": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.delete_webhook_lookup": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.deny_dispute_offer": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.escalate_dispute": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.generate_invoice_number": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.generate_invoice_qr_code": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_authorization": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_balance_net_summary": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_balances": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_capture": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_daily_summary": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_dispute": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_invoice": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_invoice_conditional_rule": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_invoice_template": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_order": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_payment_link": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_payment_token": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_payout": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_payout_item": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_plan": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_product": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_refund": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_setup_token": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_shipping_tracker": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_subscription": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_userinfo": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_webhook": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.get_webhook_event": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.get_webhook_lookup": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_disputes": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_invoice_conditional_rules": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_invoice_templates": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_invoices": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_payment_links": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_payment_tokens": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_plans": {"effect": "read", "scopes": {"environment": "environment"}},
    "paypal.list_products": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_shipping_trackers": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_subscription_transactions": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_subscriptions": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_transactions": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_webhook_event_types": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_webhook_events": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_webhook_lookups": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_webhook_subscriptions": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.list_webhooks": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.make_dispute_offer": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.provide_dispute_evidence": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.provide_dispute_supporting_info": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.reauthorize_authorization": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.record_invoice_payment": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.record_invoice_refund": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.refund_capture": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.remind_invoice": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.resend_webhook_event": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.revise_subscription": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.search_invoices": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.send_dispute_message": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.send_invoice": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.simulate_webhook_event": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.suspend_subscription": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_dispute": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_invoice": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_invoice_template": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_order": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_order_tracker": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_payment_link": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_plan": {"effect": "write", "scopes": {"environment": "environment"}},
    "paypal.update_plan_pricing": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_product": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_shipping_tracker": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_subscription": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.update_webhook": {
        "effect": "write",
        "scopes": {"environment": "environment"},
    },
    "paypal.verify_webhook_signature": {
        "effect": "read",
        "scopes": {"environment": "environment"},
    },
    "paypal.void_authorization": {
        "effect": "destructive",
        "scopes": {"environment": "environment"},
    },
}
