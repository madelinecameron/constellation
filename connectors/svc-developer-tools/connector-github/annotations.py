"""Effect and scope annotations for the GitHub capabilities."""

SCOPE_ROLES = [
    {
        "name": "account",
        "label": "GitHub account",
        "description": "User or organization login whose resources the call acts on",
        "case_insensitive": True,
    },
    {
        "name": "repository",
        "label": "Repository",
        "description": "Repository name within the account",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "github.accept_repo_invitation": {"effect": "destructive"},
    "github.add_agent_selected_repo_to_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_agent_selected_repo_to_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_app_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_assignees": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_codespaces_selected_repo_to_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_collaborator": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_copilot_seats_for_teams": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_copilot_seats_for_users": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_custom_labels_to_self_hosted_runner_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_custom_labels_to_self_hosted_runner_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_dependabot_selected_repo_to_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_discussion_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_discussion_comment_reaction": {"effect": "destructive"},
    "github.add_discussion_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_installation_repo": {"effect": "destructive"},
    "github.add_issue_blocked_by": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_issue_field_values": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_issue_labels": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_my_codespaces_secret_repo": {"effect": "destructive"},
    "github.add_my_email": {"effect": "destructive"},
    "github.add_org_copilot_space_collaborator": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_org_project_item": {
        "effect": "destructive",
        "scopes": {"org": "account", "owner": "account", "repo": "repository"},
    },
    "github.add_relates_to": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_repo_access_to_self_hosted_runner_group_in_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_selected_repo_to_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_selected_repo_to_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_self_hosted_runner_to_group_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.add_social_accounts": {"effect": "destructive"},
    "github.add_status_check_contexts": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_sub_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_team_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_to_pull_stack": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_user_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.add_user_copilot_space_collaborator": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.add_user_project_item": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository", "username": "account"},
    },
    "github.approve_suggestion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.approve_workflow_run": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.archive_project_item": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.assign_team_to_org_role": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.assign_user_to_org_role": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.attach_code_security_configuration": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.block_org_user": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.block_user": {"effect": "destructive"},
    "github.cancel_copilot_seat_assignment_for_teams": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.cancel_copilot_seat_assignment_for_users": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.cancel_org_invitation": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.cancel_pages_deployment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.cancel_sponsorship": {
        "effect": "destructive",
        "scopes": {"sponsor_login": "account"},
    },
    "github.cancel_workflow_run": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_assignee": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_automated_security_fixes": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_blocked_user": {"effect": "read"},
    "github.check_collaborator": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_devcontainer_permissions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_following": {"effect": "read", "scopes": {"username": "account"}},
    "github.check_gist_starred": {"effect": "read"},
    "github.check_immutable_releases": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_org_blocked_user": {"effect": "read", "scopes": {"org": "account"}},
    "github.check_org_membership": {"effect": "read", "scopes": {"org": "account"}},
    "github.check_org_public_membership": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.check_private_vulnerability_reporting": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_pull_merged": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_repo_starred": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_team_repo_permission": {
        "effect": "read",
        "scopes": {"org": "account", "owner": "account", "repo": "repository"},
    },
    "github.check_user_can_be_assigned_to_issue": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.check_vulnerability_alerts": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.clear_my_status": {"effect": "destructive"},
    "github.clear_project_item_field": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.close_discussion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.commit_code_scanning_autofix": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.compare_commits": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.conceal_my_org_membership": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.convert_org_member_to_outside_collaborator": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.convert_project_draft_item": {
        "effect": "destructive",
        "scopes": {
            "owner": "account",
            "repo_name": "repository",
            "repo_owner": "account",
        },
    },
    "github.convert_pull_to_draft": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.copy_project": {
        "effect": "destructive",
        "scopes": {"owner": "account", "target_owner": "account"},
    },
    "github.create_advisory_fork": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_agent_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_agent_repo_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_artifact_deployment_record": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_artifact_storage_record": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_autolink": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_branch_protection_rule": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_cluster_deployment_records_job": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_code_scanning_autofix": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_code_security_configuration": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_codespace": {"effect": "destructive"},
    "github.create_commit_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_commit_comment_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_commit_on_branch": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_commit_signature_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_commit_status": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_dependency_snapshot": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_deploy_key": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_deployment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_deployment_branch_policy": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_deployment_protection_rule": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_deployment_status": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_discussion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_environment_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_fork": {
        "effect": "destructive",
        "scopes": {"organization": "account", "owner": "account", "repo": "repository"},
    },
    "github.create_gist": {"effect": "destructive"},
    "github.create_gist_comment": {"effect": "destructive"},
    "github.create_git_blob": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_git_commit": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_git_ref": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_git_tag": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_git_tree": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_hosted_runner_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_issue_artifact": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_issue_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_issue_comment_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_issue_linked_branch": {
        "effect": "destructive",
        "scopes": {
            "owner": "account",
            "repo": "repository",
            "target_owner": "account",
            "target_repo": "repository",
        },
    },
    "github.create_issue_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_label": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_milestone": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_my_gpg_key": {"effect": "destructive"},
    "github.create_my_project_draft_item": {"effect": "destructive"},
    "github.create_my_public_ssh_key": {"effect": "destructive"},
    "github.create_my_ssh_signing_key": {"effect": "destructive"},
    "github.create_network_configuration_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_oidc_custom_property_inclusion_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_or_update_file": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_org_actions_policy": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_budget": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.create_org_campaign": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_copilot_space": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_copilot_space_resource": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_invitation": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_issue_field": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_issue_type": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_private_registry": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_project_draft_item": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_project_field": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_project_view": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_ruleset": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_secret_scanning_patterns": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_org_webhook": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_pages_deployment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_pages_site": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_project": {"effect": "destructive", "scopes": {"owner": "account"}},
    "github.create_project_status_update": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.create_pull": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_pull_codespace": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_pull_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_pull_stack": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_push_protection_bypass": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_release": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_release_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repo": {
        "effect": "destructive",
        "scopes": {"name": "repository", "org": "account"},
    },
    "github.create_repo_actions_policy": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repo_agent_automation": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repo_attestation": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repo_codespace": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repo_from_template": {
        "effect": "destructive",
        "scopes": {
            "name": "repository",
            "owner": "account",
            "template_owner": "account",
            "template_repo": "repository",
        },
    },
    "github.create_repo_ruleset": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repo_secret_scanning_patterns": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repo_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repo_webhook": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repository_advisory": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repository_advisory_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repository_advisory_cve_request": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_repository_dispatch": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_review": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_review_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_review_comment_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.create_self_hosted_runner_group_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.create_sponsors_listing": {
        "effect": "destructive",
        "scopes": {"sponsorable_login": "account"},
    },
    "github.create_sponsors_tier": {
        "effect": "destructive",
        "scopes": {
            "repo_name": "repository",
            "repo_owner": "account",
            "sponsorable_login": "account",
        },
    },
    "github.create_star_list": {"effect": "destructive"},
    "github.create_team": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.create_user_copilot_space": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.create_user_copilot_space_resource": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.create_user_project_field": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.create_user_project_view": {"effect": "destructive"},
    "github.create_variant_analysis": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.decline_repo_invitation": {"effect": "destructive"},
    "github.delete_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_admin_branch_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_agent_merge_enrollment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_agent_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_agent_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_agent_repo_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_agent_repo_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_artifact": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_autolink": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_branch_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_branch_protection_rule": {"effect": "destructive"},
    "github.delete_cache": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_caches_by_key": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_code_scanning_analysis": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_code_security_configuration": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_codeql_database": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_codespace": {"effect": "destructive"},
    "github.delete_codespaces_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_codespaces_repo_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_commit_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_commit_comment_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_commit_signature_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_custom_image_from_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_custom_image_version_from_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_dependabot_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_dependabot_repo_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_deploy_key": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_deployment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_deployment_branch_policy": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_discussion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_discussion_comment": {"effect": "destructive"},
    "github.delete_environment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_environment_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_environment_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_file": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_gist": {"effect": "destructive"},
    "github.delete_gist_comment": {"effect": "destructive"},
    "github.delete_git_ref": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_hosted_runner_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_issue_artifact": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_issue_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_issue_comment_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_issue_field_value": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_issue_linked_branch": {"effect": "destructive"},
    "github.delete_issue_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_label": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_milestone": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_my_codespaces_secret": {"effect": "destructive"},
    "github.delete_my_email": {"effect": "destructive"},
    "github.delete_my_gpg_key": {"effect": "destructive"},
    "github.delete_my_migration_archive": {"effect": "destructive"},
    "github.delete_my_package": {"effect": "destructive"},
    "github.delete_my_package_version": {"effect": "destructive"},
    "github.delete_my_public_ssh_key": {"effect": "destructive"},
    "github.delete_my_ssh_signing_key": {"effect": "destructive"},
    "github.delete_network_configuration_from_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_oidc_custom_property_inclusion_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.delete_org_actions_policy": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_attestation": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_attestations_bulk": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_attestations_by_digest": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_budget": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.delete_org_campaign": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_copilot_space": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_copilot_space_resource": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_custom_property": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_external_property_values": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_issue_field": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_issue_type": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_member_codespace": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_migration_archive": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_package": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_package_version": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_private_registry": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_project_item": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_ruleset": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_secret": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.delete_org_secret_scanning_patterns": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_org_webhook": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_pages_site": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_pending_review": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_project": {"effect": "destructive", "scopes": {"owner": "account"}},
    "github.delete_project_field": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.delete_project_status_update": {"effect": "destructive"},
    "github.delete_project_workflow": {"effect": "destructive"},
    "github.delete_pull_request_review_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_release": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_release_asset": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_release_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_actions_policy": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_agent_automation": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_invitation": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_ruleset": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_secret_scanning_patterns": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_subscription": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_repo_webhook": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_review_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_review_comment_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_self_hosted_runner_from_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_self_hosted_runner_from_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_self_hosted_runner_group_from_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.delete_social_accounts": {"effect": "destructive"},
    "github.delete_star_list": {"effect": "destructive"},
    "github.delete_team": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.delete_thread_subscription": {"effect": "destructive"},
    "github.delete_user_attestation": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.delete_user_attestations_bulk": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.delete_user_attestations_by_digest": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.delete_user_copilot_space": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.delete_user_copilot_space_resource": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.delete_user_package": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.delete_user_package_version": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.delete_user_project_item": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.delete_workflow_run": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.delete_workflow_run_logs": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.dequeue_pull": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.detach_code_security_configuration": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.diff_dependencies": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.disable_automated_security_fixes": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.disable_copilot_coding_agent_for_repository_in_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.disable_deployment_protection_rule": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.disable_immutable_releases": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.disable_org_immutable_releases_repo": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.disable_private_vulnerability_reporting": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.disable_pull_auto_merge": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.disable_selected_repository_actions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.disable_selected_repository_self_hosted_runners_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.disable_vulnerability_alerts": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.disable_workflow": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.dismiss_review": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.dismiss_suggestion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.dispatch_workflow": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.enable_automated_security_fixes": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.enable_copilot_coding_agent_for_repository_in_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.enable_immutable_releases": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.enable_org_immutable_releases_repo": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.enable_private_vulnerability_reporting": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.enable_pull_auto_merge": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.enable_selected_repository_actions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.enable_selected_repository_self_hosted_runners_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.enable_vulnerability_alerts": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.enable_workflow": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.enqueue_pull": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.export_codespace": {"effect": "destructive"},
    "github.fetch_sbom_report": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.follow_org": {"effect": "destructive"},
    "github.follow_user": {"effect": "destructive"},
    "github.force_cancel_workflow_run": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.fork_gist": {"effect": "destructive"},
    "github.generate_release_notes": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.generate_sbom_report": {
        "effect": "write",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_access_restrictions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_actions_cache_retention_limit_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_actions_cache_retention_limit_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_actions_cache_storage_limit_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_actions_cache_storage_limit_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_actions_cache_usage_by_repo_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_actions_cache_usage_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_actions_default_workflow_permissions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_actions_default_workflow_permissions_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_actions_permissions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_actions_permissions_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_admin_branch_protection": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_agent_merge_enrollment": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_agent_org_public_key": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_agent_org_secret": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_agent_org_variable": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_agent_repo_public_key": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_agent_repo_secret": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_agent_repo_variable": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_allowed_actions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_allowed_actions_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_api_root": {"effect": "read", "unscoped": True},
    "github.get_apps_with_access_to_protected_branch": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_artifact": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_artifact_and_log_retention_settings_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_artifact_and_log_retention_settings_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_artifact_download_url": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_authenticated_user": {"effect": "read", "unscoped": True},
    "github.get_autolink": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_blame": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_branch": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_branch_protection": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_branch_rules": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_cache_usage": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_check_run": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_check_suite": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_cluster_deployment_records_job": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_code_frequency_stats": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_code_of_conduct": {"effect": "read", "unscoped": True},
    "github.get_code_quality_finding": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_code_quality_setup": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_code_scanning_alert": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_code_scanning_analysis": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_code_scanning_autofix": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_code_scanning_default_setup": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_code_security_configuration": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_code_security_configuration_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_code_security_configurations_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_code_security_default_configurations": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_code_security_repositories_for_configuration": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_codeql_database": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_codespace": {"effect": "read"},
    "github.get_codespace_export": {"effect": "read"},
    "github.get_codespaces_org_public_key": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_codespaces_org_secret": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_codespaces_repo_public_key": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_codespaces_repo_secret": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_collaborator_permission": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_combined_status": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_commit": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_commit_activity_stats": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_commit_comment": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_commit_signature_protection": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_community_profile": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_concurrency_group_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_contributions": {"effect": "read", "scopes": {"login": "account"}},
    "github.get_contributors_stats": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_copilot_cloud_agent_configuration": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_copilot_coding_agent_permissions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_copilot_content_exclusion_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_copilot_org_billing": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_copilot_org_metrics": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_copilot_org_one_day_metrics": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_copilot_org_repos_one_day_report": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_copilot_org_user_teams_one_day_report": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_copilot_org_users_metrics": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_copilot_org_users_one_day_metrics": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_copilot_seat": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_custom_deployment_protection_rule": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_custom_image_for_org": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_custom_image_version_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_custom_oidc_sub_claim_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_dependabot_alert": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_dependabot_org_public_key": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_dependabot_org_secret": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_dependabot_repo_public_key": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_dependabot_repo_secret": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_dependabot_repository_access_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_deploy_key": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_deployment": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_deployment_branch_policy": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_deployment_status": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_discussion": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_environment": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_environment_public_key": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_environment_secret": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_environment_variable": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_file_contents": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_fork_pr_contributor_approval_permissions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_fork_pr_contributor_approval_permissions_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_gist": {"effect": "read"},
    "github.get_gist_comment": {"effect": "read"},
    "github.get_gist_revision": {"effect": "read"},
    "github.get_git_blob": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_git_commit": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_git_ref": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_git_tag": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_git_tree": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_gitignore_template": {"effect": "read", "unscoped": True},
    "github.get_global_advisory": {"effect": "read", "unscoped": True},
    "github.get_hash_algorithm": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_hosted_runner_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_hosted_runners_github_owned_images_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_hosted_runners_limits_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_hosted_runners_machine_specs_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_hosted_runners_partner_images_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_hosted_runners_platforms_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_issue": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_issue_artifact": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_issue_comment": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_issue_event": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_job_logs": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_label": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_latest_pages_build": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_latest_release": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_license": {"effect": "read", "unscoped": True},
    "github.get_marketplace_listing": {"effect": "read", "unscoped": True},
    "github.get_merge_async_result": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_merge_queue": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_meta": {"effect": "read", "unscoped": True},
    "github.get_milestone": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_my_codespaces_public_key": {"effect": "read"},
    "github.get_my_codespaces_secret": {"effect": "read"},
    "github.get_my_gpg_key": {"effect": "read"},
    "github.get_my_interaction_limit": {"effect": "read"},
    "github.get_my_migration": {"effect": "read"},
    "github.get_my_org_membership": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_my_package": {"effect": "read"},
    "github.get_my_package_version": {"effect": "read"},
    "github.get_my_public_ssh_key": {"effect": "read"},
    "github.get_my_ssh_signing_key": {"effect": "read"},
    "github.get_network_configuration_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_network_settings_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_notification_thread": {"effect": "read"},
    "github.get_oidc_custom_sub_template_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_org": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_actions_policies": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_actions_policy": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_ai_credit_usage": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_ai_scan_enablement": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_org_billing_usage": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_billing_usage_summary": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_org_budget": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_campaign": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_copilot_space": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_copilot_space_resource": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_org_custom_property": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_immutable_releases_settings": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_org_interaction_limit": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_org_membership": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_migration": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_package": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_package_version": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_premium_request_usage": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_org_private_registry": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_project": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_project_field": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_project_item": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_public_key": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_role": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_rule_suite": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_ruleset": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_ruleset_history": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_ruleset_version": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_secret": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_variable": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_webhook": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_webhook_config": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_org_webhook_delivery": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_pages_build": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_pages_deployment": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_pages_health_check": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_pages_site": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_parent_issue": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_participation_stats": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_private_registry_org_public_key": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_private_repo_fork_pr_workflows_settings_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_private_repo_fork_pr_workflows_settings_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_pull": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_pull_request_bypass_list_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_pull_request_creation_cap_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_pull_request_creation_cap_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_pull_request_review_protection": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_pull_stack": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_punch_card_stats": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_rate_limit": {"effect": "read", "unscoped": True},
    "github.get_readme": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_release": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_release_asset": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_release_by_tag": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_actions_policies": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_actions_policy": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_agent_automation": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_ai_scan_enablement": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_archive_url": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_clones": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_codespace_defaults": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_custom_property_values": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_interaction_limit": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_license": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_public_key": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_rule_suite": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_ruleset": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_ruleset_history": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_ruleset_version": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_secret": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_subscription": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_variable": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_views": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_webhook": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_webhook_config": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repo_webhook_delivery": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repository_advisory": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_repository_advisory_comment": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_review": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_review_comment": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_route_stats_by_actor": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_runner_version_deprecation_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_runner_version_deprecation_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_sarif_upload": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_secret_scanning_alert": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_secret_scanning_history": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_self_hosted_runner_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_self_hosted_runner_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_self_hosted_runner_group_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_self_hosted_runners_permissions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_sponsors_listing": {"effect": "read", "scopes": {"login": "account"}},
    "github.get_stargazer_count": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_stargazer_history": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_status_checks_protection": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_subject_stats": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_summary_stats": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_summary_stats_by_actor": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_summary_stats_by_user": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_team": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_team_membership": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_team_review_assignment": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.get_teams_with_access_to_protected_branch": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_thread_subscription": {"effect": "read"},
    "github.get_time_stats": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_time_stats_by_actor": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_time_stats_by_user": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_topic": {"effect": "read", "unscoped": True},
    "github.get_topics": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_user": {"effect": "read", "scopes": {"username": "account"}},
    "github.get_user_ai_credit_usage": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.get_user_billing_usage": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.get_user_billing_usage_summary": {
        "effect": "read",
        "scopes": {"repository": "repository", "username": "account"},
    },
    "github.get_user_by_id": {"effect": "read"},
    "github.get_user_copilot_space": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.get_user_copilot_space_resource": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.get_user_hovercard": {"effect": "read", "scopes": {"username": "account"}},
    "github.get_user_package": {"effect": "read", "scopes": {"username": "account"}},
    "github.get_user_package_version": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.get_user_premium_request_usage": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.get_user_project": {"effect": "read", "scopes": {"username": "account"}},
    "github.get_user_project_field": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.get_user_project_item": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.get_user_stats": {"effect": "read", "scopes": {"org": "account"}},
    "github.get_user_status": {"effect": "read", "scopes": {"login": "account"}},
    "github.get_users_with_access_to_protected_branch": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_variant_analysis": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_variant_analysis_repo_task": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_workflow": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_workflow_access_to_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_workflow_job": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_workflow_run": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_workflow_run_attempt": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_workflow_run_logs_url": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_workflow_run_usage": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_workflow_usage": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.get_zen": {"effect": "read", "unscoped": True},
    "github.link_project_repo": {
        "effect": "destructive",
        "scopes": {
            "owner": "account",
            "repo_name": "repository",
            "repo_owner": "account",
        },
    },
    "github.link_project_team": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.list_agent_automation_tasks": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_agent_automation_tools": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_agent_automation_triggers": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_agent_org_secrets": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_agent_org_variables": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_agent_repo_organization_secrets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_agent_repo_organization_variables": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_agent_repo_secrets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_agent_repo_variables": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_agent_selected_repos_for_org_secret": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_agent_selected_repos_for_org_variable": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_all_orgs": {"effect": "read"},
    "github.list_api_versions": {"effect": "read", "unscoped": True},
    "github.list_artifact_deployment_records": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_artifact_storage_records": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_artifacts": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_assignees": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_autolinks": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_blocked_users": {"effect": "read"},
    "github.list_branch_protection_rules": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_branches": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_branches_for_head_commit": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_caches": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_check_run_annotations": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_check_runs_for_ref": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_check_runs_for_suite": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_check_suites_for_ref": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_child_teams": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_code_quality_findings_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_code_scanning_alert_instances": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_code_scanning_alerts_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_code_scanning_alerts_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_code_scanning_analyses": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_codeowners_errors": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_codeql_databases": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_codes_of_conduct": {"effect": "read", "unscoped": True},
    "github.list_codespace_machines": {"effect": "read"},
    "github.list_codespaces_org_secrets": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_codespaces_repo_secrets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_codespaces_selected_repos_for_org_secret": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_collaborators": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_comments_for_commit": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_commit_comment_reactions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_commit_comments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_commit_statuses": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_commits": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_concurrency_groups_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_concurrency_groups_for_workflow_run": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_contributors": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_copilot_coding_agent_selected_repositories_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_copilot_seats": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_custom_deployment_rule_integrations": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_custom_image_versions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_custom_images_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_dependabot_alerts_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_dependabot_alerts_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_dependabot_org_secrets": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_dependabot_repo_secrets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_dependabot_selected_repos_for_org_secret": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_deploy_keys": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_deployment_branch_policies": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_deployment_protection_rules": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_deployment_statuses": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_deployments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_discussion_categories": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_discussion_comment_replies": {"effect": "read"},
    "github.list_discussion_comments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_discussions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_emails": {"effect": "read"},
    "github.list_emojis": {"effect": "read", "unscoped": True},
    "github.list_environment_secrets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_environment_variables": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_environments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_followers": {"effect": "read", "scopes": {"username": "account"}},
    "github.list_following": {"effect": "read", "scopes": {"username": "account"}},
    "github.list_forks": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_funding_links": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_gist_comments": {"effect": "read"},
    "github.list_gist_commits": {"effect": "read"},
    "github.list_gist_forks": {"effect": "read"},
    "github.list_gists": {"effect": "read"},
    "github.list_git_matching_refs": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_github_hosted_runners_in_group_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_gitignore_templates": {"effect": "read", "unscoped": True},
    "github.list_global_advisories": {"effect": "read", "unscoped": True},
    "github.list_hosted_runners_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_issue_artifacts": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_blocked_by": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_blocking": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_comment_reactions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_comments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_events": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_field_values_for_issue": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_labels": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_linked_branches": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_reactions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_templates": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issue_timeline": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_issues": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_labels": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_labels_for_self_hosted_runner_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_labels_for_self_hosted_runner_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_languages": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_licenses": {"effect": "read", "unscoped": True},
    "github.list_marketplace_categories": {"effect": "read", "unscoped": True},
    "github.list_marketplace_listings": {"effect": "read", "unscoped": True},
    "github.list_milestone_labels": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_milestones": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_my_agent_automations": {"effect": "read"},
    "github.list_my_codespaces": {"effect": "read"},
    "github.list_my_codespaces_secret_repos": {"effect": "read"},
    "github.list_my_codespaces_secrets": {"effect": "read"},
    "github.list_my_docker_conflict_packages": {"effect": "read"},
    "github.list_my_gpg_keys": {"effect": "read"},
    "github.list_my_installation_repos": {"effect": "read"},
    "github.list_my_installations": {"effect": "read"},
    "github.list_my_issues": {"effect": "read"},
    "github.list_my_migration_repos": {"effect": "read"},
    "github.list_my_migrations": {"effect": "read"},
    "github.list_my_org_memberships": {"effect": "read"},
    "github.list_my_orgs": {"effect": "read"},
    "github.list_my_package_versions": {"effect": "read"},
    "github.list_my_packages": {"effect": "read"},
    "github.list_my_public_ssh_keys": {"effect": "read"},
    "github.list_my_repo_codespaces": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_my_repo_invitations": {"effect": "read"},
    "github.list_my_sponsorships": {"effect": "read"},
    "github.list_my_sponsorships_as_maintainer": {"effect": "read"},
    "github.list_my_ssh_signing_keys": {"effect": "read"},
    "github.list_my_teams": {"effect": "read"},
    "github.list_network_configurations_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_notifications": {"effect": "read"},
    "github.list_oidc_custom_property_inclusions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_app_installations": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_attestation_repos": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_attestations": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_attestations_bulk": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_blocked_users": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_budgets": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_campaigns": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_codespaces": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_copilot_space_collaborators": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_copilot_space_resources": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_copilot_spaces": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_custom_properties": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_custom_property_values": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_docker_conflict_packages": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_external_property_installations": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_failed_invitations": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_immutable_releases_repos": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_invitation_teams": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_invitations": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_issue_fields": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_issue_types": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_issues": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_member_codespaces": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_members": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_migration_repos": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_migrations": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_outside_collaborators": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_package_versions": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_packages": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_private_registries": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_project_fields": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_project_items": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_project_view_items": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_projects": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_public_events": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_public_members": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_repository_advisories": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_role_teams": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_role_users": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_roles": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_rule_suites": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_rulesets": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_secret_scanning_pattern_configs": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_secret_scanning_patterns": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_secrets": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_teams": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_variables": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_org_webhook_deliveries": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_org_webhooks": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_pages_builds": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pending_deployments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pinned_issues": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pinned_items": {"effect": "read", "scopes": {"login": "account"}},
    "github.list_project_status_updates": {
        "effect": "read",
        "scopes": {"owner": "account"},
    },
    "github.list_project_workflows": {"effect": "read", "scopes": {"owner": "account"}},
    "github.list_public_emails": {"effect": "read"},
    "github.list_public_events": {"effect": "read"},
    "github.list_public_gists": {"effect": "read"},
    "github.list_public_repos": {"effect": "read"},
    "github.list_pull_closing_issues": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pull_commits": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pull_files": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pull_review_threads": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pull_reviews": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pull_stacks": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pull_templates": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pulls": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_pulls_for_commit": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_relates_to": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_release_assets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_release_reactions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_releases": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_access_to_self_hosted_runner_group_in_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_repo_activities": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_agent_automations": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_attestations": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_codespace_machines": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_devcontainers": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_events": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_invitations": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_issue_comments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_issue_events": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_issue_types": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_network_events": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_notifications": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_organization_secrets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_organization_variables": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_review_comments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_rule_suites": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_rulesets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_secret_scanning_patterns": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_secrets": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_teams": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_top_paths": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_top_referrers": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_variables": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_webhook_deliveries": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repo_webhooks": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repos": {
        "effect": "read",
        "scopes": {"org": "account", "username": "account"},
    },
    "github.list_repository_advisories": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_repository_advisory_comments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_requested_reviewers": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_review_comment_reactions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_review_comments": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_review_comments_for_review": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_runner_applications_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_runner_applications_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_secret_scanning_alert_locations": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_secret_scanning_alerts_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_secret_scanning_alerts_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_selected_repos_for_org_secret": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_selected_repos_for_org_variable": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_selected_repositories_enabled_actions_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_selected_repositories_self_hosted_runners_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_self_hosted_runner_groups_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_self_hosted_runners_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_self_hosted_runners_for_repo": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_self_hosted_runners_in_group_for_org": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_sponsorable_accounts": {
        "effect": "read",
        "scopes": {"org": "account"},
    },
    "github.list_sponsors": {"effect": "read", "scopes": {"login": "account"}},
    "github.list_star_list_items": {"effect": "read"},
    "github.list_star_lists": {"effect": "read", "scopes": {"login": "account"}},
    "github.list_stargazers": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_starred_gists": {"effect": "read"},
    "github.list_starred_repos": {"effect": "read"},
    "github.list_status_check_contexts": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_sub_issues": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_suggestions": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_tags": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_team_invitations": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_team_members": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_team_repos": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_user_attestations": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_attestations_bulk": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_copilot_space_collaborators": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_copilot_space_resources": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_copilot_spaces": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_docker_conflict_packages": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_events": {"effect": "read", "scopes": {"username": "account"}},
    "github.list_user_gists": {"effect": "read", "scopes": {"username": "account"}},
    "github.list_user_gpg_keys": {"effect": "read", "scopes": {"username": "account"}},
    "github.list_user_issues": {"effect": "read"},
    "github.list_user_org_events": {"effect": "read", "scopes": {"org": "account"}},
    "github.list_user_orgs": {"effect": "read", "scopes": {"username": "account"}},
    "github.list_user_package_versions": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_packages": {"effect": "read", "scopes": {"username": "account"}},
    "github.list_user_project_fields": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_project_items": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_project_view_items": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_projects": {"effect": "read", "scopes": {"username": "account"}},
    "github.list_user_public_events": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_public_keys": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_received_events": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_received_public_events": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_social_accounts": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_ssh_signing_keys": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_starred_repos": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_user_watched_repos": {
        "effect": "read",
        "scopes": {"username": "account"},
    },
    "github.list_users": {"effect": "read"},
    "github.list_watched_repos": {"effect": "read"},
    "github.list_watchers": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_workflow_run_approvals": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_workflow_run_artifacts": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_workflow_run_attempt_jobs": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_workflow_run_jobs": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_workflow_runs": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.list_workflows": {
        "effect": "read",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.lock_discussion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.lock_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.mark_discussion_answer": {"effect": "destructive"},
    "github.mark_issue_duplicate": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.mark_notifications_read": {"effect": "destructive"},
    "github.mark_project_template": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.mark_pull_file_viewed": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.mark_pull_ready_for_review": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.mark_repo_notifications_read": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.mark_thread_done": {"effect": "destructive"},
    "github.mark_thread_read": {"effect": "destructive"},
    "github.merge_async": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.merge_branch": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.merge_pull": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.merge_upstream": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.minimize_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.minimize_discussion_comment": {"effect": "destructive"},
    "github.move_project_item": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.pin_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.pin_environment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.pin_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.ping_org_webhook": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.ping_repo_webhook": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.publicize_my_org_membership": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.publish_codespace": {"effect": "destructive"},
    "github.publish_sponsors_tier": {"effect": "destructive"},
    "github.put_agent_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.put_agent_repo_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.put_codespaces_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.put_codespaces_repo_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.put_dependabot_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.put_dependabot_repo_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.put_environment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.put_environment_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.put_my_codespaces_secret": {"effect": "destructive"},
    "github.put_org_custom_properties": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.put_org_custom_property": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.put_org_custom_property_values": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.put_org_external_property_value": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.put_org_external_property_values": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.put_org_secret": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.put_repo_custom_property_values": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.put_repo_secret": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.redeliver_org_webhook_delivery": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.redeliver_repo_webhook_delivery": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.register_org_external_property_installation": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_agent_selected_repo_from_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_agent_selected_repo_from_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_all_custom_labels_from_self_hosted_runner_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_all_custom_labels_from_self_hosted_runner_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_all_issue_labels": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_app_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_assignees": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_codespaces_selected_repo_from_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_collaborator": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_custom_label_from_self_hosted_runner_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_custom_label_from_self_hosted_runner_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_dependabot_selected_repo_from_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_discussion_comment_reaction": {"effect": "destructive"},
    "github.remove_discussion_comment_upvote": {"effect": "destructive"},
    "github.remove_discussion_reaction": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_discussion_upvote": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_installation_repo": {"effect": "destructive"},
    "github.remove_issue_blocked_by": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_issue_label": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_my_codespaces_secret_repo": {"effect": "destructive"},
    "github.remove_my_interaction_limit": {"effect": "destructive"},
    "github.remove_org_copilot_space_collaborator": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_org_interaction_limit": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_org_member": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.remove_org_membership": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_org_outside_collaborator": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_pull_request_bypass_list_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_relates_to": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_repo_access_to_self_hosted_runner_group_in_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_repo_interaction_limit": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_requested_reviewers": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_selected_repo_from_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_selected_repo_from_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_self_hosted_runner_from_group_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_status_check_contexts": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_status_check_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_sub_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_team_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_team_membership": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.remove_team_repo": {
        "effect": "destructive",
        "scopes": {"org": "account", "owner": "account", "repo": "repository"},
    },
    "github.remove_user_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.remove_user_copilot_space_collaborator": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.rename_branch": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.render_markdown": {"effect": "read", "unscoped": True},
    "github.reopen_discussion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.reorder_environment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.replace_topics": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.reply_to_review_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.report_vulnerability": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.reprioritize_sub_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.request_pages_build": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.request_reviewers": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.rerequest_reviewers": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.rerun_failed_jobs": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.rerun_workflow_job": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.rerun_workflow_run": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.resolve_review_thread": {"effect": "destructive"},
    "github.restore_my_package": {"effect": "destructive"},
    "github.restore_my_package_version": {"effect": "destructive"},
    "github.restore_org_package": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.restore_org_package_version": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.restore_user_package": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.restore_user_package_version": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.retire_sponsors_tier": {"effect": "destructive"},
    "github.revert_pull": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.review_custom_gates_for_run": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.review_pending_deployments": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.revoke_all_org_roles_team": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.revoke_all_org_roles_user": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.revoke_org_role_team": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.revoke_org_role_user": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.run_agent_automation": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.search_code": {"effect": "read"},
    "github.search_commits": {"effect": "read"},
    "github.search_issues": {"effect": "read"},
    "github.search_labels": {"effect": "read"},
    "github.search_repositories": {"effect": "read"},
    "github.search_topics": {"effect": "read"},
    "github.search_users": {"effect": "read"},
    "github.set_actions_cache_retention_limit_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_actions_cache_retention_limit_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_actions_cache_storage_limit_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_actions_cache_storage_limit_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_actions_default_workflow_permissions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_actions_default_workflow_permissions_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_actions_permissions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_actions_permissions_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_admin_branch_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_agent_merge_enrollment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_agent_selected_repos_for_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_agent_selected_repos_for_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_allowed_actions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_allowed_actions_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_app_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_artifact_and_log_retention_settings_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_artifact_and_log_retention_settings_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_check_suite_preferences": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_cluster_deployment_records": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_code_security_configuration_as_default": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_codespaces_selected_repos_for_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_copilot_coding_agent_permissions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_copilot_coding_agent_selected_repositories_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_copilot_content_exclusion_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_custom_labels_for_self_hosted_runner_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_custom_labels_for_self_hosted_runner_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_custom_oidc_sub_claim_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_dependabot_repository_access_default_level": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_dependabot_selected_repos_for_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_discussion_subscription": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_fork_pr_contributor_approval_permissions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_fork_pr_contributor_approval_permissions_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_issue_field_values": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_issue_labels": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_issue_subscription": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_my_codespaces_secret_repos": {"effect": "destructive"},
    "github.set_my_interaction_limit": {"effect": "destructive"},
    "github.set_my_primary_email_visibility": {"effect": "destructive"},
    "github.set_my_status": {"effect": "destructive"},
    "github.set_org_immutable_releases_repos": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_org_immutable_releases_settings": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_org_interaction_limit": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_org_membership": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_patreon_sponsorability": {
        "effect": "destructive",
        "scopes": {"sponsorable_login": "account"},
    },
    "github.set_private_repo_fork_pr_workflows_settings_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_private_repo_fork_pr_workflows_settings_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_pull_request_bypass_list_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_repo_access_to_self_hosted_runner_group_in_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_repo_interaction_limit": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_repo_star_lists": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_repo_subscription": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_selected_repos_for_org_secret": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_selected_repos_for_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_selected_repositories_enabled_actions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_selected_repositories_self_hosted_runners_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_self_hosted_runners_in_group_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_self_hosted_runners_permissions_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_status_check_contexts": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_team_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_team_membership": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.set_team_repo_permission": {
        "effect": "destructive",
        "scopes": {"org": "account", "owner": "account", "repo": "repository"},
    },
    "github.set_thread_subscription": {"effect": "destructive"},
    "github.set_user_access_restrictions": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.set_workflow_access_to_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.star_gist": {"effect": "destructive"},
    "github.star_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.start_codespace": {"effect": "destructive"},
    "github.start_my_migration": {"effect": "destructive"},
    "github.start_org_migration": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.stop_codespace": {"effect": "destructive"},
    "github.stop_org_member_codespace": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.submit_review": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.test_push_repo_webhook": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.transfer_issue": {
        "effect": "destructive",
        "scopes": {
            "owner": "account",
            "repo": "repository",
            "target_owner": "account",
            "target_repo": "repository",
        },
    },
    "github.transfer_repo": {
        "effect": "destructive",
        "scopes": {"new_owner": "account", "owner": "account", "repo": "repository"},
    },
    "github.unarchive_project_item": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.unblock_org_user": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.unblock_user": {"effect": "destructive"},
    "github.unfollow_org": {"effect": "destructive"},
    "github.unfollow_user": {"effect": "destructive"},
    "github.unlink_project_repo": {
        "effect": "destructive",
        "scopes": {
            "owner": "account",
            "repo_name": "repository",
            "repo_owner": "account",
        },
    },
    "github.unlink_project_team": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.unlock_discussion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.unlock_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.unlock_my_migration_repo": {"effect": "destructive"},
    "github.unlock_org_migration_repo": {
        "effect": "destructive",
        "scopes": {"org": "account", "repo_name": "repository"},
    },
    "github.unmark_discussion_answer": {"effect": "destructive"},
    "github.unmark_issue_duplicate": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.unmark_project_template": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.unmark_pull_file_viewed": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.unminimize_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.unminimize_discussion_comment": {"effect": "destructive"},
    "github.unpin_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.unpin_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.unresolve_review_thread": {"effect": "destructive"},
    "github.unstack_pull": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.unstar_gist": {"effect": "destructive"},
    "github.unstar_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_agent_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_agent_repo_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_authenticated_user": {"effect": "destructive"},
    "github.update_branch_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_branch_protection_rule": {"effect": "destructive"},
    "github.update_code_quality_setup": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_code_scanning_alert": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_code_scanning_default_setup": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_code_security_configuration": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_codespace": {"effect": "destructive"},
    "github.update_commit_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_dependabot_alert": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_dependabot_repository_access_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_deployment_branch_policy": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_discussion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_discussion_comment": {"effect": "destructive"},
    "github.update_environment_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_gist": {"effect": "destructive"},
    "github.update_gist_comment": {"effect": "destructive"},
    "github.update_git_ref": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_hosted_runner_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_issue_artifact": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_issue_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_label": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_milestone": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_my_org_membership": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_network_configuration_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_oidc_custom_sub_template_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.update_org_actions_policy": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_ai_scan_enablement": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_budget": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.update_org_campaign": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_copilot_space": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_copilot_space_collaborator": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_copilot_space_resource": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_issue_field": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_issue_type": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_private_registry": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_project_item": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_ruleset": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_secret_scanning_pattern": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_secret_scanning_pattern_configs": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_variable": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_webhook": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_org_webhook_config": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_pages_site": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_project": {"effect": "destructive", "scopes": {"owner": "account"}},
    "github.update_project_collaborators": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.update_project_draft_issue": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.update_project_field": {
        "effect": "destructive",
        "scopes": {"owner": "account"},
    },
    "github.update_project_status_update": {"effect": "destructive"},
    "github.update_pull": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_pull_branch": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_pull_request_creation_cap_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_pull_request_creation_cap_for_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_pull_request_review_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_refs": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_release": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_release_asset": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_actions_policy": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_agent_automation": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_ai_scan_enablement": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_invitation": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_ruleset": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_secret_scanning_pattern": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_variable": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_webhook": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repo_webhook_config": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repository_advisory": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_repository_advisory_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_review": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_review_comment": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_secret_scanning_alert": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_self_hosted_runner_group_for_org": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_sponsorship_preferences": {
        "effect": "destructive",
        "scopes": {"sponsor_login": "account"},
    },
    "github.update_star_list": {"effect": "destructive"},
    "github.update_status_check_protection": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.update_team": {"effect": "destructive", "scopes": {"org": "account"}},
    "github.update_team_review_assignment": {
        "effect": "destructive",
        "scopes": {"org": "account"},
    },
    "github.update_user_copilot_space": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.update_user_copilot_space_collaborator": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.update_user_copilot_space_resource": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.update_user_project_item": {
        "effect": "destructive",
        "scopes": {"username": "account"},
    },
    "github.upload_release_asset": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.upload_sarif": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.upvote_discussion": {
        "effect": "destructive",
        "scopes": {"owner": "account", "repo": "repository"},
    },
    "github.upvote_discussion_comment": {"effect": "destructive"},
    "github.vote_discussion_poll": {"effect": "destructive"},
}
