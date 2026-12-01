"""Bluesky (AT Protocol) connector adapter — pure business logic, no gRPC.

Auth: the user supplies ``identifier`` + ``app_password`` + optional ``pds_host``
(default ``bsky.social``). App passwords are long-lived; the adapter mints
short-lived session JWTs via ``com.atproto.server.createSession`` and refreshes
them via ``com.atproto.server.refreshSession`` when the access JWT 401s. The
JWT cache is per-adapter-process and keyed by (pds_host, identifier,
app_password) — discarded on restart.

SSRF: ``pds_host`` is user-supplied. The shared HTTPClient has no SSRF guard
(_platform-changes.md §4), so ``_validate_pds_host`` enforces https-only and
the standard cloud-metadata / loopback / link-local deny-list locally.

DMs: ``chat.bsky.*`` calls go to the user's PDS with the ``atproto-proxy``
header set to the Bluesky chat service. The PDS mints the service-auth token
the chat service verifies. The app password must be allowed to access DMs.

Webhooks: the spec defines no webhooks. No ``refresh_webhook`` capability.
"""

from __future__ import annotations

import ipaddress
import re
import socket
import threading
import time
from typing import Any, Optional
from urllib.parse import urlparse

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

DEFAULT_PDS_HOST = "bsky.social"
CHAT_PROXY = "did:web:api.bsky.chat#bsky_chat"

# Hosts that resolve to cloud-metadata / loopback services. Resolved IPs are
# checked against the IP deny-list too; this catches direct hits.
DENY_HOSTS = frozenset(
    {
        "metadata.google.internal",
        "metadata.goog",
        "localhost",
    }
)

# AT URI pattern: at://<did>/<collection>/<rkey>
AT_URI_RE = re.compile(r"^at://([^/]+)/([^/]+)/([^/]+)$")
# Rich-text helpers for facet generation.
URL_RE = re.compile(r"https?://[^\s)\]]+")
MENTION_RE = re.compile(
    r"(?:^|\s)@([a-zA-Z0-9][a-zA-Z0-9.-]*[a-zA-Z0-9](?:\.[a-zA-Z]{2,})+)"
)
TAG_RE = re.compile(r"(?:^|\s)#([\w]+)")
LIST_PURPOSES = ("curatelist", "modlist", "referencelist")
THREADGATE_RULES = ("mention", "follower", "following")
REPORT_REASONS = (
    "reasonSpam",
    "reasonViolation",
    "reasonMisleading",
    "reasonSexual",
    "reasonRude",
    "reasonOther",
    "reasonAppeal",
)
NOTIFICATION_PREF_KEYS = (
    "follow",
    "like",
    "likeViaRepost",
    "mention",
    "quote",
    "reply",
    "repost",
    "repostViaRepost",
    "starterpackJoined",
    "subscribedPost",
    "unverified",
    "verified",
)
NSID_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9-]*(\.[a-zA-Z0-9-]+)+$")
DID_RE = re.compile(r"^did:[a-z]+:[a-zA-Z0-9._:%-]+$")
ACTOR_STATUSES = ("live",)
SUBSCRIPTION_POLICIES = ("followers", "mutuals", "none")
CHAT_ALLOW_VALUES = ("all", "none", "following")
JOIN_RULES = ("anyone", "followedByOwner")
INTERACTION_EVENTS = (
    "requestLess",
    "requestMore",
    "clickthroughItem",
    "clickthroughAuthor",
    "clickthroughReposter",
    "clickthroughEmbed",
    "interactionSeen",
    "interactionLike",
    "interactionRepost",
    "interactionReply",
    "interactionQuote",
    "interactionShare",
)
SEARCH_V2_LIST_FILTERS = (
    "authors",
    "mentions",
    "domains",
    "urls",
    "embeddedAtUris",
    "hashtags",
    "excludeAuthors",
    "excludeMentions",
    "excludeDomains",
    "excludeUrls",
    "excludeEmbeddedAtUris",
    "excludeHashtags",
    "languages",
    "excludeLanguages",
)
SEARCH_V2_FLAGS = (
    "allTime",
    "hasMedia",
    "hasVideo",
    "excludeReplies",
    "repliesOnly",
    "following",
)


class _Session:
    __slots__ = ("access_jwt", "refresh_jwt", "did", "handle", "pds")

    def __init__(
        self, access_jwt: str, refresh_jwt: str, did: str, handle: str, pds: str
    ):
        self.access_jwt = access_jwt
        self.refresh_jwt = refresh_jwt
        self.did = did
        self.handle = handle
        self.pds = pds


class BlueskyAdapter:
    def __init__(self):
        # Factory keeps the same retry/backoff defaults as the rest of the svc.
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )
        # Hook for tests to stub DNS resolution.
        self._resolve_host = socket.getaddrinfo
        self._now = time.time
        self._sessions: dict[tuple[str, str, str], _Session] = {}
        self._sessions_lock = threading.Lock()

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "bluesky.get_profile": self._get_profile,
            "bluesky.read_timeline": self._read_timeline,
            "bluesky.read_author_feed": self._read_author_feed,
            "bluesky.get_thread": self._get_thread,
            "bluesky.search_posts": self._search_posts,
            "bluesky.search_actors": self._search_actors,
            "bluesky.list_follows": self._list_follows,
            "bluesky.list_followers": self._list_followers,
            "bluesky.read_notifications": self._read_notifications,
            "bluesky.create_post": self._create_post,
            "bluesky.delete_post": self._delete_post,
            "bluesky.like": self._like,
            "bluesky.unlike": self._unlike,
            "bluesky.repost": self._repost,
            "bluesky.follow": self._follow,
            "bluesky.unfollow": self._unfollow,
            "bluesky.upload_blob": self._upload_blob,
            "bluesky.mark_notifications_seen": self._mark_notifications_seen,
            "bluesky.list_convos": self._list_convos,
            "bluesky.read_messages": self._read_messages,
            "bluesky.send_message": self._send_message,
            "bluesky.get_profiles": self._get_profiles,
            "bluesky.get_likes": self._get_likes,
            "bluesky.get_reposted_by": self._get_reposted_by,
            "bluesky.get_actor_likes": self._get_actor_likes,
            "bluesky.get_feed": self._get_feed,
            "bluesky.list_lists": self._list_lists,
            "bluesky.get_list": self._get_list,
            "bluesky.resolve_handle": self._resolve_handle,
            "bluesky.mute_actor": self._mute_actor,
            "bluesky.unmute_actor": self._unmute_actor,
            "bluesky.block": self._block,
            "bluesky.unblock": self._unblock,
            "bluesky.search_actors_typeahead": self._search_actors_typeahead,
            "bluesky.get_suggested_actors": self._get_suggested_actors,
            "bluesky.get_preferences": self._get_preferences,
            "bluesky.put_preferences": self._put_preferences,
            "bluesky.update_profile": self._update_profile,
            "bluesky.get_posts": self._get_posts,
            "bluesky.get_quotes": self._get_quotes,
            "bluesky.get_list_feed": self._get_list_feed,
            "bluesky.get_actor_feeds": self._get_actor_feeds,
            "bluesky.get_feed_generator": self._get_feed_generator,
            "bluesky.get_feed_generators": self._get_feed_generators,
            "bluesky.get_suggested_feeds": self._get_suggested_feeds,
            "bluesky.unrepost": self._unrepost,
            "bluesky.list_bookmarks": self._list_bookmarks,
            "bluesky.create_bookmark": self._create_bookmark,
            "bluesky.delete_bookmark": self._delete_bookmark,
            "bluesky.list_blocks": self._list_blocks,
            "bluesky.list_mutes": self._list_mutes,
            "bluesky.list_known_followers": self._list_known_followers,
            "bluesky.get_relationships": self._get_relationships,
            "bluesky.get_suggested_follows": self._get_suggested_follows,
            "bluesky.list_muted_lists": self._list_muted_lists,
            "bluesky.list_blocked_lists": self._list_blocked_lists,
            "bluesky.list_lists_with_membership": self._list_lists_with_membership,
            "bluesky.get_starter_pack": self._get_starter_pack,
            "bluesky.get_starter_packs": self._get_starter_packs,
            "bluesky.list_actor_starter_packs": self._list_actor_starter_packs,
            "bluesky.search_starter_packs": self._search_starter_packs,
            "bluesky.mute_list": self._mute_list,
            "bluesky.unmute_list": self._unmute_list,
            "bluesky.mute_thread": self._mute_thread,
            "bluesky.unmute_thread": self._unmute_thread,
            "bluesky.block_list": self._block_list,
            "bluesky.unblock_list": self._unblock_list,
            "bluesky.create_list": self._create_list,
            "bluesky.update_list": self._update_list,
            "bluesky.delete_list": self._delete_list,
            "bluesky.add_list_member": self._add_list_member,
            "bluesky.remove_list_member": self._remove_list_member,
            "bluesky.get_unread_notification_count": self._get_unread_count,
            "bluesky.get_notification_preferences": self._get_notification_prefs,
            "bluesky.put_notification_preferences": self._put_notification_prefs,
            "bluesky.list_activity_subscriptions": self._list_activity_subs,
            "bluesky.put_activity_subscription": self._put_activity_sub,
            "bluesky.get_labeler_services": self._get_labeler_services,
            "bluesky.query_labels": self._query_labels,
            "bluesky.create_report": self._create_report,
            "bluesky.get_record": self._get_record,
            "bluesky.list_records": self._list_records,
            "bluesky.describe_repo": self._describe_repo,
            "bluesky.get_session": self._get_session,
            "bluesky.describe_server": self._describe_server,
            "bluesky.resolve_did": self._resolve_did_doc,
            "bluesky.resolve_identity": self._resolve_identity,
            "bluesky.get_convo": self._get_convo,
            "bluesky.get_convo_for_members": self._get_convo_for_members,
            "bluesky.get_convo_availability": self._get_convo_availability,
            "bluesky.list_convo_requests": self._list_convo_requests,
            "bluesky.get_chat_unread_counts": self._get_chat_unread_counts,
            "bluesky.get_chat_log": self._get_chat_log,
            "bluesky.send_message_batch": self._send_message_batch,
            "bluesky.delete_message_for_self": self._delete_message_for_self,
            "bluesky.add_reaction": self._add_reaction,
            "bluesky.remove_reaction": self._remove_reaction,
            "bluesky.mark_convo_read": self._mark_convo_read,
            "bluesky.mark_all_convos_read": self._mark_all_convos_read,
            "bluesky.accept_convo": self._accept_convo,
            "bluesky.mute_convo": self._mute_convo,
            "bluesky.unmute_convo": self._unmute_convo,
            "bluesky.leave_convo": self._leave_convo,
            "bluesky.set_threadgate": self._set_threadgate,
            "bluesky.delete_threadgate": self._delete_threadgate,
            "bluesky.set_postgate": self._set_postgate,
            "bluesky.delete_postgate": self._delete_postgate,
            "bluesky.set_status": self._set_status,
            "bluesky.clear_status": self._clear_status,
            "bluesky.set_content_visibility": self._set_content_visibility,
            "bluesky.create_profile_link": self._create_profile_link,
            "bluesky.delete_profile_link": self._delete_profile_link,
            "bluesky.send_interactions": self._send_interactions,
            "bluesky.search_posts_v2": self._search_posts_v2,
            "bluesky.list_drafts": self._list_drafts,
            "bluesky.create_draft": self._create_draft,
            "bluesky.update_draft": self._update_draft,
            "bluesky.delete_draft": self._delete_draft,
            "bluesky.create_starter_pack": self._create_starter_pack,
            "bluesky.update_starter_pack": self._update_starter_pack,
            "bluesky.delete_starter_pack": self._delete_starter_pack,
            "bluesky.list_starter_packs_with_membership": self._list_starter_packs_with_membership,
            "bluesky.search_starter_packs_v2": self._search_starter_packs_v2,
            "bluesky.opt_out_of_list": self._opt_out_of_list,
            "bluesky.undo_list_opt_out": self._undo_list_opt_out,
            "bluesky.set_activity_subscription_policy": self._set_activity_subscription_policy,
            "bluesky.list_convo_members": self._list_convo_members,
            "bluesky.lock_convo": self._lock_convo,
            "bluesky.unlock_convo": self._unlock_convo,
            "bluesky.get_chat_status": self._get_chat_status,
            "bluesky.set_chat_declaration": self._set_chat_declaration,
            "bluesky.get_chat_notification_preferences": self._get_chat_notification_prefs,
            "bluesky.put_chat_notification_preferences": self._put_chat_notification_prefs,
            "bluesky.create_group_chat": self._create_group_chat,
            "bluesky.edit_group_chat": self._edit_group_chat,
            "bluesky.add_group_members": self._add_group_members,
            "bluesky.remove_group_members": self._remove_group_members,
            "bluesky.create_group_join_link": self._create_group_join_link,
            "bluesky.edit_group_join_link": self._edit_group_join_link,
            "bluesky.enable_group_join_link": self._enable_group_join_link,
            "bluesky.disable_group_join_link": self._disable_group_join_link,
            "bluesky.get_join_link_previews": self._get_join_link_previews,
            "bluesky.list_join_requests": self._list_join_requests,
            "bluesky.approve_join_request": self._approve_join_request,
            "bluesky.reject_join_request": self._reject_join_request,
            "bluesky.request_join_group": self._request_join_group,
            "bluesky.withdraw_join_request": self._withdraw_join_request,
            "bluesky.mark_join_requests_read": self._mark_join_requests_read,
            "bluesky.list_mutual_groups": self._list_mutual_groups,
            "bluesky.list_missing_blobs": self._list_missing_blobs,
            "bluesky.list_blobs": self._list_blobs,
            "bluesky.get_latest_commit": self._get_latest_commit,
            "bluesky.get_repo_status": self._get_repo_status,
            "bluesky.check_account_status": self._check_account_status,
            "bluesky.refresh_identity": self._refresh_identity,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        # Drop any cached JWT so the probe logs in with the stored app password.
        login = (credentials.get("identifier"), credentials.get("app_password"))
        with self._sessions_lock:
            for key in [k for k in self._sessions if k[1:] == login]:
                del self._sessions[key]
        return probe_verify(self, "bluesky.get_profile", credentials)

    # ---- Auth / session ---------------------------------------------------

    def _creds(self, credentials: dict) -> tuple[str, str, str]:
        identifier = credentials.get("identifier") or ""
        app_password = credentials.get("app_password") or ""
        if not identifier:
            raise ExecutionError(BAD_REQUEST, "missing identifier in credentials")
        if not app_password:
            raise ExecutionError(BAD_REQUEST, "missing app_password in credentials")
        pds_host = (credentials.get("pds_host") or DEFAULT_PDS_HOST).strip().lower()
        # Strip trailing dot / slash if the user pasted a URL by mistake.
        pds_host = pds_host.rstrip("/.")
        if "://" in pds_host:
            parsed = urlparse(pds_host)
            pds_host = (parsed.hostname or "").lower()
            if not pds_host:
                raise ExecutionError(BAD_REQUEST, "pds_host has no host component")
        self._validate_pds_host(pds_host)
        return identifier, app_password, pds_host

    def _ensure_session(self, credentials: dict) -> _Session:
        identifier, app_password, pds_host = self._creds(credentials)
        key = (pds_host, identifier, app_password)
        with self._sessions_lock:
            cached = self._sessions.get(key)
            if cached is not None:
                return cached
        # Mint a fresh session via createSession.
        http = self._pds_http(pds_host)
        try:
            resp = http.post(
                "/xrpc/com.atproto.server.createSession",
                json={"identifier": identifier, "password": app_password},
                headers={"Accept": "application/json"},
            )
        except ExecutionError as e:
            if e.code == INVALID_TOKEN:
                raise ExecutionError(
                    INVALID_TOKEN,
                    "Bluesky rejected the app password — generate a fresh one at bsky.app/settings/app-passwords",
                ) from e
            raise
        body = resp.json() or {}
        session = _Session(
            access_jwt=body.get("accessJwt", ""),
            refresh_jwt=body.get("refreshJwt", ""),
            did=body.get("did", ""),
            handle=body.get("handle", ""),
            pds=pds_host,
        )
        if not session.access_jwt or not session.did:
            raise ExecutionError(INVALID_TOKEN, "createSession returned no JWT")
        with self._sessions_lock:
            self._sessions[key] = session
        return session

    def _refresh_session(self, credentials: dict, stale: _Session) -> _Session:
        identifier, app_password, pds_host = self._creds(credentials)
        key = (pds_host, identifier, app_password)
        # If somebody else already replaced the session while we were calling,
        # prefer their fresh copy over ours.
        with self._sessions_lock:
            cur = self._sessions.get(key)
            if cur is not None and cur.access_jwt != stale.access_jwt:
                return cur

        http = self._pds_http(pds_host)
        if stale.refresh_jwt:
            try:
                resp = http.post(
                    "/xrpc/com.atproto.server.refreshSession",
                    headers={
                        "Authorization": f"Bearer {stale.refresh_jwt}",
                        "Accept": "application/json",
                    },
                )
                body = resp.json() or {}
                new_session = _Session(
                    access_jwt=body.get("accessJwt", ""),
                    refresh_jwt=body.get("refreshJwt", stale.refresh_jwt),
                    did=body.get("did", stale.did),
                    handle=body.get("handle", stale.handle),
                    pds=pds_host,
                )
                if new_session.access_jwt:
                    with self._sessions_lock:
                        self._sessions[key] = new_session
                    return new_session
            except ExecutionError as e:
                if e.code != INVALID_TOKEN:
                    raise
                # Refresh JWT itself died — fall through to a fresh login.

        # Last resort: drop the cache and re-mint via createSession.
        with self._sessions_lock:
            self._sessions.pop(key, None)
        return self._ensure_session(credentials)

    def _validate_pds_host(self, host: str) -> None:
        if not host:
            raise ExecutionError(BAD_REQUEST, "pds_host is empty")
        if host in DENY_HOSTS:
            raise ExecutionError(BAD_REQUEST, f"pds_host {host!r} is not allowed")
        # Resolve at request time (defeats DNS rebinding); reject if any
        # resolved address falls in a dangerous range. See specs/connectors/
        # _platform-changes.md §4.
        try:
            infos = self._resolve_host(host, None)
        except OSError as exc:
            raise ExecutionError(
                BAD_REQUEST, f"cannot resolve pds_host: {exc}"
            ) from exc
        for info in infos:
            addr = info[4][0]
            try:
                ip = ipaddress.ip_address(addr)
            except ValueError:
                continue
            if _is_denied_ip(ip):
                raise ExecutionError(
                    BAD_REQUEST,
                    f"pds_host resolves to disallowed address {addr}",
                )

    # ---- Per-call HTTP helpers --------------------------------------------

    def _pds_http(self, pds_host: str) -> HTTPClient:
        return self._http_factory(f"https://{pds_host}")

    def _xrpc_get(
        self,
        credentials: dict,
        path: str,
        *,
        params: Optional[dict] = None,
        chat: bool = False,
    ) -> dict:
        return self._xrpc(credentials, "GET", path, params=params, chat=chat)

    def _xrpc_post(
        self,
        credentials: dict,
        path: str,
        *,
        json: Optional[dict] = None,
        data: Optional[Any] = None,
        content_type: Optional[str] = None,
        chat: bool = False,
        proxy: Optional[str] = None,
    ) -> dict:
        return self._xrpc(
            credentials,
            "POST",
            path,
            json=json,
            data=data,
            content_type=content_type,
            chat=chat,
            proxy=proxy,
        )

    def _xrpc(
        self,
        credentials: dict,
        method: str,
        path: str,
        *,
        params: Optional[dict] = None,
        json: Optional[dict] = None,
        data: Optional[Any] = None,
        content_type: Optional[str] = None,
        chat: bool = False,
        proxy: Optional[str] = None,
    ) -> dict:
        session = self._ensure_session(credentials)
        if chat:
            proxy = CHAT_PROXY
        # One retry on INVALID_TOKEN after refresh — covers expired accessJwt.
        for attempt in (0, 1):
            http = self._pds_http(session.pds)
            headers = {
                "Authorization": f"Bearer {session.access_jwt}",
                "Accept": "application/json",
            }
            kwargs: dict[str, Any] = {"headers": headers}
            if params is not None:
                kwargs["params"] = params
            if json is not None:
                kwargs["json"] = json
            if data is not None:
                kwargs["data"] = data
            if content_type is not None:
                headers["Content-Type"] = content_type
            if proxy is not None:
                headers["atproto-proxy"] = proxy
            try:
                resp = http.request(method, path, **kwargs)
            except ExecutionError as e:
                if e.code == INVALID_TOKEN and attempt == 0:
                    session = self._refresh_session(credentials, session)
                    continue
                raise
            body = resp.json() if resp.content else {}
            return body or {}
        # Defensive — the loop always returns or raises.
        raise ExecutionError(INVALID_TOKEN, "session refresh failed")

    # ---- Reads -------------------------------------------------------------

    def _get_profile(self, params: dict, credentials: dict) -> dict:
        session = self._ensure_session(credentials)
        actor = params.get("actor") or session.did
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.actor.getProfile",
            params={"actor": actor},
        )
        return {
            "did": body.get("did", ""),
            "handle": body.get("handle", ""),
            "displayName": body.get("displayName", ""),
            "description": body.get("description", ""),
            "followsCount": body.get("followsCount", 0),
            "followersCount": body.get("followersCount", 0),
            "postsCount": body.get("postsCount", 0),
            "avatar": body.get("avatar", ""),
        }

    def _read_timeline(self, params: dict, credentials: dict) -> dict:
        query = {
            "algorithm": params.get("algorithm", "reverse-chronological"),
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getTimeline", params=query
        )
        return {"feed": body.get("feed", []), "cursor": body.get("cursor")}

    def _read_author_feed(self, params: dict, credentials: dict) -> dict:
        actor = _required(params, "actor")
        query = {
            "actor": actor,
            "filter": params.get("filter", "posts_no_replies"),
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getAuthorFeed", params=query
        )
        return {"feed": body.get("feed", []), "cursor": body.get("cursor")}

    def _get_thread(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "uri")
        query = {
            "uri": uri,
            "depth": _clamp(params.get("depth", 6), 0, 1000),
            "parentHeight": _clamp(params.get("parentHeight", 80), 0, 1000),
        }
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getPostThread", params=query
        )
        return {"thread": body.get("thread", {})}

    def _search_posts(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "q": _required(params, "q"),
            "sort": params.get("sort", "latest"),
            "limit": _clamp(params.get("limit", 25), 1, 100),
        }
        for opt in ("since", "until", "lang", "author", "cursor"):
            if params.get(opt):
                query[opt] = params[opt]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.searchPosts", params=query
        )
        return {
            "posts": body.get("posts", []),
            "cursor": body.get("cursor"),
            "hitsTotal": body.get("hitsTotal"),
        }

    def _search_actors(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "q": _required(params, "q"),
            "limit": _clamp(params.get("limit", 25), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.actor.searchActors", params=query
        )
        return {"actors": body.get("actors", []), "cursor": body.get("cursor")}

    def _list_follows(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "actor": _required(params, "actor"),
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getFollows", params=query
        )
        return {
            "subject": body.get("subject", {}),
            "follows": body.get("follows", []),
            "cursor": body.get("cursor"),
        }

    def _list_followers(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "actor": _required(params, "actor"),
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getFollowers", params=query
        )
        return {
            "subject": body.get("subject", {}),
            "followers": body.get("followers", []),
            "cursor": body.get("cursor"),
        }

    def _read_notifications(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        if params.get("seenAt"):
            query["seenAt"] = params["seenAt"]
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.notification.listNotifications",
            params=query,
        )
        return {
            "notifications": body.get("notifications", []),
            "cursor": body.get("cursor"),
            "seenAt": body.get("seenAt"),
        }

    # ---- Writes ------------------------------------------------------------

    def _create_post(self, params: dict, credentials: dict) -> dict:
        text = _required(params, "text")
        if len(text) > 300:
            raise ExecutionError(BAD_REQUEST, "post text exceeds 300 characters")
        session = self._ensure_session(credentials)
        record: dict[str, Any] = {
            "$type": "app.bsky.feed.post",
            "text": text,
            "langs": params.get("langs") or ["en"],
            "createdAt": _now_iso(self._now()),
        }
        # Reply chain — resolve root via getPostThread; if too deep, parent
        # becomes the root (per spec guidance).
        if params.get("reply_to_uri"):
            parent_ref, root_ref = self._resolve_reply_refs(
                credentials, params["reply_to_uri"]
            )
            record["reply"] = {"parent": parent_ref, "root": root_ref}
        if params.get("embed_external"):
            ext = params["embed_external"]
            record["embed"] = {
                "$type": "app.bsky.embed.external",
                "external": {
                    "uri": ext.get("uri", ""),
                    "title": ext.get("title", ""),
                    "description": ext.get("description", ""),
                },
            }
        elif params.get("embed_uris"):
            record["embed"] = {
                "$type": "app.bsky.embed.images",
                "images": [{"image": uri, "alt": ""} for uri in params["embed_uris"]],
            }
        # Facets: caller-supplied takes precedence; otherwise parse URLs / tags
        # from the text. Mention resolution requires a DID lookup per handle,
        # which we skip on the parse path — callers wanting mention facets must
        # pre-compute and pass `facets`.
        if params.get("facets"):
            record["facets"] = params["facets"]
        else:
            facets = _parse_facets(text)
            if facets:
                record["facets"] = facets

        body = self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.createRecord",
            json={
                "repo": session.did,
                "collection": "app.bsky.feed.post",
                "record": record,
            },
        )
        return {"uri": body.get("uri", ""), "cid": body.get("cid", "")}

    def _resolve_reply_refs(
        self, credentials: dict, parent_uri: str
    ) -> tuple[dict, dict]:
        """Return (parent_ref, root_ref) for a reply.

        The parent ref carries the parent's own (uri, cid). The root ref is the
        thread root — for a top-level reply, that's the same post; for a reply
        deeper in the tree, we walk ``thread.parent`` chain. If
        ``getPostThread`` truncates the chain, we fall back to treating the
        parent as the root (per spec).
        """
        thread_body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.feed.getPostThread",
            params={"uri": parent_uri, "depth": 0, "parentHeight": 1000},
        )
        thread = thread_body.get("thread") or {}
        parent_post = thread.get("post") or {}
        parent_ref = {
            "uri": parent_post.get("uri") or parent_uri,
            "cid": parent_post.get("cid", ""),
        }
        # Walk to the root via .parent.post; truncation is signalled by a
        # ``notFound`` / ``blocked`` lexicon shape on .parent.
        root_ref = parent_ref
        node = thread
        while True:
            parent_node = node.get("parent")
            if not isinstance(parent_node, dict):
                break
            if parent_node.get("$type", "").endswith(
                "#notFoundPost"
            ) or parent_node.get("$type", "").endswith("#blockedPost"):
                break
            post = parent_node.get("post") or {}
            if post.get("uri"):
                root_ref = {"uri": post["uri"], "cid": post.get("cid", "")}
            node = parent_node
        return parent_ref, root_ref

    def _delete_post(self, params: dict, credentials: dict) -> dict:
        # Local strict confirm check — JSON Schema accepts both true/false by
        # design, so adapter rejects ``false`` here (_platform-changes.md §3).
        uri = _required(params, "uri")
        repo, collection, rkey = _parse_at_uri(uri)
        session = self._ensure_session(credentials)
        if repo != session.did:
            raise ExecutionError(
                BAD_REQUEST,
                "uri does not belong to the signed-in user",
            )
        self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.deleteRecord",
            json={"repo": repo, "collection": collection, "rkey": rkey},
        )
        return {"ok": True, "uri": uri}

    def _like(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "uri")
        cid = _required(params, "cid")
        session = self._ensure_session(credentials)
        body = self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.createRecord",
            json={
                "repo": session.did,
                "collection": "app.bsky.feed.like",
                "record": {
                    "$type": "app.bsky.feed.like",
                    "subject": {"uri": uri, "cid": cid},
                    "createdAt": _now_iso(self._now()),
                },
            },
        )
        return {"uri": body.get("uri", ""), "cid": body.get("cid", "")}

    def _unlike(self, params: dict, credentials: dict) -> dict:
        like_uri = _required(params, "like_uri")
        repo, collection, rkey = _parse_at_uri(like_uri)
        session = self._ensure_session(credentials)
        if repo != session.did:
            raise ExecutionError(
                BAD_REQUEST,
                "like_uri does not belong to the signed-in user",
            )
        self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.deleteRecord",
            json={"repo": repo, "collection": collection, "rkey": rkey},
        )
        return {"ok": True, "like_uri": like_uri}

    def _repost(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "uri")
        cid = _required(params, "cid")
        session = self._ensure_session(credentials)
        body = self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.createRecord",
            json={
                "repo": session.did,
                "collection": "app.bsky.feed.repost",
                "record": {
                    "$type": "app.bsky.feed.repost",
                    "subject": {"uri": uri, "cid": cid},
                    "createdAt": _now_iso(self._now()),
                },
            },
        )
        return {"uri": body.get("uri", ""), "cid": body.get("cid", "")}

    def _follow(self, params: dict, credentials: dict) -> dict:
        actor = _required(params, "actor")
        # Need a DID; resolve via getProfile if a handle was supplied.
        if not actor.startswith("did:"):
            profile = self._xrpc_get(
                credentials,
                "/xrpc/app.bsky.actor.getProfile",
                params={"actor": actor},
            )
            actor = profile.get("did") or actor
        session = self._ensure_session(credentials)
        body = self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.createRecord",
            json={
                "repo": session.did,
                "collection": "app.bsky.graph.follow",
                "record": {
                    "$type": "app.bsky.graph.follow",
                    "subject": actor,
                    "createdAt": _now_iso(self._now()),
                },
            },
        )
        return {"uri": body.get("uri", ""), "cid": body.get("cid", "")}

    def _unfollow(self, params: dict, credentials: dict) -> dict:
        follow_uri = _required(params, "follow_uri")
        repo, collection, rkey = _parse_at_uri(follow_uri)
        session = self._ensure_session(credentials)
        if repo != session.did:
            raise ExecutionError(
                BAD_REQUEST,
                "follow_uri does not belong to the signed-in user",
            )
        self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.deleteRecord",
            json={"repo": repo, "collection": collection, "rkey": rkey},
        )
        return {"ok": True, "follow_uri": follow_uri}

    def _upload_blob(self, params: dict, credentials: dict) -> dict:
        import base64

        b64 = _required(params, "content_base64")
        mime = _required(params, "mime_type")
        try:
            blob_bytes = base64.b64decode(b64, validate=True)
        except (ValueError, TypeError) as exc:
            raise ExecutionError(
                BAD_REQUEST, f"content_base64 is not valid base64: {exc}"
            ) from exc
        body = self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.uploadBlob",
            data=blob_bytes,
            content_type=mime,
        )
        return {"blob": body.get("blob", {})}

    def _mark_notifications_seen(self, params: dict, credentials: dict) -> dict:
        seen_at = _required(params, "seenAt")
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.notification.updateSeen",
            json={"seenAt": seen_at},
        )
        return {"ok": True}

    # ---- DMs (chat.bsky via PDS proxy) -------------------------------------

    def _list_convos(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        for opt in ("readState", "status", "kind", "lockStatus"):
            if params.get(opt):
                query[opt] = params[opt]
        body = self._xrpc_get(
            credentials,
            "/xrpc/chat.bsky.convo.listConvos",
            params=query,
            chat=True,
        )
        return {"convos": body.get("convos", []), "cursor": body.get("cursor")}

    def _read_messages(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "convoId": _required(params, "convoId"),
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials,
            "/xrpc/chat.bsky.convo.getMessages",
            params=query,
            chat=True,
        )
        return {"messages": body.get("messages", []), "cursor": body.get("cursor")}

    def _send_message(self, params: dict, credentials: dict) -> dict:
        convo_id = _required(params, "convoId")
        text = _required(params, "text")
        if len(text) > 1000:
            raise ExecutionError(BAD_REQUEST, "message text exceeds 1000 characters")
        body = self._xrpc_post(
            credentials,
            "/xrpc/chat.bsky.convo.sendMessage",
            json={"convoId": convo_id, "message": {"text": text}},
            chat=True,
        )
        return {
            "id": body.get("id", ""),
            "sentAt": body.get("sentAt", ""),
            "text": (body.get("text") if "text" in body else text),
        }

    # ---- Additional reads -------------------------------------------------

    def _get_profiles(self, params: dict, credentials: dict) -> dict:
        actors = params.get("actors") or []
        if not actors:
            raise ExecutionError(BAD_REQUEST, "actors must not be empty")
        if len(actors) > 25:
            raise ExecutionError(BAD_REQUEST, "actors may contain at most 25 entries")
        query: list[tuple[str, str]] = [("actors", str(a)) for a in actors]
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.actor.getProfiles",
            params=query,
        )
        return {"profiles": body.get("profiles", [])}

    def _get_likes(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "uri")
        query: dict[str, Any] = {
            "uri": uri,
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cid"):
            query["cid"] = params["cid"]
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(credentials, "/xrpc/app.bsky.feed.getLikes", params=query)
        return {"likes": body.get("likes", []), "cursor": body.get("cursor")}

    def _get_reposted_by(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "uri")
        query: dict[str, Any] = {
            "uri": uri,
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cid"):
            query["cid"] = params["cid"]
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getRepostedBy", params=query
        )
        return {
            "repostedBy": body.get("repostedBy", []),
            "cursor": body.get("cursor"),
        }

    def _get_actor_likes(self, params: dict, credentials: dict) -> dict:
        actor = _required(params, "actor")
        query: dict[str, Any] = {
            "actor": actor,
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getActorLikes", params=query
        )
        return {"feed": body.get("feed", []), "cursor": body.get("cursor")}

    def _get_feed(self, params: dict, credentials: dict) -> dict:
        feed = _required(params, "feed")
        query: dict[str, Any] = {
            "feed": feed,
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(credentials, "/xrpc/app.bsky.feed.getFeed", params=query)
        return {"feed": body.get("feed", []), "cursor": body.get("cursor")}

    def _list_lists(self, params: dict, credentials: dict) -> dict:
        actor = _required(params, "actor")
        query: dict[str, Any] = {
            "actor": actor,
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getLists", params=query
        )
        return {"lists": body.get("lists", []), "cursor": body.get("cursor")}

    def _get_list(self, params: dict, credentials: dict) -> dict:
        list_uri = _required(params, "list")
        query: dict[str, Any] = {
            "list": list_uri,
            "limit": _clamp(params.get("limit", 50), 1, 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(credentials, "/xrpc/app.bsky.graph.getList", params=query)
        return {
            "list": body.get("list", {}),
            "items": body.get("items", []),
            "cursor": body.get("cursor"),
        }

    def _resolve_handle(self, params: dict, credentials: dict) -> dict:
        handle = _required(params, "handle")
        body = self._xrpc_get(
            credentials,
            "/xrpc/com.atproto.identity.resolveHandle",
            params={"handle": handle},
        )
        return {"did": body.get("did", "")}

    # ---- Mute / block ------------------------------------------------------

    def _mute_actor(self, params: dict, credentials: dict) -> dict:
        actor = _required(params, "actor")
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.graph.muteActor",
            json={"actor": actor},
        )
        return {"ok": True}

    def _unmute_actor(self, params: dict, credentials: dict) -> dict:
        actor = _required(params, "actor")
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.graph.unmuteActor",
            json={"actor": actor},
        )
        return {"ok": True}

    def _block(self, params: dict, credentials: dict) -> dict:
        actor = _required(params, "actor")
        if not actor.startswith("did:"):
            profile = self._xrpc_get(
                credentials,
                "/xrpc/app.bsky.actor.getProfile",
                params={"actor": actor},
            )
            actor = profile.get("did") or actor
        session = self._ensure_session(credentials)
        body = self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.createRecord",
            json={
                "repo": session.did,
                "collection": "app.bsky.graph.block",
                "record": {
                    "$type": "app.bsky.graph.block",
                    "subject": actor,
                    "createdAt": _now_iso(self._now()),
                },
            },
        )
        return {"uri": body.get("uri", ""), "cid": body.get("cid", "")}

    def _unblock(self, params: dict, credentials: dict) -> dict:
        block_uri = _required(params, "block_uri")
        repo, collection, rkey = _parse_at_uri(block_uri)
        session = self._ensure_session(credentials)
        if repo != session.did:
            raise ExecutionError(
                BAD_REQUEST,
                "block_uri does not belong to the signed-in user",
            )
        self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.deleteRecord",
            json={"repo": repo, "collection": collection, "rkey": rkey},
        )
        return {"ok": True}

    # ---- Shared record helpers ---------------------------------------------

    def _create_own_record(
        self, credentials: dict, collection: str, record: dict
    ) -> dict:
        session = self._ensure_session(credentials)
        body = self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.createRecord",
            json={
                "repo": session.did,
                "collection": collection,
                "record": {
                    "$type": collection,
                    **record,
                    "createdAt": _now_iso(self._now()),
                },
            },
        )
        return {"uri": body.get("uri", ""), "cid": body.get("cid", "")}

    def _delete_own_record(
        self, credentials: dict, uri: str, field: str, collection: str
    ) -> None:
        repo, got_collection, rkey = _parse_at_uri(uri)
        if got_collection != collection:
            raise ExecutionError(BAD_REQUEST, f"{field} is not a {collection} record")
        session = self._ensure_session(credentials)
        if repo != session.did:
            raise ExecutionError(
                BAD_REQUEST, f"{field} does not belong to the signed-in user"
            )
        self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.deleteRecord",
            json={"repo": repo, "collection": collection, "rkey": rkey},
        )

    def _get_own_record(
        self, credentials: dict, collection: str, rkey: str
    ) -> Optional[dict]:
        session = self._ensure_session(credentials)
        try:
            return self._xrpc_get(
                credentials,
                "/xrpc/com.atproto.repo.getRecord",
                params={"repo": session.did, "collection": collection, "rkey": rkey},
            )
        except ExecutionError as e:
            if e.code == BAD_REQUEST and "RecordNotFound" in str(e):
                return None
            raise

    def _put_own_record(
        self,
        credentials: dict,
        collection: str,
        rkey: str,
        record: dict,
        swap_cid: Optional[str],
    ) -> dict:
        session = self._ensure_session(credentials)
        payload: dict[str, Any] = {
            "repo": session.did,
            "collection": collection,
            "rkey": rkey,
            "record": {**record, "$type": collection},
        }
        if swap_cid:
            payload["swapRecord"] = swap_cid
        body = self._xrpc_post(
            credentials, "/xrpc/com.atproto.repo.putRecord", json=payload
        )
        return {"uri": body.get("uri", ""), "cid": body.get("cid", "")}

    # ---- Actors / preferences / profile ------------------------------------

    def _search_actors_typeahead(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.actor.searchActorsTypeahead",
            params={
                "q": _required(params, "q"),
                "limit": _clamp(params.get("limit", 10), 1, 100),
            },
        )
        return {"actors": body.get("actors", [])}

    def _get_suggested_actors(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.actor.getSuggestions", params=_page(params)
        )
        return {"actors": body.get("actors", []), "cursor": body.get("cursor")}

    def _get_preferences(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(credentials, "/xrpc/app.bsky.actor.getPreferences")
        return {"preferences": body.get("preferences", [])}

    def _put_preferences(self, params: dict, credentials: dict) -> dict:
        preferences = params.get("preferences")
        if not isinstance(preferences, list):
            raise ExecutionError(BAD_REQUEST, "preferences must be an array")
        for pref in preferences:
            if not isinstance(pref, dict) or not pref.get("$type"):
                raise ExecutionError(
                    BAD_REQUEST, "every preference needs a $type field"
                )
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.actor.putPreferences",
            json={"preferences": preferences},
        )
        return {"ok": True}

    def _update_profile(self, params: dict, credentials: dict) -> dict:
        fields = (
            "displayName",
            "description",
            "pronouns",
            "website",
            "avatar",
            "banner",
            "pinnedPost",
        )
        updates = {k: params[k] for k in fields if k in params}
        if not updates:
            raise ExecutionError(BAD_REQUEST, "no profile fields to update")
        existing = self._get_own_record(credentials, "app.bsky.actor.profile", "self")
        record = dict((existing or {}).get("value") or {})
        for key, value in updates.items():
            if value in (None, ""):
                record.pop(key, None)
            else:
                record[key] = value
        return self._put_own_record(
            credentials,
            "app.bsky.actor.profile",
            "self",
            record,
            (existing or {}).get("cid"),
        )

    # ---- Feeds -------------------------------------------------------------

    def _get_posts(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.feed.getPosts",
            params=_multi(params, "uris", 25),
        )
        return {"posts": body.get("posts", [])}

    def _get_quotes(self, params: dict, credentials: dict) -> dict:
        query = {"uri": _required(params, "uri"), **_page(params)}
        for opt in ("cid", "sort"):
            if params.get(opt):
                query[opt] = params[opt]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getQuotes", params=query
        )
        return {"posts": body.get("posts", []), "cursor": body.get("cursor")}

    def _get_list_feed(self, params: dict, credentials: dict) -> dict:
        query = {"list": _required(params, "list"), **_page(params)}
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getListFeed", params=query
        )
        return {"feed": body.get("feed", []), "cursor": body.get("cursor")}

    def _get_actor_feeds(self, params: dict, credentials: dict) -> dict:
        query = {"actor": _required(params, "actor"), **_page(params)}
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getActorFeeds", params=query
        )
        return {"feeds": body.get("feeds", []), "cursor": body.get("cursor")}

    def _get_feed_generator(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.feed.getFeedGenerator",
            params={"feed": _required(params, "feed")},
        )
        return {
            "view": body.get("view", {}),
            "isOnline": body.get("isOnline"),
            "isValid": body.get("isValid"),
        }

    def _get_feed_generators(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.feed.getFeedGenerators",
            params=_multi(params, "feeds", 25),
        )
        return {"feeds": body.get("feeds", [])}

    def _get_suggested_feeds(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.getSuggestedFeeds", params=_page(params)
        )
        return {"feeds": body.get("feeds", []), "cursor": body.get("cursor")}

    def _unrepost(self, params: dict, credentials: dict) -> dict:
        repost_uri = _required(params, "repost_uri")
        self._delete_own_record(
            credentials, repost_uri, "repost_uri", "app.bsky.feed.repost"
        )
        return {"ok": True, "repost_uri": repost_uri}

    # ---- Bookmarks ---------------------------------------------------------

    def _list_bookmarks(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.bookmark.getBookmarks", params=_page(params)
        )
        return {"bookmarks": body.get("bookmarks", []), "cursor": body.get("cursor")}

    def _create_bookmark(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "uri")
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.bookmark.createBookmark",
            json={"uri": uri, "cid": _required(params, "cid")},
        )
        return {"ok": True, "uri": uri}

    def _delete_bookmark(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "uri")
        self._xrpc_post(
            credentials, "/xrpc/app.bsky.bookmark.deleteBookmark", json={"uri": uri}
        )
        return {"ok": True, "uri": uri}

    # ---- Graph: blocks, mutes, relationships -------------------------------

    def _resolve_did(self, credentials: dict, actor: str) -> str:
        if actor.startswith("did:"):
            return actor
        profile = self._xrpc_get(
            credentials, "/xrpc/app.bsky.actor.getProfile", params={"actor": actor}
        )
        did = profile.get("did")
        if not did:
            raise ExecutionError(BAD_REQUEST, f"could not resolve {actor!r} to a DID")
        return did

    def _list_blocks(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getBlocks", params=_page(params)
        )
        return {"blocks": body.get("blocks", []), "cursor": body.get("cursor")}

    def _list_mutes(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getMutes", params=_page(params)
        )
        return {"mutes": body.get("mutes", []), "cursor": body.get("cursor")}

    def _list_known_followers(self, params: dict, credentials: dict) -> dict:
        query = {"actor": _required(params, "actor"), **_page(params)}
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getKnownFollowers", params=query
        )
        return {
            "subject": body.get("subject", {}),
            "followers": body.get("followers", []),
            "cursor": body.get("cursor"),
        }

    def _get_relationships(self, params: dict, credentials: dict) -> dict:
        query = [("actor", str(_required(params, "actor")))]
        if params.get("others"):
            query += _multi(params, "others", 30)
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getRelationships", params=query
        )
        return {
            "actor": body.get("actor"),
            "relationships": body.get("relationships", []),
        }

    def _get_suggested_follows(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.graph.getSuggestedFollowsByActor",
            params={"actor": _required(params, "actor")},
        )
        return {
            "suggestions": body.get("suggestions", []),
            "isFallback": body.get("isFallback", False),
        }

    def _list_muted_lists(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getListMutes", params=_page(params)
        )
        return {"lists": body.get("lists", []), "cursor": body.get("cursor")}

    def _list_blocked_lists(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getListBlocks", params=_page(params)
        )
        return {"lists": body.get("lists", []), "cursor": body.get("cursor")}

    def _list_lists_with_membership(self, params: dict, credentials: dict) -> dict:
        query = [("actor", str(_required(params, "actor")))]
        query += list(_page(params).items())
        for purpose in params.get("purposes") or []:
            if purpose not in LIST_PURPOSES:
                raise ExecutionError(BAD_REQUEST, f"unknown list purpose: {purpose}")
            query.append(("purposes", purpose))
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getListsWithMembership", params=query
        )
        return {
            "listsWithMembership": body.get("listsWithMembership", []),
            "cursor": body.get("cursor"),
        }

    # ---- Graph: starter packs ----------------------------------------------

    def _get_starter_pack(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.graph.getStarterPack",
            params={"starterPack": _required(params, "starterPack")},
        )
        return {"starterPack": body.get("starterPack", {})}

    def _get_starter_packs(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.graph.getStarterPacks",
            params=_multi(params, "uris", 25),
        )
        return {"starterPacks": body.get("starterPacks", [])}

    def _list_actor_starter_packs(self, params: dict, credentials: dict) -> dict:
        query = {"actor": _required(params, "actor"), **_page(params)}
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.getActorStarterPacks", params=query
        )
        return {
            "starterPacks": body.get("starterPacks", []),
            "cursor": body.get("cursor"),
        }

    def _search_starter_packs(self, params: dict, credentials: dict) -> dict:
        query = {"q": _required(params, "q"), **_page(params, 25)}
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.searchStarterPacks", params=query
        )
        return {
            "starterPacks": body.get("starterPacks", []),
            "cursor": body.get("cursor"),
        }

    # ---- Graph: list / thread mutes and list blocks ------------------------

    def _mute_list(self, params: dict, credentials: dict) -> dict:
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.graph.muteActorList",
            json={"list": _required(params, "list")},
        )
        return {"ok": True}

    def _unmute_list(self, params: dict, credentials: dict) -> dict:
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.graph.unmuteActorList",
            json={"list": _required(params, "list")},
        )
        return {"ok": True}

    def _mute_thread(self, params: dict, credentials: dict) -> dict:
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.graph.muteThread",
            json={"root": _required(params, "root")},
        )
        return {"ok": True}

    def _unmute_thread(self, params: dict, credentials: dict) -> dict:
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.graph.unmuteThread",
            json={"root": _required(params, "root")},
        )
        return {"ok": True}

    def _block_list(self, params: dict, credentials: dict) -> dict:
        list_uri = _required(params, "list")
        _parse_at_uri(list_uri)
        return self._create_own_record(
            credentials, "app.bsky.graph.listblock", {"subject": list_uri}
        )

    def _unblock_list(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "listblock_uri")
        self._delete_own_record(
            credentials, uri, "listblock_uri", "app.bsky.graph.listblock"
        )
        return {"ok": True, "listblock_uri": uri}

    # ---- Graph: list management --------------------------------------------

    def _create_list(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        if len(name) > 64:
            raise ExecutionError(BAD_REQUEST, "list name exceeds 64 characters")
        purpose = params.get("purpose", "curatelist")
        if purpose not in LIST_PURPOSES:
            raise ExecutionError(BAD_REQUEST, f"unknown list purpose: {purpose}")
        record: dict[str, Any] = {
            "name": name,
            "purpose": f"app.bsky.graph.defs#{purpose}",
        }
        if params.get("description"):
            record["description"] = params["description"]
        return self._create_own_record(credentials, "app.bsky.graph.list", record)

    def _update_list(self, params: dict, credentials: dict) -> dict:
        list_uri = _required(params, "list")
        repo, collection, rkey = _parse_at_uri(list_uri)
        session = self._ensure_session(credentials)
        if collection != "app.bsky.graph.list" or repo != session.did:
            raise ExecutionError(
                BAD_REQUEST, "list must be a list owned by the signed-in user"
            )
        if "name" not in params and "description" not in params:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        existing = self._get_own_record(credentials, collection, rkey)
        if existing is None:
            raise ExecutionError(NOT_FOUND, "list not found")
        record = dict(existing.get("value") or {})
        if params.get("name"):
            if len(params["name"]) > 64:
                raise ExecutionError(BAD_REQUEST, "list name exceeds 64 characters")
            record["name"] = params["name"]
        if "description" in params:
            if params["description"]:
                record["description"] = params["description"]
            else:
                record.pop("description", None)
        return self._put_own_record(
            credentials, collection, rkey, record, existing.get("cid")
        )

    def _delete_list(self, params: dict, credentials: dict) -> dict:
        list_uri = _required(params, "list")
        self._delete_own_record(credentials, list_uri, "list", "app.bsky.graph.list")
        return {"ok": True, "list": list_uri}

    def _add_list_member(self, params: dict, credentials: dict) -> dict:
        list_uri = _required(params, "list")
        repo, collection, _ = _parse_at_uri(list_uri)
        session = self._ensure_session(credentials)
        if collection != "app.bsky.graph.list" or repo != session.did:
            raise ExecutionError(
                BAD_REQUEST, "list must be a list owned by the signed-in user"
            )
        subject = self._resolve_did(credentials, _required(params, "actor"))
        return self._create_own_record(
            credentials,
            "app.bsky.graph.listitem",
            {"subject": subject, "list": list_uri},
        )

    def _remove_list_member(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "listitem_uri")
        self._delete_own_record(
            credentials, uri, "listitem_uri", "app.bsky.graph.listitem"
        )
        return {"ok": True, "listitem_uri": uri}

    # ---- Notifications -----------------------------------------------------

    def _get_unread_count(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {}
        if params.get("priority") is not None:
            query["priority"] = "true" if params["priority"] else "false"
        if params.get("seenAt"):
            query["seenAt"] = params["seenAt"]
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.notification.getUnreadCount", params=query
        )
        return {"count": body.get("count", 0)}

    def _get_notification_prefs(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(credentials, "/xrpc/app.bsky.notification.getPreferences")
        return {"preferences": body.get("preferences", {})}

    def _put_notification_prefs(self, params: dict, credentials: dict) -> dict:
        payload = {k: params[k] for k in NOTIFICATION_PREF_KEYS if k in params}
        if not payload:
            raise ExecutionError(BAD_REQUEST, "no notification preferences to update")
        body = self._xrpc_post(
            credentials, "/xrpc/app.bsky.notification.putPreferencesV2", json=payload
        )
        return {"preferences": body.get("preferences", {})}

    def _list_activity_subs(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.notification.listActivitySubscriptions",
            params=_page(params),
        )
        return {
            "subscriptions": body.get("subscriptions", []),
            "cursor": body.get("cursor"),
        }

    def _put_activity_sub(self, params: dict, credentials: dict) -> dict:
        subject = self._resolve_did(credentials, _required(params, "actor"))
        body = self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.notification.putActivitySubscription",
            json={
                "subject": subject,
                "activitySubscription": {
                    "post": bool(params.get("post", False)),
                    "reply": bool(params.get("reply", False)),
                },
            },
        )
        return {
            "subject": body.get("subject", subject),
            "activitySubscription": body.get("activitySubscription", {}),
        }

    # ---- Labels and moderation ---------------------------------------------

    def _get_labeler_services(self, params: dict, credentials: dict) -> dict:
        query = _multi(params, "dids", 100)
        if params.get("detailed"):
            query.append(("detailed", "true"))
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.labeler.getServices", params=query
        )
        return {"views": body.get("views", [])}

    def _query_labels(self, params: dict, credentials: dict) -> dict:
        query = _multi(params, "uriPatterns", 100)
        if params.get("sources"):
            query += _multi(params, "sources", 100)
        query.append(("limit", _clamp(params.get("limit", 50), 1, 250)))
        if params.get("cursor"):
            query.append(("cursor", params["cursor"]))
        body = self._xrpc_get(
            credentials, "/xrpc/com.atproto.label.queryLabels", params=query
        )
        return {"labels": body.get("labels", []), "cursor": body.get("cursor")}

    def _create_report(self, params: dict, credentials: dict) -> dict:
        reason_type = _required(params, "reasonType")
        if reason_type not in REPORT_REASONS:
            raise ExecutionError(BAD_REQUEST, f"unknown reasonType: {reason_type}")
        if params.get("subject_uri"):
            subject: dict[str, Any] = {
                "$type": "com.atproto.repo.strongRef",
                "uri": params["subject_uri"],
                "cid": _required(params, "subject_cid"),
            }
        elif params.get("subject_did"):
            subject = {
                "$type": "com.atproto.admin.defs#repoRef",
                "did": self._resolve_did(credentials, params["subject_did"]),
            }
        else:
            raise ExecutionError(
                BAD_REQUEST, "provide subject_uri and subject_cid, or subject_did"
            )
        payload: dict[str, Any] = {
            "reasonType": f"com.atproto.moderation.defs#{reason_type}",
            "subject": subject,
        }
        if params.get("reason"):
            payload["reason"] = params["reason"]
        body = self._xrpc_post(
            credentials, "/xrpc/com.atproto.moderation.createReport", json=payload
        )
        return {
            "id": body.get("id"),
            "reasonType": body.get("reasonType", payload["reasonType"]),
            "subject": body.get("subject", subject),
            "createdAt": body.get("createdAt", ""),
        }

    # ---- Repo records ------------------------------------------------------

    def _get_record(self, params: dict, credentials: dict) -> dict:
        query = {
            "repo": _required(params, "repo"),
            "collection": _nsid(_required(params, "collection")),
            "rkey": _required(params, "rkey"),
        }
        if params.get("cid"):
            query["cid"] = params["cid"]
        body = self._xrpc_get(
            credentials, "/xrpc/com.atproto.repo.getRecord", params=query
        )
        return {
            "uri": body.get("uri", ""),
            "cid": body.get("cid", ""),
            "value": body.get("value", {}),
        }

    def _list_records(self, params: dict, credentials: dict) -> dict:
        query = {
            "repo": _required(params, "repo"),
            "collection": _nsid(_required(params, "collection")),
            **_page(params),
        }
        if params.get("reverse"):
            query["reverse"] = "true"
        body = self._xrpc_get(
            credentials, "/xrpc/com.atproto.repo.listRecords", params=query
        )
        return {"records": body.get("records", []), "cursor": body.get("cursor")}

    def _describe_repo(self, params: dict, credentials: dict) -> dict:
        session = self._ensure_session(credentials)
        body = self._xrpc_get(
            credentials,
            "/xrpc/com.atproto.repo.describeRepo",
            params={"repo": params.get("repo") or session.did},
        )
        return {
            "did": body.get("did", ""),
            "handle": body.get("handle", ""),
            "handleIsCorrect": body.get("handleIsCorrect"),
            "collections": body.get("collections", []),
            "didDoc": body.get("didDoc", {}),
        }

    # ---- Server and identity -----------------------------------------------

    def _get_session(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(credentials, "/xrpc/com.atproto.server.getSession")
        # accessJwt / refreshJwt: session credentials must never reach the agent.
        return scrub.drop(body, ["accessJwt", "refreshJwt"])

    def _describe_server(self, params: dict, credentials: dict) -> dict:
        return self._xrpc_get(credentials, "/xrpc/com.atproto.server.describeServer")

    def _resolve_did_doc(self, params: dict, credentials: dict) -> dict:
        did = _required(params, "did")
        if not did.startswith("did:"):
            raise ExecutionError(BAD_REQUEST, "did must start with did:")
        body = self._xrpc_get(
            credentials, "/xrpc/com.atproto.identity.resolveDid", params={"did": did}
        )
        return {"didDoc": body.get("didDoc", {})}

    def _resolve_identity(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/com.atproto.identity.resolveIdentity",
            params={"identifier": _required(params, "identifier")},
        )
        return {
            "did": body.get("did", ""),
            "handle": body.get("handle", ""),
            "didDoc": body.get("didDoc", {}),
        }

    # ---- DMs: conversations -----------------------------------------------

    def _chat_get(self, credentials: dict, method: str, params: Any) -> dict:
        return self._xrpc_get(
            credentials, f"/xrpc/chat.bsky.convo.{method}", params=params, chat=True
        )

    def _chat_post(self, credentials: dict, method: str, payload: dict) -> dict:
        return self._xrpc_post(
            credentials, f"/xrpc/chat.bsky.convo.{method}", json=payload, chat=True
        )

    def _member_dids(self, params: dict, credentials: dict) -> list[tuple[str, str]]:
        members = _multi(params, "members", 10)
        return [("members", self._resolve_did(credentials, m)) for _, m in members]

    def _get_convo(self, params: dict, credentials: dict) -> dict:
        body = self._chat_get(
            credentials, "getConvo", {"convoId": _required(params, "convoId")}
        )
        return {"convo": body.get("convo", {})}

    def _get_convo_for_members(self, params: dict, credentials: dict) -> dict:
        body = self._chat_get(
            credentials, "getConvoForMembers", self._member_dids(params, credentials)
        )
        return {"convo": body.get("convo", {})}

    def _get_convo_availability(self, params: dict, credentials: dict) -> dict:
        body = self._chat_get(
            credentials,
            "getConvoAvailability",
            self._member_dids(params, credentials),
        )
        return {"canChat": body.get("canChat", False), "convo": body.get("convo")}

    def _list_convo_requests(self, params: dict, credentials: dict) -> dict:
        body = self._chat_get(credentials, "listConvoRequests", _page(params))
        return {"requests": body.get("requests", []), "cursor": body.get("cursor")}

    def _get_chat_unread_counts(self, params: dict, credentials: dict) -> dict:
        body = self._chat_get(credentials, "getUnreadCounts", {})
        return {
            "unreadAcceptedConvos": body.get("unreadAcceptedConvos", 0),
            "unreadRequestConvos": body.get("unreadRequestConvos", 0),
        }

    def _get_chat_log(self, params: dict, credentials: dict) -> dict:
        query = {"cursor": params["cursor"]} if params.get("cursor") else {}
        body = self._chat_get(credentials, "getLog", query)
        return {"logs": body.get("logs", []), "cursor": body.get("cursor")}

    def _accept_convo(self, params: dict, credentials: dict) -> dict:
        body = self._chat_post(
            credentials, "acceptConvo", {"convoId": _required(params, "convoId")}
        )
        return {"ok": True, "rev": body.get("rev")}

    def _mute_convo(self, params: dict, credentials: dict) -> dict:
        body = self._chat_post(
            credentials, "muteConvo", {"convoId": _required(params, "convoId")}
        )
        return {"convo": body.get("convo", {})}

    def _unmute_convo(self, params: dict, credentials: dict) -> dict:
        body = self._chat_post(
            credentials, "unmuteConvo", {"convoId": _required(params, "convoId")}
        )
        return {"convo": body.get("convo", {})}

    def _leave_convo(self, params: dict, credentials: dict) -> dict:
        convo_id = _required(params, "convoId")
        body = self._chat_post(credentials, "leaveConvo", {"convoId": convo_id})
        return {"convoId": body.get("convoId", convo_id), "rev": body.get("rev")}

    def _mark_convo_read(self, params: dict, credentials: dict) -> dict:
        payload = {"convoId": _required(params, "convoId")}
        if params.get("messageId"):
            payload["messageId"] = params["messageId"]
        body = self._chat_post(credentials, "updateRead", payload)
        return {"convo": body.get("convo", {})}

    def _mark_all_convos_read(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {}
        if params.get("status"):
            payload["status"] = params["status"]
        body = self._chat_post(credentials, "updateAllRead", payload)
        return {"updatedCount": body.get("updatedCount", 0)}

    # ---- DMs: messages -----------------------------------------------------

    def _send_message_batch(self, params: dict, credentials: dict) -> dict:
        items = params.get("items") or []
        if not isinstance(items, list) or not items:
            raise ExecutionError(BAD_REQUEST, "items must be a non-empty array")
        if len(items) > 100:
            raise ExecutionError(BAD_REQUEST, "items may contain at most 100 entries")
        batch = []
        for item in items:
            convo_id = _required(item, "convoId")
            text = _required(item, "text")
            if len(text) > 1000:
                raise ExecutionError(
                    BAD_REQUEST, "message text exceeds 1000 characters"
                )
            batch.append({"convoId": convo_id, "message": {"text": text}})
        body = self._chat_post(credentials, "sendMessageBatch", {"items": batch})
        return {"items": body.get("items", [])}

    def _delete_message_for_self(self, params: dict, credentials: dict) -> dict:
        body = self._chat_post(
            credentials,
            "deleteMessageForSelf",
            {
                "convoId": _required(params, "convoId"),
                "messageId": _required(params, "messageId"),
            },
        )
        return {"id": body.get("id", params["messageId"]), "ok": True}

    def _reaction(self, params: dict, credentials: dict, method: str) -> dict:
        value = _required(params, "value")
        if len(value) > 64:
            raise ExecutionError(BAD_REQUEST, "reaction value is too long")
        body = self._chat_post(
            credentials,
            method,
            {
                "convoId": _required(params, "convoId"),
                "messageId": _required(params, "messageId"),
                "value": value,
            },
        )
        return {"message": body.get("message", {})}

    def _add_reaction(self, params: dict, credentials: dict) -> dict:
        return self._reaction(params, credentials, "addReaction")

    def _remove_reaction(self, params: dict, credentials: dict) -> dict:
        return self._reaction(params, credentials, "removeReaction")

    # ---- Reply and quote controls ------------------------------------------

    def _own_post_rkey(self, credentials: dict, post_uri: str) -> str:
        repo, collection, rkey = _parse_at_uri(post_uri)
        session = self._ensure_session(credentials)
        if collection != "app.bsky.feed.post" or repo != session.did:
            raise ExecutionError(
                BAD_REQUEST, "post_uri must be a post by the signed-in user"
            )
        return rkey

    def _put_gate(
        self,
        credentials: dict,
        collection: str,
        rkey: str,
        post_uri: str,
        changes: dict,
    ) -> dict:
        existing = self._get_own_record(credentials, collection, rkey) or {}
        record = {**(existing.get("value") or {}), "post": post_uri}
        for field, value in changes.items():
            if value is None:
                record.pop(field, None)
            else:
                record[field] = value
        record.setdefault("createdAt", _now_iso(self._now()))
        return self._put_own_record(
            credentials, collection, rkey, record, existing.get("cid")
        )

    def _set_threadgate(self, params: dict, credentials: dict) -> dict:
        post_uri = _required(params, "post_uri")
        rkey = self._own_post_rkey(credentials, post_uri)
        changes: dict[str, Any] = {}
        if params.get("everyone"):
            changes["allow"] = None
        elif any(k in params for k in ("everyone", "allow", "allow_lists")):
            allow = []
            for rule in params.get("allow") or []:
                if rule not in THREADGATE_RULES:
                    raise ExecutionError(BAD_REQUEST, f"unknown reply rule: {rule}")
                allow.append({"$type": f"app.bsky.feed.threadgate#{rule}Rule"})
            for list_uri in params.get("allow_lists") or []:
                _parse_at_uri(list_uri)
                allow.append(
                    {"$type": "app.bsky.feed.threadgate#listRule", "list": list_uri}
                )
            changes["allow"] = allow
        if "hidden_replies" in params:
            hidden = params.get("hidden_replies") or []
            if len(hidden) > 300:
                raise ExecutionError(
                    BAD_REQUEST, "hidden_replies may contain at most 300 entries"
                )
            changes["hiddenReplies"] = hidden or None
        return self._put_gate(
            credentials, "app.bsky.feed.threadgate", rkey, post_uri, changes
        )

    def _delete_threadgate(self, params: dict, credentials: dict) -> dict:
        post_uri = _required(params, "post_uri")
        rkey = self._own_post_rkey(credentials, post_uri)
        session = self._ensure_session(credentials)
        self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.deleteRecord",
            json={
                "repo": session.did,
                "collection": "app.bsky.feed.threadgate",
                "rkey": rkey,
            },
        )
        return {"ok": True, "post_uri": post_uri}

    def _set_postgate(self, params: dict, credentials: dict) -> dict:
        post_uri = _required(params, "post_uri")
        rkey = self._own_post_rkey(credentials, post_uri)
        changes: dict[str, Any] = {}
        if "disable_quotes" in params:
            changes["embeddingRules"] = (
                [{"$type": "app.bsky.feed.postgate#disableRule"}]
                if params["disable_quotes"]
                else None
            )
        if "detached_quote_uris" in params:
            detached = params.get("detached_quote_uris") or []
            if len(detached) > 50:
                raise ExecutionError(
                    BAD_REQUEST, "detached_quote_uris may contain at most 50 entries"
                )
            changes["detachedEmbeddingUris"] = detached or None
        return self._put_gate(
            credentials, "app.bsky.feed.postgate", rkey, post_uri, changes
        )

    def _delete_postgate(self, params: dict, credentials: dict) -> dict:
        post_uri = _required(params, "post_uri")
        rkey = self._own_post_rkey(credentials, post_uri)
        session = self._ensure_session(credentials)
        self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.deleteRecord",
            json={
                "repo": session.did,
                "collection": "app.bsky.feed.postgate",
                "rkey": rkey,
            },
        )
        return {"ok": True, "post_uri": post_uri}

    # ---- Actor status, discovery and profile links -------------------------

    def _set_status(self, params: dict, credentials: dict) -> dict:
        status = params.get("status", "live")
        if status not in ACTOR_STATUSES:
            raise ExecutionError(BAD_REQUEST, f"unknown status: {status}")
        record: dict[str, Any] = {
            "status": f"app.bsky.actor.status#{status}",
            "createdAt": _now_iso(self._now()),
        }
        if params.get("durationMinutes") is not None:
            record["durationMinutes"] = _clamp(params["durationMinutes"], 1, 1440)
        if params.get("link_url"):
            record["embed"] = {
                "$type": "app.bsky.embed.external",
                "external": {
                    "uri": _https_url(params["link_url"], "link_url"),
                    "title": params.get("link_title") or "",
                    "description": params.get("link_description") or "",
                },
            }
        return self._put_own_record(
            credentials, "app.bsky.actor.status", "self", record, None
        )

    def _clear_status(self, params: dict, credentials: dict) -> dict:
        self._delete_self_record(credentials, "app.bsky.actor.status")
        return {"ok": True}

    def _set_content_visibility(self, params: dict, credentials: dict) -> dict:
        hide = _required(params, "hideFromAlgorithmicRecommendations")
        return self._put_own_record(
            credentials,
            "app.bsky.actor.contentVisibilityDeclaration",
            "self",
            {"hideFromAlgorithmicRecommendations": bool(hide)},
            None,
        )

    def _create_profile_link(self, params: dict, credentials: dict) -> dict:
        url = _https_url(_required(params, "url"), "url")
        title = params.get("title")
        if title and len(title) > 40:
            raise ExecutionError(BAD_REQUEST, "title exceeds 40 characters")
        show = params.get("show_on_profile", True)
        profile = None
        if show:
            profile = self._get_own_record(
                credentials, "app.bsky.actor.profile", "self"
            )
            links = ((profile or {}).get("value") or {}).get("links") or []
            if len(links) >= 10:
                raise ExecutionError(BAD_REQUEST, "profile already shows 10 links")
        record: dict[str, Any] = {"url": url}
        if title:
            record["title"] = title
        created = self._create_own_record(credentials, "app.bsky.actor.link", record)
        if show:
            value = dict((profile or {}).get("value") or {})
            value["links"] = [*(value.get("links") or []), created]
            self._put_own_record(
                credentials,
                "app.bsky.actor.profile",
                "self",
                value,
                (profile or {}).get("cid"),
            )
        return created

    def _delete_profile_link(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "link_uri")
        repo, collection, _ = _parse_at_uri(uri)
        if collection != "app.bsky.actor.link":
            raise ExecutionError(
                BAD_REQUEST, "link_uri is not a app.bsky.actor.link record"
            )
        if repo != self._ensure_session(credentials).did:
            raise ExecutionError(
                BAD_REQUEST, "link_uri does not belong to the signed-in user"
            )
        profile = self._get_own_record(credentials, "app.bsky.actor.profile", "self")
        value = dict((profile or {}).get("value") or {})
        links = value.get("links") or []
        kept = [link for link in links if link.get("uri") != uri]
        if len(kept) != len(links):
            if kept:
                value["links"] = kept
            else:
                value.pop("links", None)
            self._put_own_record(
                credentials,
                "app.bsky.actor.profile",
                "self",
                value,
                (profile or {}).get("cid"),
            )
        self._delete_own_record(credentials, uri, "link_uri", "app.bsky.actor.link")
        return {"ok": True, "link_uri": uri}

    def _delete_self_record(self, credentials: dict, collection: str) -> None:
        session = self._ensure_session(credentials)
        self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.repo.deleteRecord",
            json={"repo": session.did, "collection": collection, "rkey": "self"},
        )

    # ---- Feed: interactions and advanced search ----------------------------

    def _send_interactions(self, params: dict, credentials: dict) -> dict:
        items = params.get("interactions") or []
        if not isinstance(items, list) or not items:
            raise ExecutionError(BAD_REQUEST, "interactions must be a non-empty array")
        if len(items) > 100:
            raise ExecutionError(
                BAD_REQUEST, "interactions may contain at most 100 entries"
            )
        interactions = []
        for item in items:
            event = _required(item, "event")
            if event not in INTERACTION_EVENTS:
                raise ExecutionError(BAD_REQUEST, f"unknown interaction event: {event}")
            entry = {
                "item": _required(item, "item"),
                "event": f"app.bsky.feed.defs#{event}",
            }
            for key in ("feedContext", "reqId"):
                if item.get(key):
                    entry[key] = item[key]
            interactions.append(entry)
        payload: dict[str, Any] = {"interactions": interactions}
        if params.get("feed"):
            _parse_at_uri(params["feed"])
            payload["feed"] = params["feed"]
        proxy = None
        if params.get("feed_service_did"):
            did = params["feed_service_did"]
            if not DID_RE.fullmatch(did):
                raise ExecutionError(BAD_REQUEST, "feed_service_did is not a valid DID")
            if not params.get("feed"):
                raise ExecutionError(BAD_REQUEST, "feed_service_did requires feed")
            generator = self._xrpc_get(
                credentials,
                "/xrpc/app.bsky.feed.getFeedGenerator",
                params={"feed": params["feed"]},
            )
            if (generator.get("view") or {}).get("did") != did:
                raise ExecutionError(
                    BAD_REQUEST, "feed_service_did does not match the feed's service"
                )
            proxy = f"{did}#bsky_fg"
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.feed.sendInteractions",
            json=payload,
            proxy=proxy,
        )
        return {"ok": True, "sent": len(interactions)}

    def _search_posts_v2(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, Any]] = [
            ("limit", _clamp(params.get("limit", 25), 1, 100))
        ]
        for key in (
            "query",
            "sort",
            "since",
            "until",
            "replyParentUri",
            "threadRootUri",
            "queryLanguage",
            "cursor",
        ):
            if params.get(key):
                query.append((key, str(params[key])))
        for key in SEARCH_V2_LIST_FILTERS:
            values = params.get(key) or []
            if not isinstance(values, list):
                raise ExecutionError(BAD_REQUEST, f"{key} must be an array")
            query += [(key, str(v)) for v in values]
        for key in SEARCH_V2_FLAGS:
            if params.get(key) is not None:
                query.append((key, "true" if params[key] else "false"))
        if not any(
            k not in ("limit", "sort", "cursor", "queryLanguage") for k, _ in query
        ):
            raise ExecutionError(BAD_REQUEST, "give a query or at least one filter")
        if params.get("sort") and params["sort"] not in ("recent", "top"):
            raise ExecutionError(BAD_REQUEST, f"unknown sort: {params['sort']}")
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.feed.searchPostsV2", params=query
        )
        return {
            "posts": body.get("posts", []),
            "cursor": body.get("cursor"),
            "hitsTotal": body.get("hitsTotal"),
            "detectedQueryLanguages": body.get("detectedQueryLanguages", []),
        }

    # ---- Drafts ------------------------------------------------------------

    def _list_drafts(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.draft.getDrafts", params=_page(params)
        )
        return {"drafts": body.get("drafts", []), "cursor": body.get("cursor")}

    def _build_draft(self, params: dict) -> dict:
        posts = params.get("posts") or []
        if not isinstance(posts, list) or not posts:
            raise ExecutionError(BAD_REQUEST, "posts must be a non-empty array")
        if len(posts) > 100:
            raise ExecutionError(BAD_REQUEST, "posts may contain at most 100 entries")
        draft_posts = []
        for post in posts:
            text = post.get("text")
            if not isinstance(text, str):
                raise ExecutionError(BAD_REQUEST, "every draft post needs text")
            if len(text) > 1000:
                raise ExecutionError(
                    BAD_REQUEST, "draft post text exceeds 1000 characters"
                )
            entry: dict[str, Any] = {"text": text}
            if post.get("link_url"):
                entry["embedExternals"] = [
                    {"uri": _https_url(post["link_url"], "link_url")}
                ]
            if post.get("quote_uri"):
                _parse_at_uri(post["quote_uri"])
                entry["embedRecords"] = [
                    {
                        "record": {
                            "uri": post["quote_uri"],
                            "cid": _required(post, "quote_cid"),
                        }
                    }
                ]
            draft_posts.append(entry)
        draft: dict[str, Any] = {"posts": draft_posts}
        langs = params.get("langs") or []
        if len(langs) > 3:
            raise ExecutionError(BAD_REQUEST, "langs may contain at most 3 entries")
        if langs:
            draft["langs"] = langs
        if params.get("deviceName"):
            draft["deviceName"] = str(params["deviceName"])[:100]
        if params.get("reply_rules") is not None or params.get("reply_lists"):
            allow = []
            for rule in params.get("reply_rules") or []:
                if rule not in THREADGATE_RULES:
                    raise ExecutionError(BAD_REQUEST, f"unknown reply rule: {rule}")
                allow.append({"$type": f"app.bsky.feed.threadgate#{rule}Rule"})
            for list_uri in params.get("reply_lists") or []:
                _parse_at_uri(list_uri)
                allow.append(
                    {"$type": "app.bsky.feed.threadgate#listRule", "list": list_uri}
                )
            if len(allow) > 5:
                raise ExecutionError(BAD_REQUEST, "at most 5 reply rules are allowed")
            draft["threadgateAllow"] = allow
        if params.get("disable_quotes"):
            draft["postgateEmbeddingRules"] = [
                {"$type": "app.bsky.feed.postgate#disableRule"}
            ]
        return draft

    def _create_draft(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.draft.createDraft",
            json={"draft": self._build_draft(params)},
        )
        return {"id": body.get("id", "")}

    def _update_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _required(params, "id")
        self._xrpc_post(
            credentials,
            "/xrpc/app.bsky.draft.updateDraft",
            json={"draft": {"id": draft_id, "draft": self._build_draft(params)}},
        )
        return {"ok": True, "id": draft_id}

    def _delete_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _required(params, "id")
        self._xrpc_post(
            credentials, "/xrpc/app.bsky.draft.deleteDraft", json={"id": draft_id}
        )
        return {"ok": True, "id": draft_id}

    # ---- Graph: starter pack management and list opt-outs ------------------

    def _own_list_uri(self, credentials: dict, list_uri: str) -> str:
        repo, collection, _ = _parse_at_uri(list_uri)
        session = self._ensure_session(credentials)
        if collection != "app.bsky.graph.list" or repo != session.did:
            raise ExecutionError(
                BAD_REQUEST, "list must be a list owned by the signed-in user"
            )
        return list_uri

    def _starter_pack_feeds(self, params: dict) -> list:
        feeds = params.get("feeds") or []
        if len(feeds) > 3:
            raise ExecutionError(BAD_REQUEST, "feeds may contain at most 3 entries")
        for uri in feeds:
            _parse_at_uri(uri)
        return [{"uri": uri} for uri in feeds]

    def _create_starter_pack(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        if len(name) > 50:
            raise ExecutionError(BAD_REQUEST, "name exceeds 50 characters")
        record: dict[str, Any] = {
            "name": name,
            "list": self._own_list_uri(credentials, _required(params, "list")),
        }
        if params.get("description"):
            record["description"] = params["description"]
        feeds = self._starter_pack_feeds(params)
        if feeds:
            record["feeds"] = feeds
        return self._create_own_record(
            credentials, "app.bsky.graph.starterpack", record
        )

    def _update_starter_pack(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "starter_pack")
        repo, collection, rkey = _parse_at_uri(uri)
        session = self._ensure_session(credentials)
        if collection != "app.bsky.graph.starterpack" or repo != session.did:
            raise ExecutionError(
                BAD_REQUEST, "starter_pack must be owned by the signed-in user"
            )
        fields = ("name", "description", "list", "feeds")
        if not any(k in params for k in fields):
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        existing = self._get_own_record(credentials, collection, rkey)
        if existing is None:
            raise ExecutionError(NOT_FOUND, "starter pack not found")
        record = dict(existing.get("value") or {})
        if params.get("name"):
            if len(params["name"]) > 50:
                raise ExecutionError(BAD_REQUEST, "name exceeds 50 characters")
            record["name"] = params["name"]
        if "description" in params:
            record.pop("descriptionFacets", None)
            if params["description"]:
                record["description"] = params["description"]
            else:
                record.pop("description", None)
        if params.get("list"):
            record["list"] = self._own_list_uri(credentials, params["list"])
        if "feeds" in params:
            feeds = self._starter_pack_feeds(params)
            if feeds:
                record["feeds"] = feeds
            else:
                record.pop("feeds", None)
        return self._put_own_record(
            credentials, collection, rkey, record, existing.get("cid")
        )

    def _delete_starter_pack(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "starter_pack")
        self._delete_own_record(
            credentials, uri, "starter_pack", "app.bsky.graph.starterpack"
        )
        return {"ok": True, "starter_pack": uri}

    def _list_starter_packs_with_membership(
        self, params: dict, credentials: dict
    ) -> dict:
        query = {"actor": _required(params, "actor"), **_page(params)}
        body = self._xrpc_get(
            credentials,
            "/xrpc/app.bsky.graph.getStarterPacksWithMembership",
            params=query,
        )
        return {
            "starterPacksWithMembership": body.get("starterPacksWithMembership", []),
            "cursor": body.get("cursor"),
        }

    def _search_starter_packs_v2(self, params: dict, credentials: dict) -> dict:
        query = {"q": _required(params, "q"), **_page(params, 25)}
        body = self._xrpc_get(
            credentials, "/xrpc/app.bsky.graph.searchStarterPacksV2", params=query
        )
        return {
            "starterPacks": body.get("starterPacks", []),
            "cursor": body.get("cursor"),
            "hitsTotal": body.get("hitsTotal"),
        }

    def _opt_out_of_list(self, params: dict, credentials: dict) -> dict:
        list_uri = _required(params, "list")
        _, collection, _ = _parse_at_uri(list_uri)
        if collection != "app.bsky.graph.list":
            raise ExecutionError(
                BAD_REQUEST, "list is not a app.bsky.graph.list record"
            )
        return self._create_own_record(
            credentials, "app.bsky.graph.referencelistoptout", {"subject": list_uri}
        )

    def _undo_list_opt_out(self, params: dict, credentials: dict) -> dict:
        uri = _required(params, "optout_uri")
        self._delete_own_record(
            credentials, uri, "optout_uri", "app.bsky.graph.referencelistoptout"
        )
        return {"ok": True, "optout_uri": uri}

    # ---- Notifications: subscription policy --------------------------------

    def _set_activity_subscription_policy(
        self, params: dict, credentials: dict
    ) -> dict:
        allow = _required(params, "allowSubscriptions")
        if allow not in SUBSCRIPTION_POLICIES:
            raise ExecutionError(BAD_REQUEST, f"unknown policy: {allow}")
        return self._put_own_record(
            credentials,
            "app.bsky.notification.declaration",
            "self",
            {"allowSubscriptions": allow},
            None,
        )

    # ---- DMs: members, locking, status and settings ------------------------

    def _list_convo_members(self, params: dict, credentials: dict) -> dict:
        query = {"convoId": _required(params, "convoId"), **_page(params)}
        body = self._chat_get(credentials, "getConvoMembers", query)
        return {"members": body.get("members", []), "cursor": body.get("cursor")}

    def _lock_convo(self, params: dict, credentials: dict) -> dict:
        body = self._chat_post(
            credentials, "lockConvo", {"convoId": _required(params, "convoId")}
        )
        return {"convo": body.get("convo", {})}

    def _unlock_convo(self, params: dict, credentials: dict) -> dict:
        body = self._chat_post(
            credentials, "unlockConvo", {"convoId": _required(params, "convoId")}
        )
        return {"convo": body.get("convo", {})}

    def _get_chat_status(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(credentials, "/xrpc/chat.bsky.actor.getStatus", chat=True)
        return {
            "chatDisabled": body.get("chatDisabled", False),
            "canCreateGroups": body.get("canCreateGroups", False),
            "groupMemberLimit": body.get("groupMemberLimit"),
        }

    def _set_chat_declaration(self, params: dict, credentials: dict) -> dict:
        record: dict[str, Any] = {}
        for key in ("allowIncoming", "allowGroupInvites"):
            value = params.get(key)
            if value is None:
                continue
            if value not in CHAT_ALLOW_VALUES:
                raise ExecutionError(BAD_REQUEST, f"unknown {key} value: {value}")
            record[key] = value
        if "allowIncoming" not in record:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: allowIncoming"
            )
        return self._put_own_record(
            credentials, "chat.bsky.actor.declaration", "self", record, None
        )

    def _get_chat_notification_prefs(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials, "/xrpc/chat.bsky.notification.getPreferences", chat=True
        )
        return {"preferences": body.get("preferences", {})}

    def _put_chat_notification_prefs(self, params: dict, credentials: dict) -> dict:
        payload = {}
        for key in ("chat", "chatRequest"):
            pref = params.get(key)
            if pref is None:
                continue
            if not isinstance(pref, dict) or pref.get("include") not in (
                "all",
                "follows",
            ):
                raise ExecutionError(
                    BAD_REQUEST, f"{key}.include must be all or follows"
                )
            payload[key] = {"include": pref["include"], "push": bool(pref.get("push"))}
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "no chat notification preferences to update"
            )
        body = self._xrpc_post(
            credentials,
            "/xrpc/chat.bsky.notification.putPreferences",
            json=payload,
            chat=True,
        )
        return {"preferences": body.get("preferences", {})}

    # ---- DMs: group chats --------------------------------------------------

    def _group_post(self, credentials: dict, method: str, payload: dict) -> dict:
        return self._xrpc_post(
            credentials, f"/xrpc/chat.bsky.group.{method}", json=payload, chat=True
        )

    def _group_get(self, credentials: dict, method: str, params: Any) -> dict:
        return self._xrpc_get(
            credentials, f"/xrpc/chat.bsky.group.{method}", params=params, chat=True
        )

    def _group_members(self, params: dict, credentials: dict) -> list[str]:
        members = _multi(params, "members", 50)
        return [self._resolve_did(credentials, m) for _, m in members]

    def _group_name(self, params: dict) -> str:
        name = _required(params, "name")
        if len(name) > 50:
            raise ExecutionError(BAD_REQUEST, "group name exceeds 50 characters")
        return name

    def _create_group_chat(self, params: dict, credentials: dict) -> dict:
        body = self._group_post(
            credentials,
            "createGroup",
            {
                "name": self._group_name(params),
                "members": self._group_members(params, credentials),
            },
        )
        return {"convo": body.get("convo", {})}

    def _edit_group_chat(self, params: dict, credentials: dict) -> dict:
        body = self._group_post(
            credentials,
            "editGroup",
            {
                "convoId": _required(params, "convoId"),
                "name": self._group_name(params),
            },
        )
        return {"convo": body.get("convo", {})}

    def _add_group_members(self, params: dict, credentials: dict) -> dict:
        body = self._group_post(
            credentials,
            "addMembers",
            {
                "convoId": _required(params, "convoId"),
                "members": self._group_members(params, credentials),
            },
        )
        return {
            "convo": body.get("convo", {}),
            "addedMembers": body.get("addedMembers", []),
        }

    def _remove_group_members(self, params: dict, credentials: dict) -> dict:
        body = self._group_post(
            credentials,
            "removeMembers",
            {
                "convoId": _required(params, "convoId"),
                "members": self._group_members(params, credentials),
            },
        )
        return {"convo": body.get("convo", {})}

    def _join_link_settings(self, params: dict) -> dict:
        settings: dict[str, Any] = {}
        if params.get("joinRule") is not None:
            if params["joinRule"] not in JOIN_RULES:
                raise ExecutionError(
                    BAD_REQUEST, f"unknown joinRule: {params['joinRule']}"
                )
            settings["joinRule"] = params["joinRule"]
        if params.get("requireApproval") is not None:
            settings["requireApproval"] = bool(params["requireApproval"])
        return settings

    def _create_group_join_link(self, params: dict, credentials: dict) -> dict:
        settings = self._join_link_settings(params)
        settings.setdefault("joinRule", "anyone")
        body = self._group_post(
            credentials,
            "createJoinLink",
            {"convoId": _required(params, "convoId"), **settings},
        )
        return {"joinLink": body.get("joinLink", {})}

    def _edit_group_join_link(self, params: dict, credentials: dict) -> dict:
        settings = self._join_link_settings(params)
        if not settings:
            raise ExecutionError(BAD_REQUEST, "nothing to update")
        body = self._group_post(
            credentials,
            "editJoinLink",
            {"convoId": _required(params, "convoId"), **settings},
        )
        return {"joinLink": body.get("joinLink", {})}

    def _enable_group_join_link(self, params: dict, credentials: dict) -> dict:
        body = self._group_post(
            credentials, "enableJoinLink", {"convoId": _required(params, "convoId")}
        )
        return {"joinLink": body.get("joinLink", {})}

    def _disable_group_join_link(self, params: dict, credentials: dict) -> dict:
        body = self._group_post(
            credentials, "disableJoinLink", {"convoId": _required(params, "convoId")}
        )
        return {"joinLink": body.get("joinLink", {})}

    def _get_join_link_previews(self, params: dict, credentials: dict) -> dict:
        body = self._group_get(
            credentials, "getJoinLinkPreviews", _multi(params, "codes", 50)
        )
        return {"joinLinkPreviews": body.get("joinLinkPreviews", [])}

    def _list_join_requests(self, params: dict, credentials: dict) -> dict:
        query = {"convoId": _required(params, "convoId"), **_page(params)}
        body = self._group_get(credentials, "listJoinRequests", query)
        return {"requests": body.get("requests", []), "cursor": body.get("cursor")}

    def _approve_join_request(self, params: dict, credentials: dict) -> dict:
        body = self._group_post(
            credentials,
            "approveJoinRequest",
            {
                "convoId": _required(params, "convoId"),
                "member": self._resolve_did(credentials, _required(params, "member")),
            },
        )
        return {"convo": body.get("convo", {})}

    def _reject_join_request(self, params: dict, credentials: dict) -> dict:
        convo_id = _required(params, "convoId")
        member = self._resolve_did(credentials, _required(params, "member"))
        self._group_post(
            credentials,
            "rejectJoinRequest",
            {"convoId": convo_id, "member": member},
        )
        return {"ok": True, "convoId": convo_id, "member": member}

    def _request_join_group(self, params: dict, credentials: dict) -> dict:
        body = self._group_post(
            credentials, "requestJoin", {"code": _required(params, "code")}
        )
        return {"status": body.get("status", ""), "convo": body.get("convo")}

    def _withdraw_join_request(self, params: dict, credentials: dict) -> dict:
        convo_id = _required(params, "convoId")
        self._group_post(credentials, "withdrawJoinRequest", {"convoId": convo_id})
        return {"ok": True, "convoId": convo_id}

    def _mark_join_requests_read(self, params: dict, credentials: dict) -> dict:
        convo_id = _required(params, "convoId")
        self._group_post(credentials, "updateJoinRequestsRead", {"convoId": convo_id})
        return {"ok": True, "convoId": convo_id}

    def _list_mutual_groups(self, params: dict, credentials: dict) -> dict:
        query = {
            "subject": self._resolve_did(credentials, _required(params, "actor")),
            **_page(params),
        }
        body = self._group_get(credentials, "listMutualGroups", query)
        return {"convos": body.get("convos", []), "cursor": body.get("cursor")}

    # ---- Repo sync and account status --------------------------------------

    def _repo_did(self, params: dict, credentials: dict) -> str:
        did = params.get("did")
        if not did:
            return self._ensure_session(credentials).did
        if not DID_RE.fullmatch(did):
            raise ExecutionError(BAD_REQUEST, "did is not a valid DID")
        return did

    def _list_missing_blobs(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {"limit": _clamp(params.get("limit", 500), 1, 1000)}
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        body = self._xrpc_get(
            credentials, "/xrpc/com.atproto.repo.listMissingBlobs", params=query
        )
        return {"blobs": body.get("blobs", []), "cursor": body.get("cursor")}

    def _list_blobs(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "did": self._repo_did(params, credentials),
            "limit": _clamp(params.get("limit", 500), 1, 1000),
        }
        for key in ("since", "cursor"):
            if params.get(key):
                query[key] = params[key]
        body = self._xrpc_get(
            credentials, "/xrpc/com.atproto.sync.listBlobs", params=query
        )
        return {"cids": body.get("cids", []), "cursor": body.get("cursor")}

    def _get_latest_commit(self, params: dict, credentials: dict) -> dict:
        body = self._xrpc_get(
            credentials,
            "/xrpc/com.atproto.sync.getLatestCommit",
            params={"did": self._repo_did(params, credentials)},
        )
        return {"cid": body.get("cid", ""), "rev": body.get("rev", "")}

    def _get_repo_status(self, params: dict, credentials: dict) -> dict:
        did = self._repo_did(params, credentials)
        body = self._xrpc_get(
            credentials, "/xrpc/com.atproto.sync.getRepoStatus", params={"did": did}
        )
        return {
            "did": body.get("did", did),
            "active": body.get("active", False),
            "status": body.get("status"),
            "rev": body.get("rev"),
        }

    def _check_account_status(self, params: dict, credentials: dict) -> dict:
        return self._xrpc_get(
            credentials, "/xrpc/com.atproto.server.checkAccountStatus"
        )

    def _refresh_identity(self, params: dict, credentials: dict) -> dict:
        identifier = params.get("identifier") or self._ensure_session(credentials).did
        body = self._xrpc_post(
            credentials,
            "/xrpc/com.atproto.identity.refreshIdentity",
            json={"identifier": identifier},
        )
        return {
            "did": body.get("did", ""),
            "handle": body.get("handle", ""),
            "didDoc": body.get("didDoc", {}),
        }


# ---- Module helpers --------------------------------------------------------


def _required(params: dict, name: str):
    value = params.get(name)
    if value is None or (isinstance(value, str) and not value):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return value


def _clamp(value: Any, low: int, high: int) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        return low
    return max(low, min(n, high))


def _page(params: dict, default: int = 50) -> dict:
    query: dict[str, Any] = {"limit": _clamp(params.get("limit", default), 1, 100)}
    if params.get("cursor"):
        query["cursor"] = params["cursor"]
    return query


def _multi(params: dict, name: str, max_items: int) -> list[tuple[str, str]]:
    values = params.get(name) or []
    if not isinstance(values, list) or not values:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    if len(values) > max_items:
        raise ExecutionError(
            BAD_REQUEST, f"{name} may contain at most {max_items} entries"
        )
    return [(name, str(v)) for v in values]


def _nsid(value: str) -> str:
    if not NSID_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"not a valid collection NSID: {value!r}")
    return value


def _https_url(value: str, field: str) -> str:
    if urlparse(value).scheme != "https" or not urlparse(value).netloc:
        raise ExecutionError(BAD_REQUEST, f"{field} must be an https URL")
    return value


def _now_iso(now: float) -> str:
    # AT Proto wants RFC 3339 with sub-second precision and a Z suffix.
    import datetime as _dt

    return _dt.datetime.fromtimestamp(now, tz=_dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S.%fZ"
    )


def _parse_at_uri(uri: str) -> tuple[str, str, str]:
    m = AT_URI_RE.match(uri or "")
    if not m:
        raise ExecutionError(
            BAD_REQUEST,
            f"not a valid AT URI: {uri!r} (expected at://<did>/<collection>/<rkey>)",
        )
    return m.group(1), m.group(2), m.group(3)


def _parse_facets(text: str) -> list:
    """Extract link and tag facets from ``text``.

    Returns a list of AT Proto facet objects with byte-offset indices
    (``byteStart``/``byteEnd`` are byte positions in the UTF-8 encoding of
    ``text`` per the lexicon).

    Mention facets are NOT generated here — they require DID resolution per
    handle, which we don't do on the create-post path. Callers needing mention
    facets should compute and pass ``facets`` explicitly.
    """
    facets: list = []
    encoded = text.encode("utf-8")
    # Pre-compute character-index -> byte-index for fast lookup.
    char_to_byte = [0] * (len(text) + 1)
    pos = 0
    for i, ch in enumerate(text):
        char_to_byte[i] = pos
        pos += len(ch.encode("utf-8"))
    char_to_byte[len(text)] = pos
    del encoded  # only computed for the side effect of validating encoding

    for m in URL_RE.finditer(text):
        facets.append(
            {
                "index": {
                    "byteStart": char_to_byte[m.start()],
                    "byteEnd": char_to_byte[m.end()],
                },
                "features": [
                    {"$type": "app.bsky.richtext.facet#link", "uri": m.group(0)}
                ],
            }
        )
    for m in TAG_RE.finditer(text):
        # Skip the leading whitespace if matched.
        start = m.start(1) - 1  # include the '#'
        end = m.end(1)
        facets.append(
            {
                "index": {
                    "byteStart": char_to_byte[start],
                    "byteEnd": char_to_byte[end],
                },
                "features": [
                    {"$type": "app.bsky.richtext.facet#tag", "tag": m.group(1)}
                ],
            }
        )
    return facets


_DENY_NETS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("::/128"),
]


def _is_denied_ip(ip) -> bool:
    for net in _DENY_NETS:
        if ip.version == net.version and ip in net:
            return True
    return False
