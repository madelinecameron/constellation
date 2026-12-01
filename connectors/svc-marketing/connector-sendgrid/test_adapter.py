"""Tests for the SendGrid adapter."""

import pytest
import requests

from adapter import ROUTES, SENDGRID_BASE_URL, SendGridAdapter
from capabilities import CAPABILITIES
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.servicer import _validate_enum_from_references
from constellation_connector.testing import FakeResponse, fake_session


CREDS = {"api_key": "SG.test-key"}


def _adapter(responses, max_retries=0):
    session = fake_session(responses)
    http = HTTPClient(
        base_url=SENDGRID_BASE_URL, session=session, max_retries=max_retries
    )
    return SendGridAdapter(http=http), session


def _wire_url(session):
    args, kwargs = session.request.call_args
    return requests.Request(args[0], args[1], params=kwargs["params"]).prepare().url


class TestAuth:
    def test_missing_api_key_raises_invalid_token(self):
        adapter, _ = _adapter([FakeResponse(200, json_body={"result": []})])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.list_templates", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_access_token_fallback_accepted(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"result": []})])
        adapter.execute("sendgrid.list_templates", {}, {"access_token": "SG.other"})
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer SG.other"

    def test_bearer_header_set(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"result": []})])
        adapter.execute("sendgrid.list_templates", {}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer SG.test-key"
        assert headers["Content-Type"] == "application/json"


class TestErrors:
    def test_unknown_capability(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_401_maps_to_invalid_token(self):
        adapter, _ = _adapter([FakeResponse(401, text="unauthorized")])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.list_templates", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_maps_to_not_found(self):
        adapter, _ = _adapter([FakeResponse(404, text="not found")])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.get_template", {"template_id": "tpl_x"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_maps_to_rate_limited(self):
        adapter, _ = _adapter([FakeResponse(429, text="slow down")])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.list_templates", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_maps_to_upstream(self):
        adapter, _ = _adapter([FakeResponse(500, text="oops")])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.list_templates", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True


class TestSendMail:
    def test_send_with_inline_content(self):
        adapter, session = _adapter(
            [FakeResponse(202, headers={"X-Message-Id": "msg-1"}, content=b"")]
        )
        result = adapter.execute(
            "sendgrid.send_mail",
            {
                "from_email": "ops@example.com",
                "from_name": "Ops",
                "to": ["a@example.com", "b@example.com"],
                "subject": "hi",
                "content": "hello",
                "content_type": "text/html",
                "reply_to": "noreply@example.com",
            },
            CREDS,
        )
        assert result["accepted"] is True
        assert result["message_id"] == "msg-1"
        assert result["status_code"] == 202

        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/mail/send")
        body = call.kwargs["json"]
        assert body["from"] == {"email": "ops@example.com", "name": "Ops"}
        assert body["reply_to"] == {"email": "noreply@example.com"}
        assert body["subject"] == "hi"
        assert body["content"] == [{"type": "text/html", "value": "hello"}]
        assert body["personalizations"][0]["to"] == [
            {"email": "a@example.com"},
            {"email": "b@example.com"},
        ]

    def test_send_with_template(self):
        adapter, session = _adapter(
            [FakeResponse(202, headers={"X-Message-Id": "msg-2"}, content=b"")]
        )
        adapter.execute(
            "sendgrid.send_mail",
            {
                "from_email": "ops@example.com",
                "to": ["a@example.com"],
                "template_id": "d-abc",
                "dynamic_template_data": {"name": "Ada"},
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["template_id"] == "d-abc"
        assert "subject" not in body
        assert "content" not in body
        assert body["personalizations"][0]["dynamic_template_data"] == {"name": "Ada"}

    def test_send_with_batch_and_schedule(self):
        adapter, session = _adapter([FakeResponse(202, content=b"")])
        adapter.execute(
            "sendgrid.send_mail",
            {
                "from_email": "ops@example.com",
                "to": ["a@example.com"],
                "template_id": "d-abc",
                "batch_id": "batch-1",
                "send_at": 1767225600,
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["batch_id"] == "batch-1"
        assert body["send_at"] == 1767225600

    def test_send_omits_batch_and_schedule_by_default(self):
        adapter, session = _adapter([FakeResponse(202, content=b"")])
        adapter.execute(
            "sendgrid.send_mail",
            {
                "from_email": "ops@example.com",
                "to": ["a@example.com"],
                "template_id": "d",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert "batch_id" not in body
        assert "send_at" not in body

    def test_send_requires_from_email(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "sendgrid.send_mail",
                {"to": ["a@example.com"], "subject": "x", "content": "y"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_requires_to(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "sendgrid.send_mail",
                {"from_email": "ops@example.com", "subject": "x", "content": "y"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_requires_content_or_template(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "sendgrid.send_mail",
                {"from_email": "ops@example.com", "to": ["a@example.com"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestTemplates:
    def test_list_templates_defaults_to_dynamic(self):
        adapter, session = _adapter(
            [
                FakeResponse(
                    200, json_body={"result": [{"id": "d-1", "name": "Welcome"}]}
                )
            ]
        )
        result = adapter.execute("sendgrid.list_templates", {}, CREDS)
        assert result["templates"][0]["id"] == "d-1"
        params = session.request.call_args.kwargs["params"]
        assert params["generations"] == "dynamic"

    def test_get_template(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"id": "d-1", "name": "Welcome"})]
        )
        result = adapter.execute("sendgrid.get_template", {"template_id": "d-1"}, CREDS)
        assert result["template"]["id"] == "d-1"
        assert session.request.call_args.args[1].endswith("/templates/d-1")

    @pytest.mark.parametrize(
        "cap, params, path",
        [
            (
                "sendgrid.get_template",
                {"template_id": "x/../../api_keys"},
                "/templates/x%2F..%2F..%2Fapi_keys",
            ),
            (
                "sendgrid.get_list",
                {"list_id": "x/../../../api_keys"},
                "/marketing/lists/x%2F..%2F..%2F..%2Fapi_keys",
            ),
        ],
    )
    def test_path_ids_cannot_traverse(self, cap, params, path):
        adapter, session = _adapter([FakeResponse(200, json_body={})])
        adapter.execute(cap, params, CREDS)
        assert session.request.call_args.args[1] == SENDGRID_BASE_URL + path

    def test_get_template_rejects_dot_segment(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.get_template", {"template_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_get_template_requires_id(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.get_template", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContacts:
    def test_list_contacts(self):
        adapter, _ = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": [{"id": "c1", "email": "a@b.com"}],
                        "contact_count": 1,
                    },
                )
            ]
        )
        result = adapter.execute("sendgrid.list_contacts", {}, CREDS)
        assert result["contacts"][0]["id"] == "c1"
        assert result["contact_count"] == 1

    def test_add_contacts(self):
        adapter, session = _adapter([FakeResponse(202, json_body={"job_id": "job-1"})])
        result = adapter.execute(
            "sendgrid.add_contacts",
            {
                "contacts": [{"email": "a@example.com", "first_name": "Ada"}],
                "list_ids": ["list-1"],
            },
            CREDS,
        )
        assert result["job_id"] == "job-1"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        body = call.kwargs["json"]
        assert body["contacts"][0]["email"] == "a@example.com"
        assert body["list_ids"] == ["list-1"]

    def test_add_contacts_requires_non_empty(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.add_contacts", {"contacts": []}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestLists:
    def test_list_lists(self):
        adapter, _ = _adapter(
            [FakeResponse(200, json_body={"result": [{"id": "l1", "name": "VIPs"}]})]
        )
        result = adapter.execute("sendgrid.list_lists", {}, CREDS)
        assert result["lists"][0]["id"] == "l1"

    def test_get_list(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"id": "l1", "name": "VIPs"})]
        )
        result = adapter.execute(
            "sendgrid.get_list",
            {"list_id": "l1", "contact_sample": True},
            CREDS,
        )
        assert result["list"]["id"] == "l1"
        assert session.request.call_args.kwargs["params"]["contact_sample"] == "true"

    def test_get_list_requires_id(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.get_list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSuppressions:
    def test_list_suppressions_returns_array(self):
        adapter, _ = _adapter(
            [FakeResponse(200, json_body=[{"email": "x@y.com", "created": 1}])]
        )
        result = adapter.execute("sendgrid.list_suppressions", {}, CREDS)
        assert result["suppressions"][0]["email"] == "x@y.com"

    def test_list_suppressions_passes_time_window(self):
        adapter, session = _adapter([FakeResponse(200, json_body=[])])
        adapter.execute(
            "sendgrid.list_suppressions",
            {"start_time": 1700000000, "end_time": 1700100000, "limit": 50},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params["start_time"] == 1700000000
        assert params["end_time"] == 1700100000
        assert params["limit"] == 50


class TestStats:
    def test_get_email_stats_requires_start_date(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.get_email_stats", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_email_stats(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body=[{"date": "2026-05-01", "stats": []}])]
        )
        result = adapter.execute(
            "sendgrid.get_email_stats",
            {
                "start_date": "2026-05-01",
                "end_date": "2026-05-07",
                "aggregated_by": "week",
            },
            CREDS,
        )
        assert result["stats"][0]["date"] == "2026-05-01"
        params = session.request.call_args.kwargs["params"]
        assert params["start_date"] == "2026-05-01"
        assert params["end_date"] == "2026-05-07"
        assert params["aggregated_by"] == "week"


class TestSenders:
    def test_list_senders(self):
        adapter, _ = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": 1, "from": {"email": "ops@example.com"}}]
                    },
                )
            ]
        )
        result = adapter.execute("sendgrid.list_senders", {}, CREDS)
        assert result["senders"][0]["from"]["email"] == "ops@example.com"


# (capability suffix, params, method, path, query, json body, response, result)
ROUTE_CASES = [
    (
        "create_alert",
        {
            "type": "stats_notification",
            "email_to": "a@example.com",
            "frequency": "frequency-1",
        },
        "POST",
        "/alerts",
        None,
        {
            "type": "stats_notification",
            "email_to": "a@example.com",
            "frequency": "frequency-1",
        },
        {"id": "x1"},
        {"alert": {"id": "x1"}},
    ),
    (
        "list_alerts",
        {},
        "GET",
        "/alerts",
        None,
        None,
        [{"id": "x1"}],
        {"alerts": [{"id": "x1"}]},
    ),
    (
        "get_alert",
        {"alert_id": 10},
        "GET",
        "/alerts/10",
        None,
        None,
        {"id": "x1"},
        {"alert": {"id": "x1"}},
    ),
    (
        "update_alert",
        {"alert_id": 10, "email_to": "a@example.com"},
        "PATCH",
        "/alerts/10",
        None,
        {"email_to": "a@example.com"},
        {"id": "x1"},
        {"alert": {"id": "x1"}},
    ),
    (
        "delete_alert",
        {"alert_id": 10},
        "DELETE",
        "/alerts/10",
        None,
        None,
        None,
        {"deleted": True, "alert_id": 10},
    ),
    (
        "list_api_keys",
        {"limit": 10},
        "GET",
        "/api_keys",
        {"limit": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"api_keys": [{"id": "x1"}]},
    ),
    (
        "get_api_key",
        {"api_key_id": "api_key_id-1"},
        "GET",
        "/api_keys/api_key_id-1",
        None,
        None,
        {"result": [{"id": "x1"}]},
        {"api_key": {"id": "x1"}},
    ),
    (
        "rename_api_key",
        {"api_key_id": "api_key_id-1", "name": "name-1"},
        "PATCH",
        "/api_keys/api_key_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"api_key": {"id": "x1"}},
    ),
    (
        "update_api_key",
        {"api_key_id": "api_key_id-1", "name": "name-1", "scopes": ["scopes-1"]},
        "PUT",
        "/api_keys/api_key_id-1",
        None,
        {"name": "name-1", "scopes": ["scopes-1"]},
        {"id": "x1"},
        {"api_key": {"id": "x1"}},
    ),
    (
        "delete_api_key",
        {"api_key_id": "api_key_id-1"},
        "DELETE",
        "/api_keys/api_key_id-1",
        None,
        None,
        None,
        {"deleted": True, "api_key_id": "api_key_id-1"},
    ),
    (
        "list_authenticated_domains",
        {"limit": 10},
        "GET",
        "/whitelabel/domains",
        {"limit": 10},
        None,
        [{"id": "x1"}],
        {"domains": [{"id": "x1"}]},
    ),
    (
        "create_authenticated_domain",
        {"domain": "domain-1", "subdomain": "subdomain-1"},
        "POST",
        "/whitelabel/domains",
        None,
        {"domain": "domain-1", "subdomain": "subdomain-1"},
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "get_authenticated_domain",
        {"domain_id": "domain_id-1"},
        "GET",
        "/whitelabel/domains/domain_id-1",
        None,
        None,
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "update_authenticated_domain",
        {"domain_id": "domain_id-1", "default": True},
        "PATCH",
        "/whitelabel/domains/domain_id-1",
        None,
        {"default": True},
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "delete_authenticated_domain",
        {"domain_id": "domain_id-1"},
        "DELETE",
        "/whitelabel/domains/domain_id-1",
        None,
        None,
        None,
        {"deleted": True, "domain_id": "domain_id-1"},
    ),
    (
        "validate_authenticated_domain",
        {"domain_id": 10},
        "POST",
        "/whitelabel/domains/10/validate",
        None,
        None,
        {"id": "x1"},
        {"validation": {"id": "x1"}},
    ),
    (
        "add_authenticated_domain_ip",
        {"domain_id": 10, "ip": "ip-1"},
        "POST",
        "/whitelabel/domains/10/ips",
        None,
        {"ip": "ip-1"},
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "remove_authenticated_domain_ip",
        {"domain_id": 10, "ip": "ip-1"},
        "DELETE",
        "/whitelabel/domains/10/ips/ip-1",
        None,
        None,
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "get_default_authenticated_domain",
        {"domain": "domain-1"},
        "GET",
        "/whitelabel/domains/default",
        {"domain": "domain-1"},
        None,
        [{"id": "x1"}],
        {"domains": [{"id": "x1"}]},
    ),
    (
        "associate_authenticated_domain_subuser",
        {"domain_id": 10, "username": "username-1"},
        "POST",
        "/whitelabel/domains/10/subuser",
        None,
        {"username": "username-1"},
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "associate_authenticated_domain_subusers",
        {"domain_id": 10, "username": "username-1"},
        "POST",
        "/whitelabel/domains/10/subuser:add",
        None,
        {"username": "username-1"},
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "disassociate_authenticated_domain_subuser",
        {"domain_id": 10, "username": "username-1"},
        "DELETE",
        "/whitelabel/domains/10/subuser",
        {"username": "username-1"},
        None,
        None,
        {"deleted": True, "domain_id": 10},
    ),
    (
        "get_subuser_authenticated_domain",
        {"username": "username-1"},
        "GET",
        "/whitelabel/domains/subuser",
        {"username": "username-1"},
        None,
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "list_subuser_authenticated_domains",
        {"username": "username-1"},
        "GET",
        "/whitelabel/domains/subuser/all",
        {"username": "username-1"},
        None,
        [{"id": "x1"}],
        {"domains": [{"id": "x1"}]},
    ),
    (
        "disassociate_subuser_authenticated_domains",
        {"username": "username-1"},
        "DELETE",
        "/whitelabel/domains/subuser",
        {"username": "username-1"},
        None,
        None,
        {"deleted": True},
    ),
    (
        "email_dns_records",
        {
            "link_id": 10,
            "domain_id": 10,
            "email": "a@example.com",
            "message": "message-1",
        },
        "POST",
        "/whitelabel/dns/email",
        None,
        {
            "link_id": 10,
            "domain_id": 10,
            "email": "a@example.com",
            "message": "message-1",
        },
        None,
        {"sent": True},
    ),
    (
        "list_branded_links",
        {"limit": 10},
        "GET",
        "/whitelabel/links",
        {"limit": 10},
        None,
        [{"id": "x1"}],
        {"links": [{"id": "x1"}]},
    ),
    (
        "create_branded_link",
        {"domain": "domain-1", "subdomain": "subdomain-1"},
        "POST",
        "/whitelabel/links",
        None,
        {"domain": "domain-1", "subdomain": "subdomain-1"},
        {"id": "x1"},
        {"link": {"id": "x1"}},
    ),
    (
        "get_branded_link",
        {"link_id": 10},
        "GET",
        "/whitelabel/links/10",
        None,
        None,
        {"id": "x1"},
        {"link": {"id": "x1"}},
    ),
    (
        "update_branded_link",
        {"link_id": 10, "default": True},
        "PATCH",
        "/whitelabel/links/10",
        None,
        {"default": True},
        {"id": "x1"},
        {"link": {"id": "x1"}},
    ),
    (
        "delete_branded_link",
        {"link_id": 10},
        "DELETE",
        "/whitelabel/links/10",
        None,
        None,
        None,
        {"deleted": True, "link_id": 10},
    ),
    (
        "validate_branded_link",
        {"link_id": 10},
        "POST",
        "/whitelabel/links/10/validate",
        None,
        None,
        {"id": "x1"},
        {"validation": {"id": "x1"}},
    ),
    (
        "get_default_branded_link",
        {"domain": "domain-1"},
        "GET",
        "/whitelabel/links/default",
        {"domain": "domain-1"},
        None,
        {"id": "x1"},
        {"link": {"id": "x1"}},
    ),
    (
        "associate_branded_link_subuser",
        {"link_id": 10, "username": "username-1"},
        "POST",
        "/whitelabel/links/10/subuser",
        None,
        {"username": "username-1"},
        {"id": "x1"},
        {"link": {"id": "x1"}},
    ),
    (
        "get_subuser_branded_link",
        {"username": "username-1"},
        "GET",
        "/whitelabel/links/subuser",
        {"username": "username-1"},
        None,
        {"id": "x1"},
        {"link": {"id": "x1"}},
    ),
    (
        "disassociate_branded_link_subuser",
        {"username": "username-1"},
        "DELETE",
        "/whitelabel/links/subuser",
        {"username": "username-1"},
        None,
        None,
        {"deleted": True},
    ),
    (
        "list_reverse_dns",
        {"limit": 10},
        "GET",
        "/whitelabel/ips",
        {"limit": 10},
        None,
        [{"id": "x1"}],
        {"reverse_dns": [{"id": "x1"}]},
    ),
    (
        "create_reverse_dns",
        {"ip": "ip-1", "domain": "domain-1", "subdomain": "subdomain-1"},
        "POST",
        "/whitelabel/ips",
        None,
        {"ip": "ip-1", "subdomain": "subdomain-1", "domain": "domain-1"},
        {"id": "x1"},
        {"reverse_dns": {"id": "x1"}},
    ),
    (
        "get_reverse_dns",
        {"reverse_dns_id": "reverse_dns_id-1"},
        "GET",
        "/whitelabel/ips/reverse_dns_id-1",
        None,
        None,
        {"id": "x1"},
        {"reverse_dns": {"id": "x1"}},
    ),
    (
        "delete_reverse_dns",
        {"reverse_dns_id": "reverse_dns_id-1"},
        "DELETE",
        "/whitelabel/ips/reverse_dns_id-1",
        None,
        None,
        None,
        {"deleted": True, "reverse_dns_id": "reverse_dns_id-1"},
    ),
    (
        "validate_reverse_dns",
        {"reverse_dns_id": "reverse_dns_id-1"},
        "POST",
        "/whitelabel/ips/reverse_dns_id-1/validate",
        None,
        None,
        {"id": "x1"},
        {"validation": {"id": "x1"}},
    ),
    (
        "list_messages",
        {"query": "query-1", "limit": 1.5},
        "GET",
        "/messages",
        {"query": "query-1", "limit": 1.5},
        None,
        {"messages": [{"id": "x1"}]},
        {"messages": [{"id": "x1"}]},
    ),
    (
        "get_message",
        {"msg_id": "msg_id-1"},
        "GET",
        "/messages/msg_id-1",
        None,
        None,
        {"id": "x1"},
        {"message": {"id": "x1"}},
    ),
    (
        "request_messages_csv",
        {"query": "query-1"},
        "POST",
        "/messages/download",
        {"query": "query-1"},
        None,
        {"id": "x1"},
        {"request": {"id": "x1"}},
    ),
    (
        "get_messages_csv_download",
        {"download_uuid": "download_uuid-1"},
        "GET",
        "/messages/download/download_uuid-1",
        None,
        None,
        {"id": "x1"},
        {"download": {"id": "x1"}},
    ),
    (
        "search_email_logs",
        {"query": "query-1"},
        "POST",
        "/logs",
        None,
        {"query": "query-1"},
        {"messages": [{"id": "x1"}]},
        {"messages": [{"id": "x1"}]},
    ),
    (
        "get_email_log",
        {"sg_message_id": "sg_message_id-1", "subuser": "subuser-1"},
        "GET",
        "/logs/sg_message_id-1",
        {"subuser": "subuser-1"},
        None,
        {"id": "x1"},
        {"message": {"id": "x1"}},
    ),
    (
        "validate_email",
        {"email": "a@example.com", "source": "source-1"},
        "POST",
        "/validations/email",
        None,
        {"email": "a@example.com", "source": "source-1"},
        {"result": {"id": "x1"}},
        {"result": {"id": "x1"}},
    ),
    (
        "list_email_validation_jobs",
        {},
        "GET",
        "/validations/email/jobs",
        None,
        None,
        {"result": [{"id": "x1"}]},
        {"jobs": [{"id": "x1"}]},
    ),
    (
        "get_email_validation_job",
        {"job_id": "job_id-1"},
        "GET",
        "/validations/email/jobs/job_id-1",
        None,
        None,
        {"result": {"id": "x1"}},
        {"job": {"id": "x1"}},
    ),
    (
        "get_enforced_tls",
        {},
        "GET",
        "/user/settings/enforced_tls",
        None,
        None,
        {"id": "x1"},
        {"settings": {"id": "x1"}},
    ),
    (
        "update_enforced_tls",
        {"require_tls": True},
        "PATCH",
        "/user/settings/enforced_tls",
        None,
        {"require_tls": True},
        {"id": "x1"},
        {"settings": {"id": "x1"}},
    ),
    (
        "list_integrations",
        {},
        "GET",
        "/marketing/integrations",
        None,
        None,
        {"result": [{"id": "x1", "write_key": "secret"}]},
        {"integrations": [{"id": "x1"}]},
    ),
    (
        "create_integration",
        {
            "destination": "Segment",
            "filters": {"k": "v"},
            "properties": {"k": "v"},
            "label": "label-1",
        },
        "POST",
        "/marketing/integrations",
        None,
        {
            "destination": "Segment",
            "filters": {"k": "v"},
            "properties": {"k": "v"},
            "label": "label-1",
        },
        {"id": "x1", "properties": {"write_key": "secret"}},
        {"integration": {"id": "x1", "properties": {}}},
    ),
    (
        "get_integration",
        {"integration_id": "integration_id-1"},
        "GET",
        "/marketing/integrations/integration_id-1",
        None,
        None,
        {"id": "x1", "properties": {"write_key": "secret"}},
        {"integration": {"id": "x1", "properties": {}}},
    ),
    (
        "update_integration",
        {"integration_id": "integration_id-1", "destination": "Segment"},
        "PATCH",
        "/marketing/integrations/integration_id-1",
        None,
        {"destination": "Segment"},
        {"id": "x1", "properties": {"write_key": "secret"}},
        {"integration": {"id": "x1", "properties": {}}},
    ),
    (
        "delete_integrations",
        {"ids": ["ids-1", "ids-2"]},
        "DELETE",
        "/marketing/integrations",
        {"ids": "ids-1,ids-2"},
        None,
        None,
        {"deleted": True},
    ),
    (
        "list_access_activity",
        {"limit": 10},
        "GET",
        "/access_settings/activity",
        {"limit": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"activity": [{"id": "x1"}]},
    ),
    (
        "list_allowed_ips",
        {},
        "GET",
        "/access_settings/whitelist",
        None,
        None,
        {"result": [{"id": "x1"}]},
        {"allowed_ips": [{"id": "x1"}]},
    ),
    (
        "add_allowed_ips",
        {"ips": ["ips-1"]},
        "POST",
        "/access_settings/whitelist",
        None,
        {"ips": ["ips-1"]},
        {"result": [{"id": "x1"}]},
        {"allowed_ips": [{"id": "x1"}]},
    ),
    (
        "get_allowed_ip",
        {"rule_id": "rule_id-1"},
        "GET",
        "/access_settings/whitelist/rule_id-1",
        None,
        None,
        {"result": [{"id": "x1"}]},
        {"allowed_ip": {"id": "x1"}},
    ),
    (
        "delete_allowed_ips",
        {"ids": [1]},
        "DELETE",
        "/access_settings/whitelist",
        None,
        {"ids": [1]},
        None,
        {"deleted": True},
    ),
    (
        "delete_allowed_ip",
        {"rule_id": "rule_id-1"},
        "DELETE",
        "/access_settings/whitelist/rule_id-1",
        None,
        None,
        None,
        {"deleted": True, "rule_id": "rule_id-1"},
    ),
    (
        "list_send_ips",
        {"ip": "ip-1"},
        "GET",
        "/send_ips/ips",
        {"ip": "ip-1"},
        None,
        {"result": [{"id": "x1"}]},
        {"ips": [{"id": "x1"}]},
    ),
    (
        "add_send_ip",
        {
            "is_auto_warmup": True,
            "is_parent_assigned": True,
            "subusers": ["subusers-1"],
        },
        "POST",
        "/send_ips/ips",
        None,
        {
            "is_auto_warmup": True,
            "is_parent_assigned": True,
            "subusers": ["subusers-1"],
        },
        {"id": "x1"},
        {"ip": {"id": "x1"}},
    ),
    (
        "get_send_ip",
        {"ip": "ip-1", "include_region": True},
        "GET",
        "/send_ips/ips/ip-1",
        {"include_region": "true"},
        None,
        {"id": "x1"},
        {"ip": {"id": "x1"}},
    ),
    (
        "update_send_ip",
        {"ip": "ip-1", "is_auto_warmup": True},
        "PATCH",
        "/send_ips/ips/ip-1",
        None,
        {"is_auto_warmup": True},
        {"id": "x1"},
        {"ip": {"id": "x1"}},
    ),
    (
        "list_send_ip_subusers",
        {"ip": "ip-1", "after_key": 10},
        "GET",
        "/send_ips/ips/ip-1/subusers",
        {"after_key": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"subusers": [{"id": "x1"}]},
    ),
    (
        "add_send_ip_subusers",
        {"ip": "ip-1", "subusers": ["subusers-1"]},
        "POST",
        "/send_ips/ips/ip-1/subusers:batchAdd",
        None,
        {"subusers": ["subusers-1"]},
        {"id": "x1"},
        {"ip": {"id": "x1"}},
    ),
    (
        "remove_send_ip_subusers",
        {"ip": "ip-1", "subusers": ["subusers-1"]},
        "POST",
        "/send_ips/ips/ip-1/subusers:batchDelete",
        None,
        {"subusers": ["subusers-1"]},
        None,
        {"removed": True, "ip": "ip-1"},
    ),
    (
        "list_send_ip_pools",
        {"limit": 10},
        "GET",
        "/send_ips/pools",
        {"limit": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"pools": [{"id": "x1"}]},
    ),
    (
        "create_send_ip_pool",
        {"name": "name-1", "ips": ["ips-1"]},
        "POST",
        "/send_ips/pools",
        None,
        {"name": "name-1", "ips": ["ips-1"]},
        {"id": "x1"},
        {"pool": {"id": "x1"}},
    ),
    (
        "get_send_ip_pool",
        {"pool_id": "pool_id-1", "include_region": True},
        "GET",
        "/send_ips/pools/pool_id-1",
        {"include_region": "true"},
        None,
        {"id": "x1"},
        {"pool": {"id": "x1"}},
    ),
    (
        "update_send_ip_pool",
        {"pool_id": "pool_id-1", "name": "name-1"},
        "PUT",
        "/send_ips/pools/pool_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"pool": {"id": "x1"}},
    ),
    (
        "delete_send_ip_pool",
        {"pool_id": "pool_id-1"},
        "DELETE",
        "/send_ips/pools/pool_id-1",
        None,
        None,
        None,
        {"deleted": True, "pool_id": "pool_id-1"},
    ),
    (
        "list_send_ip_pool_ips",
        {"pool_id": "pool_id-1", "limit": 10},
        "GET",
        "/send_ips/pools/pool_id-1/ips",
        {"limit": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"ips": [{"id": "x1"}]},
    ),
    (
        "add_send_ip_pool_ips",
        {"pool_id": "pool_id-1", "ips": ["ips-1"]},
        "POST",
        "/send_ips/pools/pool_id-1/ips:batchAdd",
        None,
        {"ips": ["ips-1"]},
        {"id": "x1"},
        {"pool": {"id": "x1"}},
    ),
    (
        "remove_send_ip_pool_ips",
        {"pool_id": "pool_id-1", "ips": ["ips-1"]},
        "POST",
        "/send_ips/pools/pool_id-1/ips:batchDelete",
        None,
        {"ips": ["ips-1"]},
        None,
        {"removed": True, "pool_id": "pool_id-1"},
    ),
    (
        "list_ips",
        {"ip": "ip-1"},
        "GET",
        "/ips",
        {"ip": "ip-1"},
        None,
        [{"id": "x1"}],
        {"ips": [{"id": "x1"}]},
    ),
    (
        "add_ips",
        {"count": 10, "subusers": ["subusers-1"]},
        "POST",
        "/ips",
        None,
        {"count": 10, "subusers": ["subusers-1"]},
        {"id": "x1"},
        {"result": {"id": "x1"}},
    ),
    (
        "get_ip",
        {"ip_address": "ip_address-1"},
        "GET",
        "/ips/ip_address-1",
        None,
        None,
        {"id": "x1"},
        {"ip": {"id": "x1"}},
    ),
    (
        "list_assigned_ips",
        {},
        "GET",
        "/ips/assigned",
        None,
        None,
        [{"id": "x1"}],
        {"ips": [{"id": "x1"}]},
    ),
    (
        "get_remaining_ip_count",
        {},
        "GET",
        "/ips/remaining",
        None,
        None,
        {"results": [{"id": "x1"}]},
        {"remaining": [{"id": "x1"}]},
    ),
    (
        "list_ip_pools",
        {},
        "GET",
        "/ips/pools",
        None,
        None,
        [{"id": "x1"}],
        {"pools": [{"id": "x1"}]},
    ),
    (
        "create_ip_pool",
        {"name": "name-1"},
        "POST",
        "/ips/pools",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"pool": {"id": "x1"}},
    ),
    (
        "get_ip_pool",
        {"pool_name": "pool_name-1"},
        "GET",
        "/ips/pools/pool_name-1",
        None,
        None,
        {"id": "x1"},
        {"pool": {"id": "x1"}},
    ),
    (
        "rename_ip_pool",
        {"pool_name": "pool_name-1", "name": "name-1"},
        "PUT",
        "/ips/pools/pool_name-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"pool": {"id": "x1"}},
    ),
    (
        "delete_ip_pool",
        {"pool_name": "pool_name-1"},
        "DELETE",
        "/ips/pools/pool_name-1",
        None,
        None,
        None,
        {"deleted": True, "pool_name": "pool_name-1"},
    ),
    (
        "add_ip_to_pool",
        {"pool_name": "pool_name-1", "ip": "ip-1"},
        "POST",
        "/ips/pools/pool_name-1/ips",
        None,
        {"ip": "ip-1"},
        {"id": "x1"},
        {"ip": {"id": "x1"}},
    ),
    (
        "remove_ip_from_pool",
        {"pool_name": "pool_name-1", "ip": "ip-1"},
        "DELETE",
        "/ips/pools/pool_name-1/ips/ip-1",
        None,
        None,
        None,
        {"deleted": True, "pool_name": "pool_name-1", "ip": "ip-1"},
    ),
    (
        "list_ip_warmups",
        {},
        "GET",
        "/ips/warmup",
        None,
        None,
        [{"id": "x1"}],
        {"ips": [{"id": "x1"}]},
    ),
    (
        "start_ip_warmup",
        {"ip": "ip-1"},
        "POST",
        "/ips/warmup",
        None,
        {"ip": "ip-1"},
        [{"id": "x1"}],
        {"ips": [{"id": "x1"}]},
    ),
    (
        "get_ip_warmup",
        {"ip_address": "ip_address-1"},
        "GET",
        "/ips/warmup/ip_address-1",
        None,
        None,
        [{"id": "x1"}],
        {"ips": [{"id": "x1"}]},
    ),
    (
        "stop_ip_warmup",
        {"ip_address": "ip_address-1"},
        "DELETE",
        "/ips/warmup/ip_address-1",
        None,
        None,
        None,
        {"deleted": True, "ip_address": "ip_address-1"},
    ),
    (
        "list_mail_settings",
        {"limit": 10},
        "GET",
        "/mail_settings",
        {"limit": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"mail_settings": [{"id": "x1"}]},
    ),
    (
        "get_address_whitelist_setting",
        {},
        "GET",
        "/mail_settings/address_whitelist",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_address_whitelist_setting",
        {"enabled": True},
        "PATCH",
        "/mail_settings/address_whitelist",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_bounce_purge_setting",
        {},
        "GET",
        "/mail_settings/bounce_purge",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_bounce_purge_setting",
        {"enabled": True},
        "PATCH",
        "/mail_settings/bounce_purge",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_footer_setting",
        {},
        "GET",
        "/mail_settings/footer",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_footer_setting",
        {"enabled": True},
        "PATCH",
        "/mail_settings/footer",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_forward_bounce_setting",
        {},
        "GET",
        "/mail_settings/forward_bounce",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_forward_bounce_setting",
        {"email": "a@example.com"},
        "PATCH",
        "/mail_settings/forward_bounce",
        None,
        {"email": "a@example.com"},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_forward_spam_setting",
        {},
        "GET",
        "/mail_settings/forward_spam",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_forward_spam_setting",
        {"email": "a@example.com"},
        "PATCH",
        "/mail_settings/forward_spam",
        None,
        {"email": "a@example.com"},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_template_setting",
        {},
        "GET",
        "/mail_settings/template",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_template_setting",
        {"enabled": True},
        "PATCH",
        "/mail_settings/template",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "create_mail_batch",
        {},
        "POST",
        "/mail/batch",
        None,
        None,
        {"id": "x1"},
        {"batch": {"id": "x1"}},
    ),
    (
        "get_mail_batch",
        {"batch_id": "batch_id-1"},
        "GET",
        "/mail/batch/batch_id-1",
        None,
        None,
        {"id": "x1"},
        {"batch": {"id": "x1"}},
    ),
    (
        "list_scheduled_sends",
        {},
        "GET",
        "/user/scheduled_sends",
        None,
        None,
        [{"id": "x1"}],
        {"scheduled_sends": [{"id": "x1"}]},
    ),
    (
        "create_scheduled_send",
        {"batch_id": "batch_id-1", "status": "pause"},
        "POST",
        "/user/scheduled_sends",
        None,
        {"batch_id": "batch_id-1", "status": "pause"},
        {"id": "x1"},
        {"scheduled_send": {"id": "x1"}},
    ),
    (
        "get_scheduled_send",
        {"batch_id": "batch_id-1"},
        "GET",
        "/user/scheduled_sends/batch_id-1",
        None,
        None,
        [{"id": "x1"}],
        {"scheduled_sends": [{"id": "x1"}]},
    ),
    (
        "update_scheduled_send",
        {"batch_id": "batch_id-1", "status": "cancel"},
        "PATCH",
        "/user/scheduled_sends/batch_id-1",
        None,
        {"status": "cancel"},
        None,
        {"updated": True, "batch_id": "batch_id-1"},
    ),
    (
        "delete_scheduled_send",
        {"batch_id": "batch_id-1"},
        "DELETE",
        "/user/scheduled_sends/batch_id-1",
        None,
        None,
        None,
        {"deleted": True, "batch_id": "batch_id-1"},
    ),
    (
        "get_contact",
        {"contact_id": "contact_id-1"},
        "GET",
        "/marketing/contacts/contact_id-1",
        None,
        None,
        {"id": "x1"},
        {"contact": {"id": "x1"}},
    ),
    (
        "get_contacts_by_ids",
        {"ids": ["ids-1"]},
        "POST",
        "/marketing/contacts/batch",
        None,
        {"ids": ["ids-1"]},
        {"result": [{"id": "x1"}]},
        {"contacts": [{"id": "x1"}]},
    ),
    (
        "search_contacts",
        {"query": "query-1"},
        "POST",
        "/marketing/contacts/search",
        None,
        {"query": "query-1"},
        {"result": [{"id": "x1"}], "contact_count": 1},
        {"contacts": [{"id": "x1"}], "contact_count": 1},
    ),
    (
        "search_contacts_by_emails",
        {"emails": ["emails-1"], "phone_number_id": "phone_number_id-1"},
        "POST",
        "/marketing/contacts/search/emails",
        None,
        {"emails": ["emails-1"], "phone_number_id": "phone_number_id-1"},
        {"result": {"id": "x1"}},
        {"contacts": {"id": "x1"}},
    ),
    (
        "search_contacts_by_identifiers",
        {"identifier_type": "email", "identifiers": ["identifiers-1"]},
        "POST",
        "/marketing/contacts/search/identifiers/email",
        None,
        {"identifiers": ["identifiers-1"]},
        {"result": {"id": "x1"}},
        {"contacts": {"id": "x1"}},
    ),
    (
        "get_contact_count",
        {},
        "GET",
        "/marketing/contacts/count",
        None,
        None,
        {"id": "x1"},
        {"count": {"id": "x1"}},
    ),
    (
        "delete_contacts",
        {"delete_all_contacts": "delete_all_contacts-1"},
        "DELETE",
        "/marketing/contacts",
        {"delete_all_contacts": "delete_all_contacts-1"},
        None,
        {"id": "x1"},
        {"job": {"id": "x1"}},
    ),
    (
        "delete_contact_identifier",
        {
            "contact_id": "contact_id-1",
            "identifier_type": "EMAIL",
            "identifier_value": "identifier_value-1",
        },
        "DELETE",
        "/marketing/contacts/contact_id-1/identifiers",
        None,
        {"identifier_type": "EMAIL", "identifier_value": "identifier_value-1"},
        {"id": "x1"},
        {"job": {"id": "x1"}},
    ),
    (
        "export_contacts",
        {"list_ids": ["list_ids-1"]},
        "POST",
        "/marketing/contacts/exports",
        None,
        {"list_ids": ["list_ids-1"]},
        {"id": "x1"},
        {"export": {"id": "x1"}},
    ),
    (
        "list_contact_exports",
        {},
        "GET",
        "/marketing/contacts/exports",
        None,
        None,
        {"result": [{"id": "x1"}]},
        {"exports": [{"id": "x1"}]},
    ),
    (
        "get_contact_export",
        {"export_id": "export_id-1"},
        "GET",
        "/marketing/contacts/exports/export_id-1",
        None,
        None,
        {"id": "x1"},
        {"export": {"id": "x1"}},
    ),
    (
        "get_contact_import",
        {"job_id": "job_id-1"},
        "GET",
        "/marketing/contacts/imports/job_id-1",
        None,
        None,
        {"id": "x1"},
        {"import": {"id": "x1"}},
    ),
    (
        "list_field_definitions",
        {},
        "GET",
        "/marketing/field_definitions",
        None,
        None,
        {"custom_fields": [{"id": "x1"}], "reserved_fields": 1},
        {"custom_fields": [{"id": "x1"}], "reserved_fields": 1},
    ),
    (
        "create_field_definition",
        {"name": "name-1", "field_type": "Text"},
        "POST",
        "/marketing/field_definitions",
        None,
        {"name": "name-1", "field_type": "Text"},
        {"id": "x1"},
        {"custom_field": {"id": "x1"}},
    ),
    (
        "update_field_definition",
        {"custom_field_id": "custom_field_id-1", "name": "name-1"},
        "PATCH",
        "/marketing/field_definitions/custom_field_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"custom_field": {"id": "x1"}},
    ),
    (
        "delete_field_definition",
        {"custom_field_id": "custom_field_id-1"},
        "DELETE",
        "/marketing/field_definitions/custom_field_id-1",
        None,
        None,
        None,
        {"deleted": True, "custom_field_id": "custom_field_id-1"},
    ),
    (
        "create_list",
        {"name": "name-1"},
        "POST",
        "/marketing/lists",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"list": {"id": "x1"}},
    ),
    (
        "update_list",
        {"list_id": "list_id-1", "name": "name-1"},
        "PATCH",
        "/marketing/lists/list_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"list": {"id": "x1"}},
    ),
    (
        "delete_list",
        {"list_id": "list_id-1", "delete_contacts": True},
        "DELETE",
        "/marketing/lists/list_id-1",
        {"delete_contacts": "true"},
        None,
        {"id": "x1"},
        {"job": {"id": "x1"}},
    ),
    (
        "remove_list_contacts",
        {"list_id": "list_id-1", "contact_ids": "contact_ids-1"},
        "DELETE",
        "/marketing/lists/list_id-1/contacts",
        {"contact_ids": "contact_ids-1"},
        None,
        {"id": "x1"},
        {"job": {"id": "x1"}},
    ),
    (
        "get_list_contact_count",
        {"list_id": "list_id-1"},
        "GET",
        "/marketing/lists/list_id-1/contacts/count",
        None,
        None,
        {"id": "x1"},
        {"count": {"id": "x1"}},
    ),
    (
        "list_segments",
        {"ids": ["ids-1", "ids-2"]},
        "GET",
        "/marketing/segments/2.0",
        {"ids": ["ids-1", "ids-2"]},
        None,
        {"results": [{"id": "x1"}]},
        {"segments": [{"id": "x1"}]},
    ),
    (
        "create_segment",
        {
            "name": "name-1",
            "query_dsl": "query_dsl-1",
            "parent_list_ids": ["parent_list_ids-1"],
        },
        "POST",
        "/marketing/segments/2.0",
        None,
        {
            "name": "name-1",
            "parent_list_ids": ["parent_list_ids-1"],
            "query_dsl": "query_dsl-1",
        },
        {"id": "x1"},
        {"segment": {"id": "x1"}},
    ),
    (
        "get_segment",
        {"segment_id": "segment_id-1", "contacts_sample": True},
        "GET",
        "/marketing/segments/2.0/segment_id-1",
        {"contacts_sample": "true"},
        None,
        {"id": "x1"},
        {"segment": {"id": "x1"}},
    ),
    (
        "update_segment",
        {"segment_id": "segment_id-1", "name": "name-1"},
        "PATCH",
        "/marketing/segments/2.0/segment_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"segment": {"id": "x1"}},
    ),
    (
        "delete_segment",
        {"segment_id": "segment_id-1"},
        "DELETE",
        "/marketing/segments/2.0/segment_id-1",
        None,
        None,
        None,
        {"deleted": True, "segment_id": "segment_id-1"},
    ),
    (
        "refresh_segment",
        {"segment_id": "segment_id-1", "user_time_zone": "user_time_zone-1"},
        "POST",
        "/marketing/segments/2.0/refresh/segment_id-1",
        None,
        {"user_time_zone": "user_time_zone-1"},
        {"id": "x1"},
        {"job": {"id": "x1"}},
    ),
    (
        "create_sender",
        {
            "nickname": "nickname-1",
            "from": {"k": "v"},
            "reply_to": {"k": "v"},
            "address": "address-1",
            "city": "city-1",
            "country": "country-1",
            "address_2": "address_2-1",
        },
        "POST",
        "/marketing/senders",
        None,
        {
            "nickname": "nickname-1",
            "from": {"k": "v"},
            "reply_to": {"k": "v"},
            "address": "address-1",
            "address_2": "address_2-1",
            "city": "city-1",
            "country": "country-1",
        },
        {"id": "x1"},
        {"sender": {"id": "x1"}},
    ),
    (
        "get_sender",
        {"sender_id": 10},
        "GET",
        "/marketing/senders/10",
        None,
        None,
        {"id": "x1"},
        {"sender": {"id": "x1"}},
    ),
    (
        "update_sender",
        {"sender_id": 10, "nickname": "nickname-1"},
        "PATCH",
        "/marketing/senders/10",
        None,
        {"nickname": "nickname-1"},
        {"id": "x1"},
        {"sender": {"id": "x1"}},
    ),
    (
        "delete_sender",
        {"sender_id": 10},
        "DELETE",
        "/marketing/senders/10",
        None,
        None,
        None,
        {"deleted": True, "sender_id": 10},
    ),
    (
        "resend_sender_verification",
        {"sender_id": 10},
        "POST",
        "/marketing/senders/10/resend_verification",
        None,
        None,
        None,
        {"resent": True, "sender_id": 10},
    ),
    (
        "list_verified_senders",
        {"limit": 1.5},
        "GET",
        "/verified_senders",
        {"limit": 1.5},
        None,
        {"results": [{"id": "x1"}]},
        {"verified_senders": [{"id": "x1"}]},
    ),
    (
        "create_verified_sender",
        {
            "nickname": "nickname-1",
            "from_email": "a@example.com",
            "reply_to": "reply_to-1",
            "from_name": "from_name-1",
        },
        "POST",
        "/verified_senders",
        None,
        {
            "nickname": "nickname-1",
            "from_email": "a@example.com",
            "from_name": "from_name-1",
            "reply_to": "reply_to-1",
        },
        {"id": "x1"},
        {"verified_sender": {"id": "x1"}},
    ),
    (
        "update_verified_sender",
        {
            "verified_sender_id": "verified_sender_id-1",
            "nickname": "nickname-1",
            "from_email": "a@example.com",
            "reply_to": "reply_to-1",
            "from_name": "from_name-1",
        },
        "PATCH",
        "/verified_senders/verified_sender_id-1",
        None,
        {
            "nickname": "nickname-1",
            "from_email": "a@example.com",
            "from_name": "from_name-1",
            "reply_to": "reply_to-1",
        },
        {"id": "x1"},
        {"verified_sender": {"id": "x1"}},
    ),
    (
        "delete_verified_sender",
        {"verified_sender_id": "verified_sender_id-1"},
        "DELETE",
        "/verified_senders/verified_sender_id-1",
        None,
        None,
        None,
        {"deleted": True, "verified_sender_id": "verified_sender_id-1"},
    ),
    (
        "resend_verified_sender",
        {"verified_sender_id": "verified_sender_id-1"},
        "POST",
        "/verified_senders/resend/verified_sender_id-1",
        None,
        None,
        None,
        {"resent": True, "verified_sender_id": "verified_sender_id-1"},
    ),
    (
        "list_verified_sender_domains",
        {},
        "GET",
        "/verified_senders/domains",
        None,
        None,
        {"results": {"id": "x1"}},
        {"domains": {"id": "x1"}},
    ),
    (
        "get_verified_sender_steps",
        {},
        "GET",
        "/verified_senders/steps_completed",
        None,
        None,
        {"results": {"id": "x1"}},
        {"steps": {"id": "x1"}},
    ),
    (
        "verify_sender_token",
        {"token": "token-1"},
        "GET",
        "/verified_senders/verify/token-1",
        None,
        None,
        None,
        {"verified": True, "token": "token-1"},
    ),
    (
        "list_designs",
        {"page_size": 10},
        "GET",
        "/designs",
        {"page_size": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"designs": [{"id": "x1"}]},
    ),
    (
        "create_design",
        {"html_content": "html_content-1", "name": "name-1"},
        "POST",
        "/designs",
        None,
        {"name": "name-1", "html_content": "html_content-1"},
        {"id": "x1"},
        {"design": {"id": "x1"}},
    ),
    (
        "get_design",
        {"design_id": "design_id-1"},
        "GET",
        "/designs/design_id-1",
        None,
        None,
        {"id": "x1"},
        {"design": {"id": "x1"}},
    ),
    (
        "update_design",
        {"design_id": "design_id-1", "name": "name-1"},
        "PATCH",
        "/designs/design_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"design": {"id": "x1"}},
    ),
    (
        "duplicate_design",
        {"design_id": "design_id-1", "name": "name-1"},
        "POST",
        "/designs/design_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"design": {"id": "x1"}},
    ),
    (
        "delete_design",
        {"design_id": "design_id-1"},
        "DELETE",
        "/designs/design_id-1",
        None,
        None,
        None,
        {"deleted": True, "design_id": "design_id-1"},
    ),
    (
        "list_prebuilt_designs",
        {"page_size": 10},
        "GET",
        "/designs/pre-builts",
        {"page_size": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"designs": [{"id": "x1"}]},
    ),
    (
        "get_prebuilt_design",
        {"prebuilt_design_id": "prebuilt_design_id-1"},
        "GET",
        "/designs/pre-builts/prebuilt_design_id-1",
        None,
        None,
        {"id": "x1"},
        {"design": {"id": "x1"}},
    ),
    (
        "duplicate_prebuilt_design",
        {"prebuilt_design_id": "prebuilt_design_id-1", "name": "name-1"},
        "POST",
        "/designs/pre-builts/prebuilt_design_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"design": {"id": "x1"}},
    ),
    (
        "list_single_sends",
        {"page_size": 10},
        "GET",
        "/marketing/singlesends",
        {"page_size": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"single_sends": [{"id": "x1"}]},
    ),
    (
        "create_single_send",
        {"name": "name-1", "categories": ["categories-1"]},
        "POST",
        "/marketing/singlesends",
        None,
        {"name": "name-1", "categories": ["categories-1"]},
        {"id": "x1"},
        {"single_send": {"id": "x1"}},
    ),
    (
        "get_single_send",
        {"single_send_id": "single_send_id-1"},
        "GET",
        "/marketing/singlesends/single_send_id-1",
        None,
        None,
        {"id": "x1"},
        {"single_send": {"id": "x1"}},
    ),
    (
        "update_single_send",
        {
            "single_send_id": "single_send_id-1",
            "name": "name-1",
            "categories": ["categories-1"],
        },
        "PATCH",
        "/marketing/singlesends/single_send_id-1",
        None,
        {"name": "name-1", "categories": ["categories-1"]},
        {"id": "x1"},
        {"single_send": {"id": "x1"}},
    ),
    (
        "duplicate_single_send",
        {"single_send_id": "single_send_id-1", "name": "name-1"},
        "POST",
        "/marketing/singlesends/single_send_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"single_send": {"id": "x1"}},
    ),
    (
        "delete_single_send",
        {"single_send_id": "single_send_id-1"},
        "DELETE",
        "/marketing/singlesends/single_send_id-1",
        None,
        None,
        None,
        {"deleted": True, "single_send_id": "single_send_id-1"},
    ),
    (
        "delete_single_sends",
        {"ids": ["ids-1", "ids-2"]},
        "DELETE",
        "/marketing/singlesends",
        {"ids": "ids-1,ids-2"},
        None,
        None,
        {"deleted": True},
    ),
    (
        "schedule_single_send",
        {"single_send_id": "single_send_id-1", "send_at": "send_at-1"},
        "PUT",
        "/marketing/singlesends/single_send_id-1/schedule",
        None,
        {"send_at": "send_at-1"},
        {"id": "x1"},
        {"schedule": {"id": "x1"}},
    ),
    (
        "unschedule_single_send",
        {"single_send_id": "single_send_id-1"},
        "DELETE",
        "/marketing/singlesends/single_send_id-1/schedule",
        None,
        None,
        {"id": "x1"},
        {"schedule": {"id": "x1"}},
    ),
    (
        "list_single_send_categories",
        {},
        "GET",
        "/marketing/singlesends/categories",
        None,
        None,
        {"categories": [{"id": "x1"}]},
        {"categories": [{"id": "x1"}]},
    ),
    (
        "search_single_sends",
        {"page_size": 10, "name": "name-1"},
        "POST",
        "/marketing/singlesends/search",
        {"page_size": 10},
        {"name": "name-1"},
        {"result": [{"id": "x1"}]},
        {"single_sends": [{"id": "x1"}]},
    ),
    (
        "send_test_marketing_email",
        {
            "template_id": "template_id-1",
            "emails": ["emails-1"],
            "version_id_override": "version_id_override-1",
        },
        "POST",
        "/marketing/test/send_email",
        None,
        {
            "template_id": "template_id-1",
            "version_id_override": "version_id_override-1",
            "emails": ["emails-1"],
        },
        None,
        {"sent": True},
    ),
    (
        "list_automation_stats",
        {"automation_ids": ["automation_ids-1", "automation_ids-2"]},
        "GET",
        "/marketing/stats/automations",
        {"automation_ids": "automation_ids-1,automation_ids-2"},
        None,
        {"results": [{"id": "x1"}]},
        {"automations": [{"id": "x1"}]},
    ),
    (
        "get_automation_stats",
        {"automation_id": "automation_id-1", "group_by": ["group_by-1", "group_by-2"]},
        "GET",
        "/marketing/stats/automations/automation_id-1",
        {"group_by": "group_by-1,group_by-2"},
        None,
        {"results": [{"id": "x1"}]},
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_automation_link_stats",
        {"automation_id": "automation_id-1", "group_by": ["group_by-1", "group_by-2"]},
        "GET",
        "/marketing/stats/automations/automation_id-1/links",
        {"group_by": "group_by-1,group_by-2"},
        None,
        {"results": [{"id": "x1"}], "total_clicks": 1},
        {"links": [{"id": "x1"}], "total_clicks": 1},
    ),
    (
        "export_automation_stats",
        {"ids": ["ids-1", "ids-2"]},
        "GET",
        "/marketing/stats/automations/export",
        {"ids": "ids-1,ids-2"},
        None,
        "id,name\n1,a\n",
        {"csv": "id,name\n1,a\n"},
    ),
    (
        "list_single_send_stats",
        {"singlesend_ids": ["singlesend_ids-1", "singlesend_ids-2"]},
        "GET",
        "/marketing/stats/singlesends",
        {"singlesend_ids": "singlesend_ids-1,singlesend_ids-2"},
        None,
        {"results": [{"id": "x1"}]},
        {"single_sends": [{"id": "x1"}]},
    ),
    (
        "get_single_send_stats",
        {"single_send_id": "single_send_id-1", "aggregated_by": "day"},
        "GET",
        "/marketing/stats/singlesends/single_send_id-1",
        {"aggregated_by": "day"},
        None,
        {"results": [{"id": "x1"}]},
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_single_send_link_stats",
        {"single_send_id": "single_send_id-1", "page_size": 10},
        "GET",
        "/marketing/stats/singlesends/single_send_id-1/links",
        {"page_size": 10},
        None,
        {"results": [{"id": "x1"}], "total_clicks": 1},
        {"links": [{"id": "x1"}], "total_clicks": 1},
    ),
    (
        "export_single_send_stats",
        {"ids": ["ids-1", "ids-2"]},
        "GET",
        "/marketing/stats/singlesends/export",
        {"ids": "ids-1,ids-2"},
        None,
        "id,name\n1,a\n",
        {"csv": "id,name\n1,a\n"},
    ),
    (
        "list_browser_stats",
        {"start_date": "start_date-1", "browsers": "browsers-1"},
        "GET",
        "/browsers/stats",
        {"browsers": "browsers-1", "start_date": "start_date-1"},
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_categories",
        {"limit": 10},
        "GET",
        "/categories",
        {"limit": 10},
        None,
        [{"id": "x1"}],
        {"categories": [{"id": "x1"}]},
    ),
    (
        "list_category_stats",
        {
            "start_date": "start_date-1",
            "categories": "categories-1",
            "end_date": "end_date-1",
        },
        "GET",
        "/categories/stats",
        {
            "start_date": "start_date-1",
            "end_date": "end_date-1",
            "categories": "categories-1",
        },
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "get_category_stat_sums",
        {"start_date": "start_date-1", "sort_by_metric": "sort_by_metric-1"},
        "GET",
        "/categories/stats/sums",
        {"sort_by_metric": "sort_by_metric-1", "start_date": "start_date-1"},
        None,
        {"id": "x1"},
        {"stats": {"id": "x1"}},
    ),
    (
        "list_client_stats",
        {"start_date": "start_date-1", "end_date": "end_date-1"},
        "GET",
        "/clients/stats",
        {"start_date": "start_date-1", "end_date": "end_date-1"},
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_client_type_stats",
        {
            "client_type": "phone",
            "start_date": "start_date-1",
            "end_date": "end_date-1",
        },
        "GET",
        "/clients/phone/stats",
        {"start_date": "start_date-1", "end_date": "end_date-1"},
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_device_stats",
        {"start_date": "start_date-1", "aggregated_by": "day"},
        "GET",
        "/devices/stats",
        {"aggregated_by": "day", "start_date": "start_date-1"},
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_geo_stats",
        {"start_date": "start_date-1", "country": "US"},
        "GET",
        "/geo/stats",
        {"country": "US", "start_date": "start_date-1"},
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_mailbox_provider_stats",
        {"start_date": "start_date-1", "mailbox_providers": "mailbox_providers-1"},
        "GET",
        "/mailbox_providers/stats",
        {"mailbox_providers": "mailbox_providers-1", "start_date": "start_date-1"},
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_engagement_quality_scores",
        {"from": "from-1", "to": "to-1"},
        "GET",
        "/engagementquality/scores",
        {"from": "from-1", "to": "to-1"},
        None,
        {"result": [{"id": "x1"}]},
        {"scores": [{"id": "x1"}]},
    ),
    (
        "list_subuser_engagement_quality_scores",
        {"date": "date-1", "limit": 10},
        "GET",
        "/engagementquality/subusers/scores",
        {"limit": 10, "date": "date-1"},
        None,
        {"result": [{"id": "x1"}]},
        {"scores": [{"id": "x1"}]},
    ),
    (
        "list_parse_stats",
        {"start_date": "start_date-1", "limit": "limit-1"},
        "GET",
        "/user/webhooks/parse/stats",
        {"limit": "limit-1", "start_date": "start_date-1"},
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_partner_settings",
        {"limit": 10},
        "GET",
        "/partner_settings",
        {"limit": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"partner_settings": [{"id": "x1"}]},
    ),
    (
        "list_scopes",
        {},
        "GET",
        "/scopes",
        None,
        None,
        {"scopes": [{"id": "x1"}]},
        {"scopes": [{"id": "x1"}]},
    ),
    (
        "erase_recipient_data",
        {"email_addresses": ["email_addresses-1"]},
        "POST",
        "/recipients/erasejob",
        None,
        {"email_addresses": ["email_addresses-1"]},
        {"id": "x1"},
        {"job": {"id": "x1"}},
    ),
    (
        "list_sso_integrations",
        {"si": True},
        "GET",
        "/sso/integrations",
        {"si": "true"},
        None,
        [{"id": "x1"}],
        {"integrations": [{"id": "x1"}]},
    ),
    (
        "create_sso_integration",
        {
            "name": "name-1",
            "enabled": True,
            "signin_url": "signin_url-1",
            "signout_url": "signout_url-1",
            "entity_id": "entity_id-1",
            "completed_integration": True,
        },
        "POST",
        "/sso/integrations",
        None,
        {
            "name": "name-1",
            "enabled": True,
            "signin_url": "signin_url-1",
            "signout_url": "signout_url-1",
            "entity_id": "entity_id-1",
            "completed_integration": True,
        },
        {"id": "x1"},
        {"integration": {"id": "x1"}},
    ),
    (
        "get_sso_integration",
        {"sso_integration_id": "sso_integration_id-1", "si": True},
        "GET",
        "/sso/integrations/sso_integration_id-1",
        {"si": "true"},
        None,
        {"id": "x1"},
        {"integration": {"id": "x1"}},
    ),
    (
        "update_sso_integration",
        {
            "sso_integration_id": "sso_integration_id-1",
            "name": "name-1",
            "enabled": True,
            "signin_url": "signin_url-1",
            "signout_url": "signout_url-1",
            "entity_id": "entity_id-1",
            "si": True,
            "completed_integration": True,
        },
        "PATCH",
        "/sso/integrations/sso_integration_id-1",
        {"si": "true"},
        {
            "name": "name-1",
            "enabled": True,
            "signin_url": "signin_url-1",
            "signout_url": "signout_url-1",
            "entity_id": "entity_id-1",
            "completed_integration": True,
        },
        {"id": "x1"},
        {"integration": {"id": "x1"}},
    ),
    (
        "delete_sso_integration",
        {"sso_integration_id": "sso_integration_id-1"},
        "DELETE",
        "/sso/integrations/sso_integration_id-1",
        None,
        None,
        None,
        {"deleted": True, "sso_integration_id": "sso_integration_id-1"},
    ),
    (
        "list_sso_integration_certificates",
        {"sso_integration_id": "sso_integration_id-1"},
        "GET",
        "/sso/integrations/sso_integration_id-1/certificates",
        None,
        None,
        [{"id": "x1"}],
        {"certificates": [{"id": "x1"}]},
    ),
    (
        "create_sso_certificate",
        {
            "public_certificate": "public_certificate-1",
            "sso_integration_id": "sso_integration_id-1",
            "enabled": True,
        },
        "POST",
        "/sso/certificates",
        None,
        {
            "public_certificate": "public_certificate-1",
            "enabled": True,
            "integration_id": "sso_integration_id-1",
        },
        {"id": "x1"},
        {"certificate": {"id": "x1"}},
    ),
    (
        "get_sso_certificate",
        {"cert_id": "cert_id-1"},
        "GET",
        "/sso/certificates/cert_id-1",
        None,
        None,
        {"id": "x1"},
        {"certificate": {"id": "x1"}},
    ),
    (
        "update_sso_certificate",
        {"cert_id": "cert_id-1", "public_certificate": "public_certificate-1"},
        "PATCH",
        "/sso/certificates/cert_id-1",
        None,
        {"public_certificate": "public_certificate-1"},
        {"id": "x1"},
        {"certificate": {"id": "x1"}},
    ),
    (
        "delete_sso_certificate",
        {"cert_id": "cert_id-1"},
        "DELETE",
        "/sso/certificates/cert_id-1",
        None,
        None,
        {"id": "x1"},
        {"certificate": {"id": "x1"}},
    ),
    (
        "create_sso_teammate",
        {
            "email": "a@example.com",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "is_admin": True,
        },
        "POST",
        "/sso/teammates",
        None,
        {
            "email": "a@example.com",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "is_admin": True,
        },
        {"id": "x1"},
        {"teammate": {"id": "x1"}},
    ),
    (
        "update_sso_teammate",
        {
            "username": "username-1",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "is_admin": True,
        },
        "PATCH",
        "/sso/teammates/username-1",
        None,
        {"first_name": "first_name-1", "last_name": "last_name-1", "is_admin": True},
        {"id": "x1"},
        {"teammate": {"id": "x1"}},
    ),
    (
        "list_subusers",
        {"username": "username-1"},
        "GET",
        "/subusers",
        {"username": "username-1"},
        None,
        [{"id": "x1"}],
        {"subusers": [{"id": "x1"}]},
    ),
    (
        "create_subuser",
        {
            "username": "username-1",
            "email": "a@example.com",
            "password": "password-1",
            "ips": ["ips-1"],
            "region": "global",
        },
        "POST",
        "/subusers",
        None,
        {
            "username": "username-1",
            "email": "a@example.com",
            "password": "password-1",
            "ips": ["ips-1"],
            "region": "global",
        },
        {"id": "x1"},
        {"subuser": {"id": "x1"}},
    ),
    (
        "update_subuser",
        {"subuser_name": "subuser_name-1", "disabled": True},
        "PATCH",
        "/subusers/subuser_name-1",
        None,
        {"disabled": True},
        None,
        {"updated": True, "subuser_name": "subuser_name-1"},
    ),
    (
        "delete_subuser",
        {"subuser_name": "subuser_name-1"},
        "DELETE",
        "/subusers/subuser_name-1",
        None,
        None,
        None,
        {"deleted": True, "subuser_name": "subuser_name-1"},
    ),
    (
        "update_subuser_website_access",
        {"subuser_name": "subuser_name-1", "disabled": True},
        "PATCH",
        "/subusers/subuser_name-1/website_access",
        None,
        {"disabled": True},
        None,
        {"updated": True, "subuser_name": "subuser_name-1"},
    ),
    (
        "get_subuser_credits",
        {"subuser_name": "subuser_name-1"},
        "GET",
        "/subusers/subuser_name-1/credits",
        None,
        None,
        {"id": "x1"},
        {"credits": {"id": "x1"}},
    ),
    (
        "update_subuser_credits",
        {
            "subuser_name": "subuser_name-1",
            "type": "unlimited",
            "reset_frequency": "monthly",
        },
        "PUT",
        "/subusers/subuser_name-1/credits",
        None,
        {"type": "unlimited", "reset_frequency": "monthly"},
        {"id": "x1"},
        {"credits": {"id": "x1"}},
    ),
    (
        "update_subuser_remaining_credits",
        {"subuser_name": "subuser_name-1", "allocation_update": 10},
        "PATCH",
        "/subusers/subuser_name-1/credits/remaining",
        None,
        {"allocation_update": 10},
        {"id": "x1"},
        {"credits": {"id": "x1"}},
    ),
    (
        "update_subuser_ips",
        {"subuser_name": "subuser_name-1", "ips": ["ips-1"]},
        "PUT",
        "/subusers/subuser_name-1/ips",
        None,
        ["ips-1"],
        {"id": "x1"},
        {"subuser": {"id": "x1"}},
    ),
    (
        "get_subuser_monthly_stats",
        {
            "subuser_name": "subuser_name-1",
            "date": "date-1",
            "sort_by_metric": "sort_by_metric-1",
        },
        "GET",
        "/subusers/subuser_name-1/stats/monthly",
        {"date": "date-1", "sort_by_metric": "sort_by_metric-1"},
        None,
        {"id": "x1"},
        {"stats": {"id": "x1"}},
    ),
    (
        "list_subuser_reputations",
        {"usernames": "usernames-1"},
        "GET",
        "/subusers/reputations",
        {"usernames": "usernames-1"},
        None,
        [{"id": "x1"}],
        {"reputations": [{"id": "x1"}]},
    ),
    (
        "list_subuser_stats",
        {"subusers": "subusers-1", "start_date": "start_date-1", "limit": 10},
        "GET",
        "/subusers/stats",
        {"limit": 10, "subusers": "subusers-1", "start_date": "start_date-1"},
        None,
        [{"id": "x1"}],
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_subusers_monthly_stats",
        {"date": "date-1", "subuser": "subuser-1"},
        "GET",
        "/subusers/stats/monthly",
        {"date": "date-1", "subuser": "subuser-1"},
        None,
        {"id": "x1"},
        {"stats": {"id": "x1"}},
    ),
    (
        "get_subuser_stat_sums",
        {"start_date": "start_date-1", "sort_by_direction": "desc"},
        "GET",
        "/subusers/stats/sums",
        {"sort_by_direction": "desc", "start_date": "start_date-1"},
        None,
        {"id": "x1"},
        {"stats": {"id": "x1"}},
    ),
    (
        "list_unsubscribe_groups",
        {"id": 10},
        "GET",
        "/asm/groups",
        {"id": 10},
        None,
        [{"id": "x1"}],
        {"groups": [{"id": "x1"}]},
    ),
    (
        "create_unsubscribe_group",
        {"name": "name-1"},
        "POST",
        "/asm/groups",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"group": {"id": "x1"}},
    ),
    (
        "get_unsubscribe_group",
        {"group_id": "group_id-1"},
        "GET",
        "/asm/groups/group_id-1",
        None,
        None,
        {"id": "x1"},
        {"group": {"id": "x1"}},
    ),
    (
        "update_unsubscribe_group",
        {"group_id": "group_id-1", "name": "name-1"},
        "PATCH",
        "/asm/groups/group_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"group": {"id": "x1"}},
    ),
    (
        "delete_unsubscribe_group",
        {"group_id": "group_id-1"},
        "DELETE",
        "/asm/groups/group_id-1",
        None,
        None,
        None,
        {"deleted": True, "group_id": "group_id-1"},
    ),
    (
        "list_group_suppressions",
        {"group_id": "group_id-1"},
        "GET",
        "/asm/groups/group_id-1/suppressions",
        None,
        None,
        [{"id": "x1"}],
        {"emails": [{"id": "x1"}]},
    ),
    (
        "add_group_suppressions",
        {"group_id": "group_id-1", "recipient_emails": ["recipient_emails-1"]},
        "POST",
        "/asm/groups/group_id-1/suppressions",
        None,
        {"recipient_emails": ["recipient_emails-1"]},
        {"id": "x1"},
        {"suppressions": {"id": "x1"}},
    ),
    (
        "search_group_suppressions",
        {"group_id": "group_id-1", "recipient_emails": ["recipient_emails-1"]},
        "POST",
        "/asm/groups/group_id-1/suppressions/search",
        None,
        {"recipient_emails": ["recipient_emails-1"]},
        [{"id": "x1"}],
        {"emails": [{"id": "x1"}]},
    ),
    (
        "delete_group_suppression",
        {"group_id": "group_id-1", "email": "a@example.com"},
        "DELETE",
        "/asm/groups/group_id-1/suppressions/a%40example.com",
        None,
        None,
        None,
        {"deleted": True, "group_id": "group_id-1", "email": "a@example.com"},
    ),
    (
        "list_all_group_suppressions",
        {},
        "GET",
        "/asm/suppressions",
        None,
        None,
        [{"id": "x1"}],
        {"suppressions": [{"id": "x1"}]},
    ),
    (
        "get_email_group_suppressions",
        {"email": "a@example.com"},
        "GET",
        "/asm/suppressions/a%40example.com",
        None,
        None,
        {"suppressions": [{"id": "x1"}]},
        {"suppressions": [{"id": "x1"}]},
    ),
    (
        "add_global_suppressions",
        {"recipient_emails": ["recipient_emails-1"]},
        "POST",
        "/asm/suppressions/global",
        None,
        {"recipient_emails": ["recipient_emails-1"]},
        {"id": "x1"},
        {"suppressions": {"id": "x1"}},
    ),
    (
        "get_global_suppression",
        {"email": "a@example.com"},
        "GET",
        "/asm/suppressions/global/a%40example.com",
        None,
        None,
        {"id": "x1"},
        {"suppression": {"id": "x1"}},
    ),
    (
        "delete_global_suppression",
        {"email": "a@example.com"},
        "DELETE",
        "/asm/suppressions/global/a%40example.com",
        None,
        None,
        None,
        {"deleted": True, "email": "a@example.com"},
    ),
    (
        "list_global_unsubscribes",
        {"start_time": 10},
        "GET",
        "/suppression/unsubscribes",
        {"start_time": 10},
        None,
        [{"id": "x1"}],
        {"unsubscribes": [{"id": "x1"}]},
    ),
    (
        "list_blocks",
        {"start_time": 10},
        "GET",
        "/suppression/blocks",
        {"start_time": 10},
        None,
        [{"id": "x1"}],
        {"blocks": [{"id": "x1"}]},
    ),
    (
        "get_block",
        {"email": "a@example.com"},
        "GET",
        "/suppression/blocks/a%40example.com",
        None,
        None,
        [{"id": "x1"}],
        {"blocks": [{"id": "x1"}]},
    ),
    (
        "delete_blocks",
        {"delete_all": True},
        "DELETE",
        "/suppression/blocks",
        None,
        {"delete_all": True},
        None,
        {"deleted": True},
    ),
    (
        "delete_block",
        {"email": "a@example.com"},
        "DELETE",
        "/suppression/blocks/a%40example.com",
        None,
        None,
        None,
        {"deleted": True, "email": "a@example.com"},
    ),
    (
        "list_bounces",
        {"start_time": 10},
        "GET",
        "/suppression/bounces",
        {"start_time": 10},
        None,
        [{"id": "x1"}],
        {"bounces": [{"id": "x1"}]},
    ),
    (
        "get_bounce",
        {"email": "a@example.com"},
        "GET",
        "/suppression/bounces/a%40example.com",
        None,
        None,
        [{"id": "x1"}],
        {"bounces": [{"id": "x1"}]},
    ),
    (
        "delete_bounces",
        {"delete_all": True},
        "DELETE",
        "/suppression/bounces",
        None,
        {"delete_all": True},
        None,
        {"deleted": True},
    ),
    (
        "delete_bounce",
        {"email": "a@example.com"},
        "DELETE",
        "/suppression/bounces/a%40example.com",
        None,
        None,
        None,
        {"deleted": True, "email": "a@example.com"},
    ),
    (
        "list_bounce_classifications",
        {"start_date": "start_date-1"},
        "GET",
        "/suppression/bounces/classifications",
        {"start_date": "start_date-1"},
        None,
        {"result": [{"id": "x1"}]},
        {"classifications": [{"id": "x1"}]},
    ),
    (
        "get_bounce_classification",
        {"classification": "Content", "start_date": "start_date-1"},
        "GET",
        "/suppression/bounces/classifications/Content",
        {"start_date": "start_date-1"},
        None,
        {"result": [{"id": "x1"}]},
        {"stats": [{"id": "x1"}]},
    ),
    (
        "list_invalid_emails",
        {"start_time": 10},
        "GET",
        "/suppression/invalid_emails",
        {"start_time": 10},
        None,
        [{"id": "x1"}],
        {"invalid_emails": [{"id": "x1"}]},
    ),
    (
        "get_invalid_email",
        {"email": "a@example.com"},
        "GET",
        "/suppression/invalid_emails/a%40example.com",
        None,
        None,
        [{"id": "x1"}],
        {"invalid_emails": [{"id": "x1"}]},
    ),
    (
        "delete_invalid_emails",
        {"delete_all": True},
        "DELETE",
        "/suppression/invalid_emails",
        None,
        {"delete_all": True},
        None,
        {"deleted": True},
    ),
    (
        "delete_invalid_email",
        {"email": "a@example.com"},
        "DELETE",
        "/suppression/invalid_emails/a%40example.com",
        None,
        None,
        None,
        {"deleted": True, "email": "a@example.com"},
    ),
    (
        "list_spam_reports",
        {"start_time": 10},
        "GET",
        "/suppression/spam_reports",
        {"start_time": 10},
        None,
        [{"id": "x1"}],
        {"spam_reports": [{"id": "x1"}]},
    ),
    (
        "get_spam_report",
        {"email": "a@example.com"},
        "GET",
        "/suppression/spam_reports/a%40example.com",
        None,
        None,
        [{"id": "x1"}],
        {"spam_reports": [{"id": "x1"}]},
    ),
    (
        "delete_spam_reports",
        {"delete_all": True},
        "DELETE",
        "/suppression/spam_reports",
        None,
        {"delete_all": True},
        None,
        {"deleted": True},
    ),
    (
        "delete_spam_report",
        {"email": "a@example.com"},
        "DELETE",
        "/suppression/spam_reports/a%40example.com",
        None,
        None,
        None,
        {"deleted": True, "email": "a@example.com"},
    ),
    (
        "list_teammates",
        {"limit": 10},
        "GET",
        "/teammates",
        {"limit": 10},
        None,
        {"result": [{"id": "x1"}]},
        {"teammates": [{"id": "x1"}]},
    ),
    (
        "invite_teammate",
        {"email": "a@example.com", "scopes": ["scopes-1"], "is_admin": True},
        "POST",
        "/teammates",
        None,
        {"email": "a@example.com", "scopes": ["scopes-1"], "is_admin": True},
        {"id": "x1"},
        {"invite": {"id": "x1"}},
    ),
    (
        "get_teammate",
        {"username": "username-1"},
        "GET",
        "/teammates/username-1",
        None,
        None,
        {"id": "x1"},
        {"teammate": {"id": "x1"}},
    ),
    (
        "update_teammate",
        {"username": "username-1", "scopes": ["scopes-1"], "is_admin": True},
        "PATCH",
        "/teammates/username-1",
        None,
        {"scopes": ["scopes-1"], "is_admin": True},
        {"id": "x1"},
        {"teammate": {"id": "x1"}},
    ),
    (
        "delete_teammate",
        {"username": "username-1"},
        "DELETE",
        "/teammates/username-1",
        None,
        None,
        None,
        {"deleted": True, "username": "username-1"},
    ),
    (
        "list_teammate_subuser_access",
        {"username": "username-1", "after_subuser_id": 10},
        "GET",
        "/teammates/username-1/subuser_access",
        {"after_subuser_id": 10},
        None,
        {"subuser_access": [{"id": "x1"}], "has_restricted_subuser_access": 1},
        {"subuser_access": [{"id": "x1"}], "has_restricted_subuser_access": 1},
    ),
    (
        "list_pending_teammates",
        {},
        "GET",
        "/teammates/pending",
        None,
        None,
        {"result": [{"id": "x1"}]},
        {"pending_teammates": [{"id": "x1"}]},
    ),
    (
        "delete_pending_teammate",
        {"token": "token-1"},
        "DELETE",
        "/teammates/pending/token-1",
        None,
        None,
        None,
        {"deleted": True, "token": "token-1"},
    ),
    (
        "resend_teammate_invite",
        {"token": "token-1"},
        "POST",
        "/teammates/pending/token-1/resend",
        None,
        None,
        {"id": "x1"},
        {"invite": {"id": "x1"}},
    ),
    (
        "create_template",
        {"name": "name-1", "generation": "legacy"},
        "POST",
        "/templates",
        None,
        {"name": "name-1", "generation": "legacy"},
        {"id": "x1"},
        {"template": {"id": "x1"}},
    ),
    (
        "duplicate_template",
        {"template_id": "template_id-1", "name": "name-1"},
        "POST",
        "/templates/template_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"template": {"id": "x1"}},
    ),
    (
        "update_template",
        {"template_id": "template_id-1", "name": "name-1"},
        "PATCH",
        "/templates/template_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"template": {"id": "x1"}},
    ),
    (
        "delete_template",
        {"template_id": "template_id-1"},
        "DELETE",
        "/templates/template_id-1",
        None,
        None,
        None,
        {"deleted": True, "template_id": "template_id-1"},
    ),
    (
        "create_template_version",
        {
            "template_id": "template_id-1",
            "name": "name-1",
            "subject": "subject-1",
            "active": 0,
        },
        "POST",
        "/templates/template_id-1/versions",
        None,
        {"active": 0, "name": "name-1", "subject": "subject-1"},
        {"id": "x1"},
        {"version": {"id": "x1"}},
    ),
    (
        "get_template_version",
        {"template_id": "template_id-1", "version_id": "version_id-1"},
        "GET",
        "/templates/template_id-1/versions/version_id-1",
        None,
        None,
        {"id": "x1"},
        {"version": {"id": "x1"}},
    ),
    (
        "update_template_version",
        {
            "template_id": "template_id-1",
            "version_id": "version_id-1",
            "name": "name-1",
            "subject": "subject-1",
            "active": 0,
        },
        "PATCH",
        "/templates/template_id-1/versions/version_id-1",
        None,
        {"active": 0, "name": "name-1", "subject": "subject-1"},
        {"id": "x1"},
        {"version": {"id": "x1"}},
    ),
    (
        "delete_template_version",
        {"template_id": "template_id-1", "version_id": "version_id-1"},
        "DELETE",
        "/templates/template_id-1/versions/version_id-1",
        None,
        None,
        None,
        {"deleted": True, "template_id": "template_id-1", "version_id": "version_id-1"},
    ),
    (
        "activate_template_version",
        {"template_id": "template_id-1", "version_id": "version_id-1"},
        "POST",
        "/templates/template_id-1/versions/version_id-1/activate",
        None,
        None,
        {"id": "x1"},
        {"version": {"id": "x1"}},
    ),
    (
        "list_tracking_settings",
        {},
        "GET",
        "/tracking_settings",
        None,
        None,
        {"result": [{"id": "x1"}]},
        {"tracking_settings": [{"id": "x1"}]},
    ),
    (
        "get_click_tracking_setting",
        {},
        "GET",
        "/tracking_settings/click",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_click_tracking_setting",
        {"enabled": True},
        "PATCH",
        "/tracking_settings/click",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_google_analytics_setting",
        {},
        "GET",
        "/tracking_settings/google_analytics",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_google_analytics_setting",
        {"enabled": True},
        "PATCH",
        "/tracking_settings/google_analytics",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_open_tracking_setting",
        {},
        "GET",
        "/tracking_settings/open",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_open_tracking_setting",
        {"enabled": True},
        "PATCH",
        "/tracking_settings/open",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_subscription_tracking_setting",
        {},
        "GET",
        "/tracking_settings/subscription",
        None,
        None,
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "update_subscription_tracking_setting",
        {"enabled": True},
        "PATCH",
        "/tracking_settings/subscription",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"setting": {"id": "x1"}},
    ),
    (
        "get_account",
        {},
        "GET",
        "/user/account",
        None,
        None,
        {"id": "x1"},
        {"account": {"id": "x1"}},
    ),
    (
        "get_credits",
        {},
        "GET",
        "/user/credits",
        None,
        None,
        {"id": "x1"},
        {"credits": {"id": "x1"}},
    ),
    (
        "get_user_email",
        {},
        "GET",
        "/user/email",
        None,
        None,
        {"id": "x1"},
        {"email": {"id": "x1"}},
    ),
    (
        "update_user_email",
        {"email": "a@example.com"},
        "PUT",
        "/user/email",
        None,
        {"email": "a@example.com"},
        {"id": "x1"},
        {"email": {"id": "x1"}},
    ),
    (
        "get_user_profile",
        {},
        "GET",
        "/user/profile",
        None,
        None,
        {"id": "x1"},
        {"profile": {"id": "x1"}},
    ),
    (
        "update_user_profile",
        {"address": "address-1"},
        "PATCH",
        "/user/profile",
        None,
        {"address": "address-1"},
        {"id": "x1"},
        {"profile": {"id": "x1"}},
    ),
    (
        "get_username",
        {},
        "GET",
        "/user/username",
        None,
        None,
        {"id": "x1"},
        {"username": {"id": "x1"}},
    ),
    (
        "update_username",
        {"username": "username-1"},
        "PUT",
        "/user/username",
        None,
        {"username": "username-1"},
        {"id": "x1"},
        {"username": {"id": "x1"}},
    ),
    (
        "list_event_webhooks",
        {"include": "include-1"},
        "GET",
        "/user/webhooks/event/settings/all",
        {"include": "include-1"},
        None,
        {"webhooks": [{"id": "x1", "oauth_client_secret": "secret"}], "max_allowed": 1},
        {"webhooks": [{"id": "x1"}], "max_allowed": 1},
    ),
    (
        "create_event_webhook",
        {"url": "url-1", "enabled": True},
        "POST",
        "/user/webhooks/event/settings",
        None,
        {"enabled": True, "url": "url-1"},
        {"id": "x1", "properties": {"oauth_client_secret": "secret"}},
        {"webhook": {"id": "x1", "properties": {}}},
    ),
    (
        "get_event_webhook",
        {"webhook_id": "webhook_id-1", "include": "include-1"},
        "GET",
        "/user/webhooks/event/settings/webhook_id-1",
        {"include": "include-1"},
        None,
        {"id": "x1", "properties": {"oauth_client_secret": "secret"}},
        {"webhook": {"id": "x1", "properties": {}}},
    ),
    (
        "update_event_webhook",
        {
            "webhook_id": "webhook_id-1",
            "url": "url-1",
            "include": "include-1",
            "enabled": True,
        },
        "PATCH",
        "/user/webhooks/event/settings/webhook_id-1",
        {"include": "include-1"},
        {"enabled": True, "url": "url-1"},
        {"id": "x1", "properties": {"oauth_client_secret": "secret"}},
        {"webhook": {"id": "x1", "properties": {}}},
    ),
    (
        "delete_event_webhook",
        {"webhook_id": "webhook_id-1"},
        "DELETE",
        "/user/webhooks/event/settings/webhook_id-1",
        None,
        None,
        None,
        {"deleted": True, "webhook_id": "webhook_id-1"},
    ),
    (
        "get_signed_event_webhook",
        {"webhook_id": "webhook_id-1"},
        "GET",
        "/user/webhooks/event/settings/signed/webhook_id-1",
        None,
        None,
        {"id": "x1"},
        {"signature": {"id": "x1"}},
    ),
    (
        "update_signed_event_webhook",
        {"webhook_id": "webhook_id-1", "enabled": True},
        "PATCH",
        "/user/webhooks/event/settings/signed/webhook_id-1",
        None,
        {"enabled": True},
        {"id": "x1"},
        {"signature": {"id": "x1"}},
    ),
    (
        "test_event_webhook",
        {"url": "url-1", "webhook_id": "webhook_id-1"},
        "POST",
        "/user/webhooks/event/test",
        None,
        {"id": "webhook_id-1", "url": "url-1"},
        None,
        {"sent": True},
    ),
    (
        "list_parse_settings",
        {},
        "GET",
        "/user/webhooks/parse/settings",
        None,
        None,
        {"result": [{"id": "x1"}]},
        {"parse_settings": [{"id": "x1"}]},
    ),
    (
        "create_parse_setting",
        {"url": "url-1"},
        "POST",
        "/user/webhooks/parse/settings",
        None,
        {"url": "url-1"},
        {"id": "x1"},
        {"parse_setting": {"id": "x1"}},
    ),
    (
        "get_parse_setting",
        {"hostname": "hostname-1"},
        "GET",
        "/user/webhooks/parse/settings/hostname-1",
        None,
        None,
        {"id": "x1"},
        {"parse_setting": {"id": "x1"}},
    ),
    (
        "update_parse_setting",
        {"hostname": "hostname-1", "url": "url-1"},
        "PATCH",
        "/user/webhooks/parse/settings/hostname-1",
        None,
        {"url": "url-1"},
        {"id": "x1"},
        {"parse_setting": {"id": "x1"}},
    ),
    (
        "delete_parse_setting",
        {"hostname": "hostname-1"},
        "DELETE",
        "/user/webhooks/parse/settings/hostname-1",
        None,
        None,
        None,
        {"deleted": True, "hostname": "hostname-1"},
    ),
    (
        "list_webhook_security_policies",
        {},
        "GET",
        "/user/webhooks/security/policies",
        None,
        None,
        {"policies": [{"id": "x1", "client_secret": "secret"}]},
        {"policies": [{"id": "x1"}]},
    ),
    (
        "create_webhook_security_policy",
        {"name": "name-1"},
        "POST",
        "/user/webhooks/security/policies",
        None,
        {"name": "name-1"},
        {"policy": {"id": "x1", "nested": {"client_secret": "secret"}}},
        {"policy": {"id": "x1", "nested": {}}},
    ),
    (
        "get_webhook_security_policy",
        {"policy_id": "policy_id-1"},
        "GET",
        "/user/webhooks/security/policies/policy_id-1",
        None,
        None,
        {"policy": {"id": "x1", "nested": {"client_secret": "secret"}}},
        {"policy": {"id": "x1", "nested": {}}},
    ),
    (
        "update_webhook_security_policy",
        {"policy_id": "policy_id-1", "name": "name-1"},
        "PATCH",
        "/user/webhooks/security/policies/policy_id-1",
        None,
        {"name": "name-1"},
        {"policy": {"id": "x1", "nested": {"client_secret": "secret"}}},
        {"policy": {"id": "x1", "nested": {}}},
    ),
    (
        "delete_webhook_security_policy",
        {"policy_id": "policy_id-1", "force": True},
        "DELETE",
        "/user/webhooks/security/policies/policy_id-1",
        {"force": "true"},
        None,
        {"id": "x1"},
        {"policy": {"id": "x1"}},
    ),
]

READ_ONLY_POSTS = {
    "sendgrid.search_email_logs",
    "sendgrid.get_contacts_by_ids",
    "sendgrid.search_contacts",
    "sendgrid.search_contacts_by_emails",
    "sendgrid.search_contacts_by_identifiers",
    "sendgrid.search_single_sends",
    "sendgrid.search_group_suppressions",
}
MUTATING_GETS = {"sendgrid.verify_sender_token"}


class TestRoutes:
    @pytest.mark.parametrize(
        "cap,params,method,path,query,body,response,expected",
        ROUTE_CASES,
        ids=[case[0] for case in ROUTE_CASES],
    )
    def test_route(self, cap, params, method, path, query, body, response, expected):
        if response is None:
            reply = FakeResponse(204, content=b"")
        elif isinstance(response, str):
            reply = FakeResponse(200, text=response)
        else:
            reply = FakeResponse(200, json_body=response)
        adapter, session = _adapter([reply])
        result = adapter.execute(f"sendgrid.{cap}", params, CREDS)

        args, kwargs = session.request.call_args
        assert args[0] == method
        assert args[1] == SENDGRID_BASE_URL + path
        assert kwargs["params"] == query
        assert kwargs["json"] == body
        assert kwargs["headers"]["Authorization"] == "Bearer SG.test-key"
        assert result == expected

    def test_every_extended_capability_has_a_route_case(self):
        covered = {f"sendgrid.{case[0]}" for case in ROUTE_CASES}
        assert covered == set(ROUTES)

    def test_every_capability_is_executable(self):
        adapter = SendGridAdapter()
        for cap in CAPABILITIES:
            cap_id = cap["capability_id"]
            try:
                adapter.execute(cap_id, {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message, cap_id

    def test_path_params_are_escaped(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"username": "x"})])
        adapter.execute("sendgrid.get_teammate", {"username": "a/../b?c#d"}, CREDS)
        assert session.request.call_args.args[1] == (
            SENDGRID_BASE_URL + "/teammates/a%2F..%2Fb%3Fc%23d"
        )

    def test_dot_segment_is_rejected(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.get_alert", {"alert_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_missing_path_param_raises_bad_request(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.update_alert", {"email_to": "a@b.com"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "alert_id" in exc.value.message
        session.request.assert_not_called()

    def test_missing_body_field_raises_bad_request(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.create_alert", {"type": "usage_limit"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "email_to" in exc.value.message
        session.request.assert_not_called()

    def test_unlisted_params_are_not_forwarded(self):
        adapter, session = _adapter([FakeResponse(201, json_body={"id": 1})])
        adapter.execute(
            "sendgrid.create_alert",
            {"type": "usage_limit", "email_to": "a@b.com", "percentage": 90, "id": 7},
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {
            "type": "usage_limit",
            "email_to": "a@b.com",
            "percentage": 90,
        }

    def test_on_behalf_of_sets_subuser_header(self):
        adapter, session = _adapter([FakeResponse(200, json_body=[])])
        adapter.execute("sendgrid.list_alerts", {"on_behalf_of": "sub1"}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["on-behalf-of"] == "sub1"
        assert session.request.call_args.kwargs["params"] is None

    def test_on_behalf_of_rejects_header_injection(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "sendgrid.list_alerts", {"on_behalf_of": "sub1\r\nX-Evil: 1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_header_omitted_without_on_behalf_of(self):
        adapter, session = _adapter([FakeResponse(200, json_body=[])])
        adapter.execute("sendgrid.list_alerts", {}, CREDS)
        assert "on-behalf-of" not in session.request.call_args.kwargs["headers"]

    def test_query_rename_and_pagination_metadata(self):
        meta = {"next_params": {"after_subuser_id": 9}}
        adapter, session = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={
                        "subuser_access": [{"id": 1}],
                        "has_restricted_subuser_access": True,
                        "_metadata": meta,
                    },
                )
            ]
        )
        result = adapter.execute(
            "sendgrid.list_teammate_subuser_access",
            {"username": "teammate1", "username_filter": "sub"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1].endswith("/teammates/teammate1/subuser_access")
        assert call.kwargs["params"] == {"username": "sub"}
        assert result == {
            "subuser_access": [{"id": 1}],
            "has_restricted_subuser_access": True,
            "_metadata": meta,
        }

    def test_list_query_params_are_comma_separated(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        adapter.execute("sendgrid.delete_single_sends", {"ids": ["a", "b"]}, CREDS)
        assert _wire_url(session) == (
            SENDGRID_BASE_URL + "/marketing/singlesends?ids=a%2Cb"
        )

    def test_integration_ids_are_comma_separated(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        adapter.execute("sendgrid.delete_integrations", {"ids": ["a", "b"]}, CREDS)
        assert _wire_url(session).endswith("/marketing/integrations?ids=a%2Cb")

    def test_segment_ids_repeat_the_key(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"results": []})])
        adapter.execute("sendgrid.list_segments", {"ids": ["a", "b"]}, CREDS)
        assert _wire_url(session).endswith("/marketing/segments/2.0?ids=a&ids=b")

    def test_boolean_query_params_are_lowercase(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        adapter.execute(
            "sendgrid.delete_list",
            {"list_id": "l1", "delete_contacts": True},
            CREDS,
        )
        assert _wire_url(session).endswith("/marketing/lists/l1?delete_contacts=true")

    def test_bulk_delete_single_sends_requires_ids(self):
        adapter, session = _adapter([])
        for params in ({}, {"ids": []}):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute("sendgrid.delete_single_sends", params, CREDS)
            assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("add_ips", {"count": 1}),
            ("add_send_ip", {"is_auto_warmup": True, "is_parent_assigned": True}),
        ],
    )
    def test_ip_purchases_are_not_retried(self, cap, params):
        adapter, session = _adapter(
            [FakeResponse(500, text="oops"), FakeResponse(201, json_body={})],
            max_retries=3,
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(f"sendgrid.{cap}", params, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_reads_still_retry_on_5xx(self, monkeypatch):
        monkeypatch.setattr(HTTPClient, "_sleep", lambda self, seconds: None)
        adapter, session = _adapter(
            [FakeResponse(500, text="oops"), FakeResponse(200, json_body=[])],
            max_retries=3,
        )
        assert adapter.execute("sendgrid.list_ips", {}, CREDS) == {"ips": []}
        assert session.request.call_count == 2

    def test_first_item_shape_handles_empty_result(self):
        adapter, _ = _adapter([FakeResponse(200, json_body={"result": []})])
        result = adapter.execute("sendgrid.get_api_key", {"api_key_id": "k1"}, CREDS)
        assert result == {"api_key": {}}

    def test_upstream_error_maps_through(self):
        adapter, _ = _adapter([FakeResponse(404, json_body={"errors": []})])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("sendgrid.get_alert", {"alert_id": 1}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestCapabilityDeclarations:
    def test_enum_references_resolve(self):
        _validate_enum_from_references(CAPABILITIES)

    def test_capability_ids_unique(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_every_capability_is_in_a_scope_option(self):
        options = {}
        for cap in CAPABILITIES:
            for opt in cap.get("scope_options", []):
                assert opt["scope"] not in options, opt["scope"]
                options[opt["scope"]] = set(opt["capabilities"])
        for cap in CAPABILITIES:
            scope = cap["required_scopes"][0]
            assert cap["capability_id"] in options[scope], cap["capability_id"]

    def test_writes_are_not_read(self):
        for cap_id, route in ROUTES.items():
            cap = next(c for c in CAPABILITIES if c["capability_id"] == cap_id)
            is_write = route.method != "GET" and cap_id not in READ_ONLY_POSTS
            expected = is_write or cap_id in MUTATING_GETS
            assert (cap["effect"] != "read") == expected, cap_id

    def test_default_scope_options_are_not_destructive(self):
        destructive = {c["capability_id"] for c in CAPABILITIES if c["effect"] != "read"}
        for cap in CAPABILITIES:
            for opt in cap.get("scope_options", []):
                if opt["default"]:
                    assert not destructive & set(opt["capabilities"]), opt["scope"]

    def test_path_params_are_required(self):
        for cap_id, route in ROUTES.items():
            cap = next(c for c in CAPABILITIES if c["capability_id"] == cap_id)
            required = set(cap["parameter_schema"].get("required", []))
            for field in route.path.split("{")[1:]:
                assert field.split("}")[0] in required, cap_id

    def test_param_descriptions_follow_conventions(self):
        def walk(node, cap_id):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, (cap_id, desc)
                    assert "–" not in desc and "—" not in desc, cap_id
                for value in node.values():
                    walk(value, cap_id)

        for cap in CAPABILITIES:
            if cap["capability_id"] in ROUTES:
                assert len(cap["description"]) <= 100, cap["capability_id"]
                walk(cap["parameter_schema"], cap["capability_id"])


class TestVerify:
    def test_verify_lists_scopes_once(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"scopes": ["mail.send"]})]
        )
        result = adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "sendgrid.list_scopes"
        assert session.request.call_count == 1
        args, _ = session.request.call_args
        assert args[:2] == ("GET", f"{SENDGRID_BASE_URL}/scopes")

    def test_verify_401_is_invalid_token_without_fallback(self):
        adapter, session = _adapter(
            [FakeResponse(401, json_body={"errors": [{"message": "bad key"}]})]
        )
        result = adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "sendgrid.list_scopes" in by_id
        assert not by_id["sendgrid.list_scopes"].get("destructive")
