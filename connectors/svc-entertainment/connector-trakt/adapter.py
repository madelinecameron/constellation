"""Trakt.tv connector adapter — pure business logic, no gRPC/proto.

Auth model: OAuth 2.0 bearer (``credentials["access_token"]``) PLUS two
provider headers required on every call: ``trakt-api-version: 2`` and
``trakt-api-key: <client_id>``. The client ID is read from the
``TRAKT_CLIENT_ID`` env var at adapter init (also used for refresh).

Trakt has no per-grant OAuth scopes — the token covers the full surface.
Capability gating happens at the allowlist / policy layer.

Pagination is conveyed via response headers (``X-Pagination-Page``,
``-Limit``, ``-Page-Count``, ``-Item-Count``) for list endpoints. The
adapter surfaces those as top-level JSON fields next to ``items``.

Docs: https://trakt.docs.apiary.io/
"""

import os
from typing import Any, Optional
from urllib.parse import quote

import requests

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    OAuth2Client,
    from_credentials,
    probe_verify,
    scrub,
)

API_BASE = "https://api.trakt.tv"
TOKEN_URL = "https://api.trakt.tv/oauth/token"

_LIST_TYPES = ("movies", "shows", "seasons", "episodes")
_ITEM_KEYS = _LIST_TYPES

_MEDIA_TARGETS = ("movie", "show", "season", "episode")
_TITLE_TARGETS = ("movie", "show")
_COMMENT_SORTS = (
    "newest",
    "oldest",
    "likes",
    "replies",
    "highest",
    "lowest",
    "plays",
)
_LIST_KINDS = ("all", "personal", "official", "watchlist", "favorites")
_LIST_SORTS = ("popular", "likes", "comments", "items", "added", "updated")
_CHART_MEDIA = {
    "trending": ("movies", "shows", "media"),
    "popular": ("movies", "shows", "media"),
    "anticipated": ("movies", "shows", "media"),
    "hot": ("movies", "shows"),
    "watched": ("movies", "shows"),
    "played": ("movies", "shows"),
    "collected": ("movies", "shows"),
    "favorited": ("movies", "shows"),
    "streaming": ("movies", "shows"),
}
_CHART_PERIODS = {
    "watched": ("daily", "weekly", "monthly", "yearly", "all"),
    "played": ("daily", "weekly", "monthly", "yearly", "all"),
    "collected": ("daily", "weekly", "monthly", "yearly", "all"),
    "favorited": ("daily", "weekly", "monthly", "yearly", "all"),
    "streaming": ("daily", "weekly", "monthly"),
}
_HIDDEN_SECTIONS = (
    "calendar",
    "progress_watched",
    "progress_collected",
    "recommendations",
    "comments",
    "dropped",
)
_REACTIONS = ("like", "dislike", "love", "laugh", "shocked", "bravo", "spoiler")
_COMMENT_REPORT_REASONS = (
    "spoilers",
    "language",
    "abusive",
    "spam",
    "bigotry",
    "political",
    "offtopic",
    "support",
    "duplicate",
    "too_short",
    "other",
)
_LIST_ITEM_TYPES = ("movie", "show", "season", "episode")
_LIST_ITEM_SORTS = (
    "rank",
    "added",
    "title",
    "released",
    "runtime",
    "popularity",
    "percentage",
    "votes",
    "my_rating",
    "random",
    "watched",
    "collected",
)
_CALENDAR_KINDS = {
    "shows": "shows",
    "new-shows": "shows/new",
    "season-premieres": "shows/premieres",
    "finales": "shows/finales",
    "movies": "movies",
    "streaming": "streaming",
    "dvd": "dvd",
    "media": "media",
}
_NOTE_TYPES = (
    "all",
    "movies",
    "shows",
    "seasons",
    "episodes",
    "people",
    "history",
    "collection",
    "ratings",
)
_MEDIA_REPORT_REASONS = (
    "duplicate",
    "remove",
    "data_refresh",
    "metadata",
    "adult",
    "runtime",
    "language",
    "spam",
    "tmdb",
    "other",
)
_REPORT_REASONS = {
    "movie": _MEDIA_REPORT_REASONS,
    "show": _MEDIA_REPORT_REASONS,
    "season": _MEDIA_REPORT_REASONS,
    "episode": _MEDIA_REPORT_REASONS,
    "person": tuple(r for r in _MEDIA_REPORT_REASONS if r != "runtime"),
    "user": ("spam", "adult", "language", "other"),
}
_SMART_LIST_SOURCES = (
    "trending",
    "popular",
    "anticipated",
    "recommendations",
    "discover",
    "watchlist",
    "library",
)
_SMART_LIST_SORTS = (
    "rank",
    "random",
    "title",
    "released",
    "runtime",
    "percentage",
    "votes",
    "imdb_rating",
    "imdb_votes",
    "tmdb_rating",
    "tmdb_votes",
    "rt_tomatometer",
    "rt_audience",
    "metascore",
    "added",
)
_DISCOVERY_FILTERS = (
    "genres",
    "subgenres",
    "years",
    "ratings",
    "runtimes",
    "countries",
    "certifications",
    "statuses",
    "start_date",
    "end_date",
    "watchnow",
    "theme",
    "parental_nudity",
    "parental_violence",
    "parental_profanity",
    "parental_alcohol",
    "parental_frightening",
    "parental_include_unrated",
    "ignore_watched",
    "ignore_collected",
    "ignore_watchlisted",
)
_MEDIA_FILTERS = tuple(
    k for k in _DISCOVERY_FILTERS if k != "theme" and not k.startswith("ignore_")
)
_CALENDAR_FILTERS = tuple(
    k for k in _DISCOVERY_FILTERS if k not in ("start_date", "end_date", "theme")
) + ("group",)
_HOT_RELEASE_FILTERS = tuple(
    k for k in _CALENDAR_FILTERS if not k.startswith("ignore_")
) + ("type",)
_SMART_LIST_FILTERS = tuple(
    k for k in _MEDIA_FILTERS if k not in ("start_date", "end_date")
) + (
    "ignore_watched",
    "ignore_watchlisted",
    "released_within_days",
    "tmdb_ratings",
    "metascores",
    "votes",
    "imdb_votes",
    "studios",
    "people",
    "people_operator",
    "people_role",
    "watchnow_country",
)
_PARENTAL_FILTERS = (
    "watchnow",
    "parental_nudity",
    "parental_violence",
    "parental_profanity",
    "parental_alcohol",
    "parental_frightening",
    "parental_include_unrated",
)
_COLLECTION_FILTERS = _PARENTAL_FILTERS + (
    "ignore_watched",
    "ignore_collected",
    "ignore_watchlisted",
)
_RECOMMENDATION_FILTERS = _PARENTAL_FILTERS + (
    "watch_window",
    "ignore_watched",
    "ignore_watchlisted",
)
_HIDE_VALUES = (
    "unwatched",
    "collected",
    "uncollected",
    "rated",
    "unrated",
    "unreleased",
    "noreleasedate",
    "ended",
    "airing",
    "unwatchlisted",
    "listed",
    "notes",
    "nonotes",
)


class TraktAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("TRAKT_CLIENT_ID", "")
        self.client_secret = client_secret or os.environ.get("TRAKT_CLIENT_SECRET", "")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "trakt.get_me": self._get_me,
            "trakt.get_watching": self._get_watching,
            "trakt.list_history": self._list_history,
            "trakt.list_watchlist": self._list_watchlist,
            "trakt.add_to_watchlist": self._add_to_watchlist,
            "trakt.remove_from_watchlist": self._remove_from_watchlist,
            "trakt.add_to_history": self._add_to_history,
            "trakt.remove_from_history": self._remove_from_history,
            "trakt.list_user_lists": self._list_user_lists,
            "trakt.get_list_items": self._get_list_items,
            "trakt.create_list": self._create_list,
            "trakt.update_list": self._update_list,
            "trakt.delete_list": self._delete_list,
            "trakt.add_to_list": self._add_to_list,
            "trakt.remove_from_list": self._remove_from_list,
            "trakt.list_ratings": self._list_ratings,
            "trakt.add_rating": self._add_rating,
            "trakt.remove_rating": self._remove_rating,
            "trakt.checkin": self._checkin,
            "trakt.delete_checkin": self._delete_checkin,
            "trakt.scrobble": self._scrobble,
            "trakt.search": self._search,
            "trakt.list_recommendations": self._list_recommendations,
            "trakt.list_calendar": self._list_calendar,
            "trakt.list_progress": self._list_progress,
            "trakt.add_to_collection": self._add_to_collection,
            "trakt.remove_from_collection": self._remove_from_collection,
            "trakt.get_movie": self._get_movie,
            "trakt.get_show": self._get_show,
            "trakt.list_seasons": self._list_seasons,
            "trakt.get_season": self._get_season,
            "trakt.list_season_episodes": self._list_season_episodes,
            "trakt.get_episode": self._get_episode,
            "trakt.get_person": self._get_person,
            "trakt.list_person_credits": self._list_person_credits,
            "trakt.get_media_ratings": self._get_media_ratings,
            "trakt.get_media_stats": self._get_media_stats,
            "trakt.list_media_watchers": self._list_media_watchers,
            "trakt.list_media_people": self._list_media_people,
            "trakt.list_media_comments": self._list_media_comments,
            "trakt.list_media_lists": self._list_media_lists,
            "trakt.list_media_translations": self._list_media_translations,
            "trakt.list_media_videos": self._list_media_videos,
            "trakt.list_media_aliases": self._list_media_aliases,
            "trakt.list_media_studios": self._list_media_studios,
            "trakt.get_media_sentiments": self._get_media_sentiments,
            "trakt.list_related": self._list_related,
            "trakt.list_movie_releases": self._list_movie_releases,
            "trakt.list_show_certifications": self._list_show_certifications,
            "trakt.get_next_episode": self._get_next_episode,
            "trakt.get_last_episode": self._get_last_episode,
            "trakt.list_chart": self._list_chart,
            "trakt.list_box_office": self._list_box_office,
            "trakt.list_updates": self._list_updates,
            "trakt.list_genres": self._list_genres,
            "trakt.list_countries": self._list_countries,
            "trakt.list_languages": self._list_languages,
            "trakt.list_certifications": self._list_certifications,
            "trakt.list_networks": self._list_networks,
            "trakt.list_trending_searches": self._list_trending_searches,
            "trakt.add_recent_search": self._add_recent_search,
            "trakt.get_last_activities": self._get_last_activities,
            "trakt.list_playback": self._list_playback,
            "trakt.remove_playback": self._remove_playback,
            "trakt.list_watched": self._list_watched,
            "trakt.list_collection": self._list_collection,
            "trakt.list_up_next": self._list_up_next,
            "trakt.list_watched_progress": self._list_watched_progress,
            "trakt.get_show_progress": self._get_show_progress,
            "trakt.reset_show_progress": self._reset_show_progress,
            "trakt.undo_show_progress_reset": self._undo_show_progress_reset,
            "trakt.list_favorites": self._list_favorites,
            "trakt.add_to_favorites": self._add_to_favorites,
            "trakt.remove_from_favorites": self._remove_from_favorites,
            "trakt.reorder_favorites": self._reorder_favorites,
            "trakt.update_favorite_item": self._update_favorite_item,
            "trakt.reorder_watchlist": self._reorder_watchlist,
            "trakt.update_watchlist_item": self._update_watchlist_item,
            "trakt.update_watchlist_items": self._update_watchlist_items,
            "trakt.hide_recommendation": self._hide_recommendation,
            "trakt.list_hidden_items": self._list_hidden_items,
            "trakt.hide_items": self._hide_items,
            "trakt.unhide_items": self._unhide_items,
            "trakt.get_user": self._get_user,
            "trakt.get_user_stats": self._get_user_stats,
            "trakt.get_user_watching": self._get_user_watching,
            "trakt.list_followers": self._list_followers,
            "trakt.list_following": self._list_following,
            "trakt.list_friends": self._list_friends,
            "trakt.follow_user": self._follow_user,
            "trakt.unfollow_user": self._unfollow_user,
            "trakt.block_user": self._block_user,
            "trakt.unblock_user": self._unblock_user,
            "trakt.list_blocked_users": self._list_blocked_users,
            "trakt.list_follow_requests": self._list_follow_requests,
            "trakt.approve_follow_request": self._approve_follow_request,
            "trakt.deny_follow_request": self._deny_follow_request,
            "trakt.list_user_likes": self._list_user_likes,
            "trakt.list_user_comments": self._list_user_comments,
            "trakt.get_month_in_review": self._get_month_in_review,
            "trakt.get_year_in_review": self._get_year_in_review,
            "trakt.get_settings": self._get_settings,
            "trakt.update_settings": self._update_settings,
            "trakt.list_saved_filters": self._list_saved_filters,
            "trakt.get_comment": self._get_comment,
            "trakt.get_comment_item": self._get_comment_item,
            "trakt.list_comment_replies": self._list_comment_replies,
            "trakt.list_comment_likes": self._list_comment_likes,
            "trakt.post_comment": self._post_comment,
            "trakt.reply_to_comment": self._reply_to_comment,
            "trakt.update_comment": self._update_comment,
            "trakt.delete_comment": self._delete_comment,
            "trakt.like_comment": self._like_comment,
            "trakt.unlike_comment": self._unlike_comment,
            "trakt.get_comment_reaction_summary": self._get_comment_reaction_summary,
            "trakt.list_comment_reactions": self._list_comment_reactions,
            "trakt.add_comment_reaction": self._add_comment_reaction,
            "trakt.remove_comment_reaction": self._remove_comment_reaction,
            "trakt.list_comments_feed": self._list_comments_feed,
            "trakt.list_my_comment_reactions": self._list_my_comment_reactions,
            "trakt.report_comment": self._report_comment,
            "trakt.get_list": self._get_list,
            "trakt.list_list_collaborations": self._list_list_collaborations,
            "trakt.reorder_lists": self._reorder_lists,
            "trakt.reorder_list_items": self._reorder_list_items,
            "trakt.update_list_item": self._update_list_item,
            "trakt.list_popular_lists": self._list_popular_lists,
            "trakt.get_public_list": self._get_public_list,
            "trakt.list_public_list_items": self._list_public_list_items,
            "trakt.list_list_comments": self._list_list_comments,
            "trakt.list_list_likes": self._list_list_likes,
            "trakt.like_list": self._like_list,
            "trakt.unlike_list": self._unlike_list,
            "trakt.report_list": self._report_list,
            "trakt.list_hot_releases": self._list_hot_releases,
            "trakt.list_notes": self._list_notes,
            "trakt.create_note": self._create_note,
            "trakt.get_note": self._get_note,
            "trakt.get_note_item": self._get_note_item,
            "trakt.update_note": self._update_note,
            "trakt.delete_note": self._delete_note,
            "trakt.report_item": self._report_item,
            "trakt.refresh_justwatch_links": self._refresh_justwatch_links,
            "trakt.list_smart_lists": self._list_smart_lists,
            "trakt.get_smart_list": self._get_smart_list,
            "trakt.list_smart_list_items": self._list_smart_list_items,
            "trakt.create_smart_list": self._create_smart_list,
            "trakt.update_smart_list": self._update_smart_list,
            "trakt.delete_smart_list": self._delete_smart_list,
            "trakt.list_smart_list_templates": self._list_smart_list_templates,
            "trakt.list_smart_list_drafts": self._list_smart_list_drafts,
            "trakt.get_list_smart_draft": self._get_list_smart_draft,
            "trakt.convert_list_to_smart_list": self._convert_list_to_smart_list,
            "trakt.list_user_list_comments": self._list_user_list_comments,
            "trakt.list_data_syncs": self._list_data_syncs,
            "trakt.get_data_sync": self._get_data_sync,
            "trakt.undo_data_sync": self._undo_data_sync,
            "trakt.list_data_sync_items": self._list_data_sync_items,
            "trakt.get_plex_settings": self._get_plex_settings,
            "trakt.update_plex_settings": self._update_plex_settings,
            "trakt.disconnect_plex": self._disconnect_plex,
            "trakt.list_plex_servers": self._list_plex_servers,
            "trakt.get_plex_server": self._get_plex_server,
            "trakt.sync_plex": self._sync_plex,
            "trakt.list_streaming_connections": self._list_streaming_connections,
            "trakt.refresh_streaming_service": self._refresh_streaming_service,
            "trakt.disconnect_streaming_service": self._disconnect_streaming_service,
            "trakt.list_team_members": self._list_team_members,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "trakt.get_me", credentials)

    # -- Auth plumbing --------------------------------------------------------

    def _oauth(self, credentials: dict) -> OAuth2Client:
        if not credentials.get("access_token"):
            raise ExecutionError(
                BAD_REQUEST, "missing credentials: provide access_token"
            )
        if not self.client_id:
            raise ExecutionError(
                BAD_REQUEST,
                "TRAKT_CLIENT_ID env var not configured — required for trakt-api-key header",
            )
        return OAuth2Client(
            from_credentials(credentials),
            token_endpoint=TOKEN_URL,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        """Return ``(client, headers)`` with the three required Trakt headers."""
        oauth = self._oauth(credentials)
        headers = {
            **oauth.auth_header(),
            "trakt-api-version": "2",
            "trakt-api-key": self.client_id,
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    # -- Identity -------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/users/me", params={"extended": "full"}, headers=headers
        )
        # No api_token / refresh_token echoed by Trakt's /users/me — no scrub needed.
        return {"user": payload or {}}

    def _get_watching(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get("/users/me/watching", headers=headers)
        # Trakt returns 204 (no body) when nothing is playing.
        if resp.status_code == 204 or not resp.content:
            return {"watching": None}
        return {"watching": resp.json()}

    # -- History --------------------------------------------------------------

    def _list_history(self, params: dict, credentials: dict) -> dict:
        h_type = _enum(params.get("type") or "movies", _LIST_TYPES, "type")
        path = f"/users/{_user(params)}/history/{h_type}"
        if params.get("id"):
            path = f"{path}/{_seg(params['id'], 'id')}"
        return self._paginated_list(
            credentials,
            path,
            params,
            extra_query={
                **_history_window(params),
                **_extended(params),
                **(
                    {} if params.get("id") else _filter_query(params, _PARENTAL_FILTERS)
                ),
            },
        )

    def _add_to_history(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/history", body, credentials)

    def _remove_from_history(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params, allow_ids=True)
        return self._sync_post("/sync/history/remove", body, credentials)

    # -- Watchlist ------------------------------------------------------------

    def _list_watchlist(self, params: dict, credentials: dict) -> dict:
        path = f"/users/{_user(params)}/watchlist"
        if params.get("type"):
            path = f"{path}/{_enum(params['type'], _LIST_TYPES, 'type')}"
        if params.get("sort"):
            path = f"{path}/{_enum(params['sort'], ('rank', 'added', 'released', 'title'), 'sort')}"
            if params.get("sort_how") and params.get("type"):
                path = (
                    f"{path}/{_enum(params['sort_how'], ('asc', 'desc'), 'sort_how')}"
                )
        q = {**_extended(params), **_filter_query(params, _COLLECTION_FILTERS)}
        if params.get("hide"):
            q["hide"] = _enum(params["hide"], _HIDE_VALUES, "hide")
        return self._paginated_list(credentials, path, params, extra_query=q)

    def _add_to_watchlist(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/watchlist", body, credentials)

    def _remove_from_watchlist(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/watchlist/remove", body, credentials)

    # -- User lists -----------------------------------------------------------

    def _list_user_lists(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        sort_q = _filter_query(params, ("sort_by", "sort_how"))
        payload = http.get_json(
            f"/users/{_user(params)}/lists", params=sort_q or None, headers=headers
        )
        return {"lists": payload or []}

    def _get_list_items(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        path = _list_items_path(f"/users/me/lists/{list_id}/items", params)
        q = {**_extended(params), **_filter_query(params, _COLLECTION_FILTERS)}
        return self._paginated_list(credentials, path, params, extra_query=q)

    def _create_list(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        body: dict[str, Any] = {"name": str(name)}
        for k in (
            "description",
            "privacy",
            "display_numbers",
            "allow_comments",
            "sort_by",
            "sort_how",
        ):
            if params.get(k) is not None:
                body[k] = params[k]
        http, headers = self._http(credentials)
        return (
            http.post(
                "/users/me/lists",
                json=body,
                headers={**headers, "Content-Type": "application/json"},
            ).json()
            or {}
        )

    def _update_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        body: dict[str, Any] = {}
        for k in (
            "name",
            "description",
            "privacy",
            "display_numbers",
            "allow_comments",
            "sort_by",
            "sort_how",
        ):
            if params.get(k) is not None:
                body[k] = params[k]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_list requires at least one field to update"
            )
        http, headers = self._http(credentials)
        return (
            http.put(
                f"/users/me/lists/{list_id}",
                json=body,
                headers={**headers, "Content-Type": "application/json"},
            ).json()
            or {}
        )

    def _delete_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        http, headers = self._http(credentials)
        http.delete(f"/users/me/lists/{list_id}", headers=headers)
        return {"ok": True}

    def _add_to_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        body = _items_body(params)
        http, headers = self._http(credentials)
        return (
            http.post(
                f"/users/me/lists/{list_id}/items",
                json=body,
                headers={**headers, "Content-Type": "application/json"},
            ).json()
            or {}
        )

    def _remove_from_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        body = _items_body(params)
        http, headers = self._http(credentials)
        return (
            http.post(
                f"/users/me/lists/{list_id}/items/remove",
                json=body,
                headers={**headers, "Content-Type": "application/json"},
            ).json()
            or {}
        )

    # -- Ratings --------------------------------------------------------------

    def _list_ratings(self, params: dict, credentials: dict) -> dict:
        r_type = params.get("type") or "all"
        if r_type != "all":
            _enum(r_type, _LIST_TYPES, "type")
        path = f"/users/{_user(params)}/ratings/{r_type}"
        if params.get("rating") is not None:
            rating = int(params["rating"])
            if rating < 1 or rating > 10:
                raise ExecutionError(BAD_REQUEST, "rating must be between 1 and 10")
            path = f"{path}/{rating}"
        return self._paginated_list(
            credentials, path, params, extra_query=_extended(params)
        )

    def _add_rating(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/ratings", body, credentials)

    def _remove_rating(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/ratings/remove", body, credentials)

    # -- Check-in / scrobble --------------------------------------------------

    def _checkin(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        for k in ("movie", "episode", "sharing", "message", "app_version"):
            if params.get(k) is not None:
                body[k] = params[k]
        if "movie" not in body and "episode" not in body:
            raise ExecutionError(
                BAD_REQUEST, "checkin requires movie or episode object"
            )
        http, headers = self._http(credentials)
        resp = http.post(
            "/checkin",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        # Trakt rejects re-checkins inside the 5-minute debounce window with 409.
        # Surface as BAD_REQUEST (non-retryable) per spec.
        if resp.status_code == 409:
            raise ExecutionError(
                BAD_REQUEST,
                "checkin conflict: an active check-in already exists or debounce window hit",
            )
        return resp.json() if resp.content else {}

    def _delete_checkin(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        http.delete("/checkin", headers=headers)
        return {"ok": True}

    def _scrobble(self, params: dict, credentials: dict) -> dict:
        action = _enum(
            _required(params, "action"), ("start", "pause", "stop"), "action"
        )
        progress = _required(params, "progress")
        body: dict[str, Any] = {"progress": float(progress)}
        for k in ("movie", "episode", "app_version"):
            if params.get(k) is not None:
                body[k] = params[k]
        if "movie" not in body and "episode" not in body:
            raise ExecutionError(
                BAD_REQUEST, "scrobble requires movie or episode object"
            )
        http, headers = self._http(credentials)
        resp = http.post(
            f"/scrobble/{action}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        # 409 = duplicate scrobble inside 5-minute window — surface as BAD_REQUEST.
        if resp.status_code == 409:
            raise ExecutionError(
                BAD_REQUEST,
                "scrobble conflict: same media scrobbled within 5-minute debounce",
            )
        return resp.json() if resp.content else {}

    # -- Search / discovery ---------------------------------------------------

    def _search(self, params: dict, credentials: dict) -> dict:
        s_type = _enum(
            _required(params, "type"),
            ("movie", "show", "episode", "person", "list"),
            "type",
        )
        query = _required(params, "query")
        path = f"/search/{s_type}"
        q: dict[str, str] = {}
        id_type = params.get("id_type")
        if id_type:
            id_type = _enum(id_type, ("trakt", "imdb", "tmdb", "tvdb"), "id_type")
            path = f"/search/{id_type}/{_seg(query, 'query')}"
            if s_type:
                q["type"] = s_type
        else:
            if params.get("exact"):
                _enum(s_type, _TITLE_TARGETS, "type")
                path = f"/search/{s_type}/exact"
            q["query"] = str(query)
            if params.get("fields"):
                q["fields"] = str(params["fields"])
        q.update(_extended(params))
        q["page"] = str(params.get("page") or 1)
        q["limit"] = str(_clamp(params.get("limit", 20), 1, 100))
        http, headers = self._http(credentials)
        resp = http.get(path, params=q, headers=headers)
        return {
            "results": resp.json() if resp.content else [],
            **_pagination_from(resp),
        }

    def _list_recommendations(self, params: dict, credentials: dict) -> dict:
        r_type = _enum(_required(params, "type"), ("movies", "shows"), "type")
        q: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 10), 1, 100)),
        }
        if params.get("ignore_collected") is not None:
            q["ignore_collected"] = "true" if params["ignore_collected"] else "false"
        q.update(_extended(params))
        q.update(_filter_query(params, _RECOMMENDATION_FILTERS))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/recommendations/{r_type}", params=q, headers=headers)
        return {"items": payload or []}

    def _list_calendar(self, params: dict, credentials: dict) -> dict:
        kind = _enum(params.get("kind") or "shows", tuple(_CALENDAR_KINDS), "kind")
        target = _enum(params.get("target") or "my", ("my", "all"), "target")
        days = _calendar_days(params)
        path = f"/calendars/{target}/{_CALENDAR_KINDS[kind]}"
        if params.get("start_date"):
            path = f"{path}/{_seg(params['start_date'], 'start_date')}/{days}"
        q = {
            **_extended(params),
            **_filter_query(params, _CALENDAR_FILTERS),
        }
        return self._list(credentials, path, q)

    def _list_hot_releases(self, params: dict, credentials: dict) -> dict:
        kind = _enum(
            params.get("kind") or "all", ("all", "premieres", "finales", "new"), "kind"
        )
        start = _seg(_required(params, "start_date"), "start_date")
        days = _calendar_days(params)
        path = "/calendars/releases/hot"
        if kind != "all":
            path = f"{path}/{kind}"
        if params.get("type"):
            _enum(params["type"], ("movie", "show"), "type")
        q = {**_extended(params), **_filter_query(params, _HOT_RELEASE_FILTERS)}
        return self._list(credentials, f"{path}/{start}/{days}", q)

    def _list_progress(self, params: dict, credentials: dict) -> dict:
        sort = _enum(
            params.get("sort") or "last_watched",
            ("last_watched", "watched", "title"),
            "sort",
        )
        q = {"extended": "noseasons", "sort": sort}
        http, headers = self._http(credentials)
        payload = http.get_json("/users/me/watched/shows", params=q, headers=headers)
        return {"shows": payload or []}

    # -- Collection -----------------------------------------------------------

    def _add_to_collection(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/collection", body, credentials)

    def _remove_from_collection(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/collection/remove", body, credentials)

    # -- Catalog: movies, shows, seasons, episodes, people ---------------------

    def _get_movie(self, params: dict, credentials: dict) -> dict:
        movie_id = _seg(_required(params, "movie_id"), "movie_id")
        return {
            "movie": self._get(credentials, f"/movies/{movie_id}", _extended(params))
        }

    def _get_show(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        return {"show": self._get(credentials, f"/shows/{show_id}", _extended(params))}

    def _list_seasons(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        return self._list(credentials, f"/shows/{show_id}/seasons", _extended(params))

    def _get_season(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        season = _int_param(params, "season", low=0)
        return {
            "season": self._get(
                credentials,
                f"/shows/{show_id}/seasons/{season}/info",
                _extended(params),
            )
        }

    def _list_season_episodes(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        season = _int_param(params, "season", low=0)
        return self._list(
            credentials, f"/shows/{show_id}/seasons/{season}", _extended(params)
        )

    def _get_episode(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        season = _int_param(params, "season", low=0)
        episode = _int_param(params, "episode", low=0)
        return {
            "episode": self._get(
                credentials,
                f"/shows/{show_id}/seasons/{season}/episodes/{episode}",
                _extended(params),
            )
        }

    def _get_person(self, params: dict, credentials: dict) -> dict:
        person_id = _seg(_required(params, "person_id"), "person_id")
        return {
            "person": self._get(credentials, f"/people/{person_id}", _extended(params))
        }

    def _list_person_credits(self, params: dict, credentials: dict) -> dict:
        person_id = _seg(_required(params, "person_id"), "person_id")
        kind = _enum(
            params.get("media_type") or "movies", ("movies", "shows"), "media_type"
        )
        return {
            "credits": self._get(
                credentials, f"/people/{person_id}/{kind}", _extended(params)
            )
            or {}
        }

    def _get_media_ratings(self, params: dict, credentials: dict) -> dict:
        q = {"extended": "all"} if params.get("include_external") else None
        return {"ratings": self._get(credentials, f"{_media_path(params)}/ratings", q)}

    def _get_media_stats(self, params: dict, credentials: dict) -> dict:
        return {"stats": self._get(credentials, f"{_media_path(params)}/stats")}

    def _list_media_watchers(self, params: dict, credentials: dict) -> dict:
        return self._list(
            credentials, f"{_media_path(params)}/watching", _extended(params)
        )

    def _list_media_people(self, params: dict, credentials: dict) -> dict:
        return {
            "people": self._get(
                credentials, f"{_media_path(params)}/people", _extended(params)
            )
            or {}
        }

    def _list_media_comments(self, params: dict, credentials: dict) -> dict:
        sort = _enum(params.get("sort") or "newest", _COMMENT_SORTS, "sort")
        q = _extended(params)
        if params.get("language"):
            q["language"] = str(params["language"])
        return self._paginated_list(
            credentials,
            f"{_media_path(params)}/comments/{sort}",
            params,
            extra_query=q,
            default_limit=10,
            max_limit=100,
        )

    def _list_media_lists(self, params: dict, credentials: dict) -> dict:
        kind = _enum(params.get("type") or "personal", _LIST_KINDS, "type")
        sort = _enum(params.get("sort") or "popular", _LIST_SORTS, "sort")
        return self._paginated_list(
            credentials,
            f"{_media_path(params)}/lists/{kind}/{sort}",
            params,
            extra_query=_extended(params),
            default_limit=10,
            max_limit=100,
        )

    def _list_media_translations(self, params: dict, credentials: dict) -> dict:
        q = {"language": str(params["language"])} if params.get("language") else None
        return self._list(credentials, f"{_media_path(params)}/translations", q)

    def _list_media_videos(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, f"{_media_path(params)}/videos")

    def _list_media_aliases(self, params: dict, credentials: dict) -> dict:
        path = _media_path(params, _TITLE_TARGETS)
        return self._list(credentials, f"{path}/aliases")

    def _list_media_studios(self, params: dict, credentials: dict) -> dict:
        path = _media_path(params, _TITLE_TARGETS)
        return self._list(credentials, f"{path}/studios")

    def _get_media_sentiments(self, params: dict, credentials: dict) -> dict:
        path = _media_path(params, _TITLE_TARGETS)
        return {"sentiments": self._get(credentials, f"{path}/sentiments")}

    def _list_related(self, params: dict, credentials: dict) -> dict:
        path = _media_path(params, _TITLE_TARGETS)
        return self._paginated_list(
            credentials,
            f"{path}/related",
            params,
            extra_query=_extended(params),
            default_limit=10,
            max_limit=100,
        )

    def _list_movie_releases(self, params: dict, credentials: dict) -> dict:
        movie_id = _seg(_required(params, "movie_id"), "movie_id")
        path = f"/movies/{movie_id}/releases"
        if params.get("country"):
            path = f"{path}/{_country(params['country'])}"
        return self._list(credentials, path)

    def _list_show_certifications(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        return self._list(credentials, f"/shows/{show_id}/certifications")

    def _get_next_episode(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        # Trakt returns 204 when no episode is scheduled.
        return {
            "episode": self._get(
                credentials, f"/shows/{show_id}/next_episode", _extended(params)
            )
        }

    def _get_last_episode(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        return {
            "episode": self._get(
                credentials, f"/shows/{show_id}/last_episode", _extended(params)
            )
        }

    # -- Discovery: charts, updates, reference data ---------------------------

    def _list_chart(self, params: dict, credentials: dict) -> dict:
        chart = _enum(_required(params, "chart"), tuple(_CHART_MEDIA), "chart")
        media = _enum(
            params.get("media_type") or "movies", _CHART_MEDIA[chart], "media_type"
        )
        path = f"/{media}/{chart}"
        if chart in _CHART_PERIODS:
            period = _enum(
                params.get("period") or "weekly", _CHART_PERIODS[chart], "period"
            )
            path = f"{path}/{period}"
        q = {**_extended(params), **_filter_query(params, _DISCOVERY_FILTERS)}
        return self._paginated_list(
            credentials, path, params, extra_query=q, default_limit=10, max_limit=100
        )

    def _list_box_office(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/movies/boxoffice", _extended(params))

    def _list_updates(self, params: dict, credentials: dict) -> dict:
        media = _enum(
            _required(params, "media_type"), ("movies", "shows", "people"), "media_type"
        )
        start = _seg(_required(params, "start_date"), "start_date")
        if params.get("ids_only"):
            path = f"/{media}/updates/id/{start}"
            q = None
        else:
            path = f"/{media}/updates/{start}"
            q = _extended(params)
        return self._paginated_list(
            credentials, path, params, extra_query=q, default_limit=100, max_limit=1000
        )

    def _list_genres(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, f"/genres/{_media_kind(params)}")

    def _list_countries(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, f"/countries/{_media_kind(params)}")

    def _list_languages(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, f"/languages/{_media_kind(params)}")

    def _list_certifications(self, params: dict, credentials: dict) -> dict:
        return {
            "certifications": self._get(
                credentials, f"/certifications/{_media_kind(params)}"
            )
            or {}
        }

    def _list_networks(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/networks")

    def _list_trending_searches(self, params: dict, credentials: dict) -> dict:
        kind = _enum(
            params.get("type") or "movies", ("movies", "shows", "people"), "type"
        )
        return self._paginated_list(
            credentials,
            f"/search/recent_by_id/global/{kind}",
            params,
            extra_query=_extended(params),
            default_limit=10,
            max_limit=100,
        )

    def _add_recent_search(self, params: dict, credentials: dict) -> dict:
        body = {
            "query": str(_required(params, "query")),
            "id": _int_param(params, "id", low=1),
            "type": _enum(
                _required(params, "type"),
                ("movies", "shows", "people", "lists"),
                "type",
            ),
        }
        return self._send("POST", "/search/recent", credentials, body)

    # -- Library: activity, playback, watched, collection, progress -----------

    def _get_last_activities(self, params: dict, credentials: dict) -> dict:
        return {"activities": self._get(credentials, "/sync/last_activities") or {}}

    def _list_playback(self, params: dict, credentials: dict) -> dict:
        path = "/sync/playback"
        if params.get("type"):
            path = f"{path}/{_enum(params['type'], ('movies', 'episodes'), 'type')}"
        return self._paginated_list(
            credentials,
            path,
            params,
            extra_query={**_history_window(params), **_extended(params)},
        )

    def _remove_playback(self, params: dict, credentials: dict) -> dict:
        playback_id = _int_param(params, "playback_id", low=1)
        return self._send("DELETE", f"/sync/playback/{playback_id}", credentials)

    def _list_watched(self, params: dict, credentials: dict) -> dict:
        w_type = _enum(params.get("type") or "movies", ("movies", "shows"), "type")
        path = f"/users/{_user(params)}/watched/{w_type}"
        if params.get("extended") == "min":
            keys = ("specials", "season_numbers") if w_type == "shows" else ()
            q = {"extended": "min", **_filter_query(params, keys)}
            return self._paginated_list(credentials, path, params, extra_query=q)
        q = {
            **_extended(params),
            **_filter_query(params, ("hidden", "specials", "count_specials")),
        }
        return self._list(credentials, path, q)

    def _list_collection(self, params: dict, credentials: dict) -> dict:
        user = _user(params)
        c_type = _enum(
            params.get("type") or "movies",
            ("movies", "shows", "episodes", "media"),
            "type",
        )
        if user != "me":
            path = (
                f"/users/{user}/collection/{_enum(c_type, ('movies', 'shows'), 'type')}"
            )
            q = {**_extended(params), **_filter_query(params, _MEDIA_FILTERS)}
            return self._paginated_list(credentials, path, params, extra_query=q)
        available_on = _filter_query(params, ("available_on",))
        if params.get("minimal"):
            m_type = _enum(c_type, ("movies", "shows", "episodes"), "type")
            return self._list(
                credentials, f"/sync/collection/minimal/{m_type}", available_on
            )
        path = f"/sync/collection/{c_type}"
        q = {**_extended(params), **available_on}
        if c_type == "shows":
            return self._list(credentials, path, q)
        return self._paginated_list(credentials, path, params, extra_query=q)

    def _list_up_next(self, params: dict, credentials: dict) -> dict:
        if params.get("sort_how"):
            _enum(params["sort_how"], ("asc", "desc"), "sort_how")
        if params.get("intent"):
            _enum(params["intent"], ("all", "continue", "start", "completed"), "intent")
            if _filter_query(params, ("include_stats", "lifetime_stats")):
                raise ExecutionError(
                    BAD_REQUEST, "include_stats and lifetime_stats need intent unset"
                )
            path = "/sync/progress/up_next_nitro"
            q = _filter_query(
                params, ("sort_by", "sort_how", "intent") + _MEDIA_FILTERS
            )
        else:
            if _filter_query(params, _MEDIA_FILTERS):
                raise ExecutionError(
                    BAD_REQUEST, "discovery filters need intent to be set"
                )
            path = "/sync/progress/up_next"
            q = {
                **_extended(params),
                **_filter_query(
                    params, ("sort_by", "sort_how", "include_stats", "lifetime_stats")
                ),
            }
        return self._paginated_list(
            credentials, path, params, extra_query=q, default_limit=10, max_limit=100
        )

    def _list_watched_progress(self, params: dict, credentials: dict) -> dict:
        if params.get("sort_how"):
            _enum(params["sort_how"], ("asc", "desc"), "sort_how")
        q = {
            **_extended(params),
            **_filter_query(
                params,
                (
                    "sort_by",
                    "sort_how",
                    "hide_completed",
                    "hide_not_completed",
                    "only_rewatching",
                    "lifetime_stats",
                ),
            ),
        }
        return self._paginated_list(
            credentials,
            "/sync/progress/watched",
            params,
            extra_query=q,
            default_limit=10,
            max_limit=100,
        )

    def _get_show_progress(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        kind = _enum(params.get("kind") or "watched", ("watched", "collection"), "kind")
        keys: tuple = ("hidden", "specials", "count_specials")
        if kind == "watched":
            keys += ("include_stats",)
        else:
            if params.get("last_activity"):
                _enum(params["last_activity"], ("aired", "collected"), "last_activity")
            keys += ("last_activity",)
        return {
            "progress": self._get(
                credentials,
                f"/shows/{show_id}/progress/{kind}",
                _filter_query(params, keys),
            )
        }

    def _reset_show_progress(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        body = {"reset_at": params["reset_at"]} if params.get("reset_at") else {}
        return self._send(
            "POST", f"/shows/{show_id}/progress/watched/reset", credentials, body
        )

    def _undo_show_progress_reset(self, params: dict, credentials: dict) -> dict:
        show_id = _seg(_required(params, "show_id"), "show_id")
        return self._send(
            "DELETE", f"/shows/{show_id}/progress/watched/reset", credentials
        )

    # -- Favorites, watchlist ordering, hidden items --------------------------

    def _list_favorites(self, params: dict, credentials: dict) -> dict:
        f_type = _enum(
            params.get("type") or "media", ("movies", "shows", "media"), "type"
        )
        sort_by = _enum(
            params.get("sort_by") or "rank",
            ("rank", "added", "released", "title"),
            "sort_by",
        )
        path = f"/users/{_user(params)}/favorites/{f_type}/{sort_by}"
        if params.get("sort_how"):
            path = f"{path}/{_enum(params['sort_how'], ('asc', 'desc'), 'sort_how')}"
        return self._paginated_list(
            credentials, path, params, extra_query=_extended(params)
        )

    def _add_to_favorites(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/favorites", body, credentials)

    def _remove_from_favorites(self, params: dict, credentials: dict) -> dict:
        body = _items_body(params)
        return self._sync_post("/sync/favorites/remove", body, credentials)

    def _reorder_favorites(self, params: dict, credentials: dict) -> dict:
        return self._send(
            "POST", "/sync/favorites/reorder", credentials, _rank_body(params)
        )

    def _update_favorite_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(_required(params, "list_item_id"), "list_item_id")
        return self._send(
            "PUT", f"/sync/favorites/{item_id}", credentials, _list_item_body(params)
        )

    def _reorder_watchlist(self, params: dict, credentials: dict) -> dict:
        return self._send(
            "POST", "/sync/watchlist/reorder", credentials, _rank_body(params)
        )

    def _update_watchlist_item(self, params: dict, credentials: dict) -> dict:
        item_id = _seg(_required(params, "list_item_id"), "list_item_id")
        return self._send(
            "PUT", f"/sync/watchlist/{item_id}", credentials, _list_item_body(params)
        )

    def _update_watchlist_items(self, params: dict, credentials: dict) -> dict:
        return self._send("PUT", "/sync/watchlist", credentials, _items_body(params))

    def _hide_recommendation(self, params: dict, credentials: dict) -> dict:
        r_type = _enum(_required(params, "type"), ("movies", "shows"), "type")
        item = _seg(_required(params, "id"), "id")
        return self._send("DELETE", f"/recommendations/{r_type}/{item}", credentials)

    def _list_hidden_items(self, params: dict, credentials: dict) -> dict:
        section = _enum(_required(params, "section"), _HIDDEN_SECTIONS, "section")
        q = {**_extended(params), **_filter_query(params, ("type",))}
        return self._paginated_list(
            credentials, f"/users/hidden/{section}", params, extra_query=q
        )

    def _hide_items(self, params: dict, credentials: dict) -> dict:
        section = _enum(_required(params, "section"), _HIDDEN_SECTIONS, "section")
        return self._sync_post(
            f"/users/hidden/{section}", _hidden_body(params), credentials
        )

    def _unhide_items(self, params: dict, credentials: dict) -> dict:
        section = _enum(_required(params, "section"), _HIDDEN_SECTIONS, "section")
        return self._sync_post(
            f"/users/hidden/{section}/remove", _hidden_body(params), credentials
        )

    # -- Users and social -----------------------------------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        return {
            "user": self._get(credentials, f"/users/{_user(params)}", _extended(params))
        }

    def _get_user_stats(self, params: dict, credentials: dict) -> dict:
        return {"stats": self._get(credentials, f"/users/{_user(params)}/stats")}

    def _get_user_watching(self, params: dict, credentials: dict) -> dict:
        # Trakt returns 204 when the user is not watching anything.
        return {
            "watching": self._get(
                credentials, f"/users/{_user(params)}/watching", _extended(params)
            )
        }

    def _list_followers(self, params: dict, credentials: dict) -> dict:
        return self._list(
            credentials, f"/users/{_user(params)}/followers", _extended(params)
        )

    def _list_following(self, params: dict, credentials: dict) -> dict:
        return self._list(
            credentials, f"/users/{_user(params)}/following", _extended(params)
        )

    def _list_friends(self, params: dict, credentials: dict) -> dict:
        return self._list(
            credentials, f"/users/{_user(params)}/friends", _extended(params)
        )

    def _follow_user(self, params: dict, credentials: dict) -> dict:
        user = _other_user(params)
        return self._send("POST", f"/users/{user}/follow", credentials, {})

    def _unfollow_user(self, params: dict, credentials: dict) -> dict:
        return self._send("DELETE", f"/users/{_other_user(params)}/follow", credentials)

    def _block_user(self, params: dict, credentials: dict) -> dict:
        user = _other_user(params)
        return self._send("POST", f"/users/{user}/block", credentials, {})

    def _unblock_user(self, params: dict, credentials: dict) -> dict:
        return self._send("DELETE", f"/users/{_other_user(params)}/block", credentials)

    def _list_blocked_users(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/users/blocked", _extended(params))

    def _list_follow_requests(self, params: dict, credentials: dict) -> dict:
        direction = _enum(
            params.get("direction") or "incoming",
            ("incoming", "outgoing"),
            "direction",
        )
        path = (
            "/users/requests"
            if direction == "incoming"
            else "/users/requests/following"
        )
        return self._list(credentials, path, _extended(params))

    def _approve_follow_request(self, params: dict, credentials: dict) -> dict:
        request_id = _int_param(params, "request_id", low=1)
        return self._send("POST", f"/users/requests/{request_id}", credentials, {})

    def _deny_follow_request(self, params: dict, credentials: dict) -> dict:
        request_id = _int_param(params, "request_id", low=1)
        return self._send("DELETE", f"/users/requests/{request_id}", credentials)

    def _list_user_likes(self, params: dict, credentials: dict) -> dict:
        l_type = _enum(params.get("type") or "comments", ("comments", "lists"), "type")
        return self._paginated_list(
            credentials,
            f"/users/{_user(params)}/likes/{l_type}",
            params,
            extra_query=_extended(params),
            default_limit=10,
            max_limit=100,
        )

    def _list_user_comments(self, params: dict, credentials: dict) -> dict:
        comment_type = _enum(
            params.get("comment_type") or "all",
            ("all", "reviews", "shouts"),
            "comment_type",
        )
        c_type = _enum(
            params.get("type") or "all",
            ("all", "movies", "shows", "seasons", "episodes", "lists"),
            "type",
        )
        q = _extended(params)
        if params.get("include_replies") is not None:
            q["include_replies"] = _enum(
                str(params["include_replies"]).lower(),
                ("true", "false", "only"),
                "include_replies",
            )
        return self._paginated_list(
            credentials,
            f"/users/{_user(params)}/comments/{comment_type}/{c_type}",
            params,
            extra_query=q,
            default_limit=10,
            max_limit=100,
        )

    def _get_month_in_review(self, params: dict, credentials: dict) -> dict:
        year = _int_param(params, "year", low=2000)
        month = _int_param(params, "month", low=1)
        if month > 12:
            raise ExecutionError(BAD_REQUEST, "month must be between 1 and 12")
        return {
            "review": self._get(
                credentials,
                f"/users/{_user(params)}/mir/{year}/{month}",
                _extended(params),
            )
        }

    def _get_year_in_review(self, params: dict, credentials: dict) -> dict:
        year = _int_param(params, "year", low=2000)
        path = f"/users/{_user(params)}/yir/{year}"
        if params.get("persona"):
            if year < 2026:
                raise ExecutionError(BAD_REQUEST, "persona needs year 2026 or later")
            return {"review": self._get(credentials, f"{path}/persona")}
        return {"review": self._get(credentials, path, _extended(params))}

    def _get_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "/users/settings") or {}
        return {"settings": _scrub_settings(payload)}

    def _update_settings(self, params: dict, credentials: dict) -> dict:
        body = {k: params[k] for k in ("user", "browsing") if params.get(k) is not None}
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide user or browsing settings")
        return _scrub_settings(self._send("PUT", "/users/settings", credentials, body))

    def _list_saved_filters(self, params: dict, credentials: dict) -> dict:
        section = _enum(
            _required(params, "section"),
            ("movies", "shows", "calendars", "search"),
            "section",
        )
        return self._paginated_list(
            credentials, f"/users/saved_filters/{section}", params
        )

    # -- Comments and reactions -----------------------------------------------

    def _get_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return {"comment": self._get(credentials, f"/comments/{comment_id}")}

    def _get_comment_item(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return {
            "item": self._get(
                credentials, f"/comments/{comment_id}/item", _extended(params)
            )
        }

    def _list_comment_replies(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return self._paginated_list(
            credentials,
            f"/comments/{comment_id}/replies",
            params,
            default_limit=10,
            max_limit=100,
        )

    def _list_comment_likes(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return self._paginated_list(
            credentials,
            f"/comments/{comment_id}/likes",
            params,
            default_limit=10,
            max_limit=100,
        )

    def _post_comment(self, params: dict, credentials: dict) -> dict:
        target = _enum(
            _required(params, "target"), _MEDIA_TARGETS + ("list",), "target"
        )
        ids = _required(params, "ids")
        if not isinstance(ids, dict):
            raise ExecutionError(BAD_REQUEST, "ids must be an object, e.g. {trakt: 1}")
        body = {target: {"ids": ids}, **_comment_body(params)}
        if params.get("sharing") is not None:
            body["sharing"] = params["sharing"]
        return self._send("POST", "/comments", credentials, body)

    def _reply_to_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return self._send(
            "POST",
            f"/comments/{comment_id}/replies",
            credentials,
            _comment_body(params),
        )

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        if not isinstance(params.get("spoiler"), bool):
            raise ExecutionError(BAD_REQUEST, "spoiler must be set to true or false")
        return self._send(
            "PUT", f"/comments/{comment_id}", credentials, _comment_body(params)
        )

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return self._send("DELETE", f"/comments/{comment_id}", credentials)

    def _like_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return self._send("POST", f"/comments/{comment_id}/like", credentials, {})

    def _unlike_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return self._send("DELETE", f"/comments/{comment_id}/like", credentials)

    def _get_comment_reaction_summary(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return {
            "summary": self._get(
                credentials, f"/comments/{comment_id}/reactions/summary"
            )
        }

    def _list_comment_reactions(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        return self._paginated_list(
            credentials,
            f"/comments/{comment_id}/reactions",
            params,
            extra_query=_extended(params),
            default_limit=10,
            max_limit=100,
        )

    def _add_comment_reaction(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        reaction = _enum(_required(params, "reaction"), _REACTIONS, "reaction")
        return self._send(
            "POST", f"/comments/{comment_id}/reactions/{reaction}", credentials, {}
        )

    def _remove_comment_reaction(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        reaction = _enum(_required(params, "reaction"), _REACTIONS, "reaction")
        return self._send(
            "DELETE", f"/comments/{comment_id}/reactions/{reaction}", credentials
        )

    def _list_comments_feed(self, params: dict, credentials: dict) -> dict:
        feed = _enum(
            params.get("feed") or "trending", ("trending", "recent", "updates"), "feed"
        )
        comment_type = _enum(
            params.get("comment_type") or "all",
            ("all", "reviews", "shouts"),
            "comment_type",
        )
        c_type = _enum(
            params.get("type") or "all",
            ("all", "movies", "shows", "seasons", "episodes", "lists"),
            "type",
        )
        q = {**_extended(params), **_filter_query(params, ("include_replies",))}
        return self._paginated_list(
            credentials,
            f"/comments/{feed}/{comment_type}/{c_type}",
            params,
            extra_query=q,
            default_limit=10,
            max_limit=100,
        )

    def _list_my_comment_reactions(self, params: dict, credentials: dict) -> dict:
        return self._paginated_list(
            credentials,
            "/users/reactions/comments",
            params,
            extra_query=_extended(params),
            default_limit=10,
            max_limit=100,
        )

    def _report_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _int_param(params, "comment_id", low=1)
        body = {
            "reason": _enum(
                _required(params, "reason"), _COMMENT_REPORT_REASONS, "reason"
            )
        }
        if params.get("message"):
            body["message"] = str(params["message"])
        return self._send("POST", f"/comments/{comment_id}/report", credentials, body)

    # -- Lists: own list extras and public lists ------------------------------

    def _get_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return {"list": self._get(credentials, f"/users/me/lists/{list_id}")}

    def _list_list_collaborations(self, params: dict, credentials: dict) -> dict:
        return {
            "lists": self._get(
                credentials, f"/users/{_user(params)}/lists/collaborations"
            )
            or []
        }

    def _reorder_lists(self, params: dict, credentials: dict) -> dict:
        return self._send(
            "POST", "/users/me/lists/reorder", credentials, _rank_body(params)
        )

    def _reorder_list_items(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return self._send(
            "POST",
            f"/users/me/lists/{list_id}/items/reorder",
            credentials,
            _rank_body(params),
        )

    def _update_list_item(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        item_id = _seg(_required(params, "list_item_id"), "list_item_id")
        return self._send(
            "PUT",
            f"/users/me/lists/{list_id}/items/{item_id}",
            credentials,
            _list_item_body(params),
        )

    def _list_popular_lists(self, params: dict, credentials: dict) -> dict:
        chart = _enum(
            params.get("chart") or "trending", ("trending", "popular"), "chart"
        )
        path = f"/lists/{chart}"
        if params.get("type"):
            path = f"{path}/{_enum(params['type'], ('personal', 'official'), 'type')}"
        q = {**_extended(params), **_filter_query(params, _MEDIA_FILTERS)}
        return self._paginated_list(
            credentials, path, params, extra_query=q, default_limit=10, max_limit=100
        )

    def _get_public_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return {"list": self._get(credentials, f"/lists/{list_id}")}

    def _list_public_list_items(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        path = _list_items_path(f"/lists/{list_id}/items", params)
        q = {**_extended(params), **_filter_query(params, _COLLECTION_FILTERS)}
        return self._paginated_list(credentials, path, params, extra_query=q)

    def _list_list_comments(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        sort = _enum(params.get("sort") or "newest", _COMMENT_SORTS[:4], "sort")
        return self._paginated_list(
            credentials,
            f"/lists/{list_id}/comments/{sort}",
            params,
            default_limit=10,
            max_limit=100,
        )

    def _list_list_likes(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return self._paginated_list(
            credentials,
            f"/lists/{list_id}/likes",
            params,
            default_limit=10,
            max_limit=100,
        )

    def _like_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return self._send("POST", f"/lists/{list_id}/like", credentials, {})

    def _unlike_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return self._send("DELETE", f"/lists/{list_id}/like", credentials)

    def _report_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        body = {
            "reason": _enum(
                _required(params, "reason"),
                (
                    "duplicate",
                    "remove",
                    "metadata",
                    "adult",
                    "language",
                    "spam",
                    "other",
                ),
                "reason",
            )
        }
        if params.get("message"):
            body["message"] = str(params["message"])
        return self._send("POST", f"/lists/{list_id}/report", credentials, body)

    # -- Notes (VIP enhanced) -------------------------------------------------

    def _list_notes(self, params: dict, credentials: dict) -> dict:
        n_type = _enum(params.get("type") or "all", _NOTE_TYPES, "type")
        return self._paginated_list(
            credentials,
            f"/users/{_user(params)}/notes/{n_type}",
            params,
            extra_query=_extended(params),
            default_limit=10,
            max_limit=100,
        )

    def _create_note(self, params: dict, credentials: dict) -> dict:
        target = _enum(
            _required(params, "target"), _MEDIA_TARGETS + ("person",), "target"
        )
        ids = _required(params, "ids")
        if not isinstance(ids, dict):
            raise ExecutionError(BAD_REQUEST, "ids must be an object, e.g. {trakt: 1}")
        body: dict[str, Any] = {target: {"ids": ids}, **_note_body(params, True)}
        attached = params.get("attached_to")
        if attached is not None:
            if not isinstance(attached, dict):
                raise ExecutionError(BAD_REQUEST, "attached_to must be an object")
            _enum(
                attached.get("type"),
                ("history", "collection", "rating"),
                "attached_to.type",
            )
            body["attached_to"] = attached
        return self._send("POST", "/notes", credentials, body)

    def _get_note(self, params: dict, credentials: dict) -> dict:
        note_id = _int_param(params, "note_id", low=1)
        return {"note": self._get(credentials, f"/notes/{note_id}")}

    def _get_note_item(self, params: dict, credentials: dict) -> dict:
        note_id = _int_param(params, "note_id", low=1)
        return {
            "item": self._get(credentials, f"/notes/{note_id}/item", _extended(params))
        }

    def _update_note(self, params: dict, credentials: dict) -> dict:
        note_id = _int_param(params, "note_id", low=1)
        body = _note_body(params, False)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide notes, spoiler, or privacy")
        return self._send("PUT", f"/notes/{note_id}", credentials, body)

    def _delete_note(self, params: dict, credentials: dict) -> dict:
        note_id = _int_param(params, "note_id", low=1)
        return self._send("DELETE", f"/notes/{note_id}", credentials)

    # -- Reports and metadata refresh -----------------------------------------

    def _report_item(self, params: dict, credentials: dict) -> dict:
        target = _enum(_required(params, "target"), tuple(_REPORT_REASONS), "target")
        if target == "person":
            path = f"/people/{_seg(_required(params, 'id'), 'id')}"
        elif target == "user":
            path = f"/users/{_other_user({'user': _required(params, 'id')})}"
        else:
            path = _media_path(params)
        body = {
            "reason": _enum(
                _required(params, "reason"), _REPORT_REASONS[target], "reason"
            )
        }
        if params.get("message"):
            body["message"] = str(params["message"])
        return self._send("POST", f"{path}/report", credentials, body)

    def _refresh_justwatch_links(self, params: dict, credentials: dict) -> dict:
        path = _media_path(params, _TITLE_TARGETS)
        return self._send("POST", f"{path}/refresh/justwatch", credentials, {})

    # -- Smart lists ----------------------------------------------------------

    def _list_smart_lists(self, params: dict, credentials: dict) -> dict:
        return {
            "lists": self._get(credentials, f"/users/{_user(params)}/smart-lists") or []
        }

    def _get_smart_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return {"list": self._get(credentials, f"/smart-lists/{list_id}")}

    def _list_smart_list_items(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        path = f"/smart-lists/{list_id}/items"
        if params.get("type") or params.get("sort_by"):
            s_type = _enum(
                params.get("type") or "all", ("all", "movies", "shows"), "type"
            )
            sort_by = _enum(
                params.get("sort_by") or "rank", _SMART_LIST_SORTS, "sort_by"
            )
            default_how = "asc" if sort_by in ("rank", "title") else "desc"
            sort_how = _enum(
                params.get("sort_how") or default_how, ("asc", "desc"), "sort_how"
            )
            path = f"{path}/{s_type}/{sort_by}/{sort_how}"
        if params.get("people_operator"):
            _enum(params["people_operator"], ("and", "or"), "people_operator")
        if params.get("people_role"):
            _enum(
                params["people_role"],
                ("any", "cast", "directing", "writing", "producing"),
                "people_role",
            )
        q = {**_extended(params), **_filter_query(params, _SMART_LIST_FILTERS)}
        return self._paginated_list(
            credentials, path, params, extra_query=q, default_limit=10, max_limit=100
        )

    def _create_smart_list(self, params: dict, credentials: dict) -> dict:
        body = _smart_list_body(params)
        for k in ("name", "source", "media_type"):
            if k not in body:
                raise ExecutionError(BAD_REQUEST, f"missing required parameter: {k}")
        return self._send("POST", "/users/me/smart-lists", credentials, body)

    def _update_smart_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        body = _smart_list_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        return self._send("PUT", f"/users/me/smart-lists/{list_id}", credentials, body)

    def _delete_smart_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return self._send("DELETE", f"/users/me/smart-lists/{list_id}", credentials)

    def _list_smart_list_templates(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/smart-lists/templates", _extended(params))

    def _list_smart_list_drafts(self, params: dict, credentials: dict) -> dict:
        return {
            "drafts": self._get(
                credentials, f"/users/{_user(params)}/smart-list-drafts"
            )
            or []
        }

    def _get_list_smart_draft(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return {
            "draft": self._get(
                credentials, f"/users/me/lists/{list_id}/smart-list-draft"
            )
        }

    def _convert_list_to_smart_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"), "list_id")
        return self._send(
            "POST",
            f"/users/me/lists/{list_id}/smart-list-draft/convert",
            credentials,
            _smart_list_body(params),
        )

    def _list_user_list_comments(self, params: dict, credentials: dict) -> dict:
        which = _enum(
            params.get("list") or "watchlist", ("watchlist", "favorites"), "list"
        )
        sort = _enum(params.get("sort") or "newest", _COMMENT_SORTS[:4], "sort")
        return self._paginated_list(
            credentials,
            f"/users/{_user(params)}/{which}/comments/{sort}",
            params,
            default_limit=10,
            max_limit=100,
        )

    # -- Data syncs and media-server / streaming integrations ----------------

    def _list_data_syncs(self, params: dict, credentials: dict) -> dict:
        path = "/users/syncs"
        if params.get("type"):
            path = (
                f"{path}/{_enum(params['type'], ('younify', 'plex', 'import'), 'type')}"
            )
        return self._paginated_list(
            credentials, path, params, default_limit=10, max_limit=100
        )

    def _get_data_sync(self, params: dict, credentials: dict) -> dict:
        sync_id = _int_param(params, "sync_id", low=1)
        return {"sync": self._get(credentials, f"/users/syncs/{sync_id}")}

    def _undo_data_sync(self, params: dict, credentials: dict) -> dict:
        sync_id = _int_param(params, "sync_id", low=1)
        return self._send("DELETE", f"/users/syncs/{sync_id}", credentials)

    def _list_data_sync_items(self, params: dict, credentials: dict) -> dict:
        sync_id = _int_param(params, "sync_id", low=1)
        status = _enum(_required(params, "status"), ("paused", "skipped"), "status")
        return self._paginated_list(
            credentials,
            f"/users/syncs/{sync_id}/{status}",
            params,
            default_limit=10,
            max_limit=100,
        )

    def _get_plex_settings(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "/users/settings/plex") or {}
        if isinstance(payload.get("webhook"), dict):
            # webhook.url embeds a token that lets anyone post scrobbles as the user.
            payload = {**payload, "webhook": scrub.drop(payload["webhook"], ["url"])}
        return {"plex": payload}

    def _update_plex_settings(self, params: dict, credentials: dict) -> dict:
        body = {
            k: params[k]
            for k in ("sync", "scrobbler", "webhook", "trigger_sync")
            if params.get(k) is not None
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide sync, scrobbler, webhook, or trigger_sync"
            )
        payload = self._send("PUT", "/users/settings/plex", credentials, body)
        if isinstance(payload.get("webhook"), dict):
            # Same token-bearing webhook.url as the settings read.
            payload = {**payload, "webhook": scrub.drop(payload["webhook"], ["url"])}
        return payload

    def _disconnect_plex(self, params: dict, credentials: dict) -> dict:
        return self._send("DELETE", "/users/settings/plex/connect", credentials)

    def _list_plex_servers(self, params: dict, credentials: dict) -> dict:
        payload = self._get(credentials, "/users/settings/plex/servers") or {}
        return {
            "servers": payload.get("servers", [])
            if isinstance(payload, dict)
            else payload
        }

    def _get_plex_server(self, params: dict, credentials: dict) -> dict:
        server_id = _seg(_required(params, "server_id"), "server_id")
        return {
            "server": self._get(
                credentials, f"/users/settings/plex/servers/{server_id}"
            )
        }

    def _sync_plex(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("server_id"):
            body["server_id"] = str(params["server_id"])
        if params.get("all_data") is not None:
            body["all_data"] = bool(params["all_data"])
        return self._send("POST", "/users/settings/plex/sync", credentials, body)

    def _list_streaming_connections(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/younify/connections")

    def _refresh_streaming_service(self, params: dict, credentials: dict) -> dict:
        service_id = _seg(_required(params, "service_id"), "service_id")
        path = f"/younify/users/refresh/{service_id}"
        if params.get("all_data"):
            path = f"{path}/all_data"
        return self._send("POST", path, credentials, {})

    def _disconnect_streaming_service(self, params: dict, credentials: dict) -> dict:
        service_id = _seg(_required(params, "service_id"), "service_id")
        return self._send(
            "DELETE", f"/younify/users/services/{service_id}", credentials
        )

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/team", _extended(params))

    # -- Internal helpers -----------------------------------------------------

    def _get(self, credentials: dict, path: str, query: Optional[dict] = None) -> Any:
        http, headers = self._http(credentials)
        resp = http.get(path, params=query or None, headers=headers)
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    def _list(self, credentials: dict, path: str, query: Optional[dict] = None) -> dict:
        return {"items": self._get(credentials, path, query) or []}

    def _send(
        self,
        method: str,
        path: str,
        credentials: dict,
        body: Optional[dict] = None,
    ) -> dict:
        http, headers = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": headers}
        if body is not None:
            kwargs["json"] = body
            kwargs["headers"] = {**headers, "Content-Type": "application/json"}
        resp = http.request(method, path, **kwargs)
        if resp.status_code == 204 or not resp.content:
            return {"ok": True}
        return resp.json()

    def _paginated_list(
        self,
        credentials: dict,
        path: str,
        params: dict,
        extra_query: Optional[dict] = None,
        default_limit: int = 100,
        max_limit: int = 1000,
    ) -> dict:
        q: dict[str, str] = {
            "page": str(params.get("page") or 1),
            "limit": str(_clamp(params.get("limit", default_limit), 1, max_limit)),
        }
        if extra_query:
            q.update(extra_query)
        http, headers = self._http(credentials)
        resp = http.get(path, params=q, headers=headers)
        items = resp.json() if resp.content else []
        return {"items": items, **_pagination_from(resp)}

    def _sync_post(self, path: str, body: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.post(
            path,
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return resp.json() if resp.content else {}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _enum(value: Any, allowed: tuple, field: str) -> str:
    if value not in allowed:
        raise ExecutionError(
            BAD_REQUEST,
            f"{field} must be one of {list(allowed)}; got {value!r}",
        )
    return str(value)


def _clamp(value: Optional[Any], low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _seg(value: Any, field: str) -> str:
    """Encode one URL path segment so a param can never add segments or a host."""
    text = str(value).strip()
    if not text or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {field}: {value!r}")
    return quote(text, safe="")


def _int_param(params: dict, name: str, low: int = 0) -> int:
    raw = _required(params, name)
    try:
        n = int(raw)
    except (TypeError, ValueError):
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be an integer; got {raw!r}"
        ) from None
    if n < low:
        raise ExecutionError(BAD_REQUEST, f"{name} must be >= {low}")
    return n


def _country(value: Any) -> str:
    code = str(value).strip().lower()
    if len(code) != 2 or not code.isalpha():
        raise ExecutionError(BAD_REQUEST, "country must be a 2 letter code")
    return code


def _extended(params: dict) -> dict:
    return {"extended": str(params["extended"])} if params.get("extended") else {}


def _filter_query(params: dict, keys: tuple) -> dict:
    q: dict[str, str] = {}
    for k in keys:
        v = params.get(k)
        if v is None or v == "":
            continue
        if isinstance(v, bool):
            q[k] = "true" if v else "false"
        elif isinstance(v, (list, tuple)):
            q[k] = ",".join(str(x) for x in v)
        else:
            q[k] = str(v)
    return q


def _media_kind(params: dict) -> str:
    return _enum(
        params.get("media_type") or "movies", ("movies", "shows"), "media_type"
    )


def _media_path(params: dict, allowed: tuple = _MEDIA_TARGETS) -> str:
    """Base path for a movie, show, season, or episode addressed by ``target``."""
    target = _enum(_required(params, "target"), allowed, "target")
    item = _seg(_required(params, "id"), "id")
    if target == "movie":
        return f"/movies/{item}"
    base = f"/shows/{item}"
    if target == "show":
        return base
    base = f"{base}/seasons/{_int_param(params, 'season', low=0)}"
    if target == "season":
        return base
    return f"{base}/episodes/{_int_param(params, 'episode', low=0)}"


def _user(params: dict) -> str:
    return _seg(params.get("user") or "me", "user")


def _other_user(params: dict) -> str:
    user = _seg(_required(params, "user"), "user")
    if user == "me":
        raise ExecutionError(BAD_REQUEST, "user must be another user's slug, not me")
    return user


def _scrub_settings(payload: dict) -> dict:
    if not isinstance(payload.get("account"), dict):
        return payload
    # account.token is the user's private calendar/feed token.
    return {**payload, "account": scrub.drop(payload["account"], ["token"])}


def _comment_body(params: dict) -> dict:
    body: dict[str, Any] = {"spoiler": bool(params.get("spoiler", False))}
    if params.get("comment") not in (None, ""):
        body["comment"] = str(params["comment"])
    if "gif" in params:
        body["gif"] = params["gif"]
    if "comment" not in body and not params.get("gif"):
        raise ExecutionError(BAD_REQUEST, "provide comment text, a gif, or both")
    return body


def _list_items_path(base: str, params: dict) -> str:
    if not params.get("type"):
        if params.get("sort_by"):
            raise ExecutionError(BAD_REQUEST, "sort_by needs type to be set")
        return base
    path = f"{base}/{_enum(params['type'], _LIST_ITEM_TYPES, 'type')}"
    if params.get("sort_by"):
        sort_by = _enum(params["sort_by"], _LIST_ITEM_SORTS, "sort_by")
        sort_how = _enum(params.get("sort_how") or "asc", ("asc", "desc"), "sort_how")
        path = f"{path}/{sort_by}/{sort_how}"
    return path


def _calendar_days(params: dict) -> int:
    days = int(params.get("days") or 7)
    if days < 1 or days > 33:
        raise ExecutionError(BAD_REQUEST, "days must be between 1 and 33")
    return days


def _note_body(params: dict, require_notes: bool) -> dict:
    body: dict[str, Any] = {}
    if require_notes or params.get("notes") is not None:
        notes = str(_required(params, "notes"))
        if len(notes) > 500:
            raise ExecutionError(BAD_REQUEST, "notes must be 500 characters or fewer")
        body["notes"] = notes
    if params.get("spoiler") is not None:
        body["spoiler"] = bool(params["spoiler"])
    if params.get("privacy") is not None:
        body["privacy"] = _enum(
            params["privacy"], ("private", "friends", "public"), "privacy"
        )
    return body


def _smart_list_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    if params.get("name") is not None:
        body["name"] = str(params["name"])
    if params.get("source") is not None:
        body["source"] = _enum(params["source"], _SMART_LIST_SOURCES, "source")
    if params.get("media_type") is not None:
        body["media_type"] = _enum(
            params["media_type"], ("movies", "shows", "media"), "media_type"
        )
    if params.get("privacy") is not None:
        body["privacy"] = _enum(
            params["privacy"], ("private", "friends", "public"), "privacy"
        )
    if params.get("filters") is not None:
        if not isinstance(params["filters"], dict):
            raise ExecutionError(BAD_REQUEST, "filters must be an object")
        body["filters"] = params["filters"]
    return body


def _rank_body(params: dict) -> dict:
    rank = _required(params, "rank")
    if not isinstance(rank, list) or not all(isinstance(r, int) for r in rank):
        raise ExecutionError(BAD_REQUEST, "rank must be a list of integer item IDs")
    return {"rank": rank}


def _list_item_body(params: dict) -> dict:
    body = {k: params[k] for k in ("notes", "rank") if params.get(k) is not None}
    if not body:
        raise ExecutionError(BAD_REQUEST, "provide notes or rank to update")
    return body


def _hidden_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    for k in ("movies", "shows", "seasons", "episodes", "users"):
        if params.get(k) is not None:
            body[k] = params[k]
    if not body:
        raise ExecutionError(
            BAD_REQUEST,
            "request body requires at least one of: movies, shows, seasons, episodes, users",
        )
    return body


def _history_window(params: dict) -> dict:
    q: dict[str, str] = {}
    if params.get("start_at"):
        q["start_at"] = str(params["start_at"])
    if params.get("end_at"):
        q["end_at"] = str(params["end_at"])
    return q


def _items_body(
    params: dict,
    *,
    allow_ids: bool = False,
) -> dict:
    """Pass through the Trakt item shape unchanged.

    The agent supplies ``movies`` / ``shows`` / ``seasons`` / ``episodes``
    arrays of objects keyed by ``ids: {trakt|imdb|tmdb|tvdb|slug}``. We forward what we got.
    """
    body: dict[str, Any] = {}
    keys = _ITEM_KEYS
    for k in keys:
        if params.get(k) is not None:
            body[k] = params[k]
    if allow_ids and params.get("ids") is not None:
        body["ids"] = params["ids"]
    if not body:
        raise ExecutionError(
            BAD_REQUEST,
            "request body requires at least one of: " + ", ".join(keys),
        )
    return body


def _pagination_from(resp: requests.Response) -> dict:
    """Surface Trakt's X-Pagination-* headers as JSON fields."""

    def _int(name: str) -> Optional[int]:
        v = resp.headers.get(name)
        if v is None:
            return None
        try:
            return int(v)
        except ValueError:
            return None

    return {
        "page": _int("X-Pagination-Page"),
        "limit": _int("X-Pagination-Limit"),
        "page_count": _int("X-Pagination-Page-Count"),
        "item_count": _int("X-Pagination-Item-Count"),
    }
