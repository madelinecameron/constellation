"""Buffer API connector adapter: pure business logic, no gRPC/proto.

Buffer's public API is a single GraphQL endpoint, ``POST https://api.buffer.com``,
authorized with an OAuth 2.0 (Authorization Code + PKCE) bearer token. Access
tokens last an hour. Buffer refresh tokens are single use, so the adapter never
refreshes: the platform refreshes and stores the rotated token, and the adapter
only sends the access token it is given.

Capability map (see ``capabilities.py``):
    buffer.get_account                    -> query account
    buffer.list_organizations             -> query account.organizations
    buffer.list_channels                  -> query channels
    buffer.get_channel                    -> query channel
    buffer.get_posting_schedule           -> query channel.postingSchedule
    buffer.list_posts                     -> query posts
    buffer.list_post_analytics            -> query posts (sent, with metrics)
    buffer.get_post                       -> query post
    buffer.create_post                    -> mutation createPost (per channel)
    buffer.update_post                    -> mutation editPost
    buffer.share_now                      -> mutation editPost (mode shareNow)
    buffer.request_approval               -> mutation editPost (approvalChange)
    buffer.revert_approval_request        -> mutation editPost (approvalChange)
    buffer.delete_post                    -> mutation deletePost
    buffer.move_to_top                    -> mutation movePostInQueue
    buffer.move_to_bottom                 -> mutation movePostInQueue
    buffer.approve_post                   -> none (Buffer has no approve call)
    buffer.update_posting_schedule        -> none (Buffer has no schedule call)
    buffer.list_tags                      -> query tagsV2
    buffer.list_ideas                     -> query ideas
    buffer.create_idea                    -> mutation createIdea
    buffer.get_instagram_audio            -> query instagramAudio
    buffer.list_instagram_audio_catalog   -> query instagramAudioCatalog
    buffer.search_instagram_audio_catalog -> query searchInstagramAudioCatalog
    buffer.search_instagram_audio         -> query searchInstagramAudio
    buffer.list_trending_instagram_audio  -> query trendingInstagramAudio
    buffer.get_configuration              -> query configuration
    buffer.get_daily_posting_limits       -> query dailyPostingLimits
    buffer.list_idea_groups               -> query ideaGroups
    buffer.get_tag                        -> query tag
    buffer.create_tag                     -> mutation createTag
    buffer.update_tag                     -> mutation updateTag
    buffer.delete_tag                     -> mutation deleteTag
    buffer.list_snippets                  -> query snippets
    buffer.create_snippet                 -> mutation createSnippet
    buffer.update_snippet                 -> mutation updateSnippet
    buffer.delete_snippet                 -> mutation deleteSnippet
    buffer.get_content_item               -> query contentItem
    buffer.list_content_items             -> query contentItems
    buffer.create_content_item            -> mutation createContentItem
    buffer.create_content_item_draft      -> mutation createContentItemDraft
    buffer.update_content_item            -> mutation updateContentItem
    buffer.update_content_item_draft      -> mutation updateContentItemDraft
    buffer.promote_content_item_draft     -> mutation promoteContentItemDraftToPosts
    buffer.add_post_to_content_item       -> mutation addPostToContentItem
    buffer.remove_post_from_content_item  -> mutation removePostFromContentItem
    buffer.delete_content_item            -> mutation deleteContentItem
    buffer.get_post_template              -> query postTemplate
    buffer.list_post_templates            -> query postTemplates
    buffer.create_post_template           -> mutation createPostTemplate
    buffer.update_post_template           -> mutation updatePostTemplate
    buffer.delete_post_template           -> mutation deletePostTemplate
"""

import uuid
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    probe_verify,
)


BUFFER_GRAPHQL_URL = "https://api.buffer.com"


class BufferAdapter:
    def __init__(self, http: Optional[HTTPClient] = None):
        self.http = http or HTTPClient(base_url=BUFFER_GRAPHQL_URL)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "buffer.get_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "buffer.get_account": self._get_account,
            "buffer.list_organizations": self._list_organizations,
            "buffer.list_channels": self._list_channels,
            "buffer.get_channel": self._get_channel,
            "buffer.list_posts": self._list_posts,
            "buffer.get_post": self._get_post,
            "buffer.create_post": self._create_post,
            "buffer.update_post": self._update_post,
            "buffer.delete_post": self._delete_post,
            "buffer.share_now": self._share_now,
            "buffer.move_to_top": self._move_to_top,
            "buffer.move_to_bottom": self._move_to_bottom,
            "buffer.approve_post": self._approve_post,
            "buffer.request_approval": self._request_approval,
            "buffer.revert_approval_request": self._revert_approval_request,
            "buffer.get_posting_schedule": self._get_posting_schedule,
            "buffer.update_posting_schedule": self._update_posting_schedule,
            "buffer.list_tags": self._list_tags,
            "buffer.list_post_analytics": self._list_post_analytics,
            "buffer.list_ideas": self._list_ideas,
            "buffer.create_idea": self._create_idea,
            "buffer.get_configuration": self._get_configuration,
            "buffer.get_daily_posting_limits": self._get_daily_posting_limits,
            "buffer.list_idea_groups": self._list_idea_groups,
            "buffer.get_tag": self._get_tag,
            "buffer.create_tag": self._create_tag,
            "buffer.update_tag": self._update_tag,
            "buffer.delete_tag": self._delete_tag,
            "buffer.list_snippets": self._list_snippets,
            "buffer.create_snippet": self._create_snippet,
            "buffer.update_snippet": self._update_snippet,
            "buffer.delete_snippet": self._delete_snippet,
            "buffer.get_content_item": self._get_content_item,
            "buffer.list_content_items": self._list_content_items,
            "buffer.create_content_item": self._create_content_item,
            "buffer.create_content_item_draft": self._create_content_item_draft,
            "buffer.update_content_item": self._update_content_item,
            "buffer.update_content_item_draft": self._update_content_item_draft,
            "buffer.promote_content_item_draft": self._promote_content_item_draft,
            "buffer.add_post_to_content_item": self._add_post_to_content_item,
            "buffer.remove_post_from_content_item": (
                self._remove_post_from_content_item
            ),
            "buffer.delete_content_item": self._delete_content_item,
            "buffer.get_post_template": self._get_post_template,
            "buffer.list_post_templates": self._list_post_templates,
            "buffer.create_post_template": self._create_post_template,
            "buffer.update_post_template": self._update_post_template,
            "buffer.delete_post_template": self._delete_post_template,
            "buffer.get_instagram_audio": self._get_instagram_audio,
            "buffer.list_instagram_audio_catalog": (self._list_instagram_audio_catalog),
            "buffer.search_instagram_audio_catalog": (
                self._search_instagram_audio_catalog
            ),
            "buffer.search_instagram_audio": self._search_instagram_audio,
            "buffer.list_trending_instagram_audio": (
                self._list_trending_instagram_audio
            ),
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # ── Auth ─────────────────────────────────────────────────────────

    def _auth_headers(self, credentials: dict) -> dict:
        access_token = credentials.get("access_token")
        if not access_token:
            raise ExecutionError(INVALID_TOKEN, "access_token is required")
        token_type = credentials.get("token_type") or "Bearer"
        return {
            "Authorization": f"{token_type} {access_token}",
            "Content-Type": "application/json",
        }

    # ── Account / org ────────────────────────────────────────────────

    def _get_account(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(_Q_ACCOUNT, {}, "account", credentials)
        return {"account": data or {}}

    def _list_organizations(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(_Q_ORGANIZATIONS, {}, "account", credentials)
        return {"organizations": (data or {}).get("organizations") or []}

    def _organization_id(self, params: dict, credentials: dict) -> str:
        if params.get("organization_id"):
            return params["organization_id"]
        orgs = self._list_organizations({}, credentials)["organizations"]
        if not orgs:
            raise ExecutionError(BAD_REQUEST, "account has no Buffer organization")
        return orgs[0]["id"]

    # ── Channels ─────────────────────────────────────────────────────

    def _list_channels(self, params: dict, credentials: dict) -> dict:
        channels_input: dict[str, Any] = {
            "organizationId": self._organization_id(params, credentials)
        }
        if params.get("is_locked") is not None:
            channels_input["filter"] = {"isLocked": params["is_locked"]}
        data = self._graphql(
            _Q_CHANNELS, {"input": channels_input}, "channels", credentials
        )
        return {"channels": data or []}

    def _get_channel(self, params: dict, credentials: dict) -> dict:
        channel_id = _required(params, "channel_id")
        data = self._graphql(
            _Q_CHANNEL, {"input": {"id": channel_id}}, "channel", credentials
        )
        return {"channel": data}

    def _channel_lookup(self, channel_id: str, credentials: dict) -> dict:
        data = self._graphql(
            _Q_CHANNEL_SERVICE, {"input": {"id": channel_id}}, "channel", credentials
        )
        return data or {}

    # ── Posts ────────────────────────────────────────────────────────

    def _posts_page(
        self,
        params: dict,
        credentials: dict,
        filters: dict,
        sort: dict,
        query: str,
    ) -> dict:
        channel_id = _required(params, "channel_id")
        org_id = params.get("organization_id") or self._channel_lookup(
            channel_id, credentials
        ).get("organizationId")
        if not org_id:
            raise ExecutionError(NOT_FOUND, f"channel not found: {channel_id}")
        variables: dict[str, Any] = {
            "input": {
                "organizationId": org_id,
                "filter": {"channelIds": [channel_id], **filters},
                "sort": [sort],
            },
            "first": _clamp(params.get("limit", 25), 1, 100),
        }
        if params.get("cursor"):
            variables["after"] = params["cursor"]
        data = self._graphql(query, variables, "posts", credentials)
        return _connection(data, "posts")

    def _list_posts(self, params: dict, credentials: dict) -> dict:
        status = params.get("status", "scheduled")
        sort = (
            {"field": "dueAt", "direction": "asc"}
            if status == "scheduled"
            else {"field": "createdAt", "direction": "desc"}
        )
        return self._posts_page(
            params, credentials, {"status": [status]}, sort, _Q_POSTS
        )

    def _get_post(self, params: dict, credentials: dict) -> dict:
        post_id = _required(params, "post_id")
        data = self._graphql(_Q_POST, {"input": {"id": post_id}}, "post", credentials)
        return {"post": data}

    def _create_post(self, params: dict, credentials: dict) -> dict:
        channel_ids = params.get("channel_ids")
        text = params.get("text")
        if not channel_ids:
            raise ExecutionError(
                BAD_REQUEST, "channel_ids is required (non-empty list)"
            )
        if not isinstance(channel_ids, list) or len(channel_ids) < 1:
            raise ExecutionError(BAD_REQUEST, "channel_ids must be a non-empty list")
        if not text:
            raise ExecutionError(BAD_REQUEST, "text is required")

        needs_service = any(
            params.get(name)
            for name in ("link", "twitter_thread", *_TEXT_OVERRIDES.values())
        )
        services = {
            channel_id: (
                self._channel_lookup(channel_id, credentials).get("service")
                if needs_service
                else None
            )
            for channel_id in channel_ids
        }

        posts: list = []
        for channel_id in channel_ids:
            post_input = _create_post_input(params, channel_id, services[channel_id])
            try:
                payload = self._graphql(
                    _M_CREATE_POST, {"input": post_input}, "createPost", credentials
                )
                post = _mutation(payload, "PostActionSuccess").get("post")
            except ExecutionError as exc:
                if not posts:
                    raise
                created = ", ".join(str((p or {}).get("id")) for p in posts)
                raise ExecutionError(
                    exc.code,
                    f"{exc.message} (channel {channel_id}; already created: {created})",
                )
            posts.append(post)
        # Fan-out: one createPost per channel, one post entry per channel.
        return {"posts": posts}

    def _edit_post(self, edit_input: dict, credentials: dict) -> dict:
        payload = self._graphql(
            _M_EDIT_POST, {"input": edit_input}, "editPost", credentials
        )
        return _mutation(payload, "PostActionSuccess").get("post") or {}

    def _update_post(self, params: dict, credentials: dict) -> dict:
        post_id = _required(params, "post_id")
        if all(
            params.get(name) is None
            for name in ("text", "scheduled_at", "media", "link")
        ):
            raise ExecutionError(
                BAD_REQUEST,
                "update_post requires at least one of: text, scheduled_at, media, link",
            )
        edit_input: dict[str, Any] = {"id": post_id}
        if params.get("text") is not None:
            edit_input["text"] = params["text"]
        if params.get("scheduled_at"):
            edit_input["mode"] = "customScheduled"
            edit_input["dueAt"] = params["scheduled_at"]
        if params.get("media") is not None:
            edit_input["assets"] = _media_assets(params["media"])
        if params.get("link"):
            current = (
                self._graphql(
                    _Q_POST_SERVICE, {"input": {"id": post_id}}, "post", credentials
                )
                or {}
            )
            edit_input.setdefault("text", current.get("text") or "")
            assets = edit_input.get("assets", current.get("assets"))
            _apply_link(
                edit_input, params["link"], current.get("channelService"), bool(assets)
            )
        return {"post": self._edit_post(edit_input, credentials)}

    def _delete_post(self, params: dict, credentials: dict) -> dict:
        post_id = _required(params, "post_id")
        payload = self._graphql(
            _M_DELETE_POST, {"input": {"id": post_id}}, "deletePost", credentials
        )
        _mutation(payload, "DeletePostSuccess")
        return {"ok": True, "post_id": post_id}

    def _share_now(self, params: dict, credentials: dict) -> dict:
        post_id = _required(params, "post_id")
        post = self._edit_post({"id": post_id, "mode": "shareNow"}, credentials)
        return {
            "ok": True,
            "post_id": post_id,
            "sent_at": post.get("sentAt"),
            "post": post,
        }

    def _move_in_queue(self, params: dict, credentials: dict, position: str) -> dict:
        post_id = _required(params, "post_id")
        payload = self._graphql(
            _M_MOVE_POST_IN_QUEUE,
            {"input": {"id": post_id, "position": position}},
            "movePostInQueue",
            credentials,
        )
        post = _mutation(payload, "PostActionSuccess").get("post") or {}
        return {"ok": True, "post_id": post_id, "scheduled_at": post.get("dueAt")}

    def _move_to_top(self, params: dict, credentials: dict) -> dict:
        return self._move_in_queue(params, credentials, "top")

    def _move_to_bottom(self, params: dict, credentials: dict) -> dict:
        return self._move_in_queue(params, credentials, "bottom")

    def _approve_post(self, params: dict, credentials: dict) -> dict:
        raise ExecutionError(
            BAD_REQUEST,
            "Buffer's API cannot approve posts; approve it in the Buffer app",
        )

    def _request_approval(self, params: dict, credentials: dict) -> dict:
        post_id = _required(params, "post_id")
        post = self._edit_post(
            {"id": post_id, "approvalChange": "request"}, credentials
        )
        return {"ok": True, "post_id": post_id, "status": post.get("status")}

    def _revert_approval_request(self, params: dict, credentials: dict) -> dict:
        post_id = _required(params, "post_id")
        post = self._edit_post({"id": post_id, "approvalChange": "revert"}, credentials)
        return {"ok": True, "post_id": post_id, "status": post.get("status")}

    # ── Posting schedule ─────────────────────────────────────────────

    def _get_posting_schedule(self, params: dict, credentials: dict) -> dict:
        channel_id = _required(params, "channel_id")
        data = (
            self._graphql(
                _Q_POSTING_SCHEDULE,
                {"input": {"id": channel_id}},
                "channel",
                credentials,
            )
            or {}
        )
        return {
            "timezone": data.get("timezone"),
            "schedules": [
                {
                    "days": [slot.get("day")],
                    "times": slot.get("times") or [],
                    "paused": bool(slot.get("paused")),
                }
                for slot in data.get("postingSchedule") or []
            ],
        }

    def _update_posting_schedule(self, params: dict, credentials: dict) -> dict:
        raise ExecutionError(
            BAD_REQUEST,
            "Buffer's API cannot change posting schedules; edit it in the Buffer app",
        )

    # ── Tags ─────────────────────────────────────────────────────────

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        tags_input: dict[str, Any] = {
            "organizationId": _required(params, "organization_id")
        }
        if params.get("is_locked") is not None:
            tags_input["filter"] = {"isLocked": params["is_locked"]}
        variables: dict[str, Any] = {
            "input": tags_input,
            "first": _clamp(params.get("limit", 100), 1, 100),
        }
        if params.get("cursor"):
            variables["after"] = params["cursor"]
        data = self._graphql(_Q_TAGS, variables, "tagsV2", credentials)
        return _connection(data, "tags")

    # ── Analytics ────────────────────────────────────────────────────

    def _list_post_analytics(self, params: dict, credentials: dict) -> dict:
        filters: dict[str, Any] = {"status": ["sent"]}
        window = {
            key: params[src]
            for src, key in (("sent_after", "start"), ("sent_before", "end"))
            if params.get(src)
        }
        if window:
            filters["dueAt"] = window
        return self._posts_page(
            params,
            credentials,
            filters,
            {"field": "dueAt", "direction": "desc"},
            _Q_POSTS_WITH_METRICS,
        )

    # ── Ideas ────────────────────────────────────────────────────────

    def _list_ideas(self, params: dict, credentials: dict) -> dict:
        ideas_input: dict[str, Any] = {
            "organizationId": self._organization_id(params, credentials)
        }
        if params.get("group_ids"):
            ideas_input["groupFilter"] = {"groups": params["group_ids"]}
        if params.get("tag_ids"):
            ideas_input["tagsFilter"] = {"in": params["tag_ids"]}
        variables: dict[str, Any] = {
            "input": ideas_input,
            "first": _clamp(params.get("limit", 25), 1, 100),
        }
        if params.get("cursor"):
            variables["after"] = params["cursor"]
        data = self._graphql(_Q_IDEAS, variables, "ideas", credentials)
        return _connection(data, "ideas")

    def _create_idea(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "organization_id")
        content: dict[str, Any] = {"text": _required(params, "content")}
        if params.get("title"):
            content["title"] = params["title"]
        if params.get("media_urls"):
            content["media"] = [
                {"url": url, "type": "gif" if _is_gif(url) else "image"}
                for url in params["media_urls"]
            ]
        if params.get("tags"):
            content["tags"] = [
                self._idea_tag(tag_id, credentials) for tag_id in params["tags"]
            ]
        idea_input: dict[str, Any] = {"organizationId": org_id, "content": content}
        if params.get("group_id"):
            idea_input["group"] = {"groupId": params["group_id"]}
        payload = self._graphql(
            _M_CREATE_IDEA, {"input": idea_input}, "createIdea", credentials
        )
        payload = payload if isinstance(payload, dict) else {}
        if payload.get("__typename") == "IdeaResponse":
            return {"idea": payload.get("idea")}
        idea = _mutation(payload, "Idea")
        return {"idea": {k: v for k, v in idea.items() if k != "__typename"}}

    def _idea_tag(self, tag_id: str, credentials: dict) -> dict:
        tag = self._tag_lookup(tag_id, credentials)
        if not tag:
            raise ExecutionError(NOT_FOUND, f"tag not found: {tag_id}")
        return {"id": tag["id"], "name": tag["name"], "color": tag["color"]}

    # ── Instagram audio ──────────────────────────────────────────────

    def _get_instagram_audio(self, params: dict, credentials: dict) -> dict:
        audio_input = {
            "channelId": _required(params, "channel_id"),
            "audioId": _required(params, "audio_id"),
        }
        payload = self._graphql(
            _Q_INSTAGRAM_AUDIO, {"input": audio_input}, "instagramAudio", credentials
        )
        return {"audio": _mutation(payload, "InstagramAudioSuccess").get("audio")}

    def _list_instagram_audio_catalog(self, params: dict, credentials: dict) -> dict:
        payload = self._graphql(
            _Q_INSTAGRAM_AUDIO_CATALOG,
            {"input": {"channelId": _required(params, "channel_id")}},
            "instagramAudioCatalog",
            credentials,
        )
        return _audio_catalog(payload)

    def _search_instagram_audio_catalog(self, params: dict, credentials: dict) -> dict:
        search_input = {
            "channelId": _required(params, "channel_id"),
            "query": _required(params, "query"),
        }
        payload = self._graphql(
            _Q_SEARCH_INSTAGRAM_AUDIO_CATALOG,
            {"input": search_input},
            "searchInstagramAudioCatalog",
            credentials,
        )
        return _audio_catalog(payload)

    def _search_instagram_audio(self, params: dict, credentials: dict) -> dict:
        search_input = {
            "channelId": _required(params, "channel_id"),
            "audioType": _required(params, "audio_type"),
            "query": _required(params, "query"),
        }
        payload = self._graphql(
            _Q_SEARCH_INSTAGRAM_AUDIO,
            {"input": search_input},
            "searchInstagramAudio",
            credentials,
        )
        result = _mutation(payload, "SearchInstagramAudioSuccess")
        return {"audio": result.get("audio") or []}

    def _list_trending_instagram_audio(self, params: dict, credentials: dict) -> dict:
        trending_input = {
            "channelId": _required(params, "channel_id"),
            "audioType": _required(params, "audio_type"),
        }
        payload = self._graphql(
            _Q_TRENDING_INSTAGRAM_AUDIO,
            {"input": trending_input},
            "trendingInstagramAudio",
            credentials,
        )
        result = _mutation(payload, "SearchInstagramAudioSuccess")
        return {"audio": result.get("audio") or []}

    # ── GraphQL transport ────────────────────────────────────────────

    def _graphql(
        self,
        query: str,
        variables: dict,
        root: str,
        credentials: dict,
        error_codes: Optional[dict] = None,
    ) -> Any:
        body = self.http.post(
            BUFFER_GRAPHQL_URL,
            json={"query": query, "variables": variables},
            headers=self._auth_headers(credentials),
        ).json()
        body = body if isinstance(body, dict) else {}
        data = body.get("data") or {}
        errors = body.get("errors") or []
        if errors and data.get(root) is None:
            raise _graphql_error(errors[0], error_codes or _GRAPHQL_ERROR_CODES)
        return data.get(root)

    # ── Configuration and posting limits ─────────────────────────────

    def _get_configuration(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "organization_id")
        data = self._graphql(
            _Q_CONFIGURATION,
            {"input": {"organizationId": org_id}},
            "configuration",
            credentials,
        )
        return {"channels": (data or {}).get("channels") or []}

    def _get_daily_posting_limits(self, params: dict, credentials: dict) -> dict:
        channel_ids = _required(params, "channel_ids")
        if not isinstance(channel_ids, list) or not channel_ids:
            raise ExecutionError(BAD_REQUEST, "channel_ids must be a non-empty list")
        query_input: dict[str, Any] = {"channelIds": channel_ids}
        if params.get("date"):
            query_input["date"] = params["date"]
        data = self._graphql(
            _Q_DAILY_POSTING_LIMITS,
            {"input": query_input},
            "dailyPostingLimits",
            credentials,
        )
        return {"limits": data or []}

    # ── Idea groups ──────────────────────────────────────────────────

    def _list_idea_groups(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "organization_id")
        data = self._graphql(
            _Q_IDEA_GROUPS,
            {"input": {"organizationId": org_id}},
            "ideaGroups",
            credentials,
        )
        return {"idea_groups": data or []}

    # ── Tag lookups and writes ───────────────────────────────────────

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        return {"tag": self._tag_lookup(_required(params, "tag_id"), credentials)}

    def _tag_lookup(self, tag_id: str, credentials: dict) -> Any:
        return self._graphql(
            _Q_TAG,
            {"input": {"id": tag_id}},
            "tag",
            credentials,
            _TAG_LOOKUP_ERROR_CODES,
        )

    def _create_tag(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "organization_id")
        tag = {"name": _required(params, "name"), "color": _required(params, "color")}
        payload = self._graphql(
            _M_CREATE_TAG,
            {"input": {"organizationId": org_id, "tag": tag}},
            "createTag",
            credentials,
        )
        return {"tag": _mutation(payload, "TagActionSuccess").get("tag")}

    def _update_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _required(params, "tag_id")
        tag = {"name": _required(params, "name"), "color": _required(params, "color")}
        payload = self._graphql(
            _M_UPDATE_TAG,
            {"input": {"id": tag_id, "tag": tag}},
            "updateTag",
            credentials,
        )
        return {"tag": _mutation(payload, "TagActionSuccess").get("tag")}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _required(params, "tag_id")
        payload = self._graphql(
            _M_DELETE_TAG, {"input": {"id": tag_id}}, "deleteTag", credentials
        )
        _mutation(payload, "DeleteTagActionSuccess")
        return {"ok": True, "tag_id": tag_id}

    # ── Snippets ─────────────────────────────────────────────────────

    def _list_snippets(self, params: dict, credentials: dict) -> dict:
        org_id = _required(params, "organization_id")
        variables: dict[str, Any] = {
            "input": {"organizationId": org_id},
            "first": _clamp(params.get("limit", 25), 1, 100),
        }
        if params.get("cursor"):
            variables["after"] = params["cursor"]
        data = self._graphql(_Q_SNIPPETS, variables, "snippets", credentials)
        return _connection(data, "snippets")

    def _create_snippet(self, params: dict, credentials: dict) -> dict:
        snippet_input = {
            "organizationId": _required(params, "organization_id"),
            "name": _required(params, "name"),
            "text": _required(params, "text"),
        }
        payload = self._graphql(
            _M_CREATE_SNIPPET, {"input": snippet_input}, "createSnippet", credentials
        )
        return {"snippet": _mutation(payload, "CreateSnippetSuccess").get("snippet")}

    def _update_snippet(self, params: dict, credentials: dict) -> dict:
        snippet_input = {
            "id": _required(params, "snippet_id"),
            "organizationId": _required(params, "organization_id"),
            "name": _required(params, "name"),
            "text": _required(params, "text"),
        }
        payload = self._graphql(
            _M_UPDATE_SNIPPET, {"input": snippet_input}, "updateSnippet", credentials
        )
        return {"snippet": _mutation(payload, "UpdateSnippetSuccess").get("snippet")}

    def _delete_snippet(self, params: dict, credentials: dict) -> dict:
        snippet_id = _required(params, "snippet_id")
        snippet_input = {
            "id": snippet_id,
            "organizationId": _required(params, "organization_id"),
        }
        payload = self._graphql(
            _M_DELETE_SNIPPET, {"input": snippet_input}, "deleteSnippet", credentials
        )
        _mutation(payload, "DeleteSnippetSuccess")
        return {"ok": True, "snippet_id": snippet_id}

    # ── Content items ────────────────────────────────────────────────

    def _get_content_item(self, params: dict, credentials: dict) -> dict:
        item_id = _required(params, "content_item_id")
        data = self._graphql(
            _Q_CONTENT_ITEM, {"input": {"id": item_id}}, "contentItem", credentials
        )
        return {"content_item": data}

    def _list_content_items(self, params: dict, credentials: dict) -> dict:
        query_input: dict[str, Any] = {
            "organizationId": _required(params, "organization_id")
        }
        filters: dict[str, Any] = {}
        if params.get("status"):
            filters["contentStatus"] = params["status"]
        if params.get("tag_ids"):
            filters["tags"] = {"in": params["tag_ids"]}
        if params.get("target_after") or params.get("target_before"):
            date_range = {}
            if params.get("target_after"):
                date_range["start"] = params["target_after"]
            if params.get("target_before"):
                date_range["end"] = params["target_before"]
            filters["targetDate"] = {"range": date_range}
        if filters:
            query_input["filter"] = filters
        if params.get("sort_by"):
            query_input["sort"] = [
                {
                    "field": params["sort_by"],
                    "direction": params.get("sort_direction", "desc"),
                }
            ]
        variables: dict[str, Any] = {
            "input": query_input,
            "first": _clamp(params.get("limit", 25), 1, 100),
        }
        if params.get("cursor"):
            variables["after"] = params["cursor"]
        data = self._graphql(_Q_CONTENT_ITEMS, variables, "contentItems", credentials)
        return _connection(data, "content_items")

    def _create_content_item(self, params: dict, credentials: dict) -> dict:
        item_input: dict[str, Any] = {
            "organizationId": _required(params, "organization_id"),
            "posts": _post_variants(params.get("posts")),
        }
        _copy_item_fields(params, item_input, ("title", "tag_ids", "target_date"))
        payload = self._graphql(
            _M_CREATE_CONTENT_ITEM,
            {"input": item_input},
            "createContentItem",
            credentials,
        )
        result = _mutation(payload, "CreateContentItemSuccess")
        return {"content_item": result.get("content")}

    def _create_content_item_draft(self, params: dict, credentials: dict) -> dict:
        item_input: dict[str, Any] = {
            "organizationId": _required(params, "organization_id"),
            "draft": _draft_content(params),
            "correlationId": params.get("correlation_id") or str(uuid.uuid4()),
        }
        _copy_item_fields(params, item_input, ("title", "tag_ids", "target_date"))
        payload = self._graphql(
            _M_CREATE_CONTENT_ITEM_DRAFT,
            {"input": item_input},
            "createContentItemDraft",
            credentials,
        )
        result = _mutation(payload, "CreateContentItemDraftSuccess")
        return {"content_item": result.get("contentItem")}

    def _update_content_item(self, params: dict, credentials: dict) -> dict:
        item_input: dict[str, Any] = {"id": _required(params, "content_item_id")}
        _copy_item_fields(params, item_input, ("title", "target_date"))
        if len(item_input) == 1:
            raise ExecutionError(
                BAD_REQUEST,
                "update_content_item requires at least one of: title, target_date",
            )
        payload = self._graphql(
            _M_UPDATE_CONTENT_ITEM,
            {"input": item_input},
            "updateContentItem",
            credentials,
        )
        result = _mutation(payload, "UpdateContentItemSuccess")
        return {"content_item": result.get("contentItem")}

    def _update_content_item_draft(self, params: dict, credentials: dict) -> dict:
        item_input: dict[str, Any] = {
            "id": _required(params, "content_item_id"),
            "draft": _draft_content(params),
        }
        _copy_item_fields(params, item_input, ("tag_ids", "target_date"))
        payload = self._graphql(
            _M_UPDATE_CONTENT_ITEM_DRAFT,
            {"input": item_input},
            "updateContentItemDraft",
            credentials,
        )
        result = _mutation(payload, "UpdateContentItemDraftSuccess")
        return {"content_item": result.get("contentItem")}

    def _promote_content_item_draft(self, params: dict, credentials: dict) -> dict:
        item_input: dict[str, Any] = {
            "id": _required(params, "content_item_id"),
            "posts": _post_variants(params.get("posts")),
        }
        _copy_item_fields(params, item_input, ("tag_ids",))
        payload = self._graphql(
            _M_PROMOTE_CONTENT_ITEM_DRAFT,
            {"input": item_input},
            "promoteContentItemDraftToPosts",
            credentials,
        )
        result = _mutation(payload, "PromoteContentItemDraftToPostsSuccess")
        return {"content_item": result.get("contentItem")}

    def _add_post_to_content_item(self, params: dict, credentials: dict) -> dict:
        item_input = {
            "id": _required(params, "content_item_id"),
            "postId": _required(params, "post_id"),
        }
        payload = self._graphql(
            _M_ADD_POST_TO_CONTENT_ITEM,
            {"input": item_input},
            "addPostToContentItem",
            credentials,
        )
        result = _mutation(payload, "AddPostToContentItemSuccess")
        return {"content_item": result.get("contentItem"), "post": result.get("post")}

    def _remove_post_from_content_item(self, params: dict, credentials: dict) -> dict:
        item_input = {
            "id": _required(params, "content_item_id"),
            "postId": _required(params, "post_id"),
        }
        payload = self._graphql(
            _M_REMOVE_POST_FROM_CONTENT_ITEM,
            {"input": item_input},
            "removePostFromContentItem",
            credentials,
        )
        result = _mutation(payload, "RemovePostFromContentItemSuccess")
        return {"content_item": result.get("contentItem"), "post": result.get("post")}

    def _delete_content_item(self, params: dict, credentials: dict) -> dict:
        item_id = _required(params, "content_item_id")
        payload = self._graphql(
            _M_DELETE_CONTENT_ITEM,
            {"input": {"id": item_id}},
            "deleteContentItem",
            credentials,
        )
        _mutation(payload, "EmptySuccess")
        return {"ok": True, "content_item_id": item_id}

    # ── Post templates ───────────────────────────────────────────────

    def _get_post_template(self, params: dict, credentials: dict) -> dict:
        template_id = _required(params, "template_id")
        data = self._graphql(
            _Q_POST_TEMPLATE,
            {"input": {"id": template_id}},
            "postTemplate",
            credentials,
        )
        if data is None:
            raise ExecutionError(NOT_FOUND, f"post template not found: {template_id}")
        return {"template": data}

    def _list_post_templates(self, params: dict, credentials: dict) -> dict:
        query_input: dict[str, Any] = {
            "organizationId": _required(params, "organization_id")
        }
        if params.get("visibility"):
            query_input["filter"] = {"visibility": params["visibility"]}
        variables: dict[str, Any] = {
            "input": query_input,
            "first": _clamp(params.get("limit", 25), 1, 100),
        }
        if params.get("cursor"):
            variables["after"] = params["cursor"]
        data = self._graphql(_Q_POST_TEMPLATES, variables, "postTemplates", credentials)
        return _connection(data, "templates")

    def _create_post_template(self, params: dict, credentials: dict) -> dict:
        template_input: dict[str, Any] = {
            "organizationId": _required(params, "organization_id"),
            "title": _required(params, "title"),
            "body": _required(params, "body"),
            "description": _required(params, "description"),
        }
        for src, dst in (("emoji", "emoji"), ("visibility", "visibility")):
            if params.get(src) is not None:
                template_input[dst] = params[src]
        payload = self._graphql(
            _M_CREATE_POST_TEMPLATE,
            {"input": template_input},
            "createPostTemplate",
            credentials,
        )
        result = _mutation(payload, "CreatePostTemplateSuccess")
        return {"template": result.get("postTemplate")}

    def _update_post_template(self, params: dict, credentials: dict) -> dict:
        template_input: dict[str, Any] = {"id": _required(params, "template_id")}
        for src in ("title", "body", "description", "emoji", "visibility"):
            if params.get(src) is not None:
                template_input[src] = params[src]
        if len(template_input) == 1:
            raise ExecutionError(
                BAD_REQUEST,
                "update_post_template requires at least one of: title, body, "
                "description, emoji, visibility",
            )
        payload = self._graphql(
            _M_UPDATE_POST_TEMPLATE,
            {"input": template_input},
            "updatePostTemplate",
            credentials,
        )
        result = _mutation(payload, "UpdatePostTemplateSuccess")
        return {"template": result.get("postTemplate")}

    def _delete_post_template(self, params: dict, credentials: dict) -> dict:
        template_id = _required(params, "template_id")
        payload = self._graphql(
            _M_DELETE_POST_TEMPLATE,
            {"input": {"id": template_id}},
            "deletePostTemplate",
            credentials,
        )
        _mutation(payload, "EmptySuccess")
        return {"ok": True, "template_id": template_id}


# ---- Module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value: Any, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


_GRAPHQL_ERROR_CODES = {
    "UNAUTHENTICATED": (INVALID_TOKEN, False),
    "UNAUTHORIZED": (INVALID_TOKEN, False),
    "FORBIDDEN": (BAD_REQUEST, False),
    "NOT_FOUND": (NOT_FOUND, False),
    "RATE_LIMIT_EXCEEDED": (RATE_LIMITED, True),
    "BAD_USER_INPUT": (BAD_REQUEST, False),
    "GRAPHQL_VALIDATION_FAILED": (BAD_REQUEST, False),
    "UNEXPECTED": (UPSTREAM_ERROR, True),
    "INTERNAL_SERVER_ERROR": (UPSTREAM_ERROR, True),
}


# The tag query answers UNAUTHORIZED for a tag in an organization the caller
# cannot read, which says nothing about the token.
_TAG_LOOKUP_ERROR_CODES = {
    **_GRAPHQL_ERROR_CODES,
    "UNAUTHORIZED": (NOT_FOUND, False),
}


def _graphql_error(error: Any, error_codes: dict) -> ExecutionError:
    error = error if isinstance(error, dict) else {}
    code = (error.get("extensions") or {}).get("code") or ""
    mapped, retryable = error_codes.get(code, (UPSTREAM_ERROR, False))
    message = error.get("message") or code or "graphql error"
    return ExecutionError(mapped, message, retryable=retryable)


def _mutation(payload: Any, success_type: str) -> dict:
    payload = payload if isinstance(payload, dict) else {}
    if payload.get("__typename") == success_type:
        return payload
    message = payload.get("message") or f"{success_type} not returned"
    details = []
    for err in payload.get("errors") or []:
        if isinstance(err, dict) and err.get("message"):
            channel = err.get("channelId")
            details.append(
                f"{channel}: {err['message']}" if channel else err["message"]
            )
    if details:
        message = f"{message} ({'; '.join(details)})"
    raise ExecutionError(BAD_REQUEST, message)


def _connection(conn: Any, key: str) -> dict:
    conn = conn if isinstance(conn, dict) else {}
    page = conn.get("pageInfo") or {}
    result: dict[str, Any] = {
        key: [
            edge.get("node")
            for edge in conn.get("edges") or []
            if isinstance(edge, dict)
        ],
        "cursor": page.get("endCursor") if page.get("hasNextPage") else None,
    }
    if "totalCount" in conn:
        result["total_count"] = conn["totalCount"]
    return result


def _copy_item_fields(params: dict, target: dict, names: tuple) -> None:
    mapping = {"title": "title", "tag_ids": "tagIds", "target_date": "targetDate"}
    for name in names:
        if name in params and params[name] is not None:
            target[mapping[name]] = params[name]


def _assets(items: Any) -> list:
    if items is None:
        return []
    if not isinstance(items, list):
        raise ExecutionError(BAD_REQUEST, "assets must be a list")
    assets = []
    for item in items:
        if not isinstance(item, dict):
            raise ExecutionError(BAD_REQUEST, "each asset must be an object")
        kind = item.get("type")
        url = _required(item, "url")
        if kind == "image":
            image: dict[str, Any] = {"url": url}
            if item.get("alt_text"):
                image["metadata"] = {"altText": item["alt_text"]}
            assets.append({"image": image})
        elif kind == "video":
            video: dict[str, Any] = {"url": url}
            if item.get("title"):
                video["metadata"] = {"title": item["title"]}
            assets.append({"video": video})
        elif kind == "document":
            assets.append(
                {
                    "document": {
                        "url": url,
                        "title": _required(item, "title"),
                        "thumbnailUrl": _required(item, "thumbnail_url"),
                    }
                }
            )
        else:
            raise ExecutionError(
                BAD_REQUEST, "asset type must be one of: image, video, document"
            )
    return assets


def _draft_content(params: dict) -> dict:
    text = params.get("text") or ""
    assets = _assets(params.get("assets"))
    if not text and not assets:
        raise ExecutionError(BAD_REQUEST, "a draft needs text or at least one asset")
    return {
        "text": text,
        "aiAssisted": bool(params.get("ai_assisted", False)),
        "assets": assets,
    }


def _post_variants(posts: Any) -> list:
    if not isinstance(posts, list) or not posts:
        raise ExecutionError(BAD_REQUEST, "posts must be a non-empty list")
    variants = []
    for post in posts:
        if not isinstance(post, dict):
            raise ExecutionError(BAD_REQUEST, "each post must be an object")
        mode = post.get("mode", "addToQueue")
        variant: dict[str, Any] = {
            "channelId": _required(post, "channel_id"),
            "mode": mode,
            "schedulingType": post.get("scheduling_type", "automatic"),
            "assets": _assets(post.get("assets")),
        }
        for src, dst in (
            ("text", "text"),
            ("due_at", "dueAt"),
            ("save_to_draft", "saveToDraft"),
            ("needs_approval", "needsApproval"),
            ("tag_ids", "tagIds"),
            ("ai_assisted", "aiAssisted"),
        ):
            if post.get(src) is not None:
                variant[dst] = post[src]
        if mode == "customScheduled" and "dueAt" not in variant:
            raise ExecutionError(BAD_REQUEST, "due_at is required for customScheduled")
        variants.append(variant)
    return variants


_TEXT_OVERRIDES = {
    "facebook": "facebook_text",
    "linkedin": "linkedin_text",
    "instagram": "instagram_text",
    "tiktok": "tiktok_text",
}

_LINK_CARD_SERVICES = {"bluesky", "facebook", "linkedin", "substack", "threads"}

_VIDEO_EXTENSIONS = (".mp4", ".mov", ".m4v", ".webm", ".avi")


def _is_gif(url: str) -> bool:
    return url.lower().split("?")[0].endswith(".gif")


def _media_assets(items: Any) -> list:
    if items is None:
        return []
    if not isinstance(items, list):
        raise ExecutionError(BAD_REQUEST, "media must be a list")
    assets = []
    for item in items:
        if not isinstance(item, dict):
            raise ExecutionError(BAD_REQUEST, "each media item must be an object")
        url = _required(item, "url")
        kind = item.get("type") or (
            "video"
            if url.lower().split("?")[0].endswith(_VIDEO_EXTENSIONS)
            else "image"
        )
        if kind == "video":
            assets.append({"video": {"url": url}})
        elif kind == "image":
            image: dict[str, Any] = {"url": url}
            if item.get("alt_text"):
                image["metadata"] = {"altText": item["alt_text"]}
            assets.append({"image": image})
        else:
            raise ExecutionError(BAD_REQUEST, "media type must be image or video")
    return assets


def _apply_link(
    post_input: dict, link: str, service: Optional[str], has_media: bool
) -> None:
    if service in _LINK_CARD_SERVICES and not has_media:
        service_metadata = post_input.setdefault("metadata", {}).setdefault(service, {})
        service_metadata["linkAttachment"] = {"url": link}
        if service == "facebook":
            service_metadata["type"] = "post"
        return
    text = post_input.get("text") or ""
    if link not in text:
        post_input["text"] = f"{text}\n\n{link}" if text else link


def _create_post_input(params: dict, channel_id: str, service: Optional[str]) -> dict:
    if params.get("mode"):
        mode = params["mode"]
    elif params.get("now"):
        mode = "shareNow"
    elif params.get("scheduled_at"):
        mode = "customScheduled"
    else:
        mode = "addToQueue"
    override = _TEXT_OVERRIDES.get(service or "")
    post_input: dict[str, Any] = {
        "channelId": channel_id,
        "mode": mode,
        "schedulingType": "automatic",
        "text": (override and params.get(override)) or params["text"],
        "assets": _media_assets(params.get("media")),
    }
    if params.get("scheduled_at"):
        post_input["dueAt"] = params["scheduled_at"]
    if mode == "customScheduled" and "dueAt" not in post_input:
        raise ExecutionError(
            BAD_REQUEST, "scheduled_at is required when mode is customScheduled"
        )
    for src, dst in (
        ("tags", "tagIds"),
        ("save_to_draft", "saveToDraft"),
        ("needs_approval", "needsApproval"),
    ):
        if params.get(src) is not None:
            post_input[dst] = params[src]
    if params.get("link"):
        _apply_link(post_input, params["link"], service, bool(post_input["assets"]))
    if service == "twitter" and params.get("twitter_thread"):
        thread = [{"text": post_input["text"], "assets": post_input["assets"]}]
        for item in params["twitter_thread"]:
            if not isinstance(item, dict):
                raise ExecutionError(BAD_REQUEST, "each thread item must be an object")
            thread.append(
                {
                    "text": _required(item, "text"),
                    "assets": _media_assets(item.get("media")),
                }
            )
        post_input.setdefault("metadata", {})["twitter"] = {"thread": thread}
    return post_input


def _audio_catalog(payload: Any) -> dict:
    result = _mutation(payload, "InstagramAudioCatalogSuccess")
    return {
        "audio": result.get("audio") or [],
        "failed_audio_types": result.get("failedAudioTypes") or [],
    }


# ---- GraphQL documents -----------------------------------------------------

_PAGE_INFO = "pageInfo { hasNextPage endCursor }"
_TAG_FIELDS = "id name color colorName isLocked"
_SNIPPET_FIELDS = "id name text"
_TEMPLATE_FIELDS = (
    "id title body description emoji organizationId visibility createdAt updatedAt"
)
_CONTENT_ITEM_FIELDS = (
    "id organizationId title targetDate createdAt allowedActions "
    "tags { id name color } "
    "body { __typename "
    "... on DraftContent { id text aiAssisted "
    "assets { type mimeType source thumbnail } } "
    "... on PostContent { posts { id channelId status dueAt text } } }"
)
_ERRORS = "errors { ... on MutationError { message } }"
_VARIANT_ERRORS = (
    "errors { ... on MutationError { message } "
    "... on CreateContentItemVariantInvalidInputError { channelId } "
    "... on CreateContentItemVariantLimitReachedError { channelId } "
    "... on CreateContentItemVariantNotFoundError { channelId } }"
)
_MUTATION_ERROR = "... on MutationError { message }"

_Q_CONFIGURATION = (
    "query Configuration($input: ConfigurationInput!) { "
    "configuration(input: $input) { channels { channelId service channelType "
    "authorizationStatus { feature status reason } } } }"
)
_Q_DAILY_POSTING_LIMITS = (
    "query DailyPostingLimits($input: DailyPostingLimitsInput!) { "
    "dailyPostingLimits(input: $input) "
    "{ channelId isAtLimit limit scheduled sent } }"
)
_Q_IDEA_GROUPS = (
    "query IdeaGroups($input: IdeaGroupsInput!) { "
    "ideaGroups(input: $input) { id name isLocked } }"
)
_Q_TAG = (
    "query Tag($input: TagByIdInput!) { tag(input: $input) { " + _TAG_FIELDS + " } }"
)
_M_CREATE_TAG = (
    "mutation CreateTag($input: CreateTagInput!) { createTag(input: $input) { "
    "__typename ... on TagActionSuccess { tag { "
    + _TAG_FIELDS
    + " } } "
    + _MUTATION_ERROR
    + " } }"
)
_M_UPDATE_TAG = (
    "mutation UpdateTag($input: UpdateTagInput!) { updateTag(input: $input) { "
    "__typename ... on TagActionSuccess { tag { "
    + _TAG_FIELDS
    + " } } "
    + _MUTATION_ERROR
    + " } }"
)
_M_DELETE_TAG = (
    "mutation DeleteTag($input: DeleteTagInput!) { deleteTag(input: $input) { "
    "__typename ... on DeleteTagActionSuccess { id } " + _MUTATION_ERROR + " } }"
)
_Q_SNIPPETS = (
    "query Snippets($input: SnippetsInput!, $first: Int, $after: String) { "
    "snippets(input: $input, first: $first, after: $after) { "
    "edges { node { " + _SNIPPET_FIELDS + " } } " + _PAGE_INFO + " } }"
)
_M_CREATE_SNIPPET = (
    "mutation CreateSnippet($input: CreateSnippetInput!) { "
    "createSnippet(input: $input) { __typename "
    "... on CreateSnippetSuccess { snippet { "
    + _SNIPPET_FIELDS
    + " } } "
    + _MUTATION_ERROR
    + " } }"
)
_M_UPDATE_SNIPPET = (
    "mutation UpdateSnippet($input: UpdateSnippetInput!) { "
    "updateSnippet(input: $input) { __typename "
    "... on UpdateSnippetSuccess { snippet { "
    + _SNIPPET_FIELDS
    + " } } "
    + _MUTATION_ERROR
    + " } }"
)
_M_DELETE_SNIPPET = (
    "mutation DeleteSnippet($input: DeleteSnippetInput!) { "
    "deleteSnippet(input: $input) { __typename "
    "... on DeleteSnippetSuccess { id } " + _MUTATION_ERROR + " } }"
)
_Q_CONTENT_ITEM = (
    "query ContentItem($input: ContentItemInput!) { contentItem(input: $input) { "
    + _CONTENT_ITEM_FIELDS
    + " } }"
)
_Q_CONTENT_ITEMS = (
    "query ContentItems($input: ContentItemsInput!, $first: Int, $after: String) { "
    "contentItems(input: $input, first: $first, after: $after) { totalCount "
    "edges { node { " + _CONTENT_ITEM_FIELDS + " } } " + _PAGE_INFO + " } }"
)
_M_CREATE_CONTENT_ITEM = (
    "mutation CreateContentItem($input: CreateContentItemInput!) { "
    "createContentItem(input: $input) { __typename "
    "... on CreateContentItemSuccess { content { " + _CONTENT_ITEM_FIELDS + " } } "
    "... on CreateContentItemFailure { message " + _VARIANT_ERRORS + " } } }"
)
_M_CREATE_CONTENT_ITEM_DRAFT = (
    "mutation CreateContentItemDraft($input: CreateContentItemDraftInput!) { "
    "createContentItemDraft(input: $input) { __typename "
    "... on CreateContentItemDraftSuccess { contentItem { "
    + _CONTENT_ITEM_FIELDS
    + " } } ... on CreateContentItemDraftFailure { message "
    + _ERRORS
    + " } } }"
)
_M_UPDATE_CONTENT_ITEM = (
    "mutation UpdateContentItem($input: UpdateContentItemInput!) { "
    "updateContentItem(input: $input) { __typename "
    "... on UpdateContentItemSuccess { contentItem { "
    + _CONTENT_ITEM_FIELDS
    + " } } ... on UpdateContentItemFailure { message "
    + _ERRORS
    + " } } }"
)
_M_UPDATE_CONTENT_ITEM_DRAFT = (
    "mutation UpdateContentItemDraft($input: UpdateContentItemDraftInput!) { "
    "updateContentItemDraft(input: $input) { __typename "
    "... on UpdateContentItemDraftSuccess { contentItem { "
    + _CONTENT_ITEM_FIELDS
    + " } } ... on UpdateContentItemDraftFailure { message "
    + _ERRORS
    + " } } }"
)
_M_PROMOTE_CONTENT_ITEM_DRAFT = (
    "mutation PromoteContentItemDraftToPosts("
    "$input: PromoteContentItemDraftToPostsInput!) { "
    "promoteContentItemDraftToPosts(input: $input) { __typename "
    "... on PromoteContentItemDraftToPostsSuccess { contentItem { "
    + _CONTENT_ITEM_FIELDS
    + " } } ... on PromoteContentItemDraftToPostsFailure { message "
    + _ERRORS
    + " } } }"
)
_M_ADD_POST_TO_CONTENT_ITEM = (
    "mutation AddPostToContentItem($input: AddPostToContentItemInput!) { "
    "addPostToContentItem(input: $input) { __typename "
    "... on AddPostToContentItemSuccess { contentItem { id title } "
    "post { id channelId contentItemId } } " + _MUTATION_ERROR + " } }"
)
_M_REMOVE_POST_FROM_CONTENT_ITEM = (
    "mutation RemovePostFromContentItem($input: RemovePostFromContentItemInput!) { "
    "removePostFromContentItem(input: $input) { __typename "
    "... on RemovePostFromContentItemSuccess { contentItem { id title } "
    "post { id channelId contentItemId } } " + _MUTATION_ERROR + " } }"
)
_M_DELETE_CONTENT_ITEM = (
    "mutation DeleteContentItem($input: DeleteContentItemInput!) { "
    "deleteContentItem(input: $input) { __typename "
    "... on DeleteContentItemFailure { message " + _ERRORS + " } } }"
)
_Q_POST_TEMPLATE = (
    "query PostTemplate($input: PostTemplateInput!) { postTemplate(input: $input) { "
    + _TEMPLATE_FIELDS
    + " } }"
)
_Q_POST_TEMPLATES = (
    "query PostTemplates($input: PostTemplatesInput!, $first: Int, $after: String) "
    "{ postTemplates(input: $input, first: $first, after: $after) { totalCount "
    "edges { node { " + _TEMPLATE_FIELDS + " } } " + _PAGE_INFO + " } }"
)
_M_CREATE_POST_TEMPLATE = (
    "mutation CreatePostTemplate($input: CreatePostTemplateInput!) { "
    "createPostTemplate(input: $input) { __typename "
    "... on CreatePostTemplateSuccess { postTemplate { "
    + _TEMPLATE_FIELDS
    + " } } "
    + _MUTATION_ERROR
    + " } }"
)
_M_UPDATE_POST_TEMPLATE = (
    "mutation UpdatePostTemplate($input: UpdatePostTemplateInput!) { "
    "updatePostTemplate(input: $input) { __typename "
    "... on UpdatePostTemplateSuccess { postTemplate { "
    + _TEMPLATE_FIELDS
    + " } } "
    + _MUTATION_ERROR
    + " } }"
)
_M_DELETE_POST_TEMPLATE = (
    "mutation DeletePostTemplate($input: DeletePostTemplateInput!) { "
    "deletePostTemplate(input: $input) { __typename " + _MUTATION_ERROR + " } }"
)
_ORGANIZATION_FIELDS = (
    "id name channelCount ownerEmail limits { channels members ideas ideaGroups "
    "tags scheduledPosts postTemplates }"
)
_CHANNEL_FIELDS = (
    "id name displayName service type descriptor avatar externalLink "
    "organizationId timezone isLocked isDisconnected isQueuePaused "
    "allowedActions postingSchedule { day times paused } createdAt updatedAt"
)
_POST_FIELDS = (
    "id channelId channelService status text dueAt sentAt createdAt updatedAt "
    "shareMode schedulingType isCustomScheduled sharedNow externalLink "
    "contentItemId ideaId via allowedActions tags { id name color } "
    "assets { type mimeType source thumbnail } error { message supportUrl }"
)
_IDEA_FIELDS = (
    "id organizationId groupId position createdAt updatedAt "
    "content { title text aiAssisted date services tags { id name color } "
    "media { id url alt type thumbnailUrl } }"
)
_AUDIO_FIELDS = (
    "id title type duration displayArtist creatorUsername coverArtworkUrl previewUrl"
)
_CHANNEL_REFRESH = "... on ChannelRefreshRequired { message channelIds }"
_POST_ACTION = (
    "__typename ... on PostActionSuccess { post { "
    + _POST_FIELDS
    + " } } ... on MutationError { message }"
)

_Q_ACCOUNT = (
    "query Account { account { id email name avatar timezone createdAt "
    "organizations { " + _ORGANIZATION_FIELDS + " } } }"
)
_Q_ORGANIZATIONS = (
    "query Organizations { account { organizations { " + _ORGANIZATION_FIELDS + " } } }"
)
_Q_CHANNELS = (
    "query Channels($input: ChannelsInput!) { channels(input: $input) { "
    + _CHANNEL_FIELDS
    + " } }"
)
_Q_CHANNEL = (
    "query Channel($input: ChannelInput!) { channel(input: $input) { "
    + _CHANNEL_FIELDS
    + " } }"
)
_Q_CHANNEL_SERVICE = (
    "query ChannelService($input: ChannelInput!) { channel(input: $input) { "
    "id service organizationId } }"
)
_Q_POSTING_SCHEDULE = (
    "query PostingSchedule($input: ChannelInput!) { channel(input: $input) { "
    "id timezone postingSchedule { day times paused } } }"
)
_Q_POSTS = (
    "query Posts($input: PostsInput!, $first: Int, $after: String) { "
    "posts(input: $input, first: $first, after: $after) { "
    "edges { node { " + _POST_FIELDS + " } } " + _PAGE_INFO + " } }"
)
_Q_POSTS_WITH_METRICS = (
    "query PostsWithMetrics($input: PostsInput!, $first: Int, $after: String) { "
    "posts(input: $input, first: $first, after: $after) { edges { node { "
    + _POST_FIELDS
    + " metrics { type name unit value } metricsUpdatedAt } } "
    + _PAGE_INFO
    + " } }"
)
_Q_POST = (
    "query Post($input: PostInput!) { post(input: $input) { " + _POST_FIELDS + " } }"
)
_Q_POST_SERVICE = (
    "query PostService($input: PostInput!) { post(input: $input) { "
    "id channelService text assets { type } } }"
)
_M_CREATE_POST = (
    "mutation CreatePost($input: CreatePostInput!) { createPost(input: $input) { "
    + _POST_ACTION
    + " } }"
)
_M_EDIT_POST = (
    "mutation EditPost($input: EditPostInput!) { editPost(input: $input) { "
    + _POST_ACTION
    + " } }"
)
_M_DELETE_POST = (
    "mutation DeletePost($input: DeletePostInput!) { deletePost(input: $input) { "
    "__typename ... on DeletePostSuccess { id } " + _MUTATION_ERROR + " } }"
)
_M_MOVE_POST_IN_QUEUE = (
    "mutation MovePostInQueue($input: MovePostInQueueInput!) { "
    "movePostInQueue(input: $input) { " + _POST_ACTION + " } }"
)
_Q_TAGS = (
    "query Tags($input: TagsInput!, $first: Int, $after: String) { "
    "tagsV2(input: $input, first: $first, after: $after) { totalCount "
    "edges { node { " + _TAG_FIELDS + " } } " + _PAGE_INFO + " } }"
)
_Q_IDEAS = (
    "query Ideas($input: IdeasInput!, $first: Int, $after: String) { "
    "ideas(input: $input, first: $first, after: $after) { "
    "edges { node { " + _IDEA_FIELDS + " } } " + _PAGE_INFO + " } }"
)
_M_CREATE_IDEA = (
    "mutation CreateIdea($input: CreateIdeaInput!) { createIdea(input: $input) { "
    "__typename ... on Idea { " + _IDEA_FIELDS + " } "
    "... on IdeaResponse { idea { " + _IDEA_FIELDS + " } } " + _MUTATION_ERROR + " } }"
)
_Q_INSTAGRAM_AUDIO = (
    "query InstagramAudio($input: InstagramAudioInput!) { "
    "instagramAudio(input: $input) { __typename "
    "... on InstagramAudioSuccess { audio { "
    + _AUDIO_FIELDS
    + " } } "
    + _CHANNEL_REFRESH
    + " } }"
)
_Q_INSTAGRAM_AUDIO_CATALOG = (
    "query InstagramAudioCatalog($input: InstagramAudioCatalogInput!) { "
    "instagramAudioCatalog(input: $input) { __typename "
    "... on InstagramAudioCatalogSuccess { audio { "
    + _AUDIO_FIELDS
    + " } failedAudioTypes } "
    + _CHANNEL_REFRESH
    + " } }"
)
_Q_SEARCH_INSTAGRAM_AUDIO_CATALOG = (
    "query SearchInstagramAudioCatalog($input: SearchInstagramAudioCatalogInput!) "
    "{ searchInstagramAudioCatalog(input: $input) { __typename "
    "... on InstagramAudioCatalogSuccess { audio { "
    + _AUDIO_FIELDS
    + " } failedAudioTypes } "
    + _CHANNEL_REFRESH
    + " } }"
)
_Q_SEARCH_INSTAGRAM_AUDIO = (
    "query SearchInstagramAudio($input: SearchInstagramAudioInput!) { "
    "searchInstagramAudio(input: $input) { __typename "
    "... on SearchInstagramAudioSuccess { audio { "
    + _AUDIO_FIELDS
    + " } } "
    + _CHANNEL_REFRESH
    + " } }"
)
_Q_TRENDING_INSTAGRAM_AUDIO = (
    "query TrendingInstagramAudio($input: TrendingInstagramAudioInput!) { "
    "trendingInstagramAudio(input: $input) { __typename "
    "... on SearchInstagramAudioSuccess { audio { "
    + _AUDIO_FIELDS
    + " } } "
    + _CHANNEL_REFRESH
    + " } }"
)
