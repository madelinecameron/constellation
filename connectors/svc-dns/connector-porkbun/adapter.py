"""Porkbun connector adapter — pure business logic, no gRPC/proto.

Porkbun API v3. Auth: an API key + secret key pair. Write endpoints are POST
and take ``apikey`` + ``secretapikey`` in the JSON body; read-only endpoints
that Porkbun only serves over GET take the same pair as ``X-API-Key`` /
``X-Secret-API-Key`` headers. The adapter injects whichever form the call
needs.

Provider docs: https://porkbun.com/api/json/v3/documentation
OpenAPI spec: https://porkbun.com/api/json/v3/spec

Provider quirks worth knowing:

* Older endpoints answer HTTP 200 even on failure; newer ones use 4xx. Both
  carry ``{"status": "ERROR", "code": "...", "message": "..."}`` and the
  adapter classifies on that body rather than on the HTTP status.
* The biggest UX trap: each domain needs the per-domain "API Access" toggle
  flipped in the Porkbun UI in addition to the account-level API keys.
* Keys can be limited to permission scopes (read, dns, domains, email,
  hosting, purchase, funding, account). A call outside them fails with
  ``INSUFFICIENT_SCOPE``.
* SSL bundle endpoint returns private key material; treat as sensitive.
"""

import uuid
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.porkbun.com/api/json/v3"

DNS_RECORD_TYPES = [
    "A",
    "AAAA",
    "CNAME",
    "MX",
    "TXT",
    "NS",
    "SRV",
    "TLSA",
    "CAA",
    "ALIAS",
    "HTTPS",
    "SVCB",
    "SSHFP",
    "DS",
]

# Porkbun reports application errors on these statuses with a JSON body that
# names a stable ``code``; let them through so the body can be classified.
_ERROR_BODY_STATUSES = (400, 402, 403, 404, 409)

_STATUS_ERRORS = {403: INVALID_TOKEN, 404: NOT_FOUND}

# Codes Porkbun documents as "nothing was charged, retry", used when an error
# body carries no ``next_action.retryable``.
_RETRYABLE_CODES = {
    "ORDER_FAILED",
    "MPP_UNAVAILABLE",
    "CRYPTO_CHECKOUT_FAILED",
    "TOPUP_FAILED",
    "DNSSEC_INFO_UNAVAILABLE",
    "DNS_READ_FAILED",
}

_CLOUDFLARE_ZONE_SETTINGS = (
    "ssl",
    "always_use_https",
    "automatic_https_rewrites",
    "min_tls_version",
    "development_mode",
    "cache_level",
)

_CLOUDFLARE_RECORD_FIELDS = (
    "name",
    "content",
    "ttl",
    "priority",
    "proxied",
    "comment",
    "data",
    "dryRun",
)

_INVALID_CREDENTIAL_CODES = {
    "API_KEY_REQUIRED",
    "INVALID_API_KEYS_001",
    "INVALID_TOKEN",
    "INVALID_USER",
}


class PorkbunAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "porkbun.ping", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "porkbun.ping": self._ping,
            "porkbun.get_ip": self._get_ip,
            "porkbun.list_domains": self._list_domains,
            "porkbun.get_domain": self._get_domain,
            "porkbun.get_domain_nameservers": self._get_domain_nameservers,
            "porkbun.update_domain_nameservers": self._update_domain_nameservers,
            "porkbun.update_auto_renew": self._update_auto_renew,
            "porkbun.list_glue_records": self._list_glue_records,
            "porkbun.create_glue_record": self._create_glue_record,
            "porkbun.update_glue_record": self._update_glue_record,
            "porkbun.delete_glue_record": self._delete_glue_record,
            "porkbun.get_domain_contacts": self._get_domain_contacts,
            "porkbun.update_domain_contacts": self._update_domain_contacts,
            "porkbun.check_domain_availability": self._check_domain_availability,
            "porkbun.check_domains": self._check_domains,
            "porkbun.get_registration_requirements": self._get_registration_requirements,
            "porkbun.register_domain": self._register_domain,
            "porkbun.renew_domain": self._renew_domain,
            "porkbun.transfer_domain": self._transfer_domain,
            "porkbun.list_transfers": self._list_transfers,
            "porkbun.get_transfer": self._get_transfer,
            "porkbun.get_transfer_setup": self._get_transfer_setup,
            "porkbun.prepare_transfer": self._prepare_transfer,
            "porkbun.start_transfer": self._start_transfer,
            "porkbun.cancel_transfer": self._cancel_transfer,
            "porkbun.update_transfer_auth_code": self._update_transfer_auth_code,
            "porkbun.list_dns_records": self._list_dns_records,
            "porkbun.get_dns_record": self._get_dns_record,
            "porkbun.list_dns_records_by_type": self._list_dns_records_by_type,
            "porkbun.create_dns_record": self._create_dns_record,
            "porkbun.update_dns_record": self._update_dns_record,
            "porkbun.update_dns_records_by_type": self._update_dns_records_by_type,
            "porkbun.delete_dns_record": self._delete_dns_record,
            "porkbun.delete_dns_records_by_type": self._delete_dns_records_by_type,
            "porkbun.preflight_dns": self._preflight_dns,
            "porkbun.scan_dns": self._scan_dns,
            "porkbun.import_dns_records": self._import_dns_records,
            "porkbun.list_dns_restore_points": self._list_dns_restore_points,
            "porkbun.diff_dns_restore_point": self._diff_dns_restore_point,
            "porkbun.restore_dns": self._restore_dns,
            "porkbun.get_url_forward": self._get_url_forward,
            "porkbun.add_url_forward": self._add_url_forward,
            "porkbun.delete_url_forward": self._delete_url_forward,
            "porkbun.list_dnssec_records": self._list_dnssec_records,
            "porkbun.create_dnssec_record": self._create_dnssec_record,
            "porkbun.delete_dnssec_record": self._delete_dnssec_record,
            "porkbun.get_ssl_bundle": self._get_ssl_bundle,
            "porkbun.get_tld_pricing": self._get_tld_pricing,
            "porkbun.list_email_forwards": self._list_email_forwards,
            "porkbun.add_email_forward": self._add_email_forward,
            "porkbun.delete_email_forward": self._delete_email_forward,
            "porkbun.list_mailboxes": self._list_mailboxes,
            "porkbun.setup_mailbox": self._setup_mailbox,
            "porkbun.create_mailbox": self._create_mailbox,
            "porkbun.renew_mailbox": self._renew_mailbox,
            "porkbun.set_email_password": self._set_email_password,
            "porkbun.get_account_balance": self._get_account_balance,
            "porkbun.get_api_settings": self._get_api_settings,
            "porkbun.list_invoices": self._list_invoices,
            "porkbun.get_invoice": self._get_invoice,
            "porkbun.get_auto_topup": self._get_auto_topup,
            "porkbun.update_auto_topup": self._update_auto_topup,
            "porkbun.topup_account": self._topup_account,
            "porkbun.create_crypto_topup": self._create_crypto_topup,
            "porkbun.get_crypto_topup_status": self._get_crypto_topup_status,
            "porkbun.create_account_invite": self._create_account_invite,
            "porkbun.get_account_invite_status": self._get_account_invite_status,
            "porkbun.send_phone_verification": self._send_phone_verification,
            "porkbun.confirm_phone_verification": self._confirm_phone_verification,
            "porkbun.send_email_verification": self._send_email_verification,
            "porkbun.confirm_email_verification": self._confirm_email_verification,
            "porkbun.list_webhook_event_types": self._list_webhook_event_types,
            "porkbun.list_webhooks": self._list_webhooks,
            "porkbun.get_webhook": self._get_webhook,
            "porkbun.create_webhook": self._create_webhook,
            "porkbun.update_webhook": self._update_webhook,
            "porkbun.rotate_webhook_secret": self._rotate_webhook_secret,
            "porkbun.test_webhook": self._test_webhook,
            "porkbun.delete_webhook": self._delete_webhook,
            "porkbun.list_webhook_deliveries": self._list_webhook_deliveries,
            "porkbun.get_webhook_delivery": self._get_webhook_delivery,
            "porkbun.resend_webhook_delivery": self._resend_webhook_delivery,
            "porkbun.search_closeouts": self._search_closeouts,
            "porkbun.get_closeout": self._get_closeout,
            "porkbun.buy_closeout": self._buy_closeout,
            "porkbun.search_aftermarket": self._search_aftermarket,
            "porkbun.list_marketplace_domains": self._list_marketplace_domains,
            "porkbun.list_hosting_plans": self._list_hosting_plans,
            "porkbun.get_hosting": self._get_hosting,
            "porkbun.create_hosting": self._create_hosting,
            "porkbun.delete_hosting": self._delete_hosting,
            "porkbun.list_hosting_files": self._list_hosting_files,
            "porkbun.deploy_hosting_files": self._deploy_hosting_files,
            "porkbun.make_hosting_directory": self._make_hosting_directory,
            "porkbun.delete_hosting_file": self._delete_hosting_file,
            "porkbun.list_wp_credentials": self._list_wp_credentials,
            "porkbun.revoke_wp_credentials": self._revoke_wp_credentials,
            "porkbun.cloudflare_get_connection": self._cloudflare_get_connection,
            "porkbun.cloudflare_list_inventory": self._cloudflare_list_inventory,
            "porkbun.cloudflare_connect": self._cloudflare_connect,
            "porkbun.cloudflare_list_moves": self._cloudflare_list_moves,
            "porkbun.cloudflare_get_move": self._cloudflare_get_move,
            "porkbun.cloudflare_retry_move": self._cloudflare_retry_move,
            "porkbun.cloudflare_rollback_move": self._cloudflare_rollback_move,
            "porkbun.cloudflare_disconnect": self._cloudflare_disconnect,
            "porkbun.cloudflare_preview_move": self._cloudflare_preview_move,
            "porkbun.cloudflare_get_zone": self._cloudflare_get_zone,
            "porkbun.cloudflare_get_zone_settings": self._cloudflare_get_zone_settings,
            "porkbun.cloudflare_update_zone_settings": self._cloudflare_update_zone_settings,
            "porkbun.cloudflare_set_proxy": self._cloudflare_set_proxy,
            "porkbun.cloudflare_list_records": self._cloudflare_list_records,
            "porkbun.cloudflare_create_record": self._cloudflare_create_record,
            "porkbun.cloudflare_update_record": self._cloudflare_update_record,
            "porkbun.cloudflare_delete_record": self._cloudflare_delete_record,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing --------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        api_key = credentials.get("api_key")
        secret = credentials.get("secret_api_key")
        if not api_key or not secret:
            raise ExecutionError(
                BAD_REQUEST,
                "missing api_key or secret_api_key in credentials",
            )
        return self._http_factory(), {"apikey": api_key, "secretapikey": secret}

    def _call(
        self,
        credentials: dict,
        path: str,
        body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict:
        """POST to Porkbun, merge auth, classify the body-level status field.

        Every POST carries an Idempotency-Key so HTTPClient's retries on 5xx
        or a dropped connection replay the first result instead of repeating
        the write.
        """
        http, auth_body = self._http(credentials)
        payload: dict[str, Any] = dict(auth_body)
        if body:
            payload.update(body)
        headers = {
            "Accept": "application/json",
            "Idempotency-Key": str(idempotency_key or uuid.uuid4()),
        }
        resp = http.post(
            path,
            json=payload,
            headers=headers,
            extra_ok_statuses=_ERROR_BODY_STATUSES,
        )
        return _parse(resp)

    def _get(
        self,
        credentials: dict,
        path: str,
        query: dict[str, Any] | None = None,
    ) -> dict:
        """GET a read-only endpoint with header auth and classify the body."""
        http, auth_body = self._http(credentials)
        headers = {
            "Accept": "application/json",
            "X-API-Key": auth_body["apikey"],
            "X-Secret-API-Key": auth_body["secretapikey"],
        }
        kwargs: dict[str, Any] = {
            "headers": headers,
            "extra_ok_statuses": _ERROR_BODY_STATUSES,
        }
        if query:
            kwargs["params"] = query
        return _parse(http.get(path, **kwargs))

    # -- Account / verify -----------------------------------------------------

    def _ping(self, params: dict, credentials: dict) -> dict:
        data = self._call(credentials, "/ping")
        return {
            "status": data.get("status"),
            "your_ip": data.get("yourIp"),
            "credentials_valid": data.get("credentialsValid"),
            "scopes": data.get("scopes") or [],
        }

    def _get_ip(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "/ip")
        return {"your_ip": data.get("yourIp")}

    # -- Domains --------------------------------------------------------------

    def _list_domains(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("start") is not None:
            body["start"] = str(int(params["start"]))
        if params.get("includeLabels"):
            body["includeLabels"] = str(params["includeLabels"])
        body.update(
            _pick(
                params,
                (
                    "domain",
                    "nameContains",
                    "tlds",
                    "expiringWithinDays",
                    "addedAfter",
                    "addedBefore",
                    "createdAfter",
                    "createdBefore",
                    "expiresAfter",
                    "expiresBefore",
                    "autoRenew",
                    "apiAccess",
                    "sortName",
                    "sortDirection",
                ),
            )
        )
        data = self._call(credentials, "/domain/listAll", body)
        return {"domains": data.get("domains") or []}

    def _get_domain(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(
            credentials, f"/domain/get/{domain}", _pick(params, ("includeLabels",))
        )
        return {"domain": data.get("domain")}

    def _get_domain_nameservers(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/domain/getNs/{domain}")
        return {"ns": data.get("ns") or []}

    def _update_domain_nameservers(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        ns = _required(params, "ns")
        if not isinstance(ns, list) or not ns:
            raise ExecutionError(
                BAD_REQUEST, "ns must be a non-empty list of hostnames"
            )
        body: dict[str, Any] = {"ns": ns}
        body.update(_pick(params, ("dryRun",)))
        data = self._call(credentials, f"/domain/updateNs/{domain}", body)
        return _write_result(data)

    def _update_auto_renew(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"status": _required(params, "status")}
        body.update(_pick(params, ("domains",)))
        data = self._call(credentials, f"/domain/updateAutoRenew/{domain}", body)
        return {"results": data.get("results") or {}}

    def _list_glue_records(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/domain/getGlue/{domain}")
        return {"hosts": data.get("hosts") or []}

    def _create_glue_record(self, params: dict, credentials: dict) -> dict:
        return self._write_glue("createGlue", params, credentials)

    def _update_glue_record(self, params: dict, credentials: dict) -> dict:
        return self._write_glue("updateGlue", params, credentials)

    def _write_glue(self, action: str, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        subdomain = _seg(params, "subdomain")
        ips = _required(params, "ips")
        if not isinstance(ips, list) or not ips:
            raise ExecutionError(
                BAD_REQUEST, "ips must be a non-empty list of IP addresses"
            )
        data = self._call(
            credentials, f"/domain/{action}/{domain}/{subdomain}", {"ips": ips}
        )
        return _write_result(data)

    def _delete_glue_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        subdomain = _seg(params, "subdomain")
        path = f"/domain/deleteGlue/{domain}/{subdomain}"
        return _write_result(self._call(credentials, path))

    def _get_domain_contacts(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(credentials, f"/domain/getContacts/{domain}")
        return {"contacts": data.get("contacts") or {}}

    def _update_domain_contacts(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = _pick(
            params, ("contacts", "contact", "dryRun", "addressValidationChoice")
        )
        if not body.get("contacts") and not body.get("contact"):
            raise ExecutionError(BAD_REQUEST, "one of contacts or contact is required")
        if body.get("contacts") and body.get("contact"):
            raise ExecutionError(BAD_REQUEST, "send contacts or contact, not both")
        data = self._call(credentials, f"/domain/updateContacts/{domain}", body)
        return _payload(data)

    # -- Availability, registration and renewal -------------------------------

    def _check_domain_availability(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/domain/checkDomain/{domain}")
        return {"response": data.get("response") or {}}

    def _check_domains(self, params: dict, credentials: dict) -> dict:
        domains = _required(params, "domains")
        if not isinstance(domains, list) or not domains:
            raise ExecutionError(BAD_REQUEST, "domains must be a non-empty list")
        if len(domains) > 25:
            raise ExecutionError(BAD_REQUEST, "at most 25 domains per check")
        data = self._call(credentials, "/domain/checkDomain", {"domains": domains})
        return {
            "domains": data.get("domains") or {},
            "unresolved": data.get("unresolved") or [],
            "invalid": data.get("invalid") or [],
            "limits": data.get("limits") or {},
        }

    def _get_registration_requirements(self, params: dict, credentials: dict) -> dict:
        tld = _escape_segment(str(_required(params, "tld")).lstrip("."), "tld")
        data = self._get(credentials, f"/domain/getRegistrationRequirements/{tld}")
        return _payload(data)

    def _register_domain(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {
            "cost": _required(params, "cost"),
            "agreeToTerms": _required(params, "agreeToTerms"),
        }
        body.update(_pick(params, ("idnLanguage", "whoisPrivacy", "dryRun")))
        data = self._call(
            credentials,
            f"/domain/create/{domain}",
            body,
            idempotency_key=_required(params, "idempotency_key"),
        )
        return _payload(data)

    def _renew_domain(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"cost": _required(params, "cost")}
        body.update(_pick(params, ("dryRun",)))
        data = self._call(
            credentials,
            f"/domain/renew/{domain}",
            body,
            idempotency_key=_required(params, "idempotency_key"),
        )
        return _payload(data)

    # -- Inbound transfers ----------------------------------------------------

    def _transfer_domain(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {
            "authCode": _required(params, "authCode"),
            "cost": _required(params, "cost"),
        }
        body.update(_pick(params, ("holdForDnsSetup", "dryRun")))
        data = self._call(
            credentials,
            f"/domain/transfer/{domain}",
            body,
            idempotency_key=_required(params, "idempotency_key"),
        )
        return _payload(data)

    def _list_transfers(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "/domain/listTransfers")
        return {"transfers": data.get("transfers") or []}

    def _get_transfer(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(credentials, f"/domain/getTransfer/{domain}")
        return {"transfer": data.get("transfer")}

    def _get_transfer_setup(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(credentials, f"/domain/getTransferSetup/{domain}")
        return _payload(data)

    def _prepare_transfer(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/domain/prepareTransfer/{domain}")
        return _payload(data)

    def _start_transfer(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = _pick(params, ("force", "dryRun"))
        data = self._call(credentials, f"/domain/startTransfer/{domain}", body)
        return _payload(data)

    def _cancel_transfer(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/domain/cancelTransfer/{domain}")
        return _payload(data)

    def _update_transfer_auth_code(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"authCode": _required(params, "authCode")}
        data = self._call(credentials, f"/domain/updateTransferAuthCode/{domain}", body)
        return _payload(data)

    # -- DNS records ----------------------------------------------------------

    def _list_dns_records(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/dns/retrieve/{domain}")
        return {"records": data.get("records") or []}

    def _get_dns_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        record_id = _seg(params, "record_id")
        data = self._call(credentials, f"/dns/retrieve/{domain}/{record_id}")
        records = data.get("records") or []
        return {"record": records[0] if records else None}

    def _list_dns_records_by_type(self, params: dict, credentials: dict) -> dict:
        path = _name_type_path("retrieveByNameType", params)
        data = self._call(credentials, path)
        return {"records": data.get("records") or []}

    def _create_dns_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body: dict[str, Any] = {
            "type": _required(params, "type"),
            "content": _required(params, "content"),
        }
        for key in ("name", "ttl", "prio", "notes", "dryRun"):
            if params.get(key) is not None:
                body[key] = params[key]
        data = self._call(credentials, f"/dns/create/{domain}", body)
        return {"id": data.get("id"), **_write_result(data)}

    def _update_dns_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        record_id = _seg(params, "record_id")
        body: dict[str, Any] = {
            "type": _required(params, "type"),
            "content": _required(params, "content"),
        }
        for key in ("name", "ttl", "prio", "notes", "dryRun"):
            if params.get(key) is not None:
                body[key] = params[key]
        data = self._call(credentials, f"/dns/edit/{domain}/{record_id}", body)
        return _write_result(data)

    def _update_dns_records_by_type(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"content": _required(params, "content")}
        for key in ("ttl", "prio", "notes", "dryRun"):
            if params.get(key) is not None:
                body[key] = params[key]
        path = _name_type_path("editByNameType", params)
        return _write_result(self._call(credentials, path, body))

    def _delete_dns_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        record_id = _seg(params, "record_id")
        body = _pick(params, ("dryRun",))
        data = self._call(credentials, f"/dns/delete/{domain}/{record_id}", body)
        return _write_result(data)

    def _delete_dns_records_by_type(self, params: dict, credentials: dict) -> dict:
        path = _name_type_path("deleteByNameType", params)
        return _write_result(self._call(credentials, path, _pick(params, ("dryRun",))))

    # -- DNS safety: preflight, scan, import, restore points ------------------

    def _preflight_dns(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(
            credentials, f"/dns/preflight/{domain}", _pick(params, ("intent",))
        )
        return _payload(data)

    def _scan_dns(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(credentials, f"/dns/scan/{domain}")
        return {
            "record_count": data.get("recordCount"),
            "records": data.get("records") or [],
        }

    def _import_dns_records(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = _pick(params, ("records",))
        if "records" in body and (
            not isinstance(body["records"], list) or not body["records"]
        ):
            raise ExecutionError(
                BAD_REQUEST, "records must be a non-empty list when given"
            )
        if len(body.get("records") or []) > 500:
            raise ExecutionError(BAD_REQUEST, "at most 500 records per import")
        data = self._call(credentials, f"/dns/import/{domain}", body)
        return _payload(data)

    def _list_dns_restore_points(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(credentials, f"/dns/history/{domain}")
        return {"restore_points": data.get("restorePoints") or []}

    def _diff_dns_restore_point(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        snapshot_id = _seg(params, "snapshot_id")
        data = self._get(credentials, f"/dns/diff/{domain}/{snapshot_id}")
        return _payload(data)

    def _restore_dns(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"snapshotId": _int(params, "snapshot_id")}
        body.update(_pick(params, ("prune", "dryRun")))
        data = self._call(credentials, f"/dns/restore/{domain}", body)
        return _payload(data)

    # -- URL forwarding -------------------------------------------------------

    def _get_url_forward(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/domain/getUrlForwarding/{domain}")
        return {"forwards": data.get("forwards") or []}

    def _add_url_forward(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body: dict[str, Any] = {
            "location": _required(params, "location"),
            "type": _required(params, "type"),
            "includePath": _required(params, "includePath"),
            "wildcard": _required(params, "wildcard"),
        }
        for key in ("subdomain", "redirectType"):
            if params.get(key) is not None:
                body[key] = params[key]
        data = self._call(credentials, f"/domain/addUrlForward/{domain}", body)
        return _write_result(data)

    def _delete_url_forward(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        forward_id = _seg(params, "forward_id")
        path = f"/domain/deleteUrlForward/{domain}/{forward_id}"
        return _write_result(self._call(credentials, path))

    # -- DNSSEC ---------------------------------------------------------------

    def _list_dnssec_records(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/dns/getDnssecRecords/{domain}")
        return {"records": data.get("records") or []}

    def _create_dnssec_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body: dict[str, Any] = {
            "keyTag": _required(params, "keyTag"),
            "alg": _required(params, "alg"),
            "digestType": _required(params, "digestType"),
            "digest": _required(params, "digest"),
        }
        for key in (
            "maxSigLife",
            "keyDataFlags",
            "keyDataProtocol",
            "keyDataAlgo",
            "keyDataPubKey",
        ):
            if params.get(key) is not None:
                body[key] = params[key]
        data = self._call(credentials, f"/dns/createDnssecRecord/{domain}", body)
        return _write_result(data)

    def _delete_dnssec_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        key_tag = _seg(params, "keyTag")
        path = f"/dns/deleteDnssecRecord/{domain}/{key_tag}"
        return _write_result(self._call(credentials, path))

    # -- SSL & pricing --------------------------------------------------------

    def _get_ssl_bundle(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/ssl/retrieve/{domain}")
        # Porkbun returns the private key inline. Drop it before the
        # response reaches an agent — a leaked TLS private key lets an
        # attacker impersonate the domain outside our gateway. Operators
        # that genuinely need to deploy the cert should pull the bundle
        # through dedicated rotation tooling rather than an agent.
        # See specs/connector-response-scrubbing.md.
        bundle = {
            "certificatechain": data.get("certificatechain"),
            "privatekey": data.get("privatekey"),
            "publickey": data.get("publickey"),
        }
        return {"bundle": scrub.drop(bundle, ["privatekey"])}

    def _get_tld_pricing(self, params: dict, credentials: dict) -> dict:
        # Porkbun's /pricing/get does not require auth, but the helper still
        # injects api/secret keys harmlessly for consistency.
        data = self._call(credentials, "/pricing/get", _pick(params, ("tld", "tlds")))
        return {
            "pricing": data.get("pricing") or {},
            "unsupported": data.get("unsupported") or [],
        }

    # -- Email forwarding and hosting -----------------------------------------

    def _list_email_forwards(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/email/getForwards/{domain}")
        return {
            "forwards": data.get("forwards") or [],
            "limits": data.get("limits") or {},
            "dns_configured": data.get("dnsConfigured"),
        }

    def _add_email_forward(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {
            "address": _required(params, "address"),
            "forwardTo": _required(params, "forwardTo"),
        }
        body.update(_pick(params, ("confirmDnsChanges", "dryRun")))
        data = self._call(credentials, f"/email/addForward/{domain}", body)
        return _payload(data)

    def _delete_email_forward(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {
            "address": _required(params, "address"),
            "forwardTo": _required(params, "forwardTo"),
        }
        data = self._call(credentials, f"/email/deleteForward/{domain}", body)
        return _payload(data)

    def _list_mailboxes(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/email/getMailboxes/{domain}")
        return {
            "mailboxes": data.get("mailboxes") or [],
            "price": data.get("price") or {},
            "client_settings": data.get("clientSettings") or {},
        }

    def _setup_mailbox(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"address": _required(params, "address")}
        body.update(
            _pick(params, ("password", "mailboxId", "confirmDnsChanges", "dryRun"))
        )
        data = self._call(credentials, f"/email/setupMailbox/{domain}", body)
        # password: a generated mailbox password is a live credential.
        return scrub.drop(_payload(data), ["password"])

    def _create_mailbox(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {
            "address": _required(params, "address"),
            "cost": _required(params, "cost"),
            "agreeToTerms": _required(params, "agreeToTerms"),
        }
        body.update(_pick(params, ("password", "confirmDnsChanges", "dryRun")))
        data = self._call(
            credentials,
            f"/email/createMailbox/{domain}",
            body,
            idempotency_key=_required(params, "idempotency_key"),
        )
        # password: a generated mailbox password is a live credential.
        return scrub.drop(_payload(data), ["password"])

    def _renew_mailbox(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {
            "cost": _required(params, "cost"),
            "agreeToTerms": _required(params, "agreeToTerms"),
        }
        body.update(_pick(params, ("mailboxId", "address", "dryRun")))
        if "mailboxId" not in body and "address" not in body:
            raise ExecutionError(BAD_REQUEST, "one of mailboxId or address is required")
        data = self._call(
            credentials,
            f"/email/renewMailbox/{domain}",
            body,
            idempotency_key=_required(params, "idempotency_key"),
        )
        return _payload(data)

    def _set_email_password(self, params: dict, credentials: dict) -> dict:
        body = {
            "emailAddress": _required(params, "emailAddress"),
            "password": _required(params, "password"),
        }
        self._call(credentials, "/email/setPassword", body)
        return {"status": "SUCCESS"}

    # -- Account and billing --------------------------------------------------

    def _get_account_balance(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "/account/balance")
        return {"balance": data.get("balance"), "display": data.get("display")}

    def _get_api_settings(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "/account/apiSettings")
        return _payload(data)

    def _list_invoices(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            credentials, "/account/invoices", _pick(params, ("year", "start", "limit"))
        )
        return {
            "invoices": data.get("invoices") or [],
            "total": data.get("total"),
            "start": data.get("start"),
            "limit": data.get("limit"),
            "years": data.get("years") or [],
        }

    def _get_invoice(self, params: dict, credentials: dict) -> dict:
        order_id = _seg(params, "order_id")
        data = self._get(credentials, f"/account/invoice/{order_id}")
        return {"invoice": data.get("invoice")}

    def _get_auto_topup(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "/account/autoTopup")
        return _payload(data)

    def _update_auto_topup(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("enabled", "threshold", "amount", "dryRun"))
        if "enabled" not in body and "amount" not in body:
            raise ExecutionError(BAD_REQUEST, "one of enabled or amount is required")
        if body.get("enabled") is True and "threshold" not in body:
            raise ExecutionError(BAD_REQUEST, "threshold is required when enabling")
        data = self._call(credentials, "/account/autoTopup", body)
        return _payload(data)

    def _topup_account(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("amount", "dryRun"))
        data = self._call(
            credentials,
            "/account/topup",
            body,
            idempotency_key=_required(params, "idempotency_key"),
        )
        return _payload(data)

    def _create_crypto_topup(self, params: dict, credentials: dict) -> dict:
        body = {"amount": _required(params, "amount")}
        body.update(_pick(params, ("dryRun",)))
        data = self._call(
            credentials,
            "/account/topupCrypto",
            body,
            idempotency_key=params.get("idempotency_key"),
        )
        return _payload(data)

    def _get_crypto_topup_status(self, params: dict, credentials: dict) -> dict:
        checkout_id = _seg(params, "checkout_id")
        data = self._get(credentials, f"/account/topupCryptoStatus/{checkout_id}")
        return _payload(data)

    def _create_account_invite(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            credentials, "/account/invite", _pick(params, ("email", "returnUrl"))
        )
        return {
            "invite_token": data.get("inviteToken"),
            "invite_url": data.get("inviteUrl"),
            "expires": data.get("expires"),
        }

    def _get_account_invite_status(self, params: dict, credentials: dict) -> dict:
        data = self._get(
            credentials, "/account/inviteStatus", {"token": _required(params, "token")}
        )
        return {
            "invite_status": data.get("inviteStatus"),
            "new_account_id": data.get("newAccountId"),
        }

    def _send_phone_verification(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("channel", "dryRun"))
        data = self._call(credentials, "/account/verifyPhone/send", body)
        return _payload(data)

    def _confirm_phone_verification(self, params: dict, credentials: dict) -> dict:
        body = {"code": _required(params, "code")}
        data = self._call(credentials, "/account/verifyPhone/confirm", body)
        return _payload(data)

    def _send_email_verification(self, params: dict, credentials: dict) -> dict:
        data = self._call(credentials, "/account/verifyEmail/send")
        return _payload(data)

    def _confirm_email_verification(self, params: dict, credentials: dict) -> dict:
        body = {"code": _required(params, "code")}
        data = self._call(credentials, "/account/verifyEmail/confirm", body)
        return _payload(data)

    # -- Webhooks -------------------------------------------------------------

    def _list_webhook_event_types(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "/webhook/eventTypes")
        return {"event_types": data.get("eventTypes") or []}

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "/webhook/list")
        # secret: the HMAC signing key for webhook deliveries.
        endpoints = data.get("endpoints") or []
        return {"endpoints": [scrub.drop(e, ["secret"]) for e in endpoints]}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(params, "webhook_id")
        data = self._get(credentials, f"/webhook/get/{webhook_id}")
        # secret: the HMAC signing key for webhook deliveries.
        return {"endpoint": scrub.drop(data.get("endpoint"), ["secret"])}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        body = {"url": _required(params, "url")}
        body.update(_pick(params, ("events",)))
        data = self._call(credentials, "/webhook/create", body)
        # secret: the HMAC signing key for webhook deliveries.
        return {"endpoint": scrub.drop(data.get("endpoint"), ["secret"])}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"id": _int(params, "webhook_id")}
        body.update(_pick(params, ("url", "events", "status")))
        data = self._call(credentials, "/webhook/update", body)
        # secret: the HMAC signing key for webhook deliveries.
        return {"endpoint": scrub.drop(data.get("endpoint"), ["secret"])}

    def _rotate_webhook_secret(self, params: dict, credentials: dict) -> dict:
        body = {"id": _int(params, "webhook_id")}
        data = self._call(credentials, "/webhook/rotateSecret", body)
        # secret: the HMAC signing key for webhook deliveries.
        return {"endpoint": scrub.drop(data.get("endpoint"), ["secret"])}

    def _test_webhook(self, params: dict, credentials: dict) -> dict:
        body = {"id": _int(params, "webhook_id")}
        data = self._call(credentials, "/webhook/test", body)
        return {"event_id": data.get("eventId"), "message": data.get("message")}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        body = {"id": _int(params, "webhook_id")}
        self._call(credentials, "/webhook/delete", body)
        return {"status": "SUCCESS"}

    def _list_webhook_deliveries(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("endpointId", "status", "start", "limit"))
        data = self._get(credentials, "/webhook/deliveries", query)
        return {
            "deliveries": data.get("deliveries") or [],
            "total": data.get("total"),
            "start": data.get("start"),
            "limit": data.get("limit"),
        }

    def _get_webhook_delivery(self, params: dict, credentials: dict) -> dict:
        delivery_id = _seg(params, "delivery_id")
        data = self._get(credentials, f"/webhook/delivery/{delivery_id}")
        return {"delivery": data.get("delivery")}

    def _resend_webhook_delivery(self, params: dict, credentials: dict) -> dict:
        body = {"id": _int(params, "delivery_id")}
        data = self._call(credentials, "/webhook/resend", body)
        return {"delivery": data.get("delivery"), "message": data.get("message")}

    # -- Closeouts, aftermarket and marketplace -------------------------------

    def _search_closeouts(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            (
                "query",
                "tld",
                "nameLength",
                "ageMin",
                "ageMax",
                "priceMin",
                "priceMax",
                "sortName",
                "sortDirection",
                "start",
                "limit",
            ),
        )
        data = self._get(credentials, "/closeout/search", query)
        return {
            "closeouts": data.get("closeouts") or [],
            "count": data.get("count"),
            "total_available": data.get("totalAvailable"),
            "start": data.get("start"),
            "limit": data.get("limit"),
        }

    def _get_closeout(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(credentials, f"/closeout/get/{domain}")
        return {"available": data.get("available"), "closeout": data.get("closeout")}

    def _buy_closeout(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"cost": _required(params, "cost")}
        body.update(_pick(params, ("dryRun",)))
        data = self._call(
            credentials,
            f"/closeout/buy/{domain}",
            body,
            idempotency_key=_required(params, "idempotency_key"),
        )
        return _payload(data)

    def _search_aftermarket(self, params: dict, credentials: dict) -> dict:
        query = {"query": _required(params, "query")}
        query.update(
            _pick(params, ("tld", "saleType", "priceMin", "priceMax", "limit"))
        )
        data = self._get(credentials, "/aftermarket/search", query)
        return _payload(data)

    def _list_marketplace_domains(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            (
                "start",
                "limit",
                "query",
                "tlds",
                "sldLengthMin",
                "sldLengthMax",
                "sortName",
                "sortDirection",
            ),
        )
        data = self._call(credentials, "/marketplace/getAll", body)
        return {
            "domains": data.get("domains") or [],
            "count": data.get("count"),
            "filtered": data.get("filtered"),
        }

    # -- Hosting --------------------------------------------------------------

    def _list_hosting_plans(self, params: dict, credentials: dict) -> dict:
        data = self._get(credentials, "/hosting/plans")
        return {"plans": data.get("plans") or []}

    def _get_hosting(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(credentials, f"/hosting/get/{domain}")
        return {"hosting": data.get("hosting")}

    def _create_hosting(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {
            "sku": _required(params, "sku"),
            "acknowledgedCost": _required(params, "acknowledgedCost"),
            "agreeToTerms": _required(params, "agreeToTerms"),
        }
        body.update(_pick(params, ("agreeToNameserverChange", "dryRun")))
        data = self._call(
            credentials,
            f"/hosting/create/{domain}",
            body,
            idempotency_key=_required(params, "idempotency_key"),
        )
        return _payload(data)

    def _delete_hosting(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(credentials, f"/hosting/delete/{domain}")
        return {"status": "SUCCESS", "message": data.get("message")}

    def _list_hosting_files(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._call(
            credentials, f"/hosting/files/{domain}", _pick(params, ("path",))
        )
        return {"path": data.get("path"), "files": data.get("files") or []}

    def _deploy_hosting_files(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        files = _required(params, "files")
        if not isinstance(files, list) or not files:
            raise ExecutionError(BAD_REQUEST, "files must be a non-empty list")
        for item in files:
            if (
                not isinstance(item, dict)
                or not item.get("path")
                or "content" not in item
            ):
                raise ExecutionError(
                    BAD_REQUEST, "each file needs a path and base64 content"
                )
        data = self._call(credentials, f"/hosting/deploy/{domain}", {"files": files})
        return {
            "deployed": data.get("deployed") or [],
            "skipped": data.get("skipped") or [],
        }

    def _make_hosting_directory(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"path": _required(params, "path")}
        data = self._call(credentials, f"/hosting/makeDir/{domain}", body)
        return {"created": data.get("created")}

    def _delete_hosting_file(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"path": _required(params, "path")}
        body.update(_pick(params, ("recursive",)))
        data = self._call(credentials, f"/hosting/deleteFile/{domain}", body)
        return _payload(data)

    def _list_wp_credentials(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        data = self._get(
            credentials,
            f"/hosting/getWpCredentials/{domain}",
            _pick(params, ("wpUser",)),
        )
        return {
            "wp_user": data.get("wpUser"),
            "credentials": data.get("credentials") or [],
        }

    def _revoke_wp_credentials(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = _pick(params, ("uuid", "all", "wpUser", "dryRun"))
        if not body.get("uuid") and body.get("all") is not True:
            raise ExecutionError(BAD_REQUEST, "one of uuid or all=true is required")
        data = self._call(credentials, f"/hosting/deleteWpCredentials/{domain}", body)
        return _payload(data)

    # -- Cloudflare connect ---------------------------------------------------

    def _cloudflare_get_connection(self, params: dict, credentials: dict) -> dict:
        return _payload(self._get(credentials, "/cloudflare/getConnection"))

    def _cloudflare_list_inventory(self, params: dict, credentials: dict) -> dict:
        return _payload(self._get(credentials, "/cloudflare/inventory"))

    def _cloudflare_connect(self, params: dict, credentials: dict) -> dict:
        domains = _required(params, "domains")
        if not isinstance(domains, list) or not domains:
            raise ExecutionError(BAD_REQUEST, "domains must be a non-empty list")
        if len(domains) > 500:
            raise ExecutionError(BAD_REQUEST, "at most 500 domains per call")
        body: dict[str, Any] = {"domains": domains}
        body.update(_pick(params, ("dryRun",)))
        return _payload(self._call(credentials, "/cloudflare/connect", body))

    def _cloudflare_list_moves(self, params: dict, credentials: dict) -> dict:
        return _payload(self._get(credentials, "/cloudflare/getQueue"))

    def _cloudflare_get_move(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        return _payload(self._get(credentials, f"/cloudflare/get/{domain}"))

    def _cloudflare_retry_move(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = _pick(params, ("dryRun",))
        return _payload(self._call(credentials, f"/cloudflare/retry/{domain}", body))

    def _cloudflare_rollback_move(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = _pick(params, ("dryRun",))
        return _payload(self._call(credentials, f"/cloudflare/rollback/{domain}", body))

    def _cloudflare_disconnect(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("dryRun",))
        return _payload(self._call(credentials, "/cloudflare/disconnect", body))

    def _cloudflare_preview_move(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        return _payload(self._get(credentials, f"/cloudflare/preview/{domain}"))

    def _cloudflare_get_zone(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        return _payload(self._get(credentials, f"/cloudflare/getZone/{domain}"))

    def _cloudflare_get_zone_settings(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        return _payload(self._get(credentials, f"/cloudflare/getZoneSettings/{domain}"))

    def _cloudflare_update_zone_settings(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = _pick(params, _CLOUDFLARE_ZONE_SETTINGS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "at least one zone setting is required")
        body.update(_pick(params, ("dryRun",)))
        path = f"/cloudflare/setZoneSettings/{domain}"
        return _payload(self._call(credentials, path, body))

    def _cloudflare_set_proxy(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        enabled = _required(params, "enabled")
        if not isinstance(enabled, bool):
            raise ExecutionError(BAD_REQUEST, "enabled must be true or false")
        body: dict[str, Any] = {"enabled": enabled}
        body.update(_pick(params, ("records", "dryRun")))
        return _payload(self._call(credentials, f"/cloudflare/setProxy/{domain}", body))

    def _cloudflare_list_records(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        return _payload(self._get(credentials, f"/cloudflare/getRecords/{domain}"))

    def _cloudflare_create_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        body = {"type": _required(params, "type")}
        body.update(_pick(params, _CLOUDFLARE_RECORD_FIELDS))
        if "content" not in body and "data" not in body:
            raise ExecutionError(BAD_REQUEST, "one of content or data is required")
        path = f"/cloudflare/createRecord/{domain}"
        return _payload(self._call(credentials, path, body))

    def _cloudflare_update_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        record_id = _seg(params, "record_id")
        body = _pick(params, ("type", *_CLOUDFLARE_RECORD_FIELDS))
        path = f"/cloudflare/editRecord/{domain}/{record_id}"
        return _payload(self._call(credentials, path, body))

    def _cloudflare_delete_record(self, params: dict, credentials: dict) -> dict:
        domain = _seg(params, "domain")
        record_id = _seg(params, "record_id")
        body = _pick(params, ("dryRun",))
        path = f"/cloudflare/deleteRecord/{domain}/{record_id}"
        return _payload(self._call(credentials, path, body))


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str) -> str:
    """Return a required param escaped for use as one URL path segment."""
    return _escape_segment(_required(params, name), name)


def _escape_segment(value: Any, name: str) -> str:
    text = str(value)
    if text in ("", ".", "..") or any(c in text for c in "/\\?#"):
        raise ExecutionError(BAD_REQUEST, f"invalid value for {name}: {text!r}")
    return quote(text, safe="*@")


def _name_type_path(action: str, params: dict) -> str:
    domain = _seg(params, "domain")
    rtype = _seg(params, "type")
    path = f"/dns/{action}/{domain}/{rtype}"
    if params.get("subdomain"):
        path += f"/{_escape_segment(params['subdomain'], 'subdomain')}"
    return path


def _int(params: dict, name: str) -> int:
    value = _required(params, name)
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None


def _pick(params: dict, keys: tuple[str, ...]) -> dict[str, Any]:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _payload(data: dict) -> dict:
    return {k: v for k, v in data.items() if k != "status"}


def _write_result(data: dict) -> dict:
    result: dict[str, Any] = {
        "status": data.get("status") or "SUCCESS",
        "warnings": data.get("warnings") or [],
    }
    if "wouldSucceed" in data:
        result["wouldSucceed"] = data["wouldSucceed"]
    return result


def _parse(resp: Any) -> dict:
    """Decode a Porkbun response; non-JSON error bodies map by HTTP status."""
    status = resp.status_code
    if not resp.content:
        return _check(None, status)
    try:
        data = resp.json()
    except ValueError:
        if status >= 400:
            _raise_for_status(status, resp.text)
        raise ExecutionError(
            UPSTREAM_ERROR, f"porkbun returned a non-JSON body (HTTP {status})"
        ) from None
    return _check(data, status)


def _raise_for_status(status: int, message: str) -> None:
    code = _STATUS_ERRORS.get(status, BAD_REQUEST)
    raise ExecutionError(code, f"porkbun HTTP {status}: {(message or '')[:200]}")


def _check(resp: Any, http_status: int = 200) -> dict:
    data = resp or {}
    status = (data.get("status") or "").upper() if isinstance(data, dict) else ""
    if status == "SUCCESS" and http_status < 400:
        return data
    if not isinstance(data, dict):
        data = {}
    # Porkbun reports failures in the body; HTTPClient won't catch the 200s.
    _raise_for_porkbun_error(data.get("message", ""), data, http_status)
    # Defensive — unexpected status value.
    raise ExecutionError(
        UPSTREAM_ERROR,
        f"unexpected porkbun response: status={status!r} message={data.get('message')!r}",
    )


def _raise_for_porkbun_error(
    message: str, data: dict | None = None, http_status: int = 200
) -> None:
    """Map Porkbun's body-level ``code`` / ``message`` to an ExecutionError.

    Porkbun returns ``{"status": "ERROR", "code": "...", "message": "..."}``
    on either HTTP 200 or a 4xx. Stable ``code`` values are matched first;
    responses without one fall back to substring matching on ``message``.
    Order matters — most-specific first. A 4xx that matches nothing maps
    by its HTTP status.
    """
    code = str((data or {}).get("code") or "").upper()
    if code:
        _raise_for_porkbun_code(code, message, data or {})
    text = (message or "").lower()
    if "invalid api key" in text or "invalid api key pair" in text:
        raise ExecutionError(INVALID_TOKEN, message or "invalid api key")
    if "not opted in to api access" in text or "api access" in text:
        raise ExecutionError(BAD_REQUEST, _api_access_hint(message))
    if "too many requests" in text or "rate limit" in text:
        raise ExecutionError(RATE_LIMITED, message or "rate limited", retryable=True)
    if "must use https" in text:
        # Adapter always uses https; this would indicate a misconfiguration.
        raise ExecutionError(UPSTREAM_ERROR, message)
    if http_status >= 400:
        _raise_for_status(http_status, message)
    raise ExecutionError(UPSTREAM_ERROR, message or "porkbun returned ERROR")


def _raise_for_porkbun_code(code: str, message: str, data: dict) -> None:
    if code in _INVALID_CREDENTIAL_CODES:
        raise ExecutionError(INVALID_TOKEN, message or "invalid api key")
    if code == "API_ACCESS_DISABLED":
        raise ExecutionError(BAD_REQUEST, _api_access_hint(message))
    if code == "INSUFFICIENT_SCOPE":
        scope = data.get("requiredScope") or "required"
        raise ExecutionError(
            BAD_REQUEST,
            (
                f"the Porkbun API key lacks the '{scope}' permission; the account "
                "holder can grant it under porkbun.com Account > API Access. "
                f"Provider message: {message}"
            ),
        )
    if code == "RATE_LIMIT_EXCEEDED":
        raise ExecutionError(RATE_LIMITED, message or "rate limited", retryable=True)
    if code == "IDEMPOTENCY_KEY_IN_USE":
        raise ExecutionError(
            UPSTREAM_ERROR, message or "request in flight", retryable=True
        )
    next_action = data.get("next_action")
    retryable = next_action.get("retryable") if isinstance(next_action, dict) else None
    if retryable is None:
        retryable = code in _RETRYABLE_CODES
    if retryable is True:
        detail = f"{code}: {message}" if message else code
        raise ExecutionError(UPSTREAM_ERROR, detail, retryable=True)
    if code.endswith("_NOT_FOUND"):
        raise ExecutionError(NOT_FOUND, message or code)
    raise ExecutionError(BAD_REQUEST, f"{code}: {message}" if message else code)


def _api_access_hint(message: str) -> str:
    return (
        "domain is not opted in to API access — enable the "
        "'API Access' toggle on the domain's detail page in the "
        "Porkbun UI (porkbun.com → Account → Domain Management → "
        "<domain> → Details). Provider message: "
        f"{message}"
    )
