"""Tests for the Fastmail (JMAP) adapter.

Drives the adapter end-to-end by injecting a fake requests.Session into the
HTTPClient that JMAPClient uses. No network calls. Session discovery
(/.well-known/jmap) is served as the first FakeResponse for any test that
exercises a JMAP call; the adapter caches the session per access_token so
subsequent calls in the same test reuse it.
"""

import base64
from typing import Any

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from capabilities import CAPABILITIES
from adapter import (
    FASTMAIL_SESSION_URL,
    FastmailAdapter,
    _addresses,
    _build_email_filter,
    _strip_email,
)


# ---- Test plumbing ----------------------------------------------------------


API_URL = "https://api.fastmail.com/jmap/api/"
ACCOUNT_ID = "acc-1"
JMAP_SUBMISSION_URI = "urn:ietf:params:jmap:submission"


def _session_body() -> dict:
    return {
        "apiUrl": API_URL,
        "downloadUrl": "https://api.fastmail.com/jmap/download/{accountId}/{blobId}/{name}",
        "uploadUrl": "https://api.fastmail.com/jmap/upload/{accountId}/",
        "primaryAccounts": {
            "urn:ietf:params:jmap:mail": ACCOUNT_ID,
            "urn:ietf:params:jmap:submission": ACCOUNT_ID,
            "urn:ietf:params:jmap:vacationresponse": ACCOUNT_ID,
            "urn:ietf:params:jmap:contacts": ACCOUNT_ID,
            "https://www.fastmail.com/dev/maskedemail": ACCOUNT_ID,
        },
        "accounts": {
            ACCOUNT_ID: {
                "name": "Mads",
                "accountCapabilities": {
                    "urn:ietf:params:jmap:mail": {},
                    "urn:ietf:params:jmap:submission": {},
                },
            }
        },
        "state": "session-state-1",
    }


def _adapter_with(session) -> FastmailAdapter:
    adapter = FastmailAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "fmtkn"}
    base.update(overrides)
    return base


def _jmap_resp(method_responses: list[list]) -> FakeResponse:
    return FakeResponse(200, json_body={"methodResponses": method_responses})


# ---- module helpers --------------------------------------------------------


class TestAddresses:
    def test_string_single(self):
        assert _addresses("a@b.com") == [{"name": None, "email": "a@b.com"}]

    def test_string_comma_split(self):
        out = _addresses("a@b.com, c@d.com")
        assert out == [
            {"name": None, "email": "a@b.com"},
            {"name": None, "email": "c@d.com"},
        ]

    def test_list_of_dicts(self):
        out = _addresses([{"name": "Alice", "email": "a@b.com"}])
        assert out == [{"name": "Alice", "email": "a@b.com"}]

    def test_none(self):
        assert _addresses(None) is None

    def test_bad_value(self):
        with pytest.raises(ExecutionError) as exc:
            _addresses(42)
        assert exc.value.code == BAD_REQUEST


class TestBuildFilter:
    def test_empty(self):
        assert _build_email_filter({}) is None

    def test_single_condition(self):
        assert _build_email_filter({"text": "invoice"}) == {"text": "invoice"}

    def test_multiple_anded(self):
        out = _build_email_filter(
            {"mailbox_id": "MB1", "text": "x", "has_attachment": True}
        )
        assert out["operator"] == "AND"
        assert {"inMailbox": "MB1"} in out["conditions"]
        assert {"text": "x"} in out["conditions"]
        assert {"hasAttachment": True} in out["conditions"]

    def test_explicit_filter_passthrough(self):
        explicit = {"operator": "OR", "conditions": [{"text": "a"}, {"text": "b"}]}
        assert _build_email_filter({"filter": explicit, "text": "ignored"}) is explicit


class TestStripEmail:
    def test_basic_no_bodies(self):
        raw: dict[str, Any] = {
            "id": "E1",
            "threadId": "T1",
            "mailboxIds": {"MB1": True, "MB2": True},
            "keywords": {"$seen": True},
            "from": [{"name": "A", "email": "a@b.com"}],
            "subject": "hi",
            "receivedAt": "2026-01-01T00:00:00Z",
            "hasAttachment": False,
        }
        out = _strip_email(raw)
        assert out["id"] == "E1"
        assert sorted(out["mailbox_ids"]) == ["MB1", "MB2"]
        assert out["keywords"] == ["$seen"]
        assert "html_body" not in out

    def test_with_bodies(self):
        raw = {
            "id": "E1",
            "textBody": [{"partId": "1", "type": "text/plain"}],
            "bodyValues": {"1": {"value": "hello"}},
        }
        out = _strip_email(raw, include_bodies=True)
        assert out["text_body"] == [{"partId": "1", "type": "text/plain"}]
        assert out["body_values"]["1"]["value"] == "hello"


# ---- JMAPClient session caching --------------------------------------------


class TestSessionCache:
    def test_session_fetched_once_per_token(self):
        # Two API calls — session should be fetched only once.
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [["Mailbox/get", {"accountId": ACCOUNT_ID, "list": []}, "c1"]]
                ),
                _jmap_resp(
                    [["Mailbox/get", {"accountId": ACCOUNT_ID, "list": []}, "c1"]]
                ),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("fastmail.list_mailboxes", {}, _credentials())
        adapter.execute("fastmail.list_mailboxes", {}, _credentials())
        # 3 total requests: 1 session + 2 JMAP POSTs (no second session fetch).
        assert session.request.call_count == 3
        first_url = session.request.call_args_list[0].args[1]
        assert first_url == FASTMAIL_SESSION_URL


class TestVerify:
    def test_success_makes_one_jmap_call_per_verify(self):
        mailbox_get = [["Mailbox/get", {"accountId": ACCOUNT_ID, "list": []}, "c1"]]
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(mailbox_get),
                _jmap_resp(mailbox_get),
            ]
        )
        adapter = _adapter_with(session)
        first = adapter.verify(_credentials())
        assert first["verified"] is True
        assert first["verified_capability_id"] == "fastmail.list_mailboxes"
        assert session.request.call_count == 2

        second = adapter.verify(_credentials())
        assert second["verified"] is True
        assert session.request.call_count == 3
        call = session.request.call_args
        assert call.args[:2] == ("POST", API_URL)
        assert call.kwargs["json"]["methodCalls"][0][0] == "Mailbox/get"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "fastmail.list_mailboxes"
        )
        assert not cap.get("destructive")


class TestJMAPClientErrors:
    def test_jmap_error_response_raises(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp([["error", {"type": "invalidArguments"}, "c1"]]),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fastmail.list_mailboxes", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- credentials handling --------------------------------------------------


class TestCredentials:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fastmail.list_mailboxes", {}, {})
        assert exc.value.code == BAD_REQUEST


# ---- list_mailboxes ---------------------------------------------------------


class TestListMailboxes:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Mailbox/get",
                            {
                                "accountId": ACCOUNT_ID,
                                "state": "mb-state-1",
                                "list": [
                                    {
                                        "id": "MB1",
                                        "name": "Inbox",
                                        "role": "inbox",
                                        "totalEmails": 42,
                                    },
                                    {
                                        "id": "MB2",
                                        "name": "Trash",
                                        "role": "trash",
                                    },
                                ],
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("fastmail.list_mailboxes", {}, _credentials())
        assert result["account_id"] == ACCOUNT_ID
        assert result["state"] == "mb-state-1"
        names = [m["name"] for m in result["mailboxes"]]
        assert "Inbox" in names and "Trash" in names

        # Verify the JMAP POST envelope.
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["using"] == [
            "urn:ietf:params:jmap:core",
            "urn:ietf:params:jmap:mail",
        ]
        assert body["methodCalls"][0][0] == "Mailbox/get"
        assert body["methodCalls"][0][1]["accountId"] == ACCOUNT_ID

    def test_explicit_account_id(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp([["Mailbox/get", {"accountId": "other", "list": []}, "c1"]]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "fastmail.list_mailboxes", {"account_id": "other"}, _credentials()
        )
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["methodCalls"][0][1]["accountId"] == "other"


# ---- list_emails -----------------------------------------------------------


class TestListEmails:
    def test_back_reference_envelope(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Email/query",
                            {
                                "accountId": ACCOUNT_ID,
                                "ids": ["E1", "E2"],
                                "queryState": "qs1",
                                "position": 0,
                                "total": 2,
                            },
                            "c1",
                        ],
                        [
                            "Email/get",
                            {
                                "accountId": ACCOUNT_ID,
                                "state": "es1",
                                "list": [
                                    {
                                        "id": "E1",
                                        "threadId": "T1",
                                        "subject": "Hi",
                                        "from": [{"email": "a@b.com"}],
                                        "mailboxIds": {"MB1": True},
                                    },
                                    {
                                        "id": "E2",
                                        "threadId": "T2",
                                        "subject": "Bye",
                                        "mailboxIds": {"MB1": True},
                                    },
                                ],
                            },
                            "c2",
                        ],
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.list_emails",
            {"mailbox_id": "MB1", "limit": 10, "text": "hi"},
            _credentials(),
        )
        assert result["ids"] == ["E1", "E2"]
        assert len(result["emails"]) == 2
        assert result["emails"][0]["subject"] == "Hi"

        body = session.request.call_args_list[1].kwargs["json"]
        calls = body["methodCalls"]
        assert calls[0][0] == "Email/query"
        # Filter compiled into AND of mailbox + text.
        flt = calls[0][1]["filter"]
        assert flt["operator"] == "AND"
        assert {"inMailbox": "MB1"} in flt["conditions"]
        assert {"text": "hi"} in flt["conditions"]
        # Back-reference from Email/get -> Email/query.
        get_args = calls[1][1]
        assert get_args["#ids"] == {
            "resultOf": "c1",
            "name": "Email/query",
            "path": "/ids",
        }


# ---- get_email -------------------------------------------------------------


class TestGetEmail:
    def test_returns_full_email(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Email/get",
                            {
                                "accountId": ACCOUNT_ID,
                                "state": "es1",
                                "list": [
                                    {
                                        "id": "E1",
                                        "subject": "Hi",
                                        "textBody": [
                                            {"partId": "1", "type": "text/plain"}
                                        ],
                                        "bodyValues": {"1": {"value": "hello"}},
                                    }
                                ],
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.get_email", {"email_id": "E1"}, _credentials()
        )
        assert result["email"]["id"] == "E1"
        assert result["email"]["body_values"]["1"]["value"] == "hello"
        args = session.request.call_args_list[1].kwargs["json"]["methodCalls"][0][1]
        assert args["fetchTextBodyValues"] is True
        assert args["fetchHTMLBodyValues"] is True

    def test_not_found(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [["Email/get", {"accountId": ACCOUNT_ID, "list": []}, "c1"]]
                ),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fastmail.get_email", {"email_id": "missing"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fastmail.get_email", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- send_email ------------------------------------------------------------


class TestSendEmail:
    def _success_session(self) -> Any:
        return fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                # Role resolution: Mailbox/get -> sent + drafts.
                _jmap_resp(
                    [
                        [
                            "Mailbox/get",
                            {
                                "accountId": ACCOUNT_ID,
                                "list": [
                                    {"id": "MB-SENT", "role": "sent"},
                                    {"id": "MB-DRAFTS", "role": "drafts"},
                                    {"id": "MB-INBOX", "role": "inbox"},
                                ],
                            },
                            "c1",
                        ]
                    ]
                ),
                # The composite send envelope.
                _jmap_resp(
                    [
                        [
                            "Email/set",
                            {
                                "accountId": ACCOUNT_ID,
                                "created": {
                                    "draft1": {
                                        "id": "NEW-EMAIL",
                                        "threadId": "NEW-THREAD",
                                        "blobId": "BLOB1",
                                    }
                                },
                            },
                            "c1",
                        ],
                        [
                            "EmailSubmission/set",
                            {
                                "accountId": ACCOUNT_ID,
                                "created": {
                                    "sub1": {
                                        "id": "SUB1",
                                        "sendAt": "2026-01-01T00:00:00Z",
                                    }
                                },
                            },
                            "c2",
                        ],
                    ]
                ),
            ]
        )

    def test_minimal(self):
        session = self._success_session()
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.send_email",
            {
                "to": "alice@example.com",
                "subject": "hi",
                "body": "hello",
                "identity_id": "ID1",
            },
            _credentials(),
        )
        assert result == {
            "account_id": ACCOUNT_ID,
            "email_id": "NEW-EMAIL",
            "thread_id": "NEW-THREAD",
            "blob_id": "BLOB1",
            "submission_id": "SUB1",
            "send_at": "2026-01-01T00:00:00Z",
        }
        # The second JMAP POST should carry the composite Email/set +
        # EmailSubmission/set with the right capabilities + back-reference.
        send_body = session.request.call_args_list[2].kwargs["json"]
        assert "urn:ietf:params:jmap:submission" in send_body["using"]
        email_set, sub_set = send_body["methodCalls"]
        assert email_set[0] == "Email/set"
        email_create = email_set[1]["create"]["draft1"]
        assert email_create["mailboxIds"] == {"MB-DRAFTS": True}
        assert email_create["to"] == [{"name": None, "email": "alice@example.com"}]
        assert email_create["textBody"][0]["partId"] == "body"

        assert sub_set[0] == "EmailSubmission/set"
        sub_create = sub_set[1]["create"]["sub1"]
        assert sub_create["identityId"] == "ID1"
        # Back-reference into the just-created draft.
        assert sub_create["emailId"] == "#draft1"
        # onSuccessUpdateEmail keyed on the submission back-reference.
        on_success = sub_set[1]["onSuccessUpdateEmail"]["#sub1"]
        assert on_success["mailboxIds/MB-DRAFTS"] is None
        assert on_success["mailboxIds/MB-SENT"] is True
        assert on_success["keywords/$draft"] is None

    def test_html(self):
        session = self._success_session()
        adapter = _adapter_with(session)
        adapter.execute(
            "fastmail.send_email",
            {
                "to": "alice@example.com",
                "subject": "hi",
                "body": "<b>hi</b>",
                "content_type": "text/html",
                "identity_id": "ID1",
            },
            _credentials(),
        )
        send_body = session.request.call_args_list[2].kwargs["json"]
        email_create = send_body["methodCalls"][0][1]["create"]["draft1"]
        assert email_create["htmlBody"][0]["type"] == "text/html"
        assert "textBody" not in email_create

    def test_missing_identity_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fastmail.send_email",
                {"to": "a@b.com", "subject": "s", "body": "b"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_when_no_sent_mailbox(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Mailbox/get",
                            {
                                "accountId": ACCOUNT_ID,
                                "list": [
                                    {"id": "MB-INBOX", "role": "inbox"},
                                ],
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fastmail.send_email",
                {
                    "to": "a@b.com",
                    "subject": "s",
                    "body": "b",
                    "identity_id": "ID1",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- move_email ------------------------------------------------------------


class TestMoveEmail:
    def test_move(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Email/set",
                            {
                                "accountId": ACCOUNT_ID,
                                "newState": "es2",
                                "updated": {"E1": None},
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.move_email",
            {"email_id": "E1", "mailbox_ids": ["MB2"]},
            _credentials(),
        )
        assert result["mailbox_ids"] == ["MB2"]
        update = session.request.call_args_list[1].kwargs["json"]["methodCalls"][0][1][
            "update"
        ]
        assert update == {"E1": {"mailboxIds": {"MB2": True}}}

    def test_rejected(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Email/set",
                            {
                                "accountId": ACCOUNT_ID,
                                "notUpdated": {"E1": {"type": "invalidProperties"}},
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fastmail.move_email",
                {"email_id": "E1", "mailbox_ids": ["MB2"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- trash_email -----------------------------------------------------------


class TestTrashEmail:
    def test_resolves_trash_role(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                # Mailbox/get for role resolution.
                _jmap_resp(
                    [
                        [
                            "Mailbox/get",
                            {
                                "accountId": ACCOUNT_ID,
                                "list": [
                                    {"id": "MB-INBOX", "role": "inbox"},
                                    {"id": "MB-TRASH", "role": "trash"},
                                ],
                            },
                            "c1",
                        ]
                    ]
                ),
                # The Email/set move.
                _jmap_resp(
                    [
                        [
                            "Email/set",
                            {
                                "accountId": ACCOUNT_ID,
                                "newState": "es3",
                                "updated": {"E1": None},
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.trash_email", {"email_id": "E1"}, _credentials()
        )
        assert result["mailbox_ids"] == ["MB-TRASH"]


# ---- list_identities -------------------------------------------------------


class TestListIdentities:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Identity/get",
                            {
                                "accountId": ACCOUNT_ID,
                                "state": "id1",
                                "list": [
                                    {
                                        "id": "ID1",
                                        "name": "Mads",
                                        "email": "mads@example.com",
                                    }
                                ],
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("fastmail.list_identities", {}, _credentials())
        assert result["identities"][0]["email"] == "mads@example.com"


# ---- list_changes ----------------------------------------------------------


class TestListChanges:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Email/changes",
                            {
                                "accountId": ACCOUNT_ID,
                                "oldState": "s1",
                                "newState": "s2",
                                "hasMoreChanges": False,
                                "created": ["E10"],
                                "updated": ["E1"],
                                "destroyed": [],
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.list_changes", {"since_state": "s1"}, _credentials()
        )
        assert result["created"] == ["E10"]
        assert result["new_state"] == "s2"

    def test_missing_since_state(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fastmail.list_changes", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- search ----------------------------------------------------------------


class TestSearch:
    def test_text_filter(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Email/query",
                            {"accountId": ACCOUNT_ID, "ids": ["E1"], "position": 0},
                            "c1",
                        ],
                        [
                            "Email/get",
                            {"accountId": ACCOUNT_ID, "list": []},
                            "c2",
                        ],
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("fastmail.search", {"text": "invoice"}, _credentials())
        body = session.request.call_args_list[1].kwargs["json"]
        flt = body["methodCalls"][0][1]["filter"]
        assert flt == {"text": "invoice"}


# ---- flag_email ------------------------------------------------------------


class TestFlagEmail:
    def test_set_flagged(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                _jmap_resp(
                    [
                        [
                            "Email/set",
                            {
                                "accountId": ACCOUNT_ID,
                                "newState": "es4",
                                "updated": {"E1": None},
                            },
                            "c1",
                        ]
                    ]
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.flag_email",
            {"email_id": "E1", "flagged": True, "seen": False},
            _credentials(),
        )
        assert result["email_id"] == "E1"
        update = session.request.call_args_list[1].kwargs["json"]["methodCalls"][0][1][
            "update"
        ]
        assert update["E1"]["keywords/$flagged"] is True
        assert update["E1"]["keywords/$seen"] is None

    def test_requires_a_flag(self):
        # Session not even consumed since we bail on validation.
        adapter = _adapter_with(
            fake_session([FakeResponse(200, json_body=_session_body())])
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fastmail.flag_email", {"email_id": "E1"}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- dispatch --------------------------------------------------------------


class TestDispatch:
    def test_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fastmail.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


def test_capabilities_module_loads():
    """Capabilities that change state are annotated write or destructive."""
    import json

    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("fastmail.") for i in ids)

    expected_destructive = {
        "fastmail.send_email",
        "fastmail.move_email",
        "fastmail.trash_email",
        "fastmail.flag_email",
        "fastmail.upload_blob",
        "fastmail.create_mailbox",
        "fastmail.update_mailbox",
        "fastmail.create_draft",
        "fastmail.update_keywords",
        "fastmail.update_email_mailboxes",
        "fastmail.delete_email",
        "fastmail.copy_email",
        "fastmail.import_email",
        "fastmail.create_identity",
        "fastmail.update_identity",
        "fastmail.send_draft",
        "fastmail.cancel_submission",
        "fastmail.delete_submission",
        "fastmail.update_vacation_response",
        "fastmail.create_masked_email",
        "fastmail.update_masked_email",
        "fastmail.create_address_book",
        "fastmail.update_address_book",
        "fastmail.create_contact",
        "fastmail.update_contact",
        "fastmail.delete_contact",
        "fastmail.copy_blob",
        "fastmail.copy_contact",
    }
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        if cid in expected_destructive:
            assert cap["effect"] in ("write", "destructive"), cid
        else:
            assert cap["effect"] == "read", cid
            assert cap.get("destructive") is not True
    json.dumps(CAPABILITIES)


# ---- shared helpers for the extended surface -------------------------------


def _run(method_responses: list[list[list]], capability: str, params: dict):
    session = fake_session(
        [FakeResponse(200, json_body=_session_body())]
        + [_jmap_resp(r) for r in method_responses]
    )
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    return result, session


def _call(session, index: int = 1) -> dict:
    return session.request.call_args_list[index].kwargs["json"]


def _first_call(session, index: int = 1) -> list:
    return _call(session, index)["methodCalls"][0]


def _roles(*pairs) -> list[list]:
    return [
        [
            "Mailbox/get",
            {
                "accountId": ACCOUNT_ID,
                "list": [{"id": i, "role": r} for i, r in pairs],
            },
            "c1",
        ]
    ]


# ---- session and blobs ------------------------------------------------------


class TestGetSession:
    def test_shapes_accounts(self):
        session = fake_session([FakeResponse(200, json_body=_session_body())])
        adapter = _adapter_with(session)
        result = adapter.execute("fastmail.get_session", {}, _credentials())
        assert result["state"] == "session-state-1"
        assert result["accounts"][0]["id"] == ACCOUNT_ID
        assert "urn:ietf:params:jmap:mail" in result["accounts"][0]["capabilities"]
        assert session.request.call_args_list[0].args[1] == FASTMAIL_SESSION_URL

    def test_schema_has_no_account_id(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "fastmail.get_session"
        )
        assert cap["parameter_schema"]["properties"] == {}


class TestUploadBlob:
    def test_posts_raw_bytes_to_upload_url(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                FakeResponse(
                    201,
                    json_body={
                        "accountId": ACCOUNT_ID,
                        "blobId": "B1",
                        "type": "text/plain",
                        "size": 5,
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.upload_blob",
            {
                "content_base64": base64.b64encode(b"hello").decode(),
                "content_type": "text/plain",
            },
            _credentials(),
        )
        assert result["blob_id"] == "B1"
        call = session.request.call_args_list[1]
        assert call.args[0] == "POST"
        assert call.args[1] == f"https://api.fastmail.com/jmap/upload/{ACCOUNT_ID}/"
        assert call.kwargs["data"] == b"hello"
        assert call.kwargs["headers"]["Content-Type"] == "text/plain"

    def test_rejects_bad_base64(self):
        adapter = _adapter_with(
            fake_session([FakeResponse(200, json_body=_session_body())])
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fastmail.upload_blob", {"content_base64": "!!!"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestDownloadBlob:
    def test_escapes_template_and_returns_base64(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                FakeResponse(
                    200, content=b"PDFDATA", headers={"Content-Type": "application/pdf"}
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fastmail.download_blob",
            {"blob_id": "B/1", "name": "a b.pdf"},
            _credentials(),
        )
        url = session.request.call_args_list[1].args[1]
        assert (
            url
            == f"https://api.fastmail.com/jmap/download/{ACCOUNT_ID}/B%2F1/a%20b.pdf"
        )
        assert result["content_base64"] == base64.b64encode(b"PDFDATA").decode()
        assert result["type"] == "application/pdf"
        assert result["size"] == 7

    @pytest.mark.parametrize(
        "params",
        [
            {"blob_id": "..", "name": "x"},
            {"blob_id": "B1", "name": ".."},
            {"blob_id": "B1", "account_id": ".."},
        ],
    )
    def test_dot_segments_are_rejected(self, params):
        session = fake_session([FakeResponse(200, json_body=_session_body())])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fastmail.download_blob", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 1

    def test_over_max_bytes(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_session_body()),
                FakeResponse(200, content=b"x" * 20),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fastmail.download_blob",
                {"blob_id": "B1", "max_bytes": 10},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- mailboxes -------------------------------------------------------------


class TestQueryMailboxes:
    def test_filter_and_back_reference(self):
        result, session = _run(
            [
                [
                    ["Mailbox/query", {"ids": ["MB1"], "queryState": "q1"}, "c1"],
                    [
                        "Mailbox/get",
                        {
                            "state": "s1",
                            "list": [
                                {"id": "MB1", "name": "Archive", "role": "archive"}
                            ],
                        },
                        "c2",
                    ],
                ]
            ],
            "fastmail.query_mailboxes",
            {"role": "archive", "top_level_only": True},
        )
        calls = _call(session)["methodCalls"]
        assert calls[0][0] == "Mailbox/query"
        assert calls[0][1]["filter"] == {"parentId": None, "role": "archive"}
        assert calls[1][1]["#ids"]["resultOf"] == "c1"
        assert result["mailboxes"][0]["name"] == "Archive"


class TestMailboxChanges:
    def test_changes(self):
        result, session = _run(
            [
                [
                    [
                        "Mailbox/changes",
                        {
                            "oldState": "s1",
                            "newState": "s2",
                            "created": ["MB9"],
                            "updatedProperties": ["totalEmails"],
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.list_mailbox_changes",
            {"since_state": "s1", "max_changes": 10},
        )
        name, args, _ = _first_call(session)
        assert name == "Mailbox/changes"
        assert args["sinceState"] == "s1" and args["maxChanges"] == 10
        assert result["created"] == ["MB9"]
        assert result["updated_properties"] == ["totalEmails"]
        assert "_raw" not in result


class TestMailboxCrud:
    def test_create(self):
        result, session = _run(
            [
                [
                    [
                        "Mailbox/set",
                        {"newState": "s2", "created": {"new": {"id": "MB5"}}},
                        "c1",
                    ]
                ]
            ],
            "fastmail.create_mailbox",
            {"name": "Receipts", "parent_id": "MB1"},
        )
        name, args, _ = _first_call(session)
        assert name == "Mailbox/set"
        assert args["create"] == {"new": {"name": "Receipts", "parentId": "MB1"}}
        assert result["mailbox_id"] == "MB5"

    def test_create_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [
                    [
                        [
                            "Mailbox/set",
                            {
                                "notCreated": {
                                    "new": {
                                        "type": "invalidProperties",
                                        "description": "dup",
                                    }
                                }
                            },
                            "c1",
                        ]
                    ]
                ],
                "fastmail.create_mailbox",
                {"name": "Inbox"},
            )
        assert exc.value.code == BAD_REQUEST
        assert "dup" in str(exc.value)

    def test_update_move_to_top(self):
        _, session = _run(
            [[["Mailbox/set", {"updated": {"MB5": None}}, "c1"]]],
            "fastmail.update_mailbox",
            {"mailbox_id": "MB5", "name": "Bills", "move_to_top_level": True},
        )
        args = _first_call(session)[1]
        assert args["update"] == {"MB5": {"name": "Bills", "parentId": None}}

    def test_update_requires_field(self):
        adapter = _adapter_with(
            fake_session([FakeResponse(200, json_body=_session_body())])
        )
        with pytest.raises(ExecutionError):
            adapter.execute(
                "fastmail.update_mailbox", {"mailbox_id": "MB5"}, _credentials()
            )


# ---- threads ----------------------------------------------------------------


class TestThreads:
    def test_get_thread_with_emails(self):
        result, session = _run(
            [
                [
                    [
                        "Thread/get",
                        {
                            "state": "t1",
                            "list": [{"id": "T1", "emailIds": ["E1", "E2"]}],
                        },
                        "c1",
                    ],
                    ["Email/get", {"list": [{"id": "E1"}, {"id": "E2"}]}, "c2"],
                ]
            ],
            "fastmail.get_thread",
            {"thread_id": "T1"},
        )
        calls = _call(session)["methodCalls"]
        assert calls[0][1]["ids"] == ["T1"]
        assert calls[1][1]["#ids"]["path"] == "/list/*/emailIds"
        assert result["email_ids"] == ["E1", "E2"]
        assert [e["id"] for e in result["emails"]] == ["E1", "E2"]

    def test_get_thread_not_found(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [[["Thread/get", {"list": [], "notFound": ["T1"]}, "c1"]]],
                "fastmail.get_thread",
                {"thread_id": "T1", "include_emails": False},
            )
        assert exc.value.code == NOT_FOUND

    def test_thread_changes(self):
        result, session = _run(
            [[["Thread/changes", {"newState": "t2", "updated": ["T1"]}, "c1"]]],
            "fastmail.list_thread_changes",
            {"since_state": "t1"},
        )
        assert _first_call(session)[0] == "Thread/changes"
        assert result["updated"] == ["T1"]


# ---- emails -----------------------------------------------------------------


class TestEmailQueryChanges:
    def test_query_changes(self):
        result, session = _run(
            [
                [
                    [
                        "Email/queryChanges",
                        {
                            "oldQueryState": "q1",
                            "newQueryState": "q2",
                            "removed": ["E1"],
                            "added": [{"id": "E9", "index": 0}],
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.list_email_query_changes",
            {"since_query_state": "q1", "mailbox_id": "MB1", "up_to_id": "E3"},
        )
        name, args, _ = _first_call(session)
        assert name == "Email/queryChanges"
        assert args["sinceQueryState"] == "q1"
        assert args["filter"] == {"inMailbox": "MB1"}
        assert args["upToId"] == "E3"
        assert result["added"] == [{"id": "E9", "index": 0}]


class TestSearchSnippets:
    def test_snippets(self):
        result, session = _run(
            [
                [
                    [
                        "SearchSnippet/get",
                        {
                            "list": [
                                {
                                    "emailId": "E1",
                                    "subject": "<mark>inv</mark>",
                                    "preview": "p",
                                }
                            ],
                            "notFound": [],
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.get_search_snippets",
            {"email_ids": ["E1"], "text": "inv"},
        )
        args = _first_call(session)[1]
        assert args["emailIds"] == ["E1"]
        assert args["filter"] == {"text": "inv"}
        assert result["snippets"][0]["subject"] == "<mark>inv</mark>"


class TestCreateDraft:
    def test_resolves_drafts_and_attaches(self):
        result, session = _run(
            [
                _roles(("MB-DRAFTS", "drafts")),
                [
                    [
                        "Email/set",
                        {
                            "newState": "e2",
                            "created": {"draft1": {"id": "D1", "threadId": "T1"}},
                        },
                        "c1",
                    ]
                ],
            ],
            "fastmail.create_draft",
            {
                "to": "a@b.com",
                "subject": "Hi",
                "body": "Hello",
                "attachments": [
                    {"blob_id": "B1", "name": "x.pdf", "type": "application/pdf"}
                ],
            },
        )
        name, args, _ = _first_call(session, 2)
        assert name == "Email/set"
        draft = args["create"]["draft1"]
        assert draft["mailboxIds"] == {"MB-DRAFTS": True}
        assert draft["keywords"]["$draft"] is True
        assert draft["to"] == [{"name": None, "email": "a@b.com"}]
        assert draft["attachments"][0]["blobId"] == "B1"
        assert result["email_id"] == "D1"

    def test_attachment_needs_blob_id(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [_roles(("MB-DRAFTS", "drafts"))],
                "fastmail.create_draft",
                {"subject": "x", "attachments": [{"name": "x"}]},
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdateKeywords:
    def test_patch_paths_are_escaped(self):
        _, session = _run(
            [[["Email/set", {"updated": {"E1": None}}, "c1"]]],
            "fastmail.update_keywords",
            {
                "email_id": "E1",
                "add_keywords": ["$flagged", "a/b"],
                "remove_keywords": ["$seen"],
            },
        )
        update = _first_call(session)[1]["update"]["E1"]
        assert update == {
            "keywords/$flagged": True,
            "keywords/a~1b": True,
            "keywords/$seen": None,
        }

    def test_string_keyword_is_one_entry(self):
        _, session = _run(
            [[["Email/set", {"updated": {"E1": None}}, "c1"]]],
            "fastmail.update_keywords",
            {"email_id": "E1", "add_keywords": "$flagged"},
        )
        assert _first_call(session)[1]["update"]["E1"] == {"keywords/$flagged": True}

    def test_requires_change(self):
        adapter = _adapter_with(
            fake_session([FakeResponse(200, json_body=_session_body())])
        )
        with pytest.raises(ExecutionError):
            adapter.execute(
                "fastmail.update_keywords", {"email_id": "E1"}, _credentials()
            )


class TestUpdateEmailMailboxes:
    def test_add_and_remove(self):
        _, session = _run(
            [[["Email/set", {"updated": {"E1": None}}, "c1"]]],
            "fastmail.update_email_mailboxes",
            {
                "email_id": "E1",
                "add_mailbox_ids": ["MB2"],
                "remove_mailbox_ids": ["MB1"],
            },
        )
        update = _first_call(session)[1]["update"]["E1"]
        assert update == {"mailboxIds/MB2": True, "mailboxIds/MB1": None}


class TestDeleteEmail:
    def test_destroy(self):
        result, session = _run(
            [[["Email/set", {"destroyed": ["E1"], "newState": "e3"}, "c1"]]],
            "fastmail.delete_email",
            {"email_id": "E1"},
        )
        assert _first_call(session)[1]["destroy"] == ["E1"]
        assert result["deleted"] is True


class TestCopyEmail:
    def test_copy(self):
        result, session = _run(
            [
                [
                    [
                        "Email/copy",
                        {"created": {"copy1": {"id": "E77", "threadId": "T7"}}},
                        "c1",
                    ]
                ]
            ],
            "fastmail.copy_email",
            {
                "from_account_id": "acc-2",
                "email_id": "E1",
                "mailbox_ids": ["MB1"],
                "keywords": ["$seen"],
            },
        )
        name, args, _ = _first_call(session)
        assert name == "Email/copy"
        assert args["fromAccountId"] == "acc-2"
        assert args["accountId"] == ACCOUNT_ID
        assert args["create"]["copy1"] == {
            "id": "E1",
            "mailboxIds": {"MB1": True},
            "keywords": {"$seen": True},
        }
        assert result["email_id"] == "E77"

    def test_destroy_original(self):
        result, session = _run(
            [
                [
                    ["Email/copy", {"created": {"copy1": {"id": "E77"}}}, "c1"],
                    ["Email/set", {"destroyed": ["E1"]}, "c1"],
                ]
            ],
            "fastmail.copy_email",
            {
                "from_account_id": "acc-2",
                "email_id": "E1",
                "mailbox_ids": "MB1",
                "destroy_original": True,
            },
        )
        args = _first_call(session)[1]
        assert args["onSuccessDestroyOriginal"] is True
        assert args["create"]["copy1"]["mailboxIds"] == {"MB1": True}
        assert result["email_id"] == "E77"

    def test_original_not_destroyed(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [
                    [
                        ["Email/copy", {"created": {"copy1": {"id": "E77"}}}, "c1"],
                        [
                            "Email/set",
                            {"notDestroyed": {"E1": {"type": "forbidden"}}},
                            "c1",
                        ],
                    ]
                ],
                "fastmail.copy_email",
                {
                    "from_account_id": "acc-2",
                    "email_id": "E1",
                    "mailbox_ids": ["MB1"],
                    "destroy_original": True,
                },
            )
        assert exc.value.code == BAD_REQUEST
        assert "E77" in str(exc.value)
        assert "forbidden" in str(exc.value)


class TestImportEmail:
    def test_import(self):
        result, session = _run(
            [
                [
                    [
                        "Email/import",
                        {"created": {"imp1": {"id": "E5", "size": 100}}},
                        "c1",
                    ]
                ]
            ],
            "fastmail.import_email",
            {
                "blob_id": "B1",
                "mailbox_ids": "MB1",
                "received_at": "2026-01-01T00:00:00Z",
            },
        )
        args = _first_call(session)[1]
        assert args["emails"]["imp1"]["blobId"] == "B1"
        assert args["emails"]["imp1"]["mailboxIds"] == {"MB1": True}
        assert args["emails"]["imp1"]["receivedAt"] == "2026-01-01T00:00:00Z"
        assert result["email_id"] == "E5"


class TestParseEmail:
    def test_parsed(self):
        result, session = _run(
            [[["Email/parse", {"parsed": {"B1": {"subject": "Fwd"}}}, "c1"]]],
            "fastmail.parse_email",
            {"blob_id": "B1"},
        )
        args = _first_call(session)[1]
        assert args["blobIds"] == ["B1"]
        assert args["fetchTextBodyValues"] is True
        assert result["email"]["subject"] == "Fwd"

    def test_not_parsable(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [[["Email/parse", {"notParsable": ["B1"]}, "c1"]]],
                "fastmail.parse_email",
                {"blob_id": "B1"},
            )
        assert exc.value.code == BAD_REQUEST


# ---- identities -------------------------------------------------------------


class TestIdentityCrud:
    def test_changes(self):
        result, session = _run(
            [[["Identity/changes", {"newState": "i2", "created": ["ID2"]}, "c1"]]],
            "fastmail.list_identity_changes",
            {"since_state": "i1"},
        )
        body = _call(session)
        assert body["using"] == [
            "urn:ietf:params:jmap:core",
            "urn:ietf:params:jmap:submission",
        ]
        assert result["created"] == ["ID2"]

    def test_create(self):
        result, session = _run(
            [
                [
                    [
                        "Identity/set",
                        {"created": {"new": {"id": "ID2", "mayDelete": True}}},
                        "c1",
                    ]
                ]
            ],
            "fastmail.create_identity",
            {
                "email": "alias@example.com",
                "name": "Alias",
                "reply_to": "r@example.com",
            },
        )
        create = _first_call(session)[1]["create"]["new"]
        assert create == {
            "email": "alias@example.com",
            "name": "Alias",
            "replyTo": [{"name": None, "email": "r@example.com"}],
        }
        assert result["identity_id"] == "ID2"

    def test_update(self):
        _, session = _run(
            [[["Identity/set", {"updated": {"ID2": None}}, "c1"]]],
            "fastmail.update_identity",
            {"identity_id": "ID2", "text_signature": "-- M"},
        )
        assert _first_call(session)[1]["update"] == {"ID2": {"textSignature": "-- M"}}


# ---- submissions ------------------------------------------------------------


class TestSendDraft:
    def test_submits_existing_draft(self):
        result, session = _run(
            [
                _roles(("MB-SENT", "sent"), ("MB-DRAFTS", "drafts")),
                [
                    [
                        "EmailSubmission/set",
                        {"created": {"sub1": {"id": "S1", "undoStatus": "pending"}}},
                        "c1",
                    ]
                ],
            ],
            "fastmail.send_draft",
            {"email_id": "D1", "identity_id": "ID1"},
        )
        body = _call(session, 2)
        assert JMAP_SUBMISSION_URI in body["using"]
        name, args, _ = body["methodCalls"][0]
        assert name == "EmailSubmission/set"
        assert args["create"]["sub1"]["emailId"] == "D1"
        assert args["create"]["sub1"]["identityId"] == "ID1"
        assert args["onSuccessUpdateEmail"]["#sub1"] == {
            "mailboxIds/MB-SENT": True,
            "mailboxIds/MB-DRAFTS": None,
            "keywords/$draft": None,
        }
        assert result["submission_id"] == "S1"

    def test_submission_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [
                    [
                        [
                            "EmailSubmission/set",
                            {"notCreated": {"sub1": {"type": "forbiddenFrom"}}},
                            "c1",
                        ]
                    ]
                ],
                "fastmail.send_draft",
                {
                    "email_id": "D1",
                    "identity_id": "ID1",
                    "sent_mailbox_id": "S",
                    "drafts_mailbox_id": "D",
                },
            )
        assert exc.value.code == BAD_REQUEST


class TestSubmissions:
    def test_list(self):
        result, session = _run(
            [
                [
                    [
                        "EmailSubmission/query",
                        {"ids": ["S1"], "queryState": "q", "position": 0},
                        "c1",
                    ],
                    [
                        "EmailSubmission/get",
                        {
                            "state": "s",
                            "list": [
                                {"id": "S1", "undoStatus": "final", "emailId": "E1"}
                            ],
                        },
                        "c2",
                    ],
                ]
            ],
            "fastmail.list_submissions",
            {"undo_status": "final", "identity_ids": ["ID1"]},
        )
        calls = _call(session)["methodCalls"]
        assert calls[0][1]["filter"] == {"identityIds": ["ID1"], "undoStatus": "final"}
        assert calls[1][1]["#ids"]["name"] == "EmailSubmission/query"
        assert result["submissions"][0]["undo_status"] == "final"

    def test_get(self):
        result, session = _run(
            [
                [
                    [
                        "EmailSubmission/get",
                        {"list": [{"id": "S1", "deliveryStatus": {"a@b.com": {}}}]},
                        "c1",
                    ]
                ]
            ],
            "fastmail.get_submission",
            {"submission_id": "S1"},
        )
        assert _first_call(session)[1]["ids"] == ["S1"]
        assert result["submission"]["delivery_status"] == {"a@b.com": {}}

    def test_get_not_found(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [[["EmailSubmission/get", {"list": []}, "c1"]]],
                "fastmail.get_submission",
                {"submission_id": "S1"},
            )
        assert exc.value.code == NOT_FOUND

    def test_changes(self):
        result, _ = _run(
            [
                [
                    [
                        "EmailSubmission/changes",
                        {"newState": "s2", "destroyed": ["S1"]},
                        "c1",
                    ]
                ]
            ],
            "fastmail.list_submission_changes",
            {"since_state": "s1"},
        )
        assert result["destroyed"] == ["S1"]

    def test_cancel(self):
        result, session = _run(
            [[["EmailSubmission/set", {"updated": {"S1": None}}, "c1"]]],
            "fastmail.cancel_submission",
            {"submission_id": "S1"},
        )
        assert _first_call(session)[1]["update"] == {"S1": {"undoStatus": "canceled"}}
        assert result["undo_status"] == "canceled"

    def test_cancel_too_late(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [
                    [
                        [
                            "EmailSubmission/set",
                            {"notUpdated": {"S1": {"type": "cannotUnsend"}}},
                            "c1",
                        ]
                    ]
                ],
                "fastmail.cancel_submission",
                {"submission_id": "S1"},
            )
        assert exc.value.code == BAD_REQUEST
        assert "cannotUnsend" in str(exc.value)

    def test_delete(self):
        _, session = _run(
            [[["EmailSubmission/set", {"destroyed": ["S1"]}, "c1"]]],
            "fastmail.delete_submission",
            {"submission_id": "S1"},
        )
        assert _first_call(session)[1]["destroy"] == ["S1"]


class TestSendEmailAttachments:
    def test_attachments_added(self):
        _, session = _run(
            [
                _roles(("MB-SENT", "sent"), ("MB-DRAFTS", "drafts")),
                [
                    ["Email/set", {"created": {"draft1": {"id": "E1"}}}, "c1"],
                    ["EmailSubmission/set", {"created": {"sub1": {"id": "S1"}}}, "c2"],
                ],
            ],
            "fastmail.send_email",
            {
                "to": "a@b.com",
                "subject": "s",
                "body": "b",
                "identity_id": "ID1",
                "attachments": [{"blob_id": "B1"}],
            },
        )
        draft = _first_call(session, 2)[1]["create"]["draft1"]
        assert draft["attachments"] == [
            {
                "blobId": "B1",
                "type": "application/octet-stream",
                "name": None,
                "disposition": "attachment",
            }
        ]
        assert draft["subject"] == "s"


# ---- vacation response ------------------------------------------------------


class TestVacationResponse:
    def test_get(self):
        result, session = _run(
            [
                [
                    [
                        "VacationResponse/get",
                        {
                            "state": "v1",
                            "list": [
                                {
                                    "id": "singleton",
                                    "isEnabled": True,
                                    "subject": "Away",
                                }
                            ],
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.get_vacation_response",
            {},
        )
        body = _call(session)
        assert body["using"] == [
            "urn:ietf:params:jmap:core",
            "urn:ietf:params:jmap:vacationresponse",
        ]
        assert result["vacation_response"]["is_enabled"] is True
        assert result["vacation_response"]["subject"] == "Away"

    def test_update(self):
        _, session = _run(
            [
                [
                    [
                        "VacationResponse/set",
                        {"updated": {"singleton": None}, "newState": "v2"},
                        "c1",
                    ]
                ]
            ],
            "fastmail.update_vacation_response",
            {"is_enabled": True, "to_date": None, "text_body": "Back Monday"},
        )
        assert _first_call(session)[1]["update"] == {
            "singleton": {"isEnabled": True, "toDate": None, "textBody": "Back Monday"}
        }

    def test_update_requires_field(self):
        adapter = _adapter_with(
            fake_session([FakeResponse(200, json_body=_session_body())])
        )
        with pytest.raises(ExecutionError):
            adapter.execute("fastmail.update_vacation_response", {}, _credentials())


# ---- masked email -----------------------------------------------------------


class TestMaskedEmail:
    def test_list_filters_state(self):
        result, session = _run(
            [
                [
                    [
                        "MaskedEmail/get",
                        {
                            "state": "m1",
                            "list": [
                                {
                                    "id": "M1",
                                    "email": "x@fastmail.com",
                                    "state": "enabled",
                                },
                                {
                                    "id": "M2",
                                    "email": "y@fastmail.com",
                                    "state": "deleted",
                                },
                            ],
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.list_masked_emails",
            {"state": "enabled"},
        )
        body = _call(session)
        assert "https://www.fastmail.com/dev/maskedemail" in body["using"]
        assert body["methodCalls"][0][0] == "MaskedEmail/get"
        assert [m["id"] for m in result["masked_emails"]] == ["M1"]

    def test_create_defaults_enabled(self):
        result, session = _run(
            [
                [
                    [
                        "MaskedEmail/set",
                        {
                            "created": {
                                "new": {"id": "M3", "email": "shop_abc@fastmail.com"}
                            }
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.create_masked_email",
            {"for_domain": "https://shop.example", "email_prefix": "shop"},
        )
        create = _first_call(session)[1]["create"]["new"]
        assert create == {
            "state": "enabled",
            "forDomain": "https://shop.example",
            "emailPrefix": "shop",
        }
        assert result["email"] == "shop_abc@fastmail.com"
        assert result["state"] == "enabled"

    def test_create_rate_limited(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [
                    [
                        [
                            "MaskedEmail/set",
                            {"notCreated": {"new": {"type": "rateLimit"}}},
                            "c1",
                        ]
                    ]
                ],
                "fastmail.create_masked_email",
                {},
            )
        assert exc.value.code == RATE_LIMITED
        assert "rateLimit" in str(exc.value)

    def test_update(self):
        result, session = _run(
            [[["MaskedEmail/set", {"updated": {"M1": None}}, "c1"]]],
            "fastmail.update_masked_email",
            {"masked_email_id": "M1", "state": "disabled"},
        )
        assert _first_call(session)[1]["update"] == {"M1": {"state": "disabled"}}
        assert result["state"] == "disabled"

    def test_update_without_state_omits_it(self):
        result, session = _run(
            [[["MaskedEmail/set", {"updated": {"M1": None}}, "c1"]]],
            "fastmail.update_masked_email",
            {"masked_email_id": "M1", "description": "Shop"},
        )
        assert _first_call(session)[1]["update"] == {"M1": {"description": "Shop"}}
        assert result == {"account_id": ACCOUNT_ID, "masked_email_id": "M1"}


# ---- contacts ---------------------------------------------------------------


class TestAddressBooks:
    def test_list(self):
        result, session = _run(
            [
                [
                    [
                        "AddressBook/get",
                        {
                            "state": "a1",
                            "list": [
                                {"id": "AB1", "name": "Personal", "isDefault": True}
                            ],
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.list_address_books",
            {},
        )
        body = _call(session)
        assert body["using"] == [
            "urn:ietf:params:jmap:core",
            "urn:ietf:params:jmap:contacts",
        ]
        assert result["address_books"][0]["is_default"] is True

    def test_create(self):
        result, session = _run(
            [[["AddressBook/set", {"created": {"new": {"id": "AB2"}}}, "c1"]]],
            "fastmail.create_address_book",
            {"name": "Work", "description": "Colleagues"},
        )
        assert _first_call(session)[1]["create"]["new"] == {
            "name": "Work",
            "description": "Colleagues",
        }
        assert result["address_book_id"] == "AB2"

    def test_update_make_default(self):
        _, session = _run(
            [[["AddressBook/set", {"updated": {"AB2": None}}, "c1"]]],
            "fastmail.update_address_book",
            {"address_book_id": "AB2", "make_default": True},
        )
        args = _first_call(session)[1]
        assert args["onSuccessSetIsDefault"] == "AB2"
        assert args["update"] == {"AB2": {}}


class TestContacts:
    _CARD = {
        "id": "C1",
        "uid": "u1",
        "kind": "individual",
        "addressBookIds": {"AB1": True},
        "name": {
            "components": [
                {"kind": "given", "value": "Jane"},
                {"kind": "surname", "value": "Doe"},
            ]
        },
        "emails": {"e1": {"address": "jane@example.com"}},
        "phones": {"p1": {"number": "+1 555 0100"}},
    }

    def test_list(self):
        result, session = _run(
            [
                [
                    [
                        "ContactCard/query",
                        {"ids": ["C1"], "queryState": "q", "position": 0},
                        "c1",
                    ],
                    ["ContactCard/get", {"state": "c", "list": [self._CARD]}, "c2"],
                ]
            ],
            "fastmail.list_contacts",
            {"address_book_id": "AB1", "email": "jane"},
        )
        calls = _call(session)["methodCalls"]
        assert calls[0][1]["filter"] == {
            "operator": "AND",
            "conditions": [{"inAddressBook": "AB1"}, {"email": "jane"}],
        }
        contact = result["contacts"][0]
        assert contact["full_name"] == "Jane Doe"
        assert contact["emails"] == ["jane@example.com"]
        assert contact["address_book_ids"] == ["AB1"]

    def test_get(self):
        result, _ = _run(
            [[["ContactCard/get", {"list": [self._CARD]}, "c1"]]],
            "fastmail.get_contact",
            {"contact_id": "C1"},
        )
        assert result["contact"]["phones"] == ["+1 555 0100"]

    def test_get_not_found(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [[["ContactCard/get", {"list": [], "notFound": ["C1"]}, "c1"]]],
                "fastmail.get_contact",
                {"contact_id": "C1"},
            )
        assert exc.value.code == NOT_FOUND

    def test_changes(self):
        result, session = _run(
            [[["ContactCard/changes", {"newState": "c2", "updated": ["C1"]}, "c1"]]],
            "fastmail.list_contact_changes",
            {"since_state": "c1"},
        )
        assert _first_call(session)[0] == "ContactCard/changes"
        assert result["updated"] == ["C1"]

    def test_create_builds_jscontact(self):
        result, session = _run(
            [
                [
                    [
                        "ContactCard/set",
                        {"created": {"new": {"id": "C2", "uid": "u2"}}},
                        "c1",
                    ]
                ]
            ],
            "fastmail.create_contact",
            {
                "address_book_ids": ["AB1"],
                "given_name": "Jane",
                "surname": "Doe",
                "emails": ["jane@example.com"],
                "organization": "Acme",
            },
        )
        card = _first_call(session)[1]["create"]["new"]
        assert card["@type"] == "Card"
        assert card["kind"] == "individual"
        assert card["addressBookIds"] == {"AB1": True}
        assert card["name"]["components"][1] == {"kind": "surname", "value": "Doe"}
        assert card["emails"] == {"e1": {"address": "jane@example.com"}}
        assert card["organizations"] == {"o1": {"name": "Acme"}}
        assert result["contact_id"] == "C2"

    def test_update(self):
        _, session = _run(
            [[["ContactCard/set", {"updated": {"C1": None}}, "c1"]]],
            "fastmail.update_contact",
            {"contact_id": "C1", "phones": ["+1 555 0199"]},
        )
        assert _first_call(session)[1]["update"] == {
            "C1": {"phones": {"p1": {"number": "+1 555 0199"}}}
        }

    def test_update_string_address_book(self):
        _, session = _run(
            [[["ContactCard/set", {"updated": {"C1": None}}, "c1"]]],
            "fastmail.update_contact",
            {"contact_id": "C1", "address_book_ids": "AB1"},
        )
        assert _first_call(session)[1]["update"] == {
            "C1": {"addressBookIds": {"AB1": True}}
        }

    def test_update_requires_field(self):
        adapter = _adapter_with(
            fake_session([FakeResponse(200, json_body=_session_body())])
        )
        with pytest.raises(ExecutionError):
            adapter.execute(
                "fastmail.update_contact", {"contact_id": "C1"}, _credentials()
            )

    def test_delete(self):
        _, session = _run(
            [[["ContactCard/set", {"destroyed": ["C1"]}, "c1"]]],
            "fastmail.delete_contact",
            {"contact_id": "C1"},
        )
        assert _first_call(session)[1]["destroy"] == ["C1"]


def test_scope_options_cover_every_capability():
    from capabilities import _SCOPE_OPTIONS, CAPABILITIES

    scoped = {c for opt in _SCOPE_OPTIONS for c in opt["capabilities"]}
    assert scoped == {c["capability_id"] for c in CAPABILITIES}


# ---- pass 2: blob copy, address book deltas, contact copy, scheduled send --


class TestCopyBlob:
    def test_copy(self):
        result, session = _run(
            [[["Blob/copy", {"copied": {"B1": "B9"}, "notCopied": None}, "c1"]]],
            "fastmail.copy_blob",
            {"from_account_id": "acc-2", "blob_ids": ["B1"]},
        )
        body = _call(session)
        assert body["using"] == ["urn:ietf:params:jmap:core"]
        name, args, _ = body["methodCalls"][0]
        assert name == "Blob/copy"
        assert args == {
            "fromAccountId": "acc-2",
            "accountId": ACCOUNT_ID,
            "blobIds": ["B1"],
        }
        assert result == {
            "account_id": ACCOUNT_ID,
            "from_account_id": "acc-2",
            "copied": {"B1": "B9"},
            "not_copied": {},
        }

    def test_partial_failure_reported(self):
        result, _ = _run(
            [
                [
                    [
                        "Blob/copy",
                        {
                            "copied": {"B1": "B9"},
                            "notCopied": {"B2": {"type": "notFound"}},
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.copy_blob",
            {"from_account_id": "acc-2", "blob_ids": ["B1", "B2"]},
        )
        assert result["copied"] == {"B1": "B9"}
        assert "notFound" in result["not_copied"]["B2"]

    def test_all_failed_raises(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [
                    [
                        [
                            "Blob/copy",
                            {"notCopied": {"B2": {"type": "notFound"}}},
                            "c1",
                        ]
                    ]
                ],
                "fastmail.copy_blob",
                {"from_account_id": "acc-2", "blob_ids": "B2"},
            )
        assert exc.value.code == NOT_FOUND


class TestAddressBookChanges:
    def test_changes(self):
        result, session = _run(
            [
                [
                    [
                        "AddressBook/changes",
                        {
                            "oldState": "s1",
                            "newState": "s2",
                            "hasMoreChanges": False,
                            "created": ["AB2"],
                            "updated": [],
                            "destroyed": ["AB0"],
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.list_address_book_changes",
            {"since_state": "s1", "max_changes": 10},
        )
        body = _call(session)
        assert "urn:ietf:params:jmap:contacts" in body["using"]
        name, args, _ = body["methodCalls"][0]
        assert name == "AddressBook/changes"
        assert args == {"accountId": ACCOUNT_ID, "sinceState": "s1", "maxChanges": 10}
        assert result["created"] == ["AB2"]
        assert result["destroyed"] == ["AB0"]
        assert result["new_state"] == "s2"
        assert "_raw" not in result


class TestCopyContact:
    def test_copy(self):
        result, session = _run(
            [
                [
                    [
                        "ContactCard/copy",
                        {
                            "newState": "c2",
                            "created": {"copy1": {"id": "C9", "uid": "u9"}},
                        },
                        "c1",
                    ]
                ]
            ],
            "fastmail.copy_contact",
            {
                "from_account_id": "acc-2",
                "contact_id": "C1",
                "address_book_ids": ["AB1"],
                "destroy_original": True,
            },
        )
        name, args, _ = _first_call(session)
        assert name == "ContactCard/copy"
        assert args == {
            "fromAccountId": "acc-2",
            "accountId": ACCOUNT_ID,
            "create": {"copy1": {"id": "C1", "addressBookIds": {"AB1": True}}},
            "onSuccessDestroyOriginal": True,
        }
        assert result == {
            "account_id": ACCOUNT_ID,
            "from_account_id": "acc-2",
            "contact_id": "C9",
            "uid": "u9",
            "state": "c2",
        }

    def test_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [
                    [
                        [
                            "ContactCard/copy",
                            {"notCreated": {"copy1": {"type": "notFound"}}},
                            "c1",
                        ]
                    ]
                ],
                "fastmail.copy_contact",
                {
                    "from_account_id": "acc-2",
                    "contact_id": "C1",
                    "address_book_ids": "AB1",
                },
            )
        assert exc.value.code == NOT_FOUND

    def test_original_not_destroyed(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [
                    [
                        [
                            "ContactCard/copy",
                            {"created": {"copy1": {"id": "C9"}}},
                            "c1",
                        ],
                        [
                            "ContactCard/set",
                            {"notDestroyed": {"C1": {"type": "notFound"}}},
                            "c1",
                        ],
                    ]
                ],
                "fastmail.copy_contact",
                {
                    "from_account_id": "acc-2",
                    "contact_id": "C1",
                    "address_book_ids": ["AB1"],
                    "destroy_original": True,
                },
            )
        assert exc.value.code == NOT_FOUND
        assert "C9" in str(exc.value)


def _identity_get(email: str = "me@example.com") -> list[list]:
    return [["Identity/get", {"list": [{"id": "ID1", "email": email}]}, "c1"]]


class TestScheduledSend:
    def test_send_email_with_send_at(self):
        result, session = _run(
            [
                _roles(("MB-SENT", "sent"), ("MB-DRAFTS", "drafts")),
                _identity_get(),
                [
                    ["Email/set", {"created": {"draft1": {"id": "E1"}}}, "c1"],
                    [
                        "EmailSubmission/set",
                        {
                            "created": {
                                "sub1": {"id": "S1", "sendAt": "2027-01-02T03:04:05Z"}
                            }
                        },
                        "c2",
                    ],
                ],
            ],
            "fastmail.send_email",
            {
                "to": "a@example.com, b@example.com",
                "bcc": "c@example.com",
                "subject": "later",
                "body": "hi",
                "identity_id": "ID1",
                "send_at": "2027-01-02T04:04:05+01:00",
            },
        )
        name, args, _ = _first_call(session, 2)
        assert name == "Identity/get"
        assert args["ids"] == ["ID1"]
        sub = _call(session, 3)["methodCalls"][1][1]["create"]["sub1"]
        assert sub["envelope"] == {
            "mailFrom": {
                "email": "me@example.com",
                "parameters": {"HOLDUNTIL": "2027-01-02T03:04:05Z"},
            },
            "rcptTo": [
                {"email": "a@example.com"},
                {"email": "b@example.com"},
                {"email": "c@example.com"},
            ],
        }
        assert result["send_at"] == "2027-01-02T03:04:05Z"

    def test_send_email_explicit_envelope_skips_lookup(self):
        _, session = _run(
            [
                _roles(("MB-SENT", "sent"), ("MB-DRAFTS", "drafts")),
                [
                    ["Email/set", {"created": {"draft1": {"id": "E1"}}}, "c1"],
                    ["EmailSubmission/set", {"created": {"sub1": {"id": "S1"}}}, "c2"],
                ],
            ],
            "fastmail.send_email",
            {
                "to": "a@example.com",
                "subject": "later",
                "body": "hi",
                "identity_id": "ID1",
                "envelope_from": "bounce@example.com",
                "envelope_rcpt_to": ["x@example.com"],
                "send_at": "2027-01-02T03:04:05Z",
            },
        )
        assert session.request.call_count == 3
        sub = _call(session, 2)["methodCalls"][1][1]["create"]["sub1"]
        assert sub["envelope"]["mailFrom"]["email"] == "bounce@example.com"
        assert sub["envelope"]["rcptTo"] == [{"email": "x@example.com"}]

    def test_send_draft_with_send_at(self):
        result, session = _run(
            [
                _roles(("MB-SENT", "sent"), ("MB-DRAFTS", "drafts")),
                _identity_get(),
                [
                    [
                        "Email/get",
                        {
                            "list": [
                                {
                                    "id": "D1",
                                    "to": [{"name": "A", "email": "a@example.com"}],
                                    "cc": None,
                                    "bcc": [{"email": "b@example.com"}],
                                }
                            ]
                        },
                        "c1",
                    ]
                ],
                [
                    [
                        "EmailSubmission/set",
                        {
                            "created": {
                                "sub1": {
                                    "id": "S1",
                                    "sendAt": "2027-01-02T03:04:05Z",
                                    "undoStatus": "pending",
                                }
                            }
                        },
                        "c1",
                    ]
                ],
            ],
            "fastmail.send_draft",
            {"email_id": "D1", "identity_id": "ID1", "send_at": "2027-01-02T03:04:05Z"},
        )
        name, args, _ = _first_call(session, 3)
        assert name == "Email/get"
        assert args["ids"] == ["D1"]
        sub = _first_call(session, 4)[1]["create"]["sub1"]
        assert sub["envelope"]["mailFrom"]["parameters"] == {
            "HOLDUNTIL": "2027-01-02T03:04:05Z"
        }
        assert sub["envelope"]["rcptTo"] == [
            {"email": "a@example.com"},
            {"email": "b@example.com"},
        ]
        assert result["undo_status"] == "pending"

    def test_send_at_needs_timezone(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [],
                "fastmail.send_draft",
                {
                    "email_id": "D1",
                    "identity_id": "ID1",
                    "sent_mailbox_id": "S",
                    "drafts_mailbox_id": "D",
                    "send_at": "2027-01-02T03:04:05",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_at_unparsable(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [],
                "fastmail.send_draft",
                {
                    "email_id": "D1",
                    "identity_id": "ID1",
                    "sent_mailbox_id": "S",
                    "drafts_mailbox_id": "D",
                    "send_at": "tomorrow",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_identity(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                [[["Identity/get", {"list": [], "notFound": ["ID9"]}, "c1"]]],
                "fastmail.send_draft",
                {
                    "email_id": "D1",
                    "identity_id": "ID9",
                    "sent_mailbox_id": "S",
                    "drafts_mailbox_id": "D",
                    "send_at": "2027-01-02T03:04:05Z",
                },
            )
        assert exc.value.code == NOT_FOUND


class TestEnvelopeOverrides:
    def test_send_draft_from_only_fills_recipients(self):
        _, session = _run(
            [
                [
                    [
                        "Email/get",
                        {
                            "list": [
                                {
                                    "id": "D1",
                                    "to": [{"email": "a@example.com"}],
                                    "cc": [{"email": "b@example.com"}],
                                }
                            ]
                        },
                        "c1",
                    ]
                ],
                [["EmailSubmission/set", {"created": {"sub1": {"id": "S1"}}}, "c1"]],
            ],
            "fastmail.send_draft",
            {
                "email_id": "D1",
                "identity_id": "ID1",
                "sent_mailbox_id": "S",
                "drafts_mailbox_id": "D",
                "envelope_from": "bounce@example.com",
            },
        )
        assert _first_call(session)[0] == "Email/get"
        sub = _first_call(session, 2)[1]["create"]["sub1"]
        assert sub["envelope"] == {
            "mailFrom": {"email": "bounce@example.com"},
            "rcptTo": [{"email": "a@example.com"}, {"email": "b@example.com"}],
        }

    def test_send_email_rcpt_only_fills_sender(self):
        _, session = _run(
            [
                _identity_get(),
                [
                    ["Email/set", {"created": {"draft1": {"id": "E1"}}}, "c1"],
                    ["EmailSubmission/set", {"created": {"sub1": {"id": "S1"}}}, "c2"],
                ],
            ],
            "fastmail.send_email",
            {
                "to": "a@example.com",
                "subject": "hi",
                "body": "hi",
                "identity_id": "ID1",
                "sent_mailbox_id": "a/b",
                "drafts_mailbox_id": "d~1",
                "envelope_rcpt_to": "x@example.com",
            },
        )
        assert _first_call(session)[0] == "Identity/get"
        submit = _call(session, 2)["methodCalls"][1][1]
        assert submit["create"]["sub1"]["envelope"] == {
            "mailFrom": {"email": "me@example.com"},
            "rcptTo": [{"email": "x@example.com"}],
        }
        assert submit["onSuccessUpdateEmail"]["#sub1"] == {
            "mailboxIds/d~01": None,
            "mailboxIds/a~1b": True,
            "keywords/$draft": None,
        }

    def test_no_override_lets_server_derive(self):
        _, session = _run(
            [[["EmailSubmission/set", {"created": {"sub1": {"id": "S1"}}}, "c1"]]],
            "fastmail.send_draft",
            {
                "email_id": "D1",
                "identity_id": "ID1",
                "sent_mailbox_id": "S",
                "drafts_mailbox_id": "D",
            },
        )
        assert session.request.call_count == 2
        assert _first_call(session)[1]["create"]["sub1"]["envelope"] is None
