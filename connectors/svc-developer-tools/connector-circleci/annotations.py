"""Effect and scope annotations for the CircleCI capabilities."""

SCOPE_ROLES = [
    {
        "name": "organization",
        "label": "CircleCI organization",
        "description": (
            "Organization slug such as gh/acme whose resources the call acts "
            "on; context tools also take the org UUID, so allow both"
        ),
        "case_insensitive": True,
    },
    {
        "name": "project",
        "label": "CircleCI project",
        "description": "Project slug such as gh/acme/api whose pipelines and settings the call acts on",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "circleci.approve_job": {"effect": "write"},
    "circleci.cancel_job": {"effect": "write", "scopes": {"project_slug": "project"}},
    "circleci.cancel_job_by_id": {"effect": "write"},
    "circleci.cancel_workflow": {"effect": "write"},
    "circleci.create_checkout_key": {
        "effect": "write",
        "scopes": {"project_slug": "project"},
    },
    "circleci.create_context": {
        "effect": "write",
        "scopes": {"owner_id": "organization", "owner_slug": "organization"},
    },
    "circleci.create_context_restriction": {"effect": "write"},
    "circleci.create_group": {"effect": "write"},
    "circleci.create_organization": {"effect": "write"},
    "circleci.create_otel_exporter": {"effect": "write"},
    "circleci.create_pipeline_definition": {"effect": "write"},
    "circleci.create_policy_bundle": {"effect": "destructive"},
    "circleci.create_project": {
        "effect": "write",
        "scopes": {"org_slug": "organization"},
    },
    "circleci.create_schedule": {
        "effect": "write",
        "scopes": {"project_slug": "project"},
    },
    "circleci.create_ssh_key": {
        "effect": "write",
        "scopes": {"project_slug": "project"},
    },
    "circleci.create_trigger": {"effect": "write"},
    "circleci.create_url_orb_allow_list_entry": {
        "effect": "write",
        "scopes": {"org_slug": "organization"},
    },
    "circleci.create_usage_export": {"effect": "write"},
    "circleci.create_webhook": {"effect": "write"},
    "circleci.delete_checkout_key": {
        "effect": "destructive",
        "scopes": {"project_slug": "project"},
    },
    "circleci.delete_context": {"effect": "destructive"},
    "circleci.delete_context_env_var": {"effect": "destructive"},
    "circleci.delete_context_restriction": {"effect": "destructive"},
    "circleci.delete_group": {"effect": "destructive"},
    "circleci.delete_org_oidc_claims": {"effect": "destructive"},
    "circleci.delete_organization": {
        "effect": "destructive",
        "scopes": {"org_slug": "organization"},
    },
    "circleci.delete_otel_exporter": {"effect": "destructive"},
    "circleci.delete_pipeline_definition": {"effect": "destructive"},
    "circleci.delete_project": {
        "effect": "destructive",
        "scopes": {"project_slug": "project"},
    },
    "circleci.delete_project_env_var": {
        "effect": "destructive",
        "scopes": {"project_slug": "project"},
    },
    "circleci.delete_project_oidc_claims": {"effect": "destructive"},
    "circleci.delete_schedule": {"effect": "destructive"},
    "circleci.delete_ssh_key": {
        "effect": "destructive",
        "scopes": {"project_slug": "project"},
    },
    "circleci.delete_trigger": {"effect": "destructive"},
    "circleci.delete_url_orb_allow_list_entry": {
        "effect": "destructive",
        "scopes": {"org_slug": "organization"},
    },
    "circleci.delete_webhook": {"effect": "destructive"},
    "circleci.follow_project": {
        "effect": "write",
        "scopes": {"project_slug": "project"},
    },
    "circleci.get_checkout_key": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.get_context": {"effect": "read"},
    "circleci.get_deploy_component": {"effect": "read"},
    "circleci.get_deploy_environment": {"effect": "read"},
    "circleci.get_group": {"effect": "read"},
    "circleci.get_job": {"effect": "read", "scopes": {"project_slug": "project"}},
    "circleci.get_job_by_id": {"effect": "read"},
    "circleci.get_job_step_output": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.get_job_steps": {"effect": "read", "scopes": {"project_slug": "project"}},
    "circleci.get_job_tests": {"effect": "read", "scopes": {"project_slug": "project"}},
    "circleci.get_job_timeseries": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.get_me": {"effect": "read", "unscoped": True},
    "circleci.get_org_insights_summary": {
        "effect": "read",
        "scopes": {"org_slug": "organization"},
    },
    "circleci.get_org_oidc_claims": {"effect": "read"},
    "circleci.get_organization": {
        "effect": "read",
        "scopes": {"org_slug": "organization"},
    },
    "circleci.get_pipeline": {"effect": "read", "scopes": {"project_slug": "project"}},
    "circleci.get_pipeline_config": {"effect": "read"},
    "circleci.get_pipeline_definition": {"effect": "read"},
    "circleci.get_pipeline_values": {"effect": "read"},
    "circleci.get_policy_bundle": {"effect": "read"},
    "circleci.get_policy_decision": {"effect": "read"},
    "circleci.get_policy_decision_bundle": {"effect": "read"},
    "circleci.get_policy_decision_settings": {"effect": "read"},
    "circleci.get_policy_document": {"effect": "read"},
    "circleci.get_project": {"effect": "read", "scopes": {"project_slug": "project"}},
    "circleci.get_project_env_var": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.get_project_insights_summary": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.get_project_oidc_claims": {"effect": "read"},
    "circleci.get_project_settings": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.get_schedule": {"effect": "read"},
    "circleci.get_trigger": {"effect": "read"},
    "circleci.get_usage_export": {"effect": "read"},
    "circleci.get_user": {"effect": "read"},
    "circleci.get_webhook": {"effect": "read"},
    "circleci.get_workflow": {"effect": "read"},
    "circleci.get_workflow_summary": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.get_workflow_test_metrics": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_checkout_keys": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_context_env_vars": {"effect": "read"},
    "circleci.list_context_restrictions": {"effect": "read"},
    "circleci.list_contexts": {
        "effect": "read",
        "scopes": {"owner_id": "organization", "owner_slug": "organization"},
    },
    "circleci.list_deploy_component_versions": {"effect": "read"},
    "circleci.list_deploy_components": {"effect": "read"},
    "circleci.list_deploy_environments": {"effect": "read"},
    "circleci.list_flaky_tests": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_followed_projects": {"effect": "read"},
    "circleci.list_groups": {"effect": "read"},
    "circleci.list_insights_branches": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_job_artifacts": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_latest_artifacts": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_my_pipelines": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_org_pipelines": {
        "effect": "read",
        "scopes": {"org_slug": "organization"},
    },
    "circleci.list_otel_exporters": {"effect": "read"},
    "circleci.list_pipeline_definitions": {"effect": "read"},
    "circleci.list_pipeline_workflows": {"effect": "read"},
    "circleci.list_pipelines": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_policy_decisions": {"effect": "read"},
    "circleci.list_project_env_vars": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_project_jobs": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_projects": {"effect": "read"},
    "circleci.list_recent_jobs": {"effect": "read"},
    "circleci.list_schedules": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_triggers": {"effect": "read"},
    "circleci.list_url_orb_allow_list": {
        "effect": "read",
        "scopes": {"org_slug": "organization"},
    },
    "circleci.list_webhooks": {"effect": "read"},
    "circleci.list_workflow_job_metrics": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_workflow_jobs": {"effect": "read"},
    "circleci.list_workflow_metrics": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.list_workflow_runs": {
        "effect": "read",
        "scopes": {"project_slug": "project"},
    },
    "circleci.make_policy_decision": {"effect": "read"},
    "circleci.rerun_workflow": {"effect": "write"},
    "circleci.rollback_project": {"effect": "write"},
    "circleci.run_pipeline": {"effect": "write", "scopes": {"project_slug": "project"}},
    "circleci.set_context_env_var": {"effect": "destructive"},
    "circleci.set_project_env_var": {
        "effect": "destructive",
        "scopes": {"project_slug": "project"},
    },
    "circleci.trigger_pipeline": {
        "effect": "write",
        "scopes": {"project_slug": "project"},
    },
    "circleci.update_org_oidc_claims": {"effect": "write"},
    "circleci.update_pipeline_definition": {"effect": "write"},
    "circleci.update_policy_decision_settings": {"effect": "write"},
    "circleci.update_project_oidc_claims": {"effect": "write"},
    "circleci.update_project_settings": {
        "effect": "write",
        "scopes": {"project_slug": "project"},
    },
    "circleci.update_schedule": {
        "effect": "write",
        "scopes": {"project_slug": "project"},
    },
    "circleci.update_trigger": {"effect": "write"},
    "circleci.update_webhook": {"effect": "destructive"},
}
