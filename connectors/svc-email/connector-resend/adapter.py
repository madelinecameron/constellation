"""Resend connector adapter — pure business logic.

Resend REST API v1 (https://resend.com/docs/api-reference/introduction).
Auth: HTTP Bearer with the operator's API key (``re_…``). Keys are
created at https://resend.com/api-keys with either "Sending access"
(emails + batch) or "Full access" (domains, audiences, contacts,
broadcasts). Permission scoping is per-key — there's no per-call
negotiation.

Capability map:
    resend.list_domains            -> GET    /domains
    resend.get_domain              -> GET    /domains/{id}
    resend.create_domain           -> POST   /domains
    resend.verify_domain           -> POST   /domains/{id}/verify
    resend.send_email              -> POST   /emails
    resend.send_batch              -> POST   /emails/batch
    resend.get_email               -> GET    /emails/{id}
    resend.cancel_scheduled_email  -> POST   /emails/{id}/cancel
    resend.list_audiences          -> GET    /audiences
    resend.create_audience         -> POST   /audiences
    resend.list_contacts           -> GET    /audiences/{aud}/contacts
    resend.create_contact          -> POST   /audiences/{aud}/contacts
    resend.update_contact          -> PATCH  /audiences/{aud}/contacts/{id}
    resend.delete_contact          -> DELETE /audiences/{aud}/contacts/{id}
    resend.list_broadcasts         -> GET    /broadcasts
    resend.create_broadcast        -> POST   /broadcasts
    resend.send_broadcast          -> POST   /broadcasts/{id}/send
    resend.list_api_keys           -> GET    /api-keys

Further capabilities (emails, receiving, domains, contacts, segments,
topics, contact properties, broadcasts, templates, webhooks,
suppressions, logs, usage, automations, events, OAuth grants, inboxes)
map 1:1 onto the endpoint named in each handler.
"""

import json
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.resend.com"

# Body fields supported by POST /emails. Param names are passed through to
# Resend untouched.
_EMAIL_BODY_FIELDS = (
    "from",
    "to",
    "cc",
    "bcc",
    "reply_to",
    "subject",
    "html",
    "text",
    "headers",
    "tags",
    "attachments",
    "scheduled_at",
    "template",
    "topic_id",
)

_PAGE_KEYS = ("limit", "after", "before")

_SECRET_FIELDS = ("token", "secret", "signing_secret")


class ResendAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "resend.list_domains", credentials, params={"limit": 1}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "resend.list_domains": self._list_domains,
            "resend.get_domain": self._get_domain,
            "resend.create_domain": self._create_domain,
            "resend.verify_domain": self._verify_domain,
            "resend.update_domain": self._update_domain,
            "resend.delete_domain": self._delete_domain,
            "resend.claim_domain": self._claim_domain,
            "resend.get_domain_claim": self._get_domain_claim,
            "resend.verify_domain_claim": self._verify_domain_claim,
            "resend.send_email": self._send_email,
            "resend.send_batch": self._send_batch,
            "resend.get_email": self._get_email,
            "resend.cancel_scheduled_email": self._cancel_scheduled_email,
            "resend.list_emails": self._list_emails,
            "resend.update_email": self._update_email,
            "resend.share_email": self._share_email,
            "resend.list_email_attachments": self._list_email_attachments,
            "resend.get_email_attachment": self._get_email_attachment,
            "resend.get_email_metrics": self._get_email_metrics,
            "resend.list_received_emails": self._list_received_emails,
            "resend.get_received_email": self._get_received_email,
            "resend.list_received_email_attachments": (
                self._list_received_email_attachments
            ),
            "resend.get_received_email_attachment": (
                self._get_received_email_attachment
            ),
            "resend.list_audiences": self._list_audiences,
            "resend.create_audience": self._create_audience,
            "resend.list_contacts": self._list_contacts,
            "resend.create_contact": self._create_contact,
            "resend.update_contact": self._update_contact,
            "resend.delete_contact": self._delete_contact,
            "resend.get_contact": self._get_contact,
            "resend.list_contact_segments": self._list_contact_segments,
            "resend.add_contact_to_segment": self._add_contact_to_segment,
            "resend.remove_contact_from_segment": self._remove_contact_from_segment,
            "resend.list_contact_topics": self._list_contact_topics,
            "resend.update_contact_topics": self._update_contact_topics,
            "resend.create_contact_import": self._create_contact_import,
            "resend.list_contact_imports": self._list_contact_imports,
            "resend.get_contact_import": self._get_contact_import,
            "resend.list_contact_properties": self._list_contact_properties,
            "resend.get_contact_property": self._get_contact_property,
            "resend.create_contact_property": self._create_contact_property,
            "resend.update_contact_property": self._update_contact_property,
            "resend.delete_contact_property": self._delete_contact_property,
            "resend.list_segments": self._list_segments,
            "resend.get_segment": self._get_segment,
            "resend.create_segment": self._create_segment,
            "resend.update_segment": self._update_segment,
            "resend.delete_segment": self._delete_segment,
            "resend.list_segment_contacts": self._list_segment_contacts,
            "resend.get_segment_metrics": self._get_segment_metrics,
            "resend.list_topics": self._list_topics,
            "resend.get_topic": self._get_topic,
            "resend.create_topic": self._create_topic,
            "resend.update_topic": self._update_topic,
            "resend.delete_topic": self._delete_topic,
            "resend.list_broadcasts": self._list_broadcasts,
            "resend.create_broadcast": self._create_broadcast,
            "resend.send_broadcast": self._send_broadcast,
            "resend.get_broadcast": self._get_broadcast,
            "resend.update_broadcast": self._update_broadcast,
            "resend.delete_broadcast": self._delete_broadcast,
            "resend.cancel_broadcast": self._cancel_broadcast,
            "resend.duplicate_broadcast": self._duplicate_broadcast,
            "resend.list_broadcast_recipients": self._list_broadcast_recipients,
            "resend.list_broadcast_clicked_links": (self._list_broadcast_clicked_links),
            "resend.list_templates": self._list_templates,
            "resend.get_template": self._get_template,
            "resend.create_template": self._create_template,
            "resend.update_template": self._update_template,
            "resend.delete_template": self._delete_template,
            "resend.publish_template": self._publish_template,
            "resend.duplicate_template": self._duplicate_template,
            "resend.list_webhooks": self._list_webhooks,
            "resend.get_webhook": self._get_webhook,
            "resend.create_webhook": self._create_webhook,
            "resend.update_webhook": self._update_webhook,
            "resend.delete_webhook": self._delete_webhook,
            "resend.rotate_webhook_signing_secret": (
                self._rotate_webhook_signing_secret
            ),
            "resend.list_webhook_events": self._list_webhook_events,
            "resend.get_webhook_event": self._get_webhook_event,
            "resend.replay_webhook_event": self._replay_webhook_event,
            "resend.list_webhook_event_attempts": self._list_webhook_event_attempts,
            "resend.list_suppressions": self._list_suppressions,
            "resend.get_suppression": self._get_suppression,
            "resend.add_suppression": self._add_suppression,
            "resend.remove_suppression": self._remove_suppression,
            "resend.add_suppressions_batch": self._add_suppressions_batch,
            "resend.remove_suppressions_batch": self._remove_suppressions_batch,
            "resend.list_logs": self._list_logs,
            "resend.get_log": self._get_log,
            "resend.get_usage": self._get_usage,
            "resend.list_automations": self._list_automations,
            "resend.get_automation": self._get_automation,
            "resend.create_automation": self._create_automation,
            "resend.update_automation": self._update_automation,
            "resend.delete_automation": self._delete_automation,
            "resend.duplicate_automation": self._duplicate_automation,
            "resend.stop_automation": self._stop_automation,
            "resend.list_automation_runs": self._list_automation_runs,
            "resend.get_automation_run": self._get_automation_run,
            "resend.list_events": self._list_events,
            "resend.get_event": self._get_event,
            "resend.create_event": self._create_event,
            "resend.update_event": self._update_event,
            "resend.delete_event": self._delete_event,
            "resend.send_event": self._send_event,
            "resend.list_api_keys": self._list_api_keys,
            "resend.update_api_key": self._update_api_key,
            "resend.delete_api_key": self._delete_api_key,
            "resend.list_oauth_grants": self._list_oauth_grants,
            "resend.revoke_oauth_grant": self._revoke_oauth_grant,
            "resend.list_inboxes": self._list_inboxes,
            "resend.get_inbox": self._get_inbox,
            "resend.create_inbox": self._create_inbox,
            "resend.update_inbox": self._update_inbox,
            "resend.delete_inbox": self._delete_inbox,
            "resend.get_inbox_agent": self._get_inbox_agent,
            "resend.update_inbox_agent": self._update_inbox_agent,
            "resend.list_inbox_labels": self._list_inbox_labels,
            "resend.create_inbox_label": self._create_inbox_label,
            "resend.update_inbox_label": self._update_inbox_label,
            "resend.delete_inbox_label": self._delete_inbox_label,
            "resend.list_inbox_threads": self._list_inbox_threads,
            "resend.search_inbox_threads": self._search_inbox_threads,
            "resend.get_inbox_thread": self._get_inbox_thread,
            "resend.update_inbox_thread": self._update_inbox_thread,
            "resend.delete_inbox_thread": self._delete_inbox_thread,
            "resend.add_inbox_thread_labels": self._add_inbox_thread_labels,
            "resend.set_inbox_thread_labels": self._set_inbox_thread_labels,
            "resend.remove_inbox_thread_label": self._remove_inbox_thread_label,
            "resend.list_inbox_thread_emails": self._list_inbox_thread_emails,
            "resend.get_inbox_thread_email": self._get_inbox_thread_email,
            "resend.reply_inbox_thread_email": self._reply_inbox_thread_email,
            "resend.forward_inbox_thread_email": self._forward_inbox_thread_email,
            "resend.list_inbox_drafts": self._list_inbox_drafts,
            "resend.create_inbox_draft": self._create_inbox_draft,
            "resend.get_inbox_draft": self._get_inbox_draft,
            "resend.update_inbox_draft": self._update_inbox_draft,
            "resend.delete_inbox_draft": self._delete_inbox_draft,
            "resend.send_inbox_draft": self._send_inbox_draft,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Transport ------------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    def _get(self, credentials: dict, path: str, query: dict | None = None) -> dict:
        http, headers = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": headers}
        if query:
            kwargs["params"] = query
        return http.get_json(path, **kwargs) or {}

    def _list(self, credentials: dict, path: str, query: dict | None = None) -> dict:
        return self._get(credentials, path, query) or {"data": []}

    def _post(
        self,
        credentials: dict,
        path: str,
        body: Any = None,
        idempotency_key: Any = None,
    ) -> dict:
        http, headers = self._http(credentials)
        if idempotency_key:
            headers = {**headers, "Idempotency-Key": str(idempotency_key)}
        return http.post_json(path, json=body, headers=headers) or {}

    def _put(self, credentials: dict, path: str, body: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.put(path, json=body, headers=headers)
        return resp.json() if resp.content else {}

    def _patch(self, credentials: dict, path: str, body: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.patch(path, json=body, headers=headers)
        return resp.json() if resp.content else {}

    def _delete(self, credentials: dict, path: str, fallback: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.delete(path, headers=headers)
        return resp.json() if resp.content else fallback

    # -- Domains --------------------------------------------------------------

    def _list_domains(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/domains", _page(params))

    def _get_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        return self._get(credentials, f"/domains/{domain_id}")

    def _create_domain(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        body: dict[str, Any] = {"name": name}
        if params.get("region"):
            body["region"] = params["region"]
        body.update(_pick(params, _DOMAIN_SETTINGS + ("custom_return_path",)))
        return self._post(credentials, "/domains", body)

    def _verify_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        return self._post(credentials, f"/domains/{domain_id}/verify")

    def _update_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        body = _require_any(params, _DOMAIN_SETTINGS, "update_domain")
        return self._patch(credentials, f"/domains/{domain_id}", body)

    def _delete_domain(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        return self._delete(
            credentials,
            f"/domains/{domain_id}",
            {"id": params["domain_id"], "deleted": True},
        )

    def _claim_domain(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        body.update(
            _pick(
                params,
                (
                    "region",
                    "custom_return_path",
                    "open_tracking",
                    "click_tracking",
                    "tracking_subdomain",
                ),
            )
        )
        return self._post(credentials, "/domains/claim", body)

    def _get_domain_claim(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        return self._get(credentials, f"/domains/{domain_id}/claim")

    def _verify_domain_claim(self, params: dict, credentials: dict) -> dict:
        domain_id = _seg(params, "domain_id")
        return self._post(credentials, f"/domains/{domain_id}/claim/verify")

    # -- Emails ---------------------------------------------------------------

    def _send_email(self, params: dict, credentials: dict) -> dict:
        _required(params, "to")
        _check_email_content(params, "send_email")
        http, headers = self._http(credentials)
        request_headers = dict(headers)
        # Resend's official idempotency mechanism is a header; expose it via
        # the body param for the agent's convenience and forward as a header.
        if params.get("idempotency_key"):
            request_headers["Idempotency-Key"] = str(params["idempotency_key"])
        body = _email_body(params)
        return http.post_json("/emails", json=body, headers=request_headers) or {}

    def _send_batch(self, params: dict, credentials: dict) -> dict:
        emails = _required(params, "emails")
        if not isinstance(emails, list) or not emails:
            raise ExecutionError(BAD_REQUEST, "emails must be a non-empty array")
        for i, email in enumerate(emails):
            _required(email, "to")
            _check_email_content(email, f"send_batch emails[{i}]")
        http, headers = self._http(credentials)
        if params.get("idempotency_key"):
            headers = {**headers, "Idempotency-Key": str(params["idempotency_key"])}
        body = [_email_body(e) for e in emails]
        return http.post_json("/emails/batch", json=body, headers=headers) or {
            "data": []
        }

    def _get_email(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        return self._get(credentials, f"/emails/{email_id}")

    def _cancel_scheduled_email(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        return self._post(credentials, f"/emails/{email_id}/cancel")

    def _list_emails(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/emails", _page(params))

    def _update_email(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        body = {"scheduled_at": _required(params, "scheduled_at")}
        return self._patch(credentials, f"/emails/{email_id}", body)

    def _share_email(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        body = _pick(params, ("expires_in",))
        return self._post(credentials, f"/emails/{email_id}/share", body or None)

    def _list_email_attachments(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        return self._list(credentials, f"/emails/{email_id}/attachments", _page(params))

    def _get_email_attachment(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        attachment_id = _seg(params, "attachment_id")
        return self._get(credentials, f"/emails/{email_id}/attachments/{attachment_id}")

    def _get_email_metrics(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("start_date", "end_date", "timezone", "granularity"))
        query.update(
            _csv_query(
                params,
                ("metrics", "dimensions", "domain_ids", "email_ids", "broadcast_ids"),
                {
                    "domain_ids": "domain_id",
                    "email_ids": "email_id",
                    "broadcast_ids": "broadcast_id",
                },
            )
        )
        return self._get(credentials, "/emails/metrics", query)

    # -- Receiving ------------------------------------------------------------

    def _list_received_emails(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/emails/receiving", _page(params))

    def _get_received_email(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        return self._get(credentials, f"/emails/receiving/{email_id}")

    def _list_received_email_attachments(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        return self._list(
            credentials, f"/emails/receiving/{email_id}/attachments", _page(params)
        )

    def _get_received_email_attachment(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        attachment_id = _seg(params, "attachment_id")
        return self._get(
            credentials,
            f"/emails/receiving/{email_id}/attachments/{attachment_id}",
        )

    # -- Audiences ------------------------------------------------------------

    def _list_audiences(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        return http.get_json("/audiences", headers=headers) or {"data": []}

    def _create_audience(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, headers = self._http(credentials)
        return http.post_json("/audiences", json={"name": name}, headers=headers) or {}

    # -- Contacts -------------------------------------------------------------

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, _contacts_base(params), _page(params))

    def _create_contact(self, params: dict, credentials: dict) -> dict:
        email = _required(params, "email")
        body: dict[str, Any] = {"email": email}
        body.update(
            _pick(params, ("first_name", "last_name", "unsubscribed", "properties"))
        )
        if params.get("segment_ids"):
            body["segments"] = [{"id": s} for s in params["segment_ids"]]
        if params.get("topics"):
            body["topics"] = params["topics"]
        return self._post(credentials, _contacts_base(params), body)

    def _update_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(params, "contact_id")
        body = _require_any(
            params,
            ("email", "first_name", "last_name", "unsubscribed", "properties"),
            "update_contact",
        )
        return self._patch(credentials, f"{_contacts_base(params)}/{contact_id}", body)

    def _delete_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(params, "contact_id")
        return self._delete(
            credentials,
            f"{_contacts_base(params)}/{contact_id}",
            {"id": params["contact_id"], "deleted": True},
        )

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(params, "contact_id")
        return self._get(credentials, f"/contacts/{contact_id}")

    def _list_contact_segments(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(params, "contact_id")
        return self._list(
            credentials, f"/contacts/{contact_id}/segments", _page(params)
        )

    def _add_contact_to_segment(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(params, "contact_id")
        segment_id = _seg(params, "segment_id")
        return self._post(credentials, f"/contacts/{contact_id}/segments/{segment_id}")

    def _remove_contact_from_segment(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(params, "contact_id")
        segment_id = _seg(params, "segment_id")
        return self._delete(
            credentials,
            f"/contacts/{contact_id}/segments/{segment_id}",
            {
                "contact_id": params["contact_id"],
                "segment_id": params["segment_id"],
                "deleted": True,
            },
        )

    def _list_contact_topics(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(params, "contact_id")
        return self._list(credentials, f"/contacts/{contact_id}/topics", _page(params))

    def _update_contact_topics(self, params: dict, credentials: dict) -> dict:
        contact_id = _seg(params, "contact_id")
        topics = _required(params, "topics")
        if not isinstance(topics, list) or not topics:
            raise ExecutionError(BAD_REQUEST, "topics must be a non-empty array")
        return self._patch(
            credentials, f"/contacts/{contact_id}/topics", {"topics": topics}
        )

    def _create_contact_import(self, params: dict, credentials: dict) -> dict:
        csv_text = _required(params, "csv")
        form: dict[str, str] = {}
        if params.get("column_map"):
            form["column_map"] = json.dumps(params["column_map"])
        if params.get("on_conflict"):
            form["on_conflict"] = params["on_conflict"]
        if params.get("segment_ids"):
            form["segments"] = json.dumps([{"id": s} for s in params["segment_ids"]])
        if params.get("topics"):
            form["topics"] = json.dumps(params["topics"])
        http, headers = self._http(credentials)
        files = {"file": ("contacts.csv", str(csv_text).encode("utf-8"), "text/csv")}
        resp = http.post("/contacts/imports", data=form, files=files, headers=headers)
        return resp.json() if resp.content else {}

    def _list_contact_imports(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/contacts/imports", _page(params, ("status",)))

    def _get_contact_import(self, params: dict, credentials: dict) -> dict:
        import_id = _seg(params, "import_id")
        return self._get(credentials, f"/contacts/imports/{import_id}")

    # -- Contact properties ---------------------------------------------------

    def _list_contact_properties(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/contact-properties", _page(params))

    def _get_contact_property(self, params: dict, credentials: dict) -> dict:
        property_id = _seg(params, "property_id")
        return self._get(credentials, f"/contact-properties/{property_id}")

    def _create_contact_property(self, params: dict, credentials: dict) -> dict:
        body = {
            "key": _required(params, "key"),
            "type": _required(params, "type"),
        }
        body.update(_pick(params, ("fallback_value",)))
        return self._post(credentials, "/contact-properties", body)

    def _update_contact_property(self, params: dict, credentials: dict) -> dict:
        property_id = _seg(params, "property_id")
        body = {"fallback_value": _required(params, "fallback_value")}
        return self._patch(credentials, f"/contact-properties/{property_id}", body)

    def _delete_contact_property(self, params: dict, credentials: dict) -> dict:
        property_id = _seg(params, "property_id")
        return self._delete(
            credentials,
            f"/contact-properties/{property_id}",
            {"id": params["property_id"], "deleted": True},
        )

    # -- Segments -------------------------------------------------------------

    def _list_segments(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/segments", _page(params))

    def _get_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(params, "segment_id")
        return self._get(credentials, f"/segments/{segment_id}")

    def _create_segment(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        body.update(_pick(params, ("audience_id", "filter")))
        return self._post(credentials, "/segments", body)

    def _update_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(params, "segment_id")
        body = {"name": _required(params, "name")}
        return self._patch(credentials, f"/segments/{segment_id}", body)

    def _delete_segment(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(params, "segment_id")
        return self._delete(
            credentials,
            f"/segments/{segment_id}",
            {"id": params["segment_id"], "deleted": True},
        )

    def _list_segment_contacts(self, params: dict, credentials: dict) -> dict:
        segment_id = _seg(params, "segment_id")
        return self._list(
            credentials, f"/segments/{segment_id}/contacts", _page(params)
        )

    def _get_segment_metrics(self, params: dict, credentials: dict) -> dict:
        query = _csv_query(
            params,
            ("metrics", "dimensions", "segment_ids"),
            {"segment_ids": "segment_id"},
        )
        return self._get(credentials, "/segments/metrics", query)

    # -- Topics ---------------------------------------------------------------

    def _list_topics(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/topics", _page(params))

    def _get_topic(self, params: dict, credentials: dict) -> dict:
        topic_id = _seg(params, "topic_id")
        return self._get(credentials, f"/topics/{topic_id}")

    def _create_topic(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "default_subscription": _required(params, "default_subscription"),
        }
        body.update(_pick(params, ("description", "visibility")))
        return self._post(credentials, "/topics", body)

    def _update_topic(self, params: dict, credentials: dict) -> dict:
        topic_id = _seg(params, "topic_id")
        body = _require_any(
            params, ("name", "description", "visibility"), "update_topic"
        )
        return self._patch(credentials, f"/topics/{topic_id}", body)

    def _delete_topic(self, params: dict, credentials: dict) -> dict:
        topic_id = _seg(params, "topic_id")
        return self._delete(
            credentials,
            f"/topics/{topic_id}",
            {"id": params["topic_id"], "deleted": True},
        )

    # -- Broadcasts -----------------------------------------------------------

    def _list_broadcasts(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/broadcasts", _page(params))

    def _create_broadcast(self, params: dict, credentials: dict) -> dict:
        if not (params.get("segment_id") or params.get("audience_id")):
            raise ExecutionError(
                BAD_REQUEST,
                "create_broadcast requires one of: segment_id, audience_id",
            )
        from_addr = _required(params, "from")
        subject = _required(params, "subject")
        if not (params.get("html") or params.get("text")):
            raise ExecutionError(
                BAD_REQUEST,
                "create_broadcast requires at least one of: html, text",
            )
        body: dict[str, Any] = {"from": from_addr, "subject": subject}
        body.update(_pick(params, ("audience_id", "segment_id")))
        body.update(
            _pick(
                params,
                (
                    "html",
                    "text",
                    "name",
                    "reply_to",
                    "preview_text",
                    "topic_id",
                    "send",
                    "scheduled_at",
                ),
            )
        )
        return self._post(credentials, "/broadcasts", body)

    def _send_broadcast(self, params: dict, credentials: dict) -> dict:
        broadcast_id = _seg(params, "broadcast_id")
        body: dict[str, Any] = {}
        if params.get("scheduled_at"):
            body["scheduled_at"] = params["scheduled_at"]
        return self._post(credentials, f"/broadcasts/{broadcast_id}/send", body or None)

    def _get_broadcast(self, params: dict, credentials: dict) -> dict:
        broadcast_id = _seg(params, "broadcast_id")
        return self._get(credentials, f"/broadcasts/{broadcast_id}")

    def _update_broadcast(self, params: dict, credentials: dict) -> dict:
        broadcast_id = _seg(params, "broadcast_id")
        body = _require_any(
            params,
            (
                "name",
                "segment_id",
                "audience_id",
                "from",
                "subject",
                "reply_to",
                "preview_text",
                "html",
                "text",
                "topic_id",
            ),
            "update_broadcast",
        )
        return self._patch(credentials, f"/broadcasts/{broadcast_id}", body)

    def _delete_broadcast(self, params: dict, credentials: dict) -> dict:
        broadcast_id = _seg(params, "broadcast_id")
        return self._delete(
            credentials,
            f"/broadcasts/{broadcast_id}",
            {"id": params["broadcast_id"], "deleted": True},
        )

    def _cancel_broadcast(self, params: dict, credentials: dict) -> dict:
        broadcast_id = _seg(params, "broadcast_id")
        return self._post(credentials, f"/broadcasts/{broadcast_id}/cancel")

    def _duplicate_broadcast(self, params: dict, credentials: dict) -> dict:
        broadcast_id = _seg(params, "broadcast_id")
        return self._post(credentials, f"/broadcasts/{broadcast_id}/duplicate")

    def _list_broadcast_recipients(self, params: dict, credentials: dict) -> dict:
        broadcast_id = _seg(params, "broadcast_id")
        query = _page(params, ("email", "bounce_type"))
        query["type"] = _required(params, "type")
        return self._list(credentials, f"/broadcasts/{broadcast_id}/recipients", query)

    def _list_broadcast_clicked_links(self, params: dict, credentials: dict) -> dict:
        broadcast_id = _seg(params, "broadcast_id")
        return self._list(
            credentials, f"/broadcasts/{broadcast_id}/clicked-links", _page(params)
        )

    # -- Templates ------------------------------------------------------------

    def _list_templates(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/templates", _page(params))

    def _get_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        return self._get(credentials, f"/templates/{template_id}")

    def _create_template(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "html": _required(params, "html"),
        }
        body.update(_pick(params, _TEMPLATE_FIELDS))
        return self._post(credentials, "/templates", body)

    def _update_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        body = _require_any(
            params, ("name", "html") + _TEMPLATE_FIELDS, "update_template"
        )
        return self._patch(credentials, f"/templates/{template_id}", body)

    def _delete_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        return self._delete(
            credentials,
            f"/templates/{template_id}",
            {"id": params["template_id"], "deleted": True},
        )

    def _publish_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        return self._post(credentials, f"/templates/{template_id}/publish")

    def _duplicate_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        return self._post(credentials, f"/templates/{template_id}/duplicate")

    # -- Webhooks -------------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        payload = self._list(credentials, "/webhooks", _page(params))
        # signing_secret: lets the holder forge Resend webhook deliveries.
        return {
            **payload,
            "data": [
                scrub.drop(w or {}, _SECRET_FIELDS) for w in payload.get("data") or []
            ],
        }

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        payload = self._get(credentials, f"/webhooks/{webhook_id}")
        # signing_secret: lets the holder forge Resend webhook deliveries.
        return scrub.drop(payload, _SECRET_FIELDS)

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        body = {
            "endpoint": _required(params, "endpoint_url"),
            "events": _required(params, "events"),
        }
        payload = self._post(credentials, "/webhooks", body)
        # signing_secret: lets the holder forge Resend webhook deliveries.
        return scrub.drop(payload, _SECRET_FIELDS)

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        body: dict[str, Any] = {}
        if params.get("endpoint_url"):
            body["endpoint"] = params["endpoint_url"]
        body.update(_pick(params, ("events", "status")))
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_webhook requires at least one of: endpoint_url, events, status",
            )
        return self._patch(credentials, f"/webhooks/{webhook_id}", body)

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        return self._delete(
            credentials,
            f"/webhooks/{webhook_id}",
            {"id": params["webhook_id"], "deleted": True},
        )

    def _rotate_webhook_signing_secret(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        payload = self._post(
            credentials, f"/webhooks/{webhook_id}/signing-secret/rotate"
        )
        # signing_secret: lets the holder forge Resend webhook deliveries.
        return scrub.drop(payload, _SECRET_FIELDS)

    def _list_webhook_events(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        return self._list(
            credentials,
            f"/webhooks/{webhook_id}/events",
            _pick(params, ("limit", "after")),
        )

    def _get_webhook_event(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        event_id = _seg(params, "event_id")
        return self._get(credentials, f"/webhooks/{webhook_id}/events/{event_id}")

    def _replay_webhook_event(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        event_id = _seg(params, "event_id")
        return self._post(
            credentials, f"/webhooks/{webhook_id}/events/{event_id}/replay"
        )

    def _list_webhook_event_attempts(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        event_id = _seg(params, "event_id")
        return self._list(
            credentials,
            f"/webhooks/{webhook_id}/events/{event_id}/attempts",
            _pick(params, ("limit", "after")),
        )

    # -- Suppressions ---------------------------------------------------------

    def _list_suppressions(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/suppressions", _page(params, ("origin",)))

    def _get_suppression(self, params: dict, credentials: dict) -> dict:
        suppression = _seg(params, "suppression")
        return self._get(credentials, f"/suppressions/{suppression}")

    def _add_suppression(self, params: dict, credentials: dict) -> dict:
        email = _required(params, "email")
        return self._post(credentials, "/suppressions", {"email": email})

    def _remove_suppression(self, params: dict, credentials: dict) -> dict:
        suppression = _seg(params, "suppression")
        return self._delete(
            credentials,
            f"/suppressions/{suppression}",
            {"id": params["suppression"], "deleted": True},
        )

    def _add_suppressions_batch(self, params: dict, credentials: dict) -> dict:
        emails = _required(params, "emails")
        if not isinstance(emails, list) or not emails:
            raise ExecutionError(BAD_REQUEST, "emails must be a non-empty array")
        return self._post(credentials, "/suppressions/batch/add", {"emails": emails})

    def _remove_suppressions_batch(self, params: dict, credentials: dict) -> dict:
        body = _require_any(params, ("emails", "ids"), "remove_suppressions_batch")
        return self._post(credentials, "/suppressions/batch/remove", body)

    # -- Logs and usage -------------------------------------------------------

    def _list_logs(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/logs", _page(params))

    def _get_log(self, params: dict, credentials: dict) -> dict:
        log_id = _seg(params, "log_id")
        payload = self._get(credentials, f"/logs/{log_id}")
        # request_body / response_body: echo API key tokens and webhook signing secrets.
        return {
            **payload,
            **{
                k: _scrub_deep(payload[k])
                for k in ("request_body", "response_body")
                if k in payload
            },
        }

    def _get_usage(self, params: dict, credentials: dict) -> dict:
        return self._get(credentials, "/usage")

    # -- Automations ----------------------------------------------------------

    def _list_automations(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/automations", _page(params, ("status",)))

    def _get_automation(self, params: dict, credentials: dict) -> dict:
        automation_id = _seg(params, "automation_id")
        return self._get(credentials, f"/automations/{automation_id}")

    def _create_automation(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "steps": _required(params, "steps"),
            "connections": params.get("connections") or [],
        }
        body.update(_pick(params, ("status",)))
        return self._post(credentials, "/automations", body)

    def _update_automation(self, params: dict, credentials: dict) -> dict:
        automation_id = _seg(params, "automation_id")
        body = _require_any(
            params, ("name", "status", "steps", "connections"), "update_automation"
        )
        return self._patch(credentials, f"/automations/{automation_id}", body)

    def _delete_automation(self, params: dict, credentials: dict) -> dict:
        automation_id = _seg(params, "automation_id")
        return self._delete(
            credentials,
            f"/automations/{automation_id}",
            {"id": params["automation_id"], "deleted": True},
        )

    def _duplicate_automation(self, params: dict, credentials: dict) -> dict:
        automation_id = _seg(params, "automation_id")
        return self._post(credentials, f"/automations/{automation_id}/duplicate")

    def _stop_automation(self, params: dict, credentials: dict) -> dict:
        automation_id = _seg(params, "automation_id")
        return self._post(credentials, f"/automations/{automation_id}/stop")

    def _list_automation_runs(self, params: dict, credentials: dict) -> dict:
        automation_id = _seg(params, "automation_id")
        query = {**_page(params), **_csv_query(params, ("status",))}
        return self._list(credentials, f"/automations/{automation_id}/runs", query)

    def _get_automation_run(self, params: dict, credentials: dict) -> dict:
        automation_id = _seg(params, "automation_id")
        run_id = _seg(params, "run_id")
        return self._get(credentials, f"/automations/{automation_id}/runs/{run_id}")

    # -- Events ---------------------------------------------------------------

    def _list_events(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/events", _page(params))

    def _get_event(self, params: dict, credentials: dict) -> dict:
        event = _seg(params, "event")
        return self._get(credentials, f"/events/{event}")

    def _create_event(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        body.update(_pick(params, ("schema",)))
        return self._post(credentials, "/events", body)

    def _update_event(self, params: dict, credentials: dict) -> dict:
        event = _seg(params, "event")
        if "schema" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: schema")
        return self._patch(
            credentials, f"/events/{event}", {"schema": params["schema"]}
        )

    def _delete_event(self, params: dict, credentials: dict) -> dict:
        event = _seg(params, "event")
        return self._delete(
            credentials, f"/events/{event}", {"id": params["event"], "deleted": True}
        )

    def _send_event(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"event": _required(params, "event")}
        target = _pick(params, ("contact_id", "email"))
        if len(target) != 1:
            raise ExecutionError(
                BAD_REQUEST, "send_event requires exactly one of: contact_id, email"
            )
        body.update(target)
        body.update(_pick(params, ("payload",)))
        return self._post(credentials, "/events/send", body)

    # -- API keys -------------------------------------------------------------

    def _list_api_keys(self, params: dict, credentials: dict) -> dict:
        payload = self._list(credentials, "/api-keys", _page(params))
        # Resend's /api-keys list returns IDs and names but some accounts
        # also see "token" on freshly-created keys. Drop any secret-shaped
        # fields per-item so a narrow capability can't extract a sibling
        # key. See specs/connector-response-scrubbing.md.
        items = payload.get("data") or []
        return {
            **payload,
            "data": [scrub.drop(k or {}, ["token", "secret"]) for k in items],
        }

    def _update_api_key(self, params: dict, credentials: dict) -> dict:
        api_key_id = _seg(params, "api_key_id")
        body = {"name": _required(params, "name")}
        return self._patch(credentials, f"/api-keys/{api_key_id}", body)

    def _delete_api_key(self, params: dict, credentials: dict) -> dict:
        api_key_id = _seg(params, "api_key_id")
        return self._delete(
            credentials,
            f"/api-keys/{api_key_id}",
            {"id": params["api_key_id"], "deleted": True},
        )

    # -- OAuth grants ---------------------------------------------------------

    def _list_oauth_grants(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/oauth/grants", _page(params))

    def _revoke_oauth_grant(self, params: dict, credentials: dict) -> dict:
        grant_id = _seg(params, "grant_id")
        return self._delete(
            credentials,
            f"/oauth/grants/{grant_id}",
            {"id": params["grant_id"], "revoked": True},
        )

    # -- Inboxes --------------------------------------------------------------

    def _list_inboxes(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/inboxes", _page(params))

    def _get_inbox(self, params: dict, credentials: dict) -> dict:
        return self._get(credentials, _inbox_base(params))

    def _create_inbox(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"email_address": _required(params, "email_address")}
        body.update(_pick(params, ("name", "from_name", "forwarding")))
        return self._post(credentials, "/inboxes", body)

    def _update_inbox(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        body = _require_any(params, ("name", "from_name"), "update_inbox")
        return self._patch(credentials, base, body)

    def _delete_inbox(self, params: dict, credentials: dict) -> dict:
        return self._delete(
            credentials,
            _inbox_base(params),
            {"id": params["inbox_id"], "deleted": True},
        )

    def _get_inbox_agent(self, params: dict, credentials: dict) -> dict:
        return self._get(credentials, f"{_inbox_base(params)}/agent")

    def _update_inbox_agent(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        body = _require_present(
            params, ("instructions", "tone", "actions"), "update_inbox_agent"
        )
        return self._patch(credentials, f"{base}/agent", body)

    def _list_inbox_labels(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, f"{_inbox_base(params)}/labels")

    def _create_inbox_label(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        body: dict[str, Any] = {"name": _required(params, "name")}
        body.update(_pick(params, ("color",)))
        return self._post(credentials, f"{base}/labels", body)

    def _update_inbox_label(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        label_id = _seg(params, "label_id")
        body = _require_any(params, ("name", "color"), "update_inbox_label")
        return self._patch(credentials, f"{base}/labels/{label_id}", body)

    def _delete_inbox_label(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        label_id = _seg(params, "label_id")
        return self._delete(
            credentials,
            f"{base}/labels/{label_id}",
            {"id": params["label_id"], "deleted": True},
        )

    def _list_inbox_threads(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        query = _page(params)
        query.update(_csv_query(params, ("folders", "labels")))
        query.update(_bool_query(params, ("read",)))
        return self._list(credentials, f"{base}/threads", query)

    def _search_inbox_threads(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        query = _page(params, ("query", "start_date", "end_date"))
        query.update(
            _csv_query(params, ("from", "to", "cc", "bcc", "folders", "labels"))
        )
        query.update(_bool_query(params, ("read", "has_attachment")))
        return self._list(credentials, f"{base}/threads/search", query)

    def _get_inbox_thread(self, params: dict, credentials: dict) -> dict:
        return self._get(credentials, _thread_base(params))

    def _update_inbox_thread(self, params: dict, credentials: dict) -> dict:
        base = _thread_base(params)
        body = _require_any(params, ("read", "folder"), "update_inbox_thread")
        return self._patch(credentials, base, body)

    def _delete_inbox_thread(self, params: dict, credentials: dict) -> dict:
        return self._delete(
            credentials,
            _thread_base(params),
            {"id": params["thread_id"], "deleted": True},
        )

    def _add_inbox_thread_labels(self, params: dict, credentials: dict) -> dict:
        base = _thread_base(params)
        labels = _required(params, "labels")
        if not isinstance(labels, list) or not labels:
            raise ExecutionError(BAD_REQUEST, "labels must be a non-empty array")
        return self._post(credentials, f"{base}/labels", {"labels": labels})

    def _set_inbox_thread_labels(self, params: dict, credentials: dict) -> dict:
        base = _thread_base(params)
        labels = params.get("labels")
        if not isinstance(labels, list):
            raise ExecutionError(BAD_REQUEST, "labels must be an array")
        return self._put(credentials, f"{base}/labels", {"labels": labels})

    def _remove_inbox_thread_label(self, params: dict, credentials: dict) -> dict:
        base = _thread_base(params)
        label_id = _seg(params, "label_id")
        return self._delete(credentials, f"{base}/labels/{label_id}", {"data": []})

    def _list_inbox_thread_emails(self, params: dict, credentials: dict) -> dict:
        base = _thread_base(params)
        return self._list(credentials, f"{base}/emails", _page(params))

    def _get_inbox_thread_email(self, params: dict, credentials: dict) -> dict:
        base = _thread_base(params)
        email_id = _seg(params, "email_id")
        return self._get(credentials, f"{base}/emails/{email_id}")

    def _reply_inbox_thread_email(self, params: dict, credentials: dict) -> dict:
        base = _thread_base(params)
        email_id = _seg(params, "email_id")
        idempotency_key = _required(params, "idempotency_key")
        _require_body_text(params, "reply_inbox_thread_email")
        body = _pick(params, ("reply_all",) + _INBOX_SEND_FIELDS)
        return self._post(
            credentials, f"{base}/emails/{email_id}/reply", body, idempotency_key
        )

    def _forward_inbox_thread_email(self, params: dict, credentials: dict) -> dict:
        base = _thread_base(params)
        email_id = _seg(params, "email_id")
        idempotency_key = _required(params, "idempotency_key")
        body: dict[str, Any] = {"to": _required(params, "to")}
        body.update(_pick(params, _INBOX_SEND_FIELDS))
        return self._post(
            credentials, f"{base}/emails/{email_id}/forward", body, idempotency_key
        )

    def _list_inbox_drafts(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, f"{_inbox_base(params)}/drafts", _page(params))

    def _create_inbox_draft(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        reply_target = _pick(params, ("thread_id", "reply_to_email_id"))
        if len(reply_target) == 1:
            raise ExecutionError(
                BAD_REQUEST,
                "create_inbox_draft needs thread_id and reply_to_email_id together",
            )
        body = _pick(params, _DRAFT_FIELDS)
        if not body and not reply_target:
            raise ExecutionError(
                BAD_REQUEST,
                f"create_inbox_draft requires at least one of: {', '.join(_DRAFT_FIELDS)}",
            )
        body.update(reply_target)
        return self._post(
            credentials, f"{base}/drafts", body, params.get("idempotency_key")
        )

    def _get_inbox_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _seg(params, "draft_id")
        return self._get(credentials, f"{_inbox_base(params)}/drafts/{draft_id}")

    def _update_inbox_draft(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        draft_id = _seg(params, "draft_id")
        body = _require_present(params, _DRAFT_FIELDS, "update_inbox_draft")
        return self._patch(credentials, f"{base}/drafts/{draft_id}", body)

    def _delete_inbox_draft(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        draft_id = _seg(params, "draft_id")
        return self._delete(
            credentials,
            f"{base}/drafts/{draft_id}",
            {"id": params["draft_id"], "deleted": True},
        )

    def _send_inbox_draft(self, params: dict, credentials: dict) -> dict:
        base = _inbox_base(params)
        draft_id = _seg(params, "draft_id")
        idempotency_key = _required(params, "idempotency_key")
        body = _pick(params, ("headers",))
        return self._post(
            credentials,
            f"{base}/drafts/{draft_id}/send",
            body or None,
            idempotency_key,
        )


# ---- Module helpers ---------------------------------------------------------

_DOMAIN_SETTINGS = (
    "open_tracking",
    "click_tracking",
    "tls",
    "capabilities",
    "tracking_subdomain",
)

_TEMPLATE_FIELDS = ("alias", "from", "subject", "reply_to", "text", "variables")

_INBOX_SEND_FIELDS = ("cc", "bcc", "subject", "html", "text", "attachments", "headers")

_DRAFT_FIELDS = ("to", "cc", "bcc", "subject", "html", "text", "attachments")


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str) -> str:
    """Return a required param escaped for use as a single URL path segment."""
    value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid value for parameter: {name}")
    return quote(value, safe="@")


def _pick(params: dict, keys) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _require_any(params: dict, keys, capability: str) -> dict:
    body = _pick(params, keys)
    if not body:
        raise ExecutionError(
            BAD_REQUEST,
            f"{capability} requires at least one of: {', '.join(keys)}",
        )
    return body


def _require_present(params: dict, keys, capability: str) -> dict:
    """Like _require_any, but keeps explicit nulls so callers can clear fields."""
    body = {k: params[k] for k in keys if k in params}
    if not body:
        raise ExecutionError(
            BAD_REQUEST,
            f"{capability} requires at least one of: {', '.join(keys)}",
        )
    return body


def _require_body_text(params: dict, capability: str) -> None:
    if not any(str(params.get(k) or "").strip() for k in ("html", "text")):
        raise ExecutionError(
            BAD_REQUEST, f"{capability} requires at least one of: html, text"
        )


def _check_email_content(src: dict, capability: str) -> None:
    has_body = bool(src.get("html") or src.get("text"))
    if src.get("template"):
        if has_body:
            raise ExecutionError(
                BAD_REQUEST,
                f"{capability}: template cannot be combined with html or text",
            )
        return
    _required(src, "from")
    _required(src, "subject")
    if not has_body:
        raise ExecutionError(
            BAD_REQUEST, f"{capability} requires at least one of: html, text, template"
        )


def _scrub_deep(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _scrub_deep(v) for k, v in scrub.drop(value, _SECRET_FIELDS).items()}
    if isinstance(value, list):
        return [_scrub_deep(v) for v in value]
    return value


def _csv_query(params: dict, keys, rename: dict | None = None) -> dict:
    """Join array params into the single comma-separated value Resend expects."""
    rename = rename or {}
    return {
        rename.get(k, k): ",".join(str(v) for v in params[k])
        for k in keys
        if params.get(k)
    }


def _bool_query(params: dict, keys) -> dict:
    return {
        k: "true" if params[k] else "false" for k in keys if params.get(k) is not None
    }


def _page(params: dict, extra=()) -> dict:
    return _pick(params, _PAGE_KEYS + tuple(extra))


def _contacts_base(params: dict) -> str:
    if params.get("audience_id"):
        return f"/audiences/{_seg(params, 'audience_id')}/contacts"
    return "/contacts"


def _inbox_base(params: dict) -> str:
    return f"/inboxes/{_seg(params, 'inbox_id')}"


def _thread_base(params: dict) -> str:
    return f"{_inbox_base(params)}/threads/{_seg(params, 'thread_id')}"


def _email_body(src: dict) -> dict:
    """Project an email-shaped dict onto Resend's /emails request body.

    Only known fields are forwarded; unknown keys are dropped so the agent
    can't smuggle provider-specific options the spec hasn't sanctioned.
    """
    out: dict[str, Any] = {}
    for k in _EMAIL_BODY_FIELDS:
        v = src.get(k)
        if v is None:
            continue
        out[k] = v
    return out


# Public re-exports for tests.
__all__ = [
    "ResendAdapter",
    "API_BASE",
    "_email_body",
    "_required",
    "_seg",
]
