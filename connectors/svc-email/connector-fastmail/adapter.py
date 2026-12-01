"""Fastmail (JMAP — RFC 8620/8621) provider adapter — pure business logic.

Capability map:
    fastmail.list_mailboxes   -> Mailbox/get
    fastmail.list_emails      -> Email/query + Email/get (back-reference)
    fastmail.get_email        -> Email/get
    fastmail.send_email       -> Email/set (create) + EmailSubmission/set (create)
    fastmail.move_email       -> Email/set (update mailboxIds)
    fastmail.trash_email      -> move_email convenience targeting the Trash role mailbox
    fastmail.list_identities  -> Identity/get
    fastmail.list_changes     -> Email/changes (sinceState)
    fastmail.search           -> Email/query with text filter
    fastmail.flag_email       -> Email/set (update keywords/$flagged)

Further areas: session, blobs (upload/download/copy), mailbox CRUD and deltas,
threads, query deltas, search snippets, drafts, keywords, copy/import/parse,
identity CRUD, submission tracking and scheduled send, vacation response,
Masked Email, and contacts (AddressBook + ContactCard, RFC 9610).

JMAP is a JSON-over-HTTP RPC. A single POST to ``apiUrl`` carries an envelope::

    {
      "using": [...capability URIs...],
      "methodCalls": [["Method/name", {args}, "c1"], ["Method/name", {args}, "c2"]]
    }

Calls share a connection, can back-reference each other via ``#<id>`` result-
references, and the server returns ``methodResponses`` keyed by the same client
IDs. We discover ``apiUrl`` and ``accountId``s once from ``/.well-known/jmap``
on the Fastmail domain, cache the session per access token, and reuse them.

Auth is a static Bearer token from Fastmail settings ("API tokens"); there is
no OAuth refresh dance.
"""

import base64
import binascii
import os
from datetime import datetime, timezone
from typing import Any, Callable, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    NOT_FOUND,
    RATE_LIMITED,
    probe_verify,
)

FASTMAIL_SESSION_URL = "https://api.fastmail.com/.well-known/jmap"

JMAP_CORE = "urn:ietf:params:jmap:core"
JMAP_MAIL = "urn:ietf:params:jmap:mail"
JMAP_SUBMISSION = "urn:ietf:params:jmap:submission"
JMAP_VACATION = "urn:ietf:params:jmap:vacationresponse"
JMAP_CONTACTS = "urn:ietf:params:jmap:contacts"
JMAP_MASKED_EMAIL = "https://www.fastmail.com/dev/maskedemail"

MAX_BLOB_BYTES = 10 * 1024 * 1024
DEFAULT_DOWNLOAD_BYTES = 5 * 1024 * 1024

# Properties returned by list_emails — trimmed for payload size. get_email
# returns the rich set including bodies.
LIST_EMAIL_PROPERTIES = [
    "id",
    "threadId",
    "mailboxIds",
    "keywords",
    "from",
    "to",
    "cc",
    "bcc",
    "replyTo",
    "subject",
    "receivedAt",
    "sentAt",
    "hasAttachment",
    "preview",
    "size",
]

GET_EMAIL_PROPERTIES = LIST_EMAIL_PROPERTIES + [
    "headers",
    "htmlBody",
    "textBody",
    "bodyValues",
    "attachments",
    "inReplyTo",
    "references",
    "messageId",
]


class JMAPClient:
    """Thin JMAP transport: session discovery + multiplexed method calls.

    Session objects (apiUrl + accountIds + capabilities) are cached keyed on
    the access token so a single adapter instance serving many requests with
    different credentials does not re-discover on every call.
    """

    def __init__(
        self,
        http: HTTPClient,
        session_url: str = FASTMAIL_SESSION_URL,
    ):
        self.http = http
        self.session_url = session_url
        self._session_cache: dict[str, dict] = {}

    def session(self, access_token: str) -> dict:
        cached = self._session_cache.get(access_token)
        if cached is not None:
            return cached
        resp = self.http.get_json(
            self.session_url,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        self._session_cache[access_token] = resp
        return resp

    def api_url(self, access_token: str) -> str:
        sess = self.session(access_token)
        api = sess.get("apiUrl")
        if not api:
            raise ExecutionError(BAD_REQUEST, "JMAP session missing apiUrl")
        return api

    def primary_account_id(self, access_token: str, capability: str) -> str:
        sess = self.session(access_token)
        primary = (sess.get("primaryAccounts") or {}).get(capability)
        if primary:
            return primary
        # Fall back to the first account that lists the capability.
        for acc_id, acc in (sess.get("accounts") or {}).items():
            if capability in (acc.get("accountCapabilities") or {}):
                return acc_id
        raise ExecutionError(
            NOT_FOUND,
            f"no account in session supports capability {capability}",
        )

    def call(
        self,
        access_token: str,
        using: list[str],
        method_calls: list[list],
    ) -> list[list]:
        """POST a method-call envelope and return ``methodResponses``.

        ``method_calls`` is a list of ``[methodName, args, clientId]``. Args
        may embed ``#clientId``-style result references per RFC 8620 §3.7.
        """
        url = self.api_url(access_token)
        body = {"using": using, "methodCalls": method_calls}
        resp = self.http.post(
            url,
            json=body,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
        ).json()
        responses = resp.get("methodResponses") or []
        # JMAP error responses are themselves a method response named "error".
        for name, args, _cid in responses:
            if name == "error":
                err_type = (args or {}).get("type", "unknown")
                if err_type in ("invalidArguments", "invalidProperties"):
                    raise ExecutionError(BAD_REQUEST, f"JMAP error: {err_type}")
                if err_type in ("notFound",):
                    raise ExecutionError(NOT_FOUND, f"JMAP error: {err_type}")
                raise ExecutionError(BAD_REQUEST, f"JMAP error: {err_type}")
        return responses

    def upload(
        self, access_token: str, account_id: str, data: bytes, content_type: str
    ) -> dict:
        template = self.session(access_token).get("uploadUrl")
        if not template:
            raise ExecutionError(BAD_REQUEST, "JMAP session missing uploadUrl")
        url = _expand_template(template, {"accountId": account_id})
        return self.http.post(
            url,
            data=data,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": content_type,
            },
        ).json()

    def download(
        self,
        access_token: str,
        account_id: str,
        blob_id: str,
        name: str,
        content_type: str,
    ) -> Any:
        template = self.session(access_token).get("downloadUrl")
        if not template:
            raise ExecutionError(BAD_REQUEST, "JMAP session missing downloadUrl")
        url = _expand_template(
            template,
            {
                "accountId": account_id,
                "blobId": blob_id,
                "name": name,
                "type": content_type,
            },
        )
        return self.http.get(url, headers={"Authorization": f"Bearer {access_token}"})


class FastmailAdapter:
    """Fastmail adapter. ``credentials`` carries a Fastmail API token."""

    def __init__(self, session_url: Optional[str] = None):
        self.session_url = session_url or os.environ.get(
            "FASTMAIL_SESSION_URL", FASTMAIL_SESSION_URL
        )
        self._http_factory = lambda session=None: HTTPClient(session=session)
        self._jmap: Optional[JMAPClient] = None

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "fastmail.list_mailboxes": self._list_mailboxes,
            "fastmail.list_emails": self._list_emails,
            "fastmail.get_email": self._get_email,
            "fastmail.send_email": self._send_email,
            "fastmail.move_email": self._move_email,
            "fastmail.trash_email": self._trash_email,
            "fastmail.list_identities": self._list_identities,
            "fastmail.list_changes": self._list_changes,
            "fastmail.search": self._search,
            "fastmail.flag_email": self._flag_email,
            "fastmail.get_session": self._get_session,
            "fastmail.upload_blob": self._upload_blob,
            "fastmail.download_blob": self._download_blob,
            "fastmail.query_mailboxes": self._query_mailboxes,
            "fastmail.list_mailbox_changes": self._list_mailbox_changes,
            "fastmail.create_mailbox": self._create_mailbox,
            "fastmail.update_mailbox": self._update_mailbox,
            "fastmail.get_thread": self._get_thread,
            "fastmail.list_thread_changes": self._list_thread_changes,
            "fastmail.list_email_query_changes": self._list_email_query_changes,
            "fastmail.get_search_snippets": self._get_search_snippets,
            "fastmail.create_draft": self._create_draft,
            "fastmail.update_keywords": self._update_keywords,
            "fastmail.update_email_mailboxes": self._update_email_mailboxes,
            "fastmail.delete_email": self._delete_email,
            "fastmail.copy_email": self._copy_email,
            "fastmail.import_email": self._import_email,
            "fastmail.parse_email": self._parse_email,
            "fastmail.list_identity_changes": self._list_identity_changes,
            "fastmail.create_identity": self._create_identity,
            "fastmail.update_identity": self._update_identity,
            "fastmail.send_draft": self._send_draft,
            "fastmail.list_submissions": self._list_submissions,
            "fastmail.get_submission": self._get_submission,
            "fastmail.list_submission_changes": self._list_submission_changes,
            "fastmail.cancel_submission": self._cancel_submission,
            "fastmail.delete_submission": self._delete_submission,
            "fastmail.get_vacation_response": self._get_vacation_response,
            "fastmail.update_vacation_response": self._update_vacation_response,
            "fastmail.list_masked_emails": self._list_masked_emails,
            "fastmail.create_masked_email": self._create_masked_email,
            "fastmail.update_masked_email": self._update_masked_email,
            "fastmail.list_address_books": self._list_address_books,
            "fastmail.create_address_book": self._create_address_book,
            "fastmail.update_address_book": self._update_address_book,
            "fastmail.list_contacts": self._list_contacts,
            "fastmail.get_contact": self._get_contact,
            "fastmail.list_contact_changes": self._list_contact_changes,
            "fastmail.create_contact": self._create_contact,
            "fastmail.update_contact": self._update_contact,
            "fastmail.delete_contact": self._delete_contact,
            "fastmail.copy_blob": self._copy_blob,
            "fastmail.list_address_book_changes": self._list_address_book_changes,
            "fastmail.copy_contact": self._copy_contact,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        token = _required(credentials, "access_token")
        return handler(params, token)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "fastmail.list_mailboxes", credentials)

    # -- Internals ------------------------------------------------------------

    def _client(self) -> JMAPClient:
        if self._jmap is None:
            self._jmap = JMAPClient(self._http_factory(), session_url=self.session_url)
        return self._jmap

    def _account_id(self, params: dict, token: str, capability: str) -> str:
        """Resolve accountId — explicit param wins, else session primary."""
        explicit = params.get("account_id")
        if explicit:
            return explicit
        return self._client().primary_account_id(token, capability)

    # -- Capability handlers --------------------------------------------------

    def _list_mailboxes(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_MAIL)
        args: dict[str, Any] = {"accountId": account_id}
        if params.get("ids"):
            args["ids"] = _as_list(params["ids"])
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[["Mailbox/get", args, "c1"]],
        )
        result = _result_of(responses, "c1")
        return {
            "account_id": account_id,
            "state": result.get("state"),
            "mailboxes": [_strip_mailbox(m) for m in result.get("list") or []],
        }

    def _list_emails(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_MAIL)
        query_args: dict[str, Any] = {
            "accountId": account_id,
            "limit": _clamp(params.get("limit", 50), 1, 500),
            "position": int(params.get("position", 0)),
            "calculateTotal": bool(params.get("calculate_total", False)),
            "sort": params.get("sort")
            or [{"property": "receivedAt", "isAscending": False}],
        }
        jmap_filter = _build_email_filter(params)
        if jmap_filter:
            query_args["filter"] = jmap_filter

        properties = _as_list(params.get("properties")) or LIST_EMAIL_PROPERTIES
        get_args: dict[str, Any] = {
            "accountId": account_id,
            "#ids": {
                "resultOf": "c1",
                "name": "Email/query",
                "path": "/ids",
            },
            "properties": properties,
        }

        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[
                ["Email/query", query_args, "c1"],
                ["Email/get", get_args, "c2"],
            ],
        )
        query_result = _result_of(responses, "c1")
        get_result = _result_of(responses, "c2")
        return {
            "account_id": account_id,
            "query_state": query_result.get("queryState"),
            "state": get_result.get("state"),
            "position": query_result.get("position"),
            "total": query_result.get("total"),
            "ids": query_result.get("ids") or [],
            "emails": [_strip_email(e) for e in get_result.get("list") or []],
        }

    def _get_email(self, params: dict, token: str) -> dict:
        email_id = _required(params, "email_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        properties = _as_list(params.get("properties")) or GET_EMAIL_PROPERTIES
        args: dict[str, Any] = {
            "accountId": account_id,
            "ids": [email_id],
            "properties": properties,
        }
        # bodyValues are not returned unless requested via fetchTextBodyValues
        # / fetchHTMLBodyValues. Default to fetching both for convenience.
        if params.get("fetch_text_bodies", True):
            args["fetchTextBodyValues"] = True
        if params.get("fetch_html_bodies", True):
            args["fetchHTMLBodyValues"] = True
        if params.get("max_body_value_bytes"):
            args["maxBodyValueBytes"] = int(params["max_body_value_bytes"])

        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[["Email/get", args, "c1"]],
        )
        result = _result_of(responses, "c1")
        emails = result.get("list") or []
        if not emails:
            raise ExecutionError(NOT_FOUND, f"email not found: {email_id}")
        return {
            "account_id": account_id,
            "state": result.get("state"),
            "email": _strip_email(emails[0], include_bodies=True),
        }

    def _send_email(self, params: dict, token: str) -> dict:
        to = _required(params, "to")
        subject = _required(params, "subject")
        _required(params, "body")
        identity_id = _required(params, "identity_id")
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        # Sent-mailbox: caller may supply explicitly, else resolve role=sent.
        sent_mailbox_id = params.get("sent_mailbox_id")
        drafts_mailbox_id = params.get("drafts_mailbox_id")
        if not (sent_mailbox_id and drafts_mailbox_id):
            roles = self._resolve_role_mailboxes(account_id, token, ("sent", "drafts"))
            sent_mailbox_id = sent_mailbox_id or roles.get("sent")
            drafts_mailbox_id = drafts_mailbox_id or roles.get("drafts")
        if not sent_mailbox_id:
            raise ExecutionError(
                BAD_REQUEST,
                "could not resolve sent mailbox (no role=sent and no sent_mailbox_id)",
            )
        if not drafts_mailbox_id:
            raise ExecutionError(
                BAD_REQUEST,
                "could not resolve drafts mailbox (no role=drafts and no drafts_mailbox_id)",
            )

        email_create = _build_draft(params, drafts_mailbox_id)
        email_create["to"] = _addresses(to)
        email_create["subject"] = subject
        envelope = self._submission_envelope(
            params,
            token,
            account_id,
            identity_id,
            lambda: _recipient_emails(email_create),
        )

        draft_id = "draft1"
        submission_id = "sub1"

        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL, JMAP_SUBMISSION],
            method_calls=[
                [
                    "Email/set",
                    {
                        "accountId": account_id,
                        "create": {draft_id: email_create},
                    },
                    "c1",
                ],
                [
                    "EmailSubmission/set",
                    {
                        "accountId": account_id,
                        "create": {
                            submission_id: {
                                "identityId": identity_id,
                                "emailId": f"#{draft_id}",
                                "envelope": envelope,
                            }
                        },
                        "onSuccessUpdateEmail": {
                            f"#{submission_id}": {
                                f"mailboxIds/{_pointer(drafts_mailbox_id)}": None,
                                f"mailboxIds/{_pointer(sent_mailbox_id)}": True,
                                "keywords/$draft": None,
                            }
                        },
                    },
                    "c2",
                ],
            ],
        )
        set_result = _result_of(responses, "c1")
        sub_result = _result_of(responses, "c2")
        created_email = (set_result.get("created") or {}).get(draft_id) or {}
        created_sub = (sub_result.get("created") or {}).get(submission_id) or {}
        not_created = (set_result.get("notCreated") or {}).get(draft_id)
        if not_created:
            raise ExecutionError(
                BAD_REQUEST,
                f"email create rejected: {not_created.get('type')}",
            )
        sub_not_created = (sub_result.get("notCreated") or {}).get(submission_id)
        if sub_not_created:
            raise ExecutionError(
                BAD_REQUEST,
                f"submission rejected: {sub_not_created.get('type')}",
            )
        return {
            "account_id": account_id,
            "email_id": created_email.get("id"),
            "thread_id": created_email.get("threadId"),
            "blob_id": created_email.get("blobId"),
            "submission_id": created_sub.get("id"),
            "send_at": created_sub.get("sendAt"),
        }

    def _move_email(self, params: dict, token: str) -> dict:
        email_id = _required(params, "email_id")
        mailbox_ids = _as_list(_required(params, "mailbox_ids"))
        account_id = self._account_id(params, token, JMAP_MAIL)
        update: dict[str, Any] = {
            "mailboxIds": {mb: True for mb in mailbox_ids},
        }
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[
                [
                    "Email/set",
                    {
                        "accountId": account_id,
                        "update": {email_id: update},
                    },
                    "c1",
                ]
            ],
        )
        result = _result_of(responses, "c1")
        not_updated = (result.get("notUpdated") or {}).get(email_id)
        if not_updated:
            raise ExecutionError(
                BAD_REQUEST, f"move rejected: {not_updated.get('type')}"
            )
        return {
            "account_id": account_id,
            "email_id": email_id,
            "mailbox_ids": list(mailbox_ids),
            "state": result.get("newState"),
        }

    def _trash_email(self, params: dict, token: str) -> dict:
        email_id = _required(params, "email_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        trash_id = params.get("trash_mailbox_id")
        if not trash_id:
            roles = self._resolve_role_mailboxes(account_id, token, ("trash",))
            trash_id = roles.get("trash")
        if not trash_id:
            raise ExecutionError(
                BAD_REQUEST,
                "could not resolve trash mailbox (no role=trash and no trash_mailbox_id)",
            )
        return self._move_email(
            {
                "email_id": email_id,
                "mailbox_ids": [trash_id],
                "account_id": account_id,
            },
            token,
        )

    def _list_identities(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_SUBMISSION],
            method_calls=[["Identity/get", {"accountId": account_id}, "c1"]],
        )
        result = _result_of(responses, "c1")
        return {
            "account_id": account_id,
            "state": result.get("state"),
            "identities": [
                {
                    "id": i.get("id"),
                    "name": i.get("name"),
                    "email": i.get("email"),
                    "reply_to": i.get("replyTo"),
                    "bcc": i.get("bcc"),
                    "text_signature": i.get("textSignature"),
                    "html_signature": i.get("htmlSignature"),
                    "may_delete": i.get("mayDelete"),
                }
                for i in result.get("list") or []
            ],
        }

    def _list_changes(self, params: dict, token: str) -> dict:
        out = self._changes(params, token, "Email/changes", JMAP_MAIL)
        out.pop("_raw")
        return out

    def _search(self, params: dict, token: str) -> dict:
        text = _required(params, "text")
        # Reuse list_emails plumbing with the text filter slotted in.
        return self._list_emails({**params, "text": text}, token)

    def _flag_email(self, params: dict, token: str) -> dict:
        email_id = _required(params, "email_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        update: dict[str, Any] = {}
        if "flagged" in params:
            update["keywords/$flagged"] = True if params["flagged"] else None
        if "seen" in params:
            update["keywords/$seen"] = True if params["seen"] else None
        if "answered" in params:
            update["keywords/$answered"] = True if params["answered"] else None
        if not update:
            raise ExecutionError(
                BAD_REQUEST,
                "flag_email requires at least one of: flagged, seen, answered",
            )
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[
                [
                    "Email/set",
                    {"accountId": account_id, "update": {email_id: update}},
                    "c1",
                ]
            ],
        )
        result = _result_of(responses, "c1")
        not_updated = (result.get("notUpdated") or {}).get(email_id)
        if not_updated:
            raise ExecutionError(
                BAD_REQUEST, f"flag rejected: {not_updated.get('type')}"
            )
        return {
            "account_id": account_id,
            "email_id": email_id,
            "state": result.get("newState"),
        }

    # -- Session and blobs ----------------------------------------------------

    def _get_session(self, params: dict, token: str) -> dict:
        sess = self._client().session(token)
        capabilities = sess.get("capabilities") or {}
        return {
            "username": sess.get("username"),
            "state": sess.get("state"),
            "capabilities": sorted(capabilities.keys()),
            "core_limits": capabilities.get(JMAP_CORE) or {},
            "primary_accounts": sess.get("primaryAccounts") or {},
            "accounts": [
                {
                    "id": acc_id,
                    "name": acc.get("name"),
                    "is_personal": acc.get("isPersonal"),
                    "is_read_only": acc.get("isReadOnly"),
                    "capabilities": sorted(
                        (acc.get("accountCapabilities") or {}).keys()
                    ),
                }
                for acc_id, acc in (sess.get("accounts") or {}).items()
            ],
        }

    def _upload_blob(self, params: dict, token: str) -> dict:
        encoded = _required(params, "content_base64")
        try:
            data = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as e:
            raise ExecutionError(
                BAD_REQUEST, "content_base64 is not valid base64"
            ) from e
        if len(data) > MAX_BLOB_BYTES:
            raise ExecutionError(
                BAD_REQUEST, f"blob exceeds {MAX_BLOB_BYTES} byte upload limit"
            )
        account_id = self._account_id(params, token, JMAP_MAIL)
        content_type = params.get("content_type") or "application/octet-stream"
        resp = self._client().upload(token, account_id, data, content_type)
        return {
            "account_id": resp.get("accountId") or account_id,
            "blob_id": resp.get("blobId"),
            "type": resp.get("type"),
            "size": resp.get("size"),
        }

    def _download_blob(self, params: dict, token: str) -> dict:
        blob_id = _required(params, "blob_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        name = params.get("name") or "blob"
        content_type = params.get("content_type") or "application/octet-stream"
        max_bytes = _clamp(
            params.get("max_bytes", DEFAULT_DOWNLOAD_BYTES), 1, MAX_BLOB_BYTES
        )
        resp = self._client().download(token, account_id, blob_id, name, content_type)
        content = resp.content or b""
        if len(content) > max_bytes:
            raise ExecutionError(
                BAD_REQUEST, f"blob is {len(content)} bytes, over max_bytes {max_bytes}"
            )
        return {
            "account_id": account_id,
            "blob_id": blob_id,
            "name": name,
            "type": (resp.headers or {}).get("Content-Type") or content_type,
            "size": len(content),
            "content_base64": base64.b64encode(content).decode("ascii"),
        }

    def _copy_blob(self, params: dict, token: str) -> dict:
        from_account_id = _required(params, "from_account_id")
        blob_ids = _as_list(_required(params, "blob_ids"))
        account_id = self._account_id(params, token, JMAP_MAIL)
        responses = self._client().call(
            token,
            using=[JMAP_CORE],
            method_calls=[
                [
                    "Blob/copy",
                    {
                        "fromAccountId": from_account_id,
                        "accountId": account_id,
                        "blobIds": blob_ids,
                    },
                    "c1",
                ]
            ],
        )
        result = _result_of(responses, "c1")
        not_copied = result.get("notCopied") or {}
        if not_copied and not result.get("copied"):
            first_id, err = next(iter(not_copied.items()))
            raise ExecutionError(
                _set_error_code(err),
                f"blob copy rejected for {first_id}: {_set_error(err)}",
            )
        return {
            "account_id": account_id,
            "from_account_id": from_account_id,
            "copied": result.get("copied") or {},
            "not_copied": {
                blob_id: _set_error(err) for blob_id, err in not_copied.items()
            },
        }

    # -- Mailboxes ------------------------------------------------------------

    def _query_mailboxes(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_MAIL)
        conditions: dict[str, Any] = {}
        if params.get("top_level_only"):
            conditions["parentId"] = None
        elif params.get("parent_id"):
            conditions["parentId"] = params["parent_id"]
        if params.get("name"):
            conditions["name"] = params["name"]
        if params.get("role"):
            conditions["role"] = params["role"]
        if params.get("has_any_role") is not None:
            conditions["hasAnyRole"] = bool(params["has_any_role"])
        if params.get("is_subscribed") is not None:
            conditions["isSubscribed"] = bool(params["is_subscribed"])
        query_args: dict[str, Any] = {
            "accountId": account_id,
            "sortAsTree": bool(params.get("sort_as_tree", False)),
            "filterAsTree": bool(params.get("filter_as_tree", False)),
        }
        if conditions:
            query_args["filter"] = conditions
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[
                ["Mailbox/query", query_args, "c1"],
                [
                    "Mailbox/get",
                    {
                        "accountId": account_id,
                        "#ids": {
                            "resultOf": "c1",
                            "name": "Mailbox/query",
                            "path": "/ids",
                        },
                    },
                    "c2",
                ],
            ],
        )
        query_result = _result_of(responses, "c1")
        get_result = _result_of(responses, "c2")
        return {
            "account_id": account_id,
            "query_state": query_result.get("queryState"),
            "state": get_result.get("state"),
            "ids": query_result.get("ids") or [],
            "mailboxes": [_strip_mailbox(m) for m in get_result.get("list") or []],
        }

    def _list_mailbox_changes(self, params: dict, token: str) -> dict:
        out = self._changes(params, token, "Mailbox/changes", JMAP_MAIL)
        out["updated_properties"] = out.pop("_raw").get("updatedProperties")
        return out

    def _create_mailbox(self, params: dict, token: str) -> dict:
        name = _required(params, "name")
        account_id = self._account_id(params, token, JMAP_MAIL)
        create: dict[str, Any] = {"name": name}
        if params.get("parent_id"):
            create["parentId"] = params["parent_id"]
        if params.get("sort_order") is not None:
            create["sortOrder"] = int(params["sort_order"])
        if params.get("is_subscribed") is not None:
            create["isSubscribed"] = bool(params["is_subscribed"])
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MAIL],
            "Mailbox/set",
            account_id,
            {"create": {"new": create}},
        )
        created = _created(result, "new", "mailbox create")
        return {
            "account_id": account_id,
            "mailbox_id": created.get("id"),
            "state": result.get("newState"),
        }

    def _update_mailbox(self, params: dict, token: str) -> dict:
        mailbox_id = _required(params, "mailbox_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        update: dict[str, Any] = {}
        if params.get("name"):
            update["name"] = params["name"]
        if params.get("move_to_top_level"):
            update["parentId"] = None
        elif params.get("parent_id"):
            update["parentId"] = params["parent_id"]
        if params.get("sort_order") is not None:
            update["sortOrder"] = int(params["sort_order"])
        if params.get("is_subscribed") is not None:
            update["isSubscribed"] = bool(params["is_subscribed"])
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "update_mailbox requires a field to change"
            )
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MAIL],
            "Mailbox/set",
            account_id,
            {"update": {mailbox_id: update}},
        )
        _check_updated(result, mailbox_id, "mailbox update")
        return {
            "account_id": account_id,
            "mailbox_id": mailbox_id,
            "state": result.get("newState"),
        }

    # -- Threads --------------------------------------------------------------

    def _get_thread(self, params: dict, token: str) -> dict:
        thread_id = _required(params, "thread_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        method_calls: list[list] = [
            ["Thread/get", {"accountId": account_id, "ids": [thread_id]}, "c1"]
        ]
        include_emails = params.get("include_emails", True)
        if include_emails:
            method_calls.append(
                [
                    "Email/get",
                    {
                        "accountId": account_id,
                        "#ids": {
                            "resultOf": "c1",
                            "name": "Thread/get",
                            "path": "/list/*/emailIds",
                        },
                        "properties": LIST_EMAIL_PROPERTIES,
                    },
                    "c2",
                ]
            )
        responses = self._client().call(
            token, using=[JMAP_CORE, JMAP_MAIL], method_calls=method_calls
        )
        result = _result_of(responses, "c1")
        threads = result.get("list") or []
        if not threads:
            raise ExecutionError(NOT_FOUND, f"thread not found: {thread_id}")
        out: dict[str, Any] = {
            "account_id": account_id,
            "state": result.get("state"),
            "thread_id": threads[0].get("id"),
            "email_ids": threads[0].get("emailIds") or [],
        }
        if include_emails:
            emails = _result_of(responses, "c2").get("list") or []
            out["emails"] = [_strip_email(e) for e in emails]
        return out

    def _list_thread_changes(self, params: dict, token: str) -> dict:
        out = self._changes(params, token, "Thread/changes", JMAP_MAIL)
        out.pop("_raw")
        return out

    # -- Emails ---------------------------------------------------------------

    def _list_email_query_changes(self, params: dict, token: str) -> dict:
        since = _required(params, "since_query_state")
        account_id = self._account_id(params, token, JMAP_MAIL)
        args: dict[str, Any] = {
            "accountId": account_id,
            "sinceQueryState": since,
            "sort": params.get("sort")
            or [{"property": "receivedAt", "isAscending": False}],
            "calculateTotal": bool(params.get("calculate_total", False)),
        }
        jmap_filter = _build_email_filter(params)
        if jmap_filter:
            args["filter"] = jmap_filter
        if params.get("max_changes"):
            args["maxChanges"] = int(params["max_changes"])
        if params.get("up_to_id"):
            args["upToId"] = params["up_to_id"]
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[["Email/queryChanges", args, "c1"]],
        )
        result = _result_of(responses, "c1")
        return {
            "account_id": account_id,
            "old_query_state": result.get("oldQueryState"),
            "new_query_state": result.get("newQueryState"),
            "total": result.get("total"),
            "removed": result.get("removed") or [],
            "added": result.get("added") or [],
        }

    def _get_search_snippets(self, params: dict, token: str) -> dict:
        email_ids = _as_list(_required(params, "email_ids"))
        account_id = self._account_id(params, token, JMAP_MAIL)
        args: dict[str, Any] = {"accountId": account_id, "emailIds": email_ids}
        jmap_filter = _build_email_filter(params)
        if jmap_filter:
            args["filter"] = jmap_filter
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[["SearchSnippet/get", args, "c1"]],
        )
        result = _result_of(responses, "c1")
        return {
            "account_id": account_id,
            "snippets": [
                {
                    "email_id": s.get("emailId"),
                    "subject": s.get("subject"),
                    "preview": s.get("preview"),
                }
                for s in result.get("list") or []
            ],
            "not_found": result.get("notFound") or [],
        }

    def _create_draft(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_MAIL)
        drafts_mailbox_id = params.get("drafts_mailbox_id")
        if not drafts_mailbox_id:
            roles = self._resolve_role_mailboxes(account_id, token, ("drafts",))
            drafts_mailbox_id = roles.get("drafts")
        if not drafts_mailbox_id:
            raise ExecutionError(
                BAD_REQUEST,
                "could not resolve drafts mailbox (no role=drafts and no drafts_mailbox_id)",
            )
        email_create = _build_draft(params, drafts_mailbox_id)
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MAIL],
            "Email/set",
            account_id,
            {"create": {"draft1": email_create}},
        )
        created = _created(result, "draft1", "draft create")
        return {
            "account_id": account_id,
            "email_id": created.get("id"),
            "thread_id": created.get("threadId"),
            "blob_id": created.get("blobId"),
            "mailbox_id": drafts_mailbox_id,
            "state": result.get("newState"),
        }

    def _update_keywords(self, params: dict, token: str) -> dict:
        email_id = _required(params, "email_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        update: dict[str, Any] = {}
        for kw in _as_list(params.get("add_keywords")):
            update[f"keywords/{_pointer(kw)}"] = True
        for kw in _as_list(params.get("remove_keywords")):
            update[f"keywords/{_pointer(kw)}"] = None
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "update_keywords requires add_keywords or remove_keywords"
            )
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MAIL],
            "Email/set",
            account_id,
            {"update": {email_id: update}},
        )
        _check_updated(result, email_id, "keyword update")
        return {
            "account_id": account_id,
            "email_id": email_id,
            "state": result.get("newState"),
        }

    def _update_email_mailboxes(self, params: dict, token: str) -> dict:
        email_id = _required(params, "email_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        update: dict[str, Any] = {}
        for mb in _as_list(params.get("add_mailbox_ids")):
            update[f"mailboxIds/{_pointer(mb)}"] = True
        for mb in _as_list(params.get("remove_mailbox_ids")):
            update[f"mailboxIds/{_pointer(mb)}"] = None
        if not update:
            raise ExecutionError(
                BAD_REQUEST,
                "update_email_mailboxes requires add_mailbox_ids or remove_mailbox_ids",
            )
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MAIL],
            "Email/set",
            account_id,
            {"update": {email_id: update}},
        )
        _check_updated(result, email_id, "mailbox membership update")
        return {
            "account_id": account_id,
            "email_id": email_id,
            "state": result.get("newState"),
        }

    def _delete_email(self, params: dict, token: str) -> dict:
        email_id = _required(params, "email_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MAIL],
            "Email/set",
            account_id,
            {"destroy": [email_id]},
        )
        _check_destroyed(result, email_id, "email delete")
        return {
            "account_id": account_id,
            "email_id": email_id,
            "deleted": True,
            "state": result.get("newState"),
        }

    def _copy_email(self, params: dict, token: str) -> dict:
        from_account_id = _required(params, "from_account_id")
        email_id = _required(params, "email_id")
        mailbox_ids = _as_list(_required(params, "mailbox_ids"))
        account_id = self._account_id(params, token, JMAP_MAIL)
        create: dict[str, Any] = {
            "id": email_id,
            "mailboxIds": {mb: True for mb in mailbox_ids},
        }
        if params.get("keywords"):
            create["keywords"] = {kw: True for kw in _as_list(params["keywords"])}
        args: dict[str, Any] = {
            "fromAccountId": from_account_id,
            "accountId": account_id,
            "create": {"copy1": create},
            "onSuccessDestroyOriginal": bool(params.get("destroy_original", False)),
        }
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[["Email/copy", args, "c1"]],
        )
        result = _result_of(responses, "c1")
        created = _created(result, "copy1", "email copy")
        if args["onSuccessDestroyOriginal"]:
            _check_original_destroyed(
                responses, "Email/set", email_id, f"email copied as {created.get('id')}"
            )
        return {
            "account_id": account_id,
            "from_account_id": from_account_id,
            "email_id": created.get("id"),
            "thread_id": created.get("threadId"),
            "blob_id": created.get("blobId"),
            "state": result.get("newState"),
        }

    def _import_email(self, params: dict, token: str) -> dict:
        blob_id = _required(params, "blob_id")
        mailbox_ids = _as_list(_required(params, "mailbox_ids"))
        account_id = self._account_id(params, token, JMAP_MAIL)
        email: dict[str, Any] = {
            "blobId": blob_id,
            "mailboxIds": {mb: True for mb in mailbox_ids},
            "keywords": {kw: True for kw in _as_list(params.get("keywords"))},
        }
        if params.get("received_at"):
            email["receivedAt"] = params["received_at"]
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[
                [
                    "Email/import",
                    {"accountId": account_id, "emails": {"imp1": email}},
                    "c1",
                ]
            ],
        )
        result = _result_of(responses, "c1")
        created = _created(result, "imp1", "email import")
        return {
            "account_id": account_id,
            "email_id": created.get("id"),
            "thread_id": created.get("threadId"),
            "blob_id": created.get("blobId"),
            "size": created.get("size"),
            "state": result.get("newState"),
        }

    def _parse_email(self, params: dict, token: str) -> dict:
        blob_id = _required(params, "blob_id")
        account_id = self._account_id(params, token, JMAP_MAIL)
        args: dict[str, Any] = {
            "accountId": account_id,
            "blobIds": [blob_id],
            "properties": _as_list(params.get("properties")) or GET_EMAIL_PROPERTIES,
            "fetchTextBodyValues": bool(params.get("fetch_text_bodies", True)),
            "fetchHTMLBodyValues": bool(params.get("fetch_html_bodies", True)),
        }
        if params.get("max_body_value_bytes"):
            args["maxBodyValueBytes"] = int(params["max_body_value_bytes"])
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[["Email/parse", args, "c1"]],
        )
        result = _result_of(responses, "c1")
        parsed = (result.get("parsed") or {}).get(blob_id)
        if parsed is None:
            if blob_id in (result.get("notParsable") or []):
                raise ExecutionError(
                    BAD_REQUEST, f"blob is not a parsable message: {blob_id}"
                )
            raise ExecutionError(NOT_FOUND, f"blob not found: {blob_id}")
        return {
            "account_id": account_id,
            "blob_id": blob_id,
            "email": _strip_email(parsed, include_bodies=True),
        }

    # -- Identities -----------------------------------------------------------

    def _list_identity_changes(self, params: dict, token: str) -> dict:
        out = self._changes(params, token, "Identity/changes", JMAP_SUBMISSION)
        out.pop("_raw")
        return out

    def _create_identity(self, params: dict, token: str) -> dict:
        email = _required(params, "email")
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        create = {"email": email, **_identity_fields(params)}
        result = self._set(
            token,
            [JMAP_CORE, JMAP_SUBMISSION],
            "Identity/set",
            account_id,
            {"create": {"new": create}},
        )
        created = _created(result, "new", "identity create")
        return {
            "account_id": account_id,
            "identity_id": created.get("id"),
            "may_delete": created.get("mayDelete"),
            "state": result.get("newState"),
        }

    def _update_identity(self, params: dict, token: str) -> dict:
        identity_id = _required(params, "identity_id")
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        update = _identity_fields(params)
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "update_identity requires a field to change"
            )
        result = self._set(
            token,
            [JMAP_CORE, JMAP_SUBMISSION],
            "Identity/set",
            account_id,
            {"update": {identity_id: update}},
        )
        _check_updated(result, identity_id, "identity update")
        return {
            "account_id": account_id,
            "identity_id": identity_id,
            "state": result.get("newState"),
        }

    # -- Submissions ----------------------------------------------------------

    def _send_draft(self, params: dict, token: str) -> dict:
        email_id = _required(params, "email_id")
        identity_id = _required(params, "identity_id")
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        sent_mailbox_id = params.get("sent_mailbox_id")
        drafts_mailbox_id = params.get("drafts_mailbox_id")
        if not (sent_mailbox_id and drafts_mailbox_id):
            roles = self._resolve_role_mailboxes(account_id, token, ("sent", "drafts"))
            sent_mailbox_id = sent_mailbox_id or roles.get("sent")
            drafts_mailbox_id = drafts_mailbox_id or roles.get("drafts")
        if not sent_mailbox_id:
            raise ExecutionError(
                BAD_REQUEST,
                "could not resolve sent mailbox (no role=sent and no sent_mailbox_id)",
            )
        on_success: dict[str, Any] = {
            f"mailboxIds/{_pointer(sent_mailbox_id)}": True,
            "keywords/$draft": None,
        }
        if drafts_mailbox_id:
            on_success[f"mailboxIds/{_pointer(drafts_mailbox_id)}"] = None
        envelope = self._submission_envelope(
            params,
            token,
            account_id,
            identity_id,
            lambda: self._draft_recipients(account_id, token, email_id),
        )
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MAIL, JMAP_SUBMISSION],
            "EmailSubmission/set",
            account_id,
            {
                "create": {
                    "sub1": {
                        "identityId": identity_id,
                        "emailId": email_id,
                        "envelope": envelope,
                    }
                },
                "onSuccessUpdateEmail": {"#sub1": on_success},
            },
        )
        created = _created(result, "sub1", "submission")
        return {
            "account_id": account_id,
            "email_id": email_id,
            "submission_id": created.get("id"),
            "thread_id": created.get("threadId"),
            "send_at": created.get("sendAt"),
            "undo_status": created.get("undoStatus"),
        }

    def _list_submissions(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        conditions: dict[str, Any] = {}
        for param, key in (
            ("identity_ids", "identityIds"),
            ("email_ids", "emailIds"),
            ("thread_ids", "threadIds"),
        ):
            if params.get(param):
                conditions[key] = _as_list(params[param])
        for param, key in (
            ("undo_status", "undoStatus"),
            ("before", "before"),
            ("after", "after"),
        ):
            if params.get(param):
                conditions[key] = params[param]
        query_args: dict[str, Any] = {
            "accountId": account_id,
            "limit": _clamp(params.get("limit", 50), 1, 500),
            "position": int(params.get("position", 0)),
            "calculateTotal": bool(params.get("calculate_total", False)),
            "sort": [{"property": "sentAt", "isAscending": False}],
        }
        if conditions:
            query_args["filter"] = conditions
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_SUBMISSION],
            method_calls=[
                ["EmailSubmission/query", query_args, "c1"],
                [
                    "EmailSubmission/get",
                    {
                        "accountId": account_id,
                        "#ids": {
                            "resultOf": "c1",
                            "name": "EmailSubmission/query",
                            "path": "/ids",
                        },
                    },
                    "c2",
                ],
            ],
        )
        query_result = _result_of(responses, "c1")
        get_result = _result_of(responses, "c2")
        return {
            "account_id": account_id,
            "query_state": query_result.get("queryState"),
            "state": get_result.get("state"),
            "position": query_result.get("position"),
            "total": query_result.get("total"),
            "submissions": [_strip_submission(s) for s in get_result.get("list") or []],
        }

    def _get_submission(self, params: dict, token: str) -> dict:
        submission_id = _required(params, "submission_id")
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_SUBMISSION],
            method_calls=[
                [
                    "EmailSubmission/get",
                    {"accountId": account_id, "ids": [submission_id]},
                    "c1",
                ]
            ],
        )
        result = _result_of(responses, "c1")
        items = result.get("list") or []
        if not items:
            raise ExecutionError(NOT_FOUND, f"submission not found: {submission_id}")
        return {
            "account_id": account_id,
            "state": result.get("state"),
            "submission": _strip_submission(items[0]),
        }

    def _list_submission_changes(self, params: dict, token: str) -> dict:
        out = self._changes(params, token, "EmailSubmission/changes", JMAP_SUBMISSION)
        out.pop("_raw")
        return out

    def _cancel_submission(self, params: dict, token: str) -> dict:
        submission_id = _required(params, "submission_id")
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        result = self._set(
            token,
            [JMAP_CORE, JMAP_SUBMISSION],
            "EmailSubmission/set",
            account_id,
            {"update": {submission_id: {"undoStatus": "canceled"}}},
        )
        _check_updated(result, submission_id, "submission cancel")
        return {
            "account_id": account_id,
            "submission_id": submission_id,
            "undo_status": "canceled",
            "state": result.get("newState"),
        }

    def _delete_submission(self, params: dict, token: str) -> dict:
        submission_id = _required(params, "submission_id")
        account_id = self._account_id(params, token, JMAP_SUBMISSION)
        result = self._set(
            token,
            [JMAP_CORE, JMAP_SUBMISSION],
            "EmailSubmission/set",
            account_id,
            {"destroy": [submission_id]},
        )
        _check_destroyed(result, submission_id, "submission delete")
        return {
            "account_id": account_id,
            "submission_id": submission_id,
            "deleted": True,
            "state": result.get("newState"),
        }

    # -- Vacation response ----------------------------------------------------

    def _get_vacation_response(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_VACATION)
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_VACATION],
            method_calls=[["VacationResponse/get", {"accountId": account_id}, "c1"]],
        )
        result = _result_of(responses, "c1")
        items = result.get("list") or []
        vr = items[0] if items else {}
        return {
            "account_id": account_id,
            "state": result.get("state"),
            "vacation_response": _strip_vacation(vr),
        }

    def _update_vacation_response(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_VACATION)
        update: dict[str, Any] = {}
        for param, key in (
            ("is_enabled", "isEnabled"),
            ("from_date", "fromDate"),
            ("to_date", "toDate"),
            ("subject", "subject"),
            ("text_body", "textBody"),
            ("html_body", "htmlBody"),
        ):
            if param in params:
                update[key] = params[param]
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "update_vacation_response requires a field to change"
            )
        if "isEnabled" in update:
            update["isEnabled"] = bool(update["isEnabled"])
        result = self._set(
            token,
            [JMAP_CORE, JMAP_VACATION],
            "VacationResponse/set",
            account_id,
            {"update": {"singleton": update}},
        )
        _check_updated(result, "singleton", "vacation response update")
        return {"account_id": account_id, "state": result.get("newState")}

    # -- Masked Email ---------------------------------------------------------

    def _list_masked_emails(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_MASKED_EMAIL)
        args: dict[str, Any] = {"accountId": account_id}
        if params.get("ids"):
            args["ids"] = _as_list(params["ids"])
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MASKED_EMAIL],
            method_calls=[["MaskedEmail/get", args, "c1"]],
        )
        result = _result_of(responses, "c1")
        items = result.get("list") or []
        state_filter = params.get("state")
        if state_filter:
            items = [m for m in items if m.get("state") == state_filter]
        return {
            "account_id": account_id,
            "state": result.get("state"),
            "masked_emails": [_strip_masked_email(m) for m in items],
        }

    def _create_masked_email(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_MASKED_EMAIL)
        create: dict[str, Any] = {"state": params.get("state") or "enabled"}
        for param, key in (
            ("for_domain", "forDomain"),
            ("description", "description"),
            ("url", "url"),
            ("email_prefix", "emailPrefix"),
        ):
            if params.get(param):
                create[key] = params[param]
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MASKED_EMAIL],
            "MaskedEmail/set",
            account_id,
            {"create": {"new": create}},
        )
        created = _created(result, "new", "masked email create")
        return {
            "account_id": account_id,
            "masked_email_id": created.get("id"),
            "email": created.get("email"),
            "state": created.get("state") or create["state"],
        }

    def _update_masked_email(self, params: dict, token: str) -> dict:
        masked_id = _required(params, "masked_email_id")
        account_id = self._account_id(params, token, JMAP_MASKED_EMAIL)
        update: dict[str, Any] = {}
        for param, key in (
            ("state", "state"),
            ("for_domain", "forDomain"),
            ("description", "description"),
            ("url", "url"),
        ):
            if param in params and params[param] is not None:
                update[key] = params[param]
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "update_masked_email requires a field to change"
            )
        result = self._set(
            token,
            [JMAP_CORE, JMAP_MASKED_EMAIL],
            "MaskedEmail/set",
            account_id,
            {"update": {masked_id: update}},
        )
        _check_updated(result, masked_id, "masked email update")
        out = {"account_id": account_id, "masked_email_id": masked_id}
        if "state" in update:
            out["state"] = update["state"]
        return out

    # -- Contacts -------------------------------------------------------------

    def _list_address_books(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_CONTACTS],
            method_calls=[["AddressBook/get", {"accountId": account_id}, "c1"]],
        )
        result = _result_of(responses, "c1")
        return {
            "account_id": account_id,
            "state": result.get("state"),
            "address_books": [
                {
                    "id": b.get("id"),
                    "name": b.get("name"),
                    "description": b.get("description"),
                    "sort_order": b.get("sortOrder"),
                    "is_default": b.get("isDefault"),
                    "is_subscribed": b.get("isSubscribed"),
                    "my_rights": b.get("myRights"),
                }
                for b in result.get("list") or []
            ],
        }

    def _create_address_book(self, params: dict, token: str) -> dict:
        name = _required(params, "name")
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        create = {"name": name, **_address_book_fields(params)}
        result = self._set(
            token,
            [JMAP_CORE, JMAP_CONTACTS],
            "AddressBook/set",
            account_id,
            {"create": {"new": create}},
        )
        created = _created(result, "new", "address book create")
        return {
            "account_id": account_id,
            "address_book_id": created.get("id"),
            "state": result.get("newState"),
        }

    def _update_address_book(self, params: dict, token: str) -> dict:
        book_id = _required(params, "address_book_id")
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        update = _address_book_fields(params)
        if params.get("name"):
            update["name"] = params["name"]
        args: dict[str, Any] = {}
        if params.get("make_default"):
            args["onSuccessSetIsDefault"] = book_id
        if not update and not args:
            raise ExecutionError(
                BAD_REQUEST, "update_address_book requires a field to change"
            )
        args["update"] = {book_id: update}
        result = self._set(
            token, [JMAP_CORE, JMAP_CONTACTS], "AddressBook/set", account_id, args
        )
        _check_updated(result, book_id, "address book update")
        return {
            "account_id": account_id,
            "address_book_id": book_id,
            "state": result.get("newState"),
        }

    def _list_contacts(self, params: dict, token: str) -> dict:
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        conditions: list[dict] = []
        for param, key in (
            ("address_book_id", "inAddressBook"),
            ("text", "text"),
            ("name", "name"),
            ("email", "email"),
            ("phone", "phone"),
            ("organization", "organization"),
            ("uid", "uid"),
        ):
            if params.get(param):
                conditions.append({key: params[param]})
        query_args: dict[str, Any] = {
            "accountId": account_id,
            "limit": _clamp(params.get("limit", 50), 1, 500),
            "position": int(params.get("position", 0)),
            "calculateTotal": bool(params.get("calculate_total", False)),
        }
        if len(conditions) == 1:
            query_args["filter"] = conditions[0]
        elif conditions:
            query_args["filter"] = {"operator": "AND", "conditions": conditions}
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_CONTACTS],
            method_calls=[
                ["ContactCard/query", query_args, "c1"],
                [
                    "ContactCard/get",
                    {
                        "accountId": account_id,
                        "#ids": {
                            "resultOf": "c1",
                            "name": "ContactCard/query",
                            "path": "/ids",
                        },
                    },
                    "c2",
                ],
            ],
        )
        query_result = _result_of(responses, "c1")
        get_result = _result_of(responses, "c2")
        return {
            "account_id": account_id,
            "query_state": query_result.get("queryState"),
            "state": get_result.get("state"),
            "position": query_result.get("position"),
            "total": query_result.get("total"),
            "contacts": [_strip_contact(c) for c in get_result.get("list") or []],
        }

    def _get_contact(self, params: dict, token: str) -> dict:
        contact_id = _required(params, "contact_id")
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_CONTACTS],
            method_calls=[
                [
                    "ContactCard/get",
                    {"accountId": account_id, "ids": [contact_id]},
                    "c1",
                ]
            ],
        )
        result = _result_of(responses, "c1")
        items = result.get("list") or []
        if not items:
            raise ExecutionError(NOT_FOUND, f"contact not found: {contact_id}")
        return {
            "account_id": account_id,
            "state": result.get("state"),
            "contact": _strip_contact(items[0]),
        }

    def _list_contact_changes(self, params: dict, token: str) -> dict:
        out = self._changes(params, token, "ContactCard/changes", JMAP_CONTACTS)
        out.pop("_raw")
        return out

    def _create_contact(self, params: dict, token: str) -> dict:
        book_ids = _as_list(_required(params, "address_book_ids"))
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        card = {
            "@type": "Card",
            "version": "1.0",
            "kind": params.get("kind") or "individual",
            "addressBookIds": {b: True for b in book_ids},
            **_card_fields(params),
        }
        result = self._set(
            token,
            [JMAP_CORE, JMAP_CONTACTS],
            "ContactCard/set",
            account_id,
            {"create": {"new": card}},
        )
        created = _created(result, "new", "contact create")
        return {
            "account_id": account_id,
            "contact_id": created.get("id"),
            "uid": created.get("uid"),
            "state": result.get("newState"),
        }

    def _update_contact(self, params: dict, token: str) -> dict:
        contact_id = _required(params, "contact_id")
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        update = _card_fields(params)
        if params.get("kind"):
            update["kind"] = params["kind"]
        if params.get("address_book_ids"):
            update["addressBookIds"] = {
                b: True for b in _as_list(params["address_book_ids"])
            }
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "update_contact requires a field to change"
            )
        result = self._set(
            token,
            [JMAP_CORE, JMAP_CONTACTS],
            "ContactCard/set",
            account_id,
            {"update": {contact_id: update}},
        )
        _check_updated(result, contact_id, "contact update")
        return {
            "account_id": account_id,
            "contact_id": contact_id,
            "state": result.get("newState"),
        }

    def _delete_contact(self, params: dict, token: str) -> dict:
        contact_id = _required(params, "contact_id")
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        result = self._set(
            token,
            [JMAP_CORE, JMAP_CONTACTS],
            "ContactCard/set",
            account_id,
            {"destroy": [contact_id]},
        )
        _check_destroyed(result, contact_id, "contact delete")
        return {
            "account_id": account_id,
            "contact_id": contact_id,
            "deleted": True,
            "state": result.get("newState"),
        }

    def _list_address_book_changes(self, params: dict, token: str) -> dict:
        out = self._changes(params, token, "AddressBook/changes", JMAP_CONTACTS)
        out.pop("_raw")
        return out

    def _copy_contact(self, params: dict, token: str) -> dict:
        from_account_id = _required(params, "from_account_id")
        contact_id = _required(params, "contact_id")
        book_ids = _as_list(_required(params, "address_book_ids"))
        account_id = self._account_id(params, token, JMAP_CONTACTS)
        args: dict[str, Any] = {
            "fromAccountId": from_account_id,
            "accountId": account_id,
            "create": {
                "copy1": {
                    "id": contact_id,
                    "addressBookIds": {b: True for b in book_ids},
                }
            },
            "onSuccessDestroyOriginal": bool(params.get("destroy_original", False)),
        }
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_CONTACTS],
            method_calls=[["ContactCard/copy", args, "c1"]],
        )
        result = _result_of(responses, "c1")
        created = _created(result, "copy1", "contact copy")
        if args["onSuccessDestroyOriginal"]:
            _check_original_destroyed(
                responses,
                "ContactCard/set",
                contact_id,
                f"contact copied as {created.get('id')}",
            )
        return {
            "account_id": account_id,
            "from_account_id": from_account_id,
            "contact_id": created.get("id"),
            "uid": created.get("uid"),
            "state": result.get("newState"),
        }

    # -- Shared JMAP plumbing -------------------------------------------------

    def _set(
        self,
        token: str,
        using: list[str],
        method: str,
        account_id: str,
        args: dict,
    ) -> dict:
        responses = self._client().call(
            token,
            using=using,
            method_calls=[[method, {"accountId": account_id, **args}, "c1"]],
        )
        return _result_of(responses, "c1")

    def _changes(self, params: dict, token: str, method: str, capability: str) -> dict:
        since_state = _required(params, "since_state")
        account_id = self._account_id(params, token, capability)
        args: dict[str, Any] = {"accountId": account_id, "sinceState": since_state}
        if params.get("max_changes"):
            args["maxChanges"] = int(params["max_changes"])
        responses = self._client().call(
            token,
            using=[JMAP_CORE, capability],
            method_calls=[[method, args, "c1"]],
        )
        result = _result_of(responses, "c1")
        return {
            "account_id": account_id,
            "old_state": result.get("oldState"),
            "new_state": result.get("newState"),
            "has_more_changes": result.get("hasMoreChanges"),
            "created": result.get("created") or [],
            "updated": result.get("updated") or [],
            "destroyed": result.get("destroyed") or [],
            "_raw": result,
        }

    # -- Helpers --------------------------------------------------------------

    def _submission_envelope(
        self,
        params: dict,
        token: str,
        account_id: str,
        identity_id: str,
        recipients: Callable[[], list[str]],
    ) -> Optional[dict]:
        """Return None to let JMAP derive the envelope, or a complete one.

        JMAP only accepts an envelope that names both the sender and every
        recipient, so a single override or a scheduled send fills in the rest
        from the identity and the message recipients.
        """
        send_at = params.get("send_at")
        if not (
            send_at or params.get("envelope_from") or params.get("envelope_rcpt_to")
        ):
            return None
        hold_until = _hold_until(send_at) if send_at else None
        mail_from: dict[str, Any] = {
            "email": params.get("envelope_from")
            or self._identity_email(account_id, token, identity_id)
        }
        if hold_until:
            mail_from["parameters"] = {"HOLDUNTIL": hold_until}
        rcpt_to = _as_list(params.get("envelope_rcpt_to")) or recipients()
        if not rcpt_to:
            raise ExecutionError(BAD_REQUEST, "submission has no recipients")
        return {
            "mailFrom": mail_from,
            "rcptTo": [{"email": addr} for addr in rcpt_to],
        }

    def _identity_email(self, account_id: str, token: str, identity_id: str) -> str:
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_SUBMISSION],
            method_calls=[
                [
                    "Identity/get",
                    {
                        "accountId": account_id,
                        "ids": [identity_id],
                        "properties": ["id", "email"],
                    },
                    "c1",
                ]
            ],
        )
        items = _result_of(responses, "c1").get("list") or []
        if not items or not items[0].get("email"):
            raise ExecutionError(NOT_FOUND, f"identity not found: {identity_id}")
        return items[0]["email"]

    def _draft_recipients(self, account_id: str, token: str, email_id: str) -> list:
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[
                [
                    "Email/get",
                    {
                        "accountId": account_id,
                        "ids": [email_id],
                        "properties": ["to", "cc", "bcc"],
                    },
                    "c1",
                ]
            ],
        )
        items = _result_of(responses, "c1").get("list") or []
        if not items:
            raise ExecutionError(NOT_FOUND, f"draft not found: {email_id}")
        return _recipient_emails(items[0])

    def _resolve_role_mailboxes(
        self, account_id: str, token: str, roles: tuple[str, ...]
    ) -> dict[str, str]:
        responses = self._client().call(
            token,
            using=[JMAP_CORE, JMAP_MAIL],
            method_calls=[
                [
                    "Mailbox/get",
                    {"accountId": account_id, "properties": ["id", "role"]},
                    "c1",
                ]
            ],
        )
        result = _result_of(responses, "c1")
        wanted = set(roles)
        out: dict[str, str] = {}
        for m in result.get("list") or []:
            role = m.get("role")
            if role in wanted and role not in out:
                out[role] = m["id"]
        return out


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _as_list(value: Any) -> list:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        return [value]
    return list(value)


def _clamp(value: Any, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _result_of(responses: list[list], client_id: str) -> dict:
    """Find the args dict in ``methodResponses`` for a given client id."""
    for _name, args, cid in responses:
        if cid == client_id:
            return args or {}
    raise ExecutionError(
        BAD_REQUEST, f"missing JMAP response for client id {client_id}"
    )


def _addresses(value: Any) -> Optional[list[dict]]:
    """Normalize a recipient input into JMAP's ``[{name, email}]`` shape.

    Accepts:
      - ``"a@b.com"`` -> ``[{name: None, email: "a@b.com"}]``
      - ``"a@b.com, c@d.com"`` -> two entries
      - ``[{"name": "A", "email": "a@b.com"}, ...]`` -> passthrough
    """
    if value is None:
        return None
    if isinstance(value, list):
        return [_one_address(v) for v in value]
    if isinstance(value, str):
        return [_one_address(s.strip()) for s in value.split(",") if s.strip()]
    raise ExecutionError(BAD_REQUEST, f"invalid recipient value: {value!r}")


def _one_address(v: Any) -> dict:
    if isinstance(v, dict):
        return {"name": v.get("name"), "email": v.get("email")}
    return {"name": None, "email": v}


def _recipient_emails(email: dict) -> list[str]:
    return [
        a["email"]
        for field in ("to", "cc", "bcc")
        for a in email.get(field) or []
        if a.get("email")
    ]


def _hold_until(send_at: Any) -> str:
    """Normalize ``send_at`` to the UTC RFC 3339 form HOLDUNTIL expects."""
    try:
        when = datetime.fromisoformat(str(send_at).replace("Z", "+00:00"))
    except ValueError as e:
        raise ExecutionError(
            BAD_REQUEST, "send_at must be an ISO-8601 date-time"
        ) from e
    if when.tzinfo is None:
        raise ExecutionError(BAD_REQUEST, "send_at must include a timezone")
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _build_email_filter(params: dict) -> Optional[dict]:
    """Construct an Email/query ``filter`` from flat list_emails params.

    JMAP filters are a recursive condition tree (FilterCondition vs FilterOperator).
    We accept either an explicit ``filter`` dict (passthrough — for advanced
    callers) or a flat set of common keys we AND together.
    """
    explicit = params.get("filter")
    if explicit:
        return explicit

    conditions: list[dict] = []
    if params.get("mailbox_id"):
        conditions.append({"inMailbox": params["mailbox_id"]})
    if params.get("not_in_mailbox_id"):
        conditions.append({"inMailboxOtherThan": [params["not_in_mailbox_id"]]})
    if params.get("from"):
        conditions.append({"from": params["from"]})
    if params.get("to"):
        conditions.append({"to": params["to"]})
    if params.get("subject"):
        conditions.append({"subject": params["subject"]})
    if params.get("text"):
        conditions.append({"text": params["text"]})
    if params.get("after"):
        conditions.append({"after": params["after"]})
    if params.get("before"):
        conditions.append({"before": params["before"]})
    if params.get("has_attachment") is not None:
        conditions.append({"hasAttachment": bool(params["has_attachment"])})
    if params.get("has_keyword"):
        conditions.append({"hasKeyword": params["has_keyword"]})
    if params.get("not_keyword"):
        conditions.append({"notKeyword": params["not_keyword"]})

    if not conditions:
        return None
    if len(conditions) == 1:
        return conditions[0]
    return {"operator": "AND", "conditions": conditions}


def _strip_email(email: dict, include_bodies: bool = False) -> dict:
    out: dict[str, Any] = {
        "id": email.get("id"),
        "thread_id": email.get("threadId"),
        "mailbox_ids": list((email.get("mailboxIds") or {}).keys()),
        "keywords": list((email.get("keywords") or {}).keys()),
        "from": email.get("from"),
        "to": email.get("to"),
        "cc": email.get("cc"),
        "bcc": email.get("bcc"),
        "reply_to": email.get("replyTo"),
        "subject": email.get("subject"),
        "received_at": email.get("receivedAt"),
        "sent_at": email.get("sentAt"),
        "has_attachment": email.get("hasAttachment"),
        "preview": email.get("preview"),
        "size": email.get("size"),
    }
    if include_bodies:
        out["headers"] = email.get("headers")
        out["html_body"] = email.get("htmlBody")
        out["text_body"] = email.get("textBody")
        out["body_values"] = email.get("bodyValues")
        out["attachments"] = email.get("attachments")
        out["in_reply_to"] = email.get("inReplyTo")
        out["references"] = email.get("references")
        out["message_id"] = email.get("messageId")
    return out


def _build_draft(params: dict, drafts_mailbox_id: str) -> dict:
    """Build an Email/set create object for a draft in ``drafts_mailbox_id``."""
    content_type = params.get("content_type", "text/plain")
    body_part_id = "body"
    body_value = {
        "value": params.get("body") or "",
        "isEncodingProblem": False,
        "isTruncated": False,
    }
    email_create: dict[str, Any] = {
        "mailboxIds": {drafts_mailbox_id: True},
        "keywords": {"$draft": True, "$seen": True},
        "from": _addresses(params.get("from")),
        "bodyValues": {body_part_id: body_value},
    }
    if params.get("to"):
        email_create["to"] = _addresses(params["to"])
    if params.get("subject") is not None:
        email_create["subject"] = params["subject"]
    body_part = {"partId": body_part_id, "type": content_type}
    if content_type == "text/html":
        email_create["htmlBody"] = [body_part]
    else:
        email_create["textBody"] = [body_part]
    if params.get("cc"):
        email_create["cc"] = _addresses(params["cc"])
    if params.get("bcc"):
        email_create["bcc"] = _addresses(params["bcc"])
    if params.get("reply_to"):
        email_create["replyTo"] = _addresses(params["reply_to"])
    if params.get("in_reply_to"):
        email_create["inReplyTo"] = _as_list(params["in_reply_to"])
    if params.get("references"):
        email_create["references"] = _as_list(params["references"])
    if params.get("attachments"):
        email_create["attachments"] = [
            _attachment_part(a) for a in params["attachments"]
        ]
    return email_create


def _attachment_part(att: Any) -> dict:
    if not isinstance(att, dict) or not att.get("blob_id"):
        raise ExecutionError(BAD_REQUEST, "each attachment needs a blob_id")
    return {
        "blobId": att["blob_id"],
        "type": att.get("type") or "application/octet-stream",
        "name": att.get("name"),
        "disposition": "attachment",
    }


def _expand_template(template: str, values: dict[str, str]) -> str:
    """Fill an RFC 6570 level-1 session URL template, escaping each value."""
    out = template
    for key, value in values.items():
        text = str(value)
        if text in ("", ".", ".."):
            raise ExecutionError(BAD_REQUEST, f"invalid {key}: {text!r}")
        out = out.replace("{" + key + "}", quote(text, safe=""))
    return out


def _pointer(segment: Any) -> str:
    """Escape one JSON Pointer segment for a JMAP patch path."""
    if not isinstance(segment, str) or not segment:
        raise ExecutionError(BAD_REQUEST, f"invalid patch key: {segment!r}")
    return segment.replace("~", "~0").replace("/", "~1")


def _set_error(err: dict) -> str:
    desc = err.get("description")
    return f"{err.get('type')}: {desc}" if desc else str(err.get("type"))


def _set_error_code(err: dict) -> str:
    return {"notFound": NOT_FOUND, "rateLimit": RATE_LIMITED}.get(
        err.get("type"), BAD_REQUEST
    )


def _created(result: dict, client_id: str, what: str) -> dict:
    err = (result.get("notCreated") or {}).get(client_id)
    if err:
        raise ExecutionError(
            _set_error_code(err), f"{what} rejected: {_set_error(err)}"
        )
    return (result.get("created") or {}).get(client_id) or {}


def _check_updated(result: dict, obj_id: str, what: str) -> None:
    err = (result.get("notUpdated") or {}).get(obj_id)
    if err:
        raise ExecutionError(
            _set_error_code(err), f"{what} rejected: {_set_error(err)}"
        )


def _check_destroyed(result: dict, obj_id: str, what: str) -> None:
    err = (result.get("notDestroyed") or {}).get(obj_id)
    if err:
        raise ExecutionError(
            _set_error_code(err), f"{what} rejected: {_set_error(err)}"
        )


def _check_original_destroyed(
    responses: list[list], method: str, obj_id: str, what: str
) -> None:
    """Check the implicit /set destroy a /copy runs with onSuccessDestroyOriginal.

    RFC 8620 section 5.4 adds it as a second response under the copy's call id.
    """
    for name, args, _cid in responses:
        if name == method:
            _check_destroyed(args or {}, obj_id, f"{what}, original delete")
            return


def _strip_mailbox(m: dict) -> dict:
    return {
        "id": m.get("id"),
        "name": m.get("name"),
        "parent_id": m.get("parentId"),
        "role": m.get("role"),
        "sort_order": m.get("sortOrder"),
        "total_emails": m.get("totalEmails"),
        "unread_emails": m.get("unreadEmails"),
        "total_threads": m.get("totalThreads"),
        "unread_threads": m.get("unreadThreads"),
        "my_rights": m.get("myRights"),
        "is_subscribed": m.get("isSubscribed"),
    }


def _strip_submission(s: dict) -> dict:
    return {
        "id": s.get("id"),
        "identity_id": s.get("identityId"),
        "email_id": s.get("emailId"),
        "thread_id": s.get("threadId"),
        "envelope": s.get("envelope"),
        "send_at": s.get("sendAt"),
        "undo_status": s.get("undoStatus"),
        "delivery_status": s.get("deliveryStatus"),
        "dsn_blob_ids": s.get("dsnBlobIds") or [],
        "mdn_blob_ids": s.get("mdnBlobIds") or [],
    }


def _strip_vacation(vr: dict) -> dict:
    return {
        "is_enabled": vr.get("isEnabled"),
        "from_date": vr.get("fromDate"),
        "to_date": vr.get("toDate"),
        "subject": vr.get("subject"),
        "text_body": vr.get("textBody"),
        "html_body": vr.get("htmlBody"),
    }


def _strip_masked_email(m: dict) -> dict:
    return {
        "id": m.get("id"),
        "email": m.get("email"),
        "state": m.get("state"),
        "for_domain": m.get("forDomain"),
        "description": m.get("description"),
        "url": m.get("url"),
        "created_by": m.get("createdBy"),
        "created_at": m.get("createdAt"),
        "last_message_at": m.get("lastMessageAt"),
    }


def _identity_fields(params: dict) -> dict:
    out: dict[str, Any] = {}
    if params.get("name") is not None:
        out["name"] = params["name"]
    if params.get("reply_to"):
        out["replyTo"] = _addresses(params["reply_to"])
    if params.get("bcc"):
        out["bcc"] = _addresses(params["bcc"])
    if params.get("text_signature") is not None:
        out["textSignature"] = params["text_signature"]
    if params.get("html_signature") is not None:
        out["htmlSignature"] = params["html_signature"]
    return out


def _address_book_fields(params: dict) -> dict:
    out: dict[str, Any] = {}
    if params.get("description") is not None:
        out["description"] = params["description"]
    if params.get("sort_order") is not None:
        out["sortOrder"] = int(params["sort_order"])
    if params.get("is_subscribed") is not None:
        out["isSubscribed"] = bool(params["is_subscribed"])
    return out


def _card_fields(params: dict) -> dict:
    """Map flat contact params to JSContact (RFC 9553) Card properties."""
    out: dict[str, Any] = {}
    components = []
    if params.get("given_name"):
        components.append({"kind": "given", "value": params["given_name"]})
    if params.get("surname"):
        components.append({"kind": "surname", "value": params["surname"]})
    if components or params.get("full_name"):
        name: dict[str, Any] = {}
        if components:
            name["components"] = components
        if params.get("full_name"):
            name["full"] = params["full_name"]
        out["name"] = name
    if params.get("emails") is not None:
        out["emails"] = {
            f"e{i}": {"address": addr}
            for i, addr in enumerate(_as_list(params["emails"]), 1)
        }
    if params.get("phones") is not None:
        out["phones"] = {
            f"p{i}": {"number": num}
            for i, num in enumerate(_as_list(params["phones"]), 1)
        }
    if params.get("organization"):
        out["organizations"] = {"o1": {"name": params["organization"]}}
    if params.get("title"):
        out["titles"] = {"t1": {"name": params["title"]}}
    if params.get("notes"):
        out["notes"] = {"n1": {"note": params["notes"]}}
    return out


def _strip_contact(card: dict) -> dict:
    name = card.get("name") or {}
    full = name.get("full")
    if not full:
        parts = [c.get("value") for c in name.get("components") or [] if c.get("value")]
        full = " ".join(parts) or None
    return {
        "id": card.get("id"),
        "uid": card.get("uid"),
        "kind": card.get("kind"),
        "address_book_ids": list((card.get("addressBookIds") or {}).keys()),
        "full_name": full,
        "emails": [e.get("address") for e in (card.get("emails") or {}).values()],
        "phones": [p.get("number") for p in (card.get("phones") or {}).values()],
        "organizations": [
            o.get("name") for o in (card.get("organizations") or {}).values()
        ],
        "card": card,
    }
