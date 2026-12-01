"""Discord (REST API v10) provider adapter — bot token auth.

Capability map:
    discord.get_me                       -> GET /users/@me
    discord.list_guilds                  -> GET /users/@me/guilds
    discord.list_channels                -> GET /guilds/{guild_id}/channels
    discord.get_channel                  -> GET /channels/{channel_id}
    discord.list_messages                -> GET /channels/{channel_id}/messages
    discord.send_message                 -> POST /channels/{channel_id}/messages
    discord.edit_message                 -> PATCH /channels/{channel_id}/messages/{id}
    discord.delete_message               -> DELETE /channels/{channel_id}/messages/{id}
    discord.bulk_delete_messages         -> POST /channels/{channel_id}/messages/bulk-delete
    discord.create_dm                    -> POST /users/@me/channels
    discord.add_reaction                 -> PUT /channels/{c}/messages/{m}/reactions/{e}/@me
    discord.remove_own_reaction          -> DELETE /channels/{c}/messages/{m}/reactions/{e}/@me
    discord.list_reactions               -> GET /channels/{c}/messages/{m}/reactions/{e}
    discord.list_pins                    -> GET /channels/{c}/messages/pins
    discord.pin_message                  -> PUT /channels/{c}/messages/pins/{m}
    discord.unpin_message                -> DELETE /channels/{c}/messages/pins/{m}
    discord.trigger_typing               -> POST /channels/{c}/typing
    discord.create_thread_from_message   -> POST /channels/{c}/messages/{m}/threads
    discord.create_thread                -> POST /channels/{c}/threads
    discord.join_thread                  -> PUT /channels/{c}/thread-members/@me
    discord.leave_thread                 -> DELETE /channels/{c}/thread-members/@me
    discord.list_thread_members          -> GET /channels/{c}/thread-members
    discord.list_active_threads          -> GET /guilds/{g}/threads/active
    discord.list_archived_threads        -> GET /channels/{c}/threads/archived/{public|private}
    discord.list_members                 -> GET /guilds/{g}/members
    discord.get_member                   -> GET /guilds/{g}/members/{u}
    discord.list_roles                   -> GET /guilds/{g}/roles
    discord.add_role                     -> PUT /guilds/{g}/members/{u}/roles/{r}
    discord.remove_role                  -> DELETE /guilds/{g}/members/{u}/roles/{r}
    discord.modify_self_member           -> PATCH /guilds/{g}/members/@me
    discord.list_emojis                  -> GET /guilds/{g}/emojis
    discord.list_scheduled_events        -> GET /guilds/{g}/scheduled-events
    discord.get_scheduled_event          -> GET /guilds/{g}/scheduled-events/{e}
    discord.create_scheduled_event       -> POST /guilds/{g}/scheduled-events
    discord.modify_scheduled_event       -> PATCH /guilds/{g}/scheduled-events/{e}
    discord.delete_scheduled_event       -> DELETE /guilds/{g}/scheduled-events/{e}
    discord.list_channel_webhooks        -> GET /channels/{c}/webhooks
    discord.create_webhook               -> POST /channels/{c}/webhooks
    discord.delete_webhook               -> DELETE /webhooks/{w}
    discord.execute_webhook              -> POST /webhooks/{w}/{token}
    discord.get_message                  -> GET /channels/{c}/messages/{m}
    discord.search_guild_messages        -> GET /guilds/{g}/messages/search
    discord.crosspost_message            -> POST /channels/{c}/messages/{m}/crosspost
    discord.remove_user_reaction         -> DELETE .../reactions/{e}/{user}
    discord.remove_all_reactions         -> DELETE .../reactions[/{e}]
    discord.list_poll_answer_voters      -> GET /channels/{c}/polls/{m}/answers/{a}
    discord.end_poll                     -> POST /channels/{c}/polls/{m}/expire
    discord.create_channel               -> POST /guilds/{g}/channels
    discord.modify_channel               -> PATCH /channels/{c}
    discord.delete_channel               -> DELETE /channels/{c}
    discord.modify_channel_positions     -> PATCH /guilds/{g}/channels
    discord.edit_channel_permissions     -> PUT /channels/{c}/permissions/{o}
    discord.delete_channel_permission    -> DELETE /channels/{c}/permissions/{o}
    discord.list_channel_invites         -> GET /channels/{c}/invites
    discord.create_channel_invite        -> POST /channels/{c}/invites
    discord.follow_announcement_channel  -> POST /channels/{c}/followers
    discord.set_voice_channel_status     -> PUT /channels/{c}/voice-status
    discord.get_thread_member            -> GET /channels/{c}/thread-members/{u}
    discord.add_thread_member            -> PUT /channels/{c}/thread-members/{u}
    discord.remove_thread_member         -> DELETE /channels/{c}/thread-members/{u}
    discord.list_joined_private_archived_threads
        -> GET /channels/{c}/users/@me/threads/archived/private
    discord.get_guild                    -> GET /guilds/{g}
    discord.get_guild_preview            -> GET /guilds/{g}/preview
    discord.modify_guild                 -> PATCH /guilds/{g}
    discord.leave_guild                  -> DELETE /users/@me/guilds/{g}
    discord.get_audit_log                -> GET /guilds/{g}/audit-logs
    discord.list_guild_voice_regions     -> GET /guilds/{g}/regions
    discord.list_voice_regions           -> GET /voice/regions
    discord.get_prune_count              -> GET /guilds/{g}/prune
    discord.begin_prune                  -> POST /guilds/{g}/prune
    discord.list_guild_invites           -> GET /guilds/{g}/invites
    discord.list_integrations            -> GET /guilds/{g}/integrations
    discord.delete_integration           -> DELETE /guilds/{g}/integrations/{i}
    discord.get_widget_settings          -> GET /guilds/{g}/widget
    discord.modify_widget                -> PATCH /guilds/{g}/widget
    discord.get_widget                   -> GET /guilds/{g}/widget.json
    discord.get_vanity_url               -> GET /guilds/{g}/vanity-url
    discord.get_welcome_screen           -> GET /guilds/{g}/welcome-screen
    discord.modify_welcome_screen        -> PATCH /guilds/{g}/welcome-screen
    discord.get_onboarding               -> GET /guilds/{g}/onboarding
    discord.modify_onboarding            -> PUT /guilds/{g}/onboarding
    discord.modify_incident_actions      -> PUT /guilds/{g}/incident-actions
    discord.get_voice_state              -> GET /guilds/{g}/voice-states/{@me|u}
    discord.modify_voice_state           -> PATCH /guilds/{g}/voice-states/{@me|u}
    discord.get_guild_template           -> GET /guilds/templates/{code}
    discord.list_guild_templates         -> GET /guilds/{g}/templates
    discord.create_guild_template        -> POST /guilds/{g}/templates
    discord.sync_guild_template          -> PUT /guilds/{g}/templates/{code}
    discord.modify_guild_template        -> PATCH /guilds/{g}/templates/{code}
    discord.delete_guild_template        -> DELETE /guilds/{g}/templates/{code}
    discord.search_members               -> GET /guilds/{g}/members/search
    discord.modify_member                -> PATCH /guilds/{g}/members/{u}
    discord.kick_member                  -> DELETE /guilds/{g}/members/{u}
    discord.list_bans                    -> GET /guilds/{g}/bans
    discord.get_ban                      -> GET /guilds/{g}/bans/{u}
    discord.ban_member                   -> PUT /guilds/{g}/bans/{u}
    discord.unban_member                 -> DELETE /guilds/{g}/bans/{u}
    discord.bulk_ban                     -> POST /guilds/{g}/bulk-ban
    discord.get_role                     -> GET /guilds/{g}/roles/{r}
    discord.create_role                  -> POST /guilds/{g}/roles
    discord.modify_role                  -> PATCH /guilds/{g}/roles/{r}
    discord.delete_role                  -> DELETE /guilds/{g}/roles/{r}
    discord.modify_role_positions        -> PATCH /guilds/{g}/roles
    discord.get_role_member_counts       -> GET /guilds/{g}/roles/member-counts
    discord.get_emoji                    -> GET /guilds/{g}/emojis/{e}
    discord.create_emoji                 -> POST /guilds/{g}/emojis
    discord.modify_emoji                 -> PATCH /guilds/{g}/emojis/{e}
    discord.delete_emoji                 -> DELETE /guilds/{g}/emojis/{e}
    discord.list_guild_stickers          -> GET /guilds/{g}/stickers
    discord.get_guild_sticker            -> GET /guilds/{g}/stickers/{s}
    discord.create_guild_sticker         -> POST /guilds/{g}/stickers (multipart)
    discord.modify_guild_sticker         -> PATCH /guilds/{g}/stickers/{s}
    discord.delete_guild_sticker         -> DELETE /guilds/{g}/stickers/{s}
    discord.get_sticker                  -> GET /stickers/{s}
    discord.list_sticker_packs           -> GET /sticker-packs
    discord.get_sticker_pack             -> GET /sticker-packs/{p}
    discord.list_default_soundboard_sounds -> GET /soundboard-default-sounds
    discord.list_guild_soundboard_sounds -> GET /guilds/{g}/soundboard-sounds
    discord.get_guild_soundboard_sound   -> GET /guilds/{g}/soundboard-sounds/{s}
    discord.create_guild_soundboard_sound -> POST /guilds/{g}/soundboard-sounds
    discord.modify_guild_soundboard_sound -> PATCH /guilds/{g}/soundboard-sounds/{s}
    discord.delete_guild_soundboard_sound -> DELETE /guilds/{g}/soundboard-sounds/{s}
    discord.send_soundboard_sound        -> POST /channels/{c}/send-soundboard-sound
    discord.list_scheduled_event_users   -> GET /guilds/{g}/scheduled-events/{e}/users
    discord.create_stage_instance        -> POST /stage-instances
    discord.get_stage_instance           -> GET /stage-instances/{c}
    discord.modify_stage_instance        -> PATCH /stage-instances/{c}
    discord.delete_stage_instance        -> DELETE /stage-instances/{c}
    discord.list_auto_moderation_rules   -> GET /guilds/{g}/auto-moderation/rules
    discord.get_auto_moderation_rule     -> GET /guilds/{g}/auto-moderation/rules/{r}
    discord.create_auto_moderation_rule  -> POST /guilds/{g}/auto-moderation/rules
    discord.modify_auto_moderation_rule  -> PATCH /guilds/{g}/auto-moderation/rules/{r}
    discord.delete_auto_moderation_rule  -> DELETE /guilds/{g}/auto-moderation/rules/{r}
    discord.get_invite                   -> GET /invites/{code}
    discord.delete_invite                -> DELETE /invites/{code}
    discord.list_invite_target_users     -> GET /invites/{code}/target-users (CSV)
    discord.add_invite_target_user       -> PUT /invites/{code}/target-users/{u}
    discord.remove_invite_target_user    -> DELETE /invites/{code}/target-users/{u}
    discord.bulk_add_invite_target_users -> POST /invites/{code}/target-users/bulk-add
    discord.bulk_remove_invite_target_users -> POST /invites/{code}/target-users/bulk-delete
    discord.get_invite_target_users_job_status -> GET /invites/{code}/target-users/job-status
    discord.list_guild_webhooks          -> GET /guilds/{g}/webhooks
    discord.get_webhook                  -> GET /webhooks/{w}
    discord.modify_webhook               -> PATCH /webhooks/{w}
    discord.get_webhook_message          -> GET /webhooks/{w}/{t}/messages/{m}
    discord.edit_webhook_message         -> PATCH /webhooks/{w}/{t}/messages/{m}
    discord.delete_webhook_message       -> DELETE /webhooks/{w}/{t}/messages/{m}
    discord.get_user                     -> GET /users/{u}
    discord.modify_current_user          -> PATCH /users/@me
    discord.get_application              -> GET /applications/@me
    discord.modify_application           -> PATCH /applications/@me
    discord.list_application_commands    -> GET /applications/{a}[/guilds/{g}]/commands
    discord.get_application_command      -> GET .../commands/{cmd}
    discord.create_application_command   -> POST .../commands
    discord.modify_application_command   -> PATCH .../commands/{cmd}
    discord.delete_application_command   -> DELETE .../commands/{cmd}
    discord.bulk_overwrite_application_commands -> PUT .../commands
    discord.list_command_permissions     -> GET /applications/{a}/guilds/{g}/commands[/{cmd}]/permissions
    discord.list_application_emojis      -> GET /applications/{a}/emojis
    discord.get_application_emoji        -> GET /applications/{a}/emojis/{e}
    discord.create_application_emoji     -> POST /applications/{a}/emojis
    discord.modify_application_emoji     -> PATCH /applications/{a}/emojis/{e}
    discord.delete_application_emoji     -> DELETE /applications/{a}/emojis/{e}
    discord.list_entitlements            -> GET /applications/{a}/entitlements
    discord.get_entitlement              -> GET /applications/{a}/entitlements/{en}
    discord.consume_entitlement          -> POST /applications/{a}/entitlements/{en}/consume
    discord.create_test_entitlement      -> POST /applications/{a}/entitlements
    discord.delete_test_entitlement      -> DELETE /applications/{a}/entitlements/{en}
    discord.list_skus                    -> GET /applications/{a}/skus
    discord.list_sku_subscriptions       -> GET /skus/{s}/subscriptions
    discord.get_sku_subscription         -> GET /skus/{s}/subscriptions/{id}
    discord.get_role_connection_metadata -> GET /applications/{a}/role-connections/metadata
    discord.update_role_connection_metadata -> PUT /applications/{a}/role-connections/metadata
    discord.get_activity_instance        -> GET /applications/{a}/activity-instances/{i}
    discord.create_lobby                 -> POST /lobbies
    discord.get_lobby                    -> GET /lobbies/{l}
    discord.modify_lobby                 -> PATCH /lobbies/{l}
    discord.delete_lobby                 -> DELETE /lobbies/{l}
    discord.add_lobby_member             -> PUT /lobbies/{l}/members/{u}
    discord.remove_lobby_member          -> DELETE /lobbies/{l}/members/{u}
    discord.bulk_update_lobby_members    -> POST /lobbies/{l}/members/bulk
    discord.set_lobby_message_moderation_metadata -> PUT /lobbies/{l}/messages/{m}/moderation-metadata
    discord.create_lobby_invite          -> POST /lobbies/{l}/members/{u}/invites

Notes:
    - Auth: ``Authorization: Bot <token>`` header. ``access_token`` in
      credentials is the user's own bot token (each user creates their own
      Discord application and bot; Constellation does not share one).
    - User-token (delegated OAuth) auth uses ``Authorization: Bearer ...`` —
      pass ``token_type: "Bearer"`` in credentials to switch.
    - Discord answers "bot not in this server" and "missing permission" with
      403, which the SDK maps to INVALID_TOKEN ("reconnect"). Those are
      reported as UPSTREAM_ERROR with Discord's message instead; a 401 (bad
      token) stays INVALID_TOKEN.
    - Discord API v10 base: ``https://discord.com/api/v10``.
"""

import base64
import binascii
import json
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_BASE = "https://discord.com/api/v10"

# Discord JSON error codes for "the bot can't do this here", not a bad token:
# Missing Access, Missing Permissions.
_ACCESS_ERROR_CODES = frozenset({50001, 50013})

_NO_BODY = object()


class DiscordAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "discord.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "discord.get_me": self._get_me,
            "discord.list_guilds": self._list_guilds,
            "discord.list_channels": self._list_channels,
            "discord.get_channel": self._get_channel,
            "discord.list_messages": self._list_messages,
            "discord.send_message": self._send_message,
            "discord.edit_message": self._edit_message,
            "discord.delete_message": self._delete_message,
            "discord.bulk_delete_messages": self._bulk_delete_messages,
            "discord.create_dm": self._create_dm,
            "discord.add_reaction": self._add_reaction,
            "discord.remove_own_reaction": self._remove_own_reaction,
            "discord.list_reactions": self._list_reactions,
            "discord.list_pins": self._list_pins,
            "discord.pin_message": self._pin_message,
            "discord.unpin_message": self._unpin_message,
            "discord.trigger_typing": self._trigger_typing,
            "discord.create_thread_from_message": self._create_thread_from_message,
            "discord.create_thread": self._create_thread,
            "discord.join_thread": self._join_thread,
            "discord.leave_thread": self._leave_thread,
            "discord.list_thread_members": self._list_thread_members,
            "discord.list_active_threads": self._list_active_threads,
            "discord.list_archived_threads": self._list_archived_threads,
            "discord.list_members": self._list_members,
            "discord.get_member": self._get_member,
            "discord.list_roles": self._list_roles,
            "discord.add_role": self._add_role,
            "discord.remove_role": self._remove_role,
            "discord.modify_self_member": self._modify_self_member,
            "discord.list_emojis": self._list_emojis,
            "discord.list_scheduled_events": self._list_scheduled_events,
            "discord.get_scheduled_event": self._get_scheduled_event,
            "discord.create_scheduled_event": self._create_scheduled_event,
            "discord.modify_scheduled_event": self._modify_scheduled_event,
            "discord.delete_scheduled_event": self._delete_scheduled_event,
            "discord.list_channel_webhooks": self._list_channel_webhooks,
            "discord.create_webhook": self._create_webhook,
            "discord.delete_webhook": self._delete_webhook,
            "discord.execute_webhook": self._execute_webhook,
            "discord.get_message": self._get_message,
            "discord.search_guild_messages": self._search_guild_messages,
            "discord.crosspost_message": self._crosspost_message,
            "discord.remove_user_reaction": self._remove_user_reaction,
            "discord.remove_all_reactions": self._remove_all_reactions,
            "discord.list_poll_answer_voters": self._list_poll_answer_voters,
            "discord.end_poll": self._end_poll,
            "discord.create_channel": self._create_channel,
            "discord.modify_channel": self._modify_channel,
            "discord.delete_channel": self._delete_channel,
            "discord.modify_channel_positions": self._modify_channel_positions,
            "discord.edit_channel_permissions": self._edit_channel_permissions,
            "discord.delete_channel_permission": self._delete_channel_permission,
            "discord.list_channel_invites": self._list_channel_invites,
            "discord.create_channel_invite": self._create_channel_invite,
            "discord.follow_announcement_channel": self._follow_announcement_channel,
            "discord.set_voice_channel_status": self._set_voice_channel_status,
            "discord.get_thread_member": self._get_thread_member,
            "discord.add_thread_member": self._add_thread_member,
            "discord.remove_thread_member": self._remove_thread_member,
            "discord.list_joined_private_archived_threads": self._list_joined_private_archived_threads,
            "discord.get_guild": self._get_guild,
            "discord.get_guild_preview": self._get_guild_preview,
            "discord.modify_guild": self._modify_guild,
            "discord.leave_guild": self._leave_guild,
            "discord.get_audit_log": self._get_audit_log,
            "discord.list_guild_voice_regions": self._list_guild_voice_regions,
            "discord.list_voice_regions": self._list_voice_regions,
            "discord.get_prune_count": self._get_prune_count,
            "discord.begin_prune": self._begin_prune,
            "discord.list_guild_invites": self._list_guild_invites,
            "discord.list_integrations": self._list_integrations,
            "discord.delete_integration": self._delete_integration,
            "discord.get_widget_settings": self._get_widget_settings,
            "discord.modify_widget": self._modify_widget,
            "discord.get_widget": self._get_widget,
            "discord.get_vanity_url": self._get_vanity_url,
            "discord.get_welcome_screen": self._get_welcome_screen,
            "discord.modify_welcome_screen": self._modify_welcome_screen,
            "discord.get_onboarding": self._get_onboarding,
            "discord.modify_onboarding": self._modify_onboarding,
            "discord.modify_incident_actions": self._modify_incident_actions,
            "discord.get_voice_state": self._get_voice_state,
            "discord.modify_voice_state": self._modify_voice_state,
            "discord.get_guild_template": self._get_guild_template,
            "discord.list_guild_templates": self._list_guild_templates,
            "discord.create_guild_template": self._create_guild_template,
            "discord.sync_guild_template": self._sync_guild_template,
            "discord.modify_guild_template": self._modify_guild_template,
            "discord.delete_guild_template": self._delete_guild_template,
            "discord.search_members": self._search_members,
            "discord.modify_member": self._modify_member,
            "discord.kick_member": self._kick_member,
            "discord.list_bans": self._list_bans,
            "discord.get_ban": self._get_ban,
            "discord.ban_member": self._ban_member,
            "discord.unban_member": self._unban_member,
            "discord.bulk_ban": self._bulk_ban,
            "discord.get_role": self._get_role,
            "discord.create_role": self._create_role,
            "discord.modify_role": self._modify_role,
            "discord.delete_role": self._delete_role,
            "discord.modify_role_positions": self._modify_role_positions,
            "discord.get_role_member_counts": self._get_role_member_counts,
            "discord.get_emoji": self._get_emoji,
            "discord.create_emoji": self._create_emoji,
            "discord.modify_emoji": self._modify_emoji,
            "discord.delete_emoji": self._delete_emoji,
            "discord.list_guild_stickers": self._list_guild_stickers,
            "discord.get_guild_sticker": self._get_guild_sticker,
            "discord.create_guild_sticker": self._create_guild_sticker,
            "discord.modify_guild_sticker": self._modify_guild_sticker,
            "discord.delete_guild_sticker": self._delete_guild_sticker,
            "discord.get_sticker": self._get_sticker,
            "discord.list_sticker_packs": self._list_sticker_packs,
            "discord.get_sticker_pack": self._get_sticker_pack,
            "discord.list_default_soundboard_sounds": self._list_default_soundboard_sounds,
            "discord.list_guild_soundboard_sounds": self._list_guild_soundboard_sounds,
            "discord.get_guild_soundboard_sound": self._get_guild_soundboard_sound,
            "discord.create_guild_soundboard_sound": self._create_guild_soundboard_sound,
            "discord.modify_guild_soundboard_sound": self._modify_guild_soundboard_sound,
            "discord.delete_guild_soundboard_sound": self._delete_guild_soundboard_sound,
            "discord.send_soundboard_sound": self._send_soundboard_sound,
            "discord.list_scheduled_event_users": self._list_scheduled_event_users,
            "discord.create_stage_instance": self._create_stage_instance,
            "discord.get_stage_instance": self._get_stage_instance,
            "discord.modify_stage_instance": self._modify_stage_instance,
            "discord.delete_stage_instance": self._delete_stage_instance,
            "discord.list_auto_moderation_rules": self._list_auto_moderation_rules,
            "discord.get_auto_moderation_rule": self._get_auto_moderation_rule,
            "discord.create_auto_moderation_rule": self._create_auto_moderation_rule,
            "discord.modify_auto_moderation_rule": self._modify_auto_moderation_rule,
            "discord.delete_auto_moderation_rule": self._delete_auto_moderation_rule,
            "discord.get_invite": self._get_invite,
            "discord.delete_invite": self._delete_invite,
            "discord.list_invite_target_users": self._list_invite_target_users,
            "discord.add_invite_target_user": self._add_invite_target_user,
            "discord.remove_invite_target_user": self._remove_invite_target_user,
            "discord.bulk_add_invite_target_users": self._bulk_add_invite_target_users,
            "discord.bulk_remove_invite_target_users": self._bulk_remove_invite_target_users,
            "discord.get_invite_target_users_job_status": self._get_invite_target_users_job_status,
            "discord.list_guild_webhooks": self._list_guild_webhooks,
            "discord.get_webhook": self._get_webhook,
            "discord.modify_webhook": self._modify_webhook,
            "discord.get_webhook_message": self._get_webhook_message,
            "discord.edit_webhook_message": self._edit_webhook_message,
            "discord.delete_webhook_message": self._delete_webhook_message,
            "discord.get_user": self._get_user,
            "discord.modify_current_user": self._modify_current_user,
            "discord.get_application": self._get_application,
            "discord.modify_application": self._modify_application,
            "discord.list_application_commands": self._list_application_commands,
            "discord.get_application_command": self._get_application_command,
            "discord.create_application_command": self._create_application_command,
            "discord.modify_application_command": self._modify_application_command,
            "discord.delete_application_command": self._delete_application_command,
            "discord.bulk_overwrite_application_commands": self._bulk_overwrite_application_commands,
            "discord.list_command_permissions": self._list_command_permissions,
            "discord.list_application_emojis": self._list_application_emojis,
            "discord.get_application_emoji": self._get_application_emoji,
            "discord.create_application_emoji": self._create_application_emoji,
            "discord.modify_application_emoji": self._modify_application_emoji,
            "discord.delete_application_emoji": self._delete_application_emoji,
            "discord.list_entitlements": self._list_entitlements,
            "discord.get_entitlement": self._get_entitlement,
            "discord.consume_entitlement": self._consume_entitlement,
            "discord.create_test_entitlement": self._create_test_entitlement,
            "discord.delete_test_entitlement": self._delete_test_entitlement,
            "discord.list_skus": self._list_skus,
            "discord.list_sku_subscriptions": self._list_sku_subscriptions,
            "discord.get_sku_subscription": self._get_sku_subscription,
            "discord.get_role_connection_metadata": self._get_role_connection_metadata,
            "discord.update_role_connection_metadata": self._update_role_connection_metadata,
            "discord.get_activity_instance": self._get_activity_instance,
            "discord.create_lobby": self._create_lobby,
            "discord.get_lobby": self._get_lobby,
            "discord.modify_lobby": self._modify_lobby,
            "discord.delete_lobby": self._delete_lobby,
            "discord.add_lobby_member": self._add_lobby_member,
            "discord.remove_lobby_member": self._remove_lobby_member,
            "discord.bulk_update_lobby_members": self._bulk_update_lobby_members,
            "discord.set_lobby_message_moderation_metadata": self._set_lobby_message_moderation_metadata,
            "discord.create_lobby_invite": self._create_lobby_invite,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        try:
            return handler(params, credentials)
        except ExecutionError as e:
            if e.code == INVALID_TOKEN and _discord_error_code(e.message) in (
                _ACCESS_ERROR_CODES
            ):
                raise ExecutionError(
                    UPSTREAM_ERROR,
                    f"Discord refused your bot: {e.message}. Check that the bot "
                    "is in this server and has permission for this action.",
                ) from e
            raise

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(
                BAD_REQUEST, "missing access_token (bot token) in credentials"
            )
        # Discord uses "Bot <token>" by default; OAuth user tokens use "Bearer".
        token_type = credentials.get("token_type") or "Bot"
        prefix = "Bearer" if token_type.lower() == "bearer" else "Bot"
        http = self._http_factory()
        return http, {"Authorization": f"{prefix} {token}"}

    def _send(
        self,
        credentials: dict,
        method: str,
        path: str,
        params: dict,
        *,
        query: dict | None = None,
        body: Any = _NO_BODY,
    ) -> Any:
        http, h = self._http(credentials)
        kwargs: dict = {"headers": _with_reason(h, params)}
        if query:
            kwargs["params"] = query
        if body is not _NO_BODY:
            kwargs["json"] = body
            kwargs["headers"] = _json_headers(kwargs["headers"])
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else None

    # -- Identity -------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        u = http.get_json("/users/@me", headers=h)
        return {"user": _strip_user(u)}

    # -- Guilds / channels ----------------------------------------------------

    def _list_guilds(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        guilds = http.get_json("/users/@me/guilds", headers=h)
        return {
            "guilds": [
                {
                    "id": g.get("id"),
                    "name": g.get("name"),
                    "icon": g.get("icon"),
                    "owner": g.get("owner"),
                    "permissions": g.get("permissions"),
                }
                for g in guilds
            ]
        }

    def _list_channels(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        http, h = self._http(credentials)
        channels = http.get_json(f"/guilds/{guild_id}/channels", headers=h)
        return {"channels": [_strip_channel(c) for c in channels]}

    def _get_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        c = http.get_json(f"/channels/{channel_id}", headers=h)
        return {"channel": _strip_channel(c)}

    # -- Messages -------------------------------------------------------------

    def _list_messages(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        for src, dst in (
            ("before", "before"),
            ("after", "after"),
            ("around", "around"),
        ):
            if params.get(src):
                query[dst] = params[src]
        messages = http.get_json(
            f"/channels/{channel_id}/messages", params=query, headers=h
        )
        return {"messages": [_strip_message(m) for m in messages]}

    def _send_message(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        body: dict = {}
        if params.get("content"):
            body["content"] = params["content"]
        if params.get("embeds"):
            body["embeds"] = params["embeds"]
        if params.get("tts"):
            body["tts"] = bool(params["tts"])
        if params.get("allowed_mentions"):
            body["allowed_mentions"] = params["allowed_mentions"]
        if params.get("message_reference"):
            body["message_reference"] = params["message_reference"]
        body.update(_pick(params, ("poll", "sticker_ids", "components", "flags")))
        reference = body.get("message_reference")
        # A forward (message_reference type 1) needs no other content.
        is_forward = isinstance(reference, dict) and reference.get("type") == 1
        if not is_forward and not (
            body.keys() & {"content", "embeds", "poll", "sticker_ids", "components"}
        ):
            raise ExecutionError(
                BAD_REQUEST,
                "send_message requires content, embeds, poll, sticker_ids, "
                "components or a forward message_reference",
            )

        resp = http.post(
            f"/channels/{channel_id}/messages",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"message": _strip_message(resp)}

    def _edit_message(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        http, h = self._http(credentials)
        body: dict = {}
        if "content" in params:
            body["content"] = params["content"]
        if "embeds" in params:
            body["embeds"] = params["embeds"]
        body.update(_pick(params, ("allowed_mentions", "components", "flags")))
        if not body:
            raise ExecutionError(BAD_REQUEST, "edit_message requires content or embeds")
        resp = http.patch(
            f"/channels/{channel_id}/messages/{message_id}",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"message": _strip_message(resp)}

    def _delete_message(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        http, h = self._http(credentials)
        http.delete(f"/channels/{channel_id}/messages/{message_id}", headers=h)
        return {"deleted": True, "message_id": message_id}

    def _bulk_delete_messages(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_ids = _required(params, "message_ids")
        if not isinstance(message_ids, list) or not (2 <= len(message_ids) <= 100):
            raise ExecutionError(
                BAD_REQUEST,
                "bulk_delete_messages requires 2-100 message_ids",
            )
        http, h = self._http(credentials)
        http.post(
            f"/channels/{channel_id}/messages/bulk-delete",
            json={"messages": message_ids},
            headers={**h, "Content-Type": "application/json"},
        )
        return {"deleted": True, "count": len(message_ids)}

    # -- DM channels ----------------------------------------------------------

    def _create_dm(self, params: dict, credentials: dict) -> dict:
        recipient_id = _required(params, "recipient_id")
        http, h = self._http(credentials)
        c = http.post(
            "/users/@me/channels",
            json={"recipient_id": recipient_id},
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"channel": _strip_channel(c)}

    # -- Reactions ------------------------------------------------------------

    def _add_reaction(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        emoji = _required(params, "emoji")
        http, h = self._http(credentials)
        http.put(
            f"/channels/{channel_id}/messages/{message_id}/reactions/"
            f"{_emoji(emoji)}/@me",
            headers=h,
        )
        return {"added": True, "emoji": emoji}

    def _remove_own_reaction(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        emoji = _required(params, "emoji")
        http, h = self._http(credentials)
        http.delete(
            f"/channels/{channel_id}/messages/{message_id}/reactions/"
            f"{_emoji(emoji)}/@me",
            headers=h,
        )
        return {"removed": True, "emoji": emoji}

    def _list_reactions(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        emoji = _required(params, "emoji")
        http, h = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 25), 1, 100)),
        }
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("type") is not None:
            query["type"] = str(int(params["type"]))
        users = http.get_json(
            f"/channels/{channel_id}/messages/{message_id}/reactions/{_emoji(emoji)}",
            params=query,
            headers=h,
        )
        return {"users": [_strip_user(u) for u in users]}

    # -- Pins -----------------------------------------------------------------

    def _list_pins(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 50)),
        }
        if params.get("before"):
            query["before"] = params["before"]
        resp = http.get_json(
            f"/channels/{channel_id}/messages/pins", params=query, headers=h
        )
        return {
            "messages": [
                {
                    **_strip_message(p.get("message") or {}),
                    "pinned_at": p.get("pinned_at"),
                }
                for p in resp.get("items") or []
            ],
            "has_more": resp.get("has_more"),
        }

    def _pin_message(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        http, h = self._http(credentials)
        http.put(
            f"/channels/{channel_id}/messages/pins/{message_id}",
            headers=_with_reason(h, params),
        )
        return {"pinned": True, "message_id": message_id}

    def _unpin_message(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        http, h = self._http(credentials)
        http.delete(
            f"/channels/{channel_id}/messages/pins/{message_id}",
            headers=_with_reason(h, params),
        )
        return {"unpinned": True, "message_id": message_id}

    def _get_message(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        m = self._send(
            credentials, "GET", f"/channels/{channel_id}/messages/{message_id}", {}
        )
        return {"message": _strip_message(m)}

    def _search_guild_messages(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        query: dict = {"limit": str(_clamp(params.get("limit", 25), 1, 25))}
        for key in ("content", "max_id", "min_id", "sort_by", "sort_order"):
            if params.get(key):
                query[key] = params[key]
        if params.get("offset") is not None:
            query["offset"] = str(_clamp(params["offset"], 0, 9975))
        if params.get("slop") is not None:
            query["slop"] = str(_clamp(params["slop"], 0, 100))
        for key in ("pinned", "include_nsfw", "mention_everyone"):
            if params.get(key) is not None:
                query[key] = _bool_param(params[key])
        for key in (
            "author_id",
            "author_type",
            "channel_id",
            "mentions",
            "has",
            "embed_type",
            "link_hostname",
            "attachment_extension",
            "attachment_filename",
            "embed_provider",
            "mentions_role_id",
            "replied_to_user_id",
            "replied_to_message_id",
        ):
            if params.get(key):
                query[key] = list(params[key])
        resp = self._send(
            credentials, "GET", f"/guilds/{guild_id}/messages/search", {}, query=query
        )
        # Discord answers 202 with code 110000 while the guild is still indexing.
        if resp.get("code") == 110000:
            return {
                "indexing": True,
                "retry_after": resp.get("retry_after"),
                "total_results": 0,
                "messages": [],
            }
        return {
            "indexing": False,
            "total_results": resp.get("total_results"),
            "messages": [
                _strip_message(m)
                for group in resp.get("messages") or []
                for m in (group if isinstance(group, list) else [group])
            ],
            "threads": [_strip_channel(t) for t in resp.get("threads") or []],
        }

    def _crosspost_message(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        resp = self._send(
            credentials,
            "POST",
            f"/channels/{channel_id}/messages/{message_id}/crosspost",
            {},
        )
        return {"message": _strip_message(resp)}

    def _remove_user_reaction(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        emoji = _required(params, "emoji")
        user_id = _id(params, "user_id")
        self._send(
            credentials,
            "DELETE",
            f"/channels/{channel_id}/messages/{message_id}/reactions/"
            f"{_emoji(emoji)}/{user_id}",
            {},
        )
        return {"removed": True, "emoji": emoji, "user_id": user_id}

    def _remove_all_reactions(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        path = f"/channels/{channel_id}/messages/{message_id}/reactions"
        if params.get("emoji"):
            path += f"/{_emoji(params['emoji'])}"
        self._send(credentials, "DELETE", path, {})
        return {"removed": True, "message_id": message_id, "emoji": params.get("emoji")}

    def _list_poll_answer_voters(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        answer_id = _id(params, "answer_id")
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 25), 1, 100)),
        }
        if params.get("after"):
            query["after"] = params["after"]
        resp = self._send(
            credentials,
            "GET",
            f"/channels/{channel_id}/polls/{message_id}/answers/{answer_id}",
            {},
            query=query,
        )
        return {"users": [_strip_user(u) for u in resp.get("users") or []]}

    def _end_poll(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        resp = self._send(
            credentials, "POST", f"/channels/{channel_id}/polls/{message_id}/expire", {}
        )
        return {"message": _strip_message(resp)}

    # -- Typing ---------------------------------------------------------------

    def _trigger_typing(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        http.post(f"/channels/{channel_id}/typing", headers=h)
        return {"typing": True, "channel_id": channel_id}

    # -- Threads --------------------------------------------------------------

    def _create_thread_from_message(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        message_id = _id(params, "message_id")
        name = _required(params, "name")
        http, h = self._http(credentials)
        body: dict = {"name": name}
        if params.get("auto_archive_duration"):
            body["auto_archive_duration"] = int(params["auto_archive_duration"])
        resp = http.post(
            f"/channels/{channel_id}/messages/{message_id}/threads",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"thread": _strip_channel(resp)}

    def _create_thread(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        name = _required(params, "name")
        http, h = self._http(credentials)
        body: dict = {"name": name}
        if params.get("type") is not None:
            body["type"] = int(params["type"])
        if params.get("auto_archive_duration"):
            body["auto_archive_duration"] = int(params["auto_archive_duration"])
        if params.get("message"):
            body["message"] = params["message"]
        resp = http.post(
            f"/channels/{channel_id}/threads",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"thread": _strip_channel(resp)}

    def _join_thread(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        http.put(f"/channels/{channel_id}/thread-members/@me", headers=h)
        return {"joined": True, "channel_id": channel_id}

    def _leave_thread(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        http.delete(f"/channels/{channel_id}/thread-members/@me", headers=h)
        return {"left": True, "channel_id": channel_id}

    def _list_thread_members(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        members = http.get_json(f"/channels/{channel_id}/thread-members", headers=h)
        return {
            "members": [
                {
                    "id": m.get("id"),
                    "user_id": m.get("user_id"),
                    "join_timestamp": m.get("join_timestamp"),
                    "flags": m.get("flags"),
                }
                for m in members
            ]
        }

    def _list_active_threads(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        http, h = self._http(credentials)
        resp = http.get_json(f"/guilds/{guild_id}/threads/active", headers=h)
        return {
            "threads": [_strip_channel(t) for t in resp.get("threads") or []],
            "members": resp.get("members") or [],
        }

    def _list_archived_threads(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        visibility = params.get("visibility", "public")
        if visibility not in ("public", "private"):
            raise ExecutionError(
                BAD_REQUEST, "visibility must be 'public' or 'private'"
            )
        http, h = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("before"):
            query["before"] = params["before"]
        if params.get("limit"):
            query["limit"] = str(_clamp(params["limit"], 1, 100))
        resp = http.get_json(
            f"/channels/{channel_id}/threads/archived/{visibility}",
            params=query,
            headers=h,
        )
        return {
            "threads": [_strip_channel(t) for t in resp.get("threads") or []],
            "members": resp.get("members") or [],
            "has_more": resp.get("has_more"),
        }

    # -- Members / roles ------------------------------------------------------

    def _list_members(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        http, h = self._http(credentials)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 100), 1, 1000)),
        }
        if params.get("after"):
            query["after"] = params["after"]
        members = http.get_json(f"/guilds/{guild_id}/members", params=query, headers=h)
        return {"members": [_strip_member(m) for m in members]}

    def _get_member(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        user_id = _id(params, "user_id")
        http, h = self._http(credentials)
        m = http.get_json(f"/guilds/{guild_id}/members/{user_id}", headers=h)
        return {"member": _strip_member(m)}

    def _list_roles(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        http, h = self._http(credentials)
        roles = http.get_json(f"/guilds/{guild_id}/roles", headers=h)
        return {
            "roles": [
                {
                    "id": r.get("id"),
                    "name": r.get("name"),
                    "color": r.get("color"),
                    "position": r.get("position"),
                    "permissions": r.get("permissions"),
                    "managed": r.get("managed"),
                    "mentionable": r.get("mentionable"),
                }
                for r in roles
            ]
        }

    def _add_role(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        user_id = _id(params, "user_id")
        role_id = _id(params, "role_id")
        http, h = self._http(credentials)
        http.put(
            f"/guilds/{guild_id}/members/{user_id}/roles/{role_id}",
            headers=h,
        )
        return {"added": True, "user_id": user_id, "role_id": role_id}

    def _remove_role(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        user_id = _id(params, "user_id")
        role_id = _id(params, "role_id")
        http, h = self._http(credentials)
        http.delete(
            f"/guilds/{guild_id}/members/{user_id}/roles/{role_id}",
            headers=h,
        )
        return {"removed": True, "user_id": user_id, "role_id": role_id}

    def _modify_self_member(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        http, h = self._http(credentials)
        body: dict = {}
        if "nick" in params:
            body["nick"] = params["nick"]
        if "avatar" in params:
            body["avatar"] = params["avatar"]
        body.update(_nullable(params, ("banner", "bio")))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_self_member requires nick, avatar, banner or bio"
            )
        resp = http.patch(
            f"/guilds/{guild_id}/members/@me",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"member": _strip_member(resp)}

    # -- Emojis ---------------------------------------------------------------

    def _list_emojis(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        http, h = self._http(credentials)
        emojis = http.get_json(f"/guilds/{guild_id}/emojis", headers=h)
        return {
            "emojis": [
                {
                    "id": e.get("id"),
                    "name": e.get("name"),
                    "animated": e.get("animated"),
                    "available": e.get("available"),
                    "managed": e.get("managed"),
                    "require_colons": e.get("require_colons"),
                }
                for e in emojis
            ]
        }

    # -- Scheduled events -----------------------------------------------------

    def _list_scheduled_events(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        http, h = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("with_user_count") is not None:
            query["with_user_count"] = "true" if params["with_user_count"] else "false"
        events = http.get_json(
            f"/guilds/{guild_id}/scheduled-events", params=query, headers=h
        )
        return {"events": [_strip_event(e) for e in events]}

    def _get_scheduled_event(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        event_id = _id(params, "event_id")
        http, h = self._http(credentials)
        e = http.get_json(f"/guilds/{guild_id}/scheduled-events/{event_id}", headers=h)
        return {"event": _strip_event(e)}

    def _create_scheduled_event(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        name = _required(params, "name")
        scheduled_start_time = _required(params, "scheduled_start_time")
        entity_type = _required(params, "entity_type")
        http, h = self._http(credentials)
        body: dict = {
            "name": name,
            "scheduled_start_time": scheduled_start_time,
            "entity_type": int(entity_type),
            "privacy_level": int(params.get("privacy_level", 2)),
        }
        if params.get("channel_id"):
            body["channel_id"] = params["channel_id"]
        if params.get("scheduled_end_time"):
            body["scheduled_end_time"] = params["scheduled_end_time"]
        if params.get("description"):
            body["description"] = params["description"]
        if params.get("entity_metadata"):
            body["entity_metadata"] = params["entity_metadata"]
        body.update(_pick(params, ("image", "recurrence_rule")))
        resp = http.post(
            f"/guilds/{guild_id}/scheduled-events",
            json=body,
            headers=_json_headers(_with_reason(h, params)),
        ).json()
        return {"event": _strip_event(resp)}

    def _modify_scheduled_event(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        event_id = _id(params, "event_id")
        http, h = self._http(credentials)
        body: dict = {}
        for key in ("name", "scheduled_start_time", "description"):
            if params.get(key):
                body[key] = params[key]
        if params.get("status") is not None:
            body["status"] = int(params["status"])
        body.update(
            _pick(params, ("entity_type", "privacy_level", "entity_metadata", "image"))
        )
        body.update(
            _nullable(params, ("channel_id", "scheduled_end_time", "recurrence_rule"))
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_scheduled_event requires at least one field"
            )
        resp = http.patch(
            f"/guilds/{guild_id}/scheduled-events/{event_id}",
            json=body,
            headers=_json_headers(_with_reason(h, params)),
        ).json()
        return {"event": _strip_event(resp)}

    def _delete_scheduled_event(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        event_id = _id(params, "event_id")
        http, h = self._http(credentials)
        http.delete(
            f"/guilds/{guild_id}/scheduled-events/{event_id}",
            headers=_with_reason(h, params),
        )
        return {"deleted": True, "event_id": event_id}

    # -- Webhooks -------------------------------------------------------------

    def _list_channel_webhooks(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        http, h = self._http(credentials)
        webhooks = http.get_json(f"/channels/{channel_id}/webhooks", headers=h)
        return {"webhooks": [_strip_webhook(w) for w in webhooks]}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        name = _required(params, "name")
        http, h = self._http(credentials)
        body: dict = {"name": name}
        if params.get("avatar"):
            body["avatar"] = params["avatar"]
        resp = http.post(
            f"/channels/{channel_id}/webhooks",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"webhook": _strip_webhook(resp)}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _id(params, "webhook_id")
        http, h = self._http(credentials)
        http.delete(f"/webhooks/{webhook_id}", headers=_with_reason(h, params))
        return {"deleted": True, "webhook_id": webhook_id}

    def _execute_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _id(params, "webhook_id")
        webhook_token = _id(params, "webhook_token")
        body: dict = {}
        if params.get("content"):
            body["content"] = params["content"]
        if params.get("embeds"):
            body["embeds"] = params["embeds"]
        if params.get("username"):
            body["username"] = params["username"]
        if params.get("avatar_url"):
            body["avatar_url"] = params["avatar_url"]
        if params.get("tts"):
            body["tts"] = bool(params["tts"])
        if params.get("allowed_mentions"):
            body["allowed_mentions"] = params["allowed_mentions"]
        body.update(_pick(params, ("components", "poll", "flags")))
        if not (body.keys() & {"content", "embeds", "components", "poll"}):
            raise ExecutionError(
                BAD_REQUEST,
                "execute_webhook requires content, embeds, components or poll",
            )
        body.update(_pick(params, ("thread_name", "applied_tags")))
        query = {"wait": "true"}
        if params.get("thread_id"):
            query["thread_id"] = str(params["thread_id"])
        # Non-application-owned webhooks ignore components without this flag.
        if "components" in body:
            query["with_components"] = "true"
        # Webhook execution is unauthenticated (uses token in URL); however
        # passing the bot Authorization header is harmless.
        http, h = self._http(credentials)
        resp = http.post(
            f"/webhooks/{webhook_id}/{webhook_token}",
            params=query,
            json=body,
            headers={**h, "Content-Type": "application/json"},
        )
        # Discord may return 204 (no body) without ``wait=true`` — keep it safe.
        try:
            data = resp.json()
        except Exception:
            data = {}
        return {"message": _strip_message(data) if data else None}

    # -- Channel management ---------------------------------------------------

    def _create_channel(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        name = _required(params, "name")
        body = {"name": name, **_pick(params, _CHANNEL_FIELDS)}
        resp = self._send(
            credentials, "POST", f"/guilds/{guild_id}/channels", params, body=body
        )
        return {"channel": _strip_channel(resp)}

    def _modify_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        body = _pick(params, ("name",) + _CHANNEL_FIELDS + _THREAD_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_channel requires at least one field"
            )
        resp = self._send(
            credentials, "PATCH", f"/channels/{channel_id}", params, body=body
        )
        return {"channel": _strip_channel(resp)}

    def _delete_channel(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "delete this channel")
        channel_id = _id(params, "channel_id")
        resp = self._send(credentials, "DELETE", f"/channels/{channel_id}", params)
        return {"deleted": True, "channel": _strip_channel(resp)}

    def _modify_channel_positions(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        positions = _required(params, "positions")
        if not isinstance(positions, list):
            raise ExecutionError(BAD_REQUEST, "positions must be a list")
        self._send(
            credentials, "PATCH", f"/guilds/{guild_id}/channels", params, body=positions
        )
        return {"updated": True, "count": len(positions)}

    def _edit_channel_permissions(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        overwrite_id = _id(params, "overwrite_id")
        overwrite_type = _required(params, "type")
        body = {"type": int(overwrite_type), **_pick(params, ("allow", "deny"))}
        self._send(
            credentials,
            "PUT",
            f"/channels/{channel_id}/permissions/{overwrite_id}",
            params,
            body=body,
        )
        return {"updated": True, "overwrite_id": overwrite_id}

    def _delete_channel_permission(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        overwrite_id = _id(params, "overwrite_id")
        self._send(
            credentials,
            "DELETE",
            f"/channels/{channel_id}/permissions/{overwrite_id}",
            params,
        )
        return {"deleted": True, "overwrite_id": overwrite_id}

    def _list_channel_invites(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        invites = self._send(credentials, "GET", f"/channels/{channel_id}/invites", {})
        return {"invites": [_strip_invite(i) for i in invites]}

    def _create_channel_invite(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        body = _pick(
            params,
            (
                "max_age",
                "max_uses",
                "temporary",
                "unique",
                "target_type",
                "target_user_id",
                "target_application_id",
                "role_ids",
                "target_user_ids",
            ),
        )
        resp = self._send(
            credentials, "POST", f"/channels/{channel_id}/invites", params, body=body
        )
        return {"invite": _strip_invite(resp)}

    def _follow_announcement_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        target = _required(params, "webhook_channel_id")
        resp = self._send(
            credentials,
            "POST",
            f"/channels/{channel_id}/followers",
            params,
            body={"webhook_channel_id": target},
        )
        return {
            "followed": True,
            "channel_id": resp.get("channel_id"),
            "webhook_id": resp.get("webhook_id"),
        }

    def _set_voice_channel_status(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        status = params.get("status") or ""
        self._send(
            credentials,
            "PUT",
            f"/channels/{channel_id}/voice-status",
            params,
            body={"status": status},
        )
        return {"updated": True, "channel_id": channel_id, "status": status}

    # -- Thread members -------------------------------------------------------

    def _get_thread_member(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        user_id = _id(params, "user_id")
        query: dict[str, str] = {}
        if params.get("with_member") is not None:
            query["with_member"] = _bool_param(params["with_member"])
        m = self._send(
            credentials,
            "GET",
            f"/channels/{channel_id}/thread-members/{user_id}",
            {},
            query=query,
        )
        return {"member": _strip_thread_member(m)}

    def _add_thread_member(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        user_id = _id(params, "user_id")
        self._send(
            credentials, "PUT", f"/channels/{channel_id}/thread-members/{user_id}", {}
        )
        return {"added": True, "channel_id": channel_id, "user_id": user_id}

    def _remove_thread_member(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        user_id = _id(params, "user_id")
        self._send(
            credentials,
            "DELETE",
            f"/channels/{channel_id}/thread-members/{user_id}",
            {},
        )
        return {"removed": True, "channel_id": channel_id, "user_id": user_id}

    def _list_joined_private_archived_threads(
        self, params: dict, credentials: dict
    ) -> dict:
        channel_id = _id(params, "channel_id")
        query: dict[str, str] = {}
        if params.get("before"):
            query["before"] = params["before"]
        if params.get("limit"):
            query["limit"] = str(_clamp(params["limit"], 1, 100))
        resp = self._send(
            credentials,
            "GET",
            f"/channels/{channel_id}/users/@me/threads/archived/private",
            {},
            query=query,
        )
        return {
            "threads": [_strip_channel(t) for t in resp.get("threads") or []],
            "members": resp.get("members") or [],
            "has_more": resp.get("has_more"),
        }

    # -- Guild ----------------------------------------------------------------

    def _get_guild(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        query = {"with_counts": _bool_param(params.get("with_counts", True))}
        g = self._send(credentials, "GET", f"/guilds/{guild_id}", {}, query=query)
        return {"guild": _strip_guild(g)}

    def _get_guild_preview(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        g = self._send(credentials, "GET", f"/guilds/{guild_id}/preview", {})
        return {
            "preview": {
                "id": g.get("id"),
                "name": g.get("name"),
                "icon": g.get("icon"),
                "description": g.get("description"),
                "features": g.get("features") or [],
                "approximate_member_count": g.get("approximate_member_count"),
                "approximate_presence_count": g.get("approximate_presence_count"),
                "emojis": [_strip_emoji(e) for e in g.get("emojis") or []],
                "stickers": [_strip_sticker(s) for s in g.get("stickers") or []],
            }
        }

    def _modify_guild(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = _pick(params, _GUILD_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_guild requires at least one field"
            )
        g = self._send(credentials, "PATCH", f"/guilds/{guild_id}", params, body=body)
        return {"guild": _strip_guild(g)}

    def _leave_guild(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "leave this server")
        guild_id = _id(params, "guild_id")
        self._send(credentials, "DELETE", f"/users/@me/guilds/{guild_id}", {})
        return {"left": True, "guild_id": guild_id}

    def _get_audit_log(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        for key in ("user_id", "before", "after"):
            if params.get(key):
                query[key] = str(params[key])
        if params.get("action_type") is not None:
            query["action_type"] = str(int(params["action_type"]))
        log = self._send(
            credentials, "GET", f"/guilds/{guild_id}/audit-logs", {}, query=query
        )
        return {
            "entries": log.get("audit_log_entries") or [],
            "users": [_strip_user(u) for u in log.get("users") or []],
            "webhooks": [_strip_webhook(w) for w in log.get("webhooks") or []],
            "threads": [_strip_channel(t) for t in log.get("threads") or []],
            "integrations": log.get("integrations") or [],
            "auto_moderation_rules": log.get("auto_moderation_rules") or [],
            "application_commands": log.get("application_commands") or [],
            "guild_scheduled_events": [
                _strip_event(e) for e in log.get("guild_scheduled_events") or []
            ],
        }

    def _list_guild_voice_regions(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        regions = self._send(credentials, "GET", f"/guilds/{guild_id}/regions", {})
        return {"regions": regions or []}

    def _list_voice_regions(self, params: dict, credentials: dict) -> dict:
        regions = self._send(credentials, "GET", "/voice/regions", {})
        return {"regions": regions or []}

    def _get_prune_count(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        query = {"days": str(_clamp(params.get("days", 7), 1, 30))}
        if params.get("include_roles"):
            query["include_roles"] = ",".join(params["include_roles"])
        resp = self._send(
            credentials, "GET", f"/guilds/{guild_id}/prune", {}, query=query
        )
        return {"pruned": resp.get("pruned")}

    def _begin_prune(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "prune members")
        guild_id = _id(params, "guild_id")
        body: dict = {"days": _clamp(params.get("days", 7), 1, 30)}
        if params.get("compute_prune_count") is not None:
            body["compute_prune_count"] = bool(params["compute_prune_count"])
        if params.get("include_roles"):
            body["include_roles"] = list(params["include_roles"])
        resp = self._send(
            credentials, "POST", f"/guilds/{guild_id}/prune", params, body=body
        )
        return {"pruned": resp.get("pruned")}

    def _list_guild_invites(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        invites = self._send(credentials, "GET", f"/guilds/{guild_id}/invites", {})
        return {"invites": [_strip_invite(i) for i in invites or []]}

    def _list_integrations(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        items = self._send(credentials, "GET", f"/guilds/{guild_id}/integrations", {})
        return {"integrations": [_strip_integration(i) for i in items or []]}

    def _delete_integration(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        integration_id = _id(params, "integration_id")
        self._send(
            credentials,
            "DELETE",
            f"/guilds/{guild_id}/integrations/{integration_id}",
            params,
        )
        return {"deleted": True, "integration_id": integration_id}

    def _get_widget_settings(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        w = self._send(credentials, "GET", f"/guilds/{guild_id}/widget", {})
        return {"enabled": w.get("enabled"), "channel_id": w.get("channel_id")}

    def _modify_widget(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = _nullable(params, ("enabled", "channel_id"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_widget requires enabled or channel_id"
            )
        w = self._send(
            credentials, "PATCH", f"/guilds/{guild_id}/widget", params, body=body
        )
        return {"enabled": w.get("enabled"), "channel_id": w.get("channel_id")}

    def _get_widget(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        w = self._send(credentials, "GET", f"/guilds/{guild_id}/widget.json", {})
        return {
            "widget": {
                "id": w.get("id"),
                "name": w.get("name"),
                "instant_invite": w.get("instant_invite"),
                "presence_count": w.get("presence_count"),
                "channels": w.get("channels") or [],
                "members": w.get("members") or [],
            }
        }

    def _get_vanity_url(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        v = self._send(credentials, "GET", f"/guilds/{guild_id}/vanity-url", {})
        return {"code": v.get("code"), "uses": v.get("uses")}

    def _get_welcome_screen(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        w = self._send(credentials, "GET", f"/guilds/{guild_id}/welcome-screen", {})
        return {"welcome_screen": _strip_welcome_screen(w)}

    def _modify_welcome_screen(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = _nullable(params, ("enabled", "welcome_channels", "description"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_welcome_screen requires at least one field"
            )
        w = self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/welcome-screen",
            params,
            body=body,
        )
        return {"welcome_screen": _strip_welcome_screen(w)}

    def _get_onboarding(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        o = self._send(credentials, "GET", f"/guilds/{guild_id}/onboarding", {})
        return {"onboarding": _strip_onboarding(o)}

    def _modify_onboarding(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = _pick(params, ("prompts", "default_channel_ids", "enabled", "mode"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_onboarding requires at least one field"
            )
        o = self._send(
            credentials, "PUT", f"/guilds/{guild_id}/onboarding", params, body=body
        )
        return {"onboarding": _strip_onboarding(o)}

    def _modify_incident_actions(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = _nullable(params, ("invites_disabled_until", "dms_disabled_until"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "modify_incident_actions requires invites_disabled_until "
                "or dms_disabled_until",
            )
        resp = self._send(
            credentials,
            "PUT",
            f"/guilds/{guild_id}/incident-actions",
            params,
            body=body,
        )
        return {
            "invites_disabled_until": resp.get("invites_disabled_until"),
            "dms_disabled_until": resp.get("dms_disabled_until"),
        }

    def _get_voice_state(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        user = _optional_id(params, "user_id") or "@me"
        v = self._send(
            credentials, "GET", f"/guilds/{guild_id}/voice-states/{user}", {}
        )
        return {"voice_state": _strip_voice_state(v)}

    def _modify_voice_state(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        user = _optional_id(params, "user_id") or "@me"
        body = _pick(params, ("channel_id", "suppress"))
        if user == "@me":
            body.update(_nullable(params, ("request_to_speak_timestamp",)))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_voice_state requires at least one field"
            )
        self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/voice-states/{user}",
            params,
            body=body,
        )
        return {"updated": True, "user_id": params.get("user_id") or "@me"}

    # -- Guild templates ------------------------------------------------------

    def _get_guild_template(self, params: dict, credentials: dict) -> dict:
        code = _id(params, "template_code")
        t = self._send(credentials, "GET", f"/guilds/templates/{code}", {})
        return {"template": _strip_template(t)}

    def _list_guild_templates(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        items = self._send(credentials, "GET", f"/guilds/{guild_id}/templates", {})
        return {"templates": [_strip_template(t) for t in items or []]}

    def _create_guild_template(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = {"name": _required(params, "name"), **_pick(params, ("description",))}
        t = self._send(
            credentials, "POST", f"/guilds/{guild_id}/templates", {}, body=body
        )
        return {"template": _strip_template(t)}

    def _sync_guild_template(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        code = _id(params, "template_code")
        t = self._send(credentials, "PUT", f"/guilds/{guild_id}/templates/{code}", {})
        return {"template": _strip_template(t)}

    def _modify_guild_template(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        code = _id(params, "template_code")
        body = _pick(params, ("name", "description"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_guild_template requires name or description"
            )
        t = self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/templates/{code}",
            {},
            body=body,
        )
        return {"template": _strip_template(t)}

    def _delete_guild_template(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "delete this template")
        guild_id = _id(params, "guild_id")
        code = _id(params, "template_code")
        self._send(credentials, "DELETE", f"/guilds/{guild_id}/templates/{code}", {})
        return {"deleted": True, "template_code": params["template_code"]}

    # -- Member moderation ----------------------------------------------------

    def _search_members(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        query = {
            "query": str(_required(params, "query")),
            "limit": str(_clamp(params.get("limit", 100), 1, 1000)),
        }
        members = self._send(
            credentials, "GET", f"/guilds/{guild_id}/members/search", {}, query=query
        )
        return {"members": [_strip_member(m) for m in members or []]}

    def _modify_member(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        user_id = _id(params, "user_id")
        body = {
            **_pick(params, ("nick", "roles", "mute", "deaf", "flags")),
            **_nullable(params, ("channel_id", "communication_disabled_until")),
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_member requires at least one field"
            )
        m = self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/members/{user_id}",
            params,
            body=body,
        )
        return {"member": _strip_member(m) if m else None}

    def _kick_member(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "kick this member")
        guild_id = _id(params, "guild_id")
        user_id = _id(params, "user_id")
        self._send(
            credentials, "DELETE", f"/guilds/{guild_id}/members/{user_id}", params
        )
        return {"kicked": True, "user_id": user_id}

    def _list_bans(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 1000), 1, 1000)),
        }
        for key in ("before", "after"):
            if params.get(key):
                query[key] = str(params[key])
        bans = self._send(
            credentials, "GET", f"/guilds/{guild_id}/bans", {}, query=query
        )
        return {"bans": [_strip_ban(b) for b in bans or []]}

    def _get_ban(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        user_id = _id(params, "user_id")
        b = self._send(credentials, "GET", f"/guilds/{guild_id}/bans/{user_id}", {})
        return {"ban": _strip_ban(b)}

    def _ban_member(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "ban this user")
        guild_id = _id(params, "guild_id")
        user_id = _id(params, "user_id")
        body: dict = {}
        if params.get("delete_message_seconds") is not None:
            body["delete_message_seconds"] = _clamp(
                params["delete_message_seconds"], 0, 604800
            )
        self._send(
            credentials,
            "PUT",
            f"/guilds/{guild_id}/bans/{user_id}",
            params,
            body=body,
        )
        return {"banned": True, "user_id": user_id}

    def _unban_member(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "remove this ban")
        guild_id = _id(params, "guild_id")
        user_id = _id(params, "user_id")
        self._send(credentials, "DELETE", f"/guilds/{guild_id}/bans/{user_id}", params)
        return {"unbanned": True, "user_id": user_id}

    def _bulk_ban(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "ban these users")
        guild_id = _id(params, "guild_id")
        user_ids = _required(params, "user_ids")
        if not isinstance(user_ids, list) or not (1 <= len(user_ids) <= 200):
            raise ExecutionError(BAD_REQUEST, "bulk_ban requires 1-200 user_ids")
        body: dict = {"user_ids": user_ids}
        if params.get("delete_message_seconds") is not None:
            body["delete_message_seconds"] = _clamp(
                params["delete_message_seconds"], 0, 604800
            )
        resp = self._send(
            credentials, "POST", f"/guilds/{guild_id}/bulk-ban", params, body=body
        )
        return {
            "banned_users": resp.get("banned_users") or [],
            "failed_users": resp.get("failed_users") or [],
        }

    # -- Roles ----------------------------------------------------------------

    def _get_role(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        role_id = _id(params, "role_id")
        r = self._send(credentials, "GET", f"/guilds/{guild_id}/roles/{role_id}", {})
        return {"role": _strip_role(r)}

    def _create_role(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        r = self._send(
            credentials,
            "POST",
            f"/guilds/{guild_id}/roles",
            params,
            body=_pick(params, _ROLE_FIELDS),
        )
        return {"role": _strip_role(r)}

    def _modify_role(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        role_id = _id(params, "role_id")
        body = _pick(params, _ROLE_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "modify_role requires at least one field")
        r = self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/roles/{role_id}",
            params,
            body=body,
        )
        return {"role": _strip_role(r)}

    def _delete_role(self, params: dict, credentials: dict) -> dict:
        _require_confirm(params, "delete this role")
        guild_id = _id(params, "guild_id")
        role_id = _id(params, "role_id")
        self._send(credentials, "DELETE", f"/guilds/{guild_id}/roles/{role_id}", params)
        return {"deleted": True, "role_id": role_id}

    def _modify_role_positions(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        positions = _required(params, "positions")
        if not isinstance(positions, list):
            raise ExecutionError(BAD_REQUEST, "positions must be a list")
        roles = self._send(
            credentials, "PATCH", f"/guilds/{guild_id}/roles", params, body=positions
        )
        return {"roles": [_strip_role(r) for r in roles or []]}

    def _get_role_member_counts(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        counts = self._send(
            credentials, "GET", f"/guilds/{guild_id}/roles/member-counts", {}
        )
        return {"counts": counts or {}}

    # -- Emoji ----------------------------------------------------------------

    def _get_emoji(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        emoji_id = _id(params, "emoji_id")
        e = self._send(credentials, "GET", f"/guilds/{guild_id}/emojis/{emoji_id}", {})
        return {"emoji": _strip_emoji(e)}

    def _create_emoji(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = {
            "name": _required(params, "name"),
            "image": _required(params, "image"),
            **_pick(params, ("roles",)),
        }
        e = self._send(
            credentials, "POST", f"/guilds/{guild_id}/emojis", params, body=body
        )
        return {"emoji": _strip_emoji(e)}

    def _modify_emoji(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        emoji_id = _id(params, "emoji_id")
        body = _pick(params, ("name", "roles"))
        if not body:
            raise ExecutionError(BAD_REQUEST, "modify_emoji requires name or roles")
        e = self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/emojis/{emoji_id}",
            params,
            body=body,
        )
        return {"emoji": _strip_emoji(e)}

    def _delete_emoji(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        emoji_id = _id(params, "emoji_id")
        self._send(
            credentials, "DELETE", f"/guilds/{guild_id}/emojis/{emoji_id}", params
        )
        return {"deleted": True, "emoji_id": emoji_id}

    # -- Stickers -------------------------------------------------------------

    def _list_guild_stickers(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        items = self._send(credentials, "GET", f"/guilds/{guild_id}/stickers", {})
        return {"stickers": [_strip_sticker(s) for s in items or []]}

    def _get_guild_sticker(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        sticker_id = _id(params, "sticker_id")
        st = self._send(
            credentials, "GET", f"/guilds/{guild_id}/stickers/{sticker_id}", {}
        )
        return {"sticker": _strip_sticker(st)}

    def _create_guild_sticker(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        mime, content = _decode_data_uri(_required(params, "file"), "file")
        extension = _STICKER_EXTENSIONS.get(mime)
        if extension is None:
            raise ExecutionError(
                BAD_REQUEST, "file must be a PNG, APNG, GIF or Lottie JSON data URI"
            )
        if len(content) > _STICKER_MAX_BYTES:
            raise ExecutionError(BAD_REQUEST, "file must be 512 KiB or smaller")
        form = {
            "name": _required(params, "name"),
            "tags": _required(params, "tags"),
            "description": params.get("description") or "",
        }
        http, h = self._http(credentials)
        st = http.post(
            f"/guilds/{guild_id}/stickers",
            data=form,
            files={"file": (f"sticker.{extension}", content, mime)},
            headers=_with_reason(h, params),
        ).json()
        return {"sticker": _strip_sticker(st)}

    def _modify_guild_sticker(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        sticker_id = _id(params, "sticker_id")
        body = _pick(params, ("name", "description", "tags"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_guild_sticker requires name, description or tags"
            )
        st = self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/stickers/{sticker_id}",
            params,
            body=body,
        )
        return {"sticker": _strip_sticker(st)}

    def _delete_guild_sticker(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        sticker_id = _id(params, "sticker_id")
        self._send(
            credentials, "DELETE", f"/guilds/{guild_id}/stickers/{sticker_id}", params
        )
        return {"deleted": True, "sticker_id": sticker_id}

    def _get_sticker(self, params: dict, credentials: dict) -> dict:
        sticker_id = _id(params, "sticker_id")
        st = self._send(credentials, "GET", f"/stickers/{sticker_id}", {})
        return {"sticker": _strip_sticker(st)}

    def _list_sticker_packs(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/sticker-packs", {})
        return {
            "sticker_packs": [
                _strip_sticker_pack(p) for p in resp.get("sticker_packs") or []
            ]
        }

    def _get_sticker_pack(self, params: dict, credentials: dict) -> dict:
        pack_id = _id(params, "pack_id")
        p = self._send(credentials, "GET", f"/sticker-packs/{pack_id}", {})
        return {"sticker_pack": _strip_sticker_pack(p)}

    # -- Soundboard -----------------------------------------------------------

    def _list_default_soundboard_sounds(self, params: dict, credentials: dict) -> dict:
        sounds = self._send(credentials, "GET", "/soundboard-default-sounds", {})
        return {"sounds": [_strip_sound(x) for x in sounds or []]}

    def _list_guild_soundboard_sounds(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        resp = self._send(
            credentials, "GET", f"/guilds/{guild_id}/soundboard-sounds", {}
        )
        return {"sounds": [_strip_sound(x) for x in resp.get("items") or []]}

    def _get_guild_soundboard_sound(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        sound_id = _id(params, "sound_id")
        x = self._send(
            credentials, "GET", f"/guilds/{guild_id}/soundboard-sounds/{sound_id}", {}
        )
        return {"sound": _strip_sound(x)}

    def _create_guild_soundboard_sound(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = {
            "name": _required(params, "name"),
            "sound": _required(params, "sound"),
            **_pick(params, ("volume", "emoji_id", "emoji_name")),
        }
        x = self._send(
            credentials,
            "POST",
            f"/guilds/{guild_id}/soundboard-sounds",
            params,
            body=body,
        )
        return {"sound": _strip_sound(x)}

    def _modify_guild_soundboard_sound(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        sound_id = _id(params, "sound_id")
        body = {
            **_pick(params, ("name",)),
            **_nullable(params, ("volume", "emoji_id", "emoji_name")),
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_guild_soundboard_sound requires at least one field"
            )
        x = self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/soundboard-sounds/{sound_id}",
            params,
            body=body,
        )
        return {"sound": _strip_sound(x)}

    def _delete_guild_soundboard_sound(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        sound_id = _id(params, "sound_id")
        self._send(
            credentials,
            "DELETE",
            f"/guilds/{guild_id}/soundboard-sounds/{sound_id}",
            params,
        )
        return {"deleted": True, "sound_id": sound_id}

    def _send_soundboard_sound(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        body = {
            "sound_id": _required(params, "sound_id"),
            **_pick(params, ("source_guild_id",)),
        }
        self._send(
            credentials,
            "POST",
            f"/channels/{channel_id}/send-soundboard-sound",
            {},
            body=body,
        )
        return {"sent": True, "channel_id": channel_id, "sound_id": body["sound_id"]}

    # -- Scheduled event users ------------------------------------------------

    def _list_scheduled_event_users(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        event_id = _id(params, "event_id")
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 100), 1, 100)),
        }
        if params.get("with_member") is not None:
            query["with_member"] = _bool_param(params["with_member"])
        for key in ("before", "after"):
            if params.get(key):
                query[key] = str(params[key])
        items = self._send(
            credentials,
            "GET",
            f"/guilds/{guild_id}/scheduled-events/{event_id}/users",
            {},
            query=query,
        )
        return {
            "users": [
                {
                    "user": _strip_user(u.get("user") or {}),
                    "member": _strip_member(u["member"]) if u.get("member") else None,
                }
                for u in items or []
            ]
        }

    # -- Stage instances ------------------------------------------------------

    def _create_stage_instance(self, params: dict, credentials: dict) -> dict:
        body = {
            "channel_id": _required(params, "channel_id"),
            "topic": _required(params, "topic"),
            **_pick(
                params,
                (
                    "privacy_level",
                    "send_start_notification",
                    "guild_scheduled_event_id",
                ),
            ),
        }
        st = self._send(credentials, "POST", "/stage-instances", params, body=body)
        return {"stage_instance": _strip_stage(st)}

    def _get_stage_instance(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        st = self._send(credentials, "GET", f"/stage-instances/{channel_id}", {})
        return {"stage_instance": _strip_stage(st)}

    def _modify_stage_instance(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        body = _pick(params, ("topic", "privacy_level"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_stage_instance requires topic or privacy_level"
            )
        st = self._send(
            credentials, "PATCH", f"/stage-instances/{channel_id}", params, body=body
        )
        return {"stage_instance": _strip_stage(st)}

    def _delete_stage_instance(self, params: dict, credentials: dict) -> dict:
        channel_id = _id(params, "channel_id")
        self._send(credentials, "DELETE", f"/stage-instances/{channel_id}", params)
        return {"deleted": True, "channel_id": channel_id}

    # -- Auto moderation ------------------------------------------------------

    def _list_auto_moderation_rules(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        rules = self._send(
            credentials, "GET", f"/guilds/{guild_id}/auto-moderation/rules", {}
        )
        return {"rules": [_strip_automod_rule(r) for r in rules or []]}

    def _get_auto_moderation_rule(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        rule_id = _id(params, "rule_id")
        r = self._send(
            credentials,
            "GET",
            f"/guilds/{guild_id}/auto-moderation/rules/{rule_id}",
            {},
        )
        return {"rule": _strip_automod_rule(r)}

    def _create_auto_moderation_rule(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        body = {
            "name": _required(params, "name"),
            "event_type": int(_required(params, "event_type")),
            "trigger_type": int(_required(params, "trigger_type")),
            "actions": _required(params, "actions"),
            **_pick(params, _AUTOMOD_FIELDS),
        }
        r = self._send(
            credentials,
            "POST",
            f"/guilds/{guild_id}/auto-moderation/rules",
            params,
            body=body,
        )
        return {"rule": _strip_automod_rule(r)}

    def _modify_auto_moderation_rule(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        rule_id = _id(params, "rule_id")
        body = _pick(params, ("name", "event_type", "actions") + _AUTOMOD_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_auto_moderation_rule requires at least one field"
            )
        r = self._send(
            credentials,
            "PATCH",
            f"/guilds/{guild_id}/auto-moderation/rules/{rule_id}",
            params,
            body=body,
        )
        return {"rule": _strip_automod_rule(r)}

    def _delete_auto_moderation_rule(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        rule_id = _id(params, "rule_id")
        self._send(
            credentials,
            "DELETE",
            f"/guilds/{guild_id}/auto-moderation/rules/{rule_id}",
            params,
        )
        return {"deleted": True, "rule_id": rule_id}

    # -- Invites --------------------------------------------------------------

    def _get_invite(self, params: dict, credentials: dict) -> dict:
        code = _id(params, "invite_code")
        query: dict[str, str] = {}
        if params.get("with_counts") is not None:
            query["with_counts"] = _bool_param(params["with_counts"])
        if params.get("guild_scheduled_event_id"):
            query["guild_scheduled_event_id"] = str(params["guild_scheduled_event_id"])
        i = self._send(credentials, "GET", f"/invites/{code}", {}, query=query)
        return {"invite": _strip_invite(i)}

    def _delete_invite(self, params: dict, credentials: dict) -> dict:
        code = _id(params, "invite_code")
        i = self._send(credentials, "DELETE", f"/invites/{code}", params)
        return {"deleted": True, "invite": _strip_invite(i or {})}

    def _list_invite_target_users(self, params: dict, credentials: dict) -> dict:
        code = _id(params, "invite_code")
        http, h = self._http(credentials)
        resp = http.get(f"/invites/{code}/target-users", headers=h)
        rows = [line.strip() for line in resp.text.splitlines() if line.strip()]
        if rows and rows[0].lower() == "user_id":
            rows = rows[1:]
        return {"user_ids": rows}

    def _add_invite_target_user(self, params: dict, credentials: dict) -> dict:
        code = _id(params, "invite_code")
        user_id = _id(params, "user_id")
        self._send(credentials, "PUT", f"/invites/{code}/target-users/{user_id}", {})
        return {"added": True, "user_id": user_id}

    def _remove_invite_target_user(self, params: dict, credentials: dict) -> dict:
        code = _id(params, "invite_code")
        user_id = _id(params, "user_id")
        self._send(credentials, "DELETE", f"/invites/{code}/target-users/{user_id}", {})
        return {"removed": True, "user_id": user_id}

    def _bulk_add_invite_target_users(self, params: dict, credentials: dict) -> dict:
        return self._bulk_invite_targets(params, credentials, "bulk-add")

    def _bulk_remove_invite_target_users(self, params: dict, credentials: dict) -> dict:
        return self._bulk_invite_targets(params, credentials, "bulk-delete")

    def _bulk_invite_targets(self, params: dict, credentials: dict, op: str) -> dict:
        code = _id(params, "invite_code")
        user_ids = _required(params, "user_ids")
        if not isinstance(user_ids, list) or not (1 <= len(user_ids) <= 1000):
            raise ExecutionError(BAD_REQUEST, "user_ids must hold 1-1000 user IDs")
        self._send(
            credentials,
            "POST",
            f"/invites/{code}/target-users/{op}",
            {},
            body={"user_ids": user_ids},
        )
        return {"updated": True, "count": len(user_ids)}

    def _get_invite_target_users_job_status(
        self, params: dict, credentials: dict
    ) -> dict:
        code = _id(params, "invite_code")
        j = self._send(
            credentials, "GET", f"/invites/{code}/target-users/job-status", {}
        )
        return {
            key: j.get(key)
            for key in (
                "status",
                "total_users",
                "processed_users",
                "created_at",
                "completed_at",
                "error_message",
            )
        }

    # -- Webhooks (extended) --------------------------------------------------

    def _list_guild_webhooks(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        items = self._send(credentials, "GET", f"/guilds/{guild_id}/webhooks", {})
        return {"webhooks": [_strip_webhook(w) for w in items or []]}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _id(params, "webhook_id")
        w = self._send(credentials, "GET", f"/webhooks/{webhook_id}", {})
        return {"webhook": _strip_webhook(w)}

    def _modify_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _id(params, "webhook_id")
        body = {
            **_pick(params, ("name", "channel_id")),
            **_nullable(params, ("avatar",)),
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_webhook requires name, avatar or channel_id"
            )
        w = self._send(
            credentials, "PATCH", f"/webhooks/{webhook_id}", params, body=body
        )
        return {"webhook": _strip_webhook(w)}

    def _webhook_message_path(self, params: dict) -> tuple[str, dict]:
        webhook_id = _id(params, "webhook_id")
        webhook_token = _id(params, "webhook_token")
        message_id = _id(params, "message_id")
        query: dict[str, str] = {}
        if params.get("thread_id"):
            query["thread_id"] = str(params["thread_id"])
        return f"/webhooks/{webhook_id}/{webhook_token}/messages/{message_id}", query

    def _get_webhook_message(self, params: dict, credentials: dict) -> dict:
        path, query = self._webhook_message_path(params)
        m = self._send(credentials, "GET", path, {}, query=query)
        return {"message": _strip_message(m)}

    def _edit_webhook_message(self, params: dict, credentials: dict) -> dict:
        path, query = self._webhook_message_path(params)
        body = {
            **{k: params[k] for k in ("content", "embeds") if k in params},
            **_pick(params, ("allowed_mentions", "components", "poll", "flags")),
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "edit_webhook_message requires content, embeds or components",
            )
        if "components" in body:
            query["with_components"] = "true"
        m = self._send(credentials, "PATCH", path, {}, query=query, body=body)
        return {"message": _strip_message(m)}

    def _delete_webhook_message(self, params: dict, credentials: dict) -> dict:
        path, query = self._webhook_message_path(params)
        self._send(credentials, "DELETE", path, {}, query=query)
        return {"deleted": True, "message_id": params["message_id"]}

    # -- Users ----------------------------------------------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _id(params, "user_id")
        u = self._send(credentials, "GET", f"/users/{user_id}", {})
        return {"user": {**_strip_user(u), "banner": u.get("banner")}}

    def _modify_current_user(self, params: dict, credentials: dict) -> dict:
        body = {
            **_pick(params, ("username",)),
            **_nullable(params, ("avatar", "banner")),
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_current_user requires username, avatar or banner"
            )
        u = self._send(credentials, "PATCH", "/users/@me", {}, body=body)
        return {"user": {**_strip_user(u), "banner": u.get("banner")}}

    # -- Application ----------------------------------------------------------

    def _app_id(self, params: dict, credentials: dict) -> str:
        app_id = _optional_id(params, "application_id")
        if app_id:
            return app_id
        app = self._send(credentials, "GET", "/applications/@me", {})
        return quote(str(app.get("id")), safe="")

    def _get_application(self, params: dict, credentials: dict) -> dict:
        app = self._send(credentials, "GET", "/applications/@me", {})
        return {"application": _strip_application(app)}

    def _modify_application(self, params: dict, credentials: dict) -> dict:
        body = {
            **_pick(
                params,
                (
                    "description",
                    "install_params",
                    "integration_types_config",
                    "flags",
                    "tags",
                    "event_webhooks_status",
                    "event_webhooks_types",
                ),
            ),
            **_nullable(
                params,
                (
                    "custom_install_url",
                    "role_connections_verification_url",
                    "interactions_endpoint_url",
                    "event_webhooks_url",
                    "icon",
                    "cover_image",
                ),
            ),
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_application requires at least one field"
            )
        app = self._send(credentials, "PATCH", "/applications/@me", {}, body=body)
        return {"application": _strip_application(app)}

    # -- Application commands -------------------------------------------------

    def _commands_path(self, params: dict, credentials: dict) -> str:
        guild_id = _optional_id(params, "guild_id")
        app_id = self._app_id(params, credentials)
        if guild_id:
            return f"/applications/{app_id}/guilds/{guild_id}/commands"
        return f"/applications/{app_id}/commands"

    def _list_application_commands(self, params: dict, credentials: dict) -> dict:
        path = self._commands_path(params, credentials)
        query: dict[str, str] = {}
        if params.get("with_localizations") is not None:
            query["with_localizations"] = _bool_param(params["with_localizations"])
        items = self._send(credentials, "GET", path, {}, query=query)
        return {"commands": [_strip_command(c) for c in items or []]}

    def _get_application_command(self, params: dict, credentials: dict) -> dict:
        command_id = _id(params, "command_id")
        path = self._commands_path(params, credentials)
        c = self._send(credentials, "GET", f"{path}/{command_id}", {})
        return {"command": _strip_command(c)}

    def _create_application_command(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name"), **_pick(params, _COMMAND_FIELDS)}
        path = self._commands_path(params, credentials)
        c = self._send(credentials, "POST", path, {}, body=body)
        return {"command": _strip_command(c)}

    def _modify_application_command(self, params: dict, credentials: dict) -> dict:
        command_id = _id(params, "command_id")
        body = _pick(params, ("name",) + _COMMAND_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_application_command requires at least one field"
            )
        path = self._commands_path(params, credentials)
        c = self._send(credentials, "PATCH", f"{path}/{command_id}", {}, body=body)
        return {"command": _strip_command(c)}

    def _delete_application_command(self, params: dict, credentials: dict) -> dict:
        command_id = _id(params, "command_id")
        path = self._commands_path(params, credentials)
        self._send(credentials, "DELETE", f"{path}/{command_id}", {})
        return {"deleted": True, "command_id": command_id}

    def _bulk_overwrite_application_commands(
        self, params: dict, credentials: dict
    ) -> dict:
        _require_confirm(params, "replace all commands")
        commands = _required(params, "commands")
        if not isinstance(commands, list):
            raise ExecutionError(BAD_REQUEST, "commands must be a list")
        path = self._commands_path(params, credentials)
        items = self._send(credentials, "PUT", path, {}, body=commands)
        return {"commands": [_strip_command(c) for c in items or []]}

    def _list_command_permissions(self, params: dict, credentials: dict) -> dict:
        guild_id = _id(params, "guild_id")
        command_id = _optional_id(params, "command_id")
        app_id = self._app_id(params, credentials)
        base = f"/applications/{app_id}/guilds/{guild_id}/commands"
        if command_id:
            perm = self._send(
                credentials, "GET", f"{base}/{command_id}/permissions", {}
            )
            return {"permissions": [perm] if perm else []}
        perms = self._send(credentials, "GET", f"{base}/permissions", {})
        return {"permissions": perms or []}

    # -- Application emoji ----------------------------------------------------

    def _list_application_emojis(self, params: dict, credentials: dict) -> dict:
        app_id = self._app_id(params, credentials)
        resp = self._send(credentials, "GET", f"/applications/{app_id}/emojis", {})
        return {"emojis": [_strip_emoji(e) for e in resp.get("items") or []]}

    def _get_application_emoji(self, params: dict, credentials: dict) -> dict:
        emoji_id = _id(params, "emoji_id")
        app_id = self._app_id(params, credentials)
        e = self._send(
            credentials, "GET", f"/applications/{app_id}/emojis/{emoji_id}", {}
        )
        return {"emoji": _strip_emoji(e)}

    def _create_application_emoji(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name"), "image": _required(params, "image")}
        app_id = self._app_id(params, credentials)
        e = self._send(
            credentials, "POST", f"/applications/{app_id}/emojis", {}, body=body
        )
        return {"emoji": _strip_emoji(e)}

    def _modify_application_emoji(self, params: dict, credentials: dict) -> dict:
        emoji_id = _id(params, "emoji_id")
        body = {"name": _required(params, "name")}
        app_id = self._app_id(params, credentials)
        e = self._send(
            credentials,
            "PATCH",
            f"/applications/{app_id}/emojis/{emoji_id}",
            {},
            body=body,
        )
        return {"emoji": _strip_emoji(e)}

    def _delete_application_emoji(self, params: dict, credentials: dict) -> dict:
        emoji_id = _id(params, "emoji_id")
        app_id = self._app_id(params, credentials)
        self._send(
            credentials, "DELETE", f"/applications/{app_id}/emojis/{emoji_id}", {}
        )
        return {"deleted": True, "emoji_id": emoji_id}

    # -- Monetization ---------------------------------------------------------

    def _list_entitlements(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 100), 1, 100)),
        }
        for key in ("user_id", "guild_id", "before", "after"):
            if params.get(key):
                query[key] = str(params[key])
        if params.get("sku_ids"):
            query["sku_ids"] = ",".join(params["sku_ids"])
        for key in ("exclude_ended", "exclude_deleted"):
            if params.get(key) is not None:
                query[key] = _bool_param(params[key])
        app_id = self._app_id(params, credentials)
        items = self._send(
            credentials,
            "GET",
            f"/applications/{app_id}/entitlements",
            {},
            query=query,
        )
        return {"entitlements": [_strip_entitlement(e) for e in items or []]}

    def _get_entitlement(self, params: dict, credentials: dict) -> dict:
        entitlement_id = _id(params, "entitlement_id")
        app_id = self._app_id(params, credentials)
        e = self._send(
            credentials,
            "GET",
            f"/applications/{app_id}/entitlements/{entitlement_id}",
            {},
        )
        return {"entitlement": _strip_entitlement(e)}

    def _consume_entitlement(self, params: dict, credentials: dict) -> dict:
        entitlement_id = _id(params, "entitlement_id")
        app_id = self._app_id(params, credentials)
        self._send(
            credentials,
            "POST",
            f"/applications/{app_id}/entitlements/{entitlement_id}/consume",
            {},
        )
        return {"consumed": True, "entitlement_id": entitlement_id}

    def _create_test_entitlement(self, params: dict, credentials: dict) -> dict:
        body = {
            "sku_id": _required(params, "sku_id"),
            "owner_id": _required(params, "owner_id"),
            "owner_type": int(_required(params, "owner_type")),
        }
        app_id = self._app_id(params, credentials)
        e = self._send(
            credentials,
            "POST",
            f"/applications/{app_id}/entitlements",
            {},
            body=body,
        )
        return {"entitlement": _strip_entitlement(e)}

    def _delete_test_entitlement(self, params: dict, credentials: dict) -> dict:
        entitlement_id = _id(params, "entitlement_id")
        app_id = self._app_id(params, credentials)
        self._send(
            credentials,
            "DELETE",
            f"/applications/{app_id}/entitlements/{entitlement_id}",
            {},
        )
        return {"deleted": True, "entitlement_id": entitlement_id}

    def _list_skus(self, params: dict, credentials: dict) -> dict:
        app_id = self._app_id(params, credentials)
        items = self._send(credentials, "GET", f"/applications/{app_id}/skus", {})
        return {
            "skus": [
                {
                    "id": k.get("id"),
                    "type": k.get("type"),
                    "application_id": k.get("application_id"),
                    "name": k.get("name"),
                    "slug": k.get("slug"),
                    "flags": k.get("flags"),
                }
                for k in items or []
            ]
        }

    def _list_sku_subscriptions(self, params: dict, credentials: dict) -> dict:
        sku_id = _id(params, "sku_id")
        query: dict[str, str] = {
            "user_id": str(_required(params, "user_id")),
            "limit": str(_clamp(params.get("limit", 50), 1, 100)),
        }
        for key in ("before", "after"):
            if params.get(key):
                query[key] = str(params[key])
        items = self._send(
            credentials, "GET", f"/skus/{sku_id}/subscriptions", {}, query=query
        )
        return {"subscriptions": [_strip_subscription(x) for x in items or []]}

    def _get_sku_subscription(self, params: dict, credentials: dict) -> dict:
        sku_id = _id(params, "sku_id")
        subscription_id = _id(params, "subscription_id")
        x = self._send(
            credentials, "GET", f"/skus/{sku_id}/subscriptions/{subscription_id}", {}
        )
        return {"subscription": _strip_subscription(x)}

    # -- Role connection metadata / activities --------------------------------

    def _get_role_connection_metadata(self, params: dict, credentials: dict) -> dict:
        app_id = self._app_id(params, credentials)
        records = self._send(
            credentials, "GET", f"/applications/{app_id}/role-connections/metadata", {}
        )
        return {"records": records or []}

    def _update_role_connection_metadata(self, params: dict, credentials: dict) -> dict:
        records = _required(params, "records")
        if not isinstance(records, list) or len(records) > 5:
            raise ExecutionError(BAD_REQUEST, "records must be a list of up to 5")
        app_id = self._app_id(params, credentials)
        resp = self._send(
            credentials,
            "PUT",
            f"/applications/{app_id}/role-connections/metadata",
            {},
            body=records,
        )
        return {"records": resp or []}

    def _get_activity_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = _id(params, "instance_id")
        app_id = self._app_id(params, credentials)
        a = self._send(
            credentials,
            "GET",
            f"/applications/{app_id}/activity-instances/{instance_id}",
            {},
        )
        return {
            "instance": {
                "application_id": a.get("application_id"),
                "instance_id": a.get("instance_id"),
                "launch_id": a.get("launch_id"),
                "location": a.get("location"),
                "users": a.get("users") or [],
            }
        }

    # -- Lobbies --------------------------------------------------------------

    def _create_lobby(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("metadata", "members", "idle_timeout_seconds"))
        lobby = self._send(credentials, "POST", "/lobbies", {}, body=body)
        return {"lobby": _strip_lobby(lobby)}

    def _get_lobby(self, params: dict, credentials: dict) -> dict:
        lobby_id = _id(params, "lobby_id")
        lobby = self._send(credentials, "GET", f"/lobbies/{lobby_id}", {})
        return {"lobby": _strip_lobby(lobby)}

    def _modify_lobby(self, params: dict, credentials: dict) -> dict:
        lobby_id = _id(params, "lobby_id")
        body = {
            **_pick(params, ("members", "idle_timeout_seconds")),
            **_nullable(params, ("metadata",)),
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "modify_lobby requires at least one field"
            )
        lobby = self._send(credentials, "PATCH", f"/lobbies/{lobby_id}", {}, body=body)
        return {"lobby": _strip_lobby(lobby)}

    def _delete_lobby(self, params: dict, credentials: dict) -> dict:
        lobby_id = _id(params, "lobby_id")
        self._send(credentials, "DELETE", f"/lobbies/{lobby_id}", {})
        return {"deleted": True, "lobby_id": lobby_id}

    def _add_lobby_member(self, params: dict, credentials: dict) -> dict:
        lobby_id = _id(params, "lobby_id")
        user_id = _id(params, "user_id")
        body = {
            **_pick(params, ("flags",)),
            **_nullable(params, ("metadata", "additional_name")),
        }
        m = self._send(
            credentials,
            "PUT",
            f"/lobbies/{lobby_id}/members/{user_id}",
            {},
            body=body,
        )
        return {"member": m or {}}

    def _remove_lobby_member(self, params: dict, credentials: dict) -> dict:
        lobby_id = _id(params, "lobby_id")
        user_id = _id(params, "user_id")
        self._send(credentials, "DELETE", f"/lobbies/{lobby_id}/members/{user_id}", {})
        return {"removed": True, "user_id": user_id}

    def _bulk_update_lobby_members(self, params: dict, credentials: dict) -> dict:
        lobby_id = _id(params, "lobby_id")
        members = _required(params, "members")
        if not isinstance(members, list) or not (1 <= len(members) <= 25):
            raise ExecutionError(BAD_REQUEST, "members must hold 1-25 entries")
        items = self._send(
            credentials,
            "POST",
            f"/lobbies/{lobby_id}/members/bulk",
            {},
            body=members,
        )
        return {"members": items or []}

    def _set_lobby_message_moderation_metadata(
        self, params: dict, credentials: dict
    ) -> dict:
        lobby_id = _id(params, "lobby_id")
        message_id = _id(params, "message_id")
        metadata = _required(params, "metadata")
        if not isinstance(metadata, dict) or len(metadata) > 5:
            raise ExecutionError(
                BAD_REQUEST, "metadata must be an object of up to 5 keys"
            )
        self._send(
            credentials,
            "PUT",
            f"/lobbies/{lobby_id}/messages/{message_id}/moderation-metadata",
            {},
            body=metadata,
        )
        return {"updated": True, "message_id": message_id}

    def _create_lobby_invite(self, params: dict, credentials: dict) -> dict:
        lobby_id = _id(params, "lobby_id")
        user_id = _id(params, "user_id")
        resp = self._send(
            credentials, "POST", f"/lobbies/{lobby_id}/members/{user_id}/invites", {}
        )
        return {"code": resp.get("code")}


# ---- Module helpers ---------------------------------------------------------


def _discord_error_code(message: str) -> int | None:
    try:
        return json.loads(message).get("code")
    except (ValueError, AttributeError):
        return None


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _segment(name: str, value: Any, safe: str = "") -> str:
    text = str(value)
    # requests collapses "." and ".." path segments, which would retarget the call.
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid ID")
    return quote(text, safe=safe)


def _id(params: dict, name: str) -> str:
    return _segment(name, _required(params, name))


def _optional_id(params: dict, name: str) -> str | None:
    value = params.get(name)
    if value in (None, ""):
        return None
    return _segment(name, value)


_STICKER_EXTENSIONS = {
    "image/png": "png",
    "image/apng": "png",
    "image/gif": "gif",
    "application/json": "json",
}
_STICKER_MAX_BYTES = 512 * 1024


def _decode_data_uri(value: Any, name: str) -> tuple[str, bytes]:
    header, sep, payload = str(value).partition(",")
    if not (sep and header.startswith("data:") and header.endswith(";base64")):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a base64 data URI")
    try:
        content = base64.b64decode(payload, validate=True)
    except binascii.Error as e:
        raise ExecutionError(BAD_REQUEST, f"{name} is not valid base64") from e
    return header[len("data:") : -len(";base64")].lower(), content


def _require_confirm(params: dict, action: str) -> None:
    if params.get("confirm") is not True:
        raise ExecutionError(BAD_REQUEST, f"set confirm to true to {action}")


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _json_headers(h: dict) -> dict:
    return {**h, "Content-Type": "application/json"}


def _with_reason(h: dict, params: dict) -> dict:
    reason = params.get("reason")
    if not reason:
        return h
    return {**h, "X-Audit-Log-Reason": quote(str(reason), safe="")}


def _bool_param(value) -> str:
    return "true" if value else "false"


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _emoji(value: str) -> str:
    """URL-encode an emoji for the reactions endpoint.

    Discord accepts unicode emoji directly (``%F0%9F%91%8D``) or custom-emoji
    ``name:id``. Quote everything except the colon separator.
    """
    return _segment("emoji", value, safe=":")


def _strip_user(u: dict) -> dict:
    return {
        "id": u.get("id"),
        "username": u.get("username"),
        "discriminator": u.get("discriminator"),
        "global_name": u.get("global_name"),
        "bot": u.get("bot"),
        "avatar": u.get("avatar"),
    }


def _strip_channel(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "type": c.get("type"),
        "guild_id": c.get("guild_id"),
        "name": c.get("name"),
        "topic": c.get("topic"),
        "nsfw": c.get("nsfw"),
        "parent_id": c.get("parent_id"),
        "position": c.get("position"),
        "rate_limit_per_user": c.get("rate_limit_per_user"),
        "recipient_ids": [r.get("id") for r in (c.get("recipients") or [])],
    }


def _strip_message(m: dict) -> dict:
    author = m.get("author") or {}
    return {
        "id": m.get("id"),
        "channel_id": m.get("channel_id"),
        "guild_id": m.get("guild_id"),
        "author": {
            "id": author.get("id"),
            "username": author.get("username"),
            "discriminator": author.get("discriminator"),
            "global_name": author.get("global_name"),
            "bot": author.get("bot"),
        }
        if author
        else None,
        "content": m.get("content"),
        "timestamp": m.get("timestamp"),
        "edited_timestamp": m.get("edited_timestamp"),
        "tts": m.get("tts"),
        "mention_everyone": m.get("mention_everyone"),
        "attachments": [
            {
                "id": a.get("id"),
                "filename": a.get("filename"),
                "size": a.get("size"),
                "url": a.get("url"),
                "content_type": a.get("content_type"),
            }
            for a in m.get("attachments") or []
        ],
        "embeds": m.get("embeds") or [],
        "reactions": m.get("reactions") or [],
        "pinned": m.get("pinned"),
        "type": m.get("type"),
    }


def _strip_member(m: dict) -> dict:
    user = m.get("user") or {}
    return {
        "user_id": user.get("id"),
        "username": user.get("username"),
        "global_name": user.get("global_name"),
        "discriminator": user.get("discriminator"),
        "bot": user.get("bot"),
        "nick": m.get("nick"),
        "roles": m.get("roles") or [],
        "joined_at": m.get("joined_at"),
        "premium_since": m.get("premium_since"),
        "pending": m.get("pending"),
        "communication_disabled_until": m.get("communication_disabled_until"),
    }


def _strip_event(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "guild_id": e.get("guild_id"),
        "channel_id": e.get("channel_id"),
        "creator_id": e.get("creator_id"),
        "name": e.get("name"),
        "description": e.get("description"),
        "scheduled_start_time": e.get("scheduled_start_time"),
        "scheduled_end_time": e.get("scheduled_end_time"),
        "privacy_level": e.get("privacy_level"),
        "status": e.get("status"),
        "entity_type": e.get("entity_type"),
        "entity_id": e.get("entity_id"),
        "entity_metadata": e.get("entity_metadata"),
        "user_count": e.get("user_count"),
    }


def _strip_webhook(w: dict) -> dict:
    # Allowlist omits `token` and `url`; the execute URL embeds the token.
    return {
        "id": w.get("id"),
        "type": w.get("type"),
        "guild_id": w.get("guild_id"),
        "channel_id": w.get("channel_id"),
        "name": w.get("name"),
        "avatar": w.get("avatar"),
        "application_id": w.get("application_id"),
    }


_CHANNEL_FIELDS = (
    "type",
    "topic",
    "position",
    "parent_id",
    "nsfw",
    "rate_limit_per_user",
    "bitrate",
    "user_limit",
    "rtc_region",
    "video_quality_mode",
    "permission_overwrites",
    "default_auto_archive_duration",
    "default_thread_rate_limit_per_user",
    "available_tags",
    "default_reaction_emoji",
    "default_sort_order",
    "default_forum_layout",
)

_THREAD_FIELDS = (
    "archived",
    "auto_archive_duration",
    "locked",
    "invitable",
    "applied_tags",
    "flags",
)


def _strip_thread_member(m: dict) -> dict:
    member = m.get("member")
    return {
        "id": m.get("id"),
        "user_id": m.get("user_id"),
        "join_timestamp": m.get("join_timestamp"),
        "flags": m.get("flags"),
        "member": _strip_member(member) if member else None,
    }


def _strip_invite(i: dict) -> dict:
    guild = i.get("guild") or {}
    channel = i.get("channel") or {}
    inviter = i.get("inviter")
    return {
        "code": i.get("code"),
        "type": i.get("type"),
        "guild": {"id": guild.get("id"), "name": guild.get("name")} if guild else None,
        "channel": {
            "id": channel.get("id"),
            "name": channel.get("name"),
            "type": channel.get("type"),
        }
        if channel
        else None,
        "inviter": _strip_user(inviter) if inviter else None,
        "target_type": i.get("target_type"),
        "approximate_member_count": i.get("approximate_member_count"),
        "approximate_presence_count": i.get("approximate_presence_count"),
        "expires_at": i.get("expires_at"),
        "uses": i.get("uses"),
        "max_uses": i.get("max_uses"),
        "max_age": i.get("max_age"),
        "temporary": i.get("temporary"),
        "created_at": i.get("created_at"),
    }


def _nullable(params: dict, keys: tuple[str, ...]) -> dict:
    """Pick keys the caller sent; an empty string becomes JSON null (clear)."""
    return {k: (None if params[k] == "" else params[k]) for k in keys if k in params}


_GUILD_FIELDS = (
    "name",
    "verification_level",
    "default_message_notifications",
    "explicit_content_filter",
    "afk_channel_id",
    "afk_timeout",
    "icon",
    "splash",
    "discovery_splash",
    "banner",
    "system_channel_id",
    "system_channel_flags",
    "rules_channel_id",
    "public_updates_channel_id",
    "safety_alerts_channel_id",
    "preferred_locale",
    "features",
    "description",
    "premium_progress_bar_enabled",
)


def _strip_guild(g: dict) -> dict:
    return {
        "id": g.get("id"),
        "name": g.get("name"),
        "icon": g.get("icon"),
        "banner": g.get("banner"),
        "description": g.get("description"),
        "owner_id": g.get("owner_id"),
        "features": g.get("features") or [],
        "verification_level": g.get("verification_level"),
        "default_message_notifications": g.get("default_message_notifications"),
        "explicit_content_filter": g.get("explicit_content_filter"),
        "mfa_level": g.get("mfa_level"),
        "nsfw_level": g.get("nsfw_level"),
        "premium_tier": g.get("premium_tier"),
        "premium_subscription_count": g.get("premium_subscription_count"),
        "preferred_locale": g.get("preferred_locale"),
        "afk_channel_id": g.get("afk_channel_id"),
        "afk_timeout": g.get("afk_timeout"),
        "system_channel_id": g.get("system_channel_id"),
        "rules_channel_id": g.get("rules_channel_id"),
        "public_updates_channel_id": g.get("public_updates_channel_id"),
        "safety_alerts_channel_id": g.get("safety_alerts_channel_id"),
        "vanity_url_code": g.get("vanity_url_code"),
        "approximate_member_count": g.get("approximate_member_count"),
        "approximate_presence_count": g.get("approximate_presence_count"),
        "roles": [_strip_role(r) for r in g.get("roles") or []],
    }


def _strip_role(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "name": r.get("name"),
        "color": r.get("color"),
        "colors": r.get("colors"),
        "hoist": r.get("hoist"),
        "icon": r.get("icon"),
        "unicode_emoji": r.get("unicode_emoji"),
        "position": r.get("position"),
        "permissions": r.get("permissions"),
        "managed": r.get("managed"),
        "mentionable": r.get("mentionable"),
        "flags": r.get("flags"),
    }


def _strip_emoji(e: dict) -> dict:
    user = e.get("user")
    return {
        "id": e.get("id"),
        "name": e.get("name"),
        "roles": e.get("roles") or [],
        "animated": e.get("animated"),
        "available": e.get("available"),
        "managed": e.get("managed"),
        "require_colons": e.get("require_colons"),
        "user": _strip_user(user) if user else None,
    }


def _strip_sticker(s: dict) -> dict:
    return {
        "id": s.get("id"),
        "pack_id": s.get("pack_id"),
        "name": s.get("name"),
        "description": s.get("description"),
        "tags": s.get("tags"),
        "type": s.get("type"),
        "format_type": s.get("format_type"),
        "available": s.get("available"),
        "guild_id": s.get("guild_id"),
        "sort_value": s.get("sort_value"),
    }


def _strip_integration(i: dict) -> dict:
    account = i.get("account") or {}
    application = i.get("application") or {}
    return {
        "id": i.get("id"),
        "name": i.get("name"),
        "type": i.get("type"),
        "enabled": i.get("enabled"),
        "syncing": i.get("syncing"),
        "role_id": i.get("role_id"),
        "account": {"id": account.get("id"), "name": account.get("name")},
        "application_id": application.get("id"),
        "scopes": i.get("scopes") or [],
        "synced_at": i.get("synced_at"),
    }


def _strip_welcome_screen(w: dict) -> dict:
    return {
        "description": w.get("description"),
        "enabled": w.get("enabled"),
        "welcome_channels": w.get("welcome_channels") or [],
    }


def _strip_onboarding(o: dict) -> dict:
    return {
        "guild_id": o.get("guild_id"),
        "enabled": o.get("enabled"),
        "mode": o.get("mode"),
        "default_channel_ids": o.get("default_channel_ids") or [],
        "prompts": o.get("prompts") or [],
    }


def _strip_voice_state(v: dict) -> dict:
    return {
        "guild_id": v.get("guild_id"),
        "channel_id": v.get("channel_id"),
        "user_id": v.get("user_id"),
        "session_id": v.get("session_id"),
        "deaf": v.get("deaf"),
        "mute": v.get("mute"),
        "self_deaf": v.get("self_deaf"),
        "self_mute": v.get("self_mute"),
        "self_stream": v.get("self_stream"),
        "self_video": v.get("self_video"),
        "suppress": v.get("suppress"),
        "request_to_speak_timestamp": v.get("request_to_speak_timestamp"),
    }


def _strip_template(t: dict) -> dict:
    creator = t.get("creator")
    return {
        "code": t.get("code"),
        "name": t.get("name"),
        "description": t.get("description"),
        "usage_count": t.get("usage_count"),
        "creator": _strip_user(creator) if creator else None,
        "created_at": t.get("created_at"),
        "updated_at": t.get("updated_at"),
        "source_guild_id": t.get("source_guild_id"),
        "is_dirty": t.get("is_dirty"),
        "serialized_source_guild": t.get("serialized_source_guild"),
    }


_ROLE_FIELDS = (
    "name",
    "permissions",
    "color",
    "colors",
    "hoist",
    "icon",
    "unicode_emoji",
    "mentionable",
)


def _strip_ban(b: dict) -> dict:
    return {"user": _strip_user(b.get("user") or {}), "reason": b.get("reason")}


def _strip_sticker_pack(p: dict) -> dict:
    return {
        "id": p.get("id"),
        "name": p.get("name"),
        "description": p.get("description"),
        "sku_id": p.get("sku_id"),
        "cover_sticker_id": p.get("cover_sticker_id"),
        "banner_asset_id": p.get("banner_asset_id"),
        "stickers": [_strip_sticker(s) for s in p.get("stickers") or []],
    }


def _strip_sound(x: dict) -> dict:
    user = x.get("user")
    return {
        "sound_id": x.get("sound_id"),
        "name": x.get("name"),
        "volume": x.get("volume"),
        "emoji_id": x.get("emoji_id"),
        "emoji_name": x.get("emoji_name"),
        "guild_id": x.get("guild_id"),
        "available": x.get("available"),
        "user": _strip_user(user) if user else None,
    }


_AUTOMOD_FIELDS = (
    "trigger_metadata",
    "enabled",
    "exempt_roles",
    "exempt_channels",
)


def _strip_automod_rule(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "guild_id": r.get("guild_id"),
        "name": r.get("name"),
        "creator_id": r.get("creator_id"),
        "event_type": r.get("event_type"),
        "trigger_type": r.get("trigger_type"),
        "trigger_metadata": r.get("trigger_metadata"),
        "actions": r.get("actions") or [],
        "enabled": r.get("enabled"),
        "exempt_roles": r.get("exempt_roles") or [],
        "exempt_channels": r.get("exempt_channels") or [],
    }


def _strip_stage(st: dict) -> dict:
    return {
        "id": st.get("id"),
        "guild_id": st.get("guild_id"),
        "channel_id": st.get("channel_id"),
        "topic": st.get("topic"),
        "privacy_level": st.get("privacy_level"),
        "guild_scheduled_event_id": st.get("guild_scheduled_event_id"),
    }


_COMMAND_FIELDS = (
    "type",
    "description",
    "name_localizations",
    "description_localizations",
    "options",
    "default_member_permissions",
    "nsfw",
    "integration_types",
    "contexts",
    "handler",
)


def _strip_application(a: dict) -> dict:
    bot = a.get("bot")
    owner = a.get("owner")
    team = a.get("team") or {}
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "icon": a.get("icon"),
        "description": a.get("description"),
        "bot_public": a.get("bot_public"),
        "bot_require_code_grant": a.get("bot_require_code_grant"),
        "bot": _strip_user(bot) if bot else None,
        "owner": _strip_user(owner) if owner else None,
        "team": {"id": team.get("id"), "name": team.get("name")} if team else None,
        "guild_id": a.get("guild_id"),
        "primary_sku_id": a.get("primary_sku_id"),
        "slug": a.get("slug"),
        "cover_image": a.get("cover_image"),
        "flags": a.get("flags"),
        "tags": a.get("tags") or [],
        "approximate_guild_count": a.get("approximate_guild_count"),
        "approximate_user_install_count": a.get("approximate_user_install_count"),
        "interactions_endpoint_url": a.get("interactions_endpoint_url"),
        "role_connections_verification_url": a.get("role_connections_verification_url"),
        "event_webhooks_url": a.get("event_webhooks_url"),
        "event_webhooks_status": a.get("event_webhooks_status"),
        "event_webhooks_types": a.get("event_webhooks_types") or [],
        "install_params": a.get("install_params"),
        "integration_types_config": a.get("integration_types_config"),
        "custom_install_url": a.get("custom_install_url"),
        "terms_of_service_url": a.get("terms_of_service_url"),
        "privacy_policy_url": a.get("privacy_policy_url"),
    }


def _strip_command(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "application_id": c.get("application_id"),
        "guild_id": c.get("guild_id"),
        "type": c.get("type"),
        "name": c.get("name"),
        "description": c.get("description"),
        "options": c.get("options") or [],
        "default_member_permissions": c.get("default_member_permissions"),
        "nsfw": c.get("nsfw"),
        "integration_types": c.get("integration_types"),
        "contexts": c.get("contexts"),
        "name_localizations": c.get("name_localizations"),
        "description_localizations": c.get("description_localizations"),
        "version": c.get("version"),
    }


def _strip_entitlement(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "sku_id": e.get("sku_id"),
        "application_id": e.get("application_id"),
        "user_id": e.get("user_id"),
        "guild_id": e.get("guild_id"),
        "type": e.get("type"),
        "deleted": e.get("deleted"),
        "consumed": e.get("consumed"),
        "starts_at": e.get("starts_at"),
        "ends_at": e.get("ends_at"),
    }


def _strip_subscription(x: dict) -> dict:
    return {
        "id": x.get("id"),
        "user_id": x.get("user_id"),
        "sku_ids": x.get("sku_ids") or [],
        "entitlement_ids": x.get("entitlement_ids") or [],
        "renewal_sku_ids": x.get("renewal_sku_ids"),
        "current_period_start": x.get("current_period_start"),
        "current_period_end": x.get("current_period_end"),
        "status": x.get("status"),
        "canceled_at": x.get("canceled_at"),
        "country": x.get("country"),
    }


def _strip_lobby(lobby: dict) -> dict:
    channel = lobby.get("linked_channel")
    return {
        "id": lobby.get("id"),
        "application_id": lobby.get("application_id"),
        "metadata": lobby.get("metadata"),
        "members": lobby.get("members") or [],
        "linked_channel": _strip_channel(channel) if channel else None,
    }
