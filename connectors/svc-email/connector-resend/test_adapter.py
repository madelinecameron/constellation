"""Tests for the Resend adapter.

Drives the adapter end-to-end by injecting a fake ``requests.Session``
into the HTTPClient. No network calls.
"""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import (
    API_BASE,
    ResendAdapter,
    _email_body,
)


# ---- Test plumbing ----------------------------------------------------------


def _adapter_with(session) -> ResendAdapter:
    adapter = ResendAdapter()
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=session, backoff_base=0, backoff_max=0
    )
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(api_key: str = "re_test_abc") -> dict:
    return {"api_key": api_key}


def _last_call(session):
    return session.request.call_args_list[-1]


# ---- Module helpers ---------------------------------------------------------


class TestEmailBody:
    def test_passthrough_known_fields(self):
        out = _email_body(
            {
                "from": "a@x.com",
                "to": ["b@x.com"],
                "subject": "hi",
                "html": "<b>hi</b>",
                "scheduled_at": "2026-06-01T00:00:00Z",
                "idempotency_key": "nope",  # not in body fields — dropped
                "garbage": "drop me",
            }
        )
        assert out == {
            "from": "a@x.com",
            "to": ["b@x.com"],
            "subject": "hi",
            "html": "<b>hi</b>",
            "scheduled_at": "2026-06-01T00:00:00Z",
        }

    def test_drops_none(self):
        assert _email_body({"from": "a@x.com", "to": None}) == {"from": "a@x.com"}


# ---- credentials handling ---------------------------------------------------


class TestCredentials:
    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("resend.list_domains", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_access_token_alias(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("resend.list_domains", {}, {"access_token": "re_x"})
        headers = _last_call(session).kwargs["headers"]
        assert headers["Authorization"] == "Bearer re_x"


class TestVerify:
    def test_success_single_request(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "resend.list_domains"
        assert session.request.call_count == 1
        call = _last_call(session)
        assert call.args == ("GET", f"{API_BASE}/domains")
        assert call.kwargs["params"] == {"limit": 1}

    def test_401_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"name": "restricted_api_key"})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        assert session.request.call_count == 1

    def test_probe_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "resend.list_domains"
        )
        assert not cap.get("destructive")


# ---- dispatch --------------------------------------------------------------


class TestDispatch:
    def test_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("resend.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- Domains ---------------------------------------------------------------


class TestDomains:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [{"id": "D1", "name": "mail.example.com"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("resend.list_domains", {}, _credentials())
        assert result["data"][0]["id"] == "D1"
        call = _last_call(session)
        assert call.args == ("GET", f"{API_BASE}/domains")
        assert call.kwargs["headers"]["Authorization"] == "Bearer re_test_abc"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "D1", "status": "verified"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.get_domain", {"domain_id": "D1"}, _credentials()
        )
        assert result["status"] == "verified"
        assert _last_call(session).args == ("GET", f"{API_BASE}/domains/D1")

    def test_get_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("resend.get_domain", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "D2"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.create_domain",
            {"name": "mail.acme.com", "region": "eu-west-1"},
            _credentials(),
        )
        assert result["id"] == "D2"
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/domains")
        assert call.kwargs["json"] == {"name": "mail.acme.com", "region": "eu-west-1"}

    def test_create_without_region(self):
        session = fake_session([FakeResponse(200, json_body={"id": "D3"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.create_domain", {"name": "mail.acme.com"}, _credentials()
        )
        assert _last_call(session).kwargs["json"] == {"name": "mail.acme.com"}

    def test_verify(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "D1", "status": "pending"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.verify_domain", {"domain_id": "D1"}, _credentials()
        )
        assert result["status"] == "pending"
        assert _last_call(session).args == ("POST", f"{API_BASE}/domains/D1/verify")


# ---- Emails ----------------------------------------------------------------


class TestSendEmail:
    def test_minimal(self):
        session = fake_session([FakeResponse(200, json_body={"id": "EM1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.send_email",
            {
                "from": "hello@mail.acme.com",
                "to": ["alice@example.com"],
                "subject": "hi",
                "text": "hello",
            },
            _credentials(),
        )
        assert result == {"id": "EM1"}
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/emails")
        body = call.kwargs["json"]
        assert body["from"] == "hello@mail.acme.com"
        assert body["to"] == ["alice@example.com"]
        assert body["text"] == "hello"
        # No idempotency key set, so the header should not be present.
        assert "Idempotency-Key" not in call.kwargs["headers"]

    def test_idempotency_key_forwarded_as_header(self):
        session = fake_session([FakeResponse(200, json_body={"id": "EM1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.send_email",
            {
                "from": "hello@mail.acme.com",
                "to": ["alice@example.com"],
                "subject": "hi",
                "html": "<b>hi</b>",
                "idempotency_key": "order-42",
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.kwargs["headers"]["Idempotency-Key"] == "order-42"
        # Idempotency key is NOT forwarded as a body field.
        assert "idempotency_key" not in call.kwargs["json"]

    def test_requires_html_or_text(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.send_email",
                {
                    "from": "a@x.com",
                    "to": ["b@x.com"],
                    "subject": "s",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_from(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.send_email",
                {"to": ["b@x.com"], "subject": "s", "text": "t"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSendBatch:
    def test_basic(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "EM1"}, {"id": "EM2"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.send_batch",
            {
                "emails": [
                    {
                        "from": "a@x.com",
                        "to": ["b@x.com"],
                        "subject": "1",
                        "text": "x",
                    },
                    {
                        "from": "a@x.com",
                        "to": ["c@x.com"],
                        "subject": "2",
                        "text": "y",
                    },
                ]
            },
            _credentials(),
        )
        assert len(result["data"]) == 2
        body = _last_call(session).kwargs["json"]
        assert isinstance(body, list) and len(body) == 2
        assert body[0]["subject"] == "1"

    def test_empty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("resend.send_batch", {"emails": []}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestGetEmail:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "EM1",
                        "last_event": "delivered",
                        "subject": "hi",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.get_email", {"email_id": "EM1"}, _credentials()
        )
        assert result["last_event"] == "delivered"
        assert _last_call(session).args == ("GET", f"{API_BASE}/emails/EM1")


class TestCancelScheduledEmail:
    def test_basic(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "EM1", "status": "cancelled"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.cancel_scheduled_email",
            {"email_id": "EM1"},
            _credentials(),
        )
        assert result["status"] == "cancelled"
        assert _last_call(session).args == ("POST", f"{API_BASE}/emails/EM1/cancel")


# ---- Audiences / contacts --------------------------------------------------


class TestAudiences:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "A1", "name": "Newsletter"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("resend.list_audiences", {}, _credentials())
        assert result["data"][0]["name"] == "Newsletter"

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "A2"})])
        adapter = _adapter_with(session)
        adapter.execute("resend.create_audience", {"name": "Q3 leads"}, _credentials())
        assert _last_call(session).kwargs["json"] == {"name": "Q3 leads"}


class TestContacts:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "C1"}]})])
        adapter = _adapter_with(session)
        adapter.execute("resend.list_contacts", {"audience_id": "A1"}, _credentials())
        assert _last_call(session).args == (
            "GET",
            f"{API_BASE}/audiences/A1/contacts",
        )

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "C2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.create_contact",
            {
                "audience_id": "A1",
                "email": "alice@example.com",
                "first_name": "Alice",
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body == {"email": "alice@example.com", "first_name": "Alice"}

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.update_contact",
                {"audience_id": "A1", "contact_id": "C1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_basic(self):
        session = fake_session([FakeResponse(200, json_body={"id": "C1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.update_contact",
            {"audience_id": "A1", "contact_id": "C1", "unsubscribed": True},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args == ("PATCH", f"{API_BASE}/audiences/A1/contacts/C1")
        assert call.kwargs["json"] == {"unsubscribed": True}

    def test_delete_basic(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "C1", "deleted": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.delete_contact",
            {"audience_id": "A1", "contact_id": "C1"},
            _credentials(),
        )
        assert result["deleted"] is True
        assert _last_call(session).args == (
            "DELETE",
            f"{API_BASE}/audiences/A1/contacts/C1",
        )


# ---- Broadcasts ------------------------------------------------------------


class TestBroadcasts:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "B1", "name": "Launch"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("resend.list_broadcasts", {}, _credentials())
        assert result["data"][0]["id"] == "B1"

    def test_create_requires_body(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.create_broadcast",
                {"audience_id": "A1", "from": "a@x.com", "subject": "s"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_basic(self):
        session = fake_session([FakeResponse(200, json_body={"id": "B2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.create_broadcast",
            {
                "audience_id": "A1",
                "from": "a@mail.acme.com",
                "subject": "Hello",
                "html": "<b>hi</b>",
                "name": "launch v1",
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body["audience_id"] == "A1"
        assert body["html"] == "<b>hi</b>"
        assert body["name"] == "launch v1"

    def test_send_basic(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "B1", "status": "queued"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.send_broadcast",
            {"broadcast_id": "B1"},
            _credentials(),
        )
        assert result["status"] == "queued"
        assert _last_call(session).args == (
            "POST",
            f"{API_BASE}/broadcasts/B1/send",
        )

    def test_send_with_schedule(self):
        session = fake_session([FakeResponse(200, json_body={"id": "B1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.send_broadcast",
            {
                "broadcast_id": "B1",
                "scheduled_at": "in 1 hour",
            },
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == {"scheduled_at": "in 1 hour"}


# ---- API keys --------------------------------------------------------------


class TestListApiKeys:
    def test_scrubs_token_and_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "K1",
                                "name": "agent-key",
                                "token": "re_should_be_dropped",
                                "secret": "re_also_dropped",
                                "created_at": "2026-01-01T00:00:00Z",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("resend.list_api_keys", {}, _credentials())
        item = result["data"][0]
        assert item["id"] == "K1"
        assert item["name"] == "agent-key"
        assert "token" not in item
        assert "secret" not in item
        assert item["created_at"] == "2026-01-01T00:00:00Z"

    def test_empty_list(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        result = adapter.execute("resend.list_api_keys", {}, _credentials())
        assert result == {"data": []}


def test_capabilities_module_loads():
    """Mutating capabilities declare a write or destructive effect."""
    import json

    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("resend.") for i in ids)

    expected_destructive = {
        "resend.create_domain",
        "resend.verify_domain",
        "resend.send_email",
        "resend.send_batch",
        "resend.cancel_scheduled_email",
        "resend.create_audience",
        "resend.create_contact",
        "resend.update_contact",
        "resend.delete_contact",
        "resend.create_broadcast",
        "resend.send_broadcast",
    } | NEW_DESTRUCTIVE
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        if cid in expected_destructive:
            assert cap["effect"] in ("write", "destructive"), cid
        else:
            assert cap["effect"] == "read", cid
            assert cap.get("destructive") is not True
    json.dumps(CAPABILITIES)


# ---- Endpoint routing for the wider API surface ----------------------------

# (capability, params, method, path, json body (None = not sent), query params)
ROUTES = [
    # Domains
    (
        "resend.update_domain",
        {"domain_id": "D1", "open_tracking": True, "tls": "enforced"},
        "PATCH",
        "/domains/D1",
        {"open_tracking": True, "tls": "enforced"},
        None,
    ),
    ("resend.delete_domain", {"domain_id": "D1"}, "DELETE", "/domains/D1", None, None),
    (
        "resend.claim_domain",
        {"name": "mail.acme.com", "region": "eu-west-1"},
        "POST",
        "/domains/claim",
        {"name": "mail.acme.com", "region": "eu-west-1"},
        None,
    ),
    (
        "resend.get_domain_claim",
        {"domain_id": "D1"},
        "GET",
        "/domains/D1/claim",
        None,
        None,
    ),
    (
        "resend.verify_domain_claim",
        {"domain_id": "D1"},
        "POST",
        "/domains/D1/claim/verify",
        None,
        None,
    ),
    # Emails
    ("resend.list_emails", {"limit": 10}, "GET", "/emails", None, {"limit": 10}),
    (
        "resend.update_email",
        {"email_id": "EM1", "scheduled_at": "in 1 hour"},
        "PATCH",
        "/emails/EM1",
        {"scheduled_at": "in 1 hour"},
        None,
    ),
    (
        "resend.share_email",
        {"email_id": "EM1", "expires_in": "1 day"},
        "POST",
        "/emails/EM1/share",
        {"expires_in": "1 day"},
        None,
    ),
    (
        "resend.list_email_attachments",
        {"email_id": "EM1", "after": "AT0"},
        "GET",
        "/emails/EM1/attachments",
        None,
        {"after": "AT0"},
    ),
    (
        "resend.get_email_attachment",
        {"email_id": "EM1", "attachment_id": "AT1"},
        "GET",
        "/emails/EM1/attachments/AT1",
        None,
        None,
    ),
    # Receiving
    (
        "resend.list_received_emails",
        {"before": "R9"},
        "GET",
        "/emails/receiving",
        None,
        {"before": "R9"},
    ),
    (
        "resend.get_received_email",
        {"email_id": "R1"},
        "GET",
        "/emails/receiving/R1",
        None,
        None,
    ),
    (
        "resend.list_received_email_attachments",
        {"email_id": "R1"},
        "GET",
        "/emails/receiving/R1/attachments",
        None,
        None,
    ),
    (
        "resend.get_received_email_attachment",
        {"email_id": "R1", "attachment_id": "AT1"},
        "GET",
        "/emails/receiving/R1/attachments/AT1",
        None,
        None,
    ),
    # Contacts
    ("resend.get_contact", {"contact_id": "C1"}, "GET", "/contacts/C1", None, None),
    (
        "resend.list_contact_segments",
        {"contact_id": "C1", "limit": 5},
        "GET",
        "/contacts/C1/segments",
        None,
        {"limit": 5},
    ),
    (
        "resend.add_contact_to_segment",
        {"contact_id": "C1", "segment_id": "S1"},
        "POST",
        "/contacts/C1/segments/S1",
        None,
        None,
    ),
    (
        "resend.remove_contact_from_segment",
        {"contact_id": "C1", "segment_id": "S1"},
        "DELETE",
        "/contacts/C1/segments/S1",
        None,
        None,
    ),
    (
        "resend.list_contact_topics",
        {"contact_id": "C1"},
        "GET",
        "/contacts/C1/topics",
        None,
        None,
    ),
    (
        "resend.update_contact_topics",
        {"contact_id": "C1", "topics": [{"id": "T1", "subscription": "opt_out"}]},
        "PATCH",
        "/contacts/C1/topics",
        {"topics": [{"id": "T1", "subscription": "opt_out"}]},
        None,
    ),
    (
        "resend.list_contact_imports",
        {"status": "failed"},
        "GET",
        "/contacts/imports",
        None,
        {"status": "failed"},
    ),
    (
        "resend.get_contact_import",
        {"import_id": "I1"},
        "GET",
        "/contacts/imports/I1",
        None,
        None,
    ),
    # Contact properties
    ("resend.list_contact_properties", {}, "GET", "/contact-properties", None, None),
    (
        "resend.get_contact_property",
        {"property_id": "P1"},
        "GET",
        "/contact-properties/P1",
        None,
        None,
    ),
    (
        "resend.create_contact_property",
        {"key": "company", "type": "string", "fallback_value": "n/a"},
        "POST",
        "/contact-properties",
        {"key": "company", "type": "string", "fallback_value": "n/a"},
        None,
    ),
    (
        "resend.update_contact_property",
        {"property_id": "P1", "fallback_value": 0},
        "PATCH",
        "/contact-properties/P1",
        {"fallback_value": 0},
        None,
    ),
    (
        "resend.delete_contact_property",
        {"property_id": "P1"},
        "DELETE",
        "/contact-properties/P1",
        None,
        None,
    ),
    # Segments
    ("resend.list_segments", {}, "GET", "/segments", None, None),
    ("resend.get_segment", {"segment_id": "S1"}, "GET", "/segments/S1", None, None),
    (
        "resend.create_segment",
        {"name": "VIP", "filter": {"and": []}},
        "POST",
        "/segments",
        {"name": "VIP", "filter": {"and": []}},
        None,
    ),
    (
        "resend.update_segment",
        {"segment_id": "S1", "name": "VIPs"},
        "PATCH",
        "/segments/S1",
        {"name": "VIPs"},
        None,
    ),
    (
        "resend.delete_segment",
        {"segment_id": "S1"},
        "DELETE",
        "/segments/S1",
        None,
        None,
    ),
    (
        "resend.list_segment_contacts",
        {"segment_id": "S1"},
        "GET",
        "/segments/S1/contacts",
        None,
        None,
    ),
    # Topics
    ("resend.list_topics", {}, "GET", "/topics", None, None),
    ("resend.get_topic", {"topic_id": "T1"}, "GET", "/topics/T1", None, None),
    (
        "resend.create_topic",
        {"name": "Product news", "default_subscription": "opt_in"},
        "POST",
        "/topics",
        {"name": "Product news", "default_subscription": "opt_in"},
        None,
    ),
    (
        "resend.update_topic",
        {"topic_id": "T1", "visibility": "private"},
        "PATCH",
        "/topics/T1",
        {"visibility": "private"},
        None,
    ),
    ("resend.delete_topic", {"topic_id": "T1"}, "DELETE", "/topics/T1", None, None),
    # Broadcasts
    (
        "resend.get_broadcast",
        {"broadcast_id": "B1"},
        "GET",
        "/broadcasts/B1",
        None,
        None,
    ),
    (
        "resend.update_broadcast",
        {"broadcast_id": "B1", "subject": "New subject"},
        "PATCH",
        "/broadcasts/B1",
        {"subject": "New subject"},
        None,
    ),
    (
        "resend.delete_broadcast",
        {"broadcast_id": "B1"},
        "DELETE",
        "/broadcasts/B1",
        None,
        None,
    ),
    (
        "resend.cancel_broadcast",
        {"broadcast_id": "B1"},
        "POST",
        "/broadcasts/B1/cancel",
        None,
        None,
    ),
    (
        "resend.duplicate_broadcast",
        {"broadcast_id": "B1"},
        "POST",
        "/broadcasts/B1/duplicate",
        None,
        None,
    ),
    (
        "resend.list_broadcast_recipients",
        {"broadcast_id": "B1", "type": "bounced", "bounce_type": "permanent"},
        "GET",
        "/broadcasts/B1/recipients",
        None,
        {"type": "bounced", "bounce_type": "permanent"},
    ),
    (
        "resend.list_broadcast_clicked_links",
        {"broadcast_id": "B1"},
        "GET",
        "/broadcasts/B1/clicked-links",
        None,
        None,
    ),
    # Templates
    ("resend.list_templates", {"limit": 2}, "GET", "/templates", None, {"limit": 2}),
    (
        "resend.get_template",
        {"template_id": "welcome"},
        "GET",
        "/templates/welcome",
        None,
        None,
    ),
    (
        "resend.create_template",
        {"name": "Welcome", "html": "<p>Hi {{{NAME}}}</p>", "alias": "welcome"},
        "POST",
        "/templates",
        {"name": "Welcome", "html": "<p>Hi {{{NAME}}}</p>", "alias": "welcome"},
        None,
    ),
    (
        "resend.update_template",
        {"template_id": "TP1", "subject": "Hello"},
        "PATCH",
        "/templates/TP1",
        {"subject": "Hello"},
        None,
    ),
    (
        "resend.delete_template",
        {"template_id": "TP1"},
        "DELETE",
        "/templates/TP1",
        None,
        None,
    ),
    (
        "resend.publish_template",
        {"template_id": "TP1"},
        "POST",
        "/templates/TP1/publish",
        None,
        None,
    ),
    (
        "resend.duplicate_template",
        {"template_id": "TP1"},
        "POST",
        "/templates/TP1/duplicate",
        None,
        None,
    ),
    # Webhooks
    (
        "resend.update_webhook",
        {"webhook_id": "W1", "endpoint_url": "https://x.io/h", "status": "disabled"},
        "PATCH",
        "/webhooks/W1",
        {"endpoint": "https://x.io/h", "status": "disabled"},
        None,
    ),
    (
        "resend.delete_webhook",
        {"webhook_id": "W1"},
        "DELETE",
        "/webhooks/W1",
        None,
        None,
    ),
    (
        "resend.list_webhook_events",
        {"webhook_id": "W1", "limit": 3, "after": "EV0"},
        "GET",
        "/webhooks/W1/events",
        None,
        {"limit": 3, "after": "EV0"},
    ),
    (
        "resend.get_webhook_event",
        {"webhook_id": "W1", "event_id": "EV1"},
        "GET",
        "/webhooks/W1/events/EV1",
        None,
        None,
    ),
    (
        "resend.replay_webhook_event",
        {"webhook_id": "W1", "event_id": "EV1"},
        "POST",
        "/webhooks/W1/events/EV1/replay",
        None,
        None,
    ),
    (
        "resend.list_webhook_event_attempts",
        {"webhook_id": "W1", "event_id": "EV1"},
        "GET",
        "/webhooks/W1/events/EV1/attempts",
        None,
        None,
    ),
    # Suppressions
    (
        "resend.list_suppressions",
        {"origin": "bounce"},
        "GET",
        "/suppressions",
        None,
        {"origin": "bounce"},
    ),
    (
        "resend.get_suppression",
        {"suppression": "bob@x.com"},
        "GET",
        "/suppressions/bob@x.com",
        None,
        None,
    ),
    (
        "resend.add_suppression",
        {"email": "bob@x.com"},
        "POST",
        "/suppressions",
        {"email": "bob@x.com"},
        None,
    ),
    (
        "resend.remove_suppression",
        {"suppression": "SP1"},
        "DELETE",
        "/suppressions/SP1",
        None,
        None,
    ),
    (
        "resend.add_suppressions_batch",
        {"emails": ["a@x.com", "b@x.com"]},
        "POST",
        "/suppressions/batch/add",
        {"emails": ["a@x.com", "b@x.com"]},
        None,
    ),
    (
        "resend.remove_suppressions_batch",
        {"ids": ["SP1"]},
        "POST",
        "/suppressions/batch/remove",
        {"ids": ["SP1"]},
        None,
    ),
    # Logs and usage
    ("resend.list_logs", {"limit": 20}, "GET", "/logs", None, {"limit": 20}),
    ("resend.get_usage", {}, "GET", "/usage", None, None),
    # Automations
    (
        "resend.list_automations",
        {"status": "enabled"},
        "GET",
        "/automations",
        None,
        {"status": "enabled"},
    ),
    (
        "resend.get_automation",
        {"automation_id": "AU1"},
        "GET",
        "/automations/AU1",
        None,
        None,
    ),
    (
        "resend.update_automation",
        {"automation_id": "AU1", "status": "enabled"},
        "PATCH",
        "/automations/AU1",
        {"status": "enabled"},
        None,
    ),
    (
        "resend.delete_automation",
        {"automation_id": "AU1"},
        "DELETE",
        "/automations/AU1",
        None,
        None,
    ),
    (
        "resend.duplicate_automation",
        {"automation_id": "AU1"},
        "POST",
        "/automations/AU1/duplicate",
        None,
        None,
    ),
    (
        "resend.stop_automation",
        {"automation_id": "AU1"},
        "POST",
        "/automations/AU1/stop",
        None,
        None,
    ),
    (
        "resend.list_automation_runs",
        {"automation_id": "AU1", "status": ["failed", "cancelled"]},
        "GET",
        "/automations/AU1/runs",
        None,
        {"status": "failed,cancelled"},
    ),
    (
        "resend.get_automation_run",
        {"automation_id": "AU1", "run_id": "RU1"},
        "GET",
        "/automations/AU1/runs/RU1",
        None,
        None,
    ),
    # Events
    ("resend.list_events", {}, "GET", "/events", None, None),
    (
        "resend.get_event",
        {"event": "user.signed_up"},
        "GET",
        "/events/user.signed_up",
        None,
        None,
    ),
    (
        "resend.create_event",
        {"name": "user.signed_up", "schema": {"plan": "string"}},
        "POST",
        "/events",
        {"name": "user.signed_up", "schema": {"plan": "string"}},
        None,
    ),
    (
        "resend.update_event",
        {"event": "EVT1", "schema": None},
        "PATCH",
        "/events/EVT1",
        {"schema": None},
        None,
    ),
    ("resend.delete_event", {"event": "EVT1"}, "DELETE", "/events/EVT1", None, None),
    (
        "resend.send_event",
        {"event": "user.signed_up", "email": "a@x.com", "payload": {"plan": "pro"}},
        "POST",
        "/events/send",
        {"event": "user.signed_up", "email": "a@x.com", "payload": {"plan": "pro"}},
        None,
    ),
    # API keys and OAuth grants
    (
        "resend.update_api_key",
        {"api_key_id": "K1", "name": "ci"},
        "PATCH",
        "/api-keys/K1",
        {"name": "ci"},
        None,
    ),
    (
        "resend.delete_api_key",
        {"api_key_id": "K1"},
        "DELETE",
        "/api-keys/K1",
        None,
        None,
    ),
    ("resend.list_oauth_grants", {}, "GET", "/oauth/grants", None, None),
    (
        "resend.revoke_oauth_grant",
        {"grant_id": "G1"},
        "DELETE",
        "/oauth/grants/G1",
        None,
        None,
    ),
    # Segment metrics
    (
        "resend.get_segment_metrics",
        {"dimensions": ["segment"], "segment_ids": ["S1", "S2"]},
        "GET",
        "/segments/metrics",
        None,
        {"dimensions": "segment", "segment_id": "S1,S2"},
    ),
    # Inboxes
    ("resend.list_inboxes", {"limit": 5}, "GET", "/inboxes", None, {"limit": 5}),
    (
        "resend.get_inbox",
        {"inbox_id": "support@acme.com"},
        "GET",
        "/inboxes/support@acme.com",
        None,
        None,
    ),
    (
        "resend.create_inbox",
        {"email_address": "support@acme.com", "from_name": "Acme", "forwarding": True},
        "POST",
        "/inboxes",
        {"email_address": "support@acme.com", "from_name": "Acme", "forwarding": True},
        None,
    ),
    (
        "resend.update_inbox",
        {"inbox_id": "I1", "from_name": ""},
        "PATCH",
        "/inboxes/I1",
        {"from_name": ""},
        None,
    ),
    ("resend.delete_inbox", {"inbox_id": "I1"}, "DELETE", "/inboxes/I1", None, None),
    (
        "resend.get_inbox_agent",
        {"inbox_id": "I1"},
        "GET",
        "/inboxes/I1/agent",
        None,
        None,
    ),
    (
        "resend.update_inbox_agent",
        {"inbox_id": "I1", "tone": None, "actions": ["draft_reply"]},
        "PATCH",
        "/inboxes/I1/agent",
        {"tone": None, "actions": ["draft_reply"]},
        None,
    ),
    (
        "resend.list_inbox_labels",
        {"inbox_id": "I1"},
        "GET",
        "/inboxes/I1/labels",
        None,
        None,
    ),
    (
        "resend.create_inbox_label",
        {"inbox_id": "I1", "name": "Urgent", "color": "#FF0000"},
        "POST",
        "/inboxes/I1/labels",
        {"name": "Urgent", "color": "#FF0000"},
        None,
    ),
    (
        "resend.update_inbox_label",
        {"inbox_id": "I1", "label_id": "L1", "name": "Later"},
        "PATCH",
        "/inboxes/I1/labels/L1",
        {"name": "Later"},
        None,
    ),
    (
        "resend.delete_inbox_label",
        {"inbox_id": "I1", "label_id": "L1"},
        "DELETE",
        "/inboxes/I1/labels/L1",
        None,
        None,
    ),
    (
        "resend.list_inbox_threads",
        {"inbox_id": "I1", "folders": ["inbox", "sent"], "read": False, "limit": 10},
        "GET",
        "/inboxes/I1/threads",
        None,
        {"folders": "inbox,sent", "read": "false", "limit": 10},
    ),
    (
        "resend.search_inbox_threads",
        {
            "inbox_id": "I1",
            "query": '"refund request"',
            "from": ["ada@x.com", "bob"],
            "has_attachment": True,
            "start_date": "2026-09-01",
            "labels": ["L1"],
        },
        "GET",
        "/inboxes/I1/threads/search",
        None,
        {
            "query": '"refund request"',
            "from": "ada@x.com,bob",
            "has_attachment": "true",
            "start_date": "2026-09-01",
            "labels": "L1",
        },
    ),
    (
        "resend.get_inbox_thread",
        {"inbox_id": "I1", "thread_id": "T1"},
        "GET",
        "/inboxes/I1/threads/T1",
        None,
        None,
    ),
    (
        "resend.update_inbox_thread",
        {"inbox_id": "I1", "thread_id": "T1", "read": True, "folder": "archive"},
        "PATCH",
        "/inboxes/I1/threads/T1",
        {"read": True, "folder": "archive"},
        None,
    ),
    (
        "resend.delete_inbox_thread",
        {"inbox_id": "I1", "thread_id": "T1"},
        "DELETE",
        "/inboxes/I1/threads/T1",
        None,
        None,
    ),
    (
        "resend.add_inbox_thread_labels",
        {"inbox_id": "I1", "thread_id": "T1", "labels": ["L1", "L2"]},
        "POST",
        "/inboxes/I1/threads/T1/labels",
        {"labels": ["L1", "L2"]},
        None,
    ),
    (
        "resend.set_inbox_thread_labels",
        {"inbox_id": "I1", "thread_id": "T1", "labels": []},
        "PUT",
        "/inboxes/I1/threads/T1/labels",
        {"labels": []},
        None,
    ),
    (
        "resend.remove_inbox_thread_label",
        {"inbox_id": "I1", "thread_id": "T1", "label_id": "L1"},
        "DELETE",
        "/inboxes/I1/threads/T1/labels/L1",
        None,
        None,
    ),
    (
        "resend.list_inbox_thread_emails",
        {"inbox_id": "I1", "thread_id": "T1", "after": "E0"},
        "GET",
        "/inboxes/I1/threads/T1/emails",
        None,
        {"after": "E0"},
    ),
    (
        "resend.get_inbox_thread_email",
        {"inbox_id": "I1", "thread_id": "T1", "email_id": "E1"},
        "GET",
        "/inboxes/I1/threads/T1/emails/E1",
        None,
        None,
    ),
    (
        "resend.reply_inbox_thread_email",
        {
            "inbox_id": "I1",
            "thread_id": "T1",
            "email_id": "E1",
            "text": "Thanks!",
            "reply_all": True,
            "idempotency_key": "reply-1",
        },
        "POST",
        "/inboxes/I1/threads/T1/emails/E1/reply",
        {"text": "Thanks!", "reply_all": True},
        None,
    ),
    (
        "resend.forward_inbox_thread_email",
        {
            "inbox_id": "I1",
            "thread_id": "T1",
            "email_id": "E1",
            "to": ["ops@acme.com"],
            "text": "FYI",
            "idempotency_key": "fwd-1",
        },
        "POST",
        "/inboxes/I1/threads/T1/emails/E1/forward",
        {"to": ["ops@acme.com"], "text": "FYI"},
        None,
    ),
    (
        "resend.list_inbox_drafts",
        {"inbox_id": "I1", "limit": 3},
        "GET",
        "/inboxes/I1/drafts",
        None,
        {"limit": 3},
    ),
    (
        "resend.create_inbox_draft",
        {"inbox_id": "I1", "to": ["a@x.com"], "subject": "Hi", "text": "Hello"},
        "POST",
        "/inboxes/I1/drafts",
        {"to": ["a@x.com"], "subject": "Hi", "text": "Hello"},
        None,
    ),
    (
        "resend.get_inbox_draft",
        {"inbox_id": "I1", "draft_id": "DR1"},
        "GET",
        "/inboxes/I1/drafts/DR1",
        None,
        None,
    ),
    (
        "resend.update_inbox_draft",
        {"inbox_id": "I1", "draft_id": "DR1", "html": "<p>Hi</p>", "subject": None},
        "PATCH",
        "/inboxes/I1/drafts/DR1",
        {"subject": None, "html": "<p>Hi</p>"},
        None,
    ),
    (
        "resend.delete_inbox_draft",
        {"inbox_id": "I1", "draft_id": "DR1"},
        "DELETE",
        "/inboxes/I1/drafts/DR1",
        None,
        None,
    ),
    (
        "resend.send_inbox_draft",
        {"inbox_id": "I1", "draft_id": "DR1", "idempotency_key": "send-1"},
        "POST",
        "/inboxes/I1/drafts/DR1/send",
        None,
        None,
    ),
]


@pytest.mark.parametrize(
    "capability,params,method,path,body,query",
    ROUTES,
    ids=[r[0] for r in ROUTES],
)
def test_route(capability, params, method, path, body, query):
    upstream = {"object": "x", "id": "OK1", "data": [{"id": "OK1"}]}
    session = fake_session([FakeResponse(200, json_body=upstream)])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    assert result == upstream
    call = _last_call(session)
    assert call.args == (method, f"{API_BASE}{path}")
    assert call.kwargs["headers"]["Authorization"] == "Bearer re_test_abc"
    assert call.kwargs.get("json") == body
    assert call.kwargs.get("params") == query


@pytest.mark.parametrize(
    "capability,params,fallback",
    [
        ("resend.delete_domain", {"domain_id": "D1"}, {"id": "D1", "deleted": True}),
        ("resend.delete_template", {"template_id": "T"}, {"id": "T", "deleted": True}),
        (
            "resend.revoke_oauth_grant",
            {"grant_id": "G1"},
            {"id": "G1", "revoked": True},
        ),
        (
            "resend.remove_contact_from_segment",
            {"contact_id": "C1", "segment_id": "S1"},
            {"contact_id": "C1", "segment_id": "S1", "deleted": True},
        ),
        ("resend.delete_inbox", {"inbox_id": "I1"}, {"id": "I1", "deleted": True}),
        (
            "resend.delete_inbox_draft",
            {"inbox_id": "I1", "draft_id": "DR1"},
            {"id": "DR1", "deleted": True},
        ),
    ],
)
def test_delete_with_empty_body_returns_fallback(capability, params, fallback):
    session = fake_session([FakeResponse(200, content=b"")])
    adapter = _adapter_with(session)
    assert adapter.execute(capability, params, _credentials()) == fallback


NEW_DESTRUCTIVE = {
    cap
    for cap, _p, method, _path, _b, _q in ROUTES
    if method in ("POST", "PATCH", "PUT", "DELETE")
} | {
    "resend.create_webhook",
    "resend.rotate_webhook_signing_secret",
    "resend.create_contact_import",
    "resend.create_automation",
}


class TestPathSegments:
    def test_slash_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.get_template", {"template_id": "a/../b"}, _credentials()
        )
        assert _last_call(session).args == ("GET", f"{API_BASE}/templates/a%2F..%2Fb")

    @pytest.mark.parametrize("value", [".", ".."])
    def test_dot_segments_rejected(self, value):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.delete_domain", {"domain_id": value}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_email_contact_id_keeps_at_sign(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.get_contact", {"contact_id": "a+b@x.com"}, _credentials()
        )
        assert _last_call(session).args == ("GET", f"{API_BASE}/contacts/a%2Bb@x.com")


class TestRequireAny:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("resend.update_domain", {"domain_id": "D1"}),
            ("resend.update_topic", {"topic_id": "T1"}),
            ("resend.update_broadcast", {"broadcast_id": "B1"}),
            ("resend.update_template", {"template_id": "TP1"}),
            ("resend.update_webhook", {"webhook_id": "W1"}),
            ("resend.update_automation", {"automation_id": "AU1"}),
            ("resend.remove_suppressions_batch", {}),
            ("resend.update_event", {"event": "E"}),
            ("resend.update_contact_topics", {"contact_id": "C1", "topics": []}),
            ("resend.add_suppressions_batch", {"emails": []}),
            ("resend.list_broadcast_recipients", {"broadcast_id": "B1"}),
            ("resend.update_inbox", {"inbox_id": "I1"}),
            ("resend.update_inbox_agent", {"inbox_id": "I1"}),
            ("resend.update_inbox_label", {"inbox_id": "I1", "label_id": "L1"}),
            ("resend.update_inbox_thread", {"inbox_id": "I1", "thread_id": "T1"}),
            ("resend.update_inbox_draft", {"inbox_id": "I1", "draft_id": "DR1"}),
            (
                "resend.add_inbox_thread_labels",
                {"inbox_id": "I1", "thread_id": "T1", "labels": []},
            ),
        ],
    )
    def test_rejects_empty_update(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestEmailExtras:
    def test_send_with_template_needs_no_body(self):
        session = fake_session([FakeResponse(200, json_body={"id": "EM1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.send_email",
            {
                "from": "a@mail.acme.com",
                "to": ["b@x.com"],
                "subject": "hi",
                "template": {"id": "welcome", "variables": {"NAME": "Bo"}},
                "topic_id": "T1",
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body["template"] == {"id": "welcome", "variables": {"NAME": "Bo"}}
        assert body["topic_id"] == "T1"

    def test_template_supplies_from_and_subject(self):
        session = fake_session([FakeResponse(200, json_body={"id": "EM1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.send_email",
            {"to": ["b@x.com"], "template": {"id": "welcome"}},
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == {
            "to": ["b@x.com"],
            "template": {"id": "welcome"},
        }

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "resend.send_email",
                {"to": ["b@x.com"], "template": {"id": "welcome"}, "html": "<b>x</b>"},
            ),
            (
                "resend.send_batch",
                {
                    "emails": [
                        {"to": ["b@x.com"], "template": {"id": "welcome"}, "text": "x"}
                    ]
                },
            ),
            (
                "resend.send_batch",
                {"emails": [{"from": "a@x.com", "to": ["b@x.com"], "subject": "s"}]},
            ),
            ("resend.send_batch", {"emails": [{"to": ["b@x.com"], "text": "x"}]}),
        ],
    )
    def test_rejects_invalid_content(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_batch_template_items_need_no_from(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "EM1"}]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.send_batch",
            {"emails": [{"to": ["b@x.com"], "template": {"id": "welcome"}}]},
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == [
            {"to": ["b@x.com"], "template": {"id": "welcome"}}
        ]

    def test_batch_idempotency_key_header(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.send_batch",
            {
                "emails": [
                    {"from": "a@x.com", "to": ["b@x.com"], "subject": "s", "text": "t"}
                ],
                "idempotency_key": "batch-1",
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.kwargs["headers"]["Idempotency-Key"] == "batch-1"
        assert isinstance(call.kwargs["json"], list)

    def test_metrics_joins_lists(self):
        session = fake_session([FakeResponse(200, json_body={"totals": {"sent": 3}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.get_email_metrics",
            {
                "start_date": "2026-01-01",
                "granularity": "daily",
                "metrics": ["sent", "bounce_rate"],
                "dimensions": ["period", "domain"],
                "domain_ids": ["D1", "D2"],
            },
            _credentials(),
        )
        assert result["totals"]["sent"] == 3
        call = _last_call(session)
        assert call.args == ("GET", f"{API_BASE}/emails/metrics")
        assert call.kwargs["params"] == {
            "start_date": "2026-01-01",
            "granularity": "daily",
            "metrics": "sent,bounce_rate",
            "dimensions": "period,domain",
            "domain_id": "D1,D2",
        }

    def test_update_email_requires_scheduled_at(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("resend.update_email", {"email_id": "EM1"}, _credentials())


class TestPagination:
    @pytest.mark.parametrize(
        "capability,path",
        [
            ("resend.list_domains", "/domains"),
            ("resend.list_broadcasts", "/broadcasts"),
            ("resend.list_api_keys", "/api-keys"),
        ],
    )
    def test_existing_lists_forward_cursor(self, capability, path):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            capability, {"limit": 5, "after": "X", "junk": 1}, _credentials()
        )
        call = _last_call(session)
        assert call.args == ("GET", f"{API_BASE}{path}")
        assert call.kwargs["params"] == {"limit": 5, "after": "X"}


class TestGlobalContacts:
    def test_list_without_audience_hits_contacts(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("resend.list_contacts", {}, _credentials())
        assert _last_call(session).args == ("GET", f"{API_BASE}/contacts")

    def test_create_global_with_segments_and_topics(self):
        session = fake_session([FakeResponse(201, json_body={"id": "C9"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.create_contact",
            {
                "email": "a@x.com",
                "properties": {"company": "Acme"},
                "segment_ids": ["S1", "S2"],
                "topics": [{"id": "T1", "subscription": "opt_in"}],
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/contacts")
        assert call.kwargs["json"] == {
            "email": "a@x.com",
            "properties": {"company": "Acme"},
            "segments": [{"id": "S1"}, {"id": "S2"}],
            "topics": [{"id": "T1", "subscription": "opt_in"}],
        }

    def test_update_global(self):
        session = fake_session([FakeResponse(200, json_body={"id": "C1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.update_contact",
            {"contact_id": "a@x.com", "properties": {"plan": "pro"}},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args == ("PATCH", f"{API_BASE}/contacts/a@x.com")
        assert call.kwargs["json"] == {"properties": {"plan": "pro"}}

    def test_delete_global(self):
        session = fake_session([FakeResponse(200, json_body={"deleted": True})])
        adapter = _adapter_with(session)
        adapter.execute("resend.delete_contact", {"contact_id": "C1"}, _credentials())
        assert _last_call(session).args == ("DELETE", f"{API_BASE}/contacts/C1")


class TestContactImport:
    def test_multipart_upload(self):
        import json

        session = fake_session([FakeResponse(201, json_body={"id": "I1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.create_contact_import",
            {
                "csv": "email\na@x.com\n",
                "column_map": {"email": "email"},
                "on_conflict": "skip",
                "segment_ids": ["S1"],
            },
            _credentials(),
        )
        assert result == {"id": "I1"}
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/contacts/imports")
        name, payload, ctype = call.kwargs["files"]["file"]
        assert (name, payload, ctype) == (
            "contacts.csv",
            b"email\na@x.com\n",
            "text/csv",
        )
        form = call.kwargs["data"]
        assert json.loads(form["column_map"]) == {"email": "email"}
        assert form["on_conflict"] == "skip"
        assert json.loads(form["segments"]) == [{"id": "S1"}]
        assert "json" not in call.kwargs

    def test_requires_csv(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("resend.create_contact_import", {}, _credentials())


class TestBroadcastTargets:
    def test_create_with_segment(self):
        session = fake_session([FakeResponse(201, json_body={"id": "B3"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.create_broadcast",
            {
                "segment_id": "S1",
                "from": "a@mail.acme.com",
                "subject": "Hi",
                "text": "hello",
                "preview_text": "peek",
                "send": True,
                "scheduled_at": "in 1 hour",
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body["segment_id"] == "S1"
        assert "audience_id" not in body
        assert body["send"] is True
        assert body["preview_text"] == "peek"

    def test_create_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.create_broadcast",
                {"from": "a@x.com", "subject": "s", "text": "t"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSendEvent:
    def test_requires_exactly_one_target(self):
        adapter = _adapter_with(fake_session([]))
        for params in (
            {"event": "e"},
            {"event": "e", "email": "a@x.com", "contact_id": "C1"},
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute("resend.send_event", params, _credentials())
            assert exc.value.code == BAD_REQUEST


class TestAutomationCreate:
    def test_body(self):
        session = fake_session([FakeResponse(201, json_body={"id": "AU1"})])
        adapter = _adapter_with(session)
        steps = [{"key": "t", "type": "trigger", "config": {"event": "e"}}]
        adapter.execute(
            "resend.create_automation",
            {"name": "Onboarding", "steps": steps},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/automations")
        assert call.kwargs["json"] == {
            "name": "Onboarding",
            "steps": steps,
            "connections": [],
        }


class TestSecretScrubbing:
    def test_create_webhook_drops_signing_secret(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "W1", "signing_secret": "whsec_x"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.create_webhook",
            {"endpoint_url": "https://x.io/h", "events": ["email.bounced"]},
            _credentials(),
        )
        assert result == {"id": "W1"}
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/webhooks")
        assert call.kwargs["json"] == {
            "endpoint": "https://x.io/h",
            "events": ["email.bounced"],
        }

    def test_get_webhook_drops_signing_secret(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "W1", "signing_secret": "whsec_x"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.get_webhook", {"webhook_id": "W1"}, _credentials()
        )
        assert result == {"id": "W1"}
        assert _last_call(session).args == ("GET", f"{API_BASE}/webhooks/W1")

    def test_list_webhooks_drops_signing_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "has_more": False,
                        "data": [{"id": "W1", "signing_secret": "whsec_x"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("resend.list_webhooks", {}, _credentials())
        assert result == {"has_more": False, "data": [{"id": "W1"}]}

    def test_rotate_drops_signing_secret(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "W1", "signing_secret": "whsec_new"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.rotate_webhook_signing_secret", {"webhook_id": "W1"}, _credentials()
        )
        assert result == {"id": "W1"}
        assert _last_call(session).args == (
            "POST",
            f"{API_BASE}/webhooks/W1/signing-secret/rotate",
        )

    def test_get_log_scrubs_response_body(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "L1",
                        "endpoint": "/api-keys",
                        "request_body": {"name": "ci"},
                        "response_body": {"id": "K2", "token": "re_minted"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("resend.get_log", {"log_id": "L1"}, _credentials())
        assert result["response_body"] == {"id": "K2"}
        assert result["request_body"] == {"name": "ci"}
        assert _last_call(session).args == ("GET", f"{API_BASE}/logs/L1")

    def test_get_log_scrubs_nested_bodies(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "L2",
                        "endpoint": "/webhooks",
                        "request_body": {"webhook": {"secret": "whsec_in"}},
                        "response_body": {
                            "data": [
                                {"id": "W1", "signing_secret": "whsec_1"},
                                {"id": "W2", "signing_secret": "whsec_2"},
                            ]
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("resend.get_log", {"log_id": "L2"}, _credentials())
        assert result["response_body"] == {"data": [{"id": "W1"}, {"id": "W2"}]}
        assert result["request_body"] == {"webhook": {}}
        assert result["endpoint"] == "/webhooks"


class TestInboxes:
    @pytest.mark.parametrize(
        "capability,params,path,key",
        [
            (
                "resend.reply_inbox_thread_email",
                {
                    "inbox_id": "I1",
                    "thread_id": "T1",
                    "email_id": "E1",
                    "html": "<p>ok</p>",
                    "idempotency_key": "r-1",
                },
                "/inboxes/I1/threads/T1/emails/E1/reply",
                "r-1",
            ),
            (
                "resend.forward_inbox_thread_email",
                {
                    "inbox_id": "I1",
                    "thread_id": "T1",
                    "email_id": "E1",
                    "to": ["a@x.com"],
                    "idempotency_key": "f-1",
                },
                "/inboxes/I1/threads/T1/emails/E1/forward",
                "f-1",
            ),
            (
                "resend.send_inbox_draft",
                {
                    "inbox_id": "I1",
                    "draft_id": "DR1",
                    "headers": {"X-Ticket": "42"},
                    "idempotency_key": "s-1",
                },
                "/inboxes/I1/drafts/DR1/send",
                "s-1",
            ),
            (
                "resend.create_inbox_draft",
                {"inbox_id": "I1", "text": "x", "idempotency_key": "d-1"},
                "/inboxes/I1/drafts",
                "d-1",
            ),
        ],
    )
    def test_send_calls_forward_idempotency_header(self, capability, params, path, key):
        session = fake_session([FakeResponse(200, json_body={"id": "OUT1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert result == {"id": "OUT1"}
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}{path}")
        assert call.kwargs["headers"]["Idempotency-Key"] == key

    def test_send_draft_forwards_headers_body(self):
        session = fake_session([FakeResponse(200, json_body={"id": "OUT1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.send_inbox_draft",
            {
                "inbox_id": "I1",
                "draft_id": "DR1",
                "headers": {"X-Ticket": "42"},
                "idempotency_key": "s-1",
            },
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == {"headers": {"X-Ticket": "42"}}

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "resend.reply_inbox_thread_email",
                {"inbox_id": "I1", "thread_id": "T1", "email_id": "E1", "text": "x"},
            ),
            (
                "resend.forward_inbox_thread_email",
                {"inbox_id": "I1", "thread_id": "T1", "email_id": "E1", "to": ["a@x"]},
            ),
            ("resend.send_inbox_draft", {"inbox_id": "I1", "draft_id": "DR1"}),
        ],
    )
    def test_send_calls_require_idempotency_key(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "idempotency_key" in str(exc.value)
        session.request.assert_not_called()

    def test_reply_requires_non_blank_body(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.reply_inbox_thread_email",
                {
                    "inbox_id": "I1",
                    "thread_id": "T1",
                    "email_id": "E1",
                    "text": "   ",
                    "idempotency_key": "r-1",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_draft_reply_needs_both_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.create_inbox_draft",
                {"inbox_id": "I1", "thread_id": "T1", "text": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_reply_draft_with_only_ids(self):
        session = fake_session([FakeResponse(201, json_body={"id": "DR1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.create_inbox_draft",
            {"inbox_id": "I1", "thread_id": "T1", "reply_to_email_id": "E1"},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args == ("POST", f"{API_BASE}/inboxes/I1/drafts")
        assert call.kwargs["json"] == {"thread_id": "T1", "reply_to_email_id": "E1"}
        assert "Idempotency-Key" not in call.kwargs["headers"]

    def test_create_draft_requires_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.create_inbox_draft", {"inbox_id": "I1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_agent_clears_instructions_with_null(self):
        session = fake_session([FakeResponse(200, json_body={"id": "I1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.update_inbox_agent",
            {"inbox_id": "I1", "instructions": None},
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == {"instructions": None}

    def test_set_thread_labels_requires_array(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.set_inbox_thread_labels",
                {"inbox_id": "I1", "thread_id": "T1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_thread_label_returns_label_list(self):
        upstream = {"object": "list", "data": [{"id": "L2", "name": "Keep"}]}
        session = fake_session([FakeResponse(200, json_body=upstream)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "resend.remove_inbox_thread_label",
            {"inbox_id": "I1", "thread_id": "T1", "label_id": "L1"},
            _credentials(),
        )
        assert result == upstream

    def test_inbox_address_is_escaped_but_keeps_at_sign(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.list_inbox_drafts",
            {"inbox_id": "a/b@acme.com"},
            _credentials(),
        )
        assert _last_call(session).args == (
            "GET",
            f"{API_BASE}/inboxes/a%2Fb@acme.com/drafts",
        )

    def test_thread_id_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "resend.get_inbox_thread",
                {"inbox_id": "I1", "thread_id": ".."},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_threads_omits_unset_read(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "resend.list_inbox_threads",
            {"inbox_id": "I1", "read": None},
            _credentials(),
        )
        assert _last_call(session).kwargs.get("params") is None


class TestCapabilityDeclarations:
    def test_enum_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap["capability_id"], {}, {})
            assert "unknown capability" not in str(exc.value)

    def test_scope_options_cover_required_scopes(self):
        from capabilities import _SCOPE_OPTIONS, CAPABILITIES

        for cap in CAPABILITIES:
            listed = {
                o["scope"]
                for o in _SCOPE_OPTIONS
                if cap["capability_id"] in o["capabilities"]
            }
            assert listed == set(cap["required_scopes"]), cap["capability_id"]

    def test_default_scope_cannot_read_history_or_share(self):
        from capabilities import _SCOPE_OPTIONS

        default_caps = {
            c for o in _SCOPE_OPTIONS if o.get("default") for c in o["capabilities"]
        }
        assert default_caps == {
            "resend.send_email",
            "resend.send_batch",
            "resend.get_email",
            "resend.cancel_scheduled_email",
            "resend.update_email",
        }

    def test_param_descriptions_are_ui_copy(self):
        from capabilities import CAPABILITIES

        def walk(node):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    yield desc
                for v in node.values():
                    yield from walk(v)
            elif isinstance(node, list):
                for v in node:
                    yield from walk(v)

        for cap in CAPABILITIES:
            descs = [cap["description"], *walk(cap["parameter_schema"])]
            for desc in descs:
                assert "\u2014" not in desc and "\u2013" not in desc, desc
            for desc in descs[1:]:
                assert len(desc) <= 100, (cap["capability_id"], desc)
