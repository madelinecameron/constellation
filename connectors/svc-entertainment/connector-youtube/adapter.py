"""YouTube Data API v3 connector adapter — pure business logic, no gRPC/proto.

Two auth modes:

1. OAuth 2.0 bearer (``credentials["access_token"]``) — required for any
   ``mine=true`` paths (own channel, uploads, subscriptions, comments on the
   user's own resources).
2. API key (``credentials["api_key"]``) — read-only public surface; passed as
   ``?key=<api_key>`` query parameter. Cannot access ``mine=true`` resources.

Quota model: 10,000 units/day default per Google Cloud project. Each endpoint
costs different amounts. Notable costs documented on each handler.

Docs: https://developers.google.com/youtube/v3/docs
"""

import json
import re
import uuid
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://www.googleapis.com/youtube/v3"
UPLOAD_BASE = "https://www.googleapis.com/upload/youtube/v3"

DEFAULT_MAX_RESULTS = 25
MAX_RESULTS_CAP = 50
MAX_CAPTION_BYTES = 1_000_000

_ID_SEGMENT = re.compile(r"^[A-Za-z0-9_.\-]+$")

_VIDEO_SNIPPET_FIELDS = {
    "title": "title",
    "description": "description",
    "tags": "tags",
    "category_id": "categoryId",
    "default_language": "defaultLanguage",
    "default_audio_language": "defaultAudioLanguage",
}
_VIDEO_STATUS_FIELDS = {
    "privacy_status": "privacyStatus",
    "embeddable": "embeddable",
    "license": "license",
    "public_stats_viewable": "publicStatsViewable",
    "publish_at": "publishAt",
    "self_declared_made_for_kids": "selfDeclaredMadeForKids",
    "contains_synthetic_media": "containsSyntheticMedia",
}
_PLAYLIST_SNIPPET_FIELDS = {
    "title": "title",
    "description": "description",
    "default_language": "defaultLanguage",
}
_PLAYLIST_STATUS_FIELDS = {
    "privacy_status": "privacyStatus",
    "podcast_status": "podcastStatus",
}
_BROADCAST_SNIPPET_FIELDS = {
    "title": "title",
    "description": "description",
    "scheduled_start_time": "scheduledStartTime",
    "scheduled_end_time": "scheduledEndTime",
}
_BROADCAST_STATUS_FIELDS = {
    "privacy_status": "privacyStatus",
    "self_declared_made_for_kids": "selfDeclaredMadeForKids",
}
_BROADCAST_CONTENT_FIELDS = {
    "enable_auto_start": "enableAutoStart",
    "enable_auto_stop": "enableAutoStop",
    "enable_dvr": "enableDvr",
    "enable_embed": "enableEmbed",
    "record_from_start": "recordFromStart",
    "latency_preference": "latencyPreference",
    "closed_captions_type": "closedCaptionsType",
}
_BROADCAST_MONITOR_FIELDS = {
    "enable_monitor_stream": "enableMonitorStream",
    "broadcast_stream_delay_ms": "broadcastStreamDelayMs",
}
_BROADCAST_CONTENT_READONLY = {"boundStreamId", "boundStreamLastUpdateTimeMs"}
_CHANNEL_BRANDING_FIELDS = {
    "description": "description",
    "keywords": "keywords",
    "default_language": "defaultLanguage",
    "country": "country",
    "unsubscribed_trailer": "unsubscribedTrailer",
}


class YouTubeAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "youtube.list_video_categories", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "youtube.search": self._search,
            "youtube.list_videos": self._list_videos,
            "youtube.get_video": self._get_video,
            "youtube.list_channels": self._list_channels,
            "youtube.get_my_channel": self._get_my_channel,
            "youtube.list_playlists": self._list_playlists,
            "youtube.list_playlist_items": self._list_playlist_items,
            "youtube.list_subscriptions": self._list_subscriptions,
            "youtube.list_comment_threads": self._list_comment_threads,
            "youtube.list_my_uploads": self._list_my_uploads,
            "youtube.list_comments": self._list_comments,
            "youtube.list_channel_sections": self._list_channel_sections,
            "youtube.list_captions": self._list_captions,
            "youtube.list_video_categories": self._list_video_categories,
            "youtube.list_activities": self._list_activities,
            "youtube.update_video": self._update_video,
            "youtube.rate_video": self._rate_video,
            "youtube.get_video_ratings": self._get_video_ratings,
            "youtube.report_video_abuse": self._report_video_abuse,
            "youtube.delete_video": self._delete_video,
            "youtube.list_video_abuse_report_reasons": self._list_video_abuse_report_reasons,
            "youtube.batch_get_video_stats": self._batch_get_video_stats,
            "youtube.get_video_trainability": self._get_video_trainability,
            "youtube.create_playlist": self._create_playlist,
            "youtube.update_playlist": self._update_playlist,
            "youtube.delete_playlist": self._delete_playlist,
            "youtube.add_playlist_item": self._add_playlist_item,
            "youtube.update_playlist_item": self._update_playlist_item,
            "youtube.delete_playlist_item": self._delete_playlist_item,
            "youtube.list_playlist_images": self._list_playlist_images,
            "youtube.delete_playlist_image": self._delete_playlist_image,
            "youtube.subscribe": self._subscribe,
            "youtube.unsubscribe": self._unsubscribe,
            "youtube.create_comment_thread": self._create_comment_thread,
            "youtube.reply_to_comment": self._reply_to_comment,
            "youtube.update_comment": self._update_comment,
            "youtube.set_comment_moderation_status": self._set_comment_moderation_status,
            "youtube.delete_comment": self._delete_comment,
            "youtube.update_channel": self._update_channel,
            "youtube.create_channel_section": self._create_channel_section,
            "youtube.update_channel_section": self._update_channel_section,
            "youtube.delete_channel_section": self._delete_channel_section,
            "youtube.unset_watermark": self._unset_watermark,
            "youtube.list_i18n_languages": self._list_i18n_languages,
            "youtube.list_i18n_regions": self._list_i18n_regions,
            "youtube.download_caption": self._download_caption,
            "youtube.update_caption": self._update_caption,
            "youtube.delete_caption": self._delete_caption,
            "youtube.upload_caption": self._upload_caption,
            "youtube.replace_caption": self._replace_caption,
            "youtube.list_channel_comment_threads": self._list_channel_comment_threads,
            "youtube.list_live_broadcasts": self._list_live_broadcasts,
            "youtube.create_live_broadcast": self._create_live_broadcast,
            "youtube.update_live_broadcast": self._update_live_broadcast,
            "youtube.delete_live_broadcast": self._delete_live_broadcast,
            "youtube.bind_live_broadcast": self._bind_live_broadcast,
            "youtube.transition_live_broadcast": self._transition_live_broadcast,
            "youtube.insert_live_cuepoint": self._insert_live_cuepoint,
            "youtube.list_live_streams": self._list_live_streams,
            "youtube.create_live_stream": self._create_live_stream,
            "youtube.update_live_stream": self._update_live_stream,
            "youtube.delete_live_stream": self._delete_live_stream,
            "youtube.list_live_chat_messages": self._list_live_chat_messages,
            "youtube.send_live_chat_message": self._send_live_chat_message,
            "youtube.create_live_chat_poll": self._create_live_chat_poll,
            "youtube.close_live_chat_poll": self._close_live_chat_poll,
            "youtube.delete_live_chat_message": self._delete_live_chat_message,
            "youtube.list_live_chat_moderators": self._list_live_chat_moderators,
            "youtube.add_live_chat_moderator": self._add_live_chat_moderator,
            "youtube.remove_live_chat_moderator": self._remove_live_chat_moderator,
            "youtube.ban_live_chat_user": self._ban_live_chat_user,
            "youtube.unban_live_chat_user": self._unban_live_chat_user,
            "youtube.list_super_chat_events": self._list_super_chat_events,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Auth plumbing --------------------------------------------------------

    def _auth(
        self, credentials: dict, *, require_oauth: bool = False
    ) -> tuple[dict, dict]:
        """Return (query_extras, headers) based on credential mode.

        OAuth bearer takes precedence over API key when both are present.
        ``require_oauth=True`` rejects API-key-only credentials (used for any
        capability that needs ``mine=true``).
        """
        token = credentials.get("access_token")
        api_key = credentials.get("api_key")
        if token:
            return {}, {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            }
        if require_oauth:
            raise ExecutionError(
                BAD_REQUEST,
                "this capability requires OAuth (access_token); api_key is not sufficient",
            )
        if api_key:
            return {"key": api_key}, {"Accept": "application/json"}
        raise ExecutionError(
            BAD_REQUEST, "missing credentials: provide access_token or api_key"
        )

    def _http(self) -> HTTPClient:
        return self._http_factory()

    # -- Pagination ----------------------------------------------------------

    def _paged_query(self, params: dict, default: int = DEFAULT_MAX_RESULTS) -> dict:
        query: dict[str, str] = {
            "maxResults": str(
                _clamp(params.get("max_results", default), 1, MAX_RESULTS_CAP)
            ),
        }
        token = params.get("page_token")
        if token:
            query["pageToken"] = str(token)
        return query

    @staticmethod
    def _wrap(payload: dict, items_key: str = "items") -> dict:
        return {
            items_key: payload.get("items", []),
            "next_page_token": payload.get("nextPageToken"),
            "prev_page_token": payload.get("prevPageToken"),
            "page_info": payload.get("pageInfo"),
        }

    # -- search.list ----------------------------------------------------------

    def _search(self, params: dict, credentials: dict) -> dict:
        """search.list — cost: 100 units (most expensive endpoint).

        Broad free-text read surface — ``q`` is unbounded. Operators should
        rate-limit at the policy layer.
        """
        for_mine = bool(params.get("for_mine"))
        auth_q, headers = self._auth(credentials, require_oauth=for_mine)
        query = self._paged_query(params)
        query["part"] = _csv(params.get("part") or ["snippet"])
        if for_mine:
            query["forMine"] = "true"
        if params.get("q"):
            query["q"] = str(params["q"])
        for src, dst in (
            ("type", "type"),
            ("channel_id", "channelId"),
            ("order", "order"),
            ("region_code", "regionCode"),
            ("relevance_language", "relevanceLanguage"),
            ("safe_search", "safeSearch"),
            ("published_after", "publishedAfter"),
            ("published_before", "publishedBefore"),
            ("video_duration", "videoDuration"),
            ("video_definition", "videoDefinition"),
            ("event_type", "eventType"),
            ("video_type", "videoType"),
            ("video_caption", "videoCaption"),
            ("video_license", "videoLicense"),
            ("video_embeddable", "videoEmbeddable"),
            ("video_syndicated", "videoSyndicated"),
            ("video_dimension", "videoDimension"),
            ("video_paid_product_placement", "videoPaidProductPlacement"),
            ("video_category_id", "videoCategoryId"),
            ("topic_id", "topicId"),
            ("channel_type", "channelType"),
            ("location", "location"),
            ("location_radius", "locationRadius"),
        ):
            if params.get(src) is not None:
                query[dst] = (
                    _csv(params[src])
                    if isinstance(params[src], list)
                    else str(params[src])
                )
        query.update(auth_q)
        payload = self._http().get_json("/search", params=query, headers=headers)
        return self._wrap(payload, "results")

    # -- videos.list ----------------------------------------------------------

    def _list_videos(self, params: dict, credentials: dict) -> dict:
        """videos.list — cost: 1 unit. ``video_ids``, ``chart`` or ``my_rating`` mode."""
        my_rating = params.get("my_rating")
        auth_q, headers = self._auth(
            credentials,
            require_oauth=bool(my_rating)
            and not (params.get("video_ids") or params.get("chart")),
        )
        query = self._paged_query(params)
        query["part"] = _csv(
            params.get("part") or ["snippet", "contentDetails", "statistics"]
        )

        video_ids = params.get("video_ids")
        chart = params.get("chart")
        if video_ids:
            query["id"] = _csv(video_ids)
        elif chart:
            query["chart"] = str(chart)
            if params.get("region_code"):
                query["regionCode"] = str(params["region_code"])
            if params.get("video_category_id"):
                query["videoCategoryId"] = str(params["video_category_id"])
        elif my_rating:
            query["myRating"] = str(my_rating)
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "list_videos requires one of: video_ids, chart, my_rating",
            )
        _localize(query, params, video_sizes=True)
        query.update(auth_q)
        payload = self._http().get_json("/videos", params=query, headers=headers)
        return self._wrap(payload, "videos")

    def _get_video(self, params: dict, credentials: dict) -> dict:
        """videos.list by id — cost: 1 unit."""
        video_id = _required(params, "video_id")
        auth_q, headers = self._auth(credentials)
        query = {
            "id": str(video_id),
            "part": _csv(
                params.get("part") or ["snippet", "contentDetails", "statistics"]
            ),
        }
        _localize(query, params, video_sizes=True)
        query.update(auth_q)
        payload = self._http().get_json("/videos", params=query, headers=headers)
        items = payload.get("items", [])
        return {"video": items[0] if items else None}

    # -- channels.list --------------------------------------------------------

    def _list_channels(self, params: dict, credentials: dict) -> dict:
        """channels.list — cost: 1 unit. Filter by channel_ids, handle, or mine."""
        mine = bool(params.get("mine"))
        auth_q, headers = self._auth(credentials, require_oauth=mine)
        query = self._paged_query(params)
        query["part"] = _csv(
            params.get("part") or ["snippet", "contentDetails", "statistics"]
        )

        if mine:
            query["mine"] = "true"
        elif params.get("channel_ids"):
            query["id"] = _csv(params["channel_ids"])
        elif params.get("for_handle"):
            query["forHandle"] = str(params["for_handle"])
        elif params.get("for_username"):
            query["forUsername"] = str(params["for_username"])
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "list_channels requires one of: mine, channel_ids, for_handle, for_username",
            )
        _localize(query, params)
        query.update(auth_q)
        payload = self._http().get_json("/channels", params=query, headers=headers)
        return self._wrap(payload, "channels")

    def _get_my_channel(self, params: dict, credentials: dict) -> dict:
        """channels.list?mine=true — cost: 1 unit. Requires OAuth."""
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {
            "mine": "true",
            "part": _csv(
                params.get("part") or ["snippet", "contentDetails", "statistics"]
            ),
        }
        query.update(auth_q)
        payload = self._http().get_json("/channels", params=query, headers=headers)
        items = payload.get("items", [])
        return {"channel": items[0] if items else None}

    # -- playlists.list -------------------------------------------------------

    def _list_playlists(self, params: dict, credentials: dict) -> dict:
        """playlists.list — cost: 1 unit. By channel_id or mine."""
        mine = bool(params.get("mine"))
        auth_q, headers = self._auth(credentials, require_oauth=mine)
        query = self._paged_query(params)
        query["part"] = _csv(params.get("part") or ["snippet", "contentDetails"])

        if mine:
            query["mine"] = "true"
        elif params.get("channel_id"):
            query["channelId"] = str(params["channel_id"])
        elif params.get("playlist_ids"):
            query["id"] = _csv(params["playlist_ids"])
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "list_playlists requires one of: mine, channel_id, playlist_ids",
            )
        _localize(query, params)
        query.update(auth_q)
        payload = self._http().get_json("/playlists", params=query, headers=headers)
        return self._wrap(payload, "playlists")

    # -- playlistItems.list ---------------------------------------------------

    def _list_playlist_items(self, params: dict, credentials: dict) -> dict:
        """playlistItems.list — cost: 1 unit."""
        playlist_id = _required(params, "playlist_id")
        auth_q, headers = self._auth(credentials)
        query = self._paged_query(params)
        query["part"] = _csv(params.get("part") or ["snippet", "contentDetails"])
        query["playlistId"] = str(playlist_id)
        if params.get("video_id"):
            query["videoId"] = str(params["video_id"])
        query.update(auth_q)
        payload = self._http().get_json("/playlistItems", params=query, headers=headers)
        return self._wrap(payload, "playlist_items")

    # -- subscriptions.list ---------------------------------------------------

    def _list_subscriptions(self, params: dict, credentials: dict) -> dict:
        """subscriptions.list — cost: 1 unit. ``mine`` and subscriber modes need OAuth."""
        mine = bool(params.get("mine"))
        my_subscribers = bool(params.get("my_subscribers"))
        my_recent = bool(params.get("my_recent_subscribers"))
        auth_q, headers = self._auth(
            credentials, require_oauth=mine or my_subscribers or my_recent
        )
        query = self._paged_query(params)
        query["part"] = _csv(params.get("part") or ["snippet", "contentDetails"])

        if mine:
            query["mine"] = "true"
        elif my_subscribers:
            query["mySubscribers"] = "true"
        elif my_recent:
            query["myRecentSubscribers"] = "true"
        elif params.get("channel_id"):
            query["channelId"] = str(params["channel_id"])
        elif params.get("subscription_ids"):
            query["id"] = _csv(params["subscription_ids"])
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "list_subscriptions requires one of: mine, my_subscribers, "
                "my_recent_subscribers, channel_id, subscription_ids",
            )
        if params.get("for_channel_ids"):
            query["forChannelId"] = _csv(params["for_channel_ids"])
        if params.get("order"):
            query["order"] = str(params["order"])
        query.update(auth_q)
        payload = self._http().get_json("/subscriptions", params=query, headers=headers)
        return self._wrap(payload, "subscriptions")

    # -- commentThreads.list --------------------------------------------------

    def _list_comment_threads(self, params: dict, credentials: dict) -> dict:
        """commentThreads.list — cost: 1 unit. By videoId."""
        video_id = _required(params, "video_id")
        auth_q, headers = self._auth(credentials)
        query = self._paged_query(params)
        query["part"] = _csv(params.get("part") or ["snippet", "replies"])
        query["videoId"] = str(video_id)
        if params.get("order"):
            query["order"] = str(params["order"])
        if params.get("search_terms"):
            query["searchTerms"] = str(params["search_terms"])
        if params.get("text_format"):
            query["textFormat"] = str(params["text_format"])
        query.update(auth_q)
        payload = self._http().get_json(
            "/commentThreads", params=query, headers=headers
        )
        return self._wrap(payload, "comment_threads")

    # -- composite: my uploads -----------------------------------------------

    def _list_my_uploads(self, params: dict, credentials: dict) -> dict:
        """Composite: channels.list(mine=true) -> playlistItems.list(uploads playlist).

        Two-step (each ~1 unit, ~2 units total):
        1. GET /channels?mine=true&part=contentDetails to retrieve the
           uploads playlist ID at ``contentDetails.relatedPlaylists.uploads``.
        2. GET /playlistItems?playlistId=<uploads> for the upload list.

        Requires OAuth.
        """
        auth_q, headers = self._auth(credentials, require_oauth=True)
        http = self._http()

        ch_query = {"mine": "true", "part": "contentDetails"}
        ch_query.update(auth_q)
        ch_payload = http.get_json("/channels", params=ch_query, headers=headers)
        items = ch_payload.get("items", [])
        if not items:
            return {
                "uploads_playlist_id": None,
                "playlist_items": [],
                "next_page_token": None,
                "prev_page_token": None,
                "page_info": None,
            }
        uploads_playlist_id = (
            items[0]
            .get("contentDetails", {})
            .get("relatedPlaylists", {})
            .get("uploads")
        )
        if not uploads_playlist_id:
            raise ExecutionError(
                BAD_REQUEST,
                "channel has no uploads playlist (unexpected — contentDetails.relatedPlaylists.uploads missing)",
            )

        pi_query = self._paged_query(params)
        pi_query["part"] = _csv(params.get("part") or ["snippet", "contentDetails"])
        pi_query["playlistId"] = uploads_playlist_id
        pi_query.update(auth_q)
        pi_payload = http.get_json("/playlistItems", params=pi_query, headers=headers)
        return {
            "uploads_playlist_id": uploads_playlist_id,
            "playlist_items": pi_payload.get("items", []),
            "next_page_token": pi_payload.get("nextPageToken"),
            "prev_page_token": pi_payload.get("prevPageToken"),
            "page_info": pi_payload.get("pageInfo"),
        }

    # -- comments.list --------------------------------------------------------

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        """comments.list — cost: 1 unit. Replies to a parent comment, or direct
        lookup by comment ID."""
        parent_id = params.get("parent_id")
        comment_ids = params.get("comment_ids")
        if not parent_id and not comment_ids:
            raise ExecutionError(
                BAD_REQUEST,
                "list_comments requires one of: parent_id, comment_ids",
            )
        auth_q, headers = self._auth(credentials)
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 20), 1, 100)),
            "part": _csv(params.get("part") or ["snippet"]),
        }
        if parent_id:
            query["parentId"] = str(parent_id)
        if comment_ids:
            query["id"] = _csv(comment_ids)
        if params.get("text_format"):
            query["textFormat"] = str(params["text_format"])
        if params.get("page_token"):
            query["pageToken"] = str(params["page_token"])
        query.update(auth_q)
        payload = self._http().get_json("/comments", params=query, headers=headers)
        return {
            "comments": payload.get("items", []),
            "next_page_token": payload.get("nextPageToken"),
            "page_info": payload.get("pageInfo"),
        }

    # -- channelSections.list -------------------------------------------------

    def _list_channel_sections(self, params: dict, credentials: dict) -> dict:
        """channelSections.list — cost: 1 unit. By channelId, id list, or mine."""
        mine = bool(params.get("mine"))
        auth_q, headers = self._auth(credentials, require_oauth=mine)
        query: dict[str, str] = {"part": _csv(params.get("part") or ["snippet"])}
        if mine:
            query["mine"] = "true"
        elif params.get("channel_id"):
            query["channelId"] = str(params["channel_id"])
        elif params.get("section_ids"):
            query["id"] = _csv(params["section_ids"])
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "list_channel_sections requires one of: mine, channel_id, section_ids",
            )
        _localize(query, params)
        query.update(auth_q)
        payload = self._http().get_json(
            "/channelSections", params=query, headers=headers
        )
        return {"sections": payload.get("items", [])}

    # -- captions.list --------------------------------------------------------

    def _list_captions(self, params: dict, credentials: dict) -> dict:
        """captions.list — cost: 50 units. OAuth-only."""
        video_id = _required(params, "video_id")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query: dict[str, str] = {
            "videoId": str(video_id),
            "part": _csv(params.get("part") or ["snippet"]),
        }
        if params.get("caption_ids"):
            query["id"] = _csv(params["caption_ids"])
        query.update(auth_q)
        payload = self._http().get_json("/captions", params=query, headers=headers)
        return {"captions": payload.get("items", [])}

    # -- videoCategories.list -------------------------------------------------

    def _list_video_categories(self, params: dict, credentials: dict) -> dict:
        """videoCategories.list — cost: 1 unit. By region, or by id."""
        auth_q, headers = self._auth(credentials)
        query: dict[str, str] = {"part": "snippet"}
        if params.get("category_ids"):
            query["id"] = _csv(params["category_ids"])
        else:
            query["regionCode"] = str(params.get("region_code") or "US")
        query.update(auth_q)
        payload = self._http().get_json(
            "/videoCategories", params=query, headers=headers
        )
        return {"categories": payload.get("items", [])}

    # -- activities.list ------------------------------------------------------

    def _list_activities(self, params: dict, credentials: dict) -> dict:
        """activities.list — cost: 1 unit. By channelId or mine."""
        mine = bool(params.get("mine"))
        auth_q, headers = self._auth(credentials, require_oauth=mine)
        query = self._paged_query(params)
        query["part"] = _csv(params.get("part") or ["snippet"])
        if mine:
            query["mine"] = "true"
        elif params.get("channel_id"):
            query["channelId"] = str(params["channel_id"])
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "list_activities requires one of: mine, channel_id",
            )
        for src, dst in (
            ("published_after", "publishedAfter"),
            ("published_before", "publishedBefore"),
            ("region_code", "regionCode"),
        ):
            if params.get(src):
                query[dst] = str(params[src])
        query.update(auth_q)
        payload = self._http().get_json("/activities", params=query, headers=headers)
        return {
            "activities": payload.get("items", []),
            "next_page_token": payload.get("nextPageToken"),
            "page_info": payload.get("pageInfo"),
        }

    # -- Write plumbing -------------------------------------------------------

    def _fetch_one(
        self,
        http: HTTPClient,
        path: str,
        resource_id: str,
        part: str,
        auth_q: dict,
        headers: dict,
        label: str,
    ) -> dict:
        query = {"id": resource_id, "part": part}
        query.update(auth_q)
        items = http.get_json(path, params=query, headers=headers).get("items", [])
        if not items:
            raise ExecutionError(NOT_FOUND, f"{label} not found: {resource_id}")
        return items[0]

    def _delete(self, path: str, resource_id: str, credentials: dict) -> dict:
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"id": resource_id}
        query.update(auth_q)
        self._http().delete(path, params=query, headers=headers)
        return {"ok": True, "id": resource_id}

    # -- videos write / extras -----------------------------------------------

    def _update_video(self, params: dict, credentials: dict) -> dict:
        """videos.update — cost: 50 units (+1 for the read). Read-modify-write.

        YouTube PUT replaces each part wholesale, so the current snippet and
        status are fetched first and only the provided fields are changed.
        """
        video_id = str(_required(params, "video_id"))
        snippet_changes = _pick(params, _VIDEO_SNIPPET_FIELDS)
        status_changes = _pick(params, _VIDEO_STATUS_FIELDS)
        if not snippet_changes and not status_changes:
            raise ExecutionError(BAD_REQUEST, "update_video requires a field to change")
        parts = [
            name
            for name, changes in (
                ("snippet", snippet_changes),
                ("status", status_changes),
            )
            if changes
        ]
        auth_q, headers = self._auth(credentials, require_oauth=True)
        http = self._http()
        current = self._fetch_one(
            http, "/videos", video_id, _csv(parts), auth_q, headers, "video"
        )
        body: dict[str, Any] = {"id": video_id}
        if snippet_changes:
            body["snippet"] = _merge(
                current.get("snippet", {}),
                _VIDEO_SNIPPET_FIELDS.values(),
                snippet_changes,
            )
        if status_changes:
            body["status"] = _merge(
                current.get("status", {}),
                _VIDEO_STATUS_FIELDS.values(),
                status_changes,
            )
        query = {"part": _csv(parts)}
        query.update(auth_q)
        video = http.put("/videos", params=query, json=body, headers=headers).json()
        return {"video": video}

    def _rate_video(self, params: dict, credentials: dict) -> dict:
        """videos.rate — cost: 50 units."""
        video_id = str(_required(params, "video_id"))
        rating = str(_required(params, "rating"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"id": video_id, "rating": rating}
        query.update(auth_q)
        self._http().post("/videos/rate", params=query, headers=headers)
        return {"ok": True, "video_id": video_id, "rating": rating}

    def _get_video_ratings(self, params: dict, credentials: dict) -> dict:
        """videos.getRating — cost: 1 unit. Signed-in user's rating per video."""
        video_ids = _required(params, "video_ids")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"id": _csv(video_ids)}
        query.update(auth_q)
        payload = self._http().get_json(
            "/videos/getRating", params=query, headers=headers
        )
        return {"ratings": payload.get("items", [])}

    def _report_video_abuse(self, params: dict, credentials: dict) -> dict:
        """videos.reportAbuse — cost: 50 units."""
        body = {
            "videoId": str(_required(params, "video_id")),
            "reasonId": str(_required(params, "reason_id")),
        }
        for src, dst in (
            ("secondary_reason_id", "secondaryReasonId"),
            ("comments", "comments"),
            ("language", "language"),
        ):
            if params.get(src):
                body[dst] = str(params[src])
        auth_q, headers = self._auth(credentials, require_oauth=True)
        self._http().post(
            "/videos/reportAbuse", params=auth_q, json=body, headers=headers
        )
        return {"ok": True, "video_id": body["videoId"]}

    def _delete_video(self, params: dict, credentials: dict) -> dict:
        """videos.delete — cost: 50 units. Irreversible."""
        return self._delete("/videos", str(_required(params, "video_id")), credentials)

    def _list_video_abuse_report_reasons(self, params: dict, credentials: dict) -> dict:
        """videoAbuseReportReasons.list — cost: 1 unit."""
        auth_q, headers = self._auth(credentials)
        query = {"part": "id,snippet"}
        if params.get("hl"):
            query["hl"] = str(params["hl"])
        query.update(auth_q)
        payload = self._http().get_json(
            "/videoAbuseReportReasons", params=query, headers=headers
        )
        return {"reasons": payload.get("items", [])}

    def _batch_get_video_stats(self, params: dict, credentials: dict) -> dict:
        """videos.batchGetStats — up to 50 videos per call, not atomic."""
        video_ids = _required(params, "video_ids")
        if len(video_ids) > MAX_RESULTS_CAP:
            raise ExecutionError(
                BAD_REQUEST, "batch_get_video_stats accepts at most 50 video_ids"
            )
        auth_q, headers = self._auth(credentials)
        query = {
            "id": _csv(video_ids),
            "part": _csv(params.get("part") or ["statistics"]),
        }
        query.update(auth_q)
        payload = self._http().get_json(
            "/videos:batchGetStats", params=query, headers=headers
        )
        return {"stats": payload.get("items", []), "summary": payload.get("summary")}

    def _get_video_trainability(self, params: dict, credentials: dict) -> dict:
        """videoTrainability.get — who may train AI models on a video."""
        video_id = str(_required(params, "video_id"))
        auth_q, headers = self._auth(credentials)
        query = {"id": video_id}
        query.update(auth_q)
        payload = self._http().get_json(
            "/videoTrainability", params=query, headers=headers
        )
        return {"trainability": payload}

    # -- playlists write ------------------------------------------------------

    def _create_playlist(self, params: dict, credentials: dict) -> dict:
        """playlists.insert — cost: 50 units."""
        _required(params, "title")
        snippet = _pick(params, _PLAYLIST_SNIPPET_FIELDS)
        status = _pick(params, _PLAYLIST_STATUS_FIELDS)
        body: dict[str, Any] = {"snippet": snippet}
        parts = ["snippet"]
        if status:
            body["status"] = status
            parts.append("status")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"part": _csv(parts)}
        query.update(auth_q)
        playlist = self._http().post_json(
            "/playlists", params=query, json=body, headers=headers
        )
        return {"playlist": playlist}

    def _update_playlist(self, params: dict, credentials: dict) -> dict:
        """playlists.update — cost: 50 units (+1 for the read). Read-modify-write."""
        playlist_id = str(_required(params, "playlist_id"))
        snippet_changes = _pick(params, _PLAYLIST_SNIPPET_FIELDS)
        status_changes = _pick(params, _PLAYLIST_STATUS_FIELDS)
        if not snippet_changes and not status_changes:
            raise ExecutionError(
                BAD_REQUEST, "update_playlist requires a field to change"
            )
        auth_q, headers = self._auth(credentials, require_oauth=True)
        http = self._http()
        current = self._fetch_one(
            http,
            "/playlists",
            playlist_id,
            "snippet,status",
            auth_q,
            headers,
            "playlist",
        )
        body: dict[str, Any] = {
            "id": playlist_id,
            "snippet": _merge(
                current.get("snippet", {}),
                _PLAYLIST_SNIPPET_FIELDS.values(),
                snippet_changes,
            ),
        }
        parts = ["snippet"]
        if status_changes:
            body["status"] = _merge(
                current.get("status", {}),
                _PLAYLIST_STATUS_FIELDS.values(),
                status_changes,
            )
            parts.append("status")
        query = {"part": _csv(parts)}
        query.update(auth_q)
        playlist = http.put(
            "/playlists", params=query, json=body, headers=headers
        ).json()
        return {"playlist": playlist}

    def _delete_playlist(self, params: dict, credentials: dict) -> dict:
        """playlists.delete — cost: 50 units. Irreversible."""
        return self._delete(
            "/playlists", str(_required(params, "playlist_id")), credentials
        )

    def _add_playlist_item(self, params: dict, credentials: dict) -> dict:
        """playlistItems.insert — cost: 50 units."""
        snippet: dict[str, Any] = {
            "playlistId": str(_required(params, "playlist_id")),
            "resourceId": {
                "kind": "youtube#video",
                "videoId": str(_required(params, "video_id")),
            },
        }
        if params.get("position") is not None:
            snippet["position"] = int(params["position"])
        body: dict[str, Any] = {"snippet": snippet}
        parts = ["snippet"]
        if params.get("note"):
            body["contentDetails"] = {"note": str(params["note"])}
            parts.append("contentDetails")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"part": _csv(parts)}
        query.update(auth_q)
        item = self._http().post_json(
            "/playlistItems", params=query, json=body, headers=headers
        )
        return {"playlist_item": item}

    def _update_playlist_item(self, params: dict, credentials: dict) -> dict:
        """playlistItems.update — cost: 50 units (+1 for the read). Read-modify-write."""
        item_id = str(_required(params, "playlist_item_id"))
        has_position = params.get("position") is not None
        has_note = params.get("note") is not None
        if not has_position and not has_note:
            raise ExecutionError(
                BAD_REQUEST, "update_playlist_item requires position or note"
            )
        auth_q, headers = self._auth(credentials, require_oauth=True)
        http = self._http()
        current = self._fetch_one(
            http,
            "/playlistItems",
            item_id,
            "snippet,contentDetails",
            auth_q,
            headers,
            "playlist item",
        )
        cur_snippet = current.get("snippet", {})
        snippet: dict[str, Any] = {
            "playlistId": cur_snippet.get("playlistId"),
            "resourceId": cur_snippet.get("resourceId"),
        }
        if has_position:
            snippet["position"] = int(params["position"])
        elif cur_snippet.get("position") is not None:
            snippet["position"] = cur_snippet["position"]
        body: dict[str, Any] = {"id": item_id, "snippet": snippet}
        parts = ["snippet"]
        if has_note:
            body["contentDetails"] = {"note": str(params["note"])}
            parts.append("contentDetails")
        query = {"part": _csv(parts)}
        query.update(auth_q)
        item = http.put(
            "/playlistItems", params=query, json=body, headers=headers
        ).json()
        return {"playlist_item": item}

    def _delete_playlist_item(self, params: dict, credentials: dict) -> dict:
        """playlistItems.delete — cost: 50 units."""
        return self._delete(
            "/playlistItems", str(_required(params, "playlist_item_id")), credentials
        )

    def _list_playlist_images(self, params: dict, credentials: dict) -> dict:
        """playlistImages.list — cost: 1 unit. Custom cover images of a playlist."""
        playlist_id = _required(params, "playlist_id")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = self._paged_query(params)
        query["part"] = _csv(params.get("part") or ["snippet"])
        query["parent"] = str(playlist_id)
        query.update(auth_q)
        payload = self._http().get_json(
            "/playlistImages", params=query, headers=headers
        )
        return self._wrap(payload, "playlist_images")

    def _delete_playlist_image(self, params: dict, credentials: dict) -> dict:
        """playlistImages.delete — removes a custom playlist cover image."""
        return self._delete(
            "/playlistImages",
            str(_required(params, "playlist_image_id")),
            credentials,
        )

    # -- subscriptions write --------------------------------------------------

    def _subscribe(self, params: dict, credentials: dict) -> dict:
        """subscriptions.insert — cost: 50 units."""
        channel_id = str(_required(params, "channel_id"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        body = {
            "snippet": {
                "resourceId": {"kind": "youtube#channel", "channelId": channel_id}
            }
        }
        query = {"part": "snippet"}
        query.update(auth_q)
        subscription = self._http().post_json(
            "/subscriptions", params=query, json=body, headers=headers
        )
        return {"subscription": subscription}

    def _unsubscribe(self, params: dict, credentials: dict) -> dict:
        """subscriptions.delete — cost: 50 units."""
        return self._delete(
            "/subscriptions", str(_required(params, "subscription_id")), credentials
        )

    # -- comments write -------------------------------------------------------

    def _create_comment_thread(self, params: dict, credentials: dict) -> dict:
        """commentThreads.insert — cost: 50 units. Posts a top-level comment."""
        video_id = str(_required(params, "video_id"))
        text = str(_required(params, "text"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        body = {
            "snippet": {
                "videoId": video_id,
                "topLevelComment": {"snippet": {"textOriginal": text}},
            }
        }
        query = {"part": "snippet"}
        query.update(auth_q)
        thread = self._http().post_json(
            "/commentThreads", params=query, json=body, headers=headers
        )
        return {"comment_thread": thread}

    def _reply_to_comment(self, params: dict, credentials: dict) -> dict:
        """comments.insert — cost: 50 units. Replies to a top-level comment."""
        parent_id = str(_required(params, "parent_id"))
        text = str(_required(params, "text"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        body = {"snippet": {"parentId": parent_id, "textOriginal": text}}
        query = {"part": "snippet"}
        query.update(auth_q)
        comment = self._http().post_json(
            "/comments", params=query, json=body, headers=headers
        )
        return {"comment": comment}

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        """comments.update — cost: 50 units. Edits the text of an own comment."""
        comment_id = str(_required(params, "comment_id"))
        text = str(_required(params, "text"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        body = {"id": comment_id, "snippet": {"textOriginal": text}}
        query = {"part": "snippet"}
        query.update(auth_q)
        comment = (
            self._http()
            .put("/comments", params=query, json=body, headers=headers)
            .json()
        )
        return {"comment": comment}

    def _set_comment_moderation_status(self, params: dict, credentials: dict) -> dict:
        """comments.setModerationStatus — cost: 50 units. Channel owner only."""
        comment_ids = _required(params, "comment_ids")
        status = str(_required(params, "moderation_status"))
        ban_author = bool(params.get("ban_author"))
        if ban_author and status != "rejected":
            raise ExecutionError(
                BAD_REQUEST, "ban_author is only valid with moderation_status=rejected"
            )
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"id": _csv(comment_ids), "moderationStatus": status}
        if ban_author:
            query["banAuthor"] = "true"
        query.update(auth_q)
        self._http().post(
            "/comments/setModerationStatus", params=query, headers=headers
        )
        return {
            "ok": True,
            "comment_ids": list(comment_ids),
            "moderation_status": status,
        }

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        """comments.delete — cost: 50 units."""
        return self._delete(
            "/comments", str(_required(params, "comment_id")), credentials
        )

    # -- channels write -------------------------------------------------------

    def _update_channel(self, params: dict, credentials: dict) -> dict:
        """channels.update(part=brandingSettings) — cost: 50 units (+1 read).

        PUT replaces brandingSettings wholesale, so the signed-in user's
        current settings are fetched first and only provided fields change.
        """
        changes = _pick(params, _CHANNEL_BRANDING_FIELDS)
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_channel requires a field to change"
            )
        auth_q, headers = self._auth(credentials, require_oauth=True)
        http = self._http()
        query = {"mine": "true", "part": "brandingSettings"}
        query.update(auth_q)
        items = http.get_json("/channels", params=query, headers=headers).get(
            "items", []
        )
        if not items:
            raise ExecutionError(NOT_FOUND, "signed-in user has no channel")
        current = items[0]
        branding = dict(current.get("brandingSettings") or {})
        channel_settings = dict(branding.get("channel") or {})
        channel_settings.update(changes)
        branding["channel"] = channel_settings
        body = {"id": current["id"], "brandingSettings": branding}
        put_query = {"part": "brandingSettings"}
        put_query.update(auth_q)
        channel = http.put(
            "/channels", params=put_query, json=body, headers=headers
        ).json()
        return {"channel": channel}

    def _create_channel_section(self, params: dict, credentials: dict) -> dict:
        """channelSections.insert — cost: 50 units."""
        snippet: dict[str, Any] = {"type": str(_required(params, "type"))}
        if params.get("title"):
            snippet["title"] = str(params["title"])
        if params.get("position") is not None:
            snippet["position"] = int(params["position"])
        body: dict[str, Any] = {"snippet": snippet}
        content = _section_content(params)
        parts = ["snippet"]
        if content:
            body["contentDetails"] = content
            parts.append("contentDetails")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"part": _csv(parts)}
        query.update(auth_q)
        section = self._http().post_json(
            "/channelSections", params=query, json=body, headers=headers
        )
        return {"section": section}

    def _update_channel_section(self, params: dict, credentials: dict) -> dict:
        """channelSections.update — cost: 50 units (+1 read). Read-modify-write."""
        section_id = str(_required(params, "section_id"))
        content_changes = _section_content(params)
        if (
            not params.get("title")
            and params.get("position") is None
            and not content_changes
        ):
            raise ExecutionError(
                BAD_REQUEST, "update_channel_section requires a field to change"
            )
        auth_q, headers = self._auth(credentials, require_oauth=True)
        http = self._http()
        current = self._fetch_one(
            http,
            "/channelSections",
            section_id,
            "snippet,contentDetails",
            auth_q,
            headers,
            "channel section",
        )
        cur_snippet = current.get("snippet", {})
        snippet = {
            k: cur_snippet[k] for k in ("type", "title", "position") if k in cur_snippet
        }
        if params.get("title"):
            snippet["title"] = str(params["title"])
        if params.get("position") is not None:
            snippet["position"] = int(params["position"])
        body: dict[str, Any] = {"id": section_id, "snippet": snippet}
        content = dict(current.get("contentDetails") or {})
        content.update(content_changes)
        parts = ["snippet"]
        if content:
            body["contentDetails"] = content
            parts.append("contentDetails")
        query = {"part": _csv(parts)}
        query.update(auth_q)
        section = http.put(
            "/channelSections", params=query, json=body, headers=headers
        ).json()
        return {"section": section}

    def _delete_channel_section(self, params: dict, credentials: dict) -> dict:
        """channelSections.delete — cost: 50 units."""
        return self._delete(
            "/channelSections", str(_required(params, "section_id")), credentials
        )

    def _unset_watermark(self, params: dict, credentials: dict) -> dict:
        """watermarks.unset — cost: 50 units. Removes the channel's video watermark."""
        channel_id = str(_required(params, "channel_id"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"channelId": channel_id}
        query.update(auth_q)
        self._http().post("/watermarks/unset", params=query, headers=headers)
        return {"ok": True, "channel_id": channel_id}

    # -- i18n -----------------------------------------------------------------

    def _list_i18n_languages(self, params: dict, credentials: dict) -> dict:
        """i18nLanguages.list — cost: 1 unit."""
        return {"languages": self._list_i18n("/i18nLanguages", params, credentials)}

    def _list_i18n_regions(self, params: dict, credentials: dict) -> dict:
        """i18nRegions.list — cost: 1 unit."""
        return {"regions": self._list_i18n("/i18nRegions", params, credentials)}

    def _list_i18n(self, path: str, params: dict, credentials: dict) -> list:
        auth_q, headers = self._auth(credentials)
        query = {"part": "snippet"}
        if params.get("hl"):
            query["hl"] = str(params["hl"])
        query.update(auth_q)
        return (
            self._http().get_json(path, params=query, headers=headers).get("items", [])
        )

    # -- captions write / download -------------------------------------------

    def _download_caption(self, params: dict, credentials: dict) -> dict:
        """captions.download — cost: 200 units. Returns the track as text."""
        caption_id = _path_id(_required(params, "caption_id"), "caption_id")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query: dict[str, str] = {}
        if params.get("format"):
            query["tfmt"] = str(params["format"])
        if params.get("translate_to"):
            query["tlang"] = str(params["translate_to"])
        query.update(auth_q)
        dl_headers = {**headers, "Accept": "*/*"}
        resp = self._http().get(
            f"/captions/{caption_id}", params=query, headers=dl_headers
        )
        return {
            "caption_id": params["caption_id"],
            "format": params.get("format"),
            "content": resp.text,
        }

    def _update_caption(self, params: dict, credentials: dict) -> dict:
        """captions.update (metadata only) — cost: 450 units. Toggles draft status."""
        caption_id = str(_required(params, "caption_id"))
        if params.get("is_draft") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: is_draft")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        body = {"id": caption_id, "snippet": {"isDraft": bool(params["is_draft"])}}
        query = {"part": "snippet"}
        query.update(auth_q)
        caption = (
            self._http()
            .put("/captions", params=query, json=body, headers=headers)
            .json()
        )
        return {"caption": caption}

    def _upload_caption(self, params: dict, credentials: dict) -> dict:
        """captions.insert (multipart) — cost: 400 units. Text caption file."""
        snippet: dict[str, Any] = {
            "videoId": str(_required(params, "video_id")),
            "language": str(_required(params, "language")),
            "name": str(params.get("name") or ""),
        }
        if params.get("is_draft") is not None:
            snippet["isDraft"] = bool(params["is_draft"])
        caption = self._send_caption(
            "POST", "snippet", {"snippet": snippet}, params, credentials
        )
        return {"caption": caption}

    def _replace_caption(self, params: dict, credentials: dict) -> dict:
        """captions.update (multipart) — cost: 450 units. Replaces the track file."""
        body: dict[str, Any] = {"id": str(_required(params, "caption_id"))}
        part = "id"
        if params.get("is_draft") is not None:
            body["snippet"] = {"isDraft": bool(params["is_draft"])}
            part = "snippet"
        caption = self._send_caption("PUT", part, body, params, credentials)
        return {"caption": caption}

    def _send_caption(
        self, method: str, part: str, resource: dict, params: dict, credentials: dict
    ) -> Any:
        content = str(_required(params, "content")).encode("utf-8")
        if len(content) > MAX_CAPTION_BYTES:
            raise ExecutionError(BAD_REQUEST, "caption content exceeds 1,000,000 bytes")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        boundary = f"constellation-{uuid.uuid4().hex}"
        data, content_type = _multipart_related(resource, content, boundary)
        query = {"uploadType": "multipart", "part": part}
        query.update(auth_q)
        resp = self._http().request(
            method,
            f"{UPLOAD_BASE}/captions",
            params=query,
            data=data,
            headers={**headers, "Content-Type": content_type},
        )
        return resp.json()

    def _list_channel_comment_threads(self, params: dict, credentials: dict) -> dict:
        """commentThreads.list by channel or ID — cost: 1 unit.

        ``moderation_status`` other than published only works for the
        channel owner and requires OAuth.
        """
        status = params.get("moderation_status")
        auth_q, headers = self._auth(
            credentials, require_oauth=bool(status) and status != "published"
        )
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 20), 1, 100)),
            "part": _csv(params.get("part") or ["snippet", "replies"]),
        }
        if params.get("thread_ids"):
            query["id"] = _csv(params["thread_ids"])
        elif params.get("channel_id"):
            query["allThreadsRelatedToChannelId"] = str(params["channel_id"])
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "list_channel_comment_threads requires one of: channel_id, thread_ids",
            )
        for src, dst in (
            ("moderation_status", "moderationStatus"),
            ("order", "order"),
            ("search_terms", "searchTerms"),
            ("text_format", "textFormat"),
            ("page_token", "pageToken"),
        ):
            if params.get(src):
                query[dst] = str(params[src])
        query.update(auth_q)
        payload = self._http().get_json(
            "/commentThreads", params=query, headers=headers
        )
        return self._wrap(payload, "comment_threads")

    def _delete_caption(self, params: dict, credentials: dict) -> dict:
        """captions.delete — cost: 50 units."""
        return self._delete(
            "/captions", str(_required(params, "caption_id")), credentials
        )

    # -- liveBroadcasts -------------------------------------------------------

    def _list_live_broadcasts(self, params: dict, credentials: dict) -> dict:
        """liveBroadcasts.list — cost: 1 unit. Own broadcasts only."""
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = self._paged_query(params)
        query["part"] = _csv(
            params.get("part") or ["snippet", "status", "contentDetails"]
        )
        if params.get("broadcast_ids"):
            query["id"] = _csv(params["broadcast_ids"])
        elif params.get("broadcast_status"):
            query["broadcastStatus"] = str(params["broadcast_status"])
        else:
            query["mine"] = "true"
        if params.get("broadcast_type"):
            query["broadcastType"] = str(params["broadcast_type"])
        query.update(auth_q)
        payload = self._http().get_json(
            "/liveBroadcasts", params=query, headers=headers
        )
        return self._wrap(payload, "broadcasts")

    def _create_live_broadcast(self, params: dict, credentials: dict) -> dict:
        """liveBroadcasts.insert — cost: 50 units."""
        _required(params, "title")
        _required(params, "scheduled_start_time")
        _required(params, "privacy_status")
        body: dict[str, Any] = {
            "snippet": _pick(params, _BROADCAST_SNIPPET_FIELDS),
            "status": _pick(params, _BROADCAST_STATUS_FIELDS),
        }
        parts = ["snippet", "status"]
        content = _pick(params, _BROADCAST_CONTENT_FIELDS)
        monitor = _pick(params, _BROADCAST_MONITOR_FIELDS)
        if monitor:
            content["monitorStream"] = monitor
        if content:
            body["contentDetails"] = content
            parts.append("contentDetails")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"part": _csv(parts)}
        query.update(auth_q)
        broadcast = self._http().post_json(
            "/liveBroadcasts", params=query, json=body, headers=headers
        )
        return {"broadcast": broadcast}

    def _update_live_broadcast(self, params: dict, credentials: dict) -> dict:
        """liveBroadcasts.update — cost: 51 units. Read-modify-write."""
        broadcast_id = str(_required(params, "broadcast_id"))
        snippet_changes = _pick(params, _BROADCAST_SNIPPET_FIELDS)
        status_changes = _pick(params, _BROADCAST_STATUS_FIELDS)
        content_changes = _pick(params, _BROADCAST_CONTENT_FIELDS)
        monitor_changes = _pick(params, _BROADCAST_MONITOR_FIELDS)
        if not (
            snippet_changes or status_changes or content_changes or monitor_changes
        ):
            raise ExecutionError(
                BAD_REQUEST, "update_live_broadcast requires a field to change"
            )
        auth_q, headers = self._auth(credentials, require_oauth=True)
        http = self._http()
        current = self._fetch_one(
            http,
            "/liveBroadcasts",
            broadcast_id,
            "snippet,status,contentDetails",
            auth_q,
            headers,
            "live broadcast",
        )
        body: dict[str, Any] = {
            "id": broadcast_id,
            "snippet": _merge(
                current.get("snippet", {}),
                _BROADCAST_SNIPPET_FIELDS.values(),
                snippet_changes,
            ),
        }
        parts = ["snippet"]
        if status_changes:
            body["status"] = _merge(
                current.get("status", {}),
                _BROADCAST_STATUS_FIELDS.values(),
                status_changes,
            )
            parts.append("status")
        if content_changes or monitor_changes:
            cur_content = current.get("contentDetails", {})
            content = _merge(
                cur_content,
                set(cur_content) - _BROADCAST_CONTENT_READONLY - {"monitorStream"},
                content_changes,
            )
            content["monitorStream"] = _merge(
                cur_content.get("monitorStream", {}),
                _BROADCAST_MONITOR_FIELDS.values(),
                monitor_changes,
            )
            body["contentDetails"] = content
            parts.append("contentDetails")
        query = {"part": _csv(parts)}
        query.update(auth_q)
        broadcast = http.put(
            "/liveBroadcasts", params=query, json=body, headers=headers
        ).json()
        return {"broadcast": broadcast}

    def _delete_live_broadcast(self, params: dict, credentials: dict) -> dict:
        """liveBroadcasts.delete — cost: 50 units."""
        return self._delete(
            "/liveBroadcasts", str(_required(params, "broadcast_id")), credentials
        )

    def _bind_live_broadcast(self, params: dict, credentials: dict) -> dict:
        """liveBroadcasts.bind — cost: 50 units. Omitting stream_id unbinds."""
        broadcast_id = str(_required(params, "broadcast_id"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"id": broadcast_id, "part": "id,snippet,contentDetails,status"}
        if params.get("stream_id"):
            query["streamId"] = str(params["stream_id"])
        query.update(auth_q)
        broadcast = self._http().post_json(
            "/liveBroadcasts/bind", params=query, headers=headers
        )
        return {"broadcast": broadcast}

    def _transition_live_broadcast(self, params: dict, credentials: dict) -> dict:
        """liveBroadcasts.transition — cost: 50 units. testing, live, complete."""
        broadcast_id = str(_required(params, "broadcast_id"))
        status = str(_required(params, "status"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {
            "id": broadcast_id,
            "broadcastStatus": status,
            "part": "id,snippet,status",
        }
        query.update(auth_q)
        broadcast = self._http().post_json(
            "/liveBroadcasts/transition", params=query, headers=headers
        )
        return {"broadcast": broadcast}

    def _insert_live_cuepoint(self, params: dict, credentials: dict) -> dict:
        """liveBroadcasts.insertCuepoint — triggers an ad break on a live broadcast."""
        broadcast_id = str(_required(params, "broadcast_id"))
        if (
            params.get("insertion_offset_time_ms") is not None
            and params.get("walltime_ms") is not None
        ):
            raise ExecutionError(
                BAD_REQUEST,
                "set only one of insertion_offset_time_ms or walltime_ms",
            )
        body: dict[str, Any] = {"cueType": "cueTypeAd"}
        if params.get("duration_secs") is not None:
            body["durationSecs"] = int(params["duration_secs"])
        if params.get("insertion_offset_time_ms") is not None:
            body["insertionOffsetTimeMs"] = str(int(params["insertion_offset_time_ms"]))
        if params.get("walltime_ms") is not None:
            body["walltimeMs"] = str(int(params["walltime_ms"]))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"id": broadcast_id}
        query.update(auth_q)
        cuepoint = self._http().post_json(
            "/liveBroadcasts/cuepoint", params=query, json=body, headers=headers
        )
        return {"cuepoint": cuepoint}

    # -- liveStreams ----------------------------------------------------------

    def _list_live_streams(self, params: dict, credentials: dict) -> dict:
        """liveStreams.list — cost: 1 unit. Stream keys are masked."""
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = self._paged_query(params)
        query["part"] = _csv(params.get("part") or ["snippet", "cdn", "status"])
        if params.get("stream_ids"):
            query["id"] = _csv(params["stream_ids"])
        else:
            query["mine"] = "true"
        query.update(auth_q)
        payload = self._http().get_json("/liveStreams", params=query, headers=headers)
        result = self._wrap(payload, "streams")
        result["streams"] = [_scrub_stream(s) for s in result["streams"]]
        return result

    def _create_live_stream(self, params: dict, credentials: dict) -> dict:
        """liveStreams.insert — cost: 50 units. Stream key is masked in the result."""
        title = str(_required(params, "title"))
        snippet = {"title": title}
        if params.get("description"):
            snippet["description"] = str(params["description"])
        body: dict[str, Any] = {
            "snippet": snippet,
            "cdn": {
                "ingestionType": str(params.get("ingestion_type") or "rtmp"),
                "resolution": str(params.get("resolution") or "variable"),
                "frameRate": str(params.get("frame_rate") or "variable"),
            },
        }
        parts = ["snippet", "cdn"]
        if params.get("is_reusable") is not None:
            body["contentDetails"] = {"isReusable": bool(params["is_reusable"])}
            parts.append("contentDetails")
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"part": _csv(parts)}
        query.update(auth_q)
        stream = self._http().post_json(
            "/liveStreams", params=query, json=body, headers=headers
        )
        return {"stream": _scrub_stream(stream)}

    def _update_live_stream(self, params: dict, credentials: dict) -> dict:
        """liveStreams.update — cost: 51 units. Title and description only."""
        stream_id = str(_required(params, "stream_id"))
        if params.get("title") is None and params.get("description") is None:
            raise ExecutionError(
                BAD_REQUEST, "update_live_stream requires title or description"
            )
        auth_q, headers = self._auth(credentials, require_oauth=True)
        http = self._http()
        current = self._fetch_one(
            http,
            "/liveStreams",
            stream_id,
            "snippet,cdn",
            auth_q,
            headers,
            "live stream",
        )
        snippet = _merge(
            current.get("snippet", {}),
            ("title", "description"),
            _pick(params, {"title": "title", "description": "description"}),
        )
        cdn = {
            k: current.get("cdn", {})[k]
            for k in ("ingestionType", "resolution", "frameRate")
            if k in current.get("cdn", {})
        }
        body = {"id": stream_id, "snippet": snippet, "cdn": cdn}
        query = {"part": "snippet,cdn"}
        query.update(auth_q)
        stream = http.put(
            "/liveStreams", params=query, json=body, headers=headers
        ).json()
        return {"stream": _scrub_stream(stream)}

    def _delete_live_stream(self, params: dict, credentials: dict) -> dict:
        """liveStreams.delete — cost: 50 units."""
        return self._delete(
            "/liveStreams", str(_required(params, "stream_id")), credentials
        )

    # -- liveChat -------------------------------------------------------------

    def _list_live_chat_messages(self, params: dict, credentials: dict) -> dict:
        """liveChatMessages.list — cost: 5 units. Poll at polling_interval_millis."""
        live_chat_id = str(_required(params, "live_chat_id"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query: dict[str, str] = {
            "liveChatId": live_chat_id,
            "part": _csv(params.get("part") or ["snippet", "authorDetails"]),
            "maxResults": str(_clamp(params.get("max_results", 500), 200, 2000)),
        }
        if params.get("page_token"):
            query["pageToken"] = str(params["page_token"])
        if params.get("hl"):
            query["hl"] = str(params["hl"])
        if params.get("profile_image_size") is not None:
            query["profileImageSize"] = str(
                _clamp(params["profile_image_size"], 16, 720)
            )
        query.update(auth_q)
        payload = self._http().get_json(
            "/liveChat/messages", params=query, headers=headers
        )
        return {
            "messages": payload.get("items", []),
            "next_page_token": payload.get("nextPageToken"),
            "polling_interval_millis": payload.get("pollingIntervalMillis"),
            "offline_at": payload.get("offlineAt"),
            "active_poll_item": payload.get("activePollItem"),
            "page_info": payload.get("pageInfo"),
        }

    def _send_live_chat_message(self, params: dict, credentials: dict) -> dict:
        """liveChatMessages.insert — cost: 20 units."""
        live_chat_id = str(_required(params, "live_chat_id"))
        text = str(_required(params, "text"))
        snippet = {
            "liveChatId": live_chat_id,
            "type": "textMessageEvent",
            "textMessageDetails": {"messageText": text},
        }
        return {"message": self._insert_chat_message(snippet, credentials)}

    def _create_live_chat_poll(self, params: dict, credentials: dict) -> dict:
        """liveChatMessages.insert(pollEvent) — cost: 20 units."""
        live_chat_id = str(_required(params, "live_chat_id"))
        question = str(_required(params, "question"))
        options = _required(params, "options")
        if not 2 <= len(options) <= 4:
            raise ExecutionError(BAD_REQUEST, "options must have 2 to 4 entries")
        snippet = {
            "liveChatId": live_chat_id,
            "type": "pollEvent",
            "pollDetails": {
                "metadata": {
                    "questionText": question,
                    "options": [{"optionText": str(o)} for o in options],
                }
            },
        }
        return {"message": self._insert_chat_message(snippet, credentials)}

    def _insert_chat_message(self, snippet: dict, credentials: dict) -> Any:
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"part": "snippet"}
        query.update(auth_q)
        return self._http().post_json(
            "/liveChat/messages",
            params=query,
            json={"snippet": snippet},
            headers=headers,
        )

    def _close_live_chat_poll(self, params: dict, credentials: dict) -> dict:
        """liveChatMessages.transition — cost: 20 units. Ends an active poll."""
        poll_id = str(_required(params, "poll_id"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"id": poll_id, "status": "closed"}
        query.update(auth_q)
        message = self._http().post_json(
            "/liveChat/messages/transition", params=query, headers=headers
        )
        return {"message": message}

    def _delete_live_chat_message(self, params: dict, credentials: dict) -> dict:
        """liveChatMessages.delete — cost: 50 units."""
        return self._delete(
            "/liveChat/messages", str(_required(params, "message_id")), credentials
        )

    def _list_live_chat_moderators(self, params: dict, credentials: dict) -> dict:
        """liveChatModerators.list — cost: 50 units."""
        live_chat_id = str(_required(params, "live_chat_id"))
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = self._paged_query(params)
        query["part"] = "snippet"
        query["liveChatId"] = live_chat_id
        query.update(auth_q)
        payload = self._http().get_json(
            "/liveChat/moderators", params=query, headers=headers
        )
        return self._wrap(payload, "moderators")

    def _add_live_chat_moderator(self, params: dict, credentials: dict) -> dict:
        """liveChatModerators.insert — cost: 50 units."""
        body = {
            "snippet": {
                "liveChatId": str(_required(params, "live_chat_id")),
                "moderatorDetails": {"channelId": str(_required(params, "channel_id"))},
            }
        }
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"part": "snippet"}
        query.update(auth_q)
        moderator = self._http().post_json(
            "/liveChat/moderators", params=query, json=body, headers=headers
        )
        return {"moderator": moderator}

    def _remove_live_chat_moderator(self, params: dict, credentials: dict) -> dict:
        """liveChatModerators.delete — cost: 50 units."""
        return self._delete(
            "/liveChat/moderators", str(_required(params, "moderator_id")), credentials
        )

    def _ban_live_chat_user(self, params: dict, credentials: dict) -> dict:
        """liveChatBans.insert — cost: 50 units."""
        ban_type = str(params.get("type") or "permanent")
        snippet: dict[str, Any] = {
            "liveChatId": str(_required(params, "live_chat_id")),
            "type": ban_type,
            "bannedUserDetails": {"channelId": str(_required(params, "channel_id"))},
        }
        if ban_type == "temporary":
            snippet["banDurationSeconds"] = str(
                int(_required(params, "ban_duration_seconds"))
            )
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = {"part": "snippet"}
        query.update(auth_q)
        ban = self._http().post_json(
            "/liveChat/bans", params=query, json={"snippet": snippet}, headers=headers
        )
        return {"ban": ban}

    def _unban_live_chat_user(self, params: dict, credentials: dict) -> dict:
        """liveChatBans.delete — cost: 50 units."""
        return self._delete(
            "/liveChat/bans", str(_required(params, "ban_id")), credentials
        )

    def _list_super_chat_events(self, params: dict, credentials: dict) -> dict:
        """superChatEvents.list — cost: 1 unit. Super Chats on the user's channel."""
        auth_q, headers = self._auth(credentials, require_oauth=True)
        query = self._paged_query(params)
        query["part"] = "snippet"
        if params.get("hl"):
            query["hl"] = str(params["hl"])
        query.update(auth_q)
        payload = self._http().get_json(
            "/superChatEvents", params=query, headers=headers
        )
        return self._wrap(payload, "super_chat_events")


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value: Optional[Any], low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _csv(value: Any) -> str:
    if isinstance(value, list):
        return ",".join(str(v) for v in value)
    return str(value)


def _pick(params: dict, mapping: dict) -> dict:
    return {
        dst: params[src] for src, dst in mapping.items() if params.get(src) is not None
    }


def _merge(current: dict, writable: Any, changes: dict) -> dict:
    merged = {k: current[k] for k in writable if k in current}
    merged.update(changes)
    return merged


def _section_content(params: dict) -> dict:
    content: dict[str, list] = {}
    if params.get("playlist_ids") is not None:
        content["playlists"] = [str(p) for p in params["playlist_ids"]]
    if params.get("channel_ids") is not None:
        content["channels"] = [str(c) for c in params["channel_ids"]]
    return content


def _path_id(value: Any, name: str) -> str:
    text = str(value)
    if not _ID_SEGMENT.fullmatch(text) or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {text!r}")
    return quote(text, safe="")


def _scrub_stream(stream: Any) -> Any:
    if not isinstance(stream, dict):
        return stream
    cdn = stream.get("cdn")
    if isinstance(cdn, dict) and isinstance(cdn.get("ingestionInfo"), dict):
        # streamName is the stream key: anyone holding it can broadcast as the channel.
        cdn = {**cdn, "ingestionInfo": scrub.mask(cdn["ingestionInfo"], "streamName")}
        stream = {**stream, "cdn": cdn}
    details = stream.get("contentDetails")
    if isinstance(details, dict):
        # closedCaptionsIngestionUrl embeds a per-stream caption upload key.
        stream = {
            **stream,
            "contentDetails": scrub.drop(details, ["closedCaptionsIngestionUrl"]),
        }
    return stream


def _multipart_related(resource: dict, content: bytes, boundary: str) -> tuple:
    head = (
        f"--{boundary}\r\n"
        "Content-Type: application/json; charset=UTF-8\r\n\r\n"
        f"{json.dumps(resource)}\r\n"
        f"--{boundary}\r\n"
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode("utf-8")
    tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
    return head + content + tail, f"multipart/related; boundary={boundary}"


def _localize(query: dict, params: dict, video_sizes: bool = False) -> None:
    if params.get("hl"):
        query["hl"] = str(params["hl"])
    if video_sizes:
        for src, dst in (("max_width", "maxWidth"), ("max_height", "maxHeight")):
            if params.get(src) is not None:
                query[dst] = str(int(params[src]))
