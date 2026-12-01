"""Patreon (API v2) provider adapter — pure business logic.

Capability map:
    patreon.get_identity        -> GET /identity (+memberships include)
    patreon.list_my_pledges     -> GET /identity (patron view)
    patreon.list_my_campaigns   -> GET /campaigns
    patreon.get_campaign        -> GET /campaigns/{id}
    patreon.list_tiers          -> GET /campaigns/{id} (tiers include)
    patreon.list_goals          -> GET /campaigns/{id} (goals include)
    patreon.list_benefits       -> GET /campaigns/{id} (benefits include)
    patreon.list_members        -> GET /campaigns/{id}/members
    patreon.get_member          -> GET /members/{id}
    patreon.list_posts          -> GET /campaigns/{id}/posts
    patreon.get_post            -> GET /posts/{id}
    patreon.list_live_access_rules -> GET /campaigns/{id} (live_access_rules include)
    patreon.create_live         -> POST /lives
    patreon.get_live            -> GET /lives/{id}
    patreon.update_live_state   -> PATCH /lives/{id}
    patreon.list_webhooks       -> GET /webhooks
    patreon.create_webhook      -> POST /webhooks
    patreon.update_webhook      -> PATCH /webhooks/{id}
    patreon.delete_webhook      -> DELETE /webhooks/{id}

Notes:
    - Auth: OAuth 2.0 Bearer. Token endpoint is
      ``https://www.patreon.com/api/oauth2/token``. Patreon rotates the
      refresh token on every refresh — the shared OAuth2Client persists the
      new refresh token via its on-refresh hook (handled by the gRPC shell).
    - All responses are JSON:API ``{data, included, links, meta}``. The
      adapter flattens ``data.attributes`` and folds related resources from
      ``included`` into nested fields keyed by relationship name.
    - Sparse fieldsets are required: every request that uses ``include`` also
      passes ``fields[<type>]=...``. Without that, Patreon returns just
      ``{id, type}`` for each resource.
    - Cursor pagination via ``meta.pagination.cursors.next`` → ``page[cursor]``.
    - ``patreon.create_webhook`` returns the per-webhook ``secret`` so a
      downstream handler can verify the ``X-Patreon-Signature`` HMAC. The
      ``list_webhooks`` capability drops the same field — listing existing
      webhooks should not leak signing secrets to agents that didn't create
      them. See specs/connector-response-scrubbing.md.
"""

import os
from urllib.parse import quote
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

API_BASE = "https://www.patreon.com/api/oauth2/v2"
TOKEN_ENDPOINT = "https://www.patreon.com/api/oauth2/token"

# Sparse fieldsets — Patreon ignores include= without a matching fields[type]=.
_USER_FIELDS = "email,full_name,image_url,thumb_url,is_email_verified,url"
_CAMPAIGN_FIELDS = (
    "summary,creation_name,patron_count,published_at,pay_per_name,"
    "thanks_msg,is_monthly,url,name,currency,vanity,one_liner,created_at,"
    "image_url,image_small_url,is_nsfw,is_charged_immediately,pledge_url,"
    "is_eligible_for_live"
)
_TIER_FIELDS = (
    "title,description,amount_cents,patron_count,published,published_at,user_limit,"
    "created_at,edited_at,unpublished_at,image_url,post_count,remaining,"
    "requires_shipping,url"
)
_GOAL_FIELDS = "amount_cents,completed_percentage,description,reached_at,title"
_BENEFIT_FIELDS = (
    "title,description,benefit_type,is_deleted,is_published,is_ended,rule_type,"
    "created_at,tiers_count,next_deliverable_due_date,deliverables_due_today_count,"
    "delivered_deliverables_count,not_delivered_deliverables_count"
)
_MEMBER_FIELDS = (
    "patron_status,full_name,email,pledge_relationship_start,last_charge_status,"
    "last_charge_date,lifetime_support_cents,currently_entitled_amount_cents,"
    "is_follower,campaign_lifetime_support_cents,is_free_trial,is_gifted,"
    "next_charge_date,note,pledge_cadence,will_pay_amount_cents"
)
_PLEDGE_EVENT_FIELDS = (
    "amount_cents,currency_code,date,payment_status,pledge_payment_status,"
    "tier_id,tier_title,type"
)
_POST_FIELDS = "title,content,published_at,url,is_public,is_paid,post_type"
_POST_DETAIL_FIELDS = (
    "title,content,published_at,is_public,is_paid,post_type,embed_data,url"
)
_ACCESS_RULE_FIELDS = "access_rule_type"
_LIVE_FIELDS = "title,description,state,scheduled_for,rtmp_url,stream_key"
_LIVE_TRANSITIONS = {"live", "live_ended"}
_WEBHOOK_FIELDS = (
    "triggers,uri,paused,last_attempted_at,num_consecutive_times_failed,secret"
)


class PatreonAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("PATREON_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("PATREON_CLIENT_SECRET")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "patreon.get_identity": self._get_identity,
            "patreon.list_my_pledges": self._list_my_pledges,
            "patreon.list_my_campaigns": self._list_my_campaigns,
            "patreon.get_campaign": self._get_campaign,
            "patreon.list_tiers": self._list_tiers,
            "patreon.list_goals": self._list_goals,
            "patreon.list_benefits": self._list_benefits,
            "patreon.list_members": self._list_members,
            "patreon.get_member": self._get_member,
            "patreon.list_posts": self._list_posts,
            "patreon.get_post": self._get_post,
            "patreon.list_live_access_rules": self._list_live_access_rules,
            "patreon.create_live": self._create_live,
            "patreon.get_live": self._get_live,
            "patreon.update_live_state": self._update_live_state,
            "patreon.list_webhooks": self._list_webhooks,
            "patreon.create_webhook": self._create_webhook,
            "patreon.update_webhook": self._update_webhook,
            "patreon.delete_webhook": self._delete_webhook,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self,
            "patreon.get_identity",
            credentials,
            params={"include_memberships": False},
        )

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        oauth = OAuth2Client(
            token=from_credentials(credentials),
            token_endpoint=TOKEN_ENDPOINT,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )
        headers = {
            **oauth.auth_header(),
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    # -- Identity / patron view ----------------------------------------------

    def _get_identity(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        include_memberships = params.get("include_memberships", True)
        query: list[tuple[str, str]] = [("fields[user]", _USER_FIELDS)]
        if include_memberships:
            query.append(
                (
                    "include",
                    "memberships,memberships.currently_entitled_tiers,memberships.campaign",
                )
            )
            query.append(("fields[member]", _MEMBER_FIELDS))
            query.append(("fields[campaign]", _CAMPAIGN_FIELDS))
            query.append(("fields[tier]", _TIER_FIELDS))
        payload = http.get_json("/identity", params=query, headers=headers)
        return _flatten_identity(payload)

    def _list_my_pledges(self, params: dict, credentials: dict) -> dict:
        """As a patron, list campaigns + tiers the signed-in user supports."""
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            (
                "include",
                "memberships,memberships.currently_entitled_tiers,memberships.campaign",
            ),
            ("fields[member]", _MEMBER_FIELDS),
            ("fields[campaign]", "creation_name,url"),
            ("fields[tier]", "title,amount_cents"),
        ]
        payload = http.get_json("/identity", params=query, headers=headers)
        included = _index_included(payload)
        memberships = []
        for rel in _related_list(_data(payload), "memberships"):
            member = included.get((rel["type"], rel["id"]))
            if not member:
                continue
            attrs = member.get("attributes") or {}
            campaign_ref = _related_one(member, "campaign")
            campaign = (
                included.get(("campaign", campaign_ref["id"])) if campaign_ref else None
            )
            tier_refs = _related_list(member, "currently_entitled_tiers")
            tier_id = tier_refs[0]["id"] if tier_refs else None
            tier = included.get(("tier", tier_id)) if tier_id else None
            memberships.append(
                {
                    "member_id": member.get("id"),
                    "campaign_id": campaign_ref["id"] if campaign_ref else None,
                    "campaign_name": (campaign or {})
                    .get("attributes", {})
                    .get("creation_name"),
                    "campaign_url": (campaign or {}).get("attributes", {}).get("url"),
                    "tier_id": tier_id,
                    "tier_title": (tier or {}).get("attributes", {}).get("title"),
                    "amount_cents": (tier or {})
                    .get("attributes", {})
                    .get("amount_cents")
                    or attrs.get("currently_entitled_amount_cents"),
                    "patron_status": attrs.get("patron_status"),
                    "pledge_start": attrs.get("pledge_relationship_start"),
                }
            )
        return {"memberships": memberships}

    # -- Campaigns ------------------------------------------------------------

    def _list_my_campaigns(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "tiers,goals"),
            ("fields[campaign]", _CAMPAIGN_FIELDS),
            ("fields[tier]", _TIER_FIELDS),
            ("fields[goal]", _GOAL_FIELDS),
        ]
        payload = http.get_json("/campaigns", params=query, headers=headers)
        included = _index_included(payload)
        campaigns = []
        for c in _data_list(payload):
            campaigns.append(_build_campaign(c, included))
        return {"campaigns": campaigns}

    def _get_campaign(self, params: dict, credentials: dict) -> dict:
        campaign_id = _segment(params, "campaign_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "tiers,goals,benefits,creator"),
            ("fields[campaign]", _CAMPAIGN_FIELDS),
            ("fields[tier]", _TIER_FIELDS),
            ("fields[goal]", _GOAL_FIELDS),
            ("fields[benefit]", _BENEFIT_FIELDS),
            ("fields[user]", _USER_FIELDS),
        ]
        payload = http.get_json(
            f"/campaigns/{campaign_id}", params=query, headers=headers
        )
        included = _index_included(payload)
        campaign = _build_campaign(_data(payload), included)
        # benefits + creator only appear here, not in list_my_campaigns
        primary = _data(payload)
        campaign["benefits"] = [
            {"id": b["id"], **(b.get("attributes") or {})}
            for ref in _related_list(primary, "benefits")
            for b in [included.get(("benefit", ref["id"]))]
            if b
        ]
        creator_ref = _related_one(primary, "creator")
        if creator_ref:
            creator = included.get(("user", creator_ref["id"]))
            if creator:
                campaign["creator"] = {
                    "id": creator.get("id"),
                    **(creator.get("attributes") or {}),
                }
        return campaign

    def _list_tiers(self, params: dict, credentials: dict) -> dict:
        campaign_id = _segment(params, "campaign_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "tiers"),
            ("fields[tier]", _TIER_FIELDS),
        ]
        payload = http.get_json(
            f"/campaigns/{campaign_id}", params=query, headers=headers
        )
        included = _index_included(payload)
        primary = _data(payload)
        return {
            "tiers": [
                {"id": t["id"], **(t.get("attributes") or {})}
                for ref in _related_list(primary, "tiers")
                for t in [included.get(("tier", ref["id"]))]
                if t
            ]
        }

    def _list_goals(self, params: dict, credentials: dict) -> dict:
        campaign_id = _segment(params, "campaign_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "goals"),
            ("fields[goal]", _GOAL_FIELDS),
        ]
        payload = http.get_json(
            f"/campaigns/{campaign_id}", params=query, headers=headers
        )
        included = _index_included(payload)
        primary = _data(payload)
        return {
            "goals": [
                {"id": g["id"], **(g.get("attributes") or {})}
                for ref in _related_list(primary, "goals")
                for g in [included.get(("goal", ref["id"]))]
                if g
            ]
        }

    def _list_benefits(self, params: dict, credentials: dict) -> dict:
        campaign_id = _segment(params, "campaign_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "benefits,benefits.tiers"),
            ("fields[benefit]", _BENEFIT_FIELDS),
            ("fields[tier]", "title,amount_cents"),
        ]
        payload = http.get_json(
            f"/campaigns/{campaign_id}", params=query, headers=headers
        )
        included = _index_included(payload)
        benefits = []
        for ref in _related_list(_data(payload), "benefits"):
            b = included.get(("benefit", ref["id"]))
            if not b:
                continue
            benefits.append(
                {
                    "id": b["id"],
                    **(b.get("attributes") or {}),
                    "tier_ids": [t["id"] for t in _related_list(b, "tiers")],
                }
            )
        return {"benefits": benefits}

    # -- Members --------------------------------------------------------------

    def _list_members(self, params: dict, credentials: dict) -> dict:
        campaign_id = _segment(params, "campaign_id")
        with_history = bool(params.get("include_pledge_history"))
        page_size = _clamp(
            params.get("page_size", 100), 1, 500 if with_history else 1000
        )
        http, headers = self._http(credentials)
        includes = "currently_entitled_tiers,user"
        if with_history:
            includes += ",pledge_history"
        query: list[tuple[str, str]] = [
            ("include", includes),
            ("fields[member]", _MEMBER_FIELDS),
            ("fields[tier]", "title,amount_cents"),
            ("fields[user]", _USER_FIELDS),
            ("page[count]", str(page_size)),
        ]
        if with_history:
            query.append(("fields[pledge-event]", _PLEDGE_EVENT_FIELDS))
        if params.get("patron_status"):
            query.append(("filter[patron_status]", str(params["patron_status"])))
        if params.get("cursor"):
            query.append(("page[cursor]", str(params["cursor"])))

        payload = http.get_json(
            f"/campaigns/{campaign_id}/members", params=query, headers=headers
        )
        included = _index_included(payload)
        members = []
        for m in _data_list(payload):
            member = _build_member(m, included)
            if with_history:
                member["pledge_history"] = _pledge_history(m, included)
            members.append(member)
        return {
            "members": members,
            "cursor": _next_cursor(payload),
        }

    def _get_member(self, params: dict, credentials: dict) -> dict:
        member_id = _segment(params, "member_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "currently_entitled_tiers,user,address,pledge_history"),
            ("fields[member]", _MEMBER_FIELDS),
            ("fields[tier]", "title,amount_cents"),
            ("fields[user]", _USER_FIELDS),
            (
                "fields[address]",
                "addressee,line_1,line_2,postal_code,city,state,country,phone_number",
            ),
            ("fields[pledge-event]", _PLEDGE_EVENT_FIELDS),
        ]
        payload = http.get_json(f"/members/{member_id}", params=query, headers=headers)
        included = _index_included(payload)
        member = _build_member(_data(payload), included)
        primary = _data(payload)

        address_ref = _related_one(primary, "address")
        if address_ref:
            address = included.get(("address", address_ref["id"]))
            if address:
                member["address"] = {
                    "id": address.get("id"),
                    **(address.get("attributes") or {}),
                }

        member["pledge_history"] = _pledge_history(primary, included)
        return member

    # -- Posts ----------------------------------------------------------------

    def _list_posts(self, params: dict, credentials: dict) -> dict:
        campaign_id = _segment(params, "campaign_id")
        page_size = _clamp(params.get("page_size", 20), 1, 100)
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "user,tiers"),
            ("fields[post]", _POST_FIELDS),
            ("fields[tier]", "title,amount_cents"),
            ("fields[user]", _USER_FIELDS),
            ("page[count]", str(page_size)),
        ]
        if params.get("cursor"):
            query.append(("page[cursor]", str(params["cursor"])))

        payload = http.get_json(
            f"/campaigns/{campaign_id}/posts", params=query, headers=headers
        )
        posts = []
        for p in _data_list(payload):
            attrs = p.get("attributes") or {}
            posts.append(
                {
                    "id": p.get("id"),
                    "title": attrs.get("title"),
                    "content_html": attrs.get("content"),
                    "published_at": attrs.get("published_at"),
                    "url": attrs.get("url"),
                    "is_public": attrs.get("is_public"),
                    "is_paid": attrs.get("is_paid"),
                    "post_type": attrs.get("post_type"),
                    "tier_ids": [t["id"] for t in _related_list(p, "tiers")],
                }
            )
        return {"posts": posts, "cursor": _next_cursor(payload)}

    def _get_post(self, params: dict, credentials: dict) -> dict:
        post_id = _segment(params, "post_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "tiers,user"),
            ("fields[post]", _POST_DETAIL_FIELDS),
            ("fields[tier]", "title,amount_cents"),
            ("fields[user]", _USER_FIELDS),
        ]
        payload = http.get_json(f"/posts/{post_id}", params=query, headers=headers)
        primary = _data(payload)
        attrs = primary.get("attributes") or {}
        return {
            "id": primary.get("id"),
            "title": attrs.get("title"),
            "content_html": attrs.get("content"),
            "embed": attrs.get("embed_data"),
            "published_at": attrs.get("published_at"),
            "url": attrs.get("url"),
            "is_public": attrs.get("is_public"),
            "is_paid": attrs.get("is_paid"),
            "post_type": attrs.get("post_type"),
            "tier_ids": [t["id"] for t in _related_list(primary, "tiers")],
        }

    # -- Lives ----------------------------------------------------------------

    def _list_live_access_rules(self, params: dict, credentials: dict) -> dict:
        campaign_id = _segment(params, "campaign_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "live_access_rules,live_access_rules.tier"),
            ("fields[access-rule]", _ACCESS_RULE_FIELDS),
            ("fields[tier]", "title,amount_cents"),
        ]
        payload = http.get_json(
            f"/campaigns/{campaign_id}", params=query, headers=headers
        )
        included = _index_included(payload)
        rules = []
        for ref in _related_list(_data(payload), "live_access_rules"):
            rule = included.get((ref.get("type"), ref.get("id"))) or ref
            attrs = rule.get("attributes") or {}
            tier_ref = _related_one(rule, "tier")
            tier = included.get(("tier", tier_ref["id"])) if tier_ref else None
            tier_attrs = (tier or {}).get("attributes") or {}
            rules.append(
                {
                    "id": rule.get("id"),
                    "access_rule_type": attrs.get("access_rule_type"),
                    "tier_id": tier_ref["id"] if tier_ref else None,
                    "tier_title": tier_attrs.get("title"),
                    "tier_amount_cents": tier_attrs.get("amount_cents"),
                }
            )
        return {"access_rules": rules}

    def _create_live(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        state = params.get("state") or "pre_live"
        if state not in ("pre_live", "live"):
            raise ExecutionError(BAD_REQUEST, "state must be pre_live or live")
        rule_ids = params.get("live_access_rule_ids") or []
        if not rule_ids:
            raise ExecutionError(
                BAD_REQUEST, "create_live requires at least one live_access_rule_id"
            )
        attributes: dict[str, Any] = {
            "title": str(title),
            "state": state,
            "live_access_rule_ids": [_rule_id(r) for r in rule_ids],
        }
        if params.get("description"):
            attributes["description"] = str(params["description"])
        if state == "pre_live":
            attributes["scheduled_for"] = str(_required(params, "scheduled_for"))
        elif params.get("scheduled_for"):
            attributes["scheduled_for"] = str(params["scheduled_for"])
        body = {"data": {"type": "live", "attributes": attributes}}
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/lives",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        # stream_key is returned here so the creator can configure their encoder.
        return _build_live(_data(payload))

    def _get_live(self, params: dict, credentials: dict) -> dict:
        live_id = _segment(params, "live_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/lives/{live_id}",
            params=[
                ("include", "campaign,live_access_rules"),
                ("fields[live]", _LIVE_FIELDS),
            ],
            headers=headers,
        )
        # stream_key: RTMP publish credential; masked so readers cannot hijack the stream.
        return scrub.mask(_build_live(_data(payload)), "stream_key")

    def _update_live_state(self, params: dict, credentials: dict) -> dict:
        path_id = _segment(params, "live_id")
        live_id = str(params["live_id"])
        state = _required(params, "state")
        if state not in _LIVE_TRANSITIONS:
            raise ExecutionError(BAD_REQUEST, "state must be live or live_ended")
        body = {"data": {"type": "live", "id": live_id, "attributes": {"state": state}}}
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/lives/{path_id}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        payload = resp.json() if resp.content else None
        live = _build_live(_data(payload))
        live["id"] = live["id"] or live_id
        live["state"] = live["state"] or state
        # stream_key: RTMP publish credential; only create_live returns it.
        return scrub.drop(live, ["stream_key"])

    # -- Webhooks -------------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("include", "campaign"),
            ("fields[webhook]", _WEBHOOK_FIELDS),
        ]
        payload = http.get_json("/webhooks", params=query, headers=headers)
        webhooks = []
        for w in _data_list(payload):
            attrs = w.get("attributes") or {}
            campaign_ref = _related_one(w, "campaign")
            webhooks.append(
                {
                    "id": w.get("id"),
                    "campaign_id": campaign_ref["id"] if campaign_ref else None,
                    "triggers": attrs.get("triggers", []),
                    "uri": attrs.get("uri"),
                    "paused": attrs.get("paused"),
                    "last_attempted_at": attrs.get("last_attempted_at"),
                    "num_consecutive_times_failed": attrs.get(
                        "num_consecutive_times_failed"
                    ),
                }
            )
        # Patreon's /webhooks echoes the per-webhook `secret` (HMAC key) on the
        # listing endpoint. Listing existing webhooks must not let an agent
        # forge signed payloads — secret is returned only by create_webhook.
        # See specs/connector-response-scrubbing.md.
        return {"webhooks": [scrub.drop(w, ["secret"]) for w in webhooks]}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        campaign_id = _required(params, "campaign_id")
        uri = _required(params, "uri")
        triggers = params.get("triggers") or []
        if not triggers:
            raise ExecutionError(
                BAD_REQUEST, "create_webhook requires at least one trigger"
            )
        body = {
            "data": {
                "type": "webhook",
                "attributes": {"triggers": list(triggers), "uri": uri},
                "relationships": {
                    "campaign": {"data": {"type": "campaign", "id": str(campaign_id)}}
                },
            }
        }
        http, headers = self._http(credentials)
        payload = http.post_json(
            "/webhooks",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        primary = _data(payload) or {}
        attrs = primary.get("attributes") or {}
        # The signing secret is intentionally returned to the caller of
        # create_webhook so downstream HMAC verification can be wired up.
        return {
            "id": primary.get("id"),
            "uri": attrs.get("uri"),
            "triggers": attrs.get("triggers", []),
            "secret": attrs.get("secret"),
        }

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        path_id = _segment(params, "webhook_id")
        webhook_id = str(params["webhook_id"])
        attributes: dict[str, Any] = {}
        if "triggers" in params and params["triggers"] is not None:
            if not params["triggers"]:
                raise ExecutionError(
                    BAD_REQUEST, "update_webhook triggers cannot be empty"
                )
            attributes["triggers"] = list(params["triggers"])
        if params.get("uri"):
            attributes["uri"] = str(params["uri"])
        if "paused" in params and params["paused"] is not None:
            attributes["paused"] = bool(params["paused"])
        if not attributes:
            raise ExecutionError(
                BAD_REQUEST,
                "update_webhook needs at least one of triggers, uri, paused",
            )
        body = {"data": {"type": "webhook", "id": webhook_id, "attributes": attributes}}
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/webhooks/{path_id}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        payload = resp.json() if resp.content else None
        primary = _data(payload)
        attrs = primary.get("attributes") or {}
        campaign_ref = _related_one(primary, "campaign")
        return {
            "id": primary.get("id") or webhook_id,
            "campaign_id": campaign_ref["id"] if campaign_ref else None,
            "triggers": attrs.get("triggers", attributes.get("triggers", [])),
            "uri": attrs.get("uri", attributes.get("uri")),
            "paused": attrs.get("paused", attributes.get("paused")),
            "last_attempted_at": attrs.get("last_attempted_at"),
            "num_consecutive_times_failed": attrs.get("num_consecutive_times_failed"),
        }

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        path_id = _segment(params, "webhook_id")
        http, headers = self._http(credentials)
        http.delete(f"/webhooks/{path_id}", headers=headers)
        return {"ok": True, "webhook_id": str(params["webhook_id"])}


# ---- Module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _segment(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if value in (".", "..") or "/" in value or "?" in value or "#" in value:
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {value!r}")
    return quote(value, safe="")


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


# JSON:API plumbing ----------------------------------------------------------


def _data(payload: Optional[dict]) -> dict:
    return (payload or {}).get("data") or {}


def _data_list(payload: Optional[dict]) -> list[dict]:
    data = (payload or {}).get("data")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    return []


def _index_included(payload: Optional[dict]) -> dict:
    """Index ``included`` by ``(type, id)`` for O(1) lookup."""
    out: dict[tuple[str, str], dict] = {}
    for item in (payload or {}).get("included") or []:
        t = item.get("type")
        i = item.get("id")
        if t and i:
            out[(t, i)] = item
    return out


def _related_one(resource: dict, name: str) -> Optional[dict]:
    rel = (resource.get("relationships") or {}).get(name) or {}
    data = rel.get("data")
    if isinstance(data, dict):
        return data
    return None


def _related_list(resource: dict, name: str) -> list[dict]:
    rel = (resource.get("relationships") or {}).get(name) or {}
    data = rel.get("data")
    if isinstance(data, list):
        return data
    return []


def _next_cursor(payload: Optional[dict]) -> Optional[str]:
    cursors = (((payload or {}).get("meta") or {}).get("pagination") or {}).get(
        "cursors"
    ) or {}
    return cursors.get("next")


def _build_campaign(c: dict, included: dict) -> dict:
    attrs = c.get("attributes") or {}
    out = {"id": c.get("id"), **attrs}
    out["tiers"] = [
        {"id": t["id"], **(t.get("attributes") or {})}
        for ref in _related_list(c, "tiers")
        for t in [included.get(("tier", ref["id"]))]
        if t
    ]
    out["goals"] = [
        {"id": g["id"], **(g.get("attributes") or {})}
        for ref in _related_list(c, "goals")
        for g in [included.get(("goal", ref["id"]))]
        if g
    ]
    return out


def _rule_id(value: Any) -> Any:
    text = str(value)
    return int(text) if text.isdigit() else text


def _build_live(primary: dict) -> dict:
    attrs = primary.get("attributes") or {}
    campaign_ref = _related_one(primary, "campaign")
    return {
        "id": primary.get("id"),
        "title": attrs.get("title"),
        "description": attrs.get("description"),
        "state": attrs.get("state"),
        "scheduled_for": attrs.get("scheduled_for"),
        "rtmp_url": attrs.get("rtmp_url"),
        "stream_key": attrs.get("stream_key"),
        "campaign_id": campaign_ref["id"] if campaign_ref else None,
        "live_access_rule_ids": [
            r["id"] for r in _related_list(primary, "live_access_rules")
        ],
    }


def _pledge_history(member: dict, included: dict) -> list[dict]:
    return [
        {"id": ev["id"], **(ev.get("attributes") or {})}
        for ref in _related_list(member, "pledge_history")
        for ev in [included.get(("pledge-event", ref["id"]))]
        if ev
    ]


def _build_member(m: dict, included: dict) -> dict:
    attrs = m.get("attributes") or {}
    out = {"id": m.get("id"), **attrs}

    user_ref = _related_one(m, "user")
    if user_ref:
        user = included.get(("user", user_ref["id"]))
        if user:
            user_attrs = user.get("attributes") or {}
            out["user"] = {"id": user.get("id"), **user_attrs}

    tier_refs = _related_list(m, "currently_entitled_tiers")
    titles: list[str] = []
    tier_ids: list[str] = []
    for ref in tier_refs:
        tier_ids.append(ref["id"])
        tier = included.get(("tier", ref["id"]))
        if tier:
            title = (tier.get("attributes") or {}).get("title")
            if title:
                titles.append(title)
    out["currently_entitled_tier_ids"] = tier_ids
    out["currently_entitled_tier_titles"] = titles
    return out


def _flatten_identity(payload: dict) -> dict:
    primary = _data(payload)
    attrs = primary.get("attributes") or {}
    included = _index_included(payload)
    out = {
        "id": primary.get("id"),
        "email": attrs.get("email"),
        "full_name": attrs.get("full_name"),
        "image_url": attrs.get("image_url"),
        "thumb_url": attrs.get("thumb_url"),
        "is_email_verified": attrs.get("is_email_verified"),
        "url": attrs.get("url"),
    }
    memberships = []
    for rel in _related_list(primary, "memberships"):
        member = included.get((rel["type"], rel["id"]))
        if not member:
            continue
        m_attrs = member.get("attributes") or {}
        campaign_ref = _related_one(member, "campaign")
        tier_refs = _related_list(member, "currently_entitled_tiers")
        tier_titles: list[str] = []
        for tref in tier_refs:
            tier = included.get(("tier", tref["id"]))
            if tier:
                title = (tier.get("attributes") or {}).get("title")
                if title:
                    tier_titles.append(title)
        memberships.append(
            {
                "member_id": member.get("id"),
                "campaign_id": campaign_ref["id"] if campaign_ref else None,
                "tier_ids": [t["id"] for t in tier_refs],
                "currently_entitled_tier_titles": tier_titles,
                "patron_status": m_attrs.get("patron_status"),
            }
        )
    out["memberships"] = memberships
    return out
