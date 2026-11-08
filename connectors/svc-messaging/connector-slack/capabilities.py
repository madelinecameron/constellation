"""Slack capability declarations.

The backend's Slack OAuth v2 flow requests these as bot scopes and stores the
bot token (``xoxb-``), so every scope below is a bot token scope. The bot only
sees private channels it has been invited to.
"""

SCOPE_CHAT_WRITE = "chat:write"
SCOPE_CHAT_WRITE_PUBLIC = "chat:write.public"
SCOPE_CHANNELS_READ = "channels:read"
SCOPE_GROUPS_READ = "groups:read"
SCOPE_CHANNELS_HISTORY = "channels:history"
SCOPE_GROUPS_HISTORY = "groups:history"
SCOPE_CHANNELS_MANAGE = "channels:manage"
SCOPE_GROUPS_WRITE = "groups:write"
SCOPE_USERS_READ = "users:read"
SCOPE_USERS_READ_EMAIL = "users:read.email"
SCOPE_REACTIONS_WRITE = "reactions:write"
SCOPE_FILES_WRITE = "files:write"
SCOPE_FILES_READ = "files:read"
SCOPE_CHANNELS_JOIN = "channels:join"
SCOPE_IM_READ = "im:read"
SCOPE_IM_WRITE = "im:write"
SCOPE_IM_HISTORY = "im:history"
SCOPE_MPIM_READ = "mpim:read"
SCOPE_MPIM_WRITE = "mpim:write"
SCOPE_MPIM_HISTORY = "mpim:history"
SCOPE_REACTIONS_READ = "reactions:read"
SCOPE_PINS_READ = "pins:read"
SCOPE_PINS_WRITE = "pins:write"
SCOPE_BOOKMARKS_READ = "bookmarks:read"
SCOPE_BOOKMARKS_WRITE = "bookmarks:write"
SCOPE_USERS_PROFILE_READ = "users.profile:read"
SCOPE_USERS_WRITE = "users:write"
SCOPE_TEAM_READ = "team:read"
SCOPE_EMOJI_READ = "emoji:read"
SCOPE_DND_READ = "dnd:read"
SCOPE_USERGROUPS_READ = "usergroups:read"
SCOPE_USERGROUPS_WRITE = "usergroups:write"
SCOPE_CANVASES_READ = "canvases:read"
SCOPE_CANVASES_WRITE = "canvases:write"
SCOPE_ASSISTANT_WRITE = "assistant:write"
SCOPE_LINKS_WRITE = "links:write"
SCOPE_CALLS_READ = "calls:read"
SCOPE_CALLS_WRITE = "calls:write"
SCOPE_REMOTE_FILES_READ = "remote_files:read"
SCOPE_REMOTE_FILES_WRITE = "remote_files:write"
SCOPE_REMOTE_FILES_SHARE = "remote_files:share"
SCOPE_TEAM_BILLING_READ = "team.billing:read"
SCOPE_TEAM_PREFERENCES_READ = "team.preferences:read"
SCOPE_CONNECT_MANAGE = "conversations.connect:manage"
SCOPE_CONNECT_WRITE = "conversations.connect:write"
SCOPE_LISTS_READ = "lists:read"
SCOPE_LISTS_WRITE = "lists:write"
SCOPE_CHAT_WRITE_CUSTOMIZE = "chat:write.customize"
SCOPE_CODE_CHANNELS_MANAGE = "code_channels:manage"
SCOPE_SEARCH_READ_PUBLIC = "search:read.public"
SCOPE_SEARCH_READ_FILES = "search:read.files"
SCOPE_SEARCH_READ_USERS = "search:read.users"
SCOPE_TOKENS_BASIC = "tokens.basic"

_CHANNEL_ID = {
    "type": "string",
    "description": "Channel ID (e.g. C0123ABCD) from list_channels.",
    "x-enum-from": "slack.list_channels",
    "x-enum-value-path": "$.channels[*].id",
    "x-enum-label-path": "$.channels[*].name",
}

_USER_ID = {
    "type": "string",
    "description": "User ID (e.g. U0123ABCD) from list_users.",
    "x-enum-from": "slack.list_users",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].name",
}

_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 200,
    "default": 100,
    "description": "Maximum results per page (1 to 200).",
}

_CURSOR = {
    "type": "string",
    "description": "Pagination cursor. Pass next_cursor from a prior response.",
}

_TS = {
    "type": "string",
    "description": "The ts of the message (e.g. 1718000000.123456) from list_messages.",
}

_TEXT = {
    "type": "string",
    "description": "Message text. Supports Slack mrkdwn formatting.",
}

_BLOCKS = {
    "type": "array",
    "items": {"type": "object"},
    "description": "Optional Block Kit blocks. Text is then used as the notification fallback.",
}

_THREAD_TS = {
    "type": "string",
    "description": "Reply in a thread. Use the ts of the parent message.",
}

_OLDEST = {
    "type": "string",
    "description": "Only messages after this Unix timestamp (e.g. 1718000000).",
}

_LATEST = {
    "type": "string",
    "description": "Only messages before this Unix timestamp (e.g. 1718100000).",
}

_USER_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "description": "User IDs (e.g. U0123ABCD) from list_users.",
}

_CHANNEL_TYPES = {
    "type": "array",
    "items": {
        "type": "string",
        "enum": ["public_channel", "private_channel", "im", "mpim"],
    },
    "default": ["public_channel"],
    "description": "Conversation types to include. Each type needs its own read scope.",
}

_BOOKMARK_ID = {
    "type": "string",
    "description": "Bookmark ID (e.g. Bk0123ABCD) from list_bookmarks.",
}

_USERGROUP_ID = {
    "type": "string",
    "description": "User group ID (e.g. S0123ABCD) from list_usergroups.",
    "x-enum-from": "slack.list_usergroups",
    "x-enum-value-path": "$.usergroups[*].id",
    "x-enum-label-path": "$.usergroups[*].name",
}

_FILE_ID = {
    "type": "string",
    "description": "File ID (e.g. F0123ABCD) from list_files.",
    "x-enum-from": "slack.list_files",
    "x-enum-value-path": "$.files[*].id",
    "x-enum-label-path": "$.files[*].name",
}

_CANVAS_ID = {
    "type": "string",
    "description": "Canvas ID (e.g. F0123ABCD) from create_canvas or the canvas link.",
}

_MARKDOWN = {
    "type": "string",
    "description": "Canvas content as Markdown (up to 1 MiB).",
}

_CHANNEL_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Channel IDs (e.g. C0123ABCD) from list_channels.",
}

_STREAM_TS = {
    "type": "string",
    "description": "The ts returned by start_stream.",
}

_STREAM_MARKDOWN = {
    "type": "string",
    "maxLength": 12000,
    "description": "Markdown text to add to the message (12,000 characters in total).",
}

_STREAM_CHUNKS = {
    "type": "array",
    "items": {"type": "object"},
    "description": "Chunks such as markdown_text, task_update or plan_update. Use instead of text.",
}

_ASSISTANT_CHANNEL_ID = {
    "type": "string",
    "description": "Channel ID of the assistant thread, from the assistant_thread_started event.",
}

_ASSISTANT_THREAD_TS = {
    "type": "string",
    "description": "The thread_ts of the assistant thread, from the assistant_thread_started event.",
}

_VIEW = {
    "type": "object",
    "description": "Block Kit view payload with type modal, title and blocks.",
}

_TRIGGER_ID = {
    "type": "string",
    "description": "The trigger_id from the interaction payload. Valid for 3 seconds.",
}

_INTERACTIVITY_POINTER = {
    "type": "string",
    "description": "The interactivity_pointer from a workflow step. Use instead of trigger_id.",
}

_CALL_ID = {
    "type": "string",
    "description": "Call ID (e.g. R0123ABCD) from add_call.",
}

_CALL_USERS = {
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "slack_id": {"type": "string"},
            "external_id": {"type": "string"},
            "display_name": {"type": "string"},
            "avatar_url": {"type": "string"},
        },
    },
    "description": "Participants, each with a slack_id or an external_id and display_name.",
}

_REMOTE_FILE_ID = {
    "type": "string",
    "description": "Remote file ID (e.g. F0123ABCD) from list_remote_files. Or pass external_id.",
    "x-enum-from": "slack.list_remote_files",
    "x-enum-value-path": "$.files[*].id",
    "x-enum-label-path": "$.files[*].title",
}

_REMOTE_EXTERNAL_ID = {
    "type": "string",
    "description": "The external_id the file was added with. Use instead of file_id.",
}
_LIST_ID = {
    "type": "string",
    "description": "List ID (e.g. F0123ABCD) from create_list or the List's link.",
}

_LIST_ITEM_ID = {
    "type": "string",
    "description": "Item ID (e.g. Rec0123ABCD) from list_list_items.",
}

_LIST_CELL_VALUES = {
    "column_id": {
        "type": "string",
        "description": "Column ID (e.g. Col0123ABCD) from list_list_items with include_list.",
    },
    "rich_text": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Text column value as Block Kit rich_text blocks.",
    },
    "number": {
        "type": "array",
        "items": {"type": "number"},
        "description": "Number column value.",
    },
    "checkbox": {"type": "boolean", "description": "Checkbox column value."},
    "select": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Option IDs for a select column, from the column options in list_list_items.",
    },
    "user": {
        "type": "array",
        "items": {"type": "string"},
        "description": "User IDs from list_users.",
    },
    "channel": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Channel IDs from list_channels.",
    },
    "date": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Dates as YYYY-MM-DD.",
    },
    "timestamp": {
        "type": "array",
        "items": {"type": "integer"},
        "description": "Unix timestamps in seconds.",
    },
    "email": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Email addresses.",
    },
    "phone": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Phone numbers.",
    },
    "rating": {
        "type": "array",
        "items": {"type": "integer"},
        "description": "Rating value.",
    },
    "link": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Links, each with original_url and optional display_name.",
    },
    "message": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Message permalinks from get_permalink.",
    },
    "attachment": {
        "type": "array",
        "items": {"type": "string"},
        "description": "File IDs from list_files.",
    },
}

_LIST_EXPORT_OPTIONS = {
    "format": {
        "type": "string",
        "enum": ["csv", "json"],
        "default": "csv",
        "description": "Export format. Must match between start and get.",
    },
    "include_archived": {
        "type": "boolean",
        "description": "Include archived items. Must match between start and get.",
    },
    "include_threads": {
        "type": "boolean",
        "description": "Include item threads (json only). Must match between start and get.",
    },
    "include_attachments": {
        "type": "boolean",
        "description": "Include file details (json only). Must match between start and get.",
    },
}

_CONNECT_INVITE_ID = {
    "type": "string",
    "description": "Invite ID (e.g. I0123ABCD) from list_connect_invites.",
    "x-enum-from": "slack.list_connect_invites",
    "x-enum-value-path": "$.invites[*].id",
    "x-enum-label-path": "$.invites[*].channel.name",
}

_CONNECT_REQUEST_ID = {
    "type": "string",
    "description": "Invite request ID (e.g. I0123ABCD) from list_connect_invite_requests.",
    "x-enum-from": "slack.list_connect_invite_requests",
    "x-enum-value-path": "$.invite_requests[*].id",
    "x-enum-label-path": "$.invite_requests[*].recipient_email",
}

_CONNECT_TARGET_TEAM = {
    "type": "string",
    "description": "Organization ID of the other party (e.g. T0123ABCD) from list_connect_invites.",
}

_FUNCTION_EXECUTION_ID = {
    "type": "string",
    "description": "The function_execution_id (e.g. Fx0123ABCD) from the function_executed event.",
}

_WORKFLOW_REF = {
    "workflow_id": {
        "type": "string",
        "description": "Workflow ID (e.g. Wf0123ABCD). Or pass workflow and workflow_app_id.",
    },
    "workflow": {
        "type": "string",
        "description": "Workflow reference (e.g. #/workflows/my_workflow). Use instead of workflow_id.",
    },
    "workflow_app_id": {
        "type": "string",
        "description": "App ID (e.g. A0123ABCD) that defines the workflow. Needed with workflow.",
    },
}

_TRIGGER_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "maxItems": 15,
    "description": "Link trigger IDs (e.g. Ft0123ABCD) from the workflow's link, up to 15.",
}

_AGENT_SESSION = {
    "channel_id": {
        **_CHANNEL_ID,
        "description": "Channel ID of the session (e.g. C0123ABCD). Required for public channels.",
    },
    "thread_ts": {
        "type": "string",
        "description": "The ts of the session's thread root. Omit for a code channel.",
    },
}

_CODE_CHANNEL_ID = {
    "type": "string",
    "description": "Code channel ID (e.g. C0123ABCD) from create_code_channel.",
}

_CODE_CANVAS_ID = {
    "type": "string",
    "description": "Canvas ID (e.g. F0123ABCD) attached to the code channel as a view.",
}

_WORK_OBJECT_TRIGGER_ID = {
    "type": "string",
    "description": "The trigger_id from the Work Object event or interaction payload.",
}

_WORK_OBJECT_ANSWER = {
    "user_auth_required": {
        "type": "boolean",
        "description": "The person must sign in to your service first. Needs user_auth_url.",
    },
    "user_auth_url": {
        "type": "string",
        "description": "Your sign-in URL, shown when user_auth_required is true.",
    },
    "error": {
        "type": "object",
        "properties": {
            "status": {
                "type": "string",
                "enum": [
                    "restricted",
                    "internal_error",
                    "not_found",
                    "custom",
                    "custom_partial_view",
                    "timeout",
                    "edit_error",
                ],
            },
            "custom_title": {"type": "string"},
            "custom_message": {"type": "string"},
            "message_format": {"type": "string", "enum": ["markdown"]},
            "actions": {"type": "array", "items": {"type": "object"}},
        },
        "required": ["status"],
        "description": "Show an error instead, with a status and optional custom title and message.",
    },
}

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_CHAT_WRITE,
        "label": "Send messages as the Clawband app",
        "capabilities": [
            "slack.send_message",
            "slack.update_message",
            "slack.delete_message",
            "slack.send_ephemeral",
            "slack.send_me_message",
            "slack.schedule_message",
            "slack.list_scheduled_messages",
            "slack.delete_scheduled_message",
            "slack.start_stream",
            "slack.append_stream",
            "slack.stop_stream",
            "slack.set_assistant_status",
            "slack.set_agent_session_status",
            "slack.rename_agent_session",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CHAT_WRITE_PUBLIC,
        "label": "Send messages to public channels the app hasn't been added to",
        "capabilities": [
            "slack.send_message",
            "slack.schedule_message",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNELS_READ,
        "label": "View public channels",
        "capabilities": [
            "slack.list_channels",
            "slack.get_channel",
            "slack.list_channel_members",
            "slack.list_user_conversations",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_GROUPS_READ,
        "label": "View private channels the app has been added to",
        "capabilities": [
            "slack.list_channels",
            "slack.get_channel",
            "slack.list_channel_members",
            "slack.list_user_conversations",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CHANNELS_HISTORY,
        "label": "Read messages in public channels",
        "capabilities": [
            "slack.list_messages",
            "slack.list_replies",
            "slack.get_permalink",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_GROUPS_HISTORY,
        "label": "Read messages in private channels the app has been added to",
        "capabilities": [
            "slack.list_messages",
            "slack.list_replies",
            "slack.get_permalink",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNELS_MANAGE,
        "label": "Create and manage public channels (invite, remove, archive, rename)",
        "capabilities": [
            "slack.create_channel",
            "slack.leave_channel",
            "slack.invite_to_channel",
            "slack.remove_from_channel",
            "slack.archive_channel",
            "slack.unarchive_channel",
            "slack.rename_channel",
            "slack.set_channel_topic",
            "slack.set_channel_purpose",
            "slack.close_conversation",
            "slack.mark_read",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_GROUPS_WRITE,
        "label": "Create and manage private channels (invite, remove, archive, rename)",
        "capabilities": [
            "slack.create_channel",
            "slack.leave_channel",
            "slack.invite_to_channel",
            "slack.remove_from_channel",
            "slack.archive_channel",
            "slack.unarchive_channel",
            "slack.rename_channel",
            "slack.set_channel_topic",
            "slack.set_channel_purpose",
            "slack.close_conversation",
            "slack.mark_read",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USERS_READ,
        "label": "View people in the workspace",
        "capabilities": [
            "slack.list_users",
            "slack.get_user",
            "slack.get_user_presence",
            "slack.get_bot",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_USERS_READ_EMAIL,
        "label": "View email addresses of people in the workspace",
        "capabilities": [
            "slack.list_users",
            "slack.get_user",
            "slack.lookup_user_by_email",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_REACTIONS_WRITE,
        "label": "Add and remove emoji reactions on messages",
        "capabilities": [
            "slack.add_reaction",
            "slack.remove_reaction",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_FILES_WRITE,
        "label": "Upload files and delete files the app uploaded",
        "capabilities": [
            "slack.upload_file",
            "slack.delete_file",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_IM_READ,
        "label": "View direct messages the app is in",
        "capabilities": [
            "slack.list_channels",
            "slack.get_channel",
            "slack.list_channel_members",
            "slack.list_user_conversations",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MPIM_READ,
        "label": "View group direct messages the app is in",
        "capabilities": [
            "slack.list_channels",
            "slack.get_channel",
            "slack.list_channel_members",
            "slack.list_user_conversations",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_IM_HISTORY,
        "label": "Read direct messages sent to the app",
        "capabilities": [
            "slack.list_messages",
            "slack.list_replies",
            "slack.get_permalink",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MPIM_HISTORY,
        "label": "Read group direct messages the app is in",
        "capabilities": [
            "slack.list_messages",
            "slack.list_replies",
            "slack.get_permalink",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_IM_WRITE,
        "label": "Start and close direct messages with people",
        "capabilities": [
            "slack.open_conversation",
            "slack.close_conversation",
            "slack.mark_read",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MPIM_WRITE,
        "label": "Start and close group direct messages",
        "capabilities": [
            "slack.open_conversation",
            "slack.close_conversation",
            "slack.mark_read",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNELS_JOIN,
        "label": "Join public channels",
        "capabilities": [
            "slack.join_channel",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_REACTIONS_READ,
        "label": "View emoji reactions on messages",
        "capabilities": [
            "slack.get_reactions",
            "slack.list_reactions",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PINS_READ,
        "label": "View pinned messages",
        "capabilities": [
            "slack.list_pins",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PINS_WRITE,
        "label": "Pin and unpin messages",
        "capabilities": [
            "slack.pin_message",
            "slack.unpin_message",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_BOOKMARKS_READ,
        "label": "View channel bookmarks and featured workflows",
        "capabilities": [
            "slack.list_bookmarks",
            "slack.list_featured_workflows",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_BOOKMARKS_WRITE,
        "label": "Add, edit and remove channel bookmarks and featured workflows",
        "capabilities": [
            "slack.add_bookmark",
            "slack.edit_bookmark",
            "slack.remove_bookmark",
            "slack.add_featured_workflows",
            "slack.remove_featured_workflows",
            "slack.set_featured_workflows",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USERS_PROFILE_READ,
        "label": "View profile details of people in the workspace",
        "capabilities": [
            "slack.get_user_profile",
            "slack.get_team_profile",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USERS_WRITE,
        "label": "Set the app's presence",
        "capabilities": [
            "slack.set_presence",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TEAM_READ,
        "label": "View the workspace name, domain and icon",
        "capabilities": [
            "slack.get_team",
            "slack.list_external_teams",
            "slack.check_contact_discoverable",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EMOJI_READ,
        "label": "View custom emoji",
        "capabilities": [
            "slack.list_emoji",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_DND_READ,
        "label": "View Do Not Disturb settings of people",
        "capabilities": [
            "slack.get_dnd_status",
            "slack.get_team_dnd_status",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_FILES_READ,
        "label": "View files shared in channels the app is in",
        "capabilities": [
            "slack.list_files",
            "slack.get_file",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USERGROUPS_READ,
        "label": "View user groups",
        "capabilities": [
            "slack.list_usergroups",
            "slack.list_usergroup_members",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USERGROUPS_WRITE,
        "label": "Create and manage user groups",
        "capabilities": [
            "slack.create_usergroup",
            "slack.update_usergroup",
            "slack.disable_usergroup",
            "slack.enable_usergroup",
            "slack.set_usergroup_members",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CANVASES_READ,
        "label": "View canvas content and sections",
        "capabilities": [
            "slack.lookup_canvas_sections",
            "slack.get_canvas_content",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CANVASES_WRITE,
        "label": "Create, edit and share canvases",
        "capabilities": [
            "slack.create_canvas",
            "slack.create_channel_canvas",
            "slack.edit_canvas",
            "slack.delete_canvas",
            "slack.set_canvas_access",
            "slack.remove_canvas_access",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_ASSISTANT_WRITE,
        "label": "Act as an AI assistant in Slack's assistant threads",
        "capabilities": [
            "slack.set_assistant_prompts",
            "slack.set_assistant_title",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_LINKS_WRITE,
        "label": "Show custom previews for links to your service",
        "capabilities": [
            "slack.unfurl_links",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CALLS_READ,
        "label": "View calls registered by the app",
        "capabilities": [
            "slack.get_call",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CALLS_WRITE,
        "label": "Register and manage calls from your calling service",
        "capabilities": [
            "slack.add_call",
            "slack.update_call",
            "slack.end_call",
            "slack.add_call_participants",
            "slack.remove_call_participants",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_REMOTE_FILES_READ,
        "label": "View remote files added by apps",
        "capabilities": [
            "slack.list_remote_files",
            "slack.get_remote_file",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_REMOTE_FILES_WRITE,
        "label": "Add, edit and remove remote files",
        "capabilities": [
            "slack.add_remote_file",
            "slack.update_remote_file",
            "slack.remove_remote_file",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_REMOTE_FILES_SHARE,
        "label": "Share remote files in channels",
        "capabilities": [
            "slack.share_remote_file",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TEAM_BILLING_READ,
        "label": "View the workspace's billing plan",
        "capabilities": [
            "slack.get_team_billing",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TEAM_PREFERENCES_READ,
        "label": "View workspace settings",
        "capabilities": [
            "slack.get_team_preferences",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CONNECT_MANAGE,
        "label": "Manage Slack Connect organizations and invites",
        "capabilities": [
            "slack.list_external_teams",
            "slack.disconnect_external_team",
            "slack.approve_connect_invite",
            "slack.decline_connect_invite",
            "slack.list_connect_invites",
            "slack.set_external_invite_permissions",
            "slack.list_connect_invite_requests",
            "slack.approve_connect_invite_request",
            "slack.deny_connect_invite_request",
            "slack.check_contact_discoverable",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_LISTS_READ,
        "label": "View Lists and their items",
        "capabilities": [
            "slack.list_list_items",
            "slack.get_list_item",
            "slack.start_list_export",
            "slack.get_list_export",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_LISTS_WRITE,
        "label": "Create, edit and share Lists",
        "capabilities": [
            "slack.create_list",
            "slack.update_list",
            "slack.create_list_item",
            "slack.update_list_items",
            "slack.delete_list_item",
            "slack.delete_list_items",
            "slack.set_list_access",
            "slack.remove_list_access",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CONNECT_WRITE,
        "label": "Send and accept Slack Connect channel invites",
        "capabilities": [
            "slack.send_connect_invite",
            "slack.accept_connect_invite",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHAT_WRITE_CUSTOMIZE,
        "label": "Change the app's name and icon on agent sessions",
        "capabilities": [
            "slack.set_agent_session_status",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CODE_CHANNELS_MANAGE,
        "label": "Create and run code channels for agent sessions",
        "capabilities": [
            "slack.create_code_channel",
            "slack.archive_code_channel",
            "slack.get_code_channel_canvas",
            "slack.set_code_channel_canvas_content",
            "slack.list_code_channel_views",
            "slack.set_code_channel_view",
            "slack.remove_code_channel_view",
            "slack.set_code_channel_commands",
            "slack.set_code_channel_properties",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_SEARCH_READ_PUBLIC,
        "label": "Search messages and channels in public channels",
        "capabilities": [
            "slack.search_workspace",
            "slack.get_search_info",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_SEARCH_READ_FILES,
        "label": "Include files in search results",
        "capabilities": [
            "slack.search_workspace",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_SEARCH_READ_USERS,
        "label": "Include people in search results",
        "capabilities": [
            "slack.search_workspace",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TOKENS_BASIC,
        "label": "Map user IDs after a move to an Enterprise organization",
        "capabilities": [
            "slack.map_enterprise_user_ids",
        ],
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "slack.get_me",
        "provider": "slack",
        "description": "Get the workspace and bot identity behind the connection",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_channels",
        "provider": "slack",
        "description": "List channels in the workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "types": _CHANNEL_TYPES,
                "exclude_archived": {
                    "type": "boolean",
                    "default": True,
                    "description": "Skip archived channels.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": [SCOPE_CHANNELS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_channel",
        "provider": "slack",
        "description": "Get details for a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHANNELS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.create_channel",
        "provider": "slack",
        "description": "Create a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "maxLength": 80,
                    "description": (
                        "Channel name in lowercase without spaces (e.g. project-apollo)."
                    ),
                },
                "is_private": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Create a private channel. Needs the groups:write scope."
                    ),
                },
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_messages",
        "provider": "slack",
        "description": "List recent messages in a channel, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "oldest": {
                    "type": "string",
                    "description": (
                        "Only messages after this Unix timestamp (e.g. 1718000000)."
                    ),
                },
                "latest": {
                    "type": "string",
                    "description": (
                        "Only messages before this Unix timestamp (e.g. 1718100000)."
                    ),
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHANNELS_HISTORY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.send_message",
        "provider": "slack",
        "description": "Post a message to a channel or thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "text": {
                    "type": "string",
                    "description": "Message text. Supports Slack mrkdwn formatting.",
                },
                "blocks": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": (
                        "Optional Block Kit blocks. Text is then used as the "
                        "notification fallback."
                    ),
                },
                "thread_ts": {
                    "type": "string",
                    "description": (
                        "Reply in a thread. Use the ts of the parent message."
                    ),
                },
                "reply_broadcast": {
                    "type": "boolean",
                    "description": "Also show a thread reply in the channel.",
                },
                "unfurl_links": {
                    "type": "boolean",
                    "description": "Show link previews for URLs in the text.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.add_reaction",
        "provider": "slack",
        "description": "Add an emoji reaction to a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "timestamp": {
                    "type": "string",
                    "description": (
                        "The ts of the message (e.g. 1718000000.123456) from "
                        "list_messages."
                    ),
                },
                "name": {
                    "type": "string",
                    "description": "Emoji name without colons (e.g. thumbsup).",
                },
            },
            "required": ["channel_id", "timestamp", "name"],
        },
        "required_scopes": [SCOPE_REACTIONS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_users",
        "provider": "slack",
        "description": "List people in the workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT, "cursor": _CURSOR},
        },
        "required_scopes": [SCOPE_USERS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_user",
        "provider": "slack",
        "description": "Get a person's profile",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID},
            "required": ["user_id"],
        },
        "required_scopes": [SCOPE_USERS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.upload_file",
        "provider": "slack",
        "description": "Upload a file and share it in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "filename": {
                    "type": "string",
                    "description": "File name shown in Slack (e.g. report.csv).",
                },
                "content": {
                    "type": "string",
                    "description": "Text content of the file.",
                },
                "content_base64": {
                    "type": "string",
                    "description": (
                        "Base64 file content for binary files. Use instead of content."
                    ),
                },
                "title": {
                    "type": "string",
                    "description": "Optional title. Defaults to the file name.",
                },
                "initial_comment": {
                    "type": "string",
                    "description": "Optional message posted with the file.",
                },
                "thread_ts": {
                    "type": "string",
                    "description": (
                        "Share in a thread. Use the ts of the parent message."
                    ),
                },
            },
            "required": ["channel_id", "filename"],
        },
        "required_scopes": [SCOPE_FILES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.update_message",
        "provider": "slack",
        "description": "Edit a message the app posted",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "ts": _TS,
                "text": _TEXT,
                "blocks": _BLOCKS,
                "reply_broadcast": {
                    "type": "boolean",
                    "description": "Also show an edited thread reply in the channel.",
                },
            },
            "required": ["channel_id", "ts"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.delete_message",
        "provider": "slack",
        "description": "Delete a message the app posted",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID, "ts": _TS},
            "required": ["channel_id", "ts"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.get_permalink",
        "provider": "slack",
        "description": "Get a shareable link to a message",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID, "ts": _TS},
            "required": ["channel_id", "ts"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.send_ephemeral",
        "provider": "slack",
        "description": "Post a message only one person in a channel can see",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "user_id": {
                    **_USER_ID,
                    "description": "User ID (e.g. U0123ABCD) from list_users. Must be in the channel.",
                },
                "text": _TEXT,
                "blocks": _BLOCKS,
                "thread_ts": _THREAD_TS,
            },
            "required": ["channel_id", "user_id"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.send_me_message",
        "provider": "slack",
        "description": "Post a /me style status message to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "text": {"type": "string", "description": "Text of the /me message."},
            },
            "required": ["channel_id", "text"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.schedule_message",
        "provider": "slack",
        "description": "Schedule a message to post later (up to 120 days ahead)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "post_at": {
                    "type": "integer",
                    "description": "Unix timestamp to post at (e.g. 1718000000). Must be in the future.",
                },
                "text": _TEXT,
                "blocks": _BLOCKS,
                "thread_ts": _THREAD_TS,
                "reply_broadcast": {
                    "type": "boolean",
                    "description": "Also show a thread reply in the channel.",
                },
            },
            "required": ["channel_id", "post_at"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_scheduled_messages",
        "provider": "slack",
        "description": "List messages the app has scheduled and not yet posted",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    **_CHANNEL_ID,
                    "description": "Only this channel. Channel ID from list_channels.",
                },
                "oldest": {
                    "type": "string",
                    "description": "Only messages posting after this Unix timestamp.",
                },
                "latest": {
                    "type": "string",
                    "description": "Only messages posting before this Unix timestamp.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.delete_scheduled_message",
        "provider": "slack",
        "description": "Cancel a scheduled message before it posts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "scheduled_message_id": {
                    "type": "string",
                    "description": "Scheduled message ID from list_scheduled_messages.",
                    "x-enum-from": "slack.list_scheduled_messages",
                    "x-enum-value-path": "$.scheduled_messages[*].id",
                    "x-enum-label-path": "$.scheduled_messages[*].text",
                },
            },
            "required": ["channel_id", "scheduled_message_id"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_replies",
        "provider": "slack",
        "description": "List a thread's parent message and its replies, oldest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "ts": {
                    "type": "string",
                    "description": "The ts of the thread's parent message from list_messages.",
                },
                "oldest": _OLDEST,
                "latest": _LATEST,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
            "required": ["channel_id", "ts"],
        },
        "required_scopes": [SCOPE_CHANNELS_HISTORY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_channel_members",
        "provider": "slack",
        "description": "List the user IDs of a channel's members",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHANNELS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.join_channel",
        "provider": "slack",
        "description": "Add the app to a public channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHANNELS_JOIN],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.leave_channel",
        "provider": "slack",
        "description": "Remove the app from a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.invite_to_channel",
        "provider": "slack",
        "description": "Invite people to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "user_ids": {**_USER_IDS, "maxItems": 1000},
                "force": {
                    "type": "boolean",
                    "description": "Invite the valid users even if some IDs are invalid.",
                },
            },
            "required": ["channel_id", "user_ids"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_from_channel",
        "provider": "slack",
        "description": "Remove a person from a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID, "user_id": _USER_ID},
            "required": ["channel_id", "user_id"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.archive_channel",
        "provider": "slack",
        "description": "Archive a channel so no one can post in it; its history stays readable",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.unarchive_channel",
        "provider": "slack",
        "description": "Restore an archived channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.rename_channel",
        "provider": "slack",
        "description": "Change a channel's name; its ID and history stay the same",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "name": {
                    "type": "string",
                    "maxLength": 80,
                    "description": "New channel name in lowercase without spaces (e.g. project-apollo).",
                },
            },
            "required": ["channel_id", "name"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_channel_topic",
        "provider": "slack",
        "description": "Set a channel's topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "topic": {
                    "type": "string",
                    "maxLength": 250,
                    "description": "New topic. An empty string clears it.",
                },
            },
            "required": ["channel_id", "topic"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_channel_purpose",
        "provider": "slack",
        "description": "Set a channel's description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "purpose": {
                    "type": "string",
                    "maxLength": 250,
                    "description": "New description. An empty string clears it.",
                },
            },
            "required": ["channel_id", "purpose"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.open_conversation",
        "provider": "slack",
        "description": "Open a direct message or group DM with people",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_ids": {
                    **_USER_IDS,
                    "maxItems": 8,
                    "description": "One user ID for a DM, or up to 8 for a group DM. IDs from list_users.",
                },
            },
            "required": ["user_ids"],
        },
        "required_scopes": [SCOPE_IM_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.close_conversation",
        "provider": "slack",
        "description": "Close a direct message or group DM",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    "type": "string",
                    "description": "DM channel ID (e.g. D0123ABCD) from open_conversation.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_IM_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.mark_read",
        "provider": "slack",
        "description": "Move the app's read cursor in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "ts": {
                    "type": "string",
                    "description": "The ts of the last message read, from list_messages.",
                },
            },
            "required": ["channel_id", "ts"],
        },
        "required_scopes": [SCOPE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_reaction",
        "provider": "slack",
        "description": "Remove the app's emoji reaction from a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "timestamp": _TS,
                "name": {
                    "type": "string",
                    "description": "Emoji name without colons (e.g. thumbsup).",
                },
            },
            "required": ["channel_id", "timestamp", "name"],
        },
        "required_scopes": [SCOPE_REACTIONS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.get_reactions",
        "provider": "slack",
        "description": "Get the emoji reactions on a message and who added them",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID, "timestamp": _TS},
            "required": ["channel_id", "timestamp"],
        },
        "required_scopes": [SCOPE_REACTIONS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_reactions",
        "provider": "slack",
        "description": "List messages a person or the app has reacted to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_USER_ID,
                    "description": "Whose reactions to list. User ID from list_users. Defaults to the app.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": [SCOPE_REACTIONS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.pin_message",
        "provider": "slack",
        "description": "Pin a message to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID, "timestamp": _TS},
            "required": ["channel_id", "timestamp"],
        },
        "required_scopes": [SCOPE_PINS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.unpin_message",
        "provider": "slack",
        "description": "Unpin a message from a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID, "timestamp": _TS},
            "required": ["channel_id", "timestamp"],
        },
        "required_scopes": [SCOPE_PINS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_pins",
        "provider": "slack",
        "description": "List pinned messages and files in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_PINS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_bookmarks",
        "provider": "slack",
        "description": "List the bookmarks in a channel's header",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_BOOKMARKS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.add_bookmark",
        "provider": "slack",
        "description": "Add a link bookmark to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "title": {"type": "string", "description": "Bookmark title."},
                "link": {
                    "type": "string",
                    "description": "URL the bookmark opens (e.g. https://example.com/plan).",
                },
                "emoji": {
                    "type": "string",
                    "description": "Optional emoji tag with colons (e.g. :books:).",
                },
            },
            "required": ["channel_id", "title", "link"],
        },
        "required_scopes": [SCOPE_BOOKMARKS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.edit_bookmark",
        "provider": "slack",
        "description": "Change a channel bookmark's title, link or emoji",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "bookmark_id": _BOOKMARK_ID,
                "title": {"type": "string", "description": "New title."},
                "link": {"type": "string", "description": "New URL."},
                "emoji": {
                    "type": "string",
                    "description": "New emoji tag with colons (e.g. :books:).",
                },
            },
            "required": ["channel_id", "bookmark_id"],
        },
        "required_scopes": [SCOPE_BOOKMARKS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_bookmark",
        "provider": "slack",
        "description": "Remove a bookmark from a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID, "bookmark_id": _BOOKMARK_ID},
            "required": ["channel_id", "bookmark_id"],
        },
        "required_scopes": [SCOPE_BOOKMARKS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.lookup_user_by_email",
        "provider": "slack",
        "description": "Find a person by email address",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "description": "Email address of the person (e.g. ada@example.com).",
                },
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_USERS_READ_EMAIL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_user_presence",
        "provider": "slack",
        "description": "Check whether a person is active or away",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID},
            "required": ["user_id"],
        },
        "required_scopes": [SCOPE_USERS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_user_profile",
        "provider": "slack",
        "description": "Get a person's full profile, including status and custom fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_USER_ID,
                    "description": "User ID from list_users. Defaults to the app's bot user.",
                },
            },
        },
        "required_scopes": [SCOPE_USERS_PROFILE_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_user_conversations",
        "provider": "slack",
        "description": "List the channels a person or the app belongs to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_USER_ID,
                    "description": "Whose channels to list. User ID from list_users. Defaults to the app.",
                },
                "types": _CHANNEL_TYPES,
                "exclude_archived": {
                    "type": "boolean",
                    "default": True,
                    "description": "Skip archived channels.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": [SCOPE_CHANNELS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.set_presence",
        "provider": "slack",
        "description": "Set the app's presence to active (auto) or away",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "presence": {
                    "type": "string",
                    "enum": ["auto", "away"],
                    "description": "auto lets Slack show the app as active; away forces away.",
                },
            },
            "required": ["presence"],
        },
        "required_scopes": [SCOPE_USERS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.get_team",
        "provider": "slack",
        "description": "Get the workspace's name, domain and icon",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Workspace ID (e.g. T0123ABCD) from list_teams. Defaults to this one.",
                    "x-enum-from": "slack.list_teams",
                    "x-enum-value-path": "$.teams[*].id",
                    "x-enum-label-path": "$.teams[*].name",
                },
            },
        },
        "required_scopes": [SCOPE_TEAM_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_team_profile",
        "provider": "slack",
        "description": "List the workspace's custom profile fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "visibility": {
                    "type": "string",
                    "enum": ["all", "visible", "hidden"],
                    "description": "Which fields to include. Defaults to all.",
                },
            },
        },
        "required_scopes": [SCOPE_USERS_PROFILE_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_teams",
        "provider": "slack",
        "description": "List the workspaces the app is installed in",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT, "cursor": _CURSOR},
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_bot",
        "provider": "slack",
        "description": "Get details for a bot or integration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bot_id": {
                    "type": "string",
                    "description": "Bot ID (e.g. B0123ABCD) from a message's bot_id or get_me.",
                },
            },
            "required": ["bot_id"],
        },
        "required_scopes": [SCOPE_USERS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_emoji",
        "provider": "slack",
        "description": "List the workspace's custom emoji",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_EMOJI_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_dnd_status",
        "provider": "slack",
        "description": "Get a person's Do Not Disturb status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_USER_ID,
                    "description": "User ID from list_users. Defaults to the app's bot user.",
                },
            },
        },
        "required_scopes": [SCOPE_DND_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_team_dnd_status",
        "provider": "slack",
        "description": "Get the Do Not Disturb status of several people",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_ids": {**_USER_IDS, "maxItems": 50}},
            "required": ["user_ids"],
        },
        "required_scopes": [SCOPE_DND_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_files",
        "provider": "slack",
        "description": "List files by channel, person, type or date, newest first, with name and link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    **_CHANNEL_ID,
                    "description": "Only files in this channel. Channel ID from list_channels.",
                },
                "user_id": {
                    **_USER_ID,
                    "description": "Only files from this person. User ID from list_users.",
                },
                "types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "all",
                            "spaces",
                            "snippets",
                            "images",
                            "gdocs",
                            "zips",
                            "pdfs",
                        ],
                    },
                    "description": "File types to include. Defaults to all.",
                },
                "ts_from": {
                    "type": "string",
                    "description": "Only files created after this Unix timestamp.",
                },
                "ts_to": {
                    "type": "string",
                    "description": "Only files created before this Unix timestamp.",
                },
                "limit": _LIMIT,
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 1,
                    "description": "Page number. Use page and pages from a prior response.",
                },
            },
        },
        "required_scopes": [SCOPE_FILES_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_file",
        "provider": "slack",
        "description": "Get a file's type, size, owner, links and the channels it is shared in",
        "parameter_schema": {
            "type": "object",
            "properties": {"file_id": _FILE_ID},
            "required": ["file_id"],
        },
        "required_scopes": [SCOPE_FILES_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.delete_file",
        "provider": "slack",
        "description": "Delete a file the app uploaded",
        "parameter_schema": {
            "type": "object",
            "properties": {"file_id": _FILE_ID},
            "required": ["file_id"],
        },
        "required_scopes": [SCOPE_FILES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_usergroups",
        "provider": "slack",
        "description": "List the workspace's user groups (@handles)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_users": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include each group's member IDs.",
                },
                "include_disabled": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include disabled groups.",
                },
            },
        },
        "required_scopes": [SCOPE_USERGROUPS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_usergroup_members",
        "provider": "slack",
        "description": "List the user IDs in a user group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "usergroup_id": _USERGROUP_ID,
                "include_disabled": {
                    "type": "boolean",
                    "default": False,
                    "description": "Allow a disabled group.",
                },
            },
            "required": ["usergroup_id"],
        },
        "required_scopes": [SCOPE_USERGROUPS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.create_usergroup",
        "provider": "slack",
        "description": "Create a user group with a mentionable handle and default channels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Group name, unique in the workspace (e.g. Design Team).",
                },
                "handle": {
                    "type": "string",
                    "description": "Mention handle without @ (e.g. design-team).",
                },
                "description": {"type": "string", "description": "Short description."},
                "channel_ids": {
                    **_CHANNEL_IDS,
                    "description": "Default channels for members. Channel IDs from list_channels.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_USERGROUPS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.update_usergroup",
        "provider": "slack",
        "description": "Change a user group's name, handle, description or channels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "usergroup_id": _USERGROUP_ID,
                "name": {"type": "string", "description": "New group name."},
                "handle": {
                    "type": "string",
                    "description": "New mention handle without @.",
                },
                "description": {"type": "string", "description": "New description."},
                "channel_ids": {
                    **_CHANNEL_IDS,
                    "description": "New default channels. Channel IDs from list_channels.",
                },
            },
            "required": ["usergroup_id"],
        },
        "required_scopes": [SCOPE_USERGROUPS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.disable_usergroup",
        "provider": "slack",
        "description": "Disable a user group so its handle stops notifying members; it can be re-enabled",
        "parameter_schema": {
            "type": "object",
            "properties": {"usergroup_id": _USERGROUP_ID},
            "required": ["usergroup_id"],
        },
        "required_scopes": [SCOPE_USERGROUPS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.enable_usergroup",
        "provider": "slack",
        "description": "Re-enable a disabled user group",
        "parameter_schema": {
            "type": "object",
            "properties": {"usergroup_id": _USERGROUP_ID},
            "required": ["usergroup_id"],
        },
        "required_scopes": [SCOPE_USERGROUPS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_usergroup_members",
        "provider": "slack",
        "description": "Replace the members of a user group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "usergroup_id": _USERGROUP_ID,
                "user_ids": {
                    **_USER_IDS,
                    "description": "The full new member list. User IDs from list_users.",
                },
            },
            "required": ["usergroup_id", "user_ids"],
        },
        "required_scopes": [SCOPE_USERGROUPS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.publish_home_view",
        "provider": "slack",
        "description": "Publish the app's Home tab for one person",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "blocks": {
                    "type": "array",
                    "items": {"type": "object"},
                    "minItems": 1,
                    "description": "Block Kit blocks for the Home tab (up to 100).",
                },
                "private_metadata": {
                    "type": "string",
                    "description": "Optional string stored with the view, returned in interactions.",
                },
                "callback_id": {
                    "type": "string",
                    "description": "Optional ID to recognise the view in interactions.",
                },
                "hash": {
                    "type": "string",
                    "description": "View hash from a prior publish, to avoid overwriting newer changes.",
                },
            },
            "required": ["user_id", "blocks"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.create_canvas",
        "provider": "slack",
        "description": "Create a standalone canvas",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Canvas title."},
                "markdown": _MARKDOWN,
                "channel_id": {
                    **_CHANNEL_ID,
                    "description": "Channel to add the canvas to as a tab. Required on free plans.",
                },
            },
        },
        "required_scopes": [SCOPE_CANVASES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.create_channel_canvas",
        "provider": "slack",
        "description": "Create the canvas pinned to a channel's header",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "title": {"type": "string", "description": "Canvas title."},
                "markdown": _MARKDOWN,
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CANVASES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.edit_canvas",
        "provider": "slack",
        "description": "Insert, replace or delete content in a canvas, or rename it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "canvas_id": _CANVAS_ID,
                "operation": {
                    "type": "string",
                    "enum": [
                        "insert_after",
                        "insert_before",
                        "insert_at_start",
                        "insert_at_end",
                        "replace",
                        "delete",
                        "rename",
                    ],
                    "description": "Edit to make. rename sets the title from markdown.",
                },
                "section_id": {
                    "type": "string",
                    "description": "Section ID from lookup_canvas_sections. Needed for insert_after/before, delete.",
                },
                "markdown": {
                    "type": "string",
                    "description": "Markdown to insert or replace with, or the new title for rename.",
                },
            },
            "required": ["canvas_id", "operation"],
        },
        "required_scopes": [SCOPE_CANVASES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.delete_canvas",
        "provider": "slack",
        "description": "Permanently delete a canvas and its content",
        "parameter_schema": {
            "type": "object",
            "properties": {"canvas_id": _CANVAS_ID},
            "required": ["canvas_id"],
        },
        "required_scopes": [SCOPE_CANVASES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.lookup_canvas_sections",
        "provider": "slack",
        "description": "Find section IDs in a canvas by heading type or text",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "canvas_id": _CANVAS_ID,
                "section_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["any_header", "h1", "h2", "h3"],
                    },
                    "description": "Only sections of these types.",
                },
                "contains_text": {
                    "type": "string",
                    "description": "Only sections containing this text.",
                },
            },
            "required": ["canvas_id"],
        },
        "required_scopes": [SCOPE_CANVASES_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.set_canvas_access",
        "provider": "slack",
        "description": "Share a canvas with channels or people",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "canvas_id": _CANVAS_ID,
                "access_level": {
                    "type": "string",
                    "enum": ["read", "write", "owner"],
                    "description": "Access to grant. owner works only for user_ids.",
                },
                "channel_ids": {
                    **_CHANNEL_IDS,
                    "description": "Channels to share with. Use instead of user_ids.",
                },
                "user_ids": {
                    **_USER_IDS,
                    "description": "People to share with. User IDs from list_users.",
                },
            },
            "required": ["canvas_id", "access_level"],
        },
        "required_scopes": [SCOPE_CANVASES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_canvas_access",
        "provider": "slack",
        "description": "Stop sharing a canvas with channels or people",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "canvas_id": _CANVAS_ID,
                "channel_ids": {
                    **_CHANNEL_IDS,
                    "description": "Channels to unshare. Use instead of user_ids.",
                },
                "user_ids": {
                    **_USER_IDS,
                    "description": "People to unshare. User IDs from list_users.",
                },
            },
            "required": ["canvas_id"],
        },
        "required_scopes": [SCOPE_CANVASES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.get_canvas_content",
        "provider": "slack",
        "description": "Read a canvas's full content as Markdown or HTML",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "canvas_id": _CANVAS_ID,
                "content_type": {
                    "type": "string",
                    "enum": ["markdown", "html"],
                    "default": "markdown",
                    "description": "Format of the returned content.",
                },
            },
            "required": ["canvas_id"],
        },
        "required_scopes": [SCOPE_CANVASES_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.start_stream",
        "provider": "slack",
        "description": "Start a message whose text the app streams in over several calls",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "thread_ts": _THREAD_TS,
                "markdown_text": _STREAM_MARKDOWN,
                "chunks": _STREAM_CHUNKS,
                "recipient_user_id": {
                    **_USER_ID,
                    "description": (
                        "Person the stream is for. Needed in channels. "
                        "User ID from list_users."
                    ),
                },
                "recipient_team_id": {
                    "type": "string",
                    "description": (
                        "Workspace ID of the recipient (e.g. T0123ABCD) from get_me. "
                        "Needed in channels."
                    ),
                },
                "task_display_mode": {
                    "type": "string",
                    "enum": ["timeline", "plan"],
                    "description": "How task update chunks are shown.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.append_stream",
        "provider": "slack",
        "description": "Add more text to a message started with start_stream",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "ts": _STREAM_TS,
                "markdown_text": _STREAM_MARKDOWN,
                "chunks": _STREAM_CHUNKS,
            },
            "required": ["channel_id", "ts"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.stop_stream",
        "provider": "slack",
        "description": "Finish a streamed message, optionally adding final text and blocks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "ts": _STREAM_TS,
                "markdown_text": _STREAM_MARKDOWN,
                "chunks": _STREAM_CHUNKS,
                "blocks": {
                    **_BLOCKS,
                    "description": "Block Kit blocks shown at the bottom of the message.",
                },
                "metadata": {
                    "type": "object",
                    "properties": {
                        "event_type": {"type": "string"},
                        "event_payload": {"type": "object"},
                    },
                    "description": (
                        "Message metadata with event_type and event_payload. "
                        "Visible workspace wide."
                    ),
                },
            },
            "required": ["channel_id", "ts"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.unfurl_links",
        "provider": "slack",
        "description": "Attach custom link previews to URLs in a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    **_CHANNEL_ID,
                    "description": (
                        "Channel of the message, from the link_shared event. "
                        "Use with ts."
                    ),
                },
                "ts": {
                    "type": "string",
                    "description": "The message_ts from the link_shared event. Use with channel_id.",
                },
                "unfurl_id": {
                    "type": "string",
                    "description": "The unfurl_id from the link_shared event. Use with source.",
                },
                "source": {
                    "type": "string",
                    "enum": ["composer", "conversations_history"],
                    "description": "The source from the link_shared event. Use with unfurl_id.",
                },
                "unfurls": {
                    "type": "object",
                    "description": (
                        "Map of each URL in the message to its preview (blocks or "
                        "an attachment)."
                    ),
                },
                "user_auth_required": {
                    "type": "boolean",
                    "description": "Ask the person to connect their account before previews show.",
                },
                "user_auth_message": {
                    "type": "string",
                    "description": "Text of the private message asking the person to connect.",
                },
                "user_auth_url": {
                    "type": "string",
                    "description": "Your app's URL where the person connects their account.",
                },
                "user_auth_blocks": {
                    **_BLOCKS,
                    "description": "Block Kit blocks for the connect prompt, instead of the default.",
                },
            },
        },
        "required_scopes": [SCOPE_LINKS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_assistant_status",
        "provider": "slack",
        "description": "Show a status like 'is thinking...' in an AI assistant thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _ASSISTANT_CHANNEL_ID,
                "thread_ts": _ASSISTANT_THREAD_TS,
                "status": {
                    "type": "string",
                    "description": "Status text. An empty string clears it.",
                },
                "loading_messages": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10,
                    "description": "Up to 10 messages to rotate through while loading.",
                },
            },
            "required": ["channel_id", "thread_ts", "status"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_assistant_prompts",
        "provider": "slack",
        "description": "Set up to four suggested prompts in an AI assistant thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _ASSISTANT_CHANNEL_ID,
                "thread_ts": _ASSISTANT_THREAD_TS,
                "prompts": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 4,
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "message": {"type": "string"},
                        },
                        "required": ["title", "message"],
                    },
                    "description": "Prompts to offer. Each has a title and the message it sends.",
                },
                "title": {
                    "type": "string",
                    "description": "Heading above the prompts (e.g. Suggested prompts).",
                },
            },
            "required": ["channel_id", "prompts"],
        },
        "required_scopes": [SCOPE_ASSISTANT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_assistant_title",
        "provider": "slack",
        "description": "Set the title of an AI assistant thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _ASSISTANT_CHANNEL_ID,
                "thread_ts": _ASSISTANT_THREAD_TS,
                "title": {"type": "string", "description": "New thread title."},
            },
            "required": ["channel_id", "thread_ts", "title"],
        },
        "required_scopes": [SCOPE_ASSISTANT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.open_view",
        "provider": "slack",
        "description": "Open a modal for a person who just clicked or ran a command",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view": _VIEW,
                "trigger_id": _TRIGGER_ID,
                "interactivity_pointer": _INTERACTIVITY_POINTER,
            },
            "required": ["view"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.push_view",
        "provider": "slack",
        "description": "Stack a new modal on top of an open one",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view": _VIEW,
                "trigger_id": _TRIGGER_ID,
                "interactivity_pointer": _INTERACTIVITY_POINTER,
            },
            "required": ["view"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.update_view",
        "provider": "slack",
        "description": "Replace the content of an open modal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view": _VIEW,
                "view_id": {
                    "type": "string",
                    "description": "View ID (e.g. V0123ABCD) from open_view or the interaction payload.",
                },
                "external_id": {
                    "type": "string",
                    "description": "The external_id you set on the view. Use instead of view_id.",
                },
                "hash": {
                    "type": "string",
                    "description": "The view's hash from its last update. Stops overwriting newer changes.",
                },
            },
            "required": ["view"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.add_call",
        "provider": "slack",
        "description": "Register a call from your calling service so it can be posted in Slack",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_unique_id": {
                    "type": "string",
                    "description": "Your calling service's unique ID for the call.",
                },
                "join_url": {
                    "type": "string",
                    "description": "URL people open to join the call.",
                },
                "created_by": {
                    **_USER_ID,
                    "description": "Person who started the call. User ID from list_users.",
                },
                "title": {"type": "string", "description": "Name of the call."},
                "external_display_id": {
                    "type": "string",
                    "description": "Human readable call ID to show (e.g. a meeting number).",
                },
                "desktop_app_join_url": {
                    "type": "string",
                    "description": "URL that opens the call directly in your desktop app.",
                },
                "date_start": {
                    "type": "integer",
                    "description": "Call start time as a Unix timestamp (e.g. 1718000000).",
                },
                "users": {
                    **_CALL_USERS,
                    "minItems": 0,
                    "description": "People already in the call.",
                },
            },
            "required": ["external_unique_id", "join_url", "created_by"],
        },
        "required_scopes": [SCOPE_CALLS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.get_call",
        "provider": "slack",
        "description": "Get a registered call and its participants",
        "parameter_schema": {
            "type": "object",
            "properties": {"call_id": _CALL_ID},
            "required": ["call_id"],
        },
        "required_scopes": [SCOPE_CALLS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.update_call",
        "provider": "slack",
        "description": "Change a registered call's title or join links",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "call_id": _CALL_ID,
                "title": {"type": "string", "description": "New name of the call."},
                "join_url": {
                    "type": "string",
                    "description": "New URL people open to join the call.",
                },
                "desktop_app_join_url": {
                    "type": "string",
                    "description": "New URL that opens the call in your desktop app.",
                },
            },
            "required": ["call_id"],
        },
        "required_scopes": [SCOPE_CALLS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.end_call",
        "provider": "slack",
        "description": "Mark a registered call as ended",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "call_id": _CALL_ID,
                "duration": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "How long the call lasted, in seconds.",
                },
            },
            "required": ["call_id"],
        },
        "required_scopes": [SCOPE_CALLS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.add_call_participants",
        "provider": "slack",
        "description": "Add people to a registered call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "call_id": _CALL_ID,
                "users": {**_CALL_USERS, "description": "People who joined the call."},
            },
            "required": ["call_id", "users"],
        },
        "required_scopes": [SCOPE_CALLS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_call_participants",
        "provider": "slack",
        "description": "Remove people from a registered call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "call_id": _CALL_ID,
                "users": {**_CALL_USERS, "description": "People who left the call."},
            },
            "required": ["call_id", "users"],
        },
        "required_scopes": [SCOPE_CALLS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_remote_files",
        "provider": "slack",
        "description": "List files from outside Slack that apps have added",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    **_CHANNEL_ID,
                    "description": "Only files shared in this channel. Channel ID from list_channels.",
                },
                "ts_from": {
                    "type": "string",
                    "description": "Only files created at or after this Unix timestamp.",
                },
                "ts_to": {
                    "type": "string",
                    "description": "Only files created at or before this Unix timestamp.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": [SCOPE_REMOTE_FILES_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_remote_file",
        "provider": "slack",
        "description": "Get details for a file from outside Slack",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": _REMOTE_FILE_ID,
                "external_id": _REMOTE_EXTERNAL_ID,
            },
        },
        "required_scopes": [SCOPE_REMOTE_FILES_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.add_remote_file",
        "provider": "slack",
        "description": "Add a file stored outside Slack so it can be shared in channels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": {
                    "type": "string",
                    "description": "Your own unique ID for the file (e.g. its ID in your system).",
                },
                "external_url": {
                    "type": "string",
                    "description": "URL where the file lives.",
                },
                "title": {"type": "string", "description": "Title of the file."},
                "filetype": {
                    "type": "string",
                    "description": "File type (e.g. pdf or gdoc).",
                },
            },
            "required": ["external_id", "external_url", "title"],
        },
        "required_scopes": [SCOPE_REMOTE_FILES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.update_remote_file",
        "provider": "slack",
        "description": "Change a remote file's title, URL or type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": _REMOTE_FILE_ID,
                "external_id": _REMOTE_EXTERNAL_ID,
                "title": {"type": "string", "description": "New title of the file."},
                "external_url": {
                    "type": "string",
                    "description": "New URL where the file lives.",
                },
                "filetype": {
                    "type": "string",
                    "description": "New file type (e.g. pdf or gdoc).",
                },
            },
        },
        "required_scopes": [SCOPE_REMOTE_FILES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_remote_file",
        "provider": "slack",
        "description": "Remove a remote file from Slack. The original file is untouched",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": _REMOTE_FILE_ID,
                "external_id": _REMOTE_EXTERNAL_ID,
            },
        },
        "required_scopes": [SCOPE_REMOTE_FILES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.share_remote_file",
        "provider": "slack",
        "description": "Share a remote file in channels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": _REMOTE_FILE_ID,
                "external_id": _REMOTE_EXTERNAL_ID,
                "channel_ids": {
                    **_CHANNEL_IDS,
                    "minItems": 1,
                    "description": "Channels to share in. Channel IDs from list_channels.",
                },
            },
            "required": ["channel_ids"],
        },
        "required_scopes": [SCOPE_REMOTE_FILES_SHARE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.get_team_billing",
        "provider": "slack",
        "description": "Get the workspace's paid plan (free, pro, business+ or enterprise)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_TEAM_BILLING_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_team_preferences",
        "provider": "slack",
        "description": "Get workspace settings such as message edit window and posting rules",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_TEAM_PREFERENCES_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.list_external_teams",
        "provider": "slack",
        "description": "List the outside organizations connected through Slack Connect",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_status": {
                    "type": "string",
                    "enum": ["CONNECTED", "DISCONNECTED", "BLOCKED", "IN_REVIEW"],
                    "description": "Only organizations with this connection status.",
                },
                "workspace_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only organizations connected to these workspace IDs (from list_teams).",
                },
                "sort_field": {
                    "type": "string",
                    "enum": ["team_name", "last_active_timestamp", "connection_status"],
                    "default": "team_name",
                    "description": "Field to sort by.",
                },
                "sort_direction": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "asc",
                    "description": "Sort order.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": [SCOPE_TEAM_READ, SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.disconnect_external_team",
        "provider": "slack",
        "description": "Disconnect an outside organization from all Slack Connect channels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Organization ID (e.g. T0123ABCD) from list_external_teams.",
                    "x-enum-from": "slack.list_external_teams",
                    "x-enum-value-path": "$.organizations[*].team_id",
                    "x-enum-label-path": "$.organizations[*].team_name",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.create_list",
        "provider": "slack",
        "description": "Create a List with its own columns, or copy an existing List",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the List."},
                "description_blocks": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Rich text blocks describing the List.",
                },
                "schema": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "key": {"type": "string"},
                            "name": {"type": "string"},
                            "type": {"type": "string"},
                            "is_primary_column": {"type": "boolean"},
                            "options": {"type": "object"},
                        },
                        "required": ["key", "name", "type"],
                    },
                    "description": "Columns, each with a key, name and type (e.g. text or date).",
                },
                "copy_from_list_id": {
                    **_LIST_ID,
                    "description": "List ID (e.g. F0123ABCD) to copy. Use instead of schema.",
                },
                "include_copied_list_records": {
                    "type": "boolean",
                    "description": "Also copy the items when using copy_from_list_id.",
                },
                "todo_mode": {
                    "type": "boolean",
                    "description": "Add completed, assignee and due date columns.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_LISTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.update_list",
        "provider": "slack",
        "description": "Rename a List or change its description or todo mode",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID,
                "name": {"type": "string", "description": "New name of the List."},
                "description_blocks": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "New rich text blocks describing the List.",
                },
                "todo_mode": {
                    "type": "boolean",
                    "description": "Show (true) or hide (false) the task tracking columns.",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": [SCOPE_LISTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_list_items",
        "provider": "slack",
        "description": "List the items (rows) in a List",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID,
                "archived": {
                    "type": "boolean",
                    "description": "Return archived items instead of active ones.",
                },
                "include_list": {
                    "type": "boolean",
                    "description": "Also return the List's title and columns.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
            "required": ["list_id"],
        },
        "required_scopes": [SCOPE_LISTS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_list_item",
        "provider": "slack",
        "description": "Get one List item with its subtasks",
        "parameter_schema": {
            "type": "object",
            "properties": {"list_id": _LIST_ID, "item_id": _LIST_ITEM_ID},
            "required": ["list_id", "item_id"],
        },
        "required_scopes": [SCOPE_LISTS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.create_list_item",
        "provider": "slack",
        "description": "Add an item (row) to a List",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID,
                "initial_fields": {
                    "type": "array",
                    "items": {"type": "object", "properties": _LIST_CELL_VALUES},
                    "description": (
                        "Cell values, each with a column_id and one value key "
                        "matching the column type."
                    ),
                },
                "parent_item_id": {
                    **_LIST_ITEM_ID,
                    "description": "Make the new item a subtask of this item. ID from list_list_items.",
                },
                "duplicated_item_id": {
                    **_LIST_ITEM_ID,
                    "description": "Copy this item. Item ID from list_list_items.",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": [SCOPE_LISTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.update_list_items",
        "provider": "slack",
        "description": "Set cell values in a List, optionally creating new rows",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID,
                "cells": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {
                        "type": "object",
                        "properties": {
                            "row_id": {
                                **_LIST_ITEM_ID,
                                "description": "Row to update. Item ID from list_list_items.",
                            },
                            "row_id_to_create": {
                                "type": "boolean",
                                "description": "Create a new row for this cell instead of updating one.",
                            },
                            **_LIST_CELL_VALUES,
                        },
                        "required": ["column_id"],
                    },
                    "description": (
                        "Up to 100 cells, each with a row_id or row_id_to_create, a "
                        "column_id and a value key for its type."
                    ),
                },
            },
            "required": ["list_id", "cells"],
        },
        "required_scopes": [SCOPE_LISTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.delete_list_item",
        "provider": "slack",
        "description": "Delete an item from a List",
        "parameter_schema": {
            "type": "object",
            "properties": {"list_id": _LIST_ID, "item_id": _LIST_ITEM_ID},
            "required": ["list_id", "item_id"],
        },
        "required_scopes": [SCOPE_LISTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.delete_list_items",
        "provider": "slack",
        "description": "Delete several items from a List",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID,
                "item_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Item IDs (e.g. Rec0123ABCD) from list_list_items.",
                },
            },
            "required": ["list_id", "item_ids"],
        },
        "required_scopes": [SCOPE_LISTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_list_access",
        "provider": "slack",
        "description": "Share a List with channels or people",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID,
                "access_level": {
                    "type": "string",
                    "enum": ["read", "write", "owner"],
                    "description": "Access to grant. owner works only for user_ids.",
                },
                "channel_ids": {
                    **_CHANNEL_IDS,
                    "description": "Channels to share with. Use instead of user_ids.",
                },
                "user_ids": {
                    **_USER_IDS,
                    "description": "People to share with. User IDs from list_users.",
                },
            },
            "required": ["list_id", "access_level"],
        },
        "required_scopes": [SCOPE_LISTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_list_access",
        "provider": "slack",
        "description": "Stop sharing a List with channels or people",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID,
                "channel_ids": {
                    **_CHANNEL_IDS,
                    "description": "Channels to unshare. Use instead of user_ids.",
                },
                "user_ids": {
                    **_USER_IDS,
                    "description": "People to unshare. User IDs from list_users.",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": [SCOPE_LISTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.start_list_export",
        "provider": "slack",
        "description": "Start exporting a List as CSV or JSON",
        "parameter_schema": {
            "type": "object",
            "properties": {"list_id": _LIST_ID, **_LIST_EXPORT_OPTIONS},
            "required": ["list_id"],
        },
        "required_scopes": [SCOPE_LISTS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_list_export",
        "provider": "slack",
        "description": "Check a List export and get its download link when done",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _LIST_ID,
                "job_id": {
                    "type": "string",
                    "description": "Export job ID (e.g. Le0123ABCD) from start_list_export.",
                },
                **_LIST_EXPORT_OPTIONS,
            },
            "required": ["list_id", "job_id"],
        },
        "required_scopes": [SCOPE_LISTS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.send_connect_invite",
        "provider": "slack",
        "description": "Invite someone outside the workspace to a channel through Slack Connect",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "email": {
                    "type": "string",
                    "description": "Email address of the person to invite. Use instead of user_id.",
                },
                "user_id": {
                    "type": "string",
                    "description": "User ID of the person in another workspace. Use instead of email.",
                },
                "external_limited": {
                    "type": "boolean",
                    "default": True,
                    "description": "Invite them as a limited external member.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CONNECT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.accept_connect_invite",
        "provider": "slack",
        "description": "Accept a Slack Connect channel invite from another organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_name": {
                    "type": "string",
                    "description": "Name for the channel in this workspace if it is new.",
                },
                "invite_id": {
                    **_CONNECT_INVITE_ID,
                    "description": "Invite ID (e.g. I0123ABCD) from list_connect_invites. Or pass channel_id.",
                },
                "channel_id": {
                    "type": "string",
                    "description": "Shared channel ID to accept. Use instead of invite_id.",
                },
                "is_private": {
                    "type": "boolean",
                    "description": "Make the channel private in this workspace.",
                },
                "free_trial_accepted": {
                    "type": "boolean",
                    "description": "Use the workspace's Slack Connect free trial.",
                },
                "team_id": {
                    "type": "string",
                    "description": "Workspace ID to accept into (e.g. T0123ABCD). Needed for org installs.",
                },
            },
            "required": ["channel_name"],
        },
        "required_scopes": [SCOPE_CONNECT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.approve_connect_invite",
        "provider": "slack",
        "description": "Approve an accepted Slack Connect invite that is waiting for an admin",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invite_id": _CONNECT_INVITE_ID,
                "team_id": _CONNECT_TARGET_TEAM,
            },
            "required": ["invite_id"],
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.decline_connect_invite",
        "provider": "slack",
        "description": "Decline a Slack Connect invite that is waiting for an admin",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invite_id": _CONNECT_INVITE_ID,
                "team_id": _CONNECT_TARGET_TEAM,
            },
            "required": ["invite_id"],
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_connect_invites",
        "provider": "slack",
        "description": "List incoming and outgoing Slack Connect channel invites",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Workspace ID (e.g. T0123ABCD) to list for. Needed for org installs.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.set_external_invite_permissions",
        "provider": "slack",
        "description": "Let an outside organization invite people to a shared channel, or stop it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "team_id": {
                    **_CONNECT_TARGET_TEAM,
                    "description": "Organization ID in the channel (e.g. T0123ABCD) from list_external_teams.",
                },
                "action": {
                    "type": "string",
                    "enum": ["upgrade", "downgrade"],
                    "description": "upgrade lets them invite people; downgrade stops it.",
                },
            },
            "required": ["channel_id", "team_id", "action"],
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_connect_invite_requests",
        "provider": "slack",
        "description": "List requests from members to invite outside people, for admin review",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_USER_ID,
                    "description": "Only requests from this member. User ID from list_users.",
                },
                "invite_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these request IDs (e.g. I0123ABCD).",
                },
                "include_expired": {
                    "type": "boolean",
                    "description": "Also include expired requests.",
                },
                "include_approved": {
                    "type": "boolean",
                    "description": "Also include approved requests.",
                },
                "include_denied": {
                    "type": "boolean",
                    "description": "Also include denied requests.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 200,
                    "description": "Maximum results per page (1 to 1000).",
                },
                "cursor": _CURSOR,
            },
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.approve_connect_invite_request",
        "provider": "slack",
        "description": "Approve a member's request to invite an outside person, sending the invite",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invite_id": _CONNECT_REQUEST_ID,
                "channel_id": {
                    **_CHANNEL_ID,
                    "description": "Invite to this channel instead of the requested one.",
                },
                "is_external_limited": {
                    "type": "boolean",
                    "description": "Override whether the invitee gets limited access.",
                },
                "message": {
                    "type": "string",
                    "maxLength": 560,
                    "description": "Text to add to the invite message (560 characters in total).",
                },
                "replace_message": {
                    "type": "boolean",
                    "description": "Replace the requester's message with message instead of adding to it.",
                },
            },
            "required": ["invite_id"],
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.deny_connect_invite_request",
        "provider": "slack",
        "description": "Deny a member's request to invite an outside person",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invite_id": _CONNECT_REQUEST_ID,
                "message": {
                    "type": "string",
                    "description": "Reason sent to the member who asked.",
                },
            },
            "required": ["invite_id"],
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.complete_workflow_step",
        "provider": "slack",
        "description": "Finish a custom workflow step the app runs and hand its outputs to the workflow",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_execution_id": _FUNCTION_EXECUTION_ID,
                "outputs": {
                    "type": "object",
                    "description": "Output values keyed by the output names in the step's definition.",
                },
            },
            "required": ["function_execution_id", "outputs"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.fail_workflow_step",
        "provider": "slack",
        "description": "Mark a custom workflow step the app runs as failed, with a message for the user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_execution_id": _FUNCTION_EXECUTION_ID,
                "error": {
                    "type": "string",
                    "description": "Why the step failed. Slack shows it to the person who ran the workflow.",
                },
            },
            "required": ["function_execution_id", "error"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_workflow_steps",
        "provider": "slack",
        "description": "List the steps in a workflow that use a given function, across its versions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "function_id": {
                    "type": "string",
                    "description": "Function ID to look for (e.g. Fn010N for the form step).",
                },
                **_WORKFLOW_REF,
            },
            "required": ["function_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.export_form_responses",
        "provider": "slack",
        "description": "Export a workflow form's responses; Slack sends the file in a direct message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "step_id": {
                    "type": "string",
                    "description": "Form step ID (e.g. 0) from list_workflow_steps.",
                },
                **_WORKFLOW_REF,
            },
            "required": ["step_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_featured_workflows",
        "provider": "slack",
        "description": "List the workflows featured in channels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_ids": {
                    **_CHANNEL_IDS,
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Channel IDs (e.g. C0123ABCD) from list_channels, up to 100.",
                },
            },
            "required": ["channel_ids"],
        },
        "required_scopes": [SCOPE_BOOKMARKS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.add_featured_workflows",
        "provider": "slack",
        "description": "Feature link-triggered workflows in a channel, next to the ones already there",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "trigger_ids": {**_TRIGGER_IDS, "minItems": 1},
            },
            "required": ["channel_id", "trigger_ids"],
        },
        "required_scopes": [SCOPE_BOOKMARKS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_featured_workflows",
        "provider": "slack",
        "description": "Stop featuring workflows in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "trigger_ids": {
                    **_TRIGGER_IDS,
                    "minItems": 1,
                    "description": "Trigger IDs (e.g. Ft0123ABCD) from list_featured_workflows, up to 15.",
                },
            },
            "required": ["channel_id", "trigger_ids"],
        },
        "required_scopes": [SCOPE_BOOKMARKS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_featured_workflows",
        "provider": "slack",
        "description": "Replace a channel's featured workflows; an empty list removes them all",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID,
                "trigger_ids": {
                    **_TRIGGER_IDS,
                    "description": "Link trigger IDs (e.g. Ft0123ABCD) to feature, up to 15. Pass [] to clear.",
                },
            },
            "required": ["channel_id", "trigger_ids"],
        },
        "required_scopes": [SCOPE_BOOKMARKS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_agent_session_status",
        "provider": "slack",
        "description": "Set an agent session's status in a thread or code channel, starting it if new",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["active", "processing", "suspended", "closed"],
                    "description": "processing while working, active when ready, suspended when blocked.",
                },
                **_AGENT_SESSION,
                "title": {
                    "type": "string",
                    "maxLength": 200,
                    "description": "Title for a new session. Ignored if the session exists.",
                },
                "initiator_user_id": {
                    **_USER_ID,
                    "description": "Person who started a new session. User ID from list_users.",
                },
                "icon_emoji": {
                    "type": "string",
                    "description": "Emoji for the agent's icon (e.g. :robot_face:). Needs chat:write.customize.",
                },
                "icon_url": {
                    "type": "string",
                    "description": "Image URL for the agent's icon. Needs chat:write.customize.",
                },
                "username": {
                    "type": "string",
                    "maxLength": 200,
                    "description": "Display name for the agent. Needs chat:write.customize.",
                },
            },
            "required": ["status"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.rename_agent_session",
        "provider": "slack",
        "description": "Rename an agent session; for a code channel this renames the channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 200,
                    "description": "New session title (1 to 200 characters).",
                },
                **_AGENT_SESSION,
            },
            "required": ["title"],
        },
        "required_scopes": [SCOPE_CHAT_WRITE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.create_code_channel",
        "provider": "slack",
        "description": "Create a code channel for an agent session, linked to the message that started it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Channel display name. Optional when an origin message is given.",
                },
                "origin_channel_id": {
                    **_CHANNEL_ID,
                    "description": "Channel of the message that started the session. Channel ID from list_channels.",
                },
                "origin_message_ts": {
                    **_TS,
                    "description": "The ts of the message that started the session. Pass with origin_channel_id.",
                },
                "session_id": {
                    "type": "string",
                    "description": "Your own session ID. Repeating it returns the same channel instead of a new one.",
                },
                "is_private": {
                    "type": "boolean",
                    "description": "Make the channel private. Defaults to the origin channel's privacy.",
                },
                "team_id": {
                    "type": "string",
                    "description": "Workspace ID (e.g. T0123ABCD) for org installs without an origin channel.",
                },
            },
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.archive_code_channel",
        "provider": "slack",
        "description": "Archive a code channel when its agent session is done",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CODE_CHANNEL_ID,
                "summary_message_ts": {
                    "type": "string",
                    "description": "The ts of a summary message in the channel to share back to the origin.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.get_code_channel_canvas",
        "provider": "slack",
        "description": "Read a code channel canvas as Markdown, with its open comment threads",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CODE_CHANNEL_ID,
                "canvas_id": _CODE_CANVAS_ID,
                "include_resolved": {
                    "type": "boolean",
                    "description": "Also include resolved comment threads.",
                },
            },
            "required": ["channel_id", "canvas_id"],
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.set_code_channel_canvas_content",
        "provider": "slack",
        "description": "Replace a code channel canvas with new Markdown, keeping comments on unchanged parts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CODE_CHANNEL_ID,
                "canvas_id": _CODE_CANVAS_ID,
                "content": {
                    "type": "string",
                    "description": "The whole canvas as Markdown. Slack applies only the changed sections.",
                },
            },
            "required": ["channel_id", "canvas_id", "content"],
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.list_code_channel_views",
        "provider": "slack",
        "description": "List the view tabs attached to a code channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CODE_CHANNEL_ID},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.set_code_channel_view",
        "provider": "slack",
        "description": "Add or update a view tab in a code channel: HTML, a diff, blocks, a canvas or a PR",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CODE_CHANNEL_ID,
                "type": {
                    "type": "string",
                    "enum": ["html", "diff", "block_kit", "canvas", "pull_request"],
                    "default": "html",
                    "description": "What the tab shows. Decides which other fields are needed.",
                },
                "view_key": {
                    "type": "string",
                    "description": "Your stable key for the tab (e.g. a file path). Needed for html, block_kit, canvas.",
                },
                "content": {
                    "type": "string",
                    "description": "A full HTML document for html, or unified diff text for diff (1 MB max).",
                },
                "blocks": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Block Kit blocks for a block_kit tab.",
                },
                "canvas_id": {
                    **_CANVAS_ID,
                    "description": "Canvas to show in a canvas tab. Canvas ID from create_canvas.",
                },
                "access_level": {
                    "type": "string",
                    "enum": ["read", "write", "comment"],
                    "description": "Channel access to a canvas tab. Defaults to write.",
                },
                "agent_content_hash": {
                    "type": "string",
                    "description": "Your hash of the canvas text you last wrote, to spot edits by people.",
                },
                "pr_url": {
                    "type": "string",
                    "description": "Pull request URL for a pull_request tab.",
                },
                "base_branch": {
                    "type": "string",
                    "description": "Base branch label shown on a diff tab.",
                },
                "head_branch": {
                    "type": "string",
                    "description": "Head branch label shown on a diff tab.",
                },
                "name": {
                    "type": "string",
                    "description": "Tab label. Defaults to the last part of view_key.",
                },
                "csp_resource_domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Extra https origins an html tab loads scripts, styles or images from.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.remove_code_channel_view",
        "provider": "slack",
        "description": "Remove a view tab from a code channel and delete its content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CODE_CHANNEL_ID,
                "view_key": {
                    "type": "string",
                    "description": "The view_key of the tab, from list_code_channel_views. Or pass view_id.",
                },
                "view_id": {
                    "type": "string",
                    "description": "The view_id of the tab, from list_code_channel_views. Use instead of view_key.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_code_channel_commands",
        "provider": "slack",
        "description": "Replace the slash commands the agent offers in a code channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CODE_CHANNEL_ID,
                "commands": {
                    "type": "array",
                    "maxItems": 10,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "description": {"type": "string"},
                            "argument_hint": {"type": "string"},
                        },
                        "required": ["name"],
                    },
                    "description": "The full command list, each with a name and optional description. [] clears it.",
                },
            },
            "required": ["channel_id", "commands"],
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.set_code_channel_properties",
        "provider": "slack",
        "description": "Set a code channel's context bar and other agent properties",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CODE_CHANNEL_ID,
                "context_bar_items": {
                    "type": "array",
                    "maxItems": 5,
                    "items": {"type": "object"},
                    "description": "Context bar items (key, label, icon, url). Replaces the whole bar, up to 5.",
                },
                "code_channel": {
                    "type": "object",
                    "description": "Other code channel properties to change. Only the fields sent change.",
                },
                "agent_resource": {
                    "type": "object",
                    "description": "Agent resource properties to change. Only the fields sent change.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_CODE_CHANNELS_MANAGE],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.present_work_object_details",
        "provider": "slack",
        "description": "Send the details shown in a Work Object's flexpane to the person who opened it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_id": {
                    **_WORK_OBJECT_TRIGGER_ID,
                    "description": "The trigger_id from the entity_details_requested event.",
                },
                "metadata": {
                    "type": "object",
                    "description": "Work Object metadata: entity_type, url, external_ref and entity_payload.",
                },
                **_WORK_OBJECT_ANSWER,
            },
            "required": ["trigger_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.present_work_object_comments",
        "provider": "slack",
        "description": "Send the comments shown in a Work Object's flexpane to the person viewing it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_id": {
                    **_WORK_OBJECT_TRIGGER_ID,
                    "description": "The trigger_id from the entity_comments_requested event.",
                },
                "comments": {
                    "type": "array",
                    "maxItems": 100,
                    "items": {"type": "object"},
                    "description": "Comments, each with id, sender, timestamp and comment text or blocks.",
                },
                "cursor": {
                    "type": "string",
                    "description": "Your cursor for the next page. Slack sends it back when more are needed.",
                },
                "can_post_comment": {
                    "type": "boolean",
                    "description": "The person may post new comments.",
                },
                "delete_action_id": {
                    "type": "string",
                    "description": "Block action_id Slack sends when someone deletes a comment.",
                },
                **_WORK_OBJECT_ANSWER,
            },
            "required": ["trigger_id", "comments"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.acknowledge_work_object_comment",
        "provider": "slack",
        "description": "Confirm to the person that your service saved, edited or deleted their comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_id": {
                    **_WORK_OBJECT_TRIGGER_ID,
                    "description": "The trigger_id from the comment's view_submission or block_actions payload.",
                },
                "comment": {
                    "type": "object",
                    "description": "The saved comment, for a post or an edit.",
                },
                "error": {
                    "type": "string",
                    "description": "Why the change failed. Use instead of comment.",
                },
            },
            "required": ["trigger_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "slack.search_workspace",
        "provider": "slack",
        "description": "Search messages, files, channels and people for a request a person just made",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The person's question or search terms. Slack search filters work here.",
                },
                "action_token": {
                    "type": "string",
                    "description": "The action_token from the message event that asked for the search.",
                },
                "content_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["messages", "files", "channels", "users"],
                    },
                    "default": ["messages"],
                    "description": "What to search. files and users need their own search scope.",
                },
                "channel_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["public_channel", "private_channel", "mpim", "im"],
                    },
                    "default": ["public_channel"],
                    "description": "Conversation types to search in.",
                },
                "term_clauses": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 5,
                    "description": "Up to 5 clauses of search terms; every clause must match.",
                },
                "modifiers": {
                    "type": "string",
                    "description": "Filters for term_clauses as modifier:value pairs (e.g. has:pin).",
                },
                "context_channel_id": {
                    **_CHANNEL_ID,
                    "description": "Channel the person asked from, to scope the search. Channel ID from list_channels.",
                },
                "after": {
                    "type": "integer",
                    "description": "Only results after this Unix timestamp (e.g. 1718000000).",
                },
                "before": {
                    "type": "integer",
                    "description": "Only results before this Unix timestamp (e.g. 1718100000).",
                },
                "sort": {
                    "type": "string",
                    "enum": ["score", "timestamp"],
                    "default": "score",
                    "description": "Sort by relevance (score) or time. Semantic search needs score.",
                },
                "sort_dir": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "desc",
                    "description": "Sort direction.",
                },
                "include_bots": {
                    "type": "boolean",
                    "description": "Include messages from bots.",
                },
                "include_deleted_users": {
                    "type": "boolean",
                    "description": "Include deactivated people in people results.",
                },
                "include_context_messages": {
                    "type": "boolean",
                    "description": "Include messages just before and after each match.",
                },
                "include_message_blocks": {
                    "type": "boolean",
                    "description": "Include each message's Block Kit blocks.",
                },
                "include_archived_channels": {
                    "type": "boolean",
                    "description": "Include archived channels.",
                },
                "highlight": {
                    "type": "boolean",
                    "description": "Highlight the matched terms in results.",
                },
                "disable_semantic_search": {
                    "type": "boolean",
                    "description": "Use keyword search only.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "default": 20,
                    "description": "Maximum results per page (1 to 20).",
                },
                "cursor": _CURSOR,
            },
            "required": ["query", "action_token"],
        },
        "required_scopes": [SCOPE_SEARCH_READ_PUBLIC],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.get_search_info",
        "provider": "slack",
        "description": "Check whether the workspace supports AI (semantic) search",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_SEARCH_READ_PUBLIC],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.check_contact_discoverable",
        "provider": "slack",
        "description": "Check whether an email belongs to someone you can find for Slack Connect",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "description": "Email address to check. Only a yes or no comes back.",
                },
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_CONNECT_MANAGE, SCOPE_TEAM_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.map_enterprise_user_ids",
        "provider": "slack",
        "description": "Map local user IDs to Enterprise organization IDs after a workspace migration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_ids": {
                    **_USER_IDS,
                    "maxItems": 400,
                    "description": "User IDs (e.g. U0123ABCD) from list_users, up to 400.",
                },
                "to_old": {
                    "type": "boolean",
                    "description": "Map global W IDs back to local U IDs instead.",
                },
                "team_id": {
                    "type": "string",
                    "description": "Workspace ID (e.g. T0123ABCD). Needed for org installs.",
                },
            },
            "required": ["user_ids"],
        },
        "required_scopes": [SCOPE_TOKENS_BASIC],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "slack.validate_blocks",
        "provider": "slack",
        "description": "Check Block Kit blocks, a message or a view against Slack's schema before sending",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "blocks": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Block Kit blocks to check. Pass one of blocks, message or view.",
                },
                "message": {
                    "type": "object",
                    "description": "A message payload with blocks to check.",
                },
                "view": {
                    **_VIEW,
                    "description": "A modal or Home tab view payload to check.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]
