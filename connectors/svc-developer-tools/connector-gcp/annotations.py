"""Effect and scope annotations for the GCP capabilities."""

SCOPE_ROLES = [
    {
        "name": "project",
        "label": "Google Cloud project",
        "description": "Project ID whose resources the call reads or changes, e.g. my-app-prod",
        "case_insensitive": False,
    },
    {
        "name": "bucket",
        "label": "Cloud Storage bucket",
        "description": "Bucket name whose objects, settings or access the call reads or changes",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "gcp.artifactregistry.create_repository": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.create_tag": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.delete_package": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.delete_repository": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.delete_tag": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.delete_version": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.get_file": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.get_package": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.get_repository": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.get_repository_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.get_version": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.list_docker_images": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.list_files": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.list_packages": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.list_repositories": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.list_tags": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.list_versions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.set_repository_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.update_repository": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.artifactregistry.update_tag": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.cancel_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.bigquery.copy_table": {
        "effect": "destructive",
        "scopes": {
            "destination_project_id": "project",
            "project_id": "project",
            "source_project_id": "project",
        },
    },
    "gcp.bigquery.create_dataset": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.create_routine": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.create_row_access_policy": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.create_table": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.create_transfer_config": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.delete_dataset": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.delete_job": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.delete_model": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.delete_routine": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.delete_row_access_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.delete_table": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.delete_transfer_config": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.export_table": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.get_dataset": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.bigquery.get_job": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.bigquery.get_model": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.bigquery.get_query_results": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.get_routine": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.bigquery.get_row_access_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.get_table": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.bigquery.get_table_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.get_transfer_config": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.insert_rows": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.list_datasets": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.list_jobs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.bigquery.list_models": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.bigquery.list_routines": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.list_row_access_policies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.list_table_data": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.list_tables": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.bigquery.list_transfer_configs": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.list_transfer_data_sources": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.list_transfer_runs": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.load_table": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.query": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.set_table_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.start_transfer_runs": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.update_dataset": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.update_model": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.update_routine": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.update_row_access_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.update_table": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.bigquery.update_transfer_config": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.billing.get_account": {"effect": "read"},
    "gcp.billing.get_project_billing_info": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.billing.list_accounts": {"effect": "read"},
    "gcp.billing.list_services": {"effect": "read", "unscoped": True},
    "gcp.billing.list_skus": {"effect": "read", "unscoped": True},
    "gcp.billing.update_project_billing_info": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.approve_build": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.cancel_build": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.create_build": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.create_trigger": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.create_worker_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.delete_connection": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.delete_trigger": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.delete_worker_pool": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.get_build": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.cloudbuild.get_connection": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.get_trigger": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.get_worker_pool": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.list_builds": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.list_connections": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.list_repositories": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.list_triggers": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.list_worker_pools": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.retry_build": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.run_trigger": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.update_trigger": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.cloudbuild.update_worker_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.aggregated_list_instances": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.attach_disk": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.compute.create_disk": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.compute.create_firewall": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.create_image": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.create_instance": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.create_instance_template": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.create_network": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.create_snapshot": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.create_subnetwork": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_disk": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_firewall": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_image": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_instance": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_instance_template": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_network": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_route": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_snapshot": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.delete_subnetwork": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.deprecate_image": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.detach_disk": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.compute.expand_subnetwork": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_address": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.get_backend_service": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_disk": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.get_firewall": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.get_image": {
        "effect": "read",
        "scopes": {"image_project": "project", "project_id": "project"},
    },
    "gcp.compute.get_instance": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.get_instance_group_manager": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_instance_template": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_network": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.get_operation": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_router_status": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_security_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_serial_port_output": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_snapshot": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.get_subnetwork": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.get_url_map": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.list_addresses": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_backend_services": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_disk_types": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_disks": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.list_firewalls": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_forwarding_rules": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_health_checks": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_images": {
        "effect": "read",
        "scopes": {"image_project": "project", "project_id": "project"},
    },
    "gcp.compute.list_instance_group_instances": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_instance_group_managers": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_instance_groups": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_instance_templates": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_instances": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_interconnects": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_machine_types": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_managed_instances": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_networks": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_regions": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.list_resource_policies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_routers": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.list_routes": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.list_security_policies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_snapshots": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_ssl_certificates": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_subnetworks": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_target_http_proxies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_target_https_proxies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_target_pools": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_url_maps": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_vpn_gateways": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_vpn_tunnels": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.list_zones": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.compute.release_address": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.reserve_address": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.reset_instance": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.resize_disk": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.compute.resize_instance_group_manager": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.resume_instance": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.set_instance_group_template": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.set_instance_labels": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.set_instance_metadata": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.set_instance_tags": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.set_machine_type": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.start_instance": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.stop_instance": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.suspend_instance": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.update_firewall": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.compute.update_subnetwork": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.cancel_operation": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.create_cluster": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.create_node_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.delete_cluster": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.delete_node_pool": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.get_cluster": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.get_node_pool": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.get_operation": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.get_server_config": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.list_clusters": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.list_node_pools": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.list_operations": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.set_maintenance_policy": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.set_node_pool_autoscaling": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.set_node_pool_size": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.set_resource_labels": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.update_cluster": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.container.update_node_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.create_managed_zone": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.create_policy": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.dns.create_record_set": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.create_response_policy": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.create_response_policy_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.delete_managed_zone": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.delete_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.delete_record_set": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.delete_response_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.delete_response_policy_rule": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.get_managed_zone": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.dns.get_policy": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.dns.get_response_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.list_changes": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.dns.list_managed_zones": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.list_policies": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.dns.list_record_sets": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.dns.list_response_policies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.list_response_policy_rules": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.update_managed_zone": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.dns.update_record_set": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.folders.create": {"effect": "write"},
    "gcp.folders.delete": {"effect": "destructive"},
    "gcp.folders.get": {"effect": "read"},
    "gcp.folders.get_iam_policy": {"effect": "read"},
    "gcp.folders.list": {"effect": "read"},
    "gcp.folders.move": {"effect": "destructive"},
    "gcp.folders.set_iam_policy": {"effect": "destructive"},
    "gcp.folders.undelete": {"effect": "write"},
    "gcp.folders.update": {"effect": "write"},
    "gcp.functions.call": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.functions.create": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.functions.delete": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.functions.get": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.functions.get_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.functions.list": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.functions.list_runtimes": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.functions.set_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.functions.update": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.iam.create_deny_policy": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.create_role": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.iam.create_service_account": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.create_workload_identity_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.create_workload_identity_provider": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.delete_deny_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.delete_role": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.delete_service_account": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.delete_service_account_key": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.delete_workload_identity_pool": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.delete_workload_identity_provider": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.disable_service_account": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.disable_service_account_key": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.enable_service_account": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.enable_service_account_key": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.get_deny_policy": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.iam.get_role": {"effect": "read"},
    "gcp.iam.get_service_account": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.get_service_account_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.get_workload_identity_pool": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.get_workload_identity_provider": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.list_deny_policies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.list_roles": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.iam.list_service_account_keys": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.list_service_accounts": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.list_workload_identity_pools": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.list_workload_identity_providers": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.query_grantable_roles": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.set_service_account_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.undelete_role": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.iam.undelete_service_account": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.undelete_workload_identity_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.update_role": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.iam.update_service_account": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.iam.update_workload_identity_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.create_crypto_key": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.create_crypto_key_version": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.create_key_ring": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.kms.destroy_crypto_key_version": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.disable_crypto_key_version": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.enable_crypto_key_version": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.encrypt": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.kms.get_crypto_key": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.kms.get_crypto_key_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.get_key_ring": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.kms.get_public_key": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.kms.list_crypto_key_versions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.list_crypto_keys": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.kms.list_key_rings": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.kms.restore_crypto_key_version": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.set_crypto_key_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.set_primary_version": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.kms.update_crypto_key": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.create_exclusion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.create_link": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.logging.create_log_bucket": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.create_log_view": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.create_metric": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.create_sink": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.logging.delete_exclusion": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.delete_link": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.delete_log": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.delete_log_bucket": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.delete_log_view": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.delete_metric": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.delete_sink": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.get_cmek_settings": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.get_exclusion": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.get_link": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.get_log_bucket": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.get_log_view": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.get_metric": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.get_settings": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.get_sink": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.list_exclusions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.list_links": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.list_log_buckets": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.list_log_entries": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.list_log_views": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.list_logs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.list_metrics": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.list_sinks": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.logging.update_exclusion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.update_log_bucket": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.update_log_view": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.update_metric": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.update_settings": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.logging.update_sink": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.logging.write_entry": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.monitoring.create_alert_policy": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.create_dashboard": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.create_metric_descriptor": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.create_notification_channel": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.create_service": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.create_slo": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.create_snooze": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.create_uptime_check": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.delete_alert_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.delete_dashboard": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.delete_metric_descriptor": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.delete_notification_channel": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.delete_service": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.delete_slo": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.delete_uptime_check": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.get_alert_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.get_dashboard": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.get_group": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.monitoring.get_metric_descriptor": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.get_notification_channel": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.get_service": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.get_slo": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.monitoring.get_uptime_check": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_alert_policies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_dashboards": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_groups": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_metric_descriptors": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_notification_channels": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_services": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_slos": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.monitoring.list_snoozes": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_time_series": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.list_uptime_checks": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.update_alert_policy": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.update_dashboard": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.update_notification_channel": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.update_snooze": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.monitoring.update_uptime_check": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.organizations.get": {"effect": "read"},
    "gcp.organizations.get_iam_policy": {"effect": "read"},
    "gcp.organizations.search": {"effect": "read"},
    "gcp.organizations.set_iam_policy": {"effect": "destructive"},
    "gcp.projects.add_iam_binding": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.projects.create": {"effect": "write", "scopes": {"new_project_id": "project"}},
    "gcp.projects.create_lien": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.projects.delete": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.projects.delete_lien": {"effect": "destructive"},
    "gcp.projects.get": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.projects.get_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.projects.list": {"effect": "read"},
    "gcp.projects.list_liens": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.projects.move": {"effect": "destructive", "scopes": {"project_id": "project"}},
    "gcp.projects.remove_iam_binding": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.projects.search": {"effect": "read"},
    "gcp.projects.set_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.projects.test_iam_permissions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.projects.undelete": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.projects.update": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.pubsub.acknowledge": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.commit_schema": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.create_schema": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.create_snapshot": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.create_subscription": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.create_topic": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.pubsub.delete_schema": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.delete_schema_revision": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.delete_snapshot": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.delete_subscription": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.delete_topic": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.detach_subscription": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.get_schema": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.pubsub.get_snapshot": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.pubsub.get_subscription": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.get_subscription_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.get_topic": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.pubsub.get_topic_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.list_schema_revisions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.list_schemas": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.pubsub.list_snapshots": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.list_subscriptions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.list_topic_subscriptions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.list_topics": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.pubsub.modify_ack_deadline": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.publish": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.pubsub.pull": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.pubsub.rollback_schema": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.seek": {"effect": "destructive", "scopes": {"project_id": "project"}},
    "gcp.pubsub.set_subscription_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.set_topic_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.update_subscription": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.pubsub.update_topic": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.pubsub.validate_message": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.cancel_execution": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.create_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.run.create_service": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.run.create_worker_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.delete_job": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.delete_revision": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.delete_service": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.delete_worker_pool": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.get_execution": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.get_job": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.get_job_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.get_revision": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.get_service": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.get_service_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.get_worker_pool": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.list_executions": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.list_jobs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.list_revisions": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.list_services": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.run.list_worker_pools": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.run_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.run.set_job_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.set_service_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.run.update_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.run.update_service": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.run.update_worker_pool": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.scheduler.create_job": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.scheduler.delete_job": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.scheduler.get_job": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.scheduler.list_jobs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.scheduler.pause_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.scheduler.resume_job": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.scheduler.run_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.scheduler.update_job": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.secrets.add_version": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.secrets.create": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.secrets.delete": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.secrets.destroy_version": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.secrets.disable_version": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.secrets.enable_version": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.secrets.get": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.secrets.get_iam_policy": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.secrets.get_version": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.secrets.list": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.secrets.list_versions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.secrets.set_iam_policy": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.secrets.update": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.serviceusage.batch_enable_services": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.serviceusage.batch_get_services": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.serviceusage.disable_service": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.serviceusage.enable_service": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.serviceusage.get_operation": {"effect": "read"},
    "gcp.serviceusage.get_service": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.serviceusage.list_services": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.clone_instance": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.sql.create_backup": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.sql.create_database": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.sql.create_instance": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.sql.create_user": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.sql.delete_backup": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.delete_database": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.delete_instance": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.delete_ssl_cert": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.delete_user": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.export_instance": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.sql.failover_instance": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.get_instance": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.get_operation": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.import_instance": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.list_backup_runs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.list_databases": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.list_instances": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.list_operations": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.list_ssl_certs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.list_tiers": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.list_users": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.sql.promote_replica": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.restart_instance": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.restore_backup": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.sql.update_instance": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.sql.update_user": {"effect": "destructive", "scopes": {"project_id": "project"}},
    "gcp.storage.compose_object": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.copy_object": {
        "effect": "destructive",
        "scopes": {"destination_bucket": "bucket", "source_bucket": "bucket"},
    },
    "gcp.storage.create_bucket": {
        "effect": "write",
        "scopes": {"name": "bucket", "project_id": "project"},
    },
    "gcp.storage.create_notification": {
        "effect": "write",
        "scopes": {"bucket": "bucket", "project_id": "project"},
    },
    "gcp.storage.delete_bucket": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.delete_hmac_key": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.storage.delete_notification": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.delete_object": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.get_bucket": {"effect": "read", "scopes": {"bucket": "bucket"}},
    "gcp.storage.get_bucket_iam_policy": {
        "effect": "read",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.get_hmac_key": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.storage.get_notification": {"effect": "read", "scopes": {"bucket": "bucket"}},
    "gcp.storage.get_object": {"effect": "read", "scopes": {"bucket": "bucket"}},
    "gcp.storage.get_object_metadata": {
        "effect": "read",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.grant_bucket_acl": {"effect": "write", "scopes": {"bucket": "bucket"}},
    "gcp.storage.grant_default_object_acl": {
        "effect": "write",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.grant_object_acl": {"effect": "write", "scopes": {"bucket": "bucket"}},
    "gcp.storage.list_bucket_acl": {"effect": "read", "scopes": {"bucket": "bucket"}},
    "gcp.storage.list_buckets": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.storage.list_default_object_acl": {
        "effect": "read",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.list_hmac_keys": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.storage.list_notifications": {
        "effect": "read",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.list_object_acl": {"effect": "read", "scopes": {"bucket": "bucket"}},
    "gcp.storage.list_objects": {"effect": "read", "scopes": {"bucket": "bucket"}},
    "gcp.storage.lock_retention_policy": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.put_object": {"effect": "destructive", "scopes": {"bucket": "bucket"}},
    "gcp.storage.revoke_bucket_acl": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.revoke_default_object_acl": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.revoke_object_acl": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.set_bucket_iam_policy": {
        "effect": "destructive",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.test_bucket_iam_permissions": {
        "effect": "read",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.storage.update_bucket": {"effect": "write", "scopes": {"bucket": "bucket"}},
    "gcp.storage.update_hmac_key": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.storage.update_object_metadata": {
        "effect": "write",
        "scopes": {"bucket": "bucket"},
    },
    "gcp.tags.create_binding": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.tags.create_key": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.tags.create_value": {"effect": "write"},
    "gcp.tags.delete_binding": {"effect": "destructive"},
    "gcp.tags.delete_key": {"effect": "destructive"},
    "gcp.tags.delete_value": {"effect": "destructive"},
    "gcp.tags.get_key": {"effect": "read"},
    "gcp.tags.list_bindings": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.tags.list_effective": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.tags.list_keys": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.tags.list_values": {"effect": "read"},
    "gcp.tags.update_key": {"effect": "write"},
    "gcp.tags.update_value": {"effect": "write"},
    "gcp.tasks.create_queue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.tasks.create_task": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.tasks.delete_queue": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.tasks.delete_task": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.tasks.get_queue": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.tasks.get_task": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.tasks.list_queues": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.tasks.list_tasks": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.tasks.pause_queue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.tasks.purge_queue": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.tasks.resume_queue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.tasks.run_task": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.tasks.update_queue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.tokeninfo": {"effect": "read", "unscoped": True},
    "gcp.workflows.cancel_execution": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gcp.workflows.create": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.workflows.delete": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gcp.workflows.get": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.workflows.get_execution": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.workflows.list": {"effect": "read", "scopes": {"project_id": "project"}},
    "gcp.workflows.list_executions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gcp.workflows.run": {"effect": "write", "scopes": {"project_id": "project"}},
    "gcp.workflows.update": {"effect": "write", "scopes": {"project_id": "project"}},
}
