"""Effect and scope annotations for the WhatsApp capabilities."""

SCOPE_ROLES = [
    {
        "name": "business_account",
        "label": "WhatsApp Business Account",
        "description": "WABA ID from WhatsApp Manager that the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "phone_number",
        "label": "WhatsApp business phone number",
        "description": "Phone number ID, from list_phone_numbers, that the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "whatsapp.add_phone_number": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.approve_group_join_requests": {"effect": "write"},
    "whatsapp.archive_templates": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.block_users": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.compare_templates": {"effect": "read"},
    "whatsapp.create_flow": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.create_group": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.create_payment_configuration": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.create_qr_code": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.create_schedule": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number", "waba_id": "business_account"},
    },
    "whatsapp.create_template": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.create_template_group": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.create_welcome_message_sequence": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.delete_flow": {"effect": "destructive"},
    "whatsapp.delete_group": {"effect": "destructive"},
    "whatsapp.delete_group_invite_link": {"effect": "destructive"},
    "whatsapp.delete_media": {
        "effect": "destructive",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.delete_payment_configuration": {
        "effect": "destructive",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.delete_qr_code": {
        "effect": "destructive",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.delete_template": {
        "effect": "destructive",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.delete_template_group": {"effect": "destructive"},
    "whatsapp.delete_welcome_message_sequence": {
        "effect": "destructive",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.deprecate_flow": {"effect": "destructive"},
    "whatsapp.deregister_phone_number": {
        "effect": "destructive",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.generate_payment_oauth_link": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.get_bot": {"effect": "read"},
    "whatsapp.get_business_account": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.get_business_compliance_info": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_business_encryption": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_business_profile": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_call_analytics": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.get_call_permissions": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_commerce_settings": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_conversational_automation": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_flow": {"effect": "read"},
    "whatsapp.get_flow_metrics": {"effect": "read"},
    "whatsapp.get_group": {"effect": "read"},
    "whatsapp.get_group_analytics": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.get_group_invite_link": {"effect": "read"},
    "whatsapp.get_health_status": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_media_url": {"effect": "read"},
    "whatsapp.get_messaging_analytics": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.get_official_business_account": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_payment_configuration": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.get_payment_status": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_phone_number": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_phone_settings": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_pricing_analytics": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.get_qr_code": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.get_template": {"effect": "read"},
    "whatsapp.get_template_analytics": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.get_template_group": {"effect": "read"},
    "whatsapp.get_template_group_analytics": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_activities": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_blocked_users": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.list_flow_assets": {"effect": "read"},
    "whatsapp.list_flows": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_group_join_requests": {"effect": "read"},
    "whatsapp.list_groups": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.list_message_history_events": {"effect": "read"},
    "whatsapp.list_payment_configurations": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_phone_numbers": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_product_catalogs": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_qr_codes": {
        "effect": "read",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.list_schedules": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_subscribed_apps": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_template_groups": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_template_library": {"effect": "read", "unscoped": True},
    "whatsapp.list_templates": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.list_welcome_message_sequences": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.mark_read": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.migrate_flows": {
        "effect": "write",
        "scopes": {"source_waba_id": "business_account", "waba_id": "business_account"},
    },
    "whatsapp.migrate_templates": {
        "effect": "write",
        "scopes": {"source_waba_id": "business_account", "waba_id": "business_account"},
    },
    "whatsapp.preview_authentication_templates": {
        "effect": "read",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.publish_flow": {"effect": "write"},
    "whatsapp.refund_payment": {
        "effect": "destructive",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.register_phone_number": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.reject_group_join_requests": {"effect": "write"},
    "whatsapp.remove_group_participants": {"effect": "destructive"},
    "whatsapp.request_display_name_change": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.request_official_business_account": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.request_verification_code": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.reset_group_invite_link": {"effect": "destructive"},
    "whatsapp.send_audio": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_contacts": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_cta_url": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_document": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_flow": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_image": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_interactive": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_list": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_location": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_location_request": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_marketing_template": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_reaction": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_reply_buttons": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_sticker": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_template": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_text": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_typing_indicator": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.send_video": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.set_business_public_key": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.set_group_picture": {"effect": "write"},
    "whatsapp.set_phone_webhook_override": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.set_two_step_pin": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.subscribe_app": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.unarchive_templates": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.unblock_users": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.unpause_template": {"effect": "write"},
    "whatsapp.unsubscribe_app": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.update_business_account": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.update_business_compliance_info": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.update_business_profile": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.update_commerce_settings": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.update_conversational_automation": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.update_flow_json": {"effect": "destructive"},
    "whatsapp.update_flow_metadata": {"effect": "write"},
    "whatsapp.update_group": {"effect": "write"},
    "whatsapp.update_payment_configuration": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.update_phone_settings": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.update_qr_code": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.update_template": {"effect": "write"},
    "whatsapp.update_template_group": {"effect": "write"},
    "whatsapp.update_welcome_message_sequence": {
        "effect": "destructive",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.upload_file_handle": {"effect": "write"},
    "whatsapp.upload_media": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
    "whatsapp.upsert_authentication_templates": {
        "effect": "write",
        "scopes": {"waba_id": "business_account"},
    },
    "whatsapp.verify_code": {
        "effect": "write",
        "scopes": {"phone_number_id": "phone_number"},
    },
}
