"""Effect and scope annotations for the GitLab capabilities."""

SCOPE_ROLES = [
    {
        "name": "group",
        "label": "GitLab group",
        "description": "Group full path such as team/sub whose settings and members the call acts on. A limit matches the exact value, so add the numeric ID too if the agent may use it. Limiting only the group leaves out the project tools",
        "case_insensitive": True,
    },
    {
        "name": "project",
        "label": "GitLab project",
        "description": "Project path such as group/project the call acts on. A limit matches the exact value, so add the numeric ID too if the agent may use it",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "gitlab.add_group_member": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.add_issue_spent_time": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.add_job_token_allowlist_group": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.add_job_token_allowlist_project": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.add_merge_request_context_commits": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.add_merge_request_spent_time": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.add_merge_request_to_merge_train": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.add_my_email": {"effect": "write"},
    "gitlab.add_my_gpg_key": {"effect": "write"},
    "gitlab.add_my_ssh_key": {"effect": "write"},
    "gitlab.add_project_member": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.approve_all_pending_members": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.approve_deployment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.approve_group_access_request": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.approve_merge_request": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.approve_pending_member": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.approve_project_access_request": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.archive_project": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.cancel_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.cancel_merge_request_auto_merge": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.cancel_pipeline": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.check_namespace_exists": {"effect": "read"},
    "gitlab.cherry_pick_commit": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.clone_issue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.collect_release_evidence": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.compare_refs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.configure_pull_mirror": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_award_emoji": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_board": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_board_list": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_branch": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_commit": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_commit_comment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_commit_discussion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_container_protection_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_deploy_key": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_deployment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_environment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_feature_flag": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_feature_flag_user_list": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_freeze_period": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_group": {"effect": "write"},
    "gitlab.create_group_badge": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.create_group_board": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.create_group_board_list": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.create_group_hook": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.create_group_label": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.create_group_milestone": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.create_group_variable": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.create_group_wiki_page": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.create_incident_timeline_event": {
        "effect": "write",
        "scopes": {"project_path": "project"},
    },
    "gitlab.create_issue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_issue_discussion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_issue_link": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_issue_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_label": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_member_role": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.create_merge_request": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_merge_request_approval_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_merge_request_dependency": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_merge_request_discussion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_merge_request_draft_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_merge_request_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_merge_request_pipeline": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_milestone": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_note_award_emoji": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_or_update_file": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_package_protection_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_pages_domain": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_pipeline": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_pipeline_schedule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_pipeline_schedule_variable": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_project": {"effect": "write"},
    "gitlab.create_project_approval_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_project_badge": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_project_hook": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_project_snippet": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_project_snippet_discussion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_project_snippet_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_project_variable": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_release": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_release_link": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_remote_mirror": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_snippet": {"effect": "write"},
    "gitlab.create_status_check": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.create_tag": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_todo": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_wiki_page": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.create_work_item": {
        "effect": "write",
        "scopes": {"namespace_path": "project"},
    },
    "gitlab.create_work_item_note": {"effect": "write"},
    "gitlab.delete_award_emoji": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_board": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_board_list": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_branch": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_cluster_agent": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_container_protection_rule": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_deploy_key": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_deployment": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_environment": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_feature_flag": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_feature_flag_user_list": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_file": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_freeze_period": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_group": {"effect": "destructive", "scopes": {"group_id": "group"}},
    "gitlab.delete_group_badge": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_board": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_board_list": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_hook": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_invitation": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_label": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_milestone": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_push_rules": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_variable": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_group_wiki_page": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_incident_timeline_event": {"effect": "destructive"},
    "gitlab.delete_issue": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_issue_link": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_issue_note": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_job_artifacts": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_label": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_member_role": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.delete_merge_request": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_merge_request_approval_rule": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_merge_request_dependency": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_merge_request_draft_note": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_merge_request_note": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_merged_branches": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_milestone": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_my_email": {"effect": "destructive"},
    "gitlab.delete_my_gpg_key": {"effect": "destructive"},
    "gitlab.delete_my_ssh_key": {"effect": "destructive"},
    "gitlab.delete_note_award_emoji": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_package": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_package_file": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_package_protection_rule": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_pages_domain": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_pipeline": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_pipeline_schedule": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_pipeline_schedule_variable": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_pipeline_trigger": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_approval_rule": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_artifacts": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_badge": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_hook": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_invitation": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_push_rules": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_snippet": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_snippet_note": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_project_variable": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_registry_repository": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_registry_tag": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_registry_tags_in_bulk": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_release": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_release_link": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_remote_mirror": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_runner": {"effect": "destructive"},
    "gitlab.delete_secure_file": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_snippet": {"effect": "destructive"},
    "gitlab.delete_status_check": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_stopped_environments": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_tag": {"effect": "destructive", "scopes": {"project_id": "project"}},
    "gitlab.delete_wiki_page": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.delete_work_item": {"effect": "destructive"},
    "gitlab.deny_group_access_request": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.deny_project_access_request": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.disable_group_integration": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.disable_integration": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.disable_project_runner": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.enable_deploy_key": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.enable_project_runner": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.erase_job": {"effect": "destructive", "scopes": {"project_id": "project"}},
    "gitlab.follow_user": {"effect": "write"},
    "gitlab.fork_project": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.generate_changelog": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_blob": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_board": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_branch": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_changelog": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_cluster_agent": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_commit": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_commit_diff": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_commit_refs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_commit_signature": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_current_token": {"effect": "read", "unscoped": True},
    "gitlab.get_current_user": {"effect": "read", "unscoped": True},
    "gitlab.get_deploy_key": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_deployment": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_environment": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_epic_board": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_error_tracking_settings": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_feature_flag": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_feature_flag_user_list": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_file_blame": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_file_contents": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_freeze_period": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_group": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_access_token": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.get_group_badge": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_board": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_dora_metrics": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.get_group_hook": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_integration": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_label": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_member": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_milestone": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_notification_settings": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.get_group_protected_branch": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.get_group_protected_environment": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.get_group_push_rules": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_variable": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_group_wiki_page": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.get_integration": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_issue": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_issue_note": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_issue_time_stats": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_issues_statistics": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_job": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_job_artifact_file": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_job_token_scope": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_job_trace": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_label": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_latest_pipeline": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_merge_base": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_merge_request": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_merge_request_approval_state": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_merge_request_approvals": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_merge_request_changes": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_merge_request_draft_note": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_merge_request_merge_train": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_merge_request_note": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_merge_request_time_stats": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_merge_request_version": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_metadata": {"effect": "read", "unscoped": True},
    "gitlab.get_milestone": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_my_counts": {"effect": "read"},
    "gitlab.get_my_preferences": {"effect": "read"},
    "gitlab.get_namespace": {"effect": "read"},
    "gitlab.get_notification_settings": {"effect": "read"},
    "gitlab.get_package": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_pages_domain": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_pages_settings": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_personal_access_token": {"effect": "read"},
    "gitlab.get_pipeline": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_pipeline_schedule": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_pipeline_test_report": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_pipeline_test_report_summary": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_pipeline_variables": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_project_access_token": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_approval_rule": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_approval_settings": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_badge": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_project_dora_metrics": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_export_status": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_fetch_statistics": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_hook": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_project_import_status": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_member": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_notification_settings": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_push_rules": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_snippet": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_template": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_project_variable": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_protected_branch": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_protected_environment": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_protected_tag": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_pull_mirror": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_raw_file": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_registry_repository": {"effect": "read"},
    "gitlab.get_registry_tag": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_release": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_remote_mirror": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_resource_group": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.get_runner": {"effect": "read"},
    "gitlab.get_secure_file": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_snippet": {"effect": "read"},
    "gitlab.get_snippet_file": {"effect": "read"},
    "gitlab.get_tag": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_user": {"effect": "read"},
    "gitlab.get_user_status": {"effect": "read", "unscoped": True},
    "gitlab.get_vulnerability": {"effect": "read"},
    "gitlab.get_wiki_page": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.get_work_item": {"effect": "read", "scopes": {"namespace_path": "project"}},
    "gitlab.import_project_from_url": {
        "effect": "destructive",
        "scopes": {"namespace": "group"},
    },
    "gitlab.invite_to_group": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.invite_to_project": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.keep_job_artifacts": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.lint_ci_config": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_all_issues": {"effect": "read"},
    "gitlab.list_all_merge_requests": {"effect": "read"},
    "gitlab.list_award_emoji": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_billable_member_memberships": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_billable_members": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_board_lists": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_boards": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_branches": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_cluster_agent_tokens": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_cluster_agents": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_commit_comments": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_commit_discussions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_commit_merge_requests": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_commit_statuses": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_commits": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_container_protection_rules": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_contributors": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_deploy_keys": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_deploy_tokens": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_deployment_merge_requests": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_deployments": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_descendant_groups": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_environments": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_epic_board_lists": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_epic_boards": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_events": {"effect": "read"},
    "gitlab.list_feature_flag_user_lists": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_feature_flags": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_freeze_periods": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_group_access_requests": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_access_tokens": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_audit_events": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_badges": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_board_lists": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_boards": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_hooks": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_integrations": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_invitations": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_issues": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_iterations": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_labels": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_members": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_merge_requests": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_milestones": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_packages": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_projects": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_protected_branches": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_protected_environments": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_registry_repositories": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_releases": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_runners": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_shared_projects": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "gitlab.list_group_variables": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_group_wiki_pages": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_groups": {"effect": "read"},
    "gitlab.list_incident_timeline_events": {
        "effect": "read",
        "scopes": {"project_path": "project"},
    },
    "gitlab.list_integrations": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_issue_closed_by": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_issue_discussions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_issue_links": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_issue_notes": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_issue_participants": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_issue_related_merge_requests": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_issue_resource_events": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_issues": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_iterations": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_job_token_allowlist": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_job_token_group_allowlist": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_labels": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_member_roles": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_merge_request_approval_rules": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_closes_issues": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_commits": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_context_commits": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_dependencies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_diffs": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_discussions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_draft_notes": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_notes": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_participants": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_pipelines": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_resource_events": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_reviewers": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_status_checks": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_request_versions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_requests": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_merge_trains": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_milestone_issues": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_milestone_merge_requests": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_milestones": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_my_emails": {"effect": "read"},
    "gitlab.list_my_gpg_keys": {"effect": "read"},
    "gitlab.list_my_pages_domains": {"effect": "read"},
    "gitlab.list_my_ssh_keys": {"effect": "read"},
    "gitlab.list_namespaces": {"effect": "read"},
    "gitlab.list_note_award_emoji": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_package_files": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_package_pipelines": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_package_protection_rules": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_packages": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_pages_domains": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_pending_members": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_personal_access_tokens": {"effect": "read"},
    "gitlab.list_pipeline_bridges": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_pipeline_jobs": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_pipeline_schedules": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_pipeline_triggers": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_pipelines": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_project_access_requests": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_access_tokens": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_approval_rules": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_audit_events": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_badges": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_dependencies": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_events": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_forks": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_groups": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_hooks": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_invitations": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_jobs": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_project_languages": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_members": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_runners": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_snippet_discussions": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_snippet_notes": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_snippets": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_starrers": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_templates": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_transfer_locations": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_users": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_project_variables": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_projects": {"effect": "read"},
    "gitlab.list_protected_branches": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_protected_environments": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_protected_tags": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_public_snippets": {"effect": "read"},
    "gitlab.list_registry_repositories": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_registry_tags": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_release_links": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_releases": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_remote_mirrors": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_repository_tree": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_resource_group_upcoming_jobs": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_resource_groups": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_runner_jobs": {"effect": "read"},
    "gitlab.list_runner_managers": {"effect": "read"},
    "gitlab.list_runners": {"effect": "read"},
    "gitlab.list_secure_files": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_snippets": {"effect": "read"},
    "gitlab.list_status_checks": {
        "effect": "read",
        "scopes": {"project_id": "project"},
    },
    "gitlab.list_subgroups": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.list_tags": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_todos": {"effect": "read"},
    "gitlab.list_topics": {"effect": "read", "unscoped": True},
    "gitlab.list_user_deploy_keys": {"effect": "read"},
    "gitlab.list_user_events": {"effect": "read"},
    "gitlab.list_user_followers": {"effect": "read"},
    "gitlab.list_user_following": {"effect": "read"},
    "gitlab.list_user_gpg_keys": {"effect": "read"},
    "gitlab.list_user_projects": {"effect": "read"},
    "gitlab.list_user_ssh_keys": {"effect": "read"},
    "gitlab.list_users": {"effect": "read"},
    "gitlab.list_vulnerabilities": {
        "effect": "read",
        "scopes": {"namespace_path": "project"},
    },
    "gitlab.list_wiki_pages": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.list_work_item_notes": {"effect": "read"},
    "gitlab.list_work_item_types": {
        "effect": "read",
        "scopes": {"namespace_path": "project"},
    },
    "gitlab.list_work_items": {
        "effect": "read",
        "scopes": {"namespace_path": "project"},
    },
    "gitlab.mark_all_todos_done": {"effect": "write"},
    "gitlab.mark_todo_done": {"effect": "write"},
    "gitlab.merge_merge_request": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.move_issue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.play_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.play_pipeline_schedule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.promote_project_label": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.promote_project_milestone": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.protect_branch": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.protect_environment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.protect_group_branch": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.protect_group_environment": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.protect_tag": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.publish_merge_request_draft_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.publish_merge_request_draft_notes": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.purge_dependency_proxy_cache": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.rebase_merge_request": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.register_cluster_agent": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.reject_deployment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.remove_billable_member": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.remove_group_member": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.remove_job_token_allowlist_group": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.remove_job_token_allowlist_project": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.remove_merge_request_context_commits": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.remove_project_member": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.render_markdown": {"effect": "read", "scopes": {"project": "project"}},
    "gitlab.reorder_issue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.reply_to_issue_discussion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.reply_to_merge_request_discussion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.request_group_access": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.request_project_access": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.reset_issue_spent_time": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.reset_issue_time_estimate": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.reset_merge_request_approvals": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.reset_merge_request_spent_time": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.reset_merge_request_time_estimate": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.resolve_merge_request_discussion": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.restore_group": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.restore_project": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.retry_job": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.retry_merge_request_status_check": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.retry_pipeline": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.revert_commit": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.revoke_cluster_agent_token": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.revoke_deploy_token": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.revoke_group_access_token": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.revoke_personal_access_token": {"effect": "destructive"},
    "gitlab.revoke_project_access_token": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.schedule_group_export": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.schedule_project_export": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.search_global": {"effect": "read"},
    "gitlab.search_group": {"effect": "read", "scopes": {"group_id": "group"}},
    "gitlab.search_project": {"effect": "read", "scopes": {"project_id": "project"}},
    "gitlab.set_commit_status": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_discord_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_emails_on_push_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_google_chat_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_group_discord_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_group_emails_on_push_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_group_google_chat_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_group_jira_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_group_mattermost_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_group_microsoft_teams_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_group_pipelines_email_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_group_push_rules": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.set_group_slack_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_group_webex_teams_integration": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.set_issue_time_estimate": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_jira_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_mattermost_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_merge_request_time_estimate": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_microsoft_teams_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_pipelines_email_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_project_push_rules": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_slack_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.set_user_status": {"effect": "write"},
    "gitlab.set_vulnerability_state": {"effect": "write"},
    "gitlab.set_webex_teams_integration": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.share_group_with_group": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.share_project_with_group": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.star_project": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.start_housekeeping": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.start_pull_mirror": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.stop_environment": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.stop_stale_environments": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.subscribe_issue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.subscribe_label": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.subscribe_merge_request": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.sync_remote_mirror": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.take_pipeline_schedule_ownership": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.test_group_hook": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.test_project_hook": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.transfer_group": {"effect": "destructive", "scopes": {"group_id": "group"}},
    "gitlab.transfer_project": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unapprove_merge_request": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unarchive_project": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unfollow_user": {"effect": "write"},
    "gitlab.unprotect_branch": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unprotect_environment": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unprotect_group_branch": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.unprotect_group_environment": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.unprotect_tag": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unpublish_pages": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unshare_group_with_group": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "gitlab.unshare_project_with_group": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unstar_project": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.unsubscribe_issue": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unsubscribe_label": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.unsubscribe_merge_request": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_board": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.update_board_list": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_container_protection_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_deploy_key": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_deployment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_environment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_error_tracking_settings": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_feature_flag": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_feature_flag_user_list": {
        "effect": "destructive",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_freeze_period": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_group": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.update_group_badge": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.update_group_board": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.update_group_board_list": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.update_group_hook": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.update_group_invitation": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.update_group_label": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.update_group_member": {"effect": "write", "scopes": {"group_id": "group"}},
    "gitlab.update_group_milestone": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.update_group_notification_settings": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.update_group_protected_branch": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.update_group_protected_environment": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.update_group_variable": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.update_group_wiki_page": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "gitlab.update_issue": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.update_issue_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_job_token_scope": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_label": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.update_merge_request": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_merge_request_approval_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_merge_request_draft_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_merge_request_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_milestone": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.update_my_preferences": {"effect": "write"},
    "gitlab.update_notification_settings": {"effect": "write"},
    "gitlab.update_package_protection_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_pages_domain": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_pipeline_metadata": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_pipeline_schedule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_pipeline_schedule_variable": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.update_project_approval_rule": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_approval_settings": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_badge": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_hook": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_invitation": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_member": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_notification_settings": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_snippet": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_snippet_note": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_project_variable": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_protected_branch": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_protected_environment": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_release": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.update_release_link": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_remote_mirror": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_resource_group": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_runner": {"effect": "write"},
    "gitlab.update_snippet": {"effect": "write"},
    "gitlab.update_status_check": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
    "gitlab.update_submodule": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.update_wiki_page": {"effect": "write", "scopes": {"project_id": "project"}},
    "gitlab.update_work_item": {"effect": "write"},
    "gitlab.verify_pages_domain": {
        "effect": "write",
        "scopes": {"project_id": "project"},
    },
}
