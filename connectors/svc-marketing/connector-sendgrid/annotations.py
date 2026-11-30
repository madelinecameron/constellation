"""Effect and scope annotations for the SendGrid capabilities."""

SCOPE_ROLES = [
    {
        "name": "subuser",
        "label": "SendGrid subuser",
        "description": "Subuser username the call acts as, via on_behalf_of",
        "case_insensitive": False,
    }
]

ANNOTATIONS = {
    "sendgrid.activate_template_version": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.add_allowed_ips": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.add_authenticated_domain_ip": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.add_contacts": {"effect": "write"},
    "sendgrid.add_global_suppressions": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.add_group_suppressions": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.add_ip_to_pool": {"effect": "write"},
    "sendgrid.add_ips": {"effect": "destructive"},
    "sendgrid.add_send_ip": {"effect": "destructive"},
    "sendgrid.add_send_ip_pool_ips": {"effect": "write"},
    "sendgrid.add_send_ip_subusers": {"effect": "write"},
    "sendgrid.associate_authenticated_domain_subuser": {"effect": "write"},
    "sendgrid.associate_authenticated_domain_subusers": {"effect": "write"},
    "sendgrid.associate_branded_link_subuser": {"effect": "write"},
    "sendgrid.create_alert": {"effect": "write", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.create_authenticated_domain": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_branded_link": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_design": {"effect": "write"},
    "sendgrid.create_event_webhook": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_field_definition": {"effect": "write"},
    "sendgrid.create_integration": {"effect": "write"},
    "sendgrid.create_ip_pool": {"effect": "write"},
    "sendgrid.create_list": {"effect": "write"},
    "sendgrid.create_mail_batch": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_parse_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_reverse_dns": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_scheduled_send": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_segment": {"effect": "write"},
    "sendgrid.create_send_ip_pool": {"effect": "write"},
    "sendgrid.create_sender": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_single_send": {"effect": "write"},
    "sendgrid.create_sso_certificate": {"effect": "write"},
    "sendgrid.create_sso_integration": {"effect": "write"},
    "sendgrid.create_sso_teammate": {"effect": "write"},
    "sendgrid.create_subuser": {"effect": "write"},
    "sendgrid.create_template": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_template_version": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_unsubscribe_group": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.create_verified_sender": {"effect": "write"},
    "sendgrid.create_webhook_security_policy": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_alert": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_allowed_ip": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_allowed_ips": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_api_key": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_authenticated_domain": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_block": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_blocks": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_bounce": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_bounces": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_branded_link": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_contact_identifier": {"effect": "destructive"},
    "sendgrid.delete_contacts": {"effect": "destructive"},
    "sendgrid.delete_design": {"effect": "destructive"},
    "sendgrid.delete_event_webhook": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_field_definition": {"effect": "destructive"},
    "sendgrid.delete_global_suppression": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_group_suppression": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_integrations": {"effect": "destructive"},
    "sendgrid.delete_invalid_email": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_invalid_emails": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_ip_pool": {"effect": "destructive"},
    "sendgrid.delete_list": {"effect": "destructive"},
    "sendgrid.delete_parse_setting": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_pending_teammate": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_reverse_dns": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_scheduled_send": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_segment": {"effect": "destructive"},
    "sendgrid.delete_send_ip_pool": {"effect": "destructive"},
    "sendgrid.delete_sender": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_single_send": {"effect": "destructive"},
    "sendgrid.delete_single_sends": {"effect": "destructive"},
    "sendgrid.delete_spam_report": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_spam_reports": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_sso_certificate": {"effect": "destructive"},
    "sendgrid.delete_sso_integration": {"effect": "destructive"},
    "sendgrid.delete_subuser": {"effect": "destructive"},
    "sendgrid.delete_teammate": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_template": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_template_version": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_unsubscribe_group": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.delete_verified_sender": {"effect": "destructive"},
    "sendgrid.delete_webhook_security_policy": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.disassociate_authenticated_domain_subuser": {"effect": "destructive"},
    "sendgrid.disassociate_branded_link_subuser": {"effect": "destructive"},
    "sendgrid.disassociate_subuser_authenticated_domains": {"effect": "destructive"},
    "sendgrid.duplicate_design": {"effect": "write"},
    "sendgrid.duplicate_prebuilt_design": {"effect": "write"},
    "sendgrid.duplicate_single_send": {"effect": "write"},
    "sendgrid.duplicate_template": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.email_dns_records": {"effect": "write"},
    "sendgrid.erase_recipient_data": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.export_automation_stats": {"effect": "read"},
    "sendgrid.export_contacts": {"effect": "write"},
    "sendgrid.export_single_send_stats": {"effect": "read"},
    "sendgrid.get_account": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_address_whitelist_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_alert": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_allowed_ip": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_api_key": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_authenticated_domain": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_automation_stats": {"effect": "read"},
    "sendgrid.get_block": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_bounce": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_bounce_classification": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_bounce_purge_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_branded_link": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_category_stat_sums": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_click_tracking_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_contact": {"effect": "read"},
    "sendgrid.get_contact_count": {"effect": "read"},
    "sendgrid.get_contact_export": {"effect": "read"},
    "sendgrid.get_contact_import": {"effect": "read"},
    "sendgrid.get_contacts_by_ids": {"effect": "read"},
    "sendgrid.get_credits": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_default_authenticated_domain": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_default_branded_link": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_design": {"effect": "read"},
    "sendgrid.get_email_group_suppressions": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_email_log": {"effect": "read"},
    "sendgrid.get_email_stats": {"effect": "read"},
    "sendgrid.get_email_validation_job": {"effect": "read"},
    "sendgrid.get_enforced_tls": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_event_webhook": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_footer_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_forward_bounce_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_forward_spam_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_global_suppression": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_google_analytics_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_integration": {"effect": "read"},
    "sendgrid.get_invalid_email": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_ip": {"effect": "read"},
    "sendgrid.get_ip_pool": {"effect": "read"},
    "sendgrid.get_ip_warmup": {"effect": "read"},
    "sendgrid.get_list": {"effect": "read"},
    "sendgrid.get_list_contact_count": {"effect": "read"},
    "sendgrid.get_mail_batch": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_message": {"effect": "read"},
    "sendgrid.get_messages_csv_download": {"effect": "read"},
    "sendgrid.get_open_tracking_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_parse_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_prebuilt_design": {"effect": "read", "unscoped": True},
    "sendgrid.get_remaining_ip_count": {"effect": "read"},
    "sendgrid.get_reverse_dns": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_scheduled_send": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_segment": {"effect": "read"},
    "sendgrid.get_send_ip": {"effect": "read"},
    "sendgrid.get_send_ip_pool": {"effect": "read"},
    "sendgrid.get_sender": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_signed_event_webhook": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_single_send": {"effect": "read"},
    "sendgrid.get_single_send_stats": {"effect": "read"},
    "sendgrid.get_spam_report": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_sso_certificate": {"effect": "read"},
    "sendgrid.get_sso_integration": {"effect": "read"},
    "sendgrid.get_subscription_tracking_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_subuser_authenticated_domain": {"effect": "read"},
    "sendgrid.get_subuser_branded_link": {"effect": "read"},
    "sendgrid.get_subuser_credits": {"effect": "read"},
    "sendgrid.get_subuser_monthly_stats": {"effect": "read"},
    "sendgrid.get_subuser_stat_sums": {"effect": "read"},
    "sendgrid.get_teammate": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_template": {"effect": "read"},
    "sendgrid.get_template_setting": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_template_version": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_unsubscribe_group": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_user_email": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_user_profile": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.get_username": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.get_verified_sender_steps": {"effect": "read"},
    "sendgrid.get_webhook_security_policy": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.invite_teammate": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_access_activity": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_alerts": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.list_all_group_suppressions": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_allowed_ips": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_api_keys": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.list_assigned_ips": {"effect": "read"},
    "sendgrid.list_authenticated_domains": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_automation_link_stats": {"effect": "read"},
    "sendgrid.list_automation_stats": {"effect": "read"},
    "sendgrid.list_blocks": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.list_bounce_classifications": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_bounces": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.list_branded_links": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_browser_stats": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_categories": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_category_stats": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_client_stats": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_client_type_stats": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_contact_exports": {"effect": "read"},
    "sendgrid.list_contacts": {"effect": "read"},
    "sendgrid.list_designs": {"effect": "read"},
    "sendgrid.list_device_stats": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_email_validation_jobs": {"effect": "read"},
    "sendgrid.list_engagement_quality_scores": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_event_webhooks": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_field_definitions": {"effect": "read"},
    "sendgrid.list_geo_stats": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_global_unsubscribes": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_group_suppressions": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_integrations": {"effect": "read"},
    "sendgrid.list_invalid_emails": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_ip_pools": {"effect": "read"},
    "sendgrid.list_ip_warmups": {"effect": "read"},
    "sendgrid.list_ips": {"effect": "read"},
    "sendgrid.list_lists": {"effect": "read"},
    "sendgrid.list_mail_settings": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_mailbox_provider_stats": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_messages": {"effect": "read"},
    "sendgrid.list_parse_settings": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_parse_stats": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_partner_settings": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_pending_teammates": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_prebuilt_designs": {"effect": "read", "unscoped": True},
    "sendgrid.list_reverse_dns": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_scheduled_sends": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_scopes": {"effect": "read", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.list_segments": {"effect": "read"},
    "sendgrid.list_send_ip_pool_ips": {"effect": "read"},
    "sendgrid.list_send_ip_pools": {"effect": "read"},
    "sendgrid.list_send_ip_subusers": {"effect": "read"},
    "sendgrid.list_send_ips": {"effect": "read"},
    "sendgrid.list_senders": {"effect": "read"},
    "sendgrid.list_single_send_categories": {"effect": "read"},
    "sendgrid.list_single_send_link_stats": {"effect": "read"},
    "sendgrid.list_single_send_stats": {"effect": "read"},
    "sendgrid.list_single_sends": {"effect": "read"},
    "sendgrid.list_spam_reports": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_sso_integration_certificates": {"effect": "read"},
    "sendgrid.list_sso_integrations": {"effect": "read"},
    "sendgrid.list_subuser_authenticated_domains": {"effect": "read"},
    "sendgrid.list_subuser_engagement_quality_scores": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_subuser_reputations": {"effect": "read"},
    "sendgrid.list_subuser_stats": {"effect": "read"},
    "sendgrid.list_subusers": {"effect": "read"},
    "sendgrid.list_subusers_monthly_stats": {"effect": "read"},
    "sendgrid.list_suppressions": {"effect": "read"},
    "sendgrid.list_teammate_subuser_access": {"effect": "read"},
    "sendgrid.list_teammates": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_templates": {"effect": "read"},
    "sendgrid.list_tracking_settings": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_unsubscribe_groups": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.list_verified_sender_domains": {"effect": "read"},
    "sendgrid.list_verified_senders": {"effect": "read"},
    "sendgrid.list_webhook_security_policies": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.refresh_segment": {"effect": "write"},
    "sendgrid.remove_authenticated_domain_ip": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.remove_ip_from_pool": {"effect": "destructive"},
    "sendgrid.remove_list_contacts": {"effect": "destructive"},
    "sendgrid.remove_send_ip_pool_ips": {"effect": "destructive"},
    "sendgrid.remove_send_ip_subusers": {"effect": "destructive"},
    "sendgrid.rename_api_key": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.rename_ip_pool": {"effect": "write"},
    "sendgrid.request_messages_csv": {"effect": "write"},
    "sendgrid.resend_sender_verification": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.resend_teammate_invite": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.resend_verified_sender": {"effect": "write"},
    "sendgrid.schedule_single_send": {"effect": "write"},
    "sendgrid.search_contacts": {"effect": "read"},
    "sendgrid.search_contacts_by_emails": {"effect": "read"},
    "sendgrid.search_contacts_by_identifiers": {"effect": "read"},
    "sendgrid.search_email_logs": {"effect": "read"},
    "sendgrid.search_group_suppressions": {
        "effect": "read",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.search_single_sends": {"effect": "read"},
    "sendgrid.send_mail": {"effect": "write"},
    "sendgrid.send_test_marketing_email": {"effect": "write"},
    "sendgrid.start_ip_warmup": {"effect": "write"},
    "sendgrid.stop_ip_warmup": {"effect": "write"},
    "sendgrid.test_event_webhook": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.unschedule_single_send": {"effect": "write"},
    "sendgrid.update_address_whitelist_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_alert": {"effect": "write", "scopes": {"on_behalf_of": "subuser"}},
    "sendgrid.update_api_key": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_authenticated_domain": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_bounce_purge_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_branded_link": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_click_tracking_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_design": {"effect": "write"},
    "sendgrid.update_enforced_tls": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_event_webhook": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_field_definition": {"effect": "write"},
    "sendgrid.update_footer_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_forward_bounce_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_forward_spam_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_google_analytics_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_integration": {"effect": "write"},
    "sendgrid.update_list": {"effect": "write"},
    "sendgrid.update_open_tracking_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_parse_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_scheduled_send": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_segment": {"effect": "write"},
    "sendgrid.update_send_ip": {"effect": "write"},
    "sendgrid.update_send_ip_pool": {"effect": "write"},
    "sendgrid.update_sender": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_signed_event_webhook": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_single_send": {"effect": "write"},
    "sendgrid.update_sso_certificate": {"effect": "write"},
    "sendgrid.update_sso_integration": {"effect": "write"},
    "sendgrid.update_sso_teammate": {"effect": "write"},
    "sendgrid.update_subscription_tracking_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_subuser": {"effect": "write"},
    "sendgrid.update_subuser_credits": {"effect": "write"},
    "sendgrid.update_subuser_ips": {"effect": "destructive"},
    "sendgrid.update_subuser_remaining_credits": {"effect": "write"},
    "sendgrid.update_subuser_website_access": {"effect": "write"},
    "sendgrid.update_teammate": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_template": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_template_setting": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_template_version": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_unsubscribe_group": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_user_email": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_user_profile": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_username": {
        "effect": "destructive",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.update_verified_sender": {"effect": "write"},
    "sendgrid.update_webhook_security_policy": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.validate_authenticated_domain": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.validate_branded_link": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.validate_email": {"effect": "write"},
    "sendgrid.validate_reverse_dns": {
        "effect": "write",
        "scopes": {"on_behalf_of": "subuser"},
    },
    "sendgrid.verify_sender_token": {"effect": "write"},
}
