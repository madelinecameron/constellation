"""Tests for the Porkbun adapter."""

from typing import ClassVar

import pytest
from adapter import API_BASE, PorkbunAdapter
from capabilities import CAPABILITIES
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


def _adapter_with(session) -> PorkbunAdapter:
    adapter = PorkbunAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_key": "PKK", "secret_api_key": "PSK"}


def _success(extra: dict | None = None) -> FakeResponse:
    body = {"status": "SUCCESS"}
    if extra:
        body.update(extra)
    return FakeResponse(200, json_body=body)


def _last_request(session):
    return session.request.call_args


class TestAuth:
    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.ping", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_missing_secret_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.ping", {}, {"api_key": "PKK"})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_keys_merged_into_body(self):
        session = fake_session([_success({"yourIp": "203.0.113.1"})])
        adapter = _adapter_with(session)
        adapter.execute("porkbun.ping", {}, _credentials())
        body = _last_request(session).kwargs["json"]
        assert body["apikey"] == "PKK"
        assert body["secretapikey"] == "PSK"

    def test_post_only(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        adapter.execute("porkbun.ping", {}, _credentials())
        assert _last_request(session).args[0] == "POST"


class TestVerify:
    def test_verify_issues_one_ping_request(self):
        session = fake_session([_success({"yourIp": "203.0.113.1"})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "porkbun.ping"
        assert session.request.call_count == 1
        method, url = _last_request(session).args
        assert method == "POST"
        assert url == f"{API_BASE}/ping"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"status": "ERROR"})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "porkbun.ping")
        assert not cap.get("destructive", False)


class TestErrorMapping:
    def test_invalid_api_key(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"status": "ERROR", "message": "Invalid API key"}
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.ping", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_invalid_api_key_pair(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"status": "ERROR", "message": "Invalid API key pair"},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.ping", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_domain_not_opted_in_gets_helpful_message(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "ERROR",
                        "message": "domain not opted in to API access",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.list_dns_records", {"domain": "example.com"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "enable" in exc.value.message.lower()
        assert "api access" in exc.value.message.lower()

    def test_rate_limited(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"status": "ERROR", "message": "too many requests"}
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.ping", {}, _credentials())
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_generic_error(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"status": "ERROR", "message": "unknown problem"}
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.ping", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_500_handled_by_httpclient(self):
        session = fake_session([FakeResponse(500, text="boom") for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.ping", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR


class TestPingAndDomains:
    def test_ping(self):
        session = fake_session([_success({"yourIp": "203.0.113.7"})])
        adapter = _adapter_with(session)
        result = adapter.execute("porkbun.ping", {}, _credentials())
        assert result["your_ip"] == "203.0.113.7"
        assert result["status"] == "SUCCESS"

    def test_list_domains(self):
        session = fake_session(
            [_success({"domains": [{"domain": "example.com", "tld": "com"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("porkbun.list_domains", {}, _credentials())
        assert result["domains"][0]["domain"] == "example.com"

    def test_list_domains_passes_start_and_labels(self):
        session = fake_session([_success({"domains": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.list_domains",
            {"start": 1000, "includeLabels": "yes"},
            _credentials(),
        )
        body = _last_request(session).kwargs["json"]
        assert body["start"] == "1000"
        assert body["includeLabels"] == "yes"

    def test_get_domain_nameservers(self):
        session = fake_session(
            [_success({"ns": ["ns1.porkbun.com", "ns2.porkbun.com"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.get_domain_nameservers", {"domain": "example.com"}, _credentials()
        )
        assert result["ns"][0] == "ns1.porkbun.com"

    def test_update_domain_nameservers(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.update_domain_nameservers",
            {"domain": "example.com", "ns": ["a.ns", "b.ns"]},
            _credentials(),
        )
        call = _last_request(session)
        assert call.args[1].endswith("/domain/updateNs/example.com")
        assert call.kwargs["json"]["ns"] == ["a.ns", "b.ns"]

    def test_update_nameservers_rejects_empty_ns(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.update_domain_nameservers",
                {"domain": "example.com", "ns": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_check_domain_availability(self):
        session = fake_session(
            [_success({"response": {"avail": "yes", "price": "9.73"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.check_domain_availability",
            {"domain": "totallynew.com"},
            _credentials(),
        )
        assert result["response"]["avail"] == "yes"


class TestDnsRecords:
    def test_list_dns_records(self):
        session = fake_session(
            [_success({"records": [{"id": "1", "name": "@", "type": "A"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.list_dns_records", {"domain": "example.com"}, _credentials()
        )
        assert result["records"][0]["id"] == "1"

    def test_get_dns_record_single(self):
        session = fake_session(
            [_success({"records": [{"id": "5", "name": "@", "content": "1.2.3.4"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.get_dns_record",
            {"domain": "example.com", "record_id": "5"},
            _credentials(),
        )
        assert result["record"]["content"] == "1.2.3.4"

    def test_get_dns_record_missing(self):
        session = fake_session([_success({"records": []})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.get_dns_record",
            {"domain": "example.com", "record_id": "5"},
            _credentials(),
        )
        assert result["record"] is None

    def test_list_by_type_with_subdomain(self):
        session = fake_session([_success({"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.list_dns_records_by_type",
            {"domain": "example.com", "type": "A", "subdomain": "www"},
            _credentials(),
        )
        url = _last_request(session).args[1]
        assert url.endswith("/dns/retrieveByNameType/example.com/A/www")

    def test_list_by_type_without_subdomain(self):
        session = fake_session([_success({"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.list_dns_records_by_type",
            {"domain": "example.com", "type": "TXT"},
            _credentials(),
        )
        url = _last_request(session).args[1]
        assert url.endswith("/dns/retrieveByNameType/example.com/TXT")

    def test_create_dns_record_returns_id(self):
        session = fake_session([_success({"id": 12345})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.create_dns_record",
            {
                "domain": "example.com",
                "type": "A",
                "content": "203.0.113.1",
                "name": "www",
                "ttl": 600,
            },
            _credentials(),
        )
        assert result["id"] == 12345
        body = _last_request(session).kwargs["json"]
        assert body["type"] == "A"
        assert body["content"] == "203.0.113.1"
        assert body["name"] == "www"
        assert body["ttl"] == 600

    def test_create_dns_record_omits_optional_fields(self):
        session = fake_session([_success({"id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.create_dns_record",
            {"domain": "example.com", "type": "A", "content": "1.2.3.4"},
            _credentials(),
        )
        body = _last_request(session).kwargs["json"]
        assert "name" not in body
        assert "ttl" not in body
        assert "prio" not in body

    def test_create_dns_record_requires_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.create_dns_record",
                {"domain": "example.com", "type": "A"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_dns_record(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.update_dns_record",
            {
                "domain": "example.com",
                "record_id": "5",
                "type": "A",
                "content": "203.0.113.9",
                "ttl": 1200,
            },
            _credentials(),
        )
        call = _last_request(session)
        assert call.args[1].endswith("/dns/edit/example.com/5")
        assert call.kwargs["json"]["content"] == "203.0.113.9"
        assert call.kwargs["json"]["ttl"] == 1200

    def test_update_by_type_with_subdomain(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.update_dns_records_by_type",
            {
                "domain": "example.com",
                "type": "A",
                "subdomain": "www",
                "content": "203.0.113.10",
            },
            _credentials(),
        )
        url = _last_request(session).args[1]
        assert url.endswith("/dns/editByNameType/example.com/A/www")


class TestDestructiveGuard:
    def test_delete_dns_record(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.delete_dns_record",
            {"domain": "example.com", "record_id": "1"},
            _credentials(),
        )
        assert result["status"] == "SUCCESS"
        assert _last_request(session).args[1].endswith("/dns/delete/example.com/1")

    def test_delete_by_type(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.delete_dns_records_by_type",
            {
                "domain": "example.com",
                "type": "A",
                "subdomain": "www",
            },
            _credentials(),
        )
        url = _last_request(session).args[1]
        assert url.endswith("/dns/deleteByNameType/example.com/A/www")


class TestUrlForwarding:
    def test_get_url_forward(self):
        session = fake_session(
            [
                _success(
                    {
                        "forwards": [
                            {
                                "id": "1",
                                "subdomain": "",
                                "location": "https://example.org",
                            }
                        ]
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.get_url_forward", {"domain": "example.com"}, _credentials()
        )
        assert result["forwards"][0]["location"] == "https://example.org"

    def test_add_url_forward(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.add_url_forward",
            {
                "domain": "example.com",
                "subdomain": "www",
                "location": "https://example.org",
                "type": "permanent",
                "includePath": "yes",
                "wildcard": "no",
            },
            _credentials(),
        )
        body = _last_request(session).kwargs["json"]
        assert body["location"] == "https://example.org"
        assert body["type"] == "permanent"
        assert body["includePath"] == "yes"
        assert body["wildcard"] == "no"
        assert body["subdomain"] == "www"


class TestDnssec:
    def test_list_dnssec_records(self):
        session = fake_session(
            [
                _success(
                    {"records": [{"keyTag": "12345", "alg": "13", "digestType": "2"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.list_dnssec_records", {"domain": "example.com"}, _credentials()
        )
        assert result["records"][0]["keyTag"] == "12345"

    def test_create_dnssec_record(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.create_dnssec_record",
            {
                "domain": "example.com",
                "keyTag": "12345",
                "alg": "13",
                "digestType": "2",
                "digest": "ABCDEF",
            },
            _credentials(),
        )
        body = _last_request(session).kwargs["json"]
        assert body["keyTag"] == "12345"
        assert body["digest"] == "ABCDEF"


class TestSslAndPricing:
    def test_get_ssl_bundle_drops_private_key(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "SUCCESS",
                        "certificatechain": "-----CHAIN-----",
                        "privatekey": "-----PRIVATE KEY MATERIAL-----",
                        "publickey": "-----PUB KEY-----",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.get_ssl_bundle", {"domain": "example.com"}, _credentials()
        )
        bundle = result["bundle"]
        # private key is dropped — the raw value must not appear in the
        # surfaced payload at all.
        assert "privatekey" not in bundle
        assert "PRIVATE KEY MATERIAL" not in str(bundle)
        # Other certificate material passes through.
        assert "intermediatecertificate" not in bundle
        assert "CHAIN" in bundle["certificatechain"]
        assert "PUB KEY" in bundle["publickey"]

    def test_get_tld_pricing(self):
        session = fake_session(
            [
                _success(
                    {"pricing": {"com": {"registration": "9.73", "renewal": "9.73"}}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("porkbun.get_tld_pricing", {}, _credentials())
        assert result["pricing"]["com"]["registration"] == "9.73"


class TestCapabilityDeclarations:
    """Verify Phase 1 SDK invariants on capability declarations."""

    EXPECTED_MUTATIONS: ClassVar[set[str]] = {
        "porkbun.delete_dns_record",
        "porkbun.delete_dns_records_by_type",
        "porkbun.delete_url_forward",
        "porkbun.delete_dnssec_record",
        "porkbun.update_auto_renew",
        "porkbun.create_glue_record",
        "porkbun.update_glue_record",
        "porkbun.delete_glue_record",
        "porkbun.update_domain_contacts",
        "porkbun.register_domain",
        "porkbun.renew_domain",
        "porkbun.transfer_domain",
        "porkbun.prepare_transfer",
        "porkbun.start_transfer",
        "porkbun.cancel_transfer",
        "porkbun.update_transfer_auth_code",
        "porkbun.import_dns_records",
        "porkbun.restore_dns",
        "porkbun.add_email_forward",
        "porkbun.delete_email_forward",
        "porkbun.setup_mailbox",
        "porkbun.create_mailbox",
        "porkbun.renew_mailbox",
        "porkbun.set_email_password",
        "porkbun.update_auto_topup",
        "porkbun.topup_account",
        "porkbun.create_crypto_topup",
        "porkbun.create_account_invite",
        "porkbun.send_phone_verification",
        "porkbun.confirm_phone_verification",
        "porkbun.send_email_verification",
        "porkbun.confirm_email_verification",
        "porkbun.create_webhook",
        "porkbun.update_webhook",
        "porkbun.rotate_webhook_secret",
        "porkbun.test_webhook",
        "porkbun.delete_webhook",
        "porkbun.resend_webhook_delivery",
        "porkbun.buy_closeout",
        "porkbun.create_hosting",
        "porkbun.delete_hosting",
        "porkbun.deploy_hosting_files",
        "porkbun.make_hosting_directory",
        "porkbun.delete_hosting_file",
        "porkbun.revoke_wp_credentials",
        "porkbun.cloudflare_connect",
        "porkbun.cloudflare_retry_move",
        "porkbun.cloudflare_rollback_move",
        "porkbun.cloudflare_disconnect",
        "porkbun.cloudflare_update_zone_settings",
        "porkbun.cloudflare_set_proxy",
        "porkbun.cloudflare_create_record",
        "porkbun.cloudflare_update_record",
        "porkbun.cloudflare_delete_record",
        "porkbun.add_url_forward",
        "porkbun.create_dns_record",
        "porkbun.create_dnssec_record",
        "porkbun.update_dns_record",
        "porkbun.update_dns_records_by_type",
        "porkbun.update_domain_nameservers",
    }

    def test_expected_mutations_are_not_reads(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id, cap in by_id.items():
            expected_read = cap_id not in self.EXPECTED_MUTATIONS
            assert (cap["effect"] == "read") == expected_read, cap_id
        flagged = {
            c["capability_id"] for c in CAPABILITIES if c.get("destructive") is True
        }
        assert flagged <= self.EXPECTED_MUTATIONS


# ---- New endpoint coverage --------------------------------------------------

_IDEM = "8f4a8c1e-0000-4000-8000-000000000001"

# (capability, params, provider response extras, method, path suffix,
#  expected request fields, expected result subset)
REQUEST_CASES = [
    (
        "porkbun.get_ip",
        {},
        {"yourIp": "203.0.113.5"},
        "GET",
        "/ip",
        {},
        {"your_ip": "203.0.113.5"},
    ),
    (
        "porkbun.get_domain",
        {"domain": "example.com", "includeLabels": "yes"},
        {"domain": {"domain": "example.com", "autoRenew": 1}},
        "GET",
        "/domain/get/example.com",
        {"includeLabels": "yes"},
        {"domain": {"domain": "example.com", "autoRenew": 1}},
    ),
    (
        "porkbun.update_auto_renew",
        {"domain": "example.com", "status": "off", "domains": ["example.net"]},
        {"results": {"example.com": {"status": "SUCCESS"}}},
        "POST",
        "/domain/updateAutoRenew/example.com",
        {"status": "off", "domains": ["example.net"]},
        {"results": {"example.com": {"status": "SUCCESS"}}},
    ),
    (
        "porkbun.list_glue_records",
        {"domain": "example.com"},
        {"hosts": [["ns1.example.com", {"v4": ["192.0.2.1"]}]]},
        "POST",
        "/domain/getGlue/example.com",
        {},
        {"hosts": [["ns1.example.com", {"v4": ["192.0.2.1"]}]]},
    ),
    (
        "porkbun.create_glue_record",
        {"domain": "example.com", "subdomain": "ns1", "ips": ["192.0.2.1"]},
        {},
        "POST",
        "/domain/createGlue/example.com/ns1",
        {"ips": ["192.0.2.1"]},
        {"status": "SUCCESS"},
    ),
    (
        "porkbun.update_glue_record",
        {"domain": "example.com", "subdomain": "ns1", "ips": ["2001:db8::1"]},
        {},
        "POST",
        "/domain/updateGlue/example.com/ns1",
        {"ips": ["2001:db8::1"]},
        {"status": "SUCCESS"},
    ),
    (
        "porkbun.delete_glue_record",
        {"domain": "example.com", "subdomain": "ns1"},
        {},
        "POST",
        "/domain/deleteGlue/example.com/ns1",
        {},
        {"status": "SUCCESS"},
    ),
    (
        "porkbun.get_domain_contacts",
        {"domain": "example.com"},
        {"contacts": {"admin": {"firstName": "Pat"}}},
        "GET",
        "/domain/getContacts/example.com",
        {},
        {"contacts": {"admin": {"firstName": "Pat"}}},
    ),
    (
        "porkbun.update_domain_contacts",
        {
            "domain": "example.com",
            "contacts": {"tech": {"email": "tech@example.org"}},
            "dryRun": True,
        },
        {"registrantChanged": False, "dryRun": True},
        "POST",
        "/domain/updateContacts/example.com",
        {"contacts": {"tech": {"email": "tech@example.org"}}, "dryRun": True},
        {"registrantChanged": False},
    ),
    (
        "porkbun.check_domains",
        {"domains": ["a.com", "b.net"]},
        {"domains": {"a.com": {"avail": "yes"}}, "invalid": ["x"], "limits": {}},
        "POST",
        "/domain/checkDomain",
        {"domains": ["a.com", "b.net"]},
        {"domains": {"a.com": {"avail": "yes"}}, "invalid": ["x"], "unresolved": []},
    ),
    (
        "porkbun.get_registration_requirements",
        {"tld": ".us"},
        {"tld": "us", "apiRegisterable": True},
        "GET",
        "/domain/getRegistrationRequirements/us",
        {},
        {"tld": "us", "apiRegisterable": True},
    ),
    (
        "porkbun.register_domain",
        {
            "domain": "fresh.com",
            "cost": 1108,
            "agreeToTerms": "yes",
            "whoisPrivacy": True,
            "idempotency_key": _IDEM,
        },
        {"orderId": 77, "cost": 1108},
        "POST",
        "/domain/create/fresh.com",
        {"cost": 1108, "agreeToTerms": "yes", "whoisPrivacy": True},
        {"orderId": 77, "cost": 1108},
    ),
    (
        "porkbun.renew_domain",
        {"domain": "example.com", "cost": 1108, "idempotency_key": _IDEM},
        {"orderId": 78, "expirationDate": "2028-01-01"},
        "POST",
        "/domain/renew/example.com",
        {"cost": 1108},
        {"orderId": 78, "expirationDate": "2028-01-01"},
    ),
    (
        "porkbun.transfer_domain",
        {
            "domain": "moving.com",
            "authCode": "EPP-123",
            "cost": 1108,
            "holdForDnsSetup": True,
            "idempotency_key": _IDEM,
        },
        {"transferId": 9},
        "POST",
        "/domain/transfer/moving.com",
        {"authCode": "EPP-123", "cost": 1108, "holdForDnsSetup": True},
        {"transferId": 9},
    ),
    (
        "porkbun.list_transfers",
        {},
        {"transfers": [{"domain": "moving.com", "status": "PENDING"}]},
        "GET",
        "/domain/listTransfers",
        {},
        {"transfers": [{"domain": "moving.com", "status": "PENDING"}]},
    ),
    (
        "porkbun.get_transfer",
        {"domain": "moving.com"},
        {"transfer": {"status": "PENDING"}},
        "GET",
        "/domain/getTransfer/moving.com",
        {},
        {"transfer": {"status": "PENDING"}},
    ),
    (
        "porkbun.get_transfer_setup",
        {"domain": "moving.com"},
        {"held": 1, "zoneReady": 0},
        "GET",
        "/domain/getTransferSetup/moving.com",
        {},
        {"held": 1, "zoneReady": 0},
    ),
    (
        "porkbun.prepare_transfer",
        {"domain": "moving.com"},
        {"zoneReady": True, "porkbunNameservers": ["curitiba.ns.porkbun.com"]},
        "POST",
        "/domain/prepareTransfer/moving.com",
        {},
        {"zoneReady": True},
    ),
    (
        "porkbun.start_transfer",
        {"domain": "moving.com", "force": True},
        {"message": "released"},
        "POST",
        "/domain/startTransfer/moving.com",
        {"force": True},
        {"message": "released"},
    ),
    (
        "porkbun.cancel_transfer",
        {"domain": "moving.com"},
        {"cancelled": True, "refunded": True},
        "POST",
        "/domain/cancelTransfer/moving.com",
        {},
        {"cancelled": True, "refunded": True},
    ),
    (
        "porkbun.update_transfer_auth_code",
        {"domain": "moving.com", "authCode": "NEW-456"},
        {"authCodeValid": True},
        "POST",
        "/domain/updateTransferAuthCode/moving.com",
        {"authCode": "NEW-456"},
        {"authCodeValid": True},
    ),
    (
        "porkbun.preflight_dns",
        {"domain": "example.com", "intent": "enable-dnssec"},
        {"safe": False, "blockers": [{"check": "ds"}]},
        "GET",
        "/dns/preflight/example.com",
        {"intent": "enable-dnssec"},
        {"safe": False, "blockers": [{"check": "ds"}]},
    ),
    (
        "porkbun.scan_dns",
        {"domain": "example.com"},
        {"recordCount": 1, "records": [{"type": "A", "content": "192.0.2.1"}]},
        "GET",
        "/dns/scan/example.com",
        {},
        {"record_count": 1, "records": [{"type": "A", "content": "192.0.2.1"}]},
    ),
    (
        "porkbun.import_dns_records",
        {
            "domain": "example.com",
            "records": [{"name": "www", "type": "A", "content": "192.0.2.1"}],
        },
        {"created": 1, "skipped": 0},
        "POST",
        "/dns/import/example.com",
        {"records": [{"name": "www", "type": "A", "content": "192.0.2.1"}]},
        {"created": 1, "skipped": 0},
    ),
    (
        "porkbun.list_dns_restore_points",
        {"domain": "example.com"},
        {"restorePoints": [{"id": 41, "takenAt": "2026-10-01"}]},
        "GET",
        "/dns/history/example.com",
        {},
        {"restore_points": [{"id": 41, "takenAt": "2026-10-01"}]},
    ),
    (
        "porkbun.diff_dns_restore_point",
        {"domain": "example.com", "snapshot_id": 41},
        {"missing": [{"type": "MX"}], "extra": [], "inSync": False},
        "GET",
        "/dns/diff/example.com/41",
        {},
        {"missing": [{"type": "MX"}], "inSync": False},
    ),
    (
        "porkbun.restore_dns",
        {"domain": "example.com", "snapshot_id": "41", "prune": True},
        {"restored": 2, "removed": 1},
        "POST",
        "/dns/restore/example.com",
        {"snapshotId": 41, "prune": True},
        {"restored": 2, "removed": 1},
    ),
    (
        "porkbun.list_email_forwards",
        {"domain": "example.com"},
        {
            "forwards": [{"address": "info", "forwardTo": "me@example.org"}],
            "dnsConfigured": True,
        },
        "POST",
        "/email/getForwards/example.com",
        {},
        {
            "forwards": [{"address": "info", "forwardTo": "me@example.org"}],
            "dns_configured": True,
        },
    ),
    (
        "porkbun.add_email_forward",
        {
            "domain": "example.com",
            "address": "info",
            "forwardTo": "me@example.org",
            "confirmDnsChanges": True,
        },
        {"address": "info@example.com"},
        "POST",
        "/email/addForward/example.com",
        {"address": "info", "forwardTo": "me@example.org", "confirmDnsChanges": True},
        {"address": "info@example.com"},
    ),
    (
        "porkbun.delete_email_forward",
        {"domain": "example.com", "address": "info", "forwardTo": "me@example.org"},
        {"dnsRecordsRemoved": True},
        "POST",
        "/email/deleteForward/example.com",
        {"address": "info", "forwardTo": "me@example.org"},
        {"dnsRecordsRemoved": True},
    ),
    (
        "porkbun.list_mailboxes",
        {"domain": "example.com"},
        {"mailboxes": [{"id": 3, "status": "PENDINGSETUP"}], "price": {"cents": 3600}},
        "POST",
        "/email/getMailboxes/example.com",
        {},
        {"mailboxes": [{"id": 3, "status": "PENDINGSETUP"}], "price": {"cents": 3600}},
    ),
    (
        "porkbun.renew_mailbox",
        {
            "domain": "example.com",
            "mailboxId": 3,
            "cost": 3600,
            "agreeToTerms": "yes",
            "idempotency_key": _IDEM,
        },
        {"orderId": 80, "charged": 3600},
        "POST",
        "/email/renewMailbox/example.com",
        {"mailboxId": 3, "cost": 3600, "agreeToTerms": "yes"},
        {"orderId": 80, "charged": 3600},
    ),
    (
        "porkbun.set_email_password",
        {"emailAddress": "me@example.com", "password": "Str0ng!Passw0rd"},
        {},
        "POST",
        "/email/setPassword",
        {"emailAddress": "me@example.com", "password": "Str0ng!Passw0rd"},
        {"status": "SUCCESS"},
    ),
    (
        "porkbun.get_account_balance",
        {},
        {"balance": 2500, "display": "$25.00"},
        "GET",
        "/account/balance",
        {},
        {"balance": 2500, "display": "$25.00"},
    ),
    (
        "porkbun.get_api_settings",
        {},
        {"monthlySpend": 1200, "spendLimit": {"limit": 10000}},
        "GET",
        "/account/apiSettings",
        {},
        {"monthlySpend": 1200, "spendLimit": {"limit": 10000}},
    ),
    (
        "porkbun.list_invoices",
        {"year": 2026, "start": 0, "limit": 10},
        {"invoices": [{"id": 501}], "total": 1, "years": [2026]},
        "GET",
        "/account/invoices",
        {"year": 2026, "start": 0, "limit": 10},
        {"invoices": [{"id": 501}], "total": 1, "years": [2026]},
    ),
    (
        "porkbun.get_invoice",
        {"order_id": 501},
        {"invoice": {"id": 501, "total_cents": 1108}},
        "GET",
        "/account/invoice/501",
        {},
        {"invoice": {"id": 501, "total_cents": 1108}},
    ),
    (
        "porkbun.get_auto_topup",
        {},
        {"enabled": False, "amount": 5000},
        "GET",
        "/account/autoTopup",
        {},
        {"enabled": False, "amount": 5000},
    ),
    (
        "porkbun.update_auto_topup",
        {"enabled": True, "threshold": 1000, "amount": 5000},
        {"enabled": True, "threshold": 1000},
        "POST",
        "/account/autoTopup",
        {"enabled": True, "threshold": 1000, "amount": 5000},
        {"enabled": True, "threshold": 1000},
    ),
    (
        "porkbun.topup_account",
        {"amount": 5000, "idempotency_key": _IDEM},
        {"charged": 5000, "balance": 7500},
        "POST",
        "/account/topup",
        {"amount": 5000},
        {"charged": 5000, "balance": 7500},
    ),
    (
        "porkbun.create_crypto_topup",
        {"amount": 2000},
        {"checkoutId": "chk_1", "payUrl": "https://commerce.example/pay"},
        "POST",
        "/account/topupCrypto",
        {"amount": 2000},
        {"checkoutId": "chk_1", "payUrl": "https://commerce.example/pay"},
    ),
    (
        "porkbun.get_crypto_topup_status",
        {"checkout_id": "chk_1"},
        {"state": "COMPLETED", "credited": True},
        "GET",
        "/account/topupCryptoStatus/chk_1",
        {},
        {"state": "COMPLETED", "credited": True},
    ),
    (
        "porkbun.create_account_invite",
        {"email": "new@example.org"},
        {"inviteToken": "inv_1", "inviteUrl": "https://porkbun.com/i/inv_1"},
        "POST",
        "/account/invite",
        {"email": "new@example.org"},
        {"invite_token": "inv_1", "invite_url": "https://porkbun.com/i/inv_1"},
    ),
    (
        "porkbun.get_account_invite_status",
        {"token": "inv_1"},
        {"inviteStatus": "ACCEPTED", "newAccountId": 12},
        "GET",
        "/account/inviteStatus",
        {"token": "inv_1"},
        {"invite_status": "ACCEPTED", "new_account_id": 12},
    ),
    (
        "porkbun.send_phone_verification",
        {"channel": "call"},
        {"sent": True, "channel": "call"},
        "POST",
        "/account/verifyPhone/send",
        {"channel": "call"},
        {"sent": True, "channel": "call"},
    ),
    (
        "porkbun.confirm_phone_verification",
        {"code": "123456"},
        {"verified": True},
        "POST",
        "/account/verifyPhone/confirm",
        {"code": "123456"},
        {"verified": True},
    ),
    (
        "porkbun.send_email_verification",
        {},
        {"sent": True},
        "POST",
        "/account/verifyEmail/send",
        {},
        {"sent": True},
    ),
    (
        "porkbun.confirm_email_verification",
        {"code": "ABC123"},
        {"verified": True},
        "POST",
        "/account/verifyEmail/confirm",
        {"code": "ABC123"},
        {"verified": True},
    ),
    (
        "porkbun.list_webhook_event_types",
        {},
        {"eventTypes": [{"type": "dns.record.created"}]},
        "GET",
        "/webhook/eventTypes",
        {},
        {"event_types": [{"type": "dns.record.created"}]},
    ),
    (
        "porkbun.test_webhook",
        {"webhook_id": 7},
        {"eventId": "evt_1", "message": "queued"},
        "POST",
        "/webhook/test",
        {"id": 7},
        {"event_id": "evt_1"},
    ),
    (
        "porkbun.delete_webhook",
        {"webhook_id": "7"},
        {},
        "POST",
        "/webhook/delete",
        {"id": 7},
        {"status": "SUCCESS"},
    ),
    (
        "porkbun.list_webhook_deliveries",
        {"endpointId": 7, "status": "FAILED", "limit": 20},
        {"deliveries": [{"id": 90}], "total": 1},
        "GET",
        "/webhook/deliveries",
        {"endpointId": 7, "status": "FAILED", "limit": 20},
        {"deliveries": [{"id": 90}], "total": 1},
    ),
    (
        "porkbun.get_webhook_delivery",
        {"delivery_id": 90},
        {"delivery": {"id": 90, "payload": {"type": "dns.record.created"}}},
        "GET",
        "/webhook/delivery/90",
        {},
        {"delivery": {"id": 90, "payload": {"type": "dns.record.created"}}},
    ),
    (
        "porkbun.resend_webhook_delivery",
        {"delivery_id": 90},
        {"delivery": {"id": 91}},
        "POST",
        "/webhook/resend",
        {"id": 90},
        {"delivery": {"id": 91}},
    ),
    (
        "porkbun.search_closeouts",
        {"query": "coffee", "tld": "com", "priceMax": 5000, "limit": 10},
        {"closeouts": [{"domain": "coffee.com"}], "totalAvailable": 1},
        "GET",
        "/closeout/search",
        {"query": "coffee", "tld": "com", "priceMax": 5000, "limit": 10},
        {"closeouts": [{"domain": "coffee.com"}], "total_available": 1},
    ),
    (
        "porkbun.get_closeout",
        {"domain": "coffee.com"},
        {"available": True, "closeout": {"totalPrice": 2100}},
        "GET",
        "/closeout/get/coffee.com",
        {},
        {"available": True, "closeout": {"totalPrice": 2100}},
    ),
    (
        "porkbun.buy_closeout",
        {"domain": "coffee.com", "cost": 2100, "idempotency_key": _IDEM},
        {"orderId": 81, "totalPrice": 2100},
        "POST",
        "/closeout/buy/coffee.com",
        {"cost": 2100},
        {"orderId": 81, "totalPrice": 2100},
    ),
    (
        "porkbun.search_aftermarket",
        {"query": "coffee", "saleType": "buy_now"},
        {"listings": [{"domain": "coffee.io"}], "total": 1},
        "GET",
        "/aftermarket/search",
        {"query": "coffee", "saleType": "buy_now"},
        {"listings": [{"domain": "coffee.io"}], "total": 1},
    ),
    (
        "porkbun.list_marketplace_domains",
        {"query": "tea -green", "tlds": ["com"], "sortName": "price"},
        {"domains": [{"domain": "tea.com"}], "count": 1, "filtered": True},
        "POST",
        "/marketplace/getAll",
        {"query": "tea -green", "tlds": ["com"], "sortName": "price"},
        {"domains": [{"domain": "tea.com"}], "count": 1, "filtered": True},
    ),
    (
        "porkbun.list_hosting_plans",
        {},
        {"plans": [{"sku": "PIXIESECURESTATICM2", "price": 300}]},
        "GET",
        "/hosting/plans",
        {},
        {"plans": [{"sku": "PIXIESECURESTATICM2", "price": 300}]},
    ),
    (
        "porkbun.get_hosting",
        {"domain": "example.com"},
        {"hosting": {"status": "ACTIVE"}},
        "GET",
        "/hosting/get/example.com",
        {},
        {"hosting": {"status": "ACTIVE"}},
    ),
    (
        "porkbun.create_hosting",
        {
            "domain": "example.com",
            "sku": "PIXIESECURESTATICM2",
            "acknowledgedCost": 300,
            "agreeToTerms": "yes",
            "agreeToNameserverChange": True,
            "idempotency_key": _IDEM,
        },
        {"orderId": 82, "hosting": {"status": "PENDING"}},
        "POST",
        "/hosting/create/example.com",
        {
            "sku": "PIXIESECURESTATICM2",
            "acknowledgedCost": 300,
            "agreeToTerms": "yes",
            "agreeToNameserverChange": True,
        },
        {"orderId": 82, "hosting": {"status": "PENDING"}},
    ),
    (
        "porkbun.delete_hosting",
        {"domain": "example.com"},
        {"message": "scheduled"},
        "POST",
        "/hosting/delete/example.com",
        {},
        {"status": "SUCCESS", "message": "scheduled"},
    ),
    (
        "porkbun.list_hosting_files",
        {"domain": "example.com", "path": "assets"},
        {"path": "assets", "files": ["logo.png"]},
        "POST",
        "/hosting/files/example.com",
        {"path": "assets"},
        {"path": "assets", "files": ["logo.png"]},
    ),
    (
        "porkbun.deploy_hosting_files",
        {
            "domain": "example.com",
            "files": [{"path": "index.html", "content": "PGgxPg=="}],
        },
        {"deployed": ["index.html"], "skipped": []},
        "POST",
        "/hosting/deploy/example.com",
        {"files": [{"path": "index.html", "content": "PGgxPg=="}]},
        {"deployed": ["index.html"], "skipped": []},
    ),
    (
        "porkbun.make_hosting_directory",
        {"domain": "example.com", "path": "assets/img"},
        {"created": "assets/img"},
        "POST",
        "/hosting/makeDir/example.com",
        {"path": "assets/img"},
        {"created": "assets/img"},
    ),
    (
        "porkbun.delete_hosting_file",
        {"domain": "example.com", "path": "old", "recursive": True},
        {"deleted": "old"},
        "POST",
        "/hosting/deleteFile/example.com",
        {"path": "old", "recursive": True},
        {"deleted": "old"},
    ),
    (
        "porkbun.list_wp_credentials",
        {"domain": "example.com", "wpUser": "editor1"},
        {"wpUser": "editor1", "credentials": [{"uuid": "u-1", "name": "agent"}]},
        "GET",
        "/hosting/getWpCredentials/example.com",
        {"wpUser": "editor1"},
        {"wp_user": "editor1", "credentials": [{"uuid": "u-1", "name": "agent"}]},
    ),
    (
        "porkbun.revoke_wp_credentials",
        {"domain": "example.com", "uuid": "u-1"},
        {"revoked": "u-1"},
        "POST",
        "/hosting/deleteWpCredentials/example.com",
        {"uuid": "u-1"},
        {"revoked": "u-1"},
    ),
    (
        "porkbun.cloudflare_get_connection",
        {},
        {
            "connected": False,
            "connectUrl": "https://porkbun.com/account/connectCloudflare",
        },
        "GET",
        "/cloudflare/getConnection",
        {},
        {"connected": False},
    ),
    (
        "porkbun.cloudflare_list_inventory",
        {},
        {"domains": [{"domain": "example.com", "state": "eligible"}]},
        "GET",
        "/cloudflare/inventory",
        {},
        {"domains": [{"domain": "example.com", "state": "eligible"}]},
    ),
    (
        "porkbun.cloudflare_connect",
        {"domains": ["example.com"], "dryRun": True},
        {"results": {"example.com": "eligible"}},
        "POST",
        "/cloudflare/connect",
        {"domains": ["example.com"], "dryRun": True},
        {"results": {"example.com": "eligible"}},
    ),
    (
        "porkbun.cloudflare_list_moves",
        {},
        {"queue": [{"domain": "example.com", "status": "queued"}]},
        "GET",
        "/cloudflare/getQueue",
        {},
        {"queue": [{"domain": "example.com", "status": "queued"}]},
    ),
    (
        "porkbun.cloudflare_get_move",
        {"domain": "example.com"},
        {"move": {"status": "done", "zoneId": "z1"}},
        "GET",
        "/cloudflare/get/example.com",
        {},
        {"move": {"status": "done", "zoneId": "z1"}},
    ),
    (
        "porkbun.cloudflare_retry_move",
        {"domain": "example.com"},
        {"message": "queued"},
        "POST",
        "/cloudflare/retry/example.com",
        {},
        {"message": "queued"},
    ),
    (
        "porkbun.cloudflare_rollback_move",
        {"domain": "example.com", "dryRun": True},
        {"message": "would restore"},
        "POST",
        "/cloudflare/rollback/example.com",
        {"dryRun": True},
        {"message": "would restore"},
    ),
    (
        "porkbun.cloudflare_disconnect",
        {},
        {"message": "disconnected"},
        "POST",
        "/cloudflare/disconnect",
        {},
        {"message": "disconnected"},
    ),
    (
        "porkbun.cloudflare_preview_move",
        {"domain": "example.com"},
        {"create": [{"type": "A"}], "drop": []},
        "GET",
        "/cloudflare/preview/example.com",
        {},
        {"create": [{"type": "A"}], "drop": []},
    ),
    (
        "porkbun.cloudflare_get_zone",
        {"domain": "example.com"},
        {"zone": {"status": "active"}},
        "GET",
        "/cloudflare/getZone/example.com",
        {},
        {"zone": {"status": "active"}},
    ),
    (
        "porkbun.cloudflare_get_zone_settings",
        {"domain": "example.com"},
        {"settings": {"ssl": "full"}},
        "GET",
        "/cloudflare/getZoneSettings/example.com",
        {},
        {"settings": {"ssl": "full"}},
    ),
    (
        "porkbun.cloudflare_update_zone_settings",
        {"domain": "example.com", "ssl": "strict", "min_tls_version": "1.2"},
        {"settings": {"ssl": "strict"}},
        "POST",
        "/cloudflare/setZoneSettings/example.com",
        {"ssl": "strict", "min_tls_version": "1.2"},
        {"settings": {"ssl": "strict"}},
    ),
    (
        "porkbun.cloudflare_set_proxy",
        {"domain": "example.com", "enabled": True, "records": ["@", "www"]},
        {"updated": 2},
        "POST",
        "/cloudflare/setProxy/example.com",
        {"enabled": True, "records": ["@", "www"]},
        {"updated": 2},
    ),
    (
        "porkbun.cloudflare_list_records",
        {"domain": "example.com"},
        {"records": [{"id": "cf1", "proxied": False}]},
        "GET",
        "/cloudflare/getRecords/example.com",
        {},
        {"records": [{"id": "cf1", "proxied": False}]},
    ),
    (
        "porkbun.cloudflare_create_record",
        {
            "domain": "example.com",
            "type": "A",
            "name": "www",
            "content": "192.0.2.1",
            "proxied": True,
        },
        {"record": {"id": "cf2"}},
        "POST",
        "/cloudflare/createRecord/example.com",
        {"type": "A", "name": "www", "content": "192.0.2.1", "proxied": True},
        {"record": {"id": "cf2"}},
    ),
    (
        "porkbun.cloudflare_update_record",
        {"domain": "example.com", "record_id": "cf2", "ttl": 300},
        {"record": {"id": "cf2", "ttl": 300}, "previous": {"ttl": 1}},
        "POST",
        "/cloudflare/editRecord/example.com/cf2",
        {"ttl": 300},
        {"record": {"id": "cf2", "ttl": 300}, "previous": {"ttl": 1}},
    ),
    (
        "porkbun.cloudflare_delete_record",
        {"domain": "example.com", "record_id": "cf2"},
        {"deleted": {"id": "cf2"}},
        "POST",
        "/cloudflare/deleteRecord/example.com/cf2",
        {},
        {"deleted": {"id": "cf2"}},
    ),
]


class TestNewEndpoints:
    @pytest.mark.parametrize(
        ("capability", "params", "extra", "method", "suffix", "sent", "expected"),
        REQUEST_CASES,
        ids=[case[0] for case in REQUEST_CASES],
    )
    def test_request_and_response_shape(
        self, capability, params, extra, method, suffix, sent, expected
    ):
        session = fake_session([_success(extra)])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        call = _last_request(session)
        assert call.args[0] == method
        assert call.args[1] == f"{API_BASE}{suffix}"
        if method == "GET":
            assert call.kwargs["headers"]["X-API-Key"] == "PKK"
            assert call.kwargs["headers"]["X-Secret-API-Key"] == "PSK"
            assert "json" not in call.kwargs
            got = call.kwargs.get("params") or {}
        else:
            got = call.kwargs["json"]
            assert got["apikey"] == "PKK"
            assert got["secretapikey"] == "PSK"
        for key, value in sent.items():
            assert got[key] == value
        assert "idempotency_key" not in got
        for key, value in expected.items():
            assert result[key] == value
        assert "status" not in result or result["status"] == "SUCCESS"

    def test_every_capability_has_a_handler_or_case(self):
        covered = {case[0] for case in REQUEST_CASES}
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            if cid in covered:
                continue
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cid, {}, {})
            assert "unknown capability" not in exc.value.message


class TestPurchases:
    PURCHASES: ClassVar[list[tuple[str, dict]]] = [
        (
            "porkbun.register_domain",
            {"domain": "a.com", "cost": 1, "agreeToTerms": "yes"},
        ),
        ("porkbun.renew_domain", {"domain": "a.com", "cost": 1}),
        ("porkbun.transfer_domain", {"domain": "a.com", "authCode": "x", "cost": 1}),
        ("porkbun.buy_closeout", {"domain": "a.com", "cost": 1}),
        ("porkbun.topup_account", {"amount": 500}),
        (
            "porkbun.create_mailbox",
            {"domain": "a.com", "address": "me", "cost": 3600, "agreeToTerms": "yes"},
        ),
        (
            "porkbun.renew_mailbox",
            {"domain": "a.com", "mailboxId": 1, "cost": 3600, "agreeToTerms": "yes"},
        ),
        (
            "porkbun.create_hosting",
            {
                "domain": "a.com",
                "sku": "PIXIESECURESTATICM2",
                "acknowledgedCost": 300,
                "agreeToTerms": "yes",
            },
        ),
    ]

    @pytest.mark.parametrize(("capability", "params"), PURCHASES)
    def test_requires_idempotency_key(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "idempotency_key" in exc.value.message
        session.request.assert_not_called()

    @pytest.mark.parametrize(("capability", "params"), PURCHASES)
    def test_sends_idempotency_header(self, capability, params):
        session = fake_session([_success({"orderId": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            capability, {**params, "idempotency_key": _IDEM}, _credentials()
        )
        call = _last_request(session)
        assert call.kwargs["headers"]["Idempotency-Key"] == _IDEM
        assert "idempotency_key" not in call.kwargs["json"]

    def test_purchase_capabilities_require_key_in_schema(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for capability, _ in self.PURCHASES:
            schema = by_id[capability]["parameter_schema"]
            assert "idempotency_key" in schema["required"]

    def test_dry_run_is_forwarded(self):
        session = fake_session([_success({"dryRun": True, "wouldSucceed": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.register_domain",
            {
                "domain": "fresh.com",
                "cost": 0,
                "agreeToTerms": "yes",
                "dryRun": True,
                "idempotency_key": _IDEM,
            },
            _credentials(),
        )
        assert _last_request(session).kwargs["json"]["dryRun"] is True
        assert result["wouldSucceed"] is True

    def test_insufficient_funds_is_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "status": "ERROR",
                        "code": "INSUFFICIENT_FUNDS",
                        "message": "Not enough credit",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.renew_domain",
                {"domain": "a.com", "cost": 1108, "idempotency_key": _IDEM},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "INSUFFICIENT_FUNDS" in exc.value.message


class TestCodeErrorMapping:
    def _raise(self, status_code, body, capability="porkbun.ping", params=None):
        session = fake_session([FakeResponse(status_code, json_body=body)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params or {}, _credentials())
        return exc.value

    def test_insufficient_scope_is_not_a_credential_failure(self):
        err = self._raise(
            403,
            {
                "status": "ERROR",
                "code": "INSUFFICIENT_SCOPE",
                "message": "Change the key's permissions in API Access",
                "requiredScope": "dns",
            },
        )
        assert err.code == BAD_REQUEST
        assert "'dns' permission" in err.message

    def test_invalid_key_code(self):
        err = self._raise(
            403,
            {"status": "ERROR", "code": "INVALID_API_KEYS_001", "message": "bad pair"},
        )
        assert err.code == INVALID_TOKEN

    def test_domain_not_found_code(self):
        err = self._raise(
            404,
            {"status": "ERROR", "code": "DOMAIN_NOT_FOUND", "message": "not here"},
            "porkbun.get_domain",
            {"domain": "example.com"},
        )
        assert err.code == NOT_FOUND

    def test_api_access_disabled_code(self):
        err = self._raise(
            400,
            {"status": "ERROR", "code": "API_ACCESS_DISABLED", "message": "off"},
            "porkbun.list_glue_records",
            {"domain": "example.com"},
        )
        assert err.code == BAD_REQUEST
        assert "toggle" in err.message

    def test_unknown_4xx_code(self):
        err = self._raise(
            400,
            {"status": "ERROR", "code": "RECORD_CONFLICT", "message": "CNAME clash"},
        )
        assert err.code == BAD_REQUEST
        assert err.message == "RECORD_CONFLICT: CNAME clash"

    def test_idempotency_in_use_is_retryable(self):
        err = self._raise(
            409,
            {"status": "ERROR", "code": "IDEMPOTENCY_KEY_IN_USE", "message": "busy"},
        )
        assert err.code == UPSTREAM_ERROR
        assert err.retryable is True


class TestScrubbing:
    def test_list_webhooks_drops_secret(self):
        session = fake_session(
            [
                _success(
                    {
                        "endpoints": [
                            {
                                "id": 7,
                                "url": "https://hooks.example/p",
                                "secret": "whsec_A",
                            }
                        ]
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("porkbun.list_webhooks", {}, _credentials())
        assert result["endpoints"] == [{"id": 7, "url": "https://hooks.example/p"}]
        assert _last_request(session).args[1].endswith("/webhook/list")

    @pytest.mark.parametrize(
        ("capability", "params", "path", "sent"),
        [
            ("porkbun.get_webhook", {"webhook_id": 7}, "/webhook/get/7", {}),
            (
                "porkbun.create_webhook",
                {"url": "https://hooks.example/p", "events": ["dns.*"]},
                "/webhook/create",
                {"url": "https://hooks.example/p", "events": ["dns.*"]},
            ),
            (
                "porkbun.update_webhook",
                {"webhook_id": 7, "status": "DISABLED"},
                "/webhook/update",
                {"id": 7, "status": "DISABLED"},
            ),
            (
                "porkbun.rotate_webhook_secret",
                {"webhook_id": 7},
                "/webhook/rotateSecret",
                {"id": 7},
            ),
        ],
    )
    def test_webhook_endpoint_secret_dropped(self, capability, params, path, sent):
        session = fake_session(
            [_success({"endpoint": {"id": 7, "status": "ACTIVE", "secret": "whsec_B"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert result["endpoint"] == {"id": 7, "status": "ACTIVE"}
        assert "whsec_B" not in str(result)
        call = _last_request(session)
        assert call.args[1].endswith(path)
        body = call.kwargs.get("json") or {}
        for key, value in sent.items():
            assert body[key] == value

    @pytest.mark.parametrize(
        ("capability", "params", "path"),
        [
            (
                "porkbun.setup_mailbox",
                {"domain": "example.com", "address": "me", "mailboxId": 3},
                "/email/setupMailbox/example.com",
            ),
            (
                "porkbun.create_mailbox",
                {
                    "domain": "example.com",
                    "address": "me",
                    "cost": 3600,
                    "agreeToTerms": "yes",
                    "idempotency_key": _IDEM,
                },
                "/email/createMailbox/example.com",
            ),
        ],
    )
    def test_generated_mailbox_password_dropped(self, capability, params, path):
        session = fake_session(
            [
                _success(
                    {
                        "mailbox": {"address": "me@example.com"},
                        "password": "Gen3rated!Secret",
                        "passwordGenerated": True,
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert "password" not in result
        assert "Gen3rated!Secret" not in str(result)
        assert result["mailbox"] == {"address": "me@example.com"}
        call = _last_request(session)
        assert call.args[1].endswith(path)
        assert call.kwargs["json"]["address"] == "me"


class TestValidation:
    def test_path_segment_rejects_traversal(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.list_dns_records", {"domain": "../account"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_path_segment_rejects_slash_in_subdomain(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.delete_glue_record",
                {"domain": "example.com", "subdomain": "ns1/../x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_wildcard_subdomain_kept_literal(self):
        session = fake_session([_success({"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.list_dns_records_by_type",
            {"domain": "example.com", "type": "A", "subdomain": "*"},
            _credentials(),
        )
        assert _last_request(session).args[1].endswith("/A/*")

    def test_check_domains_caps_at_25(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.check_domains",
                {"domains": [f"d{i}.com" for i in range(26)]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_contacts_needs_one_shape(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "porkbun.update_domain_contacts",
                {"domain": "example.com"},
                _credentials(),
            )
        with pytest.raises(ExecutionError):
            adapter.execute(
                "porkbun.update_domain_contacts",
                {
                    "domain": "example.com",
                    "contacts": {"tech": {}},
                    "contact": {"a": 1},
                },
                _credentials(),
            )

    def test_enable_auto_topup_needs_threshold(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.update_auto_topup", {"enabled": True}, _credentials()
            )
        assert "threshold" in exc.value.message

    def test_webhook_id_must_be_integer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.delete_webhook", {"webhook_id": "abc"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_revoke_wp_credentials_needs_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "porkbun.revoke_wp_credentials",
                {"domain": "example.com"},
                _credentials(),
            )

    def test_deploy_rejects_file_without_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "porkbun.deploy_hosting_files",
                {"domain": "example.com", "files": [{"path": "index.html"}]},
                _credentials(),
            )

    def test_glue_requires_ips(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "porkbun.create_glue_record",
                {"domain": "example.com", "subdomain": "ns1", "ips": []},
                _credentials(),
            )


class TestExtendedExistingCapabilities:
    def test_ping_returns_scopes(self):
        session = fake_session(
            [
                _success(
                    {
                        "yourIp": "203.0.113.7",
                        "credentialsValid": True,
                        "scopes": ["read", "dns"],
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("porkbun.ping", {}, _credentials())
        assert result["scopes"] == ["read", "dns"]
        assert result["credentials_valid"] is True

    def test_list_domains_filters(self):
        session = fake_session([_success({"domains": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.list_domains",
            {"expiringWithinDays": 30, "tlds": ["com"], "apiAccess": "yes"},
            _credentials(),
        )
        body = _last_request(session).kwargs["json"]
        assert body["expiringWithinDays"] == 30
        assert body["tlds"] == ["com"]
        assert body["apiAccess"] == "yes"

    def test_create_dns_record_notes(self):
        session = fake_session([_success({"id": "9"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.create_dns_record",
            {
                "domain": "example.com",
                "type": "SSHFP",
                "content": "1 1 abc",
                "notes": "host key",
            },
            _credentials(),
        )
        body = _last_request(session).kwargs["json"]
        assert body["notes"] == "host key"
        assert body["type"] == "SSHFP"

    def test_add_url_forward_redirect_type(self):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.add_url_forward",
            {
                "domain": "example.com",
                "location": "https://example.org",
                "type": "temporary",
                "redirectType": "307",
                "includePath": "no",
                "wildcard": "no",
            },
            _credentials(),
        )
        assert _last_request(session).kwargs["json"]["redirectType"] == "307"

    def test_tld_pricing_filter(self):
        session = fake_session(
            [_success({"pricing": {"io": {}}, "unsupported": ["zz"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.get_tld_pricing", {"tlds": ["io", "zz"]}, _credentials()
        )
        assert _last_request(session).kwargs["json"]["tlds"] == ["io", "zz"]
        assert result["unsupported"] == ["zz"]


class TestDescriptions:
    def test_param_descriptions_are_short_and_dash_free(self):
        def walk(node, cid):
            if isinstance(node, dict):
                text = node.get("description")
                if isinstance(text, str):
                    assert len(text) <= 100, (cid, text)
                    assert "—" not in text and "–" not in text, (cid, text)
                for value in node.values():
                    walk(value, cid)
            elif isinstance(node, list):
                for value in node:
                    walk(value, cid)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"], cap["capability_id"])


class TestCloudflareValidation:
    def test_create_record_needs_content_or_data(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.cloudflare_create_record",
                {"domain": "example.com", "type": "A"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_zone_settings_need_a_setting(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "porkbun.cloudflare_update_zone_settings",
                {"domain": "example.com", "dryRun": True},
                _credentials(),
            )

    def test_set_proxy_requires_boolean(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "porkbun.cloudflare_set_proxy",
                {"domain": "example.com", "enabled": "yes"},
                _credentials(),
            )

    def test_not_connected_code_is_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "status": "ERROR",
                        "code": "CLOUDFLARE_NOT_CONNECTED",
                        "message": "authorize first",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.cloudflare_list_records",
                {"domain": "example.com"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "CLOUDFLARE_NOT_CONNECTED" in exc.value.message


class TestNonJsonAndUncodedErrors:
    @pytest.mark.parametrize(
        ("status_code", "expected"),
        [(403, INVALID_TOKEN), (404, NOT_FOUND), (400, BAD_REQUEST)],
    )
    def test_html_error_body_maps_by_status(self, status_code, expected):
        session = fake_session(
            [FakeResponse(status_code, text="<html><body>Blocked</body></html>")]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.list_dns_records", {"domain": "example.com"}, _credentials()
            )
        assert exc.value.code == expected
        assert str(status_code) in exc.value.message

    def test_html_error_body_on_get_endpoint(self):
        session = fake_session([FakeResponse(404, text="<html>Not Found</html>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.get_domain", {"domain": "example.com"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_json_404_without_code_is_not_found(self):
        session = fake_session(
            [
                FakeResponse(
                    404,
                    json_body={"status": "ERROR", "message": "Record not found"},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.get_dns_record",
                {"domain": "example.com", "record_id": "5"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_non_json_success_status_is_upstream_error(self):
        session = fake_session([FakeResponse(200, text="<html>maintenance</html>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("porkbun.ping", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR


class TestRetryableCodes:
    def _register(self, body):
        session = fake_session([FakeResponse(400, json_body=body)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.register_domain",
                {
                    "domain": "fresh.com",
                    "cost": 1108,
                    "agreeToTerms": "yes",
                    "idempotency_key": _IDEM,
                },
                _credentials(),
            )
        return exc.value

    def test_order_failed_with_next_action_is_retryable(self):
        err = self._register(
            {
                "status": "ERROR",
                "code": "ORDER_FAILED",
                "message": "nothing was charged",
                "next_action": {"type": "retry", "retryable": True},
            }
        )
        assert err.code == UPSTREAM_ERROR
        assert err.retryable is True
        assert "ORDER_FAILED" in err.message

    def test_order_failed_without_next_action_is_retryable(self):
        err = self._register(
            {"status": "ERROR", "code": "ORDER_FAILED", "message": "retry"}
        )
        assert err.retryable is True

    def test_next_action_not_retryable_wins(self):
        err = self._register(
            {
                "status": "ERROR",
                "code": "ORDER_FAILED",
                "message": "change something first",
                "next_action": {"retryable": False},
            }
        )
        assert err.code == BAD_REQUEST
        assert err.retryable is False

    def test_unknown_code_retryable_by_next_action(self):
        err = self._register(
            {
                "status": "ERROR",
                "code": "PROVISIONING_NOT_READY",
                "message": "try again shortly",
                "next_action": {"retryable": True},
            }
        )
        assert err.code == UPSTREAM_ERROR
        assert err.retryable is True


class TestIdempotencyOnWrites:
    def test_generated_key_on_non_purchase_write(self):
        session = fake_session([_success({"id": "1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.create_dns_record",
            {"domain": "example.com", "type": "A", "content": "203.0.113.1"},
            _credentials(),
        )
        key = _last_request(session).kwargs["headers"]["Idempotency-Key"]
        assert len(key) == 36

    def test_retry_after_5xx_reuses_key(self):
        session = fake_session(
            [FakeResponse(502, text="bad gateway"), _success({"id": "1"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.create_webhook",
            {"url": "https://hooks.example.org/porkbun"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.kwargs["headers"]["Idempotency-Key"]
        assert (
            first.kwargs["headers"]["Idempotency-Key"]
            == second.kwargs["headers"]["Idempotency-Key"]
        )

    def test_each_call_gets_a_fresh_key(self):
        session = fake_session([_success(), _success()])
        adapter = _adapter_with(session)
        params = {"domain": "example.com", "record_id": "5"}
        adapter.execute("porkbun.delete_dns_record", params, _credentials())
        adapter.execute("porkbun.delete_dns_record", params, _credentials())
        first, second = session.request.call_args_list
        assert (
            first.kwargs["headers"]["Idempotency-Key"]
            != second.kwargs["headers"]["Idempotency-Key"]
        )


_DNS_WRITES: list[tuple[str, dict, str]] = [
    (
        "porkbun.create_dns_record",
        {"domain": "example.com", "type": "A", "content": "203.0.113.1"},
        "/dns/create/example.com",
    ),
    (
        "porkbun.update_dns_record",
        {
            "domain": "example.com",
            "record_id": "5",
            "type": "A",
            "content": "203.0.113.1",
        },
        "/dns/edit/example.com/5",
    ),
    (
        "porkbun.update_dns_records_by_type",
        {"domain": "example.com", "type": "A", "content": "203.0.113.1"},
        "/dns/editByNameType/example.com/A",
    ),
    (
        "porkbun.delete_dns_record",
        {"domain": "example.com", "record_id": "5"},
        "/dns/delete/example.com/5",
    ),
    (
        "porkbun.delete_dns_records_by_type",
        {"domain": "example.com", "type": "A", "subdomain": "www"},
        "/dns/deleteByNameType/example.com/A/www",
    ),
    (
        "porkbun.update_domain_nameservers",
        {"domain": "example.com", "ns": ["ns1.example.net", "ns2.example.net"]},
        "/domain/updateNs/example.com",
    ),
]

_OTHER_WRITES: list[tuple[str, dict]] = [
    (
        "porkbun.add_url_forward",
        {
            "domain": "example.com",
            "location": "https://example.org",
            "type": "permanent",
            "includePath": "no",
            "wildcard": "no",
        },
    ),
    ("porkbun.delete_url_forward", {"domain": "example.com", "forward_id": "7"}),
    (
        "porkbun.create_dnssec_record",
        {
            "domain": "example.com",
            "keyTag": "1",
            "alg": "13",
            "digestType": "2",
            "digest": "AB",
        },
    ),
    ("porkbun.delete_dnssec_record", {"domain": "example.com", "keyTag": "1"}),
    ("porkbun.delete_glue_record", {"domain": "example.com", "subdomain": "ns1"}),
]

_NOT_DELEGATED = "example.com is not delegated to Porkbun nameservers"


class TestWriteWarnings:
    @pytest.mark.parametrize(
        ("capability", "params"),
        [(c, p) for c, p, _ in _DNS_WRITES] + _OTHER_WRITES,
    )
    def test_warnings_pass_through(self, capability, params):
        session = fake_session([_success({"warnings": [_NOT_DELEGATED]})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert result["status"] == "SUCCESS"
        assert result["warnings"] == [_NOT_DELEGATED]

    def test_no_warnings_is_empty_list(self):
        session = fake_session([_success({"id": "9"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "porkbun.create_dns_record",
            {"domain": "example.com", "type": "A", "content": "203.0.113.1"},
            _credentials(),
        )
        assert result == {"id": "9", "status": "SUCCESS", "warnings": []}


class TestDnsDryRun:
    @pytest.mark.parametrize(("capability", "params", "path"), _DNS_WRITES)
    def test_dry_run_forwarded(self, capability, params, path):
        session = fake_session([_success({"wouldSucceed": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {**params, "dryRun": True}, _credentials())
        call = _last_request(session)
        assert call.args[0] == "POST"
        assert call.args[1] == API_BASE + path
        assert call.kwargs["json"]["dryRun"] is True
        assert result["wouldSucceed"] is True

    @pytest.mark.parametrize(("capability", "params", "path"), _DNS_WRITES)
    def test_dry_run_omitted_by_default(self, capability, params, path):
        session = fake_session([_success()])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert "dryRun" not in _last_request(session).kwargs["json"]
        assert "wouldSucceed" not in result

    @pytest.mark.parametrize(("capability", "params", "path"), _DNS_WRITES)
    def test_schema_declares_dry_run(self, capability, params, path):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        props = by_id[capability]["parameter_schema"]["properties"]
        assert props["dryRun"]["type"] == "boolean"


class TestTldValidation:
    @pytest.mark.parametrize("tld", ["...", ".", "..", ".co/uk"])
    def test_rejects_empty_or_bad_tld(self, tld):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "porkbun.get_registration_requirements", {"tld": tld}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_leading_dot_stripped(self):
        session = fake_session([_success({"tld": "us"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "porkbun.get_registration_requirements", {"tld": ".us"}, _credentials()
        )
        assert (
            _last_request(session)
            .args[1]
            .endswith("/domain/getRegistrationRequirements/us")
        )
