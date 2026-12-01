"""Effect and scope annotations for the DocuSign eSignature capabilities."""

SCOPE_ROLES = [
    {
        "name": "account",
        "label": "DocuSign account",
        "description": "API account ID (api_account_id) whose envelopes, templates and settings the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "docusign.add_envelope_attachments": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.add_envelope_documents": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.add_favorite_templates": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.add_group_brands": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.add_group_users": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.add_recipients": {"effect": "write", "scopes": {"account_id": "account"}},
    "docusign.add_signing_group_users": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.add_template_documents": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.add_template_recipients": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.apply_bulk_send_batch_action": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.apply_envelope_templates": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.close_users": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.connect_cloud_storage_providers": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_account_custom_field": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_account_signatures": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_bcc_email_archive": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_brand": {"effect": "write", "scopes": {"account_id": "account"}},
    "docusign.create_bulk_send_list": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_connect_configuration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_connect_oauth_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_connect_secret": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_console_view": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_contacts": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_correct_view": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_custom_tab": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_document_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_document_tabs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_edit_view": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_envelope": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_envelope_custom_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_envelope_email_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_envelope_lock": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_envelope_shares": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_envelope_transfer_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_envelope_workflow_step": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_groups": {"effect": "write", "scopes": {"account_id": "account"}},
    "docusign.create_identity_manual_review_view": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_notary": {"effect": "write"},
    "docusign.create_notary_jurisdiction": {"effect": "write"},
    "docusign.create_permission_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_powerform": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_recipient_preview_view": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_recipient_tabs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_sender_view": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_shared_view": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_signing_groups": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template_custom_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template_document_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template_document_tabs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template_edit_view": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template_lock": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template_recipient_preview_view": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template_recipient_tabs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_template_workflow_step": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_user_authorization": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_user_authorizations": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_user_signatures": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.create_users": {"effect": "write", "scopes": {"account_id": "account"}},
    "docusign.delete_account_custom_field": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_account_signature": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_account_signature_image": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_bcc_email_archive": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_brand": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_brand_logo": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_brands": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_bulk_send_list": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_captive_recipients": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_connect_configuration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_connect_failure": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_connect_log": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_connect_logs": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_connect_oauth_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_connect_secret": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_contact": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_contacts": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_custom_tab": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_document_fields": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_document_page": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_document_tabs": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_enote_configuration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_attachments": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_custom_fields": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_delayed_routing": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_documents": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_email_settings": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_lock": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_scheduled_sending": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_share": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_shares": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_transfer_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_workflow": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_envelope_workflow_step": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_groups": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_notary_jurisdiction": {"effect": "destructive"},
    "docusign.delete_permission_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_powerform": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_powerforms": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_recipient": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_recipient_tabs": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_recipients": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_request_logs": {"effect": "destructive"},
    "docusign.delete_signing_groups": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_custom_fields": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_delayed_routing": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_document_fields": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_document_tabs": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_documents": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_lock": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_page": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_recipient": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_recipient_tabs": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_recipients": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_scheduled_sending": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_workflow": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_template_workflow_step": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_user_authorization": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_user_authorizations": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_user_custom_settings": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_user_profile_image": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_user_signature": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.delete_user_signature_image": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.disconnect_cloud_storage_provider": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.disconnect_cloud_storage_providers": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.download_billing_invoice": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.download_brand_file": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.download_comments_transcript": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.download_document": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.download_template_document": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_account": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_account_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_account_signature": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_account_signature_image": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_billing_invoice": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_billing_payment": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_billing_plan": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_brand": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_brand_logo": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_brand_resource": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_bulk_send_batch": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_bulk_send_list": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_cloud_storage_folder": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_cloud_storage_provider": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_connect_configuration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_connect_log": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_connect_oauth_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_consumer_disclosure": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_contact": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_current_user_password_rules": {"effect": "read", "unscoped": True},
    "docusign.get_custom_tab": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_document_responsive_html_preview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_enote_configuration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_envelope_attachment": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_delayed_routing": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_docgen_form_fields": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_email_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_form_data": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_html_definitions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_lock": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_notification": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_purge_configuration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_responsive_html_preview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_scheduled_sending": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_share": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_workflow": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_envelope_workflow_step": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_notary": {"effect": "read"},
    "docusign.get_notary_jurisdiction": {"effect": "read"},
    "docusign.get_notification_defaults": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_page_image": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_password_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_permission_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_powerform": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_powerform_form_data": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_recipient_consumer_disclosure": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_recipient_document_visibility": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_recipient_initials_image": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_recipient_signature": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_recipient_signature_image": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_recipient_tabs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_request_log": {"effect": "read"},
    "docusign.get_request_log_settings": {"effect": "read"},
    "docusign.get_service_information": {"effect": "read", "unscoped": True},
    "docusign.get_shared_access": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_signing_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_signing_url": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_tab_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_template_delayed_routing": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_document_responsive_html_preview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_html_definitions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_lock": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_notification": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_page_image": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_recipient_document_visibility": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_recipient_tabs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_responsive_html_preview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_scheduled_sending": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_workflow": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_template_workflow_step": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_user": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_user_authorization": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_user_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_user_profile_image": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_user_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_user_signature": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_user_signature_image": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.get_watermark": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.get_watermark_preview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_account_custom_fields": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_account_signatures": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_agent_user_authorizations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_api_resources": {"effect": "read", "unscoped": True},
    "docusign.list_bcc_email_archive_history": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_bcc_email_archives": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_billing_charges": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_billing_invoices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_billing_payments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_brand_resources": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_brands": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.list_bulk_send_batch_envelopes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_bulk_send_batches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_bulk_send_lists": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_cloud_storage_items": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_cloud_storage_providers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_connect_all_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_connect_configurations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_connect_failures": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_connect_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_connect_secrets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_connect_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_custom_tabs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_document_fields": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_document_pages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_document_tabs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_documents": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.list_envelope_attachments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_envelope_audit_events": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_envelope_custom_fields": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_envelope_shares": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_envelope_statuses": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_envelope_templates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_envelope_transfer_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_envelopes": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.list_favorite_templates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_folder_envelopes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_folders": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.list_group_brands": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_group_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_groups": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.list_identity_verifications": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_notary_journals": {"effect": "read"},
    "docusign.list_notary_jurisdictions": {"effect": "read"},
    "docusign.list_past_due_billing_invoices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_payment_gateway_accounts": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_permission_profiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_powerform_senders": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_powerforms": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.list_recipients": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.list_request_logs": {"effect": "read"},
    "docusign.list_seal_providers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_search_folder_envelopes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_shared_envelopes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_signature_providers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_signing_group_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_signing_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_supported_languages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_template_custom_fields": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_template_document_fields": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_template_document_pages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_template_document_tabs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_template_documents": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_template_recipients": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_templates": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.list_unsupported_file_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_user_authorizations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_user_custom_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_user_signatures": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.list_users": {"effect": "read", "scopes": {"account_id": "account"}},
    "docusign.move_envelopes": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.purge_envelope_documents": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.remove_document_template": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.remove_favorite_templates": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.remove_group_brands": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.remove_group_users": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.remove_signing_group_users": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.rename_bulk_send_batch": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.republish_connect_envelopes": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.resend_envelope": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.retry_connect_envelope": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.retry_connect_envelopes": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.revoke_correct_view": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.rotate_document_page": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.rotate_template_page": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.search_envelopes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.send_bulk_send_list": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.send_envelope": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.share_template_with_groups": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.test_bulk_send_list": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "docusign.unshare_template_from_groups": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_account_custom_field": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_account_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_account_signature": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_account_signatures": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_brand": {"effect": "write", "scopes": {"account_id": "account"}},
    "docusign.update_brand_resource": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_bulk_send_list": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_connect_configuration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_connect_oauth_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_consumer_disclosure": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_contacts": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_custom_tab": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_document_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_document_tabs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_enote_configuration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_attachment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_custom_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_delayed_routing": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_docgen_form_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_document": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_email_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_lock": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_notification": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_purge_configuration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_scheduled_sending": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_share": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_shares": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_transfer_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_transfer_rules": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_workflow": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_envelope_workflow_step": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_groups": {"effect": "write", "scopes": {"account_id": "account"}},
    "docusign.update_notary": {"effect": "write"},
    "docusign.update_notary_jurisdiction": {"effect": "write"},
    "docusign.update_notification_defaults": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_password_rules": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_permission_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_powerform": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_recipient_document_visibility": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_recipient_tabs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_recipients": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_recipients_document_visibility": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_request_log_settings": {"effect": "write"},
    "docusign.update_shared_access": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_signing_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_signing_groups": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_tab_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_auto_match": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_custom_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_delayed_routing": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_document": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_document_fields": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_document_tabs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_lock": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_notification": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_recipient_document_visibility": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_recipient_tabs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_recipients": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_recipients_document_visibility": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_scheduled_sending": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_workflow": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_template_workflow_step": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_user": {"effect": "write", "scopes": {"account_id": "account"}},
    "docusign.update_user_authorization": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_user_custom_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_user_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_user_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_user_signature": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_user_signatures": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.update_users": {"effect": "write", "scopes": {"account_id": "account"}},
    "docusign.update_watermark": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.upload_account_signature_image": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.upload_brand_logo": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.upload_recipient_initials_image": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.upload_recipient_signature_image": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.upload_user_profile_image": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.upload_user_signature_image": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "docusign.void_envelope": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
}
