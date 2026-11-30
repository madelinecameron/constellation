"""Effect and scope annotations for the ClickUp capabilities."""

SCOPE_ROLES = [
    {
        "name": "workspace",
        "label": "ClickUp workspace",
        "description": "Workspace (team) ID the call acts in",
        "case_insensitive": False,
    },
    {
        "name": "space",
        "label": "ClickUp space",
        "description": "Space ID within the workspace",
        "case_insensitive": False,
    },
    {
        "name": "folder",
        "label": "ClickUp folder",
        "description": "Folder ID within a space",
        "case_insensitive": False,
    },
    {
        "name": "list",
        "label": "ClickUp list",
        "description": "List ID the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "channel",
        "label": "ClickUp chat channel",
        "description": "Chat channel ID the call acts in",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "clickup.add_assignee": {"effect": "write"},
    "clickup.add_chat_message_reaction": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.add_comment": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.add_comment_reply": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.add_dependency": {"effect": "write"},
    "clickup.add_guest_to_folder": {
        "effect": "write",
        "scopes": {"team_id": "workspace", "space_id": "space", "folder_id": "folder"},
    },
    "clickup.add_guest_to_list": {
        "effect": "write",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "folder_id": "folder",
            "list_id": "list",
        },
    },
    "clickup.add_guest_to_task": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.add_list_comment": {"effect": "write", "scopes": {"list_id": "list"}},
    "clickup.add_tag_to_task": {"effect": "write"},
    "clickup.add_task_link": {"effect": "write"},
    "clickup.add_task_to_list": {
        "effect": "write",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "folder_id": "folder",
            "list_id": "list",
        },
    },
    "clickup.add_time_entry_tags": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.add_view_comment": {"effect": "write"},
    "clickup.add_watcher": {"effect": "write"},
    "clickup.create_attachment": {"effect": "write"},
    "clickup.create_chat_channel": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.create_checklist": {"effect": "write"},
    "clickup.create_checklist_item": {"effect": "write"},
    "clickup.create_direct_message": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.create_doc": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.create_doc_page": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.create_folder": {"effect": "write", "scopes": {"space_id": "space"}},
    "clickup.create_folder_from_template": {
        "effect": "write",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "parent_folder_id": "folder",
        },
    },
    "clickup.create_folderless_list": {
        "effect": "write",
        "scopes": {"space_id": "space"},
    },
    "clickup.create_goal": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.create_key_result": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.create_list": {"effect": "write", "scopes": {"folder_id": "folder"}},
    "clickup.create_list_from_template": {
        "effect": "write",
        "scopes": {"team_id": "workspace", "space_id": "space", "folder_id": "folder"},
    },
    "clickup.create_location_chat_channel": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.create_space": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.create_space_tag": {"effect": "write", "scopes": {"space_id": "space"}},
    "clickup.create_task": {
        "effect": "write",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "folder_id": "folder",
            "list_id": "list",
        },
    },
    "clickup.create_task_from_template": {
        "effect": "write",
        "scopes": {
            "space_id": "space",
            "folder_id": "folder",
            "team_id": "workspace",
            "list_id": "list",
        },
    },
    "clickup.create_time_entry": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.create_user_group": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.create_view": {"effect": "write"},
    "clickup.create_webhook": {
        "effect": "write",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "folder_id": "folder",
            "list_id": "list",
        },
    },
    "clickup.delete_chat_channel": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace", "channel_id": "channel"},
    },
    "clickup.delete_chat_message": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.delete_chat_message_reaction": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.delete_checklist": {"effect": "destructive"},
    "clickup.delete_checklist_item": {"effect": "destructive"},
    "clickup.delete_comment": {"effect": "destructive"},
    "clickup.delete_dependency": {"effect": "destructive"},
    "clickup.delete_folder": {
        "effect": "destructive",
        "scopes": {"folder_id": "folder"},
    },
    "clickup.delete_goal": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.delete_key_result": {"effect": "destructive"},
    "clickup.delete_list": {"effect": "destructive", "scopes": {"list_id": "list"}},
    "clickup.delete_space": {"effect": "destructive", "scopes": {"space_id": "space"}},
    "clickup.delete_space_tag": {
        "effect": "destructive",
        "scopes": {"space_id": "space"},
    },
    "clickup.delete_task": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.delete_task_link": {"effect": "destructive"},
    "clickup.delete_time_entry": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.delete_user_group": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.delete_view": {"effect": "destructive"},
    "clickup.delete_webhook": {"effect": "destructive"},
    "clickup.edit_space_tag": {"effect": "write", "scopes": {"space_id": "space"}},
    "clickup.get_authorized_user": {"effect": "read", "unscoped": True},
    "clickup.get_bulk_time_in_status": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.get_chat_channel": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "channel_id": "channel"},
    },
    "clickup.get_doc": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.get_doc_page": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.get_doc_page_listing": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.get_folder": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "space_id": "space", "folder_id": "folder"},
    },
    "clickup.get_goal": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.get_guest": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.get_list": {
        "effect": "read",
        "scopes": {
            "team_id": "workspace",
            "folder_id": "folder",
            "space_id": "space",
            "list_id": "list",
        },
    },
    "clickup.get_running_time_entry": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.get_shared_hierarchy": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.get_space": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "space_id": "space"},
    },
    "clickup.get_task": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.get_task_time_in_status": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.get_time_entry": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.get_time_entry_history": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.get_view": {"effect": "read"},
    "clickup.get_workspace_plan": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.get_workspace_seats": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.get_workspace_user": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.invite_guest": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.invite_workspace_user": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_accessible_custom_fields": {
        "effect": "read",
        "scopes": {"list_id": "list"},
    },
    "clickup.list_attachments": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.list_chat_channel_followers": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "channel_id": "channel"},
    },
    "clickup.list_chat_channel_members": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "channel_id": "channel"},
    },
    "clickup.list_chat_channels": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_chat_message_reactions": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_chat_message_replies": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_chat_message_tagged_users": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_chat_messages": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "channel_id": "channel"},
    },
    "clickup.list_checklists": {"effect": "read"},
    "clickup.list_comment_replies": {"effect": "read"},
    "clickup.list_comments": {"effect": "read"},
    "clickup.list_custom_roles": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.list_custom_task_types": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_doc_pages": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.list_filtered_team_tasks": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_folder_custom_fields": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "space_id": "space", "folder_id": "folder"},
    },
    "clickup.list_folder_templates": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_folders": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "space_id": "space"},
    },
    "clickup.list_goals": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.list_list_comments": {"effect": "read", "scopes": {"list_id": "list"}},
    "clickup.list_list_members": {
        "effect": "read",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "folder_id": "folder",
            "list_id": "list",
        },
    },
    "clickup.list_list_templates": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_lists": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "space_id": "space", "folder_id": "folder"},
    },
    "clickup.list_post_subtypes": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_space_custom_fields": {
        "effect": "read",
        "scopes": {"team_id": "workspace", "space_id": "space"},
    },
    "clickup.list_space_tags": {"effect": "read", "scopes": {"space_id": "space"}},
    "clickup.list_spaces": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.list_task_members": {"effect": "read"},
    "clickup.list_task_templates": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_tasks": {
        "effect": "read",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "folder_id": "folder",
            "list_id": "list",
        },
    },
    "clickup.list_time_entries": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.list_time_entry_tags": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_user_groups": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.list_view_comments": {"effect": "read"},
    "clickup.list_view_tasks": {"effect": "read"},
    "clickup.list_views": {"effect": "read"},
    "clickup.list_webhooks": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.list_workspace_custom_fields": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_workspace_members": {
        "effect": "read",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.list_workspaces": {"effect": "read", "unscoped": True},
    "clickup.merge_tasks": {"effect": "destructive"},
    "clickup.move_folder": {
        "effect": "write",
        "scopes": {
            "team_id": "workspace",
            "folder_id": "folder",
            "space_id": "space",
            "parent_folder_id": "folder",
        },
    },
    "clickup.move_task_home_list": {
        "effect": "write",
        "scopes": {
            "space_id": "space",
            "folder_id": "folder",
            "team_id": "workspace",
            "list_id": "list",
        },
    },
    "clickup.query_audit_logs": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.remove_assignee": {"effect": "destructive"},
    "clickup.remove_custom_field_value": {"effect": "destructive"},
    "clickup.remove_guest": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.remove_guest_from_folder": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace", "space_id": "space", "folder_id": "folder"},
    },
    "clickup.remove_guest_from_list": {
        "effect": "destructive",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "folder_id": "folder",
            "list_id": "list",
        },
    },
    "clickup.remove_guest_from_task": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.remove_tag_from_task": {"effect": "destructive"},
    "clickup.remove_task_from_list": {
        "effect": "destructive",
        "scopes": {
            "team_id": "workspace",
            "space_id": "space",
            "folder_id": "folder",
            "list_id": "list",
        },
    },
    "clickup.remove_time_entry_tags": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.remove_watcher": {"effect": "destructive"},
    "clickup.remove_workspace_user": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.rename_time_entry_tag": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.replace_time_estimates_by_user": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.search_docs": {"effect": "read", "scopes": {"team_id": "workspace"}},
    "clickup.send_chat_message": {
        "effect": "write",
        "scopes": {"team_id": "workspace", "channel_id": "channel"},
    },
    "clickup.send_chat_reply": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.set_custom_field_value": {"effect": "write"},
    "clickup.start_time_entry": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.stop_time_entry": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.update_chat_channel": {
        "effect": "write",
        "scopes": {"team_id": "workspace", "channel_id": "channel"},
    },
    "clickup.update_chat_message": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.update_checklist": {"effect": "write"},
    "clickup.update_checklist_item": {"effect": "write"},
    "clickup.update_comment": {"effect": "write"},
    "clickup.update_doc_page": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.update_folder": {"effect": "write", "scopes": {"folder_id": "folder"}},
    "clickup.update_goal": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.update_guest": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.update_key_result": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.update_list": {"effect": "write", "scopes": {"list_id": "list"}},
    "clickup.update_object_access": {
        "effect": "destructive",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.update_space": {"effect": "write", "scopes": {"space_id": "space"}},
    "clickup.update_task": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.update_time_entry": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.update_time_estimates_by_user": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.update_user_group": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.update_view": {"effect": "write"},
    "clickup.update_webhook": {"effect": "write", "scopes": {"team_id": "workspace"}},
    "clickup.update_workspace_user": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
    "clickup.upload_attachment": {
        "effect": "write",
        "scopes": {"team_id": "workspace"},
    },
}
