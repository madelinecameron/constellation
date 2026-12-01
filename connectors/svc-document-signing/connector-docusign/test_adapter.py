"""Tests for the DocuSign eSignature adapter."""

import base64
import json

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_VERSION_PATH, DEMO_BASE_URI, DocuSignAdapter


def _adapter_with(session) -> DocuSignAdapter:
    adapter = DocuSignAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOK", "base_uri": "https://na3.docusign.net"}
    base.update(overrides)
    return base


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"minimumPasswordLength": "8"})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert (
            result["verified_capability_id"]
            == "docusign.get_current_user_password_rules"
        )
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == (
            f"https://na3.docusign.net{API_VERSION_PATH}/current_user/password_rules"
        )

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"errorCode": "x"})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "docusign.get_current_user_password_rules"
        )
        assert not cap.get("destructive")


# ---- auth & base URI -------------------------------------------------------


class TestAuth:
    def test_bearer_header(self):
        session = fake_session([FakeResponse(200, json_body={"envelopes": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.list_envelopes", {"account_id": "acct1"}, _credentials()
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["headers"]["Authorization"] == "Bearer TOK"

    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docusign.list_envelopes", {"account_id": "a"}, {})
        assert exc.value.code == BAD_REQUEST

    def test_missing_account_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docusign.list_envelopes", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_base_uri_defaults_to_demo(self):
        captured_urls: list[str] = []
        adapter = DocuSignAdapter()

        def _factory(base_url, session=None):
            captured_urls.append(base_url)
            return HTTPClient(
                base_url=base_url,
                session=fake_session([FakeResponse(200, json_body={"envelopes": []})]),
                backoff_base=0,
                backoff_max=0,
            )

        adapter._http_factory = _factory
        creds = {"access_token": "TOK"}  # no base_uri
        adapter.execute("docusign.list_envelopes", {"account_id": "a"}, creds)
        assert captured_urls == [DEMO_BASE_URI + API_VERSION_PATH]

    def test_base_uri_trailing_slash_normalized(self):
        captured_urls: list[str] = []
        adapter = DocuSignAdapter()

        def _factory(base_url, session=None):
            captured_urls.append(base_url)
            return HTTPClient(
                base_url=base_url,
                session=fake_session([FakeResponse(200, json_body={"envelopes": []})]),
                backoff_base=0,
                backoff_max=0,
            )

        adapter._http_factory = _factory
        creds = {"access_token": "TOK", "base_uri": "https://na3.docusign.net/"}
        adapter.execute("docusign.list_envelopes", {"account_id": "a"}, creds)
        assert captured_urls == ["https://na3.docusign.net" + API_VERSION_PATH]


class TestPathSegments:
    def test_ids_are_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.get_envelope",
            {"account_id": "a", "envelope_id": "x/../y?z"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/accounts/a/envelopes/x%2F..%2Fy%3Fz")

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.get_envelope",
                {"account_id": "a", "envelope_id": ".."},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.list_envelopes", {"account_id": "a"}, _credentials()
            )
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, text="not found")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.get_envelope",
                {"account_id": "a", "envelope_id": "e"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session(
            [FakeResponse(429), FakeResponse(429), FakeResponse(429), FakeResponse(429)]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.list_envelopes", {"account_id": "a"}, _credentials()
            )
        assert exc.value.code == RATE_LIMITED

    def test_500_upstream(self):
        session = fake_session(
            [FakeResponse(500), FakeResponse(500), FakeResponse(500), FakeResponse(500)]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.list_envelopes", {"account_id": "a"}, _credentials()
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docusign.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- envelopes -------------------------------------------------------------


class TestListEnvelopes:
    def test_returns_stripped_envelopes(self):
        body = {
            "envelopes": [
                {
                    "envelopeId": "env1",
                    "status": "completed",
                    "emailSubject": "Sign here",
                    "sender": {
                        "userId": "u1",
                        "userName": "Sender",
                        "email": "s@example.com",
                    },
                    "createdDateTime": "2026-04-01T00:00:00Z",
                }
            ],
            "resultSetSize": "1",
            "totalSetSize": "1",
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.list_envelopes",
            {"account_id": "acct1", "status": "completed", "count": 10},
            _credentials(),
        )
        assert result["envelopes"][0]["envelope_id"] == "env1"
        assert result["envelopes"][0]["status"] == "completed"
        assert result["envelopes"][0]["sender"]["email"] == "s@example.com"

        called = session.request.call_args
        assert called.args[0] == "GET"
        assert "/accounts/acct1/envelopes" in called.args[1]
        assert called.kwargs["params"]["status"] == "completed"
        assert called.kwargs["params"]["count"] == "10"

    def test_count_is_clamped(self):
        session = fake_session([FakeResponse(200, json_body={"envelopes": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.list_envelopes",
            {"account_id": "acct1", "count": 9999},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"]["count"] == "100"


class TestGetEnvelope:
    def test_returns_envelope(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "envelopeId": "env1",
                        "status": "sent",
                        "templateId": "tpl1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.get_envelope",
            {"account_id": "acct1", "envelope_id": "env1"},
            _credentials(),
        )
        assert result["envelope"]["envelope_id"] == "env1"
        assert result["envelope"]["template_id"] == "tpl1"

    def test_missing_envelope_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.get_envelope", {"account_id": "a"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestCreateEnvelope:
    def test_from_template(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"envelopeId": "env-new", "status": "sent"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.create_envelope",
            {
                "account_id": "acct1",
                "template_id": "tpl1",
                "template_roles": [
                    {
                        "roleName": "Signer",
                        "name": "Jane",
                        "email": "jane@example.com",
                    }
                ],
                "email_subject": "Sign now",
                "status": "sent",
            },
            _credentials(),
        )
        assert result["envelope"]["envelope_id"] == "env-new"

        body = session.request.call_args.kwargs["json"]
        assert body["templateId"] == "tpl1"
        assert body["status"] == "sent"
        assert body["emailSubject"] == "Sign now"
        assert body["templateRoles"][0]["email"] == "jane@example.com"

    def test_from_documents(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"envelopeId": "env-doc", "status": "created"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.create_envelope",
            {
                "account_id": "acct1",
                "documents": [
                    {
                        "documentId": "1",
                        "name": "Contract.pdf",
                        "fileExtension": "pdf",
                        "documentBase64": "JVBERi0=",
                    }
                ],
                "recipients": {
                    "signers": [
                        {
                            "recipientId": "1",
                            "name": "Bob",
                            "email": "bob@example.com",
                            "routingOrder": 1,
                        }
                    ]
                },
            },
            _credentials(),
        )
        assert result["envelope"]["envelope_id"] == "env-doc"

        body = session.request.call_args.kwargs["json"]
        assert "documents" in body
        assert body["recipients"]["signers"][0]["email"] == "bob@example.com"
        assert body["status"] == "created"

    def test_requires_template_or_documents(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.create_envelope",
                {"account_id": "a"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSendEnvelope:
    def test_sets_status_sent(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"envelopeId": "env1", "status": "sent"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.send_envelope",
            {"account_id": "acct1", "envelope_id": "env1"},
            _credentials(),
        )
        assert result["envelope"]["status"] == "sent"

        called = session.request.call_args
        assert called.args[0] == "PUT"
        assert called.kwargs["json"] == {"status": "sent"}


class TestVoidEnvelope:
    def test_voids_with_reason(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "envelopeId": "env1",
                        "status": "voided",
                        "voidedReason": "duplicate",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.void_envelope",
            {
                "account_id": "acct1",
                "envelope_id": "env1",
                "voided_reason": "duplicate",
            },
            _credentials(),
        )
        assert result["envelope"]["status"] == "voided"
        assert result["envelope"]["voided_reason"] == "duplicate"

        body = session.request.call_args.kwargs["json"]
        assert body == {"status": "voided", "voidedReason": "duplicate"}

    def test_missing_reason(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.void_envelope",
                {"account_id": "a", "envelope_id": "e"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- recipients ------------------------------------------------------------


class TestListRecipients:
    def test_returns_signers_and_cc(self):
        body = {
            "signers": [
                {
                    "recipientId": "1",
                    "name": "Alice",
                    "email": "a@example.com",
                    "status": "signed",
                    "routingOrder": "1",
                }
            ],
            "carbonCopies": [
                {
                    "recipientId": "2",
                    "name": "Bob",
                    "email": "b@example.com",
                    "status": "sent",
                    "routingOrder": "2",
                }
            ],
            "recipientCount": "2",
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.list_recipients",
            {"account_id": "acct1", "envelope_id": "env1"},
            _credentials(),
        )
        assert result["signers"][0]["name"] == "Alice"
        assert result["carbon_copies"][0]["name"] == "Bob"
        assert result["recipient_count"] == "2"


# ---- templates -------------------------------------------------------------


class TestListTemplates:
    def test_returns_templates(self):
        body = {
            "envelopeTemplates": [
                {
                    "templateId": "tpl1",
                    "name": "NDA",
                    "description": "Standard NDA",
                    "shared": "true",
                    "owner": {
                        "userId": "u1",
                        "userName": "Owner",
                        "email": "o@example.com",
                    },
                }
            ],
            "resultSetSize": "1",
            "totalSetSize": "1",
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.list_templates",
            {"account_id": "acct1", "search_text": "NDA"},
            _credentials(),
        )
        assert result["templates"][0]["template_id"] == "tpl1"
        assert result["templates"][0]["name"] == "NDA"
        assert session.request.call_args.kwargs["params"]["search_text"] == "NDA"


class TestGetTemplate:
    def test_includes_documents(self):
        body = {
            "templateId": "tpl1",
            "name": "NDA",
            "documents": [
                {"documentId": "1", "name": "nda.pdf", "order": "1"},
                {"documentId": "2", "name": "addendum.pdf", "order": "2"},
            ],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.get_template",
            {"account_id": "acct1", "template_id": "tpl1"},
            _credentials(),
        )
        assert result["template"]["template_id"] == "tpl1"
        assert len(result["template"]["documents"]) == 2
        assert result["template"]["documents"][0]["name"] == "nda.pdf"


# ---- document download -----------------------------------------------------


class TestDownloadDocument:
    def test_returns_base64_pdf(self):
        pdf_bytes = b"%PDF-1.7\n...binary..."
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=pdf_bytes,
                    headers={"Content-Type": "application/pdf"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.download_document",
            {"account_id": "acct1", "envelope_id": "env1"},
            _credentials(),
        )
        assert result["document_id"] == "combined"
        assert result["content_type"] == "application/pdf"
        assert result["size_bytes"] == len(pdf_bytes)
        assert base64.b64decode(result["content_base64"]) == pdf_bytes

        called = session.request.call_args
        assert "/envelopes/env1/documents/combined" in called.args[1]
        assert called.kwargs["headers"]["Accept"] == "application/pdf"

    def test_specific_document_id(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b"%PDF-",
                    headers={"Content-Type": "application/pdf"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.download_document",
            {
                "account_id": "acct1",
                "envelope_id": "env1",
                "document_id": "certificate",
            },
            _credentials(),
        )
        assert result["document_id"] == "certificate"
        assert (
            "/envelopes/env1/documents/certificate" in session.request.call_args.args[1]
        )


# ---- envelope status -------------------------------------------------------


class TestGetEnvelopeStatus:
    def test_returns_status_fields(self):
        body = {
            "envelopeId": "env1",
            "status": "completed",
            "statusChangedDateTime": "2026-05-01T12:00:00Z",
            "sentDateTime": "2026-04-30T12:00:00Z",
            "completedDateTime": "2026-05-01T12:00:00Z",
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.get_envelope_status",
            {"account_id": "acct1", "envelope_id": "env1"},
            _credentials(),
        )
        assert result["status"] == "completed"
        assert result["completed_date_time"] == "2026-05-01T12:00:00Z"
        assert result["envelope_id"] == "env1"


# ---- create envelope: send-on-create gate ----------------------------------


class TestCreateEnvelopeSendGate:
    def test_draft_status(self):
        session = fake_session(
            [FakeResponse(201, json_body={"envelopeId": "e1", "status": "created"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.create_envelope",
            {"account_id": "a", "template_id": "tpl1"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["status"] == "created"


# ---- resend envelope --------------------------------------------------------


class TestResendEnvelope:
    def test_resend(self):
        session = fake_session(
            [FakeResponse(200, json_body={"recipientUpdateResults": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.resend_envelope",
            {"account_id": "acct1", "envelope_id": "env1"},
            _credentials(),
        )
        assert result["envelope_id"] == "env1"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert "/envelopes/env1/recipients" in call.args[1]
        assert call.kwargs["params"]["resend_envelope"] == "true"


# ---- update recipients ------------------------------------------------------


class TestUpdateRecipients:
    def test_requires_at_least_one_recipient_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.update_recipients",
                {"account_id": "a", "envelope_id": "e"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_signers(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "recipientUpdateResults": [
                            {"recipientId": "1", "errorDetails": None}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.update_recipients",
            {
                "account_id": "acct1",
                "envelope_id": "env1",
                "signers": [{"recipientId": "1", "name": "Alice"}],
            },
            _credentials(),
        )
        assert result["recipient_update_results"][0]["recipientId"] == "1"
        body = session.request.call_args.kwargs["json"]
        assert body["signers"][0]["name"] == "Alice"


# ---- delete recipient -------------------------------------------------------


class TestDeleteRecipient:
    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.delete_recipient",
            {
                "account_id": "acct1",
                "envelope_id": "env1",
                "recipient_id": "2",
            },
            _credentials(),
        )
        assert result["deleted"] is True
        assert session.request.call_args.args[0] == "DELETE"


# ---- recipient tabs ---------------------------------------------------------


class TestRecipientTabs:
    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"textTabs": [{"tabLabel": "Name"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.get_recipient_tabs",
            {"account_id": "a", "envelope_id": "e", "recipient_id": "1"},
            _credentials(),
        )
        assert result["tabs"]["textTabs"][0]["tabLabel"] == "Name"
        assert "/recipients/1/tabs" in session.request.call_args.args[1]


# ---- signing URL ------------------------------------------------------------


class TestSigningUrl:
    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    201, json_body={"url": "https://demo.docusign.net/Signing/..."}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.get_signing_url",
            {
                "account_id": "acct1",
                "envelope_id": "env1",
                "recipient_id": "1",
                "return_url": "https://app.example.com/done",
                "client_user_id": "user-42",
            },
            _credentials(),
        )
        assert result["url"].startswith("https://")
        body = session.request.call_args.kwargs["json"]
        assert body["returnUrl"] == "https://app.example.com/done"
        assert body["clientUserId"] == "user-42"
        assert body["authenticationMethod"] == "none"


# ---- list documents / audit / folders / search -----------------------------


class TestListDocuments:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "envelopeDocuments": [
                            {"documentId": "1", "name": "contract.pdf", "order": "1"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.list_documents",
            {"account_id": "a", "envelope_id": "e"},
            _credentials(),
        )
        assert result["documents"][0]["document_id"] == "1"


class TestAuditEvents:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "auditEvents": [
                            {
                                "eventFields": [
                                    {"name": "action", "value": "Sent"},
                                    {
                                        "name": "logTime",
                                        "value": "2026-05-01T00:00:00Z",
                                    },
                                ]
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.list_envelope_audit_events",
            {"account_id": "a", "envelope_id": "e"},
            _credentials(),
        )
        assert result["events"][0]["action"] == "Sent"


class TestFolders:
    def test_list_folders(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "folders": [
                            {"folderId": "f1", "name": "Inbox", "type": "inbox"}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.list_folders", {"account_id": "a"}, _credentials()
        )
        assert result["folders"][0]["folder_id"] == "f1"

    def test_list_folder_envelopes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "folderItems": [{"envelopeId": "env1", "status": "sent"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.list_folder_envelopes",
            {"account_id": "a", "folder_id": "f1"},
            _credentials(),
        )
        assert result["envelopes"][0]["envelope_id"] == "env1"
        assert "/folders/f1" in session.request.call_args.args[1]


class TestSearchEnvelopes:
    def test_search(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "envelopes": [{"envelopeId": "env1", "status": "completed"}],
                        "resultSetSize": "1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.search_envelopes",
            {
                "account_id": "acct1",
                "search_text": "lease",
                "email": "a@example.com",
                "status": "completed",
            },
            _credentials(),
        )
        assert result["envelopes"][0]["envelope_id"] == "env1"
        params = session.request.call_args.kwargs["params"]
        assert params["search_text"] == "lease"
        assert params["email"] == "a@example.com"


# ---- capability declarations ----------------------------------------------

LEGACY_CAPABILITIES = {
    "docusign.list_envelopes",
    "docusign.get_envelope",
    "docusign.create_envelope",
    "docusign.send_envelope",
    "docusign.void_envelope",
    "docusign.resend_envelope",
    "docusign.list_recipients",
    "docusign.update_recipients",
    "docusign.delete_recipient",
    "docusign.get_recipient_tabs",
    "docusign.get_signing_url",
    "docusign.list_templates",
    "docusign.get_template",
    "docusign.download_document",
    "docusign.list_documents",
    "docusign.get_envelope_status",
    "docusign.list_envelope_audit_events",
    "docusign.list_folders",
    "docusign.list_folder_envelopes",
    "docusign.search_envelopes",
}

READ_ONLY_PREFIXES = ("list_", "get_", "download_", "search_", "test_")
READ_ONLY_VIEWS = {
    "docusign.create_recipient_preview_view",
    "docusign.create_shared_view",
    "docusign.create_template_recipient_preview_view",
}


def _walk_properties(schema):
    for name, prop in (schema.get("properties") or {}).items():
        yield name, prop
        if prop.get("type") == "array" and isinstance(prop.get("items"), dict):
            yield from _walk_properties(prop["items"])


class TestCapabilityDeclarations:
    def test_effects_match_read_only_actions(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            action = cid.split(".", 1)[1]
            read_only = (
                action.startswith(READ_ONLY_PREFIXES)
                or cid in READ_ONLY_VIEWS
                or cid == "docusign.get_signing_url"
            )
            assert (cap["effect"] != "read") == (not read_only), cid

    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        declared = {c["capability_id"] for c in CAPABILITIES}
        assert declared == set(DocuSignAdapter()._handlers())
        assert len(declared) == len(CAPABILITIES)

    def test_every_capability_is_in_a_scope_option(self):
        from capabilities import CAPABILITIES

        listed = set()
        for cap in CAPABILITIES:
            for option in cap.get("scope_options") or []:
                listed.update(option["capabilities"])
        assert listed == {c["capability_id"] for c in CAPABILITIES}

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_new_capability_copy_rules(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            if cap["capability_id"] in LEGACY_CAPABILITIES:
                continue
            assert cap["required_scopes"] == ["signature"]
            for text in [cap["description"]] + [
                p.get("description", "")
                for _, p in _walk_properties(cap["parameter_schema"])
            ]:
                assert "\u2014" not in text and "\u2013" not in text, text
            for name, prop in _walk_properties(cap["parameter_schema"]):
                desc = prop.get("description")
                assert desc, f"{cap['capability_id']}.{name} lacks a description"
                assert len(desc) <= 100, f"{cap['capability_id']}.{name}: {desc}"


# ---- extended coverage -----------------------------------------------------

_BASE = "https://na3.docusign.net/restapi/v2.1/accounts/a"
_E = {"account_id": "a", "envelope_id": "e1"}
_ER = {**_E, "recipient_id": "1"}
_ED = {**_E, "document_id": "2"}
_T = {"account_id": "a", "template_id": "t1"}
_TR = {**_T, "recipient_id": "1"}
_TD = {**_T, "document_id": "2"}
_A = {"account_id": "a"}
_TABS = {"textTabs": [{"tabLabel": "Name"}]}
_FIELDS = {"textCustomFields": [{"fieldId": "9", "name": "PO", "value": "42"}]}
_RECIPS = {"signers": [{"recipientId": "1", "name": "Ann", "email": "a@x.com"}]}
_LOCK = {"lockToken": "lt", "lockType": "edit", "lockedByUser": {"userId": "u1"}}
_VIS = {
    "documentVisibility": [{"documentId": "2", "recipientId": "1", "visible": "true"}]
}
_DOCS = {"envelopeDocuments": [{"documentId": "2", "name": "a.pdf"}]}
_TDOCS = {"templateDocuments": [{"documentId": "2", "name": "a.pdf"}]}
_PAGES = {"pages": [{"pageId": "p1", "sequence": "1", "mimeType": "image/png"}]}
_NOTE = {"reminders": {"reminderEnabled": "true"}}
_ATT = {"attachments": [{"attachmentId": "at1", "name": "x.txt"}]}
_FAV = {"favoriteTemplates": [{"templateId": "t1"}], "templatesUpdatedCount": 1}

# (capability, params, response json, method, path suffix, request kwarg subset, result subset)
CASES = [
    (
        "docusign.update_envelope",
        {**_E, "email_subject": "S", "resend_envelope": True},
        {"envelopeId": "e1"},
        "PUT",
        "/envelopes/e1",
        {"json": {"emailSubject": "S"}, "params": {"resend_envelope": "true"}},
        {"envelope_id": "e1"},
    ),
    (
        "docusign.purge_envelope_documents",
        {**_E, "purge_state": "documents_queued"},
        {},
        "PUT",
        "/envelopes/e1",
        {"json": {"purgeState": "documents_queued"}},
        {"envelope_id": "e1"},
    ),
    (
        "docusign.list_envelope_statuses",
        {**_A, "envelope_ids": ["e1", "e2"]},
        {"envelopes": [{"envelopeId": "e1", "status": "sent"}]},
        "PUT",
        "/envelopes/status",
        {
            "json": {"envelopeIds": ["e1", "e2"]},
            "params": {"envelope_ids": "request_body"},
        },
        {"result_set_size": None},
    ),
    (
        "docusign.get_envelope_notification",
        _E,
        _NOTE,
        "GET",
        "/envelopes/e1/notification",
        {},
        {"notification": _NOTE},
    ),
    (
        "docusign.update_envelope_notification",
        {**_E, "reminder_enabled": True, "reminder_delay": 2, "expire_after": 30},
        _NOTE,
        "PUT",
        "/envelopes/e1/notification",
        {
            "json": {
                "reminders": {"reminderEnabled": "true", "reminderDelay": "2"},
                "expirations": {"expireAfter": "30"},
            }
        },
        {"notification": _NOTE},
    ),
    (
        "docusign.add_recipients",
        {**_E, "signers": _RECIPS["signers"], "resend_envelope": True},
        _RECIPS,
        "POST",
        "/envelopes/e1/recipients",
        {"json": _RECIPS, "params": {"resend_envelope": "true"}},
        {},
    ),
    (
        "docusign.create_recipient_preview_view",
        {**_E, "return_url": "https://r"},
        {"url": "https://v"},
        "POST",
        "/envelopes/e1/views/recipient_preview",
        {"json": {"returnUrl": "https://r"}},
        {"url": "https://v"},
    ),
    (
        "docusign.create_recipient_tabs",
        {**_ER, "tabs": _TABS},
        _TABS,
        "POST",
        "/envelopes/e1/recipients/1/tabs",
        {"json": _TABS},
        {"tabs": _TABS},
    ),
    (
        "docusign.update_recipient_tabs",
        {**_ER, "tabs": _TABS},
        _TABS,
        "PUT",
        "/envelopes/e1/recipients/1/tabs",
        {"json": _TABS},
        {"tabs": _TABS},
    ),
    (
        "docusign.delete_recipient_tabs",
        {**_ER, "tabs": _TABS},
        _TABS,
        "DELETE",
        "/envelopes/e1/recipients/1/tabs",
        {"json": _TABS},
        {"tabs": _TABS},
    ),
    (
        "docusign.get_recipient_document_visibility",
        _ER,
        _VIS,
        "GET",
        "/envelopes/e1/recipients/1/document_visibility",
        {},
        {
            "document_visibility": [
                {
                    "document_id": "2",
                    "recipient_id": "1",
                    "visible": "true",
                    "rights": None,
                }
            ]
        },
    ),
    (
        "docusign.update_recipient_document_visibility",
        {**_ER, "document_visibility": [{"document_id": "2", "visible": False}]},
        _VIS,
        "PUT",
        "/envelopes/e1/recipients/1/document_visibility",
        {
            "json": {
                "documentVisibility": [
                    {"recipientId": "1", "documentId": "2", "visible": "false"}
                ]
            }
        },
        {},
    ),
    (
        "docusign.get_recipient_consumer_disclosure",
        {**_ER, "lang_code": "fr"},
        {"esignAgreement": "x"},
        "GET",
        "/envelopes/e1/recipients/1/consumer_disclosure/fr",
        {},
        {"consumer_disclosure": {"esignAgreement": "x"}},
    ),
    (
        "docusign.get_recipient_signature",
        _ER,
        {"signatureName": "Ann"},
        "GET",
        "/envelopes/e1/recipients/1/signature",
        {},
        {"signature": {"signatureName": "Ann"}},
    ),
    (
        "docusign.list_envelope_custom_fields",
        _E,
        _FIELDS,
        "GET",
        "/envelopes/e1/custom_fields",
        {},
        {"text_custom_fields": _FIELDS["textCustomFields"], "list_custom_fields": []},
    ),
    (
        "docusign.create_envelope_custom_fields",
        {**_E, "text_custom_fields": _FIELDS["textCustomFields"]},
        _FIELDS,
        "POST",
        "/envelopes/e1/custom_fields",
        {"json": _FIELDS},
        {"text_custom_fields": _FIELDS["textCustomFields"]},
    ),
    (
        "docusign.update_envelope_custom_fields",
        {**_E, "text_custom_fields": _FIELDS["textCustomFields"]},
        _FIELDS,
        "PUT",
        "/envelopes/e1/custom_fields",
        {"json": _FIELDS},
        {},
    ),
    (
        "docusign.delete_envelope_custom_fields",
        {**_E, "text_custom_fields": _FIELDS["textCustomFields"]},
        _FIELDS,
        "DELETE",
        "/envelopes/e1/custom_fields",
        {"json": _FIELDS},
        {},
    ),
    (
        "docusign.list_document_fields",
        _ED,
        {"documentFields": [{"name": "k", "value": "v"}]},
        "GET",
        "/envelopes/e1/documents/2/fields",
        {},
        {"document_fields": [{"name": "k", "value": "v"}]},
    ),
    (
        "docusign.create_document_fields",
        {**_ED, "document_fields": [{"name": "k", "value": "v"}]},
        {},
        "POST",
        "/envelopes/e1/documents/2/fields",
        {"json": {"documentFields": [{"name": "k", "value": "v"}]}},
        {"document_id": "2"},
    ),
    (
        "docusign.update_document_fields",
        {**_ED, "document_fields": [{"name": "k", "value": "v"}]},
        {},
        "PUT",
        "/envelopes/e1/documents/2/fields",
        {"json": {"documentFields": [{"name": "k", "value": "v"}]}},
        {},
    ),
    (
        "docusign.delete_document_fields",
        {**_ED, "document_fields": [{"name": "k"}]},
        {},
        "DELETE",
        "/envelopes/e1/documents/2/fields",
        {"json": {"documentFields": [{"name": "k", "value": None}]}},
        {},
    ),
    (
        "docusign.add_envelope_documents",
        {**_E, "documents": [{"documentId": "2"}]},
        _DOCS,
        "PUT",
        "/envelopes/e1/documents",
        {"json": {"documents": [{"documentId": "2"}]}},
        {
            "documents": [
                {
                    "document_id": "2",
                    "name": "a.pdf",
                    "type": None,
                    "order": None,
                    "pages": None,
                    "uri": None,
                }
            ]
        },
    ),
    (
        "docusign.delete_envelope_documents",
        {**_E, "document_ids": ["2"]},
        _DOCS,
        "DELETE",
        "/envelopes/e1/documents",
        {"json": {"documents": [{"documentId": "2"}]}},
        {"deleted": True},
    ),
    (
        "docusign.list_document_tabs",
        _ED,
        _TABS,
        "GET",
        "/envelopes/e1/documents/2/tabs",
        {},
        {"tabs": _TABS},
    ),
    (
        "docusign.create_document_tabs",
        {**_ED, "tabs": _TABS},
        _TABS,
        "POST",
        "/envelopes/e1/documents/2/tabs",
        {"json": _TABS},
        {"tabs": _TABS},
    ),
    (
        "docusign.update_document_tabs",
        {**_ED, "tabs": _TABS},
        _TABS,
        "PUT",
        "/envelopes/e1/documents/2/tabs",
        {"json": _TABS},
        {},
    ),
    (
        "docusign.delete_document_tabs",
        {**_ED, "tabs": _TABS},
        _TABS,
        "DELETE",
        "/envelopes/e1/documents/2/tabs",
        {"json": _TABS},
        {},
    ),
    (
        "docusign.list_document_pages",
        {**_ED, "count": 500, "dpi": 72},
        _PAGES,
        "GET",
        "/envelopes/e1/documents/2/pages",
        {"params": {"count": "100", "dpi": "72"}},
        {
            "pages": [
                {
                    "page_id": "p1",
                    "sequence": "1",
                    "height": None,
                    "width": None,
                    "dpi": None,
                    "mime_type": "image/png",
                }
            ]
        },
    ),
    (
        "docusign.rotate_document_page",
        {**_ED, "page_number": 3, "rotate": "left"},
        {},
        "PUT",
        "/envelopes/e1/documents/2/pages/3/page_image",
        {"json": {"rotate": "left"}},
        {"rotated": True},
    ),
    (
        "docusign.delete_document_page",
        {**_ED, "page_number": 3},
        {},
        "DELETE",
        "/envelopes/e1/documents/2/pages/3",
        {},
        {"deleted": True},
    ),
    (
        "docusign.get_envelope_html_definitions",
        {**_E, "document_id": "2"},
        {"htmlDefinitions": ["<p>"]},
        "GET",
        "/envelopes/e1/documents/2/html_definitions",
        {},
        {"html_definitions": ["<p>"]},
    ),
    (
        "docusign.get_envelope_email_settings",
        _E,
        {
            "replyEmailAddressOverride": "r@x.com",
            "bccEmailAddresses": [{"email": "b@x.com"}],
        },
        "GET",
        "/envelopes/e1/email_settings",
        {},
        {"reply_email_address_override": "r@x.com", "bcc_email_addresses": ["b@x.com"]},
    ),
    (
        "docusign.create_envelope_email_settings",
        {
            **_E,
            "reply_email_address_override": "r@x.com",
            "bcc_email_addresses": ["b@x.com"],
        },
        {},
        "POST",
        "/envelopes/e1/email_settings",
        {
            "json": {
                "replyEmailAddressOverride": "r@x.com",
                "bccEmailAddresses": [{"email": "b@x.com"}],
            }
        },
        {},
    ),
    (
        "docusign.update_envelope_email_settings",
        {**_E, "reply_email_name_override": "Ops"},
        {},
        "PUT",
        "/envelopes/e1/email_settings",
        {"json": {"replyEmailNameOverride": "Ops"}},
        {},
    ),
    (
        "docusign.delete_envelope_email_settings",
        _E,
        {},
        "DELETE",
        "/envelopes/e1/email_settings",
        {},
        {"envelope_id": "e1"},
    ),
    (
        "docusign.get_envelope_form_data",
        _E,
        {"envelopeId": "e1", "formData": [{"name": "n", "value": "v"}]},
        "GET",
        "/envelopes/e1/form_data",
        {},
        {"form_data": [{"name": "n", "value": "v"}]},
    ),
    (
        "docusign.get_envelope_lock",
        _E,
        _LOCK,
        "GET",
        "/envelopes/e1/lock",
        {},
        {
            "lock": {
                "lock_token": "lt",
                "lock_type": "edit",
                "locked_by_app": None,
                "locked_by_user": {"user_id": "u1", "user_name": None, "email": None},
                "locked_until_date_time": None,
                "lock_duration_in_seconds": None,
            }
        },
    ),
    (
        "docusign.create_envelope_lock",
        {**_E, "lock_duration_in_seconds": 600, "locked_by_app": "Constellation"},
        _LOCK,
        "POST",
        "/envelopes/e1/lock",
        {
            "json": {
                "lockType": "edit",
                "lockDurationInSeconds": "600",
                "lockedByApp": "Constellation",
            }
        },
        {},
    ),
    (
        "docusign.list_envelope_templates",
        {**_E, "include": "applied"},
        {"templates": [{"templateId": "t1", "name": "NDA"}]},
        "GET",
        "/envelopes/e1/templates",
        {"params": {"include": "applied"}},
        {
            "templates": [
                {
                    "template_id": "t1",
                    "name": "NDA",
                    "applied": None,
                    "document_id": None,
                    "document_name": None,
                    "uri": None,
                }
            ]
        },
    ),
    (
        "docusign.apply_envelope_templates",
        {
            **_E,
            "document_templates": [
                {"template_id": "t1", "document_id": "2", "document_start_page": 1}
            ],
        },
        {"documentTemplates": [{"templateId": "t1"}]},
        "POST",
        "/envelopes/e1/templates",
        {
            "json": {
                "documentTemplates": [
                    {"templateId": "t1", "documentId": "2", "documentStartPage": "1"}
                ]
            }
        },
        {"document_templates": [{"templateId": "t1"}]},
    ),
    (
        "docusign.remove_document_template",
        {**_ED, "template_id": "t1"},
        {},
        "DELETE",
        "/envelopes/e1/documents/2/templates/t1",
        {},
        {"deleted": True},
    ),
    (
        "docusign.create_sender_view",
        {**_E, "return_url": "https://r"},
        {"url": "https://v"},
        "POST",
        "/envelopes/e1/views/sender",
        {"json": {"returnUrl": "https://r"}},
        {"url": "https://v"},
    ),
    (
        "docusign.create_correct_view",
        {**_E, "return_url": "https://r"},
        {"url": "https://v"},
        "POST",
        "/envelopes/e1/views/correct",
        {"json": {"returnUrl": "https://r"}},
        {"url": "https://v"},
    ),
    (
        "docusign.revoke_correct_view",
        _E,
        {},
        "DELETE",
        "/envelopes/e1/views/correct",
        {},
        {"revoked": True},
    ),
    (
        "docusign.create_edit_view",
        {**_E, "return_url": "https://r"},
        {"url": "https://v"},
        "POST",
        "/envelopes/e1/views/edit",
        {"json": {"returnUrl": "https://r"}},
        {"url": "https://v"},
    ),
    (
        "docusign.create_shared_view",
        {
            **_E,
            "return_url": "https://r",
            "recipient_id": "1",
            "user_name": "Bo",
            "email": "b@x.com",
        },
        {"url": "https://v"},
        "POST",
        "/envelopes/e1/views/shared",
        {
            "json": {
                "returnUrl": "https://r",
                "recipientId": "1",
                "userName": "Bo",
                "email": "b@x.com",
            }
        },
        {"url": "https://v"},
    ),
    (
        "docusign.create_console_view",
        {**_A, "return_url": "https://r", "envelope_id": "e1"},
        {"url": "https://v"},
        "POST",
        "/accounts/a/views/console",
        {"json": {"returnUrl": "https://r", "envelopeId": "e1"}},
        {"url": "https://v"},
    ),
    (
        "docusign.list_envelope_attachments",
        _E,
        _ATT,
        "GET",
        "/envelopes/e1/attachments",
        {},
        {
            "attachments": [
                {
                    "attachment_id": "at1",
                    "attachment_type": None,
                    "label": None,
                    "name": "x.txt",
                    "access_control": None,
                }
            ]
        },
    ),
    (
        "docusign.add_envelope_attachments",
        {**_E, "attachments": [{"attachmentId": "at1", "data": "eA=="}]},
        _ATT,
        "PUT",
        "/envelopes/e1/attachments",
        {"json": {"attachments": [{"attachmentId": "at1", "data": "eA=="}]}},
        {},
    ),
    (
        "docusign.delete_envelope_attachments",
        {**_E, "attachment_ids": ["at1"]},
        {},
        "DELETE",
        "/envelopes/e1/attachments",
        {"json": {"attachments": [{"attachmentId": "at1"}]}},
        {"deleted": True},
    ),
    (
        "docusign.move_envelopes",
        {
            **_A,
            "to_folder_id": "recyclebin",
            "envelope_ids": ["e1"],
            "from_folder_id": "f1",
        },
        {},
        "PUT",
        "/accounts/a/folders/recyclebin",
        {"json": {"envelopeIds": ["e1"], "fromFolderId": "f1"}},
        {"moved": True},
    ),
    (
        "docusign.list_search_folder_envelopes",
        {**_A, "search_folder_id": "drafts", "include_recipients": True},
        {"folderItems": [{"envelopeId": "e1", "subject": "S"}], "totalRows": "1"},
        "GET",
        "/accounts/a/search_folders/drafts",
        {"params": {"count": "25", "include_recipients": "true"}},
        {"total_rows": "1"},
    ),
    (
        "docusign.create_template",
        {**_A, "name": "NDA", "shared": True, "documents": [{"documentId": "1"}]},
        {"templateId": "t9", "name": "NDA"},
        "POST",
        "/accounts/a/templates",
        {"json": {"name": "NDA", "shared": "true", "documents": [{"documentId": "1"}]}},
        {"template": {"template_id": "t9", "name": "NDA", "uri": None}},
    ),
    (
        "docusign.update_template",
        {**_T, "description": "d"},
        {"templateId": "t1"},
        "PUT",
        "/templates/t1",
        {"json": {"description": "d"}},
        {"template_id": "t1"},
    ),
    (
        "docusign.share_template_with_groups",
        {**_T, "group_ids": ["g1"]},
        {"groups": [{"groupId": "g1", "groupName": "Sales"}]},
        "PUT",
        "/templates/t1/groups",
        {"json": {"groups": [{"groupId": "g1"}]}},
        {
            "groups": [
                {
                    "group_id": "g1",
                    "group_name": "Sales",
                    "group_type": None,
                    "permission_profile_id": None,
                    "users_count": None,
                }
            ]
        },
    ),
    (
        "docusign.unshare_template_from_groups",
        {**_T, "group_ids": ["g1"]},
        {},
        "DELETE",
        "/templates/t1/groups",
        {"json": {"groups": [{"groupId": "g1"}]}},
        {"groups": []},
    ),
    (
        "docusign.get_template_notification",
        _T,
        _NOTE,
        "GET",
        "/templates/t1/notification",
        {},
        {"notification": _NOTE},
    ),
    (
        "docusign.update_template_notification",
        {**_T, "use_account_defaults": True},
        _NOTE,
        "PUT",
        "/templates/t1/notification",
        {"json": {"useAccountDefaults": "true"}},
        {},
    ),
    (
        "docusign.list_template_recipients",
        {**_T, "include_tabs": True},
        _RECIPS,
        "GET",
        "/templates/t1/recipients",
        {"params": {"include_tabs": "true"}},
        {"recipient_count": None},
    ),
    (
        "docusign.add_template_recipients",
        {**_T, "signers": _RECIPS["signers"]},
        _RECIPS,
        "POST",
        "/templates/t1/recipients",
        {"json": _RECIPS},
        {},
    ),
    (
        "docusign.update_template_recipients",
        {**_T, "signers": _RECIPS["signers"]},
        {"recipientUpdateResults": [{"recipientId": "1"}]},
        "PUT",
        "/templates/t1/recipients",
        {"json": _RECIPS},
        {"recipient_update_results": [{"recipientId": "1"}]},
    ),
    (
        "docusign.delete_template_recipient",
        _TR,
        {},
        "DELETE",
        "/templates/t1/recipients/1",
        {},
        {"deleted": True},
    ),
    (
        "docusign.get_template_recipient_tabs",
        _TR,
        _TABS,
        "GET",
        "/templates/t1/recipients/1/tabs",
        {},
        {"tabs": _TABS},
    ),
    (
        "docusign.create_template_recipient_tabs",
        {**_TR, "tabs": _TABS},
        _TABS,
        "POST",
        "/templates/t1/recipients/1/tabs",
        {"json": _TABS},
        {},
    ),
    (
        "docusign.update_template_recipient_tabs",
        {**_TR, "tabs": _TABS},
        _TABS,
        "PUT",
        "/templates/t1/recipients/1/tabs",
        {"json": _TABS},
        {},
    ),
    (
        "docusign.delete_template_recipient_tabs",
        {**_TR, "tabs": _TABS},
        _TABS,
        "DELETE",
        "/templates/t1/recipients/1/tabs",
        {"json": _TABS},
        {},
    ),
    (
        "docusign.get_template_recipient_document_visibility",
        _TR,
        _VIS,
        "GET",
        "/templates/t1/recipients/1/document_visibility",
        {},
        {},
    ),
    (
        "docusign.update_template_recipient_document_visibility",
        {**_TR, "document_visibility": [{"document_id": "2", "rights": "read_only"}]},
        _VIS,
        "PUT",
        "/templates/t1/recipients/1/document_visibility",
        {
            "json": {
                "documentVisibility": [
                    {
                        "recipientId": "1",
                        "documentId": "2",
                        "visible": "true",
                        "rights": "read_only",
                    }
                ]
            }
        },
        {},
    ),
    (
        "docusign.list_template_documents",
        _T,
        _TDOCS,
        "GET",
        "/templates/t1/documents",
        {},
        {"template_id": "t1"},
    ),
    (
        "docusign.add_template_documents",
        {**_T, "documents": [{"documentId": "2"}]},
        _TDOCS,
        "PUT",
        "/templates/t1/documents",
        {"json": {"documents": [{"documentId": "2"}]}},
        {},
    ),
    (
        "docusign.delete_template_documents",
        {**_T, "document_ids": ["2"]},
        _TDOCS,
        "DELETE",
        "/templates/t1/documents",
        {"json": {"documents": [{"documentId": "2"}]}},
        {"deleted": True},
    ),
    (
        "docusign.list_template_document_tabs",
        {**_TD, "page_number": 2},
        _TABS,
        "GET",
        "/templates/t1/documents/2/pages/2/tabs",
        {},
        {"tabs": _TABS},
    ),
    (
        "docusign.list_template_document_fields",
        _TD,
        {"documentFields": []},
        "GET",
        "/templates/t1/documents/2/fields",
        {},
        {"document_fields": []},
    ),
    (
        "docusign.list_template_document_pages",
        _TD,
        _PAGES,
        "GET",
        "/templates/t1/documents/2/pages",
        {"params": {"count": "25"}},
        {"document_id": "2"},
    ),
    (
        "docusign.rotate_template_page",
        {**_TD, "page_number": 1, "rotate": "right"},
        {},
        "PUT",
        "/templates/t1/documents/2/pages/1/page_image",
        {"json": {"rotate": "right"}},
        {"rotated": True},
    ),
    (
        "docusign.delete_template_page",
        {**_TD, "page_number": 1},
        {},
        "DELETE",
        "/templates/t1/documents/2/pages/1",
        {},
        {"deleted": True},
    ),
    (
        "docusign.list_template_custom_fields",
        _T,
        _FIELDS,
        "GET",
        "/templates/t1/custom_fields",
        {},
        {"text_custom_fields": _FIELDS["textCustomFields"]},
    ),
    (
        "docusign.create_template_custom_fields",
        {**_T, "text_custom_fields": _FIELDS["textCustomFields"]},
        _FIELDS,
        "POST",
        "/templates/t1/custom_fields",
        {"json": _FIELDS},
        {},
    ),
    (
        "docusign.update_template_custom_fields",
        {**_T, "text_custom_fields": _FIELDS["textCustomFields"]},
        _FIELDS,
        "PUT",
        "/templates/t1/custom_fields",
        {"json": _FIELDS},
        {},
    ),
    (
        "docusign.delete_template_custom_fields",
        {**_T, "text_custom_fields": _FIELDS["textCustomFields"]},
        _FIELDS,
        "DELETE",
        "/templates/t1/custom_fields",
        {"json": _FIELDS},
        {},
    ),
    ("docusign.get_template_lock", _T, _LOCK, "GET", "/templates/t1/lock", {}, {}),
    (
        "docusign.create_template_lock",
        _T,
        _LOCK,
        "POST",
        "/templates/t1/lock",
        {"json": {"lockType": "edit"}},
        {},
    ),
    (
        "docusign.create_template_edit_view",
        {**_T, "return_url": "https://r"},
        {"url": "https://v"},
        "POST",
        "/templates/t1/views/edit",
        {"json": {"returnUrl": "https://r"}},
        {"url": "https://v"},
    ),
    (
        "docusign.create_template_recipient_preview_view",
        {**_T, "return_url": "https://r", "recipient_id": "1"},
        {"url": "https://v"},
        "POST",
        "/templates/t1/views/recipient_preview",
        {"json": {"returnUrl": "https://r", "recipientId": "1"}},
        {"url": "https://v"},
    ),
    (
        "docusign.list_favorite_templates",
        _A,
        _FAV,
        "GET",
        "/accounts/a/favorite_templates",
        {},
        {"favorite_templates": [{"template_id": "t1", "favorited_date": None}]},
    ),
    (
        "docusign.add_favorite_templates",
        {**_A, "template_ids": ["t1"]},
        _FAV,
        "PUT",
        "/accounts/a/favorite_templates",
        {"json": {"favoriteTemplates": [{"templateId": "t1"}]}},
        {"templates_updated_count": 1},
    ),
    (
        "docusign.remove_favorite_templates",
        {**_A, "template_ids": ["t1"]},
        _FAV,
        "DELETE",
        "/accounts/a/favorite_templates",
        {"json": {"favoriteTemplates": [{"templateId": "t1"}]}},
        {},
    ),
    (
        "docusign.get_account",
        {**_A, "include_account_settings": True},
        {"accountName": "Acme"},
        "GET",
        "/accounts/a",
        {"params": {"include_account_settings": "true"}},
        {"account": {"accountName": "Acme"}},
    ),
    (
        "docusign.get_account_settings",
        _A,
        {"allowBulkSend": "true", "accountName": "Acme"},
        "GET",
        "/accounts/a/settings",
        {},
        {"settings": {"allowBulkSend": "true", "accountName": "Acme"}},
    ),
    (
        "docusign.list_supported_languages",
        _A,
        {"languages": [{"name": "English", "value": "en"}]},
        "GET",
        "/accounts/a/supported_languages",
        {},
        {"languages": [{"name": "English", "value": "en"}]},
    ),
    (
        "docusign.list_unsupported_file_types",
        _A,
        {"fileTypes": [{"fileExtension": "exe"}]},
        "GET",
        "/accounts/a/unsupported_file_types",
        {},
        {"file_types": [{"fileExtension": "exe"}]},
    ),
    (
        "docusign.get_notification_defaults",
        _A,
        {"apiEmailNotifications": {}},
        "GET",
        "/accounts/a/settings/notification_defaults",
        {},
        {"notification_defaults": {"apiEmailNotifications": {}}},
    ),
    (
        "docusign.list_account_custom_fields",
        _A,
        _FIELDS,
        "GET",
        "/accounts/a/custom_fields",
        {},
        {"text_custom_fields": _FIELDS["textCustomFields"]},
    ),
    (
        "docusign.list_permission_profiles",
        _A,
        {
            "permissionProfiles": [
                {"permissionProfileId": "p1", "permissionProfileName": "Sender"}
            ]
        },
        "GET",
        "/accounts/a/permission_profiles",
        {},
        {
            "permission_profiles": [
                {
                    "permission_profile_id": "p1",
                    "permission_profile_name": "Sender",
                    "user_count": None,
                    "modified_date_time": None,
                }
            ]
        },
    ),
    (
        "docusign.list_brands",
        _A,
        {
            "brands": [{"brandId": "b1", "brandName": "Acme"}],
            "senderBrandIdDefault": "b1",
        },
        "GET",
        "/accounts/a/brands",
        {},
        {"sender_brand_id_default": "b1"},
    ),
    (
        "docusign.get_brand",
        {**_A, "brand_id": "b1"},
        {"brandId": "b1"},
        "GET",
        "/accounts/a/brands/b1",
        {},
        {"brand": {"brandId": "b1"}},
    ),
    (
        "docusign.list_custom_tabs",
        {**_A, "custom_tab_only": True},
        {"tabs": [{"customTabId": "c1", "name": "PO"}]},
        "GET",
        "/accounts/a/tab_definitions",
        {"params": {"custom_tab_only": "true"}},
        {
            "custom_tabs": [
                {
                    "custom_tab_id": "c1",
                    "name": "PO",
                    "type": None,
                    "tab_label": None,
                    "last_modified": None,
                }
            ]
        },
    ),
    (
        "docusign.get_custom_tab",
        {**_A, "custom_tab_id": "c1"},
        {"customTabId": "c1"},
        "GET",
        "/accounts/a/tab_definitions/c1",
        {},
        {"custom_tab": {"customTabId": "c1"}},
    ),
    (
        "docusign.list_users",
        {**_A, "email": "a@x.com", "status": "Active"},
        {
            "users": [{"userId": "u1", "userName": "Ann", "email": "a@x.com"}],
            "totalSetSize": "1",
        },
        "GET",
        "/accounts/a/users",
        {"params": {"email": "a@x.com", "status": "Active", "count": "25"}},
        {"total_set_size": "1"},
    ),
    (
        "docusign.get_user_settings",
        {**_A, "user_id": "u1"},
        {"userSettings": {}},
        "GET",
        "/accounts/a/users/u1/settings",
        {},
        {"settings": {"userSettings": {}}},
    ),
    (
        "docusign.list_groups",
        {**_A, "search_text": "Sales"},
        {"groups": [{"groupId": "g1", "groupName": "Sales"}]},
        "GET",
        "/accounts/a/groups",
        {
            "params": {
                "search_text": "Sales",
                "count": "25",
                "include_usercount": "true",
            }
        },
        {
            "groups": [
                {
                    "group_id": "g1",
                    "group_name": "Sales",
                    "group_type": None,
                    "permission_profile_id": None,
                    "users_count": None,
                }
            ]
        },
    ),
    (
        "docusign.list_group_users",
        {**_A, "group_id": "g1"},
        {"users": [{"userId": "u1"}]},
        "GET",
        "/accounts/a/groups/g1/users",
        {"params": {"count": "25"}},
        {"group_id": "g1"},
    ),
    (
        "docusign.add_group_users",
        {**_A, "group_id": "g1", "user_ids": ["u1"]},
        {"users": [{"userId": "u1"}]},
        "PUT",
        "/accounts/a/groups/g1/users",
        {"json": {"users": [{"userId": "u1"}]}},
        {"group_id": "g1"},
    ),
    (
        "docusign.remove_group_users",
        {**_A, "group_id": "g1", "user_ids": ["u1"]},
        {},
        "DELETE",
        "/accounts/a/groups/g1/users",
        {"json": {"users": [{"userId": "u1"}]}},
        {"users": []},
    ),
    (
        "docusign.list_signing_groups",
        {**_A, "group_type": "sharedSigningGroup"},
        {"groups": [{"signingGroupId": "s1", "groupName": "Legal"}]},
        "GET",
        "/accounts/a/signing_groups",
        {"params": {"group_type": "sharedSigningGroup"}},
        {
            "signing_groups": [
                {
                    "signing_group_id": "s1",
                    "group_name": "Legal",
                    "group_email": None,
                    "group_type": None,
                    "modified": None,
                }
            ]
        },
    ),
    (
        "docusign.get_signing_group",
        {**_A, "signing_group_id": "s1"},
        {"signingGroupId": "s1"},
        "GET",
        "/accounts/a/signing_groups/s1",
        {},
        {"signing_group": {"signingGroupId": "s1"}},
    ),
    (
        "docusign.list_signing_group_users",
        {**_A, "signing_group_id": "s1"},
        {"users": [{"userName": "Ann", "email": "a@x.com"}]},
        "GET",
        "/accounts/a/signing_groups/s1/users",
        {},
        {"users": [{"user_name": "Ann", "email": "a@x.com"}]},
    ),
    (
        "docusign.list_powerforms",
        {**_A, "search_text": "W9"},
        {"powerForms": [{"powerFormId": "pf1", "name": "W9"}]},
        "GET",
        "/accounts/a/powerforms",
        {"params": {"search_text": "W9", "count": "25"}},
        {"result_set_size": None},
    ),
    (
        "docusign.get_powerform",
        {**_A, "powerform_id": "pf1"},
        {"powerFormId": "pf1"},
        "GET",
        "/accounts/a/powerforms/pf1",
        {},
        {"powerform": {"powerFormId": "pf1"}},
    ),
    (
        "docusign.get_powerform_form_data",
        {**_A, "powerform_id": "pf1", "from_date": "2026-01-01"},
        {"envelopes": [{"envelopeId": "e1"}]},
        "GET",
        "/accounts/a/powerforms/pf1/form_data",
        {"params": {"from_date": "2026-01-01", "data_layout": "Native"}},
        {"envelopes": [{"envelopeId": "e1"}]},
    ),
    (
        "docusign.list_bulk_send_lists",
        _A,
        {"bulkListSummaries": [{"bulkSendListId": "l1", "name": "Q3"}]},
        "GET",
        "/accounts/a/bulk_send_lists",
        {},
        {
            "bulk_send_lists": [
                {
                    "bulk_send_list_id": "l1",
                    "name": "Q3",
                    "created_by_user": None,
                    "created_date": None,
                }
            ]
        },
    ),
    (
        "docusign.get_bulk_send_list",
        {**_A, "bulk_send_list_id": "l1"},
        {"listId": "l1"},
        "GET",
        "/accounts/a/bulk_send_lists/l1",
        {},
        {"bulk_send_list": {"listId": "l1"}},
    ),
    (
        "docusign.create_bulk_send_list",
        {**_A, "name": "Q3", "bulk_copies": [{"recipients": []}]},
        {"listId": "l1"},
        "POST",
        "/accounts/a/bulk_send_lists",
        {"json": {"name": "Q3", "bulkCopies": [{"recipients": []}]}},
        {"bulk_send_list_id": "l1"},
    ),
    (
        "docusign.update_bulk_send_list",
        {**_A, "bulk_send_list_id": "l1", "name": "Q4", "bulk_copies": []},
        {"listId": "l1"},
        "PUT",
        "/accounts/a/bulk_send_lists/l1",
        {"json": {"name": "Q4", "bulkCopies": []}},
        {"bulk_send_list_id": "l1"},
    ),
    (
        "docusign.delete_bulk_send_list",
        {**_A, "bulk_send_list_id": "l1"},
        {},
        "DELETE",
        "/accounts/a/bulk_send_lists/l1",
        {},
        {"deleted": True},
    ),
    (
        "docusign.send_bulk_send_list",
        {
            **_A,
            "bulk_send_list_id": "l1",
            "envelope_or_template_id": "e1",
            "batch_name": "B",
        },
        {"batchId": "b1", "batchSize": "10"},
        "POST",
        "/accounts/a/bulk_send_lists/l1/send",
        {"json": {"envelopeOrTemplateId": "e1", "batchName": "B"}},
        {"batch_id": "b1", "batch_size": "10"},
    ),
    (
        "docusign.test_bulk_send_list",
        {**_A, "bulk_send_list_id": "l1", "envelope_or_template_id": "e1"},
        {"canBeSent": True},
        "POST",
        "/accounts/a/bulk_send_lists/l1/test",
        {"json": {"envelopeOrTemplateId": "e1"}},
        {"can_be_sent": True, "validation_errors": []},
    ),
    (
        "docusign.list_bulk_send_batches",
        {**_A, "status": "failed"},
        {"bulkBatchSummaries": [{"batchId": "b1", "failed": "2"}]},
        "GET",
        "/accounts/a/bulk_send_batch",
        {"params": {"status": "failed", "count": "25"}},
        {
            "batches": [
                {
                    "batch_id": "b1",
                    "batch_name": None,
                    "batch_size": None,
                    "sent": None,
                    "failed": "2",
                    "queued": None,
                    "submitted_date": None,
                    "action": None,
                    "action_status": None,
                }
            ]
        },
    ),
    (
        "docusign.get_bulk_send_batch",
        {**_A, "bulk_send_batch_id": "b1"},
        {"batchId": "b1"},
        "GET",
        "/accounts/a/bulk_send_batch/b1",
        {},
        {"batch": {"batchId": "b1"}},
    ),
    (
        "docusign.rename_bulk_send_batch",
        {**_A, "bulk_send_batch_id": "b1", "batch_name": "New"},
        {"batchName": "New"},
        "PUT",
        "/accounts/a/bulk_send_batch/b1",
        {"json": {"batchName": "New"}},
        {"batch": {"batchName": "New"}},
    ),
    (
        "docusign.list_bulk_send_batch_envelopes",
        {**_A, "bulk_send_batch_id": "b1"},
        {"envelopes": [{"envelopeId": "e1"}]},
        "GET",
        "/accounts/a/bulk_send_batch/b1/envelopes",
        {"params": {"count": "25"}},
        {"result_set_size": None},
    ),
    (
        "docusign.apply_bulk_send_batch_action",
        {**_A, "bulk_send_batch_id": "b1", "action": "void", "void_reason": "typo"},
        {"batchId": "b1"},
        "PUT",
        "/accounts/a/bulk_send_batch/b1/void",
        {"json": {"action": "void", "voidReason": "typo"}},
        {"batch": {"batchId": "b1"}},
    ),
]


def _workflow_cases(parent: str, base: dict, prefix: str) -> list:
    pid = f"{parent}_id"
    step = {**base, "workflow_step_id": "w1"}
    rules = [{"delay": "1.00:00:00"}]
    return [
        (
            f"docusign.get_{parent}_workflow",
            base,
            {"workflowStatus": "in_progress"},
            "GET",
            f"{prefix}/workflow",
            {},
            {"workflow": {"workflowStatus": "in_progress"}},
        ),
        (
            f"docusign.update_{parent}_workflow",
            {**base, "workflow_status": "paused", "workflow_steps": []},
            {"workflowStatus": "paused"},
            "PUT",
            f"{prefix}/workflow",
            {"json": {"workflowSteps": [], "workflowStatus": "paused"}},
            {"workflow": {"workflowStatus": "paused"}},
        ),
        (
            f"docusign.delete_{parent}_workflow",
            base,
            {},
            "DELETE",
            f"{prefix}/workflow",
            {},
            {"deleted": True, pid: base[pid]},
        ),
        (
            f"docusign.get_{parent}_scheduled_sending",
            base,
            {"status": "pending"},
            "GET",
            f"{prefix}/workflow/scheduledSending",
            {},
            {"scheduled_sending": {"status": "pending"}},
        ),
        (
            f"docusign.update_{parent}_scheduled_sending",
            {**base, "rules": [{"resumeDate": "2026-11-01T09:00:00Z"}]},
            {"status": "pending"},
            "PUT",
            f"{prefix}/workflow/scheduledSending",
            {"json": {"rules": [{"resumeDate": "2026-11-01T09:00:00Z"}]}},
            {"scheduled_sending": {"status": "pending"}},
        ),
        (
            f"docusign.delete_{parent}_scheduled_sending",
            base,
            {},
            "DELETE",
            f"{prefix}/workflow/scheduledSending",
            {},
            {"deleted": True},
        ),
        (
            f"docusign.create_{parent}_workflow_step",
            {
                **base,
                "action": "pause_before",
                "trigger_on_item": "routing_order",
                "item_id": "2",
            },
            {"workflowStepId": "w1"},
            "POST",
            f"{prefix}/workflow/steps",
            {
                "json": {
                    "action": "pause_before",
                    "triggerOnItem": "routing_order",
                    "itemId": "2",
                }
            },
            {"workflow_step": {"workflowStepId": "w1"}},
        ),
        (
            f"docusign.get_{parent}_workflow_step",
            step,
            {"workflowStepId": "w1"},
            "GET",
            f"{prefix}/workflow/steps/w1",
            {},
            {"workflow_step": {"workflowStepId": "w1"}},
        ),
        (
            f"docusign.update_{parent}_workflow_step",
            {**step, "item_id": "3"},
            {"workflowStepId": "w1"},
            "PUT",
            f"{prefix}/workflow/steps/w1",
            {"json": {"itemId": "3"}},
            {"workflow_step": {"workflowStepId": "w1"}},
        ),
        (
            f"docusign.delete_{parent}_workflow_step",
            step,
            {},
            "DELETE",
            f"{prefix}/workflow/steps/w1",
            {},
            {"deleted": True, "workflow_step_id": "w1"},
        ),
        (
            f"docusign.get_{parent}_delayed_routing",
            step,
            {"rules": rules},
            "GET",
            f"{prefix}/workflow/steps/w1/delayedRouting",
            {},
            {"delayed_routing": {"rules": rules}},
        ),
        (
            f"docusign.update_{parent}_delayed_routing",
            {**step, "rules": rules},
            {"rules": rules},
            "PUT",
            f"{prefix}/workflow/steps/w1/delayedRouting",
            {"json": {"rules": rules}},
            {"delayed_routing": {"rules": rules}},
        ),
        (
            f"docusign.delete_{parent}_delayed_routing",
            step,
            {},
            "DELETE",
            f"{prefix}/workflow/steps/w1/delayedRouting",
            {},
            {"deleted": True, "workflow_step_id": "w1"},
        ),
    ]


CASES.extend(_workflow_cases("envelope", _E, "/envelopes/e1"))
CASES.extend(_workflow_cases("template", _T, "/templates/t1"))
_SHARE = {
    "shareId": "s1",
    "envelopeId": "e1",
    "permission": "view",
    "agentUser": {"userId": "u2", "email": "b@x.com", "name": "Bo"},
}
_SHARE_OUT = {
    "share_id": "s1",
    "envelope_id": "e1",
    "permission": "view",
    "subject": None,
    "agent_user_id": "u2",
    "agent_name": "Bo",
    "agent_email": "b@x.com",
    "created_timestamp": None,
    "modified_timestamp": None,
}
_RULES = {"envelopeTransferRules": [{"envelopeTransferRuleId": "r1"}]}
_HTML = {"htmlDefinitions": ["<html/>"]}

CASES.extend(
    [
        (
            "docusign.list_envelope_shares",
            _E,
            {"shares": [_SHARE]},
            "GET",
            "/envelopes/e1/shares",
            {},
            {"shares": [_SHARE_OUT]},
        ),
        (
            "docusign.get_envelope_share",
            {**_E, "share_id": "s1"},
            _SHARE,
            "GET",
            "/envelopes/e1/shares/s1",
            {},
            {"share": _SHARE_OUT},
        ),
        (
            "docusign.create_envelope_shares",
            {**_E, "shares": [{"user_id": "u2", "permission": "view"}]},
            {"shares": [_SHARE]},
            "POST",
            "/envelopes/e1/shares",
            {
                "json": {
                    "shares": [{"agentUser": {"userId": "u2"}, "permission": "view"}]
                }
            },
            {"shares": [_SHARE_OUT]},
        ),
        (
            "docusign.update_envelope_shares",
            {**_E, "shares": [{"email": "b@x.com", "permission": "edit"}]},
            {"shares": [_SHARE]},
            "PUT",
            "/envelopes/e1/shares",
            {
                "json": {
                    "shares": [
                        {"agentUser": {"email": "b@x.com"}, "permission": "edit"}
                    ]
                }
            },
            {"shares": [_SHARE_OUT]},
        ),
        (
            "docusign.delete_envelope_shares",
            {**_E, "shares": [{"user_id": "u2"}]},
            {},
            "DELETE",
            "/envelopes/e1/shares",
            {"json": {"shares": [{"agentUser": {"userId": "u2"}}]}},
            {"deleted": True},
        ),
        (
            "docusign.update_envelope_share",
            {**_E, "share_id": "s1", "permission": "edit"},
            _SHARE,
            "PUT",
            "/envelopes/e1/shares/s1",
            {"json": {"permission": "edit"}},
            {"share": _SHARE_OUT},
        ),
        (
            "docusign.delete_envelope_share",
            {**_E, "share_id": "s1"},
            {},
            "DELETE",
            "/envelopes/e1/shares/s1",
            {},
            {"deleted": True, "share_id": "s1"},
        ),
        (
            "docusign.list_shared_envelopes",
            {**_A, "status": "sent", "count": 5},
            {"envelopes": [{"envelopeId": "e1"}], "totalSetSize": "1"},
            "GET",
            "/accounts/a/envelopes/shared",
            {"params": {"status": "sent", "count": "5"}},
            {"total_set_size": "1"},
        ),
        (
            "docusign.list_envelope_transfer_rules",
            _A,
            _RULES,
            "GET",
            "/accounts/a/envelopes/transfer_rules",
            {"params": {"count": "25"}},
            {"envelope_transfer_rules": _RULES["envelopeTransferRules"]},
        ),
        (
            "docusign.create_envelope_transfer_rule",
            {
                **_A,
                "event_type": "user_deactivated",
                "from_user_ids": ["u1"],
                "to_user_id": "u2",
                "enabled": True,
            },
            _RULES,
            "POST",
            "/accounts/a/envelopes/transfer_rules",
            {
                "json": {
                    "eventType": "user_deactivated",
                    "enabled": "true",
                    "toUser": {"userId": "u2"},
                    "fromUsers": [{"userId": "u1"}],
                    "fromGroups": [],
                }
            },
            {"envelope_transfer_rules": _RULES["envelopeTransferRules"]},
        ),
        (
            "docusign.update_envelope_transfer_rule",
            {**_A, "envelope_transfer_rule_id": "r1", "enabled": False},
            {"envelopeTransferRuleId": "r1"},
            "PUT",
            "/accounts/a/envelopes/transfer_rules/r1",
            {"json": {"enabled": "false"}},
            {"envelope_transfer_rule": {"envelopeTransferRuleId": "r1"}},
        ),
        (
            "docusign.update_envelope_transfer_rules",
            {**_A, "envelope_transfer_rules": _RULES["envelopeTransferRules"]},
            _RULES,
            "PUT",
            "/accounts/a/envelopes/transfer_rules",
            {"json": _RULES},
            {"envelope_transfer_rules": _RULES["envelopeTransferRules"]},
        ),
        (
            "docusign.delete_envelope_transfer_rule",
            {**_A, "envelope_transfer_rule_id": "r1"},
            {},
            "DELETE",
            "/accounts/a/envelopes/transfer_rules/r1",
            {},
            {"deleted": True, "envelope_transfer_rule_id": "r1"},
        ),
        (
            "docusign.delete_recipients",
            {**_E, "signers": [{"recipientId": "1"}]},
            {"signers": [{"recipientId": "1"}]},
            "DELETE",
            "/envelopes/e1/recipients",
            {"json": {"signers": [{"recipientId": "1"}]}},
            {"deleted": True},
        ),
        (
            "docusign.update_recipients_document_visibility",
            {
                **_E,
                "document_visibility": [
                    {"recipient_id": "1", "document_id": "2", "visible": False}
                ],
            },
            _VIS,
            "PUT",
            "/envelopes/e1/recipients/document_visibility",
            {
                "json": {
                    "documentVisibility": [
                        {"recipientId": "1", "documentId": "2", "visible": "false"}
                    ]
                }
            },
            {},
        ),
        (
            "docusign.update_envelope_attachment",
            {**_E, "attachment_id": "at1", "name": "x.txt", "data": "eA=="},
            _ATT,
            "PUT",
            "/envelopes/e1/attachments/at1",
            {"json": {"name": "x.txt", "data": "eA==", "attachmentId": "at1"}},
            {"envelope_id": "e1"},
        ),
        (
            "docusign.get_envelope_docgen_form_fields",
            _E,
            {"docGenFormFields": [{"documentId": "2"}]},
            "GET",
            "/envelopes/e1/docGenFormFields",
            {},
            {"docgen_form_fields": [{"documentId": "2"}]},
        ),
        (
            "docusign.update_envelope_docgen_form_fields",
            {
                **_E,
                "docgen_form_fields": [{"documentId": "2"}],
                "update_docgen_formfields_only": True,
            },
            {"docGenFormFields": [{"documentId": "2"}]},
            "PUT",
            "/envelopes/e1/docGenFormFields",
            {
                "json": {"docGenFormFields": [{"documentId": "2"}]},
                "params": {"update_docgen_formfields_only": "true"},
            },
            {"docgen_form_fields": [{"documentId": "2"}]},
        ),
        (
            "docusign.get_envelope_responsive_html_preview",
            {**_E, "source": "document", "max_screen_width": 600},
            _HTML,
            "POST",
            "/envelopes/e1/responsive_html_preview",
            {"json": {"maxScreenWidth": "600", "source": "document"}},
            {"html_definitions": ["<html/>"]},
        ),
        (
            "docusign.get_document_responsive_html_preview",
            {**_ED, "source": "document", "show_mobile_optimized_toggle": True},
            _HTML,
            "POST",
            "/envelopes/e1/documents/2/responsive_html_preview",
            {"json": {"source": "document", "showMobileOptimizedToggle": "true"}},
            {"html_definitions": ["<html/>"]},
        ),
        (
            "docusign.create_identity_manual_review_view",
            _ER,
            {"url": "https://v"},
            "POST",
            "/envelopes/e1/recipients/1/views/identity_manual_review",
            {},
            {"url": "https://v"},
        ),
        (
            "docusign.create_template_document_tabs",
            {**_TD, "tabs": _TABS},
            _TABS,
            "POST",
            "/templates/t1/documents/2/tabs",
            {"json": _TABS},
            {"tabs": _TABS},
        ),
        (
            "docusign.update_template_document_tabs",
            {**_TD, "tabs": _TABS},
            _TABS,
            "PUT",
            "/templates/t1/documents/2/tabs",
            {"json": _TABS},
            {"tabs": _TABS},
        ),
        (
            "docusign.delete_template_document_tabs",
            {**_TD, "tabs": _TABS},
            _TABS,
            "DELETE",
            "/templates/t1/documents/2/tabs",
            {"json": _TABS},
            {"tabs": _TABS},
        ),
        (
            "docusign.create_template_document_fields",
            {**_TD, "document_fields": [{"name": "k", "value": "v"}]},
            {"documentFields": [{"name": "k", "value": "v"}]},
            "POST",
            "/templates/t1/documents/2/fields",
            {"json": {"documentFields": [{"name": "k", "value": "v"}]}},
            {"document_fields": [{"name": "k", "value": "v"}]},
        ),
        (
            "docusign.update_template_document_fields",
            {**_TD, "document_fields": [{"name": "k", "value": "w"}]},
            {"documentFields": [{"name": "k", "value": "w"}]},
            "PUT",
            "/templates/t1/documents/2/fields",
            {"json": {"documentFields": [{"name": "k", "value": "w"}]}},
            {"document_id": "2"},
        ),
        (
            "docusign.delete_template_document_fields",
            {**_TD, "document_fields": [{"name": "k"}]},
            {},
            "DELETE",
            "/templates/t1/documents/2/fields",
            {"json": {"documentFields": [{"name": "k", "value": None}]}},
            {"document_fields": []},
        ),
        (
            "docusign.delete_template_recipients",
            {**_T, "carbon_copies": [{"recipientId": "2"}]},
            {"carbonCopies": [{"recipientId": "2"}]},
            "DELETE",
            "/templates/t1/recipients",
            {"json": {"carbonCopies": [{"recipientId": "2"}]}},
            {"deleted": True},
        ),
        (
            "docusign.update_template_recipients_document_visibility",
            {
                **_T,
                "document_visibility": [
                    {"recipient_id": "1", "document_id": "2", "rights": "read_only"}
                ],
            },
            _VIS,
            "PUT",
            "/templates/t1/recipients/document_visibility",
            {
                "json": {
                    "documentVisibility": [
                        {
                            "recipientId": "1",
                            "documentId": "2",
                            "visible": "true",
                            "rights": "read_only",
                        }
                    ]
                }
            },
            {},
        ),
        (
            "docusign.get_template_html_definitions",
            {**_T, "document_id": "2"},
            _HTML,
            "GET",
            "/templates/t1/documents/2/html_definitions",
            {},
            {"html_definitions": ["<html/>"]},
        ),
        (
            "docusign.get_template_responsive_html_preview",
            {**_T, "source": "document"},
            _HTML,
            "POST",
            "/templates/t1/responsive_html_preview",
            {"json": {"source": "document"}},
            {"html_definitions": ["<html/>"]},
        ),
        (
            "docusign.get_template_document_responsive_html_preview",
            {**_TD, "source": "document"},
            _HTML,
            "POST",
            "/templates/t1/documents/2/responsive_html_preview",
            {"json": {"source": "document"}},
            {"html_definitions": ["<html/>"]},
        ),
        (
            "docusign.update_template_auto_match",
            {**_A, "templates": [{"template_id": "t1", "auto_match": False}]},
            {"templates": [{"templateId": "t1", "autoMatch": "false"}]},
            "PUT",
            "/accounts/a/templates/auto_match",
            {"json": {"templates": [{"templateId": "t1", "autoMatch": "false"}]}},
            {"templates": [{"template_id": "t1", "auto_match": "false"}]},
        ),
    ]
)
_U = {**_A, "user_id": "u1"}
_GROUP = {"groupId": "g1", "groupName": "Ops"}
_GROUP_OUT = {
    "group_id": "g1",
    "group_name": "Ops",
    "group_type": None,
    "permission_profile_id": None,
    "users_count": None,
}
_SIG = {"signatureId": "sg1", "signatureName": "Ann"}
_AUTH = {"authorizationId": "au1", "permission": "Send"}
_STORAGE = {"storageProviders": [{"serviceId": "box", "service": "Box"}]}


def _signature_cases(owner: str, base: dict, prefix: str) -> list:
    key = "userSignatures" if owner == "user" else "accountSignatures"
    sig = {**base, "signature_id": "sg1"}
    return [
        (
            f"docusign.list_{owner}_signatures",
            {**base, "stamp_type": "signature"},
            {key: [_SIG]},
            "GET",
            f"{prefix}/signatures",
            {"params": {"stamp_type": "signature"}},
            {"signatures": [_SIG]},
        ),
        (
            f"docusign.get_{owner}_signature",
            sig,
            _SIG,
            "GET",
            f"{prefix}/signatures/sg1",
            {},
            {"signature": _SIG},
        ),
        (
            f"docusign.create_{owner}_signatures",
            {**base, "signatures": [{"signatureName": "Ann"}]},
            {key: [_SIG]},
            "POST",
            f"{prefix}/signatures",
            {"json": {key: [{"signatureName": "Ann"}]}},
            {"signatures": [_SIG]},
        ),
        (
            f"docusign.update_{owner}_signatures",
            {**base, "signatures": [_SIG]},
            {key: [_SIG]},
            "PUT",
            f"{prefix}/signatures",
            {"json": {key: [_SIG]}},
            {"signatures": [_SIG]},
        ),
        (
            f"docusign.update_{owner}_signature",
            {**sig, "signature_font": "Mistral", "close_existing_signature": True},
            _SIG,
            "PUT",
            f"{prefix}/signatures/sg1",
            {
                "json": {"signatureFont": "Mistral"},
                "params": {"close_existing_signature": "true"},
            },
            {"signature": _SIG},
        ),
        (
            f"docusign.delete_{owner}_signature",
            sig,
            {},
            "DELETE",
            f"{prefix}/signatures/sg1",
            {},
            {"deleted": True, "signature_id": "sg1"},
        ),
        (
            f"docusign.delete_{owner}_signature_image",
            {**sig, "image_type": "initials_image"},
            _SIG,
            "DELETE",
            f"{prefix}/signatures/sg1/initials_image",
            {},
            {"deleted": True, "signature": _SIG},
        ),
    ]


CASES.extend(_signature_cases("user", _U, "/accounts/a/users/u1"))
CASES.extend(_signature_cases("account", _A, "/accounts/a"))
CASES.extend(
    [
        (
            "docusign.create_users",
            {**_A, "new_users": [{"userName": "Ann", "email": "a@x.com"}]},
            {
                "newUsers": [
                    {"userId": "u9", "apiPassword": "secret", "email": "a@x.com"}
                ]
            },
            "POST",
            "/accounts/a/users",
            {"json": {"newUsers": [{"userName": "Ann", "email": "a@x.com"}]}},
            {"new_users": [{"userId": "u9", "email": "a@x.com"}]},
        ),
        (
            "docusign.update_users",
            {**_A, "users": [{"userId": "u1", "jobTitle": "CFO"}]},
            {"users": [{"userId": "u1", "password": "x"}]},
            "PUT",
            "/accounts/a/users",
            {"json": {"users": [{"userId": "u1", "jobTitle": "CFO"}]}},
            {"users": [{"userId": "u1"}]},
        ),
        (
            "docusign.update_user",
            {**_U, "job_title": "CFO", "allow_all_languages": True},
            {"userId": "u1", "jobTitle": "CFO", "password": "x"},
            "PUT",
            "/accounts/a/users/u1",
            {"json": {"jobTitle": "CFO"}, "params": {"allow_all_languages": "true"}},
            {"user": {"userId": "u1", "jobTitle": "CFO"}},
        ),
        (
            "docusign.close_users",
            {**_A, "user_ids": ["u1"], "delete": "Groups"},
            {"users": [{"userId": "u1", "userStatus": "closed"}]},
            "DELETE",
            "/accounts/a/users",
            {"json": {"users": [{"userId": "u1"}]}, "params": {"delete": "Groups"}},
            {},
        ),
        (
            "docusign.update_user_settings",
            {**_U, "settings": {"userSettings": [{"name": "locale", "value": "en"}]}},
            {},
            "PUT",
            "/accounts/a/users/u1/settings",
            {"json": {"userSettings": [{"name": "locale", "value": "en"}]}},
            {"updated": True, "user_id": "u1"},
        ),
        (
            "docusign.update_user_profile",
            {**_U, "profile": {"title": "CEO"}},
            {},
            "PUT",
            "/accounts/a/users/u1/profile",
            {"json": {"title": "CEO"}},
            {"updated": True},
        ),
        (
            "docusign.delete_user_profile_image",
            _U,
            {},
            "DELETE",
            "/accounts/a/users/u1/profile/image",
            {},
            {"deleted": True, "user_id": "u1"},
        ),
        (
            "docusign.list_user_custom_settings",
            {**_U, "settings_key": "app"},
            {"customSettings": [{"name": "k", "value": "v"}]},
            "GET",
            "/accounts/a/users/u1/custom_settings",
            {},
            {"custom_settings": [{"name": "k", "value": "v"}]},
        ),
        (
            "docusign.update_user_custom_settings",
            {**_U, "custom_settings": [{"name": "k", "value": "v"}]},
            {"customSettings": [{"name": "k", "value": "v"}]},
            "PUT",
            "/accounts/a/users/u1/custom_settings",
            {"json": {"customSettings": [{"name": "k", "value": "v"}]}},
            {"user_id": "u1"},
        ),
        (
            "docusign.delete_user_custom_settings",
            {**_U, "names": ["k"]},
            {},
            "DELETE",
            "/accounts/a/users/u1/custom_settings",
            {"json": {"customSettings": [{"name": "k"}]}},
            {"custom_settings": []},
        ),
        (
            "docusign.create_groups",
            {**_A, "groups": [{"groupName": "Ops"}]},
            {"groups": [_GROUP]},
            "POST",
            "/accounts/a/groups",
            {"json": {"groups": [{"groupName": "Ops"}]}},
            {"groups": [_GROUP_OUT]},
        ),
        (
            "docusign.update_groups",
            {**_A, "groups": [_GROUP]},
            {"groups": [_GROUP]},
            "PUT",
            "/accounts/a/groups",
            {"json": {"groups": [_GROUP]}},
            {"groups": [_GROUP_OUT]},
        ),
        (
            "docusign.delete_groups",
            {**_A, "group_ids": ["g1"]},
            {"groups": [{"groupId": "g1"}]},
            "DELETE",
            "/accounts/a/groups",
            {"json": {"groups": [{"groupId": "g1"}]}},
            {"deleted": True},
        ),
        (
            "docusign.list_group_brands",
            {**_A, "group_id": "g1"},
            {"brandOptions": [{"brandId": "b1", "brandName": "Main"}]},
            "GET",
            "/accounts/a/groups/g1/brands",
            {},
            {"brands": [{"brand_id": "b1", "brand_name": "Main"}]},
        ),
        (
            "docusign.add_group_brands",
            {**_A, "group_id": "g1", "brand_ids": ["b1"]},
            {"brandOptions": []},
            "PUT",
            "/accounts/a/groups/g1/brands",
            {"json": {"brands": [{"brandId": "b1"}]}},
            {"group_id": "g1"},
        ),
        (
            "docusign.remove_group_brands",
            {**_A, "group_id": "g1", "brand_ids": ["b1"]},
            {},
            "DELETE",
            "/accounts/a/groups/g1/brands",
            {"json": {"brands": [{"brandId": "b1"}]}},
            {"brands": []},
        ),
        (
            "docusign.create_signing_groups",
            {**_A, "signing_groups": [{"groupName": "Legal"}]},
            {"groups": [{"signingGroupId": "s1"}]},
            "POST",
            "/accounts/a/signing_groups",
            {"json": {"groups": [{"groupName": "Legal"}]}},
            {"signing_groups": [{"signingGroupId": "s1"}]},
        ),
        (
            "docusign.update_signing_groups",
            {**_A, "signing_groups": [{"signingGroupId": "s1"}]},
            {"groups": [{"signingGroupId": "s1"}]},
            "PUT",
            "/accounts/a/signing_groups",
            {"json": {"groups": [{"signingGroupId": "s1"}]}},
            {"signing_groups": [{"signingGroupId": "s1"}]},
        ),
        (
            "docusign.update_signing_group",
            {**_A, "signing_group_id": "s1", "group_name": "Legal"},
            {"signingGroupId": "s1"},
            "PUT",
            "/accounts/a/signing_groups/s1",
            {"json": {"groupName": "Legal"}},
            {"signing_group": {"signingGroupId": "s1"}},
        ),
        (
            "docusign.delete_signing_groups",
            {**_A, "signing_group_ids": ["s1"]},
            {"groups": []},
            "DELETE",
            "/accounts/a/signing_groups",
            {"json": {"groups": [{"signingGroupId": "s1"}]}},
            {"deleted": True},
        ),
        (
            "docusign.add_signing_group_users",
            {
                **_A,
                "signing_group_id": "s1",
                "users": [{"user_name": "Ann", "email": "a@x.com"}],
            },
            {"users": [{"userName": "Ann", "email": "a@x.com"}]},
            "PUT",
            "/accounts/a/signing_groups/s1/users",
            {"json": {"users": [{"userName": "Ann", "email": "a@x.com"}]}},
            {"users": [{"user_name": "Ann", "email": "a@x.com"}]},
        ),
        (
            "docusign.remove_signing_group_users",
            {**_A, "signing_group_id": "s1", "users": [{"email": "a@x.com"}]},
            {"users": []},
            "DELETE",
            "/accounts/a/signing_groups/s1/users",
            {"json": {"users": [{"email": "a@x.com"}]}},
            {"users": []},
        ),
        (
            "docusign.get_contact",
            {**_A, "contact_id": "c1", "cloud_provider": "rooms"},
            {"contacts": [{"contactId": "c1"}]},
            "GET",
            "/accounts/a/contacts/c1",
            {"params": {"cloud_provider": "rooms"}},
            {"contacts": [{"contactId": "c1"}]},
        ),
        (
            "docusign.create_contacts",
            {**_A, "contacts": [{"name": "Ann"}]},
            {"contacts": [{"contactId": "c1"}]},
            "POST",
            "/accounts/a/contacts",
            {"json": {"contactList": [{"name": "Ann"}]}},
            {"contacts": [{"contactId": "c1"}]},
        ),
        (
            "docusign.update_contacts",
            {**_A, "contacts": [{"contactId": "c1", "name": "Ann B"}]},
            {"contacts": [{"contactId": "c1"}]},
            "PUT",
            "/accounts/a/contacts",
            {"json": {"contactList": [{"contactId": "c1", "name": "Ann B"}]}},
            {"contacts": [{"contactId": "c1"}]},
        ),
        (
            "docusign.delete_contacts",
            {**_A, "contact_ids": ["c1"]},
            {"contacts": []},
            "DELETE",
            "/accounts/a/contacts",
            {"json": {"contactList": [{"contactId": "c1"}]}},
            {"deleted": True},
        ),
        (
            "docusign.delete_contact",
            {**_A, "contact_id": "c1"},
            {},
            "DELETE",
            "/accounts/a/contacts/c1",
            {},
            {"deleted": True, "contact_id": "c1"},
        ),
        (
            "docusign.list_user_authorizations",
            {**_U, "active_only": True},
            {"authorizations": [_AUTH], "totalSetSize": "1"},
            "GET",
            "/accounts/a/users/u1/authorizations",
            {"params": {"active_only": "true", "count": "25"}},
            {"authorizations": [_AUTH], "total_set_size": "1"},
        ),
        (
            "docusign.list_agent_user_authorizations",
            _U,
            {"authorizations": [_AUTH]},
            "GET",
            "/accounts/a/users/u1/authorizations/agent",
            {"params": {"count": "25"}},
            {"authorizations": [_AUTH]},
        ),
        (
            "docusign.get_user_authorization",
            {**_U, "authorization_id": "au1"},
            _AUTH,
            "GET",
            "/accounts/a/users/u1/authorization/au1",
            {},
            {"authorization": _AUTH},
        ),
        (
            "docusign.create_user_authorization",
            {**_U, "agent_user_id": "u2", "permission": "Send"},
            _AUTH,
            "POST",
            "/accounts/a/users/u1/authorization",
            {"json": {"agentUser": {"userId": "u2"}, "permission": "Send"}},
            {"authorization": _AUTH},
        ),
        (
            "docusign.create_user_authorizations",
            {**_U, "authorizations": [{"permission": "Sign"}]},
            {"results": [_AUTH]},
            "POST",
            "/accounts/a/users/u1/authorizations",
            {"json": {"authorizations": [{"permission": "Sign"}]}},
            {"results": [_AUTH]},
        ),
        (
            "docusign.update_user_authorization",
            {**_U, "authorization_id": "au1", "end_date": "2027-01-01"},
            _AUTH,
            "PUT",
            "/accounts/a/users/u1/authorization/au1",
            {"json": {"endDate": "2027-01-01"}},
            {"authorization": _AUTH},
        ),
        (
            "docusign.delete_user_authorization",
            {**_U, "authorization_id": "au1"},
            {},
            "DELETE",
            "/accounts/a/users/u1/authorization/au1",
            {},
            {"deleted": True, "authorization_id": "au1"},
        ),
        (
            "docusign.delete_user_authorizations",
            {**_U, "authorization_ids": ["au1"]},
            {"results": []},
            "DELETE",
            "/accounts/a/users/u1/authorizations",
            {"json": {"authorizations": ["au1"]}},
            {"deleted": True},
        ),
        (
            "docusign.list_cloud_storage_providers",
            {**_U, "redirect_url": "https://r"},
            _STORAGE,
            "GET",
            "/accounts/a/users/u1/cloud_storage",
            {"params": {"redirectUrl": "https://r"}},
            {"storage_providers": _STORAGE["storageProviders"]},
        ),
        (
            "docusign.get_cloud_storage_provider",
            {**_U, "service_id": "box"},
            _STORAGE,
            "GET",
            "/accounts/a/users/u1/cloud_storage/box",
            {},
            {"storage_providers": _STORAGE["storageProviders"]},
        ),
        (
            "docusign.connect_cloud_storage_providers",
            {**_U, "storage_providers": [{"service": "box"}]},
            _STORAGE,
            "POST",
            "/accounts/a/users/u1/cloud_storage",
            {"json": {"storageProviders": [{"service": "box"}]}},
            {"storage_providers": _STORAGE["storageProviders"]},
        ),
        (
            "docusign.disconnect_cloud_storage_providers",
            {**_U, "service_ids": ["box"]},
            _STORAGE,
            "DELETE",
            "/accounts/a/users/u1/cloud_storage",
            {"json": {"storageProviders": [{"serviceId": "box"}]}},
            {"deleted": True},
        ),
        (
            "docusign.disconnect_cloud_storage_provider",
            {**_U, "service_id": "box"},
            {},
            "DELETE",
            "/accounts/a/users/u1/cloud_storage/box",
            {},
            {"deleted": True, "service_id": "box"},
        ),
        (
            "docusign.list_cloud_storage_items",
            {
                **_U,
                "service_id": "box",
                "order_by": "name",
                "sky_drive_skip_token": "ignored",
            },
            {"id": "root", "items": [{"name": "a.pdf"}]},
            "GET",
            "/accounts/a/users/u1/cloud_storage/box/folders",
            {"params": {"order_by": "name", "count": "25"}},
            {"id": "root", "items": [{"name": "a.pdf"}]},
        ),
        (
            "docusign.get_cloud_storage_folder",
            {
                **_U,
                "service_id": "onedrive",
                "folder_id": "f1",
                "sky_drive_skip_token": "s1",
                "cloud_storage_folderid_plain": "p1,p2",
            },
            {"id": "f1", "items": [], "skyDriveSkipToken": "s2"},
            "GET",
            "/accounts/a/users/u1/cloud_storage/onedrive/folders/f1",
            {
                "params": {
                    "sky_drive_skip_token": "s1",
                    "cloud_storage_folderid_plain": "p1,p2",
                    "count": "25",
                }
            },
            {"id": "f1", "sky_drive_skip_token": "s2"},
        ),
    ]
)
_BRANDS = {"brands": [{"brandId": "b1", "brandName": "Main"}]}
_BRANDS_OUT = [
    {
        "brand_id": "b1",
        "brand_name": "Main",
        "brand_company": None,
        "is_sending_default": None,
        "is_signing_default": None,
    }
]
_B = {**_A, "brand_id": "b1"}
_WM = {"watermarkText": "DRAFT", "enabled": "true"}

CASES.extend(
    [
        (
            "docusign.create_brand",
            {**_A, "brand_name": "Main", "is_sending_default": True},
            _BRANDS,
            "POST",
            "/accounts/a/brands",
            {"json": {"isSendingDefault": True, "brandName": "Main"}},
            {"brands": _BRANDS_OUT},
        ),
        (
            "docusign.update_brand",
            {**_B, "brand_company": "Acme", "replace_brand": True},
            {"brandId": "b1"},
            "PUT",
            "/accounts/a/brands/b1",
            {"json": {"brandCompany": "Acme"}, "params": {"replace_brand": "true"}},
            {"brand": {"brandId": "b1"}},
        ),
        (
            "docusign.delete_brand",
            _B,
            {},
            "DELETE",
            "/accounts/a/brands/b1",
            {},
            {"deleted": True, "brand_id": "b1"},
        ),
        (
            "docusign.delete_brands",
            {**_A, "brand_ids": ["b1"]},
            _BRANDS,
            "DELETE",
            "/accounts/a/brands",
            {"json": {"brands": [{"brandId": "b1"}]}},
            {"deleted": True, "brands": _BRANDS_OUT},
        ),
        (
            "docusign.delete_brand_logo",
            {**_B, "logo_type": "email"},
            {},
            "DELETE",
            "/accounts/a/brands/b1/logos/email",
            {},
            {"deleted": True, "logo_type": "email"},
        ),
        (
            "docusign.list_brand_resources",
            _B,
            {"resourcesContentTypes": [{"type": "email"}]},
            "GET",
            "/accounts/a/brands/b1/resources",
            {},
            {"resource_content_types": [{"type": "email"}]},
        ),
        (
            "docusign.create_account_custom_field",
            {**_A, "name": "Region", "list_items": ["EU"], "required": True},
            {"listCustomFields": [{"name": "Region"}]},
            "POST",
            "/accounts/a/custom_fields",
            {"json": {"name": "Region", "listItems": ["EU"], "required": "true"}},
            {"list_custom_fields": [{"name": "Region"}]},
        ),
        (
            "docusign.update_account_custom_field",
            {**_A, "custom_field_id": "9", "show": False, "apply_to_templates": True},
            {"textCustomFields": [{"fieldId": "9"}]},
            "PUT",
            "/accounts/a/custom_fields/9",
            {"json": {"show": "false"}, "params": {"apply_to_templates": "true"}},
            {"text_custom_fields": [{"fieldId": "9"}]},
        ),
        (
            "docusign.delete_account_custom_field",
            {**_A, "custom_field_id": "9"},
            {},
            "DELETE",
            "/accounts/a/custom_fields/9",
            {},
            {"deleted": True, "custom_field_id": "9"},
        ),
        (
            "docusign.create_custom_tab",
            {**_A, "custom_tab": {"name": "PO", "type": "text"}},
            {"customTabId": "c1"},
            "POST",
            "/accounts/a/tab_definitions",
            {"json": {"name": "PO", "type": "text"}},
            {"custom_tab": {"customTabId": "c1"}},
        ),
        (
            "docusign.update_custom_tab",
            {**_A, "custom_tab_id": "c1", "custom_tab": {"bold": "true"}},
            {"customTabId": "c1"},
            "PUT",
            "/accounts/a/tab_definitions/c1",
            {"json": {"bold": "true"}},
            {"custom_tab": {"customTabId": "c1"}},
        ),
        (
            "docusign.delete_custom_tab",
            {**_A, "custom_tab_id": "c1"},
            {},
            "DELETE",
            "/accounts/a/tab_definitions/c1",
            {},
            {"deleted": True, "custom_tab_id": "c1"},
        ),
        (
            "docusign.get_permission_profile",
            {**_A, "permission_profile_id": "p1", "include": "users"},
            {"permissionProfileId": "p1"},
            "GET",
            "/accounts/a/permission_profiles/p1",
            {"params": {"include": "users"}},
            {"permission_profile": {"permissionProfileId": "p1"}},
        ),
        (
            "docusign.create_permission_profile",
            {**_A, "permission_profile_name": "Senders"},
            {"permissionProfileId": "p2"},
            "POST",
            "/accounts/a/permission_profiles",
            {"json": {"permissionProfileName": "Senders", "settings": {}}},
            {"permission_profile": {"permissionProfileId": "p2"}},
        ),
        (
            "docusign.update_permission_profile",
            {
                **_A,
                "permission_profile_id": "p1",
                "settings": {"canSendEnvelope": "true"},
            },
            {"permissionProfileId": "p1"},
            "PUT",
            "/accounts/a/permission_profiles/p1",
            {"json": {"settings": {"canSendEnvelope": "true"}}},
            {"permission_profile": {"permissionProfileId": "p1"}},
        ),
        (
            "docusign.delete_permission_profile",
            {**_A, "permission_profile_id": "p1", "move_users_to": "p2"},
            {},
            "DELETE",
            "/accounts/a/permission_profiles/p1",
            {"params": {"move_users_to": "p2"}},
            {"deleted": True, "permission_profile_id": "p1"},
        ),
        (
            "docusign.create_powerform",
            {
                **_A,
                "template_id": "t1",
                "name": "Intake",
                "signing_mode": "direct",
                "is_active": True,
                "uses_remaining": 10,
            },
            {"powerFormId": "pf1"},
            "POST",
            "/accounts/a/powerforms",
            {
                "json": {
                    "name": "Intake",
                    "signingMode": "direct",
                    "usesRemaining": "10",
                    "isActive": "true",
                    "templateId": "t1",
                }
            },
            {"powerform": {"powerFormId": "pf1"}},
        ),
        (
            "docusign.update_powerform",
            {**_A, "powerform_id": "pf1", "is_active": False},
            {"powerFormId": "pf1"},
            "PUT",
            "/accounts/a/powerforms/pf1",
            {"json": {"isActive": "false"}},
            {"powerform": {"powerFormId": "pf1"}},
        ),
        (
            "docusign.delete_powerform",
            {**_A, "powerform_id": "pf1"},
            {},
            "DELETE",
            "/accounts/a/powerforms/pf1",
            {},
            {"deleted": True, "powerform_id": "pf1"},
        ),
        (
            "docusign.delete_powerforms",
            {**_A, "powerform_ids": ["pf1"]},
            {"powerForms": [{"powerFormId": "pf1"}]},
            "DELETE",
            "/accounts/a/powerforms",
            {"json": {"powerForms": [{"powerFormId": "pf1"}]}},
            {"deleted": True},
        ),
        (
            "docusign.list_powerform_senders",
            _A,
            {"powerFormSenders": [{"userId": "u1", "userName": "Ann"}]},
            "GET",
            "/accounts/a/powerforms/senders",
            {},
            {"senders": [{"user_id": "u1", "user_name": "Ann", "email": None}]},
        ),
        (
            "docusign.update_account_settings",
            {**_A, "settings": {"allowBulkSend": "true"}},
            {},
            "PUT",
            "/accounts/a/settings",
            {"json": {"allowBulkSend": "true"}},
            {"updated": True},
        ),
        (
            "docusign.update_notification_defaults",
            {**_A, "notification_defaults": {"emailNotifications": {}}},
            {"emailNotifications": {}},
            "PUT",
            "/accounts/a/settings/notification_defaults",
            {"json": {"emailNotifications": {}}},
            {"notification_defaults": {"emailNotifications": {}}},
        ),
        (
            "docusign.get_password_rules",
            _A,
            {"minimumPasswordLength": "8"},
            "GET",
            "/accounts/a/settings/password_rules",
            {},
            {"password_rules": {"minimumPasswordLength": "8"}},
        ),
        (
            "docusign.update_password_rules",
            {**_A, "password_rules": {"minimumPasswordLength": "12"}},
            {"minimumPasswordLength": "12"},
            "PUT",
            "/accounts/a/settings/password_rules",
            {"json": {"minimumPasswordLength": "12"}},
            {"password_rules": {"minimumPasswordLength": "12"}},
        ),
        (
            "docusign.get_tab_settings",
            _A,
            {"drawTabsEnabled": "true"},
            "GET",
            "/accounts/a/settings/tabs",
            {},
            {"tab_settings": {"drawTabsEnabled": "true"}},
        ),
        (
            "docusign.update_tab_settings",
            {**_A, "tab_settings": {"drawTabsEnabled": "false"}},
            {"drawTabsEnabled": "false"},
            "PUT",
            "/accounts/a/settings/tabs",
            {"json": {"drawTabsEnabled": "false"}},
            {"tab_settings": {"drawTabsEnabled": "false"}},
        ),
        (
            "docusign.get_watermark",
            _A,
            _WM,
            "GET",
            "/accounts/a/watermark",
            {},
            {"watermark": _WM},
        ),
        (
            "docusign.update_watermark",
            {**_A, "watermark_text": "DRAFT", "font_size": 12, "enabled": True},
            _WM,
            "PUT",
            "/accounts/a/watermark",
            {"json": {"watermarkText": "DRAFT", "fontSize": "12", "enabled": "true"}},
            {"watermark": _WM},
        ),
        (
            "docusign.get_watermark_preview",
            {**_A, "watermark_text": "DRAFT"},
            {**_WM, "imageBase64": "AAA="},
            "PUT",
            "/accounts/a/watermark/preview",
            {"json": {"watermarkText": "DRAFT"}},
            {"watermark": {**_WM, "imageBase64": "AAA="}},
        ),
        (
            "docusign.get_consumer_disclosure",
            {**_A, "lang_code": "fr"},
            {"languageCode": "fr"},
            "GET",
            "/accounts/a/consumer_disclosure/fr",
            {},
            {"consumer_disclosure": {"languageCode": "fr"}},
        ),
        (
            "docusign.update_consumer_disclosure",
            {**_A, "lang_code": "en", "disclosure": {"companyName": "Acme"}},
            {"companyName": "Acme"},
            "PUT",
            "/accounts/a/consumer_disclosure/en",
            {"json": {"companyName": "Acme"}},
            {"consumer_disclosure": {"companyName": "Acme"}},
        ),
        (
            "docusign.list_bcc_email_archives",
            _A,
            {"bccEmailArchives": [{"bccEmailArchiveId": "bc1"}]},
            "GET",
            "/accounts/a/settings/bcc_email_archives",
            {"params": {"count": "25"}},
            {"bcc_email_archives": [{"bccEmailArchiveId": "bc1"}]},
        ),
        (
            "docusign.list_bcc_email_archive_history",
            {**_A, "bcc_email_archive_id": "bc1"},
            {"bccEmailArchiveHistory": [{"action": "add"}]},
            "GET",
            "/accounts/a/settings/bcc_email_archives/bc1",
            {"params": {"count": "25"}},
            {"history": [{"action": "add"}]},
        ),
        (
            "docusign.create_bcc_email_archive",
            {**_A, "email": "arch@x.com"},
            {"bccEmailArchiveId": "bc1"},
            "POST",
            "/accounts/a/settings/bcc_email_archives",
            {"json": {"email": "arch@x.com"}},
            {"bcc_email_archive": {"bccEmailArchiveId": "bc1"}},
        ),
        (
            "docusign.delete_bcc_email_archive",
            {**_A, "bcc_email_archive_id": "bc1"},
            {},
            "DELETE",
            "/accounts/a/settings/bcc_email_archives/bc1",
            {},
            {"deleted": True, "bcc_email_archive_id": "bc1"},
        ),
        (
            "docusign.update_enote_configuration",
            {**_A, "organization": "Org", "api_key": "k", "enote_configured": True},
            {"organization": "Org", "apiKey": "k", "password": "p"},
            "PUT",
            "/accounts/a/settings/enote_configuration",
            {
                "json": {
                    "organization": "Org",
                    "apiKey": "k",
                    "eNoteConfigured": "true",
                }
            },
            {"enote_configuration": {"organization": "Org"}},
        ),
        (
            "docusign.delete_enote_configuration",
            _A,
            {},
            "DELETE",
            "/accounts/a/settings/enote_configuration",
            {},
            {"deleted": True},
        ),
        (
            "docusign.get_envelope_purge_configuration",
            _A,
            {"retentionDays": "30"},
            "GET",
            "/accounts/a/settings/envelope_purge_configuration",
            {},
            {"envelope_purge_configuration": {"retentionDays": "30"}},
        ),
        (
            "docusign.update_envelope_purge_configuration",
            {**_A, "purge_envelopes": True, "retention_days": 30},
            {"retentionDays": "30"},
            "PUT",
            "/accounts/a/settings/envelope_purge_configuration",
            {"json": {"purgeEnvelopes": "true", "retentionDays": "30"}},
            {"envelope_purge_configuration": {"retentionDays": "30"}},
        ),
        (
            "docusign.get_shared_access",
            {**_A, "item_type": "templates"},
            {"sharedAccess": [{"user": {"userId": "u1"}}]},
            "GET",
            "/accounts/a/shared_access",
            {"params": {"item_type": "templates", "count": "25"}},
            {"shared_access": [{"user": {"userId": "u1"}}]},
        ),
        (
            "docusign.update_shared_access",
            {
                **_A,
                "shared_access": [{"user": {"userId": "u1"}}],
                "preserve_existing_shared_access": True,
            },
            {"sharedAccess": []},
            "PUT",
            "/accounts/a/shared_access",
            {
                "json": {"sharedAccess": [{"user": {"userId": "u1"}}]},
                "params": {"preserve_existing_shared_access": "true"},
            },
            {"shared_access": []},
        ),
        (
            "docusign.list_seal_providers",
            _A,
            {"seals": [{"sealName": "s"}]},
            "GET",
            "/accounts/a/seals",
            {},
            {"seals": [{"sealName": "s"}]},
        ),
        (
            "docusign.list_signature_providers",
            _A,
            {"signatureProviders": [{"signatureProviderName": "p"}]},
            "GET",
            "/accounts/a/signatureProviders",
            {},
            {"signature_providers": [{"signatureProviderName": "p"}]},
        ),
        (
            "docusign.list_payment_gateway_accounts",
            _A,
            {"paymentGatewayAccounts": [{"paymentGatewayAccountId": "pg"}]},
            "GET",
            "/accounts/a/payment_gateway_accounts",
            {},
            {"payment_gateway_accounts": [{"paymentGatewayAccountId": "pg"}]},
        ),
        (
            "docusign.list_identity_verifications",
            {**_A, "identity_verification_workflow_status": "active"},
            {"identityVerification": [{"workflowId": "w"}]},
            "GET",
            "/accounts/a/identity_verification",
            {"params": {"identity_verification_workflow_status": "active"}},
            {"identity_verifications": [{"workflowId": "w"}]},
        ),
        (
            "docusign.delete_captive_recipients",
            {
                **_A,
                "recipient_part": "signature",
                "captive_recipients": [{"email": "a@x.com", "client_user_id": "9"}],
            },
            {"captiveRecipients": []},
            "DELETE",
            "/accounts/a/captive_recipients/signature",
            {
                "json": {
                    "captiveRecipients": [{"email": "a@x.com", "clientUserId": "9"}]
                }
            },
            {"deleted": True},
        ),
    ]
)
_CONF = {"connectId": "c9", "name": "Hook", "urlToPublishTo": "https://h"}
_CONFS = {"configurations": [_CONF], "totalRecords": "1"}

CASES.extend(
    [
        (
            "docusign.list_connect_configurations",
            _A,
            _CONFS,
            "GET",
            "/accounts/a/connect",
            {},
            {"configurations": [_CONF], "total_records": "1"},
        ),
        (
            "docusign.get_connect_configuration",
            {**_A, "connect_id": "c9"},
            _CONFS,
            "GET",
            "/accounts/a/connect/c9",
            {},
            {"configurations": [_CONF]},
        ),
        (
            "docusign.create_connect_configuration",
            {**_A, "configuration": {"name": "Hook", "urlToPublishTo": "https://h"}},
            _CONF,
            "POST",
            "/accounts/a/connect",
            {"json": {"name": "Hook", "urlToPublishTo": "https://h"}},
            {"configuration": _CONF},
        ),
        (
            "docusign.update_connect_configuration",
            {**_A, "connect_id": "c9", "configuration": {"name": "Hook2"}},
            _CONF,
            "PUT",
            "/accounts/a/connect",
            {"json": {"name": "Hook2", "connectId": "c9"}},
            {"configuration": _CONF},
        ),
        (
            "docusign.delete_connect_configuration",
            {**_A, "connect_id": "c9"},
            {},
            "DELETE",
            "/accounts/a/connect/c9",
            {},
            {"deleted": True, "connect_id": "c9"},
        ),
        (
            "docusign.list_connect_users",
            {**_A, "connect_id": "c9", "list_included_users": True},
            {"users": [{"userId": "u1"}]},
            "GET",
            "/accounts/a/connect/c9/users",
            {"params": {"list_included_users": "true", "count": "25"}},
            {"users": [{"userId": "u1"}]},
        ),
        (
            "docusign.list_connect_all_users",
            {**_A, "connect_id": "c9", "domain_users_only": True},
            {"users": []},
            "GET",
            "/accounts/a/connect/c9/all/users",
            {"params": {"domain_users_only": "true", "count": "25"}},
            {"users": []},
        ),
        (
            "docusign.get_connect_oauth_config",
            _A,
            {"clientId": "cid", "clientSecret": "shh"},
            "GET",
            "/accounts/a/connect/oauth",
            {},
            {"oauth_config": {"clientId": "cid"}},
        ),
        (
            "docusign.create_connect_oauth_config",
            {
                **_A,
                "authorization_server_url": "https://auth",
                "client_id": "cid",
                "client_secret": "shh",
            },
            {"clientId": "cid", "clientSecret": "shh"},
            "POST",
            "/accounts/a/connect/oauth",
            {
                "json": {
                    "authorizationServerUrl": "https://auth",
                    "clientId": "cid",
                    "clientSecret": "shh",
                }
            },
            {"oauth_config": {"clientId": "cid"}},
        ),
        (
            "docusign.update_connect_oauth_config",
            {**_A, "scope": "connect"},
            {"scope": "connect"},
            "PUT",
            "/accounts/a/connect/oauth",
            {"json": {"scope": "connect"}},
            {"oauth_config": {"scope": "connect"}},
        ),
        (
            "docusign.delete_connect_oauth_config",
            _A,
            {},
            "DELETE",
            "/accounts/a/connect/oauth",
            {},
            {"deleted": True},
        ),
        (
            "docusign.list_connect_secrets",
            _A,
            {"hmacSecrets": [{"keyId": "k1", "secret": "s"}]},
            "GET",
            "/accounts/a/connect/secret",
            {},
            {"secrets": {"hmacSecrets": [{"keyId": "k1"}]}},
        ),
        (
            "docusign.create_connect_secret",
            _A,
            {"keyId": "k2", "secretKey": "s"},
            "POST",
            "/accounts/a/connect/secret",
            {},
            {"secrets": {"keyId": "k2"}},
        ),
        (
            "docusign.delete_connect_secret",
            {**_A, "key_id": "k1"},
            {},
            "DELETE",
            "/accounts/a/connect/secret/k1",
            {},
            {"deleted": True, "key_id": "k1"},
        ),
        (
            "docusign.list_connect_logs",
            {**_A, "from_date": "2026-10-01"},
            {"logs": [{"logId": "l1"}], "totalRecords": "1"},
            "GET",
            "/accounts/a/connect/logs",
            {"params": {"from_date": "2026-10-01"}},
            {"logs": [{"logId": "l1"}], "total_records": "1"},
        ),
        (
            "docusign.list_connect_failures",
            _A,
            {"failures": [{"failureId": "f1"}]},
            "GET",
            "/accounts/a/connect/failures",
            {},
            {"failures": [{"failureId": "f1"}]},
        ),
        (
            "docusign.delete_connect_log",
            {**_A, "log_id": "l1"},
            {},
            "DELETE",
            "/accounts/a/connect/logs/l1",
            {},
            {"deleted": True, "log_id": "l1"},
        ),
        (
            "docusign.delete_connect_logs",
            _A,
            {},
            "DELETE",
            "/accounts/a/connect/logs",
            {},
            {"deleted": True},
        ),
        (
            "docusign.delete_connect_failure",
            {**_A, "failure_id": "all"},
            {"failureId": "all"},
            "DELETE",
            "/accounts/a/connect/failures/all",
            {},
            {"deleted": True, "failure_id": "all"},
        ),
        (
            "docusign.retry_connect_envelope",
            _E,
            {"retryQueue": [{"envelopeId": "e1", "status": "queued"}]},
            "PUT",
            "/accounts/a/connect/envelopes/e1/retry_queue",
            {},
            {"retry_queue": [{"envelopeId": "e1", "status": "queued"}]},
        ),
        (
            "docusign.retry_connect_envelopes",
            {**_A, "envelope_ids": ["e1", "e2"], "synchronous": True},
            {"retryQueue": []},
            "PUT",
            "/accounts/a/connect/envelopes/retry_queue",
            {"json": {"envelopeIds": ["e1", "e2"], "synchronous": "true"}},
            {"retry_queue": []},
        ),
        (
            "docusign.republish_connect_envelopes",
            {
                **_A,
                "envelope_ids": ["e1"],
                "configuration": {"urlToPublishTo": "https://h"},
            },
            {"envelopePublishTransactionId": "tx1"},
            "POST",
            "/accounts/a/connect/envelopes/publish/historical",
            {
                "json": {
                    "envelopes": ["e1"],
                    "config": {"urlToPublishTo": "https://h"},
                }
            },
            {"publish_transaction": {"envelopePublishTransactionId": "tx1"}},
        ),
    ]
)
_JUR = {"jurisdiction": {"jurisdictionId": "5", "name": "California"}}

CASES.extend(
    [
        (
            "docusign.get_notary",
            {"include_jurisdictions": True},
            {"notary": {"enabled": "true"}, "jurisdictions": [_JUR]},
            "GET",
            "/restapi/v2.1/current_user/notary",
            {"params": {"include_jurisdictions": "true"}},
            {"notary": {"enabled": "true"}, "jurisdictions": [_JUR]},
        ),
        (
            "docusign.create_notary",
            {"enabled": True, "searchable": False},
            {"enabled": "true"},
            "POST",
            "/restapi/v2.1/current_user/notary",
            {"json": {"enabled": "true", "searchable": "false"}},
            {"notary": {"enabled": "true"}},
        ),
        (
            "docusign.update_notary",
            {"searchable": True},
            {"searchable": "true"},
            "PUT",
            "/restapi/v2.1/current_user/notary",
            {"json": {"searchable": "true"}},
            {"notary": {"searchable": "true"}},
        ),
        (
            "docusign.list_notary_journals",
            {"search_text": "Ann"},
            {"notaryJournals": [{"notaryJournalId": "j1"}], "totalSetSize": "1"},
            "GET",
            "/restapi/v2.1/current_user/notary/journals",
            {"params": {"search_text": "Ann", "count": "25"}},
            {"journals": [{"notaryJournalId": "j1"}], "total_set_size": "1"},
        ),
        (
            "docusign.list_notary_jurisdictions",
            {},
            {"notaryJurisdictions": [_JUR]},
            "GET",
            "/restapi/v2.1/current_user/notary/jurisdictions",
            {},
            {"jurisdictions": [_JUR]},
        ),
        (
            "docusign.get_notary_jurisdiction",
            {"jurisdiction_id": "5"},
            _JUR,
            "GET",
            "/restapi/v2.1/current_user/notary/jurisdictions/5",
            {},
            {"jurisdiction": _JUR},
        ),
        (
            "docusign.create_notary_jurisdiction",
            {"jurisdiction_id": "5", "commission_id": "C1", "county": "Napa"},
            _JUR,
            "POST",
            "/restapi/v2.1/current_user/notary/jurisdictions",
            {
                "json": {
                    "commissionId": "C1",
                    "county": "Napa",
                    "jurisdiction": {"jurisdictionId": "5"},
                }
            },
            {"jurisdiction": _JUR},
        ),
        (
            "docusign.update_notary_jurisdiction",
            {"jurisdiction_id": "5", "seal_type": "uploaded"},
            _JUR,
            "PUT",
            "/restapi/v2.1/current_user/notary/jurisdictions/5",
            {"json": {"sealType": "uploaded", "jurisdiction": {"jurisdictionId": "5"}}},
            {"jurisdiction": _JUR},
        ),
        (
            "docusign.delete_notary_jurisdiction",
            {"jurisdiction_id": "5"},
            {},
            "DELETE",
            "/restapi/v2.1/current_user/notary/jurisdictions/5",
            {},
            {"deleted": True, "jurisdiction_id": "5"},
        ),
        (
            "docusign.get_current_user_password_rules",
            {},
            {"passwordRules": {"minimumPasswordLength": "8"}},
            "GET",
            "/restapi/v2.1/current_user/password_rules",
            {},
            {"password_rules": {"passwordRules": {"minimumPasswordLength": "8"}}},
        ),
        (
            "docusign.list_request_logs",
            {},
            {"apiRequestLogs": [{"requestLogId": "r1"}]},
            "GET",
            "/restapi/v2.1/diagnostics/request_logs",
            {},
            {"request_logs": [{"requestLogId": "r1"}]},
        ),
        (
            "docusign.delete_request_logs",
            {},
            {},
            "DELETE",
            "/restapi/v2.1/diagnostics/request_logs",
            {},
            {"deleted": True},
        ),
        (
            "docusign.get_request_log_settings",
            {},
            {"apiRequestLogging": "true"},
            "GET",
            "/restapi/v2.1/diagnostics/settings",
            {},
            {"settings": {"apiRequestLogging": "true"}},
        ),
        (
            "docusign.update_request_log_settings",
            {"api_request_logging": True, "api_request_log_max_entries": 50},
            {"apiRequestLogging": "true"},
            "PUT",
            "/restapi/v2.1/diagnostics/settings",
            {"json": {"apiRequestLogging": "true", "apiRequestLogMaxEntries": "50"}},
            {"settings": {"apiRequestLogging": "true"}},
        ),
    ]
)

_INV = {"invoiceId": "i1", "invoiceNumber": "100", "amount": "10.00"}
_PAY = {"paymentId": "p1", "paymentNumber": "7", "amount": "10.00"}
_DATES = {"from_date": "2026-01-01", "to_date": "2026-06-30"}
CASES.extend(
    [
        (
            "docusign.get_billing_plan",
            {**_A, "include_successor_plans": True},
            {"billingPlan": {"planName": "Business"}},
            "GET",
            "/accounts/a/billing_plan",
            {
                "params": {
                    "include_successor_plans": "true",
                    "include_credit_card_information": "false",
                }
            },
            {"billing_plan": {"billingPlan": {"planName": "Business"}}},
        ),
        (
            "docusign.list_billing_charges",
            {**_A, "include_charges": "envelopes"},
            {"billingChargeItems": [{"chargeName": "envelopes"}]},
            "GET",
            "/accounts/a/billing_charges",
            {"params": {"include_charges": "envelopes"}},
            {"charges": [{"chargeName": "envelopes"}]},
        ),
        (
            "docusign.list_billing_invoices",
            {**_A, **_DATES},
            {"billingInvoices": [_INV], "nextUri": "/next"},
            "GET",
            "/accounts/a/billing_invoices",
            {"params": _DATES},
            {"invoices": [_INV], "next_uri": "/next"},
        ),
        (
            "docusign.list_past_due_billing_invoices",
            _A,
            {
                "billingInvoices": [_INV],
                "pastDueBalance": "10.00",
                "accountBalance": "12.00",
                "currencyCode": "USD",
                "paymentAllowed": "false",
            },
            "GET",
            "/accounts/a/billing_invoices_past_due",
            {},
            {
                "invoices": [_INV],
                "past_due_balance": "10.00",
                "account_balance": "12.00",
                "currency_code": "USD",
                "payment_allowed": "false",
            },
        ),
        (
            "docusign.get_billing_invoice",
            {**_A, "invoice_id": "i1"},
            _INV,
            "GET",
            "/accounts/a/billing_invoices/i1",
            {},
            {"invoice": _INV},
        ),
        (
            "docusign.list_billing_payments",
            {**_A, **_DATES},
            {"billingPayments": [_PAY]},
            "GET",
            "/accounts/a/billing_payments",
            {"params": _DATES},
            {"payments": [_PAY], "next_uri": None},
        ),
        (
            "docusign.get_billing_payment",
            {**_A, "payment_id": "p1"},
            _PAY,
            "GET",
            "/accounts/a/billing_payments/p1",
            {},
            {"payment": _PAY},
        ),
    ]
)


class TestExtendedCapabilities:
    @pytest.mark.parametrize(
        "cap,params,response,method,suffix,kwargs_subset,result_subset",
        CASES,
        ids=[c[0] for c in CASES],
    )
    def test_request_and_shaping(
        self, cap, params, response, method, suffix, kwargs_subset, result_subset
    ):
        session = fake_session([FakeResponse(200, json_body=response)])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1].startswith("https://na3.docusign.net/restapi/v2.1/")
        assert call.args[1].endswith(suffix)
        for key, expected in kwargs_subset.items():
            assert call.kwargs.get(key) == expected
        for key, expected in result_subset.items():
            assert result[key] == expected


class TestExtendedBinary:
    @pytest.mark.parametrize(
        "cap,params,suffix,accept",
        [
            (
                "docusign.get_recipient_signature_image",
                {**_ER, "include_chrome": True},
                "/envelopes/e1/recipients/1/signature_image",
                "image/gif",
            ),
            (
                "docusign.get_recipient_initials_image",
                _ER,
                "/envelopes/e1/recipients/1/initials_image",
                "image/gif",
            ),
            (
                "docusign.get_page_image",
                {**_ED, "page_number": 1, "max_width": 200},
                "/envelopes/e1/documents/2/pages/1/page_image",
                "image/png",
            ),
            (
                "docusign.get_template_page_image",
                {**_TD, "page_number": 1},
                "/templates/t1/documents/2/pages/1/page_image",
                "image/png",
            ),
            (
                "docusign.download_comments_transcript",
                _E,
                "/envelopes/e1/comments/transcript",
                "application/pdf",
            ),
            (
                "docusign.get_envelope_attachment",
                {**_E, "attachment_id": "at1"},
                "/envelopes/e1/attachments/at1",
                "application/octet-stream",
            ),
            (
                "docusign.download_template_document",
                _T,
                "/templates/t1/documents/combined",
                "application/pdf",
            ),
            (
                "docusign.download_billing_invoice",
                {**_A, "invoice_id": "i1"},
                "/accounts/a/billing_invoices/i1",
                "application/pdf",
            ),
        ],
    )
    def test_base64_payload(self, cap, params, suffix, accept):
        raw = b"\x89PNG-bytes"
        session = fake_session(
            [FakeResponse(200, content=raw, headers={"Content-Type": accept})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(cap, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith(suffix)
        assert call.kwargs["headers"]["Accept"] == accept
        assert base64.b64decode(result["content_base64"]) == raw
        assert result["size_bytes"] == len(raw)
        assert result["content_type"] == accept

    def test_signature_image_include_chrome(self):
        session = fake_session([FakeResponse(200, content=b"x")])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.get_recipient_signature_image",
            {**_ER, "include_chrome": True},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {"include_chrome": "true"}


class TestExtendedEdgeCases:
    def test_lock_update_sends_edit_header(self):
        session = fake_session([FakeResponse(200, json_body=_LOCK)])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.update_envelope_lock",
            {**_E, "lock_token": "lt", "lock_duration_in_seconds": 900},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/envelopes/e1/lock")
        assert json.loads(call.kwargs["headers"]["X-DocuSign-Edit"]) == {
            "LockToken": "lt"
        }
        assert call.kwargs["json"]["lockDurationInSeconds"] == "900"

    @pytest.mark.parametrize(
        "cap,params,method,suffix,expected",
        [
            (
                "docusign.delete_envelope_lock",
                {**_E, "lock_token": "lt"},
                "DELETE",
                "/envelopes/e1/lock",
                {"deleted": True},
            ),
            (
                "docusign.delete_template_lock",
                {**_T, "lock_token": "lt"},
                "DELETE",
                "/templates/t1/lock",
                {"deleted": True},
            ),
            (
                "docusign.update_template_lock",
                {**_T, "lock_token": "lt"},
                "PUT",
                "/templates/t1/lock",
                None,
            ),
        ],
    )
    def test_lock_token_header(self, cap, params, method, suffix, expected):
        session = fake_session([FakeResponse(200, json_body=_LOCK)])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1].endswith(suffix)
        assert json.loads(call.kwargs["headers"]["X-DocuSign-Edit"]) == {
            "LockToken": "lt"
        }
        if expected is None:
            assert result["lock"]["lock_token"] == "lt"
        else:
            assert result == expected

    def test_lock_token_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docusign.delete_envelope_lock", _E, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_user_scrubs_login_secrets(self):
        body = {
            "userId": "u1",
            "email": "a@x.com",
            "password": "hunter2",
            "activationAccessCode": "code",
            "forgottenPasswordInfo": {"forgottenPasswordAnswer1": "blue"},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.get_user", {**_A, "user_id": "u1"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith("/accounts/a/users/u1")
        assert result["user"] == {"userId": "u1", "email": "a@x.com"}

    def test_get_user_profile_scrubs_nested_details(self):
        body = {"userDetails": {"userId": "u1", "password": "x"}, "title": "CEO"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "docusign.get_user_profile", {**_A, "user_id": "u1"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith("/users/u1/profile")
        assert result["profile"] == {"userDetails": {"userId": "u1"}, "title": "CEO"}

    def test_page_tabs_route(self):
        session = fake_session([FakeResponse(200, json_body=_TABS)])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.list_document_tabs", {**_ED, "page_number": 4}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/envelopes/e1/documents/2/pages/4/tabs"
        )

    def test_consumer_disclosure_without_lang(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.get_recipient_consumer_disclosure", _ER, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/recipients/1/consumer_disclosure"
        )

    def test_apply_templates_to_document(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.apply_envelope_templates",
            {
                **_ED,
                "document_templates": [{"template_id": "t1", "document_id": "2"}],
                "preserve_template_recipient": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/envelopes/e1/documents/2/templates")
        assert call.kwargs["params"] == {"preserve_template_recipient": "true"}

    def test_void_batch_requires_reason(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.apply_bulk_send_batch_action",
                {**_A, "bulk_send_batch_id": "b1", "action": "void"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("docusign.update_envelope", _E),
            ("docusign.update_envelope_notification", _E),
            ("docusign.add_recipients", _E),
            ("docusign.create_envelope_custom_fields", _E),
            ("docusign.create_envelope_email_settings", _E),
            ("docusign.update_template", _T),
            ("docusign.create_template", _A),
            (
                "docusign.create_recipient_tabs",
                {**_ER, "tabs": ["not", "an", "object"]},
            ),
            ("docusign.list_envelope_statuses", _A),
            ("docusign.move_envelopes", {**_A, "envelope_ids": ["e1"]}),
            ("docusign.get_page_image", _ED),
            ("docusign.create_shared_view", {**_E, "return_url": "https://r"}),
        ],
    )
    def test_missing_inputs_rejected_before_request(self, cap, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_document_id_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.list_document_fields",
            {**_E, "document_id": "../x"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith("/documents/..%2Fx/fields")

    def test_list_recipients_includes_extended_types(self):
        body = {"signers": [], "witnesses": [{"recipientId": "3", "name": "W"}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("docusign.list_recipients", _E, _credentials())
        assert result["witnesses"][0]["recipient_id"] == "3"
        assert result["carbon_copies"] == []


class TestWorkflow:
    @pytest.mark.parametrize(
        "cap,params",
        [
            ("docusign.update_envelope_workflow", _E),
            ("docusign.update_template_scheduled_sending", _T),
            ("docusign.create_envelope_workflow_step", _E),
            (
                "docusign.update_template_delayed_routing",
                {**_T, "workflow_step_id": "w1"},
            ),
            ("docusign.get_envelope_workflow_step", _E),
        ],
    )
    def test_empty_writes_rejected(self, cap, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_step_id_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docusign.get_envelope_delayed_routing",
            {**_E, "workflow_step_id": "a/b"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/workflow/steps/a%2Fb/delayedRouting"
        )


class TestSharingAndAuthoring:
    @pytest.mark.parametrize(
        "cap,suffix",
        [
            (
                "docusign.upload_recipient_signature_image",
                "/envelopes/e1/recipients/1/signature_image",
            ),
            (
                "docusign.upload_recipient_initials_image",
                "/envelopes/e1/recipients/1/initials_image",
            ),
        ],
    )
    def test_recipient_image_upload_sends_raw_bytes(self, cap, suffix):
        session = fake_session([FakeResponse(200, content=b"")])
        adapter = _adapter_with(session)
        image = base64.b64encode(b"GIF89a").decode()
        result = adapter.execute(
            cap,
            {**_ER, "image_base64": image, "content_type": "image/gif"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith(suffix)
        assert call.kwargs["data"] == b"GIF89a"
        assert call.kwargs["headers"]["Content-Type"] == "image/gif"
        assert result == {"uploaded": True, "envelope_id": "e1", "recipient_id": "1"}

    def test_invalid_base64_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docusign.upload_recipient_signature_image",
                {**_ER, "image_base64": "not base64!"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize(
        "cap,params",
        [
            (
                "docusign.create_envelope_transfer_rule",
                {**_A, "event_type": "x", "to_user_id": "u2"},
            ),
            (
                "docusign.update_envelope_transfer_rule",
                {**_A, "envelope_transfer_rule_id": "r1"},
            ),
            ("docusign.update_envelope_share", {**_E, "share_id": "s1"}),
            ("docusign.update_envelope_attachment", {**_E, "attachment_id": "at1"}),
            ("docusign.delete_recipients", _E),
            ("docusign.get_envelope_responsive_html_preview", _E),
            (
                "docusign.update_recipients_document_visibility",
                {**_E, "document_visibility": [{"document_id": "2"}]},
            ),
        ],
    )
    def test_missing_inputs_rejected(self, cap, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestUserAdministration:
    @pytest.mark.parametrize(
        "cap,params,suffix,accept",
        [
            (
                "docusign.get_user_profile_image",
                {**_A, "user_id": "u1"},
                "/users/u1/profile/image",
                "image/gif",
            ),
            (
                "docusign.get_user_signature_image",
                {
                    **_A,
                    "user_id": "u1",
                    "signature_id": "sg1",
                    "image_type": "stamp_image",
                },
                "/users/u1/signatures/sg1/stamp_image",
                "image/gif",
            ),
            (
                "docusign.get_account_signature_image",
                {**_A, "signature_id": "sg1", "image_type": "signature_image"},
                "/accounts/a/signatures/sg1/signature_image",
                "image/gif",
            ),
        ],
    )
    def test_image_downloads(self, cap, params, suffix, accept):
        session = fake_session(
            [FakeResponse(200, content=b"GIF", headers={"Content-Type": accept})]
        )
        result = _adapter_with(session).execute(cap, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith(suffix)
        assert call.kwargs["headers"]["Accept"] == accept
        assert base64.b64decode(result["content_base64"]) == b"GIF"

    @pytest.mark.parametrize(
        "cap,params,suffix,query",
        [
            (
                "docusign.upload_user_profile_image",
                {**_A, "user_id": "u1"},
                "/users/u1/profile/image",
                None,
            ),
            (
                "docusign.upload_user_signature_image",
                {
                    **_A,
                    "user_id": "u1",
                    "signature_id": "sg1",
                    "image_type": "signature_image",
                    "transparent_png": True,
                },
                "/users/u1/signatures/sg1/signature_image",
                {"transparent_png": "true"},
            ),
            (
                "docusign.upload_account_signature_image",
                {**_A, "signature_id": "sg1", "image_type": "stamp_image"},
                "/accounts/a/signatures/sg1/stamp_image",
                None,
            ),
        ],
    )
    def test_image_uploads(self, cap, params, suffix, query):
        session = fake_session([FakeResponse(200, content=b"")])
        image = base64.b64encode(b"PNGDATA").decode()
        result = _adapter_with(session).execute(
            cap, {**params, "image_base64": image}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith(suffix)
        assert call.kwargs["data"] == b"PNGDATA"
        assert call.kwargs["headers"]["Content-Type"] == "image/png"
        assert call.kwargs.get("params") == query
        assert result["uploaded"] is True

    def test_custom_settings_key_header(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "docusign.list_user_custom_settings",
            {**_A, "user_id": "u1", "settings_key": "app"},
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-DocuSign-User-Settings-Key"] == "app"

    def test_create_users_scrubs_generated_credentials(self):
        body = {
            "newUsers": [
                {"userId": "u9", "apiPassword": "p", "password": "q", "email": "e"}
            ]
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "docusign.create_users",
            {**_A, "new_users": [{"email": "e"}]},
            _credentials(),
        )
        assert result["new_users"] == [{"userId": "u9", "email": "e"}]

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("docusign.update_user", {**_A, "user_id": "u1"}),
            ("docusign.update_signing_group", {**_A, "signing_group_id": "s1"}),
            (
                "docusign.update_user_signature",
                {**_A, "user_id": "u1", "signature_id": "sg1"},
            ),
            (
                "docusign.update_user_authorization",
                {**_A, "user_id": "u1", "authorization_id": "au1"},
            ),
            ("docusign.create_user_authorization", {**_A, "user_id": "u1"}),
        ],
    )
    def test_missing_inputs_rejected(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestAccountAdministration:
    @pytest.mark.parametrize(
        "cap,params,suffix,accept",
        [
            ("docusign.download_brand_file", _B, "/brands/b1/file", "application/xml"),
            (
                "docusign.get_brand_logo",
                {**_B, "logo_type": "primary"},
                "/brands/b1/logos/primary",
                "image/png",
            ),
            (
                "docusign.get_brand_resource",
                {**_B, "resource_content_type": "email", "return_master": True},
                "/brands/b1/resources/email",
                "application/xml",
            ),
        ],
    )
    def test_brand_downloads(self, cap, params, suffix, accept):
        session = fake_session(
            [FakeResponse(200, content=b"<x/>", headers={"Content-Type": accept})]
        )
        result = _adapter_with(session).execute(cap, params, _credentials())
        call = session.request.call_args
        assert call.args[1].endswith(suffix)
        assert call.kwargs["headers"]["Accept"] == accept
        assert base64.b64decode(result["content_base64"]) == b"<x/>"

    def test_brand_resource_query(self):
        session = fake_session([FakeResponse(200, content=b"<x/>")])
        _adapter_with(session).execute(
            "docusign.get_brand_resource",
            {**_B, "resource_content_type": "email", "langcode": "en"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {"langcode": "en"}

    def test_upload_brand_logo(self):
        session = fake_session([FakeResponse(200, content=b"")])
        result = _adapter_with(session).execute(
            "docusign.upload_brand_logo",
            {
                **_B,
                "logo_type": "primary",
                "image_base64": base64.b64encode(b"PNG").decode(),
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/brands/b1/logos/primary")
        assert call.kwargs["data"] == b"PNG"
        assert result == {"uploaded": True, "brand_id": "b1"}

    def test_update_brand_resource_uploads_multipart(self):
        session = fake_session(
            [FakeResponse(200, json_body={"resourcesContentType": "email"})]
        )
        result = _adapter_with(session).execute(
            "docusign.update_brand_resource",
            {
                **_B,
                "resource_content_type": "email",
                "file_base64": base64.b64encode(b"<xml/>").decode(),
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/brands/b1/resources/email")
        assert call.kwargs["files"] == {"file": ("resource.xml", b"<xml/>", "text/xml")}
        assert "Content-Type" not in call.kwargs["headers"]
        assert result == {"brand_resource": {"resourcesContentType": "email"}}

    def test_enote_get_scrubs_credentials(self):
        body = {"organization": "Org", "userName": "u", "apiKey": "k", "password": "p"}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "docusign.get_enote_configuration", _A, _credentials()
        )
        assert result == {
            "enote_configuration": {"organization": "Org", "userName": "u"}
        }

    def test_default_consumer_disclosure_path(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "docusign.get_consumer_disclosure", _A, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/accounts/a/consumer_disclosure"
        )

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("docusign.create_brand", _A),
            ("docusign.update_brand", _B),
            ("docusign.update_account_custom_field", {**_A, "custom_field_id": "9"}),
            ("docusign.create_powerform", {**_A, "name": "x"}),
            ("docusign.update_powerform", {**_A, "powerform_id": "pf1"}),
            (
                "docusign.update_permission_profile",
                {**_A, "permission_profile_id": "p1"},
            ),
            ("docusign.update_watermark", _A),
            ("docusign.update_envelope_purge_configuration", _A),
            ("docusign.update_enote_configuration", _A),
            (
                "docusign.update_brand_resource",
                {**_B, "resource_content_type": "email", "file_base64": "%%"},
            ),
        ],
    )
    def test_missing_inputs_rejected(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestConnect:
    def test_configuration_secrets_scrubbed(self):
        body = {
            "configurations": [
                {
                    "connectId": "c9",
                    "password": "basic-auth",
                    "salesforceAuthcode": "sf",
                    "oAuthConfiguration": {"clientId": "cid", "clientSecret": "shh"},
                }
            ]
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "docusign.list_connect_configurations", _A, _credentials()
        )
        assert result["configurations"] == [
            {"connectId": "c9", "oAuthConfiguration": {"clientId": "cid"}}
        ]

    def test_debug_log_authorization_redacted(self):
        log = "POST /hook\nAuthorization: Basic dXNlcjpwYXNz\nX-DocuSign-Signature-1: abc\nok"
        session = fake_session(
            [FakeResponse(200, json_body={"logId": "l1", "connectDebugLog": log})]
        )
        result = _adapter_with(session).execute(
            "docusign.get_connect_log",
            {**_A, "log_id": "l1", "additional_info": True},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/connect/logs/l1")
        assert call.kwargs["params"] == {"additional_info": "true"}
        text = result["log"]["connectDebugLog"]
        assert "dXNlcjpwYXNz" not in text and "abc" not in text
        assert "Authorization: [redacted]" in text
        assert text.endswith("ok")

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("docusign.update_connect_configuration", {**_A, "configuration": {}}),
            ("docusign.update_connect_oauth_config", _A),
            ("docusign.retry_connect_envelopes", _A),
            ("docusign.republish_connect_envelopes", {**_A, "envelope_ids": ["e1"]}),
        ],
    )
    def test_missing_inputs_rejected(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestAccountlessEndpoints:
    def test_request_log_redacts_bearer_token(self):
        raw = "GET /restapi/v2.1/accounts/a\r\nAuthorization: Bearer TOK\r\nAccept: */*"
        session = fake_session([FakeResponse(200, text=raw)])
        result = _adapter_with(session).execute(
            "docusign.get_request_log", {"request_log_id": "r1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[1].endswith("/restapi/v2.1/diagnostics/request_logs/r1")
        assert call.kwargs["headers"]["Accept"] == "text/plain"
        assert "TOK" not in result["text"]
        assert "Authorization: [redacted]" in result["text"]
        assert result["request_log_id"] == "r1"

    @pytest.mark.parametrize(
        "line,secret,kept",
        [
            (
                'X-DocuSign-Authentication: {"Username":"u","Password":"PW",'
                '"IntegratorKey":"IK"}',
                "PW",
                "X-DocuSign-Authentication: [redacted]",
            ),
            ('{"clientId":"c","clientSecret":"CS"}', "CS", '"clientId":"c"'),
            ('{"newUsers":[{"apiPassword":"AP"}]}', "AP", '"apiPassword":"[redacted]"'),
            ('{"apiKey":"K1","password":"P\\"1"}', "K1", '"password":"[redacted]"'),
            ('{"secretKey": "HM"}', "HM", '"secretKey": "[redacted]"'),
            ('{"salesforceAuthcode":"SF"}', "SF", '"salesforceAuthcode":"[redacted]"'),
            ('{"url":"https://demo.docusign.net/Signing/?ti=VIEW"}', "VIEW", '"url"'),
            ("<password>XP</password><userName>u</userName>", "XP", "<userName>u"),
        ],
    )
    def test_request_log_redacts_secret_fields(self, line, secret, kept):
        raw = f"POST /restapi/v2.1/accounts/a/users\r\n\r\n{line}\r\n"
        session = fake_session([FakeResponse(200, text=raw)])
        result = _adapter_with(session).execute(
            "docusign.get_request_log", {"request_log_id": "r1"}, _credentials()
        )
        assert secret not in result["text"]
        assert kept in result["text"]

    def test_service_information_uses_restapi_root(self):
        session = fake_session([FakeResponse(200, json_body={"buildVersion": "1"})])
        result = _adapter_with(session).execute(
            "docusign.get_service_information", {}, _credentials()
        )
        assert (
            session.request.call_args.args[1]
            == "https://na3.docusign.net/restapi/service_information"
        )
        assert result == {"service_information": {"buildVersion": "1"}}

    def test_api_resources(self):
        session = fake_session(
            [FakeResponse(200, json_body={"resources": [{"name": "accounts"}]})]
        )
        result = _adapter_with(session).execute(
            "docusign.list_api_resources", {}, _credentials()
        )
        assert (
            session.request.call_args.args[1] == "https://na3.docusign.net/restapi/v2.1"
        )
        assert result == {"resources": [{"name": "accounts"}]}

    def test_accountless_capabilities_take_no_account_id(self):
        from capabilities import CAPABILITIES

        accountless = {
            c["capability_id"]
            for c in CAPABILITIES
            if "account_id" not in c["parameter_schema"]["properties"]
        }
        assert accountless == {
            "docusign.get_notary",
            "docusign.create_notary",
            "docusign.update_notary",
            "docusign.list_notary_journals",
            "docusign.list_notary_jurisdictions",
            "docusign.get_notary_jurisdiction",
            "docusign.create_notary_jurisdiction",
            "docusign.update_notary_jurisdiction",
            "docusign.delete_notary_jurisdiction",
            "docusign.get_current_user_password_rules",
            "docusign.list_request_logs",
            "docusign.get_request_log",
            "docusign.delete_request_logs",
            "docusign.get_request_log_settings",
            "docusign.update_request_log_settings",
            "docusign.get_service_information",
            "docusign.list_api_resources",
        }

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("docusign.update_notary", {}),
            ("docusign.update_request_log_settings", {}),
            ("docusign.create_notary_jurisdiction", {}),
        ],
    )
    def test_missing_inputs_rejected(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestBilling:
    def test_billing_plan_drops_payment_instruments(self):
        body = {
            "billingPlan": {"planName": "Business"},
            "billingAddress": {"city": "Oslo"},
            "creditCardInformation": {"cardNumber": "xxxx1111", "nameOnCard": "A"},
            "directDebitProcessorInformation": {"iBAN": "NO9386011117947"},
            "paymentProcessorInformation": {"billingAgreementId": "B-1"},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "docusign.get_billing_plan", _A, _credentials()
        )
        assert result == {
            "billing_plan": {
                "billingPlan": {"planName": "Business"},
                "billingAddress": {"city": "Oslo"},
            }
        }
        assert session.request.call_args.kwargs["params"] == {
            "include_credit_card_information": "false"
        }

    @pytest.mark.parametrize(
        "cap,name",
        [
            ("docusign.get_billing_invoice", "invoice_id"),
            ("docusign.download_billing_invoice", "invoice_id"),
            ("docusign.get_billing_payment", "payment_id"),
        ],
    )
    def test_id_required(self, cap, name):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, _A, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert name in str(exc.value)
        session.request.assert_not_called()

    def test_billing_capabilities_are_read_only(self):
        from capabilities import CAPABILITIES

        billing = [c for c in CAPABILITIES if "billing" in c["capability_id"]]
        assert len(billing) == 8
        assert not any(c.get("destructive") for c in billing)


class TestDocumentReplace:
    def test_envelope_document_sends_raw_bytes(self):
        pdf = b"%PDF-1.7 new"
        session = fake_session(
            [FakeResponse(200, json_body={"documentId": "2", "name": "new.pdf"})]
        )
        result = _adapter_with(session).execute(
            "docusign.update_envelope_document",
            {
                **_ED,
                "document_base64": base64.b64encode(pdf).decode(),
                "file_name": 'new"\r\n.pdf',
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{_BASE}/envelopes/e1/documents/2"
        assert call.kwargs["data"] == pdf
        assert "json" not in call.kwargs
        assert call.kwargs["headers"]["Content-Type"] == "application/pdf"
        assert call.kwargs["headers"]["Content-Disposition"] == 'filename="new.pdf"'
        assert result["document"]["document_id"] == "2"
        assert result["document"]["name"] == "new.pdf"

    def test_envelope_document_content_type_override(self):
        session = fake_session([FakeResponse(200, json_body={"documentId": "2"})])
        _adapter_with(session).execute(
            "docusign.update_envelope_document",
            {
                **_ED,
                "document_base64": base64.b64encode(b"<p>x</p>").decode(),
                "content_type": "text/html",
            },
            _credentials(),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Content-Type"] == "text/html"
        assert "Content-Disposition" not in headers

    def test_template_document_sends_definition(self):
        b64 = base64.b64encode(b"%PDF").decode()
        session = fake_session(
            [FakeResponse(200, json_body={"documentId": "2", "name": "Terms"})]
        )
        result = _adapter_with(session).execute(
            "docusign.update_template_document",
            {**_TD, "name": "Terms", "document_base64": b64, "file_extension": "pdf"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{_BASE}/templates/t1/documents/2"
        assert call.kwargs["json"] == {
            "documents": [
                {
                    "documentId": "2",
                    "name": "Terms",
                    "documentBase64": b64,
                    "fileExtension": "pdf",
                }
            ]
        }
        assert result["document"]["name"] == "Terms"

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("docusign.update_envelope_document", _ED),
            (
                "docusign.update_envelope_document",
                {**_ED, "document_base64": "not base64!"},
            ),
            ("docusign.update_template_document", {**_TD, "document_base64": "eA=="}),
            (
                "docusign.update_template_document",
                {**_TD, "name": "T", "document_base64": "%%"},
            ),
        ],
    )
    def test_invalid_inputs_rejected(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()
