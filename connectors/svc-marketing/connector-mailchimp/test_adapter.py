"""Tests for the Mailchimp adapter."""

import hashlib

import pytest

from adapter import ROUTES, MailchimpAdapter, _email_hash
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


CREDS = {"api_key": "test-key-us17"}


def _adapter(responses):
    """Build an adapter whose HTTPClient is driven by ``responses``.

    Returns ``(adapter, session)`` where ``session.request`` is the
    underlying mock used by HTTPClient.
    """
    session = fake_session(responses)

    def factory(base_url):
        return HTTPClient(base_url=base_url, session=session, max_retries=0)

    return MailchimpAdapter(http_factory=factory), session


class TestEmailHash:
    def test_hashes_lowercase(self):
        assert (
            _email_hash("Test@Example.COM")
            == hashlib.md5(b"test@example.com").hexdigest()
        )

    def test_strips_whitespace(self):
        assert _email_hash(" foo@bar.com ") == hashlib.md5(b"foo@bar.com").hexdigest()


class TestErrors:
    def test_401_raises_invalid_token(self):
        adapter, _ = _adapter([FakeResponse(401)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.list_audiences", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        adapter, _ = _adapter([FakeResponse(404)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.get_audience", {"list_id": "abc"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        adapter, _ = _adapter([FakeResponse(429)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.list_audiences", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream(self):
        adapter, _ = _adapter([FakeResponse(500)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.list_audiences", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_unknown_capability_raises_bad_request(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_key_raises_invalid_token(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.list_audiences", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_api_key_without_dc_suffix_raises_bad_request(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.list_audiences", {}, {"api_key": "nodashsuffix"})
        assert exc.value.code == BAD_REQUEST


class TestBaseUrl:
    def test_derives_dc_from_api_key(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"lists": [], "total_items": 0})]
        )
        adapter.execute("mailchimp.list_audiences", {}, {"api_key": "secret-us17"})

        called_url = session.request.call_args[0][1]
        assert called_url.startswith("https://us17.api.mailchimp.com/3.0/")

    def test_uses_dc_credential_if_no_suffix(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"lists": [], "total_items": 0})]
        )
        adapter.execute(
            "mailchimp.list_audiences", {}, {"api_key": "oauthtoken", "dc": "us3"}
        )

        called_url = session.request.call_args[0][1]
        assert called_url.startswith("https://us3.api.mailchimp.com/3.0/")

    def test_basic_auth_uses_anystring_username(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"lists": [], "total_items": 0})]
        )
        adapter.execute("mailchimp.list_audiences", {}, CREDS)

        assert session.request.call_args.kwargs["auth"] == (
            "anystring",
            "test-key-us17",
        )


class TestVerify:
    def test_verify_probes_account_once(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"account_id": "a1", "account_name": "Acme"})]
        )
        result = adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "mailchimp.get_account"
        assert session.request.call_count == 1
        method, url = session.request.call_args[0][:2]
        assert method == "GET"
        assert url == "https://us17.api.mailchimp.com/3.0/"

    def test_verify_401_does_not_fall_back(self):
        adapter, session = _adapter([FakeResponse(401), FakeResponse(200)])
        result = adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "mailchimp.get_account"
        )
        assert not cap.get("destructive")


class TestAudiences:
    def test_list_audiences(self):
        adapter, _ = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={
                        "lists": [{"id": "L1", "name": "Newsletter"}],
                        "total_items": 1,
                    },
                )
            ]
        )
        result = adapter.execute("mailchimp.list_audiences", {"count": 10}, CREDS)
        assert len(result["audiences"]) == 1
        assert result["audiences"][0]["id"] == "L1"
        assert result["total_items"] == 1

    def test_get_audience(self):
        adapter, _ = _adapter(
            [FakeResponse(200, json_body={"id": "L1", "name": "Newsletter"})]
        )
        result = adapter.execute("mailchimp.get_audience", {"list_id": "L1"}, CREDS)
        assert result["audience"]["id"] == "L1"

    def test_get_audience_requires_list_id(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.get_audience", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMembers:
    def test_list_members(self):
        adapter, session = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={
                        "members": [{"id": "h1", "email_address": "a@b.com"}],
                        "total_items": 1,
                    },
                )
            ]
        )
        result = adapter.execute(
            "mailchimp.list_members",
            {"list_id": "L1", "status": "subscribed"},
            CREDS,
        )
        assert len(result["members"]) == 1
        # status filter passed through
        assert session.request.call_args.kwargs["params"]["status"] == "subscribed"

    def test_get_member_hashes_email(self):
        adapter, session = _adapter(
            [
                FakeResponse(
                    200, json_body={"id": "h1", "email_address": "Test@Example.com"}
                )
            ]
        )
        result = adapter.execute(
            "mailchimp.get_member",
            {"list_id": "L1", "email": "Test@Example.com"},
            CREDS,
        )
        expected_hash = hashlib.md5(b"test@example.com").hexdigest()
        assert f"/lists/L1/members/{expected_hash}" in session.request.call_args[0][1]
        assert result["member"]["id"] == "h1"

    def test_add_or_update_member_sets_status_if_new_and_status(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"id": "h1", "email_address": "a@b.com"})]
        )
        adapter.execute(
            "mailchimp.add_or_update_member",
            {
                "list_id": "L1",
                "email": "a@b.com",
                "status": "subscribed",
                "merge_fields": {"FNAME": "Ada"},
                "tags": ["vip"],
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["email_address"] == "a@b.com"
        assert body["status"] == "subscribed"
        assert body["status_if_new"] == "subscribed"
        assert body["merge_fields"] == {"FNAME": "Ada"}
        assert body["tags"] == ["vip"]
        assert session.request.call_args[0][0] == "PUT"

    def test_archive_member(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        result = adapter.execute(
            "mailchimp.archive_member",
            {"list_id": "L1", "email": "a@b.com"},
            CREDS,
        )
        assert result["archived"] is True
        assert session.request.call_args[0][0] == "DELETE"

    def test_add_member_missing_fields(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.add_or_update_member", {"list_id": "L1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCampaigns:
    def test_list_campaigns(self):
        adapter, session = _adapter(
            [
                FakeResponse(
                    200, json_body={"campaigns": [{"id": "C1"}], "total_items": 1}
                )
            ]
        )
        result = adapter.execute(
            "mailchimp.list_campaigns",
            {"status": "sent", "list_id": "L1"},
            CREDS,
        )
        assert result["campaigns"][0]["id"] == "C1"
        assert session.request.call_args.kwargs["params"]["status"] == "sent"
        assert session.request.call_args.kwargs["params"]["list_id"] == "L1"

    def test_get_campaign(self):
        adapter, _ = _adapter(
            [FakeResponse(200, json_body={"id": "C1", "settings": {"title": "Spring"}})]
        )
        result = adapter.execute("mailchimp.get_campaign", {"campaign_id": "C1"}, CREDS)
        assert result["campaign"]["id"] == "C1"

    def test_create_campaign(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"id": "C2"})])
        adapter.execute(
            "mailchimp.create_campaign",
            {
                "list_id": "L1",
                "subject_line": "Hi",
                "from_name": "Team",
                "reply_to": "team@example.com",
                "preview_text": "preview",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["type"] == "regular"
        assert body["recipients"]["list_id"] == "L1"
        assert body["settings"]["subject_line"] == "Hi"
        assert body["settings"]["from_name"] == "Team"
        assert body["settings"]["reply_to"] == "team@example.com"
        assert body["settings"]["preview_text"] == "preview"
        assert body["settings"]["title"] == "Hi"
        assert session.request.call_args[0][0] == "POST"

    def test_create_campaign_missing_fields(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mailchimp.create_campaign",
                {"list_id": "L1", "subject_line": "Hi"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_campaign(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        result = adapter.execute(
            "mailchimp.send_campaign",
            {"campaign_id": "C1"},
            CREDS,
        )
        assert result["sent"] is True
        assert "/campaigns/C1/actions/send" in session.request.call_args[0][1]
        assert session.request.call_args[0][0] == "POST"

    def test_send_campaign_requires_id(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.send_campaign", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_schedule_campaign(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        result = adapter.execute(
            "mailchimp.schedule_campaign",
            {
                "campaign_id": "C1",
                "schedule_time": "2026-06-01T15:00:00Z",
            },
            CREDS,
        )
        assert result["scheduled"] is True
        body = session.request.call_args.kwargs["json"]
        assert body["schedule_time"] == "2026-06-01T15:00:00Z"
        assert "/campaigns/C1/actions/schedule" in session.request.call_args[0][1]

    def test_unschedule_campaign(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        result = adapter.execute(
            "mailchimp.unschedule_campaign",
            {"campaign_id": "C1"},
            CREDS,
        )
        assert result["unscheduled"] is True
        assert "/campaigns/C1/actions/unschedule" in session.request.call_args[0][1]

    def test_delete_campaign(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        result = adapter.execute(
            "mailchimp.delete_campaign",
            {"campaign_id": "C1"},
            CREDS,
        )
        assert result["deleted"] is True
        assert session.request.call_args[0][0] == "DELETE"


class TestTemplates:
    def test_list_templates(self):
        adapter, session = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={
                        "templates": [{"id": 1, "name": "Welcome"}],
                        "total_items": 1,
                    },
                )
            ]
        )
        result = adapter.execute("mailchimp.list_templates", {"type": "user"}, CREDS)
        assert result["templates"][0]["id"] == 1
        assert session.request.call_args.kwargs["params"]["type"] == "user"

    def test_get_template(self):
        adapter, _ = _adapter([FakeResponse(200, json_body={"id": 1, "name": "X"})])
        result = adapter.execute("mailchimp.get_template", {"template_id": "1"}, CREDS)
        assert result["template"]["id"] == 1

    def test_get_template_requires_id(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.get_template", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSegments:
    def test_list_segments(self):
        adapter, session = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={
                        "segments": [{"id": 9, "name": "Active"}],
                        "total_items": 1,
                    },
                )
            ]
        )
        result = adapter.execute(
            "mailchimp.list_segments", {"list_id": "L1", "type": "saved"}, CREDS
        )
        assert result["segments"][0]["id"] == 9
        assert "/lists/L1/segments" in session.request.call_args[0][1]

    def test_get_segment(self):
        adapter, _ = _adapter([FakeResponse(200, json_body={"id": 9})])
        result = adapter.execute(
            "mailchimp.get_segment",
            {"list_id": "L1", "segment_id": "9"},
            CREDS,
        )
        assert result["segment"]["id"] == 9

    def test_get_segment_requires_ids(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.get_segment", {"list_id": "L1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_segment_members(self):
        adapter, session = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={"members": [{"id": "abc"}], "total_items": 1},
                )
            ]
        )
        result = adapter.execute(
            "mailchimp.list_segment_members",
            {"list_id": "L1", "segment_id": "9"},
            CREDS,
        )
        assert len(result["members"]) == 1
        assert "/lists/L1/segments/9/members" in session.request.call_args[0][1]


class TestAutomations:
    def test_list_automations(self):
        adapter, _ = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={
                        "automations": [{"id": "A1"}],
                        "total_items": 1,
                    },
                )
            ]
        )
        result = adapter.execute("mailchimp.list_automations", {}, CREDS)
        assert result["automations"][0]["id"] == "A1"

    def test_get_automation(self):
        adapter, _ = _adapter([FakeResponse(200, json_body={"id": "A1"})])
        result = adapter.execute(
            "mailchimp.get_automation", {"workflow_id": "A1"}, CREDS
        )
        assert result["automation"]["id"] == "A1"

    def test_get_automation_requires_id(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.get_automation", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMemberTags:
    def test_list_member_tags(self):
        adapter, _ = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={"tags": [{"id": 1, "name": "vip"}], "total_items": 1},
                )
            ]
        )
        result = adapter.execute(
            "mailchimp.list_member_tags",
            {"list_id": "L1", "email": "a@b.com"},
            CREDS,
        )
        assert result["tags"][0]["name"] == "vip"

    def test_update_member_tags(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        result = adapter.execute(
            "mailchimp.update_member_tags",
            {
                "list_id": "L1",
                "email": "a@b.com",
                "tags": [{"name": "vip", "status": "active"}],
            },
            CREDS,
        )
        assert result["updated"] is True
        body = session.request.call_args.kwargs["json"]
        assert body["tags"][0] == {"name": "vip", "status": "active"}

    def test_update_member_tags_requires_tags(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mailchimp.update_member_tags",
                {"list_id": "L1", "email": "a@b.com", "tags": []},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestReports:
    def test_get_report(self):
        adapter, _ = _adapter(
            [FakeResponse(200, json_body={"id": "C1", "opens": {"opens_total": 10}})]
        )
        result = adapter.execute("mailchimp.get_report", {"campaign_id": "C1"}, CREDS)
        assert result["report"]["opens"]["opens_total"] == 10

    def test_list_reports(self):
        adapter, _ = _adapter(
            [
                FakeResponse(
                    200,
                    json_body={"reports": [{"id": "C1"}], "total_items": 1},
                )
            ]
        )
        result = adapter.execute("mailchimp.list_reports", {"type": "regular"}, CREDS)
        assert result["reports"][0]["id"] == "C1"


BASE = "https://us17.api.mailchimp.com/3.0"

# (capability suffix, params, method, path, query, json body, response, result)
ROUTE_CASES = [
    ("ping", {}, "GET", "/ping", None, None, {"id": "x1"}, {"health": {"id": "x1"}}),
    (
        "get_account",
        {},
        "GET",
        "/",
        None,
        None,
        {"id": "x1"},
        {"account": {"id": "x1"}},
    ),
    (
        "list_activity_feed",
        {"count": 10, "offset": 5},
        "GET",
        "/activity-feed/chimp-chatter",
        {"count": 10, "offset": 5},
        None,
        {"chimp_chatter": [{"id": "x1"}], "total_items": 1},
        {"chimp_chatter": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_authorized_apps",
        {"count": 10, "offset": 5},
        "GET",
        "/authorized-apps",
        {"count": 10, "offset": 5},
        None,
        {"apps": [{"id": "x1"}], "total_items": 1},
        {"apps": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_authorized_app",
        {"app_id": "app_id-1"},
        "GET",
        "/authorized-apps/app_id-1",
        None,
        None,
        {"id": "x1"},
        {"app": {"id": "x1"}},
    ),
    (
        "list_account_exports",
        {"count": 10, "offset": 5},
        "GET",
        "/account-exports",
        {"count": 10, "offset": 5},
        None,
        {"exports": [{"id": "x1"}], "total_items": 1},
        {"exports": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_account_export",
        {"export_id": "export_id-1"},
        "GET",
        "/account-exports/export_id-1",
        None,
        None,
        {"id": "x1"},
        {"export": {"id": "x1"}},
    ),
    (
        "create_account_export",
        {"include_stages": ["audiences"], "since_timestamp": "since_timestamp-1"},
        "POST",
        "/account-exports",
        None,
        {"include_stages": ["audiences"], "since_timestamp": "since_timestamp-1"},
        {"id": "x1"},
        {"export": {"id": "x1"}},
    ),
    (
        "list_connected_sites",
        {"count": 10, "offset": 5},
        "GET",
        "/connected-sites",
        {"count": 10, "offset": 5},
        None,
        {"sites": [{"id": "x1"}], "total_items": 1},
        {"sites": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_connected_site",
        {"connected_site_id": "connected_site_id-1"},
        "GET",
        "/connected-sites/connected_site_id-1",
        None,
        None,
        {"id": "x1"},
        {"site": {"id": "x1"}},
    ),
    (
        "create_connected_site",
        {"foreign_id": "foreign_id-1", "domain": "domain-1"},
        "POST",
        "/connected-sites",
        None,
        {"foreign_id": "foreign_id-1", "domain": "domain-1"},
        {"id": "x1"},
        {"site": {"id": "x1"}},
    ),
    (
        "delete_connected_site",
        {"connected_site_id": "connected_site_id-1"},
        "DELETE",
        "/connected-sites/connected_site_id-1",
        None,
        None,
        None,
        {"deleted": True, "connected_site_id": "connected_site_id-1"},
    ),
    (
        "verify_connected_site",
        {"connected_site_id": "connected_site_id-1"},
        "POST",
        "/connected-sites/connected_site_id-1/actions/verify-script-installation",
        None,
        {},
        None,
        {"verified": True, "connected_site_id": "connected_site_id-1"},
    ),
    (
        "enable_connected_site_pixel",
        {"connected_site_id": "connected_site_id-1"},
        "POST",
        "/connected-sites/connected_site_id-1/actions/enable-pixel",
        None,
        {},
        None,
        {"pixel_enabled": True, "connected_site_id": "connected_site_id-1"},
    ),
    (
        "disable_connected_site_pixel",
        {"connected_site_id": "connected_site_id-1"},
        "POST",
        "/connected-sites/connected_site_id-1/actions/disable-pixel",
        None,
        {},
        None,
        {"pixel_disabled": True, "connected_site_id": "connected_site_id-1"},
    ),
    (
        "list_verified_domains",
        {},
        "GET",
        "/verified-domains",
        None,
        None,
        {"domains": [{"id": "x1"}], "total_items": 1},
        {"domains": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_verified_domain",
        {"domain_name": "domain_name-1"},
        "GET",
        "/verified-domains/domain_name-1",
        None,
        None,
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "create_verified_domain",
        {"verification_email": "verification_email-1"},
        "POST",
        "/verified-domains",
        None,
        {"verification_email": "verification_email-1"},
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "delete_verified_domain",
        {"domain_name": "domain_name-1"},
        "DELETE",
        "/verified-domains/domain_name-1",
        None,
        None,
        None,
        {"deleted": True, "domain_name": "domain_name-1"},
    ),
    (
        "verify_domain",
        {"domain_name": "domain_name-1", "code": "code-1"},
        "POST",
        "/verified-domains/domain_name-1/actions/verify",
        None,
        {"code": "code-1"},
        {"id": "x1"},
        {"domain": {"id": "x1"}},
    ),
    (
        "list_batch_webhooks",
        {"count": 10, "offset": 5},
        "GET",
        "/batch-webhooks",
        {"count": 10, "offset": 5},
        None,
        {"webhooks": [{"id": "x1"}], "total_items": 1},
        {"webhooks": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_batch_webhook",
        {"batch_webhook_id": "batch_webhook_id-1"},
        "GET",
        "/batch-webhooks/batch_webhook_id-1",
        None,
        None,
        {"id": "x1"},
        {"webhook": {"id": "x1"}},
    ),
    (
        "create_batch_webhook",
        {"url": "url-1", "enabled": True},
        "POST",
        "/batch-webhooks",
        None,
        {"url": "url-1", "enabled": True},
        {"id": "x1"},
        {"webhook": {"id": "x1"}},
    ),
    (
        "update_batch_webhook",
        {"batch_webhook_id": "batch_webhook_id-1", "url": "url-1", "enabled": True},
        "PATCH",
        "/batch-webhooks/batch_webhook_id-1",
        None,
        {"url": "url-1", "enabled": True},
        {"id": "x1"},
        {"webhook": {"id": "x1"}},
    ),
    (
        "delete_batch_webhook",
        {"batch_webhook_id": "batch_webhook_id-1"},
        "DELETE",
        "/batch-webhooks/batch_webhook_id-1",
        None,
        None,
        None,
        {"deleted": True, "batch_webhook_id": "batch_webhook_id-1"},
    ),
    (
        "list_batches",
        {"count": 10, "offset": 5},
        "GET",
        "/batches",
        {"count": 10, "offset": 5},
        None,
        {"batches": [{"id": "x1"}], "total_items": 1},
        {"batches": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_batch",
        {"batch_id": "batch_id-1"},
        "GET",
        "/batches/batch_id-1",
        None,
        None,
        {"id": "x1"},
        {"batch": {"id": "x1"}},
    ),
    (
        "delete_batch",
        {"batch_id": "batch_id-1"},
        "DELETE",
        "/batches/batch_id-1",
        None,
        None,
        None,
        {"deleted": True, "batch_id": "batch_id-1"},
    ),
    (
        "list_facebook_ads",
        {"sort_field": "created_at", "sort_dir": "ASC", "count": 10, "offset": 5},
        "GET",
        "/facebook-ads",
        {"count": 10, "offset": 5, "sort_field": "created_at", "sort_dir": "ASC"},
        None,
        {"facebook_ads": [{"id": "x1"}], "total_items": 1},
        {"facebook_ads": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_facebook_ad",
        {"outreach_id": "outreach_id-1"},
        "GET",
        "/facebook-ads/outreach_id-1",
        None,
        None,
        {"id": "x1"},
        {"facebook_ad": {"id": "x1"}},
    ),
    (
        "create_audience",
        {
            "name": "name-1",
            "contact": {"k": "v"},
            "permission_reminder": "permission_reminder-1",
            "use_archive_bar": True,
            "campaign_defaults": {"k": "v"},
            "notify_on_subscribe": "notify_on_subscribe-1",
            "notify_on_unsubscribe": "notify_on_unsubscribe-1",
            "email_type_option": True,
            "double_optin": True,
            "marketing_permissions": True,
        },
        "POST",
        "/lists",
        None,
        {
            "name": "name-1",
            "contact": {"k": "v"},
            "permission_reminder": "permission_reminder-1",
            "use_archive_bar": True,
            "campaign_defaults": {"k": "v"},
            "notify_on_subscribe": "notify_on_subscribe-1",
            "notify_on_unsubscribe": "notify_on_unsubscribe-1",
            "email_type_option": True,
            "double_optin": True,
            "marketing_permissions": True,
        },
        {"id": "x1"},
        {"audience": {"id": "x1"}},
    ),
    (
        "update_audience",
        {
            "list_id": "list_id-1",
            "name": "name-1",
            "contact": {"k": "v"},
            "permission_reminder": "permission_reminder-1",
            "use_archive_bar": True,
            "campaign_defaults": {"k": "v"},
            "notify_on_subscribe": "notify_on_subscribe-1",
            "notify_on_unsubscribe": "notify_on_unsubscribe-1",
            "email_type_option": True,
            "double_optin": True,
            "marketing_permissions": True,
        },
        "PATCH",
        "/lists/list_id-1",
        None,
        {
            "name": "name-1",
            "contact": {"k": "v"},
            "permission_reminder": "permission_reminder-1",
            "use_archive_bar": True,
            "campaign_defaults": {"k": "v"},
            "notify_on_subscribe": "notify_on_subscribe-1",
            "notify_on_unsubscribe": "notify_on_unsubscribe-1",
            "email_type_option": True,
            "double_optin": True,
            "marketing_permissions": True,
        },
        {"id": "x1"},
        {"audience": {"id": "x1"}},
    ),
    (
        "delete_audience",
        {"list_id": "list_id-1"},
        "DELETE",
        "/lists/list_id-1",
        None,
        None,
        None,
        {"deleted": True, "list_id": "list_id-1"},
    ),
    (
        "batch_subscribe_members",
        {
            "list_id": "list_id-1",
            "members": [{"k": "v"}],
            "update_existing": True,
            "sync_tags": True,
            "skip_duplicate_check": True,
            "skip_merge_validation": True,
        },
        "POST",
        "/lists/list_id-1",
        {"skip_merge_validation": "true", "skip_duplicate_check": "true"},
        {"members": [{"k": "v"}], "update_existing": True, "sync_tags": True},
        {"id": "x1"},
        {"result": {"id": "x1"}},
    ),
    (
        "list_audience_abuse_reports",
        {"list_id": "list_id-1", "count": 10, "offset": 5},
        "GET",
        "/lists/list_id-1/abuse-reports",
        {"count": 10, "offset": 5},
        None,
        {"abuse_reports": [{"id": "x1"}], "total_items": 1},
        {"abuse_reports": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_audience_abuse_report",
        {"list_id": "list_id-1", "report_id": "report_id-1"},
        "GET",
        "/lists/list_id-1/abuse-reports/report_id-1",
        None,
        None,
        {"id": "x1"},
        {"abuse_report": {"id": "x1"}},
    ),
    (
        "list_audience_activity",
        {"list_id": "list_id-1", "count": 10, "offset": 5},
        "GET",
        "/lists/list_id-1/activity",
        {"count": 10, "offset": 5},
        None,
        {"activity": [{"id": "x1"}], "total_items": 1},
        {"activity": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_audience_clients",
        {"list_id": "list_id-1"},
        "GET",
        "/lists/list_id-1/clients",
        None,
        None,
        {"clients": [{"id": "x1"}], "total_items": 1},
        {"clients": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_audience_growth_history",
        {
            "list_id": "list_id-1",
            "sort_field": "month",
            "sort_dir": "ASC",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/lists/list_id-1/growth-history",
        {"count": 10, "offset": 5, "sort_field": "month", "sort_dir": "ASC"},
        None,
        {"history": [{"id": "x1"}], "total_items": 1},
        {"history": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_audience_growth_month",
        {"list_id": "list_id-1", "month": "month-1"},
        "GET",
        "/lists/list_id-1/growth-history/month-1",
        None,
        None,
        {"id": "x1"},
        {"growth": {"id": "x1"}},
    ),
    (
        "list_audience_locations",
        {"list_id": "list_id-1"},
        "GET",
        "/lists/list_id-1/locations",
        None,
        None,
        {"locations": [{"id": "x1"}], "total_items": 1},
        {"locations": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "search_audience_tags",
        {"list_id": "list_id-1", "name": "name-1"},
        "GET",
        "/lists/list_id-1/tag-search",
        {"name": "name-1"},
        None,
        {"tags": [{"id": "x1"}], "total_items": 1},
        {"tags": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_interest_categories",
        {
            "list_id": "list_id-1",
            "type": "checkboxes",
            "sort_field": "name",
            "sort_dir": "ASC",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/lists/list_id-1/interest-categories",
        {
            "count": 10,
            "offset": 5,
            "type": "checkboxes",
            "sort_field": "name",
            "sort_dir": "ASC",
        },
        None,
        {"categories": [{"id": "x1"}], "total_items": 1},
        {"categories": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_interest_category",
        {"list_id": "list_id-1", "interest_category_id": "interest_category_id-1"},
        "GET",
        "/lists/list_id-1/interest-categories/interest_category_id-1",
        None,
        None,
        {"id": "x1"},
        {"category": {"id": "x1"}},
    ),
    (
        "create_interest_category",
        {
            "list_id": "list_id-1",
            "title": "title-1",
            "type": "checkboxes",
            "display_order": 7,
        },
        "POST",
        "/lists/list_id-1/interest-categories",
        None,
        {"title": "title-1", "type": "checkboxes", "display_order": 7},
        {"id": "x1"},
        {"category": {"id": "x1"}},
    ),
    (
        "update_interest_category",
        {
            "list_id": "list_id-1",
            "interest_category_id": "interest_category_id-1",
            "title": "title-1",
            "type": "checkboxes",
            "display_order": 7,
        },
        "PATCH",
        "/lists/list_id-1/interest-categories/interest_category_id-1",
        None,
        {"title": "title-1", "type": "checkboxes", "display_order": 7},
        {"id": "x1"},
        {"category": {"id": "x1"}},
    ),
    (
        "delete_interest_category",
        {"list_id": "list_id-1", "interest_category_id": "interest_category_id-1"},
        "DELETE",
        "/lists/list_id-1/interest-categories/interest_category_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "list_id": "list_id-1",
            "interest_category_id": "interest_category_id-1",
        },
    ),
    (
        "list_interests",
        {
            "list_id": "list_id-1",
            "interest_category_id": "interest_category_id-1",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/lists/list_id-1/interest-categories/interest_category_id-1/interests",
        {"count": 10, "offset": 5},
        None,
        {"interests": [{"id": "x1"}], "total_items": 1},
        {"interests": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_interest",
        {
            "list_id": "list_id-1",
            "interest_category_id": "interest_category_id-1",
            "interest_id": "interest_id-1",
        },
        "GET",
        "/lists/list_id-1/interest-categories/interest_category_id-1/interests/interest_id-1",
        None,
        None,
        {"id": "x1"},
        {"interest": {"id": "x1"}},
    ),
    (
        "create_interest",
        {
            "list_id": "list_id-1",
            "interest_category_id": "interest_category_id-1",
            "name": "name-1",
            "display_order": 7,
        },
        "POST",
        "/lists/list_id-1/interest-categories/interest_category_id-1/interests",
        None,
        {"name": "name-1", "display_order": 7},
        {"id": "x1"},
        {"interest": {"id": "x1"}},
    ),
    (
        "update_interest",
        {
            "list_id": "list_id-1",
            "interest_category_id": "interest_category_id-1",
            "interest_id": "interest_id-1",
            "name": "name-1",
            "display_order": 7,
        },
        "PATCH",
        "/lists/list_id-1/interest-categories/interest_category_id-1/interests/interest_id-1",
        None,
        {"name": "name-1", "display_order": 7},
        {"id": "x1"},
        {"interest": {"id": "x1"}},
    ),
    (
        "delete_interest",
        {
            "list_id": "list_id-1",
            "interest_category_id": "interest_category_id-1",
            "interest_id": "interest_id-1",
        },
        "DELETE",
        "/lists/list_id-1/interest-categories/interest_category_id-1/interests/interest_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "list_id": "list_id-1",
            "interest_category_id": "interest_category_id-1",
            "interest_id": "interest_id-1",
        },
    ),
    (
        "list_merge_fields",
        {
            "list_id": "list_id-1",
            "type": "text",
            "required": True,
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/lists/list_id-1/merge-fields",
        {"count": 10, "offset": 5, "type": "text", "required": "true"},
        None,
        {"merge_fields": [{"id": "x1"}], "total_items": 1},
        {"merge_fields": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_merge_field",
        {"list_id": "list_id-1", "merge_id": "merge_id-1"},
        "GET",
        "/lists/list_id-1/merge-fields/merge_id-1",
        None,
        None,
        {"id": "x1"},
        {"merge_field": {"id": "x1"}},
    ),
    (
        "create_merge_field",
        {
            "list_id": "list_id-1",
            "name": "name-1",
            "tag": "tag-1",
            "required": True,
            "default_value": "default_value-1",
            "public": True,
            "display_order": 7,
            "options": {"k": "v"},
            "help_text": "help_text-1",
            "type": "text",
        },
        "POST",
        "/lists/list_id-1/merge-fields",
        None,
        {
            "name": "name-1",
            "tag": "tag-1",
            "required": True,
            "default_value": "default_value-1",
            "public": True,
            "display_order": 7,
            "options": {"k": "v"},
            "help_text": "help_text-1",
            "type": "text",
        },
        {"id": "x1"},
        {"merge_field": {"id": "x1"}},
    ),
    (
        "update_merge_field",
        {
            "list_id": "list_id-1",
            "merge_id": "merge_id-1",
            "name": "name-1",
            "tag": "tag-1",
            "required": True,
            "default_value": "default_value-1",
            "public": True,
            "display_order": 7,
            "options": {"k": "v"},
            "help_text": "help_text-1",
        },
        "PATCH",
        "/lists/list_id-1/merge-fields/merge_id-1",
        None,
        {
            "name": "name-1",
            "tag": "tag-1",
            "required": True,
            "default_value": "default_value-1",
            "public": True,
            "display_order": 7,
            "options": {"k": "v"},
            "help_text": "help_text-1",
        },
        {"id": "x1"},
        {"merge_field": {"id": "x1"}},
    ),
    (
        "delete_merge_field",
        {"list_id": "list_id-1", "merge_id": "merge_id-1"},
        "DELETE",
        "/lists/list_id-1/merge-fields/merge_id-1",
        None,
        None,
        None,
        {"deleted": True, "list_id": "list_id-1", "merge_id": "merge_id-1"},
    ),
    (
        "list_audience_webhooks",
        {"list_id": "list_id-1"},
        "GET",
        "/lists/list_id-1/webhooks",
        None,
        None,
        {"webhooks": [{"id": "x1"}], "total_items": 1},
        {"webhooks": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_audience_webhook",
        {"list_id": "list_id-1", "webhook_id": "webhook_id-1"},
        "GET",
        "/lists/list_id-1/webhooks/webhook_id-1",
        None,
        None,
        {"id": "x1"},
        {"webhook": {"id": "x1"}},
    ),
    (
        "create_audience_webhook",
        {
            "list_id": "list_id-1",
            "url": "url-1",
            "events": {"k": "v"},
            "sources": {"k": "v"},
        },
        "POST",
        "/lists/list_id-1/webhooks",
        None,
        {"url": "url-1", "events": {"k": "v"}, "sources": {"k": "v"}},
        {"id": "x1"},
        {"webhook": {"id": "x1"}},
    ),
    (
        "update_audience_webhook",
        {
            "list_id": "list_id-1",
            "webhook_id": "webhook_id-1",
            "url": "url-1",
            "events": {"k": "v"},
            "sources": {"k": "v"},
        },
        "PATCH",
        "/lists/list_id-1/webhooks/webhook_id-1",
        None,
        {"url": "url-1", "events": {"k": "v"}, "sources": {"k": "v"}},
        {"id": "x1"},
        {"webhook": {"id": "x1"}},
    ),
    (
        "delete_audience_webhook",
        {"list_id": "list_id-1", "webhook_id": "webhook_id-1"},
        "DELETE",
        "/lists/list_id-1/webhooks/webhook_id-1",
        None,
        None,
        None,
        {"deleted": True, "list_id": "list_id-1", "webhook_id": "webhook_id-1"},
    ),
    (
        "list_signup_forms",
        {"list_id": "list_id-1"},
        "GET",
        "/lists/list_id-1/signup-forms",
        None,
        None,
        {"signup_forms": [{"id": "x1"}], "total_items": 1},
        {"signup_forms": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "update_signup_form",
        {
            "list_id": "list_id-1",
            "header": {"k": "v"},
            "contents": [{"k": "v"}],
            "styles": [{"k": "v"}],
        },
        "POST",
        "/lists/list_id-1/signup-forms",
        None,
        {"header": {"k": "v"}, "contents": [{"k": "v"}], "styles": [{"k": "v"}]},
        {"id": "x1"},
        {"signup_form": {"id": "x1"}},
    ),
    (
        "list_audience_surveys",
        {"list_id": "list_id-1"},
        "GET",
        "/lists/list_id-1/surveys",
        None,
        None,
        {"surveys": [{"id": "x1"}], "total_items": 1},
        {"surveys": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_audience_survey",
        {"list_id": "list_id-1", "survey_id": "survey_id-1"},
        "GET",
        "/lists/list_id-1/surveys/survey_id-1",
        None,
        None,
        {"id": "x1"},
        {"survey": {"id": "x1"}},
    ),
    (
        "publish_survey",
        {"list_id": "list_id-1", "survey_id": "survey_id-1"},
        "POST",
        "/lists/list_id-1/surveys/survey_id-1/actions/publish",
        None,
        {},
        {"id": "x1"},
        {"survey": {"id": "x1"}},
    ),
    (
        "unpublish_survey",
        {"list_id": "list_id-1", "survey_id": "survey_id-1"},
        "POST",
        "/lists/list_id-1/surveys/survey_id-1/actions/unpublish",
        None,
        {},
        {"id": "x1"},
        {"survey": {"id": "x1"}},
    ),
    (
        "create_survey_campaign",
        {"list_id": "list_id-1", "survey_id": "survey_id-1"},
        "POST",
        "/lists/list_id-1/surveys/survey_id-1/actions/create-email",
        None,
        {},
        {"id": "x1"},
        {"campaign": {"id": "x1"}},
    ),
    (
        "create_audience_survey",
        {"list_id": "list_id-1", "title": "title-1", "sections": [{"k": "v"}]},
        "POST",
        "/lists/list_id-1/surveys",
        None,
        {"title": "title-1", "sections": [{"k": "v"}]},
        {"id": "x1"},
        {"survey": {"id": "x1"}},
    ),
    (
        "update_audience_survey",
        {
            "list_id": "list_id-1",
            "survey_id": "survey_id-1",
            "title": "title-1",
            "is_piped_to_inbox": True,
            "sections": [{"k": "v"}],
        },
        "PATCH",
        "/lists/list_id-1/surveys/survey_id-1",
        None,
        {"title": "title-1", "is_piped_to_inbox": True, "sections": [{"k": "v"}]},
        {"id": "x1"},
        {"survey": {"id": "x1"}},
    ),
    (
        "delete_audience_survey",
        {"list_id": "list_id-1", "survey_id": "survey_id-1"},
        "DELETE",
        "/lists/list_id-1/surveys/survey_id-1",
        None,
        None,
        None,
        {"deleted": True, "list_id": "list_id-1", "survey_id": "survey_id-1"},
    ),
    (
        "replicate_audience_survey",
        {
            "list_id": "list_id-1",
            "survey_id": "survey_id-1",
            "title": "title-1",
            "target_list_id": "target_list_id-1",
        },
        "POST",
        "/lists/list_id-1/surveys/survey_id-1/actions/replicate",
        None,
        {"title": "title-1", "list_id": "target_list_id-1"},
        {"id": "x1"},
        {"survey": {"id": "x1"}},
    ),
    (
        "list_contact_audiences",
        {"count": 10, "offset": 5},
        "GET",
        "/audiences",
        {"count": 10, "offset": 5},
        None,
        {"audiences": [{"id": "x1"}], "total_items": 1},
        {"audiences": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_contact_audience",
        {"audience_id": "audience_id-1"},
        "GET",
        "/audiences/audience_id-1",
        None,
        None,
        {"id": "x1"},
        {"audience": {"id": "x1"}},
    ),
    (
        "list_contacts",
        {
            "audience_id": "audience_id-1",
            "count": 10,
            "cursor": "cursor-1",
            "created_before": "created_before-1",
            "created_since": "created_since-1",
            "updated_before": "updated_before-1",
            "updated_since": "updated_since-1",
            "sort_field": "created_at",
            "sort_dir": "ASC",
        },
        "GET",
        "/audiences/audience_id-1/contacts",
        {
            "count": 10,
            "cursor": "cursor-1",
            "created_before": "created_before-1",
            "created_since": "created_since-1",
            "updated_before": "updated_before-1",
            "updated_since": "updated_since-1",
            "sort_field": "created_at",
            "sort_dir": "ASC",
        },
        None,
        {"contacts": [{"id": "x1"}], "next_cursor": "c2"},
        {"contacts": [{"id": "x1"}], "next_cursor": "c2"},
    ),
    (
        "get_contact",
        {"audience_id": "audience_id-1", "contact_id": "contact_id-1"},
        "GET",
        "/audiences/audience_id-1/contacts/contact_id-1",
        None,
        None,
        {"id": "x1"},
        {"contact": {"id": "x1"}},
    ),
    (
        "create_contact",
        {
            "audience_id": "audience_id-1",
            "language": "language-1",
            "email_channel": {"k": "v"},
            "sms_channel": {"k": "v"},
            "merge_fields": {"k": "v"},
            "tags": ["x"],
            "merge_field_validation_mode": "strict",
            "data_mode": "live",
            "update_existing": True,
        },
        "POST",
        "/audiences/audience_id-1/contacts",
        {"merge_field_validation_mode": "strict", "data_mode": "live"},
        {
            "language": "language-1",
            "email_channel": {"k": "v"},
            "sms_channel": {"k": "v"},
            "merge_fields": {"k": "v"},
            "tags": ["x"],
            "update_existing": True,
        },
        {"id": "x1"},
        {"contact": {"id": "x1"}},
    ),
    (
        "update_contact",
        {
            "audience_id": "audience_id-1",
            "contact_id": "contact_id-1",
            "language": "language-1",
            "email_channel": {"k": "v"},
            "sms_channel": {"k": "v"},
            "merge_fields": {"k": "v"},
            "tags": ["x"],
            "merge_field_validation_mode": "strict",
            "data_mode": "live",
        },
        "PATCH",
        "/audiences/audience_id-1/contacts/contact_id-1",
        {"merge_field_validation_mode": "strict", "data_mode": "live"},
        {
            "language": "language-1",
            "email_channel": {"k": "v"},
            "sms_channel": {"k": "v"},
            "merge_fields": {"k": "v"},
            "tags": ["x"],
        },
        {"id": "x1"},
        {"contact": {"id": "x1"}},
    ),
    (
        "archive_contact",
        {"audience_id": "audience_id-1", "contact_id": "contact_id-1"},
        "POST",
        "/audiences/audience_id-1/contacts/contact_id-1/actions/archive",
        None,
        {},
        None,
        {
            "archived": True,
            "audience_id": "audience_id-1",
            "contact_id": "contact_id-1",
        },
    ),
    (
        "forget_contact",
        {"audience_id": "audience_id-1", "contact_id": "contact_id-1"},
        "POST",
        "/audiences/audience_id-1/contacts/contact_id-1/actions/forget",
        None,
        {},
        None,
        {
            "forgotten": True,
            "audience_id": "audience_id-1",
            "contact_id": "contact_id-1",
        },
    ),
    (
        "add_member",
        {
            "list_id": "list_id-1",
            "email": "a@b.com",
            "email_type": "html",
            "status": "subscribed",
            "merge_fields": {"k": "v"},
            "interests": {"k": "v"},
            "language": "language-1",
            "vip": True,
            "location": {"k": "v"},
            "marketing_permissions": [{"k": "v"}],
            "ip_signup": "ip_signup-1",
            "timestamp_signup": "timestamp_signup-1",
            "ip_opt": "ip_opt-1",
            "timestamp_opt": "timestamp_opt-1",
            "tags": ["x"],
            "skip_merge_validation": True,
        },
        "POST",
        "/lists/list_id-1/members",
        {"skip_merge_validation": "true"},
        {
            "email_address": "a@b.com",
            "email_type": "html",
            "status": "subscribed",
            "merge_fields": {"k": "v"},
            "interests": {"k": "v"},
            "language": "language-1",
            "vip": True,
            "location": {"k": "v"},
            "marketing_permissions": [{"k": "v"}],
            "ip_signup": "ip_signup-1",
            "timestamp_signup": "timestamp_signup-1",
            "ip_opt": "ip_opt-1",
            "timestamp_opt": "timestamp_opt-1",
            "tags": ["x"],
        },
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "update_member",
        {
            "list_id": "list_id-1",
            "email": "a@b.com",
            "new_email": "new_email-1",
            "email_type": "html",
            "status": "subscribed",
            "merge_fields": {"k": "v"},
            "interests": {"k": "v"},
            "language": "language-1",
            "vip": True,
            "location": {"k": "v"},
            "marketing_permissions": [{"k": "v"}],
            "ip_signup": "ip_signup-1",
            "timestamp_signup": "timestamp_signup-1",
            "ip_opt": "ip_opt-1",
            "timestamp_opt": "timestamp_opt-1",
            "skip_merge_validation": True,
        },
        "PATCH",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8",
        {"skip_merge_validation": "true"},
        {
            "email_address": "new_email-1",
            "email_type": "html",
            "status": "subscribed",
            "merge_fields": {"k": "v"},
            "interests": {"k": "v"},
            "language": "language-1",
            "vip": True,
            "location": {"k": "v"},
            "marketing_permissions": [{"k": "v"}],
            "ip_signup": "ip_signup-1",
            "timestamp_signup": "timestamp_signup-1",
            "ip_opt": "ip_opt-1",
            "timestamp_opt": "timestamp_opt-1",
        },
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "delete_member_permanently",
        {"list_id": "list_id-1", "email": "a@b.com"},
        "POST",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/actions/delete-permanent",
        None,
        {},
        None,
        {"deleted": True, "list_id": "list_id-1", "email": "a@b.com"},
    ),
    (
        "list_member_activity",
        {"list_id": "list_id-1", "email": "a@b.com", "action": "action-1"},
        "GET",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/activity",
        {"action": "action-1"},
        None,
        {"activity": [{"id": "x1"}], "total_items": 1},
        {"activity": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_member_activity_feed",
        {
            "list_id": "list_id-1",
            "email": "a@b.com",
            "activity_filters": "activity_filters-1",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/activity-feed",
        {"count": 10, "offset": 5, "activity_filters": "activity_filters-1"},
        None,
        {"activity": [{"id": "x1"}], "total_items": 1},
        {"activity": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_member_events",
        {"list_id": "list_id-1", "email": "a@b.com", "count": 10, "offset": 5},
        "GET",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/events",
        {"count": 10, "offset": 5},
        None,
        {"events": [{"id": "x1"}], "total_items": 1},
        {"events": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "add_member_event",
        {
            "list_id": "list_id-1",
            "email": "a@b.com",
            "name": "name-1",
            "properties": {"k": "v"},
            "is_syncing": True,
            "occurred_at": "occurred_at-1",
        },
        "POST",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/events",
        None,
        {
            "name": "name-1",
            "properties": {"k": "v"},
            "is_syncing": True,
            "occurred_at": "occurred_at-1",
        },
        None,
        {"created": True, "list_id": "list_id-1", "email": "a@b.com"},
    ),
    (
        "list_member_goals",
        {"list_id": "list_id-1", "email": "a@b.com"},
        "GET",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/goals",
        None,
        None,
        {"goals": [{"id": "x1"}], "total_items": 1},
        {"goals": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_member_notes",
        {
            "list_id": "list_id-1",
            "email": "a@b.com",
            "sort_field": "created_at",
            "sort_dir": "ASC",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/notes",
        {"count": 10, "offset": 5, "sort_field": "created_at", "sort_dir": "ASC"},
        None,
        {"notes": [{"id": "x1"}], "total_items": 1},
        {"notes": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_member_note",
        {"list_id": "list_id-1", "email": "a@b.com", "note_id": "note_id-1"},
        "GET",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/notes/note_id-1",
        None,
        None,
        {"id": "x1"},
        {"note": {"id": "x1"}},
    ),
    (
        "create_member_note",
        {"list_id": "list_id-1", "email": "a@b.com", "note": "note-1"},
        "POST",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/notes",
        None,
        {"note": "note-1"},
        {"id": "x1"},
        {"note": {"id": "x1"}},
    ),
    (
        "update_member_note",
        {
            "list_id": "list_id-1",
            "email": "a@b.com",
            "note_id": "note_id-1",
            "note": "note-1",
        },
        "PATCH",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/notes/note_id-1",
        None,
        {"note": "note-1"},
        {"id": "x1"},
        {"note": {"id": "x1"}},
    ),
    (
        "delete_member_note",
        {"list_id": "list_id-1", "email": "a@b.com", "note_id": "note_id-1"},
        "DELETE",
        "/lists/list_id-1/members/357a20e8c56e69d6f9734d23ef9517e8/notes/note_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "list_id": "list_id-1",
            "email": "a@b.com",
            "note_id": "note_id-1",
        },
    ),
    (
        "search_members",
        {"query": "query-1", "list_id": "list_id-1"},
        "GET",
        "/search-members",
        {"query": "query-1", "list_id": "list_id-1"},
        None,
        {"id": "x1"},
        {"results": {"id": "x1"}},
    ),
    (
        "create_segment",
        {
            "list_id": "list_id-1",
            "name": "name-1",
            "static_segment": ["x"],
            "options": {"k": "v"},
        },
        "POST",
        "/lists/list_id-1/segments",
        None,
        {"name": "name-1", "static_segment": ["x"], "options": {"k": "v"}},
        {"id": "x1"},
        {"segment": {"id": "x1"}},
    ),
    (
        "update_segment",
        {
            "list_id": "list_id-1",
            "segment_id": "segment_id-1",
            "name": "name-1",
            "static_segment": ["x"],
            "options": {"k": "v"},
        },
        "PATCH",
        "/lists/list_id-1/segments/segment_id-1",
        None,
        {"name": "name-1", "static_segment": ["x"], "options": {"k": "v"}},
        {"id": "x1"},
        {"segment": {"id": "x1"}},
    ),
    (
        "delete_segment",
        {"list_id": "list_id-1", "segment_id": "segment_id-1"},
        "DELETE",
        "/lists/list_id-1/segments/segment_id-1",
        None,
        None,
        None,
        {"deleted": True, "list_id": "list_id-1", "segment_id": "segment_id-1"},
    ),
    (
        "batch_update_segment_members",
        {
            "list_id": "list_id-1",
            "segment_id": "segment_id-1",
            "members_to_add": ["x"],
            "members_to_remove": ["x"],
        },
        "POST",
        "/lists/list_id-1/segments/segment_id-1",
        None,
        {"members_to_add": ["x"], "members_to_remove": ["x"]},
        {"id": "x1"},
        {"result": {"id": "x1"}},
    ),
    (
        "add_segment_member",
        {"list_id": "list_id-1", "segment_id": "segment_id-1", "email": "a@b.com"},
        "POST",
        "/lists/list_id-1/segments/segment_id-1/members",
        None,
        {"email_address": "a@b.com"},
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "remove_segment_member",
        {"list_id": "list_id-1", "segment_id": "segment_id-1", "email": "a@b.com"},
        "DELETE",
        "/lists/list_id-1/segments/segment_id-1/members/357a20e8c56e69d6f9734d23ef9517e8",
        None,
        None,
        None,
        {
            "deleted": True,
            "list_id": "list_id-1",
            "segment_id": "segment_id-1",
            "email": "a@b.com",
        },
    ),
    (
        "update_campaign",
        {
            "campaign_id": "campaign_id-1",
            "settings": {"k": "v"},
            "recipients": {"k": "v"},
            "variate_settings": {"k": "v"},
            "tracking": {"k": "v"},
            "rss_opts": {"k": "v"},
            "social_card": {"k": "v"},
        },
        "PATCH",
        "/campaigns/campaign_id-1",
        None,
        {
            "settings": {"k": "v"},
            "recipients": {"k": "v"},
            "variate_settings": {"k": "v"},
            "tracking": {"k": "v"},
            "rss_opts": {"k": "v"},
            "social_card": {"k": "v"},
        },
        {"id": "x1"},
        {"campaign": {"id": "x1"}},
    ),
    (
        "cancel_campaign_send",
        {"campaign_id": "campaign_id-1"},
        "POST",
        "/campaigns/campaign_id-1/actions/cancel-send",
        None,
        {},
        None,
        {"cancelled": True, "campaign_id": "campaign_id-1"},
    ),
    (
        "replicate_campaign",
        {"campaign_id": "campaign_id-1"},
        "POST",
        "/campaigns/campaign_id-1/actions/replicate",
        None,
        {},
        {"id": "x1"},
        {"campaign": {"id": "x1"}},
    ),
    (
        "send_test_email",
        {"campaign_id": "campaign_id-1", "test_emails": ["x"], "send_type": "html"},
        "POST",
        "/campaigns/campaign_id-1/actions/test",
        None,
        {"test_emails": ["x"], "send_type": "html"},
        None,
        {"sent": True, "campaign_id": "campaign_id-1"},
    ),
    (
        "pause_rss_campaign",
        {"campaign_id": "campaign_id-1"},
        "POST",
        "/campaigns/campaign_id-1/actions/pause",
        None,
        {},
        None,
        {"paused": True, "campaign_id": "campaign_id-1"},
    ),
    (
        "resume_rss_campaign",
        {"campaign_id": "campaign_id-1"},
        "POST",
        "/campaigns/campaign_id-1/actions/resume",
        None,
        {},
        None,
        {"resumed": True, "campaign_id": "campaign_id-1"},
    ),
    (
        "resend_campaign",
        {"campaign_id": "campaign_id-1", "shortcut_type": "to_non_openers"},
        "POST",
        "/campaigns/campaign_id-1/actions/create-resend",
        None,
        {"shortcut_type": "to_non_openers"},
        {"id": "x1"},
        {"campaign": {"id": "x1"}},
    ),
    (
        "get_campaign_content",
        {"campaign_id": "campaign_id-1"},
        "GET",
        "/campaigns/campaign_id-1/content",
        None,
        None,
        {"id": "x1"},
        {"content": {"id": "x1"}},
    ),
    (
        "set_campaign_content",
        {
            "campaign_id": "campaign_id-1",
            "html": "html-1",
            "plain_text": "plain_text-1",
            "url": "url-1",
            "template": {"k": "v"},
            "archive": {"k": "v"},
            "variate_contents": [{"k": "v"}],
        },
        "PUT",
        "/campaigns/campaign_id-1/content",
        None,
        {
            "plain_text": "plain_text-1",
            "html": "html-1",
            "url": "url-1",
            "template": {"k": "v"},
            "archive": {"k": "v"},
            "variate_contents": [{"k": "v"}],
        },
        {"id": "x1"},
        {"content": {"id": "x1"}},
    ),
    (
        "get_campaign_send_checklist",
        {"campaign_id": "campaign_id-1"},
        "GET",
        "/campaigns/campaign_id-1/send-checklist",
        None,
        None,
        {"id": "x1"},
        {"checklist": {"id": "x1"}},
    ),
    (
        "list_campaign_feedback",
        {"campaign_id": "campaign_id-1"},
        "GET",
        "/campaigns/campaign_id-1/feedback",
        None,
        None,
        {"feedback": [{"id": "x1"}], "total_items": 1},
        {"feedback": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_campaign_feedback",
        {"campaign_id": "campaign_id-1", "feedback_id": "feedback_id-1"},
        "GET",
        "/campaigns/campaign_id-1/feedback/feedback_id-1",
        None,
        None,
        {"id": "x1"},
        {"feedback": {"id": "x1"}},
    ),
    (
        "add_campaign_feedback",
        {
            "campaign_id": "campaign_id-1",
            "message": "message-1",
            "block_id": 7,
            "is_complete": True,
        },
        "POST",
        "/campaigns/campaign_id-1/feedback",
        None,
        {"message": "message-1", "block_id": 7, "is_complete": True},
        {"id": "x1"},
        {"feedback": {"id": "x1"}},
    ),
    (
        "update_campaign_feedback",
        {
            "campaign_id": "campaign_id-1",
            "feedback_id": "feedback_id-1",
            "message": "message-1",
            "block_id": 7,
            "is_complete": True,
        },
        "PATCH",
        "/campaigns/campaign_id-1/feedback/feedback_id-1",
        None,
        {"message": "message-1", "block_id": 7, "is_complete": True},
        {"id": "x1"},
        {"feedback": {"id": "x1"}},
    ),
    (
        "delete_campaign_feedback",
        {"campaign_id": "campaign_id-1", "feedback_id": "feedback_id-1"},
        "DELETE",
        "/campaigns/campaign_id-1/feedback/feedback_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "campaign_id": "campaign_id-1",
            "feedback_id": "feedback_id-1",
        },
    ),
    (
        "search_campaigns",
        {"query": "query-1"},
        "GET",
        "/search-campaigns",
        {"query": "query-1"},
        None,
        {"id": "x1"},
        {"results": {"id": "x1"}},
    ),
    (
        "list_campaign_folders",
        {"count": 10, "offset": 5},
        "GET",
        "/campaign-folders",
        {"count": 10, "offset": 5},
        None,
        {"folders": [{"id": "x1"}], "total_items": 1},
        {"folders": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_campaign_folder",
        {"folder_id": "folder_id-1"},
        "GET",
        "/campaign-folders/folder_id-1",
        None,
        None,
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "create_campaign_folder",
        {"name": "name-1"},
        "POST",
        "/campaign-folders",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "update_campaign_folder",
        {"folder_id": "folder_id-1", "name": "name-1"},
        "PATCH",
        "/campaign-folders/folder_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "delete_campaign_folder",
        {"folder_id": "folder_id-1"},
        "DELETE",
        "/campaign-folders/folder_id-1",
        None,
        None,
        None,
        {"deleted": True, "folder_id": "folder_id-1"},
    ),
    (
        "list_sms_campaigns",
        {"count": 10, "offset": 5},
        "GET",
        "/sms-campaigns",
        {"count": 10, "offset": 5},
        None,
        {"sms_campaigns": [{"id": "x1"}], "total_items": 1},
        {"sms_campaigns": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_sms_campaign",
        {"sms_campaign_id": "sms_campaign_id-1"},
        "GET",
        "/sms-campaigns/sms_campaign_id-1",
        None,
        None,
        {"id": "x1"},
        {"sms_campaign": {"id": "x1"}},
    ),
    (
        "create_sms_campaign",
        {
            "list_id": 7,
            "name": "name-1",
            "folder_id": "folder_id-1",
            "segments": ["x"],
            "excluded_segments": ["x"],
        },
        "POST",
        "/sms-campaigns",
        None,
        {
            "list_id": 7,
            "name": "name-1",
            "folder_id": "folder_id-1",
            "segments": ["x"],
            "excluded_segments": ["x"],
        },
        {"id": "x1"},
        {"sms_campaign": {"id": "x1"}},
    ),
    (
        "update_sms_campaign",
        {
            "sms_campaign_id": "sms_campaign_id-1",
            "name": "name-1",
            "folder_id": "folder_id-1",
            "segments": ["x"],
            "excluded_segments": ["x"],
        },
        "PATCH",
        "/sms-campaigns/sms_campaign_id-1",
        None,
        {
            "name": "name-1",
            "folder_id": "folder_id-1",
            "segments": ["x"],
            "excluded_segments": ["x"],
        },
        {"id": "x1"},
        {"sms_campaign": {"id": "x1"}},
    ),
    (
        "delete_sms_campaign",
        {"sms_campaign_id": "sms_campaign_id-1"},
        "DELETE",
        "/sms-campaigns/sms_campaign_id-1",
        None,
        None,
        None,
        {"deleted": True, "sms_campaign_id": "sms_campaign_id-1"},
    ),
    (
        "get_sms_campaign_content",
        {"sms_campaign_id": "sms_campaign_id-1"},
        "GET",
        "/sms-campaigns/sms_campaign_id-1/content",
        None,
        None,
        {"id": "x1"},
        {"content": {"id": "x1"}},
    ),
    (
        "set_sms_campaign_content",
        {
            "sms_campaign_id": "sms_campaign_id-1",
            "message_body": "message_body-1",
            "media": [{"k": "v"}],
        },
        "PUT",
        "/sms-campaigns/sms_campaign_id-1/content",
        None,
        {"message_body": "message_body-1", "media": [{"k": "v"}]},
        {"id": "x1"},
        {"content": {"id": "x1"}},
    ),
    (
        "send_sms_campaign",
        {"sms_campaign_id": "sms_campaign_id-1"},
        "POST",
        "/sms-campaigns/sms_campaign_id-1/actions/send",
        None,
        {},
        None,
        {"sent": True, "sms_campaign_id": "sms_campaign_id-1"},
    ),
    (
        "schedule_sms_campaign",
        {"sms_campaign_id": "sms_campaign_id-1", "schedule_time": "schedule_time-1"},
        "POST",
        "/sms-campaigns/sms_campaign_id-1/actions/schedule",
        None,
        {"schedule_time": "schedule_time-1"},
        None,
        {"scheduled": True, "sms_campaign_id": "sms_campaign_id-1"},
    ),
    (
        "cancel_sms_campaign",
        {"sms_campaign_id": "sms_campaign_id-1"},
        "POST",
        "/sms-campaigns/sms_campaign_id-1/actions/cancel-send",
        None,
        {},
        None,
        {"cancelled": True, "sms_campaign_id": "sms_campaign_id-1"},
    ),
    (
        "create_template",
        {"name": "name-1", "html": "html-1", "folder_id": "folder_id-1"},
        "POST",
        "/templates",
        None,
        {"name": "name-1", "html": "html-1", "folder_id": "folder_id-1"},
        {"id": "x1"},
        {"template": {"id": "x1"}},
    ),
    (
        "update_template",
        {
            "template_id": "template_id-1",
            "name": "name-1",
            "html": "html-1",
            "folder_id": "folder_id-1",
        },
        "PATCH",
        "/templates/template_id-1",
        None,
        {"name": "name-1", "html": "html-1", "folder_id": "folder_id-1"},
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
        "get_template_default_content",
        {"template_id": "template_id-1"},
        "GET",
        "/templates/template_id-1/default-content",
        None,
        None,
        {"id": "x1"},
        {"content": {"id": "x1"}},
    ),
    (
        "list_template_folders",
        {"count": 10, "offset": 5},
        "GET",
        "/template-folders",
        {"count": 10, "offset": 5},
        None,
        {"folders": [{"id": "x1"}], "total_items": 1},
        {"folders": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_template_folder",
        {"folder_id": "folder_id-1"},
        "GET",
        "/template-folders/folder_id-1",
        None,
        None,
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "create_template_folder",
        {"name": "name-1"},
        "POST",
        "/template-folders",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "update_template_folder",
        {"folder_id": "folder_id-1", "name": "name-1"},
        "PATCH",
        "/template-folders/folder_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "delete_template_folder",
        {"folder_id": "folder_id-1"},
        "DELETE",
        "/template-folders/folder_id-1",
        None,
        None,
        None,
        {"deleted": True, "folder_id": "folder_id-1"},
    ),
    (
        "create_automation",
        {
            "recipients": {"k": "v"},
            "trigger_settings": {"k": "v"},
            "settings": {"k": "v"},
        },
        "POST",
        "/automations",
        None,
        {
            "recipients": {"k": "v"},
            "trigger_settings": {"k": "v"},
            "settings": {"k": "v"},
        },
        {"id": "x1"},
        {"automation": {"id": "x1"}},
    ),
    (
        "pause_automation",
        {"workflow_id": "workflow_id-1"},
        "POST",
        "/automations/workflow_id-1/actions/pause-all-emails",
        None,
        {},
        None,
        {"paused": True, "workflow_id": "workflow_id-1"},
    ),
    (
        "start_automation",
        {"workflow_id": "workflow_id-1"},
        "POST",
        "/automations/workflow_id-1/actions/start-all-emails",
        None,
        {},
        None,
        {"started": True, "workflow_id": "workflow_id-1"},
    ),
    (
        "archive_automation",
        {"workflow_id": "workflow_id-1"},
        "POST",
        "/automations/workflow_id-1/actions/archive",
        None,
        {},
        None,
        {"archived": True, "workflow_id": "workflow_id-1"},
    ),
    (
        "list_automation_emails",
        {"workflow_id": "workflow_id-1"},
        "GET",
        "/automations/workflow_id-1/emails",
        None,
        None,
        {"emails": [{"id": "x1"}], "total_items": 1},
        {"emails": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_automation_email",
        {"workflow_id": "workflow_id-1", "workflow_email_id": "workflow_email_id-1"},
        "GET",
        "/automations/workflow_id-1/emails/workflow_email_id-1",
        None,
        None,
        {"id": "x1"},
        {"email": {"id": "x1"}},
    ),
    (
        "update_automation_email",
        {
            "workflow_id": "workflow_id-1",
            "workflow_email_id": "workflow_email_id-1",
            "settings": {"k": "v"},
            "delay": {"k": "v"},
        },
        "PATCH",
        "/automations/workflow_id-1/emails/workflow_email_id-1",
        None,
        {"settings": {"k": "v"}, "delay": {"k": "v"}},
        {"id": "x1"},
        {"email": {"id": "x1"}},
    ),
    (
        "delete_automation_email",
        {"workflow_id": "workflow_id-1", "workflow_email_id": "workflow_email_id-1"},
        "DELETE",
        "/automations/workflow_id-1/emails/workflow_email_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "workflow_id": "workflow_id-1",
            "workflow_email_id": "workflow_email_id-1",
        },
    ),
    (
        "pause_automation_email",
        {"workflow_id": "workflow_id-1", "workflow_email_id": "workflow_email_id-1"},
        "POST",
        "/automations/workflow_id-1/emails/workflow_email_id-1/actions/pause",
        None,
        {},
        None,
        {
            "paused": True,
            "workflow_id": "workflow_id-1",
            "workflow_email_id": "workflow_email_id-1",
        },
    ),
    (
        "start_automation_email",
        {"workflow_id": "workflow_id-1", "workflow_email_id": "workflow_email_id-1"},
        "POST",
        "/automations/workflow_id-1/emails/workflow_email_id-1/actions/start",
        None,
        {},
        None,
        {
            "started": True,
            "workflow_id": "workflow_id-1",
            "workflow_email_id": "workflow_email_id-1",
        },
    ),
    (
        "list_automation_queue",
        {"workflow_id": "workflow_id-1", "workflow_email_id": "workflow_email_id-1"},
        "GET",
        "/automations/workflow_id-1/emails/workflow_email_id-1/queue",
        None,
        None,
        {"queue": [{"id": "x1"}], "total_items": 1},
        {"queue": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_automation_queue_member",
        {
            "workflow_id": "workflow_id-1",
            "workflow_email_id": "workflow_email_id-1",
            "email": "a@b.com",
        },
        "GET",
        "/automations/workflow_id-1/emails/workflow_email_id-1/queue/357a20e8c56e69d6f9734d23ef9517e8",
        None,
        None,
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "add_automation_queue_member",
        {
            "workflow_id": "workflow_id-1",
            "workflow_email_id": "workflow_email_id-1",
            "email": "a@b.com",
        },
        "POST",
        "/automations/workflow_id-1/emails/workflow_email_id-1/queue",
        None,
        {"email_address": "a@b.com"},
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "list_automation_removed_members",
        {"workflow_id": "workflow_id-1"},
        "GET",
        "/automations/workflow_id-1/removed-subscribers",
        None,
        None,
        {"subscribers": [{"id": "x1"}], "total_items": 1},
        {"subscribers": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_automation_removed_member",
        {"workflow_id": "workflow_id-1", "email": "a@b.com"},
        "GET",
        "/automations/workflow_id-1/removed-subscribers/357a20e8c56e69d6f9734d23ef9517e8",
        None,
        None,
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "remove_automation_member",
        {"workflow_id": "workflow_id-1", "email": "a@b.com"},
        "POST",
        "/automations/workflow_id-1/removed-subscribers",
        None,
        {"email_address": "a@b.com"},
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "trigger_journey_step",
        {"journey_id": 7, "step_id": 7, "email": "a@b.com"},
        "POST",
        "/customer-journeys/journeys/7/steps/7/actions/trigger",
        None,
        {"email_address": "a@b.com"},
        None,
        {"triggered": True, "journey_id": 7, "step_id": 7},
    ),
    (
        "list_report_abuse_reports",
        {"campaign_id": "campaign_id-1"},
        "GET",
        "/reports/campaign_id-1/abuse-reports",
        None,
        None,
        {"abuse_reports": [{"id": "x1"}], "total_items": 1},
        {"abuse_reports": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_report_abuse_report",
        {"campaign_id": "campaign_id-1", "report_id": "report_id-1"},
        "GET",
        "/reports/campaign_id-1/abuse-reports/report_id-1",
        None,
        None,
        {"id": "x1"},
        {"abuse_report": {"id": "x1"}},
    ),
    (
        "list_report_advice",
        {"campaign_id": "campaign_id-1"},
        "GET",
        "/reports/campaign_id-1/advice",
        None,
        None,
        {"advice": [{"id": "x1"}], "total_items": 1},
        {"advice": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_report_click_details",
        {
            "campaign_id": "campaign_id-1",
            "sort_field": "total_clicks",
            "sort_dir": "ASC",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/reports/campaign_id-1/click-details",
        {"count": 10, "offset": 5, "sort_field": "total_clicks", "sort_dir": "ASC"},
        None,
        {"urls_clicked": [{"id": "x1"}], "total_items": 1},
        {"urls_clicked": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_report_click_detail",
        {"campaign_id": "campaign_id-1", "link_id": "link_id-1"},
        "GET",
        "/reports/campaign_id-1/click-details/link_id-1",
        None,
        None,
        {"id": "x1"},
        {"click_detail": {"id": "x1"}},
    ),
    (
        "list_report_click_members",
        {
            "campaign_id": "campaign_id-1",
            "link_id": "link_id-1",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/reports/campaign_id-1/click-details/link_id-1/members",
        {"count": 10, "offset": 5},
        None,
        {"members": [{"id": "x1"}], "total_items": 1},
        {"members": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_report_click_member",
        {"campaign_id": "campaign_id-1", "link_id": "link_id-1", "email": "a@b.com"},
        "GET",
        "/reports/campaign_id-1/click-details/link_id-1/members/357a20e8c56e69d6f9734d23ef9517e8",
        None,
        None,
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "get_report_domain_performance",
        {"campaign_id": "campaign_id-1"},
        "GET",
        "/reports/campaign_id-1/domain-performance",
        None,
        None,
        {"domains": [{"id": "x1"}], "total_items": 1},
        {"domains": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_report_product_activity",
        {
            "campaign_id": "campaign_id-1",
            "sort_field": "title",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/reports/campaign_id-1/ecommerce-product-activity",
        {"count": 10, "offset": 5, "sort_field": "title"},
        None,
        {"products": [{"id": "x1"}], "total_items": 1},
        {"products": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_report_eepurl",
        {"campaign_id": "campaign_id-1"},
        "GET",
        "/reports/campaign_id-1/eepurl",
        None,
        None,
        {"id": "x1"},
        {"eepurl": {"id": "x1"}},
    ),
    (
        "list_report_email_activity",
        {"campaign_id": "campaign_id-1", "since": "since-1", "count": 10, "offset": 5},
        "GET",
        "/reports/campaign_id-1/email-activity",
        {"count": 10, "offset": 5, "since": "since-1"},
        None,
        {"emails": [{"id": "x1"}], "total_items": 1},
        {"emails": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_report_member_email_activity",
        {"campaign_id": "campaign_id-1", "email": "a@b.com", "since": "since-1"},
        "GET",
        "/reports/campaign_id-1/email-activity/357a20e8c56e69d6f9734d23ef9517e8",
        {"since": "since-1"},
        None,
        {"id": "x1"},
        {"activity": {"id": "x1"}},
    ),
    (
        "list_report_locations",
        {"campaign_id": "campaign_id-1", "count": 10, "offset": 5},
        "GET",
        "/reports/campaign_id-1/locations",
        {"count": 10, "offset": 5},
        None,
        {"locations": [{"id": "x1"}], "total_items": 1},
        {"locations": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_report_open_details",
        {
            "campaign_id": "campaign_id-1",
            "since": "since-1",
            "sort_field": "opens_count",
            "sort_dir": "ASC",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/reports/campaign_id-1/open-details",
        {
            "count": 10,
            "offset": 5,
            "since": "since-1",
            "sort_field": "opens_count",
            "sort_dir": "ASC",
        },
        None,
        {"members": [{"id": "x1"}], "total_items": 1},
        {"members": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_report_open_member",
        {"campaign_id": "campaign_id-1", "email": "a@b.com"},
        "GET",
        "/reports/campaign_id-1/open-details/357a20e8c56e69d6f9734d23ef9517e8",
        None,
        None,
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "list_report_sent_to",
        {"campaign_id": "campaign_id-1", "count": 10, "offset": 5},
        "GET",
        "/reports/campaign_id-1/sent-to",
        {"count": 10, "offset": 5},
        None,
        {"sent_to": [{"id": "x1"}], "total_items": 1},
        {"sent_to": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_report_sent_to_member",
        {"campaign_id": "campaign_id-1", "email": "a@b.com"},
        "GET",
        "/reports/campaign_id-1/sent-to/357a20e8c56e69d6f9734d23ef9517e8",
        None,
        None,
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "list_report_sub_reports",
        {"campaign_id": "campaign_id-1"},
        "GET",
        "/reports/campaign_id-1/sub-reports",
        None,
        None,
        {"reports": [{"id": "x1"}], "total_items": 1},
        {"reports": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_report_unsubscribes",
        {"campaign_id": "campaign_id-1", "count": 10, "offset": 5},
        "GET",
        "/reports/campaign_id-1/unsubscribed",
        {"count": 10, "offset": 5},
        None,
        {"unsubscribes": [{"id": "x1"}], "total_items": 1},
        {"unsubscribes": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_report_unsubscribed_member",
        {"campaign_id": "campaign_id-1", "email": "a@b.com"},
        "GET",
        "/reports/campaign_id-1/unsubscribed/357a20e8c56e69d6f9734d23ef9517e8",
        None,
        None,
        {"id": "x1"},
        {"member": {"id": "x1"}},
    ),
    (
        "list_landing_page_reports",
        {"count": 10, "offset": 5},
        "GET",
        "/reporting/landing-pages",
        {"count": 10, "offset": 5},
        None,
        {"landing_pages": [{"id": "x1"}], "total_items": 1},
        {"landing_pages": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_landing_page_report",
        {"outreach_id": "outreach_id-1"},
        "GET",
        "/reporting/landing-pages/outreach_id-1",
        None,
        None,
        {"id": "x1"},
        {"report": {"id": "x1"}},
    ),
    (
        "list_facebook_ad_reports",
        {"sort_field": "created_at", "sort_dir": "ASC", "count": 10, "offset": 5},
        "GET",
        "/reporting/facebook-ads",
        {"count": 10, "offset": 5, "sort_field": "created_at", "sort_dir": "ASC"},
        None,
        {"facebook_ads": [{"id": "x1"}], "total_items": 1},
        {"facebook_ads": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_facebook_ad_report",
        {"outreach_id": "outreach_id-1"},
        "GET",
        "/reporting/facebook-ads/outreach_id-1",
        None,
        None,
        {"id": "x1"},
        {"report": {"id": "x1"}},
    ),
    (
        "list_facebook_ad_product_activity",
        {
            "outreach_id": "outreach_id-1",
            "sort_field": "title",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/reporting/facebook-ads/outreach_id-1/ecommerce-product-activity",
        {"count": 10, "offset": 5, "sort_field": "title"},
        None,
        {"products": [{"id": "x1"}], "total_items": 1},
        {"products": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_survey_reports",
        {"count": 10, "offset": 5},
        "GET",
        "/reporting/surveys",
        {"count": 10, "offset": 5},
        None,
        {"surveys": [{"id": "x1"}], "total_items": 1},
        {"surveys": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_survey_report",
        {"survey_id": "survey_id-1"},
        "GET",
        "/reporting/surveys/survey_id-1",
        None,
        None,
        {"id": "x1"},
        {"report": {"id": "x1"}},
    ),
    (
        "list_survey_question_reports",
        {"survey_id": "survey_id-1"},
        "GET",
        "/reporting/surveys/survey_id-1/questions",
        None,
        None,
        {"questions": [{"id": "x1"}], "total_items": 1},
        {"questions": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_survey_question_report",
        {"survey_id": "survey_id-1", "question_id": "question_id-1"},
        "GET",
        "/reporting/surveys/survey_id-1/questions/question_id-1",
        None,
        None,
        {"id": "x1"},
        {"question": {"id": "x1"}},
    ),
    (
        "list_survey_question_answers",
        {
            "survey_id": "survey_id-1",
            "question_id": "question_id-1",
            "respondent_familiarity_is": "new",
        },
        "GET",
        "/reporting/surveys/survey_id-1/questions/question_id-1/answers",
        {"respondent_familiarity_is": "new"},
        None,
        {"answers": [{"id": "x1"}], "total_items": 1},
        {"answers": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_survey_responses",
        {
            "survey_id": "survey_id-1",
            "answered_question": 7,
            "chose_answer": "chose_answer-1",
            "respondent_familiarity_is": "new",
        },
        "GET",
        "/reporting/surveys/survey_id-1/responses",
        {
            "answered_question": 7,
            "chose_answer": "chose_answer-1",
            "respondent_familiarity_is": "new",
        },
        None,
        {"responses": [{"id": "x1"}], "total_items": 1},
        {"responses": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_survey_response",
        {"survey_id": "survey_id-1", "response_id": "response_id-1"},
        "GET",
        "/reporting/surveys/survey_id-1/responses/response_id-1",
        None,
        None,
        {"id": "x1"},
        {"response": {"id": "x1"}},
    ),
    (
        "list_landing_pages",
        {"count": 10, "sort_field": "created_at", "sort_dir": "ASC"},
        "GET",
        "/landing-pages",
        {"count": 10, "sort_field": "created_at", "sort_dir": "ASC"},
        None,
        {"landing_pages": [{"id": "x1"}], "total_items": 1},
        {"landing_pages": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_landing_page",
        {"page_id": "page_id-1"},
        "GET",
        "/landing-pages/page_id-1",
        None,
        None,
        {"id": "x1"},
        {"landing_page": {"id": "x1"}},
    ),
    (
        "create_landing_page",
        {
            "name": "name-1",
            "title": "title-1",
            "description": "description-1",
            "store_id": "store_id-1",
            "list_id": "list_id-1",
            "tracking": {"k": "v"},
            "type": "signup",
            "template_id": 7,
            "use_default_list": True,
        },
        "POST",
        "/landing-pages",
        {"use_default_list": "true"},
        {
            "name": "name-1",
            "title": "title-1",
            "description": "description-1",
            "store_id": "store_id-1",
            "list_id": "list_id-1",
            "tracking": {"k": "v"},
            "type": "signup",
            "template_id": 7,
        },
        {"id": "x1"},
        {"landing_page": {"id": "x1"}},
    ),
    (
        "update_landing_page",
        {
            "page_id": "page_id-1",
            "name": "name-1",
            "title": "title-1",
            "description": "description-1",
            "store_id": "store_id-1",
            "list_id": "list_id-1",
            "tracking": {"k": "v"},
        },
        "PATCH",
        "/landing-pages/page_id-1",
        None,
        {
            "name": "name-1",
            "title": "title-1",
            "description": "description-1",
            "store_id": "store_id-1",
            "list_id": "list_id-1",
            "tracking": {"k": "v"},
        },
        {"id": "x1"},
        {"landing_page": {"id": "x1"}},
    ),
    (
        "delete_landing_page",
        {"page_id": "page_id-1"},
        "DELETE",
        "/landing-pages/page_id-1",
        None,
        None,
        None,
        {"deleted": True, "page_id": "page_id-1"},
    ),
    (
        "publish_landing_page",
        {"page_id": "page_id-1"},
        "POST",
        "/landing-pages/page_id-1/actions/publish",
        None,
        {},
        None,
        {"published": True, "page_id": "page_id-1"},
    ),
    (
        "unpublish_landing_page",
        {"page_id": "page_id-1"},
        "POST",
        "/landing-pages/page_id-1/actions/unpublish",
        None,
        {},
        None,
        {"unpublished": True, "page_id": "page_id-1"},
    ),
    (
        "get_landing_page_content",
        {"page_id": "page_id-1"},
        "GET",
        "/landing-pages/page_id-1/content",
        None,
        None,
        {"id": "x1"},
        {"content": {"id": "x1"}},
    ),
    (
        "list_files",
        {
            "type": "image",
            "created_by": "created_by-1",
            "since_created_at": "since_created_at-1",
            "before_created_at": "before_created_at-1",
            "sort_field": "added_date",
            "sort_dir": "ASC",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/file-manager/files",
        {
            "count": 10,
            "offset": 5,
            "type": "image",
            "created_by": "created_by-1",
            "since_created_at": "since_created_at-1",
            "before_created_at": "before_created_at-1",
            "sort_field": "added_date",
            "sort_dir": "ASC",
        },
        None,
        {"files": [{"id": "x1"}], "total_items": 1},
        {"files": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_file",
        {"file_id": "file_id-1"},
        "GET",
        "/file-manager/files/file_id-1",
        None,
        None,
        {"id": "x1"},
        {"file": {"id": "x1"}},
    ),
    (
        "upload_file",
        {"name": "name-1", "file_data": "file_data-1", "folder_id": 7},
        "POST",
        "/file-manager/files",
        None,
        {"name": "name-1", "file_data": "file_data-1", "folder_id": 7},
        {"id": "x1"},
        {"file": {"id": "x1"}},
    ),
    (
        "update_file",
        {"file_id": "file_id-1", "name": "name-1", "folder_id": 7},
        "PATCH",
        "/file-manager/files/file_id-1",
        None,
        {"name": "name-1", "folder_id": 7},
        {"id": "x1"},
        {"file": {"id": "x1"}},
    ),
    (
        "delete_file",
        {"file_id": "file_id-1"},
        "DELETE",
        "/file-manager/files/file_id-1",
        None,
        None,
        None,
        {"deleted": True, "file_id": "file_id-1"},
    ),
    (
        "list_file_folders",
        {
            "created_by": "created_by-1",
            "since_created_at": "since_created_at-1",
            "before_created_at": "before_created_at-1",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/file-manager/folders",
        {
            "count": 10,
            "offset": 5,
            "created_by": "created_by-1",
            "since_created_at": "since_created_at-1",
            "before_created_at": "before_created_at-1",
        },
        None,
        {"folders": [{"id": "x1"}], "total_items": 1},
        {"folders": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_file_folder",
        {"folder_id": "folder_id-1"},
        "GET",
        "/file-manager/folders/folder_id-1",
        None,
        None,
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "create_file_folder",
        {"name": "name-1"},
        "POST",
        "/file-manager/folders",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "update_file_folder",
        {"folder_id": "folder_id-1", "name": "name-1"},
        "PATCH",
        "/file-manager/folders/folder_id-1",
        None,
        {"name": "name-1"},
        {"id": "x1"},
        {"folder": {"id": "x1"}},
    ),
    (
        "delete_file_folder",
        {"folder_id": "folder_id-1"},
        "DELETE",
        "/file-manager/folders/folder_id-1",
        None,
        None,
        None,
        {"deleted": True, "folder_id": "folder_id-1"},
    ),
    (
        "list_folder_files",
        {
            "folder_id": "folder_id-1",
            "type": "image",
            "created_by": "created_by-1",
            "since_created_at": "since_created_at-1",
            "before_created_at": "before_created_at-1",
            "sort_field": "added_date",
            "sort_dir": "ASC",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/file-manager/folders/folder_id-1/files",
        {
            "count": 10,
            "offset": 5,
            "type": "image",
            "created_by": "created_by-1",
            "since_created_at": "since_created_at-1",
            "before_created_at": "before_created_at-1",
            "sort_field": "added_date",
            "sort_dir": "ASC",
        },
        None,
        {"files": [{"id": "x1"}], "total_items": 1},
        {"files": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_all_orders",
        {
            "campaign_id": "campaign_id-1",
            "outreach_id": "outreach_id-1",
            "customer_id": "customer_id-1",
            "has_outreach": True,
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/ecommerce/orders",
        {
            "count": 10,
            "offset": 5,
            "campaign_id": "campaign_id-1",
            "outreach_id": "outreach_id-1",
            "customer_id": "customer_id-1",
            "has_outreach": "true",
        },
        None,
        {"orders": [{"id": "x1"}], "total_items": 1},
        {"orders": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "list_stores",
        {"count": 10, "offset": 5},
        "GET",
        "/ecommerce/stores",
        {"count": 10, "offset": 5},
        None,
        {"stores": [{"id": "x1"}], "total_items": 1},
        {"stores": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_store",
        {"store_id": "store_id-1"},
        "GET",
        "/ecommerce/stores/store_id-1",
        None,
        None,
        {"id": "x1"},
        {"store": {"id": "x1"}},
    ),
    (
        "create_store",
        {
            "id": "id-1",
            "list_id": "list_id-1",
            "name": "name-1",
            "currency_code": "currency_code-1",
            "platform": "platform-1",
            "domain": "domain-1",
            "is_syncing": True,
            "email_address": "email_address-1",
            "money_format": "money_format-1",
            "primary_locale": "primary_locale-1",
            "timezone": "timezone-1",
            "phone": "phone-1",
            "address": {"k": "v"},
        },
        "POST",
        "/ecommerce/stores",
        None,
        {
            "id": "id-1",
            "list_id": "list_id-1",
            "name": "name-1",
            "currency_code": "currency_code-1",
            "platform": "platform-1",
            "domain": "domain-1",
            "is_syncing": True,
            "email_address": "email_address-1",
            "money_format": "money_format-1",
            "primary_locale": "primary_locale-1",
            "timezone": "timezone-1",
            "phone": "phone-1",
            "address": {"k": "v"},
        },
        {"id": "x1"},
        {"store": {"id": "x1"}},
    ),
    (
        "update_store",
        {
            "store_id": "store_id-1",
            "name": "name-1",
            "currency_code": "currency_code-1",
            "platform": "platform-1",
            "domain": "domain-1",
            "is_syncing": True,
            "email_address": "email_address-1",
            "money_format": "money_format-1",
            "primary_locale": "primary_locale-1",
            "timezone": "timezone-1",
            "phone": "phone-1",
            "address": {"k": "v"},
        },
        "PATCH",
        "/ecommerce/stores/store_id-1",
        None,
        {
            "name": "name-1",
            "currency_code": "currency_code-1",
            "platform": "platform-1",
            "domain": "domain-1",
            "is_syncing": True,
            "email_address": "email_address-1",
            "money_format": "money_format-1",
            "primary_locale": "primary_locale-1",
            "timezone": "timezone-1",
            "phone": "phone-1",
            "address": {"k": "v"},
        },
        {"id": "x1"},
        {"store": {"id": "x1"}},
    ),
    (
        "delete_store",
        {"store_id": "store_id-1"},
        "DELETE",
        "/ecommerce/stores/store_id-1",
        None,
        None,
        None,
        {"deleted": True, "store_id": "store_id-1"},
    ),
    (
        "list_carts",
        {"store_id": "store_id-1", "count": 10, "offset": 5},
        "GET",
        "/ecommerce/stores/store_id-1/carts",
        {"count": 10, "offset": 5},
        None,
        {"carts": [{"id": "x1"}], "total_items": 1},
        {"carts": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_cart",
        {"store_id": "store_id-1", "cart_id": "cart_id-1"},
        "GET",
        "/ecommerce/stores/store_id-1/carts/cart_id-1",
        None,
        None,
        {"id": "x1"},
        {"cart": {"id": "x1"}},
    ),
    (
        "create_cart",
        {
            "store_id": "store_id-1",
            "id": "id-1",
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "checkout_url": "checkout_url-1",
            "tax_total": 9.5,
        },
        "POST",
        "/ecommerce/stores/store_id-1/carts",
        None,
        {
            "id": "id-1",
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "checkout_url": "checkout_url-1",
            "tax_total": 9.5,
        },
        {"id": "x1"},
        {"cart": {"id": "x1"}},
    ),
    (
        "update_cart",
        {
            "store_id": "store_id-1",
            "cart_id": "cart_id-1",
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "checkout_url": "checkout_url-1",
            "tax_total": 9.5,
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/carts/cart_id-1",
        None,
        {
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "checkout_url": "checkout_url-1",
            "tax_total": 9.5,
        },
        {"id": "x1"},
        {"cart": {"id": "x1"}},
    ),
    (
        "delete_cart",
        {"store_id": "store_id-1", "cart_id": "cart_id-1"},
        "DELETE",
        "/ecommerce/stores/store_id-1/carts/cart_id-1",
        None,
        None,
        None,
        {"deleted": True, "store_id": "store_id-1", "cart_id": "cart_id-1"},
    ),
    (
        "list_cart_lines",
        {"store_id": "store_id-1", "cart_id": "cart_id-1", "count": 10, "offset": 5},
        "GET",
        "/ecommerce/stores/store_id-1/carts/cart_id-1/lines",
        {"count": 10, "offset": 5},
        None,
        {"lines": [{"id": "x1"}], "total_items": 1},
        {"lines": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_cart_line",
        {"store_id": "store_id-1", "cart_id": "cart_id-1", "line_id": "line_id-1"},
        "GET",
        "/ecommerce/stores/store_id-1/carts/cart_id-1/lines/line_id-1",
        None,
        None,
        {"id": "x1"},
        {"line": {"id": "x1"}},
    ),
    (
        "add_cart_line",
        {
            "store_id": "store_id-1",
            "cart_id": "cart_id-1",
            "id": "id-1",
            "product_id": "product_id-1",
            "product_variant_id": "product_variant_id-1",
            "quantity": 7,
            "price": 9.5,
        },
        "POST",
        "/ecommerce/stores/store_id-1/carts/cart_id-1/lines",
        None,
        {
            "id": "id-1",
            "product_id": "product_id-1",
            "product_variant_id": "product_variant_id-1",
            "quantity": 7,
            "price": 9.5,
        },
        {"id": "x1"},
        {"line": {"id": "x1"}},
    ),
    (
        "update_cart_line",
        {
            "store_id": "store_id-1",
            "cart_id": "cart_id-1",
            "line_id": "line_id-1",
            "product_id": "product_id-1",
            "product_variant_id": "product_variant_id-1",
            "quantity": 7,
            "price": 9.5,
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/carts/cart_id-1/lines/line_id-1",
        None,
        {
            "product_id": "product_id-1",
            "product_variant_id": "product_variant_id-1",
            "quantity": 7,
            "price": 9.5,
        },
        {"id": "x1"},
        {"line": {"id": "x1"}},
    ),
    (
        "delete_cart_line",
        {"store_id": "store_id-1", "cart_id": "cart_id-1", "line_id": "line_id-1"},
        "DELETE",
        "/ecommerce/stores/store_id-1/carts/cart_id-1/lines/line_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "store_id": "store_id-1",
            "cart_id": "cart_id-1",
            "line_id": "line_id-1",
        },
    ),
    (
        "list_customers",
        {
            "store_id": "store_id-1",
            "email_address": "email_address-1",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/ecommerce/stores/store_id-1/customers",
        {"count": 10, "offset": 5, "email_address": "email_address-1"},
        None,
        {"customers": [{"id": "x1"}], "total_items": 1},
        {"customers": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_customer",
        {"store_id": "store_id-1", "customer_id": "customer_id-1"},
        "GET",
        "/ecommerce/stores/store_id-1/customers/customer_id-1",
        None,
        None,
        {"id": "x1"},
        {"customer": {"id": "x1"}},
    ),
    (
        "create_customer",
        {
            "store_id": "store_id-1",
            "id": "id-1",
            "email_address": "email_address-1",
            "opt_in_status": True,
            "company": "company-1",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "address": {"k": "v"},
            "sms_phone_number": "sms_phone_number-1",
        },
        "POST",
        "/ecommerce/stores/store_id-1/customers",
        None,
        {
            "id": "id-1",
            "email_address": "email_address-1",
            "opt_in_status": True,
            "company": "company-1",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "address": {"k": "v"},
            "sms_phone_number": "sms_phone_number-1",
        },
        {"id": "x1"},
        {"customer": {"id": "x1"}},
    ),
    (
        "upsert_customer",
        {
            "store_id": "store_id-1",
            "customer_id": "customer_id-1",
            "id": "id-1",
            "email_address": "email_address-1",
            "opt_in_status": True,
            "company": "company-1",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "address": {"k": "v"},
            "sms_phone_number": "sms_phone_number-1",
        },
        "PUT",
        "/ecommerce/stores/store_id-1/customers/customer_id-1",
        None,
        {
            "id": "id-1",
            "email_address": "email_address-1",
            "opt_in_status": True,
            "company": "company-1",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "address": {"k": "v"},
            "sms_phone_number": "sms_phone_number-1",
        },
        {"id": "x1"},
        {"customer": {"id": "x1"}},
    ),
    (
        "update_customer",
        {
            "store_id": "store_id-1",
            "customer_id": "customer_id-1",
            "opt_in_status": True,
            "company": "company-1",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "address": {"k": "v"},
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/customers/customer_id-1",
        None,
        {
            "opt_in_status": True,
            "company": "company-1",
            "first_name": "first_name-1",
            "last_name": "last_name-1",
            "address": {"k": "v"},
        },
        {"id": "x1"},
        {"customer": {"id": "x1"}},
    ),
    (
        "delete_customer",
        {"store_id": "store_id-1", "customer_id": "customer_id-1"},
        "DELETE",
        "/ecommerce/stores/store_id-1/customers/customer_id-1",
        None,
        None,
        None,
        {"deleted": True, "store_id": "store_id-1", "customer_id": "customer_id-1"},
    ),
    (
        "list_orders",
        {
            "store_id": "store_id-1",
            "campaign_id": "campaign_id-1",
            "outreach_id": "outreach_id-1",
            "customer_id": "customer_id-1",
            "has_outreach": True,
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/ecommerce/stores/store_id-1/orders",
        {
            "count": 10,
            "offset": 5,
            "customer_id": "customer_id-1",
            "has_outreach": "true",
            "campaign_id": "campaign_id-1",
            "outreach_id": "outreach_id-1",
        },
        None,
        {"orders": [{"id": "x1"}], "total_items": 1},
        {"orders": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_order",
        {"store_id": "store_id-1", "order_id": "order_id-1"},
        "GET",
        "/ecommerce/stores/store_id-1/orders/order_id-1",
        None,
        None,
        {"id": "x1"},
        {"order": {"id": "x1"}},
    ),
    (
        "create_order",
        {
            "store_id": "store_id-1",
            "id": "id-1",
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "cart_id": "cart_id-1",
            "landing_site": "landing_site-1",
            "order_url": "order_url-1",
            "financial_status": "financial_status-1",
            "fulfillment_status": "fulfillment_status-1",
            "discount_total": 9.5,
            "tax_total": 9.5,
            "shipping_total": 9.5,
            "tracking_code": "prec",
            "processed_at_foreign": "processed_at_foreign-1",
            "cancelled_at_foreign": "cancelled_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
            "shipping_address": {"k": "v"},
            "billing_address": {"k": "v"},
            "promos": [{"k": "v"}],
            "outreach": {"k": "v"},
            "tracking_number": "tracking_number-1",
            "tracking_carrier": "tracking_carrier-1",
            "tracking_url": "tracking_url-1",
        },
        "POST",
        "/ecommerce/stores/store_id-1/orders",
        None,
        {
            "id": "id-1",
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "cart_id": "cart_id-1",
            "landing_site": "landing_site-1",
            "order_url": "order_url-1",
            "financial_status": "financial_status-1",
            "fulfillment_status": "fulfillment_status-1",
            "discount_total": 9.5,
            "tax_total": 9.5,
            "shipping_total": 9.5,
            "tracking_code": "prec",
            "processed_at_foreign": "processed_at_foreign-1",
            "cancelled_at_foreign": "cancelled_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
            "shipping_address": {"k": "v"},
            "billing_address": {"k": "v"},
            "promos": [{"k": "v"}],
            "outreach": {"k": "v"},
            "tracking_number": "tracking_number-1",
            "tracking_carrier": "tracking_carrier-1",
            "tracking_url": "tracking_url-1",
        },
        {"id": "x1"},
        {"order": {"id": "x1"}},
    ),
    (
        "upsert_order",
        {
            "store_id": "store_id-1",
            "order_id": "order_id-1",
            "id": "id-1",
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "cart_id": "cart_id-1",
            "landing_site": "landing_site-1",
            "order_url": "order_url-1",
            "financial_status": "financial_status-1",
            "fulfillment_status": "fulfillment_status-1",
            "discount_total": 9.5,
            "tax_total": 9.5,
            "shipping_total": 9.5,
            "tracking_code": "prec",
            "processed_at_foreign": "processed_at_foreign-1",
            "cancelled_at_foreign": "cancelled_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
            "shipping_address": {"k": "v"},
            "billing_address": {"k": "v"},
            "promos": [{"k": "v"}],
            "outreach": {"k": "v"},
            "tracking_number": "tracking_number-1",
            "tracking_carrier": "tracking_carrier-1",
            "tracking_url": "tracking_url-1",
        },
        "PUT",
        "/ecommerce/stores/store_id-1/orders/order_id-1",
        None,
        {
            "id": "id-1",
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "cart_id": "cart_id-1",
            "landing_site": "landing_site-1",
            "order_url": "order_url-1",
            "financial_status": "financial_status-1",
            "fulfillment_status": "fulfillment_status-1",
            "discount_total": 9.5,
            "tax_total": 9.5,
            "shipping_total": 9.5,
            "tracking_code": "prec",
            "processed_at_foreign": "processed_at_foreign-1",
            "cancelled_at_foreign": "cancelled_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
            "shipping_address": {"k": "v"},
            "billing_address": {"k": "v"},
            "promos": [{"k": "v"}],
            "outreach": {"k": "v"},
            "tracking_number": "tracking_number-1",
            "tracking_carrier": "tracking_carrier-1",
            "tracking_url": "tracking_url-1",
        },
        {"id": "x1"},
        {"order": {"id": "x1"}},
    ),
    (
        "update_order",
        {
            "store_id": "store_id-1",
            "order_id": "order_id-1",
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "cart_id": "cart_id-1",
            "landing_site": "landing_site-1",
            "order_url": "order_url-1",
            "financial_status": "financial_status-1",
            "fulfillment_status": "fulfillment_status-1",
            "discount_total": 9.5,
            "tax_total": 9.5,
            "shipping_total": 9.5,
            "tracking_code": "prec",
            "processed_at_foreign": "processed_at_foreign-1",
            "cancelled_at_foreign": "cancelled_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
            "shipping_address": {"k": "v"},
            "billing_address": {"k": "v"},
            "promos": [{"k": "v"}],
            "outreach": {"k": "v"},
            "tracking_number": "tracking_number-1",
            "tracking_carrier": "tracking_carrier-1",
            "tracking_url": "tracking_url-1",
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/orders/order_id-1",
        None,
        {
            "customer": {"k": "v"},
            "currency_code": "currency_code-1",
            "order_total": 9.5,
            "lines": [{"k": "v"}],
            "campaign_id": "campaign_id-1",
            "cart_id": "cart_id-1",
            "landing_site": "landing_site-1",
            "order_url": "order_url-1",
            "financial_status": "financial_status-1",
            "fulfillment_status": "fulfillment_status-1",
            "discount_total": 9.5,
            "tax_total": 9.5,
            "shipping_total": 9.5,
            "tracking_code": "prec",
            "processed_at_foreign": "processed_at_foreign-1",
            "cancelled_at_foreign": "cancelled_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
            "shipping_address": {"k": "v"},
            "billing_address": {"k": "v"},
            "promos": [{"k": "v"}],
            "outreach": {"k": "v"},
            "tracking_number": "tracking_number-1",
            "tracking_carrier": "tracking_carrier-1",
            "tracking_url": "tracking_url-1",
        },
        {"id": "x1"},
        {"order": {"id": "x1"}},
    ),
    (
        "delete_order",
        {"store_id": "store_id-1", "order_id": "order_id-1"},
        "DELETE",
        "/ecommerce/stores/store_id-1/orders/order_id-1",
        None,
        None,
        None,
        {"deleted": True, "store_id": "store_id-1", "order_id": "order_id-1"},
    ),
    (
        "list_order_lines",
        {"store_id": "store_id-1", "order_id": "order_id-1", "count": 10, "offset": 5},
        "GET",
        "/ecommerce/stores/store_id-1/orders/order_id-1/lines",
        {"count": 10, "offset": 5},
        None,
        {"lines": [{"id": "x1"}], "total_items": 1},
        {"lines": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_order_line",
        {"store_id": "store_id-1", "order_id": "order_id-1", "line_id": "line_id-1"},
        "GET",
        "/ecommerce/stores/store_id-1/orders/order_id-1/lines/line_id-1",
        None,
        None,
        {"id": "x1"},
        {"line": {"id": "x1"}},
    ),
    (
        "add_order_line",
        {
            "store_id": "store_id-1",
            "order_id": "order_id-1",
            "id": "id-1",
            "product_id": "product_id-1",
            "product_variant_id": "product_variant_id-1",
            "quantity": 7,
            "price": 9.5,
            "discount": 9.5,
            "product": {"k": "v"},
        },
        "POST",
        "/ecommerce/stores/store_id-1/orders/order_id-1/lines",
        None,
        {
            "id": "id-1",
            "discount": 9.5,
            "product_id": "product_id-1",
            "product_variant_id": "product_variant_id-1",
            "quantity": 7,
            "price": 9.5,
            "product": {"k": "v"},
        },
        {"id": "x1"},
        {"line": {"id": "x1"}},
    ),
    (
        "update_order_line",
        {
            "store_id": "store_id-1",
            "order_id": "order_id-1",
            "line_id": "line_id-1",
            "product_id": "product_id-1",
            "product_variant_id": "product_variant_id-1",
            "quantity": 7,
            "price": 9.5,
            "discount": 9.5,
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/orders/order_id-1/lines/line_id-1",
        None,
        {
            "product_id": "product_id-1",
            "product_variant_id": "product_variant_id-1",
            "quantity": 7,
            "price": 9.5,
            "discount": 9.5,
        },
        {"id": "x1"},
        {"line": {"id": "x1"}},
    ),
    (
        "delete_order_line",
        {"store_id": "store_id-1", "order_id": "order_id-1", "line_id": "line_id-1"},
        "DELETE",
        "/ecommerce/stores/store_id-1/orders/order_id-1/lines/line_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "store_id": "store_id-1",
            "order_id": "order_id-1",
            "line_id": "line_id-1",
        },
    ),
    (
        "list_products",
        {"store_id": "store_id-1", "count": 10, "offset": 5},
        "GET",
        "/ecommerce/stores/store_id-1/products",
        {"count": 10, "offset": 5},
        None,
        {"products": [{"id": "x1"}], "total_items": 1},
        {"products": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_product",
        {"store_id": "store_id-1", "product_id": "product_id-1"},
        "GET",
        "/ecommerce/stores/store_id-1/products/product_id-1",
        None,
        None,
        {"id": "x1"},
        {"product": {"id": "x1"}},
    ),
    (
        "create_product",
        {
            "store_id": "store_id-1",
            "id": "id-1",
            "title": "title-1",
            "variants": [{"k": "v"}],
            "handle": "handle-1",
            "url": "url-1",
            "description": "description-1",
            "type": "type-1",
            "vendor": "vendor-1",
            "image_url": "image_url-1",
            "images": [{"k": "v"}],
            "published_at_foreign": "published_at_foreign-1",
        },
        "POST",
        "/ecommerce/stores/store_id-1/products",
        None,
        {
            "id": "id-1",
            "title": "title-1",
            "variants": [{"k": "v"}],
            "handle": "handle-1",
            "url": "url-1",
            "description": "description-1",
            "type": "type-1",
            "vendor": "vendor-1",
            "image_url": "image_url-1",
            "images": [{"k": "v"}],
            "published_at_foreign": "published_at_foreign-1",
        },
        {"id": "x1"},
        {"product": {"id": "x1"}},
    ),
    (
        "upsert_product",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "id": "id-1",
            "title": "title-1",
            "variants": [{"k": "v"}],
            "handle": "handle-1",
            "url": "url-1",
            "description": "description-1",
            "type": "type-1",
            "vendor": "vendor-1",
            "image_url": "image_url-1",
            "images": [{"k": "v"}],
            "published_at_foreign": "published_at_foreign-1",
        },
        "PUT",
        "/ecommerce/stores/store_id-1/products/product_id-1",
        None,
        {
            "id": "id-1",
            "title": "title-1",
            "variants": [{"k": "v"}],
            "handle": "handle-1",
            "url": "url-1",
            "description": "description-1",
            "type": "type-1",
            "vendor": "vendor-1",
            "image_url": "image_url-1",
            "images": [{"k": "v"}],
            "published_at_foreign": "published_at_foreign-1",
        },
        {"id": "x1"},
        {"product": {"id": "x1"}},
    ),
    (
        "update_product",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "title": "title-1",
            "variants": [{"k": "v"}],
            "handle": "handle-1",
            "url": "url-1",
            "description": "description-1",
            "type": "type-1",
            "vendor": "vendor-1",
            "image_url": "image_url-1",
            "images": [{"k": "v"}],
            "published_at_foreign": "published_at_foreign-1",
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/products/product_id-1",
        None,
        {
            "title": "title-1",
            "variants": [{"k": "v"}],
            "handle": "handle-1",
            "url": "url-1",
            "description": "description-1",
            "type": "type-1",
            "vendor": "vendor-1",
            "image_url": "image_url-1",
            "images": [{"k": "v"}],
            "published_at_foreign": "published_at_foreign-1",
        },
        {"id": "x1"},
        {"product": {"id": "x1"}},
    ),
    (
        "delete_product",
        {"store_id": "store_id-1", "product_id": "product_id-1"},
        "DELETE",
        "/ecommerce/stores/store_id-1/products/product_id-1",
        None,
        None,
        None,
        {"deleted": True, "store_id": "store_id-1", "product_id": "product_id-1"},
    ),
    (
        "list_product_variants",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/ecommerce/stores/store_id-1/products/product_id-1/variants",
        {"count": 10, "offset": 5},
        None,
        {"variants": [{"id": "x1"}], "total_items": 1},
        {"variants": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_product_variant",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "variant_id": "variant_id-1",
        },
        "GET",
        "/ecommerce/stores/store_id-1/products/product_id-1/variants/variant_id-1",
        None,
        None,
        {"id": "x1"},
        {"variant": {"id": "x1"}},
    ),
    (
        "create_product_variant",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "id": "id-1",
            "title": "title-1",
            "url": "url-1",
            "sku": "sku-1",
            "price": 9.5,
            "inventory_quantity": 7,
            "image_url": "image_url-1",
            "backorders": "backorders-1",
            "visibility": "visibility-1",
        },
        "POST",
        "/ecommerce/stores/store_id-1/products/product_id-1/variants",
        None,
        {
            "id": "id-1",
            "title": "title-1",
            "url": "url-1",
            "sku": "sku-1",
            "price": 9.5,
            "inventory_quantity": 7,
            "image_url": "image_url-1",
            "backorders": "backorders-1",
            "visibility": "visibility-1",
        },
        {"id": "x1"},
        {"variant": {"id": "x1"}},
    ),
    (
        "upsert_product_variant",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "variant_id": "variant_id-1",
            "id": "id-1",
            "title": "title-1",
            "url": "url-1",
            "sku": "sku-1",
            "price": 9.5,
            "inventory_quantity": 7,
            "image_url": "image_url-1",
            "backorders": "backorders-1",
            "visibility": "visibility-1",
        },
        "PUT",
        "/ecommerce/stores/store_id-1/products/product_id-1/variants/variant_id-1",
        None,
        {
            "id": "id-1",
            "title": "title-1",
            "url": "url-1",
            "sku": "sku-1",
            "price": 9.5,
            "inventory_quantity": 7,
            "image_url": "image_url-1",
            "backorders": "backorders-1",
            "visibility": "visibility-1",
        },
        {"id": "x1"},
        {"variant": {"id": "x1"}},
    ),
    (
        "update_product_variant",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "variant_id": "variant_id-1",
            "title": "title-1",
            "url": "url-1",
            "sku": "sku-1",
            "price": 9.5,
            "inventory_quantity": 7,
            "image_url": "image_url-1",
            "backorders": "backorders-1",
            "visibility": "visibility-1",
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/products/product_id-1/variants/variant_id-1",
        None,
        {
            "title": "title-1",
            "url": "url-1",
            "sku": "sku-1",
            "price": 9.5,
            "inventory_quantity": 7,
            "image_url": "image_url-1",
            "backorders": "backorders-1",
            "visibility": "visibility-1",
        },
        {"id": "x1"},
        {"variant": {"id": "x1"}},
    ),
    (
        "delete_product_variant",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "variant_id": "variant_id-1",
        },
        "DELETE",
        "/ecommerce/stores/store_id-1/products/product_id-1/variants/variant_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "variant_id": "variant_id-1",
        },
    ),
    (
        "list_product_images",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/ecommerce/stores/store_id-1/products/product_id-1/images",
        {"count": 10, "offset": 5},
        None,
        {"images": [{"id": "x1"}], "total_items": 1},
        {"images": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_product_image",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "image_id": "image_id-1",
        },
        "GET",
        "/ecommerce/stores/store_id-1/products/product_id-1/images/image_id-1",
        None,
        None,
        {"id": "x1"},
        {"image": {"id": "x1"}},
    ),
    (
        "add_product_image",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "id": "id-1",
            "url": "url-1",
            "variant_ids": ["x"],
        },
        "POST",
        "/ecommerce/stores/store_id-1/products/product_id-1/images",
        None,
        {"id": "id-1", "url": "url-1", "variant_ids": ["x"]},
        {"id": "x1"},
        {"image": {"id": "x1"}},
    ),
    (
        "update_product_image",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "image_id": "image_id-1",
            "url": "url-1",
            "variant_ids": ["x"],
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/products/product_id-1/images/image_id-1",
        None,
        {"url": "url-1", "variant_ids": ["x"]},
        {"id": "x1"},
        {"image": {"id": "x1"}},
    ),
    (
        "delete_product_image",
        {
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "image_id": "image_id-1",
        },
        "DELETE",
        "/ecommerce/stores/store_id-1/products/product_id-1/images/image_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "store_id": "store_id-1",
            "product_id": "product_id-1",
            "image_id": "image_id-1",
        },
    ),
    (
        "list_promo_rules",
        {"store_id": "store_id-1", "count": 10, "offset": 5},
        "GET",
        "/ecommerce/stores/store_id-1/promo-rules",
        {"count": 10, "offset": 5},
        None,
        {"promo_rules": [{"id": "x1"}], "total_items": 1},
        {"promo_rules": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_promo_rule",
        {"store_id": "store_id-1", "promo_rule_id": "promo_rule_id-1"},
        "GET",
        "/ecommerce/stores/store_id-1/promo-rules/promo_rule_id-1",
        None,
        None,
        {"id": "x1"},
        {"promo_rule": {"id": "x1"}},
    ),
    (
        "create_promo_rule",
        {
            "store_id": "store_id-1",
            "id": "id-1",
            "description": "description-1",
            "amount": 9.5,
            "type": "fixed",
            "target": "per_item",
            "title": "title-1",
            "starts_at": "starts_at-1",
            "ends_at": "ends_at-1",
            "enabled": True,
            "created_at_foreign": "created_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
        },
        "POST",
        "/ecommerce/stores/store_id-1/promo-rules",
        None,
        {
            "id": "id-1",
            "description": "description-1",
            "amount": 9.5,
            "type": "fixed",
            "target": "per_item",
            "title": "title-1",
            "starts_at": "starts_at-1",
            "ends_at": "ends_at-1",
            "enabled": True,
            "created_at_foreign": "created_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
        },
        {"id": "x1"},
        {"promo_rule": {"id": "x1"}},
    ),
    (
        "update_promo_rule",
        {
            "store_id": "store_id-1",
            "promo_rule_id": "promo_rule_id-1",
            "description": "description-1",
            "amount": 9.5,
            "type": "fixed",
            "target": "per_item",
            "title": "title-1",
            "starts_at": "starts_at-1",
            "ends_at": "ends_at-1",
            "enabled": True,
            "created_at_foreign": "created_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/promo-rules/promo_rule_id-1",
        None,
        {
            "description": "description-1",
            "amount": 9.5,
            "type": "fixed",
            "target": "per_item",
            "title": "title-1",
            "starts_at": "starts_at-1",
            "ends_at": "ends_at-1",
            "enabled": True,
            "created_at_foreign": "created_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
        },
        {"id": "x1"},
        {"promo_rule": {"id": "x1"}},
    ),
    (
        "delete_promo_rule",
        {"store_id": "store_id-1", "promo_rule_id": "promo_rule_id-1"},
        "DELETE",
        "/ecommerce/stores/store_id-1/promo-rules/promo_rule_id-1",
        None,
        None,
        None,
        {"deleted": True, "store_id": "store_id-1", "promo_rule_id": "promo_rule_id-1"},
    ),
    (
        "list_promo_codes",
        {
            "store_id": "store_id-1",
            "promo_rule_id": "promo_rule_id-1",
            "count": 10,
            "offset": 5,
        },
        "GET",
        "/ecommerce/stores/store_id-1/promo-rules/promo_rule_id-1/promo-codes",
        {"count": 10, "offset": 5},
        None,
        {"promo_codes": [{"id": "x1"}], "total_items": 1},
        {"promo_codes": [{"id": "x1"}], "total_items": 1},
    ),
    (
        "get_promo_code",
        {
            "store_id": "store_id-1",
            "promo_rule_id": "promo_rule_id-1",
            "promo_code_id": "promo_code_id-1",
        },
        "GET",
        "/ecommerce/stores/store_id-1/promo-rules/promo_rule_id-1/promo-codes/promo_code_id-1",
        None,
        None,
        {"id": "x1"},
        {"promo_code": {"id": "x1"}},
    ),
    (
        "create_promo_code",
        {
            "store_id": "store_id-1",
            "promo_rule_id": "promo_rule_id-1",
            "id": "id-1",
            "code": "code-1",
            "redemption_url": "redemption_url-1",
            "usage_count": 7,
            "enabled": True,
            "created_at_foreign": "created_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
        },
        "POST",
        "/ecommerce/stores/store_id-1/promo-rules/promo_rule_id-1/promo-codes",
        None,
        {
            "id": "id-1",
            "code": "code-1",
            "redemption_url": "redemption_url-1",
            "usage_count": 7,
            "enabled": True,
            "created_at_foreign": "created_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
        },
        {"id": "x1"},
        {"promo_code": {"id": "x1"}},
    ),
    (
        "update_promo_code",
        {
            "store_id": "store_id-1",
            "promo_rule_id": "promo_rule_id-1",
            "promo_code_id": "promo_code_id-1",
            "code": "code-1",
            "redemption_url": "redemption_url-1",
            "usage_count": 7,
            "enabled": True,
            "created_at_foreign": "created_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
        },
        "PATCH",
        "/ecommerce/stores/store_id-1/promo-rules/promo_rule_id-1/promo-codes/promo_code_id-1",
        None,
        {
            "code": "code-1",
            "redemption_url": "redemption_url-1",
            "usage_count": 7,
            "enabled": True,
            "created_at_foreign": "created_at_foreign-1",
            "updated_at_foreign": "updated_at_foreign-1",
        },
        {"id": "x1"},
        {"promo_code": {"id": "x1"}},
    ),
    (
        "delete_promo_code",
        {
            "store_id": "store_id-1",
            "promo_rule_id": "promo_rule_id-1",
            "promo_code_id": "promo_code_id-1",
        },
        "DELETE",
        "/ecommerce/stores/store_id-1/promo-rules/promo_rule_id-1/promo-codes/promo_code_id-1",
        None,
        None,
        None,
        {
            "deleted": True,
            "store_id": "store_id-1",
            "promo_rule_id": "promo_rule_id-1",
            "promo_code_id": "promo_code_id-1",
        },
    ),
]


class TestRoutes:
    @pytest.mark.parametrize(
        "cap,params,method,path,query,body,response,expected",
        ROUTE_CASES,
        ids=[case[0] for case in ROUTE_CASES],
    )
    def test_route(self, cap, params, method, path, query, body, response, expected):
        reply = (
            FakeResponse(204, content=b"")
            if response is None
            else FakeResponse(200, json_body=response)
        )
        adapter, session = _adapter([reply])
        result = adapter.execute(f"mailchimp.{cap}", params, CREDS)

        args, kwargs = session.request.call_args
        assert args[0] == method
        assert args[1] == BASE + path
        assert kwargs["params"] == query
        assert kwargs["json"] == body
        assert result == expected

    def test_every_extended_capability_has_a_route_case(self):
        covered = {f"mailchimp.{case[0]}" for case in ROUTE_CASES}
        assert covered == set(ROUTES)

    def test_every_capability_is_executable(self):
        adapter = MailchimpAdapter()
        for cap in CAPABILITIES:
            cap_id = cap["capability_id"]
            try:
                adapter.execute(cap_id, {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message, cap_id

    def test_path_params_are_escaped(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"id": "x"})])
        adapter.execute(
            "mailchimp.get_interest_category",
            {"list_id": "L1/../x", "interest_category_id": "a?b#c"},
            CREDS,
        )
        assert session.request.call_args[0][1] == (
            BASE + "/lists/L1%2F..%2Fx/interest-categories/a%3Fb%23c"
        )

    def test_dot_segment_is_rejected(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.get_store", {"store_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_existing_handlers_escape_ids(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"id": "x"})])
        adapter.execute("mailchimp.get_campaign", {"campaign_id": "c/1"}, CREDS)
        assert session.request.call_args[0][1] == BASE + "/campaigns/c%2F1"

    def test_missing_path_param_raises_bad_request(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.list_interests", {"list_id": "L1"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "interest_category_id" in exc.value.message
        session.request.assert_not_called()

    def test_missing_body_field_raises_bad_request(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mailchimp.create_store", {"id": "s1", "list_id": "L1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "name" in exc.value.message
        session.request.assert_not_called()

    def test_unlisted_params_are_not_forwarded(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"id": 1})])
        adapter.execute(
            "mailchimp.create_campaign_folder",
            {"name": "Q3", "type": "rss", "list_id": "L1"},
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {"name": "Q3"}

    def test_defaults_pagination(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"stores": [], "total_items": 0})]
        )
        result = adapter.execute("mailchimp.list_stores", {}, CREDS)
        assert session.request.call_args.kwargs["params"] == {
            "count": 25,
            "offset": 0,
        }
        assert result == {"stores": [], "total_items": 0}

    def test_upstream_error_maps_through(self):
        adapter, _ = _adapter([FakeResponse(404, json_body={"title": "Not Found"})])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.get_store", {"store_id": "s1"}, CREDS)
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

    def test_writes_are_not_annotated_read(self):
        for cap_id, route in ROUTES.items():
            cap = next(c for c in CAPABILITIES if c["capability_id"] == cap_id)
            is_write = route.method != "GET"
            assert (cap["effect"] != "read") == is_write, cap_id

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


class TestLegacyFilters:
    def _call(self, cap, params, body=None):
        adapter, session = _adapter(
            [FakeResponse(200, json_body=body if body is not None else {})]
        )
        result = adapter.execute(f"mailchimp.{cap}", params, CREDS)
        return result, session.request.call_args

    def test_list_audiences_forwards_filters_and_keeps_projection(self):
        _, call = self._call(
            "list_audiences",
            {
                "since_date_created": "2026-01-01T00:00:00Z",
                "email": "a@b.com",
                "sort_field": "date_created",
                "sort_dir": "DESC",
                "has_ecommerce_store": False,
                "include_total_contacts": True,
            },
            {"lists": [], "total_items": 0},
        )
        query = call.kwargs["params"]
        assert query["since_date_created"] == "2026-01-01T00:00:00Z"
        assert query["email"] == "a@b.com"
        assert query["sort_dir"] == "DESC"
        assert query["has_ecommerce_store"] == "false"
        assert query["include_total_contacts"] == "true"
        assert query["fields"].startswith("lists.id,")

    def test_get_audience_include_total_contacts(self):
        _, call = self._call(
            "get_audience", {"list_id": "L1", "include_total_contacts": True}
        )
        assert call[0][1] == BASE + "/lists/L1"
        assert call.kwargs["params"] == {"include_total_contacts": "true"}

    def test_get_audience_without_filters_sends_no_query(self):
        _, call = self._call("get_audience", {"list_id": "L1"})
        assert call.kwargs["params"] is None

    def test_list_members_forwards_filters(self):
        result, call = self._call(
            "list_members",
            {
                "list_id": "L1",
                "status": "subscribed",
                "vip_only": True,
                "interest_category_id": "IC1",
                "interest_ids": "i1,i2",
                "interest_match": "any",
                "since_last_changed": "2026-02-01T00:00:00Z",
                "sort_field": "last_changed",
                "sort_dir": "ASC",
                "ignored": "x",
            },
            {"members": [{"id": "m1"}], "total_items": 1},
        )
        assert call.kwargs["params"] == {
            "count": 25,
            "offset": 0,
            "status": "subscribed",
            "vip_only": "true",
            "interest_category_id": "IC1",
            "interest_ids": "i1,i2",
            "interest_match": "any",
            "since_last_changed": "2026-02-01T00:00:00Z",
            "sort_field": "last_changed",
            "sort_dir": "ASC",
        }
        assert result == {"members": [{"id": "m1"}], "total_items": 1}

    def test_add_or_update_member_skip_merge_validation(self):
        _, call = self._call(
            "add_or_update_member",
            {"list_id": "L1", "email": "a@b.com", "skip_merge_validation": True},
            {"id": "h1"},
        )
        assert call[0][0] == "PUT"
        assert call.kwargs["params"] == {"skip_merge_validation": "true"}
        assert call.kwargs["json"]["email_address"] == "a@b.com"

    def test_list_campaigns_forwards_filters(self):
        _, call = self._call(
            "list_campaigns",
            {
                "type": "rss",
                "since_send_time": "2026-03-01T00:00:00Z",
                "folder_id": "F1",
                "member_id": "U1",
                "sort_field": "send_time",
            },
            {"campaigns": [], "total_items": 0},
        )
        assert call.kwargs["params"] == {
            "count": 25,
            "offset": 0,
            "type": "rss",
            "since_send_time": "2026-03-01T00:00:00Z",
            "folder_id": "F1",
            "member_id": "U1",
            "sort_field": "send_time",
        }

    def test_list_templates_forwards_filters(self):
        _, call = self._call(
            "list_templates",
            {
                "type": "user",
                "folder_id": "TF1",
                "created_by": "ada",
                "sort_dir": "ASC",
            },
            {"templates": [], "total_items": 0},
        )
        assert call.kwargs["params"] == {
            "count": 25,
            "offset": 0,
            "type": "user",
            "created_by": "ada",
            "folder_id": "TF1",
            "sort_dir": "ASC",
        }

    def test_segment_include_flags(self):
        _, call = self._call(
            "list_segments",
            {
                "list_id": "L1",
                "since_updated_at": "2026-01-01T00:00:00Z",
                "include_cleaned": True,
            },
            {"segments": [], "total_items": 0},
        )
        assert call.kwargs["params"] == {
            "count": 25,
            "offset": 0,
            "since_updated_at": "2026-01-01T00:00:00Z",
            "include_cleaned": "true",
        }

        _, call = self._call(
            "get_segment",
            {"list_id": "L1", "segment_id": "S1", "include_unsubscribed": True},
        )
        assert call[0][1] == BASE + "/lists/L1/segments/S1"
        assert call.kwargs["params"] == {"include_unsubscribed": "true"}

        _, call = self._call(
            "list_segment_members",
            {"list_id": "L1", "segment_id": "S1", "include_transactional": False},
            {"members": [], "total_items": 0},
        )
        assert call.kwargs["params"] == {
            "count": 25,
            "offset": 0,
            "include_transactional": "false",
        }

    def test_list_automations_status_filter(self):
        _, call = self._call(
            "list_automations",
            {"status": "sending", "since_start_time": "2026-01-01T00:00:00Z"},
            {"automations": [], "total_items": 0},
        )
        assert call.kwargs["params"] == {
            "count": 25,
            "offset": 0,
            "since_start_time": "2026-01-01T00:00:00Z",
            "status": "sending",
        }

    def test_list_member_tags_paging(self):
        result, call = self._call(
            "list_member_tags",
            {"list_id": "L1", "email": "a@b.com", "count": 50, "offset": 50},
            {"tags": [{"id": 1, "name": "vip"}], "total_items": 51},
        )
        assert call.kwargs["params"] == {"count": 50, "offset": 50}
        assert result == {"tags": [{"id": 1, "name": "vip"}], "total_items": 51}

    def test_list_reports_send_time_window(self):
        _, call = self._call(
            "list_reports",
            {"before_send_time": "2026-06-01T00:00:00Z"},
            {"reports": [], "total_items": 0},
        )
        assert call.kwargs["params"] == {
            "count": 25,
            "offset": 0,
            "before_send_time": "2026-06-01T00:00:00Z",
        }

    def test_filter_params_are_declared(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        props = by_id["mailchimp.list_members"]["parameter_schema"]["properties"]
        assert props["vip_only"]["type"] == "boolean"
        assert props["interest_match"]["enum"] == ["any", "all", "none"]
        assert "required" not in by_id["mailchimp.list_audiences"]["parameter_schema"]

    def test_list_campaigns_resend_shortcut_flags(self):
        _, call = self._call(
            "list_campaigns",
            {"include_resend_shortcut_eligibility": True},
            {"campaigns": [], "total_items": 0},
        )
        assert call.kwargs["params"]["include_resend_shortcut_eligibility"] == "true"

        _, call = self._call(
            "get_campaign",
            {"campaign_id": "C1", "include_resend_shortcut_usage": False},
        )
        assert call[0][1] == BASE + "/campaigns/C1"
        assert call.kwargs["params"] == {"include_resend_shortcut_usage": "false"}

    def test_get_campaign_without_flags_sends_no_query(self):
        _, call = self._call("get_campaign", {"campaign_id": "C1"})
        assert call.kwargs["params"] is None

    def test_list_templates_content_type_and_segments_exclude_type(self):
        _, call = self._call(
            "list_templates",
            {"content_type": "multichannel"},
            {"templates": [], "total_items": 0},
        )
        assert call.kwargs["params"]["content_type"] == "multichannel"

        _, call = self._call(
            "list_segments",
            {"list_id": "L1", "exclude_type": "static"},
            {"segments": [], "total_items": 0},
        )
        assert call.kwargs["params"]["exclude_type"] == "static"


class TestLegacyWriteFields:
    def _call(self, cap, params):
        adapter, session = _adapter([FakeResponse(200, json_body={"id": "x1"})])
        result = adapter.execute(f"mailchimp.{cap}", params, CREDS)
        return result, session.request.call_args

    def test_add_or_update_member_forwards_member_fields(self):
        result, call = self._call(
            "add_or_update_member",
            {
                "list_id": "L1",
                "email": "a@b.com",
                "status": "pending",
                "language": "fr",
                "vip": False,
                "interests": {"i1": True},
                "timestamp_opt": "2026-01-01T00:00:00Z",
                "unknown": "x",
            },
        )
        assert call[0][0] == "PUT"
        assert call[0][1] == BASE + "/lists/L1/members/" + _email_hash("a@b.com")
        assert call.kwargs["json"] == {
            "email_address": "a@b.com",
            "status_if_new": "pending",
            "status": "pending",
            "language": "fr",
            "vip": False,
            "interests": {"i1": True},
            "timestamp_opt": "2026-01-01T00:00:00Z",
        }
        assert result == {"member": {"id": "x1"}}

    def test_create_campaign_forwards_settings_and_options(self):
        _, call = self._call(
            "create_campaign",
            {
                "list_id": "L1",
                "type": "rss",
                "subject_line": "Hi",
                "from_name": "Ada",
                "reply_to": "ada@example.com",
                "folder_id": "F1",
                "template_id": 42,
                "to_name": "*|FNAME|*",
                "segment_opts": {"saved_segment_id": 7},
                "rss_opts": {"feed_url": "https://example.com/rss"},
                "tracking": {"opens": False},
            },
        )
        body = call.kwargs["json"]
        assert call[0][1] == BASE + "/campaigns"
        assert body["type"] == "rss"
        assert body["recipients"] == {
            "list_id": "L1",
            "segment_opts": {"saved_segment_id": 7},
        }
        assert body["settings"] == {
            "subject_line": "Hi",
            "from_name": "Ada",
            "reply_to": "ada@example.com",
            "title": "Hi",
            "folder_id": "F1",
            "to_name": "*|FNAME|*",
            "template_id": 42,
        }
        assert body["rss_opts"] == {"feed_url": "https://example.com/rss"}
        assert body["tracking"] == {"opens": False}
        assert "variate_settings" not in body

    def test_schedule_campaign_timewarp_and_batch_delivery(self):
        _, call = self._call(
            "schedule_campaign",
            {
                "campaign_id": "C1",
                "schedule_time": "2026-11-01T15:00:00Z",
                "timewarp": True,
                "batch_delivery": {"batch_delay": 5, "batch_count": 2},
            },
        )
        assert call.kwargs["json"] == {
            "schedule_time": "2026-11-01T15:00:00Z",
            "timewarp": True,
            "batch_delivery": {"batch_delay": 5, "batch_count": 2},
        }

    def test_update_member_tags_is_syncing(self):
        _, call = self._call(
            "update_member_tags",
            {
                "list_id": "L1",
                "email": "a@b.com",
                "tags": [{"name": "vip", "status": "active"}],
                "is_syncing": True,
            },
        )
        assert call.kwargs["json"] == {
            "tags": [{"name": "vip", "status": "active"}],
            "is_syncing": True,
        }


class TestPass3Routes:
    def test_list_contacts_first_page_sends_no_offset(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"contacts": [{"id": "c1"}]})]
        )
        result = adapter.execute(
            "mailchimp.list_contacts", {"audience_id": "A1"}, CREDS
        )
        args, kwargs = session.request.call_args
        assert args == ("GET", BASE + "/audiences/A1/contacts")
        assert kwargs["params"] is None
        assert result == {"contacts": [{"id": "c1"}], "next_cursor": None}

    def test_list_contacts_follows_cursor(self):
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"contacts": [], "next_cursor": "c3"})]
        )
        result = adapter.execute(
            "mailchimp.list_contacts",
            {"audience_id": "A1", "cursor": "c2", "count": 50},
            CREDS,
        )
        assert session.request.call_args.kwargs["params"] == {
            "count": 50,
            "cursor": "c2",
        }
        assert result == {"contacts": [], "next_cursor": "c3"}

    def test_forget_contact_returns_ids(self):
        adapter, session = _adapter([FakeResponse(204, content=b"")])
        result = adapter.execute(
            "mailchimp.forget_contact",
            {"audience_id": "A1", "contact_id": "c/1"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args == (
            "POST",
            BASE + "/audiences/A1/contacts/c%2F1/actions/forget",
        )
        assert kwargs["json"] == {}
        assert result == {"forgotten": True, "audience_id": "A1", "contact_id": "c/1"}

    def test_schedule_sms_campaign_requires_time(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mailchimp.schedule_sms_campaign", {"sms_campaign_id": "S1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "schedule_time" in exc.value.message
        session.request.assert_not_called()

    def test_replicate_survey_sends_target_as_list_id(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"id": "v2"})])
        adapter.execute(
            "mailchimp.replicate_audience_survey",
            {"list_id": "L1", "survey_id": "V1", "target_list_id": "L2"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[1] == BASE + "/lists/L1/surveys/V1/actions/replicate"
        assert kwargs["json"] == {"list_id": "L2"}

    def test_sms_scopes_are_separate_from_email_campaigns(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert by_id["mailchimp.send_sms_campaign"]["required_scopes"] == [
            "sms_campaigns:write"
        ]
        assert by_id["mailchimp.send_sms_campaign"]["destructive"] is True


def _scope_options():
    return {
        opt["scope"]: opt
        for cap in CAPABILITIES
        for opt in cap.get("scope_options", [])
    }


class TestReviewFixes:
    def test_audiences_write_covers_only_member_writes(self):
        caps = set(_scope_options()["audiences:write"]["capabilities"])
        assert caps == {
            "mailchimp.add_or_update_member",
            "mailchimp.archive_member",
            "mailchimp.update_member_tags",
            "mailchimp.add_member",
            "mailchimp.update_member",
            "mailchimp.add_member_event",
            "mailchimp.create_member_note",
            "mailchimp.update_member_note",
            "mailchimp.delete_member_note",
        }

    def test_high_impact_audience_writes_need_admin_scope(self):
        opt = _scope_options()["audiences:admin"]
        assert opt["default"] is False
        for short in (
            "delete_audience",
            "delete_member_permanently",
            "forget_contact",
            "batch_subscribe_members",
            "create_audience_webhook",
            "create_merge_field",
            "create_interest",
        ):
            assert f"mailchimp.{short}" in opt["capabilities"], short

    def test_contacts_have_their_own_scopes(self):
        options = _scope_options()
        assert "mailchimp.list_contacts" in options["contacts:read"]["capabilities"]
        assert "mailchimp.create_contact" in options["contacts:write"]["capabilities"]
        assert (
            "mailchimp.list_contacts" not in options["audiences:read"]["capabilities"]
        )

    def test_search_members_requires_list_id(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "mailchimp.search_members"
        )
        assert cap["parameter_schema"]["required"] == ["query", "list_id"]
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mailchimp.search_members", {"query": "ann"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "list_id" in exc.value.message
        session.request.assert_not_called()

    def test_list_landing_pages_never_sends_offset(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "mailchimp.list_landing_pages"
        )
        assert "offset" not in cap["parameter_schema"]["properties"]
        adapter, session = _adapter(
            [FakeResponse(200, json_body={"landing_pages": [], "total_items": 0})]
        )
        adapter.execute("mailchimp.list_landing_pages", {"offset": 25}, CREDS)
        assert session.request.call_args.kwargs["params"] is None

    def test_update_member_status_excludes_transactional(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "mailchimp.update_member"
        )
        status = cap["parameter_schema"]["properties"]["status"]
        assert status["enum"] == ["subscribed", "unsubscribed", "cleaned", "pending"]

    def test_update_customer_does_not_send_email(self):
        adapter, session = _adapter([FakeResponse(200, json_body={"id": "c1"})])
        adapter.execute(
            "mailchimp.update_customer",
            {
                "store_id": "s1",
                "customer_id": "c1",
                "email_address": "new@b.com",
                "first_name": "Ann",
            },
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {"first_name": "Ann"}

    def test_audience_writes_do_not_offer_has_welcome(self):
        for short in ("create_audience", "update_audience"):
            cap = next(
                c for c in CAPABILITIES if c["capability_id"] == f"mailchimp.{short}"
            )
            assert "has_welcome" not in cap["parameter_schema"]["properties"]
