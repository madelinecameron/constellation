"""Effect and scope annotations for the Cloudflare capabilities."""

SCOPE_ROLES = [
    {
        "name": "account",
        "label": "Cloudflare account",
        "description": "Account ID whose resources the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "zone",
        "label": "Cloudflare zone",
        "description": "Zone ID of the domain the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "cloudflare.abuse_reports.get_abuse_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.abuse_reports.get_appeal_eligibility": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.abuse_reports.get_submitted_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.abuse_reports.list_abuse_reports": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.abuse_reports.list_report_emails": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.abuse_reports.list_report_mitigations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.abuse_reports.list_submitted_report_emails": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.abuse_reports.list_submitted_reports": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.abuse_reports.submit_mitigation_appeal": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.convert_app_policy_to_reusable": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_app_ca": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_app_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_certificate": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_custom_page": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_identity_provider": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_identity_provider_saml_certificate": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_idp_federation_grant": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_organization": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_policy_test": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_service_token": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_user": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_user_population": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_user_population_user": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.create_zone_app": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.create_zone_app_ca": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.create_zone_app_policy": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.create_zone_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.create_zone_group": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.create_zone_identity_provider": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.create_zone_organization": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.create_zone_service_token": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.delete_app": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_app_ca": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_app_policy": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_certificate": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_custom_page": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_identity_provider": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_idp_federation_grant": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_policy": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_scim_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_scim_user": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_service_token": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_tag": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_user": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_user_mfa_authenticator": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_user_passkey": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_user_population": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_user_population_user": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.delete_zone_app": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.delete_zone_app_ca": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.delete_zone_app_policy": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.delete_zone_certificate": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.delete_zone_group": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.delete_zone_identity_provider": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.delete_zone_service_token": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.get_app": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_app_ca": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_app_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_app_user_policy_checks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_certificate": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_custom_page": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_doh_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_identity_provider": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_idp_federation_grant": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_jit_request_log": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_key_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_organization": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_policy_test": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_saml_certificate": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_scim_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_scim_user": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_service_token": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_tag": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_trust_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_user": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_user_active_session": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_user_last_seen_identity": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_user_population": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_user_population_user": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.get_zone_app": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.access.get_zone_app_ca": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.get_zone_app_policy": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.get_zone_app_user_policy_checks": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.get_zone_certificate": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.get_zone_group": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.get_zone_identity_provider": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.get_zone_organization": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.get_zone_service_token": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.list_app_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_apps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_authentication_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_authenticator_device_aaguids": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_cas": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_certificate_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_certificates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_custom_pages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_identity_providers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_idp_federation_grants": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_jit_request_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_policy_test_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_saml_certificates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_scim_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_scim_update_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_scim_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_service_tokens": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_user_active_sessions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_user_failed_logins": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_user_population_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_user_populations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.list_zone_app_policies": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.list_zone_apps": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.list_zone_cas": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.list_zone_certificate_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.list_zone_certificates": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.list_zone_groups": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.list_zone_identity_providers": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.list_zone_service_tokens": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.refresh_service_token": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.replace_app_settings": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.replace_trust_settings": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.replace_user_population_user": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.replace_zone_app_settings": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.revoke_app_tokens": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.revoke_user": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.revoke_zone_app_tokens": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.revoke_zone_user": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.rotate_keys": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.rotate_saml_certificate": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_app_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_app_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_certificate": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_certificate_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_custom_page": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_doh_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_identity_provider": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_key_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_organization": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_seats": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_service_token": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_trust_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_user": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_user_population": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_user_population_user": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.access.update_zone_app": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.update_zone_app_policy": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.update_zone_app_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.update_zone_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.update_zone_certificate_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.update_zone_group": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.update_zone_identity_provider": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.update_zone_organization": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.update_zone_service_token": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.access.validate_custom_page": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.batch_move": {"effect": "destructive"},
    "cloudflare.accounts.create_custom_nameserver": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.delete_custom_nameserver": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.get": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.accounts.get_permission_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.get_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.list": {"effect": "read"},
    "cloudflare.accounts.list_custom_nameservers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.list_organizations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.list_permission_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.move": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.trace_request": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.update": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.accounts.update_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.add_address_map_account": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.add_address_map_ip": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.add_address_map_ips": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.add_address_map_zone": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.add_address_map_zones": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.create_address_map": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.create_bgp_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.create_delegation": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.create_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.create_regional_hostname": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.addressing.create_regional_prefix_binding": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.create_service_binding": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.delete_address_map": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.delete_bgp_prefix": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.delete_delegation": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.delete_prefix": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.delete_regional_hostname": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.addressing.delete_regional_prefix_binding": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.delete_service_binding": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.get_address_map": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.get_bgp_prefix": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.get_dls_region": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.get_prefix": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.get_regional_hostname": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.addressing.get_regional_prefix_binding": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.get_service_binding": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_address_maps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_bgp_prefixes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_delegations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_dls_regions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_leases": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_loa_documents": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_prefixes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_regional_hostname_regions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_regional_hostnames": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.addressing.list_regional_prefix_bindings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_service_bindings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.list_services": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.remove_address_map_account": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.remove_address_map_ip": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.remove_address_map_ips": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.remove_address_map_zone": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.remove_address_map_zones": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.update_address_map": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.update_bgp_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.update_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.update_regional_hostname": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.addressing.update_regional_prefix_binding": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.addressing.validate_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.create_memory": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.create_namespace": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.delete_memory": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.delete_namespace": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.delete_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.delete_session": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.get_memory": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.get_namespace": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.get_profile_summary": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.ingest_conversation": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.list_memories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.list_namespaces": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.list_profiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.agent_memory.search_memories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.convert_to_markdown": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.create_finetune": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.delete_finetune": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.get_model_schema": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.list_finetunes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.list_markdown_formats": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.list_public_finetunes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.run": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.ai.run_model": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.ai.search_authors": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.search_models": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai.search_tasks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.create_custom_domain": {
        "effect": "write",
        "scopes": {"account_id": "account", "body_zone_id": "zone"},
    },
    "cloudflare.ai_gateway.create_custom_provider": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.create_gateway": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.create_provider_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.create_provider_cost": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.create_route": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.create_route_version": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.delete_custom_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.delete_custom_provider": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.delete_gateway": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.delete_logs": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.delete_provider_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.delete_provider_cost": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.delete_route": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.delete_topup_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.deploy_route_version": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_credit_balance": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_custom_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_custom_provider": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_gateway": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_log": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_log_request": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_log_response": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_logging_state": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_provider_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_provider_cost": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_provider_url": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_route": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_route_version": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_topup_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_topup_limits": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.get_usage_history": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_custom_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_custom_providers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_gateways": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_invoices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_provider_configs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_provider_costs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_route_deployments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_route_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.list_routes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.preview_invoice": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.search_web": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.update_custom_provider": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.update_gateway": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.update_log": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.update_logging_state": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.update_provider_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.update_provider_cost": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_gateway.update_route": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.cancel_job": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.create_instance": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.create_job": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.create_namespace": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.create_token": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.delete_instance": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.delete_item": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.delete_namespace": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.delete_token": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.get_instance": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.get_item": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.get_job": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.get_namespace": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.get_rag_job": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.get_stats": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.get_token": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_instances": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_item_chunks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_item_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_items": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_job_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_jobs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_namespaces": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_rag_files": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_rag_job_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_rag_jobs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.list_tokens": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.move_instance": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.purge_cache": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.run_instance_chat": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.run_namespace_chat": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.run_rag_search": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.search_instance": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.search_namespace": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.search_rag": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.sync_item": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.sync_rag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.update_instance": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.update_namespace": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.update_token": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ai_search.upsert_item": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.analytics.list_datasets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.analytics.search_account_datasets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.analytics.search_analytics_engine": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.api_shield.attach_labels_to_operations": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.attach_operation_labels": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.create_operation": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.create_operations": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.create_schema": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.create_token_config": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.create_token_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.create_token_rules": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.create_user_labels": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.delete_operation": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.delete_operation_validation_setting": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.delete_operations": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.delete_schema": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.delete_token_config": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.delete_token_rule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.delete_user_label": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.delete_user_labels": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.detach_labels_from_operations": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.detach_operation_labels": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_discovered_operation": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_managed_label": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_operation": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_operation_validation_setting": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_schema": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_session_identifiers": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_token_config": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_token_rule": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_user_label": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.get_validation_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_discovered_operations": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_discovered_schemas": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_labels": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_operation_schemas": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_operation_validation_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_operations": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_schema_hosts": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_schema_operations": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_schemas": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_token_configs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.list_token_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.preview_token_rule": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.replace_labels_on_operations": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.replace_managed_label_operations": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.replace_operation_labels": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.replace_token_config_keys": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.replace_user_label": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.replace_user_label_operations": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.replace_validation_settings": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_discovered_operation": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_discovered_operations": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_operation_validation_setting": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_operation_validation_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_schema": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_session_identifiers": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_token_config": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_token_config_keys": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_token_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_token_rules": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_user_label": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.api_shield.update_validation_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.artifacts.create_namespace": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.create_repo": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.delete_namespace": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.delete_repo": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.delete_token": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.fork_repo": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.get_commit": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.get_file_at_ref": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.get_namespace": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.get_repo": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.get_tree": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.import_repo": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.list_commits": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.list_namespaces": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.list_repos": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.artifacts.list_tokens": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.audit_logs.list_account_audit_log_history": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.audit_logs.list_account_audit_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.audit_logs.list_account_audit_logs_v2": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.audit_logs.list_organization_audit_log_history": {"effect": "read"},
    "cloudflare.audit_logs.list_organization_audit_logs": {"effect": "read"},
    "cloudflare.audit_logs.list_product_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.audit_logs.list_user_audit_logs": {"effect": "read"},
    "cloudflare.billing.check_billing_address": {"effect": "read", "unscoped": True},
    "cloudflare.billing.create_subscription_cancel_reason": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.delete_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.get_account_subscription": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.get_available_plan": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.billing.get_billable_usage_info": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.get_credits": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.get_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.get_rate_plan": {"effect": "read", "unscoped": True},
    "cloudflare.billing.get_subscription_cancel_reason": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.get_zone_subscription": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.billing.list_account_media_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_account_stream_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_account_subscriptions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_available_plans": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.billing.list_available_rate_plans": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.billing.list_bad_debts": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_billable_metrics": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_billable_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_billable_usage_v1": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_billing_history": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_billing_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_entitlements": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_organization_billable_usage": {"effect": "read"},
    "cloudflare.billing.list_unpaid_invoices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.list_user_subscriptions": {"effect": "read"},
    "cloudflare.billing.list_zone_media_usage": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.billing.list_zone_stream_usage": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.billing.search_billable_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.update_pdf_invoices": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.update_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.billing.update_profile_email": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.bot_management.create_feedback": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.bot_management.get_fraud_detection_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.bot_management.get_precursor_config": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.bot_management.get_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.bot_management.list_feedback": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.bot_management.update_fraud_detection_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.bot_management.update_precursor_config": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.bot_management.update_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.browser.cancel_crawl": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.extract_json": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.extract_links": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.get_crawl": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.get_recording": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.get_recording_network": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.get_session": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.list_sessions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.render_accessibility_tree": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.render_content": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.render_markdown": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.render_snapshot": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.scrape_page": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser.start_crawl": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser_extension.create_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser_extension.delete_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser_extension.get_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser_extension.get_events_timeseries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser_extension.get_inventory": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser_extension.list_inventories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser_extension.search_events": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.browser_extension.update_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.cancel_build": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.create_build": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.create_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.create_deploy_hook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.create_preview_build": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.create_trigger": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.delete_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.delete_deploy_hook": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.delete_repo_connection": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.delete_token": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.delete_trigger": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.delete_variable": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.get_account_limits": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.get_build": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.get_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.get_deploy_hook": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.get_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.get_preview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.get_repo_config_autofill": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_by_version": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_deploy_hooks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_latest": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_preview_builds": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_previews": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_tokens": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_triggers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_variables": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.list_worker_builds": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.migrate_to_previews": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.purge_build_cache": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.trigger_deploy_hook": {"effect": "write"},
    "cloudflare.builds.update_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.update_deploy_hook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.update_preview": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.update_repo_connection": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.update_trigger": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.builds.update_variables": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cache.clear_cache_reserve": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.clear_smart_shield_cache_reserve": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.create_smart_tiered_cache": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.delete_smart_tiered_cache": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.delete_variants": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.get_cache_reserve": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.get_cache_reserve_clear": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.get_regional_tiered_cache": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.get_smart_shield_cache_reserve_clear": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.get_smart_tiered_cache": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.get_tiered_caching": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.get_variants": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.cache.update_cache_reserve": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.update_regional_tiered_cache": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.update_smart_tiered_cache": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.update_tiered_caching": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cache.update_variants": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cloudforce_one.add_article_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.add_credential_monitor_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.add_event_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.add_group_member": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.cancel_rule_approval": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.check_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.check_structured_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.copy_dataset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_brand_domain_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_brand_logo_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_collection": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_collection_column": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_collection_item": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_dataset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_dataset_permission": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_event": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_event_category": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_event_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_event_relation": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_event_relationships": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_events_bulk": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_indicator": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_indicator_relationship": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_indicator_type": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_indicators_bulk": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_interest_backtest": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_interest_evaluation": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_letter_template": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_priority_intelligence": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_priority_interest": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_priority_requirement": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_project_request": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_project_request_message": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_request": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_request_message": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_rule_exemption": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_scan_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_structured_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_tag_category": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_tag_relationship": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_takedown_letter": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_takedown_notice": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_threat_feed": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.create_threat_skill": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_brand_domain_query": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_brand_logo_query": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_collection": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_collection_column": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_collection_item": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_dataset": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_dataset_events": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_dataset_permission": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_event_category": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_event_query": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_event_relation": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_indicator": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_indicator_relationship": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_indicators": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_letter_template": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_priority_intelligence": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_priority_interest": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_priority_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_priority_requirement": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_request": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_request_asset": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_request_message": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_rule_exemptions": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_rules": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_scan_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_structured_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_tag": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_tag_category": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_tag_relationship": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_takedown_letter": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_takedown_notice": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_threat_feed": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.delete_threat_skill": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.dismiss_brand_domain_matches": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.dismiss_brand_match": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.export_collection": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.generate_article_tags": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.generate_priority_filter": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.generate_takedown_letter": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_article_skill_output": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_binary": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_brand_query_totals": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_collection": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_collection_item": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_dataset": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_dataset_event_raw": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event_aggregate": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event_category": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event_category_catalog": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event_graph": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event_graphql_aggregation": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event_graphql_aggregation_v2": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event_query": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_event_raw": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_indicator": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_indicator_aggregate": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_interest_backtest": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_interest_evaluation": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_legal_response_access": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_letter_template": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_intelligence": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_intelligence_constants": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_intelligence_quota": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_match_aggregate": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_match_series": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_matches_aggregate": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_requirement": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_priority_requirement_quota": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_project_request": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_project_request_constants": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_project_request_message": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_project_request_quota": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_project_request_user": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_request": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_request_asset": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_request_constants": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_request_quota": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_rule_approval": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_rule_exemptions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_rule_stats": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_rule_tree": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_scan_banner": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_scan_result": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_structured_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_structured_rule_schema": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_tag": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_tag_category": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_takedown_letter": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_takedown_notice": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_target_industry_catalog": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_threat_article": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.get_threat_skill": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_actor_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_article_relevance_aggregates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_article_severity_aggregates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_article_skills": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_attackers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_brand_domain_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_brand_domain_queries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_brand_logo_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_brand_logo_queries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_collection_items": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_collections": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_countries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_credential_monitor_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_credential_monitor_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_dataset_permissions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_dataset_target_industries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_datasets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_event_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_event_indicators": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_event_queries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_event_relationships": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_events": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_feed_skills": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_group_members": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_indicator_relationships": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_indicator_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_indicator_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_letter_template_examples": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_letter_templates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_managed_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_priority_intelligence": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_priority_interests": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_priority_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_project_request_assets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_project_request_messages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_project_request_metadata": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_project_request_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_project_requests": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_request_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_rule_approvals": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_scan_configs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_skill_tag_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_structured_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_tag_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_tag_indicators": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_tag_relationships": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_takedown_letters": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_takedown_notices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_target_industries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_threat_articles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_threat_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_threat_feeds": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_threat_indicators": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.list_threat_skills": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.move_dataset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.poll_threat_feeds": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.populate_datasets": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.preview_brand_domain_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.preview_structured_rule_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.remove_article_tag": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.remove_credential_monitor_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.remove_event_tag": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.remove_group_member": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.resubmit_rule_approval": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.resubmit_structured_rule_approval": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.run_article_skill": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_brand_logos": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_collection_items": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_events": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_intelligence": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_priority_requirements": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_request_assets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_request_messages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_requests": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_takedown_notices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.search_threat_signals": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.undismiss_brand_match": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_brand_domain_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_collection": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_collection_column": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_collection_item": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_dataset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_dataset_permission": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_event": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_event_category": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_event_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_event_raw": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_events_bulk": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_feed_skills": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_indicator": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_indicator_relationship": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_letter_template": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_priority_intelligence": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_priority_interest": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_priority_matches": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_priority_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_priority_requirement": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_project_request": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_project_request_message": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_request": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_request_asset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_request_message": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_rule_exemptions": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_scan_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_skill_tag_categories": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_structured_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_structured_rule_approval": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_tag_category": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_tag_relationship": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_takedown_notice": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_threat_article": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_threat_articles": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_threat_feed": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cloudforce_one.update_threat_skill": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.connectivity.create_service": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.connectivity.delete_service": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.connectivity.get_service": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.connectivity.list_services": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.connectivity.update_service": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.create_application": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.create_registry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.create_rollout": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.delete_application": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.delete_registry": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.get_application": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.get_instance": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.list_application_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.list_applications": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.list_instances": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.list_registries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.prepare_image": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.containers.update_application": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_hostnames.create": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.delete": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.delete_certificate": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.delete_fallback_origin": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.get": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.get_fallback_origin": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.get_quota": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.list": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.update": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.update_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_hostnames.update_fallback_origin": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_pages.create_account_asset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_pages.create_zone_asset": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_pages.delete_account_asset": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_pages.delete_zone_asset": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_pages.get_account_asset": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_pages.get_account_page": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_pages.get_zone_asset": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_pages.get_zone_page": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_pages.list_account_assets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_pages.list_account_pages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_pages.list_zone_assets": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_pages.list_zone_pages": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_pages.update_account_asset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_pages.update_account_page": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.custom_pages.update_zone_asset": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.custom_pages.update_zone_page": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.cws.batch_tenant_nodes": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_basic_auth_credential": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_basic_auth_secret": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_deployment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_domain_acl": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_policy_set": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_rego_metadata": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_rego_module": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_tenant_node": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_tenant_structure": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.create_workload": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_basic_auth_credential": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_basic_auth_secret": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_deployment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_domain_acl": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_policy": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_policy_set": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_rego_metadata": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_rego_module": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_tenant_node": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_tenant_structure": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.delete_workload": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_application_version": {"effect": "read", "unscoped": True},
    "cloudflare.cws.get_basic_auth_credential": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_basic_auth_secret": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_deployment": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_domain_acl": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_filter_schema": {"effect": "read", "unscoped": True},
    "cloudflare.cws.get_latest_application_version": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.cws.get_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_policy_set": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_rego_metadata": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_rego_module": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_tenant_node": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_tenant_structure": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.get_workload": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_application_versions": {"effect": "read", "unscoped": True},
    "cloudflare.cws.list_basic_auth_credentials": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_basic_auth_secrets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_category_apis": {"effect": "read", "unscoped": True},
    "cloudflare.cws.list_category_applications": {"effect": "read", "unscoped": True},
    "cloudflare.cws.list_category_operations": {"effect": "read", "unscoped": True},
    "cloudflare.cws.list_deployments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_domain_acls": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_policy_sets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_rego_metadatas": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_rego_modules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_tenant_nodes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_tenant_structures": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.list_workloads": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_deployment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_domain_acl": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_policy_set": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_rego_metadata": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_rego_module": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_tenant_node": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_tenant_structure": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.cws.update_workload": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.create_database": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.delete_database": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.export": {"effect": "write", "scopes": {"account_id": "account"}},
    "cloudflare.d1.get_bookmark": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.get_database": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.import": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.list_databases": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.query": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.raw_query": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.replace_database": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.restore": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.d1.undelete": {"effect": "write", "scopes": {"account_id": "account"}},
    "cloudflare.d1.update_database": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.archive_finding_instances": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_content_export": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_finding_instances_export": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_finding_type": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_findings_export": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_remediation_jobs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_remediation_jobs_export": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.create_webhook_jobs": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.delete_finding_type": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.delete_policy": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.delete_webhook": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_analytics_summary": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_analytics_timeseries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_analytics_top_n": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_asset_schema": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_export": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_finding": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_finding_instance": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_finding_type": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.get_webhook": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.ignore_findings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_asset_schemas": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_content_findings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_exports": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_finding_instances": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_finding_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_findings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_policy_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_remediation_jobs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_remediation_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.list_webhooks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.reset_finding_severity": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.test_new_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.test_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.unarchive_finding_instances": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.unignore_findings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.update_finding_severity": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.update_finding_type": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.update_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.update_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.data_security.validate_finding_type": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.create_allowlist_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.create_dns_protection_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.create_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.create_prefixes_bulk": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.create_syn_protection_filter": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.create_syn_protection_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.create_tcp_flow_protection_filter": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.create_tcp_flow_protection_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_allowlist_prefix": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_allowlist_prefixes": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_botnet_asn": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_dns_protection_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_dns_protection_rules": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_prefix": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_prefixes": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_syn_protection_filter": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_syn_protection_filters": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_syn_protection_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_syn_protection_rules": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_tcp_flow_protection_filter": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_tcp_flow_protection_filters": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_tcp_flow_protection_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.delete_tcp_flow_protection_rules": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_allowlist_prefix": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_botnet_day_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_botnet_full_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_dns_protection_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_prefix": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_syn_protection_filter": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_syn_protection_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_tcp_flow_protection_filter": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_tcp_flow_protection_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.get_tcp_protection_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.list_allowlist_prefixes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.list_botnet_asns": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.list_dns_protection_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.list_prefixes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.list_syn_protection_filters": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.list_syn_protection_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.list_tcp_flow_protection_filters": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.list_tcp_flow_protection_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.update_allowlist_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.update_dns_protection_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.update_prefix": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.update_syn_protection_filter": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.update_syn_protection_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.update_tcp_flow_protection_filter": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.update_tcp_flow_protection_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ddos.update_tcp_protection_status": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.create_deployment_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.create_ip_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.create_managed_network": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.create_posture_integration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.create_posture_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.create_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_deployment_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_device": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_ip_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_managed_network": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_posture_integration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_posture_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_registration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.delete_registrations": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_default_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_deployment_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_device": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_fallback_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_global_disconnect": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_ip_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_managed_network": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_posture_integration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_posture_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_profile_fallback_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_profile_split_tunnel_exclude": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_profile_split_tunnel_include": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_registration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_split_tunnel_exclude": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_split_tunnel_include": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.get_zone_certificate_provisioning": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.devices.list_client_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_deployment_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_devices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_ip_profiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_managed_networks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_posture_integrations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_posture_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_profiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_registrations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.list_target_environments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.reset_fallback_domains": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.reset_profile_fallback_domains": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.reset_profile_split_tunnel_exclude": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.reset_settings": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.reset_split_tunnel_exclude": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.set_global_disconnect": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_default_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_deployment_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_device": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_fallback_domains": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_ip_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_managed_network": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_posture_integration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_posture_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_profile_fallback_domains": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_profile_split_tunnel_exclude": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_profile_split_tunnel_include": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_split_tunnel_exclude": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_split_tunnel_include": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.devices.update_zone_certificate_provisioning": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dex.create_commands": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.create_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.create_test": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.delete_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.delete_test": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_command_quota": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_device_live_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_device_status_over_time": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_fleet_live_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_fleet_status_over_time": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_http_test_percentiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_http_test_results": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_rule": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.dex.get_test": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.dex.get_test_device_count": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_tests_overview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_traceroute_result_network_path": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_traceroute_test_network_path": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_traceroute_test_percentiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.get_traceroute_test_results": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.list_colos": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.list_command_devices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.list_commands": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.list_device_isps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.list_fleet_devices": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.list_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.list_tests": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.list_warp_change_events": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.update_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dex.update_test": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.bulk_update_secrets": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.create_namespace": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.delete_namespace": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.delete_script": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.delete_script_tag": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.delete_scripts": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.delete_secret": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.get_namespace": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.get_script": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.get_script_bindings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.get_script_content": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.get_script_secret": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.get_script_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.list_namespaces": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.list_script_secrets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.list_script_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.list_scripts": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.put_script_content": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.put_script_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.put_script_tags": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.put_secret": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.replace_namespace": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.update_namespace": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.update_script_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.update_script_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dispatch.upload_script": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_custom_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_custom_prompt_topic": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_data_class": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_data_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_data_tag_category": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_dataset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_dataset_version": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_document_fingerprint": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_email_account_mapping": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_email_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_entry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_integration_entry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_predefined_entry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_predefined_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_predefined_profile_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_proximity_word_validator": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_sensitivity_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_sensitivity_level": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.create_worker_validator": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_custom_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_custom_prompt_topic": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_data_class": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_data_tag": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_data_tag_category": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_dataset": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_document_fingerprint": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_email_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_entry": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_integration_entry": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_integration_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_predefined_entry": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_predefined_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_proximity_word_validator": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_sensitivity_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_sensitivity_level": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.delete_worker_validator": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_content_findings_top_n": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_custom_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_custom_prompt_topic": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_data_class": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_data_tag": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_data_tag_category": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_data_tag_category_template": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_dataset": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_document_fingerprint": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_email_account_mapping": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_email_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_entry": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.dlp.get_findings_summary": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_findings_timeseries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_limits": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_predefined_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_predefined_profile_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_proximity_word_validator": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_sensitivity_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_sensitivity_group_template": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_sensitivity_level": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_sensitivity_level_order": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_validator": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_worker_validator": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.get_worker_validator_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_custom_profiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_custom_prompt_topics": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_data_classes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_data_tag_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_data_tag_category_templates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_data_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_datasets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_document_fingerprints": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_email_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_entries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_integration_profile_references": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_profiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_proximity_word_validators": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_sensitivity_group_templates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_sensitivity_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_sensitivity_levels": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_validators": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.list_worker_validators": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.replace_settings": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.reset_settings": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.set_dataset_version_columns": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_custom_entry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_custom_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_custom_prompt_topic": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_data_class": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_data_tag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_data_tag_category": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_dataset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_document_fingerprint": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_email_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_email_rule_priorities": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_entry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_integration_entry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_predefined_entry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_predefined_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_predefined_profile_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_proximity_word_validator": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_sensitivity_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_sensitivity_level": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_sensitivity_level_order": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.update_worker_validator": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dlp.validate_pattern": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.batch_records": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dns.create_dns_firewall": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.create_nameserver_set": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.create_record": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.create_view": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.delete_dns_firewall": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.delete_dnssec": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dns.delete_nameserver_set": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.delete_record": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dns.delete_view": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.export_records": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.get_account_dns_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.get_dns_firewall": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.get_dnssec": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.get_nameserver_set": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.get_record": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.get_records_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.get_reverse_dns": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.get_settings": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.get_usage": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.get_view": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.dns.import_records": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.list_dns_firewalls": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.list_dnssec_zsks": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dns.list_nameserver_sets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.list_records": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.list_scanned_records": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dns.list_views": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.overwrite_record": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dns.review_scanned_records": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dns.trigger_scan": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.update_account_dns_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.update_dns_firewall": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.update_dnssec": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.update_nameserver_set": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.update_record": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.dns.update_reverse_dns": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.dns.update_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.dns.update_view": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_auth.get_dmarc_reports": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_auth.inspect_spf_record": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_auth.update_dmarc_reports": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_domains.create_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_domains.delete_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_domains.get_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_domains.list_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_domains.verify_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_routing.create_address": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_routing.create_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.delete_address": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_routing.delete_rule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.disable_dns": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.disable_routing": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.enable_dns": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.enable_routing": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.get_address": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_routing.get_catch_all_rule": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.get_dns": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.get_rule": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.get_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.list_account_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_routing.list_addresses": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_routing.list_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.plan_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_routing.unlock_dns": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.update_address": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_routing.update_catch_all_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_routing.update_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_security.batch_allow_policies": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.batch_blocked_senders": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.batch_content_policies": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.batch_domains": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.batch_sending_domain_restrictions": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.batch_trusted_domains": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.batch_url_ignore_patterns": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.cancel_bulk_job": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_allow_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_blocked_sender": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_bulk_job": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_content_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_impersonation_registry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_sending_domain_restriction": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_submission": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_trusted_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.create_url_ignore_pattern": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_allow_policy": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_blocked_sender": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_bulk_job": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_content_policy": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_impersonation_registry": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_sending_domain_restriction": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_trusted_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.delete_url_ignore_pattern": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_allow_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_blocked_sender": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_bulk_job": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_content_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_domain_verification": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_impersonation_registry": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_message": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_message_detections": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_message_raw": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_message_trace": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_monthly_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_sending_domain_restriction": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_trusted_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.get_url_ignore_pattern": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_allow_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_blocked_senders": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_bulk_job_messages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_bulk_jobs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_content_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_impersonation_registries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_message_action_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_phishguard_reports": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_sending_domain_restrictions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_submissions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_trusted_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.list_url_ignore_patterns": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.move_message": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.move_messages": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.preview_message": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.preview_messages": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.release_messages": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.replace_allow_policy": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.replace_blocked_sender": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.replace_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.replace_trusted_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.search_messages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.update_allow_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.update_blocked_sender": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.update_content_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.update_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.update_impersonation_registry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.update_sending_domain_restriction": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.update_trusted_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_security.update_url_ignore_pattern": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.create_subdomain": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.create_subdomain_dns": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.create_suppression": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.create_suppressions": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.delete_subdomain": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.delete_suppression": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.get_limits": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.get_message": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.get_reputation": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.get_subdomain": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.get_subdomain_dns": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.get_subdomain_dns_status": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.get_suppression": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.list_subdomain_complaints": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.list_subdomains": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.list_suppressions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.preview_subdomain": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.send_email": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.send_raw_email": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.email_sending.update_subdomain": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.email_sending.update_suppression": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.firewall.create_account_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.firewall.create_lockdown": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.create_ua_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.create_user_rule": {"effect": "write"},
    "cloudflare.firewall.create_zone_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.delete_account_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.firewall.delete_lockdown": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.delete_ua_rule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.delete_user_rule": {"effect": "destructive"},
    "cloudflare.firewall.delete_zone_rule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.get_account_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.firewall.get_lockdown": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.get_ua_rule": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.get_user_rule": {"effect": "read"},
    "cloudflare.firewall.list_account_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.firewall.list_lockdowns": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.list_ua_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.list_user_rules": {"effect": "read"},
    "cloudflare.firewall.list_zone_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.update_account_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.firewall.update_lockdown": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.update_ua_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.firewall.update_user_rule": {"effect": "write"},
    "cloudflare.firewall.update_zone_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.flagship.create_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.create_flag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.delete_app": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.delete_flag": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.get_app": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.get_definitions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.get_flag": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.get_flag_evaluation": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.get_flag_evaluations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.list_apps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.list_flag_changes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.list_flags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.replace_flag": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.update_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.flagship.update_flag": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.activate_certificate": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_account": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_certificate": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_hostname_route": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_list": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_location": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_pac_file": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_proxy_endpoint": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_risk_integration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_ssh_ca": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.create_warp_subnet": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.deactivate_certificate": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_certificate": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_hostname_route": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_list": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_location": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_pac_file": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_proxy_endpoint": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_risk_integration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_ssh_ca": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.delete_warp_subnet": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_account": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_app_review_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_certificate": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_cloudflare_source_subnet": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_configuration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_connectivity_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_hostname_route": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_initial_resolved_ip_subnet": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_list": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_location": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_logging_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_operation": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_pac_file": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_proxy_endpoint": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_risk_behaviors": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_risk_integration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_risk_integration_by_reference": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_rule": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_ssh_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_user_risk": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.get_warp_subnet": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_app_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_certificates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_dns_destination_ips": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_egress_cidr_pairs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_hostname_routes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_list_items": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_lists": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_locations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_operations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_pac_files": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_proxy_endpoints": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_risk_integrations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_ssh_cas": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_subnets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_tenant_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.list_user_risk_scores": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.replace_configuration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.replace_list": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.replace_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.reset_rule_expiration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.reset_user_risk": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.rotate_ssh_seed": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_app_review_status": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_cloudflare_source_subnet": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_configuration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_connectivity_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_hostname_route": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_initial_resolved_ip_subnet": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_list_items": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_location": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_logging_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_pac_file": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_proxy_endpoint": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_risk_behaviors": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_risk_integration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_rules": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_ssh_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.gateway.update_warp_subnet": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.healthchecks.create_healthcheck": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.create_smart_shield_healthcheck": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.delete_healthcheck": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.delete_healthcheck_preview": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.delete_smart_shield_healthcheck": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.get_healthcheck": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.get_healthcheck_preview": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.get_smart_shield_healthcheck": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.list_healthchecks": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.list_smart_shield_healthchecks": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.preview_healthcheck": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.replace_healthcheck": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.replace_smart_shield_healthcheck": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.update_healthcheck": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.healthchecks.update_smart_shield_healthcheck": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.hyperdrive.create": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.hyperdrive.delete": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.hyperdrive.get": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.hyperdrive.list": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.hyperdrive.replace": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.hyperdrive.restart": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.hyperdrive.update": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.add_user_group_members": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.create_oauth_client": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.create_resource_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.create_scim_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.create_scim_user": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.create_sso_connector": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.create_user_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.delete_oauth_client": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.delete_oauth_client_previous_secret": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.delete_resource_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.delete_scim_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.delete_scim_user": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.delete_sso_connector": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.delete_user_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.delete_user_group_member": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_oauth_client": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_resource_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_scim_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_scim_resource_type": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_scim_schema": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_scim_service_provider_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_scim_user": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_sso_connector": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_user_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.get_user_group_member": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_oauth_clients": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_oauth_scopes": {"effect": "read", "unscoped": True},
    "cloudflare.iam.list_resource_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_scim_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_scim_resource_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_scim_schemas": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_scim_users": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_sso_connectors": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_user_group_members": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.list_user_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.replace_scim_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.replace_scim_user": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.replace_user_group_members": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.start_sso_connector_verification": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.update_oauth_client": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.update_resource_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.update_scim_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.update_scim_user": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.update_sso_connector": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.iam.update_user_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.abort_migration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.check_source_connectivity": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.create_direct_upload": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.create_migration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.create_source": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.create_variant": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.delete_image": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.delete_migration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.delete_signing_key": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.delete_source": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.delete_variant": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.get_flows": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.images.get_image": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.get_migration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.get_migration_lifecycle": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.get_source": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.get_source_connectivity": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.get_stats": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.get_variant": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.list_images": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.list_metadata_keys": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.list_migration_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.list_migrations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.list_signing_keys": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.list_sources": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.list_variants": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.start_migration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.update_flows": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.images.update_image": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.update_source": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.update_variant": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.images.upload_image": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.infrastructure.create_target": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.infrastructure.create_targets": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.infrastructure.delete_target": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.infrastructure.delete_targets": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.infrastructure.get_target": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.infrastructure.list_targets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.infrastructure.update_target": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.infrastructure.update_target_tags": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.add_indicator_feed_permission": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.create_brand_queries_bulk": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.create_brand_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.create_indicator_feed": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.create_indicator_feed_provider": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.create_sinkhole": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.create_sinkhole_ingress": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.intel.delete_brand_logo_query": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.delete_brand_patterns": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.delete_brand_queries": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.delete_brands": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.delete_sinkhole": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.delete_sinkhole_ingress": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.intel.dismiss_brand_query_match": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.export_brand_logo_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.export_brand_query_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_asn": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.intel.get_brand_domain_info": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_brand_logo_query": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_brand_queries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_brand_query_total": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_domain_history": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_domains_bulk": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_indicator_feed": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_indicator_feed_download": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_indicator_feed_upload": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_ip_overview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_passive_dns": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_sinkhole": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_sinkhole_ingress": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.intel.get_url_intel": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_url_submissions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.get_whois": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_asn_subnets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_brand_alerts": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_brand_logo_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_brand_logo_queries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_brand_patterns": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_brand_query_matches": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_brand_tracked_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_brands": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_indicator_feed_permissions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_indicator_feeds": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_ip_lists": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_recent_url_submissions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_security_issue_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_sinkhole_ingresses": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_sinkholes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.list_submitted_urls": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.remove_indicator_feed_permission": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.submit_miscategorization": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.undismiss_brand_query_match": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.update_brand_queries": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.update_indicator_feed": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.update_sinkhole": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.intel.update_sinkhole_ingress": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ips.list": {"effect": "read", "unscoped": True},
    "cloudflare.kv.bulk_delete": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.kv.bulk_get": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.kv.bulk_put": {"effect": "write", "scopes": {"account_id": "account"}},
    "cloudflare.kv.create_namespace": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.kv.delete_namespace": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.kv.delete_value": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.kv.get_metadata": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.kv.get_namespace": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.kv.get_value": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.kv.list_keys": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.kv.list_namespaces": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.kv.put_value": {"effect": "write", "scopes": {"account_id": "account"}},
    "cloudflare.kv.rename_namespace": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.create_items": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.create_list": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.delete_items": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.delete_list": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.get_bulk_operation": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.get_item": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.get_list": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.list_items": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.list_lists": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.replace_items": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.lists.update_list": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.create_account_load_balancer": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.create_account_monitor": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.create_account_pool": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.create_monitor_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.create_user_monitor": {"effect": "write"},
    "cloudflare.load_balancers.create_user_pool": {"effect": "write"},
    "cloudflare.load_balancers.create_zone_load_balancer": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.load_balancers.delete_account_load_balancer": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.delete_account_monitor": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.delete_account_pool": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.delete_monitor_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.delete_user_monitor": {"effect": "destructive"},
    "cloudflare.load_balancers.delete_user_pool": {"effect": "destructive"},
    "cloudflare.load_balancers.delete_zone_load_balancer": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.load_balancers.get_account_load_balancer": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.get_account_monitor": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.get_account_pool": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.get_account_pool_health": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.get_account_preview_result": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.get_monitor_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.get_region": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.get_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.get_user_monitor": {"effect": "read"},
    "cloudflare.load_balancers.get_user_pool": {"effect": "read"},
    "cloudflare.load_balancers.get_user_pool_health": {"effect": "read"},
    "cloudflare.load_balancers.get_user_preview_result": {"effect": "read"},
    "cloudflare.load_balancers.get_zone_load_balancer": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.load_balancers.list_account_load_balancers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.list_account_monitor_references": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.list_account_monitors": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.list_account_pool_references": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.list_account_pools": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.list_account_regions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.list_events": {"effect": "read"},
    "cloudflare.load_balancers.list_monitor_group_references": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.list_monitor_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.list_user_monitor_references": {"effect": "read"},
    "cloudflare.load_balancers.list_user_monitors": {"effect": "read"},
    "cloudflare.load_balancers.list_user_pool_references": {"effect": "read"},
    "cloudflare.load_balancers.list_user_pools": {"effect": "read"},
    "cloudflare.load_balancers.list_user_regions": {"effect": "read", "unscoped": True},
    "cloudflare.load_balancers.list_zone_load_balancers": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.load_balancers.preview_account_monitor": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.preview_account_pool": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.preview_user_monitor": {"effect": "read"},
    "cloudflare.load_balancers.preview_user_pool": {"effect": "read"},
    "cloudflare.load_balancers.replace_account_load_balancer": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.replace_account_monitor": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.replace_account_pool": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.replace_monitor_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.replace_user_monitor": {"effect": "destructive"},
    "cloudflare.load_balancers.replace_user_pool": {"effect": "destructive"},
    "cloudflare.load_balancers.replace_zone_load_balancer": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.load_balancers.search_resources": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.update_account_load_balancer": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.update_account_monitor": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.update_account_pool": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.update_account_pools": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.update_monitor_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.load_balancers.update_user_monitor": {"effect": "write"},
    "cloudflare.load_balancers.update_user_pool": {"effect": "write"},
    "cloudflare.load_balancers.update_user_pools": {"effect": "write"},
    "cloudflare.load_balancers.update_zone_load_balancer": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.check_account_destination_exists": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.check_zone_destination_exists": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.create_account_job": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.create_account_ownership_challenge": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.create_transformer": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.create_zone_job": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.create_zone_ownership_challenge": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.delete_account_job": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.delete_transformer": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.delete_zone_job": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.get_account_job": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.get_transformer": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.get_transformer_content": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.get_zone_job": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.list_account_dataset_fields": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.list_account_dataset_jobs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.list_account_jobs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.list_instant_log_jobs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.list_transformer_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.list_transformers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.list_zone_dataset_fields": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.list_zone_dataset_jobs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.list_zone_jobs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.preview_transformer": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.update_account_job": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.update_transformer": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.update_zone_job": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.validate_account_destination": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.validate_account_origin": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.validate_account_ownership": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logpush.validate_zone_destination": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.validate_zone_origin": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logpush.validate_zone_ownership": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.create_account_dataset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.create_zone_dataset": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.delete_account_dataset": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.delete_account_payload_key": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.delete_cmb_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.delete_field_extractor": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.delete_zone_dataset": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.delete_zone_payload_key": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.get_account_dataset": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.get_account_payload_key": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.get_cmb_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.get_field_extractor": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.get_ray_id_logs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.get_received_logs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.get_retention_flag": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.get_zone_dataset": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.get_zone_payload_key": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.list_account_available_datasets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.list_account_datasets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.list_r2_log_files": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.list_received_fields": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.list_zone_available_datasets": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.list_zone_datasets": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.retrieve_r2_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.search_account_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.search_zone_logs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.update_account_dataset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.update_account_payload_key": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.update_cmb_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.update_field_extractor": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.logs.update_retention_flag": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.update_zone_dataset": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.logs.update_zone_payload_key": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.magic.create_acl": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_app_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_cf1_site": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_cni": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_cni_interconnect": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_connector": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_connector_interrupt": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_endpoint_healthcheck": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_filter_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_gre_tunnel": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_ipsec_tunnel": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_lan": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_netflow_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_ramp": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_redundancy_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_route": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_site": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.create_wan": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_acl": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_app": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_app_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_cf1_site": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_cni": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_cni_interconnect": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_connector": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_endpoint_healthcheck": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_filter_profile": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_gre_tunnel": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_ipsec_tunnel": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_lan": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_netflow_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_ramp": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_redundancy_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_route": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_routes": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_site": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.delete_wan": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_acl": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.magic.get_cf1_site": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_cf_interconnect": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_cni": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.magic.get_cni_interconnect": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_cni_interconnect_loa_name": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_cni_interconnect_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_cni_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_cni_slot": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_connector": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_connector_event": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_connector_snapshot": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_endpoint_healthcheck": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_filter_profile": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_gre_tunnel": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_ipsec_tunnel": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_lan": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.magic.get_netflow_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_ramp": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_redundancy_group": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_route": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_site": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.get_wan": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.magic.list_acls": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_app_configs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_apps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_cf1_sites": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_cf_interconnects": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_cni_interconnects": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_cni_slots": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_cnis": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_connector_events": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_connector_interrupts": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_connector_latest_events": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_connector_latest_snapshots": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_connector_snapshots": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_connectors": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_endpoint_healthchecks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_filter_profiles": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_gre_tunnels": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_ipsec_tunnels": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_lans": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_ramps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_redundancy_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_routes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_sites": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.list_wans": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.replace_acl": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.replace_app": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.replace_app_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.replace_connector": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.replace_lan": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.replace_netflow_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.replace_site": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.replace_wan": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.run_traceroute": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.set_ipsec_tunnel_psks": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_acl": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_app_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_cf1_site": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_cf_interconnect": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_cf_interconnects": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_cni": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_cni_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_connector": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_endpoint_healthcheck": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_filter_profile": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_gre_tunnel": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_gre_tunnels": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_ipsec_tunnel": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_ipsec_tunnels": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_lan": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_netflow_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_redundancy_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_route": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_routes": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_site": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic.update_wan": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.apply_onramp": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.create_catalog_sync": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.create_onramp": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.create_provider": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.delete_catalog_sync": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.delete_onramp": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.delete_provider": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.discover_all_providers": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.discover_provider": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.get_address_space": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.get_catalog_sync": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.get_initial_setup": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.get_onramp": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.get_provider": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.get_resource": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.list_catalog_syncs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.list_onramps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.list_prebuilt_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.list_providers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.list_resources": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.plan_onramp": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.preview_resource_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.refresh_catalog_sync": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.replace_address_space": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.replace_catalog_sync": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.replace_onramp": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.replace_provider": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.update_address_space": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.update_catalog_sync": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.update_onramp": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.magic_cloud.update_provider": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.create_portal": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.create_server": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.delete_portal": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.delete_server": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.get_portal": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.get_portal_tool_calls": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.get_server": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.get_server_redirect_uri": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.get_server_tool_calls": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.get_tool_calls": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.list_portals": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.list_servers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.sync_server": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.update_portal": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mcp_portals.update_server": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.members.get": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.members.invite": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.members.list": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.members.remove": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.members.update": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.memberships.delete": {"effect": "destructive"},
    "cloudflare.memberships.get": {"effect": "read"},
    "cloudflare.memberships.list": {"effect": "read"},
    "cloudflare.memberships.update": {"effect": "write"},
    "cloudflare.mnm.create_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.create_pcap": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.create_pcap_bucket": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.create_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.create_rules": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.delete_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.delete_pcap_bucket": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.delete_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.get_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.get_full_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.get_pcap": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.mnm.get_rule": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.mnm.list_pcap_buckets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.list_pcaps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.list_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.replace_config": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.replace_rules": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.stop_pcap": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.update_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.update_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.update_rule_advertisement": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.update_rules": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.mnm.validate_pcap_bucket": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.check_account_monetization": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.check_zone_monetization": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.create_pay_per_crawl_configuration": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.delete_operator_price": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.delete_payment_rule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.delete_payment_rules": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.get_account_monetization": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_account_usage_stats": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_crawler_stripe_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_operator_configuration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_pay_per_crawl_can_be_enabled": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.get_pay_per_crawl_configuration": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.get_pay_per_crawl_signature_link": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_pay_per_crawl_terms": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_pay_per_crawl_terms_signature": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_pay_per_crawl_zones_can_be_enabled": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_pay_per_use_can_be_enabled": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.get_pay_per_use_configuration": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.get_payment_rule": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.get_publisher_stripe_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.get_zone_monetization": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.get_zone_usage_stats": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.list_crawlers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.list_enabled_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.list_pay_per_use_operators": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.list_payment_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.list_price_proposals": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.replace_operator_configuration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.set_operator_price": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.set_price_proposal_decision": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.update_operator_configuration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.update_pay_per_crawl_configuration": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.update_pay_per_crawl_zones_can_be_enabled": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.update_pay_per_use_configuration": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.update_pay_per_use_zones_can_be_enabled": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.monetization.update_payment_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.monetization.update_payment_rules": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.moq.create_relay": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.moq.delete_relay": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.moq.get_relay": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.moq.list_relays": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.moq.list_tokens": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.moq.revoke_token": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.moq.update_relay": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.create_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.create_silences": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.create_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.delete_pagerduty_services": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.delete_policy": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.delete_silence": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.delete_webhook": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.get_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.get_silence": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.get_webhook": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.list_alert_types": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.list_eligible_destinations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.list_history": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.list_pagerduty_services": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.list_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.list_silences": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.list_webhooks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.test_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.update_policy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.update_silences": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.notifications.update_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.add_issue_group_members": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.create_destination": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.create_issue_automation": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.create_issue_group": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.create_saved_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.create_shared_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.delete_destination": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.delete_issue_automation": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.delete_issue_group": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.delete_issue_group_member": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.delete_saved_query": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.get_issue": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.get_issue_automation": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.get_issues_summary": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.get_metrics_export": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.get_saved_query": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.get_shared_query": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.get_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_agent_session_runs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_agent_sessions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_destinations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_issue_automations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_issue_occurrences": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_issues": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_saved_queries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_telemetry_keys": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.list_telemetry_values": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.search_telemetry": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.send_issue_notification": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.update_destination": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.update_issue": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.update_issue_automation": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.update_metrics_export": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observability.update_saved_query": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.observatory.create_schedule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.create_test": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.delete_schedule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.delete_tests": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.get_availabilities": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.get_schedule": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.get_test": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.get_trend": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.list_pages": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.observatory.list_tests": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.one.create_custom_application": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.create_integration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.delete_custom_application": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.delete_integration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.get_application": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.get_application_category": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.get_catalog_application": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.get_integration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.list_application_auth_methods": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.list_application_categories": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.list_application_setup_flows": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.list_applications": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.list_catalog_applications": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.list_integrations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.pause_integration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.resume_integration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.search_applications": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.update_custom_application": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.one.update_integration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.organizations.create_organization": {"effect": "write"},
    "cloudflare.organizations.create_organization_member": {"effect": "write"},
    "cloudflare.organizations.create_organization_members": {"effect": "write"},
    "cloudflare.organizations.delete_organization": {"effect": "destructive"},
    "cloudflare.organizations.delete_organization_member": {"effect": "destructive"},
    "cloudflare.organizations.get_organization": {"effect": "read"},
    "cloudflare.organizations.get_organization_member": {"effect": "read"},
    "cloudflare.organizations.get_organization_profile": {"effect": "read"},
    "cloudflare.organizations.list_organization_accounts": {"effect": "read"},
    "cloudflare.organizations.list_organization_members": {"effect": "read"},
    "cloudflare.organizations.list_organizations": {"effect": "read"},
    "cloudflare.organizations.update_organization": {"effect": "write"},
    "cloudflare.organizations.update_organization_invite": {"effect": "write"},
    "cloudflare.organizations.update_organization_profile": {"effect": "write"},
    "cloudflare.page_rules.create_pagerule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_rules.delete_pagerule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_rules.get_pagerule": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_rules.list_pagerules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_rules.replace_pagerule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_rules.update_pagerule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.create_policy": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.delete_policy": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.get_connection": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.get_cookie": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.get_policy": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.get_script": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.get_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.list_connections": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.list_cookies": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.list_policies": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.list_scripts": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.update_policy": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.page_shield.update_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.pages.add_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.connect_source": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.create_deployment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.create_project": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.delete_deployment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.delete_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.delete_project": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.disconnect_source": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.get_deployment": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.get_deployment_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.get_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.get_project": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.list_deployments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.list_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.list_projects": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.purge_build_cache": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.retry_deployment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.retry_domain_validation": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.rollback_deployment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pages.update_project": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.create_k2_stream": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.create_pipeline": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.create_sink": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.create_stream": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.delete_k2_stream": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.delete_pipeline": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.delete_sink": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.delete_stream": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.get_k2_stream": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.get_pipeline": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.get_sink": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.get_stream": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.list_k2_streams": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.list_k2_subscriptions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.list_pipelines": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.list_sinks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.list_streams": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.update_k2_stream": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.update_stream": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.pipelines.validate_sql": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.ack_messages": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.create": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.create_consumer": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.create_event_subscription": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.delete": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.delete_consumer": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.delete_event_subscription": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.extend_leases": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.get": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.queues.get_consumer": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.get_event_subscription": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.get_metrics": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.get_purge_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.list": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.queues.list_consumers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.list_event_subscriptions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.peek_messages": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.pull_messages": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.purge": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.purge_messages": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.replace": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.send_batch": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.send_message": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.update": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.update_consumer": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.queues.update_event_subscription": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.abort_all_migration_jobs": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.abort_migration_job": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.attach_custom_domain": {
        "effect": "write",
        "scopes": {"account_id": "account", "zone_id": "zone"},
    },
    "cloudflare.r2.check_migration_source": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.check_migration_target": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.create_bucket": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.create_job": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.create_migration_job": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.delete_bucket": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.delete_cors": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.delete_event_notification": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.delete_lock": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.delete_migration_job": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.delete_object": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.delete_objects": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.disable_sippy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.enable_sippy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_bucket": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.r2.get_cors": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.r2.get_custom_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_event_notification": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_job": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.r2.get_lifecycle": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_local_uploads": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_lock": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.r2.get_managed_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_metrics": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_migration_job": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_migration_job_progress": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.get_sippy": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.r2.list_buckets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.list_custom_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.list_event_notifications": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.list_jobs": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.r2.list_migration_job_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.list_migration_jobs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.list_objects": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.pause_migration_job": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.put_cors": {"effect": "write", "scopes": {"account_id": "account"}},
    "cloudflare.r2.put_event_notification": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.put_lifecycle": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.put_local_uploads": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.put_lock": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.remove_custom_domain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.resume_migration_job": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.update_bucket": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.update_custom_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2.update_managed_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.delete_catalog": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.disable_catalog": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.enable_catalog": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.get_catalog": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.get_credential_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.get_maintenance_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.get_table": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.get_table_maintenance_config": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.list_catalogs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.list_namespaces": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.list_table_maintenance_runs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.list_tables": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.trigger_table_maintenance": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.update_maintenance_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.r2_catalog.update_table_maintenance_config": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.radar.get_agent_readiness_summary": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ai_bots_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ai_bots_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ai_bots_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ai_inference_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ai_inference_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ai_markdown_for_agents_summary": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ai_markdown_for_agents_timeseries": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_annotation": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_annotations_outages_locations": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_as112_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_as112_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_as112_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_as112_top_locations": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_as112_top_locations_by_dnssec": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_as112_top_locations_by_edns": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_as112_top_locations_by_ip_version": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer3_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_attacks_layer3_timeseries": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer3_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer3_top_attacks": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer3_top_locations_origin": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer3_top_locations_target": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer7_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_attacks_layer7_timeseries": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer7_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer7_top_ases_origin": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer7_top_attacks": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer7_top_locations_origin": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_attacks_layer7_top_locations_target": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_bgp_hijacks_events": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_ips_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_ips_top_ases": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_leaks_events": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_routes_ases": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_routes_moas": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_routes_path": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_routes_pfx2as": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_routes_realtime": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_routes_stats": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_routes_upstreams_timeseries": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_bgp_rpki_aspa_changes": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_rpki_aspa_snapshot": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_rpki_aspa_timeseries": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_bgp_rpki_roas_timeseries": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_bgp_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_top_ases": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_top_ases_prefixes": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bgp_top_prefixes": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bot": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bots_crawlers_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bots_crawlers_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_bots_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bots_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_bots_timeseries_groups": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ct_authority": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ct_log": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ct_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ct_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ct_timeseries_groups": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_dataset_download_url": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_dns_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_dns_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_dns_timeseries_groups": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_dns_top_ases": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_dns_top_locations": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_email_routing_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_email_routing_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_email_security_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_email_security_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_email_security_top_tlds": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_email_security_top_tlds_by_malicious": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_email_security_top_tlds_by_spam": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_email_security_top_tlds_by_spoof": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_entities_asn": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_entities_asns_as_set": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_entities_asns_botnet_threat_feed": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_entities_asns_ip": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_entities_asns_rel": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_entities_ip": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_entities_location": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_geolocation": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_http_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_http_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_http_timeseries_groups": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_http_top_ases": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_http_top_ases_by_bot_class": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_ases_by_browser_family": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_ases_by_device_type": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_ases_by_http_protocol": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_ases_by_http_version": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_ases_by_ip_version": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_ases_by_os": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_http_top_ases_by_tls_version": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_locations": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_http_top_locations_by_bot_class": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_locations_by_browser_family": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_locations_by_device_type": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_locations_by_http_protocol": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_locations_by_http_version": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_locations_by_ip_version": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_locations_by_os": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_http_top_locations_by_tls_version": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_leaked_credential_checks_summary": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_leaked_credential_checks_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_netflows_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_netflows_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_netflows_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_netflows_top_ases": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_netflows_top_locations": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_origin": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_origins_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_origins_timeseries": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_origins_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_post_quantum_origin_summary": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_post_quantum_origin_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_post_quantum_tls_support": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_quality_iqi_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_quality_iqi_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_quality_speed_histogram": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_quality_speed_summary": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_quality_speed_top_ases": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_quality_speed_top_locations": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ranking_by_domain": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_ranking_internet_services_categories": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ranking_internet_services_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ranking_internet_services_top": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ranking_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_ranking_top": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_robots_txt_top_domain_categories": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_robots_txt_top_user_agents_directive": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_search_global": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_tcp_resets_timeouts_summary": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_tcp_resets_timeouts_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_tld": {"effect": "read", "unscoped": True},
    "cloudflare.radar.get_tlds_performance_summary": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_tlds_performance_timeseries_groups": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_traffic_anomalies_locations": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.radar.get_traffic_anomaly": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_annotations": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_annotations_outages": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_bots": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_ct_authorities": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_ct_logs": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_datasets": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_entities_asns": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_entities_locations": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_geolocations": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_origins": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_tlds": {"effect": "read", "unscoped": True},
    "cloudflare.radar.list_traffic_anomalies": {"effect": "read", "unscoped": True},
    "cloudflare.realtime.create_kit_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.create_kit_meeting": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.create_kit_participant": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.create_kit_poll": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.create_kit_preset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.create_kit_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.create_sfu_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.create_turn_key": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.delete_kit_participant": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.delete_kit_preset": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.delete_kit_webhook": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.delete_sfu_app": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.delete_turn_key": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.generate_kit_session_summary": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_active_livestream_session": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_active_recording": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_app": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_daily_analytics": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_livestream": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_livestream_analytics": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_livestream_daily_analytics": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_livestream_session": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_meeting": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_meeting_active_livestream": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_meeting_active_session": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_meeting_livestream": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_participant": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_peer_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_preset": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_recording": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_session": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_session_chat": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_session_livestreams": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_session_participant": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_session_summary": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_session_transcript": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_kit_webhook": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_sfu_app": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.get_turn_key": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.kick_all_kit_participants": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.kick_kit_participants": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_apps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_livestreams": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_meetings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_participants": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_presets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_recordings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_session_participants": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_sessions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_webhook_events": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_kit_webhooks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_sfu_apps": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.list_turn_keys": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.mute_all_kit_participants": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.mute_kit_participants": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.replace_kit_meeting": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.replace_kit_participant": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.replace_kit_preset": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.replace_kit_webhook": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.revoke_kit_participant_token": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.start_kit_meeting_livestream": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.start_kit_recording": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.start_kit_track_recording": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.stop_kit_meeting_livestream": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.update_kit_meeting": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.update_kit_participant": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.update_kit_preset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.update_kit_recording": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.update_kit_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.update_sfu_app": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.realtime.update_turn_key": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.check_domain_availability": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.check_domain_transfer": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.check_sandbox_domain_availability": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.create_registration": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.create_sandbox_registration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_extension": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_registration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_registration_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_sandbox_extension": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_sandbox_registration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_sandbox_registration_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_sandbox_update_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_transfer_in_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.get_update_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.list_extensions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.list_registrations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.list_sandbox_extensions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.list_sandbox_registrations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.search_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.search_sandbox_domains": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.transfer_in": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.update_registration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.registrar.update_sandbox_registration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.reporting.get_industry": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.reporting.get_policy": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.reporting.get_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.reporting.list_policies": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.reporting.list_reports": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.reporting.update_industry": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.create_account_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.create_account_ruleset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.create_zone_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.create_zone_ruleset": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.delete_account_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.delete_account_ruleset": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.delete_account_ruleset_version": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.delete_zone_rule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.delete_zone_ruleset": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.delete_zone_ruleset_version": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.get_account_entrypoint": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.get_account_entrypoint_version": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.get_account_ruleset": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.get_account_ruleset_version": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.get_zone_entrypoint": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.get_zone_entrypoint_version": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.get_zone_ruleset": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.get_zone_ruleset_version": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.list_account_entrypoint_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.list_account_rules_by_tag": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.list_account_ruleset_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.list_account_rulesets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.list_zone_entrypoint_versions": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.list_zone_rules_by_tag": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.list_zone_ruleset_versions": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.list_zone_rulesets": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.update_account_entrypoint": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.update_account_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.update_account_ruleset": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.rulesets.update_zone_entrypoint": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.update_zone_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.rulesets.update_zone_ruleset": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.create_acl": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.create_incoming": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.create_outgoing": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.create_peer": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.create_tsig": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.delete_acl": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.delete_incoming": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.delete_outgoing": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.delete_peer": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.delete_tsig": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.disable_outgoing": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.enable_outgoing": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.force_axfr": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.force_notify": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.get_acl": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.get_incoming": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.get_outgoing": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.get_outgoing_status": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.get_peer": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.get_tsig": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.list_acls": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.list_peers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.list_tsigs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.update_acl": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.update_incoming": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.update_outgoing": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.secondary_dns.update_peer": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secondary_dns.update_tsig": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.create_secrets": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.create_store": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.delete_secret": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.delete_secrets": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.delete_store": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.duplicate_secret": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.get_quota": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.get_secret": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.get_store": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.list_secrets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.list_stores": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.secrets_store.update_secret": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.archive_insight": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.archive_zone_insight": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.get_insight_context": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.get_insight_counts_by_class": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.get_insight_counts_by_severity": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.get_insight_counts_by_type": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.get_partner_insight_count": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.get_partner_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.get_state": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.get_zone_insight_counts_by_class": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.get_zone_insight_counts_by_severity": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.get_zone_insight_counts_by_type": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.get_zone_partner_insight_count": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.list_insight_audit_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.list_insights": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.list_issue_audit_logs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.list_partner_shadow_zones": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.list_scans": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.list_shadow_zone_hosts": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.list_zone_insight_audit_logs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.list_zone_insights": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.list_zone_issue_audit_logs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.list_zone_scans": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.list_zone_shadow_hosts": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.start_scan": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.start_zone_scan": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.security_center.update_insight_classification": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.update_partner_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.update_state": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.security_center.update_zone_insight_classification": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.shares.create_excluded_recipient": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.create_recipient": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.create_resource": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.create_share": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.delete_excluded_recipient": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.delete_recipient": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.delete_resource": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.delete_share": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.get_excluded_recipient": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.get_recipient": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.get_resource": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.get_share": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.list_excluded_recipients": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.list_organization_shares": {"effect": "read"},
    "cloudflare.shares.list_recipients": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.list_resources": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.list_shares": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.update_excluded_recipients": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.update_recipients": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.update_resource": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.shares.update_share": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.snippets.delete_snippet": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.snippets.delete_snippet_rules": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.snippets.get_snippet": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.snippets.list_snippet_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.snippets.list_snippets": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.snippets.update_snippet": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.snippets.update_snippet_rules": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.spectrum.create_app": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.spectrum.delete_app": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.spectrum.get_app": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.spectrum.get_current_aggregates": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.spectrum.get_events_by_time": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.spectrum.get_events_summary": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.spectrum.list_apps": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.spectrum.list_protocols": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.spectrum.list_reports": {"effect": "read"},
    "cloudflare.spectrum.update_app": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.analyze_certificate": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.create_account_csr": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.create_aop_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.create_client_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.create_custom_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.create_hostname_aop_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.create_keyless_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.create_mtls_certificate": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.create_origin_certificate": {"effect": "write"},
    "cloudflare.ssl.create_trust_store_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.create_zone_csr": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_account_csr": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.delete_aop_certificate": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_certificate_pack": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_custom_certificate": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_hostname_aop_certificate": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_hostname_setting": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_keyless_certificate": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_mtls_certificate": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.delete_origin_tls_compliance_modes": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_trust_store_certificate": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.delete_zone_csr": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_account_csr": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.get_aop_certificate": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_aop_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_certificate_pack": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_certificate_pack_quota": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_client_certificate": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_ct_alerting": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.ssl.get_custom_certificate": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_dcv_delegation": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_hostname_aop": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_hostname_aop_certificate": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_hostname_setting": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_keyless_certificate": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_mtls_certificate": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.get_origin_certificate": {"effect": "read"},
    "cloudflare.ssl.get_total_tls": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.ssl.get_trust_store_certificate": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_universal_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.get_zone_csr": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.ssl.list_account_csrs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.list_aop_certificates": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_certificate_packs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_client_certificates": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_custom_certificates": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_hostname_aop": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_hostname_aop_certificates": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_hostname_associations": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_hostname_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_keyless_certificates": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_mtls_certificate_associations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.list_mtls_certificates": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.ssl.list_origin_certificates": {
        "effect": "read",
        "scopes": {"filter_zone_id": "zone"},
    },
    "cloudflare.ssl.list_trust_store_certificates": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_verifications": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.list_zone_csrs": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.ssl.order_certificate_pack": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.reactivate_client_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.replace_hostname_associations": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.replace_origin_tls_compliance_modes": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.restart_certificate_pack_validation": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.revoke_client_certificate": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.revoke_origin_certificate": {"effect": "destructive"},
    "cloudflare.ssl.update_aop_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_ct_alerting": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_custom_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_custom_certificate_priority": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_hostname_aop": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_hostname_setting": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_keyless_certificate": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_total_tls": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_universal_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.ssl.update_verification_method": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.stream.clip_video": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.copy_audio_track": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.copy_video": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.create_direct_upload": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.create_download": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.create_live_input": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.create_live_output": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.create_typed_download": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_audio_track": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_caption": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_downloads": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_live_input": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_live_output": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_signing_key": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_typed_download": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_video": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_watermark": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.delete_webhook": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.disable_live_input": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.enable_live_input": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.generate_caption": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.get_caption": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.get_caption_vtt": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.get_live_input": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.get_storage_usage": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.get_video": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.get_watermark": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.get_webhook": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.list_audio_tracks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.list_captions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.list_downloads": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.list_live_inputs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.list_live_outputs": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.list_signing_keys": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.list_videos": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.list_watermarks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.rotate_live_input_keys": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.update_audio_track": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.update_live_input": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.update_live_output": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.update_video": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.update_webhook": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.stream.upload_caption": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tags.delete_account_tags": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tags.delete_zone_tags": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.tags.get_account_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tags.get_zone_tags": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.tags.list_tag_keys": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tags.list_tag_summaries": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tags.list_tag_values": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tags.list_tagged_resources": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tags.update_account_tags": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tags.update_zone_tags": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.tokens.delete": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tokens.get": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.tokens.list": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.tokens.list_permission_groups": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tokens.verify": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.transforms.delete_managed_headers": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.transforms.delete_url_normalization": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.transforms.get_managed_headers": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.transforms.get_url_normalization": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.transforms.update_managed_headers": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.transforms.update_url_normalization": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.tunnels.create": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.create_route": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.create_virtual_network": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.create_warp_connector": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.delete": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.delete_connections": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.delete_route": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.delete_virtual_network": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.delete_warp_connector": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.get": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.tunnels.get_configuration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.get_connector": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.get_route": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.get_route_for_ip": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.get_virtual_network": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.get_warp_connector": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.get_warp_connector_configuration": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.get_warp_connector_connector": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.list": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.tunnels.list_all": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.list_connections": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.list_routes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.list_virtual_networks": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.list_warp_connector_connections": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.list_warp_connectors": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.update": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.update_configuration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.update_route": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.update_virtual_network": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.update_warp_connector": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.update_warp_connector_configuration": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.tunnels.update_warp_connector_failover": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.turnstile.create_widget": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.turnstile.delete_widget": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.turnstile.get_widget": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.turnstile.list_widgets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.turnstile.rotate_widget_secret": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.turnstile.update_widget": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.url_scanner.create_scan": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.url_scanner.create_scans": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.url_scanner.get_har": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.url_scanner.get_result": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.url_scanner.search_scans": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.user.delete_token": {"effect": "destructive"},
    "cloudflare.user.get": {"effect": "read", "unscoped": True},
    "cloudflare.user.get_communication_preferences": {
        "effect": "read",
        "unscoped": True,
    },
    "cloudflare.user.get_invite": {"effect": "read"},
    "cloudflare.user.get_membership": {"effect": "read"},
    "cloudflare.user.get_token": {"effect": "read"},
    "cloudflare.user.list_invites": {"effect": "read"},
    "cloudflare.user.list_permission_groups": {"effect": "read", "unscoped": True},
    "cloudflare.user.list_tokens": {"effect": "read"},
    "cloudflare.user.update": {"effect": "write"},
    "cloudflare.user.update_communication_preferences": {"effect": "write"},
    "cloudflare.user.update_invite": {"effect": "write"},
    "cloudflare.vectorize.create_index": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.create_metadata_index": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.delete_by_ids": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.delete_index": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.delete_metadata_index": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.get_by_ids": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.get_index": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.get_index_info": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.insert": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.list_indexes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.list_metadata_indexes": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.list_vectors": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.query": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vectorize.upsert": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.verify_token": {"effect": "read", "unscoped": True},
    "cloudflare.vuln_scanner.create_credential": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.create_credential_set": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.create_discovery_repo": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.create_discovery_scan": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.create_scan": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.create_target_environment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.delete_credential": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.delete_credential_set": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.delete_scan": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.delete_target_environment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.get_credential": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.get_credential_set": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.get_discovery_repo": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.get_discovery_repo_scan_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.get_discovery_scan": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.get_discovery_scan_report": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.get_scan": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.get_target_environment": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.list_credential_sets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.list_credentials": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.list_discovery_repos": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.list_discovery_scans": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.list_scans": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.list_target_environments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.replace_credential": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.replace_credential_set": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.replace_target_environment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.update_credential": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.update_credential_set": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.vuln_scanner.update_target_environment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.waf.create_content_scan_expressions": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.create_leaked_credential_detection": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.delete_content_scan_expression": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.delete_leaked_credential_detection": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.disable_content_scanning": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.enable_content_scanning": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.get_content_scanning_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.get_leaked_credential_detection": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.get_leaked_credentials_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.list_content_scan_expressions": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.list_leaked_credential_detections": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.update_content_scan_expression": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.update_content_scanning_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.update_leaked_credential_detection": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waf.update_leaked_credentials_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.create_event": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.create_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.create_waiting_room": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.delete_event": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.delete_rule": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.delete_waiting_room": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.get_details": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.get_event": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.get_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.get_status": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.get_waiting_room": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.list_account_waiting_rooms": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.waiting_rooms.list_events": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.list_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.list_zone_waiting_rooms": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.preview_waiting_room": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.replace_event": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.replace_settings": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.replace_waiting_room": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.update_event": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.update_rule": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.update_rules": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.update_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.waiting_rooms.update_waiting_room": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.create_content_list_entry": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.create_hostname": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.delete_content_list_entry": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.delete_hostname": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.get_content_list": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.get_content_list_entry": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.get_hostname": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.web3.list_content_list_entries": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.list_hostnames": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.web3.update_content_list": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.update_content_list_entry": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web3.update_hostname": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.web_analytics.check_site_hostname": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.create_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.create_site": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.delete_rule": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.delete_site": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.get_site": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.list_rules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.list_site_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.list_sites": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.list_zone_tags": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.update_rule": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.update_rules": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.web_analytics.update_site": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.attach_domain": {
        "effect": "write",
        "scopes": {"account_id": "account", "zone_id": "zone"},
    },
    "cloudflare.workers.bulk_update_secrets": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.create_deployment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.create_preview": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.create_preview_deployment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.create_route": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.workers.create_subdomain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.create_worker": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.create_worker_version": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete_deployment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete_preview": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete_preview_deployment": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete_route": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.workers.delete_script_subdomain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete_secret": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete_subdomain": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete_worker": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.delete_worker_version": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.deploy": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.detach_domain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_account_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_content": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_deployment": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_domain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_environment_content": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_environment_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_latest_worker_version": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_preview": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_preview_deployment": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_route": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.workers.get_schedules": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_script_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_script_subdomain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_secret": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_subdomain": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_usage_model": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_version": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_worker": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.get_worker_version": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.workers.list_deployments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_domains": {
        "effect": "read",
        "scopes": {"account_id": "account", "zone_id": "zone"},
    },
    "cloudflare.workers.list_durable_object_namespaces": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_durable_objects": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_placement_regions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_preview_deployments": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_previews": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_routes": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.workers.list_secrets": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_worker_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.list_workers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.put_content": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.put_environment_content": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.put_secret": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.query_durable_object": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.replace_preview": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.replace_worker": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.search": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_account_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_environment_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_latest_preview_deployment": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_latest_worker_version": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_preview": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_route": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.workers.update_schedules": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_script_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_script_subdomain": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_usage_model": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.update_worker": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workers.upload_version": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.add_triggers": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.batch_create_instances": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.batch_delete_instances": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.batch_terminate_instances": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.create_concurrency_key": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.create_instance": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.delete": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.delete_concurrency_key": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.delete_instance": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.delete_triggers": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get": {"effect": "read", "scopes": {"account_id": "account"}},
    "cloudflare.workflows.get_concurrency_key": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get_instance": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get_settings": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get_step_output": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get_terminate_status": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get_triggers": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get_version": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get_version_dag": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.get_version_graph": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.list": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.list_concurrency_keys": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.list_instances": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.list_versions": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.put": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.replace_triggers": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.send_event": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.update_concurrency_key": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.update_instance_status": {
        "effect": "destructive",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.workflows.update_settings": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.zaraz.export_config": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.zaraz.get_config": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.zaraz.get_default_config": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zaraz.get_google_tag_gateway": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zaraz.get_history_configs": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zaraz.get_workflow": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.zaraz.list_history": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.zaraz.publish": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.zaraz.restore_history": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zaraz.update_config": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zaraz.update_google_tag_gateway": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zaraz.update_workflow": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.activation_check": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.count_account_smart_routing_zones": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.zones.count_user_smart_routing_zones": {"effect": "read"},
    "cloudflare.zones.create": {"effect": "write", "scopes": {"account_id": "account"}},
    "cloudflare.zones.create_environment": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.create_hold": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.zones.delete": {"effect": "destructive", "scopes": {"zone_id": "zone"}},
    "cloudflare.zones.delete_environment": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.delete_origin_cloud_region": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.delete_origin_cloud_regions": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.delete_security_txt": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.delete_setting": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.delete_trace_rules": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.edit": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.zones.edit_setting": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.zones.get": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.zones.get_account_transformations": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.zones.get_account_ut_billing": {
        "effect": "read",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.zones.get_ai_audit_robots": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_ai_audit_robots_bulk": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_ai_security_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_ai_security_topics": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_argo_latency": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_argo_latency_by_colo": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_hold": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.zones.get_hold_by_name": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_origin_cloud_region": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_security_txt": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_setting": {"effect": "read", "scopes": {"zone_id": "zone"}},
    "cloudflare.zones.get_smart_routing": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_smart_shield": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_trace_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.get_tracing_settings": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.invalidate_cache": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.invalidate_environment_cache": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.list": {"effect": "read"},
    "cloudflare.zones.list_cloud_connector_rules": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.list_entitlements": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.list_environments": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.list_origin_cloud_regions": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.list_supported_cloud_regions": {
        "effect": "read",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.purge_cache": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.purge_environment_cache": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.remove_hold": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.replace_cloud_connector_rules": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.replace_environments": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.replace_trace_rules": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.reset_tracing_settings": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.rollback_environment": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_account_ut_billing": {
        "effect": "write",
        "scopes": {"account_id": "account"},
    },
    "cloudflare.zones.update_ai_security_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_ai_security_topics": {
        "effect": "destructive",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_environments": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_hold": {"effect": "write", "scopes": {"zone_id": "zone"}},
    "cloudflare.zones.update_origin_cloud_region": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_origin_cloud_regions": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_security_txt": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_smart_routing": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_smart_shield": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
    "cloudflare.zones.update_tracing_settings": {
        "effect": "write",
        "scopes": {"zone_id": "zone"},
    },
}
