"""Auth0 Management API v2 connector adapter — pure business logic, no gRPC/proto.

Auth0 Management API v2. Auth: OAuth 2.0 Client Credentials grant against the
tenant's ``/oauth/token`` endpoint with ``audience`` pinned to the Management
API. Tokens typically expire in 24 hours and are cached in-memory per
``(client_id, tenant_domain)`` tuple. On 401 we evict the cache entry, fetch
a fresh token once, and retry; further 401s surface to the caller.

Tenant routing: credentials carry ``tenant_domain`` (e.g. ``acme.us.auth0.com``).
That value is used to build both the token URL (``https://<tenant>/oauth/token``)
and the API URL (``https://<tenant>/api/v2``), and the Management API audience
(``https://<tenant>/api/v2/``).

Docs: https://auth0.com/docs/api/management/v2
"""

import ipaddress
import re
import threading
import time
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_PATH = "/api/v2"
TOKEN_PATH = "/oauth/token"
# Refresh ahead of the advertised expiry to avoid races at the edge.
TOKEN_REFRESH_SKEW_SECONDS = 60


class Auth0Adapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url="", session=session
        )
        self._token_cache: dict[tuple[str, str], tuple[str, float]] = {}
        self._token_lock = threading.Lock()

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "auth0.list_clients", credentials, params={"per_page": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "auth0.list_users": self._list_users,
            "auth0.get_user": self._get_user,
            "auth0.create_user": self._create_user,
            "auth0.update_user": self._update_user,
            "auth0.delete_user": self._delete_user,
            "auth0.list_connections": self._list_connections,
            "auth0.list_clients": self._list_clients,
            "auth0.list_roles": self._list_roles,
            "auth0.assign_roles_to_user": self._assign_roles_to_user,
            "auth0.remove_user_roles": self._remove_user_roles,
            "auth0.list_logs": self._list_logs,
            "auth0.get_user_logs": self._get_user_logs,
            "auth0.list_user_roles": self._list_user_roles,
            "auth0.list_user_permissions": self._list_user_permissions,
            "auth0.list_role_users": self._list_role_users,
            "auth0.list_role_permissions": self._list_role_permissions,
            "auth0.list_organizations": self._list_organizations,
            "auth0.list_user_organizations": self._list_user_organizations,
            "auth0.list_actions": self._list_actions,
            "auth0.list_resource_servers": self._list_resource_servers,
            "auth0.get_users_by_email": self._get_users_by_email,
            "auth0.assign_user_permissions": self._assign_user_permissions,
            "auth0.remove_user_permissions": self._remove_user_permissions,
            "auth0.list_user_enrollments": self._list_user_enrollments,
            "auth0.list_user_authentication_methods": (
                self._list_user_authentication_methods
            ),
            "auth0.get_user_authentication_method": (
                self._get_user_authentication_method
            ),
            "auth0.delete_user_authentication_method": (
                self._delete_user_authentication_method
            ),
            "auth0.delete_user_authentication_methods": (
                self._delete_user_authentication_methods
            ),
            "auth0.delete_user_authenticators": self._delete_user_authenticators,
            "auth0.delete_user_multifactor_provider": (
                self._delete_user_multifactor_provider
            ),
            "auth0.invalidate_user_remember_browser": (
                self._invalidate_user_remember_browser
            ),
            "auth0.list_user_sessions": self._list_user_sessions,
            "auth0.delete_user_sessions": self._delete_user_sessions,
            "auth0.list_user_refresh_tokens": self._list_user_refresh_tokens,
            "auth0.delete_user_refresh_tokens": self._delete_user_refresh_tokens,
            "auth0.revoke_user_access": self._revoke_user_access,
            "auth0.clear_user_risk_assessments": self._clear_user_risk_assessments,
            "auth0.get_user_blocks": self._get_user_blocks,
            "auth0.unblock_user": self._unblock_user,
            "auth0.get_user_blocks_by_identifier": (
                self._get_user_blocks_by_identifier
            ),
            "auth0.unblock_user_by_identifier": self._unblock_user_by_identifier,
            "auth0.check_ip_blocked": self._check_ip_blocked,
            "auth0.unblock_ip": self._unblock_ip,
            "auth0.get_role": self._get_role,
            "auth0.create_role": self._create_role,
            "auth0.update_role": self._update_role,
            "auth0.delete_role": self._delete_role,
            "auth0.add_role_permissions": self._add_role_permissions,
            "auth0.remove_role_permissions": self._remove_role_permissions,
            "auth0.assign_role_users": self._assign_role_users,
            "auth0.get_organization": self._get_organization,
            "auth0.get_organization_by_name": self._get_organization_by_name,
            "auth0.create_organization": self._create_organization,
            "auth0.update_organization": self._update_organization,
            "auth0.delete_organization": self._delete_organization,
            "auth0.list_organization_members": self._list_organization_members,
            "auth0.add_organization_members": self._add_organization_members,
            "auth0.remove_organization_members": self._remove_organization_members,
            "auth0.list_organization_member_roles": (
                self._list_organization_member_roles
            ),
            "auth0.assign_organization_member_roles": (
                self._assign_organization_member_roles
            ),
            "auth0.remove_organization_member_roles": (
                self._remove_organization_member_roles
            ),
            "auth0.list_organization_invitations": (
                self._list_organization_invitations
            ),
            "auth0.get_organization_invitation": self._get_organization_invitation,
            "auth0.create_organization_invitation": (
                self._create_organization_invitation
            ),
            "auth0.delete_organization_invitation": (
                self._delete_organization_invitation
            ),
            "auth0.list_organization_connections": (
                self._list_organization_connections
            ),
            "auth0.get_organization_connection": self._get_organization_connection,
            "auth0.add_organization_connection": self._add_organization_connection,
            "auth0.update_organization_connection": (
                self._update_organization_connection
            ),
            "auth0.remove_organization_connection": (
                self._remove_organization_connection
            ),
            "auth0.get_client": self._get_client,
            "auth0.create_client": self._create_client,
            "auth0.update_client": self._update_client,
            "auth0.delete_client": self._delete_client,
            "auth0.rotate_client_secret": self._rotate_client_secret,
            "auth0.list_client_credentials": self._list_client_credentials,
            "auth0.get_client_credential": self._get_client_credential,
            "auth0.create_client_credential": self._create_client_credential,
            "auth0.update_client_credential": self._update_client_credential,
            "auth0.delete_client_credential": self._delete_client_credential,
            "auth0.list_client_grants": self._list_client_grants,
            "auth0.get_client_grant": self._get_client_grant,
            "auth0.create_client_grant": self._create_client_grant,
            "auth0.update_client_grant": self._update_client_grant,
            "auth0.delete_client_grant": self._delete_client_grant,
            "auth0.list_client_grant_organizations": self._list_client_grant_organizations,
            "auth0.get_resource_server": self._get_resource_server,
            "auth0.create_resource_server": self._create_resource_server,
            "auth0.update_resource_server": self._update_resource_server,
            "auth0.delete_resource_server": self._delete_resource_server,
            "auth0.get_log": self._get_log,
            "auth0.get_active_users_count": self._get_active_users_count,
            "auth0.get_daily_stats": self._get_daily_stats,
            "auth0.list_grants": self._list_grants,
            "auth0.delete_grant": self._delete_grant,
            "auth0.delete_user_grants": self._delete_user_grants,
            "auth0.list_device_credentials": self._list_device_credentials,
            "auth0.delete_device_credential": self._delete_device_credential,
            "auth0.get_session": self._get_session,
            "auth0.delete_session": self._delete_session,
            "auth0.revoke_session": self._revoke_session,
            "auth0.list_refresh_tokens": self._list_refresh_tokens,
            "auth0.get_refresh_token": self._get_refresh_token,
            "auth0.delete_refresh_token": self._delete_refresh_token,
            "auth0.revoke_refresh_tokens": self._revoke_refresh_tokens,
            "auth0.get_job": self._get_job,
            "auth0.list_job_errors": self._list_job_errors,
            "auth0.create_users_export": self._create_users_export,
            "auth0.send_verification_email": self._send_verification_email,
            "auth0.get_action": self._get_action,
            "auth0.create_action": self._create_action,
            "auth0.update_action": self._update_action,
            "auth0.delete_action": self._delete_action,
            "auth0.deploy_action": self._deploy_action,
            "auth0.test_action": self._test_action,
            "auth0.list_action_versions": self._list_action_versions,
            "auth0.get_action_version": self._get_action_version,
            "auth0.deploy_action_version": self._deploy_action_version,
            "auth0.get_action_execution": self._get_action_execution,
            "auth0.list_action_triggers": self._list_action_triggers,
            "auth0.list_trigger_bindings": self._list_trigger_bindings,
            "auth0.update_trigger_bindings": self._update_trigger_bindings,
            "auth0.get_attack_protection_setting": self._get_attack_protection_setting,
            "auth0.update_brute_force_protection": self._update_brute_force_protection,
            "auth0.update_suspicious_ip_throttling": self._update_suspicious_ip_throttling,
            "auth0.update_breached_password_detection": self._update_breached_password_detection,
            "auth0.update_bot_detection": self._update_bot_detection,
            "auth0.list_groups": self._list_groups,
            "auth0.get_group": self._get_group,
            "auth0.delete_group": self._delete_group,
            "auth0.list_group_members": self._list_group_members,
            "auth0.list_group_roles": self._list_group_roles,
            "auth0.assign_group_roles": self._assign_group_roles,
            "auth0.remove_group_roles": self._remove_group_roles,
            "auth0.list_role_groups": self._list_role_groups,
            "auth0.assign_role_groups": self._assign_role_groups,
            "auth0.remove_role_groups": self._remove_role_groups,
            "auth0.list_user_groups": self._list_user_groups,
            "auth0.list_user_effective_roles": self._list_user_effective_roles,
            "auth0.list_user_role_source_groups": self._list_user_role_source_groups,
            "auth0.list_user_effective_permissions": (
                self._list_user_effective_permissions
            ),
            "auth0.list_user_permission_source_roles": (
                self._list_user_permission_source_roles
            ),
            "auth0.list_user_connected_accounts": self._list_user_connected_accounts,
            "auth0.list_user_consent_signing_keys": (
                self._list_user_consent_signing_keys
            ),
            "auth0.get_user_consent_signing_key": self._get_user_consent_signing_key,
            "auth0.delete_user_consent_signing_key": (
                self._delete_user_consent_signing_key
            ),
            "auth0.create_user_authentication_method": (
                self._create_user_authentication_method
            ),
            "auth0.update_user_authentication_method": (
                self._update_user_authentication_method
            ),
            "auth0.replace_user_authentication_methods": (
                self._replace_user_authentication_methods
            ),
            "auth0.update_session": self._update_session,
            "auth0.update_refresh_token": self._update_refresh_token,
            "auth0.search_clients": self._search_clients,
            "auth0.search_client_grants": self._search_client_grants,
            "auth0.search_resource_servers": self._search_resource_servers,
            "auth0.search_organizations": self._search_organizations,
            "auth0.list_organization_client_grants": (
                self._list_organization_client_grants
            ),
            "auth0.add_organization_client_grant": self._add_organization_client_grant,
            "auth0.remove_organization_client_grant": (
                self._remove_organization_client_grant
            ),
            "auth0.list_organization_clients": self._list_organization_clients,
            "auth0.get_organization_client": self._get_organization_client,
            "auth0.add_organization_clients": self._add_organization_clients,
            "auth0.update_organization_client": self._update_organization_client,
            "auth0.remove_organization_clients": self._remove_organization_clients,
            "auth0.list_organization_connection_configs": (
                self._list_organization_connection_configs
            ),
            "auth0.get_organization_connection_config": (
                self._get_organization_connection_config
            ),
            "auth0.add_organization_connection_config": (
                self._add_organization_connection_config
            ),
            "auth0.update_organization_connection_config": (
                self._update_organization_connection_config
            ),
            "auth0.delete_organization_connection_config": (
                self._delete_organization_connection_config
            ),
            "auth0.list_organization_discovery_domains": (
                self._list_organization_discovery_domains
            ),
            "auth0.get_organization_discovery_domain": (
                self._get_organization_discovery_domain
            ),
            "auth0.get_organization_discovery_domain_by_name": (
                self._get_organization_discovery_domain_by_name
            ),
            "auth0.create_organization_discovery_domain": (
                self._create_organization_discovery_domain
            ),
            "auth0.update_organization_discovery_domain": (
                self._update_organization_discovery_domain
            ),
            "auth0.delete_organization_discovery_domain": (
                self._delete_organization_discovery_domain
            ),
            "auth0.list_organization_member_effective_roles": (
                self._list_organization_member_effective_roles
            ),
            "auth0.list_organization_member_role_source_groups": (
                self._list_organization_member_role_source_groups
            ),
            "auth0.list_organization_role_members": (
                self._list_organization_role_members
            ),
            "auth0.list_organization_groups": self._list_organization_groups,
            "auth0.list_organization_group_roles": (
                self._list_organization_group_roles
            ),
            "auth0.assign_organization_group_roles": (
                self._assign_organization_group_roles
            ),
            "auth0.remove_organization_group_roles": (
                self._remove_organization_group_roles
            ),
            "auth0.list_organization_role_groups": (
                self._list_organization_role_groups
            ),
            "auth0.delete_connection": self._delete_connection,
            "auth0.get_connection_status": self._get_connection_status,
            "auth0.list_connection_clients": self._list_connection_clients,
            "auth0.update_connection_clients": self._update_connection_clients,
            "auth0.delete_connection_user_by_email": (
                self._delete_connection_user_by_email
            ),
            "auth0.list_connection_keys": self._list_connection_keys,
            "auth0.create_connection_keys": self._create_connection_keys,
            "auth0.rotate_connection_keys": self._rotate_connection_keys,
            "auth0.list_scim_configurations": self._list_scim_configurations,
            "auth0.get_scim_configuration": self._get_scim_configuration,
            "auth0.create_scim_configuration": self._create_scim_configuration,
            "auth0.update_scim_configuration": self._update_scim_configuration,
            "auth0.delete_scim_configuration": self._delete_scim_configuration,
            "auth0.get_scim_default_mapping": self._get_scim_default_mapping,
            "auth0.list_scim_tokens": self._list_scim_tokens,
            "auth0.delete_scim_token": self._delete_scim_token,
            "auth0.list_directory_provisionings": self._list_directory_provisionings,
            "auth0.get_directory_provisioning": self._get_directory_provisioning,
            "auth0.create_directory_provisioning": self._create_directory_provisioning,
            "auth0.update_directory_provisioning": self._update_directory_provisioning,
            "auth0.delete_directory_provisioning": self._delete_directory_provisioning,
            "auth0.get_directory_provisioning_default_mapping": (
                self._get_directory_provisioning_default_mapping
            ),
            "auth0.list_synchronized_groups": self._list_synchronized_groups,
            "auth0.add_synchronized_groups": self._add_synchronized_groups,
            "auth0.replace_synchronized_groups": self._replace_synchronized_groups,
            "auth0.remove_synchronized_groups": self._remove_synchronized_groups,
            "auth0.start_directory_synchronization": (
                self._start_directory_synchronization
            ),
            "auth0.list_signing_keys": self._list_signing_keys,
            "auth0.get_signing_key": self._get_signing_key,
            "auth0.rotate_signing_key": self._rotate_signing_key,
            "auth0.revoke_signing_key": self._revoke_signing_key,
            "auth0.get_custom_signing_keys": self._get_custom_signing_keys,
            "auth0.set_custom_signing_keys": self._set_custom_signing_keys,
            "auth0.delete_custom_signing_keys": self._delete_custom_signing_keys,
            "auth0.list_encryption_keys": self._list_encryption_keys,
            "auth0.get_encryption_key": self._get_encryption_key,
            "auth0.create_encryption_key": self._create_encryption_key,
            "auth0.import_encryption_key": self._import_encryption_key,
            "auth0.delete_encryption_key": self._delete_encryption_key,
            "auth0.create_encryption_wrapping_key": (
                self._create_encryption_wrapping_key
            ),
            "auth0.rekey_encryption_keys": self._rekey_encryption_keys,
            "auth0.list_network_acl_keys": self._list_network_acl_keys,
            "auth0.get_network_acl_key": self._get_network_acl_key,
            "auth0.create_network_acl_key": self._create_network_acl_key,
            "auth0.delete_network_acl_key": self._delete_network_acl_key,
            "auth0.list_network_acls": self._list_network_acls,
            "auth0.get_network_acl": self._get_network_acl,
            "auth0.create_network_acl": self._create_network_acl,
            "auth0.replace_network_acl": self._replace_network_acl,
            "auth0.update_network_acl": self._update_network_acl,
            "auth0.delete_network_acl": self._delete_network_acl,
            "auth0.list_log_streams": self._list_log_streams,
            "auth0.get_log_stream": self._get_log_stream,
            "auth0.create_log_stream": self._create_log_stream,
            "auth0.update_log_stream": self._update_log_stream,
            "auth0.delete_log_stream": self._delete_log_stream,
            "auth0.list_custom_domains": self._list_custom_domains,
            "auth0.get_custom_domain": self._get_custom_domain,
            "auth0.get_default_custom_domain": self._get_default_custom_domain,
            "auth0.create_custom_domain": self._create_custom_domain,
            "auth0.update_custom_domain": self._update_custom_domain,
            "auth0.set_default_custom_domain": self._set_default_custom_domain,
            "auth0.delete_custom_domain": self._delete_custom_domain,
            "auth0.test_custom_domain": self._test_custom_domain,
            "auth0.verify_custom_domain": self._verify_custom_domain,
            "auth0.get_email_provider": self._get_email_provider,
            "auth0.configure_email_provider": self._configure_email_provider,
            "auth0.update_email_provider": self._update_email_provider,
            "auth0.delete_email_provider": self._delete_email_provider,
            "auth0.get_email_template": self._get_email_template,
            "auth0.create_email_template": self._create_email_template,
            "auth0.update_email_template": self._update_email_template,
            "auth0.replace_email_template": self._replace_email_template,
            "auth0.get_tenant_settings": self._get_tenant_settings,
            "auth0.update_tenant_settings": self._update_tenant_settings,
            "auth0.get_prompt_settings": self._get_prompt_settings,
            "auth0.update_prompt_settings": self._update_prompt_settings,
            "auth0.get_prompt_custom_text": self._get_prompt_custom_text,
            "auth0.set_prompt_custom_text": self._set_prompt_custom_text,
            "auth0.get_prompt_partials": self._get_prompt_partials,
            "auth0.set_prompt_partials": self._set_prompt_partials,
            "auth0.list_prompt_renderings": self._list_prompt_renderings,
            "auth0.update_prompt_renderings": self._update_prompt_renderings,
            "auth0.get_prompt_screen_rendering": self._get_prompt_screen_rendering,
            "auth0.update_prompt_screen_rendering": (
                self._update_prompt_screen_rendering
            ),
            "auth0.get_risk_assessment_settings": self._get_risk_assessment_settings,
            "auth0.update_risk_assessment_settings": (
                self._update_risk_assessment_settings
            ),
            "auth0.get_new_device_assessment": self._get_new_device_assessment,
            "auth0.update_new_device_assessment": self._update_new_device_assessment,
            "auth0.get_captcha_settings": self._get_captcha_settings,
            "auth0.update_captcha_settings": self._update_captcha_settings,
            "auth0.get_phone_provider_protection": self._get_phone_provider_protection,
            "auth0.update_phone_provider_protection": (
                self._update_phone_provider_protection
            ),
            "auth0.get_guardian_enrollment": self._get_guardian_enrollment,
            "auth0.delete_guardian_enrollment": self._delete_guardian_enrollment,
            "auth0.create_guardian_enrollment_ticket": (
                self._create_guardian_enrollment_ticket
            ),
            "auth0.list_guardian_factors": self._list_guardian_factors,
            "auth0.set_guardian_factor": self._set_guardian_factor,
            "auth0.get_mfa_policies": self._get_mfa_policies,
            "auth0.set_mfa_policies": self._set_mfa_policies,
            "auth0.get_guardian_settings": self._get_guardian_settings,
            "auth0.set_guardian_settings": self._set_guardian_settings,
            "auth0.get_duo_settings": self._get_duo_settings,
            "auth0.set_duo_settings": self._set_duo_settings,
            "auth0.update_duo_settings": self._update_duo_settings,
            "auth0.get_email_factor_settings": self._get_email_factor_settings,
            "auth0.set_email_factor_settings": self._set_email_factor_settings,
            "auth0.get_phone_factor_settings": self._get_phone_factor_settings,
            "auth0.set_phone_factor_settings": self._set_phone_factor_settings,
            "auth0.get_phone_message_types": self._get_phone_message_types,
            "auth0.set_phone_message_types": self._set_phone_message_types,
            "auth0.get_phone_selected_provider": self._get_phone_selected_provider,
            "auth0.set_phone_selected_provider": self._set_phone_selected_provider,
            "auth0.get_phone_templates": self._get_phone_templates,
            "auth0.set_phone_templates": self._set_phone_templates,
            "auth0.get_phone_twilio_provider": self._get_phone_twilio_provider,
            "auth0.set_phone_twilio_provider": self._set_phone_twilio_provider,
            "auth0.get_push_selected_provider": self._get_push_selected_provider,
            "auth0.set_push_selected_provider": self._set_push_selected_provider,
            "auth0.get_push_apns_provider": self._get_push_apns_provider,
            "auth0.set_push_apns_provider": self._set_push_apns_provider,
            "auth0.update_push_apns_provider": self._update_push_apns_provider,
            "auth0.get_push_sns_provider": self._get_push_sns_provider,
            "auth0.set_push_sns_provider": self._set_push_sns_provider,
            "auth0.update_push_sns_provider": self._update_push_sns_provider,
            "auth0.set_push_fcm_provider": self._set_push_fcm_provider,
            "auth0.update_push_fcm_provider": self._update_push_fcm_provider,
            "auth0.set_push_fcmv1_provider": self._set_push_fcmv1_provider,
            "auth0.update_push_fcmv1_provider": self._update_push_fcmv1_provider,
            "auth0.list_action_modules": self._list_action_modules,
            "auth0.get_action_module": self._get_action_module,
            "auth0.create_action_module": self._create_action_module,
            "auth0.update_action_module": self._update_action_module,
            "auth0.delete_action_module": self._delete_action_module,
            "auth0.list_action_module_actions": self._list_action_module_actions,
            "auth0.list_action_module_versions": self._list_action_module_versions,
            "auth0.get_action_module_version": self._get_action_module_version,
            "auth0.publish_action_module": self._publish_action_module,
            "auth0.rollback_action_module": self._rollback_action_module,
            "auth0.list_event_streams": self._list_event_streams,
            "auth0.get_event_stream": self._get_event_stream,
            "auth0.create_event_stream": self._create_event_stream,
            "auth0.update_event_stream": self._update_event_stream,
            "auth0.delete_event_stream": self._delete_event_stream,
            "auth0.list_event_deliveries": self._list_event_deliveries,
            "auth0.get_event_delivery": self._get_event_delivery,
            "auth0.redeliver_events": self._redeliver_events,
            "auth0.redeliver_event": self._redeliver_event,
            "auth0.test_event_stream": self._test_event_stream,
            "auth0.get_branding_settings": self._get_branding_settings,
            "auth0.update_branding_settings": self._update_branding_settings,
            "auth0.get_universal_login_template": self._get_universal_login_template,
            "auth0.set_universal_login_template": self._set_universal_login_template,
            "auth0.delete_universal_login_template": (
                self._delete_universal_login_template
            ),
            "auth0.get_default_branding_theme": self._get_default_branding_theme,
            "auth0.get_branding_theme": self._get_branding_theme,
            "auth0.create_branding_theme": self._create_branding_theme,
            "auth0.update_branding_theme": self._update_branding_theme,
            "auth0.delete_branding_theme": self._delete_branding_theme,
            "auth0.list_branding_phone_providers": self._list_branding_phone_providers,
            "auth0.get_branding_phone_provider": self._get_branding_phone_provider,
            "auth0.create_branding_phone_provider": (
                self._create_branding_phone_provider
            ),
            "auth0.update_branding_phone_provider": (
                self._update_branding_phone_provider
            ),
            "auth0.delete_branding_phone_provider": (
                self._delete_branding_phone_provider
            ),
            "auth0.test_branding_phone_provider": self._test_branding_phone_provider,
            "auth0.list_branding_phone_templates": self._list_branding_phone_templates,
            "auth0.get_branding_phone_template": self._get_branding_phone_template,
            "auth0.create_branding_phone_template": (
                self._create_branding_phone_template
            ),
            "auth0.update_branding_phone_template": (
                self._update_branding_phone_template
            ),
            "auth0.reset_branding_phone_template": self._reset_branding_phone_template,
            "auth0.delete_branding_phone_template": (
                self._delete_branding_phone_template
            ),
            "auth0.test_branding_phone_template": self._test_branding_phone_template,
            "auth0.list_flows": self._list_flows,
            "auth0.get_flow": self._get_flow,
            "auth0.create_flow": self._create_flow,
            "auth0.update_flow": self._update_flow,
            "auth0.delete_flow": self._delete_flow,
            "auth0.list_flow_executions": self._list_flow_executions,
            "auth0.get_flow_execution": self._get_flow_execution,
            "auth0.delete_flow_execution": self._delete_flow_execution,
            "auth0.list_flow_vault_connections": self._list_flow_vault_connections,
            "auth0.get_flow_vault_connection": self._get_flow_vault_connection,
            "auth0.create_flow_vault_connection": self._create_flow_vault_connection,
            "auth0.update_flow_vault_connection": self._update_flow_vault_connection,
            "auth0.delete_flow_vault_connection": self._delete_flow_vault_connection,
            "auth0.list_forms": self._list_forms,
            "auth0.get_form": self._get_form,
            "auth0.create_form": self._create_form,
            "auth0.update_form": self._update_form,
            "auth0.delete_form": self._delete_form,
            "auth0.list_client_profiles": self._list_client_profiles,
            "auth0.get_client_profile": self._get_client_profile,
            "auth0.create_client_profile": self._create_client_profile,
            "auth0.update_client_profile": self._update_client_profile,
            "auth0.delete_client_profile": self._delete_client_profile,
            "auth0.preview_cimd_client": self._preview_cimd_client,
            "auth0.register_cimd_client": self._register_cimd_client,
            "auth0.list_connection_profiles": self._list_connection_profiles,
            "auth0.get_connection_profile": self._get_connection_profile,
            "auth0.create_connection_profile": self._create_connection_profile,
            "auth0.update_connection_profile": self._update_connection_profile,
            "auth0.delete_connection_profile": self._delete_connection_profile,
            "auth0.list_connection_profile_templates": (
                self._list_connection_profile_templates
            ),
            "auth0.get_connection_profile_template": (
                self._get_connection_profile_template
            ),
            "auth0.list_user_attribute_profiles": self._list_user_attribute_profiles,
            "auth0.get_user_attribute_profile": self._get_user_attribute_profile,
            "auth0.create_user_attribute_profile": self._create_user_attribute_profile,
            "auth0.update_user_attribute_profile": self._update_user_attribute_profile,
            "auth0.delete_user_attribute_profile": self._delete_user_attribute_profile,
            "auth0.list_user_attribute_profile_templates": (
                self._list_user_attribute_profile_templates
            ),
            "auth0.get_user_attribute_profile_template": (
                self._get_user_attribute_profile_template
            ),
            "auth0.list_token_exchange_profiles": self._list_token_exchange_profiles,
            "auth0.get_token_exchange_profile": self._get_token_exchange_profile,
            "auth0.create_token_exchange_profile": self._create_token_exchange_profile,
            "auth0.update_token_exchange_profile": self._update_token_exchange_profile,
            "auth0.delete_token_exchange_profile": self._delete_token_exchange_profile,
            "auth0.list_self_service_profiles": self._list_self_service_profiles,
            "auth0.get_self_service_profile": self._get_self_service_profile,
            "auth0.create_self_service_profile": self._create_self_service_profile,
            "auth0.update_self_service_profile": self._update_self_service_profile,
            "auth0.delete_self_service_profile": self._delete_self_service_profile,
            "auth0.get_self_service_custom_text": self._get_self_service_custom_text,
            "auth0.set_self_service_custom_text": self._set_self_service_custom_text,
            "auth0.revoke_sso_ticket": self._revoke_sso_ticket,
            "auth0.list_experiments": self._list_experiments,
            "auth0.get_experiment": self._get_experiment,
            "auth0.create_experiment": self._create_experiment,
            "auth0.update_experiment": self._update_experiment,
            "auth0.delete_experiment": self._delete_experiment,
            "auth0.advance_experiment_ramp": self._advance_experiment_ramp,
            "auth0.validate_experiment": self._validate_experiment,
            "auth0.list_feature_flags": self._list_feature_flags,
            "auth0.get_feature_flag": self._get_feature_flag,
            "auth0.create_feature_flag": self._create_feature_flag,
            "auth0.update_feature_flag": self._update_feature_flag,
            "auth0.delete_feature_flag": self._delete_feature_flag,
            "auth0.list_feature_flag_variations": self._list_feature_flag_variations,
            "auth0.get_feature_flag_variation": self._get_feature_flag_variation,
            "auth0.create_feature_flag_variation": self._create_feature_flag_variation,
            "auth0.update_feature_flag_variation": self._update_feature_flag_variation,
            "auth0.delete_feature_flag_variation": self._delete_feature_flag_variation,
            "auth0.list_experiment_segments": self._list_experiment_segments,
            "auth0.get_experiment_segment": self._get_experiment_segment,
            "auth0.create_experiment_segment": self._create_experiment_segment,
            "auth0.update_experiment_segment": self._update_experiment_segment,
            "auth0.delete_experiment_segment": self._delete_experiment_segment,
            "auth0.list_agents": self._list_agents,
            "auth0.get_agent": self._get_agent,
            "auth0.create_agent": self._create_agent,
            "auth0.update_agent": self._update_agent,
            "auth0.delete_agent": self._delete_agent,
            "auth0.list_portals": self._list_portals,
            "auth0.get_portal": self._get_portal,
            "auth0.create_portal": self._create_portal,
            "auth0.update_portal": self._update_portal,
            "auth0.delete_portal": self._delete_portal,
            "auth0.list_rate_limit_policies": self._list_rate_limit_policies,
            "auth0.get_rate_limit_policy": self._get_rate_limit_policy,
            "auth0.create_rate_limit_policy": self._create_rate_limit_policy,
            "auth0.update_rate_limit_policy": self._update_rate_limit_policy,
            "auth0.delete_rate_limit_policy": self._delete_rate_limit_policy,
            "auth0.get_supplemental_signals": self._get_supplemental_signals,
            "auth0.update_supplemental_signals": self._update_supplemental_signals,
            "auth0.list_vc_templates": self._list_vc_templates,
            "auth0.get_vc_template": self._get_vc_template,
            "auth0.create_vc_template": self._create_vc_template,
            "auth0.update_vc_template": self._update_vc_template,
            "auth0.delete_vc_template": self._delete_vc_template,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Auth & request plumbing ---------------------------------------------

    @staticmethod
    def _resolve_tenant(credentials: dict) -> str:
        tenant = credentials.get("tenant_domain")
        if not tenant or not isinstance(tenant, str):
            raise ExecutionError(BAD_REQUEST, "missing tenant_domain in credentials")
        tenant = tenant.strip().rstrip("/")
        if tenant.startswith("http://") or tenant.startswith("https://"):
            raise ExecutionError(
                BAD_REQUEST,
                "tenant_domain must be a bare hostname (e.g. 'acme.us.auth0.com'), not a URL",
            )
        return tenant

    def _get_token(self, credentials: dict) -> tuple[str, str]:
        client_id = credentials.get("client_id")
        client_secret = credentials.get("client_secret")
        if not client_id or not client_secret:
            raise ExecutionError(
                BAD_REQUEST, "missing client_id or client_secret in credentials"
            )
        tenant = self._resolve_tenant(credentials)
        host = f"https://{tenant}"
        cache_key = (client_id, tenant)

        with self._token_lock:
            cached = self._token_cache.get(cache_key)
            if cached and cached[1] > time.time() + TOKEN_REFRESH_SKEW_SECONDS:
                return cached[0], host

        token, expires_at = self._fetch_token(host, client_id, client_secret)
        with self._token_lock:
            self._token_cache[cache_key] = (token, expires_at)
        return token, host

    def _fetch_token(
        self, host: str, client_id: str, client_secret: str
    ) -> tuple[str, float]:
        http = self._http_factory()
        payload = http.post_json(
            f"{host}{TOKEN_PATH}",
            json={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
                "audience": f"{host}{API_PATH}/",
            },
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        access_token = (
            payload.get("access_token") if isinstance(payload, dict) else None
        )
        if not access_token:
            raise ExecutionError(
                INVALID_TOKEN, "auth0 token endpoint returned no access_token"
            )
        expires_in = int(payload.get("expires_in", 86400))
        return access_token, time.time() + expires_in

    def _evict_token(self, credentials: dict) -> None:
        client_id = credentials.get("client_id")
        try:
            tenant = self._resolve_tenant(credentials)
        except ExecutionError:
            return
        if client_id:
            with self._token_lock:
                self._token_cache.pop((client_id, tenant), None)

    def _call(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        params: Optional[dict] = None,
        json: Any = None,
    ) -> Any:
        token, host = self._get_token(credentials)
        http = self._http_factory()
        url = f"{host}{API_PATH}{path}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        if json is not None:
            headers["Content-Type"] = "application/json"

        try:
            resp = http.request(method, url, params=params, json=json, headers=headers)
        except ExecutionError as exc:
            if exc.code != INVALID_TOKEN:
                raise
            self._evict_token(credentials)
            token, host = self._get_token(credentials)
            headers["Authorization"] = f"Bearer {token}"
            resp = http.request(
                method,
                f"{host}{API_PATH}{path}",
                params=params,
                json=json,
                headers=headers,
            )
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # -- Capabilities ---------------------------------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("q"):
            query["q"] = str(params["q"])
            query["search_engine"] = str(params.get("search_engine", "v3"))
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 100))
        if params.get("include_totals") is not None:
            query["include_totals"] = "true" if params["include_totals"] else "false"
        if params.get("sort"):
            query["sort"] = str(params["sort"])
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        if params.get("connection"):
            query["connection"] = str(params["connection"])
        payload = self._call("GET", "/users", credentials, params=query or None)
        envelope = _list_envelope(payload, "users")
        envelope["users"] = [_scrub_user(u) for u in envelope.get("users", [])]
        return envelope

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query: dict[str, str] = {}
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call(
            "GET", f"/users/{user_id}", credentials, params=query or None
        )
        return {"user": _scrub_user(payload)}

    def _create_user(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "connection": _required(params, "connection"),
        }
        for key in (
            "email",
            "phone_number",
            "username",
            "password",
            "user_id",
            "given_name",
            "family_name",
            "name",
            "nickname",
            "picture",
        ):
            if params.get(key) is not None:
                body[key] = params[key]
        for key in (
            "email_verified",
            "phone_verified",
            "verify_email",
            "blocked",
        ):
            if params.get(key) is not None:
                body[key] = bool(params[key])
        for key in ("user_metadata", "app_metadata"):
            if params.get(key) is not None:
                if not isinstance(params[key], dict):
                    raise ExecutionError(BAD_REQUEST, f"{key} must be an object")
                body[key] = params[key]
        payload = self._call("POST", "/users", credentials, json=body)
        return {"user": _scrub_user(payload)}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        body: dict[str, Any] = {}
        for key in (
            "email",
            "phone_number",
            "username",
            "password",
            "given_name",
            "family_name",
            "name",
            "nickname",
            "picture",
        ):
            if params.get(key) is not None:
                body[key] = params[key]
        for key in (
            "email_verified",
            "phone_verified",
            "verify_email",
            "blocked",
        ):
            if params.get(key) is not None:
                body[key] = bool(params[key])
        for key in ("user_metadata", "app_metadata"):
            if params.get(key) is not None:
                if not isinstance(params[key], dict):
                    raise ExecutionError(BAD_REQUEST, f"{key} must be an object")
                body[key] = params[key]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_user requires at least one field to change"
            )
        payload = self._call("PATCH", f"/users/{user_id}", credentials, json=body)
        return {"user": _scrub_user(payload)}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        self._call("DELETE", f"/users/{user_id}", credentials)
        return {"deleted": True, "user_id": params["user_id"]}

    def _list_connections(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("strategy"):
            query["strategy"] = _csv(params["strategy"])
        if params.get("name"):
            query["name"] = str(params["name"])
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 100))
        if params.get("include_totals") is not None:
            query["include_totals"] = "true" if params["include_totals"] else "false"
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call("GET", "/connections", credentials, params=query or None)
        return _list_envelope(payload, "connections")

    def _list_clients(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("app_type"):
            query["app_type"] = _csv(params["app_type"])
        if params.get("is_global") is not None:
            query["is_global"] = "true" if params["is_global"] else "false"
        if params.get("is_first_party") is not None:
            query["is_first_party"] = "true" if params["is_first_party"] else "false"
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 100))
        if params.get("include_totals") is not None:
            query["include_totals"] = "true" if params["include_totals"] else "false"
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call("GET", "/clients", credentials, params=query or None)
        envelope = _list_envelope(payload, "clients")
        envelope["clients"] = [_scrub_client(c) for c in envelope.get("clients", [])]
        return envelope

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("name_filter"):
            query["name_filter"] = str(params["name_filter"])
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 100))
        if params.get("include_totals") is not None:
            query["include_totals"] = "true" if params["include_totals"] else "false"
        payload = self._call("GET", "/roles", credentials, params=query or None)
        return _list_envelope(payload, "roles")

    def _assign_roles_to_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        roles = _required(params, "roles")
        if not isinstance(roles, list) or not roles:
            raise ExecutionError(
                BAD_REQUEST, "roles must be a non-empty list of role IDs"
            )
        body = {"roles": [str(r) for r in roles]}
        self._call("POST", f"/users/{user_id}/roles", credentials, json=body)
        return {
            "assigned": True,
            "user_id": params["user_id"],
            "roles": body["roles"],
        }

    def _remove_user_roles(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        roles = _required(params, "roles")
        if not isinstance(roles, list) or not roles:
            raise ExecutionError(
                BAD_REQUEST, "roles must be a non-empty list of role IDs"
            )
        body = {"roles": [str(r) for r in roles]}
        self._call("DELETE", f"/users/{user_id}/roles", credentials, json=body)
        return {
            "removed": True,
            "user_id": params["user_id"],
            "roles": body["roles"],
        }

    def _list_logs(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("q"):
            query["q"] = str(params["q"])
        if params.get("from"):
            query["from"] = str(params["from"])
        if params.get("take") is not None:
            query["take"] = str(_clamp(params["take"], 1, 100))
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 100))
        if params.get("sort"):
            query["sort"] = str(params["sort"])
        if params.get("include_totals") is not None:
            query["include_totals"] = "true" if params["include_totals"] else "false"
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call("GET", "/logs", credentials, params=query or None)
        return _list_envelope(payload, "logs")

    def _get_user_logs(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query: dict[str, str] = {}
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 100))
        if params.get("sort"):
            query["sort"] = str(params["sort"])
        if params.get("include_totals") is not None:
            query["include_totals"] = "true" if params["include_totals"] else "false"
        payload = self._call(
            "GET", f"/users/{user_id}/logs", credentials, params=query or None
        )
        return _list_envelope(payload, "logs")

    def _list_user_roles(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _paging_query(params)
        payload = self._call(
            "GET", f"/users/{user_id}/roles", credentials, params=query or None
        )
        return _list_envelope(payload, "roles")

    def _list_user_permissions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _paging_query(params)
        payload = self._call(
            "GET", f"/users/{user_id}/permissions", credentials, params=query or None
        )
        return _list_envelope(payload, "permissions")

    def _list_role_users(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        query = _paging_query(params)
        payload = self._call(
            "GET", f"/roles/{role_id}/users", credentials, params=query or None
        )
        envelope = _list_envelope(payload, "users")
        envelope["users"] = [_scrub_user(u) for u in envelope.get("users", [])]
        return envelope

    def _list_role_permissions(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        query = _paging_query(params)
        payload = self._call(
            "GET", f"/roles/{role_id}/permissions", credentials, params=query or None
        )
        return _list_envelope(payload, "permissions")

    def _list_organizations(self, params: dict, credentials: dict) -> dict:
        query = _paging_query(params)
        if params.get("from"):
            query["from"] = str(params["from"])
        if params.get("take") is not None:
            query["take"] = str(_clamp(params["take"], 1, 100))
        payload = self._call("GET", "/organizations", credentials, params=query or None)
        return _list_envelope(payload, "organizations")

    def _list_user_organizations(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _paging_query(params)
        payload = self._call(
            "GET",
            f"/users/{user_id}/organizations",
            credentials,
            params=query or None,
        )
        return _list_envelope(payload, "organizations")

    def _list_actions(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("triggerId"):
            query["triggerId"] = str(params["triggerId"])
        if params.get("actionName"):
            query["actionName"] = str(params["actionName"])
        if params.get("deployed") is not None:
            query["deployed"] = "true" if params["deployed"] else "false"
        if params.get("installed") is not None:
            query["installed"] = "true" if params["installed"] else "false"
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 100))
        payload = self._call(
            "GET", "/actions/actions", credentials, params=query or None
        )
        envelope = _list_envelope(payload, "actions")
        # Actions can carry secret integration parameters; mask the secrets array
        # values if present (each entry typically has name/value).
        scrubbed = []
        for action in envelope.get("actions", []):
            if isinstance(action, dict):
                scrubbed.append(scrub.drop(action, ["secrets"]))
            else:
                scrubbed.append(action)
        envelope["actions"] = scrubbed
        return envelope

    def _list_resource_servers(self, params: dict, credentials: dict) -> dict:
        query = _paging_query(params)
        if params.get("identifiers"):
            query["identifiers"] = _csv(params["identifiers"])
        payload = self._call(
            "GET", "/resource-servers", credentials, params=query or None
        )
        envelope = _list_envelope(payload, "resource_servers")
        # signing_secret on resource servers carries HS256 secrets — drop.
        envelope["resource_servers"] = [
            scrub.drop(rs, ["signing_secret"]) if isinstance(rs, dict) else rs
            for rs in envelope.get("resource_servers", [])
        ]
        return envelope

    # -- Users: lookup, permissions, MFA, sessions ---------------------------

    def _get_users_by_email(self, params: dict, credentials: dict) -> dict:
        query = {"email": str(_required(params, "email"))}
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call("GET", "/users-by-email", credentials, params=query)
        users = payload if isinstance(payload, list) else []
        return {"users": [_scrub_user(u) for u in users]}

    def _assign_user_permissions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        permissions = _permissions(params)
        self._call(
            "POST",
            f"/users/{user_id}/permissions",
            credentials,
            json={"permissions": permissions},
        )
        return {
            "assigned": True,
            "user_id": params["user_id"],
            "permissions": permissions,
        }

    def _remove_user_permissions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        permissions = _permissions(params)
        self._call(
            "DELETE",
            f"/users/{user_id}/permissions",
            credentials,
            json={"permissions": permissions},
        )
        return {
            "removed": True,
            "user_id": params["user_id"],
            "permissions": permissions,
        }

    def _list_user_enrollments(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        payload = self._call("GET", f"/users/{user_id}/enrollments", credentials)
        return {"enrollments": payload if isinstance(payload, list) else []}

    def _list_user_authentication_methods(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        query = _paging_query(params)
        payload = self._call(
            "GET",
            f"/users/{user_id}/authentication-methods",
            credentials,
            params=query or None,
        )
        envelope = _list_envelope(payload, "authenticators")
        envelope["authentication_methods"] = [
            _scrub_authentication_method(m) for m in envelope.pop("authenticators")
        ]
        return envelope

    def _get_user_authentication_method(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        method_id = _seg(params, "authentication_method_id")
        payload = self._call(
            "GET",
            f"/users/{user_id}/authentication-methods/{method_id}",
            credentials,
        )
        return {"authentication_method": _scrub_authentication_method(payload)}

    def _delete_user_authentication_method(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        method_id = _seg(params, "authentication_method_id")
        self._call(
            "DELETE",
            f"/users/{user_id}/authentication-methods/{method_id}",
            credentials,
        )
        return {
            "deleted": True,
            "user_id": params["user_id"],
            "authentication_method_id": params["authentication_method_id"],
        }

    def _delete_user_authentication_methods(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        self._call("DELETE", f"/users/{user_id}/authentication-methods", credentials)
        return {"deleted": True, "user_id": params["user_id"]}

    def _delete_user_authenticators(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        self._call("DELETE", f"/users/{user_id}/authenticators", credentials)
        return {"deleted": True, "user_id": params["user_id"]}

    def _delete_user_multifactor_provider(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        provider = _required(params, "provider")
        if provider not in _MULTIFACTOR_PROVIDERS:
            raise ExecutionError(
                BAD_REQUEST, "provider must be 'duo' or 'google-authenticator'"
            )
        self._call("DELETE", f"/users/{user_id}/multifactor/{provider}", credentials)
        return {"deleted": True, "user_id": params["user_id"], "provider": provider}

    def _invalidate_user_remember_browser(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        self._call(
            "POST",
            f"/users/{user_id}/multifactor/actions/invalidate-remember-browser",
            credentials,
        )
        return {"invalidated": True, "user_id": params["user_id"]}

    def _list_user_sessions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _checkpoint_query(params)
        payload = self._call(
            "GET", f"/users/{user_id}/sessions", credentials, params=query or None
        )
        return _list_envelope(payload, "sessions")

    def _delete_user_sessions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        self._call("DELETE", f"/users/{user_id}/sessions", credentials)
        return {"deleted": True, "user_id": params["user_id"]}

    def _list_user_refresh_tokens(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _checkpoint_query(params)
        payload = self._call(
            "GET",
            f"/users/{user_id}/refresh-tokens",
            credentials,
            params=query or None,
        )
        envelope = _list_envelope(payload, "tokens")
        envelope["refresh_tokens"] = envelope.pop("tokens")
        return envelope

    def _delete_user_refresh_tokens(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        self._call("DELETE", f"/users/{user_id}/refresh-tokens", credentials)
        return {"deleted": True, "user_id": params["user_id"]}

    def _revoke_user_access(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("session_id",))
        _copy(body, params, ("preserve_refresh_tokens",), bool)
        self._call("POST", f"/users/{user_id}/revoke-access", credentials, json=body)
        return {"revoked": True, "user_id": params["user_id"]}

    def _clear_user_risk_assessments(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        body = {
            "connection": str(_required(params, "connection")),
            "assessors": _non_empty_list(params, "assessors"),
        }
        self._call(
            "POST",
            f"/users/{user_id}/risk-assessments/clear",
            credentials,
            json=body,
        )
        return {"cleared": True, "user_id": params["user_id"], **body}

    # -- User blocks & anomaly detection -------------------------------------

    def _get_user_blocks(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _brute_force_query(params)
        payload = self._call(
            "GET", f"/user-blocks/{user_id}", credentials, params=query or None
        )
        return {"blocked_for": _blocked_for(payload)}

    def _unblock_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        self._call("DELETE", f"/user-blocks/{user_id}", credentials)
        return {"unblocked": True, "user_id": params["user_id"]}

    def _get_user_blocks_by_identifier(self, params: dict, credentials: dict) -> dict:
        query = {"identifier": str(_required(params, "identifier"))}
        query.update(_brute_force_query(params))
        payload = self._call("GET", "/user-blocks", credentials, params=query)
        return {"blocked_for": _blocked_for(payload)}

    def _unblock_user_by_identifier(self, params: dict, credentials: dict) -> dict:
        identifier = str(_required(params, "identifier"))
        self._call(
            "DELETE",
            "/user-blocks",
            credentials,
            params={"identifier": identifier},
        )
        return {"unblocked": True, "identifier": identifier}

    def _check_ip_blocked(self, params: dict, credentials: dict) -> dict:
        ip = _ip(params)
        try:
            self._call("GET", f"/anomaly/blocks/ips/{ip}", credentials)
        except ExecutionError as exc:
            if exc.code != NOT_FOUND:
                raise
            return {"ip": ip, "blocked": False}
        return {"ip": ip, "blocked": True}

    def _unblock_ip(self, params: dict, credentials: dict) -> dict:
        ip = _ip(params)
        self._call("DELETE", f"/anomaly/blocks/ips/{ip}", credentials)
        return {"unblocked": True, "ip": ip}

    # -- Roles ---------------------------------------------------------------

    def _get_role(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        return {"role": self._call("GET", f"/roles/{role_id}", credentials)}

    def _create_role(self, params: dict, credentials: dict) -> dict:
        body = {"name": str(_required(params, "name"))}
        _copy(body, params, ("description",))
        return {"role": self._call("POST", "/roles", credentials, json=body)}

    def _update_role(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name", "description"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_role requires name or description"
            )
        payload = self._call("PATCH", f"/roles/{role_id}", credentials, json=body)
        return {"role": payload}

    def _delete_role(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        self._call("DELETE", f"/roles/{role_id}", credentials)
        return {"deleted": True, "role_id": params["role_id"]}

    def _add_role_permissions(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        permissions = _permissions(params)
        self._call(
            "POST",
            f"/roles/{role_id}/permissions",
            credentials,
            json={"permissions": permissions},
        )
        return {
            "added": True,
            "role_id": params["role_id"],
            "permissions": permissions,
        }

    def _remove_role_permissions(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        permissions = _permissions(params)
        self._call(
            "DELETE",
            f"/roles/{role_id}/permissions",
            credentials,
            json={"permissions": permissions},
        )
        return {
            "removed": True,
            "role_id": params["role_id"],
            "permissions": permissions,
        }

    def _assign_role_users(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        users = _str_list(params, "users")
        self._call(
            "POST", f"/roles/{role_id}/users", credentials, json={"users": users}
        )
        return {"assigned": True, "role_id": params["role_id"], "users": users}

    # -- Organizations -------------------------------------------------------

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        payload = self._call("GET", f"/organizations/{org_id}", credentials)
        return {"organization": payload}

    def _get_organization_by_name(self, params: dict, credentials: dict) -> dict:
        name = _seg(params, "name")
        payload = self._call("GET", f"/organizations/name/{name}", credentials)
        return {"organization": payload}

    def _create_organization(self, params: dict, credentials: dict) -> dict:
        body = {"name": str(_required(params, "name"))}
        _copy(body, params, ("display_name",))
        _copy(body, params, ("branding", "metadata"), dict)
        _copy(body, params, ("enabled_connections",), list)
        payload = self._call("POST", "/organizations", credentials, json=body)
        return {"organization": payload}

    def _update_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name", "display_name"))
        _copy(body, params, ("branding", "metadata"), dict)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_organization requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/organizations/{org_id}", credentials, json=body
        )
        return {"organization": payload}

    def _delete_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        self._call("DELETE", f"/organizations/{org_id}", credentials)
        return {"deleted": True, "organization_id": params["organization_id"]}

    def _list_organization_members(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _paging_query(params)
        query.update(_checkpoint_query(params))
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/members",
            credentials,
            params=query or None,
        )
        return _list_envelope(payload, "members")

    def _add_organization_members(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        members = _str_list(params, "members")
        self._call(
            "POST",
            f"/organizations/{org_id}/members",
            credentials,
            json={"members": members},
        )
        return {
            "added": True,
            "organization_id": params["organization_id"],
            "members": members,
        }

    def _remove_organization_members(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        members = _str_list(params, "members")
        self._call(
            "DELETE",
            f"/organizations/{org_id}/members",
            credentials,
            json={"members": members},
        )
        return {
            "removed": True,
            "organization_id": params["organization_id"],
            "members": members,
        }

    def _list_organization_member_roles(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        user_id = _seg(params, "user_id")
        query = _paging_query(params)
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/members/{user_id}/roles",
            credentials,
            params=query or None,
        )
        return _list_envelope(payload, "roles")

    def _assign_organization_member_roles(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._organization_member_roles("POST", "assigned", params, credentials)

    def _remove_organization_member_roles(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._organization_member_roles("DELETE", "removed", params, credentials)

    def _organization_member_roles(
        self, method: str, flag: str, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        user_id = _seg(params, "user_id")
        roles = _str_list(params, "roles")
        self._call(
            method,
            f"/organizations/{org_id}/members/{user_id}/roles",
            credentials,
            json={"roles": roles},
        )
        return {
            flag: True,
            "organization_id": params["organization_id"],
            "user_id": params["user_id"],
            "roles": roles,
        }

    def _list_organization_invitations(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _paging_query(params)
        if params.get("sort"):
            query["sort"] = str(params["sort"])
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/invitations",
            credentials,
            params=query or None,
        )
        envelope = _list_envelope(payload, "invitations")
        envelope["invitations"] = [
            _scrub_invitation(i) for i in envelope.get("invitations", [])
        ]
        return envelope

    def _get_organization_invitation(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        invitation_id = _seg(params, "invitation_id")
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/invitations/{invitation_id}",
            credentials,
        )
        return {"invitation": _scrub_invitation(payload)}

    def _create_organization_invitation(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        body: dict[str, Any] = {
            "inviter": {"name": str(_required(params, "inviter_name"))},
            "invitee": {"email": str(_required(params, "invitee_email"))},
            "client_id": str(_required(params, "client_id")),
            "send_invitation_email": bool(params.get("send_invitation_email", True)),
        }
        _copy(body, params, ("connection_id",))
        if params.get("ttl_sec") is not None:
            body["ttl_sec"] = _clamp(params["ttl_sec"], 0, 2592000)
        if params.get("roles") is not None:
            body["roles"] = _str_list(params, "roles")
        _copy(body, params, ("app_metadata", "user_metadata"), dict)
        payload = self._call(
            "POST",
            f"/organizations/{org_id}/invitations",
            credentials,
            json=body,
        )
        return {"invitation": _scrub_invitation(payload)}

    def _delete_organization_invitation(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        invitation_id = _seg(params, "invitation_id")
        self._call(
            "DELETE",
            f"/organizations/{org_id}/invitations/{invitation_id}",
            credentials,
        )
        return {
            "deleted": True,
            "organization_id": params["organization_id"],
            "invitation_id": params["invitation_id"],
        }

    def _list_organization_connections(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _paging_query(params)
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/enabled_connections",
            credentials,
            params=query or None,
        )
        return _list_envelope(payload, "enabled_connections")

    def _get_organization_connection(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/enabled_connections/{connection_id}",
            credentials,
        )
        return {"enabled_connection": payload}

    def _add_organization_connection(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        body = {"connection_id": str(_required(params, "connection_id"))}
        _copy(body, params, _ORG_CONNECTION_FLAGS, bool)
        payload = self._call(
            "POST",
            f"/organizations/{org_id}/enabled_connections",
            credentials,
            json=body,
        )
        return {"enabled_connection": payload}

    def _update_organization_connection(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        connection_id = _seg(params, "connection_id")
        body: dict[str, Any] = {}
        _copy(body, params, _ORG_CONNECTION_FLAGS, bool)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_organization_connection requires at least one setting",
            )
        payload = self._call(
            "PATCH",
            f"/organizations/{org_id}/enabled_connections/{connection_id}",
            credentials,
            json=body,
        )
        return {"enabled_connection": payload}

    def _remove_organization_connection(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        connection_id = _seg(params, "connection_id")
        self._call(
            "DELETE",
            f"/organizations/{org_id}/enabled_connections/{connection_id}",
            credentials,
        )
        return {
            "removed": True,
            "organization_id": params["organization_id"],
            "connection_id": params["connection_id"],
        }

    # -- Clients (applications) ----------------------------------------------

    def _get_client(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        query: dict[str, str] = {}
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call(
            "GET", f"/clients/{client_id}", credentials, params=query or None
        )
        return {"client": _scrub_client(payload)}

    def _create_client(self, params: dict, credentials: dict) -> dict:
        body = {"name": str(_required(params, "name"))}
        _client_body(body, params)
        payload = self._call("POST", "/clients", credentials, json=body)
        return {"client": _scrub_client(payload)}

    def _update_client(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _client_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_client requires at least one field to change"
            )
        payload = self._call("PATCH", f"/clients/{client_id}", credentials, json=body)
        return {"client": _scrub_client(payload)}

    def _delete_client(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        self._call("DELETE", f"/clients/{client_id}", credentials)
        return {"deleted": True, "client_id": params["client_id"]}

    def _rotate_client_secret(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        payload = self._call("POST", f"/clients/{client_id}/rotate-secret", credentials)
        return {"rotated": True, "client": _scrub_client(payload)}

    def _list_client_credentials(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        payload = self._call("GET", f"/clients/{client_id}/credentials", credentials)
        return {"credentials": payload if isinstance(payload, list) else []}

    def _get_client_credential(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        credential_id = _seg(params, "credential_id")
        payload = self._call(
            "GET", f"/clients/{client_id}/credentials/{credential_id}", credentials
        )
        return {"credential": payload}

    def _create_client_credential(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        credential_type = _required(params, "credential_type")
        if credential_type not in _CLIENT_CREDENTIAL_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                "credential_type must be public_key, cert_subject_dn or x509_cert",
            )
        body: dict[str, Any] = {"credential_type": credential_type}
        _copy(body, params, ("name", "pem", "subject_dn", "alg", "kid", "expires_at"))
        _copy(body, params, ("parse_expiry_from_cert",), bool)
        payload = self._call(
            "POST", f"/clients/{client_id}/credentials", credentials, json=body
        )
        return {"credential": payload}

    def _update_client_credential(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        credential_id = _seg(params, "credential_id")
        if "expires_at" not in params:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: expires_at (null clears it)"
            )
        body = {"expires_at": params["expires_at"]}
        payload = self._call(
            "PATCH",
            f"/clients/{client_id}/credentials/{credential_id}",
            credentials,
            json=body,
        )
        return {"credential": payload}

    def _delete_client_credential(self, params: dict, credentials: dict) -> dict:
        client_id = _seg(params, "client_id")
        credential_id = _seg(params, "credential_id")
        self._call(
            "DELETE", f"/clients/{client_id}/credentials/{credential_id}", credentials
        )
        return {
            "deleted": True,
            "client_id": params["client_id"],
            "credential_id": params["credential_id"],
        }

    # -- Client grants -------------------------------------------------------

    def _list_client_grants(self, params: dict, credentials: dict) -> dict:
        query = _paging_query(params)
        query.update(_checkpoint_query(params))
        for key in ("audience", "client_id", "subject_type"):
            if params.get(key):
                query[key] = str(params[key])
        if params.get("allow_any_organization") is not None:
            flag = params["allow_any_organization"]
            query["allow_any_organization"] = "true" if flag else "false"
        payload = self._call("GET", "/client-grants", credentials, params=query or None)
        return _list_envelope(payload, "client_grants")

    def _get_client_grant(self, params: dict, credentials: dict) -> dict:
        grant_id = _seg(params, "client_grant_id")
        payload = self._call("GET", f"/client-grants/{grant_id}", credentials)
        return {"client_grant": payload}

    def _create_client_grant(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "client_id": str(_required(params, "client_id")),
            "audience": str(_required(params, "audience")),
            "scope": [str(v) for v in _list_param(params, "scope")],
        }
        _copy(body, params, ("organization_usage", "subject_type"))
        _copy(body, params, ("allow_any_organization",), bool)
        payload = self._call("POST", "/client-grants", credentials, json=body)
        return {"client_grant": payload}

    def _update_client_grant(self, params: dict, credentials: dict) -> dict:
        grant_id = _seg(params, "client_grant_id")
        body: dict[str, Any] = {}
        if params.get("scope") is not None:
            body["scope"] = [str(v) for v in _list_param(params, "scope")]
        _copy(body, params, ("organization_usage",))
        _copy(body, params, ("allow_any_organization",), bool)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_client_grant requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/client-grants/{grant_id}", credentials, json=body
        )
        return {"client_grant": payload}

    def _delete_client_grant(self, params: dict, credentials: dict) -> dict:
        grant_id = _seg(params, "client_grant_id")
        self._call("DELETE", f"/client-grants/{grant_id}", credentials)
        return {"deleted": True, "client_grant_id": params["client_grant_id"]}

    def _list_client_grant_organizations(self, params: dict, credentials: dict) -> dict:
        grant_id = _seg(params, "client_grant_id")
        query = _paging_query(params)
        query.update(_checkpoint_query(params))
        payload = self._call(
            "GET",
            f"/client-grants/{grant_id}/organizations",
            credentials,
            params=query or None,
        )
        return _list_envelope(payload, "organizations")

    # -- Resource servers (APIs) ---------------------------------------------

    def _get_resource_server(self, params: dict, credentials: dict) -> dict:
        rs_id = _seg(params, "resource_server_id")
        payload = self._call("GET", f"/resource-servers/{rs_id}", credentials)
        return {"resource_server": _scrub_resource_server(payload)}

    def _create_resource_server(self, params: dict, credentials: dict) -> dict:
        body = {"identifier": str(_required(params, "identifier"))}
        _resource_server_body(body, params)
        payload = self._call("POST", "/resource-servers", credentials, json=body)
        return {"resource_server": _scrub_resource_server(payload)}

    def _update_resource_server(self, params: dict, credentials: dict) -> dict:
        rs_id = _seg(params, "resource_server_id")
        body: dict[str, Any] = {}
        _resource_server_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_resource_server requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/resource-servers/{rs_id}", credentials, json=body
        )
        return {"resource_server": _scrub_resource_server(payload)}

    def _delete_resource_server(self, params: dict, credentials: dict) -> dict:
        rs_id = _seg(params, "resource_server_id")
        self._call("DELETE", f"/resource-servers/{rs_id}", credentials)
        return {"deleted": True, "resource_server_id": params["resource_server_id"]}

    # -- Logs & stats --------------------------------------------------------

    def _get_log(self, params: dict, credentials: dict) -> dict:
        log_id = _seg(params, "log_id")
        return {"log": self._call("GET", f"/logs/{log_id}", credentials)}

    def _get_active_users_count(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/stats/active-users", credentials)
        return {"active_users": payload if isinstance(payload, (int, float)) else 0}

    def _get_daily_stats(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        for key in ("from", "to"):
            if params.get(key):
                value = str(params[key])
                if len(value) != 8 or not value.isdigit():
                    raise ExecutionError(BAD_REQUEST, f"{key} must be YYYYMMDD")
                query[key] = value
        payload = self._call("GET", "/stats/daily", credentials, params=query or None)
        return {"days": payload if isinstance(payload, list) else []}

    # -- Grants & device credentials -----------------------------------------

    def _list_grants(self, params: dict, credentials: dict) -> dict:
        query = _paging_query(params)
        for key in ("user_id", "client_id", "audience"):
            if params.get(key):
                query[key] = str(params[key])
        payload = self._call("GET", "/grants", credentials, params=query or None)
        return _list_envelope(payload, "grants")

    def _delete_grant(self, params: dict, credentials: dict) -> dict:
        grant_id = _seg(params, "grant_id")
        self._call("DELETE", f"/grants/{grant_id}", credentials)
        return {"deleted": True, "grant_id": params["grant_id"]}

    def _delete_user_grants(self, params: dict, credentials: dict) -> dict:
        user_id = str(_required(params, "user_id"))
        self._call("DELETE", "/grants", credentials, params={"user_id": user_id})
        return {"deleted": True, "user_id": user_id}

    def _list_device_credentials(self, params: dict, credentials: dict) -> dict:
        query = _paging_query(params)
        for key in ("user_id", "client_id", "type"):
            if params.get(key):
                query[key] = str(params[key])
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call(
            "GET", "/device-credentials", credentials, params=query or None
        )
        return _list_envelope(payload, "device_credentials")

    def _delete_device_credential(self, params: dict, credentials: dict) -> dict:
        credential_id = _seg(params, "device_credential_id")
        self._call("DELETE", f"/device-credentials/{credential_id}", credentials)
        return {"deleted": True, "device_credential_id": params["device_credential_id"]}

    # -- Sessions & refresh tokens -------------------------------------------

    def _get_session(self, params: dict, credentials: dict) -> dict:
        session_id = _seg(params, "session_id")
        return {"session": self._call("GET", f"/sessions/{session_id}", credentials)}

    def _delete_session(self, params: dict, credentials: dict) -> dict:
        session_id = _seg(params, "session_id")
        self._call("DELETE", f"/sessions/{session_id}", credentials)
        return {"deleted": True, "session_id": params["session_id"]}

    def _revoke_session(self, params: dict, credentials: dict) -> dict:
        session_id = _seg(params, "session_id")
        self._call("POST", f"/sessions/{session_id}/revoke", credentials)
        return {"revoked": True, "session_id": params["session_id"]}

    def _list_refresh_tokens(self, params: dict, credentials: dict) -> dict:
        query = {"user_id": str(_required(params, "user_id"))}
        if params.get("client_id"):
            query["client_id"] = str(params["client_id"])
        query.update(_checkpoint_query(params))
        if params.get("fields"):
            query["fields"] = _csv(params["fields"])
        payload = self._call("GET", "/refresh-tokens", credentials, params=query)
        return _list_envelope(payload, "refresh_tokens")

    def _get_refresh_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "refresh_token_id")
        payload = self._call("GET", f"/refresh-tokens/{token_id}", credentials)
        return {"refresh_token": payload}

    def _delete_refresh_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "refresh_token_id")
        self._call("DELETE", f"/refresh-tokens/{token_id}", credentials)
        return {"deleted": True, "refresh_token_id": params["refresh_token_id"]}

    def _revoke_refresh_tokens(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("ids") is not None:
            body["ids"] = _str_list(params, "ids")
        _copy(body, params, ("user_id", "client_id", "audience"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "revoke_refresh_tokens requires ids, user_id, client_id or audience",
            )
        self._call("POST", "/refresh-tokens/revoke", credentials, json=body)
        return {"revoked": True, **body}

    # -- Jobs ----------------------------------------------------------------

    def _get_job(self, params: dict, credentials: dict) -> dict:
        job_id = _seg(params, "job_id")
        return {"job": self._call("GET", f"/jobs/{job_id}", credentials)}

    def _list_job_errors(self, params: dict, credentials: dict) -> dict:
        job_id = _seg(params, "job_id")
        payload = self._call("GET", f"/jobs/{job_id}/errors", credentials)
        if isinstance(payload, list):
            return {"errors": payload}
        return {"errors": [], "job": payload or None}

    def _create_users_export(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, ("connection_id", "format"))
        if params.get("limit") is not None:
            body["limit"] = max(1, int(params["limit"]))
        if params.get("fields") is not None:
            fields = []
            for item in _non_empty_list(params, "fields"):
                if not isinstance(item, dict) or not item.get("name"):
                    raise ExecutionError(BAD_REQUEST, "each export field needs a name")
                fields.append(
                    {k: str(item[k]) for k in ("name", "export_as") if item.get(k)}
                )
            body["fields"] = fields
        payload = self._call("POST", "/jobs/users-exports", credentials, json=body)
        return {"job": payload}

    def _send_verification_email(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"user_id": str(_required(params, "user_id"))}
        _copy(body, params, ("client_id", "organization_id"))
        _copy(body, params, ("identity",), dict)
        payload = self._call("POST", "/jobs/verification-email", credentials, json=body)
        return {"job": payload}

    # -- Actions -------------------------------------------------------------

    def _get_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        payload = self._call("GET", f"/actions/actions/{action_id}", credentials)
        return {"action": _scrub_action(payload)}

    def _create_action(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "supported_triggers": _non_empty_list(params, "supported_triggers"),
        }
        _action_body(body, params)
        _copy(body, params, ("deploy",), bool)
        payload = self._call("POST", "/actions/actions", credentials, json=body)
        return {"action": _scrub_action(payload)}

    def _update_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _copy(body, params, ("supported_triggers",), list)
        _action_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_action requires at least one field to change"
            )
        payload = self._call(
            "PATCH", f"/actions/actions/{action_id}", credentials, json=body
        )
        return {"action": _scrub_action(payload)}

    def _delete_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        query = None
        if params.get("force") is not None:
            query = {"force": "true" if params["force"] else "false"}
        self._call("DELETE", f"/actions/actions/{action_id}", credentials, params=query)
        return {"deleted": True, "action_id": params["action_id"]}

    def _deploy_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        payload = self._call(
            "POST", f"/actions/actions/{action_id}/deploy", credentials
        )
        return {"version": _scrub_action(payload)}

    def _test_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        payload = params.get("payload")
        if not isinstance(payload, dict):
            raise ExecutionError(BAD_REQUEST, "payload must be an object")
        result = self._call(
            "POST",
            f"/actions/actions/{action_id}/test",
            credentials,
            json={"payload": payload},
        )
        return {"result": result.get("payload") if isinstance(result, dict) else None}

    def _list_action_versions(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        query = _paging_query(params)
        query.pop("include_totals", None)
        payload = self._call(
            "GET",
            f"/actions/actions/{action_id}/versions",
            credentials,
            params=query or None,
        )
        return _paged_list(payload, "versions", _scrub_action)

    def _get_action_version(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        version_id = _seg(params, "version_id")
        payload = self._call(
            "GET",
            f"/actions/actions/{action_id}/versions/{version_id}",
            credentials,
        )
        return {"version": _scrub_action(payload)}

    def _deploy_action_version(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        version_id = _seg(params, "version_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("update_draft",), bool)
        payload = self._call(
            "POST",
            f"/actions/actions/{action_id}/versions/{version_id}/deploy",
            credentials,
            json=body,
        )
        return {"version": _scrub_action(payload)}

    def _get_action_execution(self, params: dict, credentials: dict) -> dict:
        execution_id = _seg(params, "execution_id")
        payload = self._call("GET", f"/actions/executions/{execution_id}", credentials)
        return {"execution": payload}

    def _list_action_triggers(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/actions/triggers", credentials)
        triggers = payload.get("triggers") if isinstance(payload, dict) else None
        return {"triggers": triggers if isinstance(triggers, list) else []}

    def _list_trigger_bindings(self, params: dict, credentials: dict) -> dict:
        trigger_id = _seg(params, "trigger_id")
        query = _paging_query(params)
        query.pop("include_totals", None)
        payload = self._call(
            "GET",
            f"/actions/triggers/{trigger_id}/bindings",
            credentials,
            params=query or None,
        )
        return _paged_list(payload, "bindings")

    def _update_trigger_bindings(self, params: dict, credentials: dict) -> dict:
        trigger_id = _seg(params, "trigger_id")
        if "bindings" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: bindings")
        bindings = []
        for item in _list_param(params, "bindings"):
            ref = item.get("ref") if isinstance(item, dict) else None
            if (
                not isinstance(ref, dict)
                or ref.get("type") not in ("action_id", "action_name")
                or not ref.get("value")
            ):
                raise ExecutionError(
                    BAD_REQUEST,
                    "each binding needs ref.type (action_id or action_name) "
                    "and ref.value",
                )
            binding: dict[str, Any] = {
                "ref": {"type": ref["type"], "value": str(ref["value"])}
            }
            if item.get("display_name"):
                binding["display_name"] = str(item["display_name"])
            bindings.append(binding)
        payload = self._call(
            "PATCH",
            f"/actions/triggers/{trigger_id}/bindings",
            credentials,
            json={"bindings": bindings},
        )
        result = payload.get("bindings") if isinstance(payload, dict) else None
        return {"bindings": result if isinstance(result, list) else []}

    # -- Attack protection ---------------------------------------------------

    def _get_attack_protection_setting(self, params: dict, credentials: dict) -> dict:
        feature = _required(params, "feature")
        if feature not in _ATTACK_PROTECTION_FEATURES:
            raise ExecutionError(
                BAD_REQUEST,
                "feature must be one of " + ", ".join(_ATTACK_PROTECTION_FEATURES),
            )
        payload = self._call("GET", f"/attack-protection/{feature}", credentials)
        return {"feature": feature, "settings": payload}

    def _update_brute_force_protection(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, ("enabled",), bool)
        _copy(body, params, ("shields", "allowlist"), list)
        _copy(body, params, ("mode", "form_submission_mode"))
        if params.get("max_attempts") is not None:
            body["max_attempts"] = _clamp(params["max_attempts"], 1, 100)
        return self._patch_attack_protection(
            "brute-force-protection", body, credentials
        )

    def _update_suspicious_ip_throttling(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, ("enabled",), bool)
        _copy(body, params, ("shields", "allowlist"), list)
        _copy(body, params, ("stage",), dict)
        return self._patch_attack_protection(
            "suspicious-ip-throttling", body, credentials
        )

    def _update_breached_password_detection(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, ("enabled",), bool)
        _copy(body, params, ("shields", "admin_notification_frequency"), list)
        _copy(body, params, ("method",))
        _copy(body, params, ("stage",), dict)
        return self._patch_attack_protection(
            "breached-password-detection", body, credentials
        )

    def _update_bot_detection(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(
            body,
            params,
            (
                "bot_detection_level",
                "challenge_password_policy",
                "challenge_passwordless_policy",
                "challenge_password_reset_policy",
            ),
        )
        _copy(body, params, ("allowlist",), list)
        _copy(body, params, ("monitoring_mode_enabled",), bool)
        return self._patch_attack_protection("bot-detection", body, credentials)

    def _patch_attack_protection(
        self, feature: str, body: dict, credentials: dict
    ) -> dict:
        if not body:
            raise ExecutionError(
                BAD_REQUEST, f"updating {feature} requires at least one setting"
            )
        payload = self._call(
            "PATCH", f"/attack-protection/{feature}", credentials, json=body
        )
        return {"feature": feature, "settings": payload}

    def _get_list(
        self, path: str, key: str, credentials: dict, query: dict, scrubber=None
    ) -> dict:
        payload = self._call("GET", path, credentials, params=query or None)
        envelope = _list_envelope(payload, key)
        if scrubber:
            envelope[key] = [scrubber(i) for i in envelope.get(key, [])]
        return envelope

    # -- Groups --------------------------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        query = _paging_query(params)
        query.update(_checkpoint_query(params))
        query.update(_fields_query(params))
        for key in ("connection_id", "name", "external_id", "search"):
            if params.get(key):
                query[key] = str(params[key])
        return self._get_list("/groups", "groups", credentials, query)

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return {"group": self._call("GET", f"/groups/{group_id}", credentials)}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        self._call("DELETE", f"/groups/{group_id}", credentials)
        return {"deleted": True, "group_id": params["group_id"]}

    def _list_group_members(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        query = _checkpoint_query(params)
        query.update(_fields_query(params))
        return self._get_list(
            f"/groups/{group_id}/members", "members", credentials, query
        )

    def _list_group_roles(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._get_list(
            f"/groups/{group_id}/roles",
            "roles",
            credentials,
            _checkpoint_query(params),
        )

    def _assign_group_roles(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        body = {"roles": _str_list(params, "roles")}
        self._call("POST", f"/groups/{group_id}/roles", credentials, json=body)
        return {"assigned": True, "group_id": params["group_id"], **body}

    def _remove_group_roles(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        body = {"roles": _str_list(params, "roles")}
        self._call("DELETE", f"/groups/{group_id}/roles", credentials, json=body)
        return {"removed": True, "group_id": params["group_id"], **body}

    def _list_role_groups(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        return self._get_list(
            f"/roles/{role_id}/groups",
            "groups",
            credentials,
            _checkpoint_query(params),
        )

    def _assign_role_groups(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        body = {"groups": _str_list(params, "groups")}
        self._call("POST", f"/roles/{role_id}/groups", credentials, json=body)
        return {"assigned": True, "role_id": params["role_id"], **body}

    def _remove_role_groups(self, params: dict, credentials: dict) -> dict:
        role_id = _seg(params, "role_id")
        body = {"groups": _str_list(params, "groups")}
        self._call("DELETE", f"/roles/{role_id}/groups", credentials, json=body)
        return {"removed": True, "role_id": params["role_id"], **body}

    # -- User effective access -----------------------------------------------

    def _list_user_groups(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _paging_query(params)
        query.update(_checkpoint_query(params))
        query.update(_fields_query(params))
        return self._get_list(f"/users/{user_id}/groups", "groups", credentials, query)

    def _list_user_effective_roles(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        return self._get_list(
            f"/users/{user_id}/effective-roles",
            "roles",
            credentials,
            _checkpoint_query(params),
        )

    def _list_user_role_source_groups(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = {"role_id": str(_required(params, "role_id"))}
        query.update(_checkpoint_query(params))
        return self._get_list(
            f"/users/{user_id}/effective-roles/sources/groups",
            "groups",
            credentials,
            query,
        )

    def _list_user_effective_permissions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = {
            "resource_server_identifier": str(
                _required(params, "resource_server_identifier")
            )
        }
        query.update(_checkpoint_query(params))
        return self._get_list(
            f"/users/{user_id}/effective-permissions",
            "permissions",
            credentials,
            query,
        )

    def _list_user_permission_source_roles(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        query = {
            "resource_server_identifier": str(
                _required(params, "resource_server_identifier")
            ),
            "permission_name": str(_required(params, "permission_name")),
        }
        query.update(_checkpoint_query(params))
        return self._get_list(
            f"/users/{user_id}/effective-permissions/sources/effective-roles",
            "roles",
            credentials,
            query,
        )

    def _list_user_connected_accounts(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        if params.get("take") is not None:
            query["take"] = str(_clamp(params["take"], 1, 20))
        return self._get_list(
            f"/users/{user_id}/connected-accounts",
            "connected_accounts",
            credentials,
            query,
        )

    def _list_user_consent_signing_keys(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        payload = self._call(
            "GET", f"/users/{user_id}/consent-signing-keys", credentials
        )
        return {"keys": payload if isinstance(payload, list) else []}

    def _get_user_consent_signing_key(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        kid = _seg(params, "kid")
        payload = self._call(
            "GET", f"/users/{user_id}/consent-signing-keys/{kid}", credentials
        )
        return {"key": payload}

    def _delete_user_consent_signing_key(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        kid = _seg(params, "kid")
        self._call(
            "DELETE", f"/users/{user_id}/consent-signing-keys/{kid}", credentials
        )
        return {"deleted": True, "user_id": params["user_id"], "kid": params["kid"]}

    def _create_user_authentication_method(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        method_type = _required(params, "type")
        if method_type not in _AUTH_METHOD_CREATE_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                "type must be one of " + ", ".join(_AUTH_METHOD_CREATE_TYPES),
            )
        body: dict[str, Any] = {"type": method_type}
        _copy(body, params, _AUTH_METHOD_STRING_FIELDS)
        _copy(body, params, ("transports",), list)
        _copy(body, params, ("credential_backed_up",), bool)
        payload = self._call(
            "POST",
            f"/users/{user_id}/authentication-methods",
            credentials,
            json=body,
        )
        return {"authentication_method": _scrub_authentication_method(payload)}

    def _update_user_authentication_method(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        method_id = _seg(params, "authentication_method_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name", "preferred_authentication_method"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_user_authentication_method requires name or "
                "preferred_authentication_method",
            )
        payload = self._call(
            "PATCH",
            f"/users/{user_id}/authentication-methods/{method_id}",
            credentials,
            json=body,
        )
        return {"authentication_method": _scrub_authentication_method(payload)}

    def _replace_user_authentication_methods(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        if "authentication_methods" not in params:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: authentication_methods"
            )
        methods = []
        for item in _list_param(params, "authentication_methods"):
            if not isinstance(item, dict) or item.get("type") not in (
                "phone",
                "email",
                "totp",
            ):
                raise ExecutionError(
                    BAD_REQUEST,
                    "each authentication method needs type phone, email or totp",
                )
            method: dict[str, Any] = {"type": item["type"]}
            _copy(
                method,
                item,
                (
                    "name",
                    "phone_number",
                    "email",
                    "totp_secret",
                    "preferred_authentication_method",
                ),
            )
            methods.append(method)
        payload = self._call(
            "PUT",
            f"/users/{user_id}/authentication-methods",
            credentials,
            json=methods,
        )
        items = payload if isinstance(payload, list) else []
        return {
            "authentication_methods": [_scrub_authentication_method(m) for m in items]
        }

    # -- Session and refresh token metadata ----------------------------------

    def _update_session(self, params: dict, credentials: dict) -> dict:
        session_id = _seg(params, "session_id")
        body = {"session_metadata": _metadata_param(params, "session_metadata")}
        payload = self._call("PATCH", f"/sessions/{session_id}", credentials, json=body)
        return {"session": payload}

    def _update_refresh_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "refresh_token_id")
        body = {
            "refresh_token_metadata": _metadata_param(params, "refresh_token_metadata")
        }
        payload = self._call(
            "PATCH", f"/refresh-tokens/{token_id}", credentials, json=body
        )
        return {"refresh_token": payload}

    # -- Search --------------------------------------------------------------

    def _search_clients(self, params: dict, credentials: dict) -> dict:
        return self._get_list(
            "/clients/search",
            "clients",
            credentials,
            _search_query(params, ("name", "updated_at")),
            _scrub_client,
        )

    def _search_client_grants(self, params: dict, credentials: dict) -> dict:
        return self._get_list(
            "/client-grants/search",
            "client_grants",
            credentials,
            _search_query(params, ("audience", "updated_at")),
        )

    def _search_resource_servers(self, params: dict, credentials: dict) -> dict:
        return self._get_list(
            "/resource-servers/search",
            "resource_servers",
            credentials,
            _search_query(params, ("identifier", "name", "updated_at")),
            _scrub_resource_server,
        )

    # -- Organization search, client grants and clients ----------------------

    def _search_organizations(self, params: dict, credentials: dict) -> dict:
        return self._get_list(
            "/organizations/search",
            "organizations",
            credentials,
            _search_query(params, ("name", "display_name", "created_at")),
        )

    def _list_organization_client_grants(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query: dict[str, Any] = dict(_paging_query(params))
        for key in ("audience", "client_id"):
            if params.get(key):
                query[key] = str(params[key])
        if params.get("grant_ids") is not None:
            query["grant_ids"] = _str_list(params, "grant_ids")
        return self._get_list(
            f"/organizations/{org_id}/client-grants",
            "client_grants",
            credentials,
            query,
        )

    def _add_organization_client_grant(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        body = {"grant_id": str(_required(params, "client_grant_id"))}
        payload = self._call(
            "POST", f"/organizations/{org_id}/client-grants", credentials, json=body
        )
        return {"client_grant": payload}

    def _remove_organization_client_grant(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        grant_id = _seg(params, "client_grant_id")
        self._call(
            "DELETE", f"/organizations/{org_id}/client-grants/{grant_id}", credentials
        )
        return {
            "removed": True,
            "organization_id": params["organization_id"],
            "client_grant_id": params["client_grant_id"],
        }

    def _list_organization_clients(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        return self._get_list(
            f"/organizations/{org_id}/clients", "clients", credentials, query
        )

    def _get_organization_client(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        client_id = _seg(params, "client_id")
        payload = self._call(
            "GET", f"/organizations/{org_id}/clients/{client_id}", credentials
        )
        return {"organization_client": payload}

    def _add_organization_clients(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        clients = []
        for item in _non_empty_list(params, "clients"):
            if not isinstance(item, dict) or not item.get("client_id"):
                raise ExecutionError(BAD_REQUEST, "each client needs a client_id")
            clients.append(
                {
                    "client_id": str(item["client_id"]),
                    "use_for_member_access": bool(
                        item.get("use_for_member_access", False)
                    ),
                }
            )
        payload = self._call(
            "POST",
            f"/organizations/{org_id}/clients",
            credentials,
            json={"clients": clients},
        )
        return {"organization_clients": payload if isinstance(payload, list) else []}

    def _update_organization_client(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        client_id = _seg(params, "client_id")
        if params.get("use_for_member_access") is None:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: use_for_member_access"
            )
        payload = self._call(
            "PATCH",
            f"/organizations/{org_id}/clients/{client_id}",
            credentials,
            json={"use_for_member_access": bool(params["use_for_member_access"])},
        )
        return {"organization_client": payload}

    def _remove_organization_clients(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        body = {"clients": _str_list(params, "clients")}
        self._call("DELETE", f"/organizations/{org_id}/clients", credentials, json=body)
        return {"removed": True, "organization_id": params["organization_id"], **body}

    # -- Organization connection configs -------------------------------------

    def _list_organization_connection_configs(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        query = _paging_query(params)
        if params.get("is_enabled") is not None:
            query["is_enabled"] = "true" if params["is_enabled"] else "false"
        return self._get_list(
            f"/organizations/{org_id}/connections", "connections", credentials, query
        )

    def _get_organization_connection_config(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/connections/{connection_id}",
            credentials,
        )
        return {"connection": payload}

    def _add_organization_connection_config(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        body: dict[str, Any] = {
            "connection_id": str(_required(params, "connection_id"))
        }
        _org_connection_config_body(body, params)
        payload = self._call(
            "POST", f"/organizations/{org_id}/connections", credentials, json=body
        )
        return {"connection": payload}

    def _update_organization_connection_config(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        connection_id = _seg(params, "connection_id")
        body: dict[str, Any] = {}
        _org_connection_config_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_organization_connection_config requires at least one setting",
            )
        payload = self._call(
            "PATCH",
            f"/organizations/{org_id}/connections/{connection_id}",
            credentials,
            json=body,
        )
        return {"connection": payload}

    def _delete_organization_connection_config(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        connection_id = _seg(params, "connection_id")
        self._call(
            "DELETE",
            f"/organizations/{org_id}/connections/{connection_id}",
            credentials,
        )
        return {
            "deleted": True,
            "organization_id": params["organization_id"],
            "connection_id": params["connection_id"],
        }

    # -- Organization discovery domains --------------------------------------

    def _list_organization_discovery_domains(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        return self._get_list(
            f"/organizations/{org_id}/discovery-domains", "domains", credentials, query
        )

    def _get_organization_discovery_domain(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        domain_id = _seg(params, "discovery_domain_id")
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/discovery-domains/{domain_id}",
            credentials,
        )
        return {"discovery_domain": payload}

    def _get_organization_discovery_domain_by_name(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        domain = _seg(params, "domain")
        payload = self._call(
            "GET",
            f"/organizations/{org_id}/discovery-domains/name/{domain}",
            credentials,
        )
        return {"discovery_domain": payload}

    def _create_organization_discovery_domain(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        body: dict[str, Any] = {"domain": str(_required(params, "domain"))}
        _discovery_domain_body(body, params)
        payload = self._call(
            "POST",
            f"/organizations/{org_id}/discovery-domains",
            credentials,
            json=body,
        )
        return {"discovery_domain": payload}

    def _update_organization_discovery_domain(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        domain_id = _seg(params, "discovery_domain_id")
        body: dict[str, Any] = {}
        _discovery_domain_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_organization_discovery_domain requires status or "
                "use_for_organization_discovery",
            )
        payload = self._call(
            "PATCH",
            f"/organizations/{org_id}/discovery-domains/{domain_id}",
            credentials,
            json=body,
        )
        return {"discovery_domain": payload}

    def _delete_organization_discovery_domain(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        domain_id = _seg(params, "discovery_domain_id")
        self._call(
            "DELETE",
            f"/organizations/{org_id}/discovery-domains/{domain_id}",
            credentials,
        )
        return {
            "deleted": True,
            "organization_id": params["organization_id"],
            "discovery_domain_id": params["discovery_domain_id"],
        }

    # -- Organization roles and groups ---------------------------------------

    def _list_organization_member_effective_roles(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        user_id = _seg(params, "user_id")
        return self._get_list(
            f"/organizations/{org_id}/members/{user_id}/effective-roles",
            "roles",
            credentials,
            _checkpoint_query(params),
        )

    def _list_organization_member_role_source_groups(
        self, params: dict, credentials: dict
    ) -> dict:
        org_id = _seg(params, "organization_id")
        user_id = _seg(params, "user_id")
        query = {"role_id": str(_required(params, "role_id"))}
        query.update(_checkpoint_query(params))
        return self._get_list(
            f"/organizations/{org_id}/members/{user_id}/effective-roles/sources/groups",
            "groups",
            credentials,
            query,
        )

    def _list_organization_role_members(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        role_id = _seg(params, "role_id")
        query = _checkpoint_query(params)
        query.update(_fields_query(params))
        return self._get_list(
            f"/organizations/{org_id}/roles/{role_id}/members",
            "members",
            credentials,
            query,
        )

    def _list_organization_groups(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        return self._get_list(
            f"/organizations/{org_id}/groups",
            "groups",
            credentials,
            _checkpoint_query(params),
        )

    def _list_organization_group_roles(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        group_id = _seg(params, "group_id")
        return self._get_list(
            f"/organizations/{org_id}/groups/{group_id}/roles",
            "roles",
            credentials,
            _checkpoint_query(params),
        )

    def _assign_organization_group_roles(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        group_id = _seg(params, "group_id")
        body = {"roles": _str_list(params, "roles")}
        self._call(
            "POST",
            f"/organizations/{org_id}/groups/{group_id}/roles",
            credentials,
            json=body,
        )
        return {
            "assigned": True,
            "organization_id": params["organization_id"],
            "group_id": params["group_id"],
            **body,
        }

    def _remove_organization_group_roles(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        group_id = _seg(params, "group_id")
        body = {"roles": _str_list(params, "roles")}
        self._call(
            "DELETE",
            f"/organizations/{org_id}/groups/{group_id}/roles",
            credentials,
            json=body,
        )
        return {
            "removed": True,
            "organization_id": params["organization_id"],
            "group_id": params["group_id"],
            **body,
        }

    def _list_organization_role_groups(self, params: dict, credentials: dict) -> dict:
        org_id = _seg(params, "organization_id")
        role_id = _seg(params, "role_id")
        return self._get_list(
            f"/organizations/{org_id}/roles/{role_id}/groups",
            "groups",
            credentials,
            _checkpoint_query(params),
        )

    # -- Connection lifecycle, clients and keys ------------------------------

    def _delete_connection(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        self._call("DELETE", f"/connections/{connection_id}", credentials)
        return {"deleted": True, "connection_id": params["connection_id"]}

    def _get_connection_status(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        try:
            self._call("GET", f"/connections/{connection_id}/status", credentials)
        except ExecutionError as exc:
            if exc.code != NOT_FOUND:
                raise
            return {
                "connection_id": params["connection_id"],
                "online": False,
                "message": exc.message,
            }
        return {"connection_id": params["connection_id"], "online": True}

    def _list_connection_clients(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        return self._get_list(
            f"/connections/{connection_id}/clients", "clients", credentials, query
        )

    def _update_connection_clients(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        changes = []
        for item in _non_empty_list(params, "clients"):
            if (
                not isinstance(item, dict)
                or not item.get("client_id")
                or not isinstance(item.get("status"), bool)
            ):
                raise ExecutionError(
                    BAD_REQUEST, "each client needs client_id and a boolean status"
                )
            changes.append(
                {"client_id": str(item["client_id"]), "status": item["status"]}
            )
        self._call(
            "PATCH",
            f"/connections/{connection_id}/clients",
            credentials,
            json=changes,
        )
        return {
            "updated": True,
            "connection_id": params["connection_id"],
            "clients": changes,
        }

    def _delete_connection_user_by_email(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        email = str(_required(params, "email"))
        self._call(
            "DELETE",
            f"/connections/{connection_id}/users",
            credentials,
            params={"email": email},
        )
        return {
            "deleted": True,
            "connection_id": params["connection_id"],
            "email": email,
        }

    def _list_connection_keys(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call("GET", f"/connections/{connection_id}/keys", credentials)
        return {"keys": payload if isinstance(payload, list) else []}

    def _create_connection_keys(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "POST",
            f"/connections/{connection_id}/keys",
            credentials,
            json=_signing_alg_body(params),
        )
        return {"keys": payload if isinstance(payload, list) else []}

    def _rotate_connection_keys(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "POST",
            f"/connections/{connection_id}/keys/rotate",
            credentials,
            json=_signing_alg_body(params),
        )
        return {"rotated": True, "key": payload}

    # -- SCIM ----------------------------------------------------------------

    def _list_scim_configurations(self, params: dict, credentials: dict) -> dict:
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        return self._get_list(
            "/connections-scim-configurations",
            "scim_configurations",
            credentials,
            query,
        )

    def _get_scim_configuration(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "GET", f"/connections/{connection_id}/scim-configuration", credentials
        )
        return {"scim_configuration": payload}

    def _create_scim_configuration(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("user_id_attribute",))
        if params.get("mapping") is not None:
            body["mapping"] = _attribute_mapping(params, "scim")
        payload = self._call(
            "POST",
            f"/connections/{connection_id}/scim-configuration",
            credentials,
            json=body,
        )
        return {"scim_configuration": payload}

    def _update_scim_configuration(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        body = {
            "user_id_attribute": str(_required(params, "user_id_attribute")),
            "mapping": _attribute_mapping(params, "scim"),
        }
        payload = self._call(
            "PATCH",
            f"/connections/{connection_id}/scim-configuration",
            credentials,
            json=body,
        )
        return {"scim_configuration": payload}

    def _delete_scim_configuration(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        self._call(
            "DELETE", f"/connections/{connection_id}/scim-configuration", credentials
        )
        return {"deleted": True, "connection_id": params["connection_id"]}

    def _get_scim_default_mapping(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "GET",
            f"/connections/{connection_id}/scim-configuration/default-mapping",
            credentials,
        )
        mapping = payload.get("mapping") if isinstance(payload, dict) else None
        return {"mapping": mapping if isinstance(mapping, list) else []}

    def _list_scim_tokens(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "GET",
            f"/connections/{connection_id}/scim-configuration/tokens",
            credentials,
        )
        items = payload if isinstance(payload, list) else []
        return {"tokens": [_scrub_scim_token(t) for t in items]}

    def _delete_scim_token(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        token_id = _seg(params, "token_id")
        self._call(
            "DELETE",
            f"/connections/{connection_id}/scim-configuration/tokens/{token_id}",
            credentials,
        )
        return {
            "deleted": True,
            "connection_id": params["connection_id"],
            "token_id": params["token_id"],
        }

    # -- Directory provisioning ----------------------------------------------

    def _list_directory_provisionings(self, params: dict, credentials: dict) -> dict:
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        return self._get_list(
            "/connections-directory-provisionings",
            "directory_provisionings",
            credentials,
            query,
        )

    def _get_directory_provisioning(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "GET", f"/connections/{connection_id}/directory-provisioning", credentials
        )
        return {"directory_provisioning": payload}

    def _create_directory_provisioning(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        body = _directory_provisioning_body(params)
        payload = self._call(
            "POST",
            f"/connections/{connection_id}/directory-provisioning",
            credentials,
            json=body,
        )
        return {"directory_provisioning": payload}

    def _update_directory_provisioning(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        body = _directory_provisioning_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_directory_provisioning requires at least one field"
            )
        payload = self._call(
            "PATCH",
            f"/connections/{connection_id}/directory-provisioning",
            credentials,
            json=body,
        )
        return {"directory_provisioning": payload}

    def _delete_directory_provisioning(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        self._call(
            "DELETE",
            f"/connections/{connection_id}/directory-provisioning",
            credentials,
        )
        return {"deleted": True, "connection_id": params["connection_id"]}

    def _get_directory_provisioning_default_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "GET",
            f"/connections/{connection_id}/directory-provisioning/default-mapping",
            credentials,
        )
        mapping = payload.get("mapping") if isinstance(payload, dict) else None
        return {"mapping": mapping if isinstance(mapping, list) else []}

    def _list_synchronized_groups(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        if params.get("q"):
            query["q"] = str(params["q"])
        return self._get_list(
            f"/connections/{connection_id}/directory-provisioning/synchronized-groups",
            "groups",
            credentials,
            query,
        )

    def _add_synchronized_groups(self, params: dict, credentials: dict) -> dict:
        return self._write_synchronized_groups("POST", params, credentials)

    def _replace_synchronized_groups(self, params: dict, credentials: dict) -> dict:
        return self._write_synchronized_groups("PUT", params, credentials)

    def _remove_synchronized_groups(self, params: dict, credentials: dict) -> dict:
        return self._write_synchronized_groups("DELETE", params, credentials)

    def _write_synchronized_groups(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        connection_id = _seg(params, "connection_id")
        groups = []
        for item in _non_empty_list(params, "groups"):
            if not isinstance(item, dict) or not item.get("id"):
                raise ExecutionError(BAD_REQUEST, "each group needs an id")
            group = {"id": str(item["id"])}
            _copy(group, item, ("name", "email"))
            if item.get("direct_members_count") is not None:
                group["direct_members_count"] = int(item["direct_members_count"])
            groups.append(group)
        self._call(
            method,
            f"/connections/{connection_id}/directory-provisioning/synchronized-groups",
            credentials,
            json={"groups": groups},
        )
        return {
            "updated": True,
            "connection_id": params["connection_id"],
            "groups": [g["id"] for g in groups],
        }

    def _start_directory_synchronization(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "connection_id")
        payload = self._call(
            "POST",
            f"/connections/{connection_id}/directory-provisioning/synchronizations",
            credentials,
        )
        return {"synchronization": payload}

    # -- Signing keys --------------------------------------------------------

    def _list_signing_keys(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/keys/signing", credentials)
        return {"keys": payload if isinstance(payload, list) else []}

    def _get_signing_key(self, params: dict, credentials: dict) -> dict:
        kid = _seg(params, "kid")
        return {"key": self._call("GET", f"/keys/signing/{kid}", credentials)}

    def _rotate_signing_key(self, params: dict, credentials: dict) -> dict:
        payload = self._call("POST", "/keys/signing/rotate", credentials)
        return {"rotated": True, "key": payload}

    def _revoke_signing_key(self, params: dict, credentials: dict) -> dict:
        kid = _seg(params, "kid")
        payload = self._call("PUT", f"/keys/signing/{kid}/revoke", credentials)
        return {"revoked": True, "key": payload}

    def _get_custom_signing_keys(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/keys/custom-signing", credentials)
        keys = payload.get("keys") if isinstance(payload, dict) else None
        return {"keys": keys if isinstance(keys, list) else []}

    def _set_custom_signing_keys(self, params: dict, credentials: dict) -> dict:
        keys = []
        for item in _non_empty_list(params, "keys"):
            if not isinstance(item, dict) or item.get("kty") not in ("EC", "RSA"):
                raise ExecutionError(BAD_REQUEST, "each key needs kty EC or RSA")
            if any(k in item for k in _JWK_PRIVATE_FIELDS):
                raise ExecutionError(
                    BAD_REQUEST, "custom signing keys must be public JWKs"
                )
            keys.append({k: v for k, v in item.items() if k in _JWK_PUBLIC_FIELDS})
        payload = self._call(
            "PUT", "/keys/custom-signing", credentials, json={"keys": keys}
        )
        result = payload.get("keys") if isinstance(payload, dict) else None
        return {"keys": result if isinstance(result, list) else []}

    def _delete_custom_signing_keys(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", "/keys/custom-signing", credentials)
        return {"deleted": True}

    # -- Encryption keys -----------------------------------------------------

    def _list_encryption_keys(self, params: dict, credentials: dict) -> dict:
        return self._get_list(
            "/keys/encryption", "keys", credentials, _paging_query(params)
        )

    def _get_encryption_key(self, params: dict, credentials: dict) -> dict:
        kid = _seg(params, "kid")
        return {"key": self._call("GET", f"/keys/encryption/{kid}", credentials)}

    def _create_encryption_key(self, params: dict, credentials: dict) -> dict:
        key_type = _required(params, "type")
        if key_type not in ("customer-provided-root-key", "tenant-encryption-key"):
            raise ExecutionError(
                BAD_REQUEST,
                "type must be customer-provided-root-key or tenant-encryption-key",
            )
        payload = self._call(
            "POST", "/keys/encryption", credentials, json={"type": key_type}
        )
        return {"key": payload}

    def _import_encryption_key(self, params: dict, credentials: dict) -> dict:
        kid = _seg(params, "kid")
        body = {"wrapped_key": str(_required(params, "wrapped_key"))}
        payload = self._call("POST", f"/keys/encryption/{kid}", credentials, json=body)
        return {"key": payload}

    def _delete_encryption_key(self, params: dict, credentials: dict) -> dict:
        kid = _seg(params, "kid")
        self._call("DELETE", f"/keys/encryption/{kid}", credentials)
        return {"deleted": True, "kid": params["kid"]}

    def _create_encryption_wrapping_key(self, params: dict, credentials: dict) -> dict:
        kid = _seg(params, "kid")
        payload = self._call(
            "POST", f"/keys/encryption/{kid}/wrapping-key", credentials
        )
        return {"wrapping_key": payload}

    def _rekey_encryption_keys(self, params: dict, credentials: dict) -> dict:
        self._call("POST", "/keys/encryption/rekey", credentials)
        return {"rekeyed": True}

    # -- Network ACL keys ----------------------------------------------------

    def _list_network_acl_keys(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/keys/network-acls", credentials)
        keys = payload.get("keys") if isinstance(payload, dict) else payload
        return {"keys": keys if isinstance(keys, list) else []}

    def _get_network_acl_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "network_acl_key_id")
        return {"key": self._call("GET", f"/keys/network-acls/{key_id}", credentials)}

    def _create_network_acl_key(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": str(_required(params, "name")),
            "alg": str(params.get("alg") or "hmac-sha256"),
            "value": str(_required(params, "value")),
        }
        if body["alg"] != "hmac-sha256":
            raise ExecutionError(BAD_REQUEST, "alg must be hmac-sha256")
        payload = self._call("POST", "/keys/network-acls", credentials, json=body)
        # value is the HMAC secret; Auth0 should not echo it but never return it.
        return {"key": scrub.drop(payload, ["value"])}

    def _delete_network_acl_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "network_acl_key_id")
        self._call("DELETE", f"/keys/network-acls/{key_id}", credentials)
        return {"deleted": True, "network_acl_key_id": params["network_acl_key_id"]}

    # -- Network ACLs --------------------------------------------------------

    def _list_network_acls(self, params: dict, credentials: dict) -> dict:
        return self._get_list(
            "/network-acls", "network_acls", credentials, _paging_query(params)
        )

    def _get_network_acl(self, params: dict, credentials: dict) -> dict:
        acl_id = _seg(params, "network_acl_id")
        return {
            "network_acl": self._call("GET", f"/network-acls/{acl_id}", credentials)
        }

    def _create_network_acl(self, params: dict, credentials: dict) -> dict:
        body = _network_acl_body(params, full=True)
        payload = self._call("POST", "/network-acls", credentials, json=body)
        return {"network_acl": payload}

    def _replace_network_acl(self, params: dict, credentials: dict) -> dict:
        acl_id = _seg(params, "network_acl_id")
        body = _network_acl_body(params, full=True)
        payload = self._call("PUT", f"/network-acls/{acl_id}", credentials, json=body)
        return {"network_acl": payload}

    def _update_network_acl(self, params: dict, credentials: dict) -> dict:
        acl_id = _seg(params, "network_acl_id")
        body = _network_acl_body(params, full=False)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_network_acl requires at least one field"
            )
        payload = self._call("PATCH", f"/network-acls/{acl_id}", credentials, json=body)
        return {"network_acl": payload}

    def _delete_network_acl(self, params: dict, credentials: dict) -> dict:
        acl_id = _seg(params, "network_acl_id")
        self._call("DELETE", f"/network-acls/{acl_id}", credentials)
        return {"deleted": True, "network_acl_id": params["network_acl_id"]}

    # -- Log streams ---------------------------------------------------------

    def _list_log_streams(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/log-streams", credentials)
        items = payload if isinstance(payload, list) else []
        return {"log_streams": [_scrub_log_stream(s) for s in items]}

    def _get_log_stream(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "log_stream_id")
        payload = self._call("GET", f"/log-streams/{stream_id}", credentials)
        return {"log_stream": _scrub_log_stream(payload)}

    def _create_log_stream(self, params: dict, credentials: dict) -> dict:
        stream_type = _required(params, "type")
        if stream_type not in _LOG_STREAM_TYPES:
            raise ExecutionError(
                BAD_REQUEST, "type must be one of " + ", ".join(_LOG_STREAM_TYPES)
            )
        if not isinstance(params.get("sink"), dict):
            raise ExecutionError(BAD_REQUEST, "sink must be an object")
        body: dict[str, Any] = {"type": stream_type}
        _log_stream_body(body, params)
        _copy(body, params, ("startFrom",))
        payload = self._call("POST", "/log-streams", credentials, json=body)
        return {"log_stream": _scrub_log_stream(payload)}

    def _update_log_stream(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "log_stream_id")
        body: dict[str, Any] = {}
        _log_stream_body(body, params)
        status = params.get("status")
        if status is not None:
            if status not in ("active", "paused", "suspended"):
                raise ExecutionError(
                    BAD_REQUEST, "status must be active, paused or suspended"
                )
            body["status"] = status
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_log_stream requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/log-streams/{stream_id}", credentials, json=body
        )
        return {"log_stream": _scrub_log_stream(payload)}

    def _delete_log_stream(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "log_stream_id")
        self._call("DELETE", f"/log-streams/{stream_id}", credentials)
        return {"deleted": True, "log_stream_id": params["log_stream_id"]}

    # -- Custom domains ------------------------------------------------------

    def _list_custom_domains(self, params: dict, credentials: dict) -> dict:
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        query.update(_fields_query(params))
        if params.get("q"):
            query["q"] = str(params["q"])
        if params.get("sort"):
            if params["sort"] != "domain:1":
                raise ExecutionError(BAD_REQUEST, "sort must be domain:1")
            query["sort"] = "domain:1"
        return self._get_list(
            "/custom-domains",
            "custom_domains",
            credentials,
            query,
            _scrub_custom_domain,
        )

    def _get_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "custom_domain_id")
        payload = self._call("GET", f"/custom-domains/{domain_id}", credentials)
        return {"custom_domain": _scrub_custom_domain(payload)}

    def _get_default_custom_domain(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/custom-domains/default", credentials)
        return {"custom_domain": _scrub_custom_domain(payload)}

    def _create_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_type = _required(params, "type")
        if domain_type not in ("auth0_managed_certs", "self_managed_certs"):
            raise ExecutionError(
                BAD_REQUEST, "type must be auth0_managed_certs or self_managed_certs"
            )
        body: dict[str, Any] = {
            "domain": str(_required(params, "domain")),
            "type": domain_type,
        }
        _copy(body, params, ("verification_method",))
        _custom_domain_body(body, params)
        payload = self._call("POST", "/custom-domains", credentials, json=body)
        return {"custom_domain": _scrub_custom_domain(payload)}

    def _update_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "custom_domain_id")
        body: dict[str, Any] = {}
        _custom_domain_body(body, params)
        if (
            "relying_party_identifier" in params
            and params["relying_party_identifier"] is None
        ):
            body["relying_party_identifier"] = None
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_custom_domain requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/custom-domains/{domain_id}", credentials, json=body
        )
        return {"custom_domain": _scrub_custom_domain(payload)}

    def _set_default_custom_domain(self, params: dict, credentials: dict) -> dict:
        body = {"domain": str(_required(params, "domain"))}
        payload = self._call("PATCH", "/custom-domains/default", credentials, json=body)
        return {"custom_domain": _scrub_custom_domain(payload)}

    def _delete_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "custom_domain_id")
        self._call("DELETE", f"/custom-domains/{domain_id}", credentials)
        return {"deleted": True, "custom_domain_id": params["custom_domain_id"]}

    def _test_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "custom_domain_id")
        payload = self._call("POST", f"/custom-domains/{domain_id}/test", credentials)
        return {"result": payload}

    def _verify_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "custom_domain_id")
        payload = self._call("POST", f"/custom-domains/{domain_id}/verify", credentials)
        return {"custom_domain": _scrub_custom_domain(payload)}

    # -- Email provider and templates ----------------------------------------

    def _get_email_provider(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            "GET", "/emails/provider", credentials, params=_fields_query(params) or None
        )
        return {"email_provider": _scrub_email_provider(payload)}

    def _configure_email_provider(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _email_provider_name(params, required=True)}
        if not isinstance(params.get("credentials"), dict):
            raise ExecutionError(BAD_REQUEST, "credentials must be an object")
        _email_provider_body(body, params)
        payload = self._call("POST", "/emails/provider", credentials, json=body)
        return {"email_provider": _scrub_email_provider(payload)}

    def _update_email_provider(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("name") is not None:
            body["name"] = _email_provider_name(params, required=False)
        _email_provider_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_email_provider requires at least one field"
            )
        payload = self._call("PATCH", "/emails/provider", credentials, json=body)
        return {"email_provider": _scrub_email_provider(payload)}

    def _delete_email_provider(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", "/emails/provider", credentials)
        return {"deleted": True}

    def _get_email_template(self, params: dict, credentials: dict) -> dict:
        name = _email_template_name(params)
        payload = self._call("GET", f"/email-templates/{name}", credentials)
        return {"email_template": payload}

    def _create_email_template(self, params: dict, credentials: dict) -> dict:
        name = _email_template_name(params)
        body = _email_template_body(params, full=True)
        payload = self._call(
            "POST", "/email-templates", credentials, json={"template": name, **body}
        )
        return {"email_template": payload}

    def _update_email_template(self, params: dict, credentials: dict) -> dict:
        name = _email_template_name(params)
        body = _email_template_body(params, full=False)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_email_template requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/email-templates/{name}", credentials, json=body
        )
        return {"email_template": payload}

    def _replace_email_template(self, params: dict, credentials: dict) -> dict:
        name = _email_template_name(params)
        body = _email_template_body(params, full=True)
        payload = self._call(
            "PUT",
            f"/email-templates/{name}",
            credentials,
            json={"template": name, **body},
        )
        return {"email_template": payload}

    # -- Tenant settings -----------------------------------------------------

    def _get_tenant_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            "GET",
            "/tenants/settings",
            credentials,
            params=_fields_query(params) or None,
        )
        return {"settings": payload}

    def _update_tenant_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, _TENANT_STRING_FIELDS)
        _copy(body, params, _TENANT_LIST_FIELDS, list)
        _copy(body, params, _TENANT_BOOL_FIELDS, bool)
        _copy(body, params, _TENANT_OBJECT_FIELDS, dict)
        for key in _TENANT_DURATION_FIELDS:
            if params.get(key) is not None:
                body[key] = max(1, int(params[key]))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_tenant_settings requires at least one setting"
            )
        payload = self._call("PATCH", "/tenants/settings", credentials, json=body)
        return {"settings": payload}

    # -- Prompts -------------------------------------------------------------

    def _get_prompt_settings(self, params: dict, credentials: dict) -> dict:
        return {"settings": self._call("GET", "/prompts", credentials)}

    def _update_prompt_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        experience = params.get("universal_login_experience")
        if experience is not None:
            if experience not in ("new", "classic"):
                raise ExecutionError(
                    BAD_REQUEST, "universal_login_experience must be new or classic"
                )
            body["universal_login_experience"] = experience
        _copy(
            body,
            params,
            ("identifier_first", "webauthn_platform_first_factor"),
            bool,
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_prompt_settings requires at least one setting"
            )
        return {"settings": self._call("PATCH", "/prompts", credentials, json=body)}

    def _get_prompt_custom_text(self, params: dict, credentials: dict) -> dict:
        prompt = _slug(params, "prompt")
        language = _language(params)
        payload = self._call(
            "GET", f"/prompts/{prompt}/custom-text/{language}", credentials
        )
        return {"prompt": prompt, "language": language, "custom_text": payload}

    def _set_prompt_custom_text(self, params: dict, credentials: dict) -> dict:
        prompt = _slug(params, "prompt")
        language = _language(params)
        custom_text = params.get("custom_text")
        if not isinstance(custom_text, dict):
            raise ExecutionError(BAD_REQUEST, "custom_text must be an object")
        self._call(
            "PUT",
            f"/prompts/{prompt}/custom-text/{language}",
            credentials,
            json=custom_text,
        )
        return {"updated": True, "prompt": prompt, "language": language}

    def _get_prompt_partials(self, params: dict, credentials: dict) -> dict:
        prompt = _slug(params, "prompt")
        payload = self._call("GET", f"/prompts/{prompt}/partials", credentials)
        return {"prompt": prompt, "partials": payload}

    def _set_prompt_partials(self, params: dict, credentials: dict) -> dict:
        prompt = _slug(params, "prompt")
        partials = params.get("partials")
        if not isinstance(partials, dict):
            raise ExecutionError(BAD_REQUEST, "partials must be an object")
        payload = self._call(
            "PUT", f"/prompts/{prompt}/partials", credentials, json=partials
        )
        return {"prompt": prompt, "partials": payload}

    def _list_prompt_renderings(self, params: dict, credentials: dict) -> dict:
        query = _paging_query(params)
        query.update(_fields_query(params))
        for key in ("prompt", "screen"):
            if params.get(key):
                query[key] = _slug(params, key)
        if params.get("rendering_mode") is not None:
            query["rendering_mode"] = _rendering_mode(params)
        return self._get_list("/prompts/rendering", "configs", credentials, query)

    def _update_prompt_renderings(self, params: dict, credentials: dict) -> dict:
        configs = []
        for item in _non_empty_list(params, "configs"):
            if not isinstance(item, dict):
                raise ExecutionError(BAD_REQUEST, "each config must be an object")
            config = {"prompt": _slug(item, "prompt"), "screen": _slug(item, "screen")}
            config.update(_rendering_body(item))
            configs.append(config)
        payload = self._call(
            "PATCH", "/prompts/rendering", credentials, json={"configs": configs}
        )
        result = payload.get("configs") if isinstance(payload, dict) else None
        return {"configs": result if isinstance(result, list) else []}

    def _get_prompt_screen_rendering(self, params: dict, credentials: dict) -> dict:
        prompt = _slug(params, "prompt")
        screen = _slug(params, "screen")
        payload = self._call(
            "GET", f"/prompts/{prompt}/screen/{screen}/rendering", credentials
        )
        return {"rendering": payload}

    def _update_prompt_screen_rendering(self, params: dict, credentials: dict) -> dict:
        prompt = _slug(params, "prompt")
        screen = _slug(params, "screen")
        body = _rendering_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_prompt_screen_rendering requires at least one field",
            )
        payload = self._call(
            "PATCH",
            f"/prompts/{prompt}/screen/{screen}/rendering",
            credentials,
            json=body,
        )
        return {"rendering": payload}

    # -- Risk assessment and remaining attack protection ---------------------

    def _get_risk_assessment_settings(self, params: dict, credentials: dict) -> dict:
        return {
            "settings": self._call("GET", "/risk-assessments/settings", credentials)
        }

    def _update_risk_assessment_settings(self, params: dict, credentials: dict) -> dict:
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabled")
        payload = self._call(
            "PATCH",
            "/risk-assessments/settings",
            credentials,
            json={"enabled": bool(params["enabled"])},
        )
        return {"settings": payload}

    def _get_new_device_assessment(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            "GET", "/risk-assessments/settings/new-device", credentials
        )
        return {"settings": payload}

    def _update_new_device_assessment(self, params: dict, credentials: dict) -> dict:
        remember_for = _clamp(_required(params, "remember_for"), 1, 365)
        payload = self._call(
            "PATCH",
            "/risk-assessments/settings/new-device",
            credentials,
            json={"remember_for": remember_for},
        )
        return {"settings": payload}

    def _get_captcha_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/attack-protection/captcha", credentials)
        return {"settings": _scrub_captcha(payload)}

    def _update_captcha_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        provider = params.get("active_provider_id")
        if provider is not None:
            if provider not in _CAPTCHA_PROVIDERS:
                raise ExecutionError(
                    BAD_REQUEST,
                    "active_provider_id must be one of "
                    + ", ".join(_CAPTCHA_PROVIDERS),
                )
            body["active_provider_id"] = provider
        _copy(body, params, _CAPTCHA_PROVIDERS, dict)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_captcha_settings requires at least one setting"
            )
        payload = self._call(
            "PATCH", "/attack-protection/captcha", credentials, json=body
        )
        return {"settings": _scrub_captcha(payload)}

    def _get_phone_provider_protection(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            "GET", "/attack-protection/phone-provider-protection", credentials
        )
        return {"settings": payload}

    def _update_phone_provider_protection(
        self, params: dict, credentials: dict
    ) -> dict:
        backoff = _required(params, "type")
        if backoff not in ("exponential", "default"):
            raise ExecutionError(BAD_REQUEST, "type must be exponential or default")
        payload = self._call(
            "PATCH",
            "/attack-protection/phone-provider-protection",
            credentials,
            json={"type": backoff},
        )
        return {"settings": payload}

    # -- Guardian enrollments, factors and policies --------------------------

    def _get_guardian_enrollment(self, params: dict, credentials: dict) -> dict:
        enrollment_id = _seg(params, "enrollment_id")
        payload = self._call(
            "GET", f"/guardian/enrollments/{enrollment_id}", credentials
        )
        return {"enrollment": payload}

    def _delete_guardian_enrollment(self, params: dict, credentials: dict) -> dict:
        enrollment_id = _seg(params, "enrollment_id")
        self._call("DELETE", f"/guardian/enrollments/{enrollment_id}", credentials)
        return {"deleted": True, "enrollment_id": params["enrollment_id"]}

    def _create_guardian_enrollment_ticket(
        self, params: dict, credentials: dict
    ) -> dict:
        body: dict[str, Any] = {"user_id": str(_required(params, "user_id"))}
        _copy(body, params, ("email", "email_locale"))
        _copy(body, params, ("send_mail", "allow_multiple_enrollments"), bool)
        factor = params.get("factor")
        if factor is not None:
            if factor not in _ENROLLMENT_FACTORS:
                raise ExecutionError(
                    BAD_REQUEST,
                    "factor must be one of " + ", ".join(_ENROLLMENT_FACTORS),
                )
            body["factor"] = factor
        payload = self._call(
            "POST", "/guardian/enrollments/ticket", credentials, json=body
        )
        # ticket_url lets whoever holds it enroll an MFA factor as the user.
        return {"ticket": scrub.drop(payload, ["ticket_url"])}

    def _list_guardian_factors(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/guardian/factors", credentials)
        return {"factors": payload if isinstance(payload, list) else []}

    def _set_guardian_factor(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "factor")
        if name not in _GUARDIAN_FACTORS:
            raise ExecutionError(
                BAD_REQUEST, "factor must be one of " + ", ".join(_GUARDIAN_FACTORS)
            )
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabled")
        payload = self._call(
            "PUT",
            f"/guardian/factors/{name}",
            credentials,
            json={"enabled": bool(params["enabled"])},
        )
        return {"factor": name, "settings": payload}

    def _get_mfa_policies(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/guardian/policies", credentials)
        return {"policies": payload if isinstance(payload, list) else []}

    def _set_mfa_policies(self, params: dict, credentials: dict) -> dict:
        if "policies" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: policies")
        policies = [str(p) for p in _list_param(params, "policies")]
        if any(p not in ("all-applications", "confidence-score") for p in policies):
            raise ExecutionError(
                BAD_REQUEST,
                "policies may only contain all-applications or confidence-score",
            )
        payload = self._call("PUT", "/guardian/policies", credentials, json=policies)
        return {"policies": payload if isinstance(payload, list) else policies}

    def _get_guardian_settings(self, params: dict, credentials: dict) -> dict:
        return {"settings": self._call("GET", "/guardian/settings", credentials)}

    def _set_guardian_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        for key in ("display_remember_me_checkbox", "remember_me_default_value"):
            if params.get(key) is None:
                raise ExecutionError(BAD_REQUEST, f"missing required parameter: {key}")
            body[key] = bool(params[key])
        body["mfa_session_inactivity_timeout"] = _clamp(
            _required(params, "mfa_session_inactivity_timeout"), 3600, 2592000
        )
        body["mfa_session_overall_timeout"] = _clamp(
            _required(params, "mfa_session_overall_timeout"), 3600, 7776000
        )
        payload = self._call("PUT", "/guardian/settings", credentials, json=body)
        return {"settings": payload}

    # -- Guardian factor configuration ---------------------------------------

    def _guardian_get(self, path: str, credentials: dict, secret_keys=()) -> dict:
        payload = self._call("GET", f"/guardian/factors/{path}", credentials)
        return {"settings": scrub.drop(payload, secret_keys)}

    def _guardian_write(
        self, method: str, path: str, body: dict, credentials: dict, secret_keys=()
    ) -> dict:
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one setting is required")
        payload = self._call(
            method, f"/guardian/factors/{path}", credentials, json=body
        )
        return {"settings": scrub.drop(payload, secret_keys)}

    def _get_duo_settings(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get("duo/settings", credentials, _DUO_SECRETS)

    def _set_duo_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, ("ikey", "skey", "host"))
        return self._guardian_write(
            "PUT", "duo/settings", body, credentials, _DUO_SECRETS
        )

    def _update_duo_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, ("ikey", "skey", "host"))
        return self._guardian_write(
            "PATCH", "duo/settings", body, credentials, _DUO_SECRETS
        )

    def _get_email_factor_settings(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get("email/settings", credentials)

    def _set_email_factor_settings(self, params: dict, credentials: dict) -> dict:
        return self._guardian_write(
            "PUT", "email/settings", _otp_settings(params), credentials
        )

    def _get_phone_factor_settings(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get("phone/settings", credentials)

    def _set_phone_factor_settings(self, params: dict, credentials: dict) -> dict:
        return self._guardian_write(
            "PUT", "phone/settings", _otp_settings(params), credentials
        )

    def _get_phone_message_types(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get("phone/message-types", credentials)

    def _set_phone_message_types(self, params: dict, credentials: dict) -> dict:
        types = _str_list(params, "message_types")
        if any(t not in ("sms", "voice") for t in types):
            raise ExecutionError(
                BAD_REQUEST, "message_types may only contain sms or voice"
            )
        return self._guardian_write(
            "PUT", "phone/message-types", {"message_types": types}, credentials
        )

    def _get_phone_selected_provider(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get("phone/selected-provider", credentials)

    def _set_phone_selected_provider(self, params: dict, credentials: dict) -> dict:
        provider = _required(params, "provider")
        if provider not in ("auth0", "twilio", "phone-message-hook"):
            raise ExecutionError(
                BAD_REQUEST, "provider must be auth0, twilio or phone-message-hook"
            )
        return self._guardian_write(
            "PUT", "phone/selected-provider", {"provider": provider}, credentials
        )

    def _get_phone_templates(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get("phone/templates", credentials)

    def _set_phone_templates(self, params: dict, credentials: dict) -> dict:
        body = {
            "enrollment_message": str(_required(params, "enrollment_message")),
            "verification_message": str(_required(params, "verification_message")),
        }
        return self._guardian_write("PUT", "phone/templates", body, credentials)

    def _get_phone_twilio_provider(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get(
            "phone/providers/twilio", credentials, _TWILIO_SECRETS
        )

    def _set_phone_twilio_provider(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, ("from", "messaging_service_sid", "auth_token", "sid"))
        return self._guardian_write(
            "PUT", "phone/providers/twilio", body, credentials, _TWILIO_SECRETS
        )

    def _get_push_selected_provider(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get("push-notification/selected-provider", credentials)

    def _set_push_selected_provider(self, params: dict, credentials: dict) -> dict:
        provider = _required(params, "provider")
        if provider not in ("guardian", "sns", "direct"):
            raise ExecutionError(
                BAD_REQUEST, "provider must be guardian, sns or direct"
            )
        return self._guardian_write(
            "PUT",
            "push-notification/selected-provider",
            {"provider": provider},
            credentials,
        )

    def _get_push_apns_provider(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get(
            "push-notification/providers/apns", credentials, _APNS_SECRETS
        )

    def _set_push_apns_provider(self, params: dict, credentials: dict) -> dict:
        return self._guardian_write(
            "PUT",
            "push-notification/providers/apns",
            _apns_body(params),
            credentials,
            _APNS_SECRETS,
        )

    def _update_push_apns_provider(self, params: dict, credentials: dict) -> dict:
        return self._guardian_write(
            "PATCH",
            "push-notification/providers/apns",
            _apns_body(params),
            credentials,
            _APNS_SECRETS,
        )

    def _get_push_sns_provider(self, params: dict, credentials: dict) -> dict:
        return self._guardian_get(
            "push-notification/providers/sns", credentials, _SNS_SECRETS
        )

    def _set_push_sns_provider(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, _SNS_FIELDS)
        return self._guardian_write(
            "PUT", "push-notification/providers/sns", body, credentials, _SNS_SECRETS
        )

    def _update_push_sns_provider(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        _copy(body, params, _SNS_FIELDS)
        return self._guardian_write(
            "PATCH", "push-notification/providers/sns", body, credentials, _SNS_SECRETS
        )

    def _set_push_fcm_provider(self, params: dict, credentials: dict) -> dict:
        return self._write_fcm("PUT", "fcm", "server_key", params, credentials)

    def _update_push_fcm_provider(self, params: dict, credentials: dict) -> dict:
        return self._write_fcm("PATCH", "fcm", "server_key", params, credentials)

    def _set_push_fcmv1_provider(self, params: dict, credentials: dict) -> dict:
        return self._write_fcm(
            "PUT", "fcmv1", "server_credentials", params, credentials
        )

    def _update_push_fcmv1_provider(self, params: dict, credentials: dict) -> dict:
        return self._write_fcm(
            "PATCH", "fcmv1", "server_credentials", params, credentials
        )

    def _write_fcm(
        self, method: str, provider: str, key: str, params: dict, credentials: dict
    ) -> dict:
        if key not in params:
            raise ExecutionError(
                BAD_REQUEST, f"missing required parameter: {key} (null clears it)"
            )
        body = {key: None if params[key] is None else str(params[key])}
        # server_key / server_credentials authenticate Auth0 to Firebase.
        return self._guardian_write(
            method,
            f"push-notification/providers/{provider}",
            body,
            credentials,
            (key,),
        )

    # -- Actions modules -----------------------------------------------------

    def _module_list(
        self, path: str, key: str, params: dict, credentials: dict
    ) -> dict:
        query = _paging_query(params)
        query.pop("include_totals", None)
        payload = self._call("GET", path, credentials, params=query or None)
        return _paged_list(payload, key, _scrub_action_module)

    def _list_action_modules(self, params: dict, credentials: dict) -> dict:
        return self._module_list("/actions/modules", "modules", params, credentials)

    def _get_action_module(self, params: dict, credentials: dict) -> dict:
        module_id = _seg(params, "module_id")
        payload = self._call("GET", f"/actions/modules/{module_id}", credentials)
        return {"module": _scrub_action_module(payload)}

    def _create_action_module(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "code": str(_required(params, "code")),
        }
        _copy(body, params, ("api_version",))
        _copy(body, params, ("dependencies", "secrets"), list)
        _copy(body, params, ("publish",), bool)
        payload = self._call("POST", "/actions/modules", credentials, json=body)
        return {"module": _scrub_action_module(payload)}

    def _update_action_module(self, params: dict, credentials: dict) -> dict:
        module_id = _seg(params, "module_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("code",))
        _copy(body, params, ("dependencies", "secrets"), list)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_action_module requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/actions/modules/{module_id}", credentials, json=body
        )
        return {"module": _scrub_action_module(payload)}

    def _delete_action_module(self, params: dict, credentials: dict) -> dict:
        module_id = _seg(params, "module_id")
        self._call("DELETE", f"/actions/modules/{module_id}", credentials)
        return {"deleted": True, "module_id": params["module_id"]}

    def _list_action_module_actions(self, params: dict, credentials: dict) -> dict:
        module_id = _seg(params, "module_id")
        return self._module_list(
            f"/actions/modules/{module_id}/actions", "actions", params, credentials
        )

    def _list_action_module_versions(self, params: dict, credentials: dict) -> dict:
        module_id = _seg(params, "module_id")
        return self._module_list(
            f"/actions/modules/{module_id}/versions", "versions", params, credentials
        )

    def _get_action_module_version(self, params: dict, credentials: dict) -> dict:
        module_id = _seg(params, "module_id")
        version_id = _seg(params, "module_version_id")
        payload = self._call(
            "GET", f"/actions/modules/{module_id}/versions/{version_id}", credentials
        )
        return {"version": _scrub_action_module(payload)}

    def _publish_action_module(self, params: dict, credentials: dict) -> dict:
        module_id = _seg(params, "module_id")
        payload = self._call(
            "POST", f"/actions/modules/{module_id}/versions", credentials, json={}
        )
        return {"version": _scrub_action_module(payload)}

    def _rollback_action_module(self, params: dict, credentials: dict) -> dict:
        module_id = _seg(params, "module_id")
        body = {"module_version_id": str(_required(params, "module_version_id"))}
        payload = self._call(
            "POST", f"/actions/modules/{module_id}/rollback", credentials, json=body
        )
        return {"module": _scrub_action_module(payload)}

    # -- Event streams -------------------------------------------------------

    def _list_event_streams(self, params: dict, credentials: dict) -> dict:
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        payload = self._call("GET", "/event-streams", credentials, params=query or None)
        payload = payload if isinstance(payload, dict) else {}
        items = payload.get("eventStreams")
        items = items if isinstance(items, list) else []
        result: dict[str, Any] = {
            "event_streams": [_scrub_event_stream(s) for s in items]
        }
        if payload.get("next"):
            result["next"] = payload["next"]
        return result

    def _get_event_stream(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "event_stream_id")
        payload = self._call("GET", f"/event-streams/{stream_id}", credentials)
        return {"event_stream": _scrub_event_stream(payload)}

    def _create_event_stream(self, params: dict, credentials: dict) -> dict:
        if not isinstance(params.get("destination"), dict):
            raise ExecutionError(BAD_REQUEST, "destination must be an object")
        body = _event_stream_body(params)
        payload = self._call("POST", "/event-streams", credentials, json=body)
        return {"event_stream": _scrub_event_stream(payload)}

    def _update_event_stream(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "event_stream_id")
        body = _event_stream_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_event_stream requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/event-streams/{stream_id}", credentials, json=body
        )
        return {"event_stream": _scrub_event_stream(payload)}

    def _delete_event_stream(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "event_stream_id")
        self._call("DELETE", f"/event-streams/{stream_id}", credentials)
        return {"deleted": True, "event_stream_id": params["event_stream_id"]}

    def _list_event_deliveries(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "event_stream_id")
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        for key in ("statuses", "event_types"):
            if params.get(key):
                query[key] = _csv(params[key])
        _copy(query, params, ("date_from", "date_to"))
        return self._get_list(
            f"/event-streams/{stream_id}/deliveries", "deliveries", credentials, query
        )

    def _get_event_delivery(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "event_stream_id")
        event_id = _seg(params, "event_id")
        payload = self._call(
            "GET", f"/event-streams/{stream_id}/deliveries/{event_id}", credentials
        )
        return {"delivery": payload}

    def _redeliver_events(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "event_stream_id")
        body: dict[str, Any] = {"statuses": ["failed"]}
        _copy(body, params, ("date_from", "date_to"))
        _copy(body, params, ("event_types",), list)
        payload = self._call(
            "POST", f"/event-streams/{stream_id}/redeliver", credentials, json=body
        )
        return {"redelivery": payload}

    def _redeliver_event(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "event_stream_id")
        event_id = _seg(params, "event_id")
        self._call(
            "POST", f"/event-streams/{stream_id}/redeliver/{event_id}", credentials
        )
        return {"queued": True, "event_id": params["event_id"]}

    def _test_event_stream(self, params: dict, credentials: dict) -> dict:
        stream_id = _seg(params, "event_stream_id")
        body: dict[str, Any] = {"event_type": str(_required(params, "event_type"))}
        _copy(body, params, ("data",), dict)
        payload = self._call(
            "POST", f"/event-streams/{stream_id}/test", credentials, json=body
        )
        return {"delivery": payload}

    # -- Branding ------------------------------------------------------------

    def _get_branding_settings(self, params: dict, credentials: dict) -> dict:
        return {"branding": self._call("GET", "/branding", credentials)}

    def _update_branding_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        for key in ("colors", "font"):
            if key in params:
                if params[key] is not None and not isinstance(params[key], dict):
                    raise ExecutionError(
                        BAD_REQUEST, f"{key} must be an object or null"
                    )
                body[key] = params[key]
        for key in ("logo_url", "favicon_url"):
            if key in params:
                body[key] = params[key]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_branding_settings requires at least one field"
            )
        payload = self._call("PATCH", "/branding", credentials, json=body)
        return {"branding": payload}

    def _get_universal_login_template(self, params: dict, credentials: dict) -> dict:
        payload = self._call("GET", "/branding/templates/universal-login", credentials)
        if isinstance(payload, dict):
            return {"template": payload.get("body")}
        return {"template": payload if isinstance(payload, str) else None}

    def _set_universal_login_template(self, params: dict, credentials: dict) -> dict:
        template = str(_required(params, "template"))
        self._call(
            "PUT",
            "/branding/templates/universal-login",
            credentials,
            json={"template": template},
        )
        return {"updated": True}

    def _delete_universal_login_template(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", "/branding/templates/universal-login", credentials)
        return {"deleted": True}

    def _get_default_branding_theme(self, params: dict, credentials: dict) -> dict:
        return {"theme": self._call("GET", "/branding/themes/default", credentials)}

    def _get_branding_theme(self, params: dict, credentials: dict) -> dict:
        theme_id = _seg(params, "theme_id")
        return {"theme": self._call("GET", f"/branding/themes/{theme_id}", credentials)}

    def _create_branding_theme(self, params: dict, credentials: dict) -> dict:
        body = _branding_theme_body(params)
        payload = self._call("POST", "/branding/themes", credentials, json=body)
        return {"theme": payload}

    def _update_branding_theme(self, params: dict, credentials: dict) -> dict:
        theme_id = _seg(params, "theme_id")
        body = _branding_theme_body(params)
        payload = self._call(
            "PATCH", f"/branding/themes/{theme_id}", credentials, json=body
        )
        return {"theme": payload}

    def _delete_branding_theme(self, params: dict, credentials: dict) -> dict:
        theme_id = _seg(params, "theme_id")
        self._call("DELETE", f"/branding/themes/{theme_id}", credentials)
        return {"deleted": True, "theme_id": params["theme_id"]}

    def _list_branding_phone_providers(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            "GET",
            "/branding/phone/providers",
            credentials,
            params=_disabled_query(params),
        )
        items = payload.get("providers") if isinstance(payload, dict) else None
        items = items if isinstance(items, list) else []
        return {"providers": [_scrub_phone_provider(p) for p in items]}

    def _get_branding_phone_provider(self, params: dict, credentials: dict) -> dict:
        provider_id = _seg(params, "provider_id")
        payload = self._call(
            "GET", f"/branding/phone/providers/{provider_id}", credentials
        )
        return {"provider": _scrub_phone_provider(payload)}

    def _create_branding_phone_provider(self, params: dict, credentials: dict) -> dict:
        if not isinstance(params.get("credentials"), dict):
            raise ExecutionError(BAD_REQUEST, "credentials must be an object")
        body = _phone_provider_body(params)
        if "name" not in body:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: name")
        payload = self._call(
            "POST", "/branding/phone/providers", credentials, json=body
        )
        return {"provider": _scrub_phone_provider(payload)}

    def _update_branding_phone_provider(self, params: dict, credentials: dict) -> dict:
        provider_id = _seg(params, "provider_id")
        body = _phone_provider_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_branding_phone_provider requires at least one field",
            )
        payload = self._call(
            "PATCH", f"/branding/phone/providers/{provider_id}", credentials, json=body
        )
        return {"provider": _scrub_phone_provider(payload)}

    def _delete_branding_phone_provider(self, params: dict, credentials: dict) -> dict:
        provider_id = _seg(params, "provider_id")
        self._call("DELETE", f"/branding/phone/providers/{provider_id}", credentials)
        return {"deleted": True, "provider_id": params["provider_id"]}

    def _test_branding_phone_provider(self, params: dict, credentials: dict) -> dict:
        provider_id = _seg(params, "provider_id")
        payload = self._call(
            "POST",
            f"/branding/phone/providers/{provider_id}/try",
            credentials,
            json=_phone_test_body(params),
        )
        return {"result": payload}

    def _list_branding_phone_templates(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            "GET",
            "/branding/phone/templates",
            credentials,
            params=_disabled_query(params),
        )
        items = payload.get("templates") if isinstance(payload, dict) else None
        return {"templates": items if isinstance(items, list) else []}

    def _get_branding_phone_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        payload = self._call(
            "GET", f"/branding/phone/templates/{template_id}", credentials
        )
        return {"template": payload}

    def _create_branding_phone_template(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        template_type = params.get("type")
        if template_type is not None:
            if template_type not in _PHONE_TEMPLATE_TYPES:
                raise ExecutionError(
                    BAD_REQUEST,
                    "type must be one of " + ", ".join(_PHONE_TEMPLATE_TYPES),
                )
            body["type"] = template_type
        _copy(body, params, ("disabled",), bool)
        _copy(body, params, ("content",), dict)
        payload = self._call(
            "POST", "/branding/phone/templates", credentials, json=body
        )
        return {"template": payload}

    def _update_branding_phone_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("disabled",), bool)
        _copy(body, params, ("content",), dict)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_branding_phone_template requires at least one field",
            )
        payload = self._call(
            "PATCH", f"/branding/phone/templates/{template_id}", credentials, json=body
        )
        return {"template": payload}

    def _reset_branding_phone_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        payload = self._call(
            "PATCH",
            f"/branding/phone/templates/{template_id}/reset",
            credentials,
            json={},
        )
        return {"template": payload}

    def _delete_branding_phone_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        self._call("DELETE", f"/branding/phone/templates/{template_id}", credentials)
        return {"deleted": True, "template_id": params["template_id"]}

    def _test_branding_phone_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        payload = self._call(
            "POST",
            f"/branding/phone/templates/{template_id}/try",
            credentials,
            json=_phone_test_body(params),
        )
        return {"result": payload}

    # -- Flows ---------------------------------------------------------------

    def _list_flows(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _paging_query(params)
        query.update(_hydrate_query(params, ("form_count",)))
        if params.get("synchronous") is not None:
            query["synchronous"] = "true" if params["synchronous"] else "false"
        return self._get_list("/flows", "flows", credentials, query, _scrub_flow)

    def _get_flow(self, params: dict, credentials: dict) -> dict:
        flow_id = _seg(params, "flow_id")
        query = _hydrate_query(params, ("form_count", "forms"))
        payload = self._call(
            "GET", f"/flows/{flow_id}", credentials, params=query or None
        )
        return {"flow": _scrub_flow(payload)}

    def _create_flow(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        _copy(body, params, ("actions",), list)
        payload = self._call("POST", "/flows", credentials, json=body)
        return {"flow": _scrub_flow(payload)}

    def _update_flow(self, params: dict, credentials: dict) -> dict:
        flow_id = _seg(params, "flow_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _copy(body, params, ("actions",), list)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_flow requires at least one field")
        payload = self._call("PATCH", f"/flows/{flow_id}", credentials, json=body)
        return {"flow": _scrub_flow(payload)}

    def _delete_flow(self, params: dict, credentials: dict) -> dict:
        flow_id = _seg(params, "flow_id")
        self._call("DELETE", f"/flows/{flow_id}", credentials)
        return {"deleted": True, "flow_id": params["flow_id"]}

    def _list_flow_executions(self, params: dict, credentials: dict) -> dict:
        flow_id = _seg(params, "flow_id")
        query = _paging_query(params)
        query.update(_checkpoint_query(params))
        return self._get_list(
            f"/flows/{flow_id}/executions", "executions", credentials, query
        )

    def _get_flow_execution(self, params: dict, credentials: dict) -> dict:
        flow_id = _seg(params, "flow_id")
        execution_id = _seg(params, "execution_id")
        query = _hydrate_query(params, ("debug",))
        payload = self._call(
            "GET",
            f"/flows/{flow_id}/executions/{execution_id}",
            credentials,
            params=query or None,
        )
        return {"execution": payload}

    def _delete_flow_execution(self, params: dict, credentials: dict) -> dict:
        flow_id = _seg(params, "flow_id")
        execution_id = _seg(params, "execution_id")
        self._call("DELETE", f"/flows/{flow_id}/executions/{execution_id}", credentials)
        return {"deleted": True, "execution_id": params["execution_id"]}

    def _list_flow_vault_connections(self, params: dict, credentials: dict) -> dict:
        return self._get_list(
            "/flows/vault/connections",
            "connections",
            credentials,
            _paging_query(params),
            _scrub_vault_connection,
        )

    def _get_flow_vault_connection(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "vault_connection_id")
        payload = self._call(
            "GET", f"/flows/vault/connections/{connection_id}", credentials
        )
        return {"connection": _scrub_vault_connection(payload)}

    def _create_flow_vault_connection(self, params: dict, credentials: dict) -> dict:
        app_id = _required(params, "app_id")
        if app_id not in _FLOW_VAULT_APPS:
            raise ExecutionError(
                BAD_REQUEST, "app_id must be one of " + ", ".join(_FLOW_VAULT_APPS)
            )
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "app_id": app_id,
        }
        _copy(body, params, ("setup",), dict)
        payload = self._call("POST", "/flows/vault/connections", credentials, json=body)
        return {"connection": _scrub_vault_connection(payload)}

    def _update_flow_vault_connection(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "vault_connection_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _copy(body, params, ("setup",), dict)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_flow_vault_connection requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/flows/vault/connections/{connection_id}", credentials, json=body
        )
        return {"connection": _scrub_vault_connection(payload)}

    def _delete_flow_vault_connection(self, params: dict, credentials: dict) -> dict:
        connection_id = _seg(params, "vault_connection_id")
        self._call("DELETE", f"/flows/vault/connections/{connection_id}", credentials)
        return {"deleted": True, "vault_connection_id": params["vault_connection_id"]}

    # -- Forms ---------------------------------------------------------------

    def _list_forms(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = _paging_query(params)
        query.update(_hydrate_query(params, ("flow_count", "links")))
        return self._get_list("/forms", "forms", credentials, query)

    def _get_form(self, params: dict, credentials: dict) -> dict:
        form_id = _seg(params, "form_id")
        query = _hydrate_query(params, ("flow_count", "links"))
        payload = self._call(
            "GET", f"/forms/{form_id}", credentials, params=query or None
        )
        return {"form": payload}

    def _create_form(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        _form_body(body, params)
        payload = self._call("POST", "/forms", credentials, json=body)
        return {"form": payload}

    def _update_form(self, params: dict, credentials: dict) -> dict:
        form_id = _seg(params, "form_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _form_body(body, params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_form requires at least one field")
        payload = self._call("PATCH", f"/forms/{form_id}", credentials, json=body)
        return {"form": payload}

    def _delete_form(self, params: dict, credentials: dict) -> dict:
        form_id = _seg(params, "form_id")
        self._call("DELETE", f"/forms/{form_id}", credentials)
        return {"deleted": True, "form_id": params["form_id"]}

    # -- Client profiles and CIMD clients ------------------------------------

    def _cursor_list(
        self, path: str, key: str, params: dict, credentials: dict
    ) -> dict:
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        return self._get_list(path, key, credentials, query)

    def _list_client_profiles(self, params: dict, credentials: dict) -> dict:
        return self._cursor_list(
            "/client-profiles", "client_profiles", params, credentials
        )

    def _get_client_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "client_profile_id")
        payload = self._call("GET", f"/client-profiles/{profile_id}", credentials)
        return {"client_profile": payload}

    def _create_client_profile(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        for key in ("client_configuration", "apply_policy"):
            if not isinstance(params.get(key), dict):
                raise ExecutionError(BAD_REQUEST, f"{key} must be an object")
        _client_profile_body(body, params)
        payload = self._call("POST", "/client-profiles", credentials, json=body)
        return {"client_profile": payload}

    def _update_client_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "client_profile_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _client_profile_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_client_profile requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/client-profiles/{profile_id}", credentials, json=body
        )
        return {"client_profile": payload}

    def _delete_client_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "client_profile_id")
        self._call("DELETE", f"/client-profiles/{profile_id}", credentials)
        return {"deleted": True, "client_profile_id": params["client_profile_id"]}

    def _preview_cimd_client(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            "POST", "/clients/cimd/preview", credentials, json=_cimd_body(params)
        )
        return {"preview": payload}

    def _register_cimd_client(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            "POST", "/clients/cimd/register", credentials, json=_cimd_body(params)
        )
        return {"client": _scrub_client(payload)}

    # -- Connection profiles -------------------------------------------------

    def _list_connection_profiles(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("from"):
            query["from"] = str(params["from"])
        if params.get("take") is not None:
            query["take"] = str(_clamp(params["take"], 1, 10))
        return self._get_list(
            "/connection-profiles", "connection_profiles", credentials, query
        )

    def _get_connection_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "connection_profile_id")
        payload = self._call("GET", f"/connection-profiles/{profile_id}", credentials)
        return {"connection_profile": payload}

    def _create_connection_profile(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        _connection_profile_body(body, params)
        payload = self._call("POST", "/connection-profiles", credentials, json=body)
        return {"connection_profile": payload}

    def _update_connection_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "connection_profile_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _connection_profile_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_connection_profile requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/connection-profiles/{profile_id}", credentials, json=body
        )
        return {"connection_profile": payload}

    def _delete_connection_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "connection_profile_id")
        self._call("DELETE", f"/connection-profiles/{profile_id}", credentials)
        return {
            "deleted": True,
            "connection_profile_id": params["connection_profile_id"],
        }

    def _list_connection_profile_templates(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._get_list(
            "/connection-profiles/templates",
            "connection_profile_templates",
            credentials,
            {},
        )

    def _get_connection_profile_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        payload = self._call(
            "GET", f"/connection-profiles/templates/{template_id}", credentials
        )
        return {"template": payload}

    # -- User attribute profiles ---------------------------------------------

    def _list_user_attribute_profiles(self, params: dict, credentials: dict) -> dict:
        return self._cursor_list(
            "/user-attribute-profiles", "user_attribute_profiles", params, credentials
        )

    def _get_user_attribute_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "user_attribute_profile_id")
        payload = self._call(
            "GET", f"/user-attribute-profiles/{profile_id}", credentials
        )
        return {"user_attribute_profile": payload}

    def _create_user_attribute_profile(self, params: dict, credentials: dict) -> dict:
        if not isinstance(params.get("user_attributes"), dict):
            raise ExecutionError(BAD_REQUEST, "user_attributes must be an object")
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        _copy(body, params, ("user_id", "user_attributes"), dict)
        payload = self._call("POST", "/user-attribute-profiles", credentials, json=body)
        return {"user_attribute_profile": payload}

    def _update_user_attribute_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "user_attribute_profile_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _copy(body, params, ("user_id", "user_attributes"), dict)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_user_attribute_profile requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/user-attribute-profiles/{profile_id}", credentials, json=body
        )
        return {"user_attribute_profile": payload}

    def _delete_user_attribute_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "user_attribute_profile_id")
        self._call("DELETE", f"/user-attribute-profiles/{profile_id}", credentials)
        return {
            "deleted": True,
            "user_attribute_profile_id": params["user_attribute_profile_id"],
        }

    def _list_user_attribute_profile_templates(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._get_list(
            "/user-attribute-profiles/templates",
            "user_attribute_profile_templates",
            credentials,
            {},
        )

    def _get_user_attribute_profile_template(
        self, params: dict, credentials: dict
    ) -> dict:
        template_id = _seg(params, "template_id")
        payload = self._call(
            "GET", f"/user-attribute-profiles/templates/{template_id}", credentials
        )
        return {"template": payload}

    # -- Token exchange profiles ---------------------------------------------

    def _list_token_exchange_profiles(self, params: dict, credentials: dict) -> dict:
        return self._cursor_list(
            "/token-exchange-profiles", "token_exchange_profiles", params, credentials
        )

    def _get_token_exchange_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "token_exchange_profile_id")
        payload = self._call(
            "GET", f"/token-exchange-profiles/{profile_id}", credentials
        )
        return {"token_exchange_profile": payload}

    def _create_token_exchange_profile(self, params: dict, credentials: dict) -> dict:
        profile_type = params.get("type") or "custom_authentication"
        if profile_type != "custom_authentication":
            raise ExecutionError(BAD_REQUEST, "type must be custom_authentication")
        body = {
            "name": str(_required(params, "name")),
            "subject_token_type": str(_required(params, "subject_token_type")),
            "action_id": str(_required(params, "action_id")),
            "type": profile_type,
        }
        payload = self._call("POST", "/token-exchange-profiles", credentials, json=body)
        return {"token_exchange_profile": payload}

    def _update_token_exchange_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "token_exchange_profile_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name", "subject_token_type"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_token_exchange_profile requires at least one field"
            )
        self._call(
            "PATCH", f"/token-exchange-profiles/{profile_id}", credentials, json=body
        )
        return {
            "updated": True,
            "token_exchange_profile_id": params["token_exchange_profile_id"],
        }

    def _delete_token_exchange_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "token_exchange_profile_id")
        self._call("DELETE", f"/token-exchange-profiles/{profile_id}", credentials)
        return {
            "deleted": True,
            "token_exchange_profile_id": params["token_exchange_profile_id"],
        }

    # -- Self-service SSO profiles -------------------------------------------

    def _list_self_service_profiles(self, params: dict, credentials: dict) -> dict:
        return self._get_list(
            "/self-service-profiles",
            "self_service_profiles",
            credentials,
            _paging_query(params),
        )

    def _get_self_service_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        payload = self._call("GET", f"/self-service-profiles/{profile_id}", credentials)
        return {"self_service_profile": payload}

    def _create_self_service_profile(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        _self_service_profile_body(body, params)
        payload = self._call("POST", "/self-service-profiles", credentials, json=body)
        return {"self_service_profile": payload}

    def _update_self_service_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        _self_service_profile_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_self_service_profile requires at least one field"
            )
        payload = self._call(
            "PATCH", f"/self-service-profiles/{profile_id}", credentials, json=body
        )
        return {"self_service_profile": payload}

    def _delete_self_service_profile(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        self._call("DELETE", f"/self-service-profiles/{profile_id}", credentials)
        return {"deleted": True, "profile_id": params["profile_id"]}

    def _get_self_service_custom_text(self, params: dict, credentials: dict) -> dict:
        path = _self_service_text_path(params)
        payload = self._call("GET", path, credentials)
        return {"texts": payload if isinstance(payload, dict) else {}}

    def _set_self_service_custom_text(self, params: dict, credentials: dict) -> dict:
        path = _self_service_text_path(params)
        texts = params.get("texts")
        if not isinstance(texts, dict) or not all(
            isinstance(v, str) for v in texts.values()
        ):
            raise ExecutionError(BAD_REQUEST, "texts must be an object of strings")
        payload = self._call("PUT", path, credentials, json=texts)
        return {"texts": payload if isinstance(payload, dict) else texts}

    def _revoke_sso_ticket(self, params: dict, credentials: dict) -> dict:
        profile_id = _seg(params, "profile_id")
        ticket_id = _seg(params, "ticket_id")
        self._call(
            "POST",
            f"/self-service-profiles/{profile_id}/sso-ticket/{ticket_id}/revoke",
            credentials,
        )
        return {"revoked": True, "ticket_id": params["ticket_id"]}

    # -- Experimentation -----------------------------------------------------

    def _experimentation_list(
        self, path: str, key: str, params: dict, credentials: dict, filters: dict
    ) -> dict:
        query: dict[str, str] = {}
        if params.get("from"):
            query["from"] = str(params["from"])
        if params.get("take") is not None:
            query["take"] = str(_clamp(params["take"], 1, 50))
        for name, allowed in filters.items():
            value = params.get(name)
            if value in (None, ""):
                continue
            if allowed and value not in allowed:
                raise ExecutionError(
                    BAD_REQUEST, f"{name} must be one of " + ", ".join(allowed)
                )
            query[name] = str(value)
        return self._get_list(f"/experimentation/{path}", key, credentials, query)

    def _experimentation_write(
        self, method: str, path: str, body: dict, credentials: dict, key: str
    ) -> dict:
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one field is required")
        payload = self._call(method, f"/experimentation/{path}", credentials, json=body)
        return {key: payload}

    def _experimentation_delete(
        self, path: str, credentials: dict, id_key: str, params: dict
    ) -> dict:
        self._call("DELETE", f"/experimentation/{path}", credentials)
        return {"deleted": True, id_key: params[id_key]}

    def _list_experiments(self, params: dict, credentials: dict) -> dict:
        return self._experimentation_list(
            "experiments",
            "experiments",
            params,
            credentials,
            {
                "status": _EXPERIMENT_STATUSES,
                "authentication_flow": _AUTHENTICATION_FLOWS,
                "feature_flag_id": (),
            },
        )

    def _get_experiment(self, params: dict, credentials: dict) -> dict:
        experiment_id = _seg(params, "experiment_id")
        payload = self._call(
            "GET", f"/experimentation/experiments/{experiment_id}", credentials
        )
        return {"experiment": payload}

    def _create_experiment(self, params: dict, credentials: dict) -> dict:
        strategy = _required(params, "allocation_strategy")
        if strategy not in ("percentage", "segment"):
            raise ExecutionError(
                BAD_REQUEST, "allocation_strategy must be percentage or segment"
            )
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "feature_flag_id": str(_required(params, "feature_flag_id")),
            "authentication_flow": _required(params, "authentication_flow"),
            "allocation_strategy": strategy,
        }
        _experiment_body(body, params)
        return self._experimentation_write(
            "POST", "experiments", body, credentials, "experiment"
        )

    def _update_experiment(self, params: dict, credentials: dict) -> dict:
        experiment_id = _seg(params, "experiment_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name", "authentication_flow"))
        _experiment_body(body, params)
        status = params.get("status")
        if status is not None:
            if status not in _EXPERIMENT_STATUSES[1:]:
                raise ExecutionError(
                    BAD_REQUEST, "status must be active, paused, completed or archived"
                )
            body["status"] = status
        return self._experimentation_write(
            "PATCH", f"experiments/{experiment_id}", body, credentials, "experiment"
        )

    def _delete_experiment(self, params: dict, credentials: dict) -> dict:
        experiment_id = _seg(params, "experiment_id")
        return self._experimentation_delete(
            f"experiments/{experiment_id}", credentials, "experiment_id", params
        )

    def _advance_experiment_ramp(self, params: dict, credentials: dict) -> dict:
        experiment_id = _seg(params, "experiment_id")
        body = {"target_level": _clamp(_required(params, "target_level"), 0, 100)}
        return self._experimentation_write(
            "POST",
            f"experiments/{experiment_id}/advance-ramp",
            body,
            credentials,
            "ramp",
        )

    def _validate_experiment(self, params: dict, credentials: dict) -> dict:
        experiment_id = _seg(params, "experiment_id")
        payload = self._call(
            "POST",
            f"/experimentation/experiments/{experiment_id}/validate",
            credentials,
        )
        return {"validation": payload}

    def _list_feature_flags(self, params: dict, credentials: dict) -> dict:
        return self._experimentation_list(
            "feature-flags",
            "feature_flags",
            params,
            credentials,
            {"type": ("auth0", "self"), "status": ("draft", "active", "archived")},
        )

    def _get_feature_flag(self, params: dict, credentials: dict) -> dict:
        flag_id = _seg(params, "feature_flag_id")
        payload = self._call(
            "GET", f"/experimentation/feature-flags/{flag_id}", credentials
        )
        return {"feature_flag": payload}

    def _create_feature_flag(self, params: dict, credentials: dict) -> dict:
        if not isinstance(params.get("parameters"), dict):
            raise ExecutionError(BAD_REQUEST, "parameters must be an object")
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        _copy(body, params, ("description",))
        _copy(body, params, ("parameters",), dict)
        return self._experimentation_write(
            "POST", "feature-flags", body, credentials, "feature_flag"
        )

    def _update_feature_flag(self, params: dict, credentials: dict) -> dict:
        flag_id = _seg(params, "feature_flag_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        if "description" in params:
            body["description"] = params["description"]
        _copy(body, params, ("parameters",), dict)
        status = params.get("status")
        if status is not None:
            if status not in ("draft", "active", "archived"):
                raise ExecutionError(
                    BAD_REQUEST, "status must be draft, active or archived"
                )
            body["status"] = status
        return self._experimentation_write(
            "PATCH", f"feature-flags/{flag_id}", body, credentials, "feature_flag"
        )

    def _delete_feature_flag(self, params: dict, credentials: dict) -> dict:
        flag_id = _seg(params, "feature_flag_id")
        return self._experimentation_delete(
            f"feature-flags/{flag_id}", credentials, "feature_flag_id", params
        )

    def _list_feature_flag_variations(self, params: dict, credentials: dict) -> dict:
        flag_id = _seg(params, "feature_flag_id")
        payload = self._call(
            "GET", f"/experimentation/feature-flags/{flag_id}/variations", credentials
        )
        items = payload.get("variations") if isinstance(payload, dict) else payload
        return {"variations": items if isinstance(items, list) else []}

    def _get_feature_flag_variation(self, params: dict, credentials: dict) -> dict:
        flag_id = _seg(params, "feature_flag_id")
        variation_id = _seg(params, "variation_id")
        payload = self._call(
            "GET",
            f"/experimentation/feature-flags/{flag_id}/variations/{variation_id}",
            credentials,
        )
        return {"variation": payload}

    def _create_feature_flag_variation(self, params: dict, credentials: dict) -> dict:
        flag_id = _seg(params, "feature_flag_id")
        if not isinstance(params.get("overrides"), dict):
            raise ExecutionError(BAD_REQUEST, "overrides must be an object")
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        _copy(body, params, ("description",))
        _copy(body, params, ("overrides",), dict)
        return self._experimentation_write(
            "POST",
            f"feature-flags/{flag_id}/variations",
            body,
            credentials,
            "variation",
        )

    def _update_feature_flag_variation(self, params: dict, credentials: dict) -> dict:
        flag_id = _seg(params, "feature_flag_id")
        variation_id = _seg(params, "variation_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        for key in ("description", "overrides"):
            if key in params:
                body[key] = params[key]
        return self._experimentation_write(
            "PATCH",
            f"feature-flags/{flag_id}/variations/{variation_id}",
            body,
            credentials,
            "variation",
        )

    def _delete_feature_flag_variation(self, params: dict, credentials: dict) -> dict:
        flag_id = _seg(params, "feature_flag_id")
        variation_id = _seg(params, "variation_id")
        return self._experimentation_delete(
            f"feature-flags/{flag_id}/variations/{variation_id}",
            credentials,
            "variation_id",
            params,
        )

    def _list_experiment_segments(self, params: dict, credentials: dict) -> dict:
        return self._experimentation_list(
            "segments",
            "segments",
            params,
            credentials,
            {"type": ("auth0", "self"), "status": ("active", "archived")},
        )

    def _get_experiment_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(params, "segment_id")
        payload = self._call(
            "GET", f"/experimentation/segments/{segment_id}", credentials
        )
        return {"segment": payload}

    def _create_experiment_segment(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "rules": _non_empty_list(params, "rules"),
        }
        _copy(body, params, ("description",))
        return self._experimentation_write(
            "POST", "segments", body, credentials, "segment"
        )

    def _update_experiment_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(params, "segment_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        if "description" in params:
            body["description"] = params["description"]
        _copy(body, params, ("rules",), list)
        status = params.get("status")
        if status is not None:
            if status not in ("active", "archived"):
                raise ExecutionError(BAD_REQUEST, "status must be active or archived")
            body["status"] = status
        return self._experimentation_write(
            "PATCH", f"segments/{segment_id}", body, credentials, "segment"
        )

    def _delete_experiment_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(params, "segment_id")
        return self._experimentation_delete(
            f"segments/{segment_id}", credentials, "segment_id", params
        )

    # -- Agents --------------------------------------------------------------

    def _list_agents(self, params: dict, credentials: dict) -> dict:
        return self._cursor_list("/agents", "agents", params, credentials)

    def _get_agent(self, params: dict, credentials: dict) -> dict:
        agent_id = _seg(params, "agent_id")
        return {"agent": self._call("GET", f"/agents/{agent_id}", credentials)}

    def _create_agent(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": str(_required(params, "name"))}
        _copy(body, params, ("client_id", "external_agent_id"))
        _copy(body, params, ("metadata",), dict)
        payload = self._call("POST", "/agents", credentials, json=body)
        return {"agent": payload}

    def _update_agent(self, params: dict, credentials: dict) -> dict:
        agent_id = _seg(params, "agent_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name",))
        if "metadata" in params:
            if params["metadata"] is not None and not isinstance(
                params["metadata"], dict
            ):
                raise ExecutionError(BAD_REQUEST, "metadata must be an object or null")
            body["metadata"] = params["metadata"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_agent requires at least one field"
            )
        payload = self._call("PATCH", f"/agents/{agent_id}", credentials, json=body)
        return {"agent": payload}

    def _delete_agent(self, params: dict, credentials: dict) -> dict:
        agent_id = _seg(params, "agent_id")
        self._call("DELETE", f"/agents/{agent_id}", credentials)
        return {"deleted": True, "agent_id": params["agent_id"]}

    # -- Portals -------------------------------------------------------------

    def _list_portals(self, params: dict, credentials: dict) -> dict:
        return self._get_list("/portals", "portals", credentials, {}, _scrub_portal)

    def _get_portal(self, params: dict, credentials: dict) -> dict:
        portal_id = _seg(params, "portal_id")
        payload = self._call("GET", f"/portals/{portal_id}", credentials)
        return {"portal": _scrub_portal(payload)}

    def _create_portal(self, params: dict, credentials: dict) -> dict:
        if not isinstance(params.get("client"), dict):
            raise ExecutionError(BAD_REQUEST, "client must be an object")
        body: dict[str, Any] = {
            "name": str(_required(params, "name")),
            "slug": str(_required(params, "slug")),
        }
        _portal_body(body, params)
        payload = self._call("POST", "/portals", credentials, json=body)
        return {"portal": _scrub_portal(payload)}

    def _update_portal(self, params: dict, credentials: dict) -> dict:
        portal_id = _seg(params, "portal_id")
        body: dict[str, Any] = {}
        _copy(body, params, ("name", "slug"))
        _portal_body(body, params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_portal requires at least one field"
            )
        payload = self._call("PATCH", f"/portals/{portal_id}", credentials, json=body)
        return {"portal": _scrub_portal(payload)}

    def _delete_portal(self, params: dict, credentials: dict) -> dict:
        portal_id = _seg(params, "portal_id")
        self._call("DELETE", f"/portals/{portal_id}", credentials)
        return {"deleted": True, "portal_id": params["portal_id"]}

    # -- Rate limit policies and supplemental signals ------------------------

    def _list_rate_limit_policies(self, params: dict, credentials: dict) -> dict:
        query = _checkpoint_query(params)
        query.pop("include_totals", None)
        _copy(query, params, ("resource", "consumer", "consumer_selector"))
        return self._get_list(
            "/rate-limit-policies", "rate_limit_policies", credentials, query
        )

    def _get_rate_limit_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "rate_limit_policy_id")
        payload = self._call("GET", f"/rate-limit-policies/{policy_id}", credentials)
        return {"rate_limit_policy": payload}

    def _create_rate_limit_policy(self, params: dict, credentials: dict) -> dict:
        if _required(params, "resource") != "oauth_authentication_api":
            raise ExecutionError(
                BAD_REQUEST, "resource must be oauth_authentication_api"
            )
        if _required(params, "consumer") != "client":
            raise ExecutionError(BAD_REQUEST, "consumer must be client")
        body = {
            "resource": "oauth_authentication_api",
            "consumer": "client",
            "consumer_selector": str(_required(params, "consumer_selector")),
            "configuration": _rate_limit_configuration(params),
        }
        payload = self._call("POST", "/rate-limit-policies", credentials, json=body)
        return {"rate_limit_policy": payload}

    def _update_rate_limit_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "rate_limit_policy_id")
        body = {"configuration": _rate_limit_configuration(params)}
        payload = self._call(
            "PATCH", f"/rate-limit-policies/{policy_id}", credentials, json=body
        )
        return {"rate_limit_policy": payload}

    def _delete_rate_limit_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "rate_limit_policy_id")
        self._call("DELETE", f"/rate-limit-policies/{policy_id}", credentials)
        return {"deleted": True, "rate_limit_policy_id": params["rate_limit_policy_id"]}

    def _get_supplemental_signals(self, params: dict, credentials: dict) -> dict:
        return {"settings": self._call("GET", "/supplemental-signals", credentials)}

    def _update_supplemental_signals(self, params: dict, credentials: dict) -> dict:
        if params.get("akamai_enabled") is None:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: akamai_enabled"
            )
        body = {"akamai_enabled": bool(params["akamai_enabled"])}
        payload = self._call("PATCH", "/supplemental-signals", credentials, json=body)
        return {"settings": payload}

    # -- Verifiable credential templates -------------------------------------

    def _list_vc_templates(self, params: dict, credentials: dict) -> dict:
        return self._cursor_list(
            "/verifiable-credentials/verification/templates",
            "templates",
            params,
            credentials,
        )

    def _get_vc_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        payload = self._call(
            "GET",
            f"/verifiable-credentials/verification/templates/{template_id}",
            credentials,
        )
        return {"template": payload}

    def _create_vc_template(self, params: dict, credentials: dict) -> dict:
        if not isinstance(params.get("presentation"), dict):
            raise ExecutionError(BAD_REQUEST, "presentation must be an object")
        body: dict[str, Any] = {
            key: str(_required(params, key))
            for key in ("name", "type", "dialect", "well_known_trusted_issuers")
        }
        body["presentation"] = params["presentation"]
        _copy(body, params, ("custom_certificate_authority",))
        payload = self._call(
            "POST",
            "/verifiable-credentials/verification/templates",
            credentials,
            json=body,
        )
        return {"template": payload}

    def _update_vc_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        body: dict[str, Any] = {}
        _copy(
            body,
            params,
            ("name", "type", "dialect", "well_known_trusted_issuers", "version"),
        )
        _copy(body, params, ("presentation",), dict)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_vc_template requires at least one field"
            )
        payload = self._call(
            "PATCH",
            f"/verifiable-credentials/verification/templates/{template_id}",
            credentials,
            json=body,
        )
        return {"template": payload}

    def _delete_vc_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        self._call(
            "DELETE",
            f"/verifiable-credentials/verification/templates/{template_id}",
            credentials,
        )
        return {"deleted": True, "template_id": params["template_id"]}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _csv(value) -> str:
    if isinstance(value, list):
        return ",".join(str(v) for v in value)
    return str(value)


def _paging_query(params: dict) -> dict[str, str]:
    """Shared page/per_page/include_totals pagination params."""
    query: dict[str, str] = {}
    if params.get("page") is not None:
        query["page"] = str(int(params["page"]))
    if params.get("per_page") is not None:
        query["per_page"] = str(_clamp(params["per_page"], 1, 100))
    if params.get("include_totals") is not None:
        query["include_totals"] = "true" if params["include_totals"] else "false"
    return query


_MULTIFACTOR_PROVIDERS = ("duo", "google-authenticator")

_ORG_CONNECTION_FLAGS = (
    "assign_membership_on_login",
    "is_signup_enabled",
    "show_as_button",
)


def _seg(params: dict, name: str) -> str:
    """Percent-encode a path segment so a param can never add path components.

    ``.`` and ``..`` survive percent-encoding and are collapsed by URL
    normalization, so they are rejected rather than sent.
    """
    value = str(_required(params, name))
    if value.strip() in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid ID")
    return quote(value, safe="|")


def _copy(body: dict, params: dict, keys, kind: Optional[type] = None) -> None:
    for key in keys:
        value = params.get(key)
        if value is None:
            continue
        if kind is bool:
            value = bool(value)
        elif kind is dict and not isinstance(value, dict):
            raise ExecutionError(BAD_REQUEST, f"{key} must be an object")
        elif kind is list and not isinstance(value, list):
            raise ExecutionError(BAD_REQUEST, f"{key} must be a list")
        body[key] = value


def _non_empty_list(params: dict, name: str) -> list:
    value = _required(params, name)
    if not isinstance(value, list) or not value:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty list")
    return value


def _str_list(params: dict, name: str) -> list[str]:
    return [str(v) for v in _non_empty_list(params, name)]


def _permissions(params: dict) -> list[dict]:
    permissions = []
    for item in _non_empty_list(params, "permissions"):
        if not isinstance(item, dict):
            raise ExecutionError(BAD_REQUEST, "each permission must be an object")
        rs = item.get("resource_server_identifier")
        name = item.get("permission_name")
        if not rs or not name:
            raise ExecutionError(
                BAD_REQUEST,
                "each permission needs resource_server_identifier and permission_name",
            )
        permissions.append(
            {"resource_server_identifier": str(rs), "permission_name": str(name)}
        )
    return permissions


def _checkpoint_query(params: dict) -> dict[str, str]:
    """Checkpoint pagination params (from cursor + take)."""
    query: dict[str, str] = {}
    if params.get("from"):
        query["from"] = str(params["from"])
    if params.get("take") is not None:
        query["take"] = str(_clamp(params["take"], 1, 100))
    if params.get("include_totals") is not None:
        query["include_totals"] = "true" if params["include_totals"] else "false"
    return query


def _brute_force_query(params: dict) -> dict[str, str]:
    if params.get("consider_brute_force_enablement") is None:
        return {}
    flag = params["consider_brute_force_enablement"]
    return {"consider_brute_force_enablement": "true" if flag else "false"}


def _blocked_for(payload: Any) -> list:
    if isinstance(payload, dict) and isinstance(payload.get("blocked_for"), list):
        return payload["blocked_for"]
    return []


def _ip(params: dict) -> str:
    raw = str(_required(params, "ip")).strip()
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        raise ExecutionError(
            BAD_REQUEST, "ip must be an IPv4 or IPv6 address"
        ) from None


_CLIENT_CREDENTIAL_TYPES = ("public_key", "cert_subject_dn", "x509_cert")

_CLIENT_STRING_FIELDS = (
    "description",
    "app_type",
    "logo_uri",
    "initiate_login_uri",
    "token_endpoint_auth_method",
    "organization_usage",
    "organization_require_behavior",
)
_CLIENT_LIST_FIELDS = (
    "callbacks",
    "allowed_origins",
    "web_origins",
    "allowed_logout_urls",
    "grant_types",
)
_CLIENT_BOOL_FIELDS = (
    "is_first_party",
    "oidc_conformant",
    "sso_disabled",
    "cross_origin_authentication",
)
_CLIENT_OBJECT_FIELDS = ("client_metadata", "jwt_configuration", "refresh_token")


def _client_body(body: dict, params: dict) -> None:
    _copy(body, params, _CLIENT_STRING_FIELDS)
    _copy(body, params, _CLIENT_LIST_FIELDS, list)
    _copy(body, params, _CLIENT_BOOL_FIELDS, bool)
    _copy(body, params, _CLIENT_OBJECT_FIELDS, dict)
    if "agent_id" in params:
        agent_id = params["agent_id"]
        if agent_id is not None and (not isinstance(agent_id, str) or not agent_id):
            raise ExecutionError(BAD_REQUEST, "agent_id must be an agent ID or null")
        body["agent_id"] = agent_id


def _resource_server_body(body: dict, params: dict) -> None:
    _copy(body, params, ("name", "signing_alg", "token_dialect"))
    _copy(body, params, ("scopes",), list)
    _copy(
        body,
        params,
        (
            "allow_offline_access",
            "skip_consent_for_verifiable_first_party_clients",
            "enforce_policies",
        ),
        bool,
    )
    if params.get("token_lifetime") is not None:
        body["token_lifetime"] = _clamp(params["token_lifetime"], 1, 2592000)


def _list_param(params: dict, name: str) -> list:
    value = params.get(name)
    if value is None:
        return []
    if not isinstance(value, list):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a list")
    return value


def _scrub_client(payload: Any) -> Any:
    # client_secret authenticates the app; signing_keys carries its key
    # material; addons hold third-party keys (firebase private_key,
    # azure_sb sasKey, layer privateKey).
    return scrub.drop(payload, ["client_secret", "signing_keys", "addons"])


def _scrub_resource_server(payload: Any) -> Any:
    # signing_secret is the HS256 key that signs this API's access tokens.
    return scrub.drop(payload, ["signing_secret"])


_ATTACK_PROTECTION_FEATURES = (
    "brute-force-protection",
    "suspicious-ip-throttling",
    "breached-password-detection",
    "bot-detection",
)


def _action_body(body: dict, params: dict) -> None:
    _copy(body, params, ("code", "runtime"))
    _copy(body, params, ("dependencies", "secrets"), list)


def _scrub_action(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload
    action = dict(payload)
    secrets = action.get("secrets")
    if isinstance(secrets, list):
        # Secret values are write-only in Auth0; keep only name/updated_at in
        # case a value is ever echoed back.
        action["secrets"] = [
            {k: v for k, v in secret.items() if k in ("name", "updated_at")}
            for secret in secrets
            if isinstance(secret, dict)
        ]
    if isinstance(action.get("action"), dict):
        action["action"] = _scrub_action(action["action"])
    return action


def _paged_list(payload: Any, key: str, scrubber=None) -> dict:
    """Shape Actions-style ``{total, page, per_page, <key>}`` envelopes."""
    if not isinstance(payload, dict):
        return {key: []}
    items = payload.get(key)
    items = items if isinstance(items, list) else []
    if scrubber:
        items = [scrubber(i) for i in items]
    return {
        key: items,
        "total": payload.get("total"),
        "page": payload.get("page"),
        "per_page": payload.get("per_page"),
    }


def _scrub_invitation(payload: Any) -> Any:
    # invitation_url embeds the invitation ticket; whoever holds it can accept
    # the invite as the invitee.
    return scrub.drop(payload, ["invitation_url"])


# Each entry in a user's ``identities`` array describes one linked account. For
# social and enterprise connections Auth0 puts the *upstream* provider's
# credentials in there — ``access_token``, ``access_token_secret``,
# ``refresh_token`` — which are credentials for Google, Facebook or the
# tenant's SAML/OIDC IdP, not for Auth0. Allowlisted rather than denylisted:
# the credential-bearing keys vary by strategy, so a denylist ships the next
# one Auth0 adds.
#
# ``profileData`` stays. It is upstream profile information (name, email,
# picture) rather than a credential, and it is the reason callers read linked
# identities at all.
_IDENTITY_KEYS = frozenset(
    {
        "connection",
        "provider",
        "user_id",
        "isSocial",
        "profileData",
    }
)


def _scrub_identity(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload
    return {k: v for k, v in payload.items() if k in _IDENTITY_KEYS}


def _scrub_user(payload: Any) -> dict:
    """Drop fields that should never round-trip through a capability response.

    Auth0 does not normally return ``password`` on user payloads, but defending
    against it costs nothing and protects against future API surface changes.

    ``identities`` is scrubbed per entry — see ``_IDENTITY_KEYS``.
    """
    if not isinstance(payload, dict):
        return {}
    user = scrub.drop(payload, ["password"])
    identities = user.get("identities")
    if isinstance(identities, list):
        user["identities"] = [_scrub_identity(i) for i in identities]
    return user


def _list_envelope(payload: Any, plural_key: str) -> dict:
    """Auth0 returns either a bare array or an envelope when include_totals=true.

    Normalize to {"<plural_key>": [...], "total": N|None, "start": ..., "limit": ...}.
    """
    if isinstance(payload, list):
        return {plural_key: payload}
    if isinstance(payload, dict):
        items = payload.get(plural_key)
        if isinstance(items, list):
            envelope = {
                plural_key: items,
                "total": payload.get("total"),
                "start": payload.get("start"),
                "limit": payload.get("limit"),
                "length": payload.get("length"),
            }
            if "next" in payload:
                envelope["next"] = payload["next"]
            return envelope
    return {plural_key: []}


def _fields_query(params: dict) -> dict[str, str]:
    query: dict[str, str] = {}
    if params.get("fields"):
        query["fields"] = _csv(params["fields"])
    if params.get("include_fields") is not None:
        query["include_fields"] = "true" if params["include_fields"] else "false"
    return query


def _search_query(params: dict, sort_fields: tuple) -> dict[str, str]:
    query = _checkpoint_query(params)
    query.pop("include_totals", None)
    query.update(_fields_query(params))
    if params.get("q"):
        query["q"] = str(params["q"])
    parser = params.get("parser")
    if parser is not None:
        if parser not in ("scim", "lucene"):
            raise ExecutionError(BAD_REQUEST, "parser must be scim or lucene")
        query["parser"] = parser
    sort = params.get("sort")
    if sort is not None:
        if sort not in sort_fields:
            raise ExecutionError(
                BAD_REQUEST, "sort must be one of " + ", ".join(sort_fields)
            )
        query["sort"] = sort
    return query


def _metadata_param(params: dict, name: str) -> Optional[dict]:
    if name not in params:
        raise ExecutionError(
            BAD_REQUEST, f"missing required parameter: {name} (null clears it)"
        )
    value = params[name]
    if value is None:
        return None
    if not isinstance(value, dict) or not all(
        isinstance(v, str) for v in value.values()
    ):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an object of strings")
    return value


_AUTH_METHOD_CREATE_TYPES = ("phone", "email", "totp", "webauthn-roaming", "passkey")

_AUTH_METHOD_STRING_FIELDS = (
    "name",
    "totp_secret",
    "phone_number",
    "email",
    "preferred_authentication_method",
    "key_id",
    "public_key",
    "aaguid",
    "relying_party_identifier",
    "credential_device_type",
    "identity_user_id",
    "user_agent",
    "user_handle",
)


def _scrub_authentication_method(payload: Any) -> Any:
    # totp_secret is the shared TOTP seed; whoever holds it can mint MFA codes.
    method = scrub.drop(payload, ["totp_secret"])
    nested = method.get("authentication_methods") if isinstance(method, dict) else None
    if isinstance(nested, list):
        method["authentication_methods"] = [
            _scrub_authentication_method(m) for m in nested
        ]
    return method


_ACCESS_LEVELS = ("none", "readonly", "limited", "full")


def _org_connection_config_body(body: dict, params: dict) -> None:
    _copy(body, params, _ORG_CONNECTION_FLAGS + ("is_enabled",), bool)
    _copy(body, params, ("organization_connection_name",))
    for key in ("organization_access_level", "organization_member_access_level"):
        value = params.get(key)
        if value is None:
            continue
        if value not in _ACCESS_LEVELS:
            raise ExecutionError(
                BAD_REQUEST, f"{key} must be one of " + ", ".join(_ACCESS_LEVELS)
            )
        body[key] = value


def _discovery_domain_body(body: dict, params: dict) -> None:
    status = params.get("status")
    if status is not None:
        if status not in ("pending", "verified"):
            raise ExecutionError(BAD_REQUEST, "status must be pending or verified")
        body["status"] = status
    _copy(body, params, ("use_for_organization_discovery",), bool)


_SIGNING_ALGS = ("RS256", "RS384", "RS512", "PS256", "PS384", "ES256", "ES384")


def _signing_alg_body(params: dict) -> dict:
    alg = params.get("signing_alg")
    if alg is None:
        return {}
    if alg not in _SIGNING_ALGS:
        raise ExecutionError(
            BAD_REQUEST, "signing_alg must be one of " + ", ".join(_SIGNING_ALGS)
        )
    return {"signing_alg": alg}


def _attribute_mapping(params: dict, remote: str) -> list[dict]:
    mapping = []
    for item in _non_empty_list(params, "mapping"):
        if not isinstance(item, dict) or not item.get("auth0") or not item.get(remote):
            raise ExecutionError(
                BAD_REQUEST, f"each mapping entry needs auth0 and {remote}"
            )
        mapping.append({"auth0": str(item["auth0"]), remote: str(item[remote])})
    return mapping


def _directory_provisioning_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    if params.get("mapping") is not None:
        body["mapping"] = _attribute_mapping(params, "idp")
    _copy(body, params, ("synchronize_automatically",), bool)
    sync_groups = params.get("synchronize_groups")
    if sync_groups is not None:
        if sync_groups not in ("all", "off", "selected"):
            raise ExecutionError(
                BAD_REQUEST, "synchronize_groups must be all, off or selected"
            )
        body["synchronize_groups"] = sync_groups
    return body


def _scrub_scim_token(payload: Any) -> Any:
    # token is the SCIM bearer credential; Auth0 only returns it at creation.
    return scrub.drop(payload, ["token"])


_JWK_PUBLIC_FIELDS = frozenset(
    {"kty", "kid", "use", "key_ops", "alg", "n", "e", "crv", "x", "y", "x5u", "x5c"}
    | {"x5t", "x5t#S256"}
)

_JWK_PRIVATE_FIELDS = ("d", "p", "q", "dp", "dq", "qi", "oth", "k")


def _network_acl_body(params: dict, full: bool) -> dict:
    if full:
        _required(params, "description")
        if params.get("active") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: active")
        if params.get("rule") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: rule")
    body: dict[str, Any] = {}
    _copy(body, params, ("description",))
    _copy(body, params, ("active",), bool)
    if params.get("priority") is not None:
        body["priority"] = _clamp(params["priority"], 1, 100)
    rule = params.get("rule")
    if rule is not None:
        if (
            not isinstance(rule, dict)
            or not isinstance(rule.get("action"), dict)
            or not rule.get("scope")
        ):
            raise ExecutionError(BAD_REQUEST, "rule needs an action object and a scope")
        body["rule"] = rule
    return body


_LOG_STREAM_TYPES = (
    "http",
    "eventbridge",
    "eventgrid",
    "datadog",
    "splunk",
    "sumo",
    "segment",
    "mixpanel",
)

# Sink settings that are routing metadata. Everything else (httpAuthorization,
# httpCustomHeaders, datadogApiKey, splunkToken, segmentWriteKey,
# sumoSourceAddress, mixpanelServiceAccountPassword) authenticates to the sink.
_LOG_STREAM_SINK_KEYS = frozenset(
    {
        "httpContentFormat",
        "httpContentType",
        "httpEndpoint",
        "awsAccountId",
        "awsRegion",
        "awsPartnerEventSource",
        "azureSubscriptionId",
        "azureRegion",
        "azureResourceGroup",
        "azurePartnerTopic",
        "datadogRegion",
        "splunkDomain",
        "splunkPort",
        "splunkSecure",
        "mixpanelRegion",
        "mixpanelProjectId",
        "mixpanelServiceAccountUsername",
    }
)


def _log_stream_body(body: dict, params: dict) -> None:
    _copy(body, params, ("name",))
    _copy(body, params, ("isPriority",), bool)
    _copy(body, params, ("filters",), list)
    _copy(body, params, ("pii_config", "sink"), dict)


def _scrub_log_stream(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload
    stream = dict(payload)
    sink = stream.get("sink")
    if isinstance(sink, dict):
        stream["sink"] = {k: v for k, v in sink.items() if k in _LOG_STREAM_SINK_KEYS}
    return stream


def _custom_domain_body(body: dict, params: dict) -> None:
    _copy(body, params, ("tls_policy", "relying_party_identifier"))
    _copy(body, params, ("domain_metadata",), dict)
    header = params.get("custom_client_ip_header")
    if header is not None:
        if header not in _CLIENT_IP_HEADERS:
            raise ExecutionError(
                BAD_REQUEST,
                "custom_client_ip_header must be one of "
                + ", ".join(h or "''" for h in _CLIENT_IP_HEADERS),
            )
        body["custom_client_ip_header"] = header


_CLIENT_IP_HEADERS = (
    "true-client-ip",
    "cf-connecting-ip",
    "x-forwarded-for",
    "x-azure-clientip",
    "",
)


def _scrub_custom_domain(payload: Any) -> Any:
    # cname_api_key authenticates a self-managed reverse proxy to Auth0.
    return scrub.drop(payload, ["cname_api_key"])


_EMAIL_PROVIDERS = (
    "mailgun",
    "mandrill",
    "sendgrid",
    "resend",
    "ses",
    "sparkpost",
    "smtp",
    "azure_cs",
    "ms365",
    "custom",
)

_EMAIL_TEMPLATES = (
    "verify_email",
    "verify_email_by_code",
    "auth_email_by_code",
    "reset_email",
    "reset_email_by_code",
    "welcome_email",
    "blocked_account",
    "stolen_credentials",
    "enrollment_email",
    "mfa_oob_code",
    "user_invitation",
    "change_password",
    "password_reset",
    "async_approval",
)

_EMAIL_TEMPLATE_REQUIRED = ("body", "from", "subject", "syntax", "enabled")


def _email_provider_name(params: dict, required: bool) -> str:
    name = _required(params, "name") if required else params.get("name")
    if name not in _EMAIL_PROVIDERS:
        raise ExecutionError(
            BAD_REQUEST, "name must be one of " + ", ".join(_EMAIL_PROVIDERS)
        )
    return name


def _email_provider_body(body: dict, params: dict) -> None:
    _copy(body, params, ("default_from_address",))
    _copy(body, params, ("enabled",), bool)
    _copy(body, params, ("credentials", "settings"), dict)


def _scrub_email_provider(payload: Any) -> Any:
    # credentials holds the provider API key, SMTP password or client secret.
    return scrub.drop(payload, ["credentials"])


def _email_template_name(params: dict) -> str:
    name = _required(params, "template_name")
    if name not in _EMAIL_TEMPLATES:
        raise ExecutionError(
            BAD_REQUEST, "template_name must be one of " + ", ".join(_EMAIL_TEMPLATES)
        )
    return name


def _email_template_body(params: dict, full: bool) -> dict:
    if full:
        for key in _EMAIL_TEMPLATE_REQUIRED:
            if key not in params:
                raise ExecutionError(BAD_REQUEST, f"missing required parameter: {key}")
    body: dict[str, Any] = {}
    for key in ("body", "from", "subject", "syntax", "resultUrl"):
        if key in params:
            body[key] = None if params[key] is None else str(params[key])
    if "enabled" in params:
        body["enabled"] = None if params["enabled"] is None else bool(params["enabled"])
    _copy(body, params, ("includeEmailInRedirect",), bool)
    if params.get("urlLifetimeInSeconds") is not None:
        body["urlLifetimeInSeconds"] = max(0, int(params["urlLifetimeInSeconds"]))
    return body


_TENANT_STRING_FIELDS = (
    "friendly_name",
    "picture_url",
    "support_email",
    "support_url",
    "default_audience",
    "default_directory",
    "default_redirection_uri",
    "sandbox_version",
    "legacy_sandbox_version",
    "resource_parameter_profile",
    "dynamic_client_registration_security_mode",
)
_TENANT_LIST_FIELDS = ("allowed_logout_urls", "enabled_locales", "acr_values_supported")
_TENANT_BOOL_FIELDS = (
    "customize_mfa_in_postlogin_action",
    "allow_organization_name_in_authentication_api",
    "pushed_authorization_requests_supported",
    "authorization_response_iss_parameter_supported",
    "dpop_strict_refresh_token_binding",
    "skip_non_verifiable_callback_uri_confirmation_prompt",
    "client_id_metadata_document_supported",
    "client_id_metadata_document_dynamic_registration_supported",
    "enable_ai_guide",
    "phone_consolidated_experience",
    "include_session_metadata_in_tenant_logs",
)
_TENANT_OBJECT_FIELDS = (
    "flags",
    "change_password",
    "guardian_mfa_page",
    "error_page",
    "device_flow",
    "default_token_quota",
    "access_token",
    "security_headers",
    "session_cookie",
    "sessions",
    "oidc_logout",
    "mtls",
    "country_codes",
)
_TENANT_DURATION_FIELDS = (
    "session_lifetime",
    "idle_session_lifetime",
    "session_lifetime_in_minutes",
    "idle_session_lifetime_in_minutes",
    "ephemeral_session_lifetime",
    "idle_ephemeral_session_lifetime",
    "ephemeral_session_lifetime_in_minutes",
    "idle_ephemeral_session_lifetime_in_minutes",
)


def _slug(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", value):
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be lowercase letters, digits and dashes"
        )
    return value


def _language(params: dict) -> str:
    value = str(_required(params, "language"))
    if not re.fullmatch(r"[a-z]{2,3}(-[A-Za-z0-9]{2,4})?", value):
        raise ExecutionError(BAD_REQUEST, "language must be a code like en or pt-BR")
    return value


def _rendering_mode(params: dict) -> str:
    mode = params["rendering_mode"]
    if mode not in ("advanced", "standard"):
        raise ExecutionError(BAD_REQUEST, "rendering_mode must be advanced or standard")
    return mode


def _rendering_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    if params.get("rendering_mode") is not None:
        body["rendering_mode"] = _rendering_mode(params)
    _copy(body, params, ("context_configuration", "head_tags"), list)
    _copy(body, params, ("default_head_tags_disabled", "use_page_template"), bool)
    _copy(body, params, ("filters",), dict)
    return body


_CAPTCHA_PROVIDERS = (
    "arkose",
    "auth_challenge",
    "friendly_captcha",
    "hcaptcha",
    "recaptcha_v2",
    "recaptcha_enterprise",
    "simple_captcha",
)


def _scrub_captcha(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload
    settings = dict(payload)
    for provider in _CAPTCHA_PROVIDERS:
        if isinstance(settings.get(provider), dict):
            # secret / api_key are the server-side CAPTCHA verification keys.
            settings[provider] = scrub.drop(settings[provider], ["secret", "api_key"])
    return settings


_ENROLLMENT_FACTORS = (
    "push-notification",
    "phone",
    "email",
    "otp",
    "webauthn-roaming",
    "webauthn-platform",
)

_GUARDIAN_FACTORS = (
    "push-notification",
    "sms",
    "email",
    "duo",
    "otp",
    "webauthn-roaming",
    "webauthn-platform",
    "recovery-code",
    "passkey",
)

# Provider credentials Auth0 uses to reach Duo, Twilio, APNs and SNS.
_DUO_SECRETS = ("skey",)
_TWILIO_SECRETS = ("auth_token",)
_APNS_SECRETS = ("p12",)
_SNS_SECRETS = ("aws_secret_access_key",)

_SNS_FIELDS = (
    "aws_access_key_id",
    "aws_secret_access_key",
    "aws_region",
    "sns_apns_platform_application_arn",
    "sns_gcm_platform_application_arn",
)


def _otp_settings(params: dict) -> dict:
    return {
        "otp_length": _clamp(_required(params, "otp_length"), 4, 10),
        "otp_expiration_time": _clamp(
            _required(params, "otp_expiration_time"), 30, 3600
        ),
    }


def _apns_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    _copy(body, params, ("bundle_id", "p12"))
    _copy(body, params, ("sandbox",), bool)
    return body


def _scrub_action_module(payload: Any) -> Any:
    module = _scrub_action(payload)
    if isinstance(module, dict) and isinstance(module.get("latest_version"), dict):
        module["latest_version"] = _scrub_action(module["latest_version"])
    return module


_EVENT_STREAM_DESTINATIONS = ("webhook", "eventbridge", "action")

# Of the webhook authorization block only these describe it; password, token
# and header_value authenticate Auth0 to the receiver.
_WEBHOOK_AUTH_KEYS = frozenset({"method", "username", "header_key"})


def _event_stream_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    _copy(body, params, ("name",))
    status = params.get("status")
    if status is not None:
        if status not in ("enabled", "disabled"):
            raise ExecutionError(BAD_REQUEST, "status must be enabled or disabled")
        body["status"] = status
    if params.get("subscriptions") is not None:
        body["subscriptions"] = [
            {"event_type": t} for t in _str_list(params, "subscriptions")
        ]
    destination = params.get("destination")
    if destination is not None:
        if (
            not isinstance(destination, dict)
            or destination.get("type") not in _EVENT_STREAM_DESTINATIONS
            or not isinstance(destination.get("configuration"), dict)
        ):
            raise ExecutionError(
                BAD_REQUEST,
                "destination needs a type (webhook, eventbridge or action) "
                "and a configuration object",
            )
        body["destination"] = {
            "type": destination["type"],
            "configuration": destination["configuration"],
        }
    return body


def _scrub_event_stream(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload
    destination = payload.get("destination")
    config = destination.get("configuration") if isinstance(destination, dict) else None
    if not isinstance(config, dict) or not isinstance(
        config.get("webhook_authorization"), dict
    ):
        return payload
    auth = config["webhook_authorization"]
    config = {
        **config,
        "webhook_authorization": {
            k: v for k, v in auth.items() if k in _WEBHOOK_AUTH_KEYS
        },
    }
    return {**payload, "destination": {**destination, "configuration": config}}


_BRANDING_THEME_SECTIONS = ("borders", "colors", "fonts", "page_background", "widget")

_PHONE_TEMPLATE_TYPES = (
    "otp_verify",
    "otp_enroll",
    "change_password",
    "blocked_account",
    "password_breach",
)


def _branding_theme_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    for key in _BRANDING_THEME_SECTIONS:
        if not isinstance(params.get(key), dict):
            raise ExecutionError(BAD_REQUEST, f"{key} must be an object")
        body[key] = params[key]
    _copy(body, params, ("identifiers",), dict)
    _copy(body, params, ("displayName",))
    return body


def _disabled_query(params: dict) -> Optional[dict]:
    if params.get("disabled") is None:
        return None
    return {"disabled": "true" if params["disabled"] else "false"}


def _phone_provider_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    name = params.get("name")
    if name is not None:
        if name not in ("twilio", "custom"):
            raise ExecutionError(BAD_REQUEST, "name must be twilio or custom")
        body["name"] = name
    _copy(body, params, ("disabled",), bool)
    _copy(body, params, ("configuration", "credentials"), dict)
    return body


def _scrub_phone_provider(payload: Any) -> Any:
    # credentials holds the Twilio auth token Auth0 sends messages with.
    return scrub.drop(payload, ["credentials"])


def _phone_test_body(params: dict) -> dict:
    body: dict[str, Any] = {"to": str(_required(params, "to"))}
    method = params.get("delivery_method")
    if method is not None:
        if method not in ("text", "voice"):
            raise ExecutionError(BAD_REQUEST, "delivery_method must be text or voice")
        body["delivery_method"] = method
    return body


_FLOW_VAULT_APPS = (
    "ACTIVECAMPAIGN",
    "AIRTABLE",
    "AUTH0",
    "BIGQUERY",
    "CLEARBIT",
    "DOCUSIGN",
    "GOOGLE_SHEETS",
    "HTTP",
    "HUBSPOT",
    "JWT",
    "MAILCHIMP",
    "MAILJET",
    "PIPEDRIVE",
    "SALESFORCE",
    "SENDGRID",
    "SLACK",
    "STRIPE",
    "TELEGRAM",
    "TWILIO",
    "WHATSAPP",
    "ZAPIER",
)


def _hydrate_query(params: dict, allowed: tuple) -> dict:
    if not params.get("hydrate"):
        return {}
    values = [str(v) for v in _list_param(params, "hydrate")]
    if any(v not in allowed for v in values):
        raise ExecutionError(
            BAD_REQUEST, "hydrate may only contain " + ", ".join(allowed)
        )
    return {"hydrate": values}


def _scrub_flow_action(action: Any) -> Any:
    if not isinstance(action, dict) or not isinstance(action.get("params"), dict):
        return action
    step_params = dict(action["params"])
    # HTTP steps may carry the receiver's basic auth password or bearer header.
    if isinstance(step_params.get("basic"), dict):
        step_params["basic"] = scrub.drop(step_params["basic"], ["password"])
    if isinstance(step_params.get("headers"), dict):
        step_params["headers"] = {
            k: v
            for k, v in step_params["headers"].items()
            if str(k).lower() != "authorization"
        }
    return {**action, "params": step_params}


def _scrub_flow(payload: Any) -> Any:
    if not isinstance(payload, dict) or not isinstance(payload.get("actions"), list):
        return payload
    return {**payload, "actions": [_scrub_flow_action(a) for a in payload["actions"]]}


def _scrub_vault_connection(payload: Any) -> Any:
    # setup holds the third-party API key, password or client secret.
    return scrub.drop(payload, ["setup"])


def _form_body(body: dict, params: dict) -> None:
    _copy(body, params, ("nodes",), list)
    _copy(
        body,
        params,
        ("start", "ending", "style", "messages", "languages", "translations"),
        dict,
    )


def _client_profile_body(body: dict, params: dict) -> None:
    if "description" in params:
        body["description"] = params["description"]
    _copy(body, params, ("client_configuration", "apply_policy"), dict)


def _cimd_body(params: dict) -> dict:
    url = str(_required(params, "external_client_id"))
    if not url.startswith("https://"):
        raise ExecutionError(BAD_REQUEST, "external_client_id must be an https:// URL")
    return {"external_client_id": url}


def _connection_profile_body(body: dict, params: dict) -> None:
    _copy(body, params, ("connection_name_prefix_template",))
    _copy(body, params, ("enabled_features",), list)
    _copy(
        body,
        params,
        (
            "organization",
            "connection_config",
            "strategy_overrides",
            "provisioning",
            "cross_app_access_resource_app",
        ),
        dict,
    )


def _self_service_profile_body(body: dict, params: dict) -> None:
    for key in (
        "description",
        "branding",
        "user_attributes",
        "user_attribute_profile_id",
    ):
        if key in params:
            body[key] = params[key]
    _copy(body, params, ("allowed_strategies",), list)


def _self_service_text_path(params: dict) -> str:
    profile_id = _seg(params, "profile_id")
    language = _required(params, "language")
    page = _required(params, "page")
    if language != "en" or page != "get-started":
        raise ExecutionError(BAD_REQUEST, "language must be en and page get-started")
    return f"/self-service-profiles/{profile_id}/custom-text/{language}/{page}"


_EXPERIMENT_STATUSES = ("draft", "active", "paused", "completed", "archived")

_AUTHENTICATION_FLOWS = (
    "authentication",
    "mfa_enrollment",
    "mfa_challenge",
    "password_reset",
    "passkey_enrollment",
    "all",
)


def _experiment_body(body: dict, params: dict) -> None:
    flow = body.get("authentication_flow")
    if flow is not None and flow not in _AUTHENTICATION_FLOWS:
        raise ExecutionError(
            BAD_REQUEST,
            "authentication_flow must be one of " + ", ".join(_AUTHENTICATION_FLOWS),
        )
    if "description" in params:
        body["description"] = params["description"]
    default_config = params.get("default_config")
    if default_config is not None:
        if default_config not in ("tenant", "flag"):
            raise ExecutionError(BAD_REQUEST, "default_config must be tenant or flag")
        body["default_config"] = default_config
    _copy(body, params, ("allocations", "levels"), list)


def _portal_body(body: dict, params: dict) -> None:
    _copy(body, params, ("client",), dict)
    for key in ("navigation", "pages", "custom_code"):
        if key in params:
            if params[key] is not None and not isinstance(params[key], dict):
                raise ExecutionError(BAD_REQUEST, f"{key} must be an object or null")
            body[key] = params[key]


def _scrub_portal(payload: Any) -> Any:
    if not isinstance(payload, dict) or not isinstance(payload.get("client"), dict):
        return payload
    # client_secret authenticates the portal's application.
    return {**payload, "client": scrub.drop(payload["client"], ["client_secret"])}


def _rate_limit_configuration(params: dict) -> dict:
    config = params.get("configuration")
    if not isinstance(config, dict):
        raise ExecutionError(BAD_REQUEST, "configuration must be an object")
    action = config.get("action")
    if action not in ("allow", "block", "log", "redirect"):
        raise ExecutionError(
            BAD_REQUEST, "configuration.action must be allow, block, log or redirect"
        )
    if action == "allow":
        return {"action": action}
    if config.get("limit") is None:
        raise ExecutionError(BAD_REQUEST, "configuration.limit is required")
    result: dict[str, Any] = {
        "action": action,
        "limit": _clamp(config["limit"], 0, 10000),
    }
    if action == "redirect":
        uri = str(config.get("redirect_uri") or "")
        if not uri.startswith("https://"):
            raise ExecutionError(
                BAD_REQUEST, "configuration.redirect_uri must be an https:// URL"
            )
        result["redirect_uri"] = uri
    return result
