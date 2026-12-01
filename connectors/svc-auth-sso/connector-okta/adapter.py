"""Okta connector adapter — pure business logic, no gRPC/proto.

Okta REST API v1 (https://{tenant}.okta.com/api/v1). The tenant ``domain`` is
fixed by credentials, never a runtime parameter. Two auth modes are supported:

- ``api_token`` (SSWS): admin-scoped header ``Authorization: SSWS <token>``.
- ``access_token`` (OAuth2 bearer): ``Authorization: Bearer <token>``.

Pagination: Okta returns an opaque cursor in a ``Link: <...?after=X>; rel="next"``
header. Callers pass it back as ``after``.

Docs: https://developer.okta.com/docs/reference/core-okta-api/
"""

import re
from typing import Any, Optional
from urllib.parse import parse_qs, quote, urlparse

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_PATH = "/api/v1"

_LINK_NEXT_RE = re.compile(r'<([^>]+)>\s*;\s*rel="next"')


class OktaAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "okta.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "okta.list_users": self._list_users,
            "okta.get_user": self._get_user,
            "okta.create_user": self._create_user,
            "okta.activate_user": self._activate_user,
            "okta.deactivate_user": self._deactivate_user,
            "okta.suspend_user": self._suspend_user,
            "okta.unsuspend_user": self._unsuspend_user,
            "okta.list_groups": self._list_groups,
            "okta.list_group_members": self._list_group_members,
            "okta.add_user_to_group": self._add_user_to_group,
            "okta.remove_user_from_group": self._remove_user_from_group,
            "okta.list_applications": self._list_applications,
            "okta.list_user_applications": self._list_user_applications,
            "okta.get_application": self._get_application,
            "okta.list_application_users": self._list_application_users,
            "okta.list_application_groups": self._list_application_groups,
            "okta.list_user_groups": self._list_user_groups,
            "okta.get_group": self._get_group,
            "okta.list_user_roles": self._list_user_roles,
            "okta.list_user_factors": self._list_user_factors,
            "okta.list_logs": self._list_logs,
            "okta.list_authorization_servers": self._list_authorization_servers,
            "okta.get_me": self._get_me,
            "okta.update_user": self._update_user,
            "okta.delete_user": self._delete_user,
            "okta.reactivate_user": self._reactivate_user,
            "okta.unlock_user": self._unlock_user,
            "okta.reset_user_factors": self._reset_user_factors,
            "okta.expire_user_password": self._expire_user_password,
            "okta.reset_user_password": self._reset_user_password,
            "okta.send_forgot_password_email": self._send_forgot_password_email,
            "okta.list_user_blocks": self._list_user_blocks,
            "okta.revoke_user_sessions": self._revoke_user_sessions,
            "okta.list_user_devices": self._list_user_devices,
            "okta.list_user_grants": self._list_user_grants,
            "okta.get_user_grant": self._get_user_grant,
            "okta.revoke_user_grant": self._revoke_user_grant,
            "okta.revoke_user_grants": self._revoke_user_grants,
            "okta.list_user_clients": self._list_user_clients,
            "okta.list_user_client_grants": self._list_user_client_grants,
            "okta.revoke_user_client_grants": self._revoke_user_client_grants,
            "okta.list_user_client_tokens": self._list_user_client_tokens,
            "okta.revoke_user_client_tokens": self._revoke_user_client_tokens,
            "okta.revoke_user_client_token": self._revoke_user_client_token,
            "okta.list_user_linked_objects": self._list_user_linked_objects,
            "okta.set_user_linked_object": self._set_user_linked_object,
            "okta.delete_user_linked_object": self._delete_user_linked_object,
            "okta.get_user_role": self._get_user_role,
            "okta.assign_user_role": self._assign_user_role,
            "okta.unassign_user_role": self._unassign_user_role,
            "okta.get_user_factor": self._get_user_factor,
            "okta.delete_user_factor": self._delete_user_factor,
            "okta.list_supported_factors": self._list_supported_factors,
            "okta.create_group": self._create_group,
            "okta.update_group": self._update_group,
            "okta.delete_group": self._delete_group,
            "okta.list_group_applications": self._list_group_applications,
            "okta.list_group_owners": self._list_group_owners,
            "okta.assign_group_owner": self._assign_group_owner,
            "okta.remove_group_owner": self._remove_group_owner,
            "okta.list_group_roles": self._list_group_roles,
            "okta.assign_group_role": self._assign_group_role,
            "okta.unassign_group_role": self._unassign_group_role,
            "okta.list_group_rules": self._list_group_rules,
            "okta.get_group_rule": self._get_group_rule,
            "okta.create_group_rule": self._create_group_rule,
            "okta.update_group_rule": self._update_group_rule,
            "okta.delete_group_rule": self._delete_group_rule,
            "okta.activate_group_rule": self._activate_group_rule,
            "okta.deactivate_group_rule": self._deactivate_group_rule,
            "okta.create_application": self._create_application,
            "okta.update_application": self._update_application,
            "okta.delete_application": self._delete_application,
            "okta.activate_application": self._activate_application,
            "okta.deactivate_application": self._deactivate_application,
            "okta.assign_user_to_application": self._assign_user_to_application,
            "okta.get_application_user": self._get_application_user,
            "okta.update_application_user": self._update_application_user,
            "okta.unassign_user_from_application": (
                self._unassign_user_from_application
            ),
            "okta.assign_group_to_application": self._assign_group_to_application,
            "okta.get_application_group": self._get_application_group,
            "okta.unassign_group_from_application": (
                self._unassign_group_from_application
            ),
            "okta.list_application_grants": self._list_application_grants,
            "okta.list_application_tokens": self._list_application_tokens,
            "okta.revoke_application_tokens": self._revoke_application_tokens,
            "okta.get_session": self._get_session,
            "okta.refresh_session": self._refresh_session,
            "okta.revoke_session": self._revoke_session,
            "okta.list_trusted_origins": self._list_trusted_origins,
            "okta.get_trusted_origin": self._get_trusted_origin,
            "okta.create_trusted_origin": self._create_trusted_origin,
            "okta.update_trusted_origin": self._update_trusted_origin,
            "okta.delete_trusted_origin": self._delete_trusted_origin,
            "okta.activate_trusted_origin": self._activate_trusted_origin,
            "okta.deactivate_trusted_origin": self._deactivate_trusted_origin,
            "okta.list_network_zones": self._list_network_zones,
            "okta.get_network_zone": self._get_network_zone,
            "okta.create_network_zone": self._create_network_zone,
            "okta.update_network_zone": self._update_network_zone,
            "okta.delete_network_zone": self._delete_network_zone,
            "okta.activate_network_zone": self._activate_network_zone,
            "okta.deactivate_network_zone": self._deactivate_network_zone,
            "okta.list_event_hooks": self._list_event_hooks,
            "okta.get_event_hook": self._get_event_hook,
            "okta.create_event_hook": self._create_event_hook,
            "okta.update_event_hook": self._update_event_hook,
            "okta.delete_event_hook": self._delete_event_hook,
            "okta.activate_event_hook": self._activate_event_hook,
            "okta.deactivate_event_hook": self._deactivate_event_hook,
            "okta.verify_event_hook": self._verify_event_hook,
            "okta.list_api_tokens": self._list_api_tokens,
            "okta.get_api_token": self._get_api_token,
            "okta.revoke_api_token": self._revoke_api_token,
            "okta.list_policies": self._list_policies,
            "okta.get_policy": self._get_policy,
            "okta.create_policy": self._create_policy,
            "okta.update_policy": self._update_policy,
            "okta.delete_policy": self._delete_policy,
            "okta.activate_policy": self._activate_policy,
            "okta.deactivate_policy": self._deactivate_policy,
            "okta.clone_policy": self._clone_policy,
            "okta.simulate_policy": self._simulate_policy,
            "okta.list_policy_mappings": self._list_policy_mappings,
            "okta.get_policy_mapping": self._get_policy_mapping,
            "okta.map_resource_to_policy": self._map_resource_to_policy,
            "okta.delete_policy_mapping": self._delete_policy_mapping,
            "okta.list_policy_rules": self._list_policy_rules,
            "okta.get_policy_rule": self._get_policy_rule,
            "okta.create_policy_rule": self._create_policy_rule,
            "okta.update_policy_rule": self._update_policy_rule,
            "okta.delete_policy_rule": self._delete_policy_rule,
            "okta.activate_policy_rule": self._activate_policy_rule,
            "okta.deactivate_policy_rule": self._deactivate_policy_rule,
            "okta.get_authorization_server": self._get_authorization_server,
            "okta.create_authorization_server": self._create_authorization_server,
            "okta.update_authorization_server": self._update_authorization_server,
            "okta.delete_authorization_server": self._delete_authorization_server,
            "okta.activate_authorization_server": self._activate_authorization_server,
            "okta.deactivate_authorization_server": self._deactivate_authorization_server,
            "okta.list_associated_authorization_servers": self._list_associated_authorization_servers,
            "okta.associate_authorization_servers": self._associate_authorization_servers,
            "okta.delete_associated_authorization_server": self._delete_associated_authorization_server,
            "okta.list_authorization_server_claims": self._list_authorization_server_claims,
            "okta.get_authorization_server_claim": self._get_authorization_server_claim,
            "okta.create_authorization_server_claim": self._create_authorization_server_claim,
            "okta.update_authorization_server_claim": self._update_authorization_server_claim,
            "okta.delete_authorization_server_claim": self._delete_authorization_server_claim,
            "okta.list_authorization_server_clients": self._list_authorization_server_clients,
            "okta.list_authorization_server_client_tokens": self._list_authorization_server_client_tokens,
            "okta.get_authorization_server_client_token": self._get_authorization_server_client_token,
            "okta.revoke_authorization_server_client_tokens": self._revoke_authorization_server_client_tokens,
            "okta.revoke_authorization_server_client_token": self._revoke_authorization_server_client_token,
            "okta.list_authorization_server_keys": self._list_authorization_server_keys,
            "okta.get_authorization_server_key": self._get_authorization_server_key,
            "okta.rotate_authorization_server_keys": self._rotate_authorization_server_keys,
            "okta.list_authorization_server_policies": self._list_authorization_server_policies,
            "okta.get_authorization_server_policy": self._get_authorization_server_policy,
            "okta.create_authorization_server_policy": self._create_authorization_server_policy,
            "okta.update_authorization_server_policy": self._update_authorization_server_policy,
            "okta.delete_authorization_server_policy": self._delete_authorization_server_policy,
            "okta.activate_authorization_server_policy": self._activate_authorization_server_policy,
            "okta.deactivate_authorization_server_policy": self._deactivate_authorization_server_policy,
            "okta.list_authorization_server_policy_rules": self._list_authorization_server_policy_rules,
            "okta.get_authorization_server_policy_rule": self._get_authorization_server_policy_rule,
            "okta.create_authorization_server_policy_rule": self._create_authorization_server_policy_rule,
            "okta.update_authorization_server_policy_rule": self._update_authorization_server_policy_rule,
            "okta.delete_authorization_server_policy_rule": self._delete_authorization_server_policy_rule,
            "okta.activate_authorization_server_policy_rule": self._activate_authorization_server_policy_rule,
            "okta.deactivate_authorization_server_policy_rule": self._deactivate_authorization_server_policy_rule,
            "okta.list_authorization_server_scopes": self._list_authorization_server_scopes,
            "okta.get_authorization_server_scope": self._get_authorization_server_scope,
            "okta.create_authorization_server_scope": self._create_authorization_server_scope,
            "okta.update_authorization_server_scope": self._update_authorization_server_scope,
            "okta.delete_authorization_server_scope": self._delete_authorization_server_scope,
            "okta.list_resource_server_keys": self._list_resource_server_keys,
            "okta.get_resource_server_key": self._get_resource_server_key,
            "okta.add_resource_server_key": self._add_resource_server_key,
            "okta.delete_resource_server_key": self._delete_resource_server_key,
            "okta.activate_resource_server_key": self._activate_resource_server_key,
            "okta.deactivate_resource_server_key": self._deactivate_resource_server_key,
            "okta.list_identity_providers": self._list_identity_providers,
            "okta.get_identity_provider": self._get_identity_provider,
            "okta.create_identity_provider": self._create_identity_provider,
            "okta.update_identity_provider": self._update_identity_provider,
            "okta.delete_identity_provider": self._delete_identity_provider,
            "okta.activate_identity_provider": self._activate_identity_provider,
            "okta.deactivate_identity_provider": self._deactivate_identity_provider,
            "okta.list_identity_provider_keys": self._list_identity_provider_keys,
            "okta.get_identity_provider_key": self._get_identity_provider_key,
            "okta.create_identity_provider_key": self._create_identity_provider_key,
            "okta.replace_identity_provider_key": self._replace_identity_provider_key,
            "okta.delete_identity_provider_key": self._delete_identity_provider_key,
            "okta.list_identity_provider_csrs": self._list_identity_provider_csrs,
            "okta.get_identity_provider_csr": self._get_identity_provider_csr,
            "okta.generate_identity_provider_csr": self._generate_identity_provider_csr,
            "okta.revoke_identity_provider_csr": self._revoke_identity_provider_csr,
            "okta.publish_identity_provider_csr": self._publish_identity_provider_csr,
            "okta.list_identity_provider_signing_keys": self._list_identity_provider_signing_keys,
            "okta.list_active_identity_provider_signing_keys": self._list_active_identity_provider_signing_keys,
            "okta.get_identity_provider_signing_key": self._get_identity_provider_signing_key,
            "okta.generate_identity_provider_signing_key": self._generate_identity_provider_signing_key,
            "okta.clone_identity_provider_signing_key": self._clone_identity_provider_signing_key,
            "okta.list_identity_provider_users": self._list_identity_provider_users,
            "okta.get_identity_provider_user": self._get_identity_provider_user,
            "okta.link_identity_provider_user": self._link_identity_provider_user,
            "okta.unlink_identity_provider_user": self._unlink_identity_provider_user,
            "okta.list_user_identity_providers": self._list_user_identity_providers,
            "okta.list_authenticators": self._list_authenticators,
            "okta.get_authenticator": self._get_authenticator,
            "okta.create_authenticator": self._create_authenticator,
            "okta.update_authenticator": self._update_authenticator,
            "okta.activate_authenticator": self._activate_authenticator,
            "okta.deactivate_authenticator": self._deactivate_authenticator,
            "okta.list_authenticator_methods": self._list_authenticator_methods,
            "okta.get_authenticator_method": self._get_authenticator_method,
            "okta.update_authenticator_method": self._update_authenticator_method,
            "okta.activate_authenticator_method": self._activate_authenticator_method,
            "okta.deactivate_authenticator_method": self._deactivate_authenticator_method,
            "okta.verify_webauthn_rp_id_domain": self._verify_webauthn_rp_id_domain,
            "okta.list_webauthn_aaguids": self._list_webauthn_aaguids,
            "okta.get_webauthn_aaguid": self._get_webauthn_aaguid,
            "okta.create_webauthn_aaguid": self._create_webauthn_aaguid,
            "okta.replace_webauthn_aaguid": self._replace_webauthn_aaguid,
            "okta.update_webauthn_aaguid": self._update_webauthn_aaguid,
            "okta.delete_webauthn_aaguid": self._delete_webauthn_aaguid,
            "okta.list_devices": self._list_devices,
            "okta.get_device": self._get_device,
            "okta.delete_device": self._delete_device,
            "okta.activate_device": self._activate_device,
            "okta.deactivate_device": self._deactivate_device,
            "okta.suspend_device": self._suspend_device,
            "okta.unsuspend_device": self._unsuspend_device,
            "okta.list_device_users": self._list_device_users,
            "okta.list_device_assurance_policies": self._list_device_assurance_policies,
            "okta.get_device_assurance_policy": self._get_device_assurance_policy,
            "okta.create_device_assurance_policy": self._create_device_assurance_policy,
            "okta.update_device_assurance_policy": self._update_device_assurance_policy,
            "okta.delete_device_assurance_policy": self._delete_device_assurance_policy,
            "okta.list_device_integrations": self._list_device_integrations,
            "okta.get_device_integration": self._get_device_integration,
            "okta.activate_device_integration": self._activate_device_integration,
            "okta.deactivate_device_integration": self._deactivate_device_integration,
            "okta.list_user_types": self._list_user_types,
            "okta.get_user_type": self._get_user_type,
            "okta.create_user_type": self._create_user_type,
            "okta.update_user_type": self._update_user_type,
            "okta.replace_user_type": self._replace_user_type,
            "okta.delete_user_type": self._delete_user_type,
            "okta.get_user_schema": self._get_user_schema,
            "okta.update_user_schema": self._update_user_schema,
            "okta.get_group_schema": self._get_group_schema,
            "okta.update_group_schema": self._update_group_schema,
            "okta.get_application_user_schema": self._get_application_user_schema,
            "okta.update_application_user_schema": self._update_application_user_schema,
            "okta.list_log_stream_schemas": self._list_log_stream_schemas,
            "okta.get_log_stream_schema": self._get_log_stream_schema,
            "okta.list_ui_schemas": self._list_ui_schemas,
            "okta.get_ui_schema": self._get_ui_schema,
            "okta.create_ui_schema": self._create_ui_schema,
            "okta.replace_ui_schema": self._replace_ui_schema,
            "okta.delete_ui_schema": self._delete_ui_schema,
            "okta.list_profile_mappings": self._list_profile_mappings,
            "okta.get_profile_mapping": self._get_profile_mapping,
            "okta.update_profile_mapping": self._update_profile_mapping,
            "okta.list_linked_object_definitions": self._list_linked_object_definitions,
            "okta.get_linked_object_definition": self._get_linked_object_definition,
            "okta.create_linked_object_definition": self._create_linked_object_definition,
            "okta.delete_linked_object_definition": self._delete_linked_object_definition,
            "okta.list_inline_hooks": self._list_inline_hooks,
            "okta.get_inline_hook": self._get_inline_hook,
            "okta.create_inline_hook": self._create_inline_hook,
            "okta.update_inline_hook": self._update_inline_hook,
            "okta.replace_inline_hook": self._replace_inline_hook,
            "okta.delete_inline_hook": self._delete_inline_hook,
            "okta.activate_inline_hook": self._activate_inline_hook,
            "okta.deactivate_inline_hook": self._deactivate_inline_hook,
            "okta.execute_inline_hook": self._execute_inline_hook,
            "okta.list_log_streams": self._list_log_streams,
            "okta.get_log_stream": self._get_log_stream,
            "okta.create_log_stream": self._create_log_stream,
            "okta.replace_log_stream": self._replace_log_stream,
            "okta.delete_log_stream": self._delete_log_stream,
            "okta.activate_log_stream": self._activate_log_stream,
            "okta.deactivate_log_stream": self._deactivate_log_stream,
            "okta.list_hook_keys": self._list_hook_keys,
            "okta.get_hook_key": self._get_hook_key,
            "okta.get_hook_public_key": self._get_hook_public_key,
            "okta.create_hook_key": self._create_hook_key,
            "okta.replace_hook_key": self._replace_hook_key,
            "okta.delete_hook_key": self._delete_hook_key,
            "okta.list_custom_roles": self._list_custom_roles,
            "okta.get_custom_role": self._get_custom_role,
            "okta.create_custom_role": self._create_custom_role,
            "okta.replace_custom_role": self._replace_custom_role,
            "okta.delete_custom_role": self._delete_custom_role,
            "okta.list_custom_role_permissions": self._list_custom_role_permissions,
            "okta.get_custom_role_permission": self._get_custom_role_permission,
            "okta.create_custom_role_permission": self._create_custom_role_permission,
            "okta.replace_custom_role_permission": self._replace_custom_role_permission,
            "okta.delete_custom_role_permission": self._delete_custom_role_permission,
            "okta.list_resource_sets": self._list_resource_sets,
            "okta.get_resource_set": self._get_resource_set,
            "okta.create_resource_set": self._create_resource_set,
            "okta.replace_resource_set": self._replace_resource_set,
            "okta.delete_resource_set": self._delete_resource_set,
            "okta.list_resource_set_resources": self._list_resource_set_resources,
            "okta.get_resource_set_resource": self._get_resource_set_resource,
            "okta.add_resource_set_resource": self._add_resource_set_resource,
            "okta.add_resource_set_resources": self._add_resource_set_resources,
            "okta.replace_resource_set_resource": self._replace_resource_set_resource,
            "okta.delete_resource_set_resource": self._delete_resource_set_resource,
            "okta.list_resource_set_bindings": self._list_resource_set_bindings,
            "okta.get_resource_set_binding": self._get_resource_set_binding,
            "okta.create_resource_set_binding": self._create_resource_set_binding,
            "okta.delete_resource_set_binding": self._delete_resource_set_binding,
            "okta.list_resource_set_binding_members": self._list_resource_set_binding_members,
            "okta.get_resource_set_binding_member": self._get_resource_set_binding_member,
            "okta.add_resource_set_binding_members": self._add_resource_set_binding_members,
            "okta.delete_resource_set_binding_member": self._delete_resource_set_binding_member,
            "okta.list_features": self._list_features,
            "okta.get_feature": self._get_feature,
            "okta.list_feature_dependencies": self._list_feature_dependencies,
            "okta.list_feature_dependents": self._list_feature_dependents,
            "okta.update_feature_lifecycle": self._update_feature_lifecycle,
            "okta.list_behavior_rules": self._list_behavior_rules,
            "okta.get_behavior_rule": self._get_behavior_rule,
            "okta.create_behavior_rule": self._create_behavior_rule,
            "okta.update_behavior_rule": self._update_behavior_rule,
            "okta.delete_behavior_rule": self._delete_behavior_rule,
            "okta.activate_behavior_rule": self._activate_behavior_rule,
            "okta.deactivate_behavior_rule": self._deactivate_behavior_rule,
            "okta.get_threat_insight_configuration": self._get_threat_insight_configuration,
            "okta.update_threat_insight_configuration": self._update_threat_insight_configuration,
            "okta.replace_api_token": self._replace_api_token,
            "okta.search_applications": self._search_applications,
            "okta.list_application_types": self._list_application_types,
            "okta.get_provisioning_connection": self._get_provisioning_connection,
            "okta.update_provisioning_connection": self._update_provisioning_connection,
            "okta.get_provisioning_connection_jwks": self._get_provisioning_connection_jwks,
            "okta.activate_provisioning_connection": self._activate_provisioning_connection,
            "okta.deactivate_provisioning_connection": self._deactivate_provisioning_connection,
            "okta.list_cross_app_access_connections": self._list_cross_app_access_connections,
            "okta.create_cross_app_access_connection": self._create_cross_app_access_connection,
            "okta.get_cross_app_access_connection": self._get_cross_app_access_connection,
            "okta.update_cross_app_access_connection": self._update_cross_app_access_connection,
            "okta.delete_cross_app_access_connection": self._delete_cross_app_access_connection,
            "okta.list_application_features": self._list_application_features,
            "okta.get_application_feature": self._get_application_feature,
            "okta.update_application_feature": self._update_application_feature,
            "okta.grant_application_scope": self._grant_application_scope,
            "okta.get_application_grant": self._get_application_grant,
            "okta.revoke_application_grant": self._revoke_application_grant,
            "okta.patch_application_group": self._patch_application_group,
            "okta.list_interclient_allowed_apps": self._list_interclient_allowed_apps,
            "okta.allow_interclient_app": self._allow_interclient_app,
            "okta.delete_interclient_allowed_app": self._delete_interclient_allowed_app,
            "okta.list_interclient_target_apps": self._list_interclient_target_apps,
            "okta.assign_application_policy": self._assign_application_policy,
            "okta.list_application_csrs": self._list_application_csrs,
            "okta.generate_application_csr": self._generate_application_csr,
            "okta.get_application_csr": self._get_application_csr,
            "okta.revoke_application_csr": self._revoke_application_csr,
            "okta.publish_application_csr": self._publish_application_csr,
            "okta.list_application_keys": self._list_application_keys,
            "okta.generate_application_key": self._generate_application_key,
            "okta.get_application_key": self._get_application_key,
            "okta.clone_application_key": self._clone_application_key,
            "okta.list_federated_claims": self._list_federated_claims,
            "okta.create_federated_claim": self._create_federated_claim,
            "okta.get_federated_claim": self._get_federated_claim,
            "okta.replace_federated_claim": self._replace_federated_claim,
            "okta.delete_federated_claim": self._delete_federated_claim,
            "okta.list_application_jwks": self._list_application_jwks,
            "okta.add_application_jwk": self._add_application_jwk,
            "okta.get_application_jwk": self._get_application_jwk,
            "okta.delete_application_jwk": self._delete_application_jwk,
            "okta.activate_application_jwk": self._activate_application_jwk,
            "okta.deactivate_application_jwk": self._deactivate_application_jwk,
            "okta.list_application_client_secrets": self._list_application_client_secrets,
            "okta.create_application_client_secret": self._create_application_client_secret,
            "okta.get_application_client_secret": self._get_application_client_secret,
            "okta.delete_application_client_secret": self._delete_application_client_secret,
            "okta.activate_application_client_secret": self._activate_application_client_secret,
            "okta.deactivate_application_client_secret": self._deactivate_application_client_secret,
            "okta.get_application_token": self._get_application_token,
            "okta.revoke_application_token": self._revoke_application_token,
            "okta.get_xaa_resource_server": self._get_xaa_resource_server,
            "okta.list_group_push_mappings": self._list_group_push_mappings,
            "okta.create_group_push_mapping": self._create_group_push_mapping,
            "okta.get_group_push_mapping": self._get_group_push_mapping,
            "okta.update_group_push_mapping": self._update_group_push_mapping,
            "okta.delete_group_push_mapping": self._delete_group_push_mapping,
            "okta.get_first_party_app_settings": self._get_first_party_app_settings,
            "okta.replace_first_party_app_settings": self._replace_first_party_app_settings,
            "okta.list_api_service_integrations": self._list_api_service_integrations,
            "okta.create_api_service_integration": self._create_api_service_integration,
            "okta.get_api_service_integration": self._get_api_service_integration,
            "okta.delete_api_service_integration": self._delete_api_service_integration,
            "okta.list_api_service_integration_secrets": self._list_api_service_integration_secrets,
            "okta.create_api_service_integration_secret": self._create_api_service_integration_secret,
            "okta.delete_api_service_integration_secret": self._delete_api_service_integration_secret,
            "okta.activate_api_service_integration_secret": self._activate_api_service_integration_secret,
            "okta.deactivate_api_service_integration_secret": self._deactivate_api_service_integration_secret,
            "okta.list_brands": self._list_brands,
            "okta.create_brand": self._create_brand,
            "okta.get_brand": self._get_brand,
            "okta.update_brand": self._update_brand,
            "okta.delete_brand": self._delete_brand,
            "okta.list_brand_domains": self._list_brand_domains,
            "okta.list_brand_themes": self._list_brand_themes,
            "okta.get_brand_theme": self._get_brand_theme,
            "okta.update_brand_theme": self._update_brand_theme,
            "okta.list_brand_well_known_uris": self._list_brand_well_known_uris,
            "okta.get_brand_well_known_uri": self._get_brand_well_known_uri,
            "okta.get_brand_well_known_uri_customized": self._get_brand_well_known_uri_customized,
            "okta.replace_brand_well_known_uri_customized": self._replace_brand_well_known_uri_customized,
            "okta.get_well_known_apple_app_site_association": self._get_well_known_apple_app_site_association,
            "okta.get_well_known_assetlinks": self._get_well_known_assetlinks,
            "okta.get_well_known_webauthn": self._get_well_known_webauthn,
            "okta.get_error_page": self._get_error_page,
            "okta.get_customized_error_page": self._get_customized_error_page,
            "okta.get_default_error_page": self._get_default_error_page,
            "okta.get_preview_error_page": self._get_preview_error_page,
            "okta.replace_customized_error_page": self._replace_customized_error_page,
            "okta.delete_customized_error_page": self._delete_customized_error_page,
            "okta.replace_preview_error_page": self._replace_preview_error_page,
            "okta.delete_preview_error_page": self._delete_preview_error_page,
            "okta.get_sign_in_page": self._get_sign_in_page,
            "okta.get_customized_sign_in_page": self._get_customized_sign_in_page,
            "okta.get_default_sign_in_page": self._get_default_sign_in_page,
            "okta.get_preview_sign_in_page": self._get_preview_sign_in_page,
            "okta.replace_customized_sign_in_page": self._replace_customized_sign_in_page,
            "okta.delete_customized_sign_in_page": self._delete_customized_sign_in_page,
            "okta.replace_preview_sign_in_page": self._replace_preview_sign_in_page,
            "okta.delete_preview_sign_in_page": self._delete_preview_sign_in_page,
            "okta.list_sign_in_widget_versions": self._list_sign_in_widget_versions,
            "okta.get_sign_out_page_settings": self._get_sign_out_page_settings,
            "okta.replace_sign_out_page_settings": self._replace_sign_out_page_settings,
            "okta.list_email_templates": self._list_email_templates,
            "okta.get_email_template": self._get_email_template,
            "okta.list_email_customizations": self._list_email_customizations,
            "okta.create_email_customization": self._create_email_customization,
            "okta.delete_email_customizations": self._delete_email_customizations,
            "okta.get_email_customization": self._get_email_customization,
            "okta.replace_email_customization": self._replace_email_customization,
            "okta.delete_email_customization": self._delete_email_customization,
            "okta.preview_email_customization": self._preview_email_customization,
            "okta.get_email_default_content": self._get_email_default_content,
            "okta.preview_email_default_content": self._preview_email_default_content,
            "okta.get_email_template_settings": self._get_email_template_settings,
            "okta.replace_email_template_settings": self._replace_email_template_settings,
            "okta.send_test_email": self._send_test_email,
            "okta.list_custom_domains": self._list_custom_domains,
            "okta.create_custom_domain": self._create_custom_domain,
            "okta.get_custom_domain": self._get_custom_domain,
            "okta.replace_custom_domain": self._replace_custom_domain,
            "okta.delete_custom_domain": self._delete_custom_domain,
            "okta.upsert_custom_domain_certificate": self._upsert_custom_domain_certificate,
            "okta.verify_custom_domain": self._verify_custom_domain,
            "okta.list_email_domains": self._list_email_domains,
            "okta.create_email_domain": self._create_email_domain,
            "okta.get_email_domain": self._get_email_domain,
            "okta.replace_email_domain": self._replace_email_domain,
            "okta.delete_email_domain": self._delete_email_domain,
            "okta.verify_email_domain": self._verify_email_domain,
            "okta.list_email_servers": self._list_email_servers,
            "okta.create_email_server": self._create_email_server,
            "okta.get_email_server": self._get_email_server,
            "okta.update_email_server": self._update_email_server,
            "okta.delete_email_server": self._delete_email_server,
            "okta.test_email_server": self._test_email_server,
            "okta.remove_email_bounces": self._remove_email_bounces,
            "okta.list_sms_templates": self._list_sms_templates,
            "okta.create_sms_template": self._create_sms_template,
            "okta.get_sms_template": self._get_sms_template,
            "okta.update_sms_template": self._update_sms_template,
            "okta.replace_sms_template": self._replace_sms_template,
            "okta.delete_sms_template": self._delete_sms_template,
            "okta.get_org_settings": self._get_org_settings,
            "okta.update_org_settings": self._update_org_settings,
            "okta.replace_org_settings": self._replace_org_settings,
            "okta.get_org_metadata": self._get_org_metadata,
            "okta.list_org_contact_types": self._list_org_contact_types,
            "okta.get_org_contact": self._get_org_contact,
            "okta.replace_org_contact": self._replace_org_contact,
            "okta.get_org_preferences": self._get_org_preferences,
            "okta.hide_end_user_footer": self._hide_end_user_footer,
            "okta.show_end_user_footer": self._show_end_user_footer,
            "okta.get_okta_communication_settings": self._get_okta_communication_settings,
            "okta.opt_in_okta_communication": self._opt_in_okta_communication,
            "okta.opt_out_okta_communication": self._opt_out_okta_communication,
            "okta.get_okta_support_settings": self._get_okta_support_settings,
            "okta.list_okta_support_cases": self._list_okta_support_cases,
            "okta.update_okta_support_case": self._update_okta_support_case,
            "okta.get_aerial_consent": self._get_aerial_consent,
            "okta.grant_aerial_consent": self._grant_aerial_consent,
            "okta.revoke_aerial_consent": self._revoke_aerial_consent,
            "okta.get_third_party_admin_setting": self._get_third_party_admin_setting,
            "okta.update_third_party_admin_setting": self._update_third_party_admin_setting,
            "okta.get_auto_assign_admin_app_setting": self._get_auto_assign_admin_app_setting,
            "okta.update_auto_assign_admin_app_setting": self._update_auto_assign_admin_app_setting,
            "okta.get_client_privileges_setting": self._get_client_privileges_setting,
            "okta.replace_client_privileges_setting": self._replace_client_privileges_setting,
            "okta.get_authenticator_settings": self._get_authenticator_settings,
            "okta.replace_authenticator_settings": self._replace_authenticator_settings,
            "okta.get_user_lockout_settings": self._get_user_lockout_settings,
            "okta.replace_user_lockout_settings": self._replace_user_lockout_settings,
            "okta.get_bot_protection_configuration": self._get_bot_protection_configuration,
            "okta.update_bot_protection_configuration": self._update_bot_protection_configuration,
            "okta.get_breached_credential_protection": self._get_breached_credential_protection,
            "okta.replace_breached_credential_protection": self._replace_breached_credential_protection,
            "okta.list_captchas": self._list_captchas,
            "okta.create_captcha": self._create_captcha,
            "okta.get_captcha": self._get_captcha,
            "okta.update_captcha": self._update_captcha,
            "okta.replace_captcha": self._replace_captcha,
            "okta.delete_captcha": self._delete_captcha,
            "okta.get_org_captcha_settings": self._get_org_captcha_settings,
            "okta.replace_org_captcha_settings": self._replace_org_captcha_settings,
            "okta.delete_org_captcha_settings": self._delete_org_captcha_settings,
            "okta.get_rate_limit_admin_notifications": self._get_rate_limit_admin_notifications,
            "okta.replace_rate_limit_admin_notifications": self._replace_rate_limit_admin_notifications,
            "okta.get_per_client_rate_limit_settings": self._get_per_client_rate_limit_settings,
            "okta.replace_per_client_rate_limit_settings": self._replace_per_client_rate_limit_settings,
            "okta.get_rate_limit_warning_threshold": self._get_rate_limit_warning_threshold,
            "okta.replace_rate_limit_warning_threshold": self._replace_rate_limit_warning_threshold,
            "okta.list_principal_rate_limits": self._list_principal_rate_limits,
            "okta.create_principal_rate_limit": self._create_principal_rate_limit,
            "okta.get_principal_rate_limit": self._get_principal_rate_limit,
            "okta.replace_principal_rate_limit": self._replace_principal_rate_limit,
            "okta.list_policy_branches": self._list_policy_branches,
            "okta.create_policy_branch": self._create_policy_branch,
            "okta.get_policy_branch": self._get_policy_branch,
            "okta.replace_policy_branch": self._replace_policy_branch,
            "okta.delete_policy_branch": self._delete_policy_branch,
            "okta.promote_policy_branch": self._promote_policy_branch,
            "okta.preview_policy_branch_promotion": self._preview_policy_branch_promotion,
            "okta.stage_policy_branch": self._stage_policy_branch,
            "okta.list_policy_branch_rules": self._list_policy_branch_rules,
            "okta.create_policy_branch_rule": self._create_policy_branch_rule,
            "okta.get_policy_branch_rule": self._get_policy_branch_rule,
            "okta.update_policy_branch_rule": self._update_policy_branch_rule,
            "okta.delete_policy_branch_rule": self._delete_policy_branch_rule,
            "okta.activate_policy_branch_rule": self._activate_policy_branch_rule,
            "okta.deactivate_policy_branch_rule": self._deactivate_policy_branch_rule,
            "okta.list_policy_history": self._list_policy_history,
            "okta.get_policy_history_entry": self._get_policy_history_entry,
            "okta.rollback_policy": self._rollback_policy,
            "okta.list_policy_history_rules": self._list_policy_history_rules,
            "okta.list_authenticator_groups": self._list_authenticator_groups,
            "okta.create_authenticator_group": self._create_authenticator_group,
            "okta.get_authenticator_group": self._get_authenticator_group,
            "okta.replace_authenticator_group": self._replace_authenticator_group,
            "okta.delete_authenticator_group": self._delete_authenticator_group,
            "okta.list_users_with_roles": self._list_users_with_roles,
            "okta.get_user_role_governance": self._get_user_role_governance,
            "okta.get_user_role_governance_grant": self._get_user_role_governance_grant,
            "okta.list_user_role_governance_grant_resources": self._list_user_role_governance_grant_resources,
            "okta.get_group_role": self._get_group_role,
            "okta.list_client_roles": self._list_client_roles,
            "okta.assign_client_role": self._assign_client_role,
            "okta.get_client_role": self._get_client_role,
            "okta.unassign_client_role": self._unassign_client_role,
            "okta.list_user_role_app_targets": self._list_user_role_app_targets,
            "okta.assign_all_apps_to_user_role": self._assign_all_apps_to_user_role,
            "okta.assign_user_role_app_target": self._assign_user_role_app_target,
            "okta.unassign_user_role_app_target": self._unassign_user_role_app_target,
            "okta.assign_user_role_app_instance_target": self._assign_user_role_app_instance_target,
            "okta.unassign_user_role_app_instance_target": self._unassign_user_role_app_instance_target,
            "okta.list_user_role_group_targets": self._list_user_role_group_targets,
            "okta.assign_user_role_group_target": self._assign_user_role_group_target,
            "okta.unassign_user_role_group_target": self._unassign_user_role_group_target,
            "okta.list_group_role_app_targets": self._list_group_role_app_targets,
            "okta.assign_group_role_app_target": self._assign_group_role_app_target,
            "okta.unassign_group_role_app_target": self._unassign_group_role_app_target,
            "okta.assign_group_role_app_instance_target": self._assign_group_role_app_instance_target,
            "okta.unassign_group_role_app_instance_target": self._unassign_group_role_app_instance_target,
            "okta.list_group_role_group_targets": self._list_group_role_group_targets,
            "okta.assign_group_role_group_target": self._assign_group_role_group_target,
            "okta.unassign_group_role_group_target": self._unassign_group_role_group_target,
            "okta.list_client_role_app_targets": self._list_client_role_app_targets,
            "okta.assign_client_role_app_target": self._assign_client_role_app_target,
            "okta.unassign_client_role_app_target": self._unassign_client_role_app_target,
            "okta.assign_client_role_app_instance_target": self._assign_client_role_app_instance_target,
            "okta.unassign_client_role_app_instance_target": self._unassign_client_role_app_instance_target,
            "okta.list_client_role_group_targets": self._list_client_role_group_targets,
            "okta.assign_client_role_group_target": self._assign_client_role_group_target,
            "okta.unassign_client_role_group_target": self._unassign_client_role_group_target,
            "okta.list_user_role_targets": self._list_user_role_targets,
            "okta.list_role_subscriptions": self._list_role_subscriptions,
            "okta.get_role_subscription": self._get_role_subscription,
            "okta.subscribe_role_notification": self._subscribe_role_notification,
            "okta.unsubscribe_role_notification": self._unsubscribe_role_notification,
            "okta.list_user_subscriptions": self._list_user_subscriptions,
            "okta.get_user_subscription": self._get_user_subscription,
            "okta.subscribe_user_notification": self._subscribe_user_notification,
            "okta.unsubscribe_user_notification": self._unsubscribe_user_notification,
            "okta.replace_user": self._replace_user,
            "okta.clear_user_chrome_data": self._clear_user_chrome_data,
            "okta.list_user_group_rules": self._list_user_group_rules,
            "okta.list_user_authenticator_enrollments": self._list_user_authenticator_enrollments,
            "okta.enroll_user_phone_authenticator": self._enroll_user_phone_authenticator,
            "okta.get_user_authenticator_enrollment": self._get_user_authenticator_enrollment,
            "okta.delete_user_authenticator_enrollment": self._delete_user_authenticator_enrollment,
            "okta.get_user_classification": self._get_user_classification,
            "okta.replace_user_classification": self._replace_user_classification,
            "okta.get_user_risk": self._get_user_risk,
            "okta.upsert_user_risk": self._upsert_user_risk,
            "okta.get_user_client_token": self._get_user_client_token,
            "okta.enroll_user_factor": self._enroll_user_factor,
            "okta.list_user_security_questions": self._list_user_security_questions,
            "okta.activate_user_factor": self._activate_user_factor,
            "okta.resend_user_factor_enrollment": self._resend_user_factor_enrollment,
            "okta.get_user_factor_transaction": self._get_user_factor_transaction,
            "okta.verify_user_factor": self._verify_user_factor,
            "okta.list_yubikey_tokens": self._list_yubikey_tokens,
            "okta.get_yubikey_token": self._get_yubikey_token,
            "okta.list_webauthn_preregistrations": self._list_webauthn_preregistrations,
            "okta.delete_webauthn_preregistration": self._delete_webauthn_preregistration,
            "okta.mark_webauthn_preregistration_error": self._mark_webauthn_preregistration_error,
            "okta.initiate_webauthn_fulfillment": self._initiate_webauthn_fulfillment,
            "okta.enroll_webauthn_preregistration": self._enroll_webauthn_preregistration,
            "okta.activate_webauthn_preregistration": self._activate_webauthn_preregistration,
            "okta.send_webauthn_preregistration_pin": self._send_webauthn_preregistration_pin,
            "okta.list_device_authenticator_enrollments": self._list_device_authenticator_enrollments,
            "okta.get_device_capabilities": self._get_device_capabilities,
            "okta.list_device_sessions": self._list_device_sessions,
            "okta.list_device_os_accounts": self._list_device_os_accounts,
            "okta.get_device_os_account": self._get_device_os_account,
            "okta.get_device_os_account_capabilities": self._get_device_os_account_capabilities,
            "okta.list_device_posture_checks": self._list_device_posture_checks,
            "okta.list_default_device_posture_checks": self._list_default_device_posture_checks,
            "okta.create_device_posture_check": self._create_device_posture_check,
            "okta.get_device_posture_check": self._get_device_posture_check,
            "okta.replace_device_posture_check": self._replace_device_posture_check,
            "okta.delete_device_posture_check": self._delete_device_posture_check,
            "okta.list_proximity_provider_types": self._list_proximity_provider_types,
            "okta.get_proximity_provider": self._get_proximity_provider,
            "okta.list_push_providers": self._list_push_providers,
            "okta.create_push_provider": self._create_push_provider,
            "okta.get_push_provider": self._get_push_provider,
            "okta.replace_push_provider": self._replace_push_provider,
            "okta.delete_push_provider": self._delete_push_provider,
            "okta.list_telephony_providers": self._list_telephony_providers,
            "okta.create_telephony_provider": self._create_telephony_provider,
            "okta.get_telephony_provider": self._get_telephony_provider,
            "okta.update_telephony_provider": self._update_telephony_provider,
            "okta.delete_telephony_provider": self._delete_telephony_provider,
            "okta.activate_telephony_provider": self._activate_telephony_provider,
            "okta.deactivate_telephony_provider": self._deactivate_telephony_provider,
            "okta.set_primary_telephony_provider": self._set_primary_telephony_provider,
            "okta.test_telephony_provider": self._test_telephony_provider,
            "okta.list_certificate_authorities": self._list_certificate_authorities,
            "okta.get_certificate_authority": self._get_certificate_authority,
            "okta.list_certificate_authority_certificates": self._list_certificate_authority_certificates,
            "okta.get_certificate_authority_certificate": self._get_certificate_authority_certificate,
            "okta.list_registration_authorities": self._list_registration_authorities,
            "okta.get_registration_authority": self._get_registration_authority,
            "okta.renew_certificate_authority": self._renew_certificate_authority,
            "okta.replace_certificate_authority_mappings": self._replace_certificate_authority_mappings,
            "okta.list_scope_certificate_authorities": self._list_scope_certificate_authorities,
            "okta.get_app_authenticator_configuration": self._get_app_authenticator_configuration,
            "okta.list_realms": self._list_realms,
            "okta.create_realm": self._create_realm,
            "okta.get_realm": self._get_realm,
            "okta.replace_realm": self._replace_realm,
            "okta.delete_realm": self._delete_realm,
            "okta.list_realm_assignments": self._list_realm_assignments,
            "okta.create_realm_assignment": self._create_realm_assignment,
            "okta.list_realm_assignment_operations": self._list_realm_assignment_operations,
            "okta.execute_realm_assignment": self._execute_realm_assignment,
            "okta.get_realm_assignment": self._get_realm_assignment,
            "okta.replace_realm_assignment": self._replace_realm_assignment,
            "okta.delete_realm_assignment": self._delete_realm_assignment,
            "okta.activate_realm_assignment": self._activate_realm_assignment,
            "okta.deactivate_realm_assignment": self._deactivate_realm_assignment,
            "okta.create_identity_source_group": self._create_identity_source_group,
            "okta.get_identity_source_group": self._get_identity_source_group,
            "okta.update_identity_source_group": self._update_identity_source_group,
            "okta.delete_identity_source_group": self._delete_identity_source_group,
            "okta.list_identity_source_group_members": self._list_identity_source_group_members,
            "okta.add_identity_source_group_member": self._add_identity_source_group_member,
            "okta.remove_identity_source_group_member": self._remove_identity_source_group_member,
            "okta.list_identity_source_sessions": self._list_identity_source_sessions,
            "okta.create_identity_source_session": self._create_identity_source_session,
            "okta.get_identity_source_session": self._get_identity_source_session,
            "okta.delete_identity_source_session": self._delete_identity_source_session,
            "okta.upload_identity_source_upsert": self._upload_identity_source_upsert,
            "okta.upload_identity_source_delete": self._upload_identity_source_delete,
            "okta.upload_identity_source_groups_upsert": self._upload_identity_source_groups_upsert,
            "okta.upload_identity_source_groups_delete": self._upload_identity_source_groups_delete,
            "okta.upload_identity_source_group_memberships_upsert": self._upload_identity_source_group_memberships_upsert,
            "okta.upload_identity_source_group_memberships_delete": self._upload_identity_source_group_memberships_delete,
            "okta.upload_identity_source_devices_upsert": self._upload_identity_source_devices_upsert,
            "okta.upload_identity_source_devices_delete": self._upload_identity_source_devices_delete,
            "okta.start_identity_source_import": self._start_identity_source_import,
            "okta.create_identity_source_user": self._create_identity_source_user,
            "okta.get_identity_source_user": self._get_identity_source_user,
            "okta.replace_identity_source_user": self._replace_identity_source_user,
            "okta.update_identity_source_user": self._update_identity_source_user,
            "okta.delete_identity_source_user": self._delete_identity_source_user,
            "okta.update_directory_group_membership": self._update_directory_group_membership,
            "okta.query_directory_group": self._query_directory_group,
            "okta.get_directory_group_query_result": self._get_directory_group_query_result,
            "okta.invoke_directory_remote_script": self._invoke_directory_remote_script,
            "okta.list_agent_pools": self._list_agent_pools,
            "okta.list_agent_pool_updates": self._list_agent_pool_updates,
            "okta.create_agent_pool_update": self._create_agent_pool_update,
            "okta.get_agent_pool_update_settings": self._get_agent_pool_update_settings,
            "okta.update_agent_pool_update_settings": self._update_agent_pool_update_settings,
            "okta.get_agent_pool_update": self._get_agent_pool_update,
            "okta.update_agent_pool_update": self._update_agent_pool_update,
            "okta.delete_agent_pool_update": self._delete_agent_pool_update,
            "okta.activate_agent_pool_update": self._activate_agent_pool_update,
            "okta.deactivate_agent_pool_update": self._deactivate_agent_pool_update,
            "okta.pause_agent_pool_update": self._pause_agent_pool_update,
            "okta.resume_agent_pool_update": self._resume_agent_pool_update,
            "okta.retry_agent_pool_update": self._retry_agent_pool_update,
            "okta.stop_agent_pool_update": self._stop_agent_pool_update,
            "okta.list_security_events_providers": self._list_security_events_providers,
            "okta.create_security_events_provider": self._create_security_events_provider,
            "okta.get_security_events_provider": self._get_security_events_provider,
            "okta.replace_security_events_provider": self._replace_security_events_provider,
            "okta.delete_security_events_provider": self._delete_security_events_provider,
            "okta.activate_security_events_provider": self._activate_security_events_provider,
            "okta.deactivate_security_events_provider": self._deactivate_security_events_provider,
            "okta.get_ssf_configuration": self._get_ssf_configuration,
            "okta.get_ssf_streams": self._get_ssf_streams,
            "okta.create_ssf_stream": self._create_ssf_stream,
            "okta.replace_ssf_stream": self._replace_ssf_stream,
            "okta.update_ssf_stream": self._update_ssf_stream,
            "okta.delete_ssf_stream": self._delete_ssf_stream,
            "okta.get_ssf_stream_status": self._get_ssf_stream_status,
            "okta.verify_ssf_stream": self._verify_ssf_stream,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Auth / HTTP plumbing -------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        domain = credentials.get("domain")
        if not domain:
            raise ExecutionError(BAD_REQUEST, "missing domain in credentials")

        api_token = credentials.get("api_token")
        access_token = credentials.get("access_token")
        if api_token:
            auth = f"SSWS {api_token}"
        elif access_token:
            auth = f"Bearer {access_token}"
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "missing api_token or access_token in credentials",
            )

        base_url = f"https://{domain}{API_PATH}"
        headers = {
            "Authorization": auth,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        return self._http_factory(base_url), headers

    @staticmethod
    def _next_after(response) -> Optional[str]:
        link = response.headers.get("Link") if response is not None else None
        if not link:
            return None
        for chunk in link.split(","):
            match = _LINK_NEXT_RE.search(chunk)
            if not match:
                continue
            url = match.group(1)
            after = parse_qs(urlparse(url).query).get("after")
            if after:
                return after[0]
        return None

    def _paged_get(
        self,
        path: str,
        params: dict,
        credentials: dict,
        query: Optional[dict] = None,
    ) -> tuple[list, Optional[str]]:
        http, headers = self._http(credentials)
        q: dict[str, str] = {"limit": str(_clamp(params.get("limit", 50), 1, 200))}
        if params.get("after"):
            q["after"] = str(params["after"])
        if query:
            q.update(query)
        resp = http.request("GET", path, params=q, headers=headers)
        body = resp.json() if resp.content else []
        if not isinstance(body, list):
            body = []
        return body, self._next_after(resp)

    def _get(self, path: str, credentials: dict, query: Optional[dict] = None) -> Any:
        http, headers = self._http(credentials)
        resp = http.request("GET", path, params=query or None, headers=headers)
        return resp.json() if resp.content else None

    def _send(
        self,
        method: str,
        path: str,
        credentials: dict,
        body: Any = None,
        query: Optional[dict] = None,
    ) -> tuple[int, Any]:
        http, headers = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": headers, "params": query or None}
        if body is not None:
            kwargs["json"] = body
        resp = http.request(method, path, **kwargs)
        return resp.status_code, (resp.json() if resp.content else None)

    def _send_pem(self, path: str, credentials: dict, pem: str) -> Any:
        http, headers = self._http(credentials)
        headers = {**headers, "Content-Type": "application/x-pem-file"}
        resp = http.request("POST", path, headers=headers, data=pem.encode("utf-8"))
        return resp.json() if resp.content else None

    def _merge_put(self, path: str, changes: dict, credentials: dict) -> Any:
        current = self._get(path, credentials)
        body = {
            k: v
            for k, v in (current if isinstance(current, dict) else {}).items()
            if k not in _READ_ONLY_KEYS
        }
        body.update(changes)
        return self._send("PUT", path, credentials, body=body)[1]

    def _resource_action(
        self, path: str, credentials: dict, id_key: str, id_value: str, action: str
    ) -> dict:
        status, _ = self._send("POST", f"{path}/lifecycle/{action}", credentials)
        return {id_key: id_value, "lifecycle": action, "http_status": status}

    def _resource_delete(
        self,
        path: str,
        credentials: dict,
        id_key: str,
        id_value: str,
        query: Optional[dict] = None,
    ) -> dict:
        status, _ = self._send("DELETE", path, credentials, query=query)
        return {id_key: id_value, "deleted": True, "http_status": status}

    def _links_page(
        self,
        path: str,
        params: dict,
        credentials: dict,
        item_key: str,
        query: Optional[dict] = None,
    ) -> tuple[list, Optional[str]]:
        q = dict(query or {})
        if params.get("after"):
            q["after"] = str(params["after"])
        payload = _as_dict(self._get(path, credentials, query=q or None))
        next_link = _as_dict(_as_dict(payload.get("_links")).get("next"))
        after = parse_qs(urlparse(str(next_link.get("href", ""))).query).get("after")
        return _as_list(payload.get(item_key)), (after[0] if after else None)

    def _url(self, credentials: dict, path: str) -> str:
        http, _ = self._http(credentials)
        return http.base_url.removesuffix(API_PATH) + path

    # -- Users ----------------------------------------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        for src, dst in (("filter", "filter"), ("q", "q"), ("search", "search")):
            if params.get(src):
                query[dst] = str(params[src])
        users, next_after = self._paged_get(
            "/users", params, credentials, query=query or None
        )
        return {
            "users": [_scrub_user(u) for u in users],
            "next_after": next_after,
        }

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/users/{user_id}", headers=headers)
        return {"user": _scrub_user(payload)}

    def _create_user(self, params: dict, credentials: dict) -> dict:
        profile = params.get("profile")
        if not isinstance(profile, dict) or not profile:
            raise ExecutionError(
                BAD_REQUEST, "create_user requires a non-empty profile object"
            )
        for required in ("firstName", "lastName", "email", "login"):
            if not profile.get(required):
                raise ExecutionError(BAD_REQUEST, f"profile.{required} is required")

        body: dict[str, Any] = {"profile": profile}
        if params.get("credentials") is not None:
            body["credentials"] = params["credentials"]
        if params.get("groupIds"):
            body["groupIds"] = [str(g) for g in params["groupIds"]]

        activate = params.get("activate", True)
        http, headers = self._http(credentials)
        query = {"activate": "true" if activate else "false"}
        payload = http.post_json("/users", json=body, params=query, headers=headers)
        return {"user": _scrub_user(payload)}

    def _lifecycle(
        self,
        params: dict,
        credentials: dict,
        op: str,
        extra_query: Optional[dict] = None,
    ) -> dict:
        user_id = _seg(params, "user_id")
        send_email = params.get("sendEmail", False)
        http, headers = self._http(credentials)
        query: dict[str, str] = dict(extra_query or {})
        if op in ("activate", "deactivate", "reactivate"):
            query["sendEmail"] = "true" if send_email else "false"
        # The body (activationUrl, activationToken, resetPasswordUrl) is never returned.
        resp = http.request(
            "POST",
            f"/users/{user_id}/lifecycle/{op}",
            params=query or None,
            headers=headers,
        )
        return {
            "user_id": user_id,
            "lifecycle": op,
            "http_status": resp.status_code,
        }

    def _activate_user(self, params: dict, credentials: dict) -> dict:
        result = self._lifecycle(params, credentials, "activate")
        result["status"] = "ACTIVE"
        return result

    def _deactivate_user(self, params: dict, credentials: dict) -> dict:
        result = self._lifecycle(params, credentials, "deactivate")
        result["status"] = "DEPROVISIONED"
        return result

    def _suspend_user(self, params: dict, credentials: dict) -> dict:
        result = self._lifecycle(params, credentials, "suspend")
        result["status"] = "SUSPENDED"
        return result

    def _unsuspend_user(self, params: dict, credentials: dict) -> dict:
        result = self._lifecycle(params, credentials, "unsuspend")
        result["status"] = "ACTIVE"
        return result

    # -- Groups ---------------------------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        for src, dst in (("filter", "filter"), ("q", "q"), ("search", "search")):
            if params.get(src):
                query[dst] = str(params[src])
        groups, next_after = self._paged_get(
            "/groups", params, credentials, query=query or None
        )
        return {"groups": groups, "next_after": next_after}

    def _list_group_members(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        users, next_after = self._paged_get(
            f"/groups/{group_id}/users", params, credentials
        )
        return {"users": users, "next_after": next_after}

    def _add_user_to_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", f"/groups/{group_id}/users/{user_id}", headers=headers
        )
        return {
            "group_id": group_id,
            "user_id": user_id,
            "http_status": resp.status_code,
        }

    def _remove_user_from_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE", f"/groups/{group_id}/users/{user_id}", headers=headers
        )
        return {
            "group_id": group_id,
            "user_id": user_id,
            "http_status": resp.status_code,
        }

    # -- Applications ---------------------------------------------------------

    def _list_applications(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        for src, dst in (("filter", "filter"), ("q", "q")):
            if params.get(src):
                query[dst] = str(params[src])
        apps, next_after = self._paged_get(
            "/apps", params, credentials, query=query or None
        )
        return {"applications": apps, "next_after": next_after}

    def _list_user_applications(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/users/{user_id}/appLinks", headers=headers)
        return {"applications": payload or []}

    def _get_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/apps/{app_id}", headers=headers)
        return {"application": _scrub_application(payload)}

    def _list_application_users(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        query: dict[str, str] = {}
        for src, dst in (("q", "q"), ("filter", "filter")):
            if params.get(src):
                query[dst] = str(params[src])
        users, next_after = self._paged_get(
            f"/apps/{app_id}/users", params, credentials, query=query or None
        )
        return {
            "users": [_scrub_app_user(u) for u in users],
            "next_after": next_after,
        }

    def _list_application_groups(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        groups, next_after = self._paged_get(
            f"/apps/{app_id}/groups", params, credentials
        )
        return {"groups": groups, "next_after": next_after}

    def _list_user_groups(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/users/{user_id}/groups", headers=headers)
        return {"groups": payload or []}

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/groups/{group_id}", headers=headers)
        return {"group": payload if isinstance(payload, dict) else {}}

    def _list_user_roles(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/users/{user_id}/roles", headers=headers)
        return {"roles": payload or []}

    def _list_user_factors(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/users/{user_id}/factors", headers=headers)
        factors = payload or []
        if not isinstance(factors, list):
            factors = []
        return {"factors": [_scrub_factor(f) for f in factors]}

    def _list_logs(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        for key in ("filter", "q", "since", "until", "sortOrder"):
            if params.get(key):
                query[key] = str(params[key])
        events, next_after = self._paged_get(
            "/logs", params, credentials, query=query or None
        )
        return {"events": events, "next_after": next_after}

    def _list_authorization_servers(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("q"):
            query["q"] = str(params["q"])
        servers, next_after = self._paged_get(
            "/authorizationServers", params, credentials, query=query or None
        )
        return {
            "authorization_servers": [_scrub_auth_server(s) for s in servers],
            "next_after": next_after,
        }

    # -- Users: profile, lifecycle, credentials -------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        return {"user": _scrub_user(self._get("/users/me", credentials))}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        profile = params.get("profile")
        if not isinstance(profile, dict) or not profile:
            raise ExecutionError(
                BAD_REQUEST, "update_user requires a non-empty profile object"
            )
        query = {"strict": "true"} if params.get("strict") else None
        _, payload = self._send(
            "POST",
            f"/users/{user_id}",
            credentials,
            body={"profile": profile},
            query=query,
        )
        return {"user": _scrub_user(payload)}

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        status, _ = self._send(
            "DELETE",
            f"/users/{user_id}",
            credentials,
            query={"sendEmail": _flag(params.get("sendEmail", False))},
        )
        return {"user_id": user_id, "http_status": status}

    def _reactivate_user(self, params: dict, credentials: dict) -> dict:
        result = self._lifecycle(params, credentials, "reactivate")
        result["status"] = "PROVISIONED"
        return result

    def _unlock_user(self, params: dict, credentials: dict) -> dict:
        result = self._lifecycle(params, credentials, "unlock")
        result["status"] = "ACTIVE"
        return result

    def _reset_user_factors(self, params: dict, credentials: dict) -> dict:
        return self._lifecycle(params, credentials, "reset_factors")

    def _expire_user_password(self, params: dict, credentials: dict) -> dict:
        result = self._lifecycle(params, credentials, "expire_password")
        result["status"] = "PASSWORD_EXPIRED"
        return result

    def _reset_user_password(self, params: dict, credentials: dict) -> dict:
        extra = {"sendEmail": "true"}
        if params.get("revokeSessions"):
            extra["revokeSessions"] = "true"
        result = self._lifecycle(params, credentials, "reset_password", extra)
        result["status"] = "RECOVERY"
        return result

    def _send_forgot_password_email(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        # sendEmail is pinned so the response never carries a resetPasswordUrl.
        status, _ = self._send(
            "POST",
            f"/users/{user_id}/credentials/forgot_password",
            credentials,
            query={"sendEmail": "true"},
        )
        return {"user_id": user_id, "http_status": status}

    def _list_user_blocks(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        return {"blocks": _as_list(self._get(f"/users/{user_id}/blocks", credentials))}

    def _revoke_user_sessions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = {
            "oauthTokens": _flag(params.get("oauthTokens", False)),
            "forgetDevices": _flag(params.get("forgetDevices", True)),
        }
        status, _ = self._send(
            "DELETE", f"/users/{user_id}/sessions", credentials, query=query
        )
        return {"user_id": user_id, "revoked": True, "http_status": status}

    def _list_user_devices(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        return {
            "devices": _as_list(self._get(f"/users/{user_id}/devices", credentials))
        }

    # -- Users: OAuth grants, clients, tokens ---------------------------------

    def _list_user_grants(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = {"scopeId": str(params["scope_id"])} if params.get("scope_id") else None
        grants, next_after = self._paged_get(
            f"/users/{user_id}/grants", params, credentials, query=query
        )
        return {"grants": grants, "next_after": next_after}

    def _get_user_grant(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        grant_id = _seg(params, "grant_id")
        payload = self._get(f"/users/{user_id}/grants/{grant_id}", credentials)
        return {"grant": _as_dict(payload)}

    def _revoke_user_grant(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        grant_id = _seg(params, "grant_id")
        status, _ = self._send(
            "DELETE", f"/users/{user_id}/grants/{grant_id}", credentials
        )
        return {"user_id": user_id, "grant_id": grant_id, "http_status": status}

    def _revoke_user_grants(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        status, _ = self._send("DELETE", f"/users/{user_id}/grants", credentials)
        return {"user_id": user_id, "revoked": True, "http_status": status}

    def _list_user_clients(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        return {
            "clients": _as_list(self._get(f"/users/{user_id}/clients", credentials))
        }

    def _list_user_client_grants(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        client_id = _seg(params, "client_id")
        grants, next_after = self._paged_get(
            f"/users/{user_id}/clients/{client_id}/grants", params, credentials
        )
        return {"grants": grants, "next_after": next_after}

    def _revoke_user_client_grants(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        client_id = _seg(params, "client_id")
        status, _ = self._send(
            "DELETE", f"/users/{user_id}/clients/{client_id}/grants", credentials
        )
        return {"user_id": user_id, "client_id": client_id, "http_status": status}

    def _list_user_client_tokens(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        client_id = _seg(params, "client_id")
        tokens, next_after = self._paged_get(
            f"/users/{user_id}/clients/{client_id}/tokens", params, credentials
        )
        return {"tokens": tokens, "next_after": next_after}

    def _revoke_user_client_tokens(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        client_id = _seg(params, "client_id")
        status, _ = self._send(
            "DELETE", f"/users/{user_id}/clients/{client_id}/tokens", credentials
        )
        return {"user_id": user_id, "client_id": client_id, "http_status": status}

    def _revoke_user_client_token(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        client_id = _seg(params, "client_id")
        token_id = _seg(params, "token_id")
        status, _ = self._send(
            "DELETE",
            f"/users/{user_id}/clients/{client_id}/tokens/{token_id}",
            credentials,
        )
        return {
            "user_id": user_id,
            "client_id": client_id,
            "token_id": token_id,
            "http_status": status,
        }

    # -- Users: linked objects, admin roles, factors --------------------------

    def _list_user_linked_objects(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        name = _seg(params, "relationship_name")
        payload = self._get(f"/users/{user_id}/linkedObjects/{name}", credentials)
        return {"linked_objects": _as_list(payload)}

    def _set_user_linked_object(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        name = _seg(params, "primary_relationship_name")
        primary_user_id = _seg(params, "primary_user_id")
        status, _ = self._send(
            "PUT",
            f"/users/{user_id}/linkedObjects/{name}/{primary_user_id}",
            credentials,
        )
        return {
            "user_id": user_id,
            "primary_user_id": primary_user_id,
            "http_status": status,
        }

    def _delete_user_linked_object(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        name = _seg(params, "relationship_name")
        status, _ = self._send(
            "DELETE", f"/users/{user_id}/linkedObjects/{name}", credentials
        )
        return {"user_id": user_id, "http_status": status}

    def _get_user_role(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_id = _seg(params, "role_assignment_id")
        payload = self._get(f"/users/{user_id}/roles/{role_id}", credentials)
        return {"role": _as_dict(payload)}

    def _assign_user_role(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        _, payload = self._send(
            "POST",
            f"/users/{user_id}/roles",
            credentials,
            body=_role_body(params),
            query=_role_query(params),
        )
        return {"role": _as_dict(payload)}

    def _unassign_user_role(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_id = _seg(params, "role_assignment_id")
        status, _ = self._send(
            "DELETE", f"/users/{user_id}/roles/{role_id}", credentials
        )
        return {
            "user_id": user_id,
            "role_assignment_id": role_id,
            "http_status": status,
        }

    def _get_user_factor(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        factor_id = _seg(params, "factor_id")
        payload = self._get(f"/users/{user_id}/factors/{factor_id}", credentials)
        return {"factor": _scrub_factor(payload)}

    def _delete_user_factor(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        factor_id = _seg(params, "factor_id")
        query = (
            {"removeRecoveryEnrollment": "true"}
            if params.get("removeRecoveryEnrollment")
            else None
        )
        status, _ = self._send(
            "DELETE",
            f"/users/{user_id}/factors/{factor_id}",
            credentials,
            query=query,
        )
        return {"user_id": user_id, "factor_id": factor_id, "http_status": status}

    def _list_supported_factors(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        payload = self._get(f"/users/{user_id}/factors/catalog", credentials)
        return {"factors": [_scrub_factor(f) for f in _as_list(payload)]}

    # -- Groups: CRUD, owners, roles ------------------------------------------

    def _create_group(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        profile: dict[str, Any] = {"name": str(name)}
        if params.get("description") is not None:
            profile["description"] = str(params["description"])
        _, payload = self._send(
            "POST", "/groups", credentials, body={"profile": profile}
        )
        return {"group": _as_dict(payload)}

    def _update_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        current = _as_dict(self._get(f"/groups/{group_id}", credentials))
        profile = dict(current.get("profile") or {})
        for key in ("name", "description"):
            if params.get(key) is not None:
                profile[key] = str(params[key])
        if not profile.get("name"):
            raise ExecutionError(BAD_REQUEST, "group profile.name is required")
        _, payload = self._send(
            "PUT", f"/groups/{group_id}", credentials, body={"profile": profile}
        )
        return {"group": _as_dict(payload)}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return self._resource_delete(
            f"/groups/{group_id}", credentials, "group_id", group_id
        )

    def _list_group_applications(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        apps, next_after = self._paged_get(
            f"/groups/{group_id}/apps", params, credentials
        )
        return {
            "applications": [_scrub_application(a) for a in apps],
            "next_after": next_after,
        }

    def _list_group_owners(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        query = {"filter": str(params["filter"])} if params.get("filter") else None
        owners, next_after = self._paged_get(
            f"/groups/{group_id}/owners", params, credentials, query=query
        )
        return {"owners": owners, "next_after": next_after}

    def _assign_group_owner(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        owner_id = _required(params, "owner_id")
        owner_type = params.get("owner_type", "USER")
        if owner_type not in ("USER", "GROUP"):
            raise ExecutionError(BAD_REQUEST, "owner_type must be USER or GROUP")
        _, payload = self._send(
            "POST",
            f"/groups/{group_id}/owners",
            credentials,
            body={"id": str(owner_id), "type": owner_type},
        )
        return {"owner": _as_dict(payload)}

    def _remove_group_owner(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        owner_id = _seg(params, "owner_id")
        status, _ = self._send(
            "DELETE", f"/groups/{group_id}/owners/{owner_id}", credentials
        )
        return {"group_id": group_id, "owner_id": owner_id, "http_status": status}

    def _list_group_roles(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        return {"roles": _as_list(self._get(f"/groups/{group_id}/roles", credentials))}

    def _assign_group_role(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        _, payload = self._send(
            "POST",
            f"/groups/{group_id}/roles",
            credentials,
            body=_role_body(params),
            query=_role_query(params),
        )
        return {"role": _as_dict(payload)}

    def _unassign_group_role(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        role_id = _seg(params, "role_assignment_id")
        status, _ = self._send(
            "DELETE", f"/groups/{group_id}/roles/{role_id}", credentials
        )
        return {
            "group_id": group_id,
            "role_assignment_id": role_id,
            "http_status": status,
        }

    # -- Group rules ----------------------------------------------------------

    def _list_group_rules(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("search"):
            query["search"] = str(params["search"])
        if params.get("expand_group_names"):
            query["expand"] = "groupIdToGroupNameMap"
        rules, next_after = self._paged_get(
            "/groups/rules", params, credentials, query=query or None
        )
        return {"rules": rules, "next_after": next_after}

    def _get_group_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        return {"rule": _as_dict(self._get(f"/groups/rules/{rule_id}", credentials))}

    def _create_group_rule(self, params: dict, credentials: dict) -> dict:
        _, payload = self._send(
            "POST", "/groups/rules", credentials, body=_group_rule_body(params)
        )
        return {"rule": _as_dict(payload)}

    def _update_group_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        body = _group_rule_body(params)
        body["id"] = rule_id
        body["status"] = "INACTIVE"
        _, payload = self._send(
            "PUT", f"/groups/rules/{rule_id}", credentials, body=body
        )
        return {"rule": _as_dict(payload)}

    def _delete_group_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        query = {"removeUsers": _flag(params.get("removeUsers", False))}
        return self._resource_delete(
            f"/groups/rules/{rule_id}", credentials, "rule_id", rule_id, query
        )

    def _activate_group_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        return self._resource_action(
            f"/groups/rules/{rule_id}", credentials, "rule_id", rule_id, "activate"
        )

    def _deactivate_group_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _seg(params, "rule_id")
        return self._resource_action(
            f"/groups/rules/{rule_id}", credentials, "rule_id", rule_id, "deactivate"
        )

    # -- Applications: CRUD, lifecycle, assignments ---------------------------

    def _create_application(self, params: dict, credentials: dict) -> dict:
        label = _required(params, "label")
        sign_on_mode = _required(params, "signOnMode")
        body: dict[str, Any] = {"label": str(label), "signOnMode": sign_on_mode}
        body.update(_pick(params, _APP_FIELDS))
        query = {"activate": _flag(params.get("activate", True))}
        _, payload = self._send("POST", "/apps", credentials, body=body, query=query)
        return {"application": _scrub_application(payload)}

    def _update_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        changes = _pick(params, ("label",) + _APP_FIELDS)
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_application needs a field to change"
            )
        payload = self._merge_put(f"/apps/{app_id}", changes, credentials)
        return {"application": _scrub_application(payload)}

    def _delete_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return self._resource_delete(f"/apps/{app_id}", credentials, "app_id", app_id)

    def _activate_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return self._resource_action(
            f"/apps/{app_id}", credentials, "app_id", app_id, "activate"
        )

    def _deactivate_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return self._resource_action(
            f"/apps/{app_id}", credentials, "app_id", app_id, "deactivate"
        )

    def _assign_user_to_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        user_id = _required(params, "user_id")
        body: dict[str, Any] = {"id": str(user_id), "scope": "USER"}
        body.update(_pick(params, ("profile", "credentials")))
        _, payload = self._send("POST", f"/apps/{app_id}/users", credentials, body=body)
        return {"assignment": _scrub_app_user(payload)}

    def _get_application_user(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        user_id = _seg(params, "user_id")
        payload = self._get(f"/apps/{app_id}/users/{user_id}", credentials)
        return {"assignment": _scrub_app_user(payload)}

    def _update_application_user(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        user_id = _seg(params, "user_id")
        body = _pick(params, ("profile", "credentials"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_application_user needs profile or credentials"
            )
        _, payload = self._send(
            "POST", f"/apps/{app_id}/users/{user_id}", credentials, body=body
        )
        return {"assignment": _scrub_app_user(payload)}

    def _unassign_user_from_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        user_id = _seg(params, "user_id")
        status, _ = self._send(
            "DELETE",
            f"/apps/{app_id}/users/{user_id}",
            credentials,
            query={"sendEmail": _flag(params.get("sendEmail", False))},
        )
        return {"app_id": app_id, "user_id": user_id, "http_status": status}

    def _assign_group_to_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        group_id = _seg(params, "group_id")
        body = _pick(params, ("priority", "profile"))
        _, payload = self._send(
            "PUT", f"/apps/{app_id}/groups/{group_id}", credentials, body=body
        )
        return {"assignment": _as_dict(payload)}

    def _get_application_group(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        group_id = _seg(params, "group_id")
        payload = self._get(f"/apps/{app_id}/groups/{group_id}", credentials)
        return {"assignment": _as_dict(payload)}

    def _unassign_group_from_application(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        group_id = _seg(params, "group_id")
        status, _ = self._send(
            "DELETE", f"/apps/{app_id}/groups/{group_id}", credentials
        )
        return {"app_id": app_id, "group_id": group_id, "http_status": status}

    def _list_application_grants(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        return {"grants": _as_list(self._get(f"/apps/{app_id}/grants", credentials))}

    def _list_application_tokens(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        tokens, next_after = self._paged_get(
            f"/apps/{app_id}/tokens", params, credentials
        )
        return {"tokens": tokens, "next_after": next_after}

    def _revoke_application_tokens(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        status, _ = self._send("DELETE", f"/apps/{app_id}/tokens", credentials)
        return {"app_id": app_id, "revoked": True, "http_status": status}

    # -- Sessions -------------------------------------------------------------

    def _get_session(self, params: dict, credentials: dict) -> dict:
        session_id = _seg(params, "session_id")
        return {"session": _as_dict(self._get(f"/sessions/{session_id}", credentials))}

    def _refresh_session(self, params: dict, credentials: dict) -> dict:
        session_id = _seg(params, "session_id")
        _, payload = self._send(
            "POST", f"/sessions/{session_id}/lifecycle/refresh", credentials
        )
        return {"session": _as_dict(payload)}

    def _revoke_session(self, params: dict, credentials: dict) -> dict:
        session_id = _seg(params, "session_id")
        status, _ = self._send("DELETE", f"/sessions/{session_id}", credentials)
        return {"session_id": session_id, "revoked": True, "http_status": status}

    # -- Trusted origins ------------------------------------------------------

    def _list_trusted_origins(self, params: dict, credentials: dict) -> dict:
        query = _pick_query(params, ("q", "filter"))
        origins, next_after = self._paged_get(
            "/trustedOrigins", params, credentials, query=query
        )
        return {"trusted_origins": origins, "next_after": next_after}

    def _get_trusted_origin(self, params: dict, credentials: dict) -> dict:
        origin_id = _seg(params, "trusted_origin_id")
        payload = self._get(f"/trustedOrigins/{origin_id}", credentials)
        return {"trusted_origin": _as_dict(payload)}

    def _create_trusted_origin(self, params: dict, credentials: dict) -> dict:
        _, payload = self._send(
            "POST", "/trustedOrigins", credentials, body=_trusted_origin_body(params)
        )
        return {"trusted_origin": _as_dict(payload)}

    def _update_trusted_origin(self, params: dict, credentials: dict) -> dict:
        origin_id = _seg(params, "trusted_origin_id")
        _, payload = self._send(
            "PUT",
            f"/trustedOrigins/{origin_id}",
            credentials,
            body=_trusted_origin_body(params),
        )
        return {"trusted_origin": _as_dict(payload)}

    def _delete_trusted_origin(self, params: dict, credentials: dict) -> dict:
        origin_id = _seg(params, "trusted_origin_id")
        return self._resource_delete(
            f"/trustedOrigins/{origin_id}", credentials, "trusted_origin_id", origin_id
        )

    def _activate_trusted_origin(self, params: dict, credentials: dict) -> dict:
        origin_id = _seg(params, "trusted_origin_id")
        return self._resource_action(
            f"/trustedOrigins/{origin_id}",
            credentials,
            "trusted_origin_id",
            origin_id,
            "activate",
        )

    def _deactivate_trusted_origin(self, params: dict, credentials: dict) -> dict:
        origin_id = _seg(params, "trusted_origin_id")
        return self._resource_action(
            f"/trustedOrigins/{origin_id}",
            credentials,
            "trusted_origin_id",
            origin_id,
            "deactivate",
        )

    # -- Network zones --------------------------------------------------------

    def _list_network_zones(self, params: dict, credentials: dict) -> dict:
        query = _pick_query(params, ("filter",))
        zones, next_after = self._paged_get("/zones", params, credentials, query=query)
        return {"zones": zones, "next_after": next_after}

    def _get_network_zone(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        return {"zone": _as_dict(self._get(f"/zones/{zone_id}", credentials))}

    def _create_network_zone(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "type": _required(params, "type"),
            "name": str(_required(params, "name")),
        }
        body.update(_pick(params, _ZONE_FIELDS))
        _, payload = self._send("POST", "/zones", credentials, body=body)
        return {"zone": _as_dict(payload)}

    def _update_network_zone(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        changes = _pick(params, ("name",) + _ZONE_FIELDS)
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_network_zone needs a field to change"
            )
        payload = self._merge_put(f"/zones/{zone_id}", changes, credentials)
        return {"zone": _as_dict(payload)}

    def _delete_network_zone(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        return self._resource_delete(
            f"/zones/{zone_id}", credentials, "zone_id", zone_id
        )

    def _activate_network_zone(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        return self._resource_action(
            f"/zones/{zone_id}", credentials, "zone_id", zone_id, "activate"
        )

    def _deactivate_network_zone(self, params: dict, credentials: dict) -> dict:
        zone_id = _seg(params, "zone_id")
        return self._resource_action(
            f"/zones/{zone_id}", credentials, "zone_id", zone_id, "deactivate"
        )

    # -- Event hooks ----------------------------------------------------------

    def _list_event_hooks(self, params: dict, credentials: dict) -> dict:
        hooks = _as_list(self._get("/eventHooks", credentials))
        return {"event_hooks": [_scrub_event_hook(h) for h in hooks]}

    def _get_event_hook(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "event_hook_id")
        payload = self._get(f"/eventHooks/{hook_id}", credentials)
        return {"event_hook": _scrub_event_hook(payload)}

    def _create_event_hook(self, params: dict, credentials: dict) -> dict:
        _, payload = self._send(
            "POST", "/eventHooks", credentials, body=_event_hook_body(params)
        )
        return {"event_hook": _scrub_event_hook(payload)}

    def _update_event_hook(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "event_hook_id")
        _, payload = self._send(
            "PUT", f"/eventHooks/{hook_id}", credentials, body=_event_hook_body(params)
        )
        return {"event_hook": _scrub_event_hook(payload)}

    def _delete_event_hook(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "event_hook_id")
        return self._resource_delete(
            f"/eventHooks/{hook_id}", credentials, "event_hook_id", hook_id
        )

    def _activate_event_hook(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "event_hook_id")
        return self._resource_action(
            f"/eventHooks/{hook_id}", credentials, "event_hook_id", hook_id, "activate"
        )

    def _deactivate_event_hook(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "event_hook_id")
        return self._resource_action(
            f"/eventHooks/{hook_id}",
            credentials,
            "event_hook_id",
            hook_id,
            "deactivate",
        )

    def _verify_event_hook(self, params: dict, credentials: dict) -> dict:
        hook_id = _seg(params, "event_hook_id")
        _, payload = self._send(
            "POST", f"/eventHooks/{hook_id}/lifecycle/verify", credentials
        )
        return {"event_hook": _scrub_event_hook(payload)}

    # -- API tokens -----------------------------------------------------------

    def _list_api_tokens(self, params: dict, credentials: dict) -> dict:
        return {"api_tokens": _as_list(self._get("/api-tokens", credentials))}

    def _get_api_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "api_token_id")
        return {
            "api_token": _as_dict(self._get(f"/api-tokens/{token_id}", credentials))
        }

    def _revoke_api_token(self, params: dict, credentials: dict) -> dict:
        token_id = _seg(params, "api_token_id")
        status, _ = self._send("DELETE", f"/api-tokens/{token_id}", credentials)
        return {"api_token_id": token_id, "revoked": True, "http_status": status}

    # -- Policies -----------------------------------------------------------------

    def _list_policies(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("status", "q", "expand", "sortBy"), required=("type",))
        items, next_after = self._paged_get(
            "/policies", params, credentials, query=query
        )
        return {"policies": items, "next_after": next_after}

    def _get_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        query = _query(params, ("expand",))
        payload = self._get(f"/policies/{policy_id}", credentials, query=query)
        return {"policy": _as_dict(payload)}

    def _create_policy(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (), flags=("activate",))
        body = _body(
            params,
            ("type", "name", "description", "priority", "conditions", "settings"),
            required=("type", "name"),
        )
        _, payload = self._send(
            "POST", "/policies", credentials, body=body, query=query
        )
        return {"policy": _as_dict(payload)}

    def _update_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        changes = _pick(
            params, ("name", "description", "priority", "conditions", "settings")
        )
        if not changes:
            raise ExecutionError(BAD_REQUEST, "update_policy needs a field to change")
        payload = self._merge_put(f"/policies/{policy_id}", changes, credentials)
        return {"policy": _as_dict(payload)}

    def _delete_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        return self._resource_delete(
            f"/policies/{policy_id}", credentials, "policy_id", policy_id
        )

    def _activate_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        return self._resource_action(
            f"/policies/{policy_id}", credentials, "policy_id", policy_id, "activate"
        )

    def _deactivate_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        return self._resource_action(
            f"/policies/{policy_id}", credentials, "policy_id", policy_id, "deactivate"
        )

    def _clone_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        _, payload = self._send("POST", f"/policies/{policy_id}/clone", credentials)
        return {"policy": _as_dict(payload)}

    def _simulate_policy(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("expand",))
        body = _body(
            params,
            ("appInstance", "policyTypes", "policyContext"),
            required=("appInstance",),
        )
        _, payload = self._send(
            "POST", "/policies/simulate", credentials, body=body, query=query
        )
        return {"simulation": payload}

    def _list_policy_mappings(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        items = _as_list(self._get(f"/policies/{policy_id}/mappings", credentials))
        return {"mappings": items}

    def _get_policy_mapping(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        policy_mapping_id = _seg(params, "policy_mapping_id")
        payload = self._get(
            f"/policies/{policy_id}/mappings/{policy_mapping_id}", credentials
        )
        return {"mapping": _as_dict(payload)}

    def _map_resource_to_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        body = _body(
            params,
            ("resourceType", "resourceId"),
            required=("resourceType", "resourceId"),
        )
        _, payload = self._send(
            "POST", f"/policies/{policy_id}/mappings", credentials, body=body
        )
        return {"mapping": _as_dict(payload)}

    def _delete_policy_mapping(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        policy_mapping_id = _seg(params, "policy_mapping_id")
        return self._resource_delete(
            f"/policies/{policy_id}/mappings/{policy_mapping_id}",
            credentials,
            "policy_mapping_id",
            policy_mapping_id,
        )

    def _list_policy_rules(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        items = _as_list(self._get(f"/policies/{policy_id}/rules", credentials))
        return {"rules": items}

    def _get_policy_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        policy_rule_id = _seg(params, "policy_rule_id")
        payload = self._get(
            f"/policies/{policy_id}/rules/{policy_rule_id}", credentials
        )
        return {"rule": _as_dict(payload)}

    def _create_policy_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        query = _query(params, (), flags=("activate",))
        body = _body(
            params,
            ("type", "name", "priority", "conditions", "actions"),
            required=("type", "name"),
        )
        _, payload = self._send(
            "POST", f"/policies/{policy_id}/rules", credentials, body=body, query=query
        )
        return {"rule": _as_dict(payload)}

    def _update_policy_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        policy_rule_id = _seg(params, "policy_rule_id")
        changes = _pick(params, ("name", "priority", "conditions", "actions"))
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_policy_rule needs a field to change"
            )
        payload = self._merge_put(
            f"/policies/{policy_id}/rules/{policy_rule_id}", changes, credentials
        )
        return {"rule": _as_dict(payload)}

    def _delete_policy_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        policy_rule_id = _seg(params, "policy_rule_id")
        return self._resource_delete(
            f"/policies/{policy_id}/rules/{policy_rule_id}",
            credentials,
            "policy_rule_id",
            policy_rule_id,
        )

    def _activate_policy_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        policy_rule_id = _seg(params, "policy_rule_id")
        return self._resource_action(
            f"/policies/{policy_id}/rules/{policy_rule_id}",
            credentials,
            "policy_rule_id",
            policy_rule_id,
            "activate",
        )

    def _deactivate_policy_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        policy_rule_id = _seg(params, "policy_rule_id")
        return self._resource_action(
            f"/policies/{policy_id}/rules/{policy_rule_id}",
            credentials,
            "policy_rule_id",
            policy_rule_id,
            "deactivate",
        )

    # -- Authorization servers ----------------------------------------------------

    def _get_authorization_server(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        payload = self._get(f"/authorizationServers/{auth_server_id}", credentials)
        return {"authorization_server": _scrub_auth_server(payload)}

    def _create_authorization_server(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("name", "description", "audiences", "issuerMode"),
            required=("name", "audiences"),
        )
        _, payload = self._send("POST", "/authorizationServers", credentials, body=body)
        return {"authorization_server": _scrub_auth_server(payload)}

    def _update_authorization_server(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        changes = _pick(params, ("name", "description", "audiences", "issuerMode"))
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_authorization_server needs a field to change"
            )
        payload = self._merge_put(
            f"/authorizationServers/{auth_server_id}", changes, credentials
        )
        return {"authorization_server": _scrub_auth_server(payload)}

    def _delete_authorization_server(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}",
            credentials,
            "auth_server_id",
            auth_server_id,
        )

    def _activate_authorization_server(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        return self._resource_action(
            f"/authorizationServers/{auth_server_id}",
            credentials,
            "auth_server_id",
            auth_server_id,
            "activate",
        )

    def _deactivate_authorization_server(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        return self._resource_action(
            f"/authorizationServers/{auth_server_id}",
            credentials,
            "auth_server_id",
            auth_server_id,
            "deactivate",
        )

    def _list_associated_authorization_servers(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        query = _query(params, ("q",), flags=("trusted",))
        items, next_after = self._paged_get(
            f"/authorizationServers/{auth_server_id}/associatedServers",
            params,
            credentials,
            query=query,
        )
        return {
            "authorization_servers": [_scrub_auth_server(i) for i in items],
            "next_after": next_after,
        }

    def _associate_authorization_servers(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        body = _body(params, ("trusted",), required=("trusted",))
        _, payload = self._send(
            "POST",
            f"/authorizationServers/{auth_server_id}/associatedServers",
            credentials,
            body=body,
        )
        return {
            "authorization_servers": [_scrub_auth_server(i) for i in _as_list(payload)]
        }

    def _delete_associated_authorization_server(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        associated_server_id = _seg(params, "associated_server_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}/associatedServers/{associated_server_id}",
            credentials,
            "associated_server_id",
            associated_server_id,
        )

    def _list_authorization_server_claims(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        items = _as_list(
            self._get(f"/authorizationServers/{auth_server_id}/claims", credentials)
        )
        return {"claims": items}

    def _get_authorization_server_claim(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        claim_id = _seg(params, "claim_id")
        payload = self._get(
            f"/authorizationServers/{auth_server_id}/claims/{claim_id}", credentials
        )
        return {"claim": _as_dict(payload)}

    def _create_authorization_server_claim(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        body = _body(
            params,
            (
                "name",
                "status",
                "claimType",
                "valueType",
                "value",
                "group_filter_type",
                "alwaysIncludeInToken",
                "conditions",
            ),
            required=("name", "claimType", "valueType", "value"),
        )
        _, payload = self._send(
            "POST",
            f"/authorizationServers/{auth_server_id}/claims",
            credentials,
            body=body,
        )
        return {"claim": _as_dict(payload)}

    def _update_authorization_server_claim(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        claim_id = _seg(params, "claim_id")
        changes = _pick(
            params,
            (
                "name",
                "status",
                "claimType",
                "valueType",
                "value",
                "group_filter_type",
                "alwaysIncludeInToken",
                "conditions",
            ),
        )
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_authorization_server_claim needs a field to change"
            )
        payload = self._merge_put(
            f"/authorizationServers/{auth_server_id}/claims/{claim_id}",
            changes,
            credentials,
        )
        return {"claim": _as_dict(payload)}

    def _delete_authorization_server_claim(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        claim_id = _seg(params, "claim_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}/claims/{claim_id}",
            credentials,
            "claim_id",
            claim_id,
        )

    def _list_authorization_server_clients(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        items = _as_list(
            self._get(f"/authorizationServers/{auth_server_id}/clients", credentials)
        )
        return {"clients": items}

    def _list_authorization_server_client_tokens(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_client_id = _seg(params, "auth_server_client_id")
        query = _query(params, ("expand",))
        items, next_after = self._paged_get(
            f"/authorizationServers/{auth_server_id}/clients/{auth_server_client_id}/tokens",
            params,
            credentials,
            query=query,
        )
        return {"tokens": items, "next_after": next_after}

    def _get_authorization_server_client_token(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_client_id = _seg(params, "auth_server_client_id")
        auth_server_token_id = _seg(params, "auth_server_token_id")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/authorizationServers/{auth_server_id}/clients/{auth_server_client_id}/tokens/{auth_server_token_id}",
            credentials,
            query=query,
        )
        return {"token": _as_dict(payload)}

    def _revoke_authorization_server_client_tokens(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_client_id = _seg(params, "auth_server_client_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}/clients/{auth_server_client_id}/tokens",
            credentials,
            "auth_server_client_id",
            auth_server_client_id,
        )

    def _revoke_authorization_server_client_token(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_client_id = _seg(params, "auth_server_client_id")
        auth_server_token_id = _seg(params, "auth_server_token_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}/clients/{auth_server_client_id}/tokens/{auth_server_token_id}",
            credentials,
            "auth_server_token_id",
            auth_server_token_id,
        )

    def _list_authorization_server_keys(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        items = _as_list(
            self._get(
                f"/authorizationServers/{auth_server_id}/credentials/keys", credentials
            )
        )
        return {"keys": items}

    def _get_authorization_server_key(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_key_id = _seg(params, "auth_server_key_id")
        payload = self._get(
            f"/authorizationServers/{auth_server_id}/credentials/keys/{auth_server_key_id}",
            credentials,
        )
        return {"key": _as_dict(payload)}

    def _rotate_authorization_server_keys(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        body = _body(params, ("use",), required=("use",))
        _, payload = self._send(
            "POST",
            f"/authorizationServers/{auth_server_id}/credentials/lifecycle/keyRotate",
            credentials,
            body=body,
        )
        return {"keys": _as_list(payload)}

    def _list_authorization_server_policies(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        items = _as_list(
            self._get(f"/authorizationServers/{auth_server_id}/policies", credentials)
        )
        return {"policies": items}

    def _get_authorization_server_policy(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        payload = self._get(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}",
            credentials,
        )
        return {"policy": _as_dict(payload)}

    def _create_authorization_server_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        body = _body(
            params,
            ("type", "name", "description", "priority", "status", "conditions"),
            required=("type", "name", "description"),
        )
        _, payload = self._send(
            "POST",
            f"/authorizationServers/{auth_server_id}/policies",
            credentials,
            body=body,
        )
        return {"policy": _as_dict(payload)}

    def _update_authorization_server_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        changes = _pick(params, ("name", "description", "priority", "conditions"))
        if not changes:
            raise ExecutionError(
                BAD_REQUEST,
                "update_authorization_server_policy needs a field to change",
            )
        payload = self._merge_put(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}",
            changes,
            credentials,
        )
        return {"policy": _as_dict(payload)}

    def _delete_authorization_server_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}",
            credentials,
            "auth_server_policy_id",
            auth_server_policy_id,
        )

    def _activate_authorization_server_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        return self._resource_action(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}",
            credentials,
            "auth_server_policy_id",
            auth_server_policy_id,
            "activate",
        )

    def _deactivate_authorization_server_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        return self._resource_action(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}",
            credentials,
            "auth_server_policy_id",
            auth_server_policy_id,
            "deactivate",
        )

    def _list_authorization_server_policy_rules(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        items = _as_list(
            self._get(
                f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}/rules",
                credentials,
            )
        )
        return {"rules": items}

    def _get_authorization_server_policy_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        auth_server_rule_id = _seg(params, "auth_server_rule_id")
        payload = self._get(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}/rules/{auth_server_rule_id}",
            credentials,
        )
        return {"rule": _as_dict(payload)}

    def _create_authorization_server_policy_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        body = _body(
            params,
            ("type", "name", "priority", "status", "conditions", "actions"),
            required=("type", "name", "conditions", "actions"),
        )
        _, payload = self._send(
            "POST",
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}/rules",
            credentials,
            body=body,
        )
        return {"rule": _as_dict(payload)}

    def _update_authorization_server_policy_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        auth_server_rule_id = _seg(params, "auth_server_rule_id")
        changes = _pick(params, ("name", "priority", "conditions", "actions"))
        if not changes:
            raise ExecutionError(
                BAD_REQUEST,
                "update_authorization_server_policy_rule needs a field to change",
            )
        payload = self._merge_put(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}/rules/{auth_server_rule_id}",
            changes,
            credentials,
        )
        return {"rule": _as_dict(payload)}

    def _delete_authorization_server_policy_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        auth_server_rule_id = _seg(params, "auth_server_rule_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}/rules/{auth_server_rule_id}",
            credentials,
            "auth_server_rule_id",
            auth_server_rule_id,
        )

    def _activate_authorization_server_policy_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        auth_server_rule_id = _seg(params, "auth_server_rule_id")
        return self._resource_action(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}/rules/{auth_server_rule_id}",
            credentials,
            "auth_server_rule_id",
            auth_server_rule_id,
            "activate",
        )

    def _deactivate_authorization_server_policy_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        auth_server_policy_id = _seg(params, "auth_server_policy_id")
        auth_server_rule_id = _seg(params, "auth_server_rule_id")
        return self._resource_action(
            f"/authorizationServers/{auth_server_id}/policies/{auth_server_policy_id}/rules/{auth_server_rule_id}",
            credentials,
            "auth_server_rule_id",
            auth_server_rule_id,
            "deactivate",
        )

    def _list_authorization_server_scopes(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        query = _query(params, ("q", "filter"))
        items, next_after = self._paged_get(
            f"/authorizationServers/{auth_server_id}/scopes",
            params,
            credentials,
            query=query,
        )
        return {"scopes": items, "next_after": next_after}

    def _get_authorization_server_scope(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        scope_id = _seg(params, "scope_id")
        payload = self._get(
            f"/authorizationServers/{auth_server_id}/scopes/{scope_id}", credentials
        )
        return {"scope": _as_dict(payload)}

    def _create_authorization_server_scope(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        body = _body(
            params,
            (
                "name",
                "displayName",
                "description",
                "consent",
                "default",
                "metadataPublish",
                "optional",
            ),
            required=("name",),
        )
        _, payload = self._send(
            "POST",
            f"/authorizationServers/{auth_server_id}/scopes",
            credentials,
            body=body,
        )
        return {"scope": _as_dict(payload)}

    def _update_authorization_server_scope(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        scope_id = _seg(params, "scope_id")
        changes = _pick(
            params,
            (
                "name",
                "displayName",
                "description",
                "consent",
                "default",
                "metadataPublish",
                "optional",
            ),
        )
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_authorization_server_scope needs a field to change"
            )
        payload = self._merge_put(
            f"/authorizationServers/{auth_server_id}/scopes/{scope_id}",
            changes,
            credentials,
        )
        return {"scope": _as_dict(payload)}

    def _delete_authorization_server_scope(
        self, params: dict, credentials: dict
    ) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        scope_id = _seg(params, "scope_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}/scopes/{scope_id}",
            credentials,
            "scope_id",
            scope_id,
        )

    def _list_resource_server_keys(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        items = _as_list(
            self._get(
                f"/authorizationServers/{auth_server_id}/resourceservercredentials/keys",
                credentials,
            )
        )
        return {"keys": items}

    def _get_resource_server_key(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        resource_server_key_id = _seg(params, "resource_server_key_id")
        payload = self._get(
            f"/authorizationServers/{auth_server_id}/resourceservercredentials/keys/{resource_server_key_id}",
            credentials,
        )
        return {"key": _as_dict(payload)}

    def _add_resource_server_key(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        body = _body(
            params,
            ("kid", "kty", "e", "n", "use", "status"),
            required=("kty", "e", "n"),
        )
        _, payload = self._send(
            "POST",
            f"/authorizationServers/{auth_server_id}/resourceservercredentials/keys",
            credentials,
            body=body,
        )
        return {"key": _as_dict(payload)}

    def _delete_resource_server_key(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        resource_server_key_id = _seg(params, "resource_server_key_id")
        return self._resource_delete(
            f"/authorizationServers/{auth_server_id}/resourceservercredentials/keys/{resource_server_key_id}",
            credentials,
            "resource_server_key_id",
            resource_server_key_id,
        )

    def _activate_resource_server_key(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        resource_server_key_id = _seg(params, "resource_server_key_id")
        return self._resource_action(
            f"/authorizationServers/{auth_server_id}/resourceservercredentials/keys/{resource_server_key_id}",
            credentials,
            "resource_server_key_id",
            resource_server_key_id,
            "activate",
        )

    def _deactivate_resource_server_key(self, params: dict, credentials: dict) -> dict:
        auth_server_id = _seg(params, "auth_server_id")
        resource_server_key_id = _seg(params, "resource_server_key_id")
        return self._resource_action(
            f"/authorizationServers/{auth_server_id}/resourceservercredentials/keys/{resource_server_key_id}",
            credentials,
            "resource_server_key_id",
            resource_server_key_id,
            "deactivate",
        )

    # -- Identity providers -------------------------------------------------------

    def _list_identity_providers(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("q", "type"))
        items, next_after = self._paged_get("/idps", params, credentials, query=query)
        return {
            "identity_providers": [_scrub_idp(i) for i in items],
            "next_after": next_after,
        }

    def _get_identity_provider(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        payload = self._get(f"/idps/{idp_id}", credentials)
        return {"identity_provider": _scrub_idp(payload)}

    def _create_identity_provider(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("type", "name", "protocol", "policy", "issuerMode", "properties"),
            required=("type", "name", "protocol"),
        )
        _, payload = self._send("POST", "/idps", credentials, body=body)
        return {"identity_provider": _scrub_idp(payload)}

    def _update_identity_provider(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        changes = _pick(
            params, ("name", "protocol", "policy", "issuerMode", "properties")
        )
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_identity_provider needs a field to change"
            )
        payload = self._merge_put(f"/idps/{idp_id}", changes, credentials)
        return {"identity_provider": _scrub_idp(payload)}

    def _delete_identity_provider(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        return self._resource_delete(f"/idps/{idp_id}", credentials, "idp_id", idp_id)

    def _activate_identity_provider(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        return self._resource_action(
            f"/idps/{idp_id}", credentials, "idp_id", idp_id, "activate"
        )

    def _deactivate_identity_provider(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        return self._resource_action(
            f"/idps/{idp_id}", credentials, "idp_id", idp_id, "deactivate"
        )

    def _list_identity_provider_keys(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._paged_get(
            "/idps/credentials/keys", params, credentials
        )
        return {"keys": items, "next_after": next_after}

    def _get_identity_provider_key(self, params: dict, credentials: dict) -> dict:
        idp_key_id = _seg(params, "idp_key_id")
        payload = self._get(f"/idps/credentials/keys/{idp_key_id}", credentials)
        return {"key": _as_dict(payload)}

    def _create_identity_provider_key(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("x5c",), required=("x5c",))
        _, payload = self._send(
            "POST", "/idps/credentials/keys", credentials, body=body
        )
        return {"key": _as_dict(payload)}

    def _replace_identity_provider_key(self, params: dict, credentials: dict) -> dict:
        idp_key_id = _seg(params, "idp_key_id")
        body = _body(params, ("x5c",), required=("x5c",))
        _, payload = self._send(
            "PUT", f"/idps/credentials/keys/{idp_key_id}", credentials, body=body
        )
        return {"key": _as_dict(payload)}

    def _delete_identity_provider_key(self, params: dict, credentials: dict) -> dict:
        idp_key_id = _seg(params, "idp_key_id")
        return self._resource_delete(
            f"/idps/credentials/keys/{idp_key_id}",
            credentials,
            "idp_key_id",
            idp_key_id,
        )

    def _list_identity_provider_csrs(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        items = _as_list(self._get(f"/idps/{idp_id}/credentials/csrs", credentials))
        return {"csrs": items}

    def _get_identity_provider_csr(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        idp_csr_id = _seg(params, "idp_csr_id")
        payload = self._get(
            f"/idps/{idp_id}/credentials/csrs/{idp_csr_id}", credentials
        )
        return {"csr": _as_dict(payload)}

    def _generate_identity_provider_csr(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        body = _body(params, ("subject", "subjectAltNames"), required=("subject",))
        _, payload = self._send(
            "POST", f"/idps/{idp_id}/credentials/csrs", credentials, body=body
        )
        return {"csr": _as_dict(payload)}

    def _revoke_identity_provider_csr(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        idp_csr_id = _seg(params, "idp_csr_id")
        return self._resource_delete(
            f"/idps/{idp_id}/credentials/csrs/{idp_csr_id}",
            credentials,
            "idp_csr_id",
            idp_csr_id,
        )

    def _publish_identity_provider_csr(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        idp_csr_id = _seg(params, "idp_csr_id")
        payload = self._send_pem(
            f"/idps/{idp_id}/credentials/csrs/{idp_csr_id}/lifecycle/publish",
            credentials,
            _pem_certificate(params),
        )
        return {"key": _as_dict(payload)}

    def _list_identity_provider_signing_keys(
        self, params: dict, credentials: dict
    ) -> dict:
        idp_id = _seg(params, "idp_id")
        items = _as_list(self._get(f"/idps/{idp_id}/credentials/keys", credentials))
        return {"keys": items}

    def _list_active_identity_provider_signing_keys(
        self, params: dict, credentials: dict
    ) -> dict:
        idp_id = _seg(params, "idp_id")
        payload = self._get(f"/idps/{idp_id}/credentials/keys/active", credentials)
        return {"keys": _as_list(payload)}

    def _get_identity_provider_signing_key(
        self, params: dict, credentials: dict
    ) -> dict:
        idp_id = _seg(params, "idp_id")
        idp_signing_key_id = _seg(params, "idp_signing_key_id")
        payload = self._get(
            f"/idps/{idp_id}/credentials/keys/{idp_signing_key_id}", credentials
        )
        return {"key": _as_dict(payload)}

    def _generate_identity_provider_signing_key(
        self, params: dict, credentials: dict
    ) -> dict:
        idp_id = _seg(params, "idp_id")
        query = _query(params, (), required=("validityYears",))
        _, payload = self._send(
            "POST",
            f"/idps/{idp_id}/credentials/keys/generate",
            credentials,
            query=query,
        )
        return {"key": _as_dict(payload)}

    def _clone_identity_provider_signing_key(
        self, params: dict, credentials: dict
    ) -> dict:
        idp_id = _seg(params, "idp_id")
        idp_signing_key_id = _seg(params, "idp_signing_key_id")
        query = _query(params, (), required=("targetIdpId",))
        _, payload = self._send(
            "POST",
            f"/idps/{idp_id}/credentials/keys/{idp_signing_key_id}/clone",
            credentials,
            query=query,
        )
        return {"key": _as_dict(payload)}

    def _list_identity_provider_users(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        query = _query(params, ("q", "expand"))
        items, next_after = self._paged_get(
            f"/idps/{idp_id}/users", params, credentials, query=query
        )
        return {"users": items, "next_after": next_after}

    def _get_identity_provider_user(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        idp_user_id = _seg(params, "idp_user_id")
        payload = self._get(f"/idps/{idp_id}/users/{idp_user_id}", credentials)
        return {"user": _as_dict(payload)}

    def _link_identity_provider_user(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        user_id = _seg(params, "user_id")
        body = _body(params, ("externalId",), required=("externalId",))
        _, payload = self._send(
            "POST", f"/idps/{idp_id}/users/{user_id}", credentials, body=body
        )
        return {"user": _as_dict(payload)}

    def _unlink_identity_provider_user(self, params: dict, credentials: dict) -> dict:
        idp_id = _seg(params, "idp_id")
        idp_user_id = _seg(params, "idp_user_id")
        return self._resource_delete(
            f"/idps/{idp_id}/users/{idp_user_id}",
            credentials,
            "idp_user_id",
            idp_user_id,
        )

    def _list_user_identity_providers(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        items = _as_list(self._get(f"/users/{user_id}/idps", credentials))
        return {"identity_providers": [_scrub_idp(i) for i in items]}

    # -- Authenticators -----------------------------------------------------------

    def _list_authenticators(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/authenticators", credentials))
        return {"authenticators": items}

    def _get_authenticator(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        payload = self._get(f"/authenticators/{authenticator_id}", credentials)
        return {"authenticator": _as_dict(payload)}

    def _create_authenticator(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (), flags=("activate",))
        body = _body(
            params,
            ("key", "name", "settings", "provider", "agreeToTerms"),
            required=("key", "name"),
        )
        _, payload = self._send(
            "POST", "/authenticators", credentials, body=body, query=query
        )
        return {"authenticator": _as_dict(payload)}

    def _update_authenticator(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        changes = _pick(params, ("name", "settings", "provider"))
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_authenticator needs a field to change"
            )
        payload = self._merge_put(
            f"/authenticators/{authenticator_id}", changes, credentials
        )
        return {"authenticator": _as_dict(payload)}

    def _activate_authenticator(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        return self._resource_action(
            f"/authenticators/{authenticator_id}",
            credentials,
            "authenticator_id",
            authenticator_id,
            "activate",
        )

    def _deactivate_authenticator(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        return self._resource_action(
            f"/authenticators/{authenticator_id}",
            credentials,
            "authenticator_id",
            authenticator_id,
            "deactivate",
        )

    def _list_authenticator_methods(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        items = _as_list(
            self._get(f"/authenticators/{authenticator_id}/methods", credentials)
        )
        return {"methods": items}

    def _get_authenticator_method(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        method_type = _seg(params, "method_type")
        payload = self._get(
            f"/authenticators/{authenticator_id}/methods/{method_type}", credentials
        )
        return {"method": _as_dict(payload)}

    def _update_authenticator_method(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        method_type = _seg(params, "method_type")
        changes = _pick(params, ("settings",))
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_authenticator_method needs a field to change"
            )
        payload = self._merge_put(
            f"/authenticators/{authenticator_id}/methods/{method_type}",
            changes,
            credentials,
        )
        return {"method": _as_dict(payload)}

    def _activate_authenticator_method(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        method_type = _seg(params, "method_type")
        return self._resource_action(
            f"/authenticators/{authenticator_id}/methods/{method_type}",
            credentials,
            "method_type",
            method_type,
            "activate",
        )

    def _deactivate_authenticator_method(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        method_type = _seg(params, "method_type")
        return self._resource_action(
            f"/authenticators/{authenticator_id}/methods/{method_type}",
            credentials,
            "method_type",
            method_type,
            "deactivate",
        )

    def _verify_webauthn_rp_id_domain(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        method_type = _seg(params, "method_type")
        status, _ = self._send(
            "POST",
            f"/authenticators/{authenticator_id}/methods/{method_type}/verify-rp-id-domain",
            credentials,
        )
        return {"method_type": method_type, "http_status": status}

    def _list_webauthn_aaguids(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        items = _as_list(
            self._get(f"/authenticators/{authenticator_id}/aaguids", credentials)
        )
        return {"aaguids": items}

    def _get_webauthn_aaguid(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        aaguid = _seg(params, "aaguid")
        payload = self._get(
            f"/authenticators/{authenticator_id}/aaguids/{aaguid}", credentials
        )
        return {"aaguid": _as_dict(payload)}

    def _create_webauthn_aaguid(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        body = _body(
            params,
            (
                "aaguid",
                "name",
                "attestationRootCertificates",
                "authenticatorCharacteristics",
            ),
            required=("aaguid",),
        )
        _, payload = self._send(
            "POST",
            f"/authenticators/{authenticator_id}/aaguids",
            credentials,
            body=body,
        )
        return {"aaguid": _as_dict(payload)}

    def _replace_webauthn_aaguid(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        aaguid = _seg(params, "aaguid")
        body = _pick(
            params,
            ("name", "attestationRootCertificates", "authenticatorCharacteristics"),
        )
        _, payload = self._send(
            "PUT",
            f"/authenticators/{authenticator_id}/aaguids/{aaguid}",
            credentials,
            body=body,
        )
        return {"aaguid": _as_dict(payload)}

    def _update_webauthn_aaguid(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        aaguid = _seg(params, "aaguid")
        body = _pick(
            params,
            ("name", "attestationRootCertificates", "authenticatorCharacteristics"),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_webauthn_aaguid needs a field to change"
            )
        _, payload = self._send(
            "PATCH",
            f"/authenticators/{authenticator_id}/aaguids/{aaguid}",
            credentials,
            body=body,
        )
        return {"aaguid": _as_dict(payload)}

    def _delete_webauthn_aaguid(self, params: dict, credentials: dict) -> dict:
        authenticator_id = _seg(params, "authenticator_id")
        aaguid = _seg(params, "aaguid")
        return self._resource_delete(
            f"/authenticators/{authenticator_id}/aaguids/{aaguid}",
            credentials,
            "aaguid",
            aaguid,
        )

    # -- Devices ------------------------------------------------------------------

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("search", "expand"))
        items, next_after = self._paged_get(
            "/devices", params, credentials, query=query
        )
        devices = [_scrub_embedded_users(d, _scrub_device_user) for d in items]
        return {"devices": devices, "next_after": next_after}

    def _get_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        payload = self._get(f"/devices/{device_id}", credentials)
        return {"device": _as_dict(payload)}

    def _delete_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._resource_delete(
            f"/devices/{device_id}", credentials, "device_id", device_id
        )

    def _activate_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._resource_action(
            f"/devices/{device_id}", credentials, "device_id", device_id, "activate"
        )

    def _deactivate_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._resource_action(
            f"/devices/{device_id}", credentials, "device_id", device_id, "deactivate"
        )

    def _suspend_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._resource_action(
            f"/devices/{device_id}", credentials, "device_id", device_id, "suspend"
        )

    def _unsuspend_device(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        return self._resource_action(
            f"/devices/{device_id}", credentials, "device_id", device_id, "unsuspend"
        )

    def _list_device_users(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        items = _as_list(self._get(f"/devices/{device_id}/users", credentials))
        return {"users": [_scrub_device_user(i) for i in items]}

    def _list_device_assurance_policies(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/device-assurances", credentials))
        return {"device_assurances": items}

    def _get_device_assurance_policy(self, params: dict, credentials: dict) -> dict:
        device_assurance_id = _seg(params, "device_assurance_id")
        payload = self._get(f"/device-assurances/{device_assurance_id}", credentials)
        return {"device_assurance": _as_dict(payload)}

    def _create_device_assurance_policy(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "name",
                "platform",
                "osVersion",
                "diskEncryptionType",
                "screenLockType",
                "jailbreak",
                "secureHardwarePresent",
                "thirdPartySignalProviders",
                "gracePeriod",
                "displayRemediationMode",
            ),
            required=("name", "platform"),
        )
        _, payload = self._send("POST", "/device-assurances", credentials, body=body)
        return {"device_assurance": _as_dict(payload)}

    def _update_device_assurance_policy(self, params: dict, credentials: dict) -> dict:
        device_assurance_id = _seg(params, "device_assurance_id")
        changes = _pick(
            params,
            (
                "name",
                "platform",
                "osVersion",
                "diskEncryptionType",
                "screenLockType",
                "jailbreak",
                "secureHardwarePresent",
                "thirdPartySignalProviders",
                "gracePeriod",
                "displayRemediationMode",
            ),
        )
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_device_assurance_policy needs a field to change"
            )
        payload = self._merge_put(
            f"/device-assurances/{device_assurance_id}", changes, credentials
        )
        return {"device_assurance": _as_dict(payload)}

    def _delete_device_assurance_policy(self, params: dict, credentials: dict) -> dict:
        device_assurance_id = _seg(params, "device_assurance_id")
        return self._resource_delete(
            f"/device-assurances/{device_assurance_id}",
            credentials,
            "device_assurance_id",
            device_assurance_id,
        )

    def _list_device_integrations(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/device-integrations", credentials))
        return {"device_integrations": items}

    def _get_device_integration(self, params: dict, credentials: dict) -> dict:
        device_integration_id = _seg(params, "device_integration_id")
        payload = self._get(
            f"/device-integrations/{device_integration_id}", credentials
        )
        return {"device_integration": _as_dict(payload)}

    def _activate_device_integration(self, params: dict, credentials: dict) -> dict:
        device_integration_id = _seg(params, "device_integration_id")
        return self._resource_action(
            f"/device-integrations/{device_integration_id}",
            credentials,
            "device_integration_id",
            device_integration_id,
            "activate",
        )

    def _deactivate_device_integration(self, params: dict, credentials: dict) -> dict:
        device_integration_id = _seg(params, "device_integration_id")
        return self._resource_action(
            f"/device-integrations/{device_integration_id}",
            credentials,
            "device_integration_id",
            device_integration_id,
            "deactivate",
        )

    # -- Directory schema ---------------------------------------------------------

    def _list_user_types(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/meta/types/user", credentials))
        return {"user_types": items}

    def _get_user_type(self, params: dict, credentials: dict) -> dict:
        user_type_id = _seg(params, "user_type_id")
        payload = self._get(f"/meta/types/user/{user_type_id}", credentials)
        return {"user_type": _as_dict(payload)}

    def _create_user_type(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("name", "displayName", "description"),
            required=("name", "displayName"),
        )
        _, payload = self._send("POST", "/meta/types/user", credentials, body=body)
        return {"user_type": _as_dict(payload)}

    def _update_user_type(self, params: dict, credentials: dict) -> dict:
        user_type_id = _seg(params, "user_type_id")
        body = _pick(params, ("displayName", "description"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_user_type needs a field to change"
            )
        _, payload = self._send(
            "POST", f"/meta/types/user/{user_type_id}", credentials, body=body
        )
        return {"user_type": _as_dict(payload)}

    def _replace_user_type(self, params: dict, credentials: dict) -> dict:
        user_type_id = _seg(params, "user_type_id")
        body = _body(
            params,
            ("name", "displayName", "description"),
            required=("name", "displayName", "description"),
        )
        _, payload = self._send(
            "PUT", f"/meta/types/user/{user_type_id}", credentials, body=body
        )
        return {"user_type": _as_dict(payload)}

    def _delete_user_type(self, params: dict, credentials: dict) -> dict:
        user_type_id = _seg(params, "user_type_id")
        return self._resource_delete(
            f"/meta/types/user/{user_type_id}",
            credentials,
            "user_type_id",
            user_type_id,
        )

    def _get_user_schema(self, params: dict, credentials: dict) -> dict:
        schema_id = _seg(params, "schema_id")
        payload = self._get(f"/meta/schemas/user/{schema_id}", credentials)
        return {"schema": _as_dict(payload)}

    def _update_user_schema(self, params: dict, credentials: dict) -> dict:
        schema_id = _seg(params, "schema_id")
        body = _body(params, ("definitions",), required=("definitions",))
        _, payload = self._send(
            "POST", f"/meta/schemas/user/{schema_id}", credentials, body=body
        )
        return {"schema": _as_dict(payload)}

    def _get_group_schema(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/meta/schemas/group/default", credentials)
        return {"schema": _as_dict(payload)}

    def _update_group_schema(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("definitions",), required=("definitions",))
        _, payload = self._send(
            "POST", "/meta/schemas/group/default", credentials, body=body
        )
        return {"schema": _as_dict(payload)}

    def _get_application_user_schema(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        payload = self._get(f"/meta/schemas/apps/{app_id}/default", credentials)
        return {"schema": _as_dict(payload)}

    def _update_application_user_schema(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(params, ("definitions",), required=("definitions",))
        _, payload = self._send(
            "POST", f"/meta/schemas/apps/{app_id}/default", credentials, body=body
        )
        return {"schema": _as_dict(payload)}

    def _list_log_stream_schemas(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/meta/schemas/logStream", credentials))
        return {"schemas": items}

    def _get_log_stream_schema(self, params: dict, credentials: dict) -> dict:
        log_stream_type = _seg(params, "log_stream_type")
        payload = self._get(f"/meta/schemas/logStream/{log_stream_type}", credentials)
        return {"schema": _as_dict(payload)}

    def _list_ui_schemas(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/meta/uischemas", credentials))
        return {"ui_schemas": items}

    def _get_ui_schema(self, params: dict, credentials: dict) -> dict:
        ui_schema_id = _seg(params, "ui_schema_id")
        payload = self._get(f"/meta/uischemas/{ui_schema_id}", credentials)
        return {"ui_schema": _as_dict(payload)}

    def _create_ui_schema(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("uiSchema",), required=("uiSchema",))
        _, payload = self._send("POST", "/meta/uischemas", credentials, body=body)
        return {"ui_schema": _as_dict(payload)}

    def _replace_ui_schema(self, params: dict, credentials: dict) -> dict:
        ui_schema_id = _seg(params, "ui_schema_id")
        body = _body(params, ("uiSchema",), required=("uiSchema",))
        _, payload = self._send(
            "PUT", f"/meta/uischemas/{ui_schema_id}", credentials, body=body
        )
        return {"ui_schema": _as_dict(payload)}

    def _delete_ui_schema(self, params: dict, credentials: dict) -> dict:
        ui_schema_id = _seg(params, "ui_schema_id")
        return self._resource_delete(
            f"/meta/uischemas/{ui_schema_id}", credentials, "ui_schema_id", ui_schema_id
        )

    def _list_profile_mappings(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("sourceId", "targetId"))
        items, next_after = self._paged_get(
            "/mappings", params, credentials, query=query
        )
        return {"mappings": items, "next_after": next_after}

    def _get_profile_mapping(self, params: dict, credentials: dict) -> dict:
        profile_mapping_id = _seg(params, "profile_mapping_id")
        payload = self._get(f"/mappings/{profile_mapping_id}", credentials)
        return {"mapping": _as_dict(payload)}

    def _update_profile_mapping(self, params: dict, credentials: dict) -> dict:
        profile_mapping_id = _seg(params, "profile_mapping_id")
        body = _body(params, ("properties",), required=("properties",))
        _, payload = self._send(
            "POST", f"/mappings/{profile_mapping_id}", credentials, body=body
        )
        return {"mapping": _as_dict(payload)}

    def _list_linked_object_definitions(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/meta/schemas/user/linkedObjects", credentials))
        return {"linked_objects": items}

    def _get_linked_object_definition(self, params: dict, credentials: dict) -> dict:
        linked_object_name = _seg(params, "linked_object_name")
        payload = self._get(
            f"/meta/schemas/user/linkedObjects/{linked_object_name}", credentials
        )
        return {"linked_object": _as_dict(payload)}

    def _create_linked_object_definition(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params, ("primary", "associated"), required=("primary", "associated")
        )
        _, payload = self._send(
            "POST", "/meta/schemas/user/linkedObjects", credentials, body=body
        )
        return {"linked_object": _as_dict(payload)}

    def _delete_linked_object_definition(self, params: dict, credentials: dict) -> dict:
        linked_object_name = _seg(params, "linked_object_name")
        return self._resource_delete(
            f"/meta/schemas/user/linkedObjects/{linked_object_name}",
            credentials,
            "linked_object_name",
            linked_object_name,
        )

    # -- Inline hooks, log streams, hook keys -------------------------------------

    def _list_inline_hooks(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("type",))
        items = _as_list(self._get("/inlineHooks", credentials, query=query))
        return {"inline_hooks": [_scrub_inline_hook(i) for i in items]}

    def _get_inline_hook(self, params: dict, credentials: dict) -> dict:
        inline_hook_id = _seg(params, "inline_hook_id")
        payload = self._get(f"/inlineHooks/{inline_hook_id}", credentials)
        return {"inline_hook": _scrub_inline_hook(payload)}

    def _create_inline_hook(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("name", "type", "version", "channel"),
            required=("name", "type", "version", "channel"),
        )
        _, payload = self._send("POST", "/inlineHooks", credentials, body=body)
        return {"inline_hook": _scrub_inline_hook(payload)}

    def _update_inline_hook(self, params: dict, credentials: dict) -> dict:
        inline_hook_id = _seg(params, "inline_hook_id")
        body = _pick(params, ("name", "version", "channel"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_inline_hook needs a field to change"
            )
        _, payload = self._send(
            "POST", f"/inlineHooks/{inline_hook_id}", credentials, body=body
        )
        return {"inline_hook": _scrub_inline_hook(payload)}

    def _replace_inline_hook(self, params: dict, credentials: dict) -> dict:
        inline_hook_id = _seg(params, "inline_hook_id")
        body = _body(
            params,
            ("name", "type", "version", "channel"),
            required=("name", "type", "version", "channel"),
        )
        _, payload = self._send(
            "PUT", f"/inlineHooks/{inline_hook_id}", credentials, body=body
        )
        return {"inline_hook": _scrub_inline_hook(payload)}

    def _delete_inline_hook(self, params: dict, credentials: dict) -> dict:
        inline_hook_id = _seg(params, "inline_hook_id")
        return self._resource_delete(
            f"/inlineHooks/{inline_hook_id}",
            credentials,
            "inline_hook_id",
            inline_hook_id,
        )

    def _activate_inline_hook(self, params: dict, credentials: dict) -> dict:
        inline_hook_id = _seg(params, "inline_hook_id")
        return self._resource_action(
            f"/inlineHooks/{inline_hook_id}",
            credentials,
            "inline_hook_id",
            inline_hook_id,
            "activate",
        )

    def _deactivate_inline_hook(self, params: dict, credentials: dict) -> dict:
        inline_hook_id = _seg(params, "inline_hook_id")
        return self._resource_action(
            f"/inlineHooks/{inline_hook_id}",
            credentials,
            "inline_hook_id",
            inline_hook_id,
            "deactivate",
        )

    def _execute_inline_hook(self, params: dict, credentials: dict) -> dict:
        inline_hook_id = _seg(params, "inline_hook_id")
        body = _required(params, "payload")
        _, payload = self._send(
            "POST", f"/inlineHooks/{inline_hook_id}/execute", credentials, body=body
        )
        return {"result": payload}

    def _list_log_streams(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("filter",))
        items, next_after = self._paged_get(
            "/logStreams", params, credentials, query=query
        )
        return {
            "log_streams": [_scrub_log_stream(i) for i in items],
            "next_after": next_after,
        }

    def _get_log_stream(self, params: dict, credentials: dict) -> dict:
        log_stream_id = _seg(params, "log_stream_id")
        payload = self._get(f"/logStreams/{log_stream_id}", credentials)
        return {"log_stream": _scrub_log_stream(payload)}

    def _create_log_stream(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params, ("type", "name", "settings"), required=("type", "name", "settings")
        )
        _, payload = self._send("POST", "/logStreams", credentials, body=body)
        return {"log_stream": _scrub_log_stream(payload)}

    def _replace_log_stream(self, params: dict, credentials: dict) -> dict:
        log_stream_id = _seg(params, "log_stream_id")
        body = _body(
            params, ("type", "name", "settings"), required=("type", "name", "settings")
        )
        _, payload = self._send(
            "PUT", f"/logStreams/{log_stream_id}", credentials, body=body
        )
        return {"log_stream": _scrub_log_stream(payload)}

    def _delete_log_stream(self, params: dict, credentials: dict) -> dict:
        log_stream_id = _seg(params, "log_stream_id")
        return self._resource_delete(
            f"/logStreams/{log_stream_id}", credentials, "log_stream_id", log_stream_id
        )

    def _activate_log_stream(self, params: dict, credentials: dict) -> dict:
        log_stream_id = _seg(params, "log_stream_id")
        return self._resource_action(
            f"/logStreams/{log_stream_id}",
            credentials,
            "log_stream_id",
            log_stream_id,
            "activate",
        )

    def _deactivate_log_stream(self, params: dict, credentials: dict) -> dict:
        log_stream_id = _seg(params, "log_stream_id")
        return self._resource_action(
            f"/logStreams/{log_stream_id}",
            credentials,
            "log_stream_id",
            log_stream_id,
            "deactivate",
        )

    def _list_hook_keys(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/hook-keys", credentials))
        return {"hook_keys": items}

    def _get_hook_key(self, params: dict, credentials: dict) -> dict:
        hook_key_id = _seg(params, "hook_key_id")
        payload = self._get(f"/hook-keys/{hook_key_id}", credentials)
        return {"hook_key": _as_dict(payload)}

    def _get_hook_public_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "key_id")
        payload = self._get(f"/hook-keys/public/{key_id}", credentials)
        return {"public_key": _as_dict(payload)}

    def _create_hook_key(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("name",), required=("name",))
        _, payload = self._send("POST", "/hook-keys", credentials, body=body)
        return {"hook_key": _as_dict(payload)}

    def _replace_hook_key(self, params: dict, credentials: dict) -> dict:
        hook_key_id = _seg(params, "hook_key_id")
        body = _body(params, ("name",), required=("name",))
        _, payload = self._send(
            "PUT", f"/hook-keys/{hook_key_id}", credentials, body=body
        )
        return {"hook_key": _as_dict(payload)}

    def _delete_hook_key(self, params: dict, credentials: dict) -> dict:
        hook_key_id = _seg(params, "hook_key_id")
        return self._resource_delete(
            f"/hook-keys/{hook_key_id}", credentials, "hook_key_id", hook_key_id
        )

    # -- Custom admin roles and resource sets -------------------------------------

    def _list_custom_roles(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._links_page("/iam/roles", params, credentials, "roles")
        return {"roles": items, "next_after": next_after}

    def _get_custom_role(self, params: dict, credentials: dict) -> dict:
        custom_role_id = _seg(params, "custom_role_id")
        payload = self._get(f"/iam/roles/{custom_role_id}", credentials)
        return {"role": _as_dict(payload)}

    def _create_custom_role(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("label", "description", "permissions"),
            required=("label", "description", "permissions"),
        )
        _, payload = self._send("POST", "/iam/roles", credentials, body=body)
        return {"role": _as_dict(payload)}

    def _replace_custom_role(self, params: dict, credentials: dict) -> dict:
        custom_role_id = _seg(params, "custom_role_id")
        body = _body(
            params, ("label", "description"), required=("label", "description")
        )
        _, payload = self._send(
            "PUT", f"/iam/roles/{custom_role_id}", credentials, body=body
        )
        return {"role": _as_dict(payload)}

    def _delete_custom_role(self, params: dict, credentials: dict) -> dict:
        custom_role_id = _seg(params, "custom_role_id")
        return self._resource_delete(
            f"/iam/roles/{custom_role_id}",
            credentials,
            "custom_role_id",
            custom_role_id,
        )

    def _list_custom_role_permissions(self, params: dict, credentials: dict) -> dict:
        custom_role_id = _seg(params, "custom_role_id")
        items, next_after = self._links_page(
            f"/iam/roles/{custom_role_id}/permissions",
            params,
            credentials,
            "permissions",
        )
        return {"permissions": items}

    def _get_custom_role_permission(self, params: dict, credentials: dict) -> dict:
        custom_role_id = _seg(params, "custom_role_id")
        permission_type = _seg(params, "permission_type")
        payload = self._get(
            f"/iam/roles/{custom_role_id}/permissions/{permission_type}", credentials
        )
        return {"permission": _as_dict(payload)}

    def _create_custom_role_permission(self, params: dict, credentials: dict) -> dict:
        custom_role_id = _seg(params, "custom_role_id")
        permission_type = _seg(params, "permission_type")
        body = _pick(params, ("conditions",))
        status, _ = self._send(
            "POST",
            f"/iam/roles/{custom_role_id}/permissions/{permission_type}",
            credentials,
            body=body,
        )
        return {"permission_type": permission_type, "http_status": status}

    def _replace_custom_role_permission(self, params: dict, credentials: dict) -> dict:
        custom_role_id = _seg(params, "custom_role_id")
        permission_type = _seg(params, "permission_type")
        body = _pick(params, ("conditions",))
        _, payload = self._send(
            "PUT",
            f"/iam/roles/{custom_role_id}/permissions/{permission_type}",
            credentials,
            body=body,
        )
        return {"permission": _as_dict(payload)}

    def _delete_custom_role_permission(self, params: dict, credentials: dict) -> dict:
        custom_role_id = _seg(params, "custom_role_id")
        permission_type = _seg(params, "permission_type")
        return self._resource_delete(
            f"/iam/roles/{custom_role_id}/permissions/{permission_type}",
            credentials,
            "permission_type",
            permission_type,
        )

    def _list_resource_sets(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._links_page(
            "/iam/resource-sets", params, credentials, "resource-sets"
        )
        return {"resource_sets": items, "next_after": next_after}

    def _get_resource_set(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        payload = self._get(f"/iam/resource-sets/{resource_set_id}", credentials)
        return {"resource_set": _as_dict(payload)}

    def _create_resource_set(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("label", "description", "resources"),
            required=("label", "description", "resources"),
        )
        _, payload = self._send("POST", "/iam/resource-sets", credentials, body=body)
        return {"resource_set": _as_dict(payload)}

    def _replace_resource_set(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        body = _body(
            params, ("label", "description"), required=("label", "description")
        )
        _, payload = self._send(
            "PUT", f"/iam/resource-sets/{resource_set_id}", credentials, body=body
        )
        return {"resource_set": _as_dict(payload)}

    def _delete_resource_set(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        return self._resource_delete(
            f"/iam/resource-sets/{resource_set_id}",
            credentials,
            "resource_set_id",
            resource_set_id,
        )

    def _list_resource_set_resources(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        items, next_after = self._links_page(
            f"/iam/resource-sets/{resource_set_id}/resources",
            params,
            credentials,
            "resources",
        )
        return {"resources": items, "next_after": next_after}

    def _get_resource_set_resource(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        resource_id = _seg(params, "resource_id")
        payload = self._get(
            f"/iam/resource-sets/{resource_set_id}/resources/{resource_id}", credentials
        )
        return {"resource": _as_dict(payload)}

    def _add_resource_set_resource(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        body = _body(
            params,
            ("resourceOrnOrUrl", "conditions"),
            required=("resourceOrnOrUrl", "conditions"),
        )
        _, payload = self._send(
            "POST",
            f"/iam/resource-sets/{resource_set_id}/resources",
            credentials,
            body=body,
        )
        return {"resource": _as_dict(payload)}

    def _add_resource_set_resources(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        body = _body(params, ("additions",), required=("additions",))
        _, payload = self._send(
            "PATCH",
            f"/iam/resource-sets/{resource_set_id}/resources",
            credentials,
            body=body,
        )
        return {"resource_set": _as_dict(payload)}

    def _replace_resource_set_resource(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        resource_id = _seg(params, "resource_id")
        body = _body(params, ("conditions",), required=("conditions",))
        _, payload = self._send(
            "PUT",
            f"/iam/resource-sets/{resource_set_id}/resources/{resource_id}",
            credentials,
            body=body,
        )
        return {"resource": _as_dict(payload)}

    def _delete_resource_set_resource(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        resource_id = _seg(params, "resource_id")
        return self._resource_delete(
            f"/iam/resource-sets/{resource_set_id}/resources/{resource_id}",
            credentials,
            "resource_id",
            resource_id,
        )

    def _list_resource_set_bindings(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        items, next_after = self._links_page(
            f"/iam/resource-sets/{resource_set_id}/bindings",
            params,
            credentials,
            "roles",
        )
        return {"roles": items, "next_after": next_after}

    def _get_resource_set_binding(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        binding_role_id = _seg(params, "binding_role_id")
        payload = self._get(
            f"/iam/resource-sets/{resource_set_id}/bindings/{binding_role_id}",
            credentials,
        )
        return {"binding": _as_dict(payload)}

    def _create_resource_set_binding(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        body = _body(params, ("role", "members"), required=("role", "members"))
        _, payload = self._send(
            "POST",
            f"/iam/resource-sets/{resource_set_id}/bindings",
            credentials,
            body=body,
        )
        return {"binding": _as_dict(payload)}

    def _delete_resource_set_binding(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        binding_role_id = _seg(params, "binding_role_id")
        return self._resource_delete(
            f"/iam/resource-sets/{resource_set_id}/bindings/{binding_role_id}",
            credentials,
            "binding_role_id",
            binding_role_id,
        )

    def _list_resource_set_binding_members(
        self, params: dict, credentials: dict
    ) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        binding_role_id = _seg(params, "binding_role_id")
        items, next_after = self._links_page(
            f"/iam/resource-sets/{resource_set_id}/bindings/{binding_role_id}/members",
            params,
            credentials,
            "members",
        )
        return {"members": items, "next_after": next_after}

    def _get_resource_set_binding_member(self, params: dict, credentials: dict) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        binding_role_id = _seg(params, "binding_role_id")
        member_id = _seg(params, "member_id")
        payload = self._get(
            f"/iam/resource-sets/{resource_set_id}/bindings/{binding_role_id}/members/{member_id}",
            credentials,
        )
        return {"member": _as_dict(payload)}

    def _add_resource_set_binding_members(
        self, params: dict, credentials: dict
    ) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        binding_role_id = _seg(params, "binding_role_id")
        body = _body(params, ("additions",), required=("additions",))
        _, payload = self._send(
            "PATCH",
            f"/iam/resource-sets/{resource_set_id}/bindings/{binding_role_id}/members",
            credentials,
            body=body,
        )
        return {"binding": _as_dict(payload)}

    def _delete_resource_set_binding_member(
        self, params: dict, credentials: dict
    ) -> dict:
        resource_set_id = _seg(params, "resource_set_id")
        binding_role_id = _seg(params, "binding_role_id")
        member_id = _seg(params, "member_id")
        return self._resource_delete(
            f"/iam/resource-sets/{resource_set_id}/bindings/{binding_role_id}/members/{member_id}",
            credentials,
            "member_id",
            member_id,
        )

    # -- Org security features ----------------------------------------------------

    def _list_features(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/features", credentials))
        return {"features": items}

    def _get_feature(self, params: dict, credentials: dict) -> dict:
        feature_id = _seg(params, "feature_id")
        payload = self._get(f"/features/{feature_id}", credentials)
        return {"feature": _as_dict(payload)}

    def _list_feature_dependencies(self, params: dict, credentials: dict) -> dict:
        feature_id = _seg(params, "feature_id")
        items = _as_list(self._get(f"/features/{feature_id}/dependencies", credentials))
        return {"features": items}

    def _list_feature_dependents(self, params: dict, credentials: dict) -> dict:
        feature_id = _seg(params, "feature_id")
        items = _as_list(self._get(f"/features/{feature_id}/dependents", credentials))
        return {"features": items}

    def _update_feature_lifecycle(self, params: dict, credentials: dict) -> dict:
        feature_id = _seg(params, "feature_id")
        lifecycle = _seg(params, "lifecycle")
        query = _query(params, ("mode",))
        _, payload = self._send(
            "POST", f"/features/{feature_id}/{lifecycle}", credentials, query=query
        )
        return {"feature": _as_dict(payload)}

    def _list_behavior_rules(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/behaviors", credentials))
        return {"behaviors": items}

    def _get_behavior_rule(self, params: dict, credentials: dict) -> dict:
        behavior_id = _seg(params, "behavior_id")
        payload = self._get(f"/behaviors/{behavior_id}", credentials)
        return {"behavior": _as_dict(payload)}

    def _create_behavior_rule(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("name", "type", "settings"), required=("name", "type"))
        _, payload = self._send("POST", "/behaviors", credentials, body=body)
        return {"behavior": _as_dict(payload)}

    def _update_behavior_rule(self, params: dict, credentials: dict) -> dict:
        behavior_id = _seg(params, "behavior_id")
        changes = _pick(params, ("name", "settings"))
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_behavior_rule needs a field to change"
            )
        payload = self._merge_put(f"/behaviors/{behavior_id}", changes, credentials)
        return {"behavior": _as_dict(payload)}

    def _delete_behavior_rule(self, params: dict, credentials: dict) -> dict:
        behavior_id = _seg(params, "behavior_id")
        return self._resource_delete(
            f"/behaviors/{behavior_id}", credentials, "behavior_id", behavior_id
        )

    def _activate_behavior_rule(self, params: dict, credentials: dict) -> dict:
        behavior_id = _seg(params, "behavior_id")
        return self._resource_action(
            f"/behaviors/{behavior_id}",
            credentials,
            "behavior_id",
            behavior_id,
            "activate",
        )

    def _deactivate_behavior_rule(self, params: dict, credentials: dict) -> dict:
        behavior_id = _seg(params, "behavior_id")
        return self._resource_action(
            f"/behaviors/{behavior_id}",
            credentials,
            "behavior_id",
            behavior_id,
            "deactivate",
        )

    def _get_threat_insight_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._get("/threats/configuration", credentials)
        return {"configuration": _as_dict(payload)}

    def _update_threat_insight_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("action", "excludeZones"), required=("action",))
        _, payload = self._send(
            "POST", "/threats/configuration", credentials, body=body
        )
        return {"configuration": _as_dict(payload)}

    # -- Application extras -------------------------------------------------------

    def _replace_api_token(self, params: dict, credentials: dict) -> dict:
        api_token_id = _seg(params, "api_token_id")
        body = _body(params, ("name", "network", "userId"), required=("name",))
        _, payload = self._send(
            "PUT", f"/api-tokens/{api_token_id}", credentials, body=body
        )
        return {"api_token": _as_dict(payload)}

    def _search_applications(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("q", "status", "types", "labels"))
        items, next_after = self._paged_get(
            "/apps/search", params, credentials, query=query
        )
        return {
            "applications": [_scrub_application(i) for i in items],
            "next_after": next_after,
        }

    def _list_application_types(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/apps/types", credentials))
        return {"app_types": items}

    def _get_provisioning_connection(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        payload = self._get(f"/apps/{app_id}/connections/default", credentials)
        return {"connection": _scrub_provisioning_connection(payload)}

    def _update_provisioning_connection(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        query = _query(params, (), flags=("activate",))
        body = _body(params, ("profile", "baseUrl"), required=("profile",))
        _, payload = self._send(
            "POST",
            f"/apps/{app_id}/connections/default",
            credentials,
            body=body,
            query=query,
        )
        return {"connection": _scrub_provisioning_connection(payload)}

    def _get_provisioning_connection_jwks(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        payload = self._get(f"/apps/{app_id}/connections/default/jwks", credentials)
        return {"jwks": _as_dict(payload)}

    def _activate_provisioning_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        return self._resource_action(
            f"/apps/{app_id}/connections/default",
            credentials,
            "app_id",
            app_id,
            "activate",
        )

    def _deactivate_provisioning_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        return self._resource_action(
            f"/apps/{app_id}/connections/default",
            credentials,
            "app_id",
            app_id,
            "deactivate",
        )

    def _list_cross_app_access_connections(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        query = _query(
            params, ("status", "requestingAppId", "resourceAppId", "activeAppsOnly")
        )
        items, next_after = self._paged_get(
            f"/apps/{app_id}/cwo/connections", params, credentials, query=query
        )
        return {"connections": items, "next_after": next_after}

    def _create_cross_app_access_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(
            params,
            ("requestingAppInstanceId", "resourceAppInstanceId", "status"),
            required=("requestingAppInstanceId", "resourceAppInstanceId"),
        )
        _, payload = self._send(
            "POST", f"/apps/{app_id}/cwo/connections", credentials, body=body
        )
        return {"connection": _as_dict(payload)}

    def _get_cross_app_access_connection(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        cwo_connection_id = _seg(params, "cwo_connection_id")
        payload = self._get(
            f"/apps/{app_id}/cwo/connections/{cwo_connection_id}", credentials
        )
        return {"connection": _as_dict(payload)}

    def _update_cross_app_access_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        cwo_connection_id = _seg(params, "cwo_connection_id")
        body = _body(params, ("status",), required=("status",))
        _, payload = self._send(
            "PATCH",
            f"/apps/{app_id}/cwo/connections/{cwo_connection_id}",
            credentials,
            body=body,
        )
        return {"connection": _as_dict(payload)}

    def _delete_cross_app_access_connection(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        cwo_connection_id = _seg(params, "cwo_connection_id")
        return self._resource_delete(
            f"/apps/{app_id}/cwo/connections/{cwo_connection_id}",
            credentials,
            "cwo_connection_id",
            cwo_connection_id,
        )

    def _list_application_features(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        items = _as_list(self._get(f"/apps/{app_id}/features", credentials))
        return {"features": items}

    def _get_application_feature(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        feature_name = _seg(params, "feature_name")
        payload = self._get(f"/apps/{app_id}/features/{feature_name}", credentials)
        return {"feature": _as_dict(payload)}

    def _update_application_feature(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        feature_name = _seg(params, "feature_name")
        body = _required(params, "capabilities")
        _, payload = self._send(
            "PUT", f"/apps/{app_id}/features/{feature_name}", credentials, body=body
        )
        return {"feature": _as_dict(payload)}

    def _grant_application_scope(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(params, ("issuer", "scopeId"), required=("issuer", "scopeId"))
        _, payload = self._send(
            "POST", f"/apps/{app_id}/grants", credentials, body=body
        )
        return {"grant": _as_dict(payload)}

    def _get_application_grant(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_grant_id = _seg(params, "app_grant_id")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/apps/{app_id}/grants/{app_grant_id}", credentials, query=query
        )
        return {"grant": _as_dict(payload)}

    def _revoke_application_grant(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_grant_id = _seg(params, "app_grant_id")
        return self._resource_delete(
            f"/apps/{app_id}/grants/{app_grant_id}",
            credentials,
            "app_grant_id",
            app_grant_id,
        )

    def _patch_application_group(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        group_id = _seg(params, "group_id")
        body = _required(params, "operations")
        _, payload = self._send(
            "PATCH", f"/apps/{app_id}/groups/{group_id}", credentials, body=body
        )
        return {"assignment": _as_dict(payload)}

    def _list_interclient_allowed_apps(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        items, next_after = self._paged_get(
            f"/apps/{app_id}/interclient-allowed-apps", params, credentials
        )
        return {"apps": items, "next_after": next_after}

    def _allow_interclient_app(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(params, ("id",), required=("id",))
        _, payload = self._send(
            "POST", f"/apps/{app_id}/interclient-allowed-apps", credentials, body=body
        )
        return {"mapping": _as_dict(payload)}

    def _delete_interclient_allowed_app(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        allowed_app_id = _seg(params, "allowed_app_id")
        return self._resource_delete(
            f"/apps/{app_id}/interclient-allowed-apps/{allowed_app_id}",
            credentials,
            "allowed_app_id",
            allowed_app_id,
        )

    def _list_interclient_target_apps(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        items, next_after = self._paged_get(
            f"/apps/{app_id}/interclient-target-apps", params, credentials
        )
        return {"apps": items, "next_after": next_after}

    def _assign_application_policy(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        policy_id = _seg(params, "policy_id")
        status, _ = self._send(
            "PUT", f"/apps/{app_id}/policies/{policy_id}", credentials
        )
        return {"policy_id": policy_id, "http_status": status}

    def _list_application_csrs(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        items = _as_list(self._get(f"/apps/{app_id}/credentials/csrs", credentials))
        return {"csrs": items}

    def _generate_application_csr(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(params, ("subject", "subjectAltNames"), required=("subject",))
        _, payload = self._send(
            "POST", f"/apps/{app_id}/credentials/csrs", credentials, body=body
        )
        return {"csr": _as_dict(payload)}

    def _get_application_csr(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_csr_id = _seg(params, "app_csr_id")
        payload = self._get(
            f"/apps/{app_id}/credentials/csrs/{app_csr_id}", credentials
        )
        return {"csr": _as_dict(payload)}

    def _revoke_application_csr(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_csr_id = _seg(params, "app_csr_id")
        return self._resource_delete(
            f"/apps/{app_id}/credentials/csrs/{app_csr_id}",
            credentials,
            "app_csr_id",
            app_csr_id,
        )

    def _publish_application_csr(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_csr_id = _seg(params, "app_csr_id")
        payload = self._send_pem(
            f"/apps/{app_id}/credentials/csrs/{app_csr_id}/lifecycle/publish",
            credentials,
            _pem_certificate(params),
        )
        return {"key": _as_dict(payload)}

    def _list_application_keys(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        items = _as_list(self._get(f"/apps/{app_id}/credentials/keys", credentials))
        return {"keys": items}

    def _generate_application_key(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        query = _query(params, (), required=("validityYears",))
        _, payload = self._send(
            "POST",
            f"/apps/{app_id}/credentials/keys/generate",
            credentials,
            query=query,
        )
        return {"key": _as_dict(payload)}

    def _get_application_key(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_key_id = _seg(params, "app_key_id")
        payload = self._get(
            f"/apps/{app_id}/credentials/keys/{app_key_id}", credentials
        )
        return {"key": _as_dict(payload)}

    def _clone_application_key(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_key_id = _seg(params, "app_key_id")
        query = _query(params, (), required=("targetAid",))
        _, payload = self._send(
            "POST",
            f"/apps/{app_id}/credentials/keys/{app_key_id}/clone",
            credentials,
            query=query,
        )
        return {"key": _as_dict(payload)}

    def _list_federated_claims(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        items = _as_list(self._get(f"/apps/{app_id}/federated-claims", credentials))
        return {"claims": items}

    def _create_federated_claim(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(params, ("name", "expression"), required=("name", "expression"))
        _, payload = self._send(
            "POST", f"/apps/{app_id}/federated-claims", credentials, body=body
        )
        return {"claim": _as_dict(payload)}

    def _get_federated_claim(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        federated_claim_id = _seg(params, "federated_claim_id")
        payload = self._get(
            f"/apps/{app_id}/federated-claims/{federated_claim_id}", credentials
        )
        return {"claim": _as_dict(payload)}

    def _replace_federated_claim(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        federated_claim_id = _seg(params, "federated_claim_id")
        body = _body(params, ("name", "expression"), required=("name", "expression"))
        _, payload = self._send(
            "PUT",
            f"/apps/{app_id}/federated-claims/{federated_claim_id}",
            credentials,
            body=body,
        )
        return {"claim": _as_dict(payload)}

    def _delete_federated_claim(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        federated_claim_id = _seg(params, "federated_claim_id")
        return self._resource_delete(
            f"/apps/{app_id}/federated-claims/{federated_claim_id}",
            credentials,
            "federated_claim_id",
            federated_claim_id,
        )

    def _list_application_jwks(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        items = _as_list(self._get(f"/apps/{app_id}/credentials/jwks", credentials))
        return {"keys": items}

    def _add_application_jwk(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(
            params,
            ("kid", "kty", "e", "n", "x", "y", "crv", "use", "status"),
            required=("kty",),
        )
        _, payload = self._send(
            "POST", f"/apps/{app_id}/credentials/jwks", credentials, body=body
        )
        return {"key": _as_dict(payload)}

    def _get_application_jwk(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        jwk_id = _seg(params, "jwk_id")
        payload = self._get(f"/apps/{app_id}/credentials/jwks/{jwk_id}", credentials)
        return {"key": _as_dict(payload)}

    def _delete_application_jwk(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        jwk_id = _seg(params, "jwk_id")
        return self._resource_delete(
            f"/apps/{app_id}/credentials/jwks/{jwk_id}", credentials, "jwk_id", jwk_id
        )

    def _activate_application_jwk(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        jwk_id = _seg(params, "jwk_id")
        return self._resource_action(
            f"/apps/{app_id}/credentials/jwks/{jwk_id}",
            credentials,
            "jwk_id",
            jwk_id,
            "activate",
        )

    def _deactivate_application_jwk(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        jwk_id = _seg(params, "jwk_id")
        return self._resource_action(
            f"/apps/{app_id}/credentials/jwks/{jwk_id}",
            credentials,
            "jwk_id",
            jwk_id,
            "deactivate",
        )

    def _list_application_client_secrets(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        items = _as_list(self._get(f"/apps/{app_id}/credentials/secrets", credentials))
        return {"client_secrets": [_scrub_client_secret(i) for i in items]}

    def _create_application_client_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        body = _pick(params, ("status",))
        _, payload = self._send(
            "POST", f"/apps/{app_id}/credentials/secrets", credentials, body=body
        )
        return {"client_secret": _scrub_client_secret(payload)}

    def _get_application_client_secret(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        client_secret_id = _seg(params, "client_secret_id")
        payload = self._get(
            f"/apps/{app_id}/credentials/secrets/{client_secret_id}", credentials
        )
        return {"client_secret": _scrub_client_secret(payload)}

    def _delete_application_client_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        client_secret_id = _seg(params, "client_secret_id")
        return self._resource_delete(
            f"/apps/{app_id}/credentials/secrets/{client_secret_id}",
            credentials,
            "client_secret_id",
            client_secret_id,
        )

    def _activate_application_client_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        client_secret_id = _seg(params, "client_secret_id")
        return self._resource_action(
            f"/apps/{app_id}/credentials/secrets/{client_secret_id}",
            credentials,
            "client_secret_id",
            client_secret_id,
            "activate",
        )

    def _deactivate_application_client_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        app_id = _seg(params, "app_id")
        client_secret_id = _seg(params, "client_secret_id")
        return self._resource_action(
            f"/apps/{app_id}/credentials/secrets/{client_secret_id}",
            credentials,
            "client_secret_id",
            client_secret_id,
            "deactivate",
        )

    def _get_application_token(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_token_id = _seg(params, "app_token_id")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/apps/{app_id}/tokens/{app_token_id}", credentials, query=query
        )
        return {"token": _as_dict(payload)}

    def _revoke_application_token(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        app_token_id = _seg(params, "app_token_id")
        return self._resource_delete(
            f"/apps/{app_id}/tokens/{app_token_id}",
            credentials,
            "app_token_id",
            app_token_id,
        )

    def _get_xaa_resource_server(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        payload = self._get(f"/apps/{app_id}/xaa/resource-server", credentials)
        return {"resource_server": _as_dict(payload)}

    def _list_group_push_mappings(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        query = _query(params, ("lastUpdated", "sourceGroupId", "status"))
        items, next_after = self._paged_get(
            f"/apps/{app_id}/group-push/mappings", params, credentials, query=query
        )
        return {"mappings": items, "next_after": next_after}

    def _create_group_push_mapping(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        body = _body(
            params,
            (
                "sourceGroupId",
                "targetGroupId",
                "targetGroupName",
                "status",
                "appConfig",
            ),
            required=("sourceGroupId",),
        )
        _, payload = self._send(
            "POST", f"/apps/{app_id}/group-push/mappings", credentials, body=body
        )
        return {"mapping": _as_dict(payload)}

    def _get_group_push_mapping(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        group_push_mapping_id = _seg(params, "group_push_mapping_id")
        payload = self._get(
            f"/apps/{app_id}/group-push/mappings/{group_push_mapping_id}", credentials
        )
        return {"mapping": _as_dict(payload)}

    def _update_group_push_mapping(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        group_push_mapping_id = _seg(params, "group_push_mapping_id")
        body = _body(params, ("status",), required=("status",))
        _, payload = self._send(
            "PATCH",
            f"/apps/{app_id}/group-push/mappings/{group_push_mapping_id}",
            credentials,
            body=body,
        )
        return {"mapping": _as_dict(payload)}

    def _delete_group_push_mapping(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        group_push_mapping_id = _seg(params, "group_push_mapping_id")
        query = _query(params, (), required=("deleteTargetGroup",))
        return self._resource_delete(
            f"/apps/{app_id}/group-push/mappings/{group_push_mapping_id}",
            credentials,
            "group_push_mapping_id",
            group_push_mapping_id,
            query=query,
        )

    def _get_first_party_app_settings(self, params: dict, credentials: dict) -> dict:
        first_party_app = _seg(params, "first_party_app")
        payload = self._get(f"/first-party-app-settings/{first_party_app}", credentials)
        return {"settings": _as_dict(payload)}

    def _replace_first_party_app_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        first_party_app = _seg(params, "first_party_app")
        body = _body(
            params,
            ("sessionIdleTimeoutMinutes", "sessionMaxLifetimeMinutes"),
            required=("sessionIdleTimeoutMinutes", "sessionMaxLifetimeMinutes"),
        )
        _, payload = self._send(
            "PUT",
            f"/first-party-app-settings/{first_party_app}",
            credentials,
            body=body,
        )
        return {"settings": _as_dict(payload)}

    def _list_api_service_integrations(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._paged_get(
            self._url(credentials, "/integrations/api/v1/api-services"),
            params,
            credentials,
        )
        return {
            "api_services": [_scrub_api_service(i) for i in items],
            "next_after": next_after,
        }

    def _create_api_service_integration(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("type", "grantedScopes", "properties"),
            required=("type", "grantedScopes"),
        )
        _, payload = self._send(
            "POST",
            self._url(credentials, "/integrations/api/v1/api-services"),
            credentials,
            body=body,
        )
        return {"api_service": _scrub_api_service(payload)}

    def _get_api_service_integration(self, params: dict, credentials: dict) -> dict:
        api_service_id = _seg(params, "api_service_id")
        payload = self._get(
            self._url(
                credentials, f"/integrations/api/v1/api-services/{api_service_id}"
            ),
            credentials,
        )
        return {"api_service": _scrub_api_service(payload)}

    def _delete_api_service_integration(self, params: dict, credentials: dict) -> dict:
        api_service_id = _seg(params, "api_service_id")
        return self._resource_delete(
            self._url(
                credentials, f"/integrations/api/v1/api-services/{api_service_id}"
            ),
            credentials,
            "api_service_id",
            api_service_id,
        )

    def _list_api_service_integration_secrets(
        self, params: dict, credentials: dict
    ) -> dict:
        api_service_id = _seg(params, "api_service_id")
        items = _as_list(
            self._get(
                self._url(
                    credentials,
                    f"/integrations/api/v1/api-services/{api_service_id}/credentials/secrets",
                ),
                credentials,
            )
        )
        return {"client_secrets": [_scrub_client_secret(i) for i in items]}

    def _create_api_service_integration_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        api_service_id = _seg(params, "api_service_id")
        _, payload = self._send(
            "POST",
            self._url(
                credentials,
                f"/integrations/api/v1/api-services/{api_service_id}/credentials/secrets",
            ),
            credentials,
        )
        return {"client_secret": _scrub_client_secret(payload)}

    def _delete_api_service_integration_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        api_service_id = _seg(params, "api_service_id")
        api_service_secret_id = _seg(params, "api_service_secret_id")
        return self._resource_delete(
            self._url(
                credentials,
                f"/integrations/api/v1/api-services/{api_service_id}/credentials/secrets/{api_service_secret_id}",
            ),
            credentials,
            "api_service_secret_id",
            api_service_secret_id,
        )

    def _activate_api_service_integration_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        api_service_id = _seg(params, "api_service_id")
        api_service_secret_id = _seg(params, "api_service_secret_id")
        return self._resource_action(
            self._url(
                credentials,
                f"/integrations/api/v1/api-services/{api_service_id}/credentials/secrets/{api_service_secret_id}",
            ),
            credentials,
            "api_service_secret_id",
            api_service_secret_id,
            "activate",
        )

    def _deactivate_api_service_integration_secret(
        self, params: dict, credentials: dict
    ) -> dict:
        api_service_id = _seg(params, "api_service_id")
        api_service_secret_id = _seg(params, "api_service_secret_id")
        return self._resource_action(
            self._url(
                credentials,
                f"/integrations/api/v1/api-services/{api_service_id}/credentials/secrets/{api_service_secret_id}",
            ),
            credentials,
            "api_service_secret_id",
            api_service_secret_id,
            "deactivate",
        )

    # -- Brands, domains, and email -----------------------------------------------

    def _list_brands(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("q", "expand"))
        items, next_after = self._paged_get("/brands", params, credentials, query=query)
        return {"brands": items, "next_after": next_after}

    def _create_brand(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("name",), required=("name",))
        _, payload = self._send("POST", "/brands", credentials, body=body)
        return {"brand": _as_dict(payload)}

    def _get_brand(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        query = _query(params, ("expand",))
        payload = self._get(f"/brands/{brand_id}", credentials, query=query)
        return {"brand": _as_dict(payload)}

    def _update_brand(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        changes = _pick(
            params,
            (
                "name",
                "agreeToCustomPrivacyPolicy",
                "customPrivacyPolicyUrl",
                "defaultApp",
                "emailDomainId",
                "locale",
                "removePoweredByOkta",
            ),
        )
        if not changes:
            raise ExecutionError(BAD_REQUEST, "update_brand needs a field to change")
        payload = self._merge_put(f"/brands/{brand_id}", changes, credentials)
        return {"brand": _as_dict(payload)}

    def _delete_brand(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        return self._resource_delete(
            f"/brands/{brand_id}", credentials, "brand_id", brand_id
        )

    def _list_brand_domains(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        items, next_after = self._links_page(
            f"/brands/{brand_id}/domains", params, credentials, "domains"
        )
        return {"domains": items}

    def _list_brand_themes(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        items = _as_list(self._get(f"/brands/{brand_id}/themes", credentials))
        return {"themes": items}

    def _get_brand_theme(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        theme_id = _seg(params, "theme_id")
        payload = self._get(f"/brands/{brand_id}/themes/{theme_id}", credentials)
        return {"theme": _as_dict(payload)}

    def _update_brand_theme(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        theme_id = _seg(params, "theme_id")
        changes = _pick(
            params,
            (
                "primaryColorHex",
                "primaryColorContrastHex",
                "secondaryColorHex",
                "secondaryColorContrastHex",
                "signInPageTouchPointVariant",
                "endUserDashboardTouchPointVariant",
                "errorPageTouchPointVariant",
                "emailTemplateTouchPointVariant",
                "loadingPageTouchPointVariant",
            ),
        )
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_brand_theme needs a field to change"
            )
        payload = self._merge_put(
            f"/brands/{brand_id}/themes/{theme_id}", changes, credentials
        )
        return {"theme": _as_dict(payload)}

    def _list_brand_well_known_uris(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/brands/{brand_id}/well-known-uris", credentials, query=query
        )
        return {"well_known_uris": _as_dict(payload)}

    def _get_brand_well_known_uri(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        well_known_path = _seg(params, "well_known_path")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/brands/{brand_id}/well-known-uris/{well_known_path}",
            credentials,
            query=query,
        )
        return {"well_known_uri": _as_dict(payload)}

    def _get_brand_well_known_uri_customized(
        self, params: dict, credentials: dict
    ) -> dict:
        brand_id = _seg(params, "brand_id")
        well_known_path = _seg(params, "well_known_path")
        payload = self._get(
            f"/brands/{brand_id}/well-known-uris/{well_known_path}/customized",
            credentials,
        )
        return {"well_known_uri": _as_dict(payload)}

    def _replace_brand_well_known_uri_customized(
        self, params: dict, credentials: dict
    ) -> dict:
        brand_id = _seg(params, "brand_id")
        well_known_path = _seg(params, "well_known_path")
        body = _body(params, ("representation",), required=("representation",))
        _, payload = self._send(
            "PUT",
            f"/brands/{brand_id}/well-known-uris/{well_known_path}/customized",
            credentials,
            body=body,
        )
        return {"well_known_uri": _as_dict(payload)}

    def _get_well_known_apple_app_site_association(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._get(
            self._url(credentials, "/.well-known/apple-app-site-association"),
            credentials,
        )
        return {"content": payload}

    def _get_well_known_assetlinks(self, params: dict, credentials: dict) -> dict:
        payload = self._get(
            self._url(credentials, "/.well-known/assetlinks.json"), credentials
        )
        return {"content": payload}

    def _get_well_known_webauthn(self, params: dict, credentials: dict) -> dict:
        payload = self._get(
            self._url(credentials, "/.well-known/webauthn"), credentials
        )
        return {"content": payload}

    def _get_error_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        query = _query(params, ("expand",))
        payload = self._get(f"/brands/{brand_id}/pages/error", credentials, query=query)
        return {"page": _as_dict(payload)}

    def _get_customized_error_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        payload = self._get(f"/brands/{brand_id}/pages/error/customized", credentials)
        return {"page": _as_dict(payload)}

    def _get_default_error_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        payload = self._get(f"/brands/{brand_id}/pages/error/default", credentials)
        return {"page": _as_dict(payload)}

    def _get_preview_error_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        payload = self._get(f"/brands/{brand_id}/pages/error/preview", credentials)
        return {"page": _as_dict(payload)}

    def _replace_customized_error_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        body = _body(
            params,
            ("pageContent", "contentSecurityPolicySetting"),
            required=("pageContent",),
        )
        _, payload = self._send(
            "PUT", f"/brands/{brand_id}/pages/error/customized", credentials, body=body
        )
        return {"page": _as_dict(payload)}

    def _delete_customized_error_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        return self._resource_delete(
            f"/brands/{brand_id}/pages/error/customized",
            credentials,
            "brand_id",
            brand_id,
        )

    def _replace_preview_error_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        body = _body(
            params,
            ("pageContent", "contentSecurityPolicySetting"),
            required=("pageContent",),
        )
        _, payload = self._send(
            "PUT", f"/brands/{brand_id}/pages/error/preview", credentials, body=body
        )
        return {"page": _as_dict(payload)}

    def _delete_preview_error_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        return self._resource_delete(
            f"/brands/{brand_id}/pages/error/preview", credentials, "brand_id", brand_id
        )

    def _get_sign_in_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/brands/{brand_id}/pages/sign-in", credentials, query=query
        )
        return {"page": _as_dict(payload)}

    def _get_customized_sign_in_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        payload = self._get(f"/brands/{brand_id}/pages/sign-in/customized", credentials)
        return {"page": _as_dict(payload)}

    def _get_default_sign_in_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        payload = self._get(f"/brands/{brand_id}/pages/sign-in/default", credentials)
        return {"page": _as_dict(payload)}

    def _get_preview_sign_in_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        payload = self._get(f"/brands/{brand_id}/pages/sign-in/preview", credentials)
        return {"page": _as_dict(payload)}

    def _replace_customized_sign_in_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        body = _body(
            params,
            (
                "pageContent",
                "contentSecurityPolicySetting",
                "widgetVersion",
                "widgetConfiguration",
                "widgetCustomizations",
            ),
            required=("pageContent",),
        )
        _, payload = self._send(
            "PUT",
            f"/brands/{brand_id}/pages/sign-in/customized",
            credentials,
            body=body,
        )
        return {"page": _as_dict(payload)}

    def _delete_customized_sign_in_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        return self._resource_delete(
            f"/brands/{brand_id}/pages/sign-in/customized",
            credentials,
            "brand_id",
            brand_id,
        )

    def _replace_preview_sign_in_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        body = _body(
            params,
            (
                "pageContent",
                "contentSecurityPolicySetting",
                "widgetVersion",
                "widgetConfiguration",
                "widgetCustomizations",
            ),
            required=("pageContent",),
        )
        _, payload = self._send(
            "PUT", f"/brands/{brand_id}/pages/sign-in/preview", credentials, body=body
        )
        return {"page": _as_dict(payload)}

    def _delete_preview_sign_in_page(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        return self._resource_delete(
            f"/brands/{brand_id}/pages/sign-in/preview",
            credentials,
            "brand_id",
            brand_id,
        )

    def _list_sign_in_widget_versions(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        items = _as_list(
            self._get(f"/brands/{brand_id}/pages/sign-in/widget-versions", credentials)
        )
        return {"versions": items}

    def _get_sign_out_page_settings(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        payload = self._get(
            f"/brands/{brand_id}/pages/sign-out/customized", credentials
        )
        return {"settings": _as_dict(payload)}

    def _replace_sign_out_page_settings(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        body = _body(params, ("type", "url"), required=("type",))
        _, payload = self._send(
            "PUT",
            f"/brands/{brand_id}/pages/sign-out/customized",
            credentials,
            body=body,
        )
        return {"settings": _as_dict(payload)}

    def _list_email_templates(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        query = _query(params, ("expand",))
        items, next_after = self._paged_get(
            f"/brands/{brand_id}/templates/email", params, credentials, query=query
        )
        return {"templates": items, "next_after": next_after}

    def _get_email_template(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/brands/{brand_id}/templates/email/{template_name}",
            credentials,
            query=query,
        )
        return {"template": _as_dict(payload)}

    def _list_email_customizations(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        items, next_after = self._paged_get(
            f"/brands/{brand_id}/templates/email/{template_name}/customizations",
            params,
            credentials,
        )
        return {"customizations": items, "next_after": next_after}

    def _create_email_customization(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        body = _body(
            params,
            ("language", "subject", "body", "isDefault"),
            required=("language", "subject", "body"),
        )
        _, payload = self._send(
            "POST",
            f"/brands/{brand_id}/templates/email/{template_name}/customizations",
            credentials,
            body=body,
        )
        return {"customization": _as_dict(payload)}

    def _delete_email_customizations(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        return self._resource_delete(
            f"/brands/{brand_id}/templates/email/{template_name}/customizations",
            credentials,
            "template_name",
            template_name,
        )

    def _get_email_customization(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        customization_id = _seg(params, "customization_id")
        payload = self._get(
            f"/brands/{brand_id}/templates/email/{template_name}/customizations/{customization_id}",
            credentials,
        )
        return {"customization": _as_dict(payload)}

    def _replace_email_customization(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        customization_id = _seg(params, "customization_id")
        body = _body(
            params,
            ("language", "subject", "body", "isDefault"),
            required=("language", "subject", "body"),
        )
        _, payload = self._send(
            "PUT",
            f"/brands/{brand_id}/templates/email/{template_name}/customizations/{customization_id}",
            credentials,
            body=body,
        )
        return {"customization": _as_dict(payload)}

    def _delete_email_customization(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        customization_id = _seg(params, "customization_id")
        return self._resource_delete(
            f"/brands/{brand_id}/templates/email/{template_name}/customizations/{customization_id}",
            credentials,
            "customization_id",
            customization_id,
        )

    def _preview_email_customization(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        customization_id = _seg(params, "customization_id")
        payload = self._get(
            f"/brands/{brand_id}/templates/email/{template_name}/customizations/{customization_id}/preview",
            credentials,
        )
        return {"preview": _as_dict(payload)}

    def _get_email_default_content(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        query = _query(params, ("language",))
        payload = self._get(
            f"/brands/{brand_id}/templates/email/{template_name}/default-content",
            credentials,
            query=query,
        )
        return {"content": _as_dict(payload)}

    def _preview_email_default_content(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        query = _query(params, ("language",))
        payload = self._get(
            f"/brands/{brand_id}/templates/email/{template_name}/default-content/preview",
            credentials,
            query=query,
        )
        return {"preview": _as_dict(payload)}

    def _get_email_template_settings(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        payload = self._get(
            f"/brands/{brand_id}/templates/email/{template_name}/settings", credentials
        )
        return {"settings": _as_dict(payload)}

    def _replace_email_template_settings(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        body = _body(params, ("recipients",), required=("recipients",))
        _, payload = self._send(
            "PUT",
            f"/brands/{brand_id}/templates/email/{template_name}/settings",
            credentials,
            body=body,
        )
        return {"settings": _as_dict(payload)}

    def _send_test_email(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(params, "brand_id")
        template_name = _seg(params, "template_name")
        query = _query(params, ("language",))
        status, _ = self._send(
            "POST",
            f"/brands/{brand_id}/templates/email/{template_name}/test",
            credentials,
            query=query,
        )
        return {"template_name": template_name, "http_status": status}

    def _list_custom_domains(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._links_page("/domains", params, credentials, "domains")
        return {"domains": items}

    def _create_custom_domain(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("domain", "certificateSourceType"),
            required=("domain", "certificateSourceType"),
        )
        _, payload = self._send("POST", "/domains", credentials, body=body)
        return {"domain": _as_dict(payload)}

    def _get_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        payload = self._get(f"/domains/{domain_id}", credentials)
        return {"domain": _as_dict(payload)}

    def _replace_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        body = _body(params, ("brandId",), required=("brandId",))
        _, payload = self._send("PUT", f"/domains/{domain_id}", credentials, body=body)
        return {"domain": _as_dict(payload)}

    def _delete_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        return self._resource_delete(
            f"/domains/{domain_id}", credentials, "domain_id", domain_id
        )

    def _upsert_custom_domain_certificate(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_id = _seg(params, "domain_id")
        body = _body(
            params,
            ("type", "certificate", "certificateChain", "privateKey"),
            required=("type", "certificate", "certificateChain", "privateKey"),
        )
        status, _ = self._send(
            "PUT", f"/domains/{domain_id}/certificate", credentials, body=body
        )
        return {"domain_id": domain_id, "http_status": status}

    def _verify_custom_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        _, payload = self._send("POST", f"/domains/{domain_id}/verify", credentials)
        return {"domain": _as_dict(payload)}

    def _list_email_domains(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("expand",))
        items = _as_list(self._get("/email-domains", credentials, query=query))
        return {"email_domains": items}

    def _create_email_domain(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("brandId", "domain", "displayName", "userName", "validationSubdomain"),
            required=("brandId", "domain", "displayName", "userName"),
        )
        _, payload = self._send("POST", "/email-domains", credentials, body=body)
        return {"email_domain": _as_dict(payload)}

    def _get_email_domain(self, params: dict, credentials: dict) -> dict:
        email_domain_id = _seg(params, "email_domain_id")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/email-domains/{email_domain_id}", credentials, query=query
        )
        return {"email_domain": _as_dict(payload)}

    def _replace_email_domain(self, params: dict, credentials: dict) -> dict:
        email_domain_id = _seg(params, "email_domain_id")
        body = _body(
            params, ("displayName", "userName"), required=("displayName", "userName")
        )
        _, payload = self._send(
            "PUT", f"/email-domains/{email_domain_id}", credentials, body=body
        )
        return {"email_domain": _as_dict(payload)}

    def _delete_email_domain(self, params: dict, credentials: dict) -> dict:
        email_domain_id = _seg(params, "email_domain_id")
        return self._resource_delete(
            f"/email-domains/{email_domain_id}",
            credentials,
            "email_domain_id",
            email_domain_id,
        )

    def _verify_email_domain(self, params: dict, credentials: dict) -> dict:
        email_domain_id = _seg(params, "email_domain_id")
        _, payload = self._send(
            "POST", f"/email-domains/{email_domain_id}/verify", credentials
        )
        return {"email_domain": _as_dict(payload)}

    def _list_email_servers(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._links_page(
            "/email-servers", params, credentials, "email-servers"
        )
        return {"email_servers": [_scrub_email_server(i) for i in items]}

    def _create_email_server(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "alias",
                "host",
                "port",
                "username",
                "enabled",
                "authType",
                "password",
                "clientId",
                "clientSecret",
                "scopes",
                "tokenEndpoint",
                "tokenEndpointAuthMethod",
            ),
            required=("alias", "host", "port", "username", "enabled", "authType"),
        )
        _, payload = self._send("POST", "/email-servers", credentials, body=body)
        return {"email_server": _scrub_email_server(payload)}

    def _get_email_server(self, params: dict, credentials: dict) -> dict:
        email_server_id = _seg(params, "email_server_id")
        payload = self._get(f"/email-servers/{email_server_id}", credentials)
        return {"email_server": _scrub_email_server(payload)}

    def _update_email_server(self, params: dict, credentials: dict) -> dict:
        email_server_id = _seg(params, "email_server_id")
        body = _body(
            params,
            (
                "alias",
                "host",
                "port",
                "username",
                "enabled",
                "authType",
                "password",
                "clientId",
                "clientSecret",
                "scopes",
                "tokenEndpoint",
                "tokenEndpointAuthMethod",
            ),
            required=("authType",),
        )
        _, payload = self._send(
            "PATCH", f"/email-servers/{email_server_id}", credentials, body=body
        )
        return {"email_server": _scrub_email_server(payload)}

    def _delete_email_server(self, params: dict, credentials: dict) -> dict:
        email_server_id = _seg(params, "email_server_id")
        return self._resource_delete(
            f"/email-servers/{email_server_id}",
            credentials,
            "email_server_id",
            email_server_id,
        )

    def _test_email_server(self, params: dict, credentials: dict) -> dict:
        email_server_id = _seg(params, "email_server_id")
        body = _body(
            params, ("fromAddress", "toAddress"), required=("fromAddress", "toAddress")
        )
        status, _ = self._send(
            "POST", f"/email-servers/{email_server_id}/test", credentials, body=body
        )
        return {"email_server_id": email_server_id, "http_status": status}

    def _remove_email_bounces(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("emailAddresses",), required=("emailAddresses",))
        _, payload = self._send(
            "POST", "/org/email/bounces/remove-list", credentials, body=body
        )
        return {"result": _as_dict(payload)}

    def _list_sms_templates(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("templateType",))
        items = _as_list(self._get("/templates/sms", credentials, query=query))
        return {"templates": items}

    def _create_sms_template(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("name", "type", "template", "translations"),
            required=("name", "type", "template"),
        )
        _, payload = self._send("POST", "/templates/sms", credentials, body=body)
        return {"template": _as_dict(payload)}

    def _get_sms_template(self, params: dict, credentials: dict) -> dict:
        sms_template_id = _seg(params, "sms_template_id")
        payload = self._get(f"/templates/sms/{sms_template_id}", credentials)
        return {"template": _as_dict(payload)}

    def _update_sms_template(self, params: dict, credentials: dict) -> dict:
        sms_template_id = _seg(params, "sms_template_id")
        body = _pick(params, ("name", "type", "template", "translations"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_sms_template needs a field to change"
            )
        _, payload = self._send(
            "POST", f"/templates/sms/{sms_template_id}", credentials, body=body
        )
        return {"template": _as_dict(payload)}

    def _replace_sms_template(self, params: dict, credentials: dict) -> dict:
        sms_template_id = _seg(params, "sms_template_id")
        body = _body(
            params,
            ("name", "type", "template", "translations"),
            required=("name", "type", "template"),
        )
        _, payload = self._send(
            "PUT", f"/templates/sms/{sms_template_id}", credentials, body=body
        )
        return {"template": _as_dict(payload)}

    def _delete_sms_template(self, params: dict, credentials: dict) -> dict:
        sms_template_id = _seg(params, "sms_template_id")
        return self._resource_delete(
            f"/templates/sms/{sms_template_id}",
            credentials,
            "sms_template_id",
            sms_template_id,
        )

    # -- Org settings and protections ---------------------------------------------

    def _get_org_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/org", credentials)
        return {"org": _as_dict(payload)}

    def _update_org_settings(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            (
                "companyName",
                "website",
                "phoneNumber",
                "address1",
                "address2",
                "city",
                "state",
                "postalCode",
                "country",
                "supportPhoneNumber",
                "endUserSupportHelpURL",
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_org_settings needs a field to change"
            )
        _, payload = self._send("POST", "/org", credentials, body=body)
        return {"org": _as_dict(payload)}

    def _replace_org_settings(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "companyName",
                "website",
                "phoneNumber",
                "address1",
                "address2",
                "city",
                "state",
                "postalCode",
                "country",
                "supportPhoneNumber",
                "endUserSupportHelpURL",
            ),
            required=("companyName", "website"),
        )
        _, payload = self._send("PUT", "/org", credentials, body=body)
        return {"org": _as_dict(payload)}

    def _get_org_metadata(self, params: dict, credentials: dict) -> dict:
        payload = self._get(
            self._url(credentials, "/.well-known/okta-organization"), credentials
        )
        return {"metadata": _as_dict(payload)}

    def _list_org_contact_types(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/org/contacts", credentials))
        return {"contacts": items}

    def _get_org_contact(self, params: dict, credentials: dict) -> dict:
        contact_type = _seg(params, "contact_type")
        payload = self._get(f"/org/contacts/{contact_type}", credentials)
        return {"contact": _as_dict(payload)}

    def _replace_org_contact(self, params: dict, credentials: dict) -> dict:
        contact_type = _seg(params, "contact_type")
        body = _body(params, ("userId",), required=("userId",))
        _, payload = self._send(
            "PUT", f"/org/contacts/{contact_type}", credentials, body=body
        )
        return {"contact": _as_dict(payload)}

    def _get_org_preferences(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/org/preferences", credentials)
        return {"preferences": _as_dict(payload)}

    def _hide_end_user_footer(self, params: dict, credentials: dict) -> dict:
        _, payload = self._send(
            "POST", "/org/preferences/hideEndUserFooter", credentials
        )
        return {"preferences": _as_dict(payload)}

    def _show_end_user_footer(self, params: dict, credentials: dict) -> dict:
        _, payload = self._send(
            "POST", "/org/preferences/showEndUserFooter", credentials
        )
        return {"preferences": _as_dict(payload)}

    def _get_okta_communication_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/org/privacy/oktaCommunication", credentials)
        return {"settings": _as_dict(payload)}

    def _opt_in_okta_communication(self, params: dict, credentials: dict) -> dict:
        _, payload = self._send(
            "POST", "/org/privacy/oktaCommunication/optIn", credentials
        )
        return {"settings": _as_dict(payload)}

    def _opt_out_okta_communication(self, params: dict, credentials: dict) -> dict:
        _, payload = self._send(
            "POST", "/org/privacy/oktaCommunication/optOut", credentials
        )
        return {"settings": _as_dict(payload)}

    def _get_okta_support_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/org/privacy/oktaSupport", credentials)
        return {"settings": _as_dict(payload)}

    def _list_okta_support_cases(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._links_page(
            "/org/privacy/oktaSupport/cases", params, credentials, "supportCases"
        )
        return {"cases": items}

    def _update_okta_support_case(self, params: dict, credentials: dict) -> dict:
        case_number = _seg(params, "case_number")
        body = _pick(params, ("impersonation", "selfAssigned"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_okta_support_case needs a field to change"
            )
        _, payload = self._send(
            "PATCH",
            f"/org/privacy/oktaSupport/cases/{case_number}",
            credentials,
            body=body,
        )
        return {"case": _as_dict(payload)}

    def _get_aerial_consent(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/org/privacy/aerial", credentials)
        return {"consent": _as_dict(payload)}

    def _grant_aerial_consent(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("accountId",), required=("accountId",))
        _, payload = self._send(
            "POST", "/org/privacy/aerial/grant", credentials, body=body
        )
        return {"consent": _as_dict(payload)}

    def _revoke_aerial_consent(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("accountId",), required=("accountId",))
        _, payload = self._send(
            "POST", "/org/privacy/aerial/revoke", credentials, body=body
        )
        return {"consent": _as_dict(payload)}

    def _get_third_party_admin_setting(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/org/orgSettings/thirdPartyAdminSetting", credentials)
        return {"setting": _as_dict(payload)}

    def _update_third_party_admin_setting(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("thirdPartyAdmin",), required=("thirdPartyAdmin",))
        _, payload = self._send(
            "POST", "/org/orgSettings/thirdPartyAdminSetting", credentials, body=body
        )
        return {"setting": _as_dict(payload)}

    def _get_auto_assign_admin_app_setting(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._get("/org/settings/autoAssignAdminAppSetting", credentials)
        return {"setting": _as_dict(payload)}

    def _update_auto_assign_admin_app_setting(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params,
            ("autoAssignAdminAppSetting",),
            required=("autoAssignAdminAppSetting",),
        )
        _, payload = self._send(
            "POST", "/org/settings/autoAssignAdminAppSetting", credentials, body=body
        )
        return {"setting": _as_dict(payload)}

    def _get_client_privileges_setting(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/org/settings/clientPrivilegesSetting", credentials)
        return {"setting": _as_dict(payload)}

    def _replace_client_privileges_setting(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params, ("clientPrivilegesSetting",), required=("clientPrivilegesSetting",)
        )
        _, payload = self._send(
            "PUT", "/org/settings/clientPrivilegesSetting", credentials, body=body
        )
        return {"setting": _as_dict(payload)}

    def _get_authenticator_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._get(
            self._url(credentials, "/attack-protection/api/v1/authenticator-settings"),
            credentials,
        )
        return {"settings": _as_dict(payload)}

    def _replace_authenticator_settings(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("verifyKnowledgeSecondWhen2faRequired",),
            required=("verifyKnowledgeSecondWhen2faRequired",),
        )
        _, payload = self._send(
            "PUT",
            self._url(credentials, "/attack-protection/api/v1/authenticator-settings"),
            credentials,
            body=body,
        )
        return {"settings": _as_dict(payload)}

    def _get_user_lockout_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._get(
            self._url(credentials, "/attack-protection/api/v1/user-lockout-settings"),
            credentials,
        )
        return {"settings": _as_dict(payload)}

    def _replace_user_lockout_settings(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("preventBruteForceLockoutFromUnknownDevices",),
            required=("preventBruteForceLockoutFromUnknownDevices",),
        )
        _, payload = self._send(
            "PUT",
            self._url(credentials, "/attack-protection/api/v1/user-lockout-settings"),
            credentials,
            body=body,
        )
        return {"settings": _as_dict(payload)}

    def _get_bot_protection_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._get("/bot-protection/configuration", credentials)
        return {"configuration": _as_dict(payload)}

    def _update_bot_protection_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params,
            ("mode", "level", "enforcementType", "supportedFlows"),
            required=("mode", "level"),
        )
        _, payload = self._send(
            "POST", "/bot-protection/configuration", credentials, body=body
        )
        return {"configuration": _as_dict(payload)}

    def _get_breached_credential_protection(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._get(
            "/breached-credential-protection/configuration", credentials
        )
        return {"configuration": _as_dict(payload)}

    def _replace_breached_credential_protection(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("detectionMethod",), required=("detectionMethod",))
        _, payload = self._send(
            "PUT",
            "/breached-credential-protection/configuration",
            credentials,
            body=body,
        )
        return {"configuration": _as_dict(payload)}

    def _list_captchas(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/captchas", credentials))
        return {"captchas": [_scrub_captcha(i) for i in items]}

    def _create_captcha(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("name", "type", "siteKey", "secretKey"),
            required=("name", "type", "siteKey", "secretKey"),
        )
        _, payload = self._send("POST", "/captchas", credentials, body=body)
        return {"captcha": _scrub_captcha(payload)}

    def _get_captcha(self, params: dict, credentials: dict) -> dict:
        captcha_id = _seg(params, "captcha_id")
        payload = self._get(f"/captchas/{captcha_id}", credentials)
        return {"captcha": _scrub_captcha(payload)}

    def _update_captcha(self, params: dict, credentials: dict) -> dict:
        captcha_id = _seg(params, "captcha_id")
        body = _pick(params, ("name", "type", "siteKey", "secretKey"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_captcha needs a field to change")
        _, payload = self._send(
            "POST", f"/captchas/{captcha_id}", credentials, body=body
        )
        return {"captcha": _scrub_captcha(payload)}

    def _replace_captcha(self, params: dict, credentials: dict) -> dict:
        captcha_id = _seg(params, "captcha_id")
        body = _body(
            params,
            ("name", "type", "siteKey", "secretKey"),
            required=("name", "type", "siteKey", "secretKey"),
        )
        _, payload = self._send(
            "PUT", f"/captchas/{captcha_id}", credentials, body=body
        )
        return {"captcha": _scrub_captcha(payload)}

    def _delete_captcha(self, params: dict, credentials: dict) -> dict:
        captcha_id = _seg(params, "captcha_id")
        return self._resource_delete(
            f"/captchas/{captcha_id}", credentials, "captcha_id", captcha_id
        )

    def _get_org_captcha_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._get("/org/captcha", credentials)
        return {"settings": _as_dict(payload)}

    def _replace_org_captcha_settings(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("captchaId", "enabledPages"),
            required=("captchaId", "enabledPages"),
        )
        _, payload = self._send("PUT", "/org/captcha", credentials, body=body)
        return {"settings": _as_dict(payload)}

    def _delete_org_captcha_settings(self, params: dict, credentials: dict) -> dict:
        status, _ = self._send("DELETE", "/org/captcha", credentials)
        return {"deleted": True, "http_status": status}

    def _get_rate_limit_admin_notifications(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._get("/rate-limit-settings/admin-notifications", credentials)
        return {"settings": _as_dict(payload)}

    def _replace_rate_limit_admin_notifications(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params, ("notificationsEnabled",), required=("notificationsEnabled",)
        )
        _, payload = self._send(
            "PUT", "/rate-limit-settings/admin-notifications", credentials, body=body
        )
        return {"settings": _as_dict(payload)}

    def _get_per_client_rate_limit_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._get("/rate-limit-settings/per-client", credentials)
        return {"settings": _as_dict(payload)}

    def _replace_per_client_rate_limit_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params, ("defaultMode", "useCaseModeOverrides"), required=("defaultMode",)
        )
        _, payload = self._send(
            "PUT", "/rate-limit-settings/per-client", credentials, body=body
        )
        return {"settings": _as_dict(payload)}

    def _get_rate_limit_warning_threshold(
        self, params: dict, credentials: dict
    ) -> dict:
        payload = self._get("/rate-limit-settings/warning-threshold", credentials)
        return {"settings": _as_dict(payload)}

    def _replace_rate_limit_warning_threshold(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(params, ("warningThreshold",), required=("warningThreshold",))
        _, payload = self._send(
            "PUT", "/rate-limit-settings/warning-threshold", credentials, body=body
        )
        return {"settings": _as_dict(payload)}

    def _list_principal_rate_limits(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (), required=("filter",))
        items, next_after = self._paged_get(
            "/principal-rate-limits", params, credentials, query=query
        )
        return {"rate_limits": items, "next_after": next_after}

    def _create_principal_rate_limit(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "principalId",
                "principalType",
                "defaultPercentage",
                "defaultConcurrencyPercentage",
            ),
            required=("principalId", "principalType"),
        )
        _, payload = self._send(
            "POST", "/principal-rate-limits", credentials, body=body
        )
        return {"rate_limit": _as_dict(payload)}

    def _get_principal_rate_limit(self, params: dict, credentials: dict) -> dict:
        principal_rate_limit_id = _seg(params, "principal_rate_limit_id")
        payload = self._get(
            f"/principal-rate-limits/{principal_rate_limit_id}", credentials
        )
        return {"rate_limit": _as_dict(payload)}

    def _replace_principal_rate_limit(self, params: dict, credentials: dict) -> dict:
        principal_rate_limit_id = _seg(params, "principal_rate_limit_id")
        body = _body(
            params,
            (
                "principalId",
                "principalType",
                "defaultPercentage",
                "defaultConcurrencyPercentage",
            ),
            required=("principalId", "principalType"),
        )
        _, payload = self._send(
            "PUT",
            f"/principal-rate-limits/{principal_rate_limit_id}",
            credentials,
            body=body,
        )
        return {"rate_limit": _as_dict(payload)}

    # -- Policy branches and authenticator groups ---------------------------------

    def _list_policy_branches(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        items = _as_list(self._get(f"/policies/{policy_id}/branches", credentials))
        return {"branches": items}

    def _create_policy_branch(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        body = _body(params, ("name", "description"), required=("name",))
        _, payload = self._send(
            "POST", f"/policies/{policy_id}/branches", credentials, body=body
        )
        return {"branch": _as_dict(payload)}

    def _get_policy_branch(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        payload = self._get(f"/policies/{policy_id}/branches/{branch_id}", credentials)
        return {"branch": _as_dict(payload)}

    def _replace_policy_branch(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        body = _body(
            params, ("name", "description", "branchInformation"), required=("name",)
        )
        _, payload = self._send(
            "PUT", f"/policies/{policy_id}/branches/{branch_id}", credentials, body=body
        )
        return {"branch": _as_dict(payload)}

    def _delete_policy_branch(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        return self._resource_delete(
            f"/policies/{policy_id}/branches/{branch_id}",
            credentials,
            "branch_id",
            branch_id,
        )

    def _promote_policy_branch(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        query = _query(params, ("ignoreConflict",))
        body = _pick(params, ("comments",))
        _, payload = self._send(
            "POST",
            f"/policies/{policy_id}/branches/{branch_id}/lifecycle/promote",
            credentials,
            body=body,
            query=query,
        )
        return {"branch": _as_dict(payload)}

    def _preview_policy_branch_promotion(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        payload = self._get(
            f"/policies/{policy_id}/branches/{branch_id}/lifecycle/promote/preview",
            credentials,
        )
        return {"preview": _as_dict(payload)}

    def _stage_policy_branch(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        body = _pick(params, ("comments", "settings"))
        _, payload = self._send(
            "POST",
            f"/policies/{policy_id}/branches/{branch_id}/lifecycle/stage",
            credentials,
            body=body,
        )
        return {"branch": _as_dict(payload)}

    def _list_policy_branch_rules(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        items = _as_list(
            self._get(f"/policies/{policy_id}/branches/{branch_id}/rules", credentials)
        )
        return {"rules": items}

    def _create_policy_branch_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        body = _body(
            params,
            ("name", "type", "priority", "status", "conditions", "actions"),
            required=("name", "type"),
        )
        _, payload = self._send(
            "POST",
            f"/policies/{policy_id}/branches/{branch_id}/rules",
            credentials,
            body=body,
        )
        return {"rule": _as_dict(payload)}

    def _get_policy_branch_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        branch_rule_id = _seg(params, "branch_rule_id")
        payload = self._get(
            f"/policies/{policy_id}/branches/{branch_id}/rules/{branch_rule_id}",
            credentials,
        )
        return {"rule": _as_dict(payload)}

    def _update_policy_branch_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        branch_rule_id = _seg(params, "branch_rule_id")
        changes = _pick(params, ("name", "priority", "conditions", "actions"))
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_policy_branch_rule needs a field to change"
            )
        payload = self._merge_put(
            f"/policies/{policy_id}/branches/{branch_id}/rules/{branch_rule_id}",
            changes,
            credentials,
        )
        return {"rule": _as_dict(payload)}

    def _delete_policy_branch_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        branch_rule_id = _seg(params, "branch_rule_id")
        return self._resource_delete(
            f"/policies/{policy_id}/branches/{branch_id}/rules/{branch_rule_id}",
            credentials,
            "branch_rule_id",
            branch_rule_id,
        )

    def _activate_policy_branch_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        branch_rule_id = _seg(params, "branch_rule_id")
        return self._resource_action(
            f"/policies/{policy_id}/branches/{branch_id}/rules/{branch_rule_id}",
            credentials,
            "branch_rule_id",
            branch_rule_id,
            "activate",
        )

    def _deactivate_policy_branch_rule(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        branch_id = _seg(params, "branch_id")
        branch_rule_id = _seg(params, "branch_rule_id")
        return self._resource_action(
            f"/policies/{policy_id}/branches/{branch_id}/rules/{branch_rule_id}",
            credentials,
            "branch_rule_id",
            branch_rule_id,
            "deactivate",
        )

    def _list_policy_history(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        items = _as_list(self._get(f"/policies/{policy_id}/history", credentials))
        return {"history": items}

    def _get_policy_history_entry(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        history_branch_id = _seg(params, "history_branch_id")
        payload = self._get(
            f"/policies/{policy_id}/history/{history_branch_id}", credentials
        )
        return {"entry": _as_dict(payload)}

    def _rollback_policy(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        history_branch_id = _seg(params, "history_branch_id")
        body = _pick(params, ("comments",))
        _, payload = self._send(
            "POST",
            f"/policies/{policy_id}/history/{history_branch_id}/lifecycle/rollback",
            credentials,
            body=body,
        )
        return {"branch": _as_dict(payload)}

    def _list_policy_history_rules(self, params: dict, credentials: dict) -> dict:
        policy_id = _seg(params, "policy_id")
        history_branch_id = _seg(params, "history_branch_id")
        items = _as_list(
            self._get(
                f"/policies/{policy_id}/history/{history_branch_id}/rules", credentials
            )
        )
        return {"rules": items}

    def _list_authenticator_groups(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/authenticator-groups", credentials))
        return {"authenticator_groups": items}

    def _create_authenticator_group(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params, ("name", "description", "authenticators"), required=("name",)
        )
        _, payload = self._send("POST", "/authenticator-groups", credentials, body=body)
        return {"authenticator_group": _as_dict(payload)}

    def _get_authenticator_group(self, params: dict, credentials: dict) -> dict:
        authenticator_group_id = _seg(params, "authenticator_group_id")
        payload = self._get(
            f"/authenticator-groups/{authenticator_group_id}", credentials
        )
        return {"authenticator_group": _as_dict(payload)}

    def _replace_authenticator_group(self, params: dict, credentials: dict) -> dict:
        authenticator_group_id = _seg(params, "authenticator_group_id")
        body = _body(
            params, ("name", "description", "authenticators"), required=("name",)
        )
        _, payload = self._send(
            "PUT",
            f"/authenticator-groups/{authenticator_group_id}",
            credentials,
            body=body,
        )
        return {"authenticator_group": _as_dict(payload)}

    def _delete_authenticator_group(self, params: dict, credentials: dict) -> dict:
        authenticator_group_id = _seg(params, "authenticator_group_id")
        return self._resource_delete(
            f"/authenticator-groups/{authenticator_group_id}",
            credentials,
            "authenticator_group_id",
            authenticator_group_id,
        )

    # -- Admin role targets and client roles --------------------------------------

    def _list_users_with_roles(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._links_page(
            "/iam/assignees/users", params, credentials, "value"
        )
        return {"users": items, "next_after": next_after}

    def _get_user_role_governance(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        payload = self._get(
            f"/users/{user_id}/roles/{role_assignment_id}/governance", credentials
        )
        return {"governance": _as_dict(payload)}

    def _get_user_role_governance_grant(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        governance_grant_id = _seg(params, "governance_grant_id")
        payload = self._get(
            f"/users/{user_id}/roles/{role_assignment_id}/governance/{governance_grant_id}",
            credentials,
        )
        return {"grant": _as_dict(payload)}

    def _list_user_role_governance_grant_resources(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        governance_grant_id = _seg(params, "governance_grant_id")
        payload = self._get(
            f"/users/{user_id}/roles/{role_assignment_id}/governance/{governance_grant_id}/resources",
            credentials,
        )
        return {"resources": payload}

    def _get_group_role(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        payload = self._get(
            f"/groups/{group_id}/roles/{role_assignment_id}", credentials
        )
        return {"role": _as_dict(payload)}

    def _list_client_roles(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        items = _as_list(
            self._get(
                self._url(credentials, f"/oauth2/v1/clients/{oauth_client_id}/roles"),
                credentials,
            )
        )
        return {"roles": items}

    def _assign_client_role(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        body = _body(params, ("type", "role", "resource-set"), required=("type",))
        _, payload = self._send(
            "POST",
            self._url(credentials, f"/oauth2/v1/clients/{oauth_client_id}/roles"),
            credentials,
            body=body,
        )
        return {"role": _as_dict(payload)}

    def _get_client_role(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        payload = self._get(
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}",
            ),
            credentials,
        )
        return {"role": _as_dict(payload)}

    def _unassign_client_role(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        return self._resource_delete(
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}",
            ),
            credentials,
            "client_role_assignment_id",
            client_role_assignment_id,
        )

    def _list_user_role_app_targets(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        items, next_after = self._paged_get(
            f"/users/{user_id}/roles/{role_assignment_id}/targets/catalog/apps",
            params,
            credentials,
        )
        return {"apps": items, "next_after": next_after}

    def _assign_all_apps_to_user_role(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        status, _ = self._send(
            "PUT",
            f"/users/{user_id}/roles/{role_assignment_id}/targets/catalog/apps",
            credentials,
        )
        return {"role_assignment_id": role_assignment_id, "http_status": status}

    def _assign_user_role_app_target(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        status, _ = self._send(
            "PUT",
            f"/users/{user_id}/roles/{role_assignment_id}/targets/catalog/apps/{catalog_app_name}",
            credentials,
        )
        return {"catalog_app_name": catalog_app_name, "http_status": status}

    def _unassign_user_role_app_target(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        return self._resource_delete(
            f"/users/{user_id}/roles/{role_assignment_id}/targets/catalog/apps/{catalog_app_name}",
            credentials,
            "catalog_app_name",
            catalog_app_name,
        )

    def _assign_user_role_app_instance_target(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        app_id = _seg(params, "app_id")
        status, _ = self._send(
            "PUT",
            f"/users/{user_id}/roles/{role_assignment_id}/targets/catalog/apps/{catalog_app_name}/{app_id}",
            credentials,
        )
        return {"app_id": app_id, "http_status": status}

    def _unassign_user_role_app_instance_target(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        app_id = _seg(params, "app_id")
        return self._resource_delete(
            f"/users/{user_id}/roles/{role_assignment_id}/targets/catalog/apps/{catalog_app_name}/{app_id}",
            credentials,
            "app_id",
            app_id,
        )

    def _list_user_role_group_targets(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        items, next_after = self._paged_get(
            f"/users/{user_id}/roles/{role_assignment_id}/targets/groups",
            params,
            credentials,
        )
        return {"groups": items, "next_after": next_after}

    def _assign_user_role_group_target(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        target_group_id = _seg(params, "target_group_id")
        status, _ = self._send(
            "PUT",
            f"/users/{user_id}/roles/{role_assignment_id}/targets/groups/{target_group_id}",
            credentials,
        )
        return {"target_group_id": target_group_id, "http_status": status}

    def _unassign_user_role_group_target(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        target_group_id = _seg(params, "target_group_id")
        return self._resource_delete(
            f"/users/{user_id}/roles/{role_assignment_id}/targets/groups/{target_group_id}",
            credentials,
            "target_group_id",
            target_group_id,
        )

    def _list_group_role_app_targets(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        items, next_after = self._paged_get(
            f"/groups/{group_id}/roles/{role_assignment_id}/targets/catalog/apps",
            params,
            credentials,
        )
        return {"apps": items, "next_after": next_after}

    def _assign_group_role_app_target(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        status, _ = self._send(
            "PUT",
            f"/groups/{group_id}/roles/{role_assignment_id}/targets/catalog/apps/{catalog_app_name}",
            credentials,
        )
        return {"catalog_app_name": catalog_app_name, "http_status": status}

    def _unassign_group_role_app_target(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        return self._resource_delete(
            f"/groups/{group_id}/roles/{role_assignment_id}/targets/catalog/apps/{catalog_app_name}",
            credentials,
            "catalog_app_name",
            catalog_app_name,
        )

    def _assign_group_role_app_instance_target(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        app_id = _seg(params, "app_id")
        status, _ = self._send(
            "PUT",
            f"/groups/{group_id}/roles/{role_assignment_id}/targets/catalog/apps/{catalog_app_name}/{app_id}",
            credentials,
        )
        return {"app_id": app_id, "http_status": status}

    def _unassign_group_role_app_instance_target(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        app_id = _seg(params, "app_id")
        return self._resource_delete(
            f"/groups/{group_id}/roles/{role_assignment_id}/targets/catalog/apps/{catalog_app_name}/{app_id}",
            credentials,
            "app_id",
            app_id,
        )

    def _list_group_role_group_targets(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        items, next_after = self._paged_get(
            f"/groups/{group_id}/roles/{role_assignment_id}/targets/groups",
            params,
            credentials,
        )
        return {"groups": items, "next_after": next_after}

    def _assign_group_role_group_target(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        target_group_id = _seg(params, "target_group_id")
        status, _ = self._send(
            "PUT",
            f"/groups/{group_id}/roles/{role_assignment_id}/targets/groups/{target_group_id}",
            credentials,
        )
        return {"target_group_id": target_group_id, "http_status": status}

    def _unassign_group_role_group_target(
        self, params: dict, credentials: dict
    ) -> dict:
        group_id = _seg(params, "group_id")
        role_assignment_id = _seg(params, "role_assignment_id")
        target_group_id = _seg(params, "target_group_id")
        return self._resource_delete(
            f"/groups/{group_id}/roles/{role_assignment_id}/targets/groups/{target_group_id}",
            credentials,
            "target_group_id",
            target_group_id,
        )

    def _list_client_role_app_targets(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        items, next_after = self._paged_get(
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}/targets/catalog/apps",
            ),
            params,
            credentials,
        )
        return {"apps": items, "next_after": next_after}

    def _assign_client_role_app_target(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        status, _ = self._send(
            "PUT",
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}/targets/catalog/apps/{catalog_app_name}",
            ),
            credentials,
        )
        return {"catalog_app_name": catalog_app_name, "http_status": status}

    def _unassign_client_role_app_target(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        return self._resource_delete(
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}/targets/catalog/apps/{catalog_app_name}",
            ),
            credentials,
            "catalog_app_name",
            catalog_app_name,
        )

    def _assign_client_role_app_instance_target(
        self, params: dict, credentials: dict
    ) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        app_id = _seg(params, "app_id")
        status, _ = self._send(
            "PUT",
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}/targets/catalog/apps/{catalog_app_name}/{app_id}",
            ),
            credentials,
        )
        return {"app_id": app_id, "http_status": status}

    def _unassign_client_role_app_instance_target(
        self, params: dict, credentials: dict
    ) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        catalog_app_name = _seg(params, "catalog_app_name")
        app_id = _seg(params, "app_id")
        return self._resource_delete(
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}/targets/catalog/apps/{catalog_app_name}/{app_id}",
            ),
            credentials,
            "app_id",
            app_id,
        )

    def _list_client_role_group_targets(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        items, next_after = self._paged_get(
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}/targets/groups",
            ),
            params,
            credentials,
        )
        return {"groups": items, "next_after": next_after}

    def _assign_client_role_group_target(self, params: dict, credentials: dict) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        target_group_id = _seg(params, "target_group_id")
        status, _ = self._send(
            "PUT",
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}/targets/groups/{target_group_id}",
            ),
            credentials,
        )
        return {"target_group_id": target_group_id, "http_status": status}

    def _unassign_client_role_group_target(
        self, params: dict, credentials: dict
    ) -> dict:
        oauth_client_id = _seg(params, "oauth_client_id")
        client_role_assignment_id = _seg(params, "client_role_assignment_id")
        target_group_id = _seg(params, "target_group_id")
        return self._resource_delete(
            self._url(
                credentials,
                f"/oauth2/v1/clients/{oauth_client_id}/roles/{client_role_assignment_id}/targets/groups/{target_group_id}",
            ),
            credentials,
            "target_group_id",
            target_group_id,
        )

    def _list_user_role_targets(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        role_ref = _seg(params, "role_ref")
        query = _query(params, ("assignmentType",))
        items, next_after = self._paged_get(
            f"/users/{user_id}/roles/{role_ref}/targets",
            params,
            credentials,
            query=query,
        )
        return {"targets": items, "next_after": next_after}

    def _list_role_subscriptions(self, params: dict, credentials: dict) -> dict:
        role_ref = _seg(params, "role_ref")
        items = _as_list(self._get(f"/roles/{role_ref}/subscriptions", credentials))
        return {"subscriptions": items}

    def _get_role_subscription(self, params: dict, credentials: dict) -> dict:
        role_ref = _seg(params, "role_ref")
        notification_type = _seg(params, "notification_type")
        payload = self._get(
            f"/roles/{role_ref}/subscriptions/{notification_type}", credentials
        )
        return {"subscription": _as_dict(payload)}

    def _subscribe_role_notification(self, params: dict, credentials: dict) -> dict:
        role_ref = _seg(params, "role_ref")
        notification_type = _seg(params, "notification_type")
        status, _ = self._send(
            "POST",
            f"/roles/{role_ref}/subscriptions/{notification_type}/subscribe",
            credentials,
        )
        return {"notification_type": notification_type, "http_status": status}

    def _unsubscribe_role_notification(self, params: dict, credentials: dict) -> dict:
        role_ref = _seg(params, "role_ref")
        notification_type = _seg(params, "notification_type")
        status, _ = self._send(
            "POST",
            f"/roles/{role_ref}/subscriptions/{notification_type}/unsubscribe",
            credentials,
        )
        return {"notification_type": notification_type, "http_status": status}

    def _list_user_subscriptions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        items = _as_list(self._get(f"/users/{user_id}/subscriptions", credentials))
        return {"subscriptions": items}

    def _get_user_subscription(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        notification_type = _seg(params, "notification_type")
        payload = self._get(
            f"/users/{user_id}/subscriptions/{notification_type}", credentials
        )
        return {"subscription": _as_dict(payload)}

    def _subscribe_user_notification(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        notification_type = _seg(params, "notification_type")
        status, _ = self._send(
            "POST",
            f"/users/{user_id}/subscriptions/{notification_type}/subscribe",
            credentials,
        )
        return {"notification_type": notification_type, "http_status": status}

    def _unsubscribe_user_notification(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        notification_type = _seg(params, "notification_type")
        status, _ = self._send(
            "POST",
            f"/users/{user_id}/subscriptions/{notification_type}/unsubscribe",
            credentials,
        )
        return {"notification_type": notification_type, "http_status": status}

    # -- User factors, enrollments, and risk --------------------------------------

    def _replace_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _query(params, ("strict",))
        body = _body(
            params, ("profile", "credentials", "type", "realmId"), required=("profile",)
        )
        _, payload = self._send(
            "PUT", f"/users/{user_id}", credentials, body=body, query=query
        )
        return {"user": _scrub_user(payload)}

    def _clear_user_chrome_data(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        status, _ = self._send(
            "POST", f"/users/{user_id}/clear-chrome-data", credentials
        )
        return {"user_id": user_id, "http_status": status}

    def _list_user_group_rules(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(params, "group_id")
        user_id = _seg(params, "user_id")
        items = _as_list(
            self._get(f"/groups/{group_id}/users/{user_id}/group-rules", credentials)
        )
        return {"rules": items}

    def _list_user_authenticator_enrollments(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        query = _csv_query(params, ("discloseIdentifiers",))
        payload = self._get(
            f"/users/{user_id}/authenticator-enrollments", credentials, query=query
        )
        return {"enrollments": payload}

    def _enroll_user_phone_authenticator(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        body = _body(
            params,
            ("authenticatorId", "profile"),
            required=("authenticatorId", "profile"),
        )
        _, payload = self._send(
            "POST",
            f"/users/{user_id}/authenticator-enrollments/phone",
            credentials,
            body=body,
        )
        return {"enrollment": _as_dict(payload)}

    def _get_user_authenticator_enrollment(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        enrollment_id = _seg(params, "enrollment_id")
        query = _csv_query(params, ("discloseIdentifiers",))
        payload = self._get(
            f"/users/{user_id}/authenticator-enrollments/{enrollment_id}",
            credentials,
            query=query,
        )
        return {"enrollment": _as_dict(payload)}

    def _delete_user_authenticator_enrollment(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        enrollment_id = _seg(params, "enrollment_id")
        return self._resource_delete(
            f"/users/{user_id}/authenticator-enrollments/{enrollment_id}",
            credentials,
            "enrollment_id",
            enrollment_id,
        )

    def _get_user_classification(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        payload = self._get(f"/users/{user_id}/classification", credentials)
        return {"classification": _as_dict(payload)}

    def _replace_user_classification(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        body = _body(params, ("type",), required=("type",))
        _, payload = self._send(
            "PUT", f"/users/{user_id}/classification", credentials, body=body
        )
        return {"classification": _as_dict(payload)}

    def _get_user_risk(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        payload = self._get(f"/users/{user_id}/risk", credentials)
        return {"risk": _as_dict(payload)}

    def _upsert_user_risk(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        body = _body(params, ("riskLevel", "riskReason"), required=("riskLevel",))
        _, payload = self._send("PUT", f"/users/{user_id}/risk", credentials, body=body)
        return {"risk": _as_dict(payload)}

    def _get_user_client_token(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        client_id = _seg(params, "client_id")
        token_id = _seg(params, "token_id")
        query = _query(params, ("expand",))
        payload = self._get(
            f"/users/{user_id}/clients/{client_id}/tokens/{token_id}",
            credentials,
            query=query,
        )
        return {"token": _as_dict(payload)}

    def _enroll_user_factor(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        query = _query(
            params, ("updatePhone", "templateId", "tokenLifetimeSeconds", "activate")
        )
        body = _body(
            params,
            ("factorType", "provider", "profile"),
            required=("factorType", "provider"),
        )
        _, payload = self._send(
            "POST", f"/users/{user_id}/factors", credentials, body=body, query=query
        )
        return {"factor": _scrub_factor_enrollment(payload)}

    def _list_user_security_questions(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        items = _as_list(self._get(f"/users/{user_id}/factors/questions", credentials))
        return {"questions": items}

    def _activate_user_factor(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        factor_id = _seg(params, "factor_id")
        body = _pick(
            params, ("passCode", "attestation", "clientData", "registrationData")
        )
        _, payload = self._send(
            "POST",
            f"/users/{user_id}/factors/{factor_id}/lifecycle/activate",
            credentials,
            body=body,
        )
        return {"factor": _scrub_factor_enrollment(payload)}

    def _resend_user_factor_enrollment(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        factor_id = _seg(params, "factor_id")
        query = _query(params, ("templateId",))
        body = _body(params, ("factorType",), required=("factorType",))
        _, payload = self._send(
            "POST",
            f"/users/{user_id}/factors/{factor_id}/resend",
            credentials,
            body=body,
            query=query,
        )
        return {"factor": _scrub_factor_enrollment(payload)}

    def _get_user_factor_transaction(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        factor_id = _seg(params, "factor_id")
        transaction_id = _seg(params, "transaction_id")
        payload = self._get(
            f"/users/{user_id}/factors/{factor_id}/transactions/{transaction_id}",
            credentials,
        )
        return {"transaction": _as_dict(payload)}

    def _verify_user_factor(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        factor_id = _seg(params, "factor_id")
        query = _query(params, ("templateId", "tokenLifetimeSeconds"))
        body = _pick(params, ("passCode", "answer", "nextPassCode"))
        _, payload = self._send(
            "POST",
            f"/users/{user_id}/factors/{factor_id}/verify",
            credentials,
            body=body,
            query=query,
        )
        return {"verification": _as_dict(payload)}

    def _list_yubikey_tokens(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("filter", "expand", "sortBy", "sortOrder"))
        items, next_after = self._paged_get(
            "/org/factors/yubikey_token/tokens", params, credentials, query=query
        )
        return {"tokens": items, "next_after": next_after}

    def _get_yubikey_token(self, params: dict, credentials: dict) -> dict:
        yubikey_token_id = _seg(params, "yubikey_token_id")
        payload = self._get(
            f"/org/factors/yubikey_token/tokens/{yubikey_token_id}", credentials
        )
        return {"token": _as_dict(payload)}

    def _list_webauthn_preregistrations(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        items = _as_list(
            self._get(
                self._url(
                    credentials,
                    f"/webauthn-registration/api/v1/users/{user_id}/enrollments",
                ),
                credentials,
            )
        )
        return {"enrollments": items}

    def _delete_webauthn_preregistration(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(params, "user_id")
        webauthn_enrollment_id = _seg(params, "webauthn_enrollment_id")
        return self._resource_delete(
            self._url(
                credentials,
                f"/webauthn-registration/api/v1/users/{user_id}/enrollments/{webauthn_enrollment_id}",
            ),
            credentials,
            "webauthn_enrollment_id",
            webauthn_enrollment_id,
        )

    def _mark_webauthn_preregistration_error(
        self, params: dict, credentials: dict
    ) -> dict:
        user_id = _seg(params, "user_id")
        webauthn_enrollment_id = _seg(params, "webauthn_enrollment_id")
        status, _ = self._send(
            "POST",
            self._url(
                credentials,
                f"/webauthn-registration/api/v1/users/{user_id}/enrollments/{webauthn_enrollment_id}/mark-error",
            ),
            credentials,
        )
        return {"webauthn_enrollment_id": webauthn_enrollment_id, "http_status": status}

    def _initiate_webauthn_fulfillment(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("userId", "fulfillmentProvider", "fulfillmentData"),
            required=("userId", "fulfillmentProvider"),
        )
        _, payload = self._send(
            "POST",
            self._url(
                credentials,
                "/webauthn-registration/api/v1/initiate-fulfillment-request",
            ),
            credentials,
            body=body,
        )
        return {"result": _as_dict(payload)}

    def _enroll_webauthn_preregistration(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "userId",
                "fulfillmentProvider",
                "enrollmentRpIds",
                "yubicoTransportKeyJWK",
            ),
            required=("userId", "fulfillmentProvider"),
        )
        _, payload = self._send(
            "POST",
            self._url(credentials, "/webauthn-registration/api/v1/enroll"),
            credentials,
            body=body,
        )
        return {"enrollment": _as_dict(payload)}

    def _activate_webauthn_preregistration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params,
            (
                "userId",
                "fulfillmentProvider",
                "serial",
                "version",
                "credResponses",
                "pinResponseJwe",
                "yubicoSigningJwks",
            ),
            required=("userId", "fulfillmentProvider"),
        )
        _, payload = self._send(
            "POST",
            self._url(credentials, "/webauthn-registration/api/v1/activate"),
            credentials,
            body=body,
        )
        return {"enrollment": _as_dict(payload)}

    def _send_webauthn_preregistration_pin(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _body(
            params,
            ("userId", "authenticatorEnrollmentId", "fulfillmentProvider"),
            required=("userId", "authenticatorEnrollmentId", "fulfillmentProvider"),
        )
        _, payload = self._send(
            "POST",
            self._url(credentials, "/webauthn-registration/api/v1/send-pin"),
            credentials,
            body=body,
        )
        return {"result": _as_dict(payload)}

    # -- Device extras, providers, and certificate authorities --------------------

    def _list_device_authenticator_enrollments(
        self, params: dict, credentials: dict
    ) -> dict:
        device_id = _seg(params, "device_id")
        items = _as_list(
            self._get(f"/devices/{device_id}/authenticator-enrollments", credentials)
        )
        return {"enrollments": items}

    def _get_device_capabilities(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        payload = self._get(f"/devices/{device_id}/capabilities", credentials)
        return {"capabilities": _as_dict(payload)}

    def _list_device_sessions(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        items = _as_list(
            self._get(f"/devices/{device_id}/device-sessions", credentials)
        )
        return {"sessions": items}

    def _list_device_os_accounts(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        query = _csv_query(params, ("expand",))
        items = _as_list(
            self._get(f"/devices/{device_id}/os-accounts", credentials, query=query)
        )
        return {"os_accounts": [_scrub_embedded_users(a, _scrub_user) for a in items]}

    def _get_device_os_account(self, params: dict, credentials: dict) -> dict:
        device_id = _seg(params, "device_id")
        os_account_id = _seg(params, "os_account_id")
        query = _csv_query(params, ("expand",))
        payload = self._get(
            f"/devices/{device_id}/os-accounts/{os_account_id}",
            credentials,
            query=query,
        )
        return {"os_account": _scrub_embedded_users(payload, _scrub_user)}

    def _get_device_os_account_capabilities(
        self, params: dict, credentials: dict
    ) -> dict:
        device_id = _seg(params, "device_id")
        os_account_id = _seg(params, "os_account_id")
        payload = self._get(
            f"/devices/{device_id}/os-accounts/{os_account_id}/capabilities",
            credentials,
        )
        return {"capabilities": _as_dict(payload)}

    def _list_device_posture_checks(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/device-posture-checks", credentials))
        return {"posture_checks": items}

    def _list_default_device_posture_checks(
        self, params: dict, credentials: dict
    ) -> dict:
        items = _as_list(self._get("/device-posture-checks/default", credentials))
        return {"posture_checks": items}

    def _create_device_posture_check(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "name",
                "description",
                "platform",
                "type",
                "query",
                "variableName",
                "mappingType",
                "remediationSettings",
            ),
            required=("name", "platform", "query", "variableName", "mappingType"),
        )
        _, payload = self._send(
            "POST", "/device-posture-checks", credentials, body=body
        )
        return {"posture_check": _as_dict(payload)}

    def _get_device_posture_check(self, params: dict, credentials: dict) -> dict:
        posture_check_id = _seg(params, "posture_check_id")
        payload = self._get(f"/device-posture-checks/{posture_check_id}", credentials)
        return {"posture_check": _as_dict(payload)}

    def _replace_device_posture_check(self, params: dict, credentials: dict) -> dict:
        posture_check_id = _seg(params, "posture_check_id")
        body = _body(
            params,
            (
                "name",
                "description",
                "platform",
                "type",
                "query",
                "variableName",
                "mappingType",
                "remediationSettings",
            ),
            required=("name", "platform", "query", "variableName", "mappingType"),
        )
        _, payload = self._send(
            "PUT", f"/device-posture-checks/{posture_check_id}", credentials, body=body
        )
        return {"posture_check": _as_dict(payload)}

    def _delete_device_posture_check(self, params: dict, credentials: dict) -> dict:
        posture_check_id = _seg(params, "posture_check_id")
        return self._resource_delete(
            f"/device-posture-checks/{posture_check_id}",
            credentials,
            "posture_check_id",
            posture_check_id,
        )

    def _list_proximity_provider_types(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/proximity-providers", credentials))
        return {"providers": items}

    def _get_proximity_provider(self, params: dict, credentials: dict) -> dict:
        proximity_provider_type = _seg(params, "proximity_provider_type")
        payload = self._get(
            f"/proximity-providers/{proximity_provider_type}", credentials
        )
        return {"provider": _as_dict(payload)}

    def _list_push_providers(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("type",))
        items = _as_list(self._get("/push-providers", credentials, query=query))
        return {"push_providers": [_scrub_push_provider(i) for i in items]}

    def _create_push_provider(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("name", "providerType", "configuration"),
            required=("name", "providerType", "configuration"),
        )
        _, payload = self._send("POST", "/push-providers", credentials, body=body)
        return {"push_provider": _scrub_push_provider(payload)}

    def _get_push_provider(self, params: dict, credentials: dict) -> dict:
        push_provider_id = _seg(params, "push_provider_id")
        payload = self._get(f"/push-providers/{push_provider_id}", credentials)
        return {"push_provider": _scrub_push_provider(payload)}

    def _replace_push_provider(self, params: dict, credentials: dict) -> dict:
        push_provider_id = _seg(params, "push_provider_id")
        body = _body(
            params,
            ("name", "providerType", "configuration"),
            required=("name", "providerType"),
        )
        _, payload = self._send(
            "PUT", f"/push-providers/{push_provider_id}", credentials, body=body
        )
        return {"push_provider": _scrub_push_provider(payload)}

    def _delete_push_provider(self, params: dict, credentials: dict) -> dict:
        push_provider_id = _seg(params, "push_provider_id")
        return self._resource_delete(
            f"/push-providers/{push_provider_id}",
            credentials,
            "push_provider_id",
            push_provider_id,
        )

    def _list_telephony_providers(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/telephony-providers", credentials))
        return {"telephony_providers": [_scrub_telephony_provider(i) for i in items]}

    def _create_telephony_provider(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "providerName",
                "providerCapability",
                "providerSid",
                "providerAuthToken",
                "providerSettings",
            ),
            required=("providerName", "providerSid", "providerAuthToken"),
        )
        _, payload = self._send("POST", "/telephony-providers", credentials, body=body)
        return {"telephony_provider": _scrub_telephony_provider(payload)}

    def _get_telephony_provider(self, params: dict, credentials: dict) -> dict:
        telephony_provider_id = _seg(params, "telephony_provider_id")
        payload = self._get(
            f"/telephony-providers/{telephony_provider_id}", credentials
        )
        return {"telephony_provider": _scrub_telephony_provider(payload)}

    def _update_telephony_provider(self, params: dict, credentials: dict) -> dict:
        telephony_provider_id = _seg(params, "telephony_provider_id")
        body = _pick(params, ("providerSid", "providerAuthToken", "providerSettings"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_telephony_provider needs a field to change"
            )
        _, payload = self._send(
            "PATCH",
            f"/telephony-providers/{telephony_provider_id}",
            credentials,
            body=body,
        )
        return {"telephony_provider": _scrub_telephony_provider(payload)}

    def _delete_telephony_provider(self, params: dict, credentials: dict) -> dict:
        telephony_provider_id = _seg(params, "telephony_provider_id")
        return self._resource_delete(
            f"/telephony-providers/{telephony_provider_id}",
            credentials,
            "telephony_provider_id",
            telephony_provider_id,
        )

    def _activate_telephony_provider(self, params: dict, credentials: dict) -> dict:
        telephony_provider_id = _seg(params, "telephony_provider_id")
        return self._resource_action(
            f"/telephony-providers/{telephony_provider_id}",
            credentials,
            "telephony_provider_id",
            telephony_provider_id,
            "activate",
        )

    def _deactivate_telephony_provider(self, params: dict, credentials: dict) -> dict:
        telephony_provider_id = _seg(params, "telephony_provider_id")
        return self._resource_action(
            f"/telephony-providers/{telephony_provider_id}",
            credentials,
            "telephony_provider_id",
            telephony_provider_id,
            "deactivate",
        )

    def _set_primary_telephony_provider(self, params: dict, credentials: dict) -> dict:
        telephony_provider_id = _seg(params, "telephony_provider_id")
        _, payload = self._send(
            "POST",
            f"/telephony-providers/{telephony_provider_id}/setAsPrimary",
            credentials,
        )
        return {"telephony_provider": _scrub_telephony_provider(payload)}

    def _test_telephony_provider(self, params: dict, credentials: dict) -> dict:
        telephony_provider_id = _seg(params, "telephony_provider_id")
        body = _body(
            params,
            ("phoneNumber", "countryCodeIso2", "factor"),
            required=("phoneNumber", "factor"),
        )
        status, _ = self._send(
            "POST",
            f"/telephony-providers/{telephony_provider_id}/test",
            credentials,
            body=body,
        )
        return {"telephony_provider_id": telephony_provider_id, "http_status": status}

    def _list_certificate_authorities(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("type", "caType", "expand"))
        items, next_after = self._links_page(
            self._url(credentials, "/pki/api/v2/certificate-authorities"),
            params,
            credentials,
            "data",
            query=query,
        )
        return {"certificate_authorities": items}

    def _get_certificate_authority(self, params: dict, credentials: dict) -> dict:
        certificate_authority_id = _seg(params, "certificate_authority_id")
        query = _query(params, ("expand",))
        payload = self._get(
            self._url(
                credentials,
                f"/pki/api/v2/certificate-authorities/{certificate_authority_id}",
            ),
            credentials,
            query=query,
        )
        return {"certificate_authority": _as_dict(payload)}

    def _list_certificate_authority_certificates(
        self, params: dict, credentials: dict
    ) -> dict:
        certificate_authority_id = _seg(params, "certificate_authority_id")
        items, next_after = self._links_page(
            self._url(
                credentials,
                f"/pki/api/v2/certificate-authorities/{certificate_authority_id}/certificates",
            ),
            params,
            credentials,
            "data",
        )
        return {"certificates": items}

    def _get_certificate_authority_certificate(
        self, params: dict, credentials: dict
    ) -> dict:
        certificate_authority_id = _seg(params, "certificate_authority_id")
        ski = _seg(params, "ski")
        payload = self._get(
            self._url(
                credentials,
                f"/pki/api/v2/certificate-authorities/{certificate_authority_id}/certificates/{ski}",
            ),
            credentials,
        )
        return {"certificate": _as_dict(payload)}

    def _list_registration_authorities(self, params: dict, credentials: dict) -> dict:
        certificate_authority_id = _seg(params, "certificate_authority_id")
        items, next_after = self._links_page(
            self._url(
                credentials,
                f"/pki/api/v2/certificate-authorities/{certificate_authority_id}/registration-authorities",
            ),
            params,
            credentials,
            "data",
        )
        return {"registration_authorities": items}

    def _get_registration_authority(self, params: dict, credentials: dict) -> dict:
        certificate_authority_id = _seg(params, "certificate_authority_id")
        registration_authority_id = _seg(params, "registration_authority_id")
        payload = self._get(
            self._url(
                credentials,
                f"/pki/api/v2/certificate-authorities/{certificate_authority_id}/registration-authorities/{registration_authority_id}",
            ),
            credentials,
        )
        return {"registration_authority": _as_dict(payload)}

    def _renew_certificate_authority(self, params: dict, credentials: dict) -> dict:
        certificate_authority_id = _seg(params, "certificate_authority_id")
        body = _pick(params, ("parallelConfigs", "rolloverConfigIds"))
        _, payload = self._send(
            "POST",
            self._url(
                credentials,
                f"/pki/api/v2/certificate-authorities/{certificate_authority_id}/renew",
            ),
            credentials,
            body=body,
        )
        return {"certificate_authority": _as_dict(payload)}

    def _replace_certificate_authority_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _query(params, (), required=("scope",))
        body = _required(params, "mappings")
        _, payload = self._send(
            "PUT",
            self._url(
                credentials, "/device-identity/api/v1/certificate-authority-mappings"
            ),
            credentials,
            body=body,
            query=query,
        )
        return {"mappings": _as_list(payload)}

    def _list_scope_certificate_authorities(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _query(params, (), required=("scope",))
        items = _as_list(
            self._get(
                self._url(
                    credentials,
                    "/device-identity/api/v1/certificate-authority-mappings/certificate-authorities",
                ),
                credentials,
                query=query,
            )
        )
        return {"certificate_authorities": items}

    def _get_app_authenticator_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _query(params, (), required=("oauthClientId",))
        items = _as_list(
            self._get(
                self._url(credentials, "/.well-known/app-authenticator-configuration"),
                credentials,
                query=query,
            )
        )
        return {"configurations": items}

    # -- Realms and realm assignments ---------------------------------------------

    def _list_realms(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("search", "sortBy", "sortOrder"))
        items, next_after = self._paged_get("/realms", params, credentials, query=query)
        return {"realms": items, "next_after": next_after}

    def _create_realm(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("profile",), required=("profile",))
        _, payload = self._send("POST", "/realms", credentials, body=body)
        return {"realm": _as_dict(payload)}

    def _get_realm(self, params: dict, credentials: dict) -> dict:
        realm_id = _seg(params, "realm_id")
        payload = self._get(f"/realms/{realm_id}", credentials)
        return {"realm": _as_dict(payload)}

    def _replace_realm(self, params: dict, credentials: dict) -> dict:
        realm_id = _seg(params, "realm_id")
        body = _body(params, ("profile",), required=("profile",))
        _, payload = self._send("PUT", f"/realms/{realm_id}", credentials, body=body)
        return {"realm": _as_dict(payload)}

    def _delete_realm(self, params: dict, credentials: dict) -> dict:
        realm_id = _seg(params, "realm_id")
        return self._resource_delete(
            f"/realms/{realm_id}", credentials, "realm_id", realm_id
        )

    def _list_realm_assignments(self, params: dict, credentials: dict) -> dict:
        items, next_after = self._paged_get("/realm-assignments", params, credentials)
        return {"assignments": items, "next_after": next_after}

    def _create_realm_assignment(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("name", "priority", "conditions", "actions"),
            required=("name", "conditions", "actions"),
        )
        _, payload = self._send("POST", "/realm-assignments", credentials, body=body)
        return {"assignment": _as_dict(payload)}

    def _list_realm_assignment_operations(
        self, params: dict, credentials: dict
    ) -> dict:
        items, next_after = self._paged_get(
            "/realm-assignments/operations", params, credentials
        )
        return {"operations": items, "next_after": next_after}

    def _execute_realm_assignment(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("assignmentId",), required=("assignmentId",))
        _, payload = self._send(
            "POST", "/realm-assignments/operations", credentials, body=body
        )
        return {"operation": _as_dict(payload)}

    def _get_realm_assignment(self, params: dict, credentials: dict) -> dict:
        realm_assignment_id = _seg(params, "realm_assignment_id")
        payload = self._get(f"/realm-assignments/{realm_assignment_id}", credentials)
        return {"assignment": _as_dict(payload)}

    def _replace_realm_assignment(self, params: dict, credentials: dict) -> dict:
        realm_assignment_id = _seg(params, "realm_assignment_id")
        body = _body(
            params,
            ("name", "priority", "conditions", "actions"),
            required=("name", "conditions", "actions"),
        )
        _, payload = self._send(
            "PUT", f"/realm-assignments/{realm_assignment_id}", credentials, body=body
        )
        return {"assignment": _as_dict(payload)}

    def _delete_realm_assignment(self, params: dict, credentials: dict) -> dict:
        realm_assignment_id = _seg(params, "realm_assignment_id")
        return self._resource_delete(
            f"/realm-assignments/{realm_assignment_id}",
            credentials,
            "realm_assignment_id",
            realm_assignment_id,
        )

    def _activate_realm_assignment(self, params: dict, credentials: dict) -> dict:
        realm_assignment_id = _seg(params, "realm_assignment_id")
        return self._resource_action(
            f"/realm-assignments/{realm_assignment_id}",
            credentials,
            "realm_assignment_id",
            realm_assignment_id,
            "activate",
        )

    def _deactivate_realm_assignment(self, params: dict, credentials: dict) -> dict:
        realm_assignment_id = _seg(params, "realm_assignment_id")
        return self._resource_action(
            f"/realm-assignments/{realm_assignment_id}",
            credentials,
            "realm_assignment_id",
            realm_assignment_id,
            "deactivate",
        )

    # -- Identity sources, directories, and agents --------------------------------

    def _create_identity_source_group(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        body = _body(
            params, ("externalId", "profile"), required=("externalId", "profile")
        )
        _, payload = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/groups",
            credentials,
            body=body,
        )
        return {"group": _as_dict(payload)}

    def _get_identity_source_group(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        source_group_ref = _seg(params, "source_group_ref")
        payload = self._get(
            f"/identity-sources/{identity_source_id}/groups/{source_group_ref}",
            credentials,
        )
        return {"group": _as_dict(payload)}

    def _update_identity_source_group(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        source_group_ref = _seg(params, "source_group_ref")
        body = _pick(params, ("externalId", "profile"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_identity_source_group needs a field to change"
            )
        _, payload = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/groups/{source_group_ref}",
            credentials,
            body=body,
        )
        return {"group": _as_dict(payload)}

    def _delete_identity_source_group(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        source_group_ref = _seg(params, "source_group_ref")
        return self._resource_delete(
            f"/identity-sources/{identity_source_id}/groups/{source_group_ref}",
            credentials,
            "source_group_ref",
            source_group_ref,
        )

    def _list_identity_source_group_members(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        source_group_ref = _seg(params, "source_group_ref")
        items, next_after = self._links_page(
            f"/identity-sources/{identity_source_id}/groups/{source_group_ref}/membership",
            params,
            credentials,
            "memberExternalIds",
        )
        return {"members": items, "next_after": next_after}

    def _add_identity_source_group_member(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        source_group_ref = _seg(params, "source_group_ref")
        body = _body(params, ("memberExternalId",), required=("memberExternalId",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/groups/{source_group_ref}/membership",
            credentials,
            body=body,
        )
        return {"source_group_ref": source_group_ref, "http_status": status}

    def _remove_identity_source_group_member(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        source_group_ref = _seg(params, "source_group_ref")
        member_external_id = _seg(params, "member_external_id")
        return self._resource_delete(
            f"/identity-sources/{identity_source_id}/groups/{source_group_ref}/membership/{member_external_id}",
            credentials,
            "member_external_id",
            member_external_id,
        )

    def _list_identity_source_sessions(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        items = _as_list(
            self._get(f"/identity-sources/{identity_source_id}/sessions", credentials)
        )
        return {"sessions": items}

    def _create_identity_source_session(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        _, payload = self._send(
            "POST", f"/identity-sources/{identity_source_id}/sessions", credentials
        )
        return {"session": _as_dict(payload)}

    def _get_identity_source_session(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        payload = self._get(
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}",
            credentials,
        )
        return {"session": _as_dict(payload)}

    def _delete_identity_source_session(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        return self._resource_delete(
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}",
            credentials,
            "identity_source_session_id",
            identity_source_session_id,
        )

    def _upload_identity_source_upsert(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        body = _body(params, ("entityType", "profiles"), required=("profiles",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/bulk-upsert",
            credentials,
            body=body,
        )
        return {
            "identity_source_session_id": identity_source_session_id,
            "http_status": status,
        }

    def _upload_identity_source_delete(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        body = _body(params, ("entityType", "profiles"), required=("profiles",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/bulk-delete",
            credentials,
            body=body,
        )
        return {
            "identity_source_session_id": identity_source_session_id,
            "http_status": status,
        }

    def _upload_identity_source_groups_upsert(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        body = _body(params, ("profiles",), required=("profiles",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/bulk-groups-upsert",
            credentials,
            body=body,
        )
        return {
            "identity_source_session_id": identity_source_session_id,
            "http_status": status,
        }

    def _upload_identity_source_groups_delete(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        body = _body(params, ("externalIds",), required=("externalIds",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/bulk-groups-delete",
            credentials,
            body=body,
        )
        return {
            "identity_source_session_id": identity_source_session_id,
            "http_status": status,
        }

    def _upload_identity_source_group_memberships_upsert(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        body = _body(params, ("memberships",), required=("memberships",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/bulk-group-memberships-upsert",
            credentials,
            body=body,
        )
        return {
            "identity_source_session_id": identity_source_session_id,
            "http_status": status,
        }

    def _upload_identity_source_group_memberships_delete(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        body = _body(params, ("memberships",), required=("memberships",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/bulk-group-memberships-delete",
            credentials,
            body=body,
        )
        return {
            "identity_source_session_id": identity_source_session_id,
            "http_status": status,
        }

    def _upload_identity_source_devices_upsert(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        body = _body(params, ("profiles",), required=("profiles",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/bulk-devices-upsert",
            credentials,
            body=body,
        )
        return {
            "identity_source_session_id": identity_source_session_id,
            "http_status": status,
        }

    def _upload_identity_source_devices_delete(
        self, params: dict, credentials: dict
    ) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        body = _body(params, ("externalIds",), required=("externalIds",))
        status, _ = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/bulk-devices-delete",
            credentials,
            body=body,
        )
        return {
            "identity_source_session_id": identity_source_session_id,
            "http_status": status,
        }

    def _start_identity_source_import(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        identity_source_session_id = _seg(params, "identity_source_session_id")
        _, payload = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/sessions/{identity_source_session_id}/start-import",
            credentials,
        )
        return {"session": _as_dict(payload)}

    def _create_identity_source_user(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        body = _body(
            params, ("externalId", "profile"), required=("externalId", "profile")
        )
        _, payload = self._send(
            "POST",
            f"/identity-sources/{identity_source_id}/users",
            credentials,
            body=body,
        )
        return {"user": _as_dict(payload)}

    def _get_identity_source_user(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        external_id = _seg(params, "external_id")
        payload = self._get(
            f"/identity-sources/{identity_source_id}/users/{external_id}", credentials
        )
        return {"user": _as_dict(payload)}

    def _replace_identity_source_user(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        external_id = _seg(params, "external_id")
        body = _body(params, ("externalId", "profile"), required=("profile",))
        _, payload = self._send(
            "PUT",
            f"/identity-sources/{identity_source_id}/users/{external_id}",
            credentials,
            body=body,
        )
        return {"user": _as_dict(payload)}

    def _update_identity_source_user(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        external_id = _seg(params, "external_id")
        body = _body(params, ("profile",), required=("profile",))
        _, payload = self._send(
            "PATCH",
            f"/identity-sources/{identity_source_id}/users/{external_id}",
            credentials,
            body=body,
        )
        return {"user": _as_dict(payload)}

    def _delete_identity_source_user(self, params: dict, credentials: dict) -> dict:
        identity_source_id = _seg(params, "identity_source_id")
        external_id = _seg(params, "external_id")
        return self._resource_delete(
            f"/identity-sources/{identity_source_id}/users/{external_id}",
            credentials,
            "external_id",
            external_id,
        )

    def _update_directory_group_membership(
        self, params: dict, credentials: dict
    ) -> dict:
        directory_app_id = _seg(params, "directory_app_id")
        body = _body(params, ("id", "parameters"), required=("id", "parameters"))
        status, _ = self._send(
            "POST",
            f"/directories/{directory_app_id}/groups/modify",
            credentials,
            body=body,
        )
        return {"directory_app_id": directory_app_id, "http_status": status}

    def _query_directory_group(self, params: dict, credentials: dict) -> dict:
        directory_app_id = _seg(params, "directory_app_id")
        group_id = _seg(params, "group_id")
        body = _body(params, ("attributes",), required=("attributes",))
        _, payload = self._send(
            "POST",
            f"/directories/{directory_app_id}/groups/{group_id}/query",
            credentials,
            body=body,
        )
        return {"query": _as_dict(payload)}

    def _get_directory_group_query_result(
        self, params: dict, credentials: dict
    ) -> dict:
        directory_app_id = _seg(params, "directory_app_id")
        group_id = _seg(params, "group_id")
        query_result_id = _seg(params, "query_result_id")
        payload = self._get(
            f"/directories/{directory_app_id}/groups/{group_id}/query/{query_result_id}",
            credentials,
        )
        return {"result": _as_dict(payload)}

    def _invoke_directory_remote_script(self, params: dict, credentials: dict) -> dict:
        directory_app_id = _seg(params, "directory_app_id")
        body = _body(params, ("type", "payload"), required=("type",))
        _, payload = self._send(
            "POST",
            f"/directories/{directory_app_id}/invoke-remote-script",
            credentials,
            body=body,
        )
        return {"result": _as_dict(payload)}

    def _list_agent_pools(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("poolType", "limitPerPoolType", "after"))
        items = _as_list(self._get("/agentPools", credentials, query=query))
        return {"agent_pools": items}

    def _list_agent_pool_updates(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        query = _query(params, ("scheduled",))
        items = _as_list(
            self._get(f"/agentPools/{agent_pool_id}/updates", credentials, query=query)
        )
        return {"updates": items}

    def _create_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        body = _body(
            params,
            (
                "name",
                "agentType",
                "agents",
                "targetVersion",
                "schedule",
                "notifyAdmin",
                "enabled",
                "reason",
                "sortOrder",
            ),
            required=("agentType",),
        )
        _, payload = self._send(
            "POST", f"/agentPools/{agent_pool_id}/updates", credentials, body=body
        )
        return {"update": _as_dict(payload)}

    def _get_agent_pool_update_settings(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        payload = self._get(
            f"/agentPools/{agent_pool_id}/updates/settings", credentials
        )
        return {"settings": _as_dict(payload)}

    def _update_agent_pool_update_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        body = _body(
            params,
            (
                "agentType",
                "releaseChannel",
                "continueOnError",
                "latestVersion",
                "minimalSupportedVersion",
            ),
            required=("agentType",),
        )
        _, payload = self._send(
            "POST",
            f"/agentPools/{agent_pool_id}/updates/settings",
            credentials,
            body=body,
        )
        return {"settings": _as_dict(payload)}

    def _get_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        payload = self._get(
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}", credentials
        )
        return {"update": _as_dict(payload)}

    def _update_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        body = _pick(
            params,
            (
                "name",
                "agentType",
                "agents",
                "targetVersion",
                "schedule",
                "notifyAdmin",
                "enabled",
                "reason",
                "sortOrder",
            ),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_agent_pool_update needs a field to change"
            )
        _, payload = self._send(
            "POST",
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}",
            credentials,
            body=body,
        )
        return {"update": _as_dict(payload)}

    def _delete_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        return self._resource_delete(
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}",
            credentials,
            "agent_update_id",
            agent_update_id,
        )

    def _activate_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        _, payload = self._send(
            "POST",
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}/activate",
            credentials,
        )
        return {"update": _as_dict(payload)}

    def _deactivate_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        _, payload = self._send(
            "POST",
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}/deactivate",
            credentials,
        )
        return {"update": _as_dict(payload)}

    def _pause_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        _, payload = self._send(
            "POST",
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}/pause",
            credentials,
        )
        return {"update": _as_dict(payload)}

    def _resume_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        _, payload = self._send(
            "POST",
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}/resume",
            credentials,
        )
        return {"update": _as_dict(payload)}

    def _retry_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        _, payload = self._send(
            "POST",
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}/retry",
            credentials,
        )
        return {"update": _as_dict(payload)}

    def _stop_agent_pool_update(self, params: dict, credentials: dict) -> dict:
        agent_pool_id = _seg(params, "agent_pool_id")
        agent_update_id = _seg(params, "agent_update_id")
        _, payload = self._send(
            "POST",
            f"/agentPools/{agent_pool_id}/updates/{agent_update_id}/stop",
            credentials,
        )
        return {"update": _as_dict(payload)}

    # -- Shared Signals Framework -------------------------------------------------

    def _list_security_events_providers(self, params: dict, credentials: dict) -> dict:
        items = _as_list(self._get("/security-events-providers", credentials))
        return {"providers": items}

    def _create_security_events_provider(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params, ("name", "type", "settings"), required=("name", "type", "settings")
        )
        _, payload = self._send(
            "POST", "/security-events-providers", credentials, body=body
        )
        return {"provider": _as_dict(payload)}

    def _get_security_events_provider(self, params: dict, credentials: dict) -> dict:
        security_events_provider_id = _seg(params, "security_events_provider_id")
        payload = self._get(
            f"/security-events-providers/{security_events_provider_id}", credentials
        )
        return {"provider": _as_dict(payload)}

    def _replace_security_events_provider(
        self, params: dict, credentials: dict
    ) -> dict:
        security_events_provider_id = _seg(params, "security_events_provider_id")
        body = _body(
            params, ("name", "type", "settings"), required=("name", "type", "settings")
        )
        _, payload = self._send(
            "PUT",
            f"/security-events-providers/{security_events_provider_id}",
            credentials,
            body=body,
        )
        return {"provider": _as_dict(payload)}

    def _delete_security_events_provider(self, params: dict, credentials: dict) -> dict:
        security_events_provider_id = _seg(params, "security_events_provider_id")
        return self._resource_delete(
            f"/security-events-providers/{security_events_provider_id}",
            credentials,
            "security_events_provider_id",
            security_events_provider_id,
        )

    def _activate_security_events_provider(
        self, params: dict, credentials: dict
    ) -> dict:
        security_events_provider_id = _seg(params, "security_events_provider_id")
        return self._resource_action(
            f"/security-events-providers/{security_events_provider_id}",
            credentials,
            "security_events_provider_id",
            security_events_provider_id,
            "activate",
        )

    def _deactivate_security_events_provider(
        self, params: dict, credentials: dict
    ) -> dict:
        security_events_provider_id = _seg(params, "security_events_provider_id")
        return self._resource_action(
            f"/security-events-providers/{security_events_provider_id}",
            credentials,
            "security_events_provider_id",
            security_events_provider_id,
            "deactivate",
        )

    def _get_ssf_configuration(self, params: dict, credentials: dict) -> dict:
        payload = self._get(
            self._url(credentials, "/.well-known/ssf-configuration"), credentials
        )
        return {"configuration": _as_dict(payload)}

    def _get_ssf_streams(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("stream_id",))
        payload = self._get("/ssf/stream", credentials, query=query)
        return {"streams": _scrub_ssf_stream(payload)}

    def _create_ssf_stream(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            ("delivery", "events_requested", "format"),
            required=("delivery", "events_requested"),
        )
        _, payload = self._send("POST", "/ssf/stream", credentials, body=body)
        return {"stream": _scrub_ssf_stream(payload)}

    def _replace_ssf_stream(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "delivery",
                "events_requested",
                "format",
                "aud",
                "stream_id",
                "min_verification_interval",
            ),
            required=("stream_id", "delivery", "events_requested"),
        )
        _, payload = self._send("PUT", "/ssf/stream", credentials, body=body)
        return {"stream": _scrub_ssf_stream(payload)}

    def _update_ssf_stream(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params,
            (
                "delivery",
                "events_requested",
                "format",
                "aud",
                "stream_id",
                "min_verification_interval",
            ),
            required=("stream_id", "delivery", "events_requested"),
        )
        _, payload = self._send("PATCH", "/ssf/stream", credentials, body=body)
        return {"stream": _scrub_ssf_stream(payload)}

    def _delete_ssf_stream(self, params: dict, credentials: dict) -> dict:
        query = _query(params, ("stream_id",))
        status, _ = self._send("DELETE", "/ssf/stream", credentials, query=query)
        return {"deleted": True, "http_status": status}

    def _get_ssf_stream_status(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (), required=("stream_id",))
        payload = self._get("/ssf/stream/status", credentials, query=query)
        return {"status": _as_dict(payload)}

    def _verify_ssf_stream(self, params: dict, credentials: dict) -> dict:
        body = _body(params, ("stream_id", "state"), required=("stream_id",))
        _, payload = self._send(
            "POST", "/ssf/stream/verification", credentials, body=body
        )
        return {"result": _as_dict(payload)}


# ---- Module helpers ---------------------------------------------------------


def _scrub_application(payload: Any) -> dict:
    """Drop OAuth client credentials and signing material from app responses.

    Okta app payloads include ``credentials.oauthClient.client_secret`` and
    ``credentials.signing`` material for SAML apps. Drop the whole credentials
    block — operator UIs that need it can hit Okta directly.
    """
    if not isinstance(payload, dict):
        return {}
    return scrub.drop(payload, ["credentials"])


def _scrub_app_user(payload: Any) -> dict:
    """Drop the per-app credentials block on application-user assignments.

    ``GET /apps/{id}/users`` returns each assignment's ``credentials`` which can
    carry the user's password for password-vaulted SWA apps.
    """
    if not isinstance(payload, dict):
        return {}
    return scrub.drop(payload, ["credentials"])


def _scrub_factor(payload: Any) -> dict:
    """Drop factor secrets (TOTP seeds, security question answers).

    Okta factor payloads can include ``profile.secret`` / ``profile.sharedSecret``
    (TOTP) and ``profile.answer`` (security question). Mask defensively.
    """
    if not isinstance(payload, dict):
        return {}
    profile = payload.get("profile")
    if isinstance(profile, dict):
        scrubbed_profile = scrub.drop(profile, ["secret", "sharedSecret", "answer"])
        payload = {**payload, "profile": scrubbed_profile}
    return payload


def _scrub_auth_server(payload: Any) -> dict:
    """Drop signing credential material from authorization server payloads."""
    if not isinstance(payload, dict):
        return {}
    return scrub.drop(payload, ["credentials"])


def _scrub_user(payload: Any) -> dict:
    """Drop Okta credentials block — may carry password hashes and recovery answers.

    Okta returns ``credentials.password`` (hashed) and ``credentials.recovery_question``
    on user payloads. Even hashed material is sensitive; the connector should not
    round-trip credentials material through normal capability responses.
    """
    if not isinstance(payload, dict):
        return {}
    return scrub.drop(payload, ["credentials"])


def _scrub_device_user(payload: Any) -> dict:
    payload = _as_dict(payload)
    if not isinstance(payload.get("user"), dict):
        return payload
    return {**payload, "user": _scrub_user(payload["user"])}


def _scrub_embedded_users(payload: Any, scrub_item) -> dict:
    payload = _as_dict(payload)
    embedded = payload.get("_embedded")
    users = embedded.get("users") if isinstance(embedded, dict) else None
    if not isinstance(users, list):
        return payload
    embedded = {**embedded, "users": [scrub_item(u) for u in users]}
    return {**payload, "_embedded": embedded}


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


_READ_ONLY_KEYS = ("id", "created", "lastUpdated", "status", "_links", "_embedded")

_APP_FIELDS = (
    "name",
    "signOnMode",
    "settings",
    "credentials",
    "visibility",
    "accessibility",
    "profile",
)

_ZONE_FIELDS = (
    "type",
    "usage",
    "gateways",
    "proxies",
    "locations",
    "asns",
    "proxyType",
    "ipServiceCategories",
)

_STANDARD_ROLE_TYPES = (
    "ACCESS_CERTIFICATIONS_ADMIN",
    "ACCESS_REQUESTS_ADMIN",
    "API_ACCESS_MANAGEMENT_ADMIN",
    "APP_ADMIN",
    "GROUP_MEMBERSHIP_ADMIN",
    "HELP_DESK_ADMIN",
    "ORG_ADMIN",
    "READ_ONLY_ADMIN",
    "REPORT_ADMIN",
    "SUPER_ADMIN",
    "USER_ADMIN",
    "WORKFLOWS_ADMIN",
)


def _role_body(params: dict) -> dict:
    role_type = _required(params, "type")
    if role_type == "CUSTOM":
        return {
            "type": "CUSTOM",
            "role": str(_required(params, "role")),
            "resource-set": str(_required(params, "resource_set")),
        }
    if role_type not in _STANDARD_ROLE_TYPES:
        raise ExecutionError(BAD_REQUEST, f"unsupported role type: {role_type}")
    return {"type": role_type}


def _role_query(params: dict) -> Optional[dict]:
    if params.get("disableNotifications"):
        return {"disableNotifications": "true"}
    return None


def _group_rule_body(params: dict) -> dict:
    group_ids = params.get("group_ids")
    if not isinstance(group_ids, list) or not group_ids:
        raise ExecutionError(BAD_REQUEST, "group_ids must be a non-empty list")
    conditions: dict[str, Any] = {
        "expression": {
            "type": "urn:okta:expression:1.0",
            "value": str(_required(params, "expression")),
        }
    }
    if params.get("exclude_user_ids"):
        conditions["people"] = {
            "users": {"exclude": [str(u) for u in params["exclude_user_ids"]]}
        }
    return {
        "type": "group_rule",
        "name": str(_required(params, "name")),
        "conditions": conditions,
        "actions": {"assignUserToGroups": {"groupIds": [str(g) for g in group_ids]}},
    }


def _trusted_origin_body(params: dict) -> dict:
    scopes = params.get("scopes")
    if not isinstance(scopes, list) or not scopes:
        raise ExecutionError(BAD_REQUEST, "scopes must be a non-empty list")
    return {
        "name": str(_required(params, "name")),
        "origin": str(_required(params, "origin")),
        "scopes": [{"type": s} if isinstance(s, str) else s for s in scopes],
    }


def _event_hook_body(params: dict) -> dict:
    event_types = params.get("event_types")
    if not isinstance(event_types, list) or not event_types:
        raise ExecutionError(BAD_REQUEST, "event_types must be a non-empty list")
    config: dict[str, Any] = {"uri": str(_required(params, "uri"))}
    if params.get("headers"):
        config["headers"] = params["headers"]
    if params.get("auth_header_key"):
        config["authScheme"] = {
            "type": "HEADER",
            "key": str(params["auth_header_key"]),
            "value": str(_required(params, "auth_header_value")),
        }
    return {
        "name": str(_required(params, "name")),
        "events": {"type": "EVENT_TYPE", "items": [str(e) for e in event_types]},
        "channel": {"type": "HTTP", "version": "1.0.0", "config": config},
    }


def _scrub_event_hook(payload: Any) -> dict:
    if not isinstance(payload, dict):
        return {}
    channel = payload.get("channel")
    config = channel.get("config") if isinstance(channel, dict) else None
    if not isinstance(config, dict):
        return payload
    config = dict(config)
    # authScheme.value is the shared secret Okta sends to the hook endpoint.
    if isinstance(config.get("authScheme"), dict):
        config["authScheme"] = scrub.drop(config["authScheme"], ["value"])
    # Custom header values often carry API keys for the receiving service.
    if isinstance(config.get("headers"), list):
        config["headers"] = [scrub.drop(h, ["value"]) for h in config["headers"]]
    return {**payload, "channel": {**channel, "config": config}}


def _pick(params: dict, keys) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _pick_query(params: dict, keys) -> Optional[dict]:
    query = {k: str(params[k]) for k in keys if params.get(k)}
    return query or None


def _as_list(payload: Any) -> list:
    return payload if isinstance(payload, list) else []


def _as_dict(payload: Any) -> dict:
    return payload if isinstance(payload, dict) else {}


def _flag(value: Any) -> str:
    return "true" if value else "false"


def _seg(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return quote(value, safe="")


def _query(params: dict, keys=(), flags=(), required=()) -> Optional[dict]:
    query = {k: str(_required(params, k)) for k in required}
    query.update({k: str(params[k]) for k in keys if params.get(k) not in (None, "")})
    query.update({k: _flag(params[k]) for k in flags if params.get(k) is not None})
    return query or None


def _pem_certificate(params: dict) -> str:
    pem = str(_required(params, "certificate")).strip()
    if not pem.startswith("-----BEGIN CERTIFICATE-----") or not pem.endswith(
        "-----END CERTIFICATE-----"
    ):
        raise ExecutionError(BAD_REQUEST, "certificate must be a PEM X.509 certificate")
    return pem + "\n"


def _csv_query(params: dict, keys) -> Optional[dict]:
    query = {}
    for key in keys:
        value = params.get(key)
        if isinstance(value, (list, tuple)):
            value = ",".join(str(v) for v in value)
        if value not in (None, ""):
            query[key] = str(value)
    return query or None


def _body(params: dict, keys, required=()) -> dict:
    for key in required:
        _required(params, key)
    return _pick(params, keys)


def _scrub_idp(payload: Any) -> dict:
    if not isinstance(payload, dict):
        return {}
    protocol = payload.get("protocol")
    creds = protocol.get("credentials") if isinstance(protocol, dict) else None
    if not isinstance(creds, dict):
        return payload
    creds = dict(creds)
    for block, field in _IDP_SECRET_FIELDS:
        if isinstance(creds.get(block), dict):
            creds[block] = scrub.drop(creds[block], [field])
    return {**payload, "protocol": {**protocol, "credentials": creds}}


_IDP_SECRET_FIELDS = (
    # client_secret is the OAuth secret Okta uses at the upstream IdP.
    ("client", "client_secret"),
    # privateKey is the Apple IdP's Sign in with Apple signing key.
    ("signing", "privateKey"),
    # apiKey is the Persona IDV vendor API key.
    ("bearer", "apiKey"),
)


def _scrub_inline_hook(payload: Any) -> dict:
    payload = _scrub_event_hook(payload)
    channel = payload.get("channel")
    config = channel.get("config") if isinstance(channel, dict) else None
    if not isinstance(config, dict):
        return payload
    # clientSecret is the OAuth secret Okta uses to call an OAUTH channel hook.
    config = scrub.drop(config, ["clientSecret"])
    return {**payload, "channel": {**channel, "config": config}}


def _scrub_log_stream(payload: Any) -> dict:
    if not isinstance(payload, dict):
        return {}
    settings = payload.get("settings")
    if not isinstance(settings, dict):
        return payload
    # token is the Splunk HTTP Event Collector token.
    return {**payload, "settings": scrub.drop(settings, ["token"])}


def _scrub_client_secret(payload: Any) -> dict:
    # client_secret is the OAuth client secret value.
    return scrub.drop(_as_dict(payload), ["client_secret"])


def _scrub_api_service(payload: Any) -> dict:
    # clientSecret / client_secret are the integration's OAuth client secret.
    return scrub.drop(_as_dict(payload), ["clientSecret", "client_secret"])


def _scrub_captcha(payload: Any) -> dict:
    # secretKey is the CAPTCHA provider's server-side secret.
    return scrub.drop(_as_dict(payload), ["secretKey"])


def _scrub_telephony_provider(payload: Any) -> dict:
    # providerAuthToken is the Twilio or Telesign API auth token.
    return scrub.drop(_as_dict(payload), ["providerAuthToken"])


def _scrub_email_server(payload: Any) -> dict:
    # password / clientSecret / privateKey authenticate Okta to the SMTP server.
    return scrub.drop(_as_dict(payload), ["password", "clientSecret", "privateKey"])


def _scrub_push_provider(payload: Any) -> dict:
    payload = _as_dict(payload)
    config = payload.get("configuration")
    if not isinstance(config, dict):
        return payload
    # tokenSigningKey (APNs) and serviceAccountJson (FCM) are private keys.
    config = scrub.drop(config, ["tokenSigningKey", "serviceAccountJson"])
    return {**payload, "configuration": config}


def _scrub_ssf_stream(payload: Any) -> Any:
    if isinstance(payload, list):
        return [_scrub_ssf_stream(p) for p in payload]
    payload = _as_dict(payload)
    delivery = payload.get("delivery")
    if not isinstance(delivery, dict):
        return payload
    # authorization_header is the receiver's bearer credential for SET pushes.
    delivery = scrub.drop(delivery, ["authorization_header"])
    return {**payload, "delivery": delivery}


def _scrub_provisioning_connection(payload: Any) -> dict:
    payload = _as_dict(payload)
    profile = payload.get("profile")
    if not isinstance(profile, dict):
        return payload
    # token is the API token Okta uses to provision into the app.
    return {**payload, "profile": scrub.drop(profile, ["token", "clientSecret"])}


def _scrub_factor_enrollment(payload: Any) -> dict:
    payload = _scrub_factor(payload)
    embedded = payload.get("_embedded")
    activation = embedded.get("activation") if isinstance(embedded, dict) else None
    if not isinstance(activation, dict):
        return payload
    # sharedSecret and the qrcode link carry the TOTP seed.
    activation = scrub.drop(activation, ["sharedSecret"])
    links = activation.get("_links")
    if isinstance(links, dict):
        activation = {**activation, "_links": scrub.drop(links, ["qrcode"])}
    return {**payload, "_embedded": {**embedded, "activation": activation}}
