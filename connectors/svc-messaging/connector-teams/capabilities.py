"""Microsoft Teams capability declarations for the ConnectorService contract."""

SCOPE_TEAM_READ = "https://graph.microsoft.com/Team.ReadBasic.All"
SCOPE_CHANNEL_MESSAGE_READ = "https://graph.microsoft.com/ChannelMessage.Read.All"
SCOPE_CHANNEL_MESSAGE_SEND = "https://graph.microsoft.com/ChannelMessage.Send"
SCOPE_CHAT_READ = "https://graph.microsoft.com/Chat.Read"
SCOPE_CHAT_READWRITE = "https://graph.microsoft.com/Chat.ReadWrite"
SCOPE_ONLINE_MEETING_READ = "https://graph.microsoft.com/OnlineMeetings.Read"
SCOPE_ONLINE_MEETING_RW = "https://graph.microsoft.com/OnlineMeetings.ReadWrite"
SCOPE_ONLINE_MEETING_ATTENDANCE_READ = (
    "https://graph.microsoft.com/OnlineMeetingArtifact.Read.All"
)
SCOPE_TEAM_MEMBER_READ = "https://graph.microsoft.com/TeamMember.Read.All"
SCOPE_CHAT_MEMBER_READ = "https://graph.microsoft.com/ChatMember.Read"
SCOPE_USER_READ = "https://graph.microsoft.com/User.Read"
SCOPE_PRESENCE_READ = "https://graph.microsoft.com/Presence.Read"
SCOPE_PRESENCE_READ_ALL = "https://graph.microsoft.com/Presence.Read.All"
SCOPE_PRESENCE_RW = "https://graph.microsoft.com/Presence.ReadWrite"
SCOPE_TEAM_CREATE = "https://graph.microsoft.com/Team.Create"
SCOPE_TEAM_SETTINGS_RW = "https://graph.microsoft.com/TeamSettings.ReadWrite.All"
SCOPE_TEAM_MEMBER_RW = "https://graph.microsoft.com/TeamMember.ReadWrite.All"
SCOPE_CHANNEL_READ_BASIC = "https://graph.microsoft.com/Channel.ReadBasic.All"
SCOPE_CHANNEL_CREATE = "https://graph.microsoft.com/Channel.Create"
SCOPE_CHANNEL_SETTINGS_RW = "https://graph.microsoft.com/ChannelSettings.ReadWrite.All"
SCOPE_CHANNEL_DELETE = "https://graph.microsoft.com/Channel.Delete.All"
SCOPE_CHANNEL_MEMBER_READ = "https://graph.microsoft.com/ChannelMember.Read.All"
SCOPE_CHANNEL_MEMBER_RW = "https://graph.microsoft.com/ChannelMember.ReadWrite.All"
SCOPE_CHANNEL_MESSAGE_RW = "https://graph.microsoft.com/ChannelMessage.ReadWrite"
SCOPE_FILES_READ_ALL = "https://graph.microsoft.com/Files.Read.All"
SCOPE_CHAT_MEMBER_RW = "https://graph.microsoft.com/ChatMember.ReadWrite"
SCOPE_MEETING_TRANSCRIPT_READ = (
    "https://graph.microsoft.com/OnlineMeetingTranscript.Read.All"
)
SCOPE_MEETING_RECORDING_READ = (
    "https://graph.microsoft.com/OnlineMeetingRecording.Read.All"
)
SCOPE_TEAMS_ACTIVITY_SEND = "https://graph.microsoft.com/TeamsActivity.Send"
SCOPE_APP_CATALOG_READ = "https://graph.microsoft.com/AppCatalog.Read.All"
SCOPE_APP_CATALOG_RW = "https://graph.microsoft.com/AppCatalog.ReadWrite.All"
SCOPE_APP_INSTALL_READ_TEAM = (
    "https://graph.microsoft.com/TeamsAppInstallation.ReadForTeam"
)
SCOPE_APP_INSTALL_RW_TEAM = (
    "https://graph.microsoft.com/TeamsAppInstallation.ReadWriteForTeam"
)
SCOPE_APP_INSTALL_READ_CHAT = (
    "https://graph.microsoft.com/TeamsAppInstallation.ReadForChat"
)
SCOPE_APP_INSTALL_RW_CHAT = (
    "https://graph.microsoft.com/TeamsAppInstallation.ReadWriteForChat"
)
SCOPE_APP_INSTALL_READ_USER = (
    "https://graph.microsoft.com/TeamsAppInstallation.ReadForUser"
)
SCOPE_APP_INSTALL_RW_USER = (
    "https://graph.microsoft.com/TeamsAppInstallation.ReadWriteForUser"
)
SCOPE_APP_SETTINGS_READ = "https://graph.microsoft.com/TeamworkAppSettings.Read.All"
SCOPE_APP_SETTINGS_RW = "https://graph.microsoft.com/TeamworkAppSettings.ReadWrite.All"
SCOPE_TABS_READ = "https://graph.microsoft.com/TeamsTab.Read.All"
SCOPE_TABS_CREATE = "https://graph.microsoft.com/TeamsTab.Create"
SCOPE_TABS_RW = "https://graph.microsoft.com/TeamsTab.ReadWrite.All"
SCOPE_TAGS_READ = "https://graph.microsoft.com/TeamworkTag.Read"
SCOPE_TAGS_RW = "https://graph.microsoft.com/TeamworkTag.ReadWrite"
SCOPE_GROUP_RW = "https://graph.microsoft.com/Group.ReadWrite.All"
SCOPE_SCHEDULE_READ = "https://graph.microsoft.com/Schedule.Read.All"
SCOPE_SCHEDULE_RW = "https://graph.microsoft.com/Schedule.ReadWrite.All"
SCOPE_USER_READ_ALL = "https://graph.microsoft.com/User.Read.All"
SCOPE_USER_RW_ALL = "https://graph.microsoft.com/User.ReadWrite.All"
SCOPE_WORKFORCE_READ = "https://graph.microsoft.com/WorkforceIntegration.Read.All"
SCOPE_WORKFORCE_RW = "https://graph.microsoft.com/WorkforceIntegration.ReadWrite.All"
SCOPE_VIRTUAL_EVENT_READ = "https://graph.microsoft.com/VirtualEvent.Read"
SCOPE_VIRTUAL_EVENT_RW = "https://graph.microsoft.com/VirtualEvent.ReadWrite"
SCOPE_CHAT_DELETE = "https://graph.microsoft.com/Chat.ManageDeletion.All"
SCOPE_CHAT_RW_ALL = "https://graph.microsoft.com/Chat.ReadWrite.All"
SCOPE_CHAT_MESSAGE_SEND = "https://graph.microsoft.com/ChatMessage.Send"
SCOPE_CHANNEL_APPS_MANAGE = (
    "https://graph.microsoft.com/TeamsAppInstallation.ManageSelectedForTeam"
)
SCOPE_TEAMWORK_READ = "https://graph.microsoft.com/Teamwork.Read.All"
SCOPE_USER_TEAMWORK_READ = "https://graph.microsoft.com/UserTeamwork.Read"
SCOPE_TARGETED_MESSAGE_RW = (
    "https://graph.microsoft.com/TeamworkTargetedMessage.ReadWrite"
)
SCOPE_OFFLINE = "offline_access"

_TEAM_READ = [SCOPE_TEAM_READ, SCOPE_CHANNEL_MESSAGE_READ, SCOPE_OFFLINE]
_CHANNEL_SEND = [SCOPE_TEAM_READ, SCOPE_CHANNEL_MESSAGE_SEND, SCOPE_OFFLINE]
_CHAT_READ = [SCOPE_CHAT_READ, SCOPE_OFFLINE]
_CHAT_RW = [SCOPE_CHAT_READWRITE, SCOPE_OFFLINE]
_MEETINGS_READ = [SCOPE_ONLINE_MEETING_READ, SCOPE_OFFLINE]
_MEETINGS_RW = [SCOPE_ONLINE_MEETING_RW, SCOPE_OFFLINE]
_MEETINGS_ATTENDANCE = [
    SCOPE_ONLINE_MEETING_READ,
    SCOPE_ONLINE_MEETING_ATTENDANCE_READ,
    SCOPE_OFFLINE,
]
_TEAM_MEMBERS = [SCOPE_TEAM_MEMBER_READ, SCOPE_OFFLINE]
_CHAT_MEMBERS = [SCOPE_CHAT_MEMBER_READ, SCOPE_OFFLINE]
_USER_READ = [SCOPE_USER_READ, SCOPE_OFFLINE]
_PRESENCE_READ = [SCOPE_PRESENCE_READ, SCOPE_OFFLINE]
_PRESENCE_READ_ALL = [SCOPE_PRESENCE_READ_ALL, SCOPE_OFFLINE]
_PRESENCE_RW = [SCOPE_PRESENCE_RW, SCOPE_OFFLINE]

_TEAM_BASIC = [SCOPE_TEAM_READ, SCOPE_OFFLINE]
_TEAM_CREATE = [SCOPE_TEAM_CREATE, SCOPE_OFFLINE]
_TEAM_SETTINGS = [SCOPE_TEAM_SETTINGS_RW, SCOPE_OFFLINE]
_TEAM_MEMBERS_RW = [SCOPE_TEAM_MEMBER_RW, SCOPE_OFFLINE]

_TEAM_ID = {
    "type": "string",
    "description": "Team ID from teams.list_teams.",
    "x-enum-from": "teams.list_teams",
    "x-enum-value-path": "$.teams[*].id",
    "x-enum-label-path": "$.teams[*].display_name",
}
_TEAM_MEMBERSHIP_ID = {
    "type": "string",
    "description": "Membership ID (id, not user_id) from teams.list_team_members.",
    "x-enum-from": "teams.list_team_members",
    "x-enum-value-path": "$.members[*].id",
    "x-enum-label-path": "$.members[*].display_name",
}
_MEMBER_ROLE = {
    "type": "string",
    "enum": ["member", "owner"],
    "default": "member",
    "description": "Role to give the member.",
}
_VISIBILITY = {
    "type": "string",
    "enum": ["private", "public"],
    "description": "Who can find and join the team.",
}

_CHANNEL_BASIC = [SCOPE_CHANNEL_READ_BASIC, SCOPE_OFFLINE]
_CHANNEL_CREATE = [SCOPE_CHANNEL_CREATE, SCOPE_OFFLINE]
_CHANNEL_SETTINGS = [SCOPE_CHANNEL_SETTINGS_RW, SCOPE_OFFLINE]
_CHANNEL_DELETE = [SCOPE_CHANNEL_DELETE, SCOPE_OFFLINE]
_CHANNEL_MEMBERS = [SCOPE_CHANNEL_MEMBER_READ, SCOPE_OFFLINE]
_CHANNEL_MEMBERS_RW = [SCOPE_CHANNEL_MEMBER_RW, SCOPE_OFFLINE]
_CHANNEL_FILES = [SCOPE_FILES_READ_ALL, SCOPE_OFFLINE]
_CHANNEL_MESSAGES_READ = [SCOPE_CHANNEL_MESSAGE_READ, SCOPE_OFFLINE]
_CHANNEL_MESSAGES_SEND = [SCOPE_CHANNEL_MESSAGE_SEND, SCOPE_OFFLINE]
_CHANNEL_MESSAGES_RW = [SCOPE_CHANNEL_MESSAGE_RW, SCOPE_OFFLINE]

_CHANNEL_ID = {
    "type": "string",
    "description": "Channel ID from teams.list_channels.",
    "x-enum-from": "teams.list_channels",
    "x-enum-value-path": "$.channels[*].id",
    "x-enum-label-path": "$.channels[*].display_name",
}
_CHANNEL_MEMBERSHIP_ID = {
    "type": "string",
    "description": "Membership ID (id, not user_id) from teams.list_channel_members.",
    "x-enum-from": "teams.list_channel_members",
    "x-enum-value-path": "$.members[*].id",
    "x-enum-label-path": "$.members[*].display_name",
}
_CHANNEL_MESSAGE_ID = {
    "type": "string",
    "description": "Top-level message ID from teams.list_channel_messages.",
    "x-enum-from": "teams.list_channel_messages",
    "x-enum-value-path": "$.messages[*].id",
    "x-enum-label-path": "$.messages[*].body.content",
}
_REPLY_ID = {
    "type": "string",
    "description": "Reply ID from teams.list_message_replies. Omit to target the top-level message.",
}
_NEXT_LINK = {
    "type": "string",
    "description": "next_link from a previous page of this list. Keep the other params the same.",
}
_BODY = {
    "type": "string",
    "description": "Message text, or HTML when body_type is html.",
}
_BODY_TYPE = {
    "type": "string",
    "enum": ["text", "html"],
    "default": "text",
    "description": "Format of body.",
}
_IMPORTANCE = {
    "type": "string",
    "enum": ["normal", "high", "urgent"],
    "description": "Message importance shown to readers.",
}
_REACTION = {
    "type": "string",
    "description": "Reaction emoji as a Unicode character (e.g. 👍) or like, heart, laugh.",
}
_SET_SITE_READ_ONLY = {
    "type": "boolean",
    "description": "Also make the SharePoint site read-only for members.",
}
_CHANNEL_FILTER = {
    "type": "string",
    "description": "OData filter (e.g. membershipType eq 'shared').",
}

_CHAT_MEMBERS_RW = [SCOPE_CHAT_MEMBER_RW, SCOPE_OFFLINE]
_CHAT_RW_SELF = [SCOPE_CHAT_READWRITE, SCOPE_USER_READ, SCOPE_OFFLINE]

_CHAT_ID = {
    "type": "string",
    "description": "Chat ID from teams.list_chats.",
    "x-enum-from": "teams.list_chats",
    "x-enum-value-path": "$.chats[*].id",
    "x-enum-label-path": "$.chats[*].topic",
}
_CHAT_MESSAGE_ID = {
    "type": "string",
    "description": "Message ID from teams.list_chat_messages.",
    "x-enum-from": "teams.list_chat_messages",
    "x-enum-value-path": "$.messages[*].id",
    "x-enum-label-path": "$.messages[*].body.content",
}
_CHAT_MEMBERSHIP_ID = {
    "type": "string",
    "description": "Membership ID (id, not user_id) from teams.list_chat_members.",
    "x-enum-from": "teams.list_chat_members",
    "x-enum-value-path": "$.members[*].id",
    "x-enum-label-path": "$.members[*].display_name",
}
_SELF_USER_ID = {
    "type": "string",
    "description": "Your user ID from teams.get_me. Looked up when omitted.",
}
_SELF_TENANT_ID = {
    "type": "string",
    "description": "Your tenant ID. Looked up from your organization when omitted.",
}

_MEETING_TRANSCRIPTS = [SCOPE_MEETING_TRANSCRIPT_READ, SCOPE_OFFLINE]
_MEETING_RECORDINGS = [SCOPE_MEETING_RECORDING_READ, SCOPE_OFFLINE]

_MEETING_ID = {
    "type": "string",
    "description": "Online meeting ID from teams.create_meeting or teams.find_meeting_by_join_url.",
}
_REPORT_ID = {
    "type": "string",
    "description": "Attendance report ID from teams.list_attendance_reports.",
    "x-enum-from": "teams.list_attendance_reports",
    "x-enum-value-path": "$.reports[*].id",
    "x-enum-label-path": "$.reports[*].meeting_start_at",
}
_TRANSCRIPT_ID = {
    "type": "string",
    "description": "Transcript ID from teams.list_transcripts.",
    "x-enum-from": "teams.list_transcripts",
    "x-enum-value-path": "$.transcripts[*].id",
    "x-enum-label-path": "$.transcripts[*].created_at",
}
_RECORDING_ID = {
    "type": "string",
    "description": "Recording ID from teams.list_recordings.",
    "x-enum-from": "teams.list_recordings",
    "x-enum-value-path": "$.recordings[*].id",
    "x-enum-label-path": "$.recordings[*].created_at",
}

_ACTIVITY_SEND = [SCOPE_TEAMS_ACTIVITY_SEND, SCOPE_OFFLINE]

_ACTIVITY_PROPS = {
    "activity_type": {
        "type": "string",
        "description": "Activity type declared in your Teams app manifest (e.g. taskCreated).",
    },
    "preview_text": {
        "type": "string",
        "description": "Short text shown in the activity feed card.",
    },
    "topic_source": {
        "type": "string",
        "enum": ["entityUrl", "text"],
        "default": "entityUrl",
        "description": "entityUrl when topic_value is a Graph URL, text for free text.",
    },
    "topic_value": {
        "type": "string",
        "description": "Graph URL of the item (e.g. https://graph.microsoft.com/v1.0/teams/ID) or topic text.",
    },
    "topic_web_url": {
        "type": "string",
        "description": "Teams deep link opened on click. Required when topic_source is text.",
    },
    "template_parameters": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": 'Values for the placeholders in the manifest template (e.g. {"taskId": "12"}).',
    },
    "teams_app_id": {
        "type": "string",
        "description": "Catalog ID of the Teams app sending it, if more than one is installed.",
    },
}
_RECIPIENT_USER_ID = {
    "type": "string",
    "description": "User object ID to notify. Used when recipient_type is user.",
}

_TOP_50 = {
    "type": "integer",
    "minimum": 1,
    "maximum": 50,
    "default": 50,
    "description": "Maximum number of items to return (1 to 50).",
}
_TOP_250 = {
    "type": "integer",
    "minimum": 1,
    "maximum": 250,
    "default": 50,
    "description": "Maximum number of items to return (1 to 250).",
}
_USER_ID = {
    "type": "string",
    "description": "User object ID or UPN (e.g. alice@contoso.com) from a members list.",
}

_APP_CATALOG_READ = [SCOPE_APP_CATALOG_READ, SCOPE_OFFLINE]
_APP_CATALOG_RW = [SCOPE_APP_CATALOG_RW, SCOPE_OFFLINE]
_TEAM_APPS_READ = [SCOPE_APP_INSTALL_READ_TEAM, SCOPE_OFFLINE]
_TEAM_APPS_RW = [SCOPE_APP_INSTALL_RW_TEAM, SCOPE_OFFLINE]
_CHAT_APPS_READ = [SCOPE_APP_INSTALL_READ_CHAT, SCOPE_OFFLINE]
_CHAT_APPS_RW = [SCOPE_APP_INSTALL_RW_CHAT, SCOPE_OFFLINE]
_USER_APPS_READ = [SCOPE_APP_INSTALL_READ_USER, SCOPE_USER_READ, SCOPE_OFFLINE]
_USER_APPS_RW = [SCOPE_APP_INSTALL_RW_USER, SCOPE_USER_READ, SCOPE_OFFLINE]
_APP_SETTINGS_READ = [SCOPE_APP_SETTINGS_READ, SCOPE_OFFLINE]
_APP_SETTINGS_RW = [SCOPE_APP_SETTINGS_RW, SCOPE_OFFLINE]

_CATALOG_APP_ID = {
    "type": "string",
    "description": "Catalog app ID (id, not external_id) from teams.list_catalog_apps.",
    "x-enum-from": "teams.list_catalog_apps",
    "x-enum-value-path": "$.apps[*].id",
    "x-enum-label-path": "$.apps[*].display_name",
}
_TEAM_APP_INSTALLATION_ID = {
    "type": "string",
    "description": "Installation ID from teams.list_team_apps.",
    "x-enum-from": "teams.list_team_apps",
    "x-enum-value-path": "$.apps[*].id",
    "x-enum-label-path": "$.apps[*].display_name",
}
_CHAT_APP_INSTALLATION_ID = {
    "type": "string",
    "description": "Installation ID from teams.list_chat_apps.",
    "x-enum-from": "teams.list_chat_apps",
    "x-enum-value-path": "$.apps[*].id",
    "x-enum-label-path": "$.apps[*].display_name",
}
_USER_APP_INSTALLATION_ID = {
    "type": "string",
    "description": "Installation ID from teams.list_user_apps.",
    "x-enum-from": "teams.list_user_apps",
    "x-enum-value-path": "$.apps[*].id",
    "x-enum-label-path": "$.apps[*].display_name",
}
_APPS_USER_ID = {
    "type": "string",
    "description": "User object ID or UPN. Defaults to you, looked up with teams.get_me.",
}
_RSC_PERMISSIONS = {
    "type": "array",
    "description": "Resource-specific permissions to consent to, from the app's authorization in the catalog.",
    "items": {
        "type": "object",
        "properties": {
            "permission_value": {
                "type": "string",
                "description": "Permission name (e.g. ChannelMessage.Read.Group).",
            },
            "permission_type": {
                "type": "string",
                "enum": ["delegated", "application"],
                "description": "Whether the permission is delegated or application.",
            },
        },
        "required": ["permission_value", "permission_type"],
    },
}

_TABS_READ = [SCOPE_TABS_READ, SCOPE_OFFLINE]
_TABS_CREATE = [SCOPE_TABS_CREATE, SCOPE_OFFLINE]
_TABS_RW = [SCOPE_TABS_RW, SCOPE_OFFLINE]
_TAGS_READ = [SCOPE_TAGS_READ, SCOPE_OFFLINE]
_TAGS_RW = [SCOPE_TAGS_RW, SCOPE_OFFLINE]

_CHANNEL_TAB_ID = {
    "type": "string",
    "description": "Tab ID from teams.list_channel_tabs.",
    "x-enum-from": "teams.list_channel_tabs",
    "x-enum-value-path": "$.tabs[*].id",
    "x-enum-label-path": "$.tabs[*].display_name",
}
_CHAT_TAB_ID = {
    "type": "string",
    "description": "Tab ID from teams.list_chat_tabs.",
    "x-enum-from": "teams.list_chat_tabs",
    "x-enum-value-path": "$.tabs[*].id",
    "x-enum-label-path": "$.tabs[*].display_name",
}
_TAB_PROPS = {
    "display_name": {"type": "string", "description": "Tab name shown in Teams."},
    "entity_id": {
        "type": "string",
        "description": "Your app's ID for the content shown in the tab.",
    },
    "content_url": {
        "type": "string",
        "description": "HTTPS URL loaded inside the tab.",
    },
    "website_url": {
        "type": "string",
        "description": "HTTPS URL opened when the user picks Go to website.",
    },
    "remove_url": {
        "type": "string",
        "description": "HTTPS URL loaded when the tab is removed.",
    },
}
_TAB_APP_ID = {
    "type": "string",
    "description": "Catalog app ID of an app installed where the tab goes, from teams.list_catalog_apps.",
    "x-enum-from": "teams.list_catalog_apps",
    "x-enum-value-path": "$.apps[*].id",
    "x-enum-label-path": "$.apps[*].display_name",
}

_TAG_ID = {
    "type": "string",
    "description": "Tag ID from teams.list_tags.",
    "x-enum-from": "teams.list_tags",
    "x-enum-value-path": "$.tags[*].id",
    "x-enum-label-path": "$.tags[*].display_name",
}
_TAG_MEMBER_ID = {
    "type": "string",
    "description": "Tag member ID (id, not user_id) from teams.list_tag_members.",
    "x-enum-from": "teams.list_tag_members",
    "x-enum-value-path": "$.members[*].id",
    "x-enum-label-path": "$.members[*].display_name",
}

_SHARED_TEAM_ID = {
    "type": "string",
    "description": "Team ID the channel is shared with, from teams.list_channel_shared_teams.",
    "x-enum-from": "teams.list_channel_shared_teams",
    "x-enum-value-path": "$.teams[*].id",
    "x-enum-label-path": "$.teams[*].display_name",
}

_GROUP_RW = [SCOPE_GROUP_RW, SCOPE_OFFLINE]
_BULK_USER_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "maxItems": 200,
    "description": "User object IDs, such as user_id from teams.list_team_members.",
}

_SCHEDULE_READ = [SCOPE_SCHEDULE_READ, SCOPE_OFFLINE]
_SCHEDULE_RW = [SCOPE_SCHEDULE_RW, SCOPE_OFFLINE]
_SHIFT_PREFS_READ = [SCOPE_USER_READ_ALL, SCOPE_OFFLINE]
_SHIFT_PREFS_RW = [SCOPE_USER_RW_ALL, SCOPE_OFFLINE]
_WORKFORCE_READ = [SCOPE_WORKFORCE_READ, SCOPE_OFFLINE]
_WORKFORCE_RW = [SCOPE_WORKFORCE_RW, SCOPE_OFFLINE]


def _enum_ref(cap_id: str, key: str, label: str, description: str) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": cap_id,
        "x-enum-value-path": f"$.{key}[*].id",
        "x-enum-label-path": f"$.{key}[*].{label}",
    }


def _flag(description: str) -> dict:
    return {"type": "boolean", "description": description}


_SCHEDULING_GROUP_ID = _enum_ref(
    "teams.list_scheduling_groups",
    "groups",
    "display_name",
    "Scheduling group ID from teams.list_scheduling_groups.",
)
_SHIFT_ID = _enum_ref(
    "teams.list_shifts",
    "shifts",
    "shared.display_name",
    "Shift ID from teams.list_shifts.",
)
_SENDER_SHIFT_ID = _enum_ref(
    "teams.list_shifts",
    "shifts",
    "shared.display_name",
    "ID of your own shift to give up, from teams.list_shifts.",
)
_RECIPIENT_SHIFT_ID = _enum_ref(
    "teams.list_shifts",
    "shifts",
    "shared.display_name",
    "ID of the coworker's shift you want in exchange, from teams.list_shifts.",
)
_OPEN_SHIFT_ID = _enum_ref(
    "teams.list_open_shifts",
    "open_shifts",
    "shared.display_name",
    "Open shift ID from teams.list_open_shifts.",
)
_TIME_OFF_ID = _enum_ref(
    "teams.list_times_off",
    "times_off",
    "user_id",
    "Time off ID from teams.list_times_off.",
)
_TIME_OFF_REASON_ID = _enum_ref(
    "teams.list_time_off_reasons",
    "reasons",
    "display_name",
    "Time off reason ID from teams.list_time_off_reasons.",
)
_TIME_OFF_REQUEST_ID = _enum_ref(
    "teams.list_time_off_requests",
    "requests",
    "sender_user_id",
    "Time off request ID from teams.list_time_off_requests.",
)
_SWAP_SHIFT_REQUEST_ID = _enum_ref(
    "teams.list_swap_shift_requests",
    "requests",
    "sender_user_id",
    "Swap request ID from teams.list_swap_shift_requests.",
)
_OFFER_SHIFT_REQUEST_ID = _enum_ref(
    "teams.list_offer_shift_requests",
    "requests",
    "sender_user_id",
    "Offer request ID from teams.list_offer_shift_requests.",
)
_OPEN_SHIFT_REQUEST_ID = _enum_ref(
    "teams.list_open_shift_requests",
    "requests",
    "sender_user_id",
    "Open shift request ID from teams.list_open_shift_requests.",
)
_TIME_CARD_ID = _enum_ref(
    "teams.list_time_cards",
    "time_cards",
    "user_id",
    "Time card ID from teams.list_time_cards.",
)
_DAY_NOTE_ID = _enum_ref(
    "teams.list_day_notes",
    "day_notes",
    "date",
    "Day note ID from teams.list_day_notes.",
)
_WORKFORCE_INTEGRATION_ID = _enum_ref(
    "teams.list_workforce_integrations",
    "integrations",
    "display_name",
    "Workforce integration ID from teams.list_workforce_integrations.",
)
_SCHEDULE_USER_ID = {
    "type": "string",
    "description": "User object ID of a team member, from teams.list_team_members user_id.",
    "x-enum-from": "teams.list_team_members",
    "x-enum-value-path": "$.members[*].user_id",
    "x-enum-label-path": "$.members[*].display_name",
}
_RECIPIENT_SCHEDULE_USER_ID = {
    **_SCHEDULE_USER_ID,
    "description": "User object ID of the coworker, from teams.list_team_members user_id.",
}
_PREFS_USER_ID = {
    "type": "string",
    "description": "User object ID (defaults to the signed-in user).",
}
_SCHEDULE_TIME_ZONE = {
    "type": "string",
    "description": "IANA time zone for the schedule (e.g. America/Chicago).",
}
_SCHEDULE_ENABLED = {
    "type": "boolean",
    "default": True,
    "description": "Whether the schedule is turned on for the team.",
}
_SCHEDULE_FLAG_TIME_CLOCK = _flag("Let members clock in and out with the time clock.")
_SCHEDULE_FLAG_OPEN = _flag("Allow open shifts that members can request.")
_SCHEDULE_FLAG_SWAP = _flag("Let members ask coworkers to swap shifts.")
_SCHEDULE_FLAG_OFFER = _flag("Let members offer their shifts to coworkers.")
_SCHEDULE_FLAG_TIME_OFF = _flag("Let members request time off.")
_START_DAY_OF_WEEK = {
    "type": "string",
    "enum": [
        "sunday",
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
    ],
    "description": "First day of the week in the schedule view.",
}
_SHARE_START = {
    "type": "string",
    "description": "Share items starting at or after this time (ISO 8601, e.g. 2026-03-02T00:00:00Z).",
}
_SHARE_END = {
    "type": "string",
    "description": "Share items ending at or before this time (ISO 8601).",
}
_NOTIFY_TEAM = {
    "type": "boolean",
    "default": False,
    "description": "Notify the whole team instead of only the people whose shifts changed.",
}
_GROUP_NAME = {
    "type": "string",
    "description": "Group name, usually a role (e.g. Cashiers).",
}
_GROUP_USER_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "User object IDs of the group's members, from teams.list_team_members user_id.",
}
_EXTERNAL_CODE = {
    "type": "string",
    "description": "Your own unique code for this item, such as an ID from a payroll system.",
}
_IS_ACTIVE = _flag("Whether the item can be used for new shifts and time off.")
_RANGE_START = {
    "type": "string",
    "description": "Only items starting at or after this time (ISO 8601, e.g. 2026-03-02T00:00:00Z).",
}
_RANGE_END = {
    "type": "string",
    "description": "Only items ending at or before this time (ISO 8601).",
}
_ITEM_START = {
    "type": "string",
    "description": "Start time in ISO 8601 UTC (e.g. 2026-03-02T09:00:00Z).",
}
_ITEM_END = {
    "type": "string",
    "description": "End time in ISO 8601 UTC (e.g. 2026-03-02T17:00:00Z).",
}
_SHIFT_LABEL = {
    "type": "string",
    "description": "Shift label shown on the schedule (e.g. Morning).",
}
_SHIFT_NOTES = {
    "type": "string",
    "description": "Notes for the person working the shift.",
}
_THEME = {
    "type": "string",
    "enum": [
        "white",
        "blue",
        "green",
        "purple",
        "pink",
        "yellow",
        "gray",
        "darkBlue",
        "darkGreen",
        "darkPurple",
        "darkPink",
        "darkYellow",
    ],
    "description": "Color shown on the schedule.",
}
_SHIFT_ACTIVITIES = {
    "type": "array",
    "description": "Parts of the shift, such as a lunch break or a training block.",
    "items": {
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "Your own code for the activity.",
            },
            "display_name": {
                "type": "string",
                "description": "Activity name (e.g. Lunch).",
            },
            "start_datetime": {
                "type": "string",
                "description": "Start time in ISO 8601 UTC.",
            },
            "end_datetime": {
                "type": "string",
                "description": "End time in ISO 8601 UTC.",
            },
            "is_paid": {
                "type": "boolean",
                "description": "Whether the activity is paid time.",
            },
            "theme": {
                "type": "string",
                "description": "Color, using the same values as theme.",
            },
        },
        "required": ["display_name", "start_datetime", "end_datetime"],
    },
}
_DRAFT = {
    "type": "boolean",
    "default": False,
    "description": "Save as a draft that only managers see until the schedule is shared.",
}
_OPEN_SLOT_COUNT = {
    "type": "integer",
    "minimum": 1,
    "description": "How many people can take this open shift.",
}
_REASON_NAME = {"type": "string", "description": "Reason name (e.g. Vacation)."}
_REASON_ICON = {
    "type": "string",
    "enum": [
        "none",
        "car",
        "calendar",
        "running",
        "plane",
        "firstAid",
        "doctor",
        "notWorking",
        "clock",
        "juryDuty",
        "globe",
        "cup",
        "phone",
        "weather",
        "umbrella",
        "piggyBank",
        "dog",
        "cake",
        "trafficCone",
        "pin",
        "sunny",
    ],
    "description": "Icon shown next to the reason.",
}
_REQUEST_STATE = {
    "type": "string",
    "enum": ["pending", "approved", "declined"],
    "description": "Only requests in this state.",
}
_SENDER_MESSAGE = {"type": "string", "description": "Note to the manager or coworker."}
_DECISION_MESSAGE = {
    "type": "string",
    "description": "Note to the requester shown with the decision.",
}
_TIME_CARD_STATE = {
    "type": "string",
    "enum": ["clockedIn", "onBreak", "clockedOut"],
    "description": "Only time cards in this state.",
}
_CLOCK_RANGE_START = {
    "type": "string",
    "description": "Only time cards clocked in at or after this time (ISO 8601).",
}
_CLOCK_IN = {
    "type": "string",
    "description": "Clock-in time in ISO 8601 UTC (e.g. 2026-03-02T09:00:00Z).",
}
_CLOCK_OUT = {"type": "string", "description": "Clock-out time in ISO 8601 UTC."}
_TIME_CARD_NOTES = {"type": "string", "description": "Notes on the whole time card."}
_EVENT_NOTES = {"type": "string", "description": "Note saved with this clock event."}
_AT_APPROVED_LOCATION = _flag("Whether the person is at an approved work location.")
_ON_BEHALF_OF = {
    "type": "string",
    "description": "User object ID to clock in for (defaults to the signed-in user).",
}
_DAY_NOTE_DATE = {"type": "string", "description": "Day the note is for (YYYY-MM-DD)."}
_DAY_NOTE_DATE_FILTER = {
    "type": "string",
    "description": "Only notes for this day (YYYY-MM-DD).",
}
_DAY_NOTE_TEXT = {"type": "string", "description": "Plain text of the note."}
_AVAILABILITY = {
    "type": "array",
    "description": "Weekly windows when the user can work. Replaces any existing windows.",
    "items": {
        "type": "object",
        "properties": {
            "days_of_week": {
                "type": "array",
                "items": {"type": "string", "enum": _START_DAY_OF_WEEK["enum"]},
                "description": "Days this window repeats on.",
            },
            "start_time": {
                "type": "string",
                "description": "Start time of day (HH:MM:SS).",
            },
            "end_time": {
                "type": "string",
                "description": "End time of day (HH:MM:SS).",
            },
            "time_zone": {
                "type": "string",
                "description": "IANA time zone (e.g. America/Chicago).",
            },
        },
        "required": ["days_of_week", "start_time", "end_time"],
    },
}
_WFI_NAME = {"type": "string", "description": "Name for the integration."}
_WFI_URL = {
    "type": "string",
    "description": "HTTPS callback URL that Shifts calls on changes.",
}
_WFI_API_VERSION = {
    "type": "integer",
    "minimum": 1,
    "default": 1,
    "description": "Callback API version your endpoint speaks (start with 1).",
}
_WFI_ACTIVE = _flag("Whether Shifts should call the integration.")
_WFI_ENTITY_VALUES = [
    "shift",
    "swapRequest",
    "userShiftPreferences",
    "openShift",
    "openShiftRequest",
    "offerShiftRequest",
    "timeCard",
    "timeOffReason",
    "timeOff",
    "timeOffRequest",
]
_WFI_ENTITIES = {
    "type": "array",
    "items": {"type": "string", "enum": _WFI_ENTITY_VALUES},
    "description": "Shifts entities that trigger a callback.",
}
_WFI_ELIGIBILITY = {
    "type": "array",
    "items": {
        "type": "string",
        "enum": ["swapRequest", "offerShiftRequest", "timeOffReason"],
    },
    "description": "Entities whose eligible options your endpoint filters.",
}
_WFI_SECRET = {
    "type": "string",
    "description": "Shared secret Shifts uses to sign callbacks. Never returned.",
}

_VIRTUAL_EVENTS_READ = [SCOPE_VIRTUAL_EVENT_READ, SCOPE_OFFLINE]
_VIRTUAL_EVENTS_RW = [SCOPE_VIRTUAL_EVENT_RW, SCOPE_OFFLINE]
_EVENT_ATTENDANCE = [SCOPE_ONLINE_MEETING_ATTENDANCE_READ, SCOPE_OFFLINE]

_WEBINAR_ID = _enum_ref(
    "teams.list_my_webinars",
    "webinars",
    "display_name",
    "Webinar ID from teams.list_my_webinars.",
)
_TOWNHALL_ID = _enum_ref(
    "teams.list_my_townhalls",
    "townhalls",
    "display_name",
    "Town hall ID from teams.list_my_townhalls.",
)
_WEBINAR_SESSION_ID = _enum_ref(
    "teams.list_webinar_sessions",
    "sessions",
    "subject",
    "Session ID from teams.list_webinar_sessions.",
)
_TOWNHALL_SESSION_ID = _enum_ref(
    "teams.list_townhall_sessions",
    "sessions",
    "subject",
    "Session ID from teams.list_townhall_sessions.",
)
_WEBINAR_PRESENTER_ID = _enum_ref(
    "teams.list_webinar_presenters",
    "presenters",
    "email",
    "Presenter ID from teams.list_webinar_presenters.",
)
_TOWNHALL_PRESENTER_ID = _enum_ref(
    "teams.list_townhall_presenters",
    "presenters",
    "email",
    "Presenter ID from teams.list_townhall_presenters.",
)
_QUESTION_ID = _enum_ref(
    "teams.list_webinar_registration_questions",
    "questions",
    "display_name",
    "Question ID from teams.list_webinar_registration_questions.",
)
_EVENT_REPORT_ID = {
    "type": "string",
    "description": "Attendance report ID from the matching list_*_attendance_reports call.",
}
_REGISTRATION_ID = {
    "type": "string",
    "description": "Registration ID from teams.register_for_webinar or the registration email.",
}
_EVENT_ROLE = {
    "type": "string",
    "enum": ["organizer", "coOrganizer"],
    "default": "organizer",
    "description": "Return events where the user has this role.",
}
_EVENT_USER_ID = {
    "type": "string",
    "description": "User object ID of the organizer, such as user_id from a members list.",
}
_EVENT_NAME = {"type": "string", "description": "Title shown to attendees."}
_EVENT_DESCRIPTION = {
    "type": "string",
    "description": "Plain text description shown to attendees.",
}
_EVENT_START = {
    "type": "string",
    "description": "Local start time without offset (e.g. 2026-04-01T10:00:00).",
}
_EVENT_END = {
    "type": "string",
    "description": "Local end time without offset (e.g. 2026-04-01T11:00:00).",
}
_EVENT_TIME_ZONE = {
    "type": "string",
    "default": "UTC",
    "description": "Time zone for start and end (e.g. Pacific Standard Time).",
}
_EVENT_AUDIENCE = {
    "type": "string",
    "enum": ["everyone", "organization"],
    "description": "Who can see and join the event.",
}
_EVENT_PEOPLE = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "user_id": {"type": "string", "description": "User object ID."},
            "tenant_id": {
                "type": "string",
                "description": "Tenant ID of the user's organization.",
            },
        },
        "required": ["user_id", "tenant_id"],
    },
}
_CO_ORGANIZERS = {
    **_EVENT_PEOPLE,
    "description": "Colleagues who co-organize, each with user_id and tenant_id.",
}
_INVITED_ATTENDEES = {
    **_EVENT_PEOPLE,
    "description": "People invited to an invite-only town hall, each with user_id and tenant_id.",
}
_ATTENDEE_EMAILS = {
    "type": "boolean",
    "description": "Whether attendees get email confirmations and reminders.",
}
_REGISTRATION_REQUIRED = {
    "type": "boolean",
    "description": "Whether attendees must register first.",
}
_INVITE_ONLY = {
    "type": "boolean",
    "description": "Limit the town hall to invited_attendees.",
}
_EXTERNAL_EVENT_ID = {
    "type": "string",
    "description": "Your own ID for the event in another system (up to 256 characters).",
}
_PRESENTER_USER_ID = {
    "type": "string",
    "description": "User object ID of a colleague presenter. Leave empty to add a guest.",
}
_PRESENTER_TENANT_ID = {
    "type": "string",
    "description": "Tenant ID of the colleague presenter's organization.",
}
_GUEST_NAME = {"type": "string", "description": "Name of an outside presenter."}
_GUEST_EMAIL = {"type": "string", "description": "Email of an outside presenter."}
_PRESENTER_DETAILS = {
    "type": "object",
    "description": "Profile shown on the event page.",
    "properties": {
        "bio": {"type": "string", "description": "Short plain text bio."},
        "company": {"type": "string", "description": "Company name."},
        "job_title": {"type": "string", "description": "Job title."},
        "linkedin_url": {"type": "string", "description": "LinkedIn profile URL."},
        "website_url": {"type": "string", "description": "Personal website URL."},
        "twitter_url": {"type": "string", "description": "X (Twitter) profile URL."},
    },
}
_PREDEFINED_LABEL = {
    "type": "string",
    "enum": [
        "street",
        "city",
        "state",
        "postalCode",
        "countryOrRegion",
        "industry",
        "jobTitle",
        "organization",
    ],
    "description": "Add a standard question instead of a custom one.",
}
_QUESTION_TEXT = {
    "type": "string",
    "description": "Custom question text. Leave empty when using label.",
}
_ANSWER_INPUT = {
    "type": "string",
    "enum": ["text", "multilineText", "singleChoice", "multiChoice", "boolean"],
    "default": "text",
    "description": "Answer format for a custom question.",
}
_ANSWER_CHOICES = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Choices for singleChoice or multiChoice questions.",
}
_QUESTION_REQUIRED = {
    "type": "boolean",
    "description": "Whether registrants must answer.",
}
_PREFERRED_TZ = {
    "type": "string",
    "description": "Registrant's time zone (e.g. Pacific Standard Time).",
}
_PREFERRED_LANGUAGE = {
    "type": "string",
    "description": "Registrant's language tag (e.g. en-us).",
}
_REGISTRATION_ANSWERS = {
    "type": "array",
    "description": "Answers to the sign-up questions from teams.list_webinar_registration_questions.",
    "items": {
        "type": "object",
        "properties": {
            "question_id": {"type": "string", "description": "Question ID."},
            "value": {"type": "string", "description": "Text or single choice answer."},
            "multi_choice_values": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Answers for a multiChoice question.",
            },
            "boolean_value": {
                "type": "boolean",
                "description": "Answer for a boolean question.",
            },
        },
        "required": ["question_id"],
    },
}

_CHAT_DELETE = [SCOPE_CHAT_DELETE, SCOPE_OFFLINE]
_CHAT_RW_ALL = [SCOPE_CHAT_RW_ALL, SCOPE_OFFLINE]
_CHAT_MESSAGE_SEND = [SCOPE_CHAT_MESSAGE_SEND, SCOPE_OFFLINE]
_CHANNEL_APPS_MANAGE = [SCOPE_CHANNEL_APPS_MANAGE, SCOPE_OFFLINE]
_TEAMWORK_READ = [SCOPE_TEAMWORK_READ, SCOPE_OFFLINE]
_USER_TEAMWORK_READ = [SCOPE_USER_TEAMWORK_READ, SCOPE_OFFLINE]
_TARGETED_RW = [SCOPE_TARGETED_MESSAGE_RW, SCOPE_OFFLINE]

_WORK_LOCATION_TYPE = {
    "type": "string",
    "enum": ["office", "remote", "timeOff"],
    "description": "Where you are working.",
}
_PLACE_ID = {
    "type": "string",
    "description": "Building or desk place ID from your organization's Places directory.",
}
_REMOVED_USER_ID = {
    "type": "string",
    "description": "User object ID to remove, from teams.list_chat_members user_id.",
    "x-enum-from": "teams.list_chat_members",
    "x-enum-value-path": "$.members[*].user_id",
    "x-enum-label-path": "$.members[*].display_name",
}
_QUOTED_MESSAGE_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "description": "Message IDs to quote, from teams.list_chat_messages.",
}
_QUOTE_BODY = {
    "type": "string",
    "description": "Reply text, or HTML when body_type is html.",
}
_QUOTE_BODY_TYPE = {
    "type": "string",
    "enum": ["text", "html"],
    "default": "text",
    "description": "Format of body.",
}
_ENABLED_APP_ID = _enum_ref(
    "teams.list_channel_enabled_apps",
    "apps",
    "display_name",
    "Catalog app ID from teams.list_channel_enabled_apps.",
)
_INCOMING_CHANNEL_ID = _enum_ref(
    "teams.list_incoming_channels",
    "channels",
    "display_name",
    "Channel ID from teams.list_incoming_channels.",
)
_APP_DEFINITION_ID = {
    "type": "string",
    "description": "App definition ID from the definitions list in teams.get_catalog_app.",
}
_TARGETED_MESSAGE_ID = {
    "type": "string",
    "description": "ID of the message the bot sent only to the user.",
}
_TARGET_USER_ID = {
    "type": "string",
    "description": "User object ID the message was sent to (defaults to the signed-in user).",
}
_ADAPTIVE_CARD = {
    "type": "object",
    "description": "Adaptive Card JSON to attach below the message. Needs body_type html.",
}
_MENTIONS = {
    "type": "array",
    "description": 'People to @mention. Body must be html with <at id="0">Name</at> per entry, in order.',
    "items": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "User object ID of the person to mention.",
            },
            "text": {
                "type": "string",
                "description": "Text inside the matching <at> tag.",
            },
        },
        "required": ["user_id", "text"],
    },
}

# One scope_option per Microsoft Graph permission. The user-facing UX of
# "pick a permission group" is reconstructed by ResolveScopesForCapabilities,
# which unions the scopes of every selected capability.
_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_TEAM_READ,
        "label": "Read your teams and channels",
        "capabilities": [
            "teams.list_teams",
            "teams.list_channels",
            "teams.list_channel_messages",
            "teams.send_channel_message",
            "teams.get_team",
            "teams.list_all_teams",
            "teams.list_associated_teams",
            "teams.get_team_operation",
            "teams.get_team_photo",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CHANNEL_MESSAGE_READ,
        "label": "Read Teams channel messages",
        "capabilities": [
            "teams.list_channel_messages",
            "teams.get_channel_message",
            "teams.list_message_replies",
            "teams.get_message_reply",
            "teams.list_channel_messages_delta",
            "teams.list_channel_message_hosted_contents",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CHANNEL_MESSAGE_SEND,
        "label": "Post messages to Teams channels",
        "capabilities": [
            "teams.send_channel_message",
            "teams.reply_to_channel_message",
            "teams.set_channel_message_reaction",
            "teams.unset_channel_message_reaction",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNEL_MESSAGE_RW,
        "label": "Edit and delete Teams channel messages",
        "capabilities": [
            "teams.update_channel_message",
            "teams.soft_delete_channel_message",
            "teams.undo_soft_delete_channel_message",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNEL_READ_BASIC,
        "label": "Read channel names and descriptions",
        "capabilities": [
            "teams.get_channel",
            "teams.get_primary_channel",
            "teams.list_all_channels",
            "teams.list_incoming_channels",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CHANNEL_CREATE,
        "label": "Create channels",
        "capabilities": ["teams.create_channel"],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNEL_SETTINGS_RW,
        "label": "Rename and archive channels",
        "capabilities": [
            "teams.update_channel",
            "teams.archive_channel",
            "teams.unarchive_channel",
            "teams.provision_channel_email",
            "teams.remove_channel_email",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNEL_DELETE,
        "label": "Delete channels",
        "capabilities": [
            "teams.delete_channel",
            "teams.remove_incoming_channel",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNEL_MEMBER_READ,
        "label": "Read channel members",
        "capabilities": [
            "teams.list_channel_members",
            "teams.get_channel_member",
            "teams.list_channel_shared_teams",
            "teams.get_channel_shared_team",
            "teams.list_shared_team_allowed_members",
            "teams.check_channel_access",
            "teams.list_all_channel_members",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNEL_MEMBER_RW,
        "label": "Add, update, and remove channel members",
        "capabilities": [
            "teams.add_channel_member",
            "teams.update_channel_member",
            "teams.remove_channel_member",
            "teams.unshare_channel",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_FILES_READ_ALL,
        "label": "Find a channel's files folder",
        "capabilities": ["teams.get_channel_files_folder"],
        "default": False,
    },
    {
        "scope": SCOPE_CHAT_READ,
        "label": "Read your Teams chats",
        "capabilities": [
            "teams.list_chats",
            "teams.list_chat_messages",
            "teams.get_chat",
            "teams.get_chat_message",
            "teams.list_pinned_messages",
            "teams.list_chat_message_hosted_contents",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CHAT_READWRITE,
        "label": "Send messages and create Teams chats",
        "capabilities": [
            "teams.send_chat_message",
            "teams.create_chat",
            "teams.update_chat",
            "teams.update_chat_message",
            "teams.soft_delete_chat_message",
            "teams.undo_soft_delete_chat_message",
            "teams.set_chat_message_reaction",
            "teams.unset_chat_message_reaction",
            "teams.pin_chat_message",
            "teams.unpin_chat_message",
            "teams.hide_chat",
            "teams.unhide_chat",
            "teams.mark_chat_read",
            "teams.mark_chat_unread",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_ONLINE_MEETING_READ,
        "label": "Read Teams meetings",
        "capabilities": [
            "teams.get_meeting",
            "teams.list_attendance_reports",
            "teams.get_attendance_report",
            "teams.find_meeting_by_join_url",
            "teams.list_attendance_records",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_ONLINE_MEETING_ATTENDANCE_READ,
        "label": "Read Teams meeting attendance reports",
        "capabilities": [
            "teams.list_attendance_reports",
            "teams.get_attendance_report",
            "teams.list_attendance_records",
            "teams.list_webinar_attendance_reports",
            "teams.get_webinar_attendance_report",
            "teams.list_webinar_attendance_records",
            "teams.list_townhall_attendance_reports",
            "teams.get_townhall_attendance_report",
            "teams.list_townhall_attendance_records",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MEETING_TRANSCRIPT_READ,
        "label": "Read Teams meeting transcripts",
        "capabilities": [
            "teams.list_transcripts",
            "teams.get_transcript",
            "teams.get_transcript_content",
            "teams.get_transcript_metadata",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MEETING_RECORDING_READ,
        "label": "Read Teams meeting recording details",
        "capabilities": ["teams.list_recordings", "teams.get_recording"],
        "default": False,
    },
    {
        "scope": SCOPE_ONLINE_MEETING_RW,
        "label": "Create, update, and delete Teams meetings",
        "capabilities": [
            "teams.create_meeting",
            "teams.update_meeting",
            "teams.delete_meeting",
            "teams.create_or_get_meeting",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TEAM_MEMBER_READ,
        "label": "Read members of a team",
        "capabilities": ["teams.list_team_members", "teams.get_team_member"],
        "default": False,
    },
    {
        "scope": SCOPE_TEAM_MEMBER_RW,
        "label": "Add, update, and remove team members",
        "capabilities": [
            "teams.add_team_member",
            "teams.update_team_member",
            "teams.remove_team_member",
            "teams.add_team_members",
            "teams.remove_team_members",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TEAM_CREATE,
        "label": "Create and clone teams",
        "capabilities": ["teams.create_team", "teams.clone_team"],
        "default": False,
    },
    {
        "scope": SCOPE_TEAM_SETTINGS_RW,
        "label": "Change team settings and archive teams",
        "capabilities": [
            "teams.update_team",
            "teams.archive_team",
            "teams.unarchive_team",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHAT_MEMBER_READ,
        "label": "Read members of a chat",
        "capabilities": ["teams.list_chat_members", "teams.get_chat_member"],
        "default": False,
    },
    {
        "scope": SCOPE_CHAT_MEMBER_RW,
        "label": "Add and remove chat members",
        "capabilities": ["teams.add_chat_member", "teams.remove_chat_member"],
        "default": False,
    },
    {
        "scope": SCOPE_TEAMS_ACTIVITY_SEND,
        "label": "Send Teams activity feed notifications",
        "capabilities": [
            "teams.send_activity_notification",
            "teams.send_team_activity_notification",
            "teams.send_chat_activity_notification",
            "teams.send_activity_notification_to_recipients",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USER_READ,
        "label": "Read your profile",
        "capabilities": [
            "teams.get_me",
            "teams.hide_chat",
            "teams.unhide_chat",
            "teams.mark_chat_read",
            "teams.mark_chat_unread",
            "teams.list_user_apps",
            "teams.get_user_app",
            "teams.get_user_app_chat",
            "teams.install_user_app",
            "teams.upgrade_user_app",
            "teams.uninstall_user_app",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_PRESENCE_READ,
        "label": "Read your presence",
        "capabilities": ["teams.get_my_presence"],
        "default": False,
    },
    {
        "scope": SCOPE_PRESENCE_READ_ALL,
        "label": "Read the presence of people in your organization",
        "capabilities": ["teams.get_user_presence", "teams.get_presences"],
        "default": False,
    },
    {
        "scope": SCOPE_PRESENCE_RW,
        "label": "Set your presence and status message",
        "capabilities": [
            "teams.set_preferred_presence",
            "teams.clear_preferred_presence",
            "teams.set_status_message",
            "teams.set_work_location",
            "teams.set_automatic_work_location",
            "teams.clear_work_location",
            "teams.clear_automatic_work_location",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_APP_CATALOG_READ,
        "label": "Read the Teams app catalog",
        "capabilities": [
            "teams.list_catalog_apps",
            "teams.get_catalog_app",
            "teams.get_catalog_app_bot",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_APP_CATALOG_RW,
        "label": "Remove apps from your organization's Teams app catalog",
        "capabilities": ["teams.delete_catalog_app"],
        "default": False,
    },
    {
        "scope": SCOPE_APP_INSTALL_READ_TEAM,
        "label": "Read apps installed in teams",
        "capabilities": [
            "teams.list_team_apps",
            "teams.get_team_app",
            "teams.list_channel_enabled_apps",
            "teams.list_team_permission_grants",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_APP_INSTALL_RW_TEAM,
        "label": "Install, upgrade, and remove apps in teams",
        "capabilities": [
            "teams.install_team_app",
            "teams.upgrade_team_app",
            "teams.uninstall_team_app",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_APP_INSTALL_READ_CHAT,
        "label": "Read apps installed in chats",
        "capabilities": [
            "teams.list_chat_apps",
            "teams.get_chat_app",
            "teams.list_chat_permission_grants",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_APP_INSTALL_RW_CHAT,
        "label": "Install, upgrade, and remove apps in chats",
        "capabilities": [
            "teams.install_chat_app",
            "teams.upgrade_chat_app",
            "teams.uninstall_chat_app",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_APP_INSTALL_READ_USER,
        "label": "Read your personal Teams apps",
        "capabilities": [
            "teams.list_user_apps",
            "teams.get_user_app",
            "teams.get_user_app_chat",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_APP_INSTALL_RW_USER,
        "label": "Install, upgrade, and remove personal Teams apps",
        "capabilities": [
            "teams.install_user_app",
            "teams.upgrade_user_app",
            "teams.uninstall_user_app",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_APP_SETTINGS_READ,
        "label": "Read tenant-wide Teams app settings",
        "capabilities": ["teams.get_app_settings"],
        "default": False,
    },
    {
        "scope": SCOPE_APP_SETTINGS_RW,
        "label": "Change tenant-wide Teams app settings",
        "capabilities": ["teams.update_app_settings"],
        "default": False,
    },
    {
        "scope": SCOPE_TABS_READ,
        "label": "Read tabs in channels and chats",
        "capabilities": [
            "teams.list_channel_tabs",
            "teams.get_channel_tab",
            "teams.list_chat_tabs",
            "teams.get_chat_tab",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TABS_CREATE,
        "label": "Add tabs to channels and chats",
        "capabilities": ["teams.create_channel_tab", "teams.create_chat_tab"],
        "default": False,
    },
    {
        "scope": SCOPE_TABS_RW,
        "label": "Change and remove tabs in channels and chats",
        "capabilities": [
            "teams.update_channel_tab",
            "teams.delete_channel_tab",
            "teams.update_chat_tab",
            "teams.delete_chat_tab",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TAGS_READ,
        "label": "Read team tags and their members",
        "capabilities": [
            "teams.list_tags",
            "teams.get_tag",
            "teams.list_tag_members",
            "teams.get_tag_member",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TAGS_RW,
        "label": "Create, change, and delete team tags",
        "capabilities": [
            "teams.create_tag",
            "teams.update_tag",
            "teams.delete_tag",
            "teams.add_tag_member",
            "teams.remove_tag_member",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GROUP_RW,
        "label": "Delete teams",
        "capabilities": ["teams.delete_team"],
        "default": False,
    },
    {
        "scope": SCOPE_SCHEDULE_READ,
        "label": "Read Shifts schedules",
        "capabilities": [
            "teams.get_schedule",
            "teams.list_scheduling_groups",
            "teams.get_scheduling_group",
            "teams.list_shifts",
            "teams.get_shift",
            "teams.list_open_shifts",
            "teams.get_open_shift",
            "teams.list_times_off",
            "teams.get_time_off",
            "teams.list_time_off_reasons",
            "teams.get_time_off_reason",
            "teams.list_time_off_requests",
            "teams.get_time_off_request",
            "teams.list_swap_shift_requests",
            "teams.get_swap_shift_request",
            "teams.get_offer_shift_request",
            "teams.list_open_shift_requests",
            "teams.get_open_shift_request",
            "teams.list_time_cards",
            "teams.get_time_card",
            "teams.list_day_notes",
            "teams.get_day_note",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_SCHEDULE_RW,
        "label": "Manage Shifts schedules, requests, and time clock",
        "capabilities": [
            "teams.configure_schedule",
            "teams.share_schedule",
            "teams.create_scheduling_group",
            "teams.update_scheduling_group",
            "teams.delete_scheduling_group",
            "teams.create_shift",
            "teams.update_shift",
            "teams.delete_shift",
            "teams.create_open_shift",
            "teams.update_open_shift",
            "teams.delete_open_shift",
            "teams.create_time_off",
            "teams.update_time_off",
            "teams.delete_time_off",
            "teams.create_time_off_reason",
            "teams.update_time_off_reason",
            "teams.delete_time_off_reason",
            "teams.create_time_off_request",
            "teams.approve_time_off_request",
            "teams.decline_time_off_request",
            "teams.delete_time_off_request",
            "teams.create_swap_shift_request",
            "teams.approve_swap_shift_request",
            "teams.decline_swap_shift_request",
            "teams.list_offer_shift_requests",
            "teams.create_offer_shift_request",
            "teams.approve_offer_shift_request",
            "teams.decline_offer_shift_request",
            "teams.create_open_shift_request",
            "teams.approve_open_shift_request",
            "teams.decline_open_shift_request",
            "teams.create_time_card",
            "teams.update_time_card",
            "teams.delete_time_card",
            "teams.clock_in",
            "teams.clock_out",
            "teams.start_break",
            "teams.end_break",
            "teams.confirm_time_card",
            "teams.create_day_note",
            "teams.update_day_note",
            "teams.delete_day_note",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USER_READ_ALL,
        "label": "Read users' Shifts availability",
        "capabilities": [
            "teams.get_shift_preferences",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USER_RW_ALL,
        "label": "Change users' Shifts availability",
        "capabilities": [
            "teams.update_shift_preferences",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WORKFORCE_READ,
        "label": "Read Shifts workforce integrations",
        "capabilities": [
            "teams.list_workforce_integrations",
            "teams.get_workforce_integration",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WORKFORCE_RW,
        "label": "Manage Shifts workforce integrations",
        "capabilities": [
            "teams.create_workforce_integration",
            "teams.update_workforce_integration",
            "teams.delete_workforce_integration",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_VIRTUAL_EVENT_READ,
        "label": "Read webinars and town halls",
        "capabilities": [
            "teams.list_my_webinars",
            "teams.list_user_webinars",
            "teams.get_webinar",
            "teams.list_webinar_sessions",
            "teams.get_webinar_session",
            "teams.list_webinar_presenters",
            "teams.get_webinar_presenter",
            "teams.get_webinar_registration_config",
            "teams.list_webinar_registration_questions",
            "teams.get_webinar_registration",
            "teams.list_my_townhalls",
            "teams.get_townhall",
            "teams.list_townhall_sessions",
            "teams.get_townhall_session",
            "teams.list_townhall_presenters",
            "teams.get_townhall_presenter",
            "teams.get_townhall_registration_config",
            "teams.get_townhall_registration",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_VIRTUAL_EVENT_RW,
        "label": "Create and manage webinars and town halls",
        "capabilities": [
            "teams.create_webinar",
            "teams.update_webinar",
            "teams.publish_webinar",
            "teams.cancel_webinar",
            "teams.set_webinar_external_id",
            "teams.add_webinar_presenter",
            "teams.update_webinar_presenter",
            "teams.remove_webinar_presenter",
            "teams.add_webinar_registration_question",
            "teams.delete_webinar_registration_question",
            "teams.register_for_webinar",
            "teams.cancel_webinar_registration",
            "teams.create_townhall",
            "teams.update_townhall",
            "teams.publish_townhall",
            "teams.cancel_townhall",
            "teams.set_townhall_external_id",
            "teams.add_townhall_presenter",
            "teams.remove_townhall_presenter",
            "teams.cancel_townhall_registration",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHAT_DELETE,
        "label": "Delete and restore chats",
        "capabilities": [
            "teams.delete_chat",
            "teams.restore_deleted_chat",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHAT_RW_ALL,
        "label": "Remove people's access to chats",
        "capabilities": [
            "teams.remove_chat_access_for_user",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHAT_MESSAGE_SEND,
        "label": "Send chat messages",
        "capabilities": [
            "teams.reply_with_quote",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNEL_APPS_MANAGE,
        "label": "Enable and disable apps in channels",
        "capabilities": [
            "teams.enable_channel_app",
            "teams.disable_channel_app",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TEAMWORK_READ,
        "label": "Read tenant Teams settings",
        "capabilities": [
            "teams.get_teamwork_settings",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USER_TEAMWORK_READ,
        "label": "Read users' Teams language and region",
        "capabilities": [
            "teams.get_user_teamwork",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_TARGETED_MESSAGE_RW,
        "label": "Delete bot messages targeted at you",
        "capabilities": [
            "teams.delete_targeted_chat_message",
            "teams.delete_targeted_channel_message",
        ],
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "teams.list_teams",
        "provider": "teams",
        "description": "List teams the signed-in user is a member of",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "top": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50},
            },
        },
        "required_scopes": _TEAM_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_channels",
        "provider": "teams",
        "description": "List channels in a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {"type": "string"},
                "top": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50},
            },
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_channel_messages",
        "provider": "teams",
        "description": "List recent messages in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {"type": "string"},
                "channel_id": {"type": "string"},
                "top": {"type": "integer", "minimum": 1, "maximum": 50, "default": 50},
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _TEAM_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.send_channel_message",
        "provider": "teams",
        "description": "Post a message to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {"type": "string"},
                "channel_id": {"type": "string"},
                "body": {"type": "string"},
                "body_type": {
                    "type": "string",
                    "enum": ["text", "html"],
                    "default": "text",
                },
                "mentions": _MENTIONS,
                "adaptive_card": _ADAPTIVE_CARD,
                "subject": {"type": "string"},
                "importance": {
                    "type": "string",
                    "enum": ["normal", "high", "urgent"],
                },
            },
            "required": ["team_id", "channel_id", "body"],
        },
        "required_scopes": _CHANNEL_SEND,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_chats",
        "provider": "teams",
        "description": "List the user's Teams chats",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "top": {"type": "integer", "minimum": 1, "maximum": 50, "default": 50},
                "filter": {"type": "string"},
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _CHAT_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_chat_messages",
        "provider": "teams",
        "description": "List messages in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {"type": "string"},
                "top": {"type": "integer", "minimum": 1, "maximum": 50, "default": 50},
                "next_link": _NEXT_LINK,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.send_chat_message",
        "provider": "teams",
        "description": "Send a message to a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {"type": "string"},
                "body": {"type": "string"},
                "body_type": {
                    "type": "string",
                    "enum": ["text", "html"],
                    "default": "text",
                },
                "mentions": _MENTIONS,
                "adaptive_card": _ADAPTIVE_CARD,
            },
            "required": ["chat_id", "body"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_chat",
        "provider": "teams",
        "description": "Create a 1:1 or group chat with one or more users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "members": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "User IDs (Azure AD object IDs or UPNs).",
                },
                "chat_type": {"type": "string", "enum": ["oneOnOne", "group"]},
                "topic": {"type": "string", "description": "Required for group chats"},
            },
            "required": ["members"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_meeting",
        "provider": "teams",
        "description": "Create a Teams online meeting (independent of any calendar event)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subject": {"type": "string"},
                "start_datetime": {"type": "string", "description": "ISO 8601"},
                "end_datetime": {"type": "string"},
                "external_id": {"type": "string"},
                "participants": {
                    "type": "object",
                    "properties": {
                        "organizer": {
                            "anyOf": [
                                {"type": "string"},
                                {"type": "object"},
                            ],
                        },
                        "attendees": {
                            "type": "array",
                            "items": {
                                "anyOf": [
                                    {"type": "string"},
                                    {"type": "object"},
                                ],
                            },
                        },
                    },
                },
                "lobby_bypass_settings": {"type": "object"},
                "allowed_presenters": {
                    "type": "string",
                    "enum": [
                        "everyone",
                        "organization",
                        "roleIsPresenter",
                        "organizer",
                    ],
                },
                "is_entry_exit_announced": {"type": "boolean"},
                "allow_attendee_to_enable_camera": {"type": "boolean"},
                "allow_attendee_to_enable_mic": {"type": "boolean"},
                "allow_meeting_chat": {
                    "type": "string",
                    "enum": ["enabled", "disabled", "limited"],
                },
                "record_automatically": {"type": "boolean"},
            },
        },
        "required_scopes": _MEETINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_meeting",
        "provider": "teams",
        "description": "Fetch a Teams meeting",
        "parameter_schema": {
            "type": "object",
            "properties": {"meeting_id": {"type": "string"}},
            "required": ["meeting_id"],
        },
        "required_scopes": _MEETINGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.update_meeting",
        "provider": "teams",
        "description": "Patch fields on a Teams meeting",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": {"type": "string"},
                "subject": {"type": "string"},
                "start_datetime": {"type": "string"},
                "end_datetime": {"type": "string"},
                "participants": {"type": "object"},
                "lobby_bypass_settings": {"type": "object"},
                "allowed_presenters": {"type": "string"},
                "allow_meeting_chat": {"type": "string"},
            },
            "required": ["meeting_id"],
        },
        "required_scopes": _MEETINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.delete_meeting",
        "provider": "teams",
        "description": "Delete a Teams meeting",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": {"type": "string"},
            },
            "required": ["meeting_id"],
        },
        "required_scopes": _MEETINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_attendance_reports",
        "provider": "teams",
        "description": "List attendance reports for a past meeting",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": {"type": "string"},
                "top": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50},
                "next_link": _NEXT_LINK,
            },
            "required": ["meeting_id"],
        },
        "required_scopes": _MEETINGS_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_attendance_report",
        "provider": "teams",
        "description": "Fetch a single attendance report (with attendance records)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": {"type": "string"},
                "report_id": {"type": "string"},
            },
            "required": ["meeting_id", "report_id"],
        },
        "required_scopes": _MEETINGS_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_team_members",
        "provider": "teams",
        "description": "List members of a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "x-enum-from": "teams.list_teams",
                    "x-enum-value-path": "$.teams[*].id",
                    "x-enum-label-path": "$.teams[*].display_name",
                },
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                },
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_chat_members",
        "provider": "teams",
        "description": "List members of a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": "string",
                    "x-enum-from": "teams.list_chats",
                    "x-enum-value-path": "$.chats[*].id",
                    "x-enum-label-path": "$.chats[*].topic",
                },
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                },
                "next_link": _NEXT_LINK,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_me",
        "provider": "teams",
        "description": "Fetch the signed-in user's profile",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _USER_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_my_presence",
        "provider": "teams",
        "description": "Fetch the signed-in user's presence and status message",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _PRESENCE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_user_presence",
        "provider": "teams",
        "description": "Fetch another user's presence",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User object ID from teams.list_team_members (user_id).",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": _PRESENCE_READ_ALL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_presences",
        "provider": "teams",
        "description": "Fetch presence for up to 650 users in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 650,
                    "description": "User object IDs, such as user_id values from a members list.",
                },
            },
            "required": ["user_ids"],
        },
        "required_scopes": _PRESENCE_READ_ALL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.set_preferred_presence",
        "provider": "teams",
        "description": "Set the signed-in user's preferred availability",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "availability": {
                    "type": "string",
                    "enum": [
                        "Available",
                        "Busy",
                        "DoNotDisturb",
                        "BeRightBack",
                        "Away",
                        "Offline",
                    ],
                    "description": "Availability to show to other people.",
                },
                "expiration_duration": {
                    "type": "string",
                    "description": "How long it lasts as an ISO 8601 duration (e.g. PT1H). Omit for 7 days.",
                },
            },
            "required": ["availability"],
        },
        "required_scopes": _PRESENCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.clear_preferred_presence",
        "provider": "teams",
        "description": "Clear the signed-in user's preferred availability",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _PRESENCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.set_status_message",
        "provider": "teams",
        "description": "Set or clear the signed-in user's status message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "Status message text. Pass an empty string to clear it.",
                },
                "expires_at": {
                    "type": "string",
                    "description": "When the message expires (e.g. 2026-11-01T17:00:00). Omit to keep it.",
                },
                "time_zone": {
                    "type": "string",
                    "default": "UTC",
                    "description": "Time zone for expires_at (e.g. Pacific Standard Time).",
                },
            },
            "required": ["message"],
        },
        "required_scopes": _PRESENCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_team",
        "provider": "teams",
        "description": "Fetch a team with its settings",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _TEAM_ID},
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_all_teams",
        "provider": "teams",
        "description": "List teams in the organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                    "description": "Maximum number of teams to return (1 to 100).",
                },
                "filter": {
                    "type": "string",
                    "description": "OData filter (e.g. startswith(displayName, 'Eng')).",
                },
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _TEAM_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_associated_teams",
        "provider": "teams",
        "description": "List teams the user is in directly or through a shared channel",
        "parameter_schema": {"type": "object", "properties": {"next_link": _NEXT_LINK}},
        "required_scopes": _TEAM_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_team",
        "provider": "teams",
        "description": "Create a team. Runs async; poll teams.get_team_operation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {
                    "type": "string",
                    "description": "Name of the new team.",
                },
                "description": {
                    "type": "string",
                    "description": "Optional team description.",
                },
                "visibility": _VISIBILITY,
                "template": {
                    "type": "string",
                    "default": "standard",
                    "description": "Team template name (e.g. standard or educationClass).",
                },
                "first_channel_name": {
                    "type": "string",
                    "description": "Optional name for the first channel instead of General.",
                },
            },
            "required": ["display_name"],
        },
        "required_scopes": _TEAM_CREATE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_team",
        "provider": "teams",
        "description": "Update a team's name, description, or settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "display_name": {"type": "string", "description": "New team name."},
                "description": {
                    "type": "string",
                    "description": "New team description.",
                },
                "visibility": _VISIBILITY,
                "member_settings": {
                    "type": "object",
                    "description": 'Graph memberSettings fields (e.g. {"allowCreateUpdateChannels": false}).',
                },
                "guest_settings": {
                    "type": "object",
                    "description": 'Graph guestSettings fields (e.g. {"allowDeleteChannels": false}).',
                },
                "messaging_settings": {
                    "type": "object",
                    "description": 'Graph messagingSettings fields (e.g. {"allowUserEditMessages": true}).',
                },
                "fun_settings": {
                    "type": "object",
                    "description": 'Graph funSettings fields (e.g. {"allowGiphy": false}).',
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.archive_team",
        "provider": "teams",
        "description": "Archive a team so it becomes read-only",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "set_site_read_only": {
                    "type": "boolean",
                    "description": "Also make the team's SharePoint site read-only for members.",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.unarchive_team",
        "provider": "teams",
        "description": "Restore an archived team",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _TEAM_ID},
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.clone_team",
        "provider": "teams",
        "description": "Copy a team into a new team. Runs async; poll teams.get_team_operation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "display_name": {
                    "type": "string",
                    "description": "Name of the new team.",
                },
                "mail_nickname": {
                    "type": "string",
                    "description": "Mail alias for the new team's group (e.g. eng-copy).",
                },
                "parts_to_clone": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["apps", "tabs", "settings", "channels", "members"],
                    },
                    "minItems": 1,
                    "description": "Which parts of the source team to copy.",
                },
                "description": {
                    "type": "string",
                    "description": "Optional team description.",
                },
                "visibility": _VISIBILITY,
            },
            "required": ["team_id", "display_name", "mail_nickname", "parts_to_clone"],
        },
        "required_scopes": _TEAM_CREATE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_team_operation",
        "provider": "teams",
        "description": "Check the status of an async team operation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "team_id returned by create, clone, or archive.",
                },
                "operation_id": {
                    "type": "string",
                    "description": "operation_id returned by create, clone, or archive.",
                },
            },
            "required": ["team_id", "operation_id"],
        },
        "required_scopes": _TEAM_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_team_member",
        "provider": "teams",
        "description": "Fetch one member of a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "membership_id": _TEAM_MEMBERSHIP_ID,
            },
            "required": ["team_id", "membership_id"],
        },
        "required_scopes": _TEAM_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.add_team_member",
        "provider": "teams",
        "description": "Add a user to a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "user_id": _USER_ID,
                "role": _MEMBER_ROLE,
            },
            "required": ["team_id", "user_id"],
        },
        "required_scopes": _TEAM_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_team_member",
        "provider": "teams",
        "description": "Change a team member's role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "membership_id": _TEAM_MEMBERSHIP_ID,
                "role": _MEMBER_ROLE,
            },
            "required": ["team_id", "membership_id", "role"],
        },
        "required_scopes": _TEAM_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_team_member",
        "provider": "teams",
        "description": "Remove a member from a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "membership_id": _TEAM_MEMBERSHIP_ID,
            },
            "required": ["team_id", "membership_id"],
        },
        "required_scopes": _TEAM_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_channel",
        "provider": "teams",
        "description": "Fetch a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_primary_channel",
        "provider": "teams",
        "description": "Fetch a team's General channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
            },
            "required": ["team_id"],
        },
        "required_scopes": _CHANNEL_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_all_channels",
        "provider": "teams",
        "description": "List a team's own and shared-in channels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "filter": _CHANNEL_FILTER,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _CHANNEL_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_incoming_channels",
        "provider": "teams",
        "description": "List channels shared into a team from other teams",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "filter": _CHANNEL_FILTER,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _CHANNEL_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_channel",
        "provider": "teams",
        "description": "Create a channel in a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "display_name": {
                    "type": "string",
                    "description": "Channel name (max 50 characters).",
                },
                "description": {
                    "type": "string",
                    "description": "Optional channel description.",
                },
                "membership_type": {
                    "type": "string",
                    "enum": ["standard", "private", "shared"],
                    "default": "standard",
                    "description": "Who can see the channel.",
                },
                "owner_user_id": {
                    "type": "string",
                    "description": "Owner user ID or UPN for a private or shared channel.",
                },
            },
            "required": ["team_id", "display_name"],
        },
        "required_scopes": _CHANNEL_CREATE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_channel",
        "provider": "teams",
        "description": "Rename a channel or change its description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "display_name": {"type": "string", "description": "New channel name."},
                "description": {
                    "type": "string",
                    "description": "New channel description.",
                },
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_channel",
        "provider": "teams",
        "description": "Delete a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_DELETE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.archive_channel",
        "provider": "teams",
        "description": "Archive a channel so it becomes read-only",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "set_site_read_only": _SET_SITE_READ_ONLY,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.unarchive_channel",
        "provider": "teams",
        "description": "Restore an archived channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_channel_files_folder",
        "provider": "teams",
        "description": "Find the SharePoint folder that holds a channel's files",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_FILES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_channel_members",
        "provider": "teams",
        "description": "List members of a private or shared channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "top": _TOP_250,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_channel_member",
        "provider": "teams",
        "description": "Fetch one member of a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "membership_id": _CHANNEL_MEMBERSHIP_ID,
            },
            "required": ["team_id", "channel_id", "membership_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.add_channel_member",
        "provider": "teams",
        "description": "Add a user to a private or shared channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "user_id": _USER_ID,
                "role": _MEMBER_ROLE,
                "tenant_id": {
                    "type": "string",
                    "description": "Tenant ID of an external user for a shared channel.",
                },
            },
            "required": ["team_id", "channel_id", "user_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_channel_member",
        "provider": "teams",
        "description": "Change a channel member's role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "membership_id": _CHANNEL_MEMBERSHIP_ID,
                "role": _MEMBER_ROLE,
            },
            "required": ["team_id", "channel_id", "membership_id", "role"],
        },
        "required_scopes": _CHANNEL_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_channel_member",
        "provider": "teams",
        "description": "Remove a member from a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "membership_id": _CHANNEL_MEMBERSHIP_ID,
            },
            "required": ["team_id", "channel_id", "membership_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_channel_message",
        "provider": "teams",
        "description": "Fetch one channel message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
            },
            "required": ["team_id", "channel_id", "message_id"],
        },
        "required_scopes": _CHANNEL_MESSAGES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_message_replies",
        "provider": "teams",
        "description": "List replies to a channel message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "top": _TOP_50,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id", "message_id"],
        },
        "required_scopes": _CHANNEL_MESSAGES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_message_reply",
        "provider": "teams",
        "description": "Fetch one reply to a channel message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "reply_id": {
                    "type": "string",
                    "description": "Reply ID from teams.list_message_replies.",
                },
            },
            "required": ["team_id", "channel_id", "message_id", "reply_id"],
        },
        "required_scopes": _CHANNEL_MESSAGES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.reply_to_channel_message",
        "provider": "teams",
        "description": "Reply to a channel message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "body": _BODY,
                "body_type": _BODY_TYPE,
                "importance": _IMPORTANCE,
                "mentions": _MENTIONS,
                "adaptive_card": _ADAPTIVE_CARD,
            },
            "required": ["team_id", "channel_id", "message_id", "body"],
        },
        "required_scopes": _CHANNEL_MESSAGES_SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_channel_message",
        "provider": "teams",
        "description": "Edit a channel message or reply you sent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "reply_id": _REPLY_ID,
                "body": _BODY,
                "body_type": _BODY_TYPE,
                "subject": {
                    "type": "string",
                    "description": "New subject line. Top-level messages only.",
                },
                "importance": _IMPORTANCE,
            },
            "required": ["team_id", "channel_id", "message_id", "body"],
        },
        "required_scopes": _CHANNEL_MESSAGES_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.soft_delete_channel_message",
        "provider": "teams",
        "description": "Delete a channel message or reply (can be undone)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "reply_id": _REPLY_ID,
            },
            "required": ["team_id", "channel_id", "message_id"],
        },
        "required_scopes": _CHANNEL_MESSAGES_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.undo_soft_delete_channel_message",
        "provider": "teams",
        "description": "Restore a deleted channel message or reply",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "reply_id": _REPLY_ID,
            },
            "required": ["team_id", "channel_id", "message_id"],
        },
        "required_scopes": _CHANNEL_MESSAGES_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.set_channel_message_reaction",
        "provider": "teams",
        "description": "React to a channel message or reply",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "reply_id": _REPLY_ID,
                "reaction": _REACTION,
            },
            "required": ["team_id", "channel_id", "message_id", "reaction"],
        },
        "required_scopes": _CHANNEL_MESSAGES_SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.unset_channel_message_reaction",
        "provider": "teams",
        "description": "Remove your reaction from a channel message or reply",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "reply_id": _REPLY_ID,
                "reaction": _REACTION,
            },
            "required": ["team_id", "channel_id", "message_id", "reaction"],
        },
        "required_scopes": _CHANNEL_MESSAGES_SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_channel_messages_delta",
        "provider": "teams",
        "description": "List channel messages changed since a delta token or time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "top": _TOP_50,
                "since": {
                    "type": "string",
                    "description": "Only messages changed after this time (e.g. 2026-10-01T00:00:00Z).",
                },
                "skip_token": {
                    "type": "string",
                    "description": "skip_token from a previous response to fetch the next page.",
                },
                "delta_token": {
                    "type": "string",
                    "description": "delta_token from the last page of a previous sync.",
                },
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_MESSAGES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_chat",
        "provider": "teams",
        "description": "Fetch a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "include_last_message": {
                    "type": "boolean",
                    "description": "Also return a preview of the latest message.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.update_chat",
        "provider": "teams",
        "description": "Rename a group chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "topic": {"type": "string", "description": "New chat name."},
            },
            "required": ["chat_id", "topic"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_chat_message",
        "provider": "teams",
        "description": "Fetch one chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _CHAT_MESSAGE_ID,
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": _CHAT_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.update_chat_message",
        "provider": "teams",
        "description": "Edit a chat message you sent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _CHAT_MESSAGE_ID,
                "body": _BODY,
                "body_type": _BODY_TYPE,
            },
            "required": ["chat_id", "message_id", "body"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.soft_delete_chat_message",
        "provider": "teams",
        "description": "Delete a chat message you sent (can be undone)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _CHAT_MESSAGE_ID,
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.undo_soft_delete_chat_message",
        "provider": "teams",
        "description": "Restore a deleted chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _CHAT_MESSAGE_ID,
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.set_chat_message_reaction",
        "provider": "teams",
        "description": "React to a chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _CHAT_MESSAGE_ID,
                "reaction": _REACTION,
            },
            "required": ["chat_id", "message_id", "reaction"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.unset_chat_message_reaction",
        "provider": "teams",
        "description": "Remove your reaction from a chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _CHAT_MESSAGE_ID,
                "reaction": _REACTION,
            },
            "required": ["chat_id", "message_id", "reaction"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_pinned_messages",
        "provider": "teams",
        "description": "List pinned messages in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.pin_chat_message",
        "provider": "teams",
        "description": "Pin a message in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _CHAT_MESSAGE_ID,
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.unpin_chat_message",
        "provider": "teams",
        "description": "Unpin a message in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "pinned_message_id": {
                    "type": "string",
                    "description": "Pinned entry ID from teams.list_pinned_messages (not the message ID).",
                    "x-enum-from": "teams.list_pinned_messages",
                    "x-enum-value-path": "$.pinned_messages[*].id",
                    "x-enum-label-path": "$.pinned_messages[*].message.body.content",
                },
            },
            "required": ["chat_id", "pinned_message_id"],
        },
        "required_scopes": _CHAT_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.hide_chat",
        "provider": "teams",
        "description": "Hide a chat from your chat list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "user_id": _SELF_USER_ID,
                "tenant_id": _SELF_TENANT_ID,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_RW_SELF,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.unhide_chat",
        "provider": "teams",
        "description": "Show a hidden chat in your chat list again",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "user_id": _SELF_USER_ID,
                "tenant_id": _SELF_TENANT_ID,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_RW_SELF,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.mark_chat_read",
        "provider": "teams",
        "description": "Mark a chat as read for you",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "user_id": _SELF_USER_ID,
                "tenant_id": _SELF_TENANT_ID,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_RW_SELF,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.mark_chat_unread",
        "provider": "teams",
        "description": "Mark a chat as unread for you",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "user_id": _SELF_USER_ID,
                "tenant_id": _SELF_TENANT_ID,
                "last_read_at": {
                    "type": "string",
                    "description": "Treat messages after this time as unread (e.g. 2026-10-01T09:00:00Z).",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_RW_SELF,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_chat_member",
        "provider": "teams",
        "description": "Fetch one member of a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "membership_id": _CHAT_MEMBERSHIP_ID,
            },
            "required": ["chat_id", "membership_id"],
        },
        "required_scopes": _CHAT_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.add_chat_member",
        "provider": "teams",
        "description": "Add a user to a group chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "user_id": _USER_ID,
                "history_since": {
                    "type": "string",
                    "description": "Share history from this time (e.g. 2026-10-01T00:00:00Z). Omit for none.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": _CHAT_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_chat_member",
        "provider": "teams",
        "description": "Remove a member from a group chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "membership_id": _CHAT_MEMBERSHIP_ID,
            },
            "required": ["chat_id", "membership_id"],
        },
        "required_scopes": _CHAT_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.find_meeting_by_join_url",
        "provider": "teams",
        "description": "Find one of your Teams meetings by its join link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "join_url": {
                    "type": "string",
                    "description": "Join link from the invite (https://teams.microsoft.com/l/meetup-join/...).",
                },
            },
            "required": ["join_url"],
        },
        "required_scopes": _MEETINGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_or_get_meeting",
        "provider": "teams",
        "description": "Create a meeting, or return the existing one with the same external_id",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_id": {
                    "type": "string",
                    "description": "Your own unique key for the meeting. Reusing it returns the same meeting.",
                },
                "subject": {"type": "string", "description": "Meeting title."},
                "start_datetime": {
                    "type": "string",
                    "description": "Start time in ISO 8601 (e.g. 2026-11-03T15:00:00Z).",
                },
                "end_datetime": {
                    "type": "string",
                    "description": "End time in ISO 8601 (e.g. 2026-11-03T15:30:00Z).",
                },
                "participants": {
                    "type": "object",
                    "description": "Organizer and attendees, same shape as teams.create_meeting.",
                },
            },
            "required": ["external_id"],
        },
        "required_scopes": _MEETINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_attendance_records",
        "provider": "teams",
        "description": "List per-person attendance records in a report",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "report_id": _REPORT_ID,
                "top": _TOP_250,
                "next_link": _NEXT_LINK,
            },
            "required": ["meeting_id", "report_id"],
        },
        "required_scopes": _MEETINGS_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_transcripts",
        "provider": "teams",
        "description": "List transcripts of a meeting you organized",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["meeting_id"],
        },
        "required_scopes": _MEETING_TRANSCRIPTS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_transcript",
        "provider": "teams",
        "description": "Fetch transcript details",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "transcript_id": _TRANSCRIPT_ID,
            },
            "required": ["meeting_id", "transcript_id"],
        },
        "required_scopes": _MEETING_TRANSCRIPTS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_transcript_content",
        "provider": "teams",
        "description": "Fetch the text of a meeting transcript as WebVTT",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "transcript_id": _TRANSCRIPT_ID,
            },
            "required": ["meeting_id", "transcript_id"],
        },
        "required_scopes": _MEETING_TRANSCRIPTS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_recordings",
        "provider": "teams",
        "description": "List recordings of a meeting you organized",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["meeting_id"],
        },
        "required_scopes": _MEETING_RECORDINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_recording",
        "provider": "teams",
        "description": "Fetch recording details (not the video file)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "recording_id": _RECORDING_ID,
            },
            "required": ["meeting_id", "recording_id"],
        },
        "required_scopes": _MEETING_RECORDINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.send_activity_notification",
        "provider": "teams",
        "description": "Send an activity feed notification to a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User object ID to notify, such as user_id from a members list.",
                },
                **_ACTIVITY_PROPS,
            },
            "required": ["user_id", "activity_type", "preview_text", "topic_value"],
        },
        "required_scopes": _ACTIVITY_SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.send_team_activity_notification",
        "provider": "teams",
        "description": "Send an activity feed notification about a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                **_ACTIVITY_PROPS,
                "recipient_type": {
                    "type": "string",
                    "enum": ["user", "team_members", "channel_members"],
                    "default": "user",
                    "description": "Notify one user, every team member, or every channel member.",
                },
                "recipient_user_id": _RECIPIENT_USER_ID,
                "channel_id": {
                    **_CHANNEL_ID,
                    "description": "Channel ID from teams.list_channels. Used for channel_members.",
                },
            },
            "required": ["team_id", "activity_type", "preview_text", "topic_value"],
        },
        "required_scopes": _ACTIVITY_SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.send_chat_activity_notification",
        "provider": "teams",
        "description": "Send an activity feed notification about a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                **_ACTIVITY_PROPS,
                "recipient_type": {
                    "type": "string",
                    "enum": ["user", "chat_members"],
                    "default": "user",
                    "description": "Notify one user or every chat member.",
                },
                "recipient_user_id": _RECIPIENT_USER_ID,
            },
            "required": ["chat_id", "activity_type", "preview_text", "topic_value"],
        },
        "required_scopes": _ACTIVITY_SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_catalog_apps",
        "provider": "teams",
        "description": "List apps in your organization's Teams app catalog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "distribution_method": {
                    "type": "string",
                    "enum": ["store", "organization", "sideloaded"],
                    "description": "Only apps from this source. Omit for all.",
                },
                "external_id": {
                    "type": "string",
                    "description": "Only the app with this manifest ID (external_id).",
                },
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _APP_CATALOG_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_catalog_app",
        "provider": "teams",
        "description": "Fetch one app from the Teams app catalog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _CATALOG_APP_ID,
            },
            "required": ["app_id"],
        },
        "required_scopes": _APP_CATALOG_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.delete_catalog_app",
        "provider": "teams",
        "description": "Remove a custom app from your organization's app catalog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _CATALOG_APP_ID,
            },
            "required": ["app_id"],
        },
        "required_scopes": _APP_CATALOG_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_team_apps",
        "provider": "teams",
        "description": "List apps installed in a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_team_app",
        "provider": "teams",
        "description": "Fetch one app installed in a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "installation_id": _TEAM_APP_INSTALLATION_ID,
            },
            "required": ["team_id", "installation_id"],
        },
        "required_scopes": _TEAM_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.install_team_app",
        "provider": "teams",
        "description": "Install a catalog app in a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "app_id": _CATALOG_APP_ID,
                "rsc_permissions": _RSC_PERMISSIONS,
            },
            "required": ["team_id", "app_id"],
        },
        "required_scopes": _TEAM_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.upgrade_team_app",
        "provider": "teams",
        "description": "Upgrade an installed app in a team to its latest catalog version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "installation_id": _TEAM_APP_INSTALLATION_ID,
                "rsc_permissions": _RSC_PERMISSIONS,
            },
            "required": ["team_id", "installation_id"],
        },
        "required_scopes": _TEAM_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.uninstall_team_app",
        "provider": "teams",
        "description": "Remove an installed app from a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "installation_id": _TEAM_APP_INSTALLATION_ID,
            },
            "required": ["team_id", "installation_id"],
        },
        "required_scopes": _TEAM_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_chat_apps",
        "provider": "teams",
        "description": "List apps installed in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_chat_app",
        "provider": "teams",
        "description": "Fetch one app installed in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "installation_id": _CHAT_APP_INSTALLATION_ID,
            },
            "required": ["chat_id", "installation_id"],
        },
        "required_scopes": _CHAT_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.install_chat_app",
        "provider": "teams",
        "description": "Install a catalog app in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "app_id": _CATALOG_APP_ID,
                "rsc_permissions": _RSC_PERMISSIONS,
            },
            "required": ["chat_id", "app_id"],
        },
        "required_scopes": _CHAT_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.upgrade_chat_app",
        "provider": "teams",
        "description": "Upgrade an installed app in a chat to its latest catalog version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "installation_id": _CHAT_APP_INSTALLATION_ID,
                "rsc_permissions": _RSC_PERMISSIONS,
            },
            "required": ["chat_id", "installation_id"],
        },
        "required_scopes": _CHAT_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.uninstall_chat_app",
        "provider": "teams",
        "description": "Remove an installed app from a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "installation_id": _CHAT_APP_INSTALLATION_ID,
            },
            "required": ["chat_id", "installation_id"],
        },
        "required_scopes": _CHAT_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_user_apps",
        "provider": "teams",
        "description": "List apps installed in a user's personal scope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _APPS_USER_ID,
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _USER_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_user_app",
        "provider": "teams",
        "description": "Fetch one app installed in a user's personal scope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _APPS_USER_ID,
                "installation_id": _USER_APP_INSTALLATION_ID,
            },
            "required": ["installation_id"],
        },
        "required_scopes": _USER_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.install_user_app",
        "provider": "teams",
        "description": "Install a catalog app in a user's personal scope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _APPS_USER_ID,
                "app_id": _CATALOG_APP_ID,
                "rsc_permissions": _RSC_PERMISSIONS,
            },
            "required": ["app_id"],
        },
        "required_scopes": _USER_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.upgrade_user_app",
        "provider": "teams",
        "description": "Upgrade an installed app in a user's personal scope to its latest catalog version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _APPS_USER_ID,
                "installation_id": _USER_APP_INSTALLATION_ID,
                "rsc_permissions": _RSC_PERMISSIONS,
            },
            "required": ["installation_id"],
        },
        "required_scopes": _USER_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.uninstall_user_app",
        "provider": "teams",
        "description": "Remove an installed app from a user's personal scope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _APPS_USER_ID,
                "installation_id": _USER_APP_INSTALLATION_ID,
            },
            "required": ["installation_id"],
        },
        "required_scopes": _USER_APPS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_user_app_chat",
        "provider": "teams",
        "description": "Fetch the one-on-one chat between a user and an installed app",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _APPS_USER_ID,
                "installation_id": _USER_APP_INSTALLATION_ID,
            },
            "required": ["installation_id"],
        },
        "required_scopes": _USER_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_app_settings",
        "provider": "teams",
        "description": "Read tenant-wide Teams app settings",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": _APP_SETTINGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.update_app_settings",
        "provider": "teams",
        "description": "Change tenant-wide Teams app settings (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allow_user_requests_for_app_access": {
                    "type": "boolean",
                    "description": "Let users request access to apps they cannot install.",
                },
                "is_user_personal_scope_rsc_enabled": {
                    "type": "boolean",
                    "description": "Let users consent to resource-specific permissions in their personal scope.",
                },
                "is_chat_rsc_enabled": {
                    "type": "boolean",
                    "description": "Let chat members consent to resource-specific permissions in chats.",
                },
            },
        },
        "required_scopes": _APP_SETTINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_channel_tabs",
        "provider": "teams",
        "description": "List tabs pinned in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _TABS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_channel_tab",
        "provider": "teams",
        "description": "Fetch one tab in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "tab_id": _CHANNEL_TAB_ID,
            },
            "required": ["team_id", "channel_id", "tab_id"],
        },
        "required_scopes": _TABS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_channel_tab",
        "provider": "teams",
        "description": "Pin an app tab in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "app_id": _TAB_APP_ID,
                "display_name": _TAB_PROPS["display_name"],
                "entity_id": _TAB_PROPS["entity_id"],
                "content_url": _TAB_PROPS["content_url"],
                "website_url": _TAB_PROPS["website_url"],
                "remove_url": _TAB_PROPS["remove_url"],
            },
            "required": ["team_id", "channel_id", "app_id"],
        },
        "required_scopes": _TABS_CREATE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_channel_tab",
        "provider": "teams",
        "description": "Rename or reconfigure a tab in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "tab_id": _CHANNEL_TAB_ID,
                "display_name": _TAB_PROPS["display_name"],
                "entity_id": _TAB_PROPS["entity_id"],
                "content_url": _TAB_PROPS["content_url"],
                "website_url": _TAB_PROPS["website_url"],
                "remove_url": _TAB_PROPS["remove_url"],
            },
            "required": ["team_id", "channel_id", "tab_id"],
        },
        "required_scopes": _TABS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_channel_tab",
        "provider": "teams",
        "description": "Remove a tab from a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "tab_id": _CHANNEL_TAB_ID,
            },
            "required": ["team_id", "channel_id", "tab_id"],
        },
        "required_scopes": _TABS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_chat_tabs",
        "provider": "teams",
        "description": "List tabs pinned in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _TABS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_chat_tab",
        "provider": "teams",
        "description": "Fetch one tab in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "tab_id": _CHAT_TAB_ID,
            },
            "required": ["chat_id", "tab_id"],
        },
        "required_scopes": _TABS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_chat_tab",
        "provider": "teams",
        "description": "Pin an app tab in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "app_id": _TAB_APP_ID,
                "display_name": _TAB_PROPS["display_name"],
                "entity_id": _TAB_PROPS["entity_id"],
                "content_url": _TAB_PROPS["content_url"],
                "website_url": _TAB_PROPS["website_url"],
                "remove_url": _TAB_PROPS["remove_url"],
            },
            "required": ["chat_id", "app_id"],
        },
        "required_scopes": _TABS_CREATE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_chat_tab",
        "provider": "teams",
        "description": "Rename or reconfigure a tab in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "tab_id": _CHAT_TAB_ID,
                "display_name": _TAB_PROPS["display_name"],
                "entity_id": _TAB_PROPS["entity_id"],
                "content_url": _TAB_PROPS["content_url"],
                "website_url": _TAB_PROPS["website_url"],
                "remove_url": _TAB_PROPS["remove_url"],
            },
            "required": ["chat_id", "tab_id"],
        },
        "required_scopes": _TABS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_chat_tab",
        "provider": "teams",
        "description": "Remove a tab from a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "tab_id": _CHAT_TAB_ID,
            },
            "required": ["chat_id", "tab_id"],
        },
        "required_scopes": _TABS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_tags",
        "provider": "teams",
        "description": "List tags in a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "top": _TOP_50,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _TAGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_tag",
        "provider": "teams",
        "description": "Fetch one tag in a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "tag_id": _TAG_ID,
            },
            "required": ["team_id", "tag_id"],
        },
        "required_scopes": _TAGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_tag",
        "provider": "teams",
        "description": "Create a tag in a team with its first members",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "display_name": {
                    "type": "string",
                    "description": "Tag name people type after @ (up to 40 characters).",
                },
                "description": {
                    "type": "string",
                    "description": "What the tag is for.",
                },
                "member_user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 25,
                    "description": "User object IDs of team members to tag, from teams.list_team_members user_id.",
                },
            },
            "required": ["team_id", "display_name", "member_user_ids"],
        },
        "required_scopes": _TAGS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_tag",
        "provider": "teams",
        "description": "Rename a tag or change its description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "tag_id": _TAG_ID,
                "display_name": {"type": "string", "description": "New tag name."},
                "description": {"type": "string", "description": "New description."},
            },
            "required": ["team_id", "tag_id"],
        },
        "required_scopes": _TAGS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_tag",
        "provider": "teams",
        "description": "Delete a tag from a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "tag_id": _TAG_ID,
            },
            "required": ["team_id", "tag_id"],
        },
        "required_scopes": _TAGS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_tag_members",
        "provider": "teams",
        "description": "List members of a tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "tag_id": _TAG_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "tag_id"],
        },
        "required_scopes": _TAGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_tag_member",
        "provider": "teams",
        "description": "Fetch one member of a tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "tag_id": _TAG_ID,
                "tag_member_id": _TAG_MEMBER_ID,
            },
            "required": ["team_id", "tag_id", "tag_member_id"],
        },
        "required_scopes": _TAGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.add_tag_member",
        "provider": "teams",
        "description": "Add a team member to a tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "tag_id": _TAG_ID,
                "user_id": {
                    "type": "string",
                    "description": "User object ID of a team member, from teams.list_team_members user_id.",
                },
            },
            "required": ["team_id", "tag_id", "user_id"],
        },
        "required_scopes": _TAGS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_tag_member",
        "provider": "teams",
        "description": "Remove a member from a tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "tag_id": _TAG_ID,
                "tag_member_id": _TAG_MEMBER_ID,
            },
            "required": ["team_id", "tag_id", "tag_member_id"],
        },
        "required_scopes": _TAGS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.provision_channel_email",
        "provider": "teams",
        "description": "Give a channel an email address so mail can be posted to it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_channel_email",
        "provider": "teams",
        "description": "Remove a channel's email address",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_channel_shared_teams",
        "provider": "teams",
        "description": "List teams a shared channel is shared with",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_channel_shared_team",
        "provider": "teams",
        "description": "Fetch one team a shared channel is shared with",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "shared_team_id": _SHARED_TEAM_ID,
            },
            "required": ["team_id", "channel_id", "shared_team_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_shared_team_allowed_members",
        "provider": "teams",
        "description": "List members of a shared-with team who can use the shared channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "shared_team_id": _SHARED_TEAM_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id", "shared_team_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.unshare_channel",
        "provider": "teams",
        "description": "Stop sharing a shared channel with a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "shared_team_id": _SHARED_TEAM_ID,
            },
            "required": ["team_id", "channel_id", "shared_team_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.check_channel_access",
        "provider": "teams",
        "description": "Check whether a user can access a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "user_id": {
                    "type": "string",
                    "description": "User object ID to check. Give this or user_principal_name.",
                },
                "user_principal_name": {
                    "type": "string",
                    "description": "User principal name to check (e.g. alice@contoso.com).",
                },
                "tenant_id": {
                    "type": "string",
                    "description": "Tenant ID of an external user. Defaults to your tenant.",
                },
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_channel_message_hosted_contents",
        "provider": "teams",
        "description": "List images and other content hosted in a channel message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _CHANNEL_MESSAGE_ID,
                "reply_id": _REPLY_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id", "message_id"],
        },
        "required_scopes": _CHANNEL_MESSAGES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_chat_message_hosted_contents",
        "provider": "teams",
        "description": "List images and other content hosted in a chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _CHAT_MESSAGE_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": _CHAT_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.add_team_members",
        "provider": "teams",
        "description": "Add several users to a team in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "user_ids": _BULK_USER_IDS,
                "role": _MEMBER_ROLE,
            },
            "required": ["team_id", "user_ids"],
        },
        "required_scopes": _TEAM_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_team_members",
        "provider": "teams",
        "description": "Remove several users from a team in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "user_ids": _BULK_USER_IDS,
            },
            "required": ["team_id", "user_ids"],
        },
        "required_scopes": _TEAM_MEMBERS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_team",
        "provider": "teams",
        "description": "Delete a team and its Microsoft 365 group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
            },
            "required": ["team_id"],
        },
        "required_scopes": _GROUP_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.send_activity_notification_to_recipients",
        "provider": "teams",
        "description": "Send one activity feed notification to several users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "recipient_user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "User object IDs to notify, such as user_id from a members list.",
                },
                **_ACTIVITY_PROPS,
            },
            "required": [
                "recipient_user_ids",
                "activity_type",
                "preview_text",
                "topic_value",
            ],
        },
        "required_scopes": _ACTIVITY_SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_transcript_metadata",
        "provider": "teams",
        "description": "Fetch speaker and timing metadata for a meeting transcript",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "transcript_id": _TRANSCRIPT_ID,
            },
            "required": ["meeting_id", "transcript_id"],
        },
        "required_scopes": _MEETING_TRANSCRIPTS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_schedule",
        "provider": "teams",
        "description": "Get a team's Shifts schedule and its settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.configure_schedule",
        "provider": "teams",
        "description": "Turn on a team's Shifts schedule or change its settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_zone": _SCHEDULE_TIME_ZONE,
                "enabled": _SCHEDULE_ENABLED,
                "time_clock_enabled": _SCHEDULE_FLAG_TIME_CLOCK,
                "open_shifts_enabled": _SCHEDULE_FLAG_OPEN,
                "swap_shifts_requests_enabled": _SCHEDULE_FLAG_SWAP,
                "offer_shift_requests_enabled": _SCHEDULE_FLAG_OFFER,
                "time_off_requests_enabled": _SCHEDULE_FLAG_TIME_OFF,
                "start_day_of_week": _START_DAY_OF_WEEK,
            },
            "required": ["team_id", "time_zone"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.share_schedule",
        "provider": "teams",
        "description": "Publish draft shifts and time off in a date range to the team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "start_datetime": _SHARE_START,
                "end_datetime": _SHARE_END,
                "notify_team": _NOTIFY_TEAM,
            },
            "required": ["team_id", "start_datetime", "end_datetime"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_scheduling_groups",
        "provider": "teams",
        "description": "List scheduling groups (roles) in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_scheduling_group",
        "provider": "teams",
        "description": "Get one scheduling group in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "scheduling_group_id": _SCHEDULING_GROUP_ID,
            },
            "required": ["team_id", "scheduling_group_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_scheduling_group",
        "provider": "teams",
        "description": "Create a scheduling group in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "display_name": _GROUP_NAME,
                "user_ids": _GROUP_USER_IDS,
                "code": _EXTERNAL_CODE,
            },
            "required": ["team_id", "display_name"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_scheduling_group",
        "provider": "teams",
        "description": "Rename a scheduling group or change its members",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "scheduling_group_id": _SCHEDULING_GROUP_ID,
                "display_name": _GROUP_NAME,
                "user_ids": _GROUP_USER_IDS,
                "code": _EXTERNAL_CODE,
                "is_active": _IS_ACTIVE,
            },
            "required": ["team_id", "scheduling_group_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_scheduling_group",
        "provider": "teams",
        "description": "Deactivate a scheduling group in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "scheduling_group_id": _SCHEDULING_GROUP_ID,
            },
            "required": ["team_id", "scheduling_group_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_shifts",
        "provider": "teams",
        "description": "List shifts in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "start_after": _RANGE_START,
                "end_before": _RANGE_END,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_shift",
        "provider": "teams",
        "description": "Get one shift in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "shift_id": _SHIFT_ID,
            },
            "required": ["team_id", "shift_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_shift",
        "provider": "teams",
        "description": "Assign a new shift to a team member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "user_id": _SCHEDULE_USER_ID,
                "scheduling_group_id": _SCHEDULING_GROUP_ID,
                "start_datetime": _ITEM_START,
                "end_datetime": _ITEM_END,
                "display_name": _SHIFT_LABEL,
                "notes": _SHIFT_NOTES,
                "theme": _THEME,
                "activities": _SHIFT_ACTIVITIES,
                "draft": _DRAFT,
            },
            "required": [
                "team_id",
                "user_id",
                "scheduling_group_id",
                "start_datetime",
                "end_datetime",
            ],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_shift",
        "provider": "teams",
        "description": "Change a shift's time, assignee, or details",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "shift_id": _SHIFT_ID,
                "user_id": _SCHEDULE_USER_ID,
                "scheduling_group_id": _SCHEDULING_GROUP_ID,
                "start_datetime": _ITEM_START,
                "end_datetime": _ITEM_END,
                "display_name": _SHIFT_LABEL,
                "notes": _SHIFT_NOTES,
                "theme": _THEME,
                "activities": _SHIFT_ACTIVITIES,
                "draft": _DRAFT,
            },
            "required": ["team_id", "shift_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_shift",
        "provider": "teams",
        "description": "Delete a shift from a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "shift_id": _SHIFT_ID,
            },
            "required": ["team_id", "shift_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_open_shifts",
        "provider": "teams",
        "description": "List open shifts anyone in a group can request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "start_after": _RANGE_START,
                "end_before": _RANGE_END,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_open_shift",
        "provider": "teams",
        "description": "Get one open shift in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "open_shift_id": _OPEN_SHIFT_ID,
            },
            "required": ["team_id", "open_shift_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_open_shift",
        "provider": "teams",
        "description": "Create an open shift in a scheduling group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "scheduling_group_id": _SCHEDULING_GROUP_ID,
                "start_datetime": _ITEM_START,
                "end_datetime": _ITEM_END,
                "display_name": _SHIFT_LABEL,
                "notes": _SHIFT_NOTES,
                "theme": _THEME,
                "activities": _SHIFT_ACTIVITIES,
                "draft": _DRAFT,
                "open_slot_count": _OPEN_SLOT_COUNT,
            },
            "required": [
                "team_id",
                "scheduling_group_id",
                "start_datetime",
                "end_datetime",
            ],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_open_shift",
        "provider": "teams",
        "description": "Change an open shift's time, slots, or details",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "open_shift_id": _OPEN_SHIFT_ID,
                "scheduling_group_id": _SCHEDULING_GROUP_ID,
                "start_datetime": _ITEM_START,
                "end_datetime": _ITEM_END,
                "display_name": _SHIFT_LABEL,
                "notes": _SHIFT_NOTES,
                "theme": _THEME,
                "activities": _SHIFT_ACTIVITIES,
                "draft": _DRAFT,
                "open_slot_count": _OPEN_SLOT_COUNT,
            },
            "required": ["team_id", "open_shift_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_open_shift",
        "provider": "teams",
        "description": "Delete an open shift from a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "open_shift_id": _OPEN_SHIFT_ID,
            },
            "required": ["team_id", "open_shift_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_times_off",
        "provider": "teams",
        "description": "List time off entries in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "start_after": _RANGE_START,
                "end_before": _RANGE_END,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_time_off",
        "provider": "teams",
        "description": "Get one time off entry in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_off_id": _TIME_OFF_ID,
            },
            "required": ["team_id", "time_off_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_time_off",
        "provider": "teams",
        "description": "Add time off for a team member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "user_id": _SCHEDULE_USER_ID,
                "time_off_reason_id": _TIME_OFF_REASON_ID,
                "start_datetime": _ITEM_START,
                "end_datetime": _ITEM_END,
                "theme": _THEME,
                "draft": _DRAFT,
            },
            "required": [
                "team_id",
                "user_id",
                "time_off_reason_id",
                "start_datetime",
                "end_datetime",
            ],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_time_off",
        "provider": "teams",
        "description": "Change a time off entry's dates, reason, or assignee",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_off_id": _TIME_OFF_ID,
                "user_id": _SCHEDULE_USER_ID,
                "time_off_reason_id": _TIME_OFF_REASON_ID,
                "start_datetime": _ITEM_START,
                "end_datetime": _ITEM_END,
                "theme": _THEME,
                "draft": _DRAFT,
            },
            "required": ["team_id", "time_off_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_time_off",
        "provider": "teams",
        "description": "Delete a time off entry from a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_off_id": _TIME_OFF_ID,
            },
            "required": ["team_id", "time_off_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_time_off_reasons",
        "provider": "teams",
        "description": "List the time off reasons a team's schedule offers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_time_off_reason",
        "provider": "teams",
        "description": "Get one time off reason in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_off_reason_id": _TIME_OFF_REASON_ID,
            },
            "required": ["team_id", "time_off_reason_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_time_off_reason",
        "provider": "teams",
        "description": "Add a time off reason to a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "display_name": _REASON_NAME,
                "icon_type": _REASON_ICON,
                "code": _EXTERNAL_CODE,
            },
            "required": ["team_id", "display_name"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_time_off_reason",
        "provider": "teams",
        "description": "Rename a time off reason or change its icon",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_off_reason_id": _TIME_OFF_REASON_ID,
                "display_name": _REASON_NAME,
                "icon_type": _REASON_ICON,
                "code": _EXTERNAL_CODE,
                "is_active": _IS_ACTIVE,
            },
            "required": ["team_id", "time_off_reason_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_time_off_reason",
        "provider": "teams",
        "description": "Deactivate a time off reason in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_off_reason_id": _TIME_OFF_REASON_ID,
            },
            "required": ["team_id", "time_off_reason_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_time_off_requests",
        "provider": "teams",
        "description": "List time off requests in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "state": _REQUEST_STATE,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_time_off_request",
        "provider": "teams",
        "description": "Get one time off request in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _TIME_OFF_REQUEST_ID,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_time_off_request",
        "provider": "teams",
        "description": "Request time off in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_off_reason_id": _TIME_OFF_REASON_ID,
                "start_datetime": _ITEM_START,
                "end_datetime": _ITEM_END,
                "sender_message": _SENDER_MESSAGE,
            },
            "required": [
                "team_id",
                "time_off_reason_id",
                "start_datetime",
                "end_datetime",
            ],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.approve_time_off_request",
        "provider": "teams",
        "description": "Approve a time off request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _TIME_OFF_REQUEST_ID,
                "message": _DECISION_MESSAGE,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.decline_time_off_request",
        "provider": "teams",
        "description": "Decline a time off request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _TIME_OFF_REQUEST_ID,
                "message": _DECISION_MESSAGE,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_time_off_request",
        "provider": "teams",
        "description": "Delete a time off request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _TIME_OFF_REQUEST_ID,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_swap_shift_requests",
        "provider": "teams",
        "description": "List shift swap requests in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "state": _REQUEST_STATE,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_swap_shift_request",
        "provider": "teams",
        "description": "Get one shift swap request in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _SWAP_SHIFT_REQUEST_ID,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_swap_shift_request",
        "provider": "teams",
        "description": "Ask a coworker to swap shifts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "sender_shift_id": _SENDER_SHIFT_ID,
                "recipient_user_id": _RECIPIENT_SCHEDULE_USER_ID,
                "recipient_shift_id": _RECIPIENT_SHIFT_ID,
                "sender_message": _SENDER_MESSAGE,
            },
            "required": [
                "team_id",
                "sender_shift_id",
                "recipient_user_id",
                "recipient_shift_id",
            ],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.approve_swap_shift_request",
        "provider": "teams",
        "description": "Approve a shift swap request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _SWAP_SHIFT_REQUEST_ID,
                "message": _DECISION_MESSAGE,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.decline_swap_shift_request",
        "provider": "teams",
        "description": "Decline a shift swap request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _SWAP_SHIFT_REQUEST_ID,
                "message": _DECISION_MESSAGE,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_offer_shift_requests",
        "provider": "teams",
        "description": "List shift offer requests in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "state": _REQUEST_STATE,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_offer_shift_request",
        "provider": "teams",
        "description": "Get one shift offer request in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _OFFER_SHIFT_REQUEST_ID,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_offer_shift_request",
        "provider": "teams",
        "description": "Offer one of your shifts to a coworker",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "sender_shift_id": _SENDER_SHIFT_ID,
                "recipient_user_id": _RECIPIENT_SCHEDULE_USER_ID,
                "sender_message": _SENDER_MESSAGE,
            },
            "required": ["team_id", "sender_shift_id", "recipient_user_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.approve_offer_shift_request",
        "provider": "teams",
        "description": "Approve a shift offer request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _OFFER_SHIFT_REQUEST_ID,
                "message": _DECISION_MESSAGE,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.decline_offer_shift_request",
        "provider": "teams",
        "description": "Decline a shift offer request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _OFFER_SHIFT_REQUEST_ID,
                "message": _DECISION_MESSAGE,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_open_shift_requests",
        "provider": "teams",
        "description": "List open shift requests in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "state": _REQUEST_STATE,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_open_shift_request",
        "provider": "teams",
        "description": "Get one open shift request in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _OPEN_SHIFT_REQUEST_ID,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_open_shift_request",
        "provider": "teams",
        "description": "Request to take an open shift",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "open_shift_id": _OPEN_SHIFT_ID,
                "sender_message": _SENDER_MESSAGE,
            },
            "required": ["team_id", "open_shift_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.approve_open_shift_request",
        "provider": "teams",
        "description": "Approve an open shift request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _OPEN_SHIFT_REQUEST_ID,
                "message": _DECISION_MESSAGE,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.decline_open_shift_request",
        "provider": "teams",
        "description": "Decline an open shift request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "request_id": _OPEN_SHIFT_REQUEST_ID,
                "message": _DECISION_MESSAGE,
            },
            "required": ["team_id", "request_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_time_cards",
        "provider": "teams",
        "description": "List time clock entries in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "clocked_in_after": _CLOCK_RANGE_START,
                "state": _TIME_CARD_STATE,
                "top": _TOP_50,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_time_card",
        "provider": "teams",
        "description": "Get one time clock entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_card_id": _TIME_CARD_ID,
            },
            "required": ["team_id", "time_card_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_time_card",
        "provider": "teams",
        "description": "Record a completed time clock entry for a team member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "user_id": _SCHEDULE_USER_ID,
                "clock_in_datetime": _CLOCK_IN,
                "clock_out_datetime": _CLOCK_OUT,
                "notes": _TIME_CARD_NOTES,
                "at_approved_location": _AT_APPROVED_LOCATION,
            },
            "required": ["team_id", "user_id", "clock_in_datetime"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_time_card",
        "provider": "teams",
        "description": "Correct the clock times or notes on a time clock entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_card_id": _TIME_CARD_ID,
                "clock_in_datetime": _CLOCK_IN,
                "clock_out_datetime": _CLOCK_OUT,
                "notes": _TIME_CARD_NOTES,
            },
            "required": ["team_id", "time_card_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_time_card",
        "provider": "teams",
        "description": "Delete a time clock entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_card_id": _TIME_CARD_ID,
            },
            "required": ["team_id", "time_card_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.clock_in",
        "provider": "teams",
        "description": "Clock in to start a time clock entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "on_behalf_of_user_id": _ON_BEHALF_OF,
                "notes": _EVENT_NOTES,
                "at_approved_location": _AT_APPROVED_LOCATION,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.clock_out",
        "provider": "teams",
        "description": "Clock out to end a time clock entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_card_id": _TIME_CARD_ID,
                "notes": _EVENT_NOTES,
                "at_approved_location": _AT_APPROVED_LOCATION,
            },
            "required": ["team_id", "time_card_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.start_break",
        "provider": "teams",
        "description": "Start a break on an open time clock entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_card_id": _TIME_CARD_ID,
                "notes": _EVENT_NOTES,
                "at_approved_location": _AT_APPROVED_LOCATION,
            },
            "required": ["team_id", "time_card_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.end_break",
        "provider": "teams",
        "description": "End the current break on a time clock entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_card_id": _TIME_CARD_ID,
                "notes": _EVENT_NOTES,
                "at_approved_location": _AT_APPROVED_LOCATION,
            },
            "required": ["team_id", "time_card_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.confirm_time_card",
        "provider": "teams",
        "description": "Confirm a finished time clock entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "time_card_id": _TIME_CARD_ID,
            },
            "required": ["team_id", "time_card_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_day_notes",
        "provider": "teams",
        "description": "List day notes in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "date": _DAY_NOTE_DATE_FILTER,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_day_note",
        "provider": "teams",
        "description": "Get one day note in a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "day_note_id": _DAY_NOTE_ID,
            },
            "required": ["team_id", "day_note_id"],
        },
        "required_scopes": _SCHEDULE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_day_note",
        "provider": "teams",
        "description": "Add a note for one day of a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "date": _DAY_NOTE_DATE,
                "text": _DAY_NOTE_TEXT,
                "draft": _DRAFT,
            },
            "required": ["team_id", "date", "text"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_day_note",
        "provider": "teams",
        "description": "Change the text or date of a day note",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "day_note_id": _DAY_NOTE_ID,
                "date": _DAY_NOTE_DATE,
                "text": _DAY_NOTE_TEXT,
                "draft": _DRAFT,
            },
            "required": ["team_id", "day_note_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_day_note",
        "provider": "teams",
        "description": "Delete a day note from a team's schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "day_note_id": _DAY_NOTE_ID,
            },
            "required": ["team_id", "day_note_id"],
        },
        "required_scopes": _SCHEDULE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_shift_preferences",
        "provider": "teams",
        "description": "Get the weekly availability a user set for Shifts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _PREFS_USER_ID,
            },
        },
        "required_scopes": _SHIFT_PREFS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.update_shift_preferences",
        "provider": "teams",
        "description": "Replace the weekly availability a user set for Shifts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _PREFS_USER_ID,
                "availability": _AVAILABILITY,
            },
            "required": ["availability"],
        },
        "required_scopes": _SHIFT_PREFS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_workforce_integrations",
        "provider": "teams",
        "description": "List workforce integrations connected to Shifts",
        "parameter_schema": {
            "type": "object",
            "properties": {"next_link": _NEXT_LINK},
        },
        "required_scopes": _WORKFORCE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_workforce_integration",
        "provider": "teams",
        "description": "Get one workforce integration connected to Shifts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "integration_id": _WORKFORCE_INTEGRATION_ID,
            },
            "required": ["integration_id"],
        },
        "required_scopes": _WORKFORCE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_workforce_integration",
        "provider": "teams",
        "description": "Connect a workforce management system to Shifts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": _WFI_NAME,
                "url": _WFI_URL,
                "api_version": _WFI_API_VERSION,
                "is_active": _WFI_ACTIVE,
                "supported_entities": _WFI_ENTITIES,
                "eligibility_filtering_entities": _WFI_ELIGIBILITY,
                "shared_secret": _WFI_SECRET,
            },
            "required": ["display_name", "url", "shared_secret"],
        },
        "required_scopes": _WORKFORCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_workforce_integration",
        "provider": "teams",
        "description": "Change a workforce integration's URL, entities, or secret",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "integration_id": _WORKFORCE_INTEGRATION_ID,
                "display_name": _WFI_NAME,
                "url": _WFI_URL,
                "api_version": _WFI_API_VERSION,
                "is_active": _WFI_ACTIVE,
                "supported_entities": _WFI_ENTITIES,
                "eligibility_filtering_entities": _WFI_ELIGIBILITY,
                "shared_secret": _WFI_SECRET,
            },
            "required": ["integration_id"],
        },
        "required_scopes": _WORKFORCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_workforce_integration",
        "provider": "teams",
        "description": "Disconnect a workforce integration from Shifts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "integration_id": _WORKFORCE_INTEGRATION_ID,
            },
            "required": ["integration_id"],
        },
        "required_scopes": _WORKFORCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_my_webinars",
        "provider": "teams",
        "description": "List webinars the signed-in user organizes or co-organizes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role": _EVENT_ROLE,
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_user_webinars",
        "provider": "teams",
        "description": "List webinars a given user organizes or co-organizes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _EVENT_USER_ID,
                "role": _EVENT_ROLE,
                "next_link": _NEXT_LINK,
            },
            "required": ["user_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_webinar",
        "provider": "teams",
        "description": "Get a webinar and its schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_webinar",
        "provider": "teams",
        "description": "Create a draft webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": _EVENT_NAME,
                "description": _EVENT_DESCRIPTION,
                "start_datetime": _EVENT_START,
                "end_datetime": _EVENT_END,
                "time_zone": _EVENT_TIME_ZONE,
                "audience": _EVENT_AUDIENCE,
                "co_organizers": _CO_ORGANIZERS,
                "attendee_email_notifications": _ATTENDEE_EMAILS,
                "is_registration_required": _REGISTRATION_REQUIRED,
            },
            "required": ["display_name", "start_datetime", "end_datetime"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_webinar",
        "provider": "teams",
        "description": "Change a webinar's title, time, audience, or settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "display_name": _EVENT_NAME,
                "description": _EVENT_DESCRIPTION,
                "start_datetime": _EVENT_START,
                "end_datetime": _EVENT_END,
                "time_zone": _EVENT_TIME_ZONE,
                "audience": _EVENT_AUDIENCE,
                "co_organizers": _CO_ORGANIZERS,
                "attendee_email_notifications": _ATTENDEE_EMAILS,
                "is_registration_required": _REGISTRATION_REQUIRED,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.publish_webinar",
        "provider": "teams",
        "description": "Publish a draft webinar so attendees can see it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.cancel_webinar",
        "provider": "teams",
        "description": "Cancel a webinar and notify attendees",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.set_webinar_external_id",
        "provider": "teams",
        "description": "Link a webinar to an ID in another system",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "external_event_id": _EXTERNAL_EVENT_ID,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_webinar_sessions",
        "provider": "teams",
        "description": "List the sessions of a webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_webinar_session",
        "provider": "teams",
        "description": "Get one session of a webinar with its join link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "session_id": _WEBINAR_SESSION_ID,
            },
            "required": ["webinar_id", "session_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_webinar_presenters",
        "provider": "teams",
        "description": "List presenters of a webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_webinar_presenter",
        "provider": "teams",
        "description": "Get one presenter of a webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "presenter_id": _WEBINAR_PRESENTER_ID,
            },
            "required": ["webinar_id", "presenter_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.add_webinar_presenter",
        "provider": "teams",
        "description": "Add a colleague or guest as a webinar presenter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "user_id": _PRESENTER_USER_ID,
                "tenant_id": _PRESENTER_TENANT_ID,
                "guest_display_name": _GUEST_NAME,
                "guest_email": _GUEST_EMAIL,
                "details": _PRESENTER_DETAILS,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_webinar_presenter",
        "provider": "teams",
        "description": "Change a webinar presenter's bio and profile links",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "presenter_id": _WEBINAR_PRESENTER_ID,
                "details": _PRESENTER_DETAILS,
            },
            "required": ["webinar_id", "presenter_id", "details"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_webinar_presenter",
        "provider": "teams",
        "description": "Remove a presenter from a webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "presenter_id": _WEBINAR_PRESENTER_ID,
            },
            "required": ["webinar_id", "presenter_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_webinar_registration_config",
        "provider": "teams",
        "description": "Get capacity and registration settings of a webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_webinar_registration_questions",
        "provider": "teams",
        "description": "List the questions on a webinar's sign-up form",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.add_webinar_registration_question",
        "provider": "teams",
        "description": "Add a custom or predefined question to a webinar's sign-up form",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "label": _PREDEFINED_LABEL,
                "display_name": _QUESTION_TEXT,
                "answer_input_type": _ANSWER_INPUT,
                "answer_choices": _ANSWER_CHOICES,
                "is_required": _QUESTION_REQUIRED,
            },
            "required": ["webinar_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_webinar_registration_question",
        "provider": "teams",
        "description": "Remove a question from a webinar's sign-up form",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "question_id": _QUESTION_ID,
            },
            "required": ["webinar_id", "question_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.register_for_webinar",
        "provider": "teams",
        "description": "Register the signed-in user for a webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "preferred_timezone": _PREFERRED_TZ,
                "preferred_language": _PREFERRED_LANGUAGE,
                "answers": _REGISTRATION_ANSWERS,
            },
            "required": ["webinar_id", "preferred_timezone", "preferred_language"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_webinar_registration",
        "provider": "teams",
        "description": "Get one registration for a webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "registration_id": _REGISTRATION_ID,
            },
            "required": ["webinar_id", "registration_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.cancel_webinar_registration",
        "provider": "teams",
        "description": "Cancel a registration for a webinar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "registration_id": _REGISTRATION_ID,
            },
            "required": ["webinar_id", "registration_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_webinar_attendance_reports",
        "provider": "teams",
        "description": "List attendance reports for a webinar session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "session_id": _WEBINAR_SESSION_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["webinar_id", "session_id"],
        },
        "required_scopes": _EVENT_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_webinar_attendance_report",
        "provider": "teams",
        "description": "Get one attendance report for a webinar session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "session_id": _WEBINAR_SESSION_ID,
                "report_id": _EVENT_REPORT_ID,
            },
            "required": ["webinar_id", "session_id", "report_id"],
        },
        "required_scopes": _EVENT_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_webinar_attendance_records",
        "provider": "teams",
        "description": "List who attended a webinar session and for how long",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webinar_id": _WEBINAR_ID,
                "session_id": _WEBINAR_SESSION_ID,
                "report_id": _EVENT_REPORT_ID,
                "top": _TOP_250,
                "next_link": _NEXT_LINK,
            },
            "required": ["webinar_id", "session_id", "report_id"],
        },
        "required_scopes": _EVENT_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_my_townhalls",
        "provider": "teams",
        "description": "List town halls the signed-in user organizes or co-organizes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role": _EVENT_ROLE,
                "next_link": _NEXT_LINK,
            },
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_townhall",
        "provider": "teams",
        "description": "Get a town hall and its schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.create_townhall",
        "provider": "teams",
        "description": "Create a draft town hall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": _EVENT_NAME,
                "description": _EVENT_DESCRIPTION,
                "start_datetime": _EVENT_START,
                "end_datetime": _EVENT_END,
                "time_zone": _EVENT_TIME_ZONE,
                "audience": _EVENT_AUDIENCE,
                "co_organizers": _CO_ORGANIZERS,
                "attendee_email_notifications": _ATTENDEE_EMAILS,
                "is_invite_only": _INVITE_ONLY,
                "invited_attendees": _INVITED_ATTENDEES,
            },
            "required": ["display_name", "start_datetime", "end_datetime"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.update_townhall",
        "provider": "teams",
        "description": "Change a town hall's title, time, audience, or settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "display_name": _EVENT_NAME,
                "description": _EVENT_DESCRIPTION,
                "start_datetime": _EVENT_START,
                "end_datetime": _EVENT_END,
                "time_zone": _EVENT_TIME_ZONE,
                "audience": _EVENT_AUDIENCE,
                "co_organizers": _CO_ORGANIZERS,
                "attendee_email_notifications": _ATTENDEE_EMAILS,
                "is_invite_only": _INVITE_ONLY,
                "invited_attendees": _INVITED_ATTENDEES,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.publish_townhall",
        "provider": "teams",
        "description": "Publish a draft town hall so attendees can see it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.cancel_townhall",
        "provider": "teams",
        "description": "Cancel a town hall and notify attendees",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.set_townhall_external_id",
        "provider": "teams",
        "description": "Link a town hall to an ID in another system",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "external_event_id": _EXTERNAL_EVENT_ID,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_townhall_sessions",
        "provider": "teams",
        "description": "List the sessions of a town hall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_townhall_session",
        "provider": "teams",
        "description": "Get one session of a town hall with its join link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "session_id": _TOWNHALL_SESSION_ID,
            },
            "required": ["townhall_id", "session_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_townhall_presenters",
        "provider": "teams",
        "description": "List presenters of a town hall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_townhall_presenter",
        "provider": "teams",
        "description": "Get one presenter of a town hall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "presenter_id": _TOWNHALL_PRESENTER_ID,
            },
            "required": ["townhall_id", "presenter_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.add_townhall_presenter",
        "provider": "teams",
        "description": "Add a colleague or guest as a town hall presenter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "user_id": _PRESENTER_USER_ID,
                "tenant_id": _PRESENTER_TENANT_ID,
                "guest_display_name": _GUEST_NAME,
                "guest_email": _GUEST_EMAIL,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_townhall_presenter",
        "provider": "teams",
        "description": "Remove a presenter from a town hall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "presenter_id": _TOWNHALL_PRESENTER_ID,
            },
            "required": ["townhall_id", "presenter_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_townhall_registration_config",
        "provider": "teams",
        "description": "Get capacity and registration settings of a town hall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
            },
            "required": ["townhall_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_townhall_registration",
        "provider": "teams",
        "description": "Get one registration for a town hall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "registration_id": _REGISTRATION_ID,
            },
            "required": ["townhall_id", "registration_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.cancel_townhall_registration",
        "provider": "teams",
        "description": "Cancel a registration for a town hall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "registration_id": _REGISTRATION_ID,
            },
            "required": ["townhall_id", "registration_id"],
        },
        "required_scopes": _VIRTUAL_EVENTS_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_townhall_attendance_reports",
        "provider": "teams",
        "description": "List attendance reports for a town hall session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "session_id": _TOWNHALL_SESSION_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["townhall_id", "session_id"],
        },
        "required_scopes": _EVENT_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_townhall_attendance_report",
        "provider": "teams",
        "description": "Get one attendance report for a town hall session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "session_id": _TOWNHALL_SESSION_ID,
                "report_id": _EVENT_REPORT_ID,
            },
            "required": ["townhall_id", "session_id", "report_id"],
        },
        "required_scopes": _EVENT_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_townhall_attendance_records",
        "provider": "teams",
        "description": "List who attended a town hall session and for how long",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "townhall_id": _TOWNHALL_ID,
                "session_id": _TOWNHALL_SESSION_ID,
                "report_id": _EVENT_REPORT_ID,
                "top": _TOP_250,
                "next_link": _NEXT_LINK,
            },
            "required": ["townhall_id", "session_id", "report_id"],
        },
        "required_scopes": _EVENT_ATTENDANCE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.set_work_location",
        "provider": "teams",
        "description": "Set where you are working today (office, remote, or time off)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "work_location_type": _WORK_LOCATION_TYPE,
                "place_id": _PLACE_ID,
            },
            "required": ["work_location_type"],
        },
        "required_scopes": _PRESENCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.set_automatic_work_location",
        "provider": "teams",
        "description": "Set the work location Teams detects from your network or device",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "work_location_type": _WORK_LOCATION_TYPE,
                "place_id": _PLACE_ID,
            },
            "required": ["work_location_type"],
        },
        "required_scopes": _PRESENCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.clear_work_location",
        "provider": "teams",
        "description": "Clear the work location you set by hand",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": _PRESENCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.clear_automatic_work_location",
        "provider": "teams",
        "description": "Clear the work location Teams detected automatically",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": _PRESENCE_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_chat",
        "provider": "teams",
        "description": "Delete a chat for every member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_DELETE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.restore_deleted_chat",
        "provider": "teams",
        "description": "Bring back a chat removed by teams.delete_chat within the last 7 days",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": "string",
                    "description": "ID of the chat that was passed to teams.delete_chat.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_DELETE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_chat_access_for_user",
        "provider": "teams",
        "description": "Remove a user's access to a chat and its history",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "user_id": _REMOVED_USER_ID,
                "tenant_id": _SELF_TENANT_ID,
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": _CHAT_RW_ALL,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.reply_with_quote",
        "provider": "teams",
        "description": "Reply in a chat quoting one or more earlier messages",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_ids": _QUOTED_MESSAGE_IDS,
                "body": _QUOTE_BODY,
                "body_type": _QUOTE_BODY_TYPE,
            },
            "required": ["chat_id", "message_ids", "body"],
        },
        "required_scopes": _CHAT_MESSAGE_SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.list_all_channel_members",
        "provider": "teams",
        "description": "List direct and shared-team members of a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "top": _TOP_250,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_channel_enabled_apps",
        "provider": "teams",
        "description": "List apps enabled in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _TEAM_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.enable_channel_app",
        "provider": "teams",
        "description": "Enable a team app in a shared channel; private and standard channels are refused",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "app_id": _CATALOG_APP_ID,
            },
            "required": ["team_id", "channel_id", "app_id"],
        },
        "required_scopes": _CHANNEL_APPS_MANAGE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.disable_channel_app",
        "provider": "teams",
        "description": "Disable an app in a shared channel; private and standard channels are refused",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "app_id": _ENABLED_APP_ID,
            },
            "required": ["team_id", "channel_id", "app_id"],
        },
        "required_scopes": _CHANNEL_APPS_MANAGE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.remove_incoming_channel",
        "provider": "teams",
        "description": "Remove a channel shared into this team from another team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _INCOMING_CHANNEL_ID,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": _CHANNEL_DELETE,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.get_teamwork_settings",
        "provider": "teams",
        "description": "Check whether Teams is enabled for the tenant and its region",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": _TEAMWORK_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_user_teamwork",
        "provider": "teams",
        "description": "Get a user's Teams language and data region",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _PREFS_USER_ID,
            },
        },
        "required_scopes": _USER_TEAMWORK_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_team_photo",
        "provider": "teams",
        "description": "Get the size of a team's profile photo",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
            },
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_BASIC,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_team_permission_grants",
        "provider": "teams",
        "description": "List resource-specific permissions apps hold on a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["team_id"],
        },
        "required_scopes": _TEAM_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.list_chat_permission_grants",
        "provider": "teams",
        "description": "List resource-specific permissions apps hold on a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "next_link": _NEXT_LINK,
            },
            "required": ["chat_id"],
        },
        "required_scopes": _CHAT_APPS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.get_catalog_app_bot",
        "provider": "teams",
        "description": "Get the bot ID behind a version of a catalog app",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _CATALOG_APP_ID,
                "definition_id": _APP_DEFINITION_ID,
            },
            "required": ["app_id", "definition_id"],
        },
        "required_scopes": _APP_CATALOG_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "teams.delete_targeted_chat_message",
        "provider": "teams",
        "description": "Delete a message a bot sent only to you in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": _CHAT_ID,
                "message_id": _TARGETED_MESSAGE_ID,
                "user_id": _TARGET_USER_ID,
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": _TARGETED_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "teams.delete_targeted_channel_message",
        "provider": "teams",
        "description": "Delete a message a bot sent only to you in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _TEAM_ID,
                "channel_id": _CHANNEL_ID,
                "message_id": _TARGETED_MESSAGE_ID,
                "user_id": _TARGET_USER_ID,
            },
            "required": ["team_id", "channel_id", "message_id"],
        },
        "required_scopes": _TARGETED_RW,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
]
