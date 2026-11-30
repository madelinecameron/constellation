"""Effect and scope annotations for the Gumroad capabilities."""

SCOPE_ROLES = [
    {
        "name": "product",
        "label": "Gumroad product",
        "description": "Product ID the call acts on; see gumroad.list_products",
        "case_insensitive": False,
    }
]

ANNOTATIONS = {
    "gumroad.abort_file_upload": {"effect": "write"},
    "gumroad.add_product_cover": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.complete_file_upload": {"effect": "write"},
    "gumroad.create_custom_field": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.create_email": {"effect": "write", "scopes": {"product_id": "product"}},
    "gumroad.create_offer_code": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.create_product": {"effect": "write"},
    "gumroad.create_resource_subscription": {"effect": "write"},
    "gumroad.create_variant": {"effect": "write", "scopes": {"product_id": "product"}},
    "gumroad.create_variant_category": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.create_workflow_email": {"effect": "write"},
    "gumroad.decrement_uses_count": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.delete_custom_field": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.delete_email": {"effect": "destructive"},
    "gumroad.delete_media": {"effect": "destructive"},
    "gumroad.delete_offer_code": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.delete_product": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.delete_product_cover": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.delete_product_thumbnail": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.delete_resource_subscription": {"effect": "destructive"},
    "gumroad.delete_variant": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.delete_variant_category": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.disable_license": {"effect": "write", "scopes": {"product_id": "product"}},
    "gumroad.edit_product": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.enable_license": {"effect": "write", "scopes": {"product_id": "product"}},
    "gumroad.get_earnings": {"effect": "read"},
    "gumroad.get_email": {"effect": "read"},
    "gumroad.get_me": {"effect": "read", "unscoped": True},
    "gumroad.get_offer_code": {"effect": "read", "scopes": {"product_id": "product"}},
    "gumroad.get_payout": {"effect": "read"},
    "gumroad.get_product": {"effect": "read", "scopes": {"product_id": "product"}},
    "gumroad.get_profile_custom_html": {"effect": "read"},
    "gumroad.get_refund_policy": {"effect": "read"},
    "gumroad.get_sale": {"effect": "read"},
    "gumroad.get_store_offer_code": {"effect": "read"},
    "gumroad.get_subscriber": {"effect": "read"},
    "gumroad.get_variant": {"effect": "read", "scopes": {"product_id": "product"}},
    "gumroad.get_variant_category": {
        "effect": "read",
        "scopes": {"product_id": "product"},
    },
    "gumroad.get_workflow": {"effect": "read"},
    "gumroad.list_categories": {"effect": "read", "unscoped": True},
    "gumroad.list_category_variants": {
        "effect": "read",
        "scopes": {"product_id": "product"},
    },
    "gumroad.list_custom_fields": {
        "effect": "read",
        "scopes": {"product_id": "product"},
    },
    "gumroad.list_emails": {"effect": "read"},
    "gumroad.list_media": {"effect": "read"},
    "gumroad.list_offer_codes": {"effect": "read", "scopes": {"product_id": "product"}},
    "gumroad.list_payouts": {"effect": "read"},
    "gumroad.list_product_reviews": {
        "effect": "read",
        "scopes": {"product_id": "product"},
    },
    "gumroad.list_products": {"effect": "read"},
    "gumroad.list_resource_subscriptions": {"effect": "read"},
    "gumroad.list_sales": {"effect": "read", "scopes": {"product_id": "product"}},
    "gumroad.list_store_offer_codes": {"effect": "read"},
    "gumroad.list_subscribers": {"effect": "read", "scopes": {"product_id": "product"}},
    "gumroad.list_tax_forms": {"effect": "read"},
    "gumroad.list_upcoming_payouts": {"effect": "read"},
    "gumroad.list_variants": {"effect": "read", "scopes": {"product_id": "product"}},
    "gumroad.list_workflows": {"effect": "read"},
    "gumroad.mark_sale_as_shipped": {"effect": "write"},
    "gumroad.presign_file_upload": {"effect": "write"},
    "gumroad.preview_email": {"effect": "write"},
    "gumroad.preview_profile_custom_html": {"effect": "read", "unscoped": True},
    "gumroad.refund_sale": {"effect": "destructive"},
    "gumroad.resend_sale_receipt": {"effect": "write"},
    "gumroad.restore_sale_access": {"effect": "write"},
    "gumroad.revoke_sale_access": {"effect": "destructive"},
    "gumroad.rotate_license": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.schedule_email": {"effect": "write"},
    "gumroad.send_email": {"effect": "write"},
    "gumroad.set_product_thumbnail": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.test_resource_subscription": {"effect": "write"},
    "gumroad.unschedule_email": {"effect": "write"},
    "gumroad.update_custom_field": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.update_offer_code": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.update_product": {"effect": "write", "scopes": {"product_id": "product"}},
    "gumroad.update_profile_custom_html": {"effect": "write"},
    "gumroad.update_refund_policy": {"effect": "write"},
    "gumroad.update_variant": {
        "effect": "destructive",
        "scopes": {"product_id": "product"},
    },
    "gumroad.update_variant_category": {
        "effect": "write",
        "scopes": {"product_id": "product"},
    },
    "gumroad.update_workflow_email": {"effect": "write"},
    "gumroad.upload_media": {"effect": "write"},
    "gumroad.verify_license": {"effect": "write", "scopes": {"product_id": "product"}},
}
