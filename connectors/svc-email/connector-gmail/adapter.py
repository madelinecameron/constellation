"""Gmail (Google API v1) provider adapter — pure business logic.

Capability map:
    gmail.list_messages       -> GET /users/me/messages
    gmail.get_message         -> GET /users/me/messages/{id} (full or metadata)
    gmail.read_subjects       -> list + batch metadata fetch (subjects/from/date)
    gmail.read_body           -> get_message + extract decoded body
    gmail.send                -> POST /users/me/messages/send (RFC 2822 -> base64url)
    gmail.trash_message       -> POST /users/me/messages/{id}/trash
    gmail.untrash_message     -> POST /users/me/messages/{id}/untrash
    gmail.delete_message      -> DELETE /users/me/messages/{id}
    gmail.modify_labels       -> POST /users/me/messages/{id}/modify
    gmail.list_labels         -> GET /users/me/labels
    gmail.create_label        -> POST /users/me/labels
    gmail.delete_label        -> DELETE /users/me/labels/{id}
    gmail.history             -> GET /users/me/history (delta sync via historyId)
    gmail.list_threads        -> GET /users/me/threads
    gmail.get_thread          -> GET /users/me/threads/{id}
    gmail.modify_thread_labels -> POST /users/me/threads/{id}/modify
    gmail.trash_thread        -> POST /users/me/threads/{id}/trash
    gmail.untrash_thread      -> POST /users/me/threads/{id}/untrash
    gmail.delete_thread       -> DELETE /users/me/threads/{id}
    gmail.list_drafts         -> GET /users/me/drafts
    gmail.get_draft           -> GET /users/me/drafts/{id}
    gmail.create_draft        -> POST /users/me/drafts
    gmail.update_draft        -> PUT /users/me/drafts/{id}
    gmail.send_draft          -> POST /users/me/drafts/send
    gmail.delete_draft        -> DELETE /users/me/drafts/{id}
    gmail.batch_modify_messages -> POST /users/me/messages/batchModify
    gmail.batch_delete_messages -> POST /users/me/messages/batchDelete
    gmail.insert_message      -> POST /users/me/messages (no send, no scan)
    gmail.import_message      -> POST /users/me/messages/import
    gmail.get_attachment      -> GET /users/me/messages/{id}/attachments/{id}
    gmail.get_profile         -> GET /users/me/profile
    gmail.watch_mailbox       -> POST /users/me/watch (Cloud Pub/Sub push)
    gmail.stop_watch          -> POST /users/me/stop
    gmail.get_label           -> GET /users/me/labels/{id}
    gmail.update_label        -> PATCH /users/me/labels/{id}
    gmail.get_auto_forwarding -> GET /users/me/settings/autoForwarding
    gmail.get_imap / update_imap         -> GET / PUT /users/me/settings/imap
    gmail.get_pop / update_pop           -> GET / PUT /users/me/settings/pop
    gmail.get_language / update_language -> GET / PUT /users/me/settings/language
    gmail.get_vacation / update_vacation -> GET / PUT /users/me/settings/vacation
    gmail.list_filters / get_filter      -> GET /users/me/settings/filters[/{id}]
    gmail.create_filter       -> POST /users/me/settings/filters
    gmail.delete_filter       -> DELETE /users/me/settings/filters/{id}
    gmail.list_forwarding_addresses / get_forwarding_address
                              -> GET /users/me/settings/forwardingAddresses[/{email}]
    gmail.list_send_as / get_send_as -> GET /users/me/settings/sendAs[/{email}]
    gmail.update_send_as      -> PATCH /users/me/settings/sendAs/{email}
    gmail.list_smime_info / get_smime_info
                              -> GET /users/me/settings/sendAs/{email}/smimeInfo[/{id}]
    gmail.insert_smime_info   -> POST /users/me/settings/sendAs/{email}/smimeInfo
    gmail.delete_smime_info   -> DELETE .../smimeInfo/{id}
    gmail.set_default_smime_info -> POST .../smimeInfo/{id}/setDefault

Notes:
    - Auth: OAuth 2.0 Bearer. Pass ``access_token`` (and optionally
      ``refresh_token`` + ``expires_in``) in ``credentials``. Set
      ``GOOGLE_CLIENT_ID`` / ``GOOGLE_CLIENT_SECRET`` env vars to enable
      auto-refresh via the shared :class:`OAuth2Client`.
    - Message bodies use **base64url** (no padding). ``_decode_body`` decodes
      both that and standard base64.
    - The legacy Go adapter (``svc-email/adapter/gmail.go``) covers a subset of
      these capabilities under the same names; the Python connector replaces it.
"""

import base64
import os
from urllib.parse import quote
from email.message import EmailMessage
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)
from constellation_connector.google import build_oauth_client

GMAIL_BASE = "https://gmail.googleapis.com/gmail/v1"

SETTINGS = "/users/me/settings"

IMAP_FIELDS = {
    "enabled": "enabled",
    "auto_expunge": "autoExpunge",
    "expunge_behavior": "expungeBehavior",
    "max_folder_size": "maxFolderSize",
}
POP_FIELDS = {"access_window": "accessWindow", "disposition": "disposition"}
VACATION_FIELDS = {
    "enable_auto_reply": "enableAutoReply",
    "response_subject": "responseSubject",
    "response_body_plain_text": "responseBodyPlainText",
    "response_body_html": "responseBodyHtml",
    "restrict_to_contacts": "restrictToContacts",
    "restrict_to_domain": "restrictToDomain",
    "start_time": "startTime",
    "end_time": "endTime",
}
SEND_AS_FIELDS = {
    "display_name": "displayName",
    "reply_to_address": "replyToAddress",
    "signature": "signature",
    "is_default": "isDefault",
    "treat_as_alias": "treatAsAlias",
}
FILTER_CRITERIA_FIELDS = {
    "from": "from",
    "to": "to",
    "subject": "subject",
    "query": "query",
    "negated_query": "negatedQuery",
    "has_attachment": "hasAttachment",
    "exclude_chats": "excludeChats",
    "size": "size",
    "size_comparison": "sizeComparison",
}
FILTER_ACTION_FIELDS = {
    "add_label_ids": "addLabelIds",
    "remove_label_ids": "removeLabelIds",
    "forward": "forward",
}

# Default header set returned by list_messages / read_subjects.
DEFAULT_METADATA_HEADERS = ["Subject", "From", "To", "Cc", "Date", "Message-ID"]


class GmailAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("GOOGLE_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("GOOGLE_CLIENT_SECRET")
        self._http_factory = lambda session=None: HTTPClient(
            base_url=GMAIL_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "gmail.get_profile", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "gmail.list_messages": self._list_messages,
            "gmail.get_message": self._get_message,
            "gmail.read_subjects": self._read_subjects,
            "gmail.read_body": self._read_body,
            "gmail.send": self._send,
            "gmail.trash_message": self._trash_message,
            "gmail.untrash_message": self._untrash_message,
            "gmail.delete_message": self._delete_message,
            "gmail.modify_labels": self._modify_labels,
            "gmail.list_labels": self._list_labels,
            "gmail.create_label": self._create_label,
            "gmail.delete_label": self._delete_label,
            "gmail.history": self._history,
            "gmail.list_threads": self._list_threads,
            "gmail.get_thread": self._get_thread,
            "gmail.modify_thread_labels": self._modify_thread_labels,
            "gmail.trash_thread": self._trash_thread,
            "gmail.untrash_thread": self._untrash_thread,
            "gmail.delete_thread": self._delete_thread,
            "gmail.list_drafts": self._list_drafts,
            "gmail.get_draft": self._get_draft,
            "gmail.create_draft": self._create_draft,
            "gmail.update_draft": self._update_draft,
            "gmail.send_draft": self._send_draft,
            "gmail.delete_draft": self._delete_draft,
            "gmail.batch_modify_messages": self._batch_modify_messages,
            "gmail.batch_delete_messages": self._batch_delete_messages,
            "gmail.insert_message": self._insert_message,
            "gmail.import_message": self._import_message,
            "gmail.get_attachment": self._get_attachment,
            "gmail.get_profile": self._get_profile,
            "gmail.watch_mailbox": self._watch_mailbox,
            "gmail.stop_watch": self._stop_watch,
            "gmail.get_label": self._get_label,
            "gmail.update_label": self._update_label,
            "gmail.get_auto_forwarding": self._get_auto_forwarding,
            "gmail.get_imap": self._get_imap,
            "gmail.update_imap": self._update_imap,
            "gmail.get_pop": self._get_pop,
            "gmail.update_pop": self._update_pop,
            "gmail.get_language": self._get_language,
            "gmail.update_language": self._update_language,
            "gmail.get_vacation": self._get_vacation,
            "gmail.update_vacation": self._update_vacation,
            "gmail.list_filters": self._list_filters,
            "gmail.get_filter": self._get_filter,
            "gmail.create_filter": self._create_filter,
            "gmail.delete_filter": self._delete_filter,
            "gmail.list_forwarding_addresses": self._list_forwarding_addresses,
            "gmail.get_forwarding_address": self._get_forwarding_address,
            "gmail.list_send_as": self._list_send_as,
            "gmail.get_send_as": self._get_send_as,
            "gmail.update_send_as": self._update_send_as,
            "gmail.list_smime_info": self._list_smime_info,
            "gmail.get_smime_info": self._get_smime_info,
            "gmail.insert_smime_info": self._insert_smime_info,
            "gmail.delete_smime_info": self._delete_smime_info,
            "gmail.set_default_smime_info": self._set_default_smime_info,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        oauth = build_oauth_client(
            credentials, client_id=self.client_id, client_secret=self.client_secret
        )
        return self._http_factory(), oauth.auth_header()

    # -- Listing / retrieval --------------------------------------------------

    def _list_messages(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {
            "maxResults": str(_clamp(params.get("max_results", 50), 1, 500)),
        }
        if params.get("q"):
            query["q"] = params["q"]
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("label_ids"):
            for label in params["label_ids"]:
                # Gmail accepts repeated labelIds= params; HTTPClient passes
                # a list-of-tuples form for that.
                query.setdefault("labelIds", []).append(label)
            # If we set labelIds as a list, requests will repeat the param.
            # Use list-of-tuples instead for clarity.
            del query["labelIds"]
        params_out: list[tuple[str, str]] = list(query.items())
        for label in params.get("label_ids") or []:
            params_out.append(("labelIds", label))
        if params.get("include_spam_trash"):
            params_out.append(("includeSpamTrash", "true"))

        resp = http.get_json("/users/me/messages", params=params_out, headers=headers)
        return {
            "messages": [
                {"id": m.get("id"), "thread_id": m.get("threadId")}
                for m in resp.get("messages") or []
            ],
            "next_page_token": resp.get("nextPageToken"),
            "result_size_estimate": resp.get("resultSizeEstimate"),
        }

    def _get_message(self, params: dict, credentials: dict) -> dict:
        message_id = _required(params, "message_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {"format": params.get("format", "full")}
        # Gmail accepts repeated metadataHeaders= when format=metadata.
        params_out: list[tuple[str, str]] = list(query.items())
        for h in params.get("metadata_headers") or []:
            params_out.append(("metadataHeaders", h))
        msg = http.get_json(
            f"/users/me/messages/{_seg(message_id)}", params=params_out, headers=headers
        )
        return {"message": _strip_message(msg)}

    def _read_subjects(self, params: dict, credentials: dict) -> dict:
        """Legacy capability: list message ids and batch-fetch metadata headers.

        Mirrors the old Go adapter's gmail.read_subjects semantics.
        """
        max_results = _clamp(params.get("max_results", 10), 1, 500)
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [("maxResults", str(max_results))]
        if params.get("query"):
            query.append(("q", params["query"]))
        if params.get("q"):
            query.append(("q", params["q"]))
        listing = http.get_json("/users/me/messages", params=query, headers=headers)
        ids = [m["id"] for m in listing.get("messages") or []]
        out = []
        for mid in ids:
            params_out: list[tuple[str, str]] = [("format", "metadata")]
            for h in DEFAULT_METADATA_HEADERS:
                params_out.append(("metadataHeaders", h))
            msg = http.get_json(
                f"/users/me/messages/{_seg(mid)}", params=params_out, headers=headers
            )
            payload = msg.get("payload") or {}
            hdrs = _headers_to_dict(payload.get("headers") or [])
            out.append(
                {
                    "id": msg.get("id"),
                    "thread_id": msg.get("threadId"),
                    "subject": hdrs.get("subject"),
                    "from": hdrs.get("from"),
                    "to": hdrs.get("to"),
                    "date": hdrs.get("date"),
                    "snippet": msg.get("snippet"),
                    "label_ids": msg.get("labelIds", []),
                }
            )
        return {"messages": out}

    def _read_body(self, params: dict, credentials: dict) -> dict:
        message_id = _required(params, "message_id")
        http, headers = self._http(credentials)
        msg = http.get_json(
            f"/users/me/messages/{_seg(message_id)}",
            params={"format": "full"},
            headers=headers,
        )
        body, content_type = _extract_body(msg.get("payload") or {})
        hdrs = _headers_to_dict((msg.get("payload") or {}).get("headers") or [])
        return {
            "id": msg.get("id"),
            "thread_id": msg.get("threadId"),
            "body": body,
            "content_type": content_type,
            "subject": hdrs.get("subject"),
            "from": hdrs.get("from"),
            "to": hdrs.get("to"),
            "date": hdrs.get("date"),
            "snippet": msg.get("snippet"),
            "label_ids": msg.get("labelIds", []),
        }

    # -- Sending --------------------------------------------------------------

    def _send(self, params: dict, credentials: dict) -> dict:
        for name in ("to", "subject", "body"):
            _required(params, name)
        payload: dict = {"raw": _build_raw(params)}
        if params.get("thread_id"):
            payload["threadId"] = params["thread_id"]

        http, headers = self._http(credentials)
        resp = http.post(
            "/users/me/messages/send",
            json=payload,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {
            "id": resp.get("id"),
            "thread_id": resp.get("threadId"),
            "label_ids": resp.get("labelIds", []),
        }

    # -- Trash / delete -------------------------------------------------------

    def _trash_message(self, params: dict, credentials: dict) -> dict:
        message_id = _required(params, "message_id")
        http, headers = self._http(credentials)
        resp = http.post(
            f"/users/me/messages/{_seg(message_id)}/trash",
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {
            "id": resp.get("id"),
            "thread_id": resp.get("threadId"),
            "label_ids": resp.get("labelIds", []),
        }

    def _untrash_message(self, params: dict, credentials: dict) -> dict:
        message_id = _required(params, "message_id")
        http, headers = self._http(credentials)
        resp = http.post(
            f"/users/me/messages/{_seg(message_id)}/untrash",
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {
            "id": resp.get("id"),
            "thread_id": resp.get("threadId"),
            "label_ids": resp.get("labelIds", []),
        }

    def _delete_message(self, params: dict, credentials: dict) -> dict:
        """Permanently delete (skip Trash). Requires the https://mail.google.com/ scope."""
        message_id = _required(params, "message_id")
        http, headers = self._http(credentials)
        http.delete(f"/users/me/messages/{_seg(message_id)}", headers=headers)
        return {"deleted": True, "message_id": message_id}

    # -- Labels ---------------------------------------------------------------

    def _modify_labels(self, params: dict, credentials: dict) -> dict:
        message_id = _required(params, "message_id")
        add_labels = list(params.get("add_labels") or [])
        remove_labels = list(params.get("remove_labels") or [])
        if not add_labels and not remove_labels:
            raise ExecutionError(
                BAD_REQUEST, "modify_labels requires add_labels and/or remove_labels"
            )
        body = {"addLabelIds": add_labels, "removeLabelIds": remove_labels}

        http, headers = self._http(credentials)
        resp = http.post(
            f"/users/me/messages/{_seg(message_id)}/modify",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {
            "id": resp.get("id"),
            "thread_id": resp.get("threadId"),
            "label_ids": resp.get("labelIds", []),
        }

    def _list_labels(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json("/users/me/labels", headers=headers)
        return {
            "labels": [
                {
                    "id": label.get("id"),
                    "name": label.get("name"),
                    "type": label.get("type"),
                    "message_list_visibility": label.get("messageListVisibility"),
                    "label_list_visibility": label.get("labelListVisibility"),
                }
                for label in resp.get("labels") or []
            ]
        }

    def _create_label(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        body: dict = {"name": name}
        if params.get("message_list_visibility"):
            body["messageListVisibility"] = params["message_list_visibility"]
        if params.get("label_list_visibility"):
            body["labelListVisibility"] = params["label_list_visibility"]
        body.update(_label_color(params))

        http, headers = self._http(credentials)
        resp = http.post(
            "/users/me/labels",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {
            "id": resp.get("id"),
            "name": resp.get("name"),
            "type": resp.get("type"),
        }

    def _delete_label(self, params: dict, credentials: dict) -> dict:
        label_id = _required(params, "label_id")
        http, headers = self._http(credentials)
        http.delete(f"/users/me/labels/{_seg(label_id)}", headers=headers)
        return {"deleted": True, "label_id": label_id}

    # -- History (incremental sync) ------------------------------------------

    def _history(self, params: dict, credentials: dict) -> dict:
        start_history_id = _required(params, "start_history_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [
            ("startHistoryId", str(start_history_id)),
            ("maxResults", str(_clamp(params.get("max_results", 100), 1, 500))),
        ]
        if params.get("page_token"):
            query.append(("pageToken", params["page_token"]))
        if params.get("label_id"):
            query.append(("labelId", params["label_id"]))
        for ht in params.get("history_types") or []:
            query.append(("historyTypes", ht))

        resp = http.get_json("/users/me/history", params=query, headers=headers)
        return {
            "history": resp.get("history") or [],
            "history_id": resp.get("historyId"),
            "next_page_token": resp.get("nextPageToken"),
        }

    # -- Threads --------------------------------------------------------------

    def _list_threads(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json(
            "/users/me/threads", params=_list_query(params), headers=headers
        )
        return {
            "threads": [
                {
                    "id": t.get("id"),
                    "snippet": t.get("snippet"),
                    "history_id": t.get("historyId"),
                }
                for t in resp.get("threads") or []
            ],
            "next_page_token": resp.get("nextPageToken"),
            "result_size_estimate": resp.get("resultSizeEstimate"),
        }

    def _get_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = _required(params, "thread_id")
        http, headers = self._http(credentials)
        query: list[tuple[str, str]] = [("format", params.get("format", "full"))]
        for h in params.get("metadata_headers") or []:
            query.append(("metadataHeaders", h))
        thread = http.get_json(
            f"/users/me/threads/{_seg(thread_id)}", params=query, headers=headers
        )
        return {
            "thread": {
                "id": thread.get("id"),
                "snippet": thread.get("snippet"),
                "history_id": thread.get("historyId"),
                "messages": [_strip_message(m) for m in thread.get("messages") or []],
            }
        }

    def _modify_thread_labels(self, params: dict, credentials: dict) -> dict:
        thread_id = _required(params, "thread_id")
        body = _label_changes(params)
        http, headers = self._http(credentials)
        resp = http.post(
            f"/users/me/threads/{_seg(thread_id)}/modify",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _thread_summary(resp)

    def _trash_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = _required(params, "thread_id")
        http, headers = self._http(credentials)
        resp = http.post(
            f"/users/me/threads/{_seg(thread_id)}/trash",
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _thread_summary(resp)

    def _untrash_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = _required(params, "thread_id")
        http, headers = self._http(credentials)
        resp = http.post(
            f"/users/me/threads/{_seg(thread_id)}/untrash",
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _thread_summary(resp)

    def _delete_thread(self, params: dict, credentials: dict) -> dict:
        thread_id = _required(params, "thread_id")
        http, headers = self._http(credentials)
        http.delete(f"/users/me/threads/{_seg(thread_id)}", headers=headers)
        return {"deleted": True, "thread_id": thread_id}

    # -- Drafts ---------------------------------------------------------------

    def _list_drafts(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = [kv for kv in _list_query(params) if kv[0] != "labelIds"]
        resp = http.get_json("/users/me/drafts", params=query, headers=headers)
        return {
            "drafts": [_draft_summary(d) for d in resp.get("drafts") or []],
            "next_page_token": resp.get("nextPageToken"),
            "result_size_estimate": resp.get("resultSizeEstimate"),
        }

    def _get_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _required(params, "draft_id")
        http, headers = self._http(credentials)
        draft = http.get_json(
            f"/users/me/drafts/{_seg(draft_id)}",
            params={"format": params.get("format", "full")},
            headers=headers,
        )
        return {
            "id": draft.get("id"),
            "message": _strip_message(draft.get("message") or {}),
        }

    def _create_draft(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.post(
            "/users/me/drafts",
            json={"message": _draft_message(params)},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _draft_summary(resp)

    def _update_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _required(params, "draft_id")
        if not any(params.get(key) for key in _DRAFT_CONTENT_KEYS):
            raise ExecutionError(
                BAD_REQUEST,
                "update_draft replaces the whole message; pass at least one of "
                + ", ".join(_DRAFT_CONTENT_KEYS),
            )
        http, headers = self._http(credentials)
        resp = http.put(
            f"/users/me/drafts/{_seg(draft_id)}",
            json={"id": draft_id, "message": _draft_message(params)},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return _draft_summary(resp)

    def _send_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _required(params, "draft_id")
        http, headers = self._http(credentials)
        resp = http.post(
            "/users/me/drafts/send",
            json={"id": draft_id},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {
            "id": resp.get("id"),
            "thread_id": resp.get("threadId"),
            "label_ids": resp.get("labelIds", []),
        }

    def _delete_draft(self, params: dict, credentials: dict) -> dict:
        draft_id = _required(params, "draft_id")
        http, headers = self._http(credentials)
        http.delete(f"/users/me/drafts/{_seg(draft_id)}", headers=headers)
        return {"deleted": True, "draft_id": draft_id}

    # -- Bulk / insert / attachments -----------------------------------------

    def _batch_modify_messages(self, params: dict, credentials: dict) -> dict:
        ids = _message_ids(params)
        body = {"ids": ids, **_label_changes(params)}
        http, headers = self._http(credentials)
        http.post(
            "/users/me/messages/batchModify",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"modified": True, "count": len(ids)}

    def _batch_delete_messages(self, params: dict, credentials: dict) -> dict:
        ids = _message_ids(params)
        http, headers = self._http(credentials)
        http.post(
            "/users/me/messages/batchDelete",
            json={"ids": ids},
            headers={**headers, "Content-Type": "application/json"},
        )
        return {"deleted": True, "count": len(ids)}

    def _insert_message(self, params: dict, credentials: dict) -> dict:
        return self._store_message("/users/me/messages", params, credentials, False)

    def _import_message(self, params: dict, credentials: dict) -> dict:
        return self._store_message(
            "/users/me/messages/import", params, credentials, True
        )

    def _store_message(
        self, path: str, params: dict, credentials: dict, is_import: bool
    ) -> dict:
        raw_message = _required(params, "raw_message")
        body: dict = {
            "raw": base64.urlsafe_b64encode(raw_message.encode()).decode().rstrip("=")
        }
        if params.get("label_ids"):
            body["labelIds"] = list(params["label_ids"])
        if params.get("thread_id"):
            body["threadId"] = params["thread_id"]
        query: list[tuple[str, str]] = []
        if params.get("internal_date_source"):
            query.append(("internalDateSource", params["internal_date_source"]))
        if params.get("deleted"):
            query.append(("deleted", "true"))
        if is_import:
            if params.get("never_mark_spam"):
                query.append(("neverMarkSpam", "true"))
            if params.get("process_for_calendar"):
                query.append(("processForCalendar", "true"))
        http, headers = self._http(credentials)
        resp = http.post(
            path,
            params=query,
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {
            "id": resp.get("id"),
            "thread_id": resp.get("threadId"),
            "label_ids": resp.get("labelIds", []),
        }

    def _get_attachment(self, params: dict, credentials: dict) -> dict:
        message_id = _required(params, "message_id")
        attachment_id = _required(params, "attachment_id")
        http, headers = self._http(credentials)
        resp = http.get_json(
            f"/users/me/messages/{_seg(message_id)}/attachments/{_seg(attachment_id)}",
            headers=headers,
        )
        return {
            "message_id": message_id,
            "attachment_id": attachment_id,
            "size": resp.get("size"),
            "data": resp.get("data"),
        }

    # -- Mailbox --------------------------------------------------------------

    def _get_profile(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.get_json("/users/me/profile", headers=headers)
        return {
            "email_address": resp.get("emailAddress"),
            "messages_total": resp.get("messagesTotal"),
            "threads_total": resp.get("threadsTotal"),
            "history_id": resp.get("historyId"),
        }

    def _watch_mailbox(self, params: dict, credentials: dict) -> dict:
        body: dict = {"topicName": _required(params, "topic_name")}
        if params.get("label_ids"):
            body["labelIds"] = list(params["label_ids"])
        if params.get("label_filter_behavior"):
            body["labelFilterBehavior"] = params["label_filter_behavior"]
        http, headers = self._http(credentials)
        resp = http.post(
            "/users/me/watch",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {
            "history_id": resp.get("historyId"),
            "expiration": resp.get("expiration"),
        }

    def _stop_watch(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        http.post("/users/me/stop", headers=headers)
        return {"stopped": True}

    def _get_label(self, params: dict, credentials: dict) -> dict:
        label_id = _required(params, "label_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"/users/me/labels/{_seg(label_id)}", headers=headers)
        return {"label": _shape_label(resp)}

    def _update_label(self, params: dict, credentials: dict) -> dict:
        label_id = _required(params, "label_id")
        body: dict = {}
        if params.get("name"):
            body["name"] = params["name"]
        if params.get("message_list_visibility"):
            body["messageListVisibility"] = params["message_list_visibility"]
        if params.get("label_list_visibility"):
            body["labelListVisibility"] = params["label_list_visibility"]
        body.update(_label_color(params))
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_label requires a field to change")
        http, headers = self._http(credentials)
        resp = http.patch(
            f"/users/me/labels/{_seg(label_id)}",
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"label": _shape_label(resp)}

    # -- Settings -------------------------------------------------------------

    def _get_setting(self, name: str, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        return http.get_json(f"{SETTINGS}/{name}", headers=headers)

    def _merge_setting(
        self, name: str, fields: dict, params: dict, credentials: dict
    ) -> dict:
        changes = _pick(params, fields)
        if not changes:
            raise ExecutionError(BAD_REQUEST, f"no {name} fields to update")
        http, headers = self._http(credentials)
        current = http.get_json(f"{SETTINGS}/{name}", headers=headers)
        return http.put(
            f"{SETTINGS}/{name}",
            json={**current, **changes},
            headers={**headers, "Content-Type": "application/json"},
        ).json()

    def _get_auto_forwarding(self, params: dict, credentials: dict) -> dict:
        resp = self._get_setting("autoForwarding", credentials)
        return {"auto_forwarding": _snake_keys(resp)}

    def _get_imap(self, params: dict, credentials: dict) -> dict:
        return {"imap": _snake_keys(self._get_setting("imap", credentials))}

    def _update_imap(self, params: dict, credentials: dict) -> dict:
        resp = self._merge_setting("imap", IMAP_FIELDS, params, credentials)
        return {"imap": _snake_keys(resp)}

    def _get_pop(self, params: dict, credentials: dict) -> dict:
        return {"pop": _snake_keys(self._get_setting("pop", credentials))}

    def _update_pop(self, params: dict, credentials: dict) -> dict:
        resp = self._merge_setting("pop", POP_FIELDS, params, credentials)
        return {"pop": _snake_keys(resp)}

    def _get_language(self, params: dict, credentials: dict) -> dict:
        resp = self._get_setting("language", credentials)
        return {"display_language": resp.get("displayLanguage")}

    def _update_language(self, params: dict, credentials: dict) -> dict:
        language = _required(params, "display_language")
        http, headers = self._http(credentials)
        resp = http.put(
            f"{SETTINGS}/language",
            json={"displayLanguage": language},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"display_language": resp.get("displayLanguage")}

    def _get_vacation(self, params: dict, credentials: dict) -> dict:
        return {"vacation": _snake_keys(self._get_setting("vacation", credentials))}

    def _update_vacation(self, params: dict, credentials: dict) -> dict:
        resp = self._merge_setting("vacation", VACATION_FIELDS, params, credentials)
        return {"vacation": _snake_keys(resp)}

    # -- Filters --------------------------------------------------------------

    def _list_filters(self, params: dict, credentials: dict) -> dict:
        resp = self._get_setting("filters", credentials)
        return {"filters": [_snake_keys(f) for f in resp.get("filter") or []]}

    def _get_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _required(params, "filter_id")
        resp = self._get_setting(f"filters/{_seg(filter_id)}", credentials)
        return {"filter": _snake_keys(resp)}

    def _create_filter(self, params: dict, credentials: dict) -> dict:
        criteria = _pick(params.get("criteria") or {}, FILTER_CRITERIA_FIELDS)
        action = _pick(params.get("action") or {}, FILTER_ACTION_FIELDS)
        if not criteria:
            raise ExecutionError(BAD_REQUEST, "criteria needs at least one field")
        if not action:
            raise ExecutionError(BAD_REQUEST, "action needs at least one field")
        http, headers = self._http(credentials)
        resp = http.post(
            f"{SETTINGS}/filters",
            json={"criteria": criteria, "action": action},
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"filter": _snake_keys(resp)}

    def _delete_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _required(params, "filter_id")
        http, headers = self._http(credentials)
        http.delete(f"{SETTINGS}/filters/{_seg(filter_id)}", headers=headers)
        return {"deleted": True, "filter_id": filter_id}

    # -- Forwarding addresses -------------------------------------------------

    def _list_forwarding_addresses(self, params: dict, credentials: dict) -> dict:
        resp = self._get_setting("forwardingAddresses", credentials)
        return {
            "forwarding_addresses": [
                _snake_keys(f) for f in resp.get("forwardingAddresses") or []
            ]
        }

    def _get_forwarding_address(self, params: dict, credentials: dict) -> dict:
        email = _required(params, "forwarding_email")
        resp = self._get_setting(f"forwardingAddresses/{_seg(email)}", credentials)
        return {"forwarding_address": _snake_keys(resp)}

    # -- Send-as aliases ------------------------------------------------------

    def _list_send_as(self, params: dict, credentials: dict) -> dict:
        resp = self._get_setting("sendAs", credentials)
        return {"send_as": [_shape_send_as(a) for a in resp.get("sendAs") or []]}

    def _get_send_as(self, params: dict, credentials: dict) -> dict:
        email = _required(params, "send_as_email")
        resp = self._get_setting(f"sendAs/{_seg(email)}", credentials)
        return {"send_as": _shape_send_as(resp)}

    def _update_send_as(self, params: dict, credentials: dict) -> dict:
        email = _required(params, "send_as_email")
        changes = _pick(params, SEND_AS_FIELDS)
        if not changes:
            raise ExecutionError(BAD_REQUEST, "no send-as fields to update")
        http, headers = self._http(credentials)
        resp = http.patch(
            f"{SETTINGS}/sendAs/{_seg(email)}",
            json=changes,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"send_as": _shape_send_as(resp)}

    # -- S/MIME ---------------------------------------------------------------

    def _smime_path(self, params: dict) -> str:
        email = _required(params, "send_as_email")
        return f"{SETTINGS}/sendAs/{_seg(email)}/smimeInfo"

    def _list_smime_info(self, params: dict, credentials: dict) -> dict:
        path = self._smime_path(params)
        http, headers = self._http(credentials)
        resp = http.get_json(path, headers=headers)
        return {"smime_info": [_shape_smime(i) for i in resp.get("smimeInfo") or []]}

    def _get_smime_info(self, params: dict, credentials: dict) -> dict:
        path = self._smime_path(params)
        smime_id = _required(params, "smime_id")
        http, headers = self._http(credentials)
        resp = http.get_json(f"{path}/{_seg(smime_id)}", headers=headers)
        return {"smime_info": _shape_smime(resp)}

    def _insert_smime_info(self, params: dict, credentials: dict) -> dict:
        path = self._smime_path(params)
        body: dict = {"pkcs12": _required(params, "pkcs12")}
        if params.get("encrypted_key_password"):
            body["encryptedKeyPassword"] = params["encrypted_key_password"]
        http, headers = self._http(credentials)
        resp = http.post(
            path,
            json=body,
            headers={**headers, "Content-Type": "application/json"},
        ).json()
        return {"smime_info": _shape_smime(resp)}

    def _delete_smime_info(self, params: dict, credentials: dict) -> dict:
        path = self._smime_path(params)
        smime_id = _required(params, "smime_id")
        http, headers = self._http(credentials)
        http.delete(f"{path}/{_seg(smime_id)}", headers=headers)
        return {"deleted": True, "smime_id": smime_id}

    def _set_default_smime_info(self, params: dict, credentials: dict) -> dict:
        path = self._smime_path(params)
        smime_id = _required(params, "smime_id")
        http, headers = self._http(credentials)
        http.post(f"{path}/{_seg(smime_id)}/setDefault", headers=headers)
        return {"default": True, "smime_id": smime_id}


# ---- Module helpers ---------------------------------------------------------


def _pick(params: dict, fields: dict) -> dict:
    """Map the snake_case params that are present onto Gmail's camelCase names."""
    return {
        api: params[name]
        for name, api in fields.items()
        if name in params and params[name] is not None
    }


def _snake(name: str) -> str:
    return "".join("_" + c.lower() if c.isupper() else c for c in name)


def _snake_keys(value: Any) -> Any:
    if isinstance(value, dict):
        return {_snake(k): _snake_keys(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_snake_keys(v) for v in value]
    return value


def _shape_send_as(alias: dict) -> dict:
    smtp = alias.get("smtpMsa")
    if isinstance(smtp, dict):
        # smtpMsa.password: SMTP relay credential for the alias.
        alias = {**alias, "smtpMsa": scrub.drop(smtp, ["password"])}
    return _snake_keys(alias)


def _shape_smime(info: dict) -> dict:
    # pkcs12 holds the private key; encryptedKeyPassword unlocks it.
    return _snake_keys(scrub.drop(info, ["pkcs12", "encryptedKeyPassword"]))


def _label_color(params: dict) -> dict:
    text = params.get("text_color")
    background = params.get("background_color")
    if not text and not background:
        return {}
    if not (text and background):
        raise ExecutionError(
            BAD_REQUEST, "text_color and background_color must be set together"
        )
    return {"color": {"textColor": text, "backgroundColor": background}}


def _shape_label(label: dict) -> dict:
    color = label.get("color") or {}
    return {
        "id": label.get("id"),
        "name": label.get("name"),
        "type": label.get("type"),
        "message_list_visibility": label.get("messageListVisibility"),
        "label_list_visibility": label.get("labelListVisibility"),
        "messages_total": label.get("messagesTotal"),
        "messages_unread": label.get("messagesUnread"),
        "threads_total": label.get("threadsTotal"),
        "threads_unread": label.get("threadsUnread"),
        "text_color": color.get("textColor"),
        "background_color": color.get("backgroundColor"),
    }


def _message_ids(params: dict) -> list[str]:
    ids = list(_required(params, "message_ids"))
    if not ids or len(ids) > 1000:
        raise ExecutionError(BAD_REQUEST, "message_ids must hold 1 to 1000 IDs")
    return ids


def _attachments(payload: dict) -> list[dict]:
    out: list[dict] = []

    def walk(part: dict) -> None:
        body = part.get("body") or {}
        if body.get("attachmentId"):
            out.append(
                {
                    "attachment_id": body["attachmentId"],
                    "part_id": part.get("partId"),
                    "filename": part.get("filename"),
                    "mime_type": part.get("mimeType"),
                    "size": body.get("size"),
                }
            )
        for child in part.get("parts") or []:
            walk(child)

    walk(payload)
    return out


_DRAFT_CONTENT_KEYS = ("to", "subject", "body", "cc", "bcc", "from")


def _build_raw(params: dict) -> str:
    """Build an RFC 2822 message from params and return it base64url-encoded."""
    msg = EmailMessage()
    for header, key in (
        ("To", "to"),
        ("Subject", "subject"),
        ("From", "from"),
        ("Cc", "cc"),
        ("Bcc", "bcc"),
        ("In-Reply-To", "in_reply_to"),
        ("References", "references"),
    ):
        if params.get(key):
            try:
                msg[header] = params[key]
            except ValueError as exc:
                raise ExecutionError(BAD_REQUEST, f"invalid {key}: {exc}") from exc
    body = params.get("body") or ""
    if params.get("content_type", "text/plain").startswith("text/html"):
        msg.set_content(body, subtype="html")
    else:
        msg.set_content(body)
    return base64.urlsafe_b64encode(bytes(msg)).decode().rstrip("=")


def _draft_message(params: dict) -> dict:
    message: dict = {"raw": _build_raw(params)}
    if params.get("thread_id"):
        message["threadId"] = params["thread_id"]
    return message


def _draft_summary(draft: dict) -> dict:
    message = draft.get("message") or {}
    return {
        "id": draft.get("id"),
        "message_id": message.get("id"),
        "thread_id": message.get("threadId"),
        "label_ids": message.get("labelIds", []),
    }


def _list_query(params: dict) -> list[tuple[str, str]]:
    query: list[tuple[str, str]] = [
        ("maxResults", str(_clamp(params.get("max_results", 50), 1, 500)))
    ]
    if params.get("q"):
        query.append(("q", params["q"]))
    if params.get("page_token"):
        query.append(("pageToken", params["page_token"]))
    for label in params.get("label_ids") or []:
        query.append(("labelIds", label))
    if params.get("include_spam_trash"):
        query.append(("includeSpamTrash", "true"))
    return query


def _label_changes(params: dict) -> dict:
    add_labels = list(params.get("add_labels") or [])
    remove_labels = list(params.get("remove_labels") or [])
    if not add_labels and not remove_labels:
        raise ExecutionError(BAD_REQUEST, "add_labels and/or remove_labels required")
    return {"addLabelIds": add_labels, "removeLabelIds": remove_labels}


def _thread_summary(thread: dict) -> dict:
    return {
        "id": thread.get("id"),
        "history_id": thread.get("historyId"),
        "messages": [
            {"id": m.get("id"), "label_ids": m.get("labelIds", [])}
            for m in thread.get("messages") or []
        ],
    }


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any) -> str:
    """Quote one URL path segment so a parameter cannot change the request path."""
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _headers_to_dict(headers: list[dict]) -> dict[str, str]:
    """Lowercase Gmail's list-of-{name, value} headers into a dict for easy lookup."""
    out: dict[str, str] = {}
    for h in headers:
        name = h.get("name")
        value = h.get("value")
        if name is None:
            continue
        out[name.lower()] = value
    return out


def _decode_body(data: Optional[str]) -> str:
    """Decode a Gmail body (base64url, no padding)."""
    if not data:
        return ""
    pad = "=" * (-len(data) % 4)
    raw = base64.urlsafe_b64decode(data + pad)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="replace")


def _extract_body(payload: dict) -> tuple[str, str]:
    """Recursively pick the best body part from a Gmail message payload.

    Preference order: text/plain > text/html > first body data found.
    Returns ``(body_text, content_type)``.
    """
    plain: Optional[tuple[str, str]] = None
    html: Optional[tuple[str, str]] = None
    fallback: Optional[tuple[str, str]] = None

    def walk(part: dict) -> None:
        nonlocal plain, html, fallback
        mime = (part.get("mimeType") or "").lower()
        body = part.get("body") or {}
        data = body.get("data")
        if data:
            decoded = _decode_body(data)
            if mime == "text/plain" and plain is None:
                plain = (decoded, mime)
            elif mime == "text/html" and html is None:
                html = (decoded, mime)
            elif fallback is None:
                fallback = (decoded, mime or "application/octet-stream")
        for child in part.get("parts") or []:
            walk(child)

    walk(payload)
    return plain or html or fallback or ("", payload.get("mimeType") or "")


def _strip_message(msg: dict) -> dict:
    payload = msg.get("payload") or {}
    hdrs = _headers_to_dict(payload.get("headers") or [])
    out = {
        "id": msg.get("id"),
        "thread_id": msg.get("threadId"),
        "label_ids": msg.get("labelIds", []),
        "snippet": msg.get("snippet"),
        "history_id": msg.get("historyId"),
        "internal_date": msg.get("internalDate"),
        "size_estimate": msg.get("sizeEstimate"),
        "headers": hdrs,
        "subject": hdrs.get("subject"),
        "from": hdrs.get("from"),
        "to": hdrs.get("to"),
        "cc": hdrs.get("cc"),
        "date": hdrs.get("date"),
    }
    if payload:
        body, content_type = _extract_body(payload)
        out["body"] = body
        out["content_type"] = content_type
        out["attachments"] = _attachments(payload)
    return out
