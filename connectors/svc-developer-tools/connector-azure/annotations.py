"""Effect and scope annotations for the Azure capabilities."""

SCOPE_ROLES = [
    {
        "name": "subscription",
        "label": "Azure subscription",
        "description": "Subscription ID (a GUID) whose resources the call acts on",
        "case_insensitive": True,
    },
    {
        "name": "resource_group",
        "label": "Resource group",
        "description": "Resource group name within the subscription",
        "case_insensitive": True,
    },
    {
        "name": "key_vault",
        "label": "Key Vault",
        "description": "Key Vault URI, such as https://myvault.vault.azure.net, whose secrets, keys or certificates the call acts on",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "azure.advisor.delete_suppression": {"effect": "destructive"},
    "azure.advisor.list_recommendations": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.advisor.list_suppressions": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.advisor.suppress_recommendation": {"effect": "write"},
    "azure.aks.create_agent_pool": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.delete_agent_pool": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.get_cluster": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.get_upgrade_profile": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.list_agent_pools": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.list_clusters": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.list_maintenance_configurations": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.scale_agent_pool": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.start_cluster": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.stop_cluster": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.upgrade_agent_pool": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.aks.upgrade_cluster": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.delete_api": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.get_api": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.get_service": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.list_apis": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.list_backends": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.list_operations": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.list_products": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.list_services": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.api_management.list_subscriptions": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.app_insights.get_component": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.app_insights.list_components": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.app_service.list_certificates": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.app_service_plans.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.app_service_plans.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.app_service_plans.scale": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.application_gateways.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.application_gateways.start": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.application_gateways.stop": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.automation.get_job": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.automation.list_accounts": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.automation.list_job_streams": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.automation.list_jobs": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.automation.list_runbooks": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.automation.start_runbook": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.automation.stop_job": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.availability_sets.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.backup.get_vault": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.backup.list_jobs": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.backup.list_policies": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.backup.list_protected_items": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.backup.list_recovery_points": {"effect": "read"},
    "azure.backup.list_vaults": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.backup.trigger_backup": {"effect": "write"},
    "azure.bastion_hosts.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.batch.list_accounts": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.batch.list_pools": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.capacity_reservation_groups.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cdn.list_afd_endpoints": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cdn.list_custom_domains": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cdn.list_endpoints": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cdn.list_profiles": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cdn.purge_afd_endpoint": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cdn.purge_endpoint": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.compute.list_skus": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.compute.list_usage": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.compute.list_vm_sizes": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.container_apps.activate_revision": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.deactivate_revision": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.list_environments": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.list_job_executions": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.list_jobs": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.list_revisions": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.restart_revision": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.start": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.start_job": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.stop": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_apps.update": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_instances.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_instances.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_instances.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_instances.get_logs": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_instances.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_instances.restart": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_instances.start": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_instances.stop": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_registry.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_registry.get_usage": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_registry.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_registry.list_replications": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_registry.list_runs": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_registry.list_tasks": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_registry.list_webhooks": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.container_registry.run_task": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cosmos_db.get_account": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cosmos_db.get_throughput": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cosmos_db.list_accounts": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cosmos_db.list_sql_containers": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cosmos_db.list_sql_databases": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cosmos_db.update_throughput": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.cost.create_budget": {"effect": "write"},
    "azure.cost.create_export": {"effect": "write"},
    "azure.cost.delete_budget": {"effect": "destructive"},
    "azure.cost.delete_export": {"effect": "destructive"},
    "azure.cost.forecast": {"effect": "read"},
    "azure.cost.get_budget": {"effect": "read"},
    "azure.cost.list_budgets": {"effect": "read"},
    "azure.cost.list_exports": {"effect": "read"},
    "azure.cost.list_reservation_orders": {"effect": "read"},
    "azure.cost.list_savings_plan_orders": {"effect": "read"},
    "azure.cost.list_usage_details": {"effect": "read"},
    "azure.cost.query": {"effect": "read"},
    "azure.cost.run_export": {"effect": "write"},
    "azure.data_factory.cancel_pipeline_run": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.data_factory.create_pipeline_run": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.data_factory.get_pipeline_run": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.data_factory.list_factories": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.data_factory.list_pipelines": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.data_factory.list_triggers": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.data_factory.query_pipeline_runs": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.data_factory.start_trigger": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.data_factory.stop_trigger": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.databricks.list_workspaces": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.ddos_protection_plans.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.dedicated_host_groups.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.deployments.cancel": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.deployments.create": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.deployments.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.deployments.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.deployments.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.deployments.list_operations": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.deployments.validate": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.disk_encryption_sets.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.disks.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.disks.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.disks.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.disks.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.disks.update": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.dns.create_zone": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.dns.delete_record_set": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.dns.delete_zone": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.dns.get_zone": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.dns.list_record_sets": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.dns.list_zones": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.dns.upsert_record_set": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_grid.delete_event_subscription": {"effect": "destructive"},
    "azure.event_grid.list_domains": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_grid.list_event_subscriptions": {"effect": "read"},
    "azure.event_grid.list_system_topics": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_grid.list_topics": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_hubs.create_consumer_group": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_hubs.create_hub": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_hubs.delete_consumer_group": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_hubs.delete_hub": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_hubs.get_namespace": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_hubs.list_consumer_groups": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_hubs.list_hubs": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.event_hubs.list_namespaces": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.express_route_circuits.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.firewall_policies.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.firewalls.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.function_apps.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.function_apps.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.function_apps.list_functions": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.function_apps.restart": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.function_apps.start": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.function_apps.stop": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.function_apps.sync_triggers": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.galleries.create_image_version": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.galleries.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.galleries.list_image_versions": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.galleries.list_images": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.get_tenant": {"effect": "read", "unscoped": True},
    "azure.images.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.key_vault.create_certificate": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.create_key": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.create_vault": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.key_vault.decrypt": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.delete_certificate": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.delete_key": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.delete_secret": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.delete_vault": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.key_vault.encrypt": {"effect": "read", "scopes": {"vault_uri": "key_vault"}},
    "azure.key_vault.get_certificate": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.get_certificate_operation": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.get_certificate_policy": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.get_key": {"effect": "read", "scopes": {"vault_uri": "key_vault"}},
    "azure.key_vault.get_secret": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.get_vault": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.key_vault.list_certificate_versions": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_certificates": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_deleted_certificates": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_deleted_keys": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_deleted_secrets": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_deleted_vaults": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.key_vault.list_key_versions": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_keys": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_secret_versions": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_secrets": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.list_vaults": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.key_vault.purge_deleted_certificate": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.purge_deleted_key": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.purge_deleted_secret": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.purge_deleted_vault": {
        "effect": "destructive",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.key_vault.recover_deleted_certificate": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.recover_deleted_key": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.recover_deleted_secret": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.rotate_key": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.set_secret": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.sign": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.unwrap_key": {
        "effect": "destructive",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.update_access_policy": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.key_vault.update_key": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.update_secret": {
        "effect": "write",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.key_vault.update_vault": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.key_vault.verify": {"effect": "read", "scopes": {"vault_uri": "key_vault"}},
    "azure.key_vault.wrap_key": {
        "effect": "read",
        "scopes": {"vault_uri": "key_vault"},
    },
    "azure.load_balancers.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.load_balancers.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.locks.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.locks.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.locks.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.log_analytics.create_workspace": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.log_analytics.delete_workspace": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.log_analytics.get_workspace": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.log_analytics.list_workspaces": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.cancel_run": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.disable_workflow": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.enable_workflow": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.get_run": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.get_workflow": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.list_runs": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.list_triggers": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.list_workflows": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.logic_apps.run_trigger": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.machine_learning.list_computes": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.machine_learning.list_workspaces": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.managed_identities.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.managed_identities.create_federated_credential": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.managed_identities.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.managed_identities.delete_federated_credential": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.managed_identities.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.managed_identities.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.managed_identities.list_federated_credentials": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.management_groups.get": {"effect": "read"},
    "azure.management_groups.list": {"effect": "read"},
    "azure.management_groups.list_subscriptions": {"effect": "read"},
    "azure.monitor.change_alert_state": {
        "effect": "write",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.monitor.create_action_group": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.create_activity_log_alert_rule": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.create_diagnostic_setting": {"effect": "write"},
    "azure.monitor.create_log_alert_rule": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.create_metric_alert_rule": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.delete_action_group": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.delete_activity_log_alert_rule": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.delete_diagnostic_setting": {"effect": "destructive"},
    "azure.monitor.delete_log_alert_rule": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.delete_metric_alert_rule": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.get_alert": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.monitor.list_action_groups": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.list_activity_log": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.monitor.list_activity_log_alert_rules": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.list_alerts": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.monitor.list_autoscale_settings": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.list_data_collection_rules": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.list_diagnostic_categories": {"effect": "read"},
    "azure.monitor.list_diagnostic_settings": {"effect": "read"},
    "azure.monitor.list_log_alert_rules": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.list_metric_alert_rules": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.list_metric_definitions": {"effect": "read"},
    "azure.monitor.list_metrics": {"effect": "read"},
    "azure.monitor.set_activity_log_alert_rule_enabled": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.set_log_alert_rule_enabled": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.monitor.set_metric_alert_rule_enabled": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.create_firewall_rule": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.create_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.delete_firewall_rule": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.list_databases": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.list_firewall_rules": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.list_servers": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.restart_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.start_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.stop_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.mysql.update_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.nat_gateways.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_interfaces.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_interfaces.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_interfaces.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_interfaces.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_security_groups.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_security_groups.create_rule": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_security_groups.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_security_groups.delete_rule": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_security_groups.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_security_groups.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.network_watchers.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.policy.create_assignment": {"effect": "write"},
    "azure.policy.delete_assignment": {"effect": "destructive"},
    "azure.policy.get_assignment": {"effect": "read"},
    "azure.policy.get_definition": {"effect": "read"},
    "azure.policy.list_assignments": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.policy.list_definitions": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.policy.list_exemptions": {"effect": "read"},
    "azure.policy.list_set_definitions": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.policy.list_states": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.policy.summarize_states": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.policy.trigger_evaluation": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.create_firewall_rule": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.create_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.delete_firewall_rule": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.list_databases": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.list_firewall_rules": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.list_servers": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.restart_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.start_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.stop_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.postgresql.update_server": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.create_virtual_network_link": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.create_zone": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.delete_record_set": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.delete_virtual_network_link": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.delete_zone": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.list_record_sets": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.list_virtual_network_links": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.list_zones": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_dns.upsert_record_set": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_endpoints.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.private_link_services.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.providers.get": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.providers.list": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.providers.register": {
        "effect": "write",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.providers.unregister": {
        "effect": "destructive",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.proximity_placement_groups.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.public_ips.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.public_ips.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.public_ips.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.rbac.activate_eligible_role": {"effect": "write"},
    "azure.rbac.create_role_assignment": {"effect": "write"},
    "azure.rbac.create_role_definition": {"effect": "write"},
    "azure.rbac.delete_role_assignment": {"effect": "destructive"},
    "azure.rbac.delete_role_definition": {"effect": "destructive"},
    "azure.rbac.get_role_definition": {"effect": "read"},
    "azure.rbac.list_active_role_schedules": {"effect": "read"},
    "azure.rbac.list_deny_assignments": {"effect": "read"},
    "azure.rbac.list_eligible_roles": {"effect": "read"},
    "azure.rbac.list_role_assignments": {"effect": "read"},
    "azure.rbac.list_role_definitions": {"effect": "read"},
    "azure.redis.create_firewall_rule": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.redis.delete_firewall_rule": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.redis.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.redis.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.redis.list_firewall_rules": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.redis.reboot": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.redis.update": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.resource_graph.list_resources": {"effect": "read"},
    "azure.resource_groups.create": {
        "effect": "write",
        "scopes": {"subscription_id": "subscription", "name": "resource_group"},
    },
    "azure.resource_groups.delete": {
        "effect": "destructive",
        "scopes": {"subscription_id": "subscription", "name": "resource_group"},
    },
    "azure.resource_groups.export_template": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription", "name": "resource_group"},
    },
    "azure.resource_groups.get": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription", "name": "resource_group"},
    },
    "azure.resource_groups.list": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.resource_groups.update_tags": {
        "effect": "destructive",
        "scopes": {"subscription_id": "subscription", "name": "resource_group"},
    },
    "azure.resource_health.get_status": {"effect": "read"},
    "azure.resource_health.list_statuses": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.resources.get": {"effect": "read"},
    "azure.resources.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.resources.move": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.resources.validate_move": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.route_tables.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.route_tables.create_route": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.route_tables.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.route_tables.delete_route": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.route_tables.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.security.list_alerts": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.security.list_assessments": {"effect": "read"},
    "azure.security.list_pricings": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.security.list_secure_scores": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.security.update_alert_state": {"effect": "write"},
    "azure.security.update_pricing": {
        "effect": "write",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.service_bus.create_queue": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.create_subscription": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.create_topic": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.delete_queue": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.delete_subscription": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.delete_topic": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.get_namespace": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.get_queue": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.list_namespaces": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.list_queues": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.list_subscriptions": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_bus.list_topics": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.service_health.list_events": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.snapshots.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.snapshots.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.snapshots.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.create_database": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.create_firewall_rule": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.delete_database": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.delete_firewall_rule": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.failover_group": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.get_auditing_settings": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.get_database": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.get_transparent_data_encryption": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.list_databases": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.list_elastic_pools": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.list_failover_groups": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.list_firewall_rules": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.list_managed_instances": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.list_servers": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.sql.update_database": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.ssh_public_keys.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.static_web_apps.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.static_web_apps.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.static_web_apps.list_builds": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.static_web_apps.list_custom_domains": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.create_container": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.create_file_share": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.create_queue": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.create_table": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.delete_container": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.delete_file_share": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.delete_lifecycle_policy": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.delete_queue": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.delete_table": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.get_blob_service_properties": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.get_lifecycle_policy": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.list_containers": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.list_file_shares": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.list_queues": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.list_tables": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage.update_blob_service_properties": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage_accounts.check_name": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.storage_accounts.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage_accounts.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage_accounts.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage_accounts.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage_accounts.list_keys": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage_accounts.regenerate_key": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.storage_accounts.update": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.subnets.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.subnets.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.subnets.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.subnets.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.subscriptions.get": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.subscriptions.list": {"effect": "read"},
    "azure.subscriptions.list_locations": {
        "effect": "read",
        "scopes": {"subscription_id": "subscription"},
    },
    "azure.synapse.list_sql_pools": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.synapse.list_workspaces": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.synapse.pause_sql_pool": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.synapse.resume_sql_pool": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.tags.get": {"effect": "read"},
    "azure.tags.update": {"effect": "destructive"},
    "azure.virtual_machines.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.create_run_command": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.deallocate": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.delete_run_command": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.generalize": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.get_instance_view": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.get_run_command": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.list_available_sizes": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.list_run_commands": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.power_off": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.reapply": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.redeploy": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.reimage": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.resize": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.restart": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.start": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_machines.update_tags": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_network_gateways.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_network_gateways.list_connections": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_network_gateways.reset": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_networks.create": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_networks.create_peering": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_networks.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_networks.delete_peering": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_networks.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_networks.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.virtual_networks.list_peerings": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.deallocate": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.delete_instances": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.list_instances": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.power_off": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.reimage": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.restart": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.scale": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.start": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.update": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.vm_scale_sets.upgrade_instances": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.waf_policies.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.add_hostname": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.create_slot": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.delete": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.delete_hostname": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.delete_slot": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.get": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.get_config": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.get_logs_config": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.list": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.list_app_settings": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.list_connection_strings": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.list_deployments": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.list_hostnames": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.list_slots": {
        "effect": "read",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.restart": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.restart_slot": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.start": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.start_slot": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.stop": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.stop_slot": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.swap_slot": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.update": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.update_app_settings": {
        "effect": "destructive",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
    "azure.web_apps.update_config": {
        "effect": "write",
        "scopes": {
            "subscription_id": "subscription",
            "resource_group": "resource_group",
        },
    },
}
