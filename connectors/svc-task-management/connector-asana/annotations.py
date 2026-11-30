"""Effect and scope annotations for the Asana capabilities."""

SCOPE_ROLES = [
    {
        "name": "workspace",
        "label": "Asana workspace",
        "description": "Workspace or organization the call acts in",
        "case_insensitive": False,
    },
    {
        "name": "project",
        "label": "Asana project",
        "description": "Project within the workspace the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "asana.add_comment": {"effect": "write"},
    "asana.add_custom_field_to_goal": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_custom_field_to_portfolio": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_custom_field_to_project": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.add_custom_field_to_table": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_dependencies": {"effect": "write"},
    "asana.add_dependents": {"effect": "write"},
    "asana.add_followers": {"effect": "write"},
    "asana.add_goal_comment": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_goal_followers": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_goal_supporting_relationship": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_portfolio_item": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_portfolio_members": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_project": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.add_project_followers": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.add_project_members": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.add_record_comment": {"effect": "write"},
    "asana.add_tag_to_task": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_user_to_team": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.add_user_to_workspace": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.approve_access_request": {"effect": "write"},
    "asana.complete_task": {"effect": "write"},
    "asana.create_access_request": {"effect": "write"},
    "asana.create_allocation": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.create_attachment": {"effect": "write"},
    "asana.create_budget": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.create_custom_field": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_enum_option": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_goal": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.create_graph_export": {"effect": "write"},
    "asana.create_membership": {"effect": "write"},
    "asana.create_ooo_entry": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_portfolio": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_project": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_project_brief": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.create_rate": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.create_record": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_resource_export": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_role": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.create_section": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.create_status_update": {"effect": "write"},
    "asana.create_subtask": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_table": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.create_tag": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.create_task": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.create_team": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.create_time_tracking_category": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_time_tracking_entry": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_timesheet_approval_status": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.create_webhook": {"effect": "write"},
    "asana.delete_allocation": {"effect": "destructive"},
    "asana.delete_attachment": {"effect": "destructive"},
    "asana.delete_budget": {"effect": "destructive"},
    "asana.delete_custom_field": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.delete_goal": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.delete_membership": {"effect": "destructive"},
    "asana.delete_ooo_entry": {"effect": "destructive"},
    "asana.delete_portfolio": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.delete_project": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.delete_project_brief": {"effect": "destructive"},
    "asana.delete_project_template": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.delete_rate": {"effect": "destructive"},
    "asana.delete_record": {"effect": "destructive"},
    "asana.delete_role": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.delete_section": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.delete_status_update": {"effect": "destructive"},
    "asana.delete_story": {"effect": "destructive"},
    "asana.delete_table": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.delete_tag": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.delete_task": {"effect": "destructive"},
    "asana.delete_task_template": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.delete_time_tracking_category": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.delete_time_tracking_entry": {"effect": "destructive"},
    "asana.delete_webhook": {"effect": "destructive"},
    "asana.duplicate_portfolio": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.duplicate_project": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.duplicate_task": {"effect": "write"},
    "asana.get_agent": {"effect": "read"},
    "asana.get_allocation": {"effect": "read"},
    "asana.get_attachment": {"effect": "read"},
    "asana.get_budget": {"effect": "read"},
    "asana.get_custom_field": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.get_custom_type": {"effect": "read"},
    "asana.get_events": {"effect": "read"},
    "asana.get_goal": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_goal_relationship": {"effect": "read"},
    "asana.get_job": {"effect": "read"},
    "asana.get_me": {"effect": "read", "unscoped": True},
    "asana.get_membership": {"effect": "read"},
    "asana.get_ooo_entry": {"effect": "read"},
    "asana.get_portfolio": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_portfolio_membership": {"effect": "read"},
    "asana.get_project": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.get_project_brief": {"effect": "read"},
    "asana.get_project_membership": {"effect": "read"},
    "asana.get_project_portfolio_setting": {"effect": "read"},
    "asana.get_project_task_counts": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.get_project_template": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.get_rate": {"effect": "read"},
    "asana.get_record": {"effect": "read"},
    "asana.get_role": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_section": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.get_status_update": {"effect": "read"},
    "asana.get_story": {"effect": "read"},
    "asana.get_table": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_tag": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_task": {"effect": "read"},
    "asana.get_task_by_custom_id": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.get_task_template": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.get_team": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_team_membership": {"effect": "read"},
    "asana.get_time_period": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.get_time_tracking_category": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.get_time_tracking_entry": {"effect": "read"},
    "asana.get_timesheet_approval_status": {"effect": "read"},
    "asana.get_user": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_user_task_list": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.get_webhook": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_workspace": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.get_workspace_events": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.get_workspace_membership": {"effect": "read"},
    "asana.insert_enum_option": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.insert_section": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.instantiate_project_template": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.instantiate_task_template": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_access_requests": {"effect": "read"},
    "asana.list_agents": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_allocations": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_attachments": {"effect": "read"},
    "asana.list_budgets": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_custom_fields": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_custom_types": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_dependencies": {"effect": "read"},
    "asana.list_dependents": {"effect": "read"},
    "asana.list_goal_custom_field_settings": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_goal_relationships": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_goal_stories": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_goals": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_memberships": {"effect": "read"},
    "asana.list_notifications": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_ooo_entries": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_parent_goals": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_portfolio_custom_field_settings": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_portfolio_items": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_portfolio_memberships": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_portfolios": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_project_custom_field_settings": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_project_memberships": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_project_portfolio_settings": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_project_templates": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_projects": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_rates": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_reactions": {"effect": "read"},
    "asana.list_record_stories": {"effect": "read"},
    "asana.list_records": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_roles": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_sections": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_status_updates": {"effect": "read"},
    "asana.list_stories": {"effect": "read"},
    "asana.list_subtasks": {"effect": "read"},
    "asana.list_table_custom_field_settings": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_tables": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_tags": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_task_projects": {"effect": "read"},
    "asana.list_task_tags": {"effect": "read"},
    "asana.list_task_templates": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_tasks": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.list_team_custom_field_settings": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_team_memberships": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_teams": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_time_periods": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_time_tracking_categories": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_time_tracking_category_entries": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_time_tracking_entries": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_timesheet_approval_statuses": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_user_favorites": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_user_teams": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_users": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_webhooks": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.list_workspace_memberships": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.list_workspaces": {"effect": "read", "unscoped": True},
    "asana.mark_notifications_read": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.mark_notifications_unread": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.move_task_to_section": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.reject_access_request": {"effect": "destructive"},
    "asana.remove_custom_field_from_goal": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_custom_field_from_portfolio": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_custom_field_from_project": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.remove_custom_field_from_table": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_dependencies": {"effect": "destructive"},
    "asana.remove_dependents": {"effect": "destructive"},
    "asana.remove_followers": {"effect": "destructive"},
    "asana.remove_goal_followers": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_goal_supporting_relationship": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_portfolio_item": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_portfolio_members": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_project": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.remove_project_followers": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.remove_project_members": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.remove_tag_from_task": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_user_from_team": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.remove_user_from_workspace": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.rollup_project_dates": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.rollup_task_dates": {"effect": "destructive"},
    "asana.save_project_as_template": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.search_projects": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.search_records": {
        "effect": "read",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.search_tasks": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.set_goal_metric": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.set_parent": {"effect": "write"},
    "asana.trigger_rule": {"effect": "write"},
    "asana.typeahead": {"effect": "read", "scopes": {"workspace_gid": "workspace"}},
    "asana.update_allocation": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.update_budget": {"effect": "write"},
    "asana.update_custom_field": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.update_enum_option": {"effect": "write"},
    "asana.update_goal": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.update_goal_metric_value": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.update_goal_relationship": {"effect": "write"},
    "asana.update_membership": {"effect": "write"},
    "asana.update_ooo_entry": {"effect": "write"},
    "asana.update_portfolio": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.update_project": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.update_project_brief": {"effect": "write"},
    "asana.update_project_portfolio_setting": {"effect": "write"},
    "asana.update_rate": {"effect": "write"},
    "asana.update_record": {"effect": "write"},
    "asana.update_role": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.update_section": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace", "project_gid": "project"},
    },
    "asana.update_story": {"effect": "write"},
    "asana.update_table": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.update_tag": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.update_task": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.update_team": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.update_time_tracking_category": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.update_time_tracking_entry": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.update_timesheet_approval_status": {"effect": "write"},
    "asana.update_user": {"effect": "write", "scopes": {"workspace_gid": "workspace"}},
    "asana.update_webhook": {
        "effect": "destructive",
        "scopes": {"workspace_gid": "workspace"},
    },
    "asana.update_workspace": {
        "effect": "write",
        "scopes": {"workspace_gid": "workspace"},
    },
}
