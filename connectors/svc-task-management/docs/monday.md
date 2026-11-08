# monday.com Connector Spec

**Provider ID:** `monday`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Manage monday.com boards, items, groups, subitems, and updates (comments). List boards, fetch board structure (groups, columns), list/get/create/update/delete items, and read/write updates on items. Column values are free-form per column type.

## Provider config

```go
"monday": {
    ID:          "monday",
    DisplayName: "monday.com",
    Description: "Manage monday.com boards, items, and updates",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "access_token",
            Label:    "API Token",
            HelpText: "Generate a personal API token from Profile (avatar) > Developers > My Access Tokens. The Monday OAuth flow is on the paid Enterprise tier only; personal API tokens work on every plan.",
            DocURL:   "https://developer.monday.com/api-reference/docs/authentication",
        },
    },
},
```

## Auth setup (operator notes)

No platform OAuth setup. The user generates a Personal API Token at <https://developer.monday.com/api-reference/docs/authentication>:

1. In monday.com, click avatar > Developers > "My Access Tokens".
2. Copy the token and paste it into the Connect modal.
3. The token inherits the user's monday.com permissions across all boards they can access.

OAuth on monday is Enterprise-tier-only; PAT is the universal path.

## Capabilities

API URL: `https://api.monday.com/v2` (GraphQL). The adapter constructs every query/mutation server-side.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `monday.get_me` | Return the authenticated user (verify probe) | — | — | no |
| `monday.list_users` | List users in the account | — | limit, ids, kind | no |
| `monday.list_teams` | List teams in the account | — | ids | no |
| `monday.list_workspaces` | List workspaces | — | limit, ids, kind | no |
| `monday.list_boards` | List boards the user can access (limit 1-100) | — | limit, page, ids, workspace_ids, state, board_kind, order_by | no |
| `monday.get_board` | Board detail including groups and columns | — | board_id* | no |
| `monday.create_board` | Create a board in a workspace | — | board_name*, board_kind, workspace_id, template_id | yes |
| `monday.archive_board` | Archive a board (soft delete) | — | board_id* | yes |
| `monday.duplicate_board` | Duplicate a board | — | board_id*, board_name, duplicate_type | yes |
| `monday.list_columns` | List columns on a board (delegates to get_board projection) | — | board_id* | no |
| `monday.create_column` | Add a new column to a board | — | board_id*, title*, column_type*, defaults | yes |
| `monday.list_groups` | List groups on a board | — | board_id*, ids | no |
| `monday.create_group` | Create a group on a board | — | board_id*, group_name*, color | yes |
| `monday.delete_group` | Delete a group from a board | — | board_id*, group_id*, confirm | yes |
| `monday.duplicate_group` | Duplicate a group within a board | — | board_id*, group_id*, add_to_top, group_title | yes |
| `monday.list_items` | List items (tasks) on a board with column values (limit 1-500); returns `cursor` for the next page; `page` is ignored | — | board_id*, limit, page, cursor, query_params | no |
| `monday.list_items_by_column_values` | Filter items by column values | — | board_id*, column_id*, column_value* | no |
| `monday.get_item` | Item detail including subitems and recent updates | — | item_id* | no |
| `monday.create_item` | Create item: name, group, column_values | — | board_id*, item_name*, group_id, column_values, create_labels_if_missing, relative_to, position_relative_method, idempotency_key | yes |
| `monday.update_item` | Update column values on an existing item | — | item_id*, board_id*, column_values* | yes |
| `monday.delete_item` | Delete an item | — | item_id*, confirm | yes |
| `monday.archive_item` | Archive an item (soft delete) | — | item_id* | yes |
| `monday.move_item_to_group` | Move an item to another group on the same board | — | item_id*, group_id* | yes |
| `monday.move_item_to_board` | Move an item to a different board | — | item_id*, board_id*, group_id*, columns_mapping | yes |
| `monday.list_subitems` | List subitems of an item | — | item_id* | no |
| `monday.create_subitem` | Create a subitem under a parent item | — | parent_item_id*, item_name*, column_values | yes |
| `monday.list_updates` | List updates (comments) on an item | — | item_id*, limit, page | no |
| `monday.create_update` | Add an update (supports HTML) to an item, or a reply with parent_id | — | item_id*, body*, parent_id, idempotency_key | yes |
| `monday.delete_update` | Delete an update | — | update_id*, confirm | yes |
| `monday.like_update` | Like an update | — | update_id* | yes |
| `monday.create_notification` | Send a bell-icon notification to a user | — | user_id*, target_id*, target_type*, text* | yes |
| `monday.list_tags` | List account-level tags | — | ids | no |
| `monday.list_webhooks` | List webhooks on a board | — | board_id* | no |
| `monday.create_webhook` | Subscribe a webhook to a board event | — | board_id*, url*, event*, config | yes |
| `monday.delete_webhook` | Unsubscribe a webhook | — | webhook_id*, confirm | yes |
| `monday.get_account` | Get the account's details, plan, and products | — | — | no |
| `monday.invite_users` | Invite users to the account by email (admin only) | — | emails*, user_role, product, idempotency_key | yes |
| `monday.activate_users` | Activate or reactivate users (admin only) | — | user_ids* | yes |
| `monday.deactivate_users` | Deactivate users in the account (admin only) | — | user_ids* | yes |
| `monday.update_users_role` | Change users' account role to a default or custom role (admin only) | — | user_ids*, new_role, role_id | yes |
| `monday.update_users` | Update profile attributes for one or more users | — | user_updates* | yes |
| `monday.update_users_email_domain` | Move users to a new email domain (admin only) | — | new_domain*, user_ids* | yes |
| `monday.clear_users_department` | Remove users from their department | — | user_ids* | yes |
| `monday.create_team` | Create a team | — | name*, subscriber_ids, parent_team_id, is_guest_team, allow_empty_team, idempotency_key | yes |
| `monday.delete_team` | Delete a team | — | team_id* | yes |
| `monday.add_users_to_team` | Add users to a team | — | team_id*, user_ids* | yes |
| `monday.remove_users_from_team` | Remove users from a team | — | team_id*, user_ids* | yes |
| `monday.assign_team_owners` | Make users owners of a team | — | team_id*, user_ids* | yes |
| `monday.remove_team_owners` | Remove owner rights from team owners | — | team_id*, user_ids* | yes |
| `monday.create_workspace` | Create a workspace | — | name*, kind, description, account_product_id, idempotency_key | yes |
| `monday.update_workspace` | Rename a workspace or change its description or kind | — | workspace_id*, name, description, kind | yes |
| `monday.delete_workspace` | Delete a workspace and everything in it | — | workspace_id* | yes |
| `monday.add_users_to_workspace` | Add users to a workspace as subscribers or owners | — | workspace_id*, user_ids*, kind | yes |
| `monday.delete_users_from_workspace` | Remove users from a workspace | — | workspace_id*, user_ids* | yes |
| `monday.add_teams_to_workspace` | Add teams to a workspace as subscribers or owners | — | workspace_id*, team_ids*, kind | yes |
| `monday.delete_teams_from_workspace` | Remove teams from a workspace | — | workspace_id*, team_ids* | yes |
| `monday.list_folders` | List folders, optionally within specific workspaces | — | workspace_ids, ids, limit, page | no |
| `monday.create_folder` | Create a folder in a workspace | — | name*, workspace_id, parent_folder_id, color, idempotency_key | yes |
| `monday.update_folder` | Rename, recolor, or move a folder | — | folder_id*, name, color, parent_folder_id, workspace_id | yes |
| `monday.delete_folder` | Delete a folder and all of its contents | — | folder_id* | yes |
| `monday.update_board` | Update a board's name, description, or communication value | — | board_id*, board_attribute*, new_value* | yes |
| `monday.delete_board` | Permanently delete a board | — | board_id* | yes |
| `monday.change_board_kind` | Make a board public, private, or shareable | — | board_id*, kind* | yes |
| `monday.set_board_permission` | Set the default role for members of a board | — | board_id*, basic_role_name* | yes |
| `monday.update_users_board_role` | Change the board role of users already on the board | — | board_id*, user_ids*, role_name* | yes |
| `monday.update_teams_board_role` | Change the board role of teams already on the board | — | board_id*, team_ids*, role_name* | yes |
| `monday.add_users_to_board` | Subscribe users to a board as subscribers or owners | — | board_id*, user_ids*, kind | yes |
| `monday.delete_subscribers_from_board` | Remove users from a board | — | board_id*, user_ids* | yes |
| `monday.add_teams_to_board` | Subscribe teams to a board as subscribers or owners | — | board_id*, team_ids*, kind | yes |
| `monday.delete_teams_from_board` | Remove teams from a board | — | board_id*, team_ids* | yes |
| `monday.list_board_activity_logs` | List a board's activity log events, newest first | — | board_id*, from, to, user_ids, item_ids, group_ids, column_ids, limit, page | no |
| `monday.list_views` | List the views on a board | — | board_id*, type | no |
| `monday.create_view` | Create a board view | — | board_id*, type*, name, filter, settings, tags, filter_user_id, filter_team_id, idempotency_key | yes |
| `monday.update_view` | Update a board view's name, filters, or settings | — | board_id*, view_id*, type*, name, filter, settings, tags, filter_user_id, filter_team_id | yes |
| `monday.delete_view` | Delete a board view | — | board_id*, view_id* | yes |
| `monday.duplicate_view` | Duplicate a board view | — | board_id*, view_id* | yes |
| `monday.restore_view` | Restore a deleted board view | — | board_id*, view_id* | yes |
| `monday.change_column_value` | Set one column value on an item using the column type's JSON format | — | board_id*, item_id*, column_id*, value*, create_labels_if_missing | yes |
| `monday.change_simple_column_value` | Set one column value on an item from a plain string | — | board_id*, item_id*, column_id*, value, create_labels_if_missing | yes |
| `monday.change_column_title` | Rename a column | — | board_id*, column_id*, title* | yes |
| `monday.change_column_metadata` | Change a column's title or description | — | board_id*, column_id*, column_property*, value | yes |
| `monday.update_column` | Update a column's title, description, width, or settings | — | board_id*, column_id*, column_type*, revision*, title, description, width, settings | yes |
| `monday.delete_column` | Delete a column and its values | — | board_id*, column_id* | yes |
| `monday.update_group` | Change a group's title, color, or position | — | board_id*, group_id*, group_attribute*, new_value* | yes |
| `monday.archive_group` | Archive a group and all of its items | — | board_id*, group_id* | yes |
| `monday.list_items_by_ids` | Get several items by ID across boards | — | ids*, exclude_nonactive | no |
| `monday.duplicate_item` | Duplicate an item and its subitems | — | board_id*, item_id*, with_updates, idempotency_key | yes |
| `monday.change_item_position` | Move an item relative to another item or to the top or bottom of a group | — | item_id*, relative_to, position_relative_method, group_id, group_top | yes |
| `monday.clear_item_updates` | Delete all updates, replies, and likes on an item | — | item_id* | yes |
| `monday.set_item_description` | Replace an item's description with markdown content | — | item_id*, markdown* | yes |
| `monday.list_assets` | Get files (assets) by ID with download links | — | ids* | no |
| `monday.list_board_updates` | List updates across the account or on one board, newest first | — | board_id, ids, from_date, to_date, board_updates_only, limit, page | no |
| `monday.list_replies` | List replies to updates on boards | — | board_ids*, created_at_from, created_at_to, limit, page | no |
| `monday.edit_update` | Replace the body of an update | — | update_id*, body* | yes |
| `monday.unlike_update` | Remove your like from an update | — | update_id* | yes |
| `monday.pin_update` | Pin an update to the top of its item | — | update_id*, item_id | yes |
| `monday.unpin_update` | Unpin an update from the top of its item | — | update_id*, item_id | yes |
| `monday.list_notifications` | List the authenticated user's notifications | — | unread_only, since, cursor, limit | no |
| `monday.create_or_get_tag` | Create a tag, or return it if it already exists | — | tag_name*, board_id | yes |
| `monday.list_docs` | List monday docs | — | workspace_ids, ids, object_ids, order_by, limit, page | no |
| `monday.create_doc` | Create a doc in a workspace, or in an item's doc column | — | workspace_id, name, kind, item_id, column_id, idempotency_key | yes |
| `monday.delete_doc` | Delete a doc | — | doc_id* | yes |
| `monday.duplicate_doc` | Duplicate a doc | — | doc_id*, duplicate_type, idempotency_key | yes |
| `monday.update_doc_name` | Rename a doc | — | doc_id*, name* | yes |
| `monday.add_doc_markdown` | Append markdown content to a doc as blocks | — | doc_id*, markdown*, after_block_id, idempotency_key | yes |
| `monday.import_doc_from_html` | Create a doc in a workspace from HTML | — | workspace_id*, html*, title, folder_id, kind, idempotency_key | yes |
| `monday.export_doc_markdown` | Export a doc, or some of its blocks, as markdown | — | doc_id*, block_ids | no |
| `monday.get_doc_version_history` | List a doc's restore points (5 minute snapshots) | — | object_id*, since, until | no |
| `monday.list_doc_blocks` | List the content blocks of a doc | — | doc_id*, limit, page | no |
| `monday.create_doc_block` | Add a content block to a doc | — | doc_id*, type*, content*, after_block_id, parent_block_id, idempotency_key | yes |
| `monday.update_doc_block` | Replace a doc block's content | — | block_id*, content* | yes |
| `monday.delete_doc_block` | Delete a doc block | — | block_id* | yes |
| `monday.update_board_hierarchy` | Move a board to another workspace, folder, product, or menu position | — | board_id*, workspace_id, folder_id, account_product_id, position_object_id, position_object_type, position_is_after | yes |
| `monday.create_board_export` | Export a board to CSV; returns a download URL or a job ID to poll | — | board_id*, include_subitems, include_item_identifiers, header_row, people_column_format, connected_item_column_format, columns_order, time_zone | no |
| `monday.get_board_export_status` | Check an async board export job and get its download URL | — | job_id* | no |
| `monday.create_view_table` | Create a table view on a board | — | board_id*, name, filter, settings, sort, tags, filter_user_id, filter_team_id, idempotency_key | yes |
| `monday.update_view_table` | Update a table view's name, filters, sort, or settings | — | board_id*, view_id*, name, filter, settings, sort, tags, filter_user_id, filter_team_id | yes |
| `monday.get_view_schema` | Get the JSON schema for a view type's settings | — | type*, mutation_type* | no |
| `monday.get_column_type_schema` | Get the JSON schema for a column type's settings | — | column_type* | no |
| `monday.create_doc_blocks` | Add up to 25 content blocks to a doc in one call | — | doc_id*, blocks*, after_block_id, idempotency_key | yes |
| `monday.get_doc_version_diff` | List the blocks that changed between two doc restore points | — | object_id*, date*, prev_date* | no |
| `monday.update_item_assets` | Replace the files in an item's file column with assets, links, or docs | — | board_id*, item_id*, column_id*, files* | yes |
| `monday.create_dashboard` | Create a dashboard over one or more boards | — | name*, workspace_id*, board_ids*, kind, folder_id, idempotency_key | yes |
| `monday.update_dashboard` | Rename a dashboard or change its visibility, workspace, or folder | — | dashboard_id*, name, kind, workspace_id, folder_id | yes |
| `monday.update_dashboard_hierarchy` | Move a dashboard to another workspace, folder, or menu position | — | dashboard_id*, workspace_id, folder_id, account_product_id, position_object_id, position_object_type, position_is_after | yes |
| `monday.delete_dashboard` | Delete a dashboard | — | dashboard_id* | yes |
| `monday.create_widget` | Add a chart, number, battery, or list widget to a dashboard or board view | — | parent_kind*, parent_id*, kind*, name*, settings*, filter, idempotency_key | yes |
| `monday.delete_widget` | Delete a widget | — | widget_id* | yes |
| `monday.get_widgets_schema` | Get the JSON schemas for widget settings | — | widget_type | no |
| `monday.list_departments` | List the account's departments with members and owners (Enterprise) | — | ids | no |
| `monday.create_department` | Create a department (Enterprise, admin only) | — | name*, reserved_seats, idempotency_key | yes |
| `monday.update_department` | Rename a department or change its reserved seats | — | department_id*, name, reserved_seats | yes |
| `monday.delete_department` | Delete a department | — | department_id* | yes |
| `monday.assign_department_members` | Add users to a department; each user belongs to at most one | — | department_id*, user_ids* | yes |
| `monday.assign_department_owner` | Make a user an owner of a department | — | department_id*, user_id* | yes |
| `monday.unassign_department_owners` | Remove owners from a department | — | department_id*, user_ids* | yes |
| `monday.list_favorites` | List the user's favorite boards, folders, and dashboards | — | — | no |
| `monday.create_favorite` | Add a board, folder, or dashboard to the user's favorites | — | object_id*, object_type*, name, before_object_id, before_object_type, after_object_id, after_object_type | yes |
| `monday.update_favorite_position` | Move a favorite to a new position or favorites folder | — | object_id*, object_type*, before_object_id, before_object_type, after_object_id, after_object_type, folder_id | yes |
| `monday.delete_favorite` | Remove a board, folder, or dashboard from the user's favorites | — | object_id*, object_type* | yes |
| `monday.search_items` | Search items across the account by text | — | query*, limit, strategy, created_after, created_before, updated_after, updated_before, board_ids, workspace_ids | no |
| `monday.search_boards` | Search boards across the account by text | — | query*, limit, strategy, created_after, created_before, updated_after, updated_before, board_ids, workspace_ids | no |
| `monday.search_docs` | Search docs across the account by text | — | query*, limit, strategy, created_after, created_before, updated_after, updated_before, ids, workspace_ids | no |
| `monday.search_users` | Search users by name or email | — | query*, limit, strategy, created_after, created_before, updated_after, updated_before | no |
| `monday.search_workspaces` | Search workspaces by text | — | query*, limit, strategy, created_after, created_before, updated_after, updated_before | no |
| `monday.search_updates` | Search update (comment) bodies by keyword | — | query*, limit, strategy, created_after, created_before, updated_after, updated_before, board_ids, creator_ids | no |
| `monday.search_timeline_items` | Search item timeline entries such as emails, meetings, and notes | — | query*, limit, strategy, created_after, created_before, updated_after, updated_before, board_ids, workspace_ids, item_ids, type, product_kind | no |
| `monday.aggregate_board` | Count, sum, average, or group a board's items without fetching them | — | board_id*, select*, group_by, filter, limit | no |
| `monday.list_account_roles` | List the account's default and custom user roles | — | — | no |
| `monday.list_user_configs` | List the account's user configs (kind, role, and visibility) | — | kinds, visibility | no |
| `monday.list_user_activity_logs` | List a user's activity log events from the last 90 days | — | user_id*, from_date*, to_date*, board_ids, event_types, limit, cursor | no |
| `monday.get_api_versions` | Return the API version in use and all available versions | — | — | no |
| `monday.get_complexity` | Return the account's remaining API complexity budget | — | — | no |
| `monday.list_update_viewers` | List who has seen an update and through which channel | — | update_id*, limit, page | no |
| `monday.get_board_mute_settings` | Get the notification mute state of boards | — | board_ids* | no |
| `monday.update_board_mute_settings` | Mute or unmute a board's notifications | — | board_id*, mute_state*, enabled | yes |
| `monday.get_notification_settings` | Read a user's or the account default notification settings | — | scope_type, user_id, channels, setting_kinds | no |
| `monday.use_template` | Install a template as boards in a workspace; returns a process ID to poll | — | template_id*, destination_workspace_id, destination_folder_id, destination_folder_name, destination_name, board_kind, board_owner_ids, board_owner_team_ids, board_subscriber_ids, board_subscriber_teams_ids, skip_target_folder_creation, solution_extra_options, idempotency_key | yes |
| `monday.get_template_installation_status` | Check a template installation and get the created board IDs | — | process_id* | no |
| `monday.list_audit_logs` | List the account's security audit log (Enterprise, security admins) | — | limit, page, user_id, events, ip_address, start_time, end_time | no |
| `monday.list_audit_events` | List the audit log event types that list_audit_logs can filter on | — | — | no |
| `monday.get_platform_api_usage` | Return the account's daily API call limit and usage by day, app, and user | — | — | no |
| `monday.list_notetaker_meetings` | List recorded notetaker meetings with summaries and action items | — | limit, cursor, ids, search, access, include_transcript | no |
| `monday.list_enrollable_sequences` | List the email sequences items on a board can be enrolled in | — | board_id* | no |
| `monday.enroll_items_in_sequence` | Enroll up to 50 items in an email sequence, which starts sending emails | — | sequence_id*, board_id*, item_ids*, idempotency_key | yes |
| `monday.run_ai_prompt` | Run a prompt on a monday-hosted AI model; consumes the account's AI credits | — | prompt*, model, system_prompt, temperature, max_tokens, idempotency_key | yes |
| `monday.get_board_validations` | Get a board's required columns and validation rules (Pro and Enterprise) | — | board_id* | no |
| `monday.add_required_column` | Make a board column required when items are created | — | board_id*, column_id* | yes |
| `monday.remove_required_column` | Stop requiring a board column | — | board_id*, column_id* | yes |
| `monday.create_validation_rule` | Add a validation rule that constrains a board's column values | — | board_id*, then*, if, idempotency_key | yes |
| `monday.update_validation_rule` | Replace a validation rule; send the full if and then clauses | — | board_id*, rule_id*, then*, if | yes |
| `monday.delete_validation_rule` | Delete a validation rule from a board | — | board_id*, rule_id* | yes |
| `monday.get_form` | Get a WorkForm's settings, questions, and tags | — | form_token* | no |
| `monday.create_form` | Create a WorkForm and the board that stores its responses | — | workspace_id*, folder_id, folder_name, board_name, board_kind, owner_ids, owner_team_ids, subscriber_ids, subscriber_team_ids, idempotency_key | yes |
| `monday.update_form` | Change a form's title, description, or question order | — | form_token*, title, description, question_order | yes |
| `monday.update_form_settings` | Change a form's features, appearance, or accessibility settings | — | form_token*, features, appearance, accessibility | yes |
| `monday.activate_form` | Activate a form so it accepts responses | — | form_token* | yes |
| `monday.deactivate_form` | Deactivate a form so it stops accepting responses | — | form_token* | yes |
| `monday.set_form_password` | Set the password respondents must enter to open a form | — | form_token*, password* | yes |
| `monday.shorten_form_url` | Generate a shortened share link for a form | — | form_token* | yes |
| `monday.create_form_question` | Add a question to a form | — | form_token*, title*, type*, description, required, visible, options, settings, idempotency_key | yes |
| `monday.update_form_question` | Change a form question's text, settings, or visibility | — | form_token*, question_id*, title, type*, description, required, visible, options, settings | yes |
| `monday.delete_form_question` | Delete a question from a form | — | form_token*, question_id* | yes |
| `monday.create_form_tag` | Add a tracking tag to a form | — | form_token*, name* | yes |
| `monday.delete_form_tag` | Delete a tracking tag from a form | — | form_token*, tag_id*, delete_column | yes |
| `monday.list_managed_columns` | List the account's managed status and dropdown columns | — | ids, states | no |
| `monday.create_status_managed_column` | Create a managed status column that boards can share | — | title*, description, labels*, idempotency_key | yes |
| `monday.create_dropdown_managed_column` | Create a managed dropdown column that boards can share | — | title*, description, labels*, idempotency_key | yes |
| `monday.update_status_managed_column` | Change a managed status column's title, description, or labels | — | managed_column_id*, revision*, title, description, labels | yes |
| `monday.update_dropdown_managed_column` | Change a managed dropdown column's title, description, or labels | — | managed_column_id*, revision*, title, description, labels | yes |
| `monday.activate_managed_column` | Reactivate an inactive managed column | — | managed_column_id* | yes |
| `monday.deactivate_managed_column` | Deactivate a managed column so it cannot be attached | — | managed_column_id* | yes |
| `monday.delete_managed_column` | Delete a managed column | — | managed_column_id* | yes |
| `monday.attach_status_managed_column` | Add a managed status column to a board | — | board_id*, managed_column_id*, title, description | yes |
| `monday.attach_dropdown_managed_column` | Add a managed dropdown column to a board | — | board_id*, managed_column_id*, title, description, limit_select, label_limit_count | yes |
| `monday.list_object_types` | List the object type keys that objects can be created from | — | — | no |
| `monday.list_objects` | List monday objects such as boards, docs, and app objects | — | ids, object_type_unique_keys, workspace_ids, state, privacy_kind, order_by, limit | no |
| `monday.create_object` | Create a monday object of a given object type | — | name*, object_type_unique_key*, privacy_kind*, description, workspace_id, folder_id, owner_ids, owner_team_ids, subscriber_ids, subscriber_team_ids, relations, idempotency_key | yes |
| `monday.update_object` | Rename an object or change its description or visibility | — | object_id*, name, description, privacy_kind | yes |
| `monday.add_subscribers_to_object` | Add users to an object as subscribers or owners | — | object_id*, user_ids*, kind | yes |
| `monday.archive_object` | Archive an object | — | object_id* | yes |
| `monday.delete_object` | Delete an object; it can be restored for 30 days | — | object_id* | yes |
| `monday.list_object_relations` | List an object's alias and dependency relations | — | object_id*, kind, direction | no |
| `monday.create_object_relations` | Relate an object to boards or dashboards | — | object_id*, relations* | yes |
| `monday.delete_object_relations` | Delete one relation of an object, or all of them | — | object_id*, relation_id, delete_all | yes |
| `monday.list_object_schemas` | List object schemas, the shared column sets boards can inherit | — | ids, names, exclude_created_by_monday, limit, page | no |
| `monday.create_object_schema` | Create an object schema | — | name*, description, parent_id, idempotency_key | yes |
| `monday.update_object_schema` | Change an object schema's description or parent | — | object_schema_id*, revision*, description, parent_id | yes |
| `monday.delete_object_schema` | Delete an object schema | — | object_schema_id, object_schema_name | yes |
| `monday.create_object_schema_columns` | Add columns to an object schema | — | object_schema_id, object_schema_name, columns* | yes |
| `monday.update_object_schema_columns` | Change columns on an object schema | — | object_schema_id, object_schema_name, columns* | yes |
| `monday.delete_object_schema_columns` | Delete columns from an object schema | — | object_schema_id, object_schema_name, column_ids* | yes |
| `monday.set_object_schema_column_state` | Deprecate or restore a column on an object schema | — | object_schema_id, object_schema_name, column_id*, action* | yes |
| `monday.bulk_object_schema_column_actions` | Create, update, and delete object schema columns in one call | — | object_schema_id, object_schema_name, actions* | yes |
| `monday.connect_board_to_object_schema` | Connect a board to an object schema so it inherits its columns | — | object_schema_id, object_schema_name, board_id* | yes |
| `monday.detach_boards_from_object_schema` | Detach boards from their object schema | — | board_ids* | yes |
| `monday.list_articles` | Get published knowledge base articles with their first content blocks | — | object_ids*, workspace_ids, limit, page | no |
| `monday.list_article_blocks` | Page through the content blocks of a published article | — | article_id*, limit, page | no |
| `monday.search_knowledge_base` | Ask the knowledge base a question and get an AI answer with sources | — | query*, limit | no |
| `monday.create_article` | Create a draft knowledge base article | — | workspace_id*, name, folder_id, idempotency_key | yes |
| `monday.publish_article` | Publish a draft article and set who can see it | — | article_id*, privacy_kind*, folder_id, add_subscriber_ids, add_subscriber_team_ids, remove_subscriber_ids, remove_subscriber_team_ids | yes |
| `monday.delete_article` | Delete a knowledge base article | — | article_id* | yes |
| `monday.create_portfolio` | Create a portfolio board (Enterprise); it is set up asynchronously | — | name*, privacy*, workspace_id, idempotency_key | yes |
| `monday.create_project` | Create a project board; it is set up asynchronously | — | name*, board_kind, workspace_id, folder_id, template_id, resource_planner, idempotency_key | yes |
| `monday.convert_board_to_project` | Convert a board into a project board using its existing columns | — | board_id*, status_column_id*, owner_column_id*, timeline_column_id* | yes |
| `monday.connect_project_to_portfolio` | Link a project board to a portfolio board | — | project_board_id*, portfolio_board_id* | yes |
| `monday.list_directory_resources` | List people in the resource directory with roles, skills, and locations | — | limit, cursor, query_params | no |
| `monday.update_directory_resource_attributes` | Set the job role, location, or skills of directory resources | — | attribute*, resource_ids*, values* | yes |
| `monday.list_custom_activities` | List the custom activity types used on Emails & Activities timelines | — | — | no |
| `monday.create_custom_activity` | Create a custom activity type for Emails & Activities timelines | — | name*, color*, icon_id*, idempotency_key | yes |
| `monday.delete_custom_activity` | Delete a custom activity type | — | custom_activity_id* | yes |
| `monday.get_item_timeline` | List the Emails & Activities timeline entries on an item | — | item_id*, skip_connected_items, limit, cursor | no |
| `monday.get_timeline_item` | Get one Emails & Activities timeline entry | — | timeline_item_id* | no |
| `monday.create_timeline_item` | Log an activity, such as a call or email, on an item's timeline | — | item_id*, custom_activity_id*, title*, timestamp*, summary, content, location, phone, url, start_time, end_time, idempotency_key | yes |
| `monday.delete_timeline_item` | Delete an Emails & Activities timeline entry | — | timeline_item_id* | yes |
| `monday.list_work_schedules` | List the account's work schedules and their working hours | — | ids, name, limit, cursor | no |
| `monday.list_time_off_schedules` | List the account's company time off schedules and holidays | — | ids, name, limit, cursor | no |
| `monday.get_resource_availability` | Get the schedules and time off assigned to users or teams | — | user_ids, team_ids | no |
| `monday.get_availability_defaults` | Get the account's default work schedule and company time off | — | — | no |
| `monday.list_user_pto` | List users' personal time off entries | — | user_ids* | no |
| `monday.create_work_schedules` | Create work schedules | — | schedules*, idempotency_key | yes |
| `monday.update_work_schedule` | Rename a work schedule or change its working hours | — | work_schedule_id*, name, days | yes |
| `monday.delete_work_schedules` | Delete work schedules | — | work_schedule_ids* | yes |
| `monday.assign_work_schedule` | Assign a work schedule to users or teams | — | work_schedule_id*, user_ids, team_ids | yes |
| `monday.unassign_work_schedule` | Return users or teams to the default work schedule | — | user_ids, team_ids | yes |
| `monday.create_time_off_schedules` | Create company time off schedules with their holidays | — | schedules*, idempotency_key | yes |
| `monday.update_time_off_schedule` | Rename a company time off schedule | — | time_off_id*, name* | yes |
| `monday.delete_time_off_schedules` | Delete company time off schedules | — | time_off_ids* | yes |
| `monday.assign_time_off_schedule` | Assign a company time off schedule to users or teams | — | time_off_id*, user_ids, team_ids | yes |
| `monday.unassign_time_off_schedule` | Return users or teams to the default company time off | — | user_ids, team_ids | yes |
| `monday.create_time_off_entries` | Add holidays to company time off schedules | — | entries*, idempotency_key | yes |
| `monday.update_time_off_entries` | Change holidays on company time off schedules | — | entries* | yes |
| `monday.delete_time_off_entries` | Delete holidays from company time off schedules | — | entry_ids* | yes |
| `monday.create_pto_entries` | Book personal time off for users | — | entries*, idempotency_key | yes |
| `monday.update_pto_entries` | Change the dates of personal time off entries | — | entries* | yes |
| `monday.delete_pto_entries` | Delete personal time off entries | — | entry_ids* | yes |
| `monday.bulk_archive_items` | Archive many items on a board in one async job | — | board_id*, item_ids* | yes |
| `monday.bulk_delete_items` | Delete many items on a board in one async job | — | board_id*, item_ids* | yes |
| `monday.get_job_status` | Check an async job such as a bulk archive or delete | — | job_id* | no |
| `monday.get_items_history` | Read a board's item column values as they were at past points in time | — | board_id*, at_timestamps*, column_ids, item_ids, limit, after | no |
| `monday.create_status_column` | Add a status column with its labels to a board | — | board_id*, title*, description, column_id, after_column_id, idempotency_key, labels* | yes |
| `monday.update_status_column` | Change a status column's title, description, width, or labels | — | board_id*, column_id*, revision*, title, description, width, labels | yes |
| `monday.create_dropdown_column` | Add a dropdown column with its options to a board | — | board_id*, title*, description, column_id, after_column_id, idempotency_key, labels*, limit_select, label_limit_count | yes |
| `monday.update_dropdown_column` | Change a dropdown column's title, description, width, or options | — | board_id*, column_id*, revision*, title, description, width, labels, limit_select, label_limit_count | yes |
| `monday.update_notification_setting` | Turn one notification kind on or off for a channel | — | scope_type, user_id, setting_kind*, channel*, enabled* | yes |
| `monday.delete_doc_blocks` | Delete up to 100 doc blocks in one call | — | block_ids* | yes |
| `monday.update_article_block` | Replace a block's content in a draft knowledge base article | — | block_id*, content* | yes |
| `monday.publish_object` | Publish a draft object | — | object_id* | yes |
| `monday.unpublish_object` | Return a published object to draft | — | object_id* | yes |
| `monday.list_board_automations` | List automations on a board, or across the account | — | board_id, automation_ids, limit, cursor | no |
| `monday.delete_board_automation` | Delete an automation from a board | — | board_id*, automation_id* | yes |
| `monday.list_board_dependencies` | List every item's dependency predecessors on a board | — | board_id*, limit, page, include_items_without_predecessors | no |
| `monday.get_item_dependencies` | Get the items an item depends on, with dependency type and lag | — | board_id*, item_id* | no |
| `monday.list_sprints` | Get monday dev sprints with their dates, state, and items | — | sprint_ids* | no |

\* required

Resolver bindings: `board_id` ← list_boards; `group_id` ← get_board (depends on board_id), enum value path `$.board.groups[*].id`. `user_id`/`user_ids` ← list_users. `team_id`/`team_ids` ← list_teams. `workspace_id` ← list_workspaces. `folder_id` ← list_folders. `doc_id` ← list_docs (`id`); `object_id` ← list_docs (`object_id`). `column_id` on the column mutations ← list_columns (depends on board_id). `view_id` ← list_views (depends on board_id). `department_id` ← list_departments. `item_id`, update IDs, block IDs and asset IDs are runtime inputs.

## Scope options

N/A — `FlowAPIKey`. `required_scopes` and `scope_options` are empty on every capability. Permissioning is capability-level deny — particularly on `create_item`, `update_item`, `delete_item`, and `create_update`.

## Verify method

**Probe:** `monday.get_me`, the GraphQL `me` query against `https://api.monday.com/v2`. One request, no fallback.

**Credentials exercised:** the stored API token in `Authorization:` (raw, NOT `Bearer` — monday.com accepts the token as a bare header value).

**Status mapping (monday.com is GraphQL — must inspect `errors[]` in addition to HTTP status):**
- 200 with `data.me` populated and no `errors` → `verified=true`.
- 200 with `errors[].extensions.code: "userUnauthorized"` → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 401 / 403 → `INVALID_TOKEN`.
- 429 → `RATE_LIMITED` (transient; monday.com returns a per-minute and per-day complexity budget header).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **GraphQL-only.** Agents never construct queries. The adapter has hand-written templates with typed variables.
- **Auth header is raw token** — `Authorization: <token>`, no `Bearer` prefix.
- **API version is pinned.** Every request sends `API-Version: 2026-10`, so monday's quarterly version change does not alter query behaviour. Move the pin (`API_VERSION` in `adapter.py`) deliberately, after validating every query against the new schema.
- **`column_values` is per-column-type JSON.** Status columns expect `{"label": "Done"}`, dates expect `{"date": "2026-05-29"}`, person columns expect `{"personsAndTeams": [{"id": 12345, "kind": "person"}]}`, etc. Schema cannot encode the union — operators must consult `get_board` for column schemas. Granting `create_item` or `update_item` is effectively full board write.
- **`column_values` is JSON-stringified for the mutation.** Adapter `json.dumps`es the dict before passing to monday's `change_multiple_column_values`.
- **Subitems** are returned via `get_item` but no dedicated create/update capability exists yet — subitems are a special board behind the scenes.
- **Idempotency.** Create-style capabilities (`create_item`, `create_update`, `duplicate_item`, `create_team`, `create_workspace`, `create_folder`, `create_view`, `create_view_table`, `invite_users`, `create_doc`, `duplicate_doc`, `add_doc_markdown`, `import_doc_from_html`, `create_doc_block`, `create_doc_blocks`, `create_dashboard`, `create_widget`, `create_department`, `use_template`, `enroll_items_in_sequence`, `run_ai_prompt`, `create_validation_rule`, `create_form`, `create_form_question`, `create_status_managed_column`, `create_dropdown_managed_column`, `create_object`, `create_object_schema`, `create_article`, `create_portfolio`, `create_project`, `create_custom_activity`, `create_timeline_item`, `create_work_schedules`, `create_time_off_schedules`, `create_time_off_entries`, `create_pto_entries`, `create_status_column`, `create_dropdown_column`) take an optional `idempotency_key`, sent as monday's `Idempotency-Key` header. monday replays the cached response for 30 minutes, so a retried call with the same key is not applied twice.
- **Admin-only mutations.** `invite_users`, `activate_users`, `deactivate_users`, `update_users_role`, `update_users_email_domain`, and team ownership changes need the token's user to be an account admin; monday returns per-user `errors` in the result rather than failing the call.
- **Board exports.** `create_board_export` is Enterprise-only and needs API version 2026-10, the pinned version. It returns either `download_url` (finished) or `job_id`; poll `get_board_export_status` with the job ID. `columns_order` filters as well as orders.
- **Search.** The `search_*` capabilities return relevance-ordered `indexed_data` (fast, possibly stale), at most 20 results, with no pagination. Users, updates, and timeline search need API version 2026-10.
- **Aggregation.** `aggregate_board` sends monday's `AggregateQueryInput`; `select` and `group_by` follow monday's shape, and `filter` takes the same `ItemsQuery` object as `list_items.query_params`. It costs far less complexity than reading items.
- **Validation rules.** `create_validation_rule` and `update_validation_rule` take monday's `ValidationRuleInput` clauses (`then`, optional `if`). Updates replace the whole rule. Item writes that break a rule fail with `DATA_VALIDATIONS_ERROR`.
- **Forms.** WorkForms are addressed by `form_token`, the string after `/forms/` in the form's share URL; there is no list query. `update_form.question_order` must list every question ID. `set_form_password` never selects or returns the password. Form tag values and `update_form_tag` were removed in API 2026-10 and are not exposed.
- **Managed columns.** Managed status and dropdown columns are account-level column definitions that boards attach. Updates need the current `revision` from `list_managed_columns`; to change a label, send its `id` from `settings_json`, and omit `id` to add one. Only `attach_dropdown_managed_column` takes selection-limit overrides.
- **Objects.** `list_objects` and `create_object` work on monday's generic object layer; `object_type_unique_key` comes from `list_object_types`. `delete_object` keeps the object restorable for 30 days. `delete_object_relations` needs `relation_id`, or `delete_all: true` to remove every relation of the source object.
- **Object schemas.** Schema column capabilities identify the schema by `object_schema_id` or, failing that, `object_schema_name`. `update_object_schema` needs the current `revision`. `bulk_object_schema_column_actions` takes a flat list of `{action, columns | column_ids}` steps and builds monday's nested `ObjectSchemaActionInput`. monday has no standalone column delete mutation, so `delete_object_schema_columns` sends a single `DELETE_OBJECT_SCHEMA_COLUMNS` bulk action.
- **Articles.** Knowledge base articles are addressed by their object ID (the number in the article URL); there is no list-all query, so `list_articles` needs `object_ids`. `create_article` makes a draft; `publish_article` makes it visible. Subscriber changes on `publish_article` apply only to `PRIVATE` articles. `search_knowledge_base` returns an AI-generated answer plus its source snippets.
- **Portfolio.** `create_portfolio` (Enterprise) and `create_project` run asynchronously and return only `success` and a message; find the new board with `list_boards` afterwards. `callback_url` is not exposed on any portfolio mutation. `convert_board_to_project` maps three existing board columns onto the project's status, owner, and timeline fields.
- **Resource directory.** Enterprise only. `list_directory_resources` pages with `cursor`; `query_params` takes the same `ItemsQuery` shape as `list_items`, with `column_id` set to a directory attribute such as `JOB_ROLE`, `SKILLS`, or `LOCATION`. Attribute values passed to `update_directory_resource_attributes` must already exist in the account.
- **Emails & Activities.** Timeline entries live on an item's Emails & Activities app. `create_timeline_item` needs a `custom_activity_id` from `list_custom_activities` (or `create_custom_activity`); `start_time` and `end_time` must be sent together. `get_item_timeline` pages with `cursor`.
- **Availability.** Work schedules, company time off, and PTO follow the caller's account permissions (`view_schedules`, `edit_schedules`, `assign_users_to_schedules`, `update_own_personal_time_off`), not token scopes. Without `edit_schedules`, `list_user_pto` returns only the caller's own entries. Batch mutations return a per-input `success` and `error { code message }` instead of failing the call. `list_work_schedules` and `list_time_off_schedules` page with `cursor`; `ids` overrides the other filters.
- **Bulk item jobs.** `bulk_archive_items` and `bulk_delete_items` run asynchronously and return a `job_id`; poll `get_job_status` until `status` is `COMPLETED` or `FAILED`. `result` has per-job `succeeded` and `failed` counts.
- **Item history.** `get_items_history` returns column values as they were at each `at_timestamps` entry. Each column comes back as an entry whose `alias` is the column ID. Date column history only starts when monday began tracking it for the board; `earliest_available` gives that point. Pages with `after`.
- **Typed columns.** `create_status_column` and `create_dropdown_column` set labels at creation, unlike `create_column`'s free-form `defaults`. The update capabilities need the column's current `revision` from `list_columns`; to change a label send its `id`, and omit `id` to add one. Dropdown `limit_select` and `label_limit_count` must be sent with `labels`.
- **Notification settings.** `update_notification_setting` changes one setting kind on one channel and returns the updated settings. Take `setting_kind` from `get_notification_settings`; a channel whose `editable_status` is not `Editable` cannot be changed.
- **Article blocks and object publishing.** `update_article_block` only works on blocks of a draft article; monday rejects edits to published articles. `publish_object` and `unpublish_object` move a generic monday object between draft and published, and return `success: false` instead of an error when monday refuses the change.
- **Automations.** `list_board_automations` returns automation metadata (title, description, active state, owner), not the workflow definition; the workflow JSON fields are not selected. Without `board_id` it lists every automation in the account. Pages with `cursor`. API 2026-10 has no mutation to create or edit automations.
- **Dependencies and sprints.** `list_board_dependencies` and `get_item_dependencies` return predecessor edges with `dependency_type` (`FS`, `SS`, `FF`, `SF`) and `lag` in days. Set dependencies by writing the board's dependency column with `change_column_value`. `list_sprints` needs sprint IDs; there is no list-all query, so read them with `list_items` on the monday dev sprints board.
- **Doc IDs.** monday docs have two IDs. `doc_id` is the internal `id` from `list_docs`; `get_doc_version_history` takes the `object_id` that appears in the doc URL.
- **Not covered.** File uploads (`add_file_to_column`, `add_file_to_update`) are multipart binary uploads and are not exposed; `update_item_assets` can attach existing assets, links, and cloud files. Apps and Marketplace API operations need an app token, not a personal token. The preview-only upload flow (`create_upload`/`complete_upload`) is not on a stable API version. Bulk import (`ingest_items`, `backfill_items`, `fetch_job_status`) is not exposed: it returns a presigned `upload_url` that the caller must PUT a data file to, which the JSON contract cannot carry. `use_template` does not expose `callback_url_on_complete`; poll `get_template_installation_status` instead. `update_dependency_column` and `batch_update_dependency_column` are not exposed; `change_column_value` writes a dependency column.
- **Updates support HTML.** `create_update`'s `body` field accepts HTML; monday's editor renders it.
- **Complexity-based rate limit.** Each GraphQL request consumes complexity points from a per-account budget; deep nested queries with high `limit` exhaust quota fast. The adapter caps `limit` (e.g. 500 for items, 100 for updates) but does not measure complexity client-side.
- **Permissions follow the user.** The PAT inherits the user's board access — sharing scope is the user's monday permission set, not a connector decision.
- **Item IDs are integers in monday's API** but the schema declares them as `string` for safety (large numerics).

