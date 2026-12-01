"""Mastodon provider adapter — pure business logic, no gRPC/protobuf."""

import uuid
from typing import Optional
from urllib.parse import parse_qs, quote, urlparse

import requests

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)


class MastodonAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "mastodon.verify_credentials", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "mastodon.post_status": self._post_status,
            "mastodon.get_status": self._get_status,
            "mastodon.delete_status": self._delete_status,
            "mastodon.boost_status": self._boost_status,
            "mastodon.favourite_status": self._favourite_status,
            "mastodon.get_home_timeline": self._get_home_timeline,
            "mastodon.get_account": self._get_account,
            "mastodon.upload_media": self._upload_media,
            "mastodon.verify_credentials": self._verify_credentials,
            "mastodon.lookup_account": self._lookup_account,
            "mastodon.search_accounts": self._search_accounts,
            "mastodon.search": self._search,
            "mastodon.read_home_timeline": self._read_home_timeline,
            "mastodon.read_public_timeline": self._read_public_timeline,
            "mastodon.read_hashtag_timeline": self._read_hashtag_timeline,
            "mastodon.read_list_timeline": self._read_list_timeline,
            "mastodon.get_context": self._get_context,
            "mastodon.unreblog": self._unreblog,
            "mastodon.unfavourite": self._unfavourite,
            "mastodon.bookmark": self._bookmark,
            "mastodon.unbookmark": self._unbookmark,
            "mastodon.list_bookmarks": self._list_bookmarks,
            "mastodon.list_favourites": self._list_favourites,
            "mastodon.vote_poll": self._vote_poll,
            "mastodon.follow": self._follow,
            "mastodon.unfollow": self._unfollow,
            "mastodon.mute": self._mute,
            "mastodon.unmute": self._unmute,
            "mastodon.list_follow_requests": self._list_follow_requests,
            "mastodon.authorize_follow_request": self._authorize_follow_request,
            "mastodon.reject_follow_request": self._reject_follow_request,
            "mastodon.read_notifications": self._read_notifications,
            "mastodon.dismiss_notification": self._dismiss_notification,
            "mastodon.list_conversations": self._list_conversations,
            "mastodon.list_lists": self._list_lists,
            "mastodon.create_list": self._create_list,
            "mastodon.update_list": self._update_list,
            "mastodon.delete_list": self._delete_list,
            "mastodon.trending_tags": self._trending_tags,
            "mastodon.trending_statuses": self._trending_statuses,
            "mastodon.trending_links": self._trending_links,
            "mastodon.get_statuses": self._get_statuses,
            "mastodon.get_status_history": self._get_status_history,
            "mastodon.get_status_source": self._get_status_source,
            "mastodon.translate_status": self._translate_status,
            "mastodon.list_reblogged_by": self._list_reblogged_by,
            "mastodon.list_favourited_by": self._list_favourited_by,
            "mastodon.list_quotes": self._list_quotes,
            "mastodon.edit_status": self._edit_status,
            "mastodon.update_interaction_policy": self._update_interaction_policy,
            "mastodon.revoke_quote": self._revoke_quote,
            "mastodon.mute_conversation": self._mute_conversation,
            "mastodon.unmute_conversation": self._unmute_conversation,
            "mastodon.pin_status": self._pin_status,
            "mastodon.unpin_status": self._unpin_status,
            "mastodon.list_scheduled_statuses": self._list_scheduled_statuses,
            "mastodon.get_scheduled_status": self._get_scheduled_status,
            "mastodon.update_scheduled_status": self._update_scheduled_status,
            "mastodon.cancel_scheduled_status": self._cancel_scheduled_status,
            "mastodon.get_media": self._get_media,
            "mastodon.update_media": self._update_media,
            "mastodon.delete_media": self._delete_media,
            "mastodon.get_poll": self._get_poll,
            "mastodon.get_accounts": self._get_accounts,
            "mastodon.list_account_statuses": self._list_account_statuses,
            "mastodon.list_followers": self._list_followers,
            "mastodon.list_following": self._list_following,
            "mastodon.list_account_featured_tags": self._list_account_featured_tags,
            "mastodon.list_account_lists": self._list_account_lists,
            "mastodon.list_account_endorsements": self._list_account_endorsements,
            "mastodon.remove_from_followers": self._remove_from_followers,
            "mastodon.block": self._block,
            "mastodon.unblock": self._unblock,
            "mastodon.endorse": self._endorse,
            "mastodon.unendorse": self._unendorse,
            "mastodon.set_account_note": self._set_account_note,
            "mastodon.get_relationships": self._get_relationships,
            "mastodon.get_familiar_followers": self._get_familiar_followers,
            "mastodon.update_credentials": self._update_credentials,
            "mastodon.get_profile": self._get_profile,
            "mastodon.update_profile": self._update_profile,
            "mastodon.delete_avatar": self._delete_avatar,
            "mastodon.delete_header": self._delete_header,
            "mastodon.get_preferences": self._get_preferences,
            "mastodon.list_blocks": self._list_blocks,
            "mastodon.list_mutes": self._list_mutes,
            "mastodon.list_endorsements": self._list_endorsements,
            "mastodon.list_domain_blocks": self._list_domain_blocks,
            "mastodon.block_domain": self._block_domain,
            "mastodon.unblock_domain": self._unblock_domain,
            "mastodon.list_followed_tags": self._list_followed_tags,
            "mastodon.get_tag": self._get_tag,
            "mastodon.follow_tag": self._follow_tag,
            "mastodon.unfollow_tag": self._unfollow_tag,
            "mastodon.feature_tag": self._feature_tag,
            "mastodon.unfeature_tag": self._unfeature_tag,
            "mastodon.list_featured_tags": self._list_featured_tags,
            "mastodon.create_featured_tag": self._create_featured_tag,
            "mastodon.delete_featured_tag": self._delete_featured_tag,
            "mastodon.list_featured_tag_suggestions": self._list_featured_tag_suggestions,
            "mastodon.list_suggestions": self._list_suggestions,
            "mastodon.remove_suggestion": self._remove_suggestion,
            "mastodon.create_report": self._create_report,
            "mastodon.get_notification": self._get_notification,
            "mastodon.clear_notifications": self._clear_notifications,
            "mastodon.get_unread_notification_count": self._get_unread_notification_count,
            "mastodon.get_notification_policy": self._get_notification_policy,
            "mastodon.update_notification_policy": self._update_notification_policy,
            "mastodon.list_notification_requests": self._list_notification_requests,
            "mastodon.get_notification_request": self._get_notification_request,
            "mastodon.accept_notification_request": self._accept_notification_request,
            "mastodon.dismiss_notification_request": self._dismiss_notification_request,
            "mastodon.accept_notification_requests": self._accept_notification_requests,
            "mastodon.dismiss_notification_requests": self._dismiss_notification_requests,
            "mastodon.get_notification_requests_merged": self._get_notification_requests_merged,
            "mastodon.read_grouped_notifications": self._read_grouped_notifications,
            "mastodon.get_notification_group": self._get_notification_group,
            "mastodon.dismiss_notification_group": self._dismiss_notification_group,
            "mastodon.list_notification_group_accounts": self._list_notification_group_accounts,
            "mastodon.get_grouped_unread_count": self._get_grouped_unread_count,
            "mastodon.delete_conversation": self._delete_conversation,
            "mastodon.mark_conversation_read": self._mark_conversation_read,
            "mastodon.get_list": self._get_list,
            "mastodon.list_list_accounts": self._list_list_accounts,
            "mastodon.add_list_accounts": self._add_list_accounts,
            "mastodon.remove_list_accounts": self._remove_list_accounts,
            "mastodon.get_markers": self._get_markers,
            "mastodon.save_markers": self._save_markers,
            "mastodon.read_link_timeline": self._read_link_timeline,
            "mastodon.list_filters": self._list_filters,
            "mastodon.get_filter": self._get_filter,
            "mastodon.create_filter": self._create_filter,
            "mastodon.update_filter": self._update_filter,
            "mastodon.delete_filter": self._delete_filter,
            "mastodon.list_filter_keywords": self._list_filter_keywords,
            "mastodon.add_filter_keyword": self._add_filter_keyword,
            "mastodon.get_filter_keyword": self._get_filter_keyword,
            "mastodon.update_filter_keyword": self._update_filter_keyword,
            "mastodon.delete_filter_keyword": self._delete_filter_keyword,
            "mastodon.list_filter_statuses": self._list_filter_statuses,
            "mastodon.add_filter_status": self._add_filter_status,
            "mastodon.get_filter_status": self._get_filter_status,
            "mastodon.delete_filter_status": self._delete_filter_status,
            "mastodon.get_instance": self._get_instance,
            "mastodon.list_instance_peers": self._list_instance_peers,
            "mastodon.get_instance_activity": self._get_instance_activity,
            "mastodon.list_instance_rules": self._list_instance_rules,
            "mastodon.list_instance_domain_blocks": self._list_instance_domain_blocks,
            "mastodon.get_extended_description": self._get_extended_description,
            "mastodon.get_privacy_policy": self._get_privacy_policy,
            "mastodon.get_terms_of_service": self._get_terms_of_service,
            "mastodon.list_translation_languages": self._list_translation_languages,
            "mastodon.list_instance_languages": self._list_instance_languages,
            "mastodon.list_custom_emojis": self._list_custom_emojis,
            "mastodon.list_directory": self._list_directory,
            "mastodon.list_announcements": self._list_announcements,
            "mastodon.get_oembed": self._get_oembed,
            "mastodon.dismiss_announcement": self._dismiss_announcement,
            "mastodon.add_announcement_reaction": self._add_announcement_reaction,
            "mastodon.remove_announcement_reaction": self._remove_announcement_reaction,
            "mastodon.create_collection": self._create_collection,
            "mastodon.get_collection": self._get_collection,
            "mastodon.list_account_collections": self._list_account_collections,
            "mastodon.list_featured_in_collections": self._list_featured_in_collections,
            "mastodon.update_collection": self._update_collection,
            "mastodon.delete_collection": self._delete_collection,
            "mastodon.add_collection_account": self._add_collection_account,
            "mastodon.remove_collection_item": self._remove_collection_item,
            "mastodon.revoke_collection_inclusion": self._revoke_collection_inclusion,
            "mastodon.list_annual_reports": self._list_annual_reports,
            "mastodon.get_annual_report": self._get_annual_report,
            "mastodon.get_annual_report_state": self._get_annual_report_state,
            "mastodon.mark_annual_report_read": self._mark_annual_report_read,
            "mastodon.generate_annual_report": self._generate_annual_report,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        instance = (credentials.get("instance_url") or "").rstrip("/")
        if not instance:
            raise ExecutionError(BAD_REQUEST, "missing instance_url in credentials")
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return self._http_factory(f"{instance}/api"), {
            "Authorization": f"Bearer {token}"
        }

    # --- Capability implementations ---

    def _post_status(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        body: dict = {"status": params["status"]}

        if params.get("visibility"):
            body["visibility"] = params["visibility"]
        if params.get("spoiler_text"):
            body["spoiler_text"] = params["spoiler_text"]
        if params.get("in_reply_to_id"):
            body["in_reply_to_id"] = params["in_reply_to_id"]
        if params.get("media_ids"):
            body["media_ids[]"] = params["media_ids"]
        if params.get("sensitive") is not None:
            body["sensitive"] = params["sensitive"]
        for src in ("language", "scheduled_at", "quoted_status_id"):
            if params.get(src):
                body[src] = params[src]
        if params.get("quote_approval_policy"):
            body["quote_approval_policy"] = params["quote_approval_policy"]
        body.update(_poll_form(params.get("poll")))

        headers["Idempotency-Key"] = params.get("idempotency_key") or str(uuid.uuid4())
        status = http.post("/v1/statuses", data=body, headers=headers).json()
        if params.get("scheduled_at"):
            return status
        return _format_status(status)

    def _get_status(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        status = http.get_json(
            f"/v1/statuses/{_id(params, 'status_id')}", headers=headers
        )
        return _format_status(status)

    def _delete_status(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = {"delete_media": "true"} if params.get("delete_media") else None
        http.delete(
            f"/v1/statuses/{_id(params, 'status_id')}", params=query, headers=headers
        )
        return {"deleted": True, "status_id": params["status_id"]}

    def _boost_status(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        body = (
            {"visibility": params["visibility"]} if params.get("visibility") else None
        )
        status = http.post(
            f"/v1/statuses/{_id(params, 'status_id')}/reblog",
            data=body,
            headers=headers,
        ).json()
        return _format_status(status)

    def _favourite_status(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        status = http.post(
            f"/v1/statuses/{_id(params, 'status_id')}/favourite", headers=headers
        ).json()
        return _format_status(status)

    def _get_home_timeline(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict = {"limit": _clamp(params.get("limit", 20), 1, 40)}
        if params.get("max_id"):
            query["max_id"] = params["max_id"]
        if params.get("since_id"):
            query["since_id"] = params["since_id"]

        resp = http.get("/v1/timelines/home", params=query, headers=headers)
        statuses = resp.json()
        return {
            "items": [_format_status(s) for s in statuses],
            "next_max_id": _next_max_id(resp, statuses),
        }

    def _get_account(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        if params.get("account_id"):
            account = http.get_json(
                f"/v1/accounts/{_seg(params['account_id'])}", headers=headers
            )
        else:
            account = http.get_json("/v1/accounts/verify_credentials", headers=headers)
        return {
            "id": account["id"],
            "username": account["username"],
            "display_name": account.get("display_name", ""),
            "acct": account["acct"],
            "url": account.get("url", ""),
            "followers_count": account.get("followers_count", 0),
            "following_count": account.get("following_count", 0),
            "statuses_count": account.get("statuses_count", 0),
            "note": account.get("note", ""),
            "avatar": account.get("avatar", ""),
        }

    def _upload_media(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        body: dict = {}
        if params.get("description"):
            body["description"] = params["description"]

        files = None
        if params.get("file_url"):
            file_resp = requests.get(params["file_url"], timeout=30)
            file_resp.raise_for_status()
            files = {"file": ("upload", file_resp.content)}

        media = http.post("/v2/media", data=body, files=files, headers=headers).json()
        return {
            "id": media["id"],
            "type": media.get("type", ""),
            "url": media.get("url", ""),
            "preview_url": media.get("preview_url", ""),
            "description": media.get("description", ""),
        }

    # ---- Identity / lookup / search ----------------------------------------

    def _verify_credentials(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = None
        if params.get("allow_nonfunctional") is not None:
            query = {"allow_nonfunctional": _bool(params["allow_nonfunctional"])}
        return http.get_json(
            "/v1/accounts/verify_credentials", params=query, headers=headers
        )

    def _lookup_account(self, params: dict, credentials: dict) -> dict:
        acct = _required(params, "acct")
        http, headers = self._http(credentials)
        return http.get_json(
            "/v1/accounts/lookup", params={"acct": acct}, headers=headers
        )

    def _search_accounts(self, params: dict, credentials: dict) -> dict:
        q = _required(params, "q")
        http, headers = self._http(credentials)
        query: dict = {"q": q, "limit": _clamp(params.get("limit", 20), 1, 80)}
        for src in ("resolve", "following"):
            if params.get(src) is not None:
                query[src] = _bool(params[src])
        if params.get("offset") is not None:
            query["offset"] = max(0, int(params["offset"]))
        accounts = http.get_json("/v1/accounts/search", params=query, headers=headers)
        return {"accounts": accounts or []}

    def _search(self, params: dict, credentials: dict) -> dict:
        q = _required(params, "q")
        http, headers = self._http(credentials)
        query: dict = {"q": q, "limit": _clamp(params.get("limit", 20), 1, 40)}
        for src in ("type", "account_id", "max_id", "min_id"):
            if params.get(src):
                query[src] = params[src]
        for src in ("resolve", "following", "exclude_unreviewed"):
            if params.get(src) is not None:
                query[src] = _bool(params[src])
        if params.get("offset") is not None:
            query["offset"] = max(0, int(params["offset"]))
        return http.get_json("/v2/search", params=query, headers=headers)

    # ---- Timelines / context -----------------------------------------------

    def _timeline(
        self,
        path: str,
        params: dict,
        credentials: dict,
        fallback_cursor: bool = True,
    ) -> dict:
        http, headers = self._http(credentials)
        query: dict = {"limit": _clamp(params.get("limit", 20), 1, 40)}
        for src in ("max_id", "since_id", "min_id"):
            if params.get(src):
                query[src] = params[src]
        for src in _TIMELINE_FLAGS:
            if params.get(src) is not None:
                query[src] = _bool(params[src])
        for src in ("any", "all", "none"):
            if params.get(src):
                query[f"{src}[]"] = [str(v) for v in params[src]]
        resp = http.get(path, params=query, headers=headers)
        statuses = resp.json() or []
        cursor = _next_max_id(resp, statuses) if fallback_cursor else _link_max_id(resp)
        return {
            "items": [_format_status(s) for s in statuses],
            "next_max_id": cursor,
        }

    def _read_home_timeline(self, params: dict, credentials: dict) -> dict:
        return self._timeline("/v1/timelines/home", params, credentials)

    def _read_public_timeline(self, params: dict, credentials: dict) -> dict:
        return self._timeline("/v1/timelines/public", params, credentials)

    def _read_hashtag_timeline(self, params: dict, credentials: dict) -> dict:
        hashtag = _required(params, "hashtag")
        return self._timeline(f"/v1/timelines/tag/{_seg(hashtag)}", params, credentials)

    def _read_list_timeline(self, params: dict, credentials: dict) -> dict:
        list_id = _id(params, "list_id")
        return self._timeline(f"/v1/timelines/list/{list_id}", params, credentials)

    def _get_context(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/v1/statuses/{status_id}/context", headers=headers)

    # ---- Status writes (unreblog / unfavourite / bookmark / poll) ----------

    def _unreblog(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        http, headers = self._http(credentials)
        status = http.post(f"/v1/statuses/{status_id}/unreblog", headers=headers).json()
        return _format_status(status)

    def _unfavourite(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        http, headers = self._http(credentials)
        status = http.post(
            f"/v1/statuses/{status_id}/unfavourite", headers=headers
        ).json()
        return _format_status(status)

    def _bookmark(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        http, headers = self._http(credentials)
        status = http.post(f"/v1/statuses/{status_id}/bookmark", headers=headers).json()
        return _format_status(status)

    def _unbookmark(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        http, headers = self._http(credentials)
        status = http.post(
            f"/v1/statuses/{status_id}/unbookmark", headers=headers
        ).json()
        return _format_status(status)

    def _list_bookmarks(self, params: dict, credentials: dict) -> dict:
        return self._timeline(
            "/v1/bookmarks", params, credentials, fallback_cursor=False
        )

    def _list_favourites(self, params: dict, credentials: dict) -> dict:
        return self._timeline(
            "/v1/favourites", params, credentials, fallback_cursor=False
        )

    def _vote_poll(self, params: dict, credentials: dict) -> dict:
        poll_id = _id(params, "poll_id")
        choices = params.get("choices") or []
        if not choices:
            raise ExecutionError(BAD_REQUEST, "choices must not be empty")
        http, headers = self._http(credentials)
        body: dict = {"choices[]": [int(c) for c in choices]}
        return http.post(
            f"/v1/polls/{poll_id}/votes", data=body, headers=headers
        ).json()

    # ---- Follows / mutes ---------------------------------------------------

    def _follow(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        body: dict = {}
        if params.get("reblogs") is not None:
            body["reblogs"] = "true" if params["reblogs"] else "false"
        if params.get("notify") is not None:
            body["notify"] = "true" if params["notify"] else "false"
        if params.get("languages"):
            body["languages[]"] = list(params["languages"])
        http, headers = self._http(credentials)
        return http.post(
            f"/v1/accounts/{account_id}/follow", data=body, headers=headers
        ).json()

    def _unfollow(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        http, headers = self._http(credentials)
        return http.post(f"/v1/accounts/{account_id}/unfollow", headers=headers).json()

    def _mute(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        body: dict = {}
        if params.get("notifications") is not None:
            body["notifications"] = "true" if params["notifications"] else "false"
        if params.get("duration") is not None:
            body["duration"] = int(params["duration"])
        http, headers = self._http(credentials)
        return http.post(
            f"/v1/accounts/{account_id}/mute", data=body, headers=headers
        ).json()

    def _unmute(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        http, headers = self._http(credentials)
        return http.post(f"/v1/accounts/{account_id}/unmute", headers=headers).json()

    def _list_follow_requests(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/follow_requests",
            params,
            credentials,
            "accounts",
            fallback_cursor=False,
        )

    def _authorize_follow_request(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        http, headers = self._http(credentials)
        return http.post(
            f"/v1/follow_requests/{account_id}/authorize", headers=headers
        ).json()

    def _reject_follow_request(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        http, headers = self._http(credentials)
        return http.post(
            f"/v1/follow_requests/{account_id}/reject", headers=headers
        ).json()

    # ---- Notifications / conversations / lists -----------------------------

    def _read_notifications(self, params: dict, credentials: dict) -> dict:
        extra = _notification_filters(params, grouped=False)
        extra.update(_supported_types(params))
        if params.get("include_filtered") is not None:
            extra["include_filtered"] = _bool(params["include_filtered"])
        return self._paged(
            "/v1/notifications",
            params,
            credentials,
            "notifications",
            default=20,
            extra=extra,
        )

    def _dismiss_notification(self, params: dict, credentials: dict) -> dict:
        notification_id = _id(params, "notification_id")
        http, headers = self._http(credentials)
        http.post(f"/v1/notifications/{notification_id}/dismiss", headers=headers)
        return {"ok": True}

    def _list_conversations(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/conversations",
            params,
            credentials,
            "conversations",
            default=20,
            maximum=40,
            fallback_cursor=False,
        )

    def _list_lists(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        return {"lists": http.get_json("/v1/lists", headers=headers) or []}

    def _create_list(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        http, headers = self._http(credentials)
        body: dict = {"title": title}
        if params.get("replies_policy"):
            body["replies_policy"] = params["replies_policy"]
        if params.get("exclusive") is not None:
            body["exclusive"] = _bool(params["exclusive"])
        return http.post("/v1/lists", data=body, headers=headers).json()

    def _update_list(self, params: dict, credentials: dict) -> dict:
        list_id = _id(params, "list_id")
        http, headers = self._http(credentials)
        body: dict = {}
        if params.get("title"):
            body["title"] = params["title"]
        if params.get("replies_policy"):
            body["replies_policy"] = params["replies_policy"]
        if params.get("exclusive") is not None:
            body["exclusive"] = _bool(params["exclusive"])
        return http.put(f"/v1/lists/{list_id}", data=body, headers=headers).json()

    def _delete_list(self, params: dict, credentials: dict) -> dict:
        list_id = _id(params, "list_id")
        http, headers = self._http(credentials)
        http.delete(f"/v1/lists/{list_id}", headers=headers)
        return {"ok": True, "list_id": params["list_id"]}

    # ---- Trending ----------------------------------------------------------

    def _trending_tags(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _trend_query(params, 10, 20)
        tags = http.get_json("/v1/trends/tags", params=query, headers=headers)
        return {"tags": tags or []}

    def _trending_statuses(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _trend_query(params, 20, 40)
        statuses = http.get_json("/v1/trends/statuses", params=query, headers=headers)
        return {"statuses": [_format_status(s) for s in statuses or []]}

    def _trending_links(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _trend_query(params, 10, 20)
        links = http.get_json("/v1/trends/links", params=query, headers=headers)
        return {"links": links or []}

    # ---- Shared request helpers --------------------------------------------

    def _paged(
        self,
        path: str,
        params: dict,
        credentials: dict,
        key: str,
        default: int = 40,
        maximum: int = 80,
        extra: Optional[dict] = None,
        fallback_cursor: bool = True,
    ) -> dict:
        http, headers = self._http(credentials)
        query: dict = {"limit": _clamp(params.get("limit", default), 1, maximum)}
        for src in ("max_id", "since_id", "min_id"):
            if params.get(src):
                query[src] = params[src]
        query.update(extra or {})
        resp = http.get(path, params=query, headers=headers)
        items = resp.json() or []
        cursor = _next_max_id(resp, items) if fallback_cursor else _link_max_id(resp)
        return {key: items, "next_max_id": cursor}

    def _get(self, path: str, credentials: dict, query: Optional[dict] = None):
        http, headers = self._http(credentials)
        return http.get_json(path, params=query, headers=headers)

    def _send(
        self,
        method: str,
        path: str,
        credentials: dict,
        body: Optional[dict] = None,
    ):
        http, headers = self._http(credentials)
        resp = http.request(method, path, data=body or None, headers=headers)
        if not resp.content:
            return {}
        return resp.json()

    # ---- Statuses: reads ---------------------------------------------------

    def _get_statuses(self, params: dict, credentials: dict) -> dict:
        ids = _required_list(params, "status_ids")
        statuses = self._get("/v1/statuses", credentials, {"id[]": ids})
        return {"statuses": [_format_status(s) for s in statuses or []]}

    def _get_status_history(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        edits = self._get(f"/v1/statuses/{status_id}/history", credentials)
        return {"edits": edits or []}

    def _get_status_source(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        return self._get(f"/v1/statuses/{status_id}/source", credentials)

    def _translate_status(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        body = {"lang": params["lang"]} if params.get("lang") else None
        return self._send(
            "POST", f"/v1/statuses/{status_id}/translate", credentials, body
        )

    def _list_reblogged_by(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        return self._paged(
            f"/v1/statuses/{status_id}/reblogged_by",
            params,
            credentials,
            "accounts",
            fallback_cursor=False,
        )

    def _list_favourited_by(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        return self._paged(
            f"/v1/statuses/{status_id}/favourited_by",
            params,
            credentials,
            "accounts",
            fallback_cursor=False,
        )

    def _list_quotes(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        page = self._paged(
            f"/v1/statuses/{status_id}/quotes",
            params,
            credentials,
            "statuses",
            default=20,
            maximum=40,
            fallback_cursor=False,
        )
        page["statuses"] = [_format_status(s) for s in page["statuses"]]
        return page

    # ---- Statuses: writes --------------------------------------------------

    def _edit_status(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        body: dict = {"status": _required(params, "status")}
        for src in ("spoiler_text", "language", "quote_approval_policy"):
            if params.get(src) is not None:
                body[src] = params[src]
        if params.get("sensitive") is not None:
            body["sensitive"] = _bool(params["sensitive"])
        if params.get("media_ids"):
            body["media_ids[]"] = list(params["media_ids"])
        for i, attr in enumerate(params.get("media_attributes") or []):
            body[f"media_attributes[{i}][id]"] = attr["id"]
            if attr.get("description") is not None:
                body[f"media_attributes[{i}][description]"] = attr["description"]
            if attr.get("focus"):
                body[f"media_attributes[{i}][focus]"] = attr["focus"]
        body.update(_poll_form(params.get("poll")))
        status = self._send("PUT", f"/v1/statuses/{status_id}", credentials, body)
        return _format_status(status)

    def _update_interaction_policy(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        body = {"quote_approval_policy": _required(params, "quote_approval_policy")}
        status = self._send(
            "PUT", f"/v1/statuses/{status_id}/interaction_policy", credentials, body
        )
        return _format_status(status)

    def _revoke_quote(self, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        quoting_id = _id(params, "quoting_status_id")
        status = self._send(
            "POST",
            f"/v1/statuses/{status_id}/quotes/{quoting_id}/revoke",
            credentials,
        )
        return _format_status(status)

    def _status_action(self, action: str, params: dict, credentials: dict) -> dict:
        status_id = _id(params, "status_id")
        status = self._send("POST", f"/v1/statuses/{status_id}/{action}", credentials)
        return _format_status(status)

    def _mute_conversation(self, params: dict, credentials: dict) -> dict:
        return self._status_action("mute", params, credentials)

    def _unmute_conversation(self, params: dict, credentials: dict) -> dict:
        return self._status_action("unmute", params, credentials)

    def _pin_status(self, params: dict, credentials: dict) -> dict:
        return self._status_action("pin", params, credentials)

    def _unpin_status(self, params: dict, credentials: dict) -> dict:
        return self._status_action("unpin", params, credentials)

    # ---- Scheduled statuses ------------------------------------------------

    def _list_scheduled_statuses(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/scheduled_statuses",
            params,
            credentials,
            "scheduled_statuses",
            default=20,
            maximum=40,
        )

    def _get_scheduled_status(self, params: dict, credentials: dict) -> dict:
        scheduled_id = _id(params, "scheduled_status_id")
        return self._get(f"/v1/scheduled_statuses/{scheduled_id}", credentials)

    def _update_scheduled_status(self, params: dict, credentials: dict) -> dict:
        scheduled_id = _id(params, "scheduled_status_id")
        body = {"scheduled_at": _required(params, "scheduled_at")}
        return self._send(
            "PUT", f"/v1/scheduled_statuses/{scheduled_id}", credentials, body
        )

    def _cancel_scheduled_status(self, params: dict, credentials: dict) -> dict:
        scheduled_id = _id(params, "scheduled_status_id")
        self._send("DELETE", f"/v1/scheduled_statuses/{scheduled_id}", credentials)
        return {"ok": True, "scheduled_status_id": params["scheduled_status_id"]}

    # ---- Media / polls -----------------------------------------------------

    def _get_media(self, params: dict, credentials: dict) -> dict:
        media_id = _id(params, "media_id")
        return self._get(f"/v1/media/{media_id}", credentials)

    def _update_media(self, params: dict, credentials: dict) -> dict:
        media_id = _id(params, "media_id")
        body: dict = {}
        for src in ("description", "focus"):
            if params.get(src) is not None:
                body[src] = params[src]
        return self._send("PUT", f"/v1/media/{media_id}", credentials, body)

    def _delete_media(self, params: dict, credentials: dict) -> dict:
        media_id = _id(params, "media_id")
        self._send("DELETE", f"/v1/media/{media_id}", credentials)
        return {"ok": True, "media_id": params["media_id"]}

    def _get_poll(self, params: dict, credentials: dict) -> dict:
        poll_id = _id(params, "poll_id")
        return self._get(f"/v1/polls/{poll_id}", credentials)

    # ---- Accounts ----------------------------------------------------------

    def _get_accounts(self, params: dict, credentials: dict) -> dict:
        ids = _required_list(params, "account_ids")
        return {"accounts": self._get("/v1/accounts", credentials, {"id[]": ids}) or []}

    def _list_account_statuses(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        extra: dict = {}
        for src in ("only_media", "exclude_replies", "exclude_reblogs", "pinned"):
            if params.get(src) is not None:
                extra[src] = _bool(params[src])
        if params.get("tagged"):
            extra["tagged"] = params["tagged"]
        page = self._paged(
            f"/v1/accounts/{account_id}/statuses",
            params,
            credentials,
            "items",
            default=20,
            maximum=40,
            extra=extra,
        )
        page["items"] = [_format_status(s) for s in page["items"]]
        return page

    def _list_followers(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        return self._paged(
            f"/v1/accounts/{account_id}/followers",
            params,
            credentials,
            "accounts",
            fallback_cursor=False,
        )

    def _list_following(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        return self._paged(
            f"/v1/accounts/{account_id}/following",
            params,
            credentials,
            "accounts",
            fallback_cursor=False,
        )

    def _list_account_featured_tags(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        tags = self._get(f"/v1/accounts/{account_id}/featured_tags", credentials)
        return {"featured_tags": tags or []}

    def _list_account_lists(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        return {
            "lists": self._get(f"/v1/accounts/{account_id}/lists", credentials) or []
        }

    def _list_account_endorsements(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        return self._paged(
            f"/v1/accounts/{account_id}/endorsements",
            params,
            credentials,
            "accounts",
            fallback_cursor=False,
        )

    def _account_action(
        self, action: str, params: dict, credentials: dict, body: Optional[dict] = None
    ) -> dict:
        account_id = _id(params, "account_id")
        return self._send(
            "POST", f"/v1/accounts/{account_id}/{action}", credentials, body
        )

    def _remove_from_followers(self, params: dict, credentials: dict) -> dict:
        return self._account_action("remove_from_followers", params, credentials)

    def _block(self, params: dict, credentials: dict) -> dict:
        return self._account_action("block", params, credentials)

    def _unblock(self, params: dict, credentials: dict) -> dict:
        return self._account_action("unblock", params, credentials)

    def _endorse(self, params: dict, credentials: dict) -> dict:
        return self._account_action("endorse", params, credentials)

    def _unendorse(self, params: dict, credentials: dict) -> dict:
        return self._account_action("unendorse", params, credentials)

    def _set_account_note(self, params: dict, credentials: dict) -> dict:
        if params.get("comment") is None:
            raise ExecutionError(BAD_REQUEST, "comment is required")
        body = {"comment": params["comment"]}
        return self._account_action("note", params, credentials, body)

    def _get_relationships(self, params: dict, credentials: dict) -> dict:
        query: dict = {"id[]": _required_list(params, "account_ids")}
        if params.get("with_suspended") is not None:
            query["with_suspended"] = _bool(params["with_suspended"])
        rels = self._get("/v1/accounts/relationships", credentials, query)
        return {"relationships": rels or []}

    def _get_familiar_followers(self, params: dict, credentials: dict) -> dict:
        query = {"id[]": _required_list(params, "account_ids")}
        result = self._get("/v1/accounts/familiar_followers", credentials, query)
        return {"familiar_followers": result or []}

    def _update_credentials(self, params: dict, credentials: dict) -> dict:
        body = _profile_form(params, _PROFILE_FLAGS)
        source = params.get("source") or {}
        for src in ("privacy", "language", "quote_policy"):
            if source.get(src):
                body[f"source[{src}]"] = source[src]
        for src in ("sensitive", "spoiler_field"):
            if source.get(src) is not None:
                body[f"source[{src}]"] = _bool(source[src])
        if not body:
            raise ExecutionError(BAD_REQUEST, "no profile fields to update")
        return self._send("PATCH", "/v1/accounts/update_credentials", credentials, body)

    def _update_profile(self, params: dict, credentials: dict) -> dict:
        body = _profile_form(params, _PROFILE_FLAGS + _PROFILE_TAB_FLAGS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no profile fields to update")
        return self._send("PATCH", "/v1/profile", credentials, body)

    def _get_profile(self, params: dict, credentials: dict) -> dict:
        return self._get("/v1/profile", credentials)

    def _delete_avatar(self, params: dict, credentials: dict) -> dict:
        return self._send("DELETE", "/v1/profile/avatar", credentials)

    def _delete_header(self, params: dict, credentials: dict) -> dict:
        return self._send("DELETE", "/v1/profile/header", credentials)

    def _get_preferences(self, params: dict, credentials: dict) -> dict:
        return self._get("/v1/preferences", credentials)

    # ---- Blocks / mutes / domain blocks / endorsements ---------------------

    def _list_blocks(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/blocks", params, credentials, "accounts", fallback_cursor=False
        )

    def _list_mutes(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/mutes", params, credentials, "accounts", fallback_cursor=False
        )

    def _list_endorsements(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/endorsements", params, credentials, "accounts", fallback_cursor=False
        )

    def _list_domain_blocks(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/domain_blocks",
            params,
            credentials,
            "domains",
            default=100,
            maximum=200,
            fallback_cursor=False,
        )

    def _block_domain(self, params: dict, credentials: dict) -> dict:
        domain = _required(params, "domain")
        self._send("POST", "/v1/domain_blocks", credentials, {"domain": domain})
        return {"ok": True, "domain": domain}

    def _unblock_domain(self, params: dict, credentials: dict) -> dict:
        domain = _required(params, "domain")
        self._send("DELETE", "/v1/domain_blocks", credentials, {"domain": domain})
        return {"ok": True, "domain": domain}

    # ---- Tags / featured tags / suggestions --------------------------------

    def _list_followed_tags(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/followed_tags",
            params,
            credentials,
            "tags",
            default=100,
            maximum=200,
            fallback_cursor=False,
        )

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        name = _id(params, "tag")
        return self._get(f"/v1/tags/{name}", credentials)

    def _tag_action(self, action: str, params: dict, credentials: dict) -> dict:
        name = _id(params, "tag")
        return self._send("POST", f"/v1/tags/{name}/{action}", credentials)

    def _follow_tag(self, params: dict, credentials: dict) -> dict:
        return self._tag_action("follow", params, credentials)

    def _unfollow_tag(self, params: dict, credentials: dict) -> dict:
        return self._tag_action("unfollow", params, credentials)

    def _feature_tag(self, params: dict, credentials: dict) -> dict:
        return self._tag_action("feature", params, credentials)

    def _unfeature_tag(self, params: dict, credentials: dict) -> dict:
        return self._tag_action("unfeature", params, credentials)

    def _list_featured_tags(self, params: dict, credentials: dict) -> dict:
        return {"featured_tags": self._get("/v1/featured_tags", credentials) or []}

    def _create_featured_tag(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        return self._send("POST", "/v1/featured_tags", credentials, {"name": name})

    def _delete_featured_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _id(params, "featured_tag_id")
        self._send("DELETE", f"/v1/featured_tags/{tag_id}", credentials)
        return {"ok": True, "featured_tag_id": params["featured_tag_id"]}

    def _list_featured_tag_suggestions(self, params: dict, credentials: dict) -> dict:
        tags = self._get("/v1/featured_tags/suggestions", credentials)
        return {"tags": tags or []}

    def _list_suggestions(self, params: dict, credentials: dict) -> dict:
        query = {"limit": _clamp(params.get("limit", 40), 1, 80)}
        return {"suggestions": self._get("/v2/suggestions", credentials, query) or []}

    def _remove_suggestion(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        self._send("DELETE", f"/v1/suggestions/{account_id}", credentials)
        return {"ok": True, "account_id": params["account_id"]}

    # ---- Reports -----------------------------------------------------------

    def _create_report(self, params: dict, credentials: dict) -> dict:
        body: dict = {"account_id": _required(params, "account_id")}
        if params.get("status_ids"):
            body["status_ids[]"] = list(params["status_ids"])
        if params.get("rule_ids"):
            body["rule_ids[]"] = [int(r) for r in params["rule_ids"]]
        if params.get("forward_to_domains"):
            body["forward_to_domains[]"] = list(params["forward_to_domains"])
        for src in ("comment", "category"):
            if params.get(src):
                body[src] = params[src]
        if params.get("forward") is not None:
            body["forward"] = _bool(params["forward"])
        return self._send("POST", "/v1/reports", credentials, body)

    # ---- Notifications -----------------------------------------------------

    def _get_notification(self, params: dict, credentials: dict) -> dict:
        notification_id = _id(params, "notification_id")
        return self._get(
            f"/v1/notifications/{notification_id}",
            credentials,
            _supported_types(params) or None,
        )

    def _clear_notifications(self, params: dict, credentials: dict) -> dict:
        self._send("POST", "/v1/notifications/clear", credentials)
        return {"ok": True}

    def _get_unread_notification_count(self, params: dict, credentials: dict) -> dict:
        query = _notification_filters(params, grouped=False)
        query["limit"] = _clamp(params.get("limit", 100), 1, 1000)
        return self._get("/v1/notifications/unread_count", credentials, query)

    def _get_notification_policy(self, params: dict, credentials: dict) -> dict:
        return self._get("/v2/notifications/policy", credentials)

    def _update_notification_policy(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        for src in _POLICY_FIELDS:
            if params.get(src):
                body[src] = params[src]
        if not body:
            raise ExecutionError(BAD_REQUEST, "no policy fields to update")
        return self._send("PATCH", "/v2/notifications/policy", credentials, body)

    def _list_notification_requests(self, params: dict, credentials: dict) -> dict:
        return self._paged(
            "/v1/notifications/requests",
            params,
            credentials,
            "requests",
        )

    def _get_notification_request(self, params: dict, credentials: dict) -> dict:
        request_id = _id(params, "request_id")
        return self._get(f"/v1/notifications/requests/{request_id}", credentials)

    def _accept_notification_request(self, params: dict, credentials: dict) -> dict:
        request_id = _id(params, "request_id")
        self._send(
            "POST", f"/v1/notifications/requests/{request_id}/accept", credentials
        )
        return {"ok": True, "request_id": params["request_id"]}

    def _dismiss_notification_request(self, params: dict, credentials: dict) -> dict:
        request_id = _id(params, "request_id")
        self._send(
            "POST", f"/v1/notifications/requests/{request_id}/dismiss", credentials
        )
        return {"ok": True, "request_id": params["request_id"]}

    def _accept_notification_requests(self, params: dict, credentials: dict) -> dict:
        ids = _required_list(params, "request_ids")
        self._send(
            "POST", "/v1/notifications/requests/accept", credentials, {"id[]": ids}
        )
        return {"ok": True, "request_ids": ids}

    def _dismiss_notification_requests(self, params: dict, credentials: dict) -> dict:
        ids = _required_list(params, "request_ids")
        self._send(
            "POST", "/v1/notifications/requests/dismiss", credentials, {"id[]": ids}
        )
        return {"ok": True, "request_ids": ids}

    def _get_notification_requests_merged(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._get("/v1/notifications/requests/merged", credentials)

    def _read_grouped_notifications(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = _notification_filters(params, grouped=True)
        query["limit"] = _clamp(params.get("limit", 40), 1, 80)
        for src in ("max_id", "since_id", "min_id", "expand_accounts"):
            if params.get(src):
                query[src] = params[src]
        if params.get("include_filtered") is not None:
            query["include_filtered"] = _bool(params["include_filtered"])
        query.update(_supported_types(params))
        resp = http.get("/v2/notifications", params=query, headers=headers)
        body = resp.json() or {}
        body["next_max_id"] = _link_max_id(resp)
        return body

    def _get_notification_group(self, params: dict, credentials: dict) -> dict:
        group_key = _id(params, "group_key")
        return self._get(
            f"/v2/notifications/{group_key}",
            credentials,
            _supported_types(params) or None,
        )

    def _dismiss_notification_group(self, params: dict, credentials: dict) -> dict:
        group_key = _id(params, "group_key")
        self._send("POST", f"/v2/notifications/{group_key}/dismiss", credentials)
        return {"ok": True, "group_key": params["group_key"]}

    def _list_notification_group_accounts(
        self, params: dict, credentials: dict
    ) -> dict:
        group_key = _id(params, "group_key")
        accounts = self._get(f"/v2/notifications/{group_key}/accounts", credentials)
        return {"accounts": accounts or []}

    def _get_grouped_unread_count(self, params: dict, credentials: dict) -> dict:
        query = _notification_filters(params, grouped=True)
        query["limit"] = _clamp(params.get("limit", 100), 1, 1000)
        return self._get("/v2/notifications/unread_count", credentials, query)

    # ---- Conversations / lists / markers -----------------------------------

    def _delete_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _id(params, "conversation_id")
        self._send("DELETE", f"/v1/conversations/{conversation_id}", credentials)
        return {"ok": True, "conversation_id": params["conversation_id"]}

    def _mark_conversation_read(self, params: dict, credentials: dict) -> dict:
        conversation_id = _id(params, "conversation_id")
        return self._send(
            "POST", f"/v1/conversations/{conversation_id}/read", credentials
        )

    def _get_list(self, params: dict, credentials: dict) -> dict:
        list_id = _id(params, "list_id")
        return self._get(f"/v1/lists/{list_id}", credentials)

    def _list_list_accounts(self, params: dict, credentials: dict) -> dict:
        list_id = _id(params, "list_id")
        return self._paged(
            f"/v1/lists/{list_id}/accounts",
            params,
            credentials,
            "accounts",
            fallback_cursor=False,
        )

    def _add_list_accounts(self, params: dict, credentials: dict) -> dict:
        list_id = _id(params, "list_id")
        ids = _required_list(params, "account_ids")
        self._send(
            "POST", f"/v1/lists/{list_id}/accounts", credentials, {"account_ids[]": ids}
        )
        return {"ok": True, "list_id": params["list_id"], "account_ids": ids}

    def _remove_list_accounts(self, params: dict, credentials: dict) -> dict:
        list_id = _id(params, "list_id")
        ids = _required_list(params, "account_ids")
        self._send(
            "DELETE",
            f"/v1/lists/{list_id}/accounts",
            credentials,
            {"account_ids[]": ids},
        )
        return {"ok": True, "list_id": params["list_id"], "account_ids": ids}

    def _get_markers(self, params: dict, credentials: dict) -> dict:
        timelines = params.get("timelines") or ["home", "notifications"]
        return self._get("/v1/markers", credentials, {"timeline[]": list(timelines)})

    def _save_markers(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("home_last_read_id"):
            body["home[last_read_id]"] = params["home_last_read_id"]
        if params.get("notifications_last_read_id"):
            body["notifications[last_read_id]"] = params["notifications_last_read_id"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "no marker position to save")
        return self._send("POST", "/v1/markers", credentials, body)

    def _read_link_timeline(self, params: dict, credentials: dict) -> dict:
        url = _required(params, "url")
        http, headers = self._http(credentials)
        query: dict = {"url": url, "limit": _clamp(params.get("limit", 20), 1, 40)}
        for src in ("max_id", "since_id", "min_id"):
            if params.get(src):
                query[src] = params[src]
        resp = http.get("/v1/timelines/link", params=query, headers=headers)
        statuses = resp.json() or []
        return {
            "items": [_format_status(s) for s in statuses],
            "next_max_id": _next_max_id(resp, statuses),
        }

    # ---- Filters (v2) ------------------------------------------------------

    def _list_filters(self, params: dict, credentials: dict) -> dict:
        return {"filters": self._get("/v2/filters", credentials) or []}

    def _get_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _id(params, "filter_id")
        return self._get(f"/v2/filters/{filter_id}", credentials)

    def _create_filter(self, params: dict, credentials: dict) -> dict:
        body = _filter_form(params)
        body["title"] = _required(params, "title")
        body["context[]"] = _required_list(params, "context")
        for i, kw in enumerate(params.get("keywords") or []):
            body[f"keywords_attributes[{i}][keyword]"] = kw["keyword"]
            if kw.get("whole_word") is not None:
                body[f"keywords_attributes[{i}][whole_word]"] = _bool(kw["whole_word"])
        return self._send("POST", "/v2/filters", credentials, body)

    def _update_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _id(params, "filter_id")
        body = _filter_form(params)
        if params.get("title"):
            body["title"] = params["title"]
        if params.get("context"):
            body["context[]"] = list(params["context"])
        for i, kw in enumerate(params.get("keywords") or []):
            if kw.get("id"):
                body[f"keywords_attributes[{i}][id]"] = kw["id"]
            if kw.get("keyword"):
                body[f"keywords_attributes[{i}][keyword]"] = kw["keyword"]
            if kw.get("whole_word") is not None:
                body[f"keywords_attributes[{i}][whole_word]"] = _bool(kw["whole_word"])
            if kw.get("destroy"):
                body[f"keywords_attributes[{i}][_destroy]"] = "true"
        return self._send("PUT", f"/v2/filters/{filter_id}", credentials, body)

    def _delete_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _id(params, "filter_id")
        self._send("DELETE", f"/v2/filters/{filter_id}", credentials)
        return {"ok": True, "filter_id": params["filter_id"]}

    def _list_filter_keywords(self, params: dict, credentials: dict) -> dict:
        filter_id = _id(params, "filter_id")
        keywords = self._get(f"/v2/filters/{filter_id}/keywords", credentials)
        return {"keywords": keywords or []}

    def _add_filter_keyword(self, params: dict, credentials: dict) -> dict:
        filter_id = _id(params, "filter_id")
        body: dict = {"keyword": _required(params, "keyword")}
        if params.get("whole_word") is not None:
            body["whole_word"] = _bool(params["whole_word"])
        return self._send(
            "POST", f"/v2/filters/{filter_id}/keywords", credentials, body
        )

    def _get_filter_keyword(self, params: dict, credentials: dict) -> dict:
        keyword_id = _id(params, "keyword_id")
        return self._get(f"/v2/filters/keywords/{keyword_id}", credentials)

    def _update_filter_keyword(self, params: dict, credentials: dict) -> dict:
        keyword_id = _id(params, "keyword_id")
        body: dict = {"keyword": _required(params, "keyword")}
        if params.get("whole_word") is not None:
            body["whole_word"] = _bool(params["whole_word"])
        return self._send(
            "PUT", f"/v2/filters/keywords/{keyword_id}", credentials, body
        )

    def _delete_filter_keyword(self, params: dict, credentials: dict) -> dict:
        keyword_id = _id(params, "keyword_id")
        self._send("DELETE", f"/v2/filters/keywords/{keyword_id}", credentials)
        return {"ok": True, "keyword_id": params["keyword_id"]}

    def _list_filter_statuses(self, params: dict, credentials: dict) -> dict:
        filter_id = _id(params, "filter_id")
        statuses = self._get(f"/v2/filters/{filter_id}/statuses", credentials)
        return {"filter_statuses": statuses or []}

    def _add_filter_status(self, params: dict, credentials: dict) -> dict:
        filter_id = _id(params, "filter_id")
        body = {"status_id": _required(params, "status_id")}
        return self._send(
            "POST", f"/v2/filters/{filter_id}/statuses", credentials, body
        )

    def _get_filter_status(self, params: dict, credentials: dict) -> dict:
        filter_status_id = _id(params, "filter_status_id")
        return self._get(f"/v2/filters/statuses/{filter_status_id}", credentials)

    def _delete_filter_status(self, params: dict, credentials: dict) -> dict:
        filter_status_id = _id(params, "filter_status_id")
        self._send("DELETE", f"/v2/filters/statuses/{filter_status_id}", credentials)
        return {"ok": True, "filter_status_id": params["filter_status_id"]}

    # ---- Instance ----------------------------------------------------------

    def _get_instance(self, params: dict, credentials: dict) -> dict:
        return self._get("/v2/instance", credentials)

    def _list_instance_peers(self, params: dict, credentials: dict) -> dict:
        return {"peers": self._get("/v1/instance/peers", credentials) or []}

    def _get_instance_activity(self, params: dict, credentials: dict) -> dict:
        return {"weeks": self._get("/v1/instance/activity", credentials) or []}

    def _list_instance_rules(self, params: dict, credentials: dict) -> dict:
        return {"rules": self._get("/v1/instance/rules", credentials) or []}

    def _list_instance_domain_blocks(self, params: dict, credentials: dict) -> dict:
        blocks = self._get("/v1/instance/domain_blocks", credentials)
        return {"domain_blocks": blocks or []}

    def _get_extended_description(self, params: dict, credentials: dict) -> dict:
        return self._get("/v1/instance/extended_description", credentials)

    def _get_privacy_policy(self, params: dict, credentials: dict) -> dict:
        return self._get("/v1/instance/privacy_policy", credentials)

    def _get_terms_of_service(self, params: dict, credentials: dict) -> dict:
        if params.get("date"):
            return self._get(
                f"/v1/instance/terms_of_service/{_seg(params['date'])}", credentials
            )
        return self._get("/v1/instance/terms_of_service", credentials)

    def _list_translation_languages(self, params: dict, credentials: dict) -> dict:
        return {
            "languages": self._get("/v1/instance/translation_languages", credentials)
            or {}
        }

    def _list_instance_languages(self, params: dict, credentials: dict) -> dict:
        return {"languages": self._get("/v1/instance/languages", credentials) or []}

    def _list_custom_emojis(self, params: dict, credentials: dict) -> dict:
        return {"emojis": self._get("/v1/custom_emojis", credentials) or []}

    def _list_directory(self, params: dict, credentials: dict) -> dict:
        query: dict = {
            "limit": _clamp(params.get("limit", 40), 1, 80),
            "offset": max(0, int(params.get("offset") or 0)),
        }
        if params.get("order"):
            query["order"] = params["order"]
        if params.get("local") is not None:
            query["local"] = _bool(params["local"])
        return {"accounts": self._get("/v1/directory", credentials, query) or []}

    def _list_announcements(self, params: dict, credentials: dict) -> dict:
        query = None
        if params.get("with_dismissed") is not None:
            query = {"with_dismissed": _bool(params["with_dismissed"])}
        return {
            "announcements": self._get("/v1/announcements", credentials, query) or []
        }

    def _get_oembed(self, params: dict, credentials: dict) -> dict:
        query: dict = {"url": _required(params, "url")}
        for src in ("maxwidth", "maxheight"):
            if params.get(src) is not None:
                query[src] = int(params[src])
        return self._get("/oembed", credentials, query)

    def _dismiss_announcement(self, params: dict, credentials: dict) -> dict:
        announcement_id = _id(params, "announcement_id")
        self._send("POST", f"/v1/announcements/{announcement_id}/dismiss", credentials)
        return {"ok": True, "announcement_id": params["announcement_id"]}

    def _announcement_reaction(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        announcement_id = _id(params, "announcement_id")
        name = _id(params, "name")
        self._send(
            method,
            f"/v1/announcements/{announcement_id}/reactions/{name}",
            credentials,
        )
        return {
            "ok": True,
            "announcement_id": params["announcement_id"],
            "name": params["name"],
        }

    def _add_announcement_reaction(self, params: dict, credentials: dict) -> dict:
        return self._announcement_reaction("PUT", params, credentials)

    def _remove_announcement_reaction(self, params: dict, credentials: dict) -> dict:
        return self._announcement_reaction("DELETE", params, credentials)

    # ---- Collections -------------------------------------------------------

    def _create_collection(self, params: dict, credentials: dict) -> dict:
        body = _collection_form(params)
        body["name"] = _required(params, "name")
        if params.get("account_ids"):
            body["account_ids[]"] = list(params["account_ids"])
        return self._send("POST", "/v1/collections", credentials, body)

    def _get_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _id(params, "collection_id")
        return self._get(f"/v1/collections/{collection_id}", credentials)

    def _collection_page(self, path: str, params: dict, credentials: dict) -> dict:
        query = {
            "limit": _clamp(params.get("limit", 40), 1, 80),
            "offset": max(0, int(params.get("offset") or 0)),
        }
        return self._get(path, credentials, query)

    def _list_account_collections(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        return self._collection_page(
            f"/v1/accounts/{account_id}/collections", params, credentials
        )

    def _list_featured_in_collections(self, params: dict, credentials: dict) -> dict:
        account_id = _id(params, "account_id")
        return self._collection_page(
            f"/v1/accounts/{account_id}/in_collections", params, credentials
        )

    def _update_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _id(params, "collection_id")
        body = _collection_form(params)
        if params.get("name"):
            body["name"] = params["name"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "no collection fields to update")
        return self._send(
            "PATCH", f"/v1/collections/{collection_id}", credentials, body
        )

    def _delete_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _id(params, "collection_id")
        self._send("DELETE", f"/v1/collections/{collection_id}", credentials)
        return {"ok": True, "collection_id": params["collection_id"]}

    def _add_collection_account(self, params: dict, credentials: dict) -> dict:
        collection_id = _id(params, "collection_id")
        body = {"account_id": _required(params, "account_id")}
        return self._send(
            "POST", f"/v1/collections/{collection_id}/items", credentials, body
        )

    def _remove_collection_item(self, params: dict, credentials: dict) -> dict:
        collection_id = _id(params, "collection_id")
        item_id = _id(params, "item_id")
        self._send(
            "DELETE", f"/v1/collections/{collection_id}/items/{item_id}", credentials
        )
        return {
            "ok": True,
            "collection_id": params["collection_id"],
            "item_id": params["item_id"],
        }

    def _revoke_collection_inclusion(self, params: dict, credentials: dict) -> dict:
        collection_id = _id(params, "collection_id")
        item_id = _id(params, "item_id")
        self._send(
            "POST",
            f"/v1/collections/{collection_id}/items/{item_id}/revoke",
            credentials,
        )
        return {
            "ok": True,
            "collection_id": params["collection_id"],
            "item_id": params["item_id"],
        }

    # ---- Annual reports ----------------------------------------------------

    def _list_annual_reports(self, params: dict, credentials: dict) -> dict:
        return self._get("/v1/annual_reports", credentials) or {"annual_reports": []}

    def _get_annual_report(self, params: dict, credentials: dict) -> dict:
        return self._get(f"/v1/annual_reports/{_id(params, 'year')}", credentials)

    def _get_annual_report_state(self, params: dict, credentials: dict) -> dict:
        year = _id(params, "year")
        state = self._get(f"/v1/annual_reports/{year}/state", credentials) or {}
        return {"year": params["year"], "state": state.get("state")}

    def _mark_annual_report_read(self, params: dict, credentials: dict) -> dict:
        year = _id(params, "year")
        self._send("POST", f"/v1/annual_reports/{year}/read", credentials)
        return {"ok": True, "year": params["year"]}

    def _generate_annual_report(self, params: dict, credentials: dict) -> dict:
        year = _id(params, "year")
        http, headers = self._http(credentials)
        resp = http.post(f"/v1/annual_reports/{year}/generate", headers=headers)
        return {"year": params["year"], "generating": resp.status_code == 202}


def _format_status(status: dict) -> dict:
    """Extract relevant fields from a Mastodon status object."""
    account = status.get("account", {})
    return {
        "id": status["id"],
        "content": status.get("content", ""),
        "created_at": status.get("created_at", ""),
        "visibility": status.get("visibility", ""),
        "url": status.get("url", ""),
        "reblogs_count": status.get("reblogs_count", 0),
        "favourites_count": status.get("favourites_count", 0),
        "replies_count": status.get("replies_count", 0),
        "spoiler_text": status.get("spoiler_text", ""),
        "account": {
            "id": account.get("id", ""),
            "username": account.get("username", ""),
            "display_name": account.get("display_name", ""),
            "acct": account.get("acct", ""),
        },
        "media_attachments": [
            {
                "id": m.get("id", ""),
                "type": m.get("type", ""),
                "url": m.get("url", ""),
                "description": m.get("description", ""),
            }
            for m in status.get("media_attachments", [])
        ],
    }


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _required(params: dict, name: str):
    value = params.get(name)
    if value is None or (isinstance(value, str) and not value):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return value


def _next_max_id(resp, statuses) -> Optional[str]:
    """Best-effort pagination cursor for Mastodon list endpoints.

    Mastodon advertises the next page via a Link header
    (``<...?max_id=NNN>; rel="next"``). When the header is present we
    extract ``max_id`` from the ``next`` URL; otherwise we fall back to the
    oldest id in the response so callers can keep paging without parsing
    headers themselves. Returns ``None`` when there is nothing to paginate.
    """
    cursor = _link_max_id(resp)
    if cursor:
        return cursor
    if statuses:
        return statuses[-1].get("id")
    return None


_TIMELINE_FLAGS = (
    "local",
    "remote",
    "only_media",
    "exclude_direct",
    "exclude_reblogs",
    "exclude_quotes",
    "exclude_replies",
)

_POLICY_FIELDS = (
    "for_not_following",
    "for_not_followers",
    "for_new_accounts",
    "for_private_mentions",
    "for_limited_accounts",
)


def _trend_query(params: dict, default: int, maximum: int) -> dict:
    query: dict = {"limit": _clamp(params.get("limit", default), 1, maximum)}
    if params.get("offset") is not None:
        query["offset"] = max(0, int(params["offset"]))
    return query


def _bool(value) -> str:
    return "true" if value else "false"


def _seg(value) -> str:
    """Encode one URL path segment so params can never alter the route."""
    text = str(value)
    if not text or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _id(params: dict, name: str) -> str:
    return _seg(_required(params, name))


def _required_list(params: dict, name: str) -> list:
    values = params.get(name) or []
    if not values:
        raise ExecutionError(BAD_REQUEST, f"{name} must not be empty")
    return [str(v) for v in values]


def _poll_form(poll: Optional[dict]) -> dict:
    if not poll:
        return {}
    options = poll.get("options") or []
    if len(options) < 2:
        raise ExecutionError(BAD_REQUEST, "poll needs at least two options")
    if not poll.get("expires_in"):
        raise ExecutionError(BAD_REQUEST, "poll.expires_in is required")
    form: dict = {
        "poll[options][]": list(options),
        "poll[expires_in]": int(poll["expires_in"]),
    }
    for src in ("multiple", "hide_totals"):
        if poll.get(src) is not None:
            form[f"poll[{src}]"] = _bool(poll[src])
    return form


def _notification_filters(params: dict, grouped: bool) -> dict:
    query: dict = {}
    keys = ["types", "exclude_types"] + (["grouped_types"] if grouped else [])
    for src in keys:
        if params.get(src):
            query[f"{src}[]"] = [str(v) for v in params[src]]
    if params.get("account_id"):
        query["account_id"] = params["account_id"]
    return query


_PROFILE_FLAGS = ("locked", "bot", "discoverable", "hide_collections", "indexable")
_PROFILE_TAB_FLAGS = ("show_media", "show_media_replies", "show_featured")


def _profile_form(params: dict, flags: tuple) -> dict:
    body: dict = {}
    for src in ("display_name", "note", "avatar_description", "header_description"):
        if params.get(src) is not None:
            body[src] = params[src]
    for src in flags:
        if params.get(src) is not None:
            body[src] = _bool(params[src])
    if params.get("attribution_domains") is not None:
        body["attribution_domains[]"] = list(params["attribution_domains"])
    for i, field in enumerate(params.get("fields") or []):
        body[f"fields_attributes[{i}][name]"] = field.get("name", "")
        body[f"fields_attributes[{i}][value]"] = field.get("value", "")
    return body


def _supported_types(params: dict) -> dict:
    if not params.get("supported_types"):
        return {}
    return {"supported_types[]": [str(v) for v in params["supported_types"]]}


def _filter_form(params: dict) -> dict:
    body: dict = {}
    if params.get("filter_action"):
        body["filter_action"] = params["filter_action"]
    if params.get("expires_in") is not None:
        body["expires_in"] = (
            "" if not params["expires_in"] else int(params["expires_in"])
        )
    return body


def _collection_form(params: dict) -> dict:
    body: dict = {}
    for src in ("description", "language", "tag_name"):
        if params.get(src) is not None:
            body[src] = params[src]
    for src in ("sensitive", "discoverable"):
        if params.get(src) is not None:
            body[src] = _bool(params[src])
    return body


def _link_max_id(resp) -> Optional[str]:
    """Return ``max_id`` from the ``rel="next"`` entry of a Link header."""
    link = resp.headers.get("Link") if hasattr(resp, "headers") else None
    if not link:
        return None
    for part in link.split(","):
        segments = part.strip().split(";")
        if len(segments) < 2:
            continue
        url = segments[0].strip().strip("<>")
        rel = ";".join(segments[1:]).strip()
        if 'rel="next"' not in rel:
            continue
        qs = parse_qs(urlparse(url).query)
        if qs.get("max_id"):
            return qs["max_id"][0]
    return None
