"""Reddit provider adapter — pure business logic, no gRPC/protobuf.

Auth: OAuth 2.0 Bearer. Reddit's token endpoint requires HTTP Basic auth
(client_id/secret), so refresh goes through a custom callback. All API
calls must carry a descriptive ``User-Agent`` or Reddit returns 403/429.

Hosts:
    Authorize / refresh   -> www.reddit.com
    All API calls         -> oauth.reddit.com

Capability map roughly mirrors Reddit's ``/api/`` and listing endpoints; see
SCHEMA.md for the full table.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import time
from typing import Any, Optional

import requests

from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
    OAuth2Client,
    OAuth2Token,
    UPSTREAM_ERROR,
    from_credentials,
    probe_verify,
    scrub,
)

API_BASE = "https://oauth.reddit.com"
TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
DEFAULT_USER_AGENT = "clawband/0.1 by /u/clawband-ops"


class RedditAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("REDDIT_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("REDDIT_CLIENT_SECRET")
        self.user_agent = (
            user_agent or os.environ.get("REDDIT_USER_AGENT") or DEFAULT_USER_AGENT
        )
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "reddit.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "reddit.list_subscribed_subs": self._list_subscribed_subs,
            "reddit.read_home_feed": self._read_home_feed,
            "reddit.read_subreddit": self._read_subreddit,
            "reddit.read_post": self._read_post,
            "reddit.search": self._search,
            "reddit.submit_post": self._submit_post,
            "reddit.comment": self._comment,
            "reddit.vote": self._vote,
            "reddit.save": self._save,
            "reddit.list_saved": self._list_saved,
            "reddit.read_inbox": self._read_inbox,
            "reddit.send_message": self._send_message,
            "reddit.mark_read": self._mark_read,
            "reddit.get_me": self._get_me,
            "reddit.list_user_posts": self._list_user_posts,
            "reddit.subscribe": self._subscribe,
            "reddit.edit": self._edit,
            "reddit.delete": self._delete,
            "reddit.hide": self._hide,
            "reddit.morechildren": self._morechildren,
            "reddit.info": self._info,
            "reddit.get_subreddit_about": self._get_subreddit_about,
            "reddit.get_subreddit_rules": self._get_subreddit_rules,
            "reddit.get_karma": self._get_karma,
            "reddit.get_trophies": self._get_trophies,
            "reddit.search_subreddits": self._search_subreddits,
            "reddit.list_multis": self._list_multis,
            "reddit.block_user": self._block_user,
            "reddit.get_prefs": self._get_prefs,
            "reddit.list_friends": self._list_friends,
            "reddit.list_blocked": self._list_blocked,
            "reddit.list_trusted": self._list_trusted,
            "reddit.get_friend": self._get_friend,
            "reddit.add_friend": self._add_friend,
            "reddit.remove_friend": self._remove_friend,
            "reddit.list_subreddits": self._list_subreddits,
            "reddit.list_my_subreddits": self._list_my_subreddits,
            "reddit.search_subreddit_names": self._search_subreddit_names,
            "reddit.get_post_requirements": self._get_post_requirements,
            "reddit.list_users": self._list_users,
            "reddit.search_users": self._search_users,
            "reddit.get_user_about": self._get_user_about,
            "reddit.get_user_trophies": self._get_user_trophies,
            "reddit.check_username_available": self._check_username_available,
            "reddit.list_duplicates": self._list_duplicates,
            "reddit.crosspost": self._crosspost,
            "reddit.report": self._report,
            "reddit.set_send_replies": self._set_send_replies,
            "reddit.set_nsfw": self._set_nsfw,
            "reddit.set_spoiler": self._set_spoiler,
            "reddit.mark_unread": self._mark_unread,
            "reddit.delete_message": self._delete_message,
            "reddit.collapse_message": self._collapse_message,
            "reddit.block_author": self._block_author,
            "reddit.list_link_flair": self._list_link_flair,
            "reddit.list_user_flair": self._list_user_flair,
            "reddit.select_flair": self._select_flair,
            "reddit.set_flair_enabled": self._set_flair_enabled,
            "reddit.list_user_multis": self._list_user_multis,
            "reddit.get_multi": self._get_multi,
            "reddit.read_multi": self._read_multi,
            "reddit.create_multi": self._create_multi,
            "reddit.update_multi": self._update_multi,
            "reddit.delete_multi": self._delete_multi,
            "reddit.add_multi_subreddit": self._add_multi_subreddit,
            "reddit.remove_multi_subreddit": self._remove_multi_subreddit,
            "reddit.copy_multi": self._copy_multi,
            "reddit.list_wiki_pages": self._list_wiki_pages,
            "reddit.read_wiki_page": self._read_wiki_page,
            "reddit.list_wiki_revisions": self._list_wiki_revisions,
            "reddit.edit_wiki_page": self._edit_wiki_page,
            "reddit.set_prefs": self._set_prefs,
            "reddit.unblock_user": self._unblock_user,
            "reddit.unblock_subreddit": self._unblock_subreddit,
            "reddit.list_saved_categories": self._list_saved_categories,
            "reddit.set_quarantine_optin": self._set_quarantine_optin,
            "reddit.list_domain": self._list_domain,
            "reddit.list_user_moderated_subreddits": self._list_user_moderated_subreddits,
            "reddit.get_sticky": self._get_sticky,
            "reddit.approve": self._approve,
            "reddit.remove": self._remove,
            "reddit.set_ignore_reports": self._set_ignore_reports,
            "reddit.set_locked": self._set_locked,
            "reddit.distinguish": self._distinguish,
            "reddit.set_contest_mode": self._set_contest_mode,
            "reddit.set_sticky": self._set_sticky,
            "reddit.set_suggested_sort": self._set_suggested_sort,
            "reddit.show_comment": self._show_comment,
            "reddit.set_crowd_control_level": self._set_crowd_control_level,
            "reddit.add_removal_reason": self._add_removal_reason,
            "reddit.send_removal_message": self._send_removal_message,
            "reddit.list_mod_queue": self._list_mod_queue,
            "reddit.list_mod_log": self._list_mod_log,
            "reddit.list_subreddit_members": self._list_subreddit_members,
            "reddit.ban_user": self._ban_user,
            "reddit.unban_user": self._unban_user,
            "reddit.mute_user": self._mute_user,
            "reddit.unmute_user": self._unmute_user,
            "reddit.add_contributor": self._add_contributor,
            "reddit.remove_contributor": self._remove_contributor,
            "reddit.ban_wiki_user": self._ban_wiki_user,
            "reddit.unban_wiki_user": self._unban_wiki_user,
            "reddit.add_wiki_contributor": self._add_wiki_contributor,
            "reddit.remove_wiki_contributor": self._remove_wiki_contributor,
            "reddit.invite_moderator": self._invite_moderator,
            "reddit.revoke_moderator_invite": self._revoke_moderator_invite,
            "reddit.remove_moderator": self._remove_moderator,
            "reddit.set_moderator_permissions": self._set_moderator_permissions,
            "reddit.list_moderator_invites": self._list_moderator_invites,
            "reddit.accept_moderator_invite": self._accept_moderator_invite,
            "reddit.leave_moderator": self._leave_moderator,
            "reddit.leave_contributor": self._leave_contributor,
            "reddit.mute_message_author": self._mute_message_author,
            "reddit.get_subreddit_settings": self._get_subreddit_settings,
            "reddit.update_subreddit_settings": self._update_subreddit_settings,
            "reddit.add_subreddit_rule": self._add_subreddit_rule,
            "reddit.update_subreddit_rule": self._update_subreddit_rule,
            "reddit.remove_subreddit_rule": self._remove_subreddit_rule,
            "reddit.reorder_subreddit_rules": self._reorder_subreddit_rules,
            "reddit.list_removal_reasons": self._list_removal_reasons,
            "reddit.create_removal_reason": self._create_removal_reason,
            "reddit.update_removal_reason": self._update_removal_reason,
            "reddit.delete_removal_reason": self._delete_removal_reason,
            "reddit.get_traffic": self._get_traffic,
            "reddit.get_stylesheet": self._get_stylesheet,
            "reddit.update_stylesheet": self._update_stylesheet,
            "reddit.get_flair_choices": self._get_flair_choices,
            "reddit.list_flair_assignments": self._list_flair_assignments,
            "reddit.assign_flair": self._assign_flair,
            "reddit.unassign_flair": self._unassign_flair,
            "reddit.bulk_assign_flair": self._bulk_assign_flair,
            "reddit.create_flair_template": self._create_flair_template,
            "reddit.update_flair_template": self._update_flair_template,
            "reddit.delete_flair_template": self._delete_flair_template,
            "reddit.clear_flair_templates": self._clear_flair_templates,
            "reddit.reorder_flair_templates": self._reorder_flair_templates,
            "reddit.configure_flair": self._configure_flair,
            "reddit.list_wiki_discussions": self._list_wiki_discussions,
            "reddit.hide_wiki_revision": self._hide_wiki_revision,
            "reddit.revert_wiki_page": self._revert_wiki_page,
            "reddit.get_wiki_page_settings": self._get_wiki_page_settings,
            "reddit.update_wiki_page_settings": self._update_wiki_page_settings,
            "reddit.add_wiki_editor": self._add_wiki_editor,
            "reddit.remove_wiki_editor": self._remove_wiki_editor,
            "reddit.list_modmail": self._list_modmail,
            "reddit.get_modmail": self._get_modmail,
            "reddit.create_modmail": self._create_modmail,
            "reddit.reply_modmail": self._reply_modmail,
            "reddit.archive_modmail": self._archive_modmail,
            "reddit.highlight_modmail": self._highlight_modmail,
            "reddit.mute_modmail_user": self._mute_modmail_user,
            "reddit.unmute_modmail_user": self._unmute_modmail_user,
            "reddit.temp_ban_modmail_user": self._temp_ban_modmail_user,
            "reddit.unban_modmail_user": self._unban_modmail_user,
            "reddit.approve_modmail_user": self._approve_modmail_user,
            "reddit.mark_modmail_read": self._mark_modmail_read,
            "reddit.bulk_read_modmail": self._bulk_read_modmail,
            "reddit.get_modmail_unread_count": self._get_modmail_unread_count,
            "reddit.list_modmail_subreddits": self._list_modmail_subreddits,
            "reddit.get_modmail_user": self._get_modmail_user,
            "reddit.list_mod_notes": self._list_mod_notes,
            "reddit.create_mod_note": self._create_mod_note,
            "reddit.delete_mod_note": self._delete_mod_note,
            "reddit.list_recent_mod_notes": self._list_recent_mod_notes,
            "reddit.set_reports_snoozed": self._set_reports_snoozed,
            "reddit.report_user": self._report_user,
            "reddit.follow_post": self._follow_post,
            "reddit.mark_visited": self._mark_visited,
            "reddit.get_users_by_id": self._get_users_by_id,
            "reddit.get_submit_text": self._get_submit_text,
            "reddit.autocomplete_subreddits": self._autocomplete_subreddits,
            "reddit.delete_subreddit_image": self._delete_subreddit_image,
            "reddit.list_announcements": self._list_announcements,
            "reddit.mark_announcements_read": self._mark_announcements_read,
            "reddit.hide_announcements": self._hide_announcements,
            "reddit.list_feed_filters": self._list_feed_filters,
            "reddit.add_feed_filter": self._add_feed_filter,
            "reddit.remove_feed_filter": self._remove_feed_filter,
            "reddit.list_emojis": self._list_emojis,
            "reddit.delete_emoji": self._delete_emoji,
            "reddit.update_emoji": self._update_emoji,
            "reddit.set_emoji_size": self._set_emoji_size,
            "reddit.list_widgets": self._list_widgets,
            "reddit.create_text_widget": self._create_text_widget,
            "reddit.create_community_list_widget": self._create_community_list_widget,
            "reddit.create_post_flair_widget": self._create_post_flair_widget,
            "reddit.create_calendar_widget": self._create_calendar_widget,
            "reddit.create_button_widget": self._create_button_widget,
            "reddit.create_menu_widget": self._create_menu_widget,
            "reddit.update_widget": self._update_widget,
            "reddit.delete_widget": self._delete_widget,
            "reddit.reorder_widgets": self._reorder_widgets,
            "reddit.list_collections": self._list_collections,
            "reddit.get_collection": self._get_collection,
            "reddit.follow_collection": self._follow_collection,
            "reddit.create_collection": self._create_collection,
            "reddit.update_collection": self._update_collection,
            "reddit.delete_collection": self._delete_collection,
            "reddit.add_collection_post": self._add_collection_post,
            "reddit.remove_collection_post": self._remove_collection_post,
            "reddit.reorder_collection": self._reorder_collection,
            "reddit.get_live_now": self._get_live_now,
            "reddit.get_live_threads": self._get_live_threads,
            "reddit.get_live_thread": self._get_live_thread,
            "reddit.list_live_updates": self._list_live_updates,
            "reddit.get_live_update": self._get_live_update,
            "reddit.list_live_contributors": self._list_live_contributors,
            "reddit.list_live_discussions": self._list_live_discussions,
            "reddit.create_live_thread": self._create_live_thread,
            "reddit.update_live_thread": self._update_live_thread,
            "reddit.post_live_update": self._post_live_update,
            "reddit.close_live_thread": self._close_live_thread,
            "reddit.delete_live_update": self._delete_live_update,
            "reddit.strike_live_update": self._strike_live_update,
            "reddit.invite_live_contributor": self._invite_live_contributor,
            "reddit.accept_live_invite": self._accept_live_invite,
            "reddit.leave_live_thread": self._leave_live_thread,
            "reddit.remove_live_contributor": self._remove_live_contributor,
            "reddit.set_live_contributor_permissions": self._set_live_contributor_permissions,
            "reddit.report_live_thread": self._report_live_thread,
            "reddit.set_live_discussion_hidden": self._set_live_discussion_hidden,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Auth / HTTP helpers -------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        oauth = self._build_oauth(credentials)
        headers = {
            **oauth.auth_header(),
            "User-Agent": self.user_agent,
        }
        return self._http_factory(), headers

    def _build_oauth(self, credentials: dict) -> OAuth2Client:
        token = from_credentials(credentials)
        if not token.access_token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return OAuth2Client(token=token, refresh_fn=self._refresh)

    def _refresh(self, old: OAuth2Token) -> OAuth2Token:
        """Reddit's refresh grant uses HTTP Basic auth (client_id:client_secret)
        and the standard ``refresh_token`` grant_type. The shared OAuth2Client's
        endpoint mode posts client_id/secret as form fields, which Reddit
        rejects — hence this custom callback."""
        if not old.refresh_token:
            raise ExecutionError(
                BAD_REQUEST, "token expired and no refresh_token available"
            )
        if not (self.client_id and self.client_secret):
            raise ExecutionError(
                BAD_REQUEST,
                "REDDIT_CLIENT_ID/REDDIT_CLIENT_SECRET required to refresh token",
            )
        try:
            resp = requests.post(
                TOKEN_URL,
                auth=(self.client_id, self.client_secret),
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": old.refresh_token,
                },
                headers={"User-Agent": self.user_agent},
                timeout=30,
            )
        except requests.RequestException as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"token endpoint network error: {e}", retryable=True
            ) from e
        if resp.status_code != 200:
            raise ExecutionError(
                BAD_REQUEST,
                f"reddit refresh failed: {resp.status_code} {resp.text[:200]}",
            )
        body = resp.json()
        expires_at = None
        if "expires_in" in body:
            expires_at = time.time() + float(body["expires_in"])
        return OAuth2Token(
            access_token=body["access_token"],
            refresh_token=body.get("refresh_token") or old.refresh_token,
            expires_at=expires_at,
            token_type=body.get("token_type") or "Bearer",
            scope=body.get("scope") or old.scope,
        )

    # -- Read capabilities ---------------------------------------------------

    def _list_subscribed_subs(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 100), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        listing = http.get_json(
            "/subreddits/mine/subscriber", params=query, headers=headers
        )
        data = listing.get("data") or {}
        return {
            "subs": [
                _format_sub(child.get("data") or {})
                for child in data.get("children") or []
            ],
            "after": data.get("after"),
        }

    def _read_home_feed(self, params: dict, credentials: dict) -> dict:
        sort = params.get("sort", "best")
        _ensure_enum("sort", sort, ["best", "hot", "new", "rising", "top"])
        http, headers = self._http(credentials)
        query = self._listing_query(params)
        path = "/" if sort == "best" else f"/{sort}"
        listing = http.get_json(path, params=query, headers=headers)
        return _format_listing(listing, key="posts")

    def _read_subreddit(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit", _MOD_SR_RE)
        sort = params.get("sort", "hot")
        _ensure_enum("sort", sort, ["hot", "new", "top", "rising", "controversial"])
        http, headers = self._http(credentials)
        query = self._listing_query(params)
        listing = http.get_json(f"/r/{subreddit}/{sort}", params=query, headers=headers)
        return _format_listing(listing, key="posts")

    def _read_post(self, params: dict, credentials: dict) -> dict:
        post_id = _segment(params, "post_id", _BASE36_RE)
        http, headers = self._http(credentials)
        query: dict[str, Any] = {
            "depth": _clamp(params.get("depth", 5), 1, 10),
            "limit": _clamp(params.get("limit", 100), 1, 500),
        }
        if params.get("sort"):
            query["sort"] = params["sort"]
        resp = http.get_json(f"/comments/{post_id}", params=query, headers=headers)
        # Reddit returns [post_listing, comments_listing].
        post_listing, comment_listing = (resp + [None, None])[:2]
        post = None
        if post_listing:
            children = (post_listing.get("data") or {}).get("children") or []
            if children:
                post = _format_post(children[0].get("data") or {})
        comments = []
        if comment_listing:
            children = (comment_listing.get("data") or {}).get("children") or []
            comments = [_format_comment_node(c) for c in children]
        return {"post": post, "comments": comments}

    def _search(self, params: dict, credentials: dict) -> dict:
        q = _required(params, "q")
        http, headers = self._http(credentials)
        query: dict[str, Any] = {
            "q": q,
            "sort": params.get("sort", "relevance"),
            "type": params.get("type", "link"),
            "limit": _clamp(params.get("limit", 25), 1, 100),
        }
        if params.get("time"):
            query["t"] = params["time"]
        subreddit = params.get("subreddit")
        if subreddit:
            subreddit = _segment(params, "subreddit", _MOD_SR_RE)
            query["restrict_sr"] = "true"
            path = f"/r/{subreddit}/search"
        else:
            path = "/search"
        listing = http.get_json(path, params=query, headers=headers)
        return _format_listing(listing, key="results")

    def _list_saved(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._fetch_me(http, headers)
        username = me.get("name")
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("type"):
            query["type"] = params["type"]
        listing = http.get_json(
            f"/user/{username}/saved", params=query, headers=headers
        )
        return _format_listing(listing, key="items")

    def _read_inbox(self, params: dict, credentials: dict) -> dict:
        filt = params.get("filter", "unread")
        _ensure_enum(
            "filter",
            filt,
            [
                "inbox",
                "unread",
                "messages",
                "comments",
                "selfreply",
                "mentions",
                "sent",
            ],
        )
        http, headers = self._http(credentials)
        query: dict[str, Any] = {
            "limit": _clamp(params.get("limit", 25), 1, 100),
            "mark": "true" if params.get("mark") else "false",
        }
        listing = http.get_json(f"/message/{filt}", params=query, headers=headers)
        data = listing.get("data") or {}
        items = [
            _format_inbox_item(c.get("data") or {}) for c in data.get("children") or []
        ]
        return {"items": items, "after": data.get("after")}

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        me = self._fetch_me(http, headers)
        return {
            "name": me.get("name"),
            "id": me.get("id"),
            "link_karma": me.get("link_karma", 0),
            "comment_karma": me.get("comment_karma", 0),
            "has_mail": bool(me.get("has_mail")),
            "created_utc": me.get("created_utc"),
        }

    def _fetch_me(self, http: HTTPClient, headers: dict) -> dict:
        payload = http.get_json("/api/v1/me", headers=headers) or {}
        # /me echoes Reddit's modhash (a CSRF-style token usable against the
        # legacy cookie-auth API) plus a `features` map. Neither is needed by
        # callers and modhash widens the surface, so drop both before returning.
        return scrub.drop(payload, ["modhash", "features"])

    def _list_user_posts(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        filt = params.get("filter", "overview")
        _ensure_enum(
            "filter",
            filt,
            [
                "overview",
                "submitted",
                "comments",
                "upvoted",
                "downvoted",
                "hidden",
                "gilded",
            ],
        )
        http, headers = self._http(credentials)
        query: dict[str, Any] = {
            "sort": params.get("sort", "new"),
            "limit": _clamp(params.get("limit", 25), 1, 100),
        }
        if params.get("after"):
            query["after"] = params["after"]
        listing = http.get_json(
            f"/user/{username}/{filt}", params=query, headers=headers
        )
        return _format_listing(listing, key="items")

    # -- Write capabilities --------------------------------------------------

    def _submit_post(self, params: dict, credentials: dict) -> dict:
        subreddit = _required(params, "subreddit")
        kind = _required(params, "kind")
        title = _required(params, "title")
        _ensure_enum("kind", kind, ["self", "link"])
        body: dict[str, Any] = {
            "sr": subreddit,
            "kind": kind,
            "title": title,
            "api_type": "json",
            "nsfw": _bool(params.get("nsfw")),
            "spoiler": _bool(params.get("spoiler")),
            "sendreplies": _bool(params.get("send_replies", True)),
        }
        if kind == "self":
            body["text"] = params.get("text", "")
        else:
            body["url"] = _required(params, "url")
        if params.get("flair_id"):
            body["flair_id"] = params["flair_id"]

        http, headers = self._http(credentials)
        resp = http.post("/api/submit", data=body, headers=headers).json()
        data = ((resp or {}).get("json") or {}).get("data") or {}
        errors = ((resp or {}).get("json") or {}).get("errors") or []
        if errors:
            raise ExecutionError(BAD_REQUEST, f"reddit rejected submit: {errors}")
        return {
            "id": data.get("id"),
            "name": data.get("name"),
            "url": data.get("url"),
            "permalink": ("https://www.reddit.com" + data["permalink"])
            if data.get("permalink")
            else None,
        }

    def _comment(self, params: dict, credentials: dict) -> dict:
        parent = _required(params, "parent")
        text = _required(params, "text")
        http, headers = self._http(credentials)
        body = {"thing_id": parent, "text": text, "api_type": "json"}
        resp = http.post("/api/comment", data=body, headers=headers).json()
        json_body = (resp or {}).get("json") or {}
        errors = json_body.get("errors") or []
        if errors:
            raise ExecutionError(BAD_REQUEST, f"reddit rejected comment: {errors}")
        things = (json_body.get("data") or {}).get("things") or []
        if not things:
            return {"id": None, "name": None, "body": text}
        comment = (things[0] or {}).get("data") or {}
        return {
            "id": comment.get("id"),
            "name": comment.get("name"),
            "body": comment.get("body", text),
        }

    def _vote(self, params: dict, credentials: dict) -> dict:
        thing = _required(params, "thing")
        direction = params.get("dir")
        if direction is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: dir")
        if int(direction) not in (-1, 0, 1):
            raise ExecutionError(BAD_REQUEST, "dir must be -1, 0, or 1")
        http, headers = self._http(credentials)
        http.post(
            "/api/vote",
            data={"id": thing, "dir": str(int(direction))},
            headers=headers,
        )
        return {"ok": True}

    def _save(self, params: dict, credentials: dict) -> dict:
        thing = _required(params, "thing")
        unsave = bool(params.get("unsave"))
        http, headers = self._http(credentials)
        path = "/api/unsave" if unsave else "/api/save"
        body: dict[str, Any] = {"id": thing}
        if not unsave and params.get("category"):
            body["category"] = params["category"]
        http.post(path, data=body, headers=headers)
        return {"ok": True}

    def _send_message(self, params: dict, credentials: dict) -> dict:
        to = _required(params, "to")
        subject = _required(params, "subject")
        text = _required(params, "text")
        http, headers = self._http(credentials)
        resp = http.post(
            "/api/compose",
            data={"to": to, "subject": subject, "text": text, "api_type": "json"},
            headers=headers,
        ).json()
        errors = ((resp or {}).get("json") or {}).get("errors") or []
        if errors:
            raise ExecutionError(BAD_REQUEST, f"reddit rejected message: {errors}")
        return {"ok": True}

    def _mark_read(self, params: dict, credentials: dict) -> dict:
        all_inbox = bool(params.get("all"))
        ids = params.get("ids") or []
        http, headers = self._http(credentials)
        if all_inbox:
            http.post("/api/read_all_messages", headers=headers)
            return {"ok": True}
        if not ids:
            raise ExecutionError(BAD_REQUEST, "mark_read requires ids or all=true")
        http.post("/api/read_message", data={"id": ",".join(ids)}, headers=headers)
        return {"ok": True}

    def _subscribe(self, params: dict, credentials: dict) -> dict:
        subreddit = _required(params, "subreddit")
        action = params.get("action", "sub")
        _ensure_enum("action", action, ["sub", "unsub"])
        http, headers = self._http(credentials)
        http.post(
            "/api/subscribe",
            data={"action": action, "sr_name": subreddit},
            headers=headers,
        )
        return {"ok": True}

    # -- Additional write/read capabilities ---------------------------------

    def _edit(self, params: dict, credentials: dict) -> dict:
        thing_id = _required(params, "thing_id")
        text = _required(params, "text")
        http, headers = self._http(credentials)
        resp = http.post(
            "/api/editusertext",
            data={"thing_id": thing_id, "text": text, "api_type": "json"},
            headers=headers,
        ).json()
        json_body = (resp or {}).get("json") or {}
        errors = json_body.get("errors") or []
        if errors:
            raise ExecutionError(BAD_REQUEST, f"reddit rejected edit: {errors}")
        things = (json_body.get("data") or {}).get("things") or []
        name = ((things[0] or {}).get("data") or {}).get("name") if things else None
        return {"ok": True, "name": name}

    def _delete(self, params: dict, credentials: dict) -> dict:
        thing_id = _required(params, "id")
        http, headers = self._http(credentials)
        http.post("/api/del", data={"id": thing_id}, headers=headers)
        return {"ok": True}

    def _hide(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "hide requires ids")
        unhide = bool(params.get("unhide"))
        http, headers = self._http(credentials)
        path = "/api/unhide" if unhide else "/api/hide"
        http.post(path, data={"id": ",".join(ids)}, headers=headers)
        return {"ok": True}

    def _morechildren(self, params: dict, credentials: dict) -> dict:
        link_id = _required(params, "link_id")
        children = params.get("children") or []
        if not children:
            raise ExecutionError(BAD_REQUEST, "morechildren requires children")
        http, headers = self._http(credentials)
        query: dict[str, Any] = {
            "link_id": link_id,
            "children": ",".join(children),
            "api_type": "json",
        }
        if params.get("sort"):
            query["sort"] = params["sort"]
        resp = http.get_json("/api/morechildren", params=query, headers=headers) or {}
        things = ((resp.get("json") or {}).get("data") or {}).get("things") or []
        return {"things": things}

    def _info(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, Any] = {}
        for src in ("id", "url", "sr_name"):
            if params.get(src):
                query[src] = params[src]
        if not query:
            raise ExecutionError(BAD_REQUEST, "info requires one of: id, url, sr_name")
        listing = http.get_json("/api/info", params=query, headers=headers)
        return _format_listing(listing, key="items")

    def _get_subreddit_about(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/r/{subreddit}/about", headers=headers) or {}
        return {"data": payload.get("data") or {}}

    def _get_subreddit_rules(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/r/{subreddit}/about/rules", headers=headers) or {}
        return {
            "rules": payload.get("rules") or [],
            "site_rules": payload.get("site_rules") or [],
        }

    def _get_karma(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/api/v1/me/karma", headers=headers) or {}
        return {"data": payload.get("data") or []}

    def _get_trophies(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/api/v1/me/trophies", headers=headers) or {}
        trophies = (
            ((payload.get("data") or {}).get("trophies"))
            or payload.get("trophies")
            or []
        )
        return {"trophies": trophies}

    def _search_subreddits(self, params: dict, credentials: dict) -> dict:
        q = _required(params, "q")
        http, headers = self._http(credentials)
        query: dict[str, Any] = {
            "q": q,
            "limit": _clamp(params.get("limit", 25), 1, 100),
            "include_over_18": _bool(params.get("include_over_18")),
        }
        if params.get("after"):
            query["after"] = params["after"]
        listing = (
            http.get_json("/subreddits/search", params=query, headers=headers) or {}
        )
        data = listing.get("data") or {}
        subs = [
            _format_sub(child.get("data") or {}) for child in data.get("children") or []
        ]
        return {"subs": subs, "after": data.get("after")}

    def _list_multis(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/api/multi/mine", headers=headers) or []
        multis = []
        for entry in payload if isinstance(payload, list) else []:
            data = (entry or {}).get("data") or {}
            multis.append(
                {
                    "display_name": data.get("display_name"),
                    "path": data.get("path"),
                    "subreddits": [s.get("name") for s in data.get("subreddits") or []],
                }
            )
        return {"multis": multis}

    def _block_user(self, params: dict, credentials: dict) -> dict:
        account_id = params.get("account_id")
        name = params.get("name")
        if not account_id and not name:
            raise ExecutionError(BAD_REQUEST, "block_user requires account_id or name")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {}
        if account_id:
            body["account_id"] = account_id
        if name:
            body["name"] = name
        http.post("/api/block_user", data=body, headers=headers)
        return {"ok": True}

    # -- Account / social graph ---------------------------------------------

    def _get_prefs(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/api/v1/me/prefs", headers=headers) or {}
        return {"prefs": payload}

    def _list_friends(self, params: dict, credentials: dict) -> dict:
        return self._user_list("/api/v1/me/friends", credentials)

    def _list_blocked(self, params: dict, credentials: dict) -> dict:
        return self._user_list("/api/v1/me/blocked", credentials)

    def _list_trusted(self, params: dict, credentials: dict) -> dict:
        return self._user_list("/prefs/trusted", credentials)

    def _user_list(self, path: str, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json(path, headers=headers)
        return {"users": [_format_relation(u) for u in _user_list_children(payload)]}

    def _get_friend(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/api/v1/me/friends/{username}", headers=headers)
        return {"friend": _format_relation(payload or {})}

    def _add_friend(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        body: dict[str, Any] = {"name": username}
        if params.get("note"):
            body["note"] = params["note"]
        http, headers = self._http(credentials)
        payload = http.put(
            f"/api/v1/me/friends/{username}", json=body, headers=headers
        ).json()
        return {"friend": _format_relation(payload or {})}

    def _remove_friend(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        http.delete(f"/api/v1/me/friends/{username}", headers=headers)
        return {"ok": True}

    # -- Browse subreddits and users ----------------------------------------

    def _list_subreddits(self, params: dict, credentials: dict) -> dict:
        where = params.get("where", "popular")
        _ensure_enum("where", where, ["popular", "new", "default", "premium"])
        return self._sub_listing(f"/subreddits/{where}", params, credentials)

    def _list_my_subreddits(self, params: dict, credentials: dict) -> dict:
        where = params.get("where", "moderator")
        _ensure_enum("where", where, ["contributor", "moderator", "streams"])
        return self._sub_listing(f"/subreddits/mine/{where}", params, credentials)

    def _sub_listing(self, path: str, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        listing = http.get_json(path, params=query, headers=headers) or {}
        data = listing.get("data") or {}
        return {
            "subs": [
                _format_sub(c.get("data") or {}) for c in data.get("children") or []
            ],
            "after": data.get("after"),
        }

    def _search_subreddit_names(self, params: dict, credentials: dict) -> dict:
        q = _required(params, "q")
        http, headers = self._http(credentials)
        body = {
            "query": q,
            "exact": _bool(params.get("exact")),
            "include_over_18": _bool(params.get("include_over_18")),
            "include_unadvertisable": _bool(params.get("include_unadvertisable", True)),
        }
        payload = (
            http.post("/api/search_reddit_names", data=body, headers=headers).json()
            or {}
        )
        return {"names": payload.get("names") or []}

    def _get_post_requirements(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/api/v1/{subreddit}/post_requirements", headers=headers
        )
        return {"requirements": payload or {}}

    def _list_users(self, params: dict, credentials: dict) -> dict:
        where = params.get("where", "popular")
        _ensure_enum("where", where, ["popular", "new"])
        http, headers = self._http(credentials)
        query = self._listing_query(params)
        listing = http.get_json(f"/users/{where}", params=query, headers=headers)
        return _format_account_listing(listing)

    def _search_users(self, params: dict, credentials: dict) -> dict:
        q = _required(params, "q")
        http, headers = self._http(credentials)
        query = self._listing_query(params)
        query["q"] = q
        listing = http.get_json("/users/search", params=query, headers=headers)
        return _format_account_listing(listing)

    def _get_user_about(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/user/{username}/about", headers=headers) or {}
        return {"user": _format_account(payload.get("data") or {})}

    def _check_username_available(self, params: dict, credentials: dict) -> dict:
        username = _required(params, "username")
        http, headers = self._http(credentials)
        payload = http.get_json(
            "/api/username_available", params={"user": username}, headers=headers
        )
        return {"username": username, "available": payload is True}

    def _get_user_trophies(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        payload = (
            http.get_json(f"/api/v1/user/{username}/trophies", headers=headers) or {}
        )
        trophies = (payload.get("data") or {}).get("trophies") or []
        return {"trophies": [(t or {}).get("data") or {} for t in trophies]}

    def _list_duplicates(self, params: dict, credentials: dict) -> dict:
        post_id = _segment(params, "post_id", _BASE36_RE)
        http, headers = self._http(credentials)
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("crossposts_only"):
            query["crossposts_only"] = "true"
        resp = http.get_json(f"/duplicates/{post_id}", params=query, headers=headers)
        post_listing, dup_listing = ((resp or []) + [None, None])[:2]
        post = None
        children = ((post_listing or {}).get("data") or {}).get("children") or []
        if children:
            post = _format_post(children[0].get("data") or {})
        dups = _format_listing(dup_listing or {}, key="duplicates")
        return {"post": post, **dups}

    # -- Post management ----------------------------------------------------

    def _crosspost(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        title = _required(params, "title")
        source = _required(params, "crosspost_fullname")
        body: dict[str, Any] = {
            "sr": subreddit,
            "kind": "crosspost",
            "title": title,
            "crosspost_fullname": source,
            "api_type": "json",
            "nsfw": _bool(params.get("nsfw")),
            "spoiler": _bool(params.get("spoiler")),
            "sendreplies": _bool(params.get("send_replies", True)),
        }
        if params.get("flair_id"):
            body["flair_id"] = params["flair_id"]
        http, headers = self._http(credentials)
        resp = http.post("/api/submit", data=body, headers=headers).json()
        data = _raise_json_errors(resp, "crosspost").get("data") or {}
        return {
            "id": data.get("id"),
            "name": data.get("name"),
            "url": data.get("url"),
            "permalink": ("https://www.reddit.com" + data["permalink"])
            if data.get("permalink")
            else None,
        }

    def _report(self, params: dict, credentials: dict) -> dict:
        thing_id = _required(params, "thing_id")
        body: dict[str, Any] = {"thing_id": thing_id, "api_type": "json"}
        for key in ("reason", "rule_reason", "site_reason", "other_reason"):
            if params.get(key):
                body[key] = params[key]
        if len(body) == 2:
            raise ExecutionError(
                BAD_REQUEST,
                "report requires one of: reason, rule_reason, site_reason, other_reason",
            )
        http, headers = self._http(credentials)
        resp = http.post("/api/report", data=body, headers=headers).json()
        _raise_json_errors(resp, "report")
        return {"ok": True}

    def _set_send_replies(self, params: dict, credentials: dict) -> dict:
        thing_id = _required(params, "thing_id")
        enabled = params.get("enabled")
        if enabled is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabled")
        http, headers = self._http(credentials)
        http.post(
            "/api/sendreplies",
            data={"id": thing_id, "state": _bool(enabled)},
            headers=headers,
        )
        return {"ok": True}

    def _set_nsfw(self, params: dict, credentials: dict) -> dict:
        return self._toggle(params, credentials, "nsfw", "marknsfw", "unmarknsfw")

    def _set_spoiler(self, params: dict, credentials: dict) -> dict:
        return self._toggle(params, credentials, "spoiler", "spoiler", "unspoiler")

    def _toggle(
        self, params: dict, credentials: dict, flag: str, on: str, off: str
    ) -> dict:
        thing_id = _required(params, "thing_id")
        if params.get(flag) is None:
            raise ExecutionError(BAD_REQUEST, f"missing required parameter: {flag}")
        http, headers = self._http(credentials)
        path = f"/api/{on}" if params[flag] else f"/api/{off}"
        http.post(path, data={"id": thing_id}, headers=headers)
        return {"ok": True}

    # -- Private message management -----------------------------------------

    def _mark_unread(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "mark_unread requires ids")
        http, headers = self._http(credentials)
        http.post("/api/unread_message", data={"id": ",".join(ids)}, headers=headers)
        return {"ok": True}

    def _delete_message(self, params: dict, credentials: dict) -> dict:
        message_id = _required(params, "id")
        http, headers = self._http(credentials)
        http.post("/api/del_msg", data={"id": message_id}, headers=headers)
        return {"ok": True}

    def _collapse_message(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "collapse_message requires ids")
        path = (
            "/api/uncollapse_message"
            if params.get("uncollapse")
            else "/api/collapse_message"
        )
        http, headers = self._http(credentials)
        http.post(path, data={"id": ",".join(ids)}, headers=headers)
        return {"ok": True}

    def _block_author(self, params: dict, credentials: dict) -> dict:
        thing_id = _required(params, "id")
        http, headers = self._http(credentials)
        http.post("/api/block", data={"id": thing_id}, headers=headers)
        return {"ok": True}

    # -- Flair --------------------------------------------------------------

    def _list_link_flair(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/r/{subreddit}/api/link_flair_v2", headers=headers)
        return {"templates": [_format_flair_template(t) for t in payload or []]}

    def _list_user_flair(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/r/{subreddit}/api/user_flair_v2", headers=headers)
        return {"templates": [_format_flair_template(t) for t in payload or []]}

    def _select_flair(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        link = params.get("link")
        name = params.get("name")
        if bool(link) == bool(name):
            raise ExecutionError(
                BAD_REQUEST, "select_flair requires exactly one of: link, name"
            )
        body: dict[str, Any] = {"api_type": "json"}
        if link:
            body["link"] = link
        else:
            body["name"] = _segment(params, "name")
        for key in ("flair_template_id", "text"):
            if params.get(key) is not None:
                body[key] = params[key]
        http, headers = self._http(credentials)
        resp = http.post(
            f"/r/{subreddit}/api/selectflair", data=body, headers=headers
        ).json()
        _raise_json_errors(resp, "flair")
        return {"ok": True}

    def _set_flair_enabled(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabled")
        http, headers = self._http(credentials)
        http.post(
            f"/r/{subreddit}/api/setflairenabled",
            data={"flair_enabled": _bool(params["enabled"]), "api_type": "json"},
            headers=headers,
        )
        return {"ok": True}

    # -- Multireddits -------------------------------------------------------

    def _list_user_multis(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/api/multi/user/{username}", headers=headers)
        entries = payload if isinstance(payload, list) else []
        return {"multis": [_format_multi((e or {}).get("data") or {}) for e in entries]}

    def _get_multi(self, params: dict, credentials: dict) -> dict:
        path = _multipath(params)
        http, headers = self._http(credentials)
        payload = http.get_json(f"/api/multi/{path}", headers=headers) or {}
        return {"multi": _format_multi(payload.get("data") or {})}

    def _read_multi(self, params: dict, credentials: dict) -> dict:
        path = _multipath(params)
        sort = params.get("sort", "hot")
        _ensure_enum("sort", sort, ["hot", "new", "top", "rising", "controversial"])
        http, headers = self._http(credentials)
        query = self._listing_query(params)
        listing = http.get_json(f"/{path}/{sort}", params=query, headers=headers)
        return _format_listing(listing, key="posts")

    def _create_multi(self, params: dict, credentials: dict) -> dict:
        name = _segment(params, "name", _MULTI_NAME_RE)
        model = _multi_model(params)
        model.setdefault("display_name", name)
        http, headers = self._http(credentials)
        username = self._fetch_me(http, headers).get("name")
        payload = http.post(
            f"/api/multi/user/{username}/m/{name}",
            data={"model": json.dumps(model)},
            headers=headers,
        ).json()
        return {"multi": _format_multi((payload or {}).get("data") or {})}

    def _update_multi(self, params: dict, credentials: dict) -> dict:
        path = _multipath(params)
        model = _multi_model(params)
        if not model:
            raise ExecutionError(BAD_REQUEST, "update_multi requires a field to change")
        http, headers = self._http(credentials)
        payload = http.put(
            f"/api/multi/{path}", data={"model": json.dumps(model)}, headers=headers
        ).json()
        return {"multi": _format_multi((payload or {}).get("data") or {})}

    def _delete_multi(self, params: dict, credentials: dict) -> dict:
        path = _multipath(params)
        http, headers = self._http(credentials)
        http.delete(f"/api/multi/{path}", headers=headers)
        return {"ok": True}

    def _add_multi_subreddit(self, params: dict, credentials: dict) -> dict:
        path = _multipath(params)
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        http.put(
            f"/api/multi/{path}/r/{subreddit}",
            data={"model": json.dumps({"name": subreddit})},
            headers=headers,
        )
        return {"ok": True}

    def _remove_multi_subreddit(self, params: dict, credentials: dict) -> dict:
        path = _multipath(params)
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        http.delete(f"/api/multi/{path}/r/{subreddit}", headers=headers)
        return {"ok": True}

    def _copy_multi(self, params: dict, credentials: dict) -> dict:
        source = _multipath(params)
        name = _segment(params, "name", _MULTI_NAME_RE)
        http, headers = self._http(credentials)
        username = self._fetch_me(http, headers).get("name")
        body: dict[str, Any] = {
            "from": source,
            "to": f"user/{username}/m/{name}",
            "display_name": params.get("display_name") or name,
        }
        if params.get("description_md"):
            body["description_md"] = params["description_md"]
        payload = http.post("/api/multi/copy", data=body, headers=headers).json()
        return {"multi": _format_multi((payload or {}).get("data") or {})}

    # -- Wiki ---------------------------------------------------------------

    def _list_wiki_pages(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/r/{subreddit}/wiki/pages", headers=headers) or {}
        return {"pages": payload.get("data") or []}

    def _read_wiki_page(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        page = _segment(params, "page", _WIKI_PAGE_RE)
        query: dict[str, Any] = {}
        if params.get("revision"):
            query["v"] = params["revision"]
        http, headers = self._http(credentials)
        payload = (
            http.get_json(f"/r/{subreddit}/wiki/{page}", params=query, headers=headers)
            or {}
        )
        data = payload.get("data") or {}
        return {
            "page": page,
            "content_md": data.get("content_md", ""),
            "revision_id": data.get("revision_id"),
            "revision_date": data.get("revision_date"),
            "revision_by": ((data.get("revision_by") or {}).get("data") or {}).get(
                "name"
            ),
            "reason": data.get("reason"),
            "may_revise": bool(data.get("may_revise")),
        }

    def _list_wiki_revisions(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        path = f"/r/{subreddit}/wiki/revisions"
        if params.get("page"):
            path += "/" + _segment(params, "page", _WIKI_PAGE_RE)
        http, headers = self._http(credentials)
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        listing = http.get_json(path, params=query, headers=headers) or {}
        data = listing.get("data") or {}
        return {
            "revisions": [_format_wiki_revision(r) for r in data.get("children") or []],
            "after": data.get("after"),
        }

    def _edit_wiki_page(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        page = _segment(params, "page", _WIKI_PAGE_RE)
        content = _required(params, "content")
        body: dict[str, Any] = {"page": page, "content": content}
        if params.get("reason"):
            body["reason"] = params["reason"]
        if params.get("previous"):
            body["previous"] = params["previous"]
        http, headers = self._http(credentials)
        http.post(f"/r/{subreddit}/api/wiki/edit", data=body, headers=headers)
        return {"ok": True}

    # -- Account extras -----------------------------------------------------

    def _set_prefs(self, params: dict, credentials: dict) -> dict:
        body = {k: params[k] for k in _PREF_FIELDS if params.get(k) is not None}
        if not body:
            raise ExecutionError(BAD_REQUEST, "set_prefs requires a field to change")
        http, headers = self._http(credentials)
        payload = http.patch("/api/v1/me/prefs", json=body, headers=headers).json()
        return {"prefs": payload or {}}

    def _unblock_user(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        account_id = self._fetch_me(http, headers).get("id")
        if not account_id:
            raise ExecutionError(
                UPSTREAM_ERROR, "Reddit /me response missing account id"
            )
        resp = http.post_json(
            "/r/all/api/unfriend",
            data={
                "name": username,
                "type": "enemy",
                "container": f"t2_{account_id}",
                "api_type": "json",
            },
            headers=headers,
        )
        _raise_json_errors(resp, "unblock")
        return {"ok": True}

    def _unblock_subreddit(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        fullname = self._subreddit_fullname(http, headers, subreddit)
        http.post("/api/unblock_subreddit", data={"id": fullname}, headers=headers)
        return {"ok": True}

    def _list_saved_categories(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/api/saved_categories", headers=headers) or {}
        return {
            "categories": [
                (c or {}).get("category") for c in payload.get("categories") or []
            ]
        }

    def _set_quarantine_optin(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        if params.get("opt_in") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: opt_in")
        path = "/api/quarantine_optin" if params["opt_in"] else "/api/quarantine_optout"
        http, headers = self._http(credentials)
        http.post(path, data={"sr_name": subreddit}, headers=headers)
        return {"ok": True}

    # -- Browse extras ------------------------------------------------------

    def _list_domain(self, params: dict, credentials: dict) -> dict:
        domain = _segment(params, "domain", _DOMAIN_RE)
        if ".." in domain:
            raise ExecutionError(BAD_REQUEST, f"invalid domain: {domain!r}")
        sort = params.get("sort", "hot")
        _ensure_enum("sort", sort, ["hot", "new", "top", "rising", "controversial"])
        http, headers = self._http(credentials)
        query = self._listing_query(params)
        listing = http.get_json(
            f"/domain/{domain}/{sort}", params=query, headers=headers
        )
        return _format_listing(listing, key="posts")

    def _list_user_moderated_subreddits(self, params: dict, credentials: dict) -> dict:
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        payload = (
            http.get_json(f"/user/{username}/moderated_subreddits", headers=headers)
            or {}
        )
        return {
            "subs": [
                {
                    "name": s.get("sr"),
                    "display_name": s.get("title") or s.get("sr"),
                    "subscribers": s.get("subscribers", 0),
                    "over18": bool(s.get("over_18")),
                    "url": s.get("url"),
                }
                for s in payload.get("data") or []
            ]
        }

    def _get_sticky(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        slot = int(params.get("slot", 1))
        if slot not in (1, 2):
            raise ExecutionError(BAD_REQUEST, "slot must be 1 or 2")
        http, headers = self._http(credentials)
        resp = http.get(
            f"/r/{subreddit}/about/sticky",
            params={"num": slot},
            headers=headers,
            allow_redirects=False,
            extra_ok_statuses={301, 302},
        )
        if resp.status_code in (301, 302):
            match = _COMMENTS_PATH_RE.search(resp.headers.get("Location") or "")
            if not match:
                raise ExecutionError(NOT_FOUND, "no sticky post in that slot")
            return {"post_id": match.group(1), "name": f"t3_{match.group(1)}"}
        post_listing = (resp.json() or [None])[0] if resp.content else None
        children = ((post_listing or {}).get("data") or {}).get("children") or []
        if not children:
            raise ExecutionError(NOT_FOUND, "no sticky post in that slot")
        post = children[0].get("data") or {}
        return {"post_id": post.get("id"), "name": post.get("name")}

    # -- Moderation: posts and comments -------------------------------------

    def _approve(self, params: dict, credentials: dict) -> dict:
        return self._mod_post("/api/approve", params, credentials)

    def _remove(self, params: dict, credentials: dict) -> dict:
        extra = {"spam": _bool(params.get("spam"))}
        return self._mod_post("/api/remove", params, credentials, extra)

    def _set_ignore_reports(self, params: dict, credentials: dict) -> dict:
        return self._toggle(
            params, credentials, "ignore", "ignore_reports", "unignore_reports"
        )

    def _set_locked(self, params: dict, credentials: dict) -> dict:
        return self._toggle(params, credentials, "locked", "lock", "unlock")

    def _distinguish(self, params: dict, credentials: dict) -> dict:
        how = params.get("how", "yes")
        _ensure_enum("how", how, ["yes", "no", "admin", "special"])
        extra: dict[str, Any] = {"how": how, "api_type": "json"}
        if params.get("sticky"):
            extra["sticky"] = "true"
        return self._mod_post("/api/distinguish", params, credentials, extra)

    def _set_contest_mode(self, params: dict, credentials: dict) -> dict:
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabled")
        extra = {"state": _bool(params["enabled"]), "api_type": "json"}
        return self._mod_post("/api/set_contest_mode", params, credentials, extra)

    def _set_sticky(self, params: dict, credentials: dict) -> dict:
        if params.get("sticky") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: sticky")
        extra: dict[str, Any] = {
            "state": _bool(params["sticky"]),
            "api_type": "json",
        }
        if params.get("slot") is not None:
            if int(params["slot"]) not in (1, 2):
                raise ExecutionError(BAD_REQUEST, "slot must be 1 or 2")
            extra["num"] = int(params["slot"])
        if params.get("to_profile"):
            extra["to_profile"] = "true"
        return self._mod_post("/api/set_subreddit_sticky", params, credentials, extra)

    def _set_suggested_sort(self, params: dict, credentials: dict) -> dict:
        sort = params.get("sort") or "blank"
        _ensure_enum("sort", sort, _SUGGESTED_SORTS)
        extra = {"sort": sort, "api_type": "json"}
        return self._mod_post("/api/set_suggested_sort", params, credentials, extra)

    def _show_comment(self, params: dict, credentials: dict) -> dict:
        return self._mod_post("/api/show_comment", params, credentials)

    def _set_crowd_control_level(self, params: dict, credentials: dict) -> dict:
        level = params.get("level")
        if level is None or int(level) not in (0, 1, 2, 3):
            raise ExecutionError(BAD_REQUEST, "level must be 0, 1, 2, or 3")
        extra = {"level": int(level)}
        return self._mod_post(
            "/api/update_crowd_control_level", params, credentials, extra
        )

    def _add_removal_reason(self, params: dict, credentials: dict) -> dict:
        ids = params.get("item_ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "add_removal_reason requires item_ids")
        payload: dict[str, Any] = {
            "item_ids": list(ids),
            "reason_id": params.get("reason_id"),
            "mod_note": params.get("mod_note"),
        }
        if not (payload["reason_id"] or payload["mod_note"]):
            raise ExecutionError(
                BAD_REQUEST, "add_removal_reason requires reason_id or mod_note"
            )
        http, headers = self._http(credentials)
        http.post(
            "/api/v1/modactions/removal_reasons",
            data={"json": json.dumps(payload)},
            headers=headers,
        )
        return {"ok": True}

    def _send_removal_message(self, params: dict, credentials: dict) -> dict:
        thing_id = _required(params, "thing_id")
        message = _required(params, "message")
        msg_type = params.get("type", "public")
        _ensure_enum(
            "type",
            msg_type,
            ["public", "private", "private_exposed", "public_as_subreddit"],
        )
        if thing_id.startswith("t1_"):
            path = "/api/v1/modactions/removal_comment_message"
        elif thing_id.startswith("t3_"):
            path = "/api/v1/modactions/removal_link_message"
        else:
            raise ExecutionError(BAD_REQUEST, "thing_id must be a t1_ or t3_ fullname")
        payload = {
            "item_id": [thing_id],
            "message": message,
            "title": params.get("title") or "ignored",
            "type": msg_type,
        }
        http, headers = self._http(credentials)
        http.post(path, data={"json": json.dumps(payload)}, headers=headers)
        return {"ok": True}

    def _mod_post(
        self,
        path: str,
        params: dict,
        credentials: dict,
        extra: Optional[dict] = None,
    ) -> dict:
        thing_id = _required(params, "thing_id")
        http, headers = self._http(credentials)
        resp = http.post_json(
            path, data={"id": thing_id, **(extra or {})}, headers=headers
        )
        _raise_json_errors(resp, path.rsplit("/", 1)[-1])
        return {"ok": True}

    # -- Moderation: queues and log -----------------------------------------

    def _list_mod_queue(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit", _MOD_SR_RE)
        where = params.get("where", "modqueue")
        _ensure_enum(
            "where", where, ["modqueue", "reports", "spam", "unmoderated", "edited"]
        )
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("only"):
            _ensure_enum("only", params["only"], ["links", "comments"])
            query["only"] = params["only"]
        http, headers = self._http(credentials)
        listing = http.get_json(
            f"/r/{subreddit}/about/{where}", params=query, headers=headers
        )
        data = (listing or {}).get("data") or {}
        return {
            "items": [_format_mod_item(c) for c in data.get("children") or []],
            "after": data.get("after"),
        }

    def _list_mod_log(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit", _MOD_SR_RE)
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 500)}
        for key in ("after", "type", "mod"):
            if params.get(key):
                query[key] = params[key]
        http, headers = self._http(credentials)
        listing = http.get_json(
            f"/r/{subreddit}/about/log", params=query, headers=headers
        )
        data = (listing or {}).get("data") or {}
        return {
            "actions": [
                _format_mod_action(c.get("data") or {})
                for c in data.get("children") or []
            ],
            "after": data.get("after"),
        }

    # -- Moderation: members ------------------------------------------------

    def _list_subreddit_members(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        where = params.get("where", "moderators")
        _ensure_enum(
            "where",
            where,
            [
                "moderators",
                "contributors",
                "banned",
                "muted",
                "wikibanned",
                "wikicontributors",
            ],
        )
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("username"):
            query["user"] = _segment(params, "username")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/r/{subreddit}/about/{where}", params=query, headers=headers
        )
        data = (payload or {}).get("data") if isinstance(payload, dict) else None
        return {
            "members": [_format_member(m) for m in _user_list_children(payload)],
            "after": (data or {}).get("after"),
        }

    def _ban_user(self, params: dict, credentials: dict) -> dict:
        extra: dict[str, Any] = {}
        if params.get("duration") is not None:
            extra["duration"] = _clamp(params["duration"], 1, 999)
        for key in ("ban_reason", "ban_message", "note", "ban_context"):
            if params.get(key):
                extra[key] = params[key]
        return self._relationship(params, credentials, "banned", True, extra)

    def _unban_user(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "banned", False)

    def _mute_user(self, params: dict, credentials: dict) -> dict:
        extra = {"note": params["note"]} if params.get("note") else None
        return self._relationship(params, credentials, "muted", True, extra)

    def _unmute_user(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "muted", False)

    def _add_contributor(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "contributor", True)

    def _remove_contributor(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "contributor", False)

    def _ban_wiki_user(self, params: dict, credentials: dict) -> dict:
        extra: dict[str, Any] = {}
        if params.get("duration") is not None:
            extra["duration"] = _clamp(params["duration"], 1, 999)
        if params.get("note"):
            extra["note"] = params["note"]
        return self._relationship(params, credentials, "wikibanned", True, extra)

    def _unban_wiki_user(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "wikibanned", False)

    def _add_wiki_contributor(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "wikicontributor", True)

    def _remove_wiki_contributor(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "wikicontributor", False)

    def _invite_moderator(self, params: dict, credentials: dict) -> dict:
        extra = {"permissions": _mod_permissions(params.get("permissions"))}
        return self._relationship(params, credentials, "moderator_invite", True, extra)

    def _revoke_moderator_invite(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "moderator_invite", False)

    def _remove_moderator(self, params: dict, credentials: dict) -> dict:
        return self._relationship(params, credentials, "moderator", False)

    def _set_moderator_permissions(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        username = _segment(params, "username")
        invite = bool(params.get("invite"))
        body = {
            "name": username,
            "permissions": _mod_permissions(params.get("permissions")),
            "type": "moderator_invite" if invite else "moderator",
            "api_type": "json",
        }
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/setpermissions", data=body, headers=headers
        )
        _raise_json_errors(resp, "setpermissions")
        return {"ok": True}

    def _list_moderator_invites(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        query: dict[str, Any] = {}
        if params.get("after"):
            query["after"] = params["after"]
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                f"/api/v1/{subreddit}/moderators_invited",
                params=query,
                headers=headers,
            )
            or {}
        )
        return {
            "invites": [
                {
                    "name": m.get("username"),
                    "id": m.get("id"),
                    "permissions": m.get("moderatorPermissions"),
                }
                for m in payload.get("moderators") or []
            ],
            "after": payload.get("after"),
        }

    def _accept_moderator_invite(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/accept_moderator_invite",
            data={"api_type": "json"},
            headers=headers,
        )
        _raise_json_errors(resp, "accept_moderator_invite")
        return {"ok": True}

    def _leave_moderator(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        fullname = self._subreddit_fullname(http, headers, subreddit)
        http.post("/api/leavemoderator", data={"id": fullname}, headers=headers)
        return {"ok": True}

    def _leave_contributor(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        fullname = self._subreddit_fullname(http, headers, subreddit)
        http.post("/api/leavecontributor", data={"id": fullname}, headers=headers)
        return {"ok": True}

    def _mute_message_author(self, params: dict, credentials: dict) -> dict:
        thing_id = _required(params, "id")
        path = (
            "/api/unmute_message_author"
            if params.get("unmute")
            else "/api/mute_message_author"
        )
        http, headers = self._http(credentials)
        http.post(path, data={"id": thing_id}, headers=headers)
        return {"ok": True}

    def _relationship(
        self,
        params: dict,
        credentials: dict,
        rel_type: str,
        add: bool,
        extra: Optional[dict] = None,
    ) -> dict:
        subreddit = _segment(params, "subreddit")
        username = _segment(params, "username")
        body = {"name": username, "type": rel_type, "api_type": "json", **(extra or {})}
        verb = "friend" if add else "unfriend"
        http, headers = self._http(credentials)
        resp = http.post_json(f"/r/{subreddit}/api/{verb}", data=body, headers=headers)
        _raise_json_errors(resp, f"{verb} {rel_type}")
        return {"ok": True}

    def _subreddit_fullname(
        self, http: HTTPClient, headers: dict, subreddit: str
    ) -> str:
        about = http.get_json(f"/r/{subreddit}/about", headers=headers) or {}
        fullname = (about.get("data") or {}).get("name")
        if not fullname:
            raise ExecutionError(NOT_FOUND, f"subreddit not found: {subreddit}")
        return fullname

    # -- Moderation: subreddit settings -------------------------------------

    def _get_subreddit_settings(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/r/{subreddit}/about/edit", headers=headers) or {}
        return {"settings": payload.get("data") or {}}

    def _update_subreddit_settings(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        changes = {
            _SETTINGS_PARAM_KEYS.get(k, k): params[k]
            for k in _SETTINGS_FIELDS
            if params.get(k) is not None
        }
        if not changes:
            raise ExecutionError(
                BAD_REQUEST, "update_subreddit_settings requires a field to change"
            )
        http, headers = self._http(credentials)
        current = (
            http.get_json(f"/r/{subreddit}/about/edit", headers=headers) or {}
        ).get("data") or {}
        merged = {**current, **changes}
        body: dict[str, Any] = {
            "sr": merged.pop("subreddit_id", None),
            "api_type": "json",
        }
        if not body["sr"]:
            raise ExecutionError(
                NOT_FOUND, f"subreddit settings not found: {subreddit}"
            )
        for key, value in merged.items():
            if value is None or isinstance(value, (dict, list)):
                continue
            key = _SETTINGS_RENAMES.get(key, key)
            body[key] = _bool(value) if isinstance(value, bool) else value
        resp = http.post_json("/api/site_admin", data=body, headers=headers)
        _raise_json_errors(resp, "site_admin")
        return {"ok": True}

    def _add_subreddit_rule(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        kind = params.get("kind", "all")
        _ensure_enum("kind", kind, ["link", "comment", "all"])
        body: dict[str, Any] = {
            "r": subreddit,
            "short_name": _required(params, "short_name"),
            "kind": kind,
            "api_type": "json",
        }
        for key in ("description", "violation_reason"):
            if params.get(key):
                body[key] = params[key]
        http, headers = self._http(credentials)
        resp = http.post_json("/api/add_subreddit_rule", data=body, headers=headers)
        _raise_json_errors(resp, "add_subreddit_rule")
        return {"ok": True}

    def _update_subreddit_rule(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        old = _required(params, "old_short_name")
        http, headers = self._http(credentials)
        rules = (
            http.get_json(f"/r/{subreddit}/about/rules", headers=headers) or {}
        ).get("rules") or []
        rule = next((r for r in rules if r.get("short_name") == old), None)
        if rule is None:
            raise ExecutionError(NOT_FOUND, f"rule not found: {old}")
        body: dict[str, Any] = {
            "r": subreddit,
            "old_short_name": old,
            "short_name": params.get("short_name") or old,
            "kind": params.get("kind") or rule.get("kind") or "all",
            "description": rule.get("description") or "",
            "violation_reason": rule.get("violation_reason") or "",
            "api_type": "json",
        }
        _ensure_enum("kind", body["kind"], ["link", "comment", "all"])
        for key in ("description", "violation_reason"):
            if params.get(key) is not None:
                body[key] = params[key]
        resp = http.post_json("/api/update_subreddit_rule", data=body, headers=headers)
        _raise_json_errors(resp, "update_subreddit_rule")
        return {"ok": True}

    def _remove_subreddit_rule(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        body = {
            "r": subreddit,
            "short_name": _required(params, "short_name"),
            "api_type": "json",
        }
        http, headers = self._http(credentials)
        resp = http.post_json("/api/remove_subreddit_rule", data=body, headers=headers)
        _raise_json_errors(resp, "remove_subreddit_rule")
        return {"ok": True}

    def _reorder_subreddit_rules(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        order = params.get("short_names") or []
        if not order:
            raise ExecutionError(BAD_REQUEST, "reorder requires short_names")
        body = {"r": subreddit, "new_rule_order": ",".join(order), "api_type": "json"}
        http, headers = self._http(credentials)
        resp = http.post_json(
            "/api/reorder_subreddit_rules", data=body, headers=headers
        )
        _raise_json_errors(resp, "reorder_subreddit_rules")
        return {"ok": True}

    def _list_removal_reasons(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = (
            http.get_json(f"/api/v1/{subreddit}/removal_reasons", headers=headers) or {}
        )
        data = payload.get("data") or {}
        order = payload.get("order") or list(data)
        return {
            "reasons": [_format_removal_reason(data[i]) for i in order if i in data]
        }

    def _create_removal_reason(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        body = {
            "title": _required(params, "title"),
            "message": _required(params, "message"),
        }
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/api/v1/{subreddit}/removal_reasons", data=body, headers=headers
        )
        return {"id": (payload or {}).get("id")}

    def _update_removal_reason(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        reason_id = _segment(params, "reason_id")
        body = {
            "title": _required(params, "title"),
            "message": _required(params, "message"),
        }
        http, headers = self._http(credentials)
        http.put(
            f"/api/v1/{subreddit}/removal_reasons/{reason_id}",
            data=body,
            headers=headers,
        )
        return {"ok": True}

    def _delete_removal_reason(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        reason_id = _segment(params, "reason_id")
        http, headers = self._http(credentials)
        http.delete(f"/api/v1/{subreddit}/removal_reasons/{reason_id}", headers=headers)
        return {"ok": True}

    def _get_traffic(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/r/{subreddit}/about/traffic", headers=headers) or {}
        return {key: payload.get(key) or [] for key in ("hour", "day", "month")}

    def _get_stylesheet(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = (
            http.get_json(f"/r/{subreddit}/about/stylesheet", headers=headers) or {}
        )
        data = payload.get("data") or {}
        return {
            "stylesheet": data.get("stylesheet", ""),
            "images": [
                {"name": i.get("name"), "url": i.get("url"), "link": i.get("link")}
                for i in data.get("images") or []
            ],
        }

    def _update_stylesheet(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        body: dict[str, Any] = {
            "op": "save",
            "stylesheet_contents": _required(params, "stylesheet"),
            "api_type": "json",
        }
        if params.get("reason"):
            body["reason"] = params["reason"]
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/subreddit_stylesheet", data=body, headers=headers
        )
        _raise_json_errors(resp, "stylesheet")
        return {"ok": True}

    # -- Moderation: flair --------------------------------------------------

    def _get_flair_choices(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        body: dict[str, Any] = {}
        if params.get("link"):
            body["link"] = params["link"]
        elif params.get("username"):
            body["name"] = _segment(params, "username")
        http, headers = self._http(credentials)
        payload = (
            http.post_json(
                f"/r/{subreddit}/api/flairselector", data=body, headers=headers
            )
            or {}
        )
        return {
            "current": payload.get("current") or {},
            "choices": payload.get("choices") or [],
        }

    def _list_flair_assignments(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 100), 1, 1000)}
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("username"):
            query["name"] = _segment(params, "username")
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                f"/r/{subreddit}/api/flairlist", params=query, headers=headers
            )
            or {}
        )
        return {
            "users": [
                {
                    "user": u.get("user"),
                    "flair_text": u.get("flair_text"),
                    "flair_css_class": u.get("flair_css_class"),
                }
                for u in payload.get("users") or []
            ],
            "after": payload.get("next"),
        }

    def _assign_flair(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        link = params.get("link")
        username = params.get("username")
        if bool(link) == bool(username):
            raise ExecutionError(
                BAD_REQUEST, "assign_flair requires exactly one of: link, username"
            )
        body: dict[str, Any] = {"api_type": "json"}
        if link:
            body["link"] = link
        else:
            body["name"] = _segment(params, "username")
        for key in ("text", "css_class"):
            if params.get(key) is not None:
                body[key] = params[key]
        http, headers = self._http(credentials)
        resp = http.post_json(f"/r/{subreddit}/api/flair", data=body, headers=headers)
        _raise_json_errors(resp, "flair")
        return {"ok": True}

    def _unassign_flair(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/deleteflair",
            data={"name": username, "api_type": "json"},
            headers=headers,
        )
        _raise_json_errors(resp, "deleteflair")
        return {"ok": True}

    def _bulk_assign_flair(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        rows = params.get("assignments") or []
        if not rows or len(rows) > 100:
            raise ExecutionError(BAD_REQUEST, "assignments must hold 1 to 100 rows")
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        for row in rows:
            name = _segment(row or {}, "username")
            writer.writerow([name, row.get("text") or "", row.get("css_class") or ""])
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/r/{subreddit}/api/flaircsv",
            data={"flair_csv": buf.getvalue()},
            headers=headers,
        )
        return {"results": payload if isinstance(payload, list) else []}

    def _create_flair_template(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        body = _flair_template_body(params, {})
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/r/{subreddit}/api/flairtemplate_v2", data=body, headers=headers
        )
        _raise_json_errors(payload, "flairtemplate")
        return {"template": _format_flair_template(payload or {})}

    def _update_flair_template(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        template_id = _segment(params, "flair_template_id", _UUID_RE)
        flair_type = params.get("flair_type", "LINK_FLAIR")
        _ensure_enum("flair_type", flair_type, ["LINK_FLAIR", "USER_FLAIR"])
        listing = "link_flair_v2" if flair_type == "LINK_FLAIR" else "user_flair_v2"
        http, headers = self._http(credentials)
        templates = http.get_json(f"/r/{subreddit}/api/{listing}", headers=headers)
        current = next((t for t in templates or [] if t.get("id") == template_id), None)
        if current is None:
            raise ExecutionError(NOT_FOUND, f"flair template not found: {template_id}")
        body = _flair_template_body(params, current)
        body["flair_template_id"] = template_id
        payload = http.post_json(
            f"/r/{subreddit}/api/flairtemplate_v2", data=body, headers=headers
        )
        _raise_json_errors(payload, "flairtemplate")
        return {"template": _format_flair_template(payload or {})}

    def _delete_flair_template(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        template_id = _segment(params, "flair_template_id", _UUID_RE)
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/deleteflairtemplate",
            data={"flair_template_id": template_id, "api_type": "json"},
            headers=headers,
        )
        _raise_json_errors(resp, "deleteflairtemplate")
        return {"ok": True}

    def _clear_flair_templates(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        flair_type = _required(params, "flair_type")
        _ensure_enum("flair_type", flair_type, ["LINK_FLAIR", "USER_FLAIR"])
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/clearflairtemplates",
            data={"flair_type": flair_type, "api_type": "json"},
            headers=headers,
        )
        _raise_json_errors(resp, "clearflairtemplates")
        return {"ok": True}

    def _reorder_flair_templates(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        flair_type = _required(params, "flair_type")
        _ensure_enum("flair_type", flair_type, ["LINK_FLAIR", "USER_FLAIR"])
        ids = params.get("template_ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "reorder requires template_ids")
        for value in ids:
            _segment({"template_ids": value}, "template_ids", _UUID_RE)
        http, headers = self._http(credentials)
        http.patch(
            f"/r/{subreddit}/api/flair_template_order",
            params={"flair_type": flair_type, "subreddit": subreddit},
            json=list(ids),
            headers=headers,
        )
        return {"ok": True}

    def _configure_flair(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        position = params.get("user_flair_position", "right")
        _ensure_enum("user_flair_position", position, ["left", "right"])
        link_position = params.get("link_flair_position", "left")
        _ensure_enum("link_flair_position", link_position, ["", "left", "right"])
        body = {
            "flair_enabled": _bool(params.get("user_flair_enabled", True)),
            "flair_position": position,
            "flair_self_assign_enabled": _bool(params.get("user_self_assign")),
            "link_flair_position": link_position,
            "link_flair_self_assign_enabled": _bool(params.get("link_self_assign")),
            "api_type": "json",
        }
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/flairconfig", data=body, headers=headers
        )
        _raise_json_errors(resp, "flairconfig")
        return {"ok": True}

    # -- Moderation: wiki ---------------------------------------------------

    def _list_wiki_discussions(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        page = _segment(params, "page", _WIKI_PAGE_RE)
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        http, headers = self._http(credentials)
        listing = http.get_json(
            f"/r/{subreddit}/wiki/discussions/{page}", params=query, headers=headers
        )
        return _format_listing(listing, key="posts")

    def _hide_wiki_revision(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        body = {
            "page": _segment(params, "page", _WIKI_PAGE_RE),
            "revision": _segment(params, "revision", _UUID_RE),
        }
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/r/{subreddit}/api/wiki/hide", data=body, headers=headers
        )
        return {"hidden": bool((payload or {}).get("status"))}

    def _revert_wiki_page(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        body = {
            "page": _segment(params, "page", _WIKI_PAGE_RE),
            "revision": _segment(params, "revision", _UUID_RE),
        }
        http, headers = self._http(credentials)
        http.post(f"/r/{subreddit}/api/wiki/revert", data=body, headers=headers)
        return {"ok": True}

    def _get_wiki_page_settings(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        page = _segment(params, "page", _WIKI_PAGE_RE)
        http, headers = self._http(credentials)
        payload = (
            http.get_json(f"/r/{subreddit}/wiki/settings/{page}", headers=headers) or {}
        )
        return _format_wiki_settings(page, payload.get("data") or {})

    def _update_wiki_page_settings(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        page = _segment(params, "page", _WIKI_PAGE_RE)
        if params.get("permlevel") is None and params.get("listed") is None:
            raise ExecutionError(
                BAD_REQUEST, "update_wiki_page_settings requires permlevel or listed"
            )
        path = f"/r/{subreddit}/wiki/settings/{page}"
        http, headers = self._http(credentials)
        current = (http.get_json(path, headers=headers) or {}).get("data") or {}
        permlevel = params.get("permlevel", current.get("permlevel", 0))
        if int(permlevel) not in (0, 1, 2):
            raise ExecutionError(BAD_REQUEST, "permlevel must be 0, 1, or 2")
        listed = params.get("listed", current.get("listed", True))
        payload = http.post_json(
            path,
            data={"permlevel": int(permlevel), "listed": _bool(listed)},
            headers=headers,
        )
        return _format_wiki_settings(page, (payload or {}).get("data") or {})

    def _add_wiki_editor(self, params: dict, credentials: dict) -> dict:
        return self._wiki_editor(params, credentials, "add")

    def _remove_wiki_editor(self, params: dict, credentials: dict) -> dict:
        return self._wiki_editor(params, credentials, "del")

    def _wiki_editor(self, params: dict, credentials: dict, act: str) -> dict:
        subreddit = _segment(params, "subreddit")
        body = {
            "page": _segment(params, "page", _WIKI_PAGE_RE),
            "username": _segment(params, "username"),
        }
        http, headers = self._http(credentials)
        http.post(
            f"/r/{subreddit}/api/wiki/alloweditor/{act}", data=body, headers=headers
        )
        return {"ok": True}

    # -- Modmail ------------------------------------------------------------

    def _list_modmail(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        sort = params.get("sort", "recent")
        _ensure_enum("sort", sort, ["recent", "mod", "user", "unread"])
        query["sort"] = sort
        state = params.get("state", "all")
        _ensure_enum("state", state, _MODMAIL_STATES)
        query["state"] = state
        if params.get("subreddits"):
            query["entity"] = ",".join(
                _segment({"subreddits": s}, "subreddits") for s in params["subreddits"]
            )
        if params.get("after"):
            query["after"] = _segment(params, "after", _BASE36_RE)
        http, headers = self._http(credentials)
        payload = (
            http.get_json("/api/mod/conversations", params=query, headers=headers) or {}
        )
        convs = payload.get("conversations") or {}
        ids = payload.get("conversationIds") or list(convs)
        items = [_format_modmail_conversation(convs[i]) for i in ids if i in convs]
        return {
            "conversations": items,
            "after": ids[-1] if ids and len(ids) >= query["limit"] else None,
        }

    def _get_modmail(self, params: dict, credentials: dict) -> dict:
        conv_id = _segment(params, "conversation_id", _BASE36_RE)
        query = {"markRead": _bool(params.get("mark_read"))}
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/api/mod/conversations/{conv_id}", params=query, headers=headers
        )
        return _format_modmail_thread(payload)

    def _create_modmail(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "srName": _segment(params, "subreddit"),
            "subject": _required(params, "subject"),
            "body": _required(params, "body"),
            "to": _segment(params, "to"),
            "isAuthorHidden": _bool(params.get("hide_author")),
        }
        http, headers = self._http(credentials)
        payload = http.post_json("/api/mod/conversations", data=body, headers=headers)
        return _format_modmail_thread(payload)

    def _reply_modmail(self, params: dict, credentials: dict) -> dict:
        conv_id = _segment(params, "conversation_id", _BASE36_RE)
        body = {
            "body": _required(params, "body"),
            "isAuthorHidden": _bool(params.get("hide_author")),
            "isInternal": _bool(params.get("internal")),
        }
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/api/mod/conversations/{conv_id}", data=body, headers=headers
        )
        return _format_modmail_thread(payload)

    def _archive_modmail(self, params: dict, credentials: dict) -> dict:
        action = "unarchive" if params.get("unarchive") else "archive"
        return self._modmail_action(params, credentials, "POST", action)

    def _highlight_modmail(self, params: dict, credentials: dict) -> dict:
        method = "DELETE" if params.get("remove") else "POST"
        return self._modmail_action(params, credentials, method, "highlight")

    def _mute_modmail_user(self, params: dict, credentials: dict) -> dict:
        days = int(params.get("days", 3))
        if days not in (3, 7, 28):
            raise ExecutionError(BAD_REQUEST, "days must be 3, 7, or 28")
        return self._modmail_action(
            params, credentials, "POST", "mute", query={"num_hours": days * 24}
        )

    def _unmute_modmail_user(self, params: dict, credentials: dict) -> dict:
        return self._modmail_action(params, credentials, "POST", "unmute")

    def _temp_ban_modmail_user(self, params: dict, credentials: dict) -> dict:
        duration = params.get("days")
        if duration is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: days")
        return self._modmail_action(
            params,
            credentials,
            "POST",
            "temp_ban",
            data={"duration": _clamp(duration, 1, 999)},
        )

    def _unban_modmail_user(self, params: dict, credentials: dict) -> dict:
        return self._modmail_action(params, credentials, "POST", "unban")

    def _approve_modmail_user(self, params: dict, credentials: dict) -> dict:
        action = "disapprove" if params.get("disapprove") else "approve"
        return self._modmail_action(params, credentials, "POST", action)

    def _modmail_action(
        self,
        params: dict,
        credentials: dict,
        method: str,
        action: str,
        query: Optional[dict] = None,
        data: Optional[dict] = None,
    ) -> dict:
        conv_id = _segment(params, "conversation_id", _BASE36_RE)
        http, headers = self._http(credentials)
        http.request(
            method,
            f"/api/mod/conversations/{conv_id}/{action}",
            params=query,
            data=data,
            headers=headers,
        )
        return {"ok": True}

    def _mark_modmail_read(self, params: dict, credentials: dict) -> dict:
        ids = params.get("conversation_ids") or []
        if not ids:
            raise ExecutionError(
                BAD_REQUEST, "mark_modmail_read requires conversation_ids"
            )
        for value in ids:
            _segment({"conversation_ids": value}, "conversation_ids", _BASE36_RE)
        path = (
            "/api/mod/conversations/unread"
            if params.get("unread")
            else "/api/mod/conversations/read"
        )
        http, headers = self._http(credentials)
        http.post(path, data={"conversationIds": ",".join(ids)}, headers=headers)
        return {"ok": True}

    def _bulk_read_modmail(self, params: dict, credentials: dict) -> dict:
        subs = params.get("subreddits") or []
        if not subs:
            raise ExecutionError(BAD_REQUEST, "bulk_read_modmail requires subreddits")
        state = params.get("state", "all")
        _ensure_enum("state", state, _MODMAIL_STATES)
        entity = ",".join(_segment({"subreddits": s}, "subreddits") for s in subs)
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/api/mod/conversations/bulk/read",
            data={"entity": entity, "state": state},
            headers=headers,
        )
        return {"conversation_ids": (payload or {}).get("conversation_ids") or []}

    def _get_modmail_unread_count(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/api/mod/conversations/unread/count", headers=headers)
        return {"counts": payload or {}}

    def _list_modmail_subreddits(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = (
            http.get_json("/api/mod/conversations/subreddits", headers=headers) or {}
        )
        subs = (payload.get("subreddits") or {}).values()
        return {
            "subs": [
                {
                    "name": s.get("display_name"),
                    "id": s.get("id"),
                    "subscribers": s.get("subscribers", 0),
                    "last_updated": s.get("lastUpdated"),
                }
                for s in subs
            ]
        }

    def _get_modmail_user(self, params: dict, credentials: dict) -> dict:
        conv_id = _segment(params, "conversation_id", _BASE36_RE)
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/api/mod/conversations/{conv_id}/user", headers=headers
        )
        return {"user": payload or {}}

    # -- Mod notes ----------------------------------------------------------

    def _list_mod_notes(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "subreddit": _segment(params, "subreddit"),
            "user": _segment(params, "username"),
            "limit": _clamp(params.get("limit", 25), 1, 100),
        }
        note_filter = params.get("filter")
        if note_filter:
            _ensure_enum("filter", note_filter, _MOD_NOTE_FILTERS)
            query["filter"] = note_filter
        if params.get("before"):
            query["before"] = params["before"]
        http, headers = self._http(credentials)
        payload = http.get_json("/api/mod/notes", params=query, headers=headers) or {}
        return {
            "notes": [_format_mod_note(n) for n in payload.get("mod_notes") or []],
            "before": payload.get("end_cursor")
            if payload.get("has_next_page")
            else None,
        }

    def _create_mod_note(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "subreddit": _segment(params, "subreddit"),
            "user": _segment(params, "username"),
            "note": _required(params, "note"),
        }
        if params.get("label"):
            _ensure_enum("label", params["label"], _MOD_NOTE_LABELS)
            body["label"] = params["label"]
        if params.get("reddit_id"):
            body["reddit_id"] = params["reddit_id"]
        http, headers = self._http(credentials)
        payload = http.post_json("/api/mod/notes", data=body, headers=headers) or {}
        return {"note": _format_mod_note(payload.get("created") or {})}

    def _delete_mod_note(self, params: dict, credentials: dict) -> dict:
        query = {
            "subreddit": _segment(params, "subreddit"),
            "user": _segment(params, "username"),
            "note_id": _required(params, "note_id"),
        }
        http, headers = self._http(credentials)
        http.delete("/api/mod/notes", params=query, headers=headers)
        return {"ok": True}

    def _list_recent_mod_notes(self, params: dict, credentials: dict) -> dict:
        pairs = params.get("pairs") or []
        if not pairs or len(pairs) > 500:
            raise ExecutionError(BAD_REQUEST, "pairs must hold 1 to 500 entries")
        subs = [_segment(p or {}, "subreddit") for p in pairs]
        users = [_segment(p or {}, "username") for p in pairs]
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/api/mod/notes/recent",
                params={"subreddits": ",".join(subs), "users": ",".join(users)},
                headers=headers,
            )
            or {}
        )
        return {
            "notes": [
                _format_mod_note(n) if n else None
                for n in payload.get("mod_notes") or []
            ]
        }

    # -- Reports, follows, and visits ---------------------------------------

    def _set_reports_snoozed(self, params: dict, credentials: dict) -> dict:
        thing_id = _required(params, "thing_id")
        reason = _required(params, "reason")
        if params.get("snoozed") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: snoozed")
        path = "/api/snooze_reports" if params["snoozed"] else "/api/unsnooze_reports"
        http, headers = self._http(credentials)
        http.post(path, data={"id": thing_id, "reason": reason}, headers=headers)
        return {"ok": True}

    def _report_user(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"user": _segment(params, "username")}
        if params.get("reason"):
            body["reason"] = params["reason"]
        http, headers = self._http(credentials)
        resp = http.post_json("/api/report_user", data=body, headers=headers)
        _raise_json_errors(resp, "report_user")
        return {"ok": True}

    def _follow_post(self, params: dict, credentials: dict) -> dict:
        fullname = _segment(params, "thing_id", _LINK_FULLNAME_RE)
        http, headers = self._http(credentials)
        http.post(
            "/api/follow_post",
            data={"fullname": fullname, "follow": _bool(params.get("follow", True))},
            headers=headers,
        )
        return {"ok": True}

    def _mark_visited(self, params: dict, credentials: dict) -> dict:
        links = _fullname_list(params, "post_ids", _LINK_FULLNAME_RE)
        http, headers = self._http(credentials)
        http.post("/api/store_visits", data={"links": ",".join(links)}, headers=headers)
        return {"ok": True}

    def _get_users_by_id(self, params: dict, credentials: dict) -> dict:
        ids = _fullname_list(params, "account_ids", _ACCOUNT_FULLNAME_RE)
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/api/user_data_by_account_ids",
                params={"ids": ",".join(ids)},
                headers=headers,
            )
            or {}
        )
        return {
            "users": [
                {
                    "id": fullname,
                    "name": data.get("name"),
                    "created_utc": data.get("created_utc"),
                    "link_karma": data.get("link_karma", 0),
                    "comment_karma": data.get("comment_karma", 0),
                    "profile_img": data.get("profile_img"),
                    "profile_over_18": bool(data.get("profile_over_18")),
                }
                for fullname, data in payload.items()
                if isinstance(data, dict)
            ]
        }

    def _get_submit_text(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = (
            http.get_json(f"/r/{subreddit}/api/submit_text", headers=headers) or {}
        )
        return {
            "submit_text": payload.get("submit_text") or "",
            "submit_text_html": payload.get("submit_text_html"),
        }

    def _autocomplete_subreddits(self, params: dict, credentials: dict) -> dict:
        query = _required(params, "query")
        if not isinstance(query, str) or len(query) > 25:
            raise ExecutionError(BAD_REQUEST, "query must be at most 25 characters")
        http, headers = self._http(credentials)
        listing = (
            http.get_json(
                "/api/subreddit_autocomplete_v2",
                params={
                    "query": query,
                    "limit": _clamp(params.get("limit", 5), 1, 10),
                    "include_over_18": _bool(params.get("include_over_18")),
                    "include_profiles": _bool(params.get("include_profiles")),
                },
                headers=headers,
            )
            or {}
        )
        subs, users = [], []
        for child in (listing.get("data") or {}).get("children") or []:
            data = child.get("data") or {}
            if child.get("kind") == "t5":
                subs.append(_format_sub(data))
            elif child.get("kind") == "t2":
                users.append(_format_account(data))
        return {"subs": subs, "users": users}

    def _delete_subreddit_image(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        image = _required(params, "image")
        _ensure_enum("image", image, list(_SR_IMAGE_PATHS))
        body: dict[str, Any] = {"api_type": "json"}
        if image == "stylesheet_image":
            body["img_name"] = _segment(params, "img_name")
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/{_SR_IMAGE_PATHS[image]}", data=body, headers=headers
        )
        _raise_json_errors(resp, _SR_IMAGE_PATHS[image])
        return {"ok": True}

    # -- Announcements --------------------------------------------------------

    def _list_announcements(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        for key in ("after", "before"):
            if params.get(key):
                query[key] = _segment(params, key, _ANNOUNCEMENT_RE)
        http, headers = self._http(credentials)
        payload = (
            http.get_json("/api/announcements/v1", params=query, headers=headers) or {}
        )
        return {
            "announcements": [
                {
                    "id": a.get("id"),
                    "subject": a.get("subject"),
                    "body": a.get("body", ""),
                    "permalink": a.get("permalink"),
                    "sent_at": a.get("sent_at"),
                    "read_at": a.get("read_at"),
                }
                for a in payload.get("data") or []
            ],
            "after": payload.get("after"),
            "before": payload.get("before"),
        }

    def _mark_announcements_read(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        if params.get("all"):
            http.post("/api/announcements/v1/read_all", headers=headers)
            return {"ok": True}
        ids = _fullname_list(params, "ids", _ANNOUNCEMENT_RE)
        http.post(
            "/api/announcements/v1/read", data={"ids": ",".join(ids)}, headers=headers
        )
        return {"ok": True}

    def _hide_announcements(self, params: dict, credentials: dict) -> dict:
        ids = _fullname_list(params, "ids", _ANNOUNCEMENT_RE)
        http, headers = self._http(credentials)
        http.post(
            "/api/announcements/v1/hide", data={"ids": ",".join(ids)}, headers=headers
        )
        return {"ok": True}

    # -- r/all and r/popular filters ------------------------------------------

    def _list_feed_filters(self, params: dict, credentials: dict) -> dict:
        feed = params.get("feed", "all")
        _ensure_enum("feed", feed, ["all", "popular"])
        http, headers = self._http(credentials)
        me = self._fetch_me(http, headers)
        payload = (
            http.get_json(
                f"/api/filter/user/{me.get('name')}/f/{feed}", headers=headers
            )
            or {}
        )
        data = payload.get("data") or {}
        return {"subreddits": [s.get("name") for s in data.get("subreddits") or []]}

    def _add_feed_filter(self, params: dict, credentials: dict) -> dict:
        return self._feed_filter(params, credentials, add=True)

    def _remove_feed_filter(self, params: dict, credentials: dict) -> dict:
        return self._feed_filter(params, credentials, add=False)

    def _feed_filter(self, params: dict, credentials: dict, add: bool) -> dict:
        feed = params.get("feed", "all")
        _ensure_enum("feed", feed, ["all", "popular"])
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        me = self._fetch_me(http, headers)
        path = f"/api/filter/user/{me.get('name')}/f/{feed}/r/{subreddit}"
        if add:
            http.put(
                path, data={"model": json.dumps({"name": subreddit})}, headers=headers
            )
        else:
            http.delete(path, headers=headers)
        return {"ok": True}

    # -- Emoji ----------------------------------------------------------------

    def _list_emojis(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = self._emoji_payload(http, headers, subreddit)
        emojis = []
        for group, entries in payload.items():
            source = "snoomoji" if group == "snoomojis" else "subreddit"
            for name, data in (entries or {}).items():
                emojis.append(_format_emoji(name, data or {}, source))
        return {"emojis": emojis}

    def _emoji_payload(self, http: HTTPClient, headers: dict, subreddit: str) -> dict:
        payload = http.get_json(f"/api/v1/{subreddit}/emojis/all", headers=headers)
        return payload if isinstance(payload, dict) else {}

    def _delete_emoji(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        name = _segment(params, "name", _EMOJI_RE)
        http, headers = self._http(credentials)
        http.delete(f"/api/v1/{subreddit}/emoji/{name}", headers=headers)
        return {"ok": True}

    def _update_emoji(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        name = _segment(params, "name", _EMOJI_RE)
        if all(params.get(k) is None for k in _EMOJI_FLAGS):
            raise ExecutionError(BAD_REQUEST, "update_emoji requires a flag to change")
        http, headers = self._http(credentials)
        current = None
        for group, entries in self._emoji_payload(http, headers, subreddit).items():
            if group != "snoomojis" and name in (entries or {}):
                current = entries[name] or {}
        if current is None:
            raise ExecutionError(NOT_FOUND, f"emoji not found: {name}")
        body: dict[str, Any] = {"name": name}
        for key in _EMOJI_FLAGS:
            value = params.get(key)
            body[key] = _bool(current.get(key) if value is None else value)
        http.post(f"/api/v1/{subreddit}/emoji_permissions", data=body, headers=headers)
        return {"ok": True}

    def _set_emoji_size(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        height, width = params.get("height"), params.get("width")
        if (height is None) != (width is None):
            raise ExecutionError(BAD_REQUEST, "give both height and width, or neither")
        body: dict[str, Any] = {}
        if height is not None:
            body = {"height": _clamp(height, 1, 40), "width": _clamp(width, 1, 40)}
        http, headers = self._http(credentials)
        http.post(f"/api/v1/{subreddit}/emoji_custom_size", data=body, headers=headers)
        return {"ok": True}

    # -- Widgets --------------------------------------------------------------

    def _list_widgets(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        payload = self._widgets_payload(http, headers, subreddit)
        layout = payload.get("layout") or {}
        return {
            "widgets": [
                _format_widget(w) for w in (payload.get("items") or {}).values()
            ],
            "layout": {
                "sidebar": (layout.get("sidebar") or {}).get("order") or [],
                "topbar": (layout.get("topbar") or {}).get("order") or [],
                "id_card": layout.get("idCardWidget"),
                "moderators": layout.get("moderatorWidget"),
            },
        }

    def _widgets_payload(self, http: HTTPClient, headers: dict, subreddit: str) -> dict:
        return (
            http.get_json(
                f"/r/{subreddit}/api/widgets",
                params={"progressive_images": "false"},
                headers=headers,
            )
            or {}
        )

    def _create_text_widget(self, params: dict, credentials: dict) -> dict:
        return self._create_widget(
            params,
            credentials,
            {"kind": "textarea", "text": _required(params, "text")},
        )

    def _create_community_list_widget(self, params: dict, credentials: dict) -> dict:
        subs = params.get("subreddits") or []
        if not subs:
            raise ExecutionError(BAD_REQUEST, "subreddits must not be empty")
        names = [_segment({"subreddits": s}, "subreddits") for s in subs]
        return self._create_widget(
            params, credentials, {"kind": "community-list", "data": names}
        )

    def _create_post_flair_widget(self, params: dict, credentials: dict) -> dict:
        ids = params.get("flair_template_ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "flair_template_ids must not be empty")
        for value in ids:
            _segment({"flair_template_ids": value}, "flair_template_ids", _UUID_RE)
        display = params.get("display", "list")
        _ensure_enum("display", display, ["list", "cloud"])
        return self._create_widget(
            params,
            credentials,
            {"kind": "post-flair", "order": list(ids), "display": display},
        )

    def _create_calendar_widget(self, params: dict, credentials: dict) -> dict:
        configuration: dict[str, Any] = {
            "numEvents": _clamp(params.get("num_events", 10), 1, 50)
        }
        for key, field in _CALENDAR_FLAGS.items():
            configuration[field] = bool(params.get(key, True))
        return self._create_widget(
            params,
            credentials,
            {
                "kind": "calendar",
                "googleCalendarId": _required(params, "google_calendar_id"),
                "requiresSync": bool(params.get("requires_sync", False)),
                "configuration": configuration,
            },
        )

    def _create_button_widget(self, params: dict, credentials: dict) -> dict:
        buttons = params.get("buttons") or []
        if not buttons:
            raise ExecutionError(BAD_REQUEST, "buttons must not be empty")
        payload: dict[str, Any] = {
            "kind": "button",
            "buttons": [_button(b or {}) for b in buttons],
            "description": params.get("description") or "",
        }
        return self._create_widget(params, credentials, payload)

    def _create_menu_widget(self, params: dict, credentials: dict) -> dict:
        links = params.get("links") or []
        if not links:
            raise ExecutionError(BAD_REQUEST, "links must not be empty")
        payload = {
            "kind": "menu",
            "data": [_menu_link(link or {}) for link in links],
            "showWiki": bool(params.get("show_wiki", False)),
        }
        return self._create_widget(params, credentials, payload, styled=False)

    def _create_widget(
        self, params: dict, credentials: dict, payload: dict, styled: bool = True
    ) -> dict:
        subreddit = _segment(params, "subreddit")
        if styled:
            payload["shortName"] = _required(params, "short_name")
            payload["styles"] = _widget_styles(params, {})
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/r/{subreddit}/api/widget",
            data={"json": json.dumps(payload)},
            headers=headers,
        )
        return {"widget": _format_widget(resp or {})}

    def _update_widget(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        widget_id = _segment(params, "widget_id", _WIDGET_ID_RE)
        http, headers = self._http(credentials)
        items = self._widgets_payload(http, headers, subreddit).get("items") or {}
        current = items.get(widget_id)
        if current is None:
            raise ExecutionError(NOT_FOUND, f"widget not found: {widget_id}")
        payload = {
            k: v
            for k, v in current.items()
            if k != "id" and not k.endswith("Html") and k != "subreddit"
        }
        if payload.get("kind") == "community-list":
            payload["data"] = [
                d.get("name") if isinstance(d, dict) else d
                for d in payload.get("data") or []
            ]
        if params.get("short_name") is not None:
            payload["shortName"] = params["short_name"]
        if params.get("text") is not None:
            payload["text"] = params["text"]
        if params.get("subreddits") is not None:
            payload["data"] = [
                _segment({"subreddits": s}, "subreddits") for s in params["subreddits"]
            ]
        if params.get("flair_template_ids") is not None:
            for value in params["flair_template_ids"]:
                _segment({"flair_template_ids": value}, "flair_template_ids", _UUID_RE)
            payload["order"] = list(params["flair_template_ids"])
        if params.get("display") is not None:
            _ensure_enum(
                "display", params["display"], ["list", "cloud", "full", "compact"]
            )
            payload["display"] = params["display"]
        if (
            "styles" in payload
            or params.get("background_color")
            or params.get("header_color")
        ):
            payload["styles"] = _widget_styles(params, payload.get("styles") or {})
        resp = http.put(
            f"/r/{subreddit}/api/widget/{widget_id}",
            data={"json": json.dumps(payload)},
            headers=headers,
        )
        body = resp.json() if resp.content else {}
        return {"widget": _format_widget(body or {})}

    def _delete_widget(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        widget_id = _segment(params, "widget_id", _WIDGET_ID_RE)
        http, headers = self._http(credentials)
        http.delete(f"/r/{subreddit}/api/widget/{widget_id}", headers=headers)
        return {"ok": True}

    def _reorder_widgets(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        ids = params.get("widget_ids") or []
        if not ids:
            raise ExecutionError(BAD_REQUEST, "reorder requires widget_ids")
        for value in ids:
            _segment({"widget_ids": value}, "widget_ids", _WIDGET_ID_RE)
        http, headers = self._http(credentials)
        http.patch(
            f"/r/{subreddit}/api/widget_order/sidebar",
            data={"json": json.dumps(list(ids)), "section": "sidebar"},
            headers=headers,
        )
        return {"ok": True}

    # -- Collections ----------------------------------------------------------

    def _list_collections(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        http, headers = self._http(credentials)
        fullname = self._subreddit_fullname(http, headers, subreddit)
        payload = http.get_json(
            "/api/v1/collections/subreddit_collections",
            params={"sr_fullname": fullname},
            headers=headers,
        )
        return {
            "collections": [
                _format_collection(c) for c in payload or [] if isinstance(c, dict)
            ]
        }

    def _get_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _segment(params, "collection_id", _UUID_RE)
        include_links = params.get("include_links", True)
        http, headers = self._http(credentials)
        payload = (
            http.get_json(
                "/api/v1/collections/collection",
                params={
                    "collection_id": collection_id,
                    "include_links": _bool(include_links),
                },
                headers=headers,
            )
            or {}
        )
        if not payload.get("collection_id"):
            raise ExecutionError(NOT_FOUND, f"collection not found: {collection_id}")
        result = {"collection": _format_collection(payload)}
        if include_links:
            result["posts"] = _format_listing(
                payload.get("sorted_links") or {}, key="posts"
            )["posts"]
        return result

    def _follow_collection(self, params: dict, credentials: dict) -> dict:
        return self._collection_post(
            "follow_collection",
            params,
            credentials,
            {"follow": _bool(params.get("follow", True))},
        )

    def _create_collection(self, params: dict, credentials: dict) -> dict:
        subreddit = _segment(params, "subreddit")
        body: dict[str, Any] = {
            "title": _required(params, "title"),
            "description": params.get("description") or "",
        }
        if params.get("display_layout"):
            _ensure_enum(
                "display_layout", params["display_layout"], ["TIMELINE", "GALLERY"]
            )
            body["display_layout"] = params["display_layout"]
        http, headers = self._http(credentials)
        body["sr_fullname"] = self._subreddit_fullname(http, headers, subreddit)
        payload = http.post_json(
            "/api/v1/collections/create_collection", data=body, headers=headers
        )
        return {"collection": _format_collection(payload or {})}

    def _delete_collection(self, params: dict, credentials: dict) -> dict:
        return self._collection_post("delete_collection", params, credentials)

    def _add_collection_post(self, params: dict, credentials: dict) -> dict:
        link = _segment(params, "post_id", _LINK_FULLNAME_RE)
        return self._collection_post(
            "add_post_to_collection", params, credentials, {"link_fullname": link}
        )

    def _remove_collection_post(self, params: dict, credentials: dict) -> dict:
        link = _segment(params, "post_id", _LINK_FULLNAME_RE)
        return self._collection_post(
            "remove_post_in_collection", params, credentials, {"link_fullname": link}
        )

    def _reorder_collection(self, params: dict, credentials: dict) -> dict:
        links = _fullname_list(params, "post_ids", _LINK_FULLNAME_RE)
        return self._collection_post(
            "reorder_collection", params, credentials, {"link_ids": ",".join(links)}
        )

    def _update_collection(self, params: dict, credentials: dict) -> dict:
        changes = [
            ("update_collection_title", "title", None),
            ("update_collection_description", "description", None),
            ("update_collection_display_layout", "display_layout", "TIMELINE"),
        ]
        if all(params.get(field) is None for _, field, _ in changes):
            raise ExecutionError(
                BAD_REQUEST, "update_collection requires title, description, or layout"
            )
        if params.get("display_layout") is not None:
            _ensure_enum(
                "display_layout", params["display_layout"], ["TIMELINE", "GALLERY"]
            )
        collection_id = _segment(params, "collection_id", _UUID_RE)
        http, headers = self._http(credentials)
        for action, field, _ in changes:
            if params.get(field) is None:
                continue
            http.post(
                f"/api/v1/collections/{action}",
                data={"collection_id": collection_id, field: params[field]},
                headers=headers,
            )
        return {"ok": True}

    def _collection_post(
        self,
        action: str,
        params: dict,
        credentials: dict,
        extra: Optional[dict] = None,
    ) -> dict:
        collection_id = _segment(params, "collection_id", _UUID_RE)
        http, headers = self._http(credentials)
        http.post(
            f"/api/v1/collections/{action}",
            data={"collection_id": collection_id, **(extra or {})},
            headers=headers,
        )
        return {"ok": True}

    # -- Reddit Live ----------------------------------------------------------

    def _get_live_now(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get("/api/live/happening_now", headers=headers)
        if resp.status_code == 204 or not resp.content:
            return {"thread": None}
        return {"thread": _format_live_thread((resp.json() or {}).get("data") or {})}

    def _get_live_threads(self, params: dict, credentials: dict) -> dict:
        ids = params.get("thread_ids") or []
        if not ids or len(ids) > 100:
            raise ExecutionError(BAD_REQUEST, "thread_ids must hold 1 to 100 entries")
        names = [_live_fullname({"thread_ids": i}, "thread_ids") for i in ids]
        http, headers = self._http(credentials)
        listing = (
            http.get_json(f"/api/live/by_id/{','.join(names)}", headers=headers) or {}
        )
        children = (listing.get("data") or {}).get("children") or []
        return {"threads": [_format_live_thread(c.get("data") or {}) for c in children]}

    def _get_live_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = _segment(params, "thread_id", _LIVE_ID_RE)
        http, headers = self._http(credentials)
        payload = http.get_json(f"/live/{thread_id}/about", headers=headers) or {}
        return {"thread": _format_live_thread(payload.get("data") or {})}

    def _list_live_updates(self, params: dict, credentials: dict) -> dict:
        thread_id = _segment(params, "thread_id", _LIVE_ID_RE)
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = _live_update_fullname(params, "after")
        http, headers = self._http(credentials)
        listing = http.get_json(f"/live/{thread_id}", params=query, headers=headers)
        data = (listing or {}).get("data") or {}
        return {
            "updates": [
                _format_live_update(c.get("data") or {})
                for c in data.get("children") or []
            ],
            "after": data.get("after"),
        }

    def _get_live_update(self, params: dict, credentials: dict) -> dict:
        thread_id = _segment(params, "thread_id", _LIVE_ID_RE)
        update_id = _live_update_id(params, "update_id")
        http, headers = self._http(credentials)
        listing = (
            http.get_json(f"/live/{thread_id}/updates/{update_id}", headers=headers)
            or {}
        )
        children = (listing.get("data") or {}).get("children") or []
        if not children:
            raise ExecutionError(NOT_FOUND, f"live update not found: {update_id}")
        return {"update": _format_live_update(children[0].get("data") or {})}

    def _list_live_contributors(self, params: dict, credentials: dict) -> dict:
        thread_id = _segment(params, "thread_id", _LIVE_ID_RE)
        http, headers = self._http(credentials)
        payload = http.get_json(f"/live/{thread_id}/contributors", headers=headers)
        lists = payload if isinstance(payload, list) else [payload or {}]
        users = [
            [_format_live_contributor(u) for u in _user_list_children([lst])]
            for lst in lists
        ]
        return {
            "contributors": users[0] if users else [],
            "invites": users[1] if len(users) > 1 else [],
        }

    def _list_live_discussions(self, params: dict, credentials: dict) -> dict:
        thread_id = _segment(params, "thread_id", _LIVE_ID_RE)
        query = self._listing_query(params)
        http, headers = self._http(credentials)
        listing = http.get_json(
            f"/live/{thread_id}/discussions", params=query, headers=headers
        )
        return _format_listing(listing or {}, key="posts")

    def _create_live_thread(self, params: dict, credentials: dict) -> dict:
        body = _live_settings(params, {})
        body["title"] = _required(params, "title")
        http, headers = self._http(credentials)
        resp = http.post_json("/api/live/create", data=body, headers=headers)
        json_body = _raise_json_errors(resp, "live create")
        return {"thread_id": (json_body.get("data") or {}).get("id")}

    def _update_live_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = _segment(params, "thread_id", _LIVE_ID_RE)
        if all(params.get(k) is None for k in _LIVE_SETTINGS):
            raise ExecutionError(
                BAD_REQUEST, "update_live_thread requires a field to change"
            )
        http, headers = self._http(credentials)
        about = http.get_json(f"/live/{thread_id}/about", headers=headers) or {}
        body = _live_settings(params, about.get("data") or {})
        resp = http.post_json(f"/api/live/{thread_id}/edit", data=body, headers=headers)
        _raise_json_errors(resp, "live edit")
        return {"ok": True}

    def _post_live_update(self, params: dict, credentials: dict) -> dict:
        return self._live_post(
            params, credentials, "update", {"body": _required(params, "body")}
        )

    def _close_live_thread(self, params: dict, credentials: dict) -> dict:
        return self._live_post(params, credentials, "close_thread")

    def _delete_live_update(self, params: dict, credentials: dict) -> dict:
        update = _live_update_fullname(params, "update_id")
        return self._live_post(params, credentials, "delete_update", {"id": update})

    def _strike_live_update(self, params: dict, credentials: dict) -> dict:
        update = _live_update_fullname(params, "update_id")
        return self._live_post(params, credentials, "strike_update", {"id": update})

    def _invite_live_contributor(self, params: dict, credentials: dict) -> dict:
        extra = {
            "name": _segment(params, "username"),
            "type": "liveupdate_contributor_invite",
            "permissions": _live_permissions(params.get("permissions")),
        }
        return self._live_post(params, credentials, "invite_contributor", extra)

    def _accept_live_invite(self, params: dict, credentials: dict) -> dict:
        return self._live_post(params, credentials, "accept_contributor_invite")

    def _leave_live_thread(self, params: dict, credentials: dict) -> dict:
        return self._live_post(params, credentials, "leave_contributor")

    def _remove_live_contributor(self, params: dict, credentials: dict) -> dict:
        action = "rm_contributor_invite" if params.get("invite") else "rm_contributor"
        thread_id = _segment(params, "thread_id", _LIVE_ID_RE)
        username = _segment(params, "username")
        http, headers = self._http(credentials)
        about = http.get_json(f"/user/{username}/about", headers=headers) or {}
        account_id = (about.get("data") or {}).get("id")
        if not account_id:
            raise ExecutionError(NOT_FOUND, f"user not found: {username}")
        resp = http.post_json(
            f"/api/live/{thread_id}/{action}",
            data={"id": f"t2_{account_id}", "api_type": "json"},
            headers=headers,
        )
        _raise_json_errors(resp, f"live {action}")
        return {"ok": True}

    def _set_live_contributor_permissions(
        self, params: dict, credentials: dict
    ) -> dict:
        kind = (
            "liveupdate_contributor_invite"
            if params.get("invite")
            else "liveupdate_contributor"
        )
        extra = {
            "name": _segment(params, "username"),
            "type": kind,
            "permissions": _live_permissions(params.get("permissions")),
        }
        return self._live_post(
            params, credentials, "set_contributor_permissions", extra
        )

    def _report_live_thread(self, params: dict, credentials: dict) -> dict:
        reason = _required(params, "reason")
        _ensure_enum("reason", reason, _LIVE_REPORT_REASONS)
        return self._live_post(params, credentials, "report", {"type": reason})

    def _set_live_discussion_hidden(self, params: dict, credentials: dict) -> dict:
        if params.get("hidden") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: hidden")
        link = _segment(params, "post_id", _BASE36_RE)
        action = "hide_discussion" if params["hidden"] else "unhide_discussion"
        return self._live_post(params, credentials, action, {"link": link})

    def _live_post(
        self,
        params: dict,
        credentials: dict,
        action: str,
        extra: Optional[dict] = None,
    ) -> dict:
        thread_id = _segment(params, "thread_id", _LIVE_ID_RE)
        http, headers = self._http(credentials)
        resp = http.post_json(
            f"/api/live/{thread_id}/{action}",
            data={"api_type": "json", **(extra or {})},
            headers=headers,
        )
        _raise_json_errors(resp, f"live {action}")
        return {"ok": True}

    # -- Shared helpers ------------------------------------------------------

    def _listing_query(self, params: dict) -> dict:
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 25), 1, 100)}
        if params.get("after"):
            query["after"] = params["after"]
        if params.get("time"):
            query["t"] = params["time"]
        return query


# -- Module helpers ----------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _ensure_enum(name: str, value: Any, allowed: list[str]) -> None:
    if value not in allowed:
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be one of {allowed}, got {value!r}"
        )


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _bool(value) -> str:
    """Reddit form endpoints expect "true"/"false" strings, not Python bools."""
    return "true" if bool(value) else "false"


def _format_sub(sub: dict) -> dict:
    return {
        "name": sub.get("display_name"),
        "display_name": sub.get("title") or sub.get("display_name"),
        "subscribers": sub.get("subscribers", 0),
        "over18": bool(sub.get("over18")),
        "url": sub.get("url"),
    }


def _format_post(post: dict) -> dict:
    return {
        "id": post.get("id"),
        "name": post.get("name"),
        "title": post.get("title"),
        "author": post.get("author"),
        "subreddit": post.get("subreddit"),
        "permalink": ("https://www.reddit.com" + post["permalink"])
        if post.get("permalink")
        else None,
        "url": post.get("url"),
        "score": post.get("score", 0),
        "num_comments": post.get("num_comments", 0),
        "created_utc": post.get("created_utc"),
        "selftext": post.get("selftext", ""),
        "over_18": bool(post.get("over_18")),
        "stickied": bool(post.get("stickied")),
        "is_self": bool(post.get("is_self")),
    }


def _format_comment(comment: dict) -> dict:
    return {
        "id": comment.get("id"),
        "name": comment.get("name"),
        "author": comment.get("author"),
        "body": comment.get("body", ""),
        "score": comment.get("score", 0),
        "created_utc": comment.get("created_utc"),
        "parent_id": comment.get("parent_id"),
        "permalink": ("https://www.reddit.com" + comment["permalink"])
        if comment.get("permalink")
        else None,
    }


def _format_comment_node(node: dict) -> dict:
    """Recursively flatten a Reddit comment tree node.

    Reddit returns ``{kind: "t1"|"more", data: {...}}``. ``more`` placeholders
    are surfaced as-is per the spec; callers can decide whether to expand.
    """
    kind = node.get("kind")
    data = node.get("data") or {}
    if kind == "more":
        return {
            "kind": "more",
            "id": data.get("id"),
            "count": data.get("count", 0),
            "children": data.get("children") or [],
        }
    out = _format_comment(data)
    out["kind"] = "comment"
    replies = []
    replies_payload = data.get("replies")
    if isinstance(replies_payload, dict):
        children = (replies_payload.get("data") or {}).get("children") or []
        replies = [_format_comment_node(c) for c in children]
    out["replies"] = replies
    return out


def _format_listing(listing: dict, *, key: str) -> dict:
    data = (listing or {}).get("data") or {}
    items = []
    for child in data.get("children") or []:
        kind = child.get("kind")
        payload = child.get("data") or {}
        if kind == "t3":
            items.append(_format_post(payload))
        elif kind == "t1":
            items.append(_format_comment(payload))
        else:
            # t4 (message), t5 (subreddit), etc — pass through a minimal shape.
            items.append(
                {
                    "kind": kind,
                    **{
                        k: payload.get(k)
                        for k in ("id", "name", "title", "subject", "body")
                    },
                }
            )
    return {key: items, "after": data.get("after")}


def _format_inbox_item(item: dict) -> dict:
    return {
        "id": item.get("id"),
        "name": item.get("name"),
        "kind": item.get("kind")
        or ("comment" if item.get("was_comment") else "message"),
        "author": item.get("author"),
        "subject": item.get("subject"),
        "body": item.get("body", ""),
        "created_utc": item.get("created_utc"),
        "new": bool(item.get("new")),
        "context": item.get("context"),
        "link_title": item.get("link_title"),
    }


_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_BASE36_RE = re.compile(r"^[a-z0-9]{1,16}$")
_MULTI_NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,50}$")
_MULTI_PATH_RE = re.compile(r"^/?user/([A-Za-z0-9_-]{1,64})/m/([A-Za-z0-9_]{1,50})/?$")
_WIKI_PAGE_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}(/[A-Za-z0-9_-]{1,128}){0,8}$")


def _segment(params: dict, name: str, pattern: re.Pattern = _NAME_RE) -> str:
    value = _required(params, name)
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {value!r}")
    return value


def _multipath(params: dict) -> str:
    value = _required(params, "multipath")
    match = _MULTI_PATH_RE.match(value) if isinstance(value, str) else None
    if not match:
        raise ExecutionError(
            BAD_REQUEST,
            f"multipath must look like user/<name>/m/<multi>, got {value!r}",
        )
    return f"user/{match.group(1)}/m/{match.group(2)}"


def _multi_model(params: dict) -> dict:
    model: dict[str, Any] = {}
    if params.get("display_name"):
        model["display_name"] = params["display_name"]
    if params.get("description_md") is not None:
        model["description_md"] = params["description_md"]
    if params.get("visibility"):
        _ensure_enum(
            "visibility", params["visibility"], ["private", "public", "hidden"]
        )
        model["visibility"] = params["visibility"]
    if params.get("subreddits") is not None:
        model["subreddits"] = [{"name": s} for s in params["subreddits"]]
    return model


def _raise_json_errors(resp: Any, action: str) -> dict:
    json_body = (resp or {}).get("json") or {} if isinstance(resp, dict) else {}
    errors = json_body.get("errors") or []
    if errors:
        raise ExecutionError(BAD_REQUEST, f"reddit rejected {action}: {errors}")
    return json_body


def _user_list_children(payload: Any) -> list:
    if isinstance(payload, list):
        payload = payload[0] if payload else {}
    payload = payload or {}
    data = payload.get("data")
    if isinstance(data, dict):
        return data.get("children") or []
    return payload.get("children") or []


def _format_relation(user: dict) -> dict:
    return {
        "name": user.get("name"),
        "id": user.get("id"),
        "date": user.get("date"),
        "note": user.get("note"),
    }


def _format_account(account: dict) -> dict:
    return {
        "name": account.get("name"),
        "id": account.get("id"),
        "link_karma": account.get("link_karma", 0),
        "comment_karma": account.get("comment_karma", 0),
        "total_karma": account.get("total_karma", 0),
        "created_utc": account.get("created_utc"),
        "is_employee": bool(account.get("is_employee")),
        "is_mod": bool(account.get("is_mod")),
        "verified": bool(account.get("verified")),
        "icon_img": account.get("icon_img"),
    }


def _format_account_listing(listing: Any) -> dict:
    data = (listing or {}).get("data") or {}
    return {
        "users": [
            _format_account(c.get("data") or {}) for c in data.get("children") or []
        ],
        "after": data.get("after"),
    }


def _format_flair_template(template: dict) -> dict:
    return {
        "id": template.get("id"),
        "text": template.get("text"),
        "text_editable": bool(template.get("text_editable")),
        "type": template.get("type"),
        "background_color": template.get("background_color"),
        "text_color": template.get("text_color"),
        "mod_only": bool(template.get("mod_only")),
    }


def _format_multi(data: dict) -> dict:
    return {
        "name": data.get("name"),
        "display_name": data.get("display_name"),
        "path": data.get("path"),
        "description_md": data.get("description_md"),
        "visibility": data.get("visibility"),
        "over_18": bool(data.get("over_18")),
        "created_utc": data.get("created_utc"),
        "subreddits": [s.get("name") for s in data.get("subreddits") or []],
    }


def _format_wiki_revision(revision: dict) -> dict:
    author = ((revision.get("author") or {}).get("data") or {}).get("name")
    return {
        "id": revision.get("id"),
        "page": revision.get("page"),
        "timestamp": revision.get("timestamp"),
        "reason": revision.get("reason"),
        "author": author,
        "hidden": bool(revision.get("revision_hidden")),
    }


_DOMAIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")
_MOD_SR_RE = re.compile(r"^(mod|[A-Za-z0-9_]{1,64}(\+[A-Za-z0-9_]{1,64}){0,49})$")
_UUID_RE = re.compile(r"^[A-Za-z0-9-]{1,64}$")
_COMMENTS_PATH_RE = re.compile(r"/comments/([a-z0-9]{1,16})(?:/|$)")

_SUGGESTED_SORTS = [
    "confidence",
    "top",
    "new",
    "controversial",
    "old",
    "random",
    "qa",
    "live",
    "blank",
]

_MOD_PERMISSIONS = [
    "all",
    "access",
    "chat_config",
    "chat_operator",
    "config",
    "flair",
    "mail",
    "posts",
    "wiki",
]

_MODMAIL_STATES = [
    "all",
    "new",
    "inprogress",
    "archived",
    "appeals",
    "join_requests",
    "highlighted",
    "mod",
    "notifications",
    "inbox",
    "filtered",
    "default",
    "admin",
]

_MOD_NOTE_FILTERS = [
    "NOTE",
    "APPROVAL",
    "REMOVAL",
    "BAN",
    "MUTE",
    "INVITE",
    "SPAM",
    "CONTENT_CHANGE",
    "MOD_ACTION",
    "ALL",
]

_MOD_NOTE_LABELS = [
    "BOT_BAN",
    "PERMA_BAN",
    "BAN",
    "ABUSE_WARNING",
    "SPAM_WARNING",
    "SPAM_WATCH",
    "SOLID_CONTRIBUTOR",
    "HELPFUL_USER",
    "USER_SUMMARY",
]

_PREF_FIELDS = (
    "lang",
    "over_18",
    "search_include_over_18",
    "label_nsfw",
    "show_link_flair",
    "show_flair",
    "threaded_messages",
    "collapse_read_messages",
    "mark_messages_read",
    "email_messages",
    "email_comment_reply",
    "email_post_reply",
    "email_username_mention",
    "email_digests",
    "enable_followers",
    "public_votes",
    "hide_from_robots",
    "show_presence",
    "accept_pms",
    "activity_relevant_ads",
    "third_party_data_personalized_ads",
    "media",
    "media_preview",
    "nightmode",
    "default_comment_sort",
    "min_comment_score",
    "min_link_score",
    "num_comments",
    "numsites",
    "ignore_suggested_sort",
    "video_autoplay",
    "show_trending",
    "feed_recommendations_enabled",
)

_SETTINGS_FIELDS = (
    "title",
    "public_description",
    "description",
    "submit_text",
    "subreddit_type",
    "content_options",
    "over_18",
    "spoilers_enabled",
    "allow_images",
    "allow_videos",
    "allow_polls",
    "show_media",
    "show_media_preview",
    "collapse_deleted_comments",
    "comment_score_hide_mins",
    "wiki_edit_mode",
    "wiki_edit_karma",
    "wiki_edit_age",
    "spam_links",
    "spam_selfposts",
    "spam_comments",
    "exclude_banned_modqueue",
    "submit_link_label",
    "submit_text_label",
    "suggested_comment_sort",
    "header_hover_text",
    "language",
    "allow_discovery",
    "welcome_message_enabled",
    "welcome_message_text",
)

_SETTINGS_PARAM_KEYS = {"wiki_edit_mode": "wikimode"}

_SETTINGS_RENAMES = {
    "content_options": "link_type",
    "default_set": "allow_top",
    "header_hover_text": "header-title",
    "language": "lang",
    "subreddit_type": "type",
}


def _mod_permissions(perms: Any) -> str:
    if perms is None:
        return "+all"
    for perm in perms:
        _ensure_enum("permissions", perm, _MOD_PERMISSIONS)
    if "all" in perms:
        return "+all"
    return ",".join(["-all"] + [f"+{p}" for p in perms])


def _flair_template_body(params: dict, current: dict) -> dict:
    flair_type = params.get("flair_type", "LINK_FLAIR")
    _ensure_enum("flair_type", flair_type, ["LINK_FLAIR", "USER_FLAIR"])
    merged = {**current}
    for key in (
        "text",
        "css_class",
        "background_color",
        "text_color",
        "text_editable",
        "mod_only",
        "allowable_content",
        "max_emojis",
    ):
        if params.get(key) is not None:
            merged[key] = params[key]
    if merged.get("text_color") not in (None, "light", "dark"):
        raise ExecutionError(BAD_REQUEST, "text_color must be light or dark")
    if merged.get("allowable_content") not in (None, "all", "emoji", "text"):
        raise ExecutionError(
            BAD_REQUEST, "allowable_content must be all, emoji, or text"
        )
    body: dict[str, Any] = {"flair_type": flair_type, "api_type": "json"}
    for key in ("text", "css_class", "background_color", "text_color"):
        if merged.get(key) is not None:
            body[key] = merged[key]
    for key in ("text_editable", "mod_only"):
        body[key] = _bool(merged.get(key))
    if merged.get("allowable_content"):
        body["allowable_content"] = merged["allowable_content"]
    if merged.get("max_emojis") is not None:
        body["max_emojis"] = _clamp(merged["max_emojis"], 1, 10)
    return body


def _format_mod_item(child: dict) -> dict:
    kind = child.get("kind")
    data = child.get("data") or {}
    base = _format_post(data) if kind == "t3" else _format_comment(data)
    return {
        **base,
        "kind": kind,
        "num_reports": data.get("num_reports") or 0,
        "user_reports": data.get("user_reports") or [],
        "mod_reports": data.get("mod_reports") or [],
        "approved_by": data.get("approved_by"),
        "banned_by": data.get("banned_by"),
        "removal_reason": data.get("removal_reason"),
    }


def _format_mod_action(action: dict) -> dict:
    return {
        "id": action.get("id"),
        "action": action.get("action"),
        "mod": action.get("mod"),
        "created_utc": action.get("created_utc"),
        "target_fullname": action.get("target_fullname"),
        "target_author": action.get("target_author"),
        "target_title": action.get("target_title"),
        "target_permalink": action.get("target_permalink"),
        "details": action.get("details"),
        "description": action.get("description"),
    }


def _format_member(member: dict) -> dict:
    return {
        "name": member.get("name"),
        "id": member.get("id"),
        "date": member.get("date"),
        "note": member.get("note"),
        "days_left": member.get("days_left"),
        "mod_permissions": member.get("mod_permissions"),
    }


def _format_removal_reason(reason: dict) -> dict:
    return {
        "id": reason.get("id"),
        "title": reason.get("title"),
        "message": reason.get("message"),
    }


def _format_wiki_settings(page: str, data: dict) -> dict:
    return {
        "page": page,
        "permlevel": data.get("permlevel"),
        "listed": bool(data.get("listed")),
        "editors": [
            ((e or {}).get("data") or {}).get("name") for e in data.get("editors") or []
        ],
    }


def _format_modmail_conversation(conv: dict) -> dict:
    return {
        "id": conv.get("id"),
        "subject": conv.get("subject"),
        "state": conv.get("state"),
        "subreddit": (conv.get("owner") or {}).get("displayName"),
        "participant": (conv.get("participant") or {}).get("name"),
        "authors": [a.get("name") for a in conv.get("authors") or []],
        "num_messages": conv.get("numMessages", 0),
        "is_internal": bool(conv.get("isInternal")),
        "is_highlighted": bool(conv.get("isHighlighted")),
        "is_auto": bool(conv.get("isAuto")),
        "last_updated": conv.get("lastUpdated"),
        "last_unread": conv.get("lastUnread"),
    }


def _format_modmail_message(message: dict) -> dict:
    author = message.get("author") or {}
    return {
        "id": message.get("id"),
        "body_md": message.get("bodyMarkdown"),
        "author": author.get("name"),
        "is_mod": bool(author.get("isMod")),
        "is_hidden": bool(author.get("isHidden")),
        "is_internal": bool(message.get("isInternal")),
        "date": message.get("date"),
    }


def _format_modmail_thread(payload: Any) -> dict:
    payload = payload if isinstance(payload, dict) else {}
    conv = payload.get("conversation") or {}
    messages = payload.get("messages") or {}
    order = [
        o.get("id") for o in conv.get("objIds") or [] if o.get("key") == "messages"
    ] or list(messages)
    return {
        "conversation": _format_modmail_conversation(conv),
        "messages": [
            _format_modmail_message(messages[i]) for i in order if i in messages
        ],
    }


def _format_mod_note(note: dict) -> dict:
    user_note = note.get("user_note_data") or {}
    action = note.get("mod_action_data") or {}
    return {
        "id": note.get("id"),
        "type": note.get("type"),
        "subreddit": note.get("subreddit"),
        "user": note.get("user"),
        "operator": note.get("operator"),
        "created_at": note.get("created_at"),
        "note": user_note.get("note"),
        "label": user_note.get("label"),
        "reddit_id": user_note.get("reddit_id") or action.get("reddit_id"),
        "action": action.get("action"),
        "details": action.get("details"),
    }


_LINK_FULLNAME_RE = re.compile(r"^t3_[a-z0-9]{1,16}$")
_ACCOUNT_FULLNAME_RE = re.compile(r"^t2_[a-z0-9]{1,16}$")
_ANNOUNCEMENT_RE = re.compile(r"^ann_[a-z0-9]{1,16}$")
_EMOJI_RE = re.compile(r"^[A-Za-z0-9_-]{1,24}$")
_WIDGET_ID_RE = re.compile(r"^widget_[A-Za-z0-9_-]{1,64}$")
_LIVE_ID_RE = re.compile(r"^[a-z0-9]{1,24}$")
_LIVE_UPDATE_RE = re.compile(
    r"^(?:LiveUpdate_)?([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$"
)
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

_SR_IMAGE_PATHS = {
    "banner": "delete_sr_banner",
    "header": "delete_sr_header",
    "icon": "delete_sr_icon",
    "stylesheet_image": "delete_sr_img",
}

_EMOJI_FLAGS = ("mod_flair_only", "post_flair_allowed", "user_flair_allowed")

_CALENDAR_FLAGS = {
    "show_date": "showDate",
    "show_description": "showDescription",
    "show_location": "showLocation",
    "show_time": "showTime",
    "show_title": "showTitle",
}

_LIVE_SETTINGS = ("title", "description", "resources", "nsfw")

_LIVE_PERMISSIONS = [
    "all",
    "close",
    "discussions",
    "edit",
    "manage",
    "settings",
    "update",
]

_LIVE_REPORT_REASONS = [
    "spam",
    "vote-manipulation",
    "personal-information",
    "sexualizing-minors",
    "site-breaking",
]


def _fullname_list(params: dict, name: str, pattern: re.Pattern) -> list[str]:
    values = params.get(name) or []
    if not values or len(values) > 100:
        raise ExecutionError(BAD_REQUEST, f"{name} must hold 1 to 100 entries")
    return [_segment({name: v}, name, pattern) for v in values]


def _hex_color(name: str, value: Any) -> str:
    if not isinstance(value, str) or not _HEX_COLOR_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a hex color like #AABBCC")
    return value


def _widget_styles(params: dict, current: dict) -> dict:
    styles = {
        "backgroundColor": current.get("backgroundColor") or "",
        "headerColor": current.get("headerColor") or "",
    }
    for key, field in (
        ("background_color", "backgroundColor"),
        ("header_color", "headerColor"),
    ):
        if params.get(key):
            styles[field] = _hex_color(key, params[key])
    return styles


def _button(button: dict) -> dict:
    text = _required(button, "text")
    if len(text) > 30:
        raise ExecutionError(BAD_REQUEST, "button text must be at most 30 characters")
    out: dict[str, Any] = {
        "kind": "text",
        "text": text,
        "url": _required(button, "url"),
    }
    for key, field in (
        ("color", "color"),
        ("text_color", "textColor"),
        ("fill_color", "fillColor"),
    ):
        if button.get(key):
            out[field] = _hex_color(key, button[key])
    return out


def _menu_link(link: dict) -> dict:
    text = _required(link, "text")
    if len(text) > 20:
        raise ExecutionError(BAD_REQUEST, "menu text must be at most 20 characters")
    children = link.get("children")
    if children:
        return {"text": text, "children": [_menu_link(c or {}) for c in children]}
    return {"text": text, "url": _required(link, "url")}


def _format_emoji(name: str, data: dict, source: str) -> dict:
    return {
        "name": name,
        "url": data.get("url"),
        "source": source,
        "created_by": data.get("created_by"),
        "mod_flair_only": bool(data.get("mod_flair_only")),
        "post_flair_allowed": bool(data.get("post_flair_allowed")),
        "user_flair_allowed": bool(data.get("user_flair_allowed")),
    }


_WIDGET_FIELDS = (
    ("text", "text"),
    ("description", "description"),
    ("data", "data"),
    ("buttons", "buttons"),
    ("order", "order"),
    ("display", "display"),
    ("google_calendar_id", "googleCalendarId"),
    ("configuration", "configuration"),
    ("show_wiki", "showWiki"),
)


def _format_widget(widget: dict) -> dict:
    out = {
        "id": widget.get("id"),
        "kind": widget.get("kind"),
        "short_name": widget.get("shortName"),
        "styles": widget.get("styles"),
    }
    for key, field in _WIDGET_FIELDS:
        if field in widget:
            out[key] = widget[field]
    if widget.get("kind") == "community-list":
        out["data"] = [
            d.get("name") if isinstance(d, dict) else d
            for d in widget.get("data") or []
        ]
    return out


def _format_collection(collection: dict) -> dict:
    return {
        "id": collection.get("collection_id"),
        "title": collection.get("title"),
        "description": collection.get("description", ""),
        "author": collection.get("author_name"),
        "subreddit_id": collection.get("subreddit_id"),
        "display_layout": collection.get("display_layout"),
        "post_ids": collection.get("link_ids") or [],
        "permalink": collection.get("permalink"),
        "created_utc": collection.get("created_at_utc"),
        "updated_utc": collection.get("last_update_utc"),
    }


def _live_fullname(params: dict, name: str) -> str:
    value = _required(params, name)
    if isinstance(value, str) and value.startswith("LiveUpdateEvent_"):
        value = value[len("LiveUpdateEvent_") :]
    _segment({name: value}, name, _LIVE_ID_RE)
    return f"LiveUpdateEvent_{value}"


def _live_update_id(params: dict, name: str) -> str:
    value = _required(params, name)
    match = _LIVE_UPDATE_RE.match(value) if isinstance(value, str) else None
    if not match:
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {value!r}")
    return match.group(1)


def _live_update_fullname(params: dict, name: str) -> str:
    return f"LiveUpdate_{_live_update_id(params, name)}"


def _live_permissions(perms: Any) -> str:
    if perms is None:
        return "+all"
    for perm in perms:
        _ensure_enum("permissions", perm, _LIVE_PERMISSIONS)
    if "all" in perms:
        return "+all"
    return ",".join(["-all"] + [f"+{p}" for p in perms])


def _live_settings(params: dict, current: dict) -> dict:
    body: dict[str, Any] = {"api_type": "json"}
    for key in _LIVE_SETTINGS:
        value = params.get(key)
        if value is None:
            value = current.get(key)
        if value is None:
            continue
        body[key] = _bool(value) if key == "nsfw" else value
    return body


def _format_live_thread(thread: dict) -> dict:
    # websocket_url is left out: it embeds a signed token for the update stream.
    return {
        "id": thread.get("id"),
        "name": thread.get("name"),
        "title": thread.get("title"),
        "description": thread.get("description", ""),
        "resources": thread.get("resources", ""),
        "state": thread.get("state"),
        "nsfw": bool(thread.get("nsfw")),
        "viewer_count": thread.get("viewer_count"),
        "created_utc": thread.get("created_utc"),
    }


def _format_live_update(update: dict) -> dict:
    return {
        "id": update.get("id"),
        "name": update.get("name"),
        "author": update.get("author"),
        "body": update.get("body", ""),
        "stricken": bool(update.get("stricken")),
        "created_utc": update.get("created_utc"),
    }


def _format_live_contributor(user: dict) -> dict:
    return {
        "name": user.get("name"),
        "id": user.get("id"),
        "permissions": user.get("permissions") or [],
    }
