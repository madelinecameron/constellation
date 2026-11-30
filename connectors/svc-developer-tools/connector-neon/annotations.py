"""Effect and scope annotations for the Neon capabilities."""

SCOPE_ROLES = [
    {
        "name": "organization",
        "label": "Neon organization",
        "description": (
            "Organization ID the call acts on, such as org-...; see "
            "neon.list_user_organizations"
        ),
        "case_insensitive": False,
    },
    {
        "name": "project",
        "label": "Neon project",
        "description": (
            "Project ID the call acts on, such as polished-sun-123456; see "
            "neon.list_projects"
        ),
        "case_insensitive": False,
    },
    {
        "name": "branch",
        "label": "Neon branch",
        "description": (
            "Branch ID the call acts on, such as br-...; see neon.list_branches"
        ),
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "neon.accept_project_transfer_request": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "org_id": "organization"},
    },
    "neon.add_jwks": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.add_neon_auth_domain": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.add_neon_auth_oauth_provider": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.compare_branch_schema": {
        "effect": "read",
        "scopes": {
            "project_id": "project",
            "branch_id": "branch",
            "base_branch_id": "branch",
        },
    },
    "neon.count_branches": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.count_projects": {"effect": "read", "scopes": {"org_id": "organization"}},
    "neon.create_anonymized_branch": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "neon.create_branch": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.create_bucket": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.create_credential": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.create_data_api": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.create_database": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.create_endpoint": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.create_neon_auth_oauth_client": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.create_neon_auth_user": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.create_org_invitations": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "neon.create_project": {"effect": "write"},
    "neon.create_project_transfer_request": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "neon.create_role": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.create_snapshot": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.create_trigger": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_branch": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_bucket": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_bucket_object": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_bucket_objects_by_prefix": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_custom_domain": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_data_api": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_database": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_endpoint": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "neon.delete_function": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_jwks": {"effect": "destructive", "scopes": {"project_id": "project"}},
    "neon.delete_neon_auth_domains": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_neon_auth_oauth_client": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_neon_auth_oauth_provider": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_neon_auth_user": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_org_vpc_endpoint": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "neon.delete_project": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "neon.delete_project_vpc_endpoint": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "neon.delete_role": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.delete_snapshot": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "neon.delete_spending_limit": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "neon.delete_trigger": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.deploy_function": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.disable_neon_auth": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.disable_realtime": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.enable_neon_auth": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.enable_realtime": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.finalize_branch_restore": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_ai_gateway": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_anonymization_status": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_auth_details": {"effect": "read", "unscoped": True},
    "neon.get_backup_schedule": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_branch": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_branch_consumption": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "neon.get_branch_schema": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_branch_storage": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_connection_uri": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_current_user": {"effect": "read", "unscoped": True},
    "neon.get_data_api": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_database": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_endpoint": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.get_function": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_legacy_project_consumption": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "neon.get_masking_rules": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth_allow_localhost": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth_email_password": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth_email_provider": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth_oauth_client": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth_oauth_provider_plugin": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth_phone_number_plugin": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth_plugins": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_neon_auth_webhooks": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_operation": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.get_org_member": {"effect": "read", "scopes": {"org_id": "organization"}},
    "neon.get_org_vpc_endpoint": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "neon.get_organization": {"effect": "read", "scopes": {"org_id": "organization"}},
    "neon.get_project": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.get_project_advisors": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_project_consumption": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "neon.get_realtime": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_role": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.get_spending_limit": {"effect": "read", "scopes": {"org_id": "organization"}},
    "neon.get_trigger": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.grant_project_permission": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "neon.list_api_keys": {"effect": "read"},
    "neon.list_branch_endpoints": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_branches": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.list_bucket_objects": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_buckets": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_credentials": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_custom_domains": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_databases": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_endpoints": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.list_functions": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_jwks": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.list_log_field_values": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_log_fields": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_neon_auth_domains": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_neon_auth_oauth_clients": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_neon_auth_oauth_providers": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_operations": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.list_org_api_keys": {"effect": "read", "scopes": {"org_id": "organization"}},
    "neon.list_org_invitations": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "neon.list_org_members": {"effect": "read", "scopes": {"org_id": "organization"}},
    "neon.list_org_vpc_endpoints": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "neon.list_preload_libraries": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "neon.list_project_members": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "neon.list_project_permissions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "neon.list_project_vpc_endpoints": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "neon.list_projects": {"effect": "read", "scopes": {"org_id": "organization"}},
    "neon.list_regions": {"effect": "read", "scopes": {"org_id": "organization"}},
    "neon.list_roles": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_shared_projects": {"effect": "read"},
    "neon.list_snapshots": {"effect": "read", "scopes": {"project_id": "project"}},
    "neon.list_triggers": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.list_user_organizations": {"effect": "read"},
    "neon.presign_bucket_object": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.query_logs": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.recover_project": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.register_custom_domain": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.remove_org_member": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "neon.remove_project_member_role": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "neon.reset_role_password": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.restart_endpoint": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.restore_branch": {
        "effect": "destructive",
        "scopes": {
            "project_id": "project",
            "branch_id": "branch",
            "source_branch_id": "branch",
        },
    },
    "neon.restore_snapshot": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "target_branch_id": "branch"},
    },
    "neon.reveal_credential": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.reveal_realtime_secret": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.reveal_role_password": {
        "effect": "read",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.revoke_api_key": {"effect": "destructive"},
    "neon.revoke_credential": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.revoke_org_api_key": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "neon.revoke_project_permission": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "neon.rotate_credential": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.rotate_neon_auth_oauth_client_secret": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.rotate_realtime_secret": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.set_backup_schedule": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.set_branch_protected": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.set_default_branch": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.set_neon_auth_allow_localhost": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.set_neon_auth_user_roles": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.set_neon_auth_webhooks": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.set_org_vpc_endpoint": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "neon.set_project_member_role": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "neon.set_project_vpc_endpoint": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "neon.set_spending_limit": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "neon.start_anonymization": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.start_endpoint": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.suspend_endpoint": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.test_neon_auth_email_provider": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.transfer_projects": {
        "effect": "destructive",
        "scopes": {
            "source_org_id": "organization",
            "destination_org_id": "organization",
        },
    },
    "neon.update_branch": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_data_api": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_database": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_endpoint": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.update_function": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_masking_rules": {
        "effect": "destructive",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_neon_auth_email_password": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_neon_auth_email_provider": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_neon_auth_magic_link_plugin": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_neon_auth_oauth_client": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_neon_auth_oauth_provider": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_neon_auth_oauth_provider_plugin": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_neon_auth_organization_plugin": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_neon_auth_phone_number_plugin": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
    "neon.update_org_member": {"effect": "write", "scopes": {"org_id": "organization"}},
    "neon.update_project": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.update_snapshot": {"effect": "write", "scopes": {"project_id": "project"}},
    "neon.update_trigger": {
        "effect": "write",
        "scopes": {"project_id": "project", "branch_id": "branch"},
    },
}
