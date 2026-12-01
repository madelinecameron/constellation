"""Intercom (REST API v2.13) provider adapter — pure business logic.

Capability map:
    intercom.list_admins               -> GET    /admins
    intercom.list_teams                -> GET    /teams
    intercom.list_tags                 -> GET    /tags
    intercom.list_conversations        -> GET    /conversations
    intercom.search_conversations      -> POST   /conversations/search
    intercom.get_conversation          -> GET    /conversations/{id}
    intercom.reply_conversation        -> POST   /conversations/{id}/reply
    intercom.add_note                  -> POST   /conversations/{id}/reply (note)
    intercom.assign_conversation       -> POST   /conversations/{id}/parts (assignment)
    intercom.close_conversation        -> POST   /conversations/{id}/parts (close/open/snoozed)
    intercom.tag_conversation          -> POST/DELETE /conversations/{id}/tags
    intercom.search_contacts           -> POST   /contacts/search
    intercom.get_contact               -> GET    /contacts/{id}
    intercom.update_contact            -> PUT    /contacts/{id}
    intercom.create_contact            -> POST   /contacts
    intercom.send_outbound_message     -> POST   /messages
    intercom.search_articles           -> GET    /articles/search
    intercom.list_articles             -> GET    /articles
    intercom.get_article               -> GET    /articles/{id}
    intercom.list_tickets              -> POST   /tickets/search
    intercom.get_ticket                -> GET    /tickets/{id}
    intercom.list_ticket_types         -> GET    /ticket_types
    intercom.create_ticket             -> POST   /tickets
    intercom.update_ticket             -> PUT    /tickets/{id}
    intercom.list_companies            -> POST   /companies/list
    intercom.get_company               -> GET    /companies/{id}
    intercom.list_segments             -> GET    /segments
    intercom.get_me                    -> GET    /me
    intercom.get_admin                     -> GET    /admins/{id}
    intercom.set_admin_away                -> PUT    /admins/{id}/away
    intercom.list_admin_activity_logs      -> GET    /admins/activity_logs
    intercom.get_team                      -> GET    /teams/{id}
    intercom.list_contacts                 -> GET    /contacts
    intercom.find_contact_by_external_id   -> GET    /contacts/find_by_external_id/{id}
    intercom.delete_contact                -> DELETE /contacts/{id}
    intercom.merge_contacts                -> POST   /contacts/merge
    intercom.archive_contact               -> POST   /contacts/{id}/archive
    intercom.unarchive_contact             -> POST   /contacts/{id}/unarchive
    intercom.block_contact                 -> POST   /contacts/{id}/block
    intercom.list_contact_companies        -> GET    /contacts/{id}/companies
    intercom.attach_contact_company        -> POST   /contacts/{id}/companies
    intercom.detach_contact_company        -> DELETE /contacts/{id}/companies/{id}
    intercom.list_contact_notes            -> GET    /contacts/{id}/notes
    intercom.create_contact_note           -> POST   /contacts/{id}/notes
    intercom.get_note                      -> GET    /notes/{id}
    intercom.list_contact_segments         -> GET    /contacts/{id}/segments
    intercom.list_contact_tags             -> GET    /contacts/{id}/tags
    intercom.tag_contact                   -> POST   /contacts/{id}/tags
    intercom.untag_contact                 -> DELETE /contacts/{id}/tags/{id}
    intercom.list_subscription_types       -> GET    /subscription_types
    intercom.list_contact_subscriptions    -> GET    /contacts/{id}/subscriptions
    intercom.add_contact_subscription      -> POST   /contacts/{id}/subscriptions
    intercom.remove_contact_subscription   -> DELETE /contacts/{id}/subscriptions/{id}
    intercom.create_conversation           -> POST   /conversations
    intercom.update_conversation           -> PUT    /conversations/{id}
    intercom.delete_conversation           -> DELETE /conversations/{id}
    intercom.redact_conversation_part      -> POST   /conversations/redact
    intercom.attach_conversation_contact   -> POST   /conversations/{id}/customers
    intercom.detach_conversation_contact   -> DELETE /conversations/{id}/customers/{id}
    intercom.convert_conversation_to_ticket -> POST /conversations/{id}/convert
    intercom.get_tag                       -> GET    /tags/{id}
    intercom.create_or_update_tag          -> POST   /tags
    intercom.delete_tag                    -> DELETE /tags/{id}
    intercom.tag_companies                 -> POST   /tags
    intercom.tag_contacts_bulk             -> POST   /tags
    intercom.tag_ticket                    -> POST   /tickets/{id}/tags
    intercom.untag_ticket                  -> DELETE /tickets/{id}/tags/{id}
    intercom.search_tickets                -> POST   /tickets/search
    intercom.reply_ticket                  -> POST   /tickets/{id}/reply
    intercom.delete_ticket                 -> DELETE /tickets/{id}
    intercom.list_ticket_states            -> GET    /ticket_states
    intercom.get_ticket_type               -> GET    /ticket_types/{id}
    intercom.create_ticket_type            -> POST   /ticket_types
    intercom.update_ticket_type            -> PUT    /ticket_types/{id}
    intercom.create_ticket_type_attribute  -> POST   /ticket_types/{id}/attributes
    intercom.update_ticket_type_attribute  -> PUT    /ticket_types/{id}/attributes/{id}
    intercom.find_company                  -> GET    /companies
    intercom.create_or_update_company      -> POST   /companies
    intercom.update_company                -> PUT    /companies/{id}
    intercom.delete_company                -> DELETE /companies/{id}
    intercom.scroll_companies              -> GET    /companies/scroll
    intercom.list_company_contacts         -> GET    /companies/{id}/contacts
    intercom.list_company_segments         -> GET    /companies/{id}/segments
    intercom.get_segment                   -> GET    /segments/{id}
    intercom.create_article                -> POST   /articles
    intercom.update_article                -> PUT    /articles/{id}
    intercom.delete_article                -> DELETE /articles/{id}
    intercom.list_help_centers             -> GET    /help_center/help_centers
    intercom.get_help_center               -> GET    /help_center/help_centers/{id}
    intercom.list_collections              -> GET    /help_center/collections
    intercom.get_collection                -> GET    /help_center/collections/{id}
    intercom.create_collection             -> POST   /help_center/collections
    intercom.update_collection             -> PUT    /help_center/collections/{id}
    intercom.delete_collection             -> DELETE /help_center/collections/{id}
    intercom.list_internal_articles        -> GET    /internal_articles
    intercom.get_internal_article          -> GET    /internal_articles/{id}
    intercom.create_internal_article       -> POST   /internal_articles
    intercom.update_internal_article       -> PUT    /internal_articles/{id}
    intercom.delete_internal_article       -> DELETE /internal_articles/{id}
    intercom.search_internal_articles      -> GET    /internal_articles/search
    intercom.list_news_items               -> GET    /news/news_items
    intercom.get_news_item                 -> GET    /news/news_items/{id}
    intercom.create_news_item              -> POST   /news/news_items
    intercom.update_news_item              -> PUT    /news/news_items/{id}
    intercom.delete_news_item              -> DELETE /news/news_items/{id}
    intercom.list_newsfeeds                -> GET    /news/newsfeeds
    intercom.get_newsfeed                  -> GET    /news/newsfeeds/{id}
    intercom.list_newsfeed_items           -> GET    /news/newsfeeds/{id}/items
    intercom.list_data_attributes          -> GET    /data_attributes
    intercom.create_data_attribute         -> POST   /data_attributes
    intercom.update_data_attribute         -> PUT    /data_attributes/{id}
    intercom.list_data_events              -> GET    /events
    intercom.submit_data_event             -> POST   /events
    intercom.create_data_event_summaries   -> POST   /events/summaries
    intercom.upsert_custom_object_instance -> POST   /custom_object_instances/{type}
    intercom.find_custom_object_instance   -> GET    /custom_object_instances/{type}
    intercom.get_custom_object_instance    -> GET    /custom_object_instances/{type}/{id}
    intercom.delete_custom_object_instance -> DELETE /custom_object_instances/{type}/{id}
    intercom.create_data_export            -> POST   /export/content/data
    intercom.get_data_export               -> GET    /export/content/data/{id}
    intercom.cancel_data_export            -> POST   /export/cancel/{id}
    intercom.get_visitor                   -> GET    /visitors
    intercom.update_visitor                -> PUT    /visitors
    intercom.convert_visitor               -> POST   /visitors/convert
    intercom.create_phone_call_redirect    -> POST   /phone_call_redirects
    intercom.list_content_import_sources   -> GET    /ai/content_import_sources
    intercom.get_content_import_source     -> GET    /ai/content_import_sources/{id}
    intercom.create_content_import_source  -> POST   /ai/content_import_sources
    intercom.update_content_import_source  -> PUT    /ai/content_import_sources/{id}
    intercom.delete_content_import_source  -> DELETE /ai/content_import_sources/{id}
    intercom.list_external_pages           -> GET    /ai/external_pages
    intercom.get_external_page             -> GET    /ai/external_pages/{id}
    intercom.create_external_page          -> POST   /ai/external_pages
    intercom.update_external_page          -> PUT    /ai/external_pages/{id}
    intercom.delete_external_page          -> DELETE /ai/external_pages/{id}

Notes:
    - Auth: OAuth 2.0 Bearer. Pass ``access_token`` in credentials. Intercom
      tokens are long-lived (no refresh dance), but we accept the standard
      OAuth credential shape so the backend layer is consistent.
    - **Region routing.** Intercom hosts customers in US/EU/AU regions. The
      base host is derived from the credentials ``region`` field (set at
      connect time from ``/me.app.region``) or falls back to US.
    - **API version pinning.** Every request sends ``Intercom-Version: 2.13``.
    - **Permissions are app-scoped, not per-token.** The token inherits every
      permission configured in the Intercom Developer Hub. Capability
      ``required_scopes`` are advisory documentation, not a runtime gate.
"""

from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

INTERCOM_API_VERSION = "2.13"

REGION_HOSTS = {
    "US": "https://api.intercom.io",
    "EU": "https://api.eu.intercom.io",
    "AU": "https://api.au.intercom.io",
}
DEFAULT_REGION = "US"


class IntercomAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "intercom.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "intercom.list_admins": self._list_admins,
            "intercom.list_teams": self._list_teams,
            "intercom.list_tags": self._list_tags,
            "intercom.list_conversations": self._list_conversations,
            "intercom.search_conversations": self._search_conversations,
            "intercom.get_conversation": self._get_conversation,
            "intercom.reply_conversation": self._reply_conversation,
            "intercom.add_note": self._add_note,
            "intercom.assign_conversation": self._assign_conversation,
            "intercom.close_conversation": self._close_conversation,
            "intercom.tag_conversation": self._tag_conversation,
            "intercom.search_contacts": self._search_contacts,
            "intercom.get_contact": self._get_contact,
            "intercom.update_contact": self._update_contact,
            "intercom.create_contact": self._create_contact,
            "intercom.send_outbound_message": self._send_outbound_message,
            "intercom.search_articles": self._search_articles,
            "intercom.list_articles": self._list_articles,
            "intercom.get_article": self._get_article,
            "intercom.list_tickets": self._list_tickets,
            "intercom.get_ticket": self._get_ticket,
            "intercom.list_ticket_types": self._list_ticket_types,
            "intercom.create_ticket": self._create_ticket,
            "intercom.update_ticket": self._update_ticket,
            "intercom.list_companies": self._list_companies,
            "intercom.get_company": self._get_company,
            "intercom.list_segments": self._list_segments,
            "intercom.get_me": self._get_me,
            "intercom.get_admin": self._get_admin,
            "intercom.set_admin_away": self._set_admin_away,
            "intercom.list_admin_activity_logs": self._list_admin_activity_logs,
            "intercom.get_team": self._get_team,
            "intercom.list_contacts": self._list_contacts,
            "intercom.find_contact_by_external_id": self._find_contact_by_external_id,
            "intercom.delete_contact": self._delete_contact,
            "intercom.merge_contacts": self._merge_contacts,
            "intercom.archive_contact": self._archive_contact,
            "intercom.unarchive_contact": self._unarchive_contact,
            "intercom.block_contact": self._block_contact,
            "intercom.list_contact_companies": self._list_contact_companies,
            "intercom.attach_contact_company": self._attach_contact_company,
            "intercom.detach_contact_company": self._detach_contact_company,
            "intercom.list_contact_notes": self._list_contact_notes,
            "intercom.create_contact_note": self._create_contact_note,
            "intercom.get_note": self._get_note,
            "intercom.list_contact_segments": self._list_contact_segments,
            "intercom.list_contact_tags": self._list_contact_tags,
            "intercom.tag_contact": self._tag_contact,
            "intercom.untag_contact": self._untag_contact,
            "intercom.list_subscription_types": self._list_subscription_types,
            "intercom.list_contact_subscriptions": self._list_contact_subscriptions,
            "intercom.add_contact_subscription": self._add_contact_subscription,
            "intercom.remove_contact_subscription": self._remove_contact_subscription,
            "intercom.create_conversation": self._create_conversation,
            "intercom.update_conversation": self._update_conversation,
            "intercom.delete_conversation": self._delete_conversation,
            "intercom.redact_conversation_part": self._redact_conversation_part,
            "intercom.attach_conversation_contact": self._attach_conversation_contact,
            "intercom.detach_conversation_contact": self._detach_conversation_contact,
            "intercom.convert_conversation_to_ticket": self._convert_conversation_to_ticket,
            "intercom.get_tag": self._get_tag,
            "intercom.create_or_update_tag": self._create_or_update_tag,
            "intercom.delete_tag": self._delete_tag,
            "intercom.tag_companies": self._tag_companies,
            "intercom.tag_contacts_bulk": self._tag_contacts_bulk,
            "intercom.tag_ticket": self._tag_ticket,
            "intercom.untag_ticket": self._untag_ticket,
            "intercom.search_tickets": self._search_tickets,
            "intercom.reply_ticket": self._reply_ticket,
            "intercom.delete_ticket": self._delete_ticket,
            "intercom.list_ticket_states": self._list_ticket_states,
            "intercom.get_ticket_type": self._get_ticket_type,
            "intercom.create_ticket_type": self._create_ticket_type,
            "intercom.update_ticket_type": self._update_ticket_type,
            "intercom.create_ticket_type_attribute": self._create_ticket_type_attribute,
            "intercom.update_ticket_type_attribute": self._update_ticket_type_attribute,
            "intercom.find_company": self._find_company,
            "intercom.create_or_update_company": self._create_or_update_company,
            "intercom.update_company": self._update_company,
            "intercom.delete_company": self._delete_company,
            "intercom.scroll_companies": self._scroll_companies,
            "intercom.list_company_contacts": self._list_company_contacts,
            "intercom.list_company_segments": self._list_company_segments,
            "intercom.get_segment": self._get_segment,
            "intercom.create_article": self._create_article,
            "intercom.update_article": self._update_article,
            "intercom.delete_article": self._delete_article,
            "intercom.list_help_centers": self._list_help_centers,
            "intercom.get_help_center": self._get_help_center,
            "intercom.list_collections": self._list_collections,
            "intercom.get_collection": self._get_collection,
            "intercom.create_collection": self._create_collection,
            "intercom.update_collection": self._update_collection,
            "intercom.delete_collection": self._delete_collection,
            "intercom.list_internal_articles": self._list_internal_articles,
            "intercom.get_internal_article": self._get_internal_article,
            "intercom.create_internal_article": self._create_internal_article,
            "intercom.update_internal_article": self._update_internal_article,
            "intercom.delete_internal_article": self._delete_internal_article,
            "intercom.search_internal_articles": self._search_internal_articles,
            "intercom.list_news_items": self._list_news_items,
            "intercom.get_news_item": self._get_news_item,
            "intercom.create_news_item": self._create_news_item,
            "intercom.update_news_item": self._update_news_item,
            "intercom.delete_news_item": self._delete_news_item,
            "intercom.list_newsfeeds": self._list_newsfeeds,
            "intercom.get_newsfeed": self._get_newsfeed,
            "intercom.list_newsfeed_items": self._list_newsfeed_items,
            "intercom.list_data_attributes": self._list_data_attributes,
            "intercom.create_data_attribute": self._create_data_attribute,
            "intercom.update_data_attribute": self._update_data_attribute,
            "intercom.list_data_events": self._list_data_events,
            "intercom.submit_data_event": self._submit_data_event,
            "intercom.create_data_event_summaries": self._create_data_event_summaries,
            "intercom.upsert_custom_object_instance": self._upsert_custom_object_instance,
            "intercom.find_custom_object_instance": self._find_custom_object_instance,
            "intercom.get_custom_object_instance": self._get_custom_object_instance,
            "intercom.delete_custom_object_instance": self._delete_custom_object_instance,
            "intercom.create_data_export": self._create_data_export,
            "intercom.get_data_export": self._get_data_export,
            "intercom.cancel_data_export": self._cancel_data_export,
            "intercom.get_visitor": self._get_visitor,
            "intercom.update_visitor": self._update_visitor,
            "intercom.convert_visitor": self._convert_visitor,
            "intercom.create_phone_call_redirect": self._create_phone_call_redirect,
            "intercom.list_content_import_sources": self._list_content_import_sources,
            "intercom.get_content_import_source": self._get_content_import_source,
            "intercom.create_content_import_source": self._create_content_import_source,
            "intercom.update_content_import_source": self._update_content_import_source,
            "intercom.delete_content_import_source": self._delete_content_import_source,
            "intercom.list_external_pages": self._list_external_pages,
            "intercom.get_external_page": self._get_external_page,
            "intercom.create_external_page": self._create_external_page,
            "intercom.update_external_page": self._update_external_page,
            "intercom.delete_external_page": self._delete_external_page,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing --------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        region = (credentials.get("region") or DEFAULT_REGION).upper()
        base_url = REGION_HOSTS.get(region, REGION_HOSTS[DEFAULT_REGION])
        token_type = credentials.get("token_type") or "Bearer"
        headers = {
            "Authorization": f"{token_type} {token}",
            "Accept": "application/json",
            "Intercom-Version": INTERCOM_API_VERSION,
        }
        return self._http_factory(base_url), headers

    def _json_headers(self, headers: dict) -> dict:
        return {**headers, "Content-Type": "application/json"}

    # -- Resolver feeds -------------------------------------------------------

    def _list_admins(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        resp = http.get_json("/admins", headers=h)
        return {
            "admins": [
                {
                    "id": a.get("id"),
                    "name": a.get("name"),
                    "email": a.get("email"),
                    "away_mode_enabled": a.get("away_mode_enabled"),
                    "team_ids": a.get("team_ids") or [],
                }
                for a in (resp.get("admins") or [])
            ]
        }

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        resp = http.get_json("/teams", headers=h)
        return {
            "teams": [
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "admin_ids": t.get("admin_ids") or [],
                }
                for t in (resp.get("teams") or [])
            ]
        }

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        resp = http.get_json("/tags", headers=h)
        return {
            "tags": [
                {"id": t.get("id"), "name": t.get("name"), "type": t.get("type")}
                for t in (resp.get("data") or resp.get("tags") or [])
            ]
        }

    # -- Conversations: list / search / get -----------------------------------

    def _list_conversations(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("per_page", str(_clamp(params.get("per_page", 50), 1, 150))),
        ]
        state = params.get("state")
        if state:
            query.append(("state", state))
        if params.get("admin_id"):
            query.append(("admin_assignee_id", str(params["admin_id"])))
        if params.get("team_id"):
            query.append(("team_assignee_id", str(params["team_id"])))
        if params.get("starting_after"):
            query.append(("starting_after", params["starting_after"]))
        resp = http.get_json("/conversations", params=query, headers=h)
        return {
            "conversations": [
                _strip_conversation(c) for c in (resp.get("conversations") or [])
            ],
            "total_count": resp.get("total_count"),
            "pages": resp.get("pages") or {},
        }

    def _search_conversations(self, params: dict, credentials: dict) -> dict:
        query = _required(params, "query")
        http, h = self._http(credentials)
        body: dict = {"query": query}
        pagination: dict = {}
        if params.get("per_page") is not None:
            pagination["per_page"] = _clamp(params["per_page"], 1, 150)
        if params.get("starting_after"):
            pagination["starting_after"] = params["starting_after"]
        if pagination:
            body["pagination"] = pagination
        resp = http.post(
            "/conversations/search", json=body, headers=self._json_headers(h)
        ).json()
        return {
            "conversations": [
                _strip_conversation(c) for c in (resp.get("conversations") or [])
            ],
            "total_count": resp.get("total_count"),
            "pages": resp.get("pages") or {},
        }

    def _get_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _required(params, "conversation_id")
        http, h = self._http(credentials)
        query: list[tuple[str, str]] = []
        display_as = params.get("display_as")
        if display_as:
            query.append(("display_as", display_as))
        resp = http.get_json(
            f"/conversations/{_seg(conversation_id)}",
            params=query or None,
            headers=h,
        )
        return {"conversation": _strip_conversation(resp, include_parts=True)}

    # -- Conversations: writes ------------------------------------------------

    def _reply_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _required(params, "conversation_id")
        body_text = _required(params, "body")
        http, h = self._http(credentials)
        payload: dict = {
            "message_type": params.get("message_type", "comment"),
            "type": params.get("type", "admin"),
            "body": body_text,
        }
        if payload["type"] == "admin":
            admin_id = params.get("admin_id")
            if not admin_id:
                raise ExecutionError(
                    BAD_REQUEST, "admin_id is required when type=admin"
                )
            payload["admin_id"] = admin_id
        if params.get("attachment_urls"):
            payload["attachment_urls"] = list(params["attachment_urls"])
        resp = http.post(
            f"/conversations/{_seg(conversation_id)}/reply",
            json=payload,
            headers=self._json_headers(h),
        ).json()
        return {"conversation": _strip_conversation(resp, include_parts=True)}

    def _add_note(self, params: dict, credentials: dict) -> dict:
        conversation_id = _required(params, "conversation_id")
        admin_id = _required(params, "admin_id")
        body_text = _required(params, "body")
        http, h = self._http(credentials)
        payload = {
            "message_type": "note",
            "type": "admin",
            "admin_id": admin_id,
            "body": body_text,
        }
        resp = http.post(
            f"/conversations/{_seg(conversation_id)}/reply",
            json=payload,
            headers=self._json_headers(h),
        ).json()
        return {"conversation": _strip_conversation(resp, include_parts=True)}

    def _assign_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _required(params, "conversation_id")
        admin_id = _required(params, "admin_id")
        assignee_id = _required(params, "assignee_id")
        http, h = self._http(credentials)
        payload = {
            "message_type": "assignment",
            "type": params.get("type", "admin"),
            "admin_id": admin_id,
            "assignee_id": assignee_id,
        }
        if params.get("body"):
            payload["body"] = params["body"]
        resp = http.post(
            f"/conversations/{_seg(conversation_id)}/parts",
            json=payload,
            headers=self._json_headers(h),
        ).json()
        return {"conversation": _strip_conversation(resp, include_parts=True)}

    def _close_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _required(params, "conversation_id")
        action = _required(params, "action")
        admin_id = _required(params, "admin_id")
        http, h = self._http(credentials)
        payload: dict = {
            "message_type": action,
            "type": "admin",
            "admin_id": admin_id,
        }
        if action == "snoozed":
            snoozed_until = params.get("snoozed_until")
            if snoozed_until is None:
                raise ExecutionError(
                    BAD_REQUEST, "snoozed_until is required when action=snoozed"
                )
            payload["snoozed_until"] = _as_int(snoozed_until, "snoozed_until")
        if params.get("body"):
            payload["body"] = params["body"]
        resp = http.post(
            f"/conversations/{_seg(conversation_id)}/parts",
            json=payload,
            headers=self._json_headers(h),
        ).json()
        return {"conversation": _strip_conversation(resp, include_parts=True)}

    def _tag_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _required(params, "conversation_id")
        tag_id = _required(params, "tag_id")
        admin_id = _required(params, "admin_id")
        detach = bool(params.get("detach", False))
        http, h = self._http(credentials)
        if detach:
            http.delete(
                f"/conversations/{_seg(conversation_id)}/tags/{_seg(tag_id)}",
                json={"admin_id": admin_id},
                headers=self._json_headers(h),
            )
            return {"detached": True, "tag_id": tag_id}
        resp = http.post(
            f"/conversations/{_seg(conversation_id)}/tags",
            json={"id": tag_id, "admin_id": admin_id},
            headers=self._json_headers(h),
        ).json()
        return {"tag": {"id": resp.get("id"), "name": resp.get("name")}}

    # -- Contacts -------------------------------------------------------------

    def _search_contacts(self, params: dict, credentials: dict) -> dict:
        query = _required(params, "query")
        http, h = self._http(credentials)
        body: dict = {"query": query}
        pagination: dict = {}
        if params.get("per_page") is not None:
            pagination["per_page"] = _clamp(params["per_page"], 1, 150)
        if params.get("starting_after"):
            pagination["starting_after"] = params["starting_after"]
        if pagination:
            body["pagination"] = pagination
        resp = http.post(
            "/contacts/search", json=body, headers=self._json_headers(h)
        ).json()
        return {
            "data": [_strip_contact(c) for c in (resp.get("data") or [])],
            "total_count": resp.get("total_count"),
            "pages": resp.get("pages") or {},
        }

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _required(params, "contact_id")
        http, h = self._http(credentials)
        resp = http.get_json(f"/contacts/{_seg(contact_id)}", headers=h)
        return {"contact": _strip_contact(resp, include_relations=True)}

    def _update_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _required(params, "contact_id")
        http, h = self._http(credentials)
        payload: dict = {}
        for k in ("email", "name", "phone", "external_id"):
            if params.get(k) is not None:
                payload[k] = params[k]
        if params.get("custom_attributes") is not None:
            payload["custom_attributes"] = params["custom_attributes"]
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_contact requires at least one field"
            )
        resp = http.put(
            f"/contacts/{_seg(contact_id)}",
            json=payload,
            headers=self._json_headers(h),
        ).json()
        return {"contact": _strip_contact(resp, include_relations=True)}

    def _create_contact(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        payload: dict = {"role": params.get("role", "user")}
        for k in ("email", "external_id", "name", "phone"):
            if params.get(k) is not None:
                payload[k] = params[k]
        if params.get("custom_attributes") is not None:
            payload["custom_attributes"] = params["custom_attributes"]
        resp = http.post(
            "/contacts",
            json=payload,
            headers=self._json_headers(h),
        ).json()
        return {"contact": _strip_contact(resp, include_relations=True)}

    # -- Outbound message -----------------------------------------------------

    def _send_outbound_message(self, params: dict, credentials: dict) -> dict:
        body_text = _required(params, "body")
        from_admin_id = _required(params, "from_admin_id")
        to_contact_id = _required(params, "to_contact_id")
        message_type = params.get("message_type", "email")
        if message_type == "email" and not params.get("subject"):
            raise ExecutionError(
                BAD_REQUEST, "subject is required when message_type=email"
            )
        http, h = self._http(credentials)
        payload: dict = {
            "message_type": message_type,
            "body": body_text,
            "template": params.get("template", "plain"),
            "from": {"type": "admin", "id": from_admin_id},
            "to": {"type": "user", "id": to_contact_id},
        }
        if params.get("subject"):
            payload["subject"] = params["subject"]
        resp = http.post(
            "/messages", json=payload, headers=self._json_headers(h)
        ).json()
        return {
            "id": resp.get("id"),
            "conversation_id": resp.get("conversation_id"),
            "message_type": resp.get("message_type"),
            "created_at": resp.get("created_at"),
        }

    # -- Articles -------------------------------------------------------------

    def _search_articles(self, params: dict, credentials: dict) -> dict:
        phrase = _required(params, "phrase")
        http, h = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("phrase", phrase),
            ("per_page", str(_clamp(params.get("per_page", 25), 1, 50))),
        ]
        if params.get("state"):
            query.append(("state", params["state"]))
        resp = http.get_json("/articles/search", params=query, headers=h)
        articles = (resp.get("data") or {}).get("articles") or []
        return {
            "articles": [
                {
                    "id": a.get("id"),
                    "title": a.get("title"),
                    "description": a.get("description"),
                    "url": a.get("url"),
                    "state": a.get("state"),
                    "author_id": a.get("author_id"),
                }
                for a in articles
            ],
            "total_count": resp.get("total_count"),
        }

    def _list_articles(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        query: list[tuple[str, str]] = []
        if params.get("page") is not None:
            query.append(("page", str(_as_int(params["page"], "page"))))
        if params.get("per_page") is not None:
            query.append(("per_page", str(_clamp(params["per_page"], 1, 150))))
        resp = http.get_json("/articles", params=query or None, headers=h)
        articles = resp.get("data") or []
        return {
            "data": [_strip_article(a) for a in articles],
            "pages": resp.get("pages") or {},
            "total_count": resp.get("total_count"),
        }

    def _get_article(self, params: dict, credentials: dict) -> dict:
        article_id = _required(params, "article_id")
        http, h = self._http(credentials)
        resp = http.get_json(f"/articles/{_seg(article_id)}", headers=h)
        return {"article": _strip_article(resp, include_full=True)}

    # -- Tickets --------------------------------------------------------------

    def _list_tickets(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        # Intercom doesn't expose plain GET /tickets — list is a search with
        # empty query.
        body: dict = {"query": {}}
        pagination: dict = {}
        if params.get("per_page") is not None:
            pagination["per_page"] = _clamp(params["per_page"], 1, 150)
        if params.get("starting_after"):
            pagination["starting_after"] = params["starting_after"]
        if pagination:
            body["pagination"] = pagination
        resp = http.post(
            "/tickets/search", json=body, headers=self._json_headers(h)
        ).json()
        return {
            "tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])],
            "total_count": resp.get("total_count"),
            "pages": resp.get("pages") or {},
        }

    def _get_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _required(params, "ticket_id")
        http, h = self._http(credentials)
        resp = http.get_json(f"/tickets/{_seg(ticket_id)}", headers=h)
        return {"ticket": _strip_ticket(resp, include_full=True)}

    def _list_ticket_types(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        resp = http.get_json("/ticket_types", headers=h)
        return {
            "ticket_types": [
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "description": t.get("description"),
                    "category": t.get("category"),
                    "icon": t.get("icon"),
                    "archived": t.get("archived"),
                    "ticket_type_attributes": _strip_type_attrs(
                        t.get("ticket_type_attributes")
                    ),
                }
                for t in (resp.get("data") or resp.get("ticket_types") or [])
            ]
        }

    def _create_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_type_id = _required(params, "ticket_type_id")
        contacts = _required(params, "contacts")
        if not isinstance(contacts, list) or not contacts:
            raise ExecutionError(BAD_REQUEST, "contacts must be a non-empty array")
        normalized_contacts: list[dict] = []
        for entry in contacts:
            if not isinstance(entry, dict):
                raise ExecutionError(BAD_REQUEST, "each contact must be an object")
            if not (entry.get("id") or entry.get("email") or entry.get("external_id")):
                raise ExecutionError(
                    BAD_REQUEST,
                    "each contact requires one of id, email, or external_id",
                )
            keep = {
                k: entry[k]
                for k in ("id", "email", "external_id")
                if entry.get(k) is not None
            }
            normalized_contacts.append(keep)
        payload: dict[str, Any] = {
            "ticket_type_id": ticket_type_id,
            "contacts": normalized_contacts,
        }
        if params.get("ticket_attributes") is not None:
            payload["ticket_attributes"] = dict(params["ticket_attributes"])
        if params.get("company_id"):
            payload["company_id"] = params["company_id"]
        http, h = self._http(credentials)
        resp = http.post("/tickets", json=payload, headers=self._json_headers(h)).json()
        return {"ticket": _strip_ticket(resp, include_full=True)}

    def _update_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _required(params, "ticket_id")
        payload: dict[str, Any] = {}
        for k in (
            "state",
            "admin_assignee_id",
            "team_assignee_id",
        ):
            if params.get(k) is not None:
                payload[k] = params[k]
        if params.get("open") is not None:
            payload["open"] = bool(params["open"])
        if params.get("ticket_attributes") is not None:
            payload["ticket_attributes"] = dict(params["ticket_attributes"])
        if params.get("snoozed_until") is not None:
            payload["snoozed_until"] = _as_int(params["snoozed_until"], "snoozed_until")
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_ticket requires at least one field to change"
            )
        http, h = self._http(credentials)
        resp = http.put(
            f"/tickets/{_seg(ticket_id)}",
            json=payload,
            headers=self._json_headers(h),
        ).json()
        return {"ticket": _strip_ticket(resp, include_full=True)}

    # -- Companies ------------------------------------------------------------

    def _list_companies(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        query: list[tuple[str, str]] = []
        if params.get("page") is not None:
            query.append(("page", str(_as_int(params["page"], "page"))))
        if params.get("per_page") is not None:
            query.append(("per_page", str(_clamp(params["per_page"], 1, 150))))
        if params.get("order"):
            query.append(("order", params["order"]))
        resp = http.post("/companies/list", params=query or None, headers=h).json()
        return {
            "companies": [
                _strip_company(c)
                for c in (resp.get("companies") or resp.get("data") or [])
            ],
            "pages": resp.get("pages") or {},
            "total_count": resp.get("total_count"),
        }

    def _get_company(self, params: dict, credentials: dict) -> dict:
        company_id = _required(params, "company_id")
        http, h = self._http(credentials)
        resp = http.get_json(f"/companies/{_seg(company_id)}", headers=h)
        return {"company": _strip_company(resp, include_full=True)}

    # -- Segments -------------------------------------------------------------

    def _list_segments(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        query: list[tuple[str, str]] = []
        if params.get("include_count") is not None:
            query.append(
                ("include_count", "true" if params["include_count"] else "false")
            )
        resp = http.get_json("/segments", params=query or None, headers=h)
        return {
            "segments": [
                {
                    "id": s.get("id"),
                    "name": s.get("name"),
                    "person_type": s.get("person_type"),
                    "created_at": s.get("created_at"),
                    "updated_at": s.get("updated_at"),
                    "count": s.get("count"),
                }
                for s in (resp.get("segments") or resp.get("data") or [])
            ]
        }

    # -- Identity / region ----------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        resp = http.get_json("/me", headers=h)
        app = resp.get("app") or {}
        # /me returns workspace metadata; no credential material is echoed
        # back (Intercom does not place the access token in this response),
        # but we still scrub `app.secret` defensively in case future
        # Intercom-Version revisions surface the workspace secret here.
        safe_app = scrub.drop(app, ["secret"])
        return {
            "id": resp.get("id"),
            "name": resp.get("name"),
            "email": resp.get("email"),
            "app": {
                "id_code": safe_app.get("id_code"),
                "name": safe_app.get("name"),
                "region": safe_app.get("region"),
                "timezone": safe_app.get("timezone"),
            },
        }

    # -- Generic request ------------------------------------------------------

    def _send(
        self,
        credentials: dict,
        method: str,
        path: str,
        payload: Optional[dict] = None,
        query: Optional[list] = None,
    ) -> dict:
        http, h = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": h}
        if payload is not None:
            kwargs["headers"] = self._json_headers(h)
            kwargs["json"] = payload
        if query:
            kwargs["params"] = query
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else {}

    # -- Admins and teams -----------------------------------------------------

    def _get_admin(self, params: dict, credentials: dict) -> dict:
        admin_id = _seg(_required(params, "admin_id"))
        resp = self._send(credentials, "GET", f"/admins/{admin_id}")
        return {"admin": _strip_admin(resp)}

    def _set_admin_away(self, params: dict, credentials: dict) -> dict:
        admin_id = _seg(_required(params, "admin_id"))
        payload: dict[str, Any] = {
            "away_mode_enabled": _required_bool(params, "away_mode_enabled"),
            "away_mode_reassign": _required_bool(params, "away_mode_reassign"),
        }
        resp = self._send(credentials, "PUT", f"/admins/{admin_id}/away", payload)
        return {"admin": _strip_admin(resp)}

    def _list_admin_activity_logs(self, params: dict, credentials: dict) -> dict:
        after = _as_int(_required(params, "created_at_after"), "created_at_after")
        query = [("created_at_after", str(after))]
        if params.get("created_at_before") is not None:
            before = _as_int(params["created_at_before"], "created_at_before")
            query.append(("created_at_before", str(before)))
        resp = self._send(credentials, "GET", "/admins/activity_logs", query=query)
        return {
            "activity_logs": resp.get("activity_logs") or [],
            "pages": resp.get("pages") or {},
        }

    def _get_team(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        resp = self._send(credentials, "GET", f"/teams/{team_id}")
        return {
            "team": {
                "id": resp.get("id"),
                "name": resp.get("name"),
                "admin_ids": resp.get("admin_ids") or [],
                "admin_priority_level": resp.get("admin_priority_level"),
            }
        }

    # -- Contacts: lifecycle --------------------------------------------------

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/contacts", query=_cursor_query(params))
        return _list_shape(resp, _strip_contact)

    def _find_contact_by_external_id(self, params: dict, credentials: dict) -> dict:
        external_id = _seg(_required(params, "external_id"))
        resp = self._send(
            credentials, "GET", f"/contacts/find_by_external_id/{external_id}"
        )
        return {"contact": _strip_contact(resp, include_relations=True)}

    def _delete_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        resp = self._send(credentials, "DELETE", f"/contacts/{contact_id}")
        return _deleted(resp, params["contact_id"])

    def _merge_contacts(self, params: dict, credentials: dict) -> dict:
        payload = {
            "from": _required(params, "from_contact_id"),
            "into": _required(params, "into_contact_id"),
        }
        resp = self._send(credentials, "POST", "/contacts/merge", payload)
        return {"contact": _strip_contact(resp, include_relations=True)}

    def _archive_contact(self, params: dict, credentials: dict) -> dict:
        return self._contact_flag(params, credentials, "archive", "archived")

    def _unarchive_contact(self, params: dict, credentials: dict) -> dict:
        return self._contact_flag(params, credentials, "unarchive", "archived")

    def _block_contact(self, params: dict, credentials: dict) -> dict:
        return self._contact_flag(params, credentials, "block", "blocked")

    def _contact_flag(
        self, params: dict, credentials: dict, action: str, flag: str
    ) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        resp = self._send(credentials, "POST", f"/contacts/{contact_id}/{action}")
        return {
            "id": resp.get("id", params["contact_id"]),
            "external_id": resp.get("external_id"),
            flag: resp.get(flag),
        }

    # -- Contacts: companies, notes, segments, tags, subscriptions ------------

    def _list_contact_companies(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        resp = self._send(credentials, "GET", f"/contacts/{contact_id}/companies")
        return _list_shape(resp, _strip_company, keys=("data", "companies"))

    def _attach_contact_company(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        payload = {"id": _required(params, "company_id")}
        resp = self._send(
            credentials, "POST", f"/contacts/{contact_id}/companies", payload
        )
        return {"company": _strip_company(resp)}

    def _detach_contact_company(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        company_id = _seg(_required(params, "company_id"))
        resp = self._send(
            credentials, "DELETE", f"/contacts/{contact_id}/companies/{company_id}"
        )
        return {"company": _strip_company(resp)}

    def _list_contact_notes(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        resp = self._send(credentials, "GET", f"/contacts/{contact_id}/notes")
        return _list_shape(resp, _strip_note)

    def _create_contact_note(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        payload: dict[str, Any] = {
            "body": _required(params, "body"),
            "contact_id": params["contact_id"],
        }
        if params.get("admin_id"):
            payload["admin_id"] = params["admin_id"]
        resp = self._send(credentials, "POST", f"/contacts/{contact_id}/notes", payload)
        return {"note": _strip_note(resp)}

    def _get_note(self, params: dict, credentials: dict) -> dict:
        note_id = _seg(_required(params, "note_id"))
        resp = self._send(credentials, "GET", f"/notes/{note_id}")
        return {"note": _strip_note(resp)}

    def _list_contact_segments(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        resp = self._send(credentials, "GET", f"/contacts/{contact_id}/segments")
        return _list_shape(resp, _strip_segment)

    def _list_contact_tags(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        resp = self._send(credentials, "GET", f"/contacts/{contact_id}/tags")
        return _list_shape(resp, _strip_tag)

    def _tag_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        payload = {"id": _required(params, "tag_id")}
        resp = self._send(credentials, "POST", f"/contacts/{contact_id}/tags", payload)
        return {"tag": _strip_tag(resp)}

    def _untag_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        tag_id = _seg(_required(params, "tag_id"))
        resp = self._send(
            credentials, "DELETE", f"/contacts/{contact_id}/tags/{tag_id}"
        )
        return {"tag": _strip_tag(resp)}

    def _list_subscription_types(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/subscription_types")
        return _list_shape(resp, _strip_subscription_type)

    def _list_contact_subscriptions(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        resp = self._send(credentials, "GET", f"/contacts/{contact_id}/subscriptions")
        return _list_shape(resp, _strip_subscription_type)

    def _add_contact_subscription(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        consent_type = _required(params, "consent_type")
        if consent_type not in ("opt_in", "opt_out"):
            raise ExecutionError(BAD_REQUEST, "consent_type must be opt_in or opt_out")
        payload = {
            "id": _required(params, "subscription_type_id"),
            "consent_type": consent_type,
        }
        resp = self._send(
            credentials, "POST", f"/contacts/{contact_id}/subscriptions", payload
        )
        return {"subscription_type": _strip_subscription_type(resp)}

    def _remove_contact_subscription(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(_required(params, "contact_id"))
        sub_id = _seg(_required(params, "subscription_type_id"))
        resp = self._send(
            credentials, "DELETE", f"/contacts/{contact_id}/subscriptions/{sub_id}"
        )
        return {"subscription_type": _strip_subscription_type(resp)}

    # -- Conversations: lifecycle ---------------------------------------------

    def _create_conversation(self, params: dict, credentials: dict) -> dict:
        contact_type = params.get("contact_type", "user")
        if contact_type not in ("user", "lead", "contact"):
            raise ExecutionError(
                BAD_REQUEST, "contact_type must be user, lead or contact"
            )
        payload: dict[str, Any] = {
            "from": {"type": contact_type, "id": _required(params, "contact_id")},
            "body": _required(params, "body"),
        }
        if params.get("created_at") is not None:
            payload["created_at"] = _as_int(params["created_at"], "created_at")
        resp = self._send(credentials, "POST", "/conversations", payload)
        return {
            "id": resp.get("id"),
            "conversation_id": resp.get("conversation_id"),
            "message_type": resp.get("message_type"),
            "body": resp.get("body"),
            "created_at": resp.get("created_at"),
        }

    def _update_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(_required(params, "conversation_id"))
        payload = _pick(params, ("title", "read", "custom_attributes"))
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_conversation requires at least one field"
            )
        query = (
            [("display_as", params["display_as"])] if params.get("display_as") else None
        )
        resp = self._send(
            credentials, "PUT", f"/conversations/{conversation_id}", payload, query
        )
        return {"conversation": _strip_conversation(resp, include_parts=True)}

    def _delete_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(_required(params, "conversation_id"))
        resp = self._send(credentials, "DELETE", f"/conversations/{conversation_id}")
        return _deleted(resp, params["conversation_id"])

    def _redact_conversation_part(self, params: dict, credentials: dict) -> dict:
        redact_type = _required(params, "type")
        payload: dict[str, Any] = {
            "type": redact_type,
            "conversation_id": _required(params, "conversation_id"),
        }
        if redact_type == "conversation_part":
            payload["conversation_part_id"] = _required(params, "conversation_part_id")
        elif redact_type == "source":
            payload["source_id"] = _required(params, "source_id")
        else:
            raise ExecutionError(
                BAD_REQUEST, "type must be conversation_part or source"
            )
        resp = self._send(credentials, "POST", "/conversations/redact", payload)
        return {"conversation": _strip_conversation(resp, include_parts=True)}

    def _attach_conversation_contact(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(_required(params, "conversation_id"))
        payload = {
            "admin_id": _required(params, "admin_id"),
            "customer": {"intercom_user_id": _required(params, "contact_id")},
        }
        resp = self._send(
            credentials, "POST", f"/conversations/{conversation_id}/customers", payload
        )
        return {"conversation": _strip_conversation(resp)}

    def _detach_conversation_contact(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(_required(params, "conversation_id"))
        contact_id = _seg(_required(params, "contact_id"))
        payload = {"admin_id": _required(params, "admin_id")}
        resp = self._send(
            credentials,
            "DELETE",
            f"/conversations/{conversation_id}/customers/{contact_id}",
            payload,
        )
        return {"conversation": _strip_conversation(resp)}

    def _convert_conversation_to_ticket(self, params: dict, credentials: dict) -> dict:
        conversation_id = _seg(_required(params, "conversation_id"))
        payload: dict[str, Any] = {
            "ticket_type_id": _required(params, "ticket_type_id")
        }
        if params.get("attributes") is not None:
            payload["attributes"] = dict(params["attributes"])
        resp = self._send(
            credentials, "POST", f"/conversations/{conversation_id}/convert", payload
        )
        return {"ticket": _strip_ticket(resp, include_full=True)}

    # -- Tags -----------------------------------------------------------------

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _seg(_required(params, "tag_id"))
        resp = self._send(credentials, "GET", f"/tags/{tag_id}")
        return {"tag": _strip_tag(resp)}

    def _create_or_update_tag(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {"name": _required(params, "name")}
        if params.get("tag_id"):
            payload["id"] = params["tag_id"]
        resp = self._send(credentials, "POST", "/tags", payload)
        return {"tag": _strip_tag(resp)}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _seg(_required(params, "tag_id"))
        self._send(credentials, "DELETE", f"/tags/{tag_id}")
        return {"deleted": True, "tag_id": params["tag_id"]}

    def _tag_companies(self, params: dict, credentials: dict) -> dict:
        company_ids = _required_list(params, "company_ids")
        untag = bool(params.get("untag", False))
        companies = []
        for cid in company_ids:
            entry: dict[str, Any] = {"id": cid}
            if untag:
                entry["untag"] = True
            companies.append(entry)
        payload = {"name": _required(params, "name"), "companies": companies}
        resp = self._send(credentials, "POST", "/tags", payload)
        return {"tag": _strip_tag(resp), "untagged": untag}

    def _tag_contacts_bulk(self, params: dict, credentials: dict) -> dict:
        contact_ids = _required_list(params, "contact_ids")
        payload = {
            "name": _required(params, "name"),
            "users": [{"id": cid} for cid in contact_ids],
        }
        resp = self._send(credentials, "POST", "/tags", payload)
        return {"tag": _strip_tag(resp)}

    def _tag_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _seg(_required(params, "ticket_id"))
        payload = {
            "id": _required(params, "tag_id"),
            "admin_id": _required(params, "admin_id"),
        }
        resp = self._send(credentials, "POST", f"/tickets/{ticket_id}/tags", payload)
        return {"tag": _strip_tag(resp)}

    def _untag_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _seg(_required(params, "ticket_id"))
        tag_id = _seg(_required(params, "tag_id"))
        payload = {"admin_id": _required(params, "admin_id")}
        resp = self._send(
            credentials, "DELETE", f"/tickets/{ticket_id}/tags/{tag_id}", payload
        )
        return {"tag": _strip_tag(resp)}

    # -- Tickets: search, reply, delete, states, types ------------------------

    def _search_tickets(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"query": _required(params, "query")}
        pagination: dict = {}
        if params.get("per_page") is not None:
            pagination["per_page"] = _clamp(params["per_page"], 1, 150)
        if params.get("starting_after"):
            pagination["starting_after"] = params["starting_after"]
        if pagination:
            body["pagination"] = pagination
        resp = self._send(credentials, "POST", "/tickets/search", body)
        return {
            "tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])],
            "total_count": resp.get("total_count"),
            "pages": resp.get("pages") or {},
        }

    def _reply_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _seg(_required(params, "ticket_id"))
        message_type = params.get("message_type", "comment")
        payload: dict[str, Any] = {
            "message_type": message_type,
            "type": "admin",
            "admin_id": _required(params, "admin_id"),
        }
        if message_type == "quick_reply":
            options = _required_list(params, "reply_options")
            for option in options:
                if not isinstance(option, dict) or not (
                    option.get("text") and option.get("uuid")
                ):
                    raise ExecutionError(
                        BAD_REQUEST, "each reply option needs text and uuid"
                    )
            payload["reply_options"] = [
                {"text": o["text"], "uuid": o["uuid"]} for o in options
            ]
            if params.get("body"):
                payload["body"] = params["body"]
        else:
            payload["body"] = _required(params, "body")
        if params.get("attachment_urls"):
            payload["attachment_urls"] = list(params["attachment_urls"])
        resp = self._send(credentials, "POST", f"/tickets/{ticket_id}/reply", payload)
        return {"ticket_part": _strip_part(resp)}

    def _delete_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _seg(_required(params, "ticket_id"))
        resp = self._send(credentials, "DELETE", f"/tickets/{ticket_id}")
        return _deleted(resp, params["ticket_id"])

    def _list_ticket_states(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/ticket_states")
        return {
            "ticket_states": [
                {
                    "id": s.get("id"),
                    "category": s.get("category"),
                    "internal_label": s.get("internal_label"),
                    "external_label": s.get("external_label"),
                    "ticket_type_ids": [
                        t.get("id")
                        for t in ((s.get("ticket_types") or {}).get("data") or [])
                        if isinstance(t, dict)
                    ],
                }
                for s in (resp.get("data") or [])
                if isinstance(s, dict)
            ]
        }

    def _get_ticket_type(self, params: dict, credentials: dict) -> dict:
        ticket_type_id = _seg(_required(params, "ticket_type_id"))
        resp = self._send(credentials, "GET", f"/ticket_types/{ticket_type_id}")
        return {"ticket_type": _strip_ticket_type(resp)}

    def _create_ticket_type(self, params: dict, credentials: dict) -> dict:
        payload = {"name": _required(params, "name")}
        payload.update(
            _pick(params, ("description", "category", "icon", "is_internal"))
        )
        resp = self._send(credentials, "POST", "/ticket_types", payload)
        return {"ticket_type": _strip_ticket_type(resp)}

    def _update_ticket_type(self, params: dict, credentials: dict) -> dict:
        ticket_type_id = _seg(_required(params, "ticket_type_id"))
        payload = _pick(
            params,
            ("name", "description", "category", "icon", "archived", "is_internal"),
        )
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_ticket_type requires at least one field"
            )
        resp = self._send(
            credentials, "PUT", f"/ticket_types/{ticket_type_id}", payload
        )
        return {"ticket_type": _strip_ticket_type(resp)}

    def _create_ticket_type_attribute(self, params: dict, credentials: dict) -> dict:
        ticket_type_id = _seg(_required(params, "ticket_type_id"))
        payload = {
            "name": _required(params, "name"),
            "description": _required(params, "description"),
            "data_type": _required(params, "data_type"),
        }
        payload.update(_pick(params, _TICKET_ATTR_FLAGS))
        resp = self._send(
            credentials, "POST", f"/ticket_types/{ticket_type_id}/attributes", payload
        )
        return {"attribute": _strip_type_attrs([resp])[0] if resp else {}}

    def _update_ticket_type_attribute(self, params: dict, credentials: dict) -> dict:
        ticket_type_id = _seg(_required(params, "ticket_type_id"))
        attribute_id = _seg(_required(params, "attribute_id"))
        payload = _pick(
            params, ("name", "description", "archived") + _TICKET_ATTR_FLAGS
        )
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_ticket_type_attribute requires at least one field"
            )
        resp = self._send(
            credentials,
            "PUT",
            f"/ticket_types/{ticket_type_id}/attributes/{attribute_id}",
            payload,
        )
        return {"attribute": _strip_type_attrs([resp])[0] if resp else {}}

    # -- Companies: lookup and writes -----------------------------------------

    def _find_company(self, params: dict, credentials: dict) -> dict:
        query = [(k, str(params[k])) for k in ("company_id", "name") if params.get(k)]
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "find_company requires company_id or name"
            )
        resp = self._send(credentials, "GET", "/companies", query=query)
        if resp.get("type") == "list" or "data" in resp:
            return _list_shape(resp, _strip_company)
        return {"data": [_strip_company(resp, include_full=True)]}

    def _create_or_update_company(self, params: dict, credentials: dict) -> dict:
        payload = {"company_id": _required(params, "company_id")}
        payload.update(
            _pick(
                params,
                (
                    "name",
                    "plan",
                    "size",
                    "website",
                    "industry",
                    "monthly_spend",
                    "remote_created_at",
                    "custom_attributes",
                ),
            )
        )
        resp = self._send(credentials, "POST", "/companies", payload)
        return {"company": _strip_company(resp, include_full=True)}

    def _update_company(self, params: dict, credentials: dict) -> dict:
        company_id = _seg(_required(params, "company_id"))
        payload = _pick(
            params,
            (
                "name",
                "plan",
                "size",
                "website",
                "industry",
                "monthly_spend",
                "custom_attributes",
            ),
        )
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_company requires at least one field"
            )
        resp = self._send(credentials, "PUT", f"/companies/{company_id}", payload)
        return {"company": _strip_company(resp, include_full=True)}

    def _delete_company(self, params: dict, credentials: dict) -> dict:
        company_id = _seg(_required(params, "company_id"))
        resp = self._send(credentials, "DELETE", f"/companies/{company_id}")
        return _deleted(resp, params["company_id"])

    def _scroll_companies(self, params: dict, credentials: dict) -> dict:
        query = (
            [("scroll_param", params["scroll_param"])]
            if params.get("scroll_param")
            else None
        )
        resp = self._send(credentials, "GET", "/companies/scroll", query=query)
        out = _list_shape(resp, _strip_company)
        out["scroll_param"] = resp.get("scroll_param")
        return out

    def _list_company_contacts(self, params: dict, credentials: dict) -> dict:
        company_id = _seg(_required(params, "company_id"))
        resp = self._send(credentials, "GET", f"/companies/{company_id}/contacts")
        return _list_shape(resp, _strip_contact)

    def _list_company_segments(self, params: dict, credentials: dict) -> dict:
        company_id = _seg(_required(params, "company_id"))
        resp = self._send(credentials, "GET", f"/companies/{company_id}/segments")
        return _list_shape(resp, _strip_segment)

    def _get_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(_required(params, "segment_id"))
        resp = self._send(credentials, "GET", f"/segments/{segment_id}")
        return {"segment": _strip_segment(resp)}

    # -- Articles and Help Center: writes -------------------------------------

    def _create_article(self, params: dict, credentials: dict) -> dict:
        payload = {
            "title": _required(params, "title"),
            "author_id": _as_int(_required(params, "author_id"), "author_id"),
        }
        payload.update(_pick(params, _ARTICLE_FIELDS))
        if "parent_id" in payload:
            payload["parent_id"] = _as_int(payload["parent_id"], "parent_id")
        resp = self._send(credentials, "POST", "/articles", payload)
        return {"article": _strip_article(resp, include_full=True)}

    def _update_article(self, params: dict, credentials: dict) -> dict:
        article_id = _seg(_required(params, "article_id"))
        payload = _pick(params, ("title",) + _ARTICLE_FIELDS)
        if params.get("author_id") is not None:
            payload["author_id"] = _as_int(params["author_id"], "author_id")
        if "parent_id" in payload:
            payload["parent_id"] = str(payload["parent_id"])
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_article requires at least one field"
            )
        resp = self._send(credentials, "PUT", f"/articles/{article_id}", payload)
        return {"article": _strip_article(resp, include_full=True)}

    def _delete_article(self, params: dict, credentials: dict) -> dict:
        article_id = _seg(_required(params, "article_id"))
        resp = self._send(credentials, "DELETE", f"/articles/{article_id}")
        return _deleted(resp, params["article_id"])

    def _list_help_centers(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/help_center/help_centers")
        return _list_shape(resp, _strip_help_center)

    def _get_help_center(self, params: dict, credentials: dict) -> dict:
        help_center_id = _seg(_required(params, "help_center_id"))
        resp = self._send(
            credentials, "GET", f"/help_center/help_centers/{help_center_id}"
        )
        return {"help_center": _strip_help_center(resp)}

    def _list_collections(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/help_center/collections")
        return _list_shape(resp, _strip_collection)

    def _get_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _seg(_required(params, "collection_id"))
        resp = self._send(
            credentials, "GET", f"/help_center/collections/{collection_id}"
        )
        return {"collection": _strip_collection(resp)}

    def _create_collection(self, params: dict, credentials: dict) -> dict:
        payload = {"name": _required(params, "name")}
        payload.update(_pick(params, _COLLECTION_FIELDS + ("help_center_id",)))
        if "parent_id" in payload:
            payload["parent_id"] = str(payload["parent_id"])
        if "help_center_id" in payload:
            payload["help_center_id"] = _as_int(
                payload["help_center_id"], "help_center_id"
            )
        resp = self._send(credentials, "POST", "/help_center/collections", payload)
        return {"collection": _strip_collection(resp)}

    def _update_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _seg(_required(params, "collection_id"))
        payload = _pick(params, ("name",) + _COLLECTION_FIELDS)
        if "parent_id" in payload:
            payload["parent_id"] = str(payload["parent_id"])
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_collection requires at least one field"
            )
        resp = self._send(
            credentials, "PUT", f"/help_center/collections/{collection_id}", payload
        )
        return {"collection": _strip_collection(resp)}

    def _delete_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _seg(_required(params, "collection_id"))
        resp = self._send(
            credentials, "DELETE", f"/help_center/collections/{collection_id}"
        )
        return _deleted(resp, params["collection_id"])

    # -- Internal articles ----------------------------------------------------

    def _list_internal_articles(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/internal_articles")
        return _list_shape(resp, _strip_internal_article)

    def _get_internal_article(self, params: dict, credentials: dict) -> dict:
        article_id = _seg(_required(params, "internal_article_id"))
        resp = self._send(credentials, "GET", f"/internal_articles/{article_id}")
        return {"internal_article": _strip_internal_article(resp)}

    def _create_internal_article(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {
            "title": _required(params, "title"),
            "author_id": _as_int(_required(params, "author_id"), "author_id"),
            "owner_id": _as_int(_required(params, "owner_id"), "owner_id"),
        }
        payload.update(_pick(params, ("body",)))
        resp = self._send(credentials, "POST", "/internal_articles", payload)
        return {"internal_article": _strip_internal_article(resp)}

    def _update_internal_article(self, params: dict, credentials: dict) -> dict:
        article_id = _seg(_required(params, "internal_article_id"))
        payload = _pick(params, ("title", "body"))
        for key in ("author_id", "owner_id"):
            if params.get(key) is not None:
                payload[key] = _as_int(params[key], key)
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_internal_article requires at least one field"
            )
        resp = self._send(
            credentials, "PUT", f"/internal_articles/{article_id}", payload
        )
        return {"internal_article": _strip_internal_article(resp)}

    def _delete_internal_article(self, params: dict, credentials: dict) -> dict:
        article_id = _seg(_required(params, "internal_article_id"))
        resp = self._send(credentials, "DELETE", f"/internal_articles/{article_id}")
        return _deleted(resp, params["internal_article_id"])

    def _search_internal_articles(self, params: dict, credentials: dict) -> dict:
        query = (
            [("folder_id", str(params["folder_id"]))]
            if params.get("folder_id")
            else None
        )
        resp = self._send(credentials, "GET", "/internal_articles/search", query=query)
        found = (resp.get("data") or {}).get("internal_articles") or []
        return {
            "data": [_strip_internal_article(a) for a in found if isinstance(a, dict)],
            "pages": resp.get("pages") or {},
            "total_count": resp.get("total_count"),
        }

    # -- News -----------------------------------------------------------------

    def _list_news_items(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/news/news_items")
        return _list_shape(resp, _strip_news_item)

    def _get_news_item(self, params: dict, credentials: dict) -> dict:
        news_item_id = _seg(_required(params, "news_item_id"))
        resp = self._send(credentials, "GET", f"/news/news_items/{news_item_id}")
        return {"news_item": _strip_news_item(resp)}

    def _create_news_item(self, params: dict, credentials: dict) -> dict:
        payload = _news_payload(params)
        resp = self._send(credentials, "POST", "/news/news_items", payload)
        return {"news_item": _strip_news_item(resp)}

    def _update_news_item(self, params: dict, credentials: dict) -> dict:
        news_item_id = _seg(_required(params, "news_item_id"))
        payload = _news_payload(params)
        resp = self._send(
            credentials, "PUT", f"/news/news_items/{news_item_id}", payload
        )
        return {"news_item": _strip_news_item(resp)}

    def _delete_news_item(self, params: dict, credentials: dict) -> dict:
        news_item_id = _seg(_required(params, "news_item_id"))
        resp = self._send(credentials, "DELETE", f"/news/news_items/{news_item_id}")
        return _deleted(resp, params["news_item_id"])

    def _list_newsfeeds(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/news/newsfeeds")
        return _list_shape(resp, _strip_newsfeed)

    def _get_newsfeed(self, params: dict, credentials: dict) -> dict:
        newsfeed_id = _seg(_required(params, "newsfeed_id"))
        resp = self._send(credentials, "GET", f"/news/newsfeeds/{newsfeed_id}")
        return {"newsfeed": _strip_newsfeed(resp)}

    def _list_newsfeed_items(self, params: dict, credentials: dict) -> dict:
        newsfeed_id = _seg(_required(params, "newsfeed_id"))
        resp = self._send(credentials, "GET", f"/news/newsfeeds/{newsfeed_id}/items")
        return _list_shape(resp, _strip_news_item)

    # -- Data attributes and events -------------------------------------------

    def _list_data_attributes(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = []
        if params.get("model"):
            query.append(("model", params["model"]))
        if params.get("include_archived") is not None:
            query.append(
                ("include_archived", "true" if params["include_archived"] else "false")
            )
        resp = self._send(credentials, "GET", "/data_attributes", query=query or None)
        return _list_shape(resp, _strip_data_attribute)

    def _create_data_attribute(self, params: dict, credentials: dict) -> dict:
        data_type = _required(params, "data_type")
        payload = {
            "name": _required(params, "name"),
            "model": _required(params, "model"),
            "data_type": data_type,
        }
        payload.update(_pick(params, ("description", "messenger_writable")))
        if data_type == "options":
            options = _required_list(params, "options")
            if len(options) < 2:
                raise ExecutionError(
                    BAD_REQUEST, "options needs at least 2 values for a list attribute"
                )
            payload["options"] = [{"value": v} for v in options]
        elif params.get("options"):
            raise ExecutionError(
                BAD_REQUEST, "options is only allowed when data_type is options"
            )
        resp = self._send(credentials, "POST", "/data_attributes", payload)
        return {"data_attribute": _strip_data_attribute(resp)}

    def _update_data_attribute(self, params: dict, credentials: dict) -> dict:
        data_attribute_id = _seg(_required(params, "data_attribute_id"))
        payload = _pick(params, ("description", "archived", "messenger_writable"))
        if params.get("options"):
            payload["options"] = [{"value": v} for v in params["options"]]
        if not payload:
            raise ExecutionError(
                BAD_REQUEST, "update_data_attribute requires at least one field"
            )
        resp = self._send(
            credentials, "PUT", f"/data_attributes/{data_attribute_id}", payload
        )
        return {"data_attribute": _strip_data_attribute(resp)}

    def _list_data_events(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = [("type", "user")]
        query.append(
            _one_of(
                params,
                (
                    ("contact_id", "intercom_user_id"),
                    ("external_id", "user_id"),
                    ("email", "email"),
                ),
            )
        )
        if params.get("summary"):
            query.append(("summary", "true"))
        if params.get("per_page") is not None:
            query.append(("per_page", str(_clamp(params["per_page"], 1, 150))))
        resp = self._send(credentials, "GET", "/events", query=query)
        return {
            "events": resp.get("events") or [],
            "pages": resp.get("pages") or {},
            "email": resp.get("email"),
            "intercom_user_id": resp.get("intercom_user_id"),
            "user_id": resp.get("user_id"),
        }

    def _submit_data_event(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {
            "event_name": _required(params, "event_name"),
            "created_at": _as_int(_required(params, "created_at"), "created_at"),
        }
        key, value = _one_of(
            params,
            (("contact_id", "id"), ("external_id", "user_id"), ("email", "email")),
        )
        payload[key] = value
        if params.get("metadata") is not None:
            payload["metadata"] = dict(params["metadata"])
        self._send(credentials, "POST", "/events", payload)
        return {"submitted": True, "event_name": payload["event_name"]}

    def _create_data_event_summaries(self, params: dict, credentials: dict) -> dict:
        summaries = _required(params, "event_summaries")
        if not isinstance(summaries, dict):
            raise ExecutionError(BAD_REQUEST, "event_summaries must be an object")
        payload = {
            "user_id": _required(params, "external_id"),
            "event_summaries": dict(summaries),
        }
        self._send(credentials, "POST", "/events/summaries", payload)
        return {"submitted": True}

    # -- Custom objects -------------------------------------------------------

    def _upsert_custom_object_instance(self, params: dict, credentials: dict) -> dict:
        object_type = _seg(_required(params, "custom_object_type"))
        payload = {"external_id": _required(params, "external_id")}
        payload.update(
            _pick(
                params,
                ("external_created_at", "external_updated_at", "custom_attributes"),
            )
        )
        resp = self._send(
            credentials, "POST", f"/custom_object_instances/{object_type}", payload
        )
        return {"instance": resp}

    def _find_custom_object_instance(self, params: dict, credentials: dict) -> dict:
        object_type = _seg(_required(params, "custom_object_type"))
        query = [("external_id", str(_required(params, "external_id")))]
        resp = self._send(
            credentials, "GET", f"/custom_object_instances/{object_type}", query=query
        )
        return {"instance": resp}

    def _get_custom_object_instance(self, params: dict, credentials: dict) -> dict:
        object_type = _seg(_required(params, "custom_object_type"))
        instance_id = _seg(_required(params, "instance_id"))
        resp = self._send(
            credentials, "GET", f"/custom_object_instances/{object_type}/{instance_id}"
        )
        return {"instance": resp}

    def _delete_custom_object_instance(self, params: dict, credentials: dict) -> dict:
        object_type = _seg(_required(params, "custom_object_type"))
        if params.get("instance_id"):
            instance_id = _seg(params["instance_id"])
            resp = self._send(
                credentials,
                "DELETE",
                f"/custom_object_instances/{object_type}/{instance_id}",
            )
            return _deleted(resp, params["instance_id"])
        if params.get("external_id"):
            resp = self._send(
                credentials,
                "DELETE",
                f"/custom_object_instances/{object_type}",
                query=[("external_id", str(params["external_id"]))],
            )
            return _deleted(resp, params["external_id"])
        raise ExecutionError(BAD_REQUEST, "instance_id or external_id is required")

    # -- Data export ----------------------------------------------------------

    def _create_data_export(self, params: dict, credentials: dict) -> dict:
        payload = {
            "created_at_after": _as_int(
                _required(params, "created_at_after"), "created_at_after"
            ),
            "created_at_before": _as_int(
                _required(params, "created_at_before"), "created_at_before"
            ),
        }
        resp = self._send(credentials, "POST", "/export/content/data", payload)
        return {"job": _strip_export_job(resp)}

    def _get_data_export(self, params: dict, credentials: dict) -> dict:
        job = _seg(_required(params, "job_identifier"))
        resp = self._send(credentials, "GET", f"/export/content/data/{job}")
        return {"job": _strip_export_job(resp)}

    def _cancel_data_export(self, params: dict, credentials: dict) -> dict:
        job = _seg(_required(params, "job_identifier"))
        resp = self._send(credentials, "POST", f"/export/cancel/{job}")
        return {"job": _strip_export_job(resp)}

    # -- Visitors -------------------------------------------------------------

    def _get_visitor(self, params: dict, credentials: dict) -> dict:
        query = [("user_id", str(_required(params, "user_id")))]
        resp = self._send(credentials, "GET", "/visitors", query=query)
        return {"visitor": _strip_visitor(resp)}

    def _update_visitor(self, params: dict, credentials: dict) -> dict:
        key, value = _one_of(params, (("visitor_id", "id"), ("user_id", "user_id")))
        payload: dict[str, Any] = {key: value}
        payload.update(_pick(params, ("name", "custom_attributes")))
        resp = self._send(credentials, "PUT", "/visitors", payload)
        return {"visitor": _strip_visitor(resp)}

    def _convert_visitor(self, params: dict, credentials: dict) -> dict:
        key, value = _one_of(params, (("contact_id", "id"), ("external_id", "user_id")))
        user: dict[str, Any] = {key: value}
        if params.get("email"):
            user["email"] = params["email"]
        payload = {
            "type": params.get("type", "user"),
            "user": user,
            "visitor": {"user_id": _required(params, "visitor_user_id")},
        }
        resp = self._send(credentials, "POST", "/visitors/convert", payload)
        return {"contact": _strip_contact(resp)}

    # -- Switch ---------------------------------------------------------------

    def _create_phone_call_redirect(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {"phone": _required(params, "phone")}
        if params.get("custom_attributes") is not None:
            payload["custom_attributes"] = dict(params["custom_attributes"])
        resp = self._send(credentials, "POST", "/phone_call_redirects", payload)
        out = {"type": resp.get("type"), "phone": resp.get("phone")}
        if resp.get("url"):
            out["url"] = resp["url"]
        return out

    # -- AI content -----------------------------------------------------------

    def _list_content_import_sources(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/ai/content_import_sources")
        return _list_shape(resp, _strip_content_source)

    def _get_content_import_source(self, params: dict, credentials: dict) -> dict:
        source_id = _seg(_required(params, "source_id"))
        resp = self._send(credentials, "GET", f"/ai/content_import_sources/{source_id}")
        return {"source": _strip_content_source(resp)}

    def _create_content_import_source(self, params: dict, credentials: dict) -> dict:
        payload = {"sync_behavior": "api", "url": _required(params, "url")}
        payload.update(_pick(params, ("status",)))
        resp = self._send(credentials, "POST", "/ai/content_import_sources", payload)
        return {"source": _strip_content_source(resp)}

    def _update_content_import_source(self, params: dict, credentials: dict) -> dict:
        source_id = _seg(_required(params, "source_id"))
        payload = {"sync_behavior": "api", "url": _required(params, "url")}
        payload.update(_pick(params, ("status",)))
        resp = self._send(
            credentials, "PUT", f"/ai/content_import_sources/{source_id}", payload
        )
        return {"source": _strip_content_source(resp)}

    def _delete_content_import_source(self, params: dict, credentials: dict) -> dict:
        source_id = _seg(_required(params, "source_id"))
        self._send(credentials, "DELETE", f"/ai/content_import_sources/{source_id}")
        return {"deleted": True, "source_id": params["source_id"]}

    def _list_external_pages(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "GET", "/ai/external_pages")
        return _list_shape(resp, _strip_external_page)

    def _get_external_page(self, params: dict, credentials: dict) -> dict:
        page_id = _seg(_required(params, "page_id"))
        resp = self._send(credentials, "GET", f"/ai/external_pages/{page_id}")
        return {"page": _strip_external_page(resp)}

    def _create_external_page(self, params: dict, credentials: dict) -> dict:
        payload: dict[str, Any] = {
            "source_id": _as_int(_required(params, "source_id"), "source_id"),
            "external_id": _required(params, "external_id"),
            "title": _required(params, "title"),
            "html": _required(params, "html"),
            "locale": params.get("locale", "en"),
        }
        payload.update(
            _pick(params, ("url", "ai_agent_availability", "ai_copilot_availability"))
        )
        resp = self._send(credentials, "POST", "/ai/external_pages", payload)
        return {"page": _strip_external_page(resp)}

    def _update_external_page(self, params: dict, credentials: dict) -> dict:
        page_id = _seg(_required(params, "page_id"))
        payload: dict[str, Any] = {
            "source_id": _as_int(_required(params, "source_id"), "source_id"),
            "title": _required(params, "title"),
            "html": _required(params, "html"),
            "url": _required(params, "url"),
            "locale": params.get("locale", "en"),
        }
        payload.update(_pick(params, ("external_id", "fin_availability")))
        resp = self._send(credentials, "PUT", f"/ai/external_pages/{page_id}", payload)
        return {"page": _strip_external_page(resp)}

    def _delete_external_page(self, params: dict, credentials: dict) -> dict:
        page_id = _seg(_required(params, "page_id"))
        resp = self._send(credentials, "DELETE", f"/ai/external_pages/{page_id}")
        return {"deleted": True, "page": _strip_external_page(resp)}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = _as_int(value, "per_page") if value is not None else low
    return max(low, min(n, high))


def _strip_admin_ref(ref: Optional[dict]) -> Optional[dict]:
    if not isinstance(ref, dict):
        return None
    return {
        "type": ref.get("type"),
        "id": ref.get("id"),
        "name": ref.get("name"),
        "email": ref.get("email"),
    }


def _strip_contact_ref(c: dict) -> dict:
    return {
        "type": c.get("type"),
        "id": c.get("id"),
        "external_id": c.get("external_id"),
        "email": c.get("email"),
        "name": c.get("name"),
        "role": c.get("role"),
    }


def _strip_conversation(c: dict, include_parts: bool = False) -> dict:
    if not isinstance(c, dict):
        return c
    contacts_block = c.get("contacts") or {}
    contacts_list = (
        contacts_block.get("contacts")
        if isinstance(contacts_block, dict)
        else contacts_block
    ) or []
    out: dict[str, Any] = {
        "id": c.get("id"),
        "state": c.get("state"),
        "open": c.get("open"),
        "read": c.get("read"),
        "priority": c.get("priority"),
        "created_at": c.get("created_at"),
        "updated_at": c.get("updated_at"),
        "waiting_since": c.get("waiting_since"),
        "snoozed_until": c.get("snoozed_until"),
        "title": c.get("title"),
        "admin_assignee_id": c.get("admin_assignee_id"),
        "team_assignee_id": c.get("team_assignee_id"),
        "source": _strip_source(c.get("source")),
        "contacts": [_strip_contact_ref(x) for x in contacts_list],
        "tags": _strip_tag_list(c.get("tags")),
        "statistics": c.get("statistics"),
    }
    if include_parts:
        parts_block = c.get("conversation_parts") or {}
        parts = (
            parts_block.get("conversation_parts")
            if isinstance(parts_block, dict)
            else parts_block
        ) or []
        out["conversation_parts"] = [_strip_part(p) for p in parts]
    return out


def _strip_source(src: Optional[dict]) -> Optional[dict]:
    if not isinstance(src, dict):
        return None
    author = src.get("author") or {}
    return {
        "type": src.get("type"),
        "id": src.get("id"),
        "delivered_as": src.get("delivered_as"),
        "subject": src.get("subject"),
        "body": src.get("body"),
        "url": src.get("url"),
        "author": _strip_admin_ref(author) if author else None,
    }


def _strip_tag_list(tags: Optional[dict]) -> list[dict]:
    if isinstance(tags, dict):
        items = tags.get("tags") or []
    elif isinstance(tags, list):
        items = tags
    else:
        items = []
    return [
        {"id": t.get("id"), "name": t.get("name"), "type": t.get("type")}
        for t in items
        if isinstance(t, dict)
    ]


def _strip_part(p: dict) -> dict:
    return {
        "id": p.get("id"),
        "part_type": p.get("part_type"),
        "body": p.get("body"),
        "created_at": p.get("created_at"),
        "updated_at": p.get("updated_at"),
        "notified_at": p.get("notified_at"),
        "author": _strip_admin_ref(p.get("author")),
        "attachments": p.get("attachments") or [],
        "assigned_to": _strip_admin_ref(p.get("assigned_to")),
    }


def _strip_article(a: dict, include_full: bool = False) -> dict:
    if not isinstance(a, dict):
        return a
    out: dict[str, Any] = {
        "id": a.get("id"),
        "title": a.get("title"),
        "description": a.get("description"),
        "url": a.get("url"),
        "state": a.get("state"),
        "author_id": a.get("author_id"),
        "parent_id": a.get("parent_id"),
        "parent_type": a.get("parent_type"),
        "created_at": a.get("created_at"),
        "updated_at": a.get("updated_at"),
    }
    if include_full:
        out["body"] = a.get("body")
        out["default_locale"] = a.get("default_locale")
        out["translated_content"] = a.get("translated_content")
    return out


def _strip_ticket(t: dict, include_full: bool = False) -> dict:
    if not isinstance(t, dict):
        return t
    contacts_block = t.get("contacts") or {}
    contacts_list = (
        contacts_block.get("contacts")
        if isinstance(contacts_block, dict)
        else contacts_block
    ) or []
    out: dict[str, Any] = {
        "id": t.get("id"),
        "ticket_id": t.get("ticket_id"),
        "ticket_type_id": (t.get("ticket_type") or {}).get("id")
        if isinstance(t.get("ticket_type"), dict)
        else t.get("ticket_type_id"),
        "category": (t.get("ticket_type") or {}).get("category")
        if isinstance(t.get("ticket_type"), dict)
        else None,
        "state": t.get("ticket_state_external_label") or t.get("state"),
        "open": t.get("open"),
        "admin_assignee_id": t.get("admin_assignee_id"),
        "team_assignee_id": t.get("team_assignee_id"),
        "created_at": t.get("created_at"),
        "updated_at": t.get("updated_at"),
        "snoozed_until": t.get("snoozed_until"),
        "ticket_attributes": t.get("ticket_attributes") or {},
        "contacts": [_strip_contact_ref(x) for x in contacts_list],
    }
    if include_full:
        parts_block = t.get("ticket_parts") or {}
        parts = (
            parts_block.get("ticket_parts")
            if isinstance(parts_block, dict)
            else parts_block
        ) or []
        out["ticket_parts"] = [_strip_part(p) for p in parts]
    return out


def _strip_type_attrs(attrs) -> list[dict]:
    if isinstance(attrs, dict):
        items = attrs.get("data") or attrs.get("ticket_type_attributes") or []
    elif isinstance(attrs, list):
        items = attrs
    else:
        items = []
    return [
        {
            "id": a.get("id"),
            "name": a.get("name"),
            "description": a.get("description"),
            "data_type": a.get("data_type"),
            "required_to_create": a.get("required_to_create"),
            "required_to_create_for_contacts": a.get("required_to_create_for_contacts"),
            "visible_on_create": a.get("visible_on_create"),
            "visible_to_contacts": a.get("visible_to_contacts"),
        }
        for a in items
        if isinstance(a, dict)
    ]


def _strip_company(c: dict, include_full: bool = False) -> dict:
    if not isinstance(c, dict):
        return c
    out: dict[str, Any] = {
        "id": c.get("id"),
        "company_id": c.get("company_id"),
        "name": c.get("name"),
        "plan": (c.get("plan") or {}).get("name")
        if isinstance(c.get("plan"), dict)
        else c.get("plan"),
        "monthly_spend": c.get("monthly_spend"),
        "user_count": c.get("user_count"),
        "session_count": c.get("session_count"),
        "size": c.get("size"),
        "industry": c.get("industry"),
        "website": c.get("website"),
        "created_at": c.get("created_at"),
        "updated_at": c.get("updated_at"),
        "custom_attributes": c.get("custom_attributes") or {},
    }
    if include_full:
        out["tags"] = _strip_tag_list(c.get("tags"))
        out["segments"] = (
            (c.get("segments") or {}).get("segments")
            if isinstance(c.get("segments"), dict)
            else c.get("segments") or []
        )
    return out


def _strip_contact(c: dict, include_relations: bool = False) -> dict:
    if not isinstance(c, dict):
        return c
    out: dict[str, Any] = {
        "id": c.get("id"),
        "role": c.get("role"),
        "external_id": c.get("external_id"),
        "email": c.get("email"),
        "phone": c.get("phone"),
        "name": c.get("name"),
        "created_at": c.get("created_at"),
        "updated_at": c.get("updated_at"),
        "last_seen_at": c.get("last_seen_at"),
        "signed_up_at": c.get("signed_up_at"),
        "custom_attributes": c.get("custom_attributes") or {},
    }
    if include_relations:
        tags = c.get("tags") or {}
        companies = c.get("companies") or {}
        out["tags"] = _strip_tag_list(tags)
        if isinstance(companies, dict):
            comp_list = companies.get("data") or companies.get("companies") or []
        else:
            comp_list = companies
        out["companies"] = [
            {"id": x.get("id"), "name": x.get("name")}
            for x in comp_list
            if isinstance(x, dict)
        ]
    return out


_TICKET_ATTR_FLAGS = (
    "required_to_create",
    "required_to_create_for_contacts",
    "visible_on_create",
    "visible_to_contacts",
    "multiline",
    "list_items",
    "allow_multiple_values",
)

_ARTICLE_FIELDS = (
    "description",
    "body",
    "state",
    "parent_id",
    "parent_type",
    "translated_content",
)

_COLLECTION_FIELDS = ("description", "parent_id", "translated_content")


def _seg(value: Any) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _required_bool(params: dict, name: str) -> bool:
    if params.get(name) is None:
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    if not isinstance(params[name], bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be true or false")
    return params[name]


def _required_list(params: dict, name: str) -> list:
    value = _required(params, name)
    if not isinstance(value, list) or not value:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    return value


def _pick(params: dict, keys: tuple) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _one_of(params: dict, pairs: tuple) -> tuple[str, Any]:
    for param_name, wire_name in pairs:
        if params.get(param_name):
            return wire_name, params[param_name]
    names = ", ".join(p for p, _ in pairs)
    raise ExecutionError(BAD_REQUEST, f"one of {names} is required")


def _as_int(value: Any, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be an integer, got {value!r}"
        ) from None


def _cursor_query(params: dict) -> Optional[list]:
    query: list[tuple[str, str]] = []
    if params.get("per_page") is not None:
        query.append(("per_page", str(_clamp(params["per_page"], 1, 150))))
    if params.get("starting_after"):
        query.append(("starting_after", params["starting_after"]))
    return query or None


def _list_shape(resp: dict, strip, keys: tuple = ("data",)) -> dict:
    items: list = []
    for key in keys:
        if isinstance(resp.get(key), list):
            items = resp[key]
            break
    return {
        "data": [strip(x) for x in items if isinstance(x, dict)],
        "pages": resp.get("pages") or {},
        "total_count": resp.get("total_count"),
    }


def _deleted(resp: dict, fallback_id: Any) -> dict:
    return {
        "id": resp.get("id", fallback_id),
        "object": resp.get("object") or resp.get("type"),
        "deleted": resp.get("deleted", True),
    }


def _news_payload(params: dict) -> dict:
    payload: dict[str, Any] = {
        "title": _required(params, "title"),
        "sender_id": _as_int(_required(params, "sender_id"), "sender_id"),
    }
    payload.update(
        _pick(params, ("body", "state", "deliver_silently", "labels", "reactions"))
    )
    assignments = params.get("newsfeed_assignments")
    if assignments:
        payload["newsfeed_assignments"] = [
            {
                **{"newsfeed_id": _as_int(a.get("newsfeed_id"), "newsfeed_id")},
                **_pick(a, ("published_at",)),
            }
            for a in assignments
            if isinstance(a, dict)
        ]
    return payload


def _strip_admin(a: dict) -> dict:
    if not isinstance(a, dict):
        return a
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "email": a.get("email"),
        "job_title": a.get("job_title"),
        "away_mode_enabled": a.get("away_mode_enabled"),
        "away_mode_reassign": a.get("away_mode_reassign"),
        "has_inbox_seat": a.get("has_inbox_seat"),
        "team_ids": a.get("team_ids") or [],
    }


def _strip_tag(t: dict) -> dict:
    if not isinstance(t, dict):
        return t
    return {"id": t.get("id"), "name": t.get("name"), "type": t.get("type")}


def _strip_note(n: dict) -> dict:
    if not isinstance(n, dict):
        return n
    contact = n.get("contact") or {}
    return {
        "id": n.get("id"),
        "body": n.get("body"),
        "created_at": n.get("created_at"),
        "contact_id": contact.get("id") if isinstance(contact, dict) else None,
        "author": _strip_admin_ref(n.get("author")),
    }


def _strip_segment(s: dict) -> dict:
    if not isinstance(s, dict):
        return s
    return {
        "id": s.get("id"),
        "name": s.get("name"),
        "person_type": s.get("person_type"),
        "created_at": s.get("created_at"),
        "updated_at": s.get("updated_at"),
        "count": s.get("count"),
    }


def _strip_subscription_type(s: dict) -> dict:
    if not isinstance(s, dict):
        return s
    default = s.get("default_translation") or {}
    return {
        "id": s.get("id"),
        "name": default.get("name"),
        "description": default.get("description"),
        "state": s.get("state"),
        "consent_type": s.get("consent_type"),
        "content_types": s.get("content_types") or [],
    }


def _strip_ticket_type(t: dict) -> dict:
    if not isinstance(t, dict):
        return t
    return {
        "id": t.get("id"),
        "name": t.get("name"),
        "description": t.get("description"),
        "category": t.get("category"),
        "icon": t.get("icon"),
        "archived": t.get("archived"),
        "is_internal": t.get("is_internal"),
        "ticket_type_attributes": _strip_type_attrs(t.get("ticket_type_attributes")),
    }


def _strip_help_center(h: dict) -> dict:
    if not isinstance(h, dict):
        return h
    return {
        "id": h.get("id"),
        "identifier": h.get("identifier"),
        "display_name": h.get("display_name"),
        "website_turned_on": h.get("website_turned_on"),
        "created_at": h.get("created_at"),
        "updated_at": h.get("updated_at"),
    }


def _strip_collection(c: dict) -> dict:
    if not isinstance(c, dict):
        return c
    return {
        "id": c.get("id"),
        "name": c.get("name"),
        "description": c.get("description"),
        "url": c.get("url"),
        "icon": c.get("icon"),
        "order": c.get("order"),
        "parent_id": c.get("parent_id"),
        "help_center_id": c.get("help_center_id"),
        "default_locale": c.get("default_locale"),
        "translated_content": c.get("translated_content"),
        "created_at": c.get("created_at"),
        "updated_at": c.get("updated_at"),
    }


def _strip_news_item(n: dict) -> dict:
    if not isinstance(n, dict):
        return n
    return {
        "id": n.get("id"),
        "title": n.get("title"),
        "body": n.get("body"),
        "sender_id": n.get("sender_id"),
        "state": n.get("state"),
        "labels": n.get("labels") or [],
        "reactions": n.get("reactions") or [],
        "deliver_silently": n.get("deliver_silently"),
        "newsfeed_assignments": n.get("newsfeed_assignments") or [],
        "cover_image_url": n.get("cover_image_url"),
        "created_at": n.get("created_at"),
        "updated_at": n.get("updated_at"),
    }


def _strip_newsfeed(n: dict) -> dict:
    if not isinstance(n, dict):
        return n
    return {
        "id": n.get("id"),
        "name": n.get("name"),
        "created_at": n.get("created_at"),
        "updated_at": n.get("updated_at"),
    }


def _strip_data_attribute(a: dict) -> dict:
    if not isinstance(a, dict):
        return a
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "full_name": a.get("full_name"),
        "label": a.get("label"),
        "description": a.get("description"),
        "model": a.get("model"),
        "data_type": a.get("data_type"),
        "options": a.get("options") or [],
        "custom": a.get("custom"),
        "archived": a.get("archived"),
        "api_writable": a.get("api_writable"),
        "messenger_writable": a.get("messenger_writable"),
        "ui_writable": a.get("ui_writable"),
    }


def _strip_export_job(j: dict) -> dict:
    if not isinstance(j, dict):
        return j
    return {
        "job_identifier": j.get("job_identifier"),
        "status": j.get("status"),
        "download_expires_at": j.get("download_expires_at"),
        "download_url": j.get("download_url"),
    }


def _strip_visitor(v: dict) -> dict:
    if not isinstance(v, dict):
        return v
    return {
        "id": v.get("id"),
        "user_id": v.get("user_id"),
        "name": v.get("name"),
        "email": v.get("email"),
        "phone": v.get("phone"),
        "created_at": v.get("created_at"),
        "updated_at": v.get("updated_at"),
        "last_request_at": v.get("last_request_at"),
        "custom_attributes": v.get("custom_attributes") or {},
        "tags": _strip_tag_list(v.get("tags")),
    }


def _strip_content_source(s: dict) -> dict:
    if not isinstance(s, dict):
        return s
    return {
        "id": s.get("id"),
        "url": s.get("url"),
        "status": s.get("status"),
        "sync_behavior": s.get("sync_behavior"),
        "last_synced_at": s.get("last_synced_at"),
        "created_at": s.get("created_at"),
        "updated_at": s.get("updated_at"),
    }


def _strip_internal_article(a: dict) -> dict:
    if not isinstance(a, dict):
        return a
    return {
        "id": a.get("id"),
        "title": a.get("title"),
        "body": a.get("body"),
        "owner_id": a.get("owner_id"),
        "author_id": a.get("author_id"),
        "locale": a.get("locale"),
        "created_at": a.get("created_at"),
        "updated_at": a.get("updated_at"),
    }


def _strip_external_page(p: dict) -> dict:
    if not isinstance(p, dict):
        return p
    return {
        "id": p.get("id"),
        "external_id": p.get("external_id"),
        "source_id": p.get("source_id"),
        "title": p.get("title"),
        "html": p.get("html"),
        "url": p.get("url"),
        "locale": p.get("locale"),
        "ai_agent_availability": p.get("ai_agent_availability"),
        "ai_copilot_availability": p.get("ai_copilot_availability"),
        "fin_availability": p.get("fin_availability"),
        "remove_from_ai_agent": p.get("remove_from_ai_agent"),
        "created_at": p.get("created_at"),
        "updated_at": p.get("updated_at"),
    }
