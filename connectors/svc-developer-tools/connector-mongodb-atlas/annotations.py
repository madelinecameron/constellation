"""Effect and scope annotations for the MongoDB Atlas capabilities."""

SCOPE_ROLES = [
    {
        "name": "organization",
        "label": "Atlas organization",
        "description": "Organization ID whose users and projects the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "project",
        "label": "Atlas project",
        "description": "Project (group) ID whose clusters the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "cluster",
        "label": "Cluster",
        "description": "Cluster name within the project",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "mongodb_atlas.accept_stream_vpc_peering_connection": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.acknowledge_alert": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.add_api_key_access_entries": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.add_custom_zone_mappings": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.add_ip_access_entry": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.add_org_service_account_access_entries": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.add_org_user_role": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.add_pinned_namespaces": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.add_project_service_account_access_entries": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.add_project_teams": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.add_project_user": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.add_project_user_role": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.add_team_user": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.assign_project_api_key": {
        "effect": "write",
        "scopes": {"group_id": "project", "org_id": "organization"},
    },
    "mongodb_atlas.assign_project_service_account": {
        "effect": "write",
        "scopes": {"group_id": "project", "org_id": "organization"},
    },
    "mongodb_atlas.authorize_cloud_provider_access_role": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.cancel_restore_job": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.create_alert_config": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_backup_export": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.create_backup_export_bucket": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_backup_private_endpoint": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_cloud_provider_access_role": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_cluster": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_collection_restore_job": {
        "effect": "destructive",
        "scopes": {
            "cluster_name": "cluster",
            "group_id": "project",
            "target_cluster_name": "cluster",
            "target_group_id": "project",
        },
    },
    "mongodb_atlas.create_cost_explorer_query": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_custom_db_role": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_database_user": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_encryption_private_endpoint": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_federated_database": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_federated_private_endpoint": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_federation_role_mapping": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_flex_cluster": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_flex_restore_job": {
        "effect": "destructive",
        "scopes": {
            "group_id": "project",
            "name": "cluster",
            "target_deployment_item_name": "cluster",
            "target_project_id": "project",
        },
    },
    "mongodb_atlas.create_identity_provider": {"effect": "write"},
    "mongodb_atlas.create_integration": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_invoice_report": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_live_migration": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_log_integration": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_managed_namespace": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.create_metric_integration": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_network_container": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_network_peer": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_online_archive": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.create_org_api_key": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_org_log_integration": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_org_mcp_config": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_org_mcp_config_secret": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_org_service_account": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_org_service_account_secret": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_org_user": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_organization": {"effect": "write"},
    "mongodb_atlas.create_overload_simulation": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.create_private_endpoint": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_private_endpoint_service": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_project": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_project_ai_model_api_key": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_project_api_key": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_project_mcp_config": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_project_mcp_config_secret": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_project_service_account": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_project_service_account_secret": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_resource_policy": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.create_rolling_index": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.create_sample_stream_workspace": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_search_deployment": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.create_search_index": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.create_stream_connection": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_stream_failover_connection": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_stream_private_link_connection": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_stream_processor": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_stream_workspace": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_stream_workspace_private_endpoint": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.create_team": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.cutover_live_migration": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.deauthorize_cloud_provider_access_role": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.defer_maintenance": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_alert_config": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_api_key_access_entry": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_backup_export_bucket": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_backup_private_endpoint": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_backup_schedule": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_cluster": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_custom_db_role": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_custom_zone_mappings": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_database_user": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_encryption_private_endpoint": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_federated_database": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_federated_database_limit": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_federated_private_endpoint": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_federation_role_mapping": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_federation_settings": {"effect": "destructive"},
    "mongodb_atlas.delete_flex_cluster": {
        "effect": "destructive",
        "scopes": {"group_id": "project", "name": "cluster"},
    },
    "mongodb_atlas.delete_identity_provider": {"effect": "destructive"},
    "mongodb_atlas.delete_integration": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_ldap_user_dn_mapping": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_log_integration": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_managed_namespace": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_metric_integration": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_migration_link_token": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_network_container": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_network_peer": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_online_archive": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_org_api_key": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_org_log_integration": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_org_mcp_config": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_org_mcp_config_secret": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_org_service_account": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_org_service_account_access_entry": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_org_service_account_secret": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_organization": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_overload_simulation": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_private_endpoint": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_private_endpoint_service": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_project": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_project_ai_model_api_key": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_project_limit": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_project_mcp_config": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_project_mcp_config_secret": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_project_service_account": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_project_service_account_access_entry": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_project_service_account_secret": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_resource_policy": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.delete_search_deployment": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_search_index": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_search_index_by_name": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_sharded_cluster_snapshot": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_snapshot": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.delete_stream_connection": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_stream_failover_connection": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_stream_private_link_connection": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_stream_processor": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_stream_vpc_peering_connection": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_stream_workspace": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_stream_workspace_private_endpoint": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.delete_team": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.disable_backup_compliance_policy": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.disable_customer_x509": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.disable_managed_slow_ms": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.download_cluster_log": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.download_flex_snapshot": {
        "effect": "write",
        "scopes": {"group_id": "project", "name": "cluster"},
    },
    "mongodb_atlas.enable_managed_slow_ms": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.end_outage_simulation": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_alert": {"effect": "read", "scopes": {"group_id": "project"}},
    "mongodb_atlas.get_alert_config": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_api_key_access_entry": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_associated_invoices": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_audit_config": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_authenticated_user": {"effect": "read", "unscoped": True},
    "mongodb_atlas.get_aws_custom_dns": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_backup_compliance_policy": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_backup_export": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_backup_export_bucket": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_backup_private_endpoint": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_backup_schedule": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_cloud_provider_access_role": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_cluster": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_cluster_access_history": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_cluster_adaptive_settings": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_cluster_advanced_config": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_cluster_collection_latency": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_cluster_ranked_namespaces": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_cluster_status": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_collection_restore_job": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_collection_restore_job_collection": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_cost_explorer_usage": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_custom_db_role": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_database_user": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_encryption_at_rest": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_encryption_private_endpoint": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_federated_database": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_federated_database_limit": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_federated_private_endpoint": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_federation_org_config": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_federation_role_mapping": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_flex_cluster": {
        "effect": "read",
        "scopes": {"group_id": "project", "name": "cluster"},
    },
    "mongodb_atlas.get_flex_restore_job": {
        "effect": "read",
        "scopes": {"group_id": "project", "name": "cluster"},
    },
    "mongodb_atlas.get_flex_snapshot": {
        "effect": "read",
        "scopes": {"group_id": "project", "name": "cluster"},
    },
    "mongodb_atlas.get_global_writes": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_identity_provider": {"effect": "read"},
    "mongodb_atlas.get_identity_provider_metadata": {"effect": "read"},
    "mongodb_atlas.get_integration": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_invoice": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_invoice_csv": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_invoice_report": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_ip_access_entry": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_ip_access_entry_status": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_ldap_verification": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_live_migration": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_live_migration_validation": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_log_integration": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_maintenance_window": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_managed_slow_ms": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_metric_integration": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_network_container": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_network_peer": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_online_archive": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_org_activity_feed": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_ai_model_api_key": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_ai_model_rate_limit": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_api_key": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_delegation_settings": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_event": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_federation_settings": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_invoices": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_log_integration": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_maintenance_settings": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_mcp_config": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_mcp_config_secret": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_service_account": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_org_user": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_organization": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_organization_settings": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_outage_simulation": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_overload_simulation": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_private_endpoint": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_private_endpoint_regional_mode": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_private_endpoint_service": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_process": {"effect": "read", "scopes": {"group_id": "project"}},
    "mongodb_atlas.get_process_access_history": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_process_collection_latency": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_process_database": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_process_database_measurements": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_process_disk": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_process_disk_measurements": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_process_measurements": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_process_ranked_namespaces": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project": {"effect": "read", "scopes": {"group_id": "project"}},
    "mongodb_atlas.get_project_activity_feed": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_ai_model_api_key": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_ai_model_rate_limit": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_by_name": {"effect": "read"},
    "mongodb_atlas.get_project_event": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_ip_addresses": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_limit": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_mcp_config": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_mcp_config_secret": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_service_account": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_settings": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_team": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_project_user": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_query_shape": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_query_shape_details": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_rate_limit": {
        "effect": "read",
        "scopes": {"group_id": "project", "org_id": "organization"},
    },
    "mongodb_atlas.get_resource_policy": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_restore_job": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_sample_dataset_load": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_schema_advice": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_search_deployment": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_search_index": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_search_index_by_name": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_search_index_metrics": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_search_metrics": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_sharded_cluster_snapshot": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_sku": {"effect": "read", "unscoped": True},
    "mongodb_atlas.get_snapshot": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_snapshot_collection": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_snapshot_database": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.get_stream_account_details": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_stream_connection": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_stream_failover_connection": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_stream_private_link_connection": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_stream_processor": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_stream_workspace": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_stream_workspace_private_endpoint": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.get_system_status": {"effect": "read", "unscoped": True},
    "mongodb_atlas.get_team": {"effect": "read", "scopes": {"org_id": "organization"}},
    "mongodb_atlas.get_team_by_name": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.get_user_security": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.grant_mongodb_employee_access": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_active_stream_vpc_peering_connections": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_alert_configs": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_alert_configs_for_alert": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_alert_matcher_field_names": {
        "effect": "read",
        "unscoped": True,
    },
    "mongodb_atlas.list_alerts": {"effect": "read", "scopes": {"group_id": "project"}},
    "mongodb_atlas.list_alerts_for_config": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_all_clusters": {"effect": "read"},
    "mongodb_atlas.list_all_network_containers": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_api_key_access_list": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_backup_export_buckets": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_backup_exports": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_backup_private_endpoints": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_backups": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_cloud_provider_access_roles": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_cloud_provider_regions": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_cluster_search_indexes": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_cluster_suggested_indexes": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_clusters": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_collection_metric_names": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_collection_restore_job_collections": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_collection_restore_jobs": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_control_plane_ip_addresses": {
        "effect": "read",
        "unscoped": True,
    },
    "mongodb_atlas.list_custom_db_roles": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_database_user_certs": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_database_users": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_drop_index_suggestions": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_encryption_private_endpoints": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_event_types": {"effect": "read", "unscoped": True},
    "mongodb_atlas.list_federated_database_limits": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_federated_databases": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_federated_private_endpoints": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_federation_org_configs": {"effect": "read"},
    "mongodb_atlas.list_federation_role_mappings": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_flex_clusters": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_flex_restore_jobs": {
        "effect": "read",
        "scopes": {"group_id": "project", "name": "cluster"},
    },
    "mongodb_atlas.list_flex_snapshots": {
        "effect": "read",
        "scopes": {"group_id": "project", "name": "cluster"},
    },
    "mongodb_atlas.list_identity_providers": {"effect": "read"},
    "mongodb_atlas.list_integrations": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_invoice_reports": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_ip_access_list": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_log_integrations": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_metric_integrations": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_migration_available_projects": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_mongodb_versions": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_network_containers": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_network_peers": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_non_compliant_resources": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_online_archives": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_org_ai_model_api_keys": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_ai_model_rate_limits": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_api_keys": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_events": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_log_integrations": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_mcp_config_secrets": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_mcp_configs": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_service_account_access_list": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_service_account_projects": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_service_accounts": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_org_users": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_organization_projects": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_organizations": {"effect": "read"},
    "mongodb_atlas.list_overload_simulations": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_pending_invoices": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_pinned_namespaces": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_private_endpoint_services": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_process_databases": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_process_disks": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_process_suggested_indexes": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_processes": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_ai_model_api_keys": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_ai_model_rate_limits": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_api_keys": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_events": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_limits": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_mcp_config_secrets": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_mcp_configs": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_service_account_access_list": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_service_accounts": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_teams": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_project_users": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_projects": {"effect": "read"},
    "mongodb_atlas.list_query_shape_summaries": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_query_shapes": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_rate_limits": {
        "effect": "read",
        "scopes": {"group_id": "project", "org_id": "organization"},
    },
    "mongodb_atlas.list_resource_policies": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_restore_jobs": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_search_indexes": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_search_metric_types": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_search_namespace_index_metrics": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_sharded_cluster_snapshots": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_skus": {"effect": "read", "unscoped": True},
    "mongodb_atlas.list_slow_queries": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_slow_query_namespaces": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_snapshot_collections": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_snapshot_databases": {
        "effect": "read",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.list_stream_connections": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_stream_failover_connections": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_stream_private_link_connections": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_stream_processors": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_stream_vpc_peering_connections": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_stream_workspace_private_endpoints": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_stream_workspaces": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.list_team_users": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.list_teams": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.load_sample_dataset": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.migrate_project": {
        "effect": "destructive",
        "scopes": {"destination_org_id": "organization", "group_id": "project"},
    },
    "mongodb_atlas.pause_cluster": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.pin_feature_compatibility_version": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.pin_namespaces": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.reject_stream_vpc_peering_connection": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.remove_federation_org_config": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.remove_ip_access_entry": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.remove_org_user": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.remove_org_user_role": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.remove_project_api_key": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.remove_project_team": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.remove_project_user": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.remove_project_user_role": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.remove_team_user": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.rename_team": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.reset_maintenance_window": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.reset_org_maintenance_settings": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.reset_project_ai_model_rate_limit": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.reset_project_ai_model_rate_limits": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.restart_cluster_primaries": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.restore_snapshot": {
        "effect": "destructive",
        "scopes": {
            "cluster_name": "cluster",
            "group_id": "project",
            "target_cluster_name": "cluster",
            "target_group_id": "project",
        },
    },
    "mongodb_atlas.resume_cluster": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.revoke_identity_provider_jwks": {"effect": "write"},
    "mongodb_atlas.revoke_mongodb_employee_access": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.search_invoice_line_items": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.set_aws_custom_dns": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.set_federated_database_limit": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.set_private_endpoint_regional_mode": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.set_project_limit": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.set_query_shape_status": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.start_outage_simulation": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.start_stream_processor": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.start_stream_processor_with_options": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.stop_stream_processor": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.take_snapshot": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.toggle_alert_config": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.toggle_maintenance_auto_defer": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.unpin_feature_compatibility_version": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.unpin_namespaces": {
        "effect": "destructive",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_alert_config": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_audit_config": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_backup_compliance_policy": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_backup_export_bucket": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_backup_schedule": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_cluster": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_cluster_adaptive_settings": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_cluster_advanced_config": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_custom_db_role": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_database_user": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_encryption_at_rest": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_federated_database": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_federation_org_config": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_federation_role_mapping": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_flex_cluster": {
        "effect": "write",
        "scopes": {"group_id": "project", "name": "cluster"},
    },
    "mongodb_atlas.update_identity_provider": {"effect": "write"},
    "mongodb_atlas.update_integration": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_log_integration": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_maintenance_window": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_metric_integration": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_network_container": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_network_peer": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_online_archive": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_org_api_key": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_org_delegation_settings": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_org_log_integration": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_org_maintenance_settings": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_org_mcp_config": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_org_service_account": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_org_user": {
        "effect": "destructive",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_organization": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_organization_settings": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_private_endpoint_service": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_project": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_project_ai_model_api_key": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_project_ai_model_rate_limit": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_project_api_key_roles": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_project_mcp_config": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_project_service_account": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_project_settings": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_project_team_roles": {
        "effect": "destructive",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_resource_policy": {
        "effect": "write",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.update_search_deployment": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_search_index": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_search_index_by_name": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_snapshot_retention": {
        "effect": "write",
        "scopes": {"cluster_name": "cluster", "group_id": "project"},
    },
    "mongodb_atlas.update_stream_connection": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_stream_failover_connection": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_stream_private_link_connection": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_stream_processor": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_stream_workspace": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.update_user_security": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.upgrade_flex_cluster": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.upgrade_shared_cluster": {
        "effect": "write",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.validate_live_migration": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
    "mongodb_atlas.validate_resource_policy": {
        "effect": "read",
        "scopes": {"org_id": "organization"},
    },
    "mongodb_atlas.verify_ldap_configuration": {
        "effect": "read",
        "scopes": {"group_id": "project"},
    },
}
