"""Twitch Helix API connector adapter — pure business logic, no gRPC/proto.

Auth model: OAuth 2.0 bearer (``credentials["access_token"]``) PLUS a
``Client-Id`` header on every Helix request. The client ID is read from the
``TWITCH_CLIENT_ID`` env var at adapter init (also used for the standard
refresh-token grant).

Many Helix endpoints take ``broadcaster_id`` / ``moderator_id`` / ``user_id``
parameters that must reference the authenticated user. The adapter resolves
"me" lazily via ``GET /helix/users`` and caches the result for the lifetime of
a single ``execute()`` call (re-resolved per request — credentials may change
between calls).

Docs: https://dev.twitch.tv/docs/api/reference
"""

import os
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    OAuth2Client,
    from_credentials,
    probe_verify,
    scrub,
)

HELIX_BASE = "https://api.twitch.tv/helix"
TOKEN_URL = "https://id.twitch.tv/oauth2/token"


class TwitchAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("TWITCH_CLIENT_ID", "")
        self.client_secret = client_secret or os.environ.get("TWITCH_CLIENT_SECRET", "")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=HELIX_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "twitch.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "twitch.get_me": self._get_me,
            "twitch.search_channels": self._search_channels,
            "twitch.search_categories": self._search_categories,
            "twitch.list_followed_channels": self._list_followed_channels,
            "twitch.list_followed_streams": self._list_followed_streams,
            "twitch.get_channel_info": self._get_channel_info,
            "twitch.update_channel_info": self._update_channel_info,
            "twitch.get_stream": self._get_stream,
            "twitch.send_chat_message": self._send_chat_message,
            "twitch.get_chatters": self._get_chatters,
            "twitch.list_clips": self._list_clips,
            "twitch.create_clip": self._create_clip,
            "twitch.list_videos": self._list_videos,
            "twitch.create_poll": self._create_poll,
            "twitch.end_poll": self._end_poll,
            "twitch.create_prediction": self._create_prediction,
            "twitch.end_prediction": self._end_prediction,
            "twitch.list_subscribers": self._list_subscribers,
            "twitch.send_shoutout": self._send_shoutout,
            "twitch.get_users": self._get_users,
            "twitch.list_top_streams": self._list_top_streams,
            "twitch.list_top_games": self._list_top_games,
            "twitch.get_games": self._get_games,
            "twitch.get_videos": self._get_videos,
            "twitch.get_channel_emotes": self._get_channel_emotes,
            "twitch.get_global_emotes": self._get_global_emotes,
            "twitch.get_chat_badges": self._get_chat_badges,
            "twitch.get_cheermotes": self._get_cheermotes,
            "twitch.get_bits_leaderboard": self._get_bits_leaderboard,
            "twitch.list_channel_followers": self._list_channel_followers,
            "twitch.get_stream_schedule": self._get_stream_schedule,
            "twitch.update_stream_schedule": self._update_stream_schedule,
            "twitch.get_channel_goals": self._get_channel_goals,
            "twitch.get_hype_train_events": self._get_hype_train_events,
            "twitch.start_raid": self._start_raid,
            "twitch.cancel_raid": self._cancel_raid,
            "twitch.ban_user": self._ban_user,
            "twitch.unban_user": self._unban_user,
            "twitch.delete_chat_message": self._delete_chat_message,
            "twitch.update_chat_settings": self._update_chat_settings,
            "twitch.check_automod_status": self._check_automod_status,
            "twitch.manage_held_automod_message": self._manage_held_automod_message,
            "twitch.get_automod_settings": self._get_automod_settings,
            "twitch.update_automod_settings": self._update_automod_settings,
            "twitch.list_banned_users": self._list_banned_users,
            "twitch.list_unban_requests": self._list_unban_requests,
            "twitch.resolve_unban_request": self._resolve_unban_request,
            "twitch.list_blocked_terms": self._list_blocked_terms,
            "twitch.add_blocked_term": self._add_blocked_term,
            "twitch.remove_blocked_term": self._remove_blocked_term,
            "twitch.list_moderated_channels": self._list_moderated_channels,
            "twitch.list_moderators": self._list_moderators,
            "twitch.add_moderator": self._add_moderator,
            "twitch.remove_moderator": self._remove_moderator,
            "twitch.list_vips": self._list_vips,
            "twitch.add_vip": self._add_vip,
            "twitch.remove_vip": self._remove_vip,
            "twitch.get_shield_mode_status": self._get_shield_mode_status,
            "twitch.update_shield_mode_status": self._update_shield_mode_status,
            "twitch.warn_chat_user": self._warn_chat_user,
            "twitch.add_suspicious_user": self._add_suspicious_user,
            "twitch.remove_suspicious_user": self._remove_suspicious_user,
            "twitch.get_emote_sets": self._get_emote_sets,
            "twitch.list_user_emotes": self._list_user_emotes,
            "twitch.get_chat_settings": self._get_chat_settings,
            "twitch.get_shared_chat_session": self._get_shared_chat_session,
            "twitch.send_chat_announcement": self._send_chat_announcement,
            "twitch.get_pinned_chat_message": self._get_pinned_chat_message,
            "twitch.pin_chat_message": self._pin_chat_message,
            "twitch.update_pinned_chat_message": self._update_pinned_chat_message,
            "twitch.unpin_chat_message": self._unpin_chat_message,
            "twitch.get_user_chat_colors": self._get_user_chat_colors,
            "twitch.update_chat_color": self._update_chat_color,
            "twitch.list_custom_rewards": self._list_custom_rewards,
            "twitch.create_custom_reward": self._create_custom_reward,
            "twitch.update_custom_reward": self._update_custom_reward,
            "twitch.delete_custom_reward": self._delete_custom_reward,
            "twitch.list_custom_reward_redemptions": self._list_custom_reward_redemptions,
            "twitch.update_redemption_status": self._update_redemption_status,
            "twitch.list_channel_editors": self._list_channel_editors,
            "twitch.get_ad_schedule": self._get_ad_schedule,
            "twitch.start_commercial": self._start_commercial,
            "twitch.snooze_next_ad": self._snooze_next_ad,
            "twitch.get_extension_analytics": self._get_extension_analytics,
            "twitch.get_game_analytics": self._get_game_analytics,
            "twitch.get_charity_campaign": self._get_charity_campaign,
            "twitch.list_charity_donations": self._list_charity_donations,
            "twitch.list_custom_power_ups": self._list_custom_power_ups,
            "twitch.get_hype_train_status": self._get_hype_train_status,
            "twitch.get_clips": self._get_clips,
            "twitch.create_clip_from_vod": self._create_clip_from_vod,
            "twitch.get_clip_downloads": self._get_clip_downloads,
            "twitch.delete_videos": self._delete_videos,
            "twitch.create_stream_marker": self._create_stream_marker,
            "twitch.list_stream_markers": self._list_stream_markers,
            "twitch.get_schedule_icalendar": self._get_schedule_icalendar,
            "twitch.create_schedule_segment": self._create_schedule_segment,
            "twitch.update_schedule_segment": self._update_schedule_segment,
            "twitch.delete_schedule_segment": self._delete_schedule_segment,
            "twitch.list_polls": self._list_polls,
            "twitch.list_predictions": self._list_predictions,
            "twitch.check_user_subscription": self._check_user_subscription,
            "twitch.update_user_description": self._update_user_description,
            "twitch.list_blocked_users": self._list_blocked_users,
            "twitch.block_user": self._block_user,
            "twitch.unblock_user": self._unblock_user,
            "twitch.list_user_extensions": self._list_user_extensions,
            "twitch.get_user_active_extensions": self._get_user_active_extensions,
            "twitch.update_user_extensions": self._update_user_extensions,
            "twitch.send_whisper": self._send_whisper,
            "twitch.list_channel_teams": self._list_channel_teams,
            "twitch.get_team": self._get_team,
            "twitch.list_content_classification_labels": self._list_content_classification_labels,
            "twitch.list_extension_live_channels": self._list_extension_live_channels,
            "twitch.get_released_extension": self._get_released_extension,
            "twitch.list_game_videos": self._list_game_videos,
            "twitch.get_guest_star_settings": self._get_guest_star_settings,
            "twitch.update_guest_star_settings": self._update_guest_star_settings,
            "twitch.get_guest_star_session": self._get_guest_star_session,
            "twitch.create_guest_star_session": self._create_guest_star_session,
            "twitch.end_guest_star_session": self._end_guest_star_session,
            "twitch.list_guest_star_invites": self._list_guest_star_invites,
            "twitch.send_guest_star_invite": self._send_guest_star_invite,
            "twitch.delete_guest_star_invite": self._delete_guest_star_invite,
            "twitch.assign_guest_star_slot": self._assign_guest_star_slot,
            "twitch.update_guest_star_slot": self._update_guest_star_slot,
            "twitch.delete_guest_star_slot": self._delete_guest_star_slot,
            "twitch.update_guest_star_slot_settings": self._update_guest_star_slot_settings,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Auth plumbing --------------------------------------------------------

    def _oauth(self, credentials: dict) -> OAuth2Client:
        if not credentials.get("access_token"):
            raise ExecutionError(
                BAD_REQUEST, "missing credentials: provide access_token"
            )
        if not self.client_id:
            raise ExecutionError(
                BAD_REQUEST,
                "TWITCH_CLIENT_ID env var not configured — required for Helix",
            )
        return OAuth2Client(
            from_credentials(credentials),
            token_endpoint=TOKEN_URL,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        """Return ``(client, headers)``. Headers include bearer + Client-Id."""
        oauth = self._oauth(credentials)
        headers = {
            **oauth.auth_header(),
            "Client-Id": self.client_id,
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    def _me_id(self, http: HTTPClient, headers: dict) -> str:
        """Resolve the signed-in user's ``id`` via ``GET /users``."""
        payload = http.get_json("/users", headers=headers)
        data = payload.get("data") or []
        if not data:
            raise ExecutionError(BAD_REQUEST, "could not resolve signed-in user")
        return data[0]["id"]

    # -- Identity -------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/users", headers=headers)
        data = payload.get("data") or []
        return {"user": data[0] if data else None}

    # -- Search ---------------------------------------------------------------

    def _search_channels(self, params: dict, credentials: dict) -> dict:
        query_str = _required(params, "query")
        http, headers = self._http(credentials)
        query: dict[str, str] = {"query": str(query_str)}
        query["first"] = str(_clamp(params.get("first", 20), 1, 100))
        if params.get("live_only") is not None:
            query["live_only"] = "true" if params["live_only"] else "false"
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/search/channels", params=query, headers=headers)
        return {
            "channels": [
                {
                    "id": c.get("id"),
                    "broadcaster_login": c.get("broadcaster_login"),
                    "display_name": c.get("display_name"),
                    "is_live": c.get("is_live"),
                    "game_id": c.get("game_id"),
                    "game_name": c.get("game_name"),
                    "thumbnail_url": c.get("thumbnail_url"),
                    "started_at": c.get("started_at"),
                    "tags": c.get("tags"),
                }
                for c in payload.get("data") or []
            ],
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    def _search_categories(self, params: dict, credentials: dict) -> dict:
        query_str = _required(params, "query")
        http, headers = self._http(credentials)
        query = {
            "query": str(query_str),
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/search/categories", params=query, headers=headers)
        return {"categories": payload.get("data") or [], "cursor": _cursor(payload)}

    # -- Follows --------------------------------------------------------------

    def _list_followed_channels(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "user_id": me,
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("broadcaster_id"):
            query["broadcaster_id"] = str(params["broadcaster_id"])
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/channels/followed", params=query, headers=headers)
        return {
            "follows": payload.get("data") or [],
            "total": payload.get("total"),
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    def _list_followed_streams(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "user_id": me,
            "first": str(_clamp(params.get("first", 100), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/streams/followed", params=query, headers=headers)
        return {
            "streams": payload.get("data") or [],
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    # -- Channel info ---------------------------------------------------------

    def _get_channel_info(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/channels",
            params={"broadcaster_id": str(broadcaster_id)},
            headers=headers,
        )
        data = payload.get("data") or []
        return {"channel": data[0] if data else None}

    def _update_channel_info(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        for src in (
            "title",
            "game_id",
            "broadcaster_language",
            "tags",
            "content_classification_labels",
            "is_branded_content",
            "delay",
        ):
            if params.get(src) is not None:
                body[src] = params[src]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_channel_info requires at least one field to update"
            )
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.patch(
            "/channels",
            params={"broadcaster_id": me},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"ok": True}

    # -- Streams --------------------------------------------------------------

    def _get_stream(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id")
        user_login = params.get("user_login")
        if not user_id and not user_login:
            raise ExecutionError(
                BAD_REQUEST, "get_stream requires user_id or user_login"
            )
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if user_id:
            query["user_id"] = str(user_id)
        if user_login:
            query["user_login"] = str(user_login)
        payload = http.get_json("/streams", params=query, headers=headers)
        data = payload.get("data") or []
        return {"stream": data[0] if data else None}

    # -- Chat -----------------------------------------------------------------

    def _send_chat_message(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        message = _required(params, "message")
        http, headers = self._http(credentials)
        sender_id = self._me_id(http, headers)
        body: dict[str, Any] = {
            "broadcaster_id": str(broadcaster_id),
            "sender_id": sender_id,
            "message": str(message),
        }
        if params.get("reply_parent_message_id"):
            body["reply_parent_message_id"] = str(params["reply_parent_message_id"])
        resp = http.post(
            "/chat/messages",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {
            "message_id": data.get("message_id"),
            "is_sent": data.get("is_sent"),
            "drop_reason": data.get("drop_reason"),
        }

    def _get_chatters(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        moderator_id = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": str(broadcaster_id),
            "moderator_id": moderator_id,
            "first": str(_clamp(params.get("first", 100), 1, 1000)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/chat/chatters", params=query, headers=headers)
        return {
            "chatters": payload.get("data") or [],
            "total": payload.get("total"),
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    # -- Clips / VODs ---------------------------------------------------------

    def _list_clips(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = params.get("broadcaster_id")
        game_id = params.get("game_id")
        if not broadcaster_id and not game_id:
            raise ExecutionError(
                BAD_REQUEST, "list_clips requires broadcaster_id or game_id"
            )
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if broadcaster_id:
            query["broadcaster_id"] = str(broadcaster_id)
        if game_id:
            query["game_id"] = str(game_id)
        if params.get("started_at"):
            query["started_at"] = str(params["started_at"])
        if params.get("ended_at"):
            query["ended_at"] = str(params["ended_at"])
        if params.get("is_featured") is not None:
            query["is_featured"] = _bool(params["is_featured"])
        if params.get("after"):
            query["after"] = str(params["after"])
        if params.get("before"):
            query["before"] = str(params["before"])
        payload = http.get_json("/clips", params=query, headers=headers)
        return {
            "clips": payload.get("data") or [],
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    def _create_clip(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {"broadcaster_id": str(broadcaster_id)}
        if params.get("title"):
            query["title"] = str(params["title"])
        if params.get("duration") is not None:
            query["duration"] = str(float(params["duration"]))
        resp = http.post(
            "/clips",
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {"id": data.get("id"), "edit_url": data.get("edit_url")}

    def _list_videos(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "user_id": str(user_id),
            "first": str(_clamp(params.get("first", 20), 1, 100)),
            "type": str(params.get("type") or "archive"),
            "sort": str(params.get("sort") or "time"),
        }
        if params.get("period"):
            query["period"] = str(params["period"])
        if params.get("after"):
            query["after"] = str(params["after"])
        if params.get("before"):
            query["before"] = str(params["before"])
        payload = http.get_json("/videos", params=query, headers=headers)
        return {
            "videos": payload.get("data") or [],
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    def _list_game_videos(self, params: dict, credentials: dict) -> dict:
        game_id = _required(params, "game_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "game_id": str(game_id),
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        for name in ("language", "period", "sort", "type", "after", "before"):
            if params.get(name):
                query[name] = str(params[name])
        payload = http.get_json("/videos", params=query, headers=headers)
        return {"videos": payload.get("data") or [], "cursor": _cursor(payload)}

    # -- Polls ----------------------------------------------------------------

    def _create_poll(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        choices = _required(params, "choices")
        duration = _required(params, "duration")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        body: dict[str, Any] = {
            "broadcaster_id": me,
            "title": str(title),
            "choices": [{"title": c["title"]} for c in choices],
            "duration": int(duration),
        }
        if params.get("channel_points_voting_enabled") is not None:
            body["channel_points_voting_enabled"] = bool(
                params["channel_points_voting_enabled"]
            )
        if params.get("channel_points_per_vote") is not None:
            body["channel_points_per_vote"] = int(params["channel_points_per_vote"])
        resp = http.post(
            "/polls",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {
            "id": data.get("id"),
            "status": data.get("status"),
            "started_at": data.get("started_at"),
        }

    def _end_poll(self, params: dict, credentials: dict) -> dict:
        poll_id = _required(params, "id")
        status = _required(params, "status")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        body = {
            "broadcaster_id": me,
            "id": str(poll_id),
            "status": str(status),
        }
        resp = http.patch(
            "/polls",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {
            "id": data.get("id"),
            "status": data.get("status"),
            "choices": data.get("choices") or [],
        }

    # -- Predictions ----------------------------------------------------------

    def _create_prediction(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        outcomes = _required(params, "outcomes")
        prediction_window = _required(params, "prediction_window")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        body: dict[str, Any] = {
            "broadcaster_id": me,
            "title": str(title),
            "outcomes": [{"title": o["title"]} for o in outcomes],
            "prediction_window": int(prediction_window),
        }
        resp = http.post(
            "/predictions",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {
            "id": data.get("id"),
            "status": data.get("status"),
            "outcomes": data.get("outcomes") or [],
        }

    def _end_prediction(self, params: dict, credentials: dict) -> dict:
        prediction_id = _required(params, "id")
        status = _required(params, "status")
        if status == "RESOLVED" and not params.get("winning_outcome_id"):
            raise ExecutionError(
                BAD_REQUEST,
                "winning_outcome_id is required when status=RESOLVED",
            )
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        body: dict[str, Any] = {
            "broadcaster_id": me,
            "id": str(prediction_id),
            "status": str(status),
        }
        if params.get("winning_outcome_id"):
            body["winning_outcome_id"] = str(params["winning_outcome_id"])
        resp = http.patch(
            "/predictions",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {"id": data.get("id"), "status": data.get("status")}

    # -- Subscribers ----------------------------------------------------------

    def _list_subscribers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": me,
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("user_id"):
            query["user_id"] = str(params["user_id"])
        if params.get("after"):
            query["after"] = str(params["after"])
        if params.get("before"):
            query["before"] = str(params["before"])
        payload = http.get_json("/subscriptions", params=query, headers=headers)
        return {
            "subscribers": payload.get("data") or [],
            "total": payload.get("total"),
            "points": payload.get("points"),
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    # -- Users / games / videos lookups --------------------------------------

    def _get_users(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = []
        for uid in params.get("ids") or []:
            query.append(("id", str(uid)))
        for login in params.get("logins") or []:
            query.append(("login", str(login)))
        payload = http.get_json("/users", params=query, headers=headers)
        return {"users": payload.get("data") or []}

    def _list_top_streams(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("first", str(_clamp(params.get("first", 20), 1, 100))),
            ("type", str(params.get("type") or "live")),
        ]
        if params.get("game_id"):
            query.append(("game_id", str(params["game_id"])))
        for lang in params.get("language") or []:
            query.append(("language", str(lang)))
        for uid in params.get("user_ids") or []:
            query.append(("user_id", str(uid)))
        for login in params.get("user_logins") or []:
            query.append(("user_login", str(login)))
        if params.get("after"):
            query.append(("after", str(params["after"])))
        if params.get("before"):
            query.append(("before", str(params["before"])))
        payload = http.get_json("/streams", params=query, headers=headers)
        return {
            "streams": payload.get("data") or [],
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    def _list_top_games(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        if params.get("before"):
            query["before"] = str(params["before"])
        payload = http.get_json("/games/top", params=query, headers=headers)
        return {
            "games": payload.get("data") or [],
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    def _get_games(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = []
        for gid in params.get("ids") or []:
            query.append(("id", str(gid)))
        for name in params.get("names") or []:
            query.append(("name", str(name)))
        for igdb in params.get("igdb_ids") or []:
            query.append(("igdb_id", str(igdb)))
        if not query:
            raise ExecutionError(
                BAD_REQUEST,
                "get_games requires at least one of: ids, names, igdb_ids",
            )
        payload = http.get_json("/games", params=query, headers=headers)
        return {"games": payload.get("data") or []}

    def _get_videos(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "get_videos requires ids")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [("id", str(vid)) for vid in ids]
        payload = http.get_json("/videos", params=query, headers=headers)
        return {"videos": payload.get("data") or []}

    # -- Emotes / badges / cheermotes ----------------------------------------

    def _get_channel_emotes(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/chat/emotes",
            params={"broadcaster_id": str(broadcaster_id)},
            headers=headers,
        )
        return {"emotes": payload.get("data") or []}

    def _get_global_emotes(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/chat/emotes/global", headers=headers)
        return {"emotes": payload.get("data") or []}

    def _get_chat_badges(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        if params.get("broadcaster_id"):
            payload = http.get_json(
                "/chat/badges",
                params={"broadcaster_id": str(params["broadcaster_id"])},
                headers=headers,
            )
        else:
            payload = http.get_json("/chat/badges/global", headers=headers)
        return {"badge_sets": payload.get("data") or []}

    def _get_cheermotes(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("broadcaster_id"):
            query["broadcaster_id"] = str(params["broadcaster_id"])
        payload = http.get_json("/bits/cheermotes", params=query, headers=headers)
        return {"cheermotes": payload.get("data") or []}

    # -- Bits / followers / schedule -----------------------------------------

    def _get_bits_leaderboard(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "count": str(_clamp(params.get("count", 10), 1, 100)),
            "period": str(params.get("period") or "all"),
        }
        if params.get("started_at"):
            query["started_at"] = str(params["started_at"])
        if params.get("user_id"):
            query["user_id"] = str(params["user_id"])
        payload = http.get_json("/bits/leaderboard", params=query, headers=headers)
        return {
            "leaders": payload.get("data") or [],
            "total": payload.get("total"),
            "date_range": payload.get("date_range"),
        }

    def _list_channel_followers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": me,
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("user_id"):
            query["user_id"] = str(params["user_id"])
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/channels/followers", params=query, headers=headers)
        return {
            "followers": payload.get("data") or [],
            "total": payload.get("total"),
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    def _get_stream_schedule(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("broadcaster_id", str(broadcaster_id)),
            ("first", str(_clamp(params.get("first", 20), 1, 25))),
        ]
        for sid in params.get("id") or []:
            query.append(("id", str(sid)))
        if params.get("start_time"):
            query.append(("start_time", str(params["start_time"])))
        if params.get("after"):
            query.append(("after", str(params["after"])))
        payload = http.get_json("/schedule", params=query, headers=headers)
        return {
            "schedule": payload.get("data") or {},
            "cursor": (payload.get("pagination") or {}).get("cursor"),
        }

    def _update_stream_schedule(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        for src in (
            "is_vacation_enabled",
            "vacation_start_time",
            "vacation_end_time",
            "timezone",
        ):
            if params.get(src) is not None:
                body[src] = params[src]
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_stream_schedule requires at least one field to update",
            )
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.patch(
            "/schedule/settings",
            params={"broadcaster_id": me},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"ok": True}

    def _get_channel_goals(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/goals", params={"broadcaster_id": me}, headers=headers
        )
        return {"goals": payload.get("data") or []}

    def _get_hype_train_events(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": me,
            "first": str(_clamp(params.get("first", 1), 1, 100)),
        }
        if params.get("id"):
            query["id"] = str(params["id"])
        payload = http.get_json("/hypetrain/events", params=query, headers=headers)
        return {"events": payload.get("data") or []}

    # -- Raids ----------------------------------------------------------------

    def _start_raid(self, params: dict, credentials: dict) -> dict:
        to_broadcaster_id = _required(params, "to_broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/raids",
            params={
                "from_broadcaster_id": me,
                "to_broadcaster_id": str(to_broadcaster_id),
            },
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {
            "created_at": data.get("created_at"),
            "is_mature": data.get("is_mature"),
        }

    def _cancel_raid(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.delete(
            "/raids",
            params={"broadcaster_id": me},
            headers=headers,
        )
        return {"ok": True}

    # -- Moderation -----------------------------------------------------------

    def _ban_user(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        body_data: dict[str, Any] = {"user_id": str(user_id)}
        if params.get("duration") is not None:
            body_data["duration"] = int(params["duration"])
        if params.get("reason"):
            body_data["reason"] = str(params["reason"])
        resp = http.post(
            "/moderation/bans",
            params={
                "broadcaster_id": str(broadcaster_id),
                "moderator_id": me,
            },
            json={"data": body_data},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {
            "broadcaster_id": data.get("broadcaster_id"),
            "moderator_id": data.get("moderator_id"),
            "user_id": data.get("user_id"),
            "created_at": data.get("created_at"),
            "end_time": data.get("end_time"),
        }

    def _unban_user(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.delete(
            "/moderation/bans",
            params={
                "broadcaster_id": str(broadcaster_id),
                "moderator_id": me,
                "user_id": str(user_id),
            },
            headers=headers,
        )
        return {"ok": True}

    def _delete_chat_message(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": str(broadcaster_id),
            "moderator_id": me,
        }
        if params.get("message_id"):
            query["message_id"] = str(params["message_id"])
        http.delete(
            "/moderation/chat",
            params=query,
            headers=headers,
        )
        return {"ok": True}

    def _update_chat_settings(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        body: dict[str, Any] = {}
        for src in (
            "slow_mode",
            "slow_mode_wait_time",
            "follower_mode",
            "follower_mode_duration",
            "subscriber_mode",
            "emote_mode",
            "unique_chat_mode",
            "non_moderator_chat_delay",
            "non_moderator_chat_delay_duration",
        ):
            if params.get(src) is not None:
                body[src] = params[src]
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.patch(
            "/chat/settings",
            params={
                "broadcaster_id": str(broadcaster_id),
                "moderator_id": me,
            },
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {"settings": data}

    # -- Shoutout -------------------------------------------------------------

    def _send_shoutout(self, params: dict, credentials: dict) -> dict:
        to_broadcaster_id = _required(params, "to_broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query = {
            "from_broadcaster_id": me,
            "to_broadcaster_id": str(to_broadcaster_id),
            "moderator_id": me,
        }
        http.post(
            "/chat/shoutouts",
            params=query,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"ok": True}

    # -- Moderation: AutoMod --------------------------------------------------

    def _check_automod_status(self, params: dict, credentials: dict) -> dict:
        messages = _required(params, "messages")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/moderation/enforcements/status",
            params={"broadcaster_id": me},
            json={
                "data": [
                    {"msg_id": str(m["msg_id"]), "msg_text": str(m["msg_text"])}
                    for m in messages
                ]
            },
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"results": resp.get("data") or []}

    def _manage_held_automod_message(self, params: dict, credentials: dict) -> dict:
        msg_id = _required(params, "msg_id")
        action = _required(params, "action")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.post(
            "/moderation/automod/message",
            json={"user_id": me, "msg_id": str(msg_id), "action": str(action)},
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"ok": True}

    def _get_automod_settings(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/moderation/automod/settings",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            headers=headers,
        )
        data = payload.get("data") or []
        return {"settings": data[0] if data else None}

    def _update_automod_settings(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        body = {k: int(params[k]) for k in _AUTOMOD_FIELDS if params.get(k) is not None}
        if params.get("overall_level") is not None:
            if body:
                raise ExecutionError(
                    BAD_REQUEST,
                    "send overall_level or individual AutoMod settings, not both",
                )
            body = {"overall_level": int(params["overall_level"])}
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_automod_settings requires overall_level or individual settings",
            )
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.put(
            "/moderation/automod/settings",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = resp.get("data") or []
        return {"settings": data[0] if data else None}

    # -- Moderation: bans, unban requests, blocked terms ----------------------

    def _list_banned_users(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: list[tuple[str, str]] = [
            ("broadcaster_id", me),
            ("first", str(_clamp(params.get("first", 20), 1, 100))),
        ]
        for uid in params.get("user_ids") or []:
            query.append(("user_id", str(uid)))
        if params.get("after"):
            query.append(("after", str(params["after"])))
        if params.get("before"):
            query.append(("before", str(params["before"])))
        payload = http.get_json("/moderation/banned", params=query, headers=headers)
        return {"banned_users": payload.get("data") or [], "cursor": _cursor(payload)}

    def _list_unban_requests(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        status = _required(params, "status")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": str(broadcaster_id),
            "moderator_id": me,
            "status": str(status),
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("user_id"):
            query["user_id"] = str(params["user_id"])
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json(
            "/moderation/unban_requests", params=query, headers=headers
        )
        return {
            "unban_requests": payload.get("data") or [],
            "cursor": _cursor(payload),
        }

    def _resolve_unban_request(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        request_id = _required(params, "unban_request_id")
        status = _required(params, "status")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": str(broadcaster_id),
            "moderator_id": me,
            "unban_request_id": str(request_id),
            "status": str(status),
        }
        if params.get("resolution_text"):
            query["resolution_text"] = str(params["resolution_text"])
        resp = http.patch(
            "/moderation/unban_requests", params=query, headers=headers
        ).json()
        data = resp.get("data") or []
        return {"unban_request": data[0] if data else None}

    def _list_blocked_terms(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": str(broadcaster_id),
            "moderator_id": me,
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json(
            "/moderation/blocked_terms", params=query, headers=headers
        )
        return {"blocked_terms": payload.get("data") or [], "cursor": _cursor(payload)}

    def _add_blocked_term(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        text = _required(params, "text")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/moderation/blocked_terms",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            json={"text": str(text)},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = resp.get("data") or []
        return {"blocked_term": data[0] if data else None}

    def _remove_blocked_term(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        term_id = _required(params, "id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.delete(
            "/moderation/blocked_terms",
            params={
                "broadcaster_id": str(broadcaster_id),
                "moderator_id": me,
                "id": str(term_id),
            },
            headers=headers,
        )
        return {"ok": True}

    # -- Moderation: moderators, VIPs -----------------------------------------

    def _list_moderated_channels(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "user_id": me,
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/moderation/channels", params=query, headers=headers)
        return {"channels": payload.get("data") or [], "cursor": _cursor(payload)}

    def _list_moderators(self, params: dict, credentials: dict) -> dict:
        return self._list_channel_roles(
            "/moderation/moderators", "moderators", params, credentials
        )

    def _list_vips(self, params: dict, credentials: dict) -> dict:
        return self._list_channel_roles("/channels/vips", "vips", params, credentials)

    def _list_channel_roles(
        self, path: str, key: str, params: dict, credentials: dict
    ) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: list[tuple[str, str]] = [
            ("broadcaster_id", me),
            ("first", str(_clamp(params.get("first", 20), 1, 100))),
        ]
        for uid in params.get("user_ids") or []:
            query.append(("user_id", str(uid)))
        if params.get("after"):
            query.append(("after", str(params["after"])))
        payload = http.get_json(path, params=query, headers=headers)
        return {key: payload.get("data") or [], "cursor": _cursor(payload)}

    def _add_moderator(self, params: dict, credentials: dict) -> dict:
        return self._channel_role_call(
            "POST", "/moderation/moderators", params, credentials
        )

    def _remove_moderator(self, params: dict, credentials: dict) -> dict:
        return self._channel_role_call(
            "DELETE", "/moderation/moderators", params, credentials
        )

    def _add_vip(self, params: dict, credentials: dict) -> dict:
        return self._channel_role_call("POST", "/channels/vips", params, credentials)

    def _remove_vip(self, params: dict, credentials: dict) -> dict:
        return self._channel_role_call("DELETE", "/channels/vips", params, credentials)

    def _channel_role_call(
        self, method: str, path: str, params: dict, credentials: dict
    ) -> dict:
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.request(
            method,
            path,
            params={"broadcaster_id": me, "user_id": str(user_id)},
            headers=headers,
        )
        return {"ok": True}

    # -- Moderation: shield mode, warnings, suspicious users ------------------

    def _get_shield_mode_status(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/moderation/shield_mode",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            headers=headers,
        )
        data = payload.get("data") or []
        return {"shield_mode": data[0] if data else None}

    def _update_shield_mode_status(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        if params.get("is_active") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: is_active")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.put(
            "/moderation/shield_mode",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            json={"is_active": bool(params["is_active"])},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = resp.get("data") or []
        return {"shield_mode": data[0] if data else None}

    def _warn_chat_user(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        user_id = _required(params, "user_id")
        reason = _required(params, "reason")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/moderation/warnings",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            json={"data": {"user_id": str(user_id), "reason": str(reason)}},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = resp.get("data") or []
        return {"warning": data[0] if data else None}

    def _add_suspicious_user(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        user_id = _required(params, "user_id")
        status = _required(params, "status")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/moderation/suspicious_users",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            json={"user_id": str(user_id), "status": str(status)},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = resp.get("data") or []
        return {"suspicious_user": data[0] if data else None}

    def _remove_suspicious_user(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.delete(
            "/moderation/suspicious_users",
            params={
                "broadcaster_id": str(broadcaster_id),
                "moderator_id": me,
                "user_id": str(user_id),
            },
            headers=headers,
        ).json()
        data = resp.get("data") or []
        return {"suspicious_user": data[0] if data else None}

    # -- Chat: emotes, settings, shared chat ----------------------------------

    def _get_emote_sets(self, params: dict, credentials: dict) -> dict:
        set_ids = params.get("emote_set_ids") or []
        if not set_ids:
            raise ExecutionError(BAD_REQUEST, "get_emote_sets requires emote_set_ids")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/chat/emotes/set",
            params=[("emote_set_id", str(sid)) for sid in set_ids],
            headers=headers,
        )
        return {
            "emotes": payload.get("data") or [],
            "template": payload.get("template"),
        }

    def _list_user_emotes(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {"user_id": me}
        if params.get("broadcaster_id"):
            query["broadcaster_id"] = str(params["broadcaster_id"])
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/chat/emotes/user", params=query, headers=headers)
        return {
            "emotes": payload.get("data") or [],
            "template": payload.get("template"),
            "cursor": _cursor(payload),
        }

    def _get_chat_settings(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {"broadcaster_id": str(broadcaster_id)}
        if params.get("as_moderator"):
            query["moderator_id"] = self._me_id(http, headers)
        payload = http.get_json("/chat/settings", params=query, headers=headers)
        data = payload.get("data") or []
        return {"settings": data[0] if data else None}

    def _get_shared_chat_session(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/shared_chat/session",
            params={"broadcaster_id": str(broadcaster_id)},
            headers=headers,
        )
        data = payload.get("data") or []
        return {"session": data[0] if data else None}

    # -- Chat: announcements, pins, colors ------------------------------------

    def _send_chat_announcement(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        message = _required(params, "message")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        body: dict[str, Any] = {"message": str(message)}
        if params.get("color"):
            body["color"] = str(params["color"])
        http.post(
            "/chat/announcements",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"ok": True}

    def _get_pinned_chat_message(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/chat/pins",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            headers=headers,
        )
        data = payload.get("data") or []
        return {"pinned_message": data[0] if data else None}

    def _pin_chat_message(self, params: dict, credentials: dict) -> dict:
        return self._pin_call("PUT", params, credentials)

    def _update_pinned_chat_message(self, params: dict, credentials: dict) -> dict:
        return self._pin_call("PATCH", params, credentials)

    def _unpin_chat_message(self, params: dict, credentials: dict) -> dict:
        return self._pin_call("DELETE", params, credentials)

    def _pin_call(self, method: str, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        message_id = _required(params, "message_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": str(broadcaster_id),
            "moderator_id": me,
            "message_id": str(message_id),
        }
        if method != "DELETE" and params.get("duration_seconds") is not None:
            query["duration_seconds"] = str(
                _clamp(params["duration_seconds"], 30, 1800)
            )
        http.request(method, "/chat/pins", params=query, headers=headers)
        return {"ok": True}

    def _get_user_chat_colors(self, params: dict, credentials: dict) -> dict:
        user_ids = params.get("user_ids") or []
        if not user_ids:
            raise ExecutionError(BAD_REQUEST, "get_user_chat_colors requires user_ids")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/chat/color",
            params=[("user_id", str(uid)) for uid in user_ids],
            headers=headers,
        )
        return {"colors": payload.get("data") or []}

    def _update_chat_color(self, params: dict, credentials: dict) -> dict:
        color = _required(params, "color")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.put(
            "/chat/color",
            params={"user_id": me, "color": str(color)},
            headers=headers,
        )
        return {"ok": True}

    # -- Channel Points -------------------------------------------------------

    def _list_custom_rewards(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: list[tuple[str, str]] = [("broadcaster_id", me)]
        for rid in params.get("ids") or []:
            query.append(("id", str(rid)))
        if params.get("only_manageable_rewards") is not None:
            query.append(
                ("only_manageable_rewards", _bool(params["only_manageable_rewards"]))
            )
        payload = http.get_json(
            "/channel_points/custom_rewards", params=query, headers=headers
        )
        return {"rewards": payload.get("data") or []}

    def _create_custom_reward(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        cost = _required(params, "cost")
        body: dict[str, Any] = {"title": str(title), "cost": int(cost)}
        body.update(_reward_fields(params))
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/channel_points/custom_rewards",
            params={"broadcaster_id": me},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = resp.get("data") or []
        return {"reward": data[0] if data else None}

    def _update_custom_reward(self, params: dict, credentials: dict) -> dict:
        reward_id = _required(params, "id")
        body = _reward_fields(params)
        for src, cast in (("title", str), ("cost", int), ("is_paused", bool)):
            if params.get(src) is not None:
                body[src] = cast(params[src])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_custom_reward requires at least one field to update",
            )
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.patch(
            "/channel_points/custom_rewards",
            params={"broadcaster_id": me, "id": str(reward_id)},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = resp.get("data") or []
        return {"reward": data[0] if data else None}

    def _delete_custom_reward(self, params: dict, credentials: dict) -> dict:
        reward_id = _required(params, "id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.delete(
            "/channel_points/custom_rewards",
            params={"broadcaster_id": me, "id": str(reward_id)},
            headers=headers,
        )
        return {"ok": True}

    def _list_custom_reward_redemptions(self, params: dict, credentials: dict) -> dict:
        reward_id = _required(params, "reward_id")
        ids = params.get("ids") or []
        if not ids and not params.get("status"):
            raise ExecutionError(
                BAD_REQUEST, "list_custom_reward_redemptions requires status or ids"
            )
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: list[tuple[str, str]] = [
            ("broadcaster_id", me),
            ("reward_id", str(reward_id)),
            ("first", str(_clamp(params.get("first", 20), 1, 50))),
        ]
        if params.get("status"):
            query.append(("status", str(params["status"])))
        for rid in ids:
            query.append(("id", str(rid)))
        if params.get("sort"):
            query.append(("sort", str(params["sort"])))
        if params.get("after"):
            query.append(("after", str(params["after"])))
        payload = http.get_json(
            "/channel_points/custom_rewards/redemptions", params=query, headers=headers
        )
        return {"redemptions": payload.get("data") or [], "cursor": _cursor(payload)}

    def _update_redemption_status(self, params: dict, credentials: dict) -> dict:
        reward_id = _required(params, "reward_id")
        ids = params.get("ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: ids")
        status = _required(params, "status")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: list[tuple[str, str]] = [
            ("broadcaster_id", me),
            ("reward_id", str(reward_id)),
        ]
        query.extend(("id", str(rid)) for rid in ids)
        resp = http.patch(
            "/channel_points/custom_rewards/redemptions",
            params=query,
            json={"status": str(status)},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"redemptions": resp.get("data") or []}

    # -- Channel editors, ads -------------------------------------------------

    def _list_channel_editors(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/channels/editors", params={"broadcaster_id": me}, headers=headers
        )
        return {"editors": payload.get("data") or []}

    def _get_ad_schedule(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/channels/ads", params={"broadcaster_id": me}, headers=headers
        )
        data = payload.get("data") or []
        return {"ad_schedule": data[0] if data else None}

    def _start_commercial(self, params: dict, credentials: dict) -> dict:
        length = _required(params, "length")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/channels/commercial",
            json={"broadcaster_id": me, "length": _clamp(length, 1, 180)},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {
            "length": data.get("length"),
            "message": data.get("message"),
            "retry_after": data.get("retry_after"),
        }

    def _snooze_next_ad(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/channels/ads/schedule/snooze",
            params={"broadcaster_id": me},
            headers=headers,
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {
            "snooze_count": data.get("snooze_count"),
            "snooze_refresh_at": data.get("snooze_refresh_at"),
            "next_ad_at": data.get("next_ad_at"),
        }

    # -- Analytics ------------------------------------------------------------

    def _get_extension_analytics(self, params: dict, credentials: dict) -> dict:
        return self._analytics(
            "/analytics/extensions", "extension_id", params, credentials
        )

    def _get_game_analytics(self, params: dict, credentials: dict) -> dict:
        return self._analytics("/analytics/games", "game_id", params, credentials)

    def _analytics(
        self, path: str, id_param: str, params: dict, credentials: dict
    ) -> dict:
        if bool(params.get("started_at")) != bool(params.get("ended_at")):
            raise ExecutionError(
                BAD_REQUEST, "started_at and ended_at must be provided together"
            )
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        for src in (id_param, "type", "started_at", "ended_at", "after"):
            if params.get(src):
                query[src] = str(params[src])
        payload = http.get_json(path, params=query, headers=headers)
        return {"reports": payload.get("data") or [], "cursor": _cursor(payload)}

    # -- Charity, Power-ups, Hype Train ---------------------------------------

    def _get_charity_campaign(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/charity/campaigns", params={"broadcaster_id": me}, headers=headers
        )
        data = payload.get("data") or []
        return {"campaign": data[0] if data else None}

    def _list_charity_donations(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": me,
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/charity/donations", params=query, headers=headers)
        return {"donations": payload.get("data") or [], "cursor": _cursor(payload)}

    def _list_custom_power_ups(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: list[tuple[str, str]] = [("broadcaster_id", me)]
        for pid in params.get("ids") or []:
            query.append(("id", str(pid)))
        payload = http.get_json("/bits/custom_power_ups", params=query, headers=headers)
        return {"power_ups": payload.get("data") or []}

    def _get_hype_train_status(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/hypetrain/status", params={"broadcaster_id": me}, headers=headers
        )
        data = (payload.get("data") or [{}])[0]
        return {
            "current": data.get("current"),
            "all_time_high": data.get("all_time_high"),
            "shared_all_time_high": data.get("shared_all_time_high"),
        }

    # -- Clips, videos --------------------------------------------------------

    def _get_clips(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "get_clips requires ids")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/clips", params=[("id", str(cid)) for cid in ids], headers=headers
        )
        return {"clips": payload.get("data") or []}

    def _create_clip_from_vod(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        vod_id = _required(params, "vod_id")
        vod_offset = _required(params, "vod_offset")
        title = _required(params, "title")
        duration = float(params.get("duration") or 30)
        if int(vod_offset) < duration:
            raise ExecutionError(BAD_REQUEST, "vod_offset must be at least duration")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/videos/clips",
            params={
                "editor_id": me,
                "broadcaster_id": str(broadcaster_id),
                "vod_id": str(vod_id),
                "vod_offset": str(int(vod_offset)),
                "duration": str(duration),
                "title": str(title),
            },
            headers=headers,
        ).json()
        data = (resp.get("data") or [{}])[0]
        return {"id": data.get("id"), "edit_url": data.get("edit_url")}

    def _get_clip_downloads(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        clip_ids = params.get("clip_ids") or []
        if not clip_ids:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: clip_ids")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: list[tuple[str, str]] = [
            ("editor_id", me),
            ("broadcaster_id", str(broadcaster_id)),
        ]
        query.extend(("clip_id", str(cid)) for cid in clip_ids)
        payload = http.get_json("/clips/downloads", params=query, headers=headers)
        return {"downloads": payload.get("data") or []}

    def _delete_videos(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: ids")
        http, headers = self._http(credentials)
        resp = http.delete(
            "/videos", params=[("id", str(vid)) for vid in ids], headers=headers
        ).json()
        return {"deleted_ids": resp.get("data") or []}

    # -- Stream markers -------------------------------------------------------

    def _create_stream_marker(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        body: dict[str, Any] = {"user_id": me}
        if params.get("description"):
            body["description"] = str(params["description"])
        resp = http.post(
            "/streams/markers",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        data = resp.get("data") or []
        return {"marker": data[0] if data else None}

    def _list_stream_markers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("video_id"):
            query["video_id"] = str(params["video_id"])
        else:
            query["user_id"] = self._me_id(http, headers)
        if params.get("after"):
            query["after"] = str(params["after"])
        if params.get("before"):
            query["before"] = str(params["before"])
        payload = http.get_json("/streams/markers", params=query, headers=headers)
        return {"markers": payload.get("data") or [], "cursor": _cursor(payload)}

    # -- Schedule segments ----------------------------------------------------

    def _get_schedule_icalendar(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        resp = http.get(
            "/schedule/icalendar",
            params={"broadcaster_id": str(broadcaster_id)},
            headers={**headers, "Accept": "text/calendar"},
        )
        return {"icalendar": resp.text}

    def _create_schedule_segment(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "start_time": str(_required(params, "start_time")),
            "timezone": str(_required(params, "timezone")),
            "duration": str(int(_required(params, "duration"))),
        }
        body.update(_segment_fields(params))
        if params.get("is_recurring") is not None:
            body["is_recurring"] = bool(params["is_recurring"])
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/schedule/segment",
            params={"broadcaster_id": me},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"schedule": resp.get("data") or {}}

    def _update_schedule_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _required(params, "id")
        body = _segment_fields(params)
        for src in ("start_time", "timezone"):
            if params.get(src):
                body[src] = str(params[src])
        if params.get("duration") is not None:
            body["duration"] = str(int(params["duration"]))
        if params.get("is_canceled") is not None:
            body["is_canceled"] = bool(params["is_canceled"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_schedule_segment requires at least one field to update",
            )
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.patch(
            "/schedule/segment",
            params={"broadcaster_id": me, "id": str(segment_id)},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"schedule": resp.get("data") or {}}

    def _delete_schedule_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _required(params, "id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.delete(
            "/schedule/segment",
            params={"broadcaster_id": me, "id": str(segment_id)},
            headers=headers,
        )
        return {"ok": True}

    # -- Polls, predictions, subscriptions ------------------------------------

    def _list_polls(self, params: dict, credentials: dict) -> dict:
        return self._list_own_events("/polls", "polls", 20, params, credentials)

    def _list_predictions(self, params: dict, credentials: dict) -> dict:
        return self._list_own_events(
            "/predictions", "predictions", 25, params, credentials
        )

    def _list_own_events(
        self, path: str, key: str, max_page: int, params: dict, credentials: dict
    ) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: list[tuple[str, str]] = [
            ("broadcaster_id", me),
            ("first", str(_clamp(params.get("first", 20), 1, max_page))),
        ]
        for eid in params.get("ids") or []:
            query.append(("id", str(eid)))
        if params.get("after"):
            query.append(("after", str(params["after"])))
        payload = http.get_json(path, params=query, headers=headers)
        return {key: payload.get("data") or [], "cursor": _cursor(payload)}

    def _check_user_subscription(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.get(
            "/subscriptions/user",
            params={"broadcaster_id": str(broadcaster_id), "user_id": me},
            headers=headers,
            extra_ok_statuses=[404],
        )
        if resp.status_code == 404:
            return {"subscribed": False, "subscription": None}
        data = (resp.json().get("data") or [None])[0]
        return {"subscribed": data is not None, "subscription": data}

    # -- Users: profile, blocks, extensions -----------------------------------

    def _update_user_description(self, params: dict, credentials: dict) -> dict:
        if params.get("description") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: description")
        http, headers = self._http(credentials)
        resp = http.put(
            "/users",
            params={"description": str(params["description"])},
            headers=headers,
        ).json()
        data = resp.get("data") or []
        return {"user": data[0] if data else None}

    def _list_blocked_users(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        query: dict[str, str] = {
            "broadcaster_id": me,
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/users/blocks", params=query, headers=headers)
        return {"blocked_users": payload.get("data") or [], "cursor": _cursor(payload)}

    def _block_user(self, params: dict, credentials: dict) -> dict:
        target = _required(params, "target_user_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {"target_user_id": str(target)}
        for src in ("source_context", "reason"):
            if params.get(src):
                query[src] = str(params[src])
        http.put("/users/blocks", params=query, headers=headers)
        return {"ok": True}

    def _unblock_user(self, params: dict, credentials: dict) -> dict:
        target = _required(params, "target_user_id")
        http, headers = self._http(credentials)
        http.delete(
            "/users/blocks", params={"target_user_id": str(target)}, headers=headers
        )
        return {"ok": True}

    def _list_user_extensions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/users/extensions/list", headers=headers)
        return {"extensions": payload.get("data") or []}

    def _get_user_active_extensions(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("user_id"):
            query["user_id"] = str(params["user_id"])
        payload = http.get_json("/users/extensions", params=query, headers=headers)
        return {"active_extensions": payload.get("data") or {}}

    def _update_user_extensions(self, params: dict, credentials: dict) -> dict:
        data = {
            kind: params[kind]
            for kind in ("panel", "overlay", "component")
            if params.get(kind)
        }
        if not data:
            raise ExecutionError(
                BAD_REQUEST,
                "update_user_extensions requires panel, overlay, or component",
            )
        http, headers = self._http(credentials)
        resp = http.put(
            "/users/extensions",
            json={"data": data},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"active_extensions": resp.get("data") or {}}

    # -- Whispers, teams, content labels, extensions --------------------------

    def _send_whisper(self, params: dict, credentials: dict) -> dict:
        to_user_id = _required(params, "to_user_id")
        message = _required(params, "message")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.post(
            "/whispers",
            params={"from_user_id": me, "to_user_id": str(to_user_id)},
            json={"message": str(message)},
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"ok": True}

    def _list_channel_teams(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/teams/channel",
            params={"broadcaster_id": str(broadcaster_id)},
            headers=headers,
        )
        return {"teams": payload.get("data") or []}

    def _get_team(self, params: dict, credentials: dict) -> dict:
        name = params.get("name")
        team_id = params.get("id")
        if bool(name) == bool(team_id):
            raise ExecutionError(
                BAD_REQUEST, "get_team requires exactly one of name or id"
            )
        http, headers = self._http(credentials)
        query = {"name": str(name)} if name else {"id": str(team_id)}
        payload = http.get_json("/teams", params=query, headers=headers)
        data = payload.get("data") or []
        return {"team": data[0] if data else None}

    def _list_content_classification_labels(
        self, params: dict, credentials: dict
    ) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("locale"):
            query["locale"] = str(params["locale"])
        payload = http.get_json(
            "/content_classification_labels", params=query, headers=headers
        )
        return {"labels": payload.get("data") or []}

    def _list_extension_live_channels(self, params: dict, credentials: dict) -> dict:
        extension_id = _required(params, "extension_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "extension_id": str(extension_id),
            "first": str(_clamp(params.get("first", 20), 1, 100)),
        }
        if params.get("after"):
            query["after"] = str(params["after"])
        payload = http.get_json("/extensions/live", params=query, headers=headers)
        return {"channels": payload.get("data") or [], "cursor": _cursor(payload)}

    def _get_released_extension(self, params: dict, credentials: dict) -> dict:
        extension_id = _required(params, "extension_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {"extension_id": str(extension_id)}
        if params.get("extension_version"):
            query["extension_version"] = str(params["extension_version"])
        payload = http.get_json("/extensions/released", params=query, headers=headers)
        data = payload.get("data") or []
        return {"extension": data[0] if data else None}

    # -- Guest Star -----------------------------------------------------------

    def _get_guest_star_settings(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/guest_star/channel_settings",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            headers=headers,
        )
        data = payload.get("data") or []
        # browser_source_token: credential for the channel's browser source URLs
        return {
            "settings": scrub.drop(data[0], ["browser_source_token"]) if data else None
        }

    def _update_guest_star_settings(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        for name, cast in (
            ("is_moderator_send_live_enabled", bool),
            ("slot_count", int),
            ("is_browser_source_audio_enabled", bool),
            ("group_layout", str),
            ("regenerate_browser_sources", bool),
        ):
            if params.get(name) is not None:
                body[name] = cast(params[name])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_guest_star_settings requires at least one field to update",
            )
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        http.put(
            "/guest_star/channel_settings",
            params={"broadcaster_id": me},
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"ok": True}

    def _get_guest_star_session(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/guest_star/session",
            params={"broadcaster_id": str(broadcaster_id), "moderator_id": me},
            headers=headers,
        )
        data = payload.get("data") or []
        return {"session": data[0] if data else None}

    def _create_guest_star_session(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.post(
            "/guest_star/session", params={"broadcaster_id": me}, headers=headers
        ).json()
        data = resp.get("data") or []
        return {"session": data[0] if data else None}

    def _end_guest_star_session(self, params: dict, credentials: dict) -> dict:
        session_id = _required(params, "session_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        resp = http.delete(
            "/guest_star/session",
            params={"broadcaster_id": me, "session_id": str(session_id)},
            headers=headers,
        ).json()
        data = resp.get("data") or []
        return {"session": data[0] if data else None}

    def _list_guest_star_invites(self, params: dict, credentials: dict) -> dict:
        broadcaster_id = _required(params, "broadcaster_id")
        session_id = _required(params, "session_id")
        http, headers = self._http(credentials)
        me = self._me_id(http, headers)
        payload = http.get_json(
            "/guest_star/invites",
            params={
                "broadcaster_id": str(broadcaster_id),
                "moderator_id": me,
                "session_id": str(session_id),
            },
            headers=headers,
        )
        return {"invites": payload.get("data") or []}

    def _send_guest_star_invite(self, params: dict, credentials: dict) -> dict:
        return self._guest_star_call(
            "POST", "/guest_star/invites", ("guest_id",), params, credentials
        )

    def _delete_guest_star_invite(self, params: dict, credentials: dict) -> dict:
        return self._guest_star_call(
            "DELETE", "/guest_star/invites", ("guest_id",), params, credentials
        )

    def _assign_guest_star_slot(self, params: dict, credentials: dict) -> dict:
        return self._guest_star_call(
            "POST", "/guest_star/slot", ("guest_id", "slot_id"), params, credentials
        )

    def _update_guest_star_slot(self, params: dict, credentials: dict) -> dict:
        extra = {}
        if params.get("destination_slot_id"):
            extra["destination_slot_id"] = str(params["destination_slot_id"])
        return self._guest_star_call(
            "PATCH",
            "/guest_star/slot",
            ("source_slot_id",),
            params,
            credentials,
            extra,
        )

    def _delete_guest_star_slot(self, params: dict, credentials: dict) -> dict:
        extra = {}
        if params.get("should_reinvite_guest") is not None:
            extra["should_reinvite_guest"] = _bool(params["should_reinvite_guest"])
        return self._guest_star_call(
            "DELETE",
            "/guest_star/slot",
            ("guest_id", "slot_id"),
            params,
            credentials,
            extra,
        )

    def _update_guest_star_slot_settings(self, params: dict, credentials: dict) -> dict:
        extra: dict[str, str] = {}
        for name in ("is_audio_enabled", "is_video_enabled", "is_live"):
            if params.get(name) is not None:
                extra[name] = _bool(params[name])
        if params.get("volume") is not None:
            extra["volume"] = str(_clamp(params["volume"], 0, 100))
        if not extra:
            raise ExecutionError(
                BAD_REQUEST,
                "update_guest_star_slot_settings requires at least one setting",
            )
        return self._guest_star_call(
            "PATCH",
            "/guest_star/slot_settings",
            ("slot_id",),
            params,
            credentials,
            extra,
        )

    def _guest_star_call(
        self,
        method: str,
        path: str,
        required: tuple[str, ...],
        params: dict,
        credentials: dict,
        extra: Optional[dict] = None,
    ) -> dict:
        query = {
            "broadcaster_id": str(_required(params, "broadcaster_id")),
            "session_id": str(_required(params, "session_id")),
        }
        for name in required:
            query[name] = str(_required(params, name))
        http, headers = self._http(credentials)
        query["moderator_id"] = self._me_id(http, headers)
        http.request(method, path, params={**query, **(extra or {})}, headers=headers)
        return {"ok": True}


# ---- Module helpers ---------------------------------------------------------

_AUTOMOD_FIELDS = (
    "aggression",
    "bullying",
    "disability",
    "misogyny",
    "race_ethnicity_or_religion",
    "sex_based_terms",
    "sexuality_sex_or_gender",
    "swearing",
)


_REWARD_FIELDS: tuple[tuple[str, Any], ...] = (
    ("prompt", str),
    ("is_enabled", bool),
    ("background_color", str),
    ("is_user_input_required", bool),
    ("is_max_per_stream_enabled", bool),
    ("max_per_stream", int),
    ("is_max_per_user_per_stream_enabled", bool),
    ("max_per_user_per_stream", int),
    ("is_global_cooldown_enabled", bool),
    ("global_cooldown_seconds", int),
    ("should_redemptions_skip_request_queue", bool),
)


def _reward_fields(params: dict) -> dict:
    return {
        name: cast(params[name])
        for name, cast in _REWARD_FIELDS
        if params.get(name) is not None
    }


def _segment_fields(params: dict) -> dict:
    return {
        name: str(params[name])
        for name in ("category_id", "title")
        if params.get(name) is not None
    }


def _bool(value: Any) -> str:
    return "true" if value else "false"


def _cursor(payload: dict) -> Optional[str]:
    pagination = payload.get("pagination")
    if isinstance(pagination, str):
        return pagination or None
    return (pagination or {}).get("cursor")


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value: Optional[Any], low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))
