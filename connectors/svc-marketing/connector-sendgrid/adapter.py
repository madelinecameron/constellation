"""SendGrid REST v3 connector adapter — pure business logic, no gRPC/proto."""

import copy
import string
from dataclasses import dataclass
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
    scrub,
)


SENDGRID_BASE_URL = "https://api.sendgrid.com/v3"


def _seg(value) -> str:
    raw = str(value)
    if raw in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path identifier: {raw!r}")
    return quote(raw, safe="")


def _path_fields(template: str) -> list[str]:
    return [f for _, f, _, _ in string.Formatter().parse(template) if f]


def _fill_path(template: str, params: dict) -> tuple[str, dict]:
    values = {}
    ids = {}
    for field in _path_fields(template):
        value = params.get(field)
        if value is None or value == "":
            raise ExecutionError(BAD_REQUEST, f"{field} is required")
        ids[field] = value
        values[field] = _seg(value)
    return template.format(**values), ids


def _query_value(value, explode: bool):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list) and not explode:
        return ",".join(str(item) for item in value)
    return value


def _scrub(payload, keys: tuple[str, ...]):
    if isinstance(payload, list):
        return [_scrub(item, keys) for item in payload]
    if isinstance(payload, dict):
        return {k: _scrub(v, keys) for k, v in scrub.drop(payload, keys).items()}
    return payload


class SendGridAdapter:
    def __init__(self, http: HTTPClient | None = None):
        self.http = http or HTTPClient(base_url=SENDGRID_BASE_URL)
        self.http_once = copy.copy(self.http)
        self.http_once.max_retries = 0

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "sendgrid.send_mail": self._send_mail,
            "sendgrid.list_templates": self._list_templates,
            "sendgrid.get_template": self._get_template,
            "sendgrid.list_contacts": self._list_contacts,
            "sendgrid.add_contacts": self._add_contacts,
            "sendgrid.list_lists": self._list_lists,
            "sendgrid.get_list": self._get_list,
            "sendgrid.list_suppressions": self._list_suppressions,
            "sendgrid.get_email_stats": self._get_email_stats,
            "sendgrid.list_senders": self._list_senders,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = ROUTES.get(capability)
        if route:
            return self._run_route(route, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "sendgrid.list_scopes", credentials)

    def _run_route(self, route: "_Route", params: dict, credentials: dict) -> dict:
        path, ids = _fill_path(route.path, params)
        missing = [f for f in route.required if params.get(f) in (None, "", [])]
        if missing:
            raise ExecutionError(BAD_REQUEST, f"{', '.join(missing)} is required")

        headers = self._auth_headers(credentials)
        subuser = params.get("on_behalf_of")
        if route.obo and subuser:
            if any(c in str(subuser) for c in "\r\n"):
                raise ExecutionError(BAD_REQUEST, "on_behalf_of must be a single line")
            headers["on-behalf-of"] = str(subuser)

        wire = dict(route.rename)
        query = {
            wire.get(name, name): _query_value(params[name], name in route.explode)
            for name in route.query
            if params.get(name) is not None
        }
        body = None
        if route.raw:
            body = params[route.raw]
        elif route.body:
            body = {
                wire.get(name, name): params[name]
                for name in route.body
                if params.get(name) is not None
            }

        http = self.http_once if route.once else self.http
        resp = http.request(
            route.method, path, headers=headers, params=query or None, json=body
        )
        if route.shape == "text":
            return {route.key: resp.text}
        if route.shape == "delete":
            return {"deleted": True, **ids}
        if route.shape == "action":
            return {route.key: True, **ids}

        data = resp.json() if resp.content else {}
        if route.scrub:
            data = _scrub(data, route.scrub)
        if route.shape == "list":
            if isinstance(data, list):
                return {route.key: data}
            result = {route.key: data.get(route.src, [])}
            for name in route.extra + ("_metadata",):
                if name in data:
                    result[name] = data[name]
            return result
        if route.shape == "first":
            items = data.get(route.src) or [{}]
            return {route.key: items[0]}
        if route.shape == "unwrap":
            return {route.key: data.get(route.src, {})}
        return {route.key: data}

    def _auth_headers(self, credentials: dict) -> dict:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(INVALID_TOKEN, "api_key is required")
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    # ── Mail send ────────────────────────────────────────────────────

    def _send_mail(self, params: dict, credentials: dict) -> dict:
        from_email = params.get("from_email")
        to = params.get("to")
        if not from_email:
            raise ExecutionError(BAD_REQUEST, "from_email is required")
        if not to:
            raise ExecutionError(
                BAD_REQUEST, "to is required (list of recipient emails)"
            )

        template_id = params.get("template_id")
        subject = params.get("subject")
        content = params.get("content")
        if not template_id and not (subject and content):
            raise ExecutionError(
                BAD_REQUEST,
                "either template_id, or both subject and content, are required",
            )

        recipients = [{"email": addr} for addr in to]
        personalization: dict = {"to": recipients}
        dynamic_template_data = params.get("dynamic_template_data")
        if dynamic_template_data:
            personalization["dynamic_template_data"] = dynamic_template_data
        if subject and not template_id:
            personalization["subject"] = subject

        body: dict = {
            "personalizations": [personalization],
            "from": {"email": from_email},
        }
        from_name = params.get("from_name")
        if from_name:
            body["from"]["name"] = from_name
        reply_to = params.get("reply_to")
        if reply_to:
            body["reply_to"] = {"email": reply_to}
        if template_id:
            body["template_id"] = template_id
        else:
            body["subject"] = subject
            content_type = params.get("content_type", "text/plain")
            body["content"] = [{"type": content_type, "value": content}]
        for name in ("batch_id", "send_at"):
            if params.get(name) is not None:
                body[name] = params[name]

        resp = self.http.post(
            "/mail/send", headers=self._auth_headers(credentials), json=body
        )
        return {
            "accepted": True,
            "message_id": resp.headers.get("X-Message-Id"),
            "status_code": resp.status_code,
        }

    # ── Templates ────────────────────────────────────────────────────

    def _list_templates(self, params: dict, credentials: dict) -> dict:
        query = {
            "generations": params.get("generations", "dynamic"),
            "page_size": params.get("page_size", 50),
        }
        data = self.http.get_json(
            "/templates", headers=self._auth_headers(credentials), params=query
        )
        return {"templates": data.get("result", [])}

    def _get_template(self, params: dict, credentials: dict) -> dict:
        template_id = params.get("template_id")
        if not template_id:
            raise ExecutionError(BAD_REQUEST, "template_id is required")
        data = self.http.get_json(
            f"/templates/{_seg(template_id)}", headers=self._auth_headers(credentials)
        )
        return {"template": data}

    # ── Contacts ─────────────────────────────────────────────────────

    def _list_contacts(self, params: dict, credentials: dict) -> dict:
        data = self.http.get_json(
            "/marketing/contacts", headers=self._auth_headers(credentials)
        )
        return {
            "contacts": data.get("result", []),
            "contact_count": data.get("contact_count", 0),
        }

    def _add_contacts(self, params: dict, credentials: dict) -> dict:
        contacts = params.get("contacts")
        if not contacts:
            raise ExecutionError(BAD_REQUEST, "contacts is required (non-empty list)")
        body: dict = {"contacts": contacts}
        list_ids = params.get("list_ids")
        if list_ids:
            body["list_ids"] = list_ids
        data = self.http.request(
            "PUT",
            "/marketing/contacts",
            headers=self._auth_headers(credentials),
            json=body,
        ).json()
        return {"job_id": data.get("job_id")}

    # ── Lists ────────────────────────────────────────────────────────

    def _list_lists(self, params: dict, credentials: dict) -> dict:
        query = {"page_size": params.get("page_size", 100)}
        data = self.http.get_json(
            "/marketing/lists", headers=self._auth_headers(credentials), params=query
        )
        return {"lists": data.get("result", [])}

    def _get_list(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        if not list_id:
            raise ExecutionError(BAD_REQUEST, "list_id is required")
        data = self.http.get_json(
            f"/marketing/lists/{_seg(list_id)}",
            headers=self._auth_headers(credentials),
            params={
                "contact_sample": _query_value(
                    params.get("contact_sample", False), False
                )
            },
        )
        return {"list": data}

    # ── Suppressions ─────────────────────────────────────────────────

    def _list_suppressions(self, params: dict, credentials: dict) -> dict:
        query = {
            "limit": params.get("limit", 100),
            "offset": params.get("offset", 0),
        }
        start_time = params.get("start_time")
        end_time = params.get("end_time")
        if start_time is not None:
            query["start_time"] = start_time
        if end_time is not None:
            query["end_time"] = end_time
        data = self.http.get_json(
            "/asm/suppressions/global",
            headers=self._auth_headers(credentials),
            params=query,
        )
        # Global suppression endpoint returns a list directly.
        return {
            "suppressions": data if isinstance(data, list) else data.get("result", [])
        }

    # ── Stats ────────────────────────────────────────────────────────

    def _get_email_stats(self, params: dict, credentials: dict) -> dict:
        start_date = params.get("start_date")
        if not start_date:
            raise ExecutionError(BAD_REQUEST, "start_date is required (YYYY-MM-DD)")
        query = {
            "start_date": start_date,
            "aggregated_by": params.get("aggregated_by", "day"),
        }
        end_date = params.get("end_date")
        if end_date:
            query["end_date"] = end_date
        data = self.http.get_json(
            "/stats", headers=self._auth_headers(credentials), params=query
        )
        return {"stats": data if isinstance(data, list) else data.get("result", [])}

    # ── Senders ──────────────────────────────────────────────────────

    def _list_senders(self, params: dict, credentials: dict) -> dict:
        data = self.http.get_json(
            "/marketing/senders", headers=self._auth_headers(credentials)
        )
        return {
            "senders": data.get("results", data) if isinstance(data, dict) else data
        }


# ── Declarative routes ───────────────────────────────────────────────
#
# Each route maps a capability to one REST v3 call. Path placeholders are
# filled from params and URL-quoted. Only the listed query and body params are
# forwarded; ``rename`` maps a param name to its wire name, and ``raw`` sends
# one param as the whole JSON body. ``obo`` routes accept ``on_behalf_of``,
# sent as the on-behalf-of header to act as a subuser. List query values are
# sent comma-separated unless named in ``explode`` (repeated keys), and
# booleans as lowercase true/false. ``once`` routes buy resources and are
# never retried, since SendGrid has no idempotency key.


@dataclass(frozen=True)
class _Route:
    method: str
    path: str
    shape: str
    key: str
    src: str = ""
    query: tuple[str, ...] = ()
    body: tuple[str, ...] = ()
    raw: str = ""
    required: tuple[str, ...] = ()
    rename: tuple[tuple[str, str], ...] = ()
    extra: tuple[str, ...] = ()
    scrub: tuple[str, ...] = ()
    obo: bool = False
    explode: tuple[str, ...] = ()
    once: bool = False


ROUTES: dict[str, _Route] = {
    "sendgrid.create_alert": _Route(
        "POST",
        "/alerts",
        "item",
        "alert",
        body=("type", "email_to", "frequency", "percentage"),
        required=("type", "email_to"),
        obo=True,
    ),
    "sendgrid.list_alerts": _Route("GET", "/alerts", "list", "alerts", obo=True),
    "sendgrid.get_alert": _Route(
        "GET", "/alerts/{alert_id}", "item", "alert", obo=True
    ),
    "sendgrid.update_alert": _Route(
        "PATCH",
        "/alerts/{alert_id}",
        "item",
        "alert",
        body=("email_to", "frequency", "percentage"),
        obo=True,
    ),
    "sendgrid.delete_alert": _Route(
        "DELETE", "/alerts/{alert_id}", "delete", "", obo=True
    ),
    "sendgrid.list_api_keys": _Route(
        "GET", "/api_keys", "list", "api_keys", src="result", query=("limit",), obo=True
    ),
    "sendgrid.get_api_key": _Route(
        "GET", "/api_keys/{api_key_id}", "first", "api_key", src="result", obo=True
    ),
    "sendgrid.rename_api_key": _Route(
        "PATCH",
        "/api_keys/{api_key_id}",
        "item",
        "api_key",
        body=("name",),
        required=("name",),
        obo=True,
    ),
    "sendgrid.update_api_key": _Route(
        "PUT",
        "/api_keys/{api_key_id}",
        "item",
        "api_key",
        body=("name", "scopes"),
        required=("name",),
        obo=True,
    ),
    "sendgrid.delete_api_key": _Route(
        "DELETE", "/api_keys/{api_key_id}", "delete", "", obo=True
    ),
    "sendgrid.list_authenticated_domains": _Route(
        "GET",
        "/whitelabel/domains",
        "list",
        "domains",
        query=("limit", "offset", "exclude_subusers", "username", "domain"),
        obo=True,
    ),
    "sendgrid.create_authenticated_domain": _Route(
        "POST",
        "/whitelabel/domains",
        "item",
        "domain",
        body=(
            "domain",
            "subdomain",
            "username",
            "ips",
            "custom_spf",
            "default",
            "automatic_security",
            "custom_dkim_selector",
            "region",
        ),
        required=("domain",),
        obo=True,
    ),
    "sendgrid.get_authenticated_domain": _Route(
        "GET", "/whitelabel/domains/{domain_id}", "item", "domain", obo=True
    ),
    "sendgrid.update_authenticated_domain": _Route(
        "PATCH",
        "/whitelabel/domains/{domain_id}",
        "item",
        "domain",
        body=("default", "custom_spf"),
        obo=True,
    ),
    "sendgrid.delete_authenticated_domain": _Route(
        "DELETE", "/whitelabel/domains/{domain_id}", "delete", "", obo=True
    ),
    "sendgrid.validate_authenticated_domain": _Route(
        "POST",
        "/whitelabel/domains/{domain_id}/validate",
        "item",
        "validation",
        obo=True,
    ),
    "sendgrid.add_authenticated_domain_ip": _Route(
        "POST",
        "/whitelabel/domains/{domain_id}/ips",
        "item",
        "domain",
        body=("ip",),
        required=("ip",),
        obo=True,
    ),
    "sendgrid.remove_authenticated_domain_ip": _Route(
        "DELETE", "/whitelabel/domains/{domain_id}/ips/{ip}", "item", "domain", obo=True
    ),
    "sendgrid.get_default_authenticated_domain": _Route(
        "GET",
        "/whitelabel/domains/default",
        "list",
        "domains",
        query=("domain",),
        obo=True,
    ),
    "sendgrid.associate_authenticated_domain_subuser": _Route(
        "POST",
        "/whitelabel/domains/{domain_id}/subuser",
        "item",
        "domain",
        body=("username",),
        required=("username",),
    ),
    "sendgrid.associate_authenticated_domain_subusers": _Route(
        "POST",
        "/whitelabel/domains/{domain_id}/subuser:add",
        "item",
        "domain",
        body=("username",),
        required=("username",),
    ),
    "sendgrid.disassociate_authenticated_domain_subuser": _Route(
        "DELETE",
        "/whitelabel/domains/{domain_id}/subuser",
        "delete",
        "",
        query=("username",),
    ),
    "sendgrid.get_subuser_authenticated_domain": _Route(
        "GET",
        "/whitelabel/domains/subuser",
        "item",
        "domain",
        query=("username",),
        required=("username",),
    ),
    "sendgrid.list_subuser_authenticated_domains": _Route(
        "GET",
        "/whitelabel/domains/subuser/all",
        "list",
        "domains",
        query=("username",),
        required=("username",),
    ),
    "sendgrid.disassociate_subuser_authenticated_domains": _Route(
        "DELETE", "/whitelabel/domains/subuser", "delete", "", query=("username",)
    ),
    "sendgrid.email_dns_records": _Route(
        "POST",
        "/whitelabel/dns/email",
        "action",
        "sent",
        body=("link_id", "domain_id", "email", "message"),
        required=("link_id", "domain_id", "email"),
    ),
    "sendgrid.list_branded_links": _Route(
        "GET", "/whitelabel/links", "list", "links", query=("limit",), obo=True
    ),
    "sendgrid.create_branded_link": _Route(
        "POST",
        "/whitelabel/links",
        "item",
        "link",
        body=("domain", "subdomain", "default", "region"),
        required=("domain",),
        obo=True,
    ),
    "sendgrid.get_branded_link": _Route(
        "GET", "/whitelabel/links/{link_id}", "item", "link", obo=True
    ),
    "sendgrid.update_branded_link": _Route(
        "PATCH",
        "/whitelabel/links/{link_id}",
        "item",
        "link",
        body=("default",),
        obo=True,
    ),
    "sendgrid.delete_branded_link": _Route(
        "DELETE", "/whitelabel/links/{link_id}", "delete", "", obo=True
    ),
    "sendgrid.validate_branded_link": _Route(
        "POST", "/whitelabel/links/{link_id}/validate", "item", "validation", obo=True
    ),
    "sendgrid.get_default_branded_link": _Route(
        "GET", "/whitelabel/links/default", "item", "link", query=("domain",), obo=True
    ),
    "sendgrid.associate_branded_link_subuser": _Route(
        "POST",
        "/whitelabel/links/{link_id}/subuser",
        "item",
        "link",
        body=("username",),
    ),
    "sendgrid.get_subuser_branded_link": _Route(
        "GET",
        "/whitelabel/links/subuser",
        "item",
        "link",
        query=("username",),
        required=("username",),
    ),
    "sendgrid.disassociate_branded_link_subuser": _Route(
        "DELETE",
        "/whitelabel/links/subuser",
        "delete",
        "",
        query=("username",),
        required=("username",),
    ),
    "sendgrid.list_reverse_dns": _Route(
        "GET",
        "/whitelabel/ips",
        "list",
        "reverse_dns",
        query=("limit", "offset", "ip"),
        obo=True,
    ),
    "sendgrid.create_reverse_dns": _Route(
        "POST",
        "/whitelabel/ips",
        "item",
        "reverse_dns",
        body=("ip", "subdomain", "domain"),
        required=("ip", "domain"),
        obo=True,
    ),
    "sendgrid.get_reverse_dns": _Route(
        "GET", "/whitelabel/ips/{reverse_dns_id}", "item", "reverse_dns", obo=True
    ),
    "sendgrid.delete_reverse_dns": _Route(
        "DELETE", "/whitelabel/ips/{reverse_dns_id}", "delete", "", obo=True
    ),
    "sendgrid.validate_reverse_dns": _Route(
        "POST",
        "/whitelabel/ips/{reverse_dns_id}/validate",
        "item",
        "validation",
        obo=True,
    ),
    "sendgrid.list_messages": _Route(
        "GET",
        "/messages",
        "list",
        "messages",
        src="messages",
        query=("query", "limit"),
        required=("query",),
    ),
    "sendgrid.get_message": _Route("GET", "/messages/{msg_id}", "item", "message"),
    "sendgrid.request_messages_csv": _Route(
        "POST", "/messages/download", "item", "request", query=("query",)
    ),
    "sendgrid.get_messages_csv_download": _Route(
        "GET", "/messages/download/{download_uuid}", "item", "download"
    ),
    "sendgrid.search_email_logs": _Route(
        "POST",
        "/logs",
        "list",
        "messages",
        src="messages",
        body=("query", "limit", "subusers"),
    ),
    "sendgrid.get_email_log": _Route(
        "GET", "/logs/{sg_message_id}", "item", "message", query=("subuser",)
    ),
    "sendgrid.validate_email": _Route(
        "POST",
        "/validations/email",
        "unwrap",
        "result",
        src="result",
        body=("email", "source"),
        required=("email",),
    ),
    "sendgrid.list_email_validation_jobs": _Route(
        "GET", "/validations/email/jobs", "list", "jobs", src="result"
    ),
    "sendgrid.get_email_validation_job": _Route(
        "GET", "/validations/email/jobs/{job_id}", "unwrap", "job", src="result"
    ),
    "sendgrid.get_enforced_tls": _Route(
        "GET", "/user/settings/enforced_tls", "item", "settings", obo=True
    ),
    "sendgrid.update_enforced_tls": _Route(
        "PATCH",
        "/user/settings/enforced_tls",
        "item",
        "settings",
        body=("require_tls", "require_valid_cert", "version"),
        obo=True,
    ),
    # Drop write_key: Segment write key echoed in integration properties.
    "sendgrid.list_integrations": _Route(
        "GET",
        "/marketing/integrations",
        "list",
        "integrations",
        src="result",
        scrub=("write_key",),
    ),
    # Drop write_key: Segment write key echoed in integration properties.
    "sendgrid.create_integration": _Route(
        "POST",
        "/marketing/integrations",
        "item",
        "integration",
        body=("destination", "filters", "properties", "label"),
        required=("destination", "filters", "properties"),
        scrub=("write_key",),
    ),
    # Drop write_key: Segment write key echoed in integration properties.
    "sendgrid.get_integration": _Route(
        "GET",
        "/marketing/integrations/{integration_id}",
        "item",
        "integration",
        scrub=("write_key",),
    ),
    # Drop write_key: Segment write key echoed in integration properties.
    "sendgrid.update_integration": _Route(
        "PATCH",
        "/marketing/integrations/{integration_id}",
        "item",
        "integration",
        body=("destination", "filters", "properties", "label"),
        scrub=("write_key",),
    ),
    "sendgrid.delete_integrations": _Route(
        "DELETE",
        "/marketing/integrations",
        "delete",
        "",
        query=("ids",),
        required=("ids",),
    ),
    "sendgrid.list_access_activity": _Route(
        "GET",
        "/access_settings/activity",
        "list",
        "activity",
        src="result",
        query=("limit",),
        obo=True,
    ),
    "sendgrid.list_allowed_ips": _Route(
        "GET",
        "/access_settings/whitelist",
        "list",
        "allowed_ips",
        src="result",
        obo=True,
    ),
    "sendgrid.add_allowed_ips": _Route(
        "POST",
        "/access_settings/whitelist",
        "list",
        "allowed_ips",
        src="result",
        body=("ips",),
        required=("ips",),
        obo=True,
    ),
    "sendgrid.get_allowed_ip": _Route(
        "GET",
        "/access_settings/whitelist/{rule_id}",
        "first",
        "allowed_ip",
        src="result",
        obo=True,
    ),
    "sendgrid.delete_allowed_ips": _Route(
        "DELETE", "/access_settings/whitelist", "delete", "", body=("ids",), obo=True
    ),
    "sendgrid.delete_allowed_ip": _Route(
        "DELETE", "/access_settings/whitelist/{rule_id}", "delete", "", obo=True
    ),
    "sendgrid.list_send_ips": _Route(
        "GET",
        "/send_ips/ips",
        "list",
        "ips",
        src="result",
        query=(
            "ip",
            "limit",
            "after_key",
            "before_key",
            "is_leased",
            "is_enabled",
            "is_parent_assigned",
            "pool",
            "start_added_at",
            "end_added_at",
            "region",
            "include_region",
        ),
    ),
    "sendgrid.add_send_ip": _Route(
        "POST",
        "/send_ips/ips",
        "item",
        "ip",
        body=(
            "is_auto_warmup",
            "is_parent_assigned",
            "subusers",
            "region",
            "include_region",
        ),
        required=("is_auto_warmup", "is_parent_assigned"),
        once=True,
    ),
    "sendgrid.get_send_ip": _Route(
        "GET", "/send_ips/ips/{ip}", "item", "ip", query=("include_region",)
    ),
    "sendgrid.update_send_ip": _Route(
        "PATCH",
        "/send_ips/ips/{ip}",
        "item",
        "ip",
        body=("is_auto_warmup", "is_parent_assigned", "is_enabled"),
    ),
    "sendgrid.list_send_ip_subusers": _Route(
        "GET",
        "/send_ips/ips/{ip}/subusers",
        "list",
        "subusers",
        src="result",
        query=("after_key", "limit"),
    ),
    "sendgrid.add_send_ip_subusers": _Route(
        "POST",
        "/send_ips/ips/{ip}/subusers:batchAdd",
        "item",
        "ip",
        body=("subusers",),
        required=("subusers",),
    ),
    "sendgrid.remove_send_ip_subusers": _Route(
        "POST",
        "/send_ips/ips/{ip}/subusers:batchDelete",
        "action",
        "removed",
        body=("subusers",),
        required=("subusers",),
    ),
    "sendgrid.list_send_ip_pools": _Route(
        "GET",
        "/send_ips/pools",
        "list",
        "pools",
        src="result",
        query=("limit", "after_key", "ip", "region", "include_region"),
    ),
    "sendgrid.create_send_ip_pool": _Route(
        "POST",
        "/send_ips/pools",
        "item",
        "pool",
        body=("name", "ips"),
        required=("name",),
    ),
    "sendgrid.get_send_ip_pool": _Route(
        "GET", "/send_ips/pools/{pool_id}", "item", "pool", query=("include_region",)
    ),
    "sendgrid.update_send_ip_pool": _Route(
        "PUT",
        "/send_ips/pools/{pool_id}",
        "item",
        "pool",
        body=("name",),
        required=("name",),
    ),
    "sendgrid.delete_send_ip_pool": _Route(
        "DELETE", "/send_ips/pools/{pool_id}", "delete", ""
    ),
    "sendgrid.list_send_ip_pool_ips": _Route(
        "GET",
        "/send_ips/pools/{pool_id}/ips",
        "list",
        "ips",
        src="result",
        query=("limit", "after_key", "include_region"),
    ),
    "sendgrid.add_send_ip_pool_ips": _Route(
        "POST",
        "/send_ips/pools/{pool_id}/ips:batchAdd",
        "item",
        "pool",
        body=("ips",),
        required=("ips",),
    ),
    "sendgrid.remove_send_ip_pool_ips": _Route(
        "POST",
        "/send_ips/pools/{pool_id}/ips:batchDelete",
        "action",
        "removed",
        body=("ips",),
        required=("ips",),
    ),
    "sendgrid.list_ips": _Route(
        "GET",
        "/ips",
        "list",
        "ips",
        query=(
            "ip",
            "exclude_whitelabels",
            "limit",
            "offset",
            "subuser",
            "sort_by_direction",
        ),
    ),
    "sendgrid.add_ips": _Route(
        "POST",
        "/ips",
        "item",
        "result",
        body=("count", "subusers", "warmup"),
        required=("count",),
        once=True,
    ),
    "sendgrid.get_ip": _Route("GET", "/ips/{ip_address}", "item", "ip"),
    "sendgrid.list_assigned_ips": _Route("GET", "/ips/assigned", "list", "ips"),
    "sendgrid.get_remaining_ip_count": _Route(
        "GET", "/ips/remaining", "list", "remaining", src="results"
    ),
    "sendgrid.list_ip_pools": _Route("GET", "/ips/pools", "list", "pools"),
    "sendgrid.create_ip_pool": _Route(
        "POST", "/ips/pools", "item", "pool", body=("name",), required=("name",)
    ),
    "sendgrid.get_ip_pool": _Route("GET", "/ips/pools/{pool_name}", "item", "pool"),
    "sendgrid.rename_ip_pool": _Route(
        "PUT", "/ips/pools/{pool_name}", "item", "pool", body=("name",)
    ),
    "sendgrid.delete_ip_pool": _Route("DELETE", "/ips/pools/{pool_name}", "delete", ""),
    "sendgrid.add_ip_to_pool": _Route(
        "POST", "/ips/pools/{pool_name}/ips", "item", "ip", body=("ip",)
    ),
    "sendgrid.remove_ip_from_pool": _Route(
        "DELETE", "/ips/pools/{pool_name}/ips/{ip}", "delete", ""
    ),
    "sendgrid.list_ip_warmups": _Route("GET", "/ips/warmup", "list", "ips"),
    "sendgrid.start_ip_warmup": _Route(
        "POST", "/ips/warmup", "list", "ips", body=("ip",)
    ),
    "sendgrid.get_ip_warmup": _Route("GET", "/ips/warmup/{ip_address}", "list", "ips"),
    "sendgrid.stop_ip_warmup": _Route(
        "DELETE", "/ips/warmup/{ip_address}", "delete", ""
    ),
    "sendgrid.list_mail_settings": _Route(
        "GET",
        "/mail_settings",
        "list",
        "mail_settings",
        src="result",
        query=("limit", "offset"),
        obo=True,
    ),
    "sendgrid.get_address_whitelist_setting": _Route(
        "GET", "/mail_settings/address_whitelist", "item", "setting", obo=True
    ),
    "sendgrid.update_address_whitelist_setting": _Route(
        "PATCH",
        "/mail_settings/address_whitelist",
        "item",
        "setting",
        body=("enabled", "list"),
        obo=True,
    ),
    "sendgrid.get_bounce_purge_setting": _Route(
        "GET", "/mail_settings/bounce_purge", "item", "setting", obo=True
    ),
    "sendgrid.update_bounce_purge_setting": _Route(
        "PATCH",
        "/mail_settings/bounce_purge",
        "item",
        "setting",
        body=("enabled", "soft_bounces", "hard_bounces"),
        obo=True,
    ),
    "sendgrid.get_footer_setting": _Route(
        "GET", "/mail_settings/footer", "item", "setting", obo=True
    ),
    "sendgrid.update_footer_setting": _Route(
        "PATCH",
        "/mail_settings/footer",
        "item",
        "setting",
        body=("enabled", "html_content", "plain_content"),
        obo=True,
    ),
    "sendgrid.get_forward_bounce_setting": _Route(
        "GET", "/mail_settings/forward_bounce", "item", "setting", obo=True
    ),
    "sendgrid.update_forward_bounce_setting": _Route(
        "PATCH",
        "/mail_settings/forward_bounce",
        "item",
        "setting",
        body=("email", "enabled"),
        obo=True,
    ),
    "sendgrid.get_forward_spam_setting": _Route(
        "GET", "/mail_settings/forward_spam", "item", "setting", obo=True
    ),
    "sendgrid.update_forward_spam_setting": _Route(
        "PATCH",
        "/mail_settings/forward_spam",
        "item",
        "setting",
        body=("email", "enabled"),
        obo=True,
    ),
    "sendgrid.get_template_setting": _Route(
        "GET", "/mail_settings/template", "item", "setting", obo=True
    ),
    "sendgrid.update_template_setting": _Route(
        "PATCH",
        "/mail_settings/template",
        "item",
        "setting",
        body=("enabled", "html_content"),
        obo=True,
    ),
    "sendgrid.create_mail_batch": _Route(
        "POST", "/mail/batch", "item", "batch", obo=True
    ),
    "sendgrid.get_mail_batch": _Route(
        "GET", "/mail/batch/{batch_id}", "item", "batch", obo=True
    ),
    "sendgrid.list_scheduled_sends": _Route(
        "GET", "/user/scheduled_sends", "list", "scheduled_sends", obo=True
    ),
    "sendgrid.create_scheduled_send": _Route(
        "POST",
        "/user/scheduled_sends",
        "item",
        "scheduled_send",
        body=("batch_id", "status"),
        required=("batch_id", "status"),
        obo=True,
    ),
    "sendgrid.get_scheduled_send": _Route(
        "GET", "/user/scheduled_sends/{batch_id}", "list", "scheduled_sends", obo=True
    ),
    "sendgrid.update_scheduled_send": _Route(
        "PATCH",
        "/user/scheduled_sends/{batch_id}",
        "action",
        "updated",
        body=("status",),
        required=("status",),
        obo=True,
    ),
    "sendgrid.delete_scheduled_send": _Route(
        "DELETE", "/user/scheduled_sends/{batch_id}", "delete", "", obo=True
    ),
    "sendgrid.get_contact": _Route(
        "GET", "/marketing/contacts/{contact_id}", "item", "contact"
    ),
    "sendgrid.get_contacts_by_ids": _Route(
        "POST",
        "/marketing/contacts/batch",
        "list",
        "contacts",
        src="result",
        body=("ids",),
        required=("ids",),
    ),
    "sendgrid.search_contacts": _Route(
        "POST",
        "/marketing/contacts/search",
        "list",
        "contacts",
        src="result",
        body=("query",),
        required=("query",),
        extra=("contact_count",),
    ),
    "sendgrid.search_contacts_by_emails": _Route(
        "POST",
        "/marketing/contacts/search/emails",
        "unwrap",
        "contacts",
        src="result",
        body=("emails", "phone_number_id", "external_id", "anonymous_id"),
        required=("emails",),
    ),
    "sendgrid.search_contacts_by_identifiers": _Route(
        "POST",
        "/marketing/contacts/search/identifiers/{identifier_type}",
        "unwrap",
        "contacts",
        src="result",
        body=("identifiers",),
        required=("identifiers",),
    ),
    "sendgrid.get_contact_count": _Route(
        "GET", "/marketing/contacts/count", "item", "count"
    ),
    "sendgrid.delete_contacts": _Route(
        "DELETE",
        "/marketing/contacts",
        "item",
        "job",
        query=("delete_all_contacts", "ids"),
    ),
    "sendgrid.delete_contact_identifier": _Route(
        "DELETE",
        "/marketing/contacts/{contact_id}/identifiers",
        "item",
        "job",
        body=("identifier_type", "identifier_value"),
        required=("identifier_type", "identifier_value"),
    ),
    "sendgrid.export_contacts": _Route(
        "POST",
        "/marketing/contacts/exports",
        "item",
        "export",
        body=("list_ids", "segment_ids", "notifications", "file_type", "max_file_size"),
    ),
    "sendgrid.list_contact_exports": _Route(
        "GET", "/marketing/contacts/exports", "list", "exports", src="result"
    ),
    "sendgrid.get_contact_export": _Route(
        "GET", "/marketing/contacts/exports/{export_id}", "item", "export"
    ),
    "sendgrid.get_contact_import": _Route(
        "GET", "/marketing/contacts/imports/{job_id}", "item", "import"
    ),
    "sendgrid.list_field_definitions": _Route(
        "GET",
        "/marketing/field_definitions",
        "list",
        "custom_fields",
        src="custom_fields",
        extra=("reserved_fields",),
    ),
    "sendgrid.create_field_definition": _Route(
        "POST",
        "/marketing/field_definitions",
        "item",
        "custom_field",
        body=("name", "field_type"),
        required=("name", "field_type"),
    ),
    "sendgrid.update_field_definition": _Route(
        "PATCH",
        "/marketing/field_definitions/{custom_field_id}",
        "item",
        "custom_field",
        body=("name",),
        required=("name",),
    ),
    "sendgrid.delete_field_definition": _Route(
        "DELETE", "/marketing/field_definitions/{custom_field_id}", "delete", ""
    ),
    "sendgrid.create_list": _Route(
        "POST", "/marketing/lists", "item", "list", body=("name",), required=("name",)
    ),
    "sendgrid.update_list": _Route(
        "PATCH", "/marketing/lists/{list_id}", "item", "list", body=("name",)
    ),
    "sendgrid.delete_list": _Route(
        "DELETE",
        "/marketing/lists/{list_id}",
        "item",
        "job",
        query=("delete_contacts",),
    ),
    "sendgrid.remove_list_contacts": _Route(
        "DELETE",
        "/marketing/lists/{list_id}/contacts",
        "item",
        "job",
        query=("contact_ids",),
        required=("contact_ids",),
    ),
    "sendgrid.get_list_contact_count": _Route(
        "GET", "/marketing/lists/{list_id}/contacts/count", "item", "count"
    ),
    "sendgrid.list_segments": _Route(
        "GET",
        "/marketing/segments/2.0",
        "list",
        "segments",
        src="results",
        query=("ids", "parent_list_ids", "no_parent_list_id"),
        explode=("ids",),
    ),
    "sendgrid.create_segment": _Route(
        "POST",
        "/marketing/segments/2.0",
        "item",
        "segment",
        body=("name", "parent_list_ids", "query_dsl"),
        required=("name", "query_dsl"),
    ),
    "sendgrid.get_segment": _Route(
        "GET",
        "/marketing/segments/2.0/{segment_id}",
        "item",
        "segment",
        query=("contacts_sample",),
    ),
    "sendgrid.update_segment": _Route(
        "PATCH",
        "/marketing/segments/2.0/{segment_id}",
        "item",
        "segment",
        body=("name", "query_dsl"),
    ),
    "sendgrid.delete_segment": _Route(
        "DELETE", "/marketing/segments/2.0/{segment_id}", "delete", ""
    ),
    "sendgrid.refresh_segment": _Route(
        "POST",
        "/marketing/segments/2.0/refresh/{segment_id}",
        "item",
        "job",
        body=("user_time_zone",),
        required=("user_time_zone",),
    ),
    "sendgrid.create_sender": _Route(
        "POST",
        "/marketing/senders",
        "item",
        "sender",
        body=(
            "nickname",
            "from",
            "reply_to",
            "address",
            "address_2",
            "city",
            "state",
            "zip",
            "country",
        ),
        required=("nickname", "from", "reply_to", "address", "city", "country"),
        obo=True,
    ),
    "sendgrid.get_sender": _Route(
        "GET", "/marketing/senders/{sender_id}", "item", "sender", obo=True
    ),
    "sendgrid.update_sender": _Route(
        "PATCH",
        "/marketing/senders/{sender_id}",
        "item",
        "sender",
        body=(
            "nickname",
            "from",
            "reply_to",
            "address",
            "address_2",
            "city",
            "state",
            "zip",
            "country",
        ),
        obo=True,
    ),
    "sendgrid.delete_sender": _Route(
        "DELETE", "/marketing/senders/{sender_id}", "delete", "", obo=True
    ),
    "sendgrid.resend_sender_verification": _Route(
        "POST",
        "/marketing/senders/{sender_id}/resend_verification",
        "action",
        "resent",
        obo=True,
    ),
    "sendgrid.list_verified_senders": _Route(
        "GET",
        "/verified_senders",
        "list",
        "verified_senders",
        src="results",
        query=("limit", "lastSeenID", "id"),
    ),
    "sendgrid.create_verified_sender": _Route(
        "POST",
        "/verified_senders",
        "item",
        "verified_sender",
        body=(
            "nickname",
            "from_email",
            "from_name",
            "reply_to",
            "reply_to_name",
            "address",
            "address2",
            "state",
            "city",
            "zip",
            "country",
        ),
        required=("nickname", "from_email", "reply_to"),
    ),
    "sendgrid.update_verified_sender": _Route(
        "PATCH",
        "/verified_senders/{verified_sender_id}",
        "item",
        "verified_sender",
        body=(
            "nickname",
            "from_email",
            "from_name",
            "reply_to",
            "reply_to_name",
            "address",
            "address2",
            "state",
            "city",
            "zip",
            "country",
        ),
        required=("nickname", "from_email", "reply_to"),
    ),
    "sendgrid.delete_verified_sender": _Route(
        "DELETE", "/verified_senders/{verified_sender_id}", "delete", ""
    ),
    "sendgrid.resend_verified_sender": _Route(
        "POST", "/verified_senders/resend/{verified_sender_id}", "action", "resent"
    ),
    "sendgrid.list_verified_sender_domains": _Route(
        "GET", "/verified_senders/domains", "unwrap", "domains", src="results"
    ),
    "sendgrid.get_verified_sender_steps": _Route(
        "GET", "/verified_senders/steps_completed", "unwrap", "steps", src="results"
    ),
    "sendgrid.verify_sender_token": _Route(
        "GET", "/verified_senders/verify/{token}", "action", "verified"
    ),
    "sendgrid.list_designs": _Route(
        "GET",
        "/designs",
        "list",
        "designs",
        src="result",
        query=("page_size", "page_token", "summary"),
    ),
    "sendgrid.create_design": _Route(
        "POST",
        "/designs",
        "item",
        "design",
        body=("name", "editor", "html_content", "plain_content"),
        required=("html_content",),
    ),
    "sendgrid.get_design": _Route("GET", "/designs/{design_id}", "item", "design"),
    "sendgrid.update_design": _Route(
        "PATCH",
        "/designs/{design_id}",
        "item",
        "design",
        body=(
            "name",
            "html_content",
            "plain_content",
            "generate_plain_content",
            "subject",
            "categories",
        ),
    ),
    "sendgrid.duplicate_design": _Route(
        "POST", "/designs/{design_id}", "item", "design", body=("name", "editor")
    ),
    "sendgrid.delete_design": _Route("DELETE", "/designs/{design_id}", "delete", ""),
    "sendgrid.list_prebuilt_designs": _Route(
        "GET",
        "/designs/pre-builts",
        "list",
        "designs",
        src="result",
        query=("page_size", "page_token", "summary"),
    ),
    "sendgrid.get_prebuilt_design": _Route(
        "GET", "/designs/pre-builts/{prebuilt_design_id}", "item", "design"
    ),
    "sendgrid.duplicate_prebuilt_design": _Route(
        "POST",
        "/designs/pre-builts/{prebuilt_design_id}",
        "item",
        "design",
        body=("name", "editor"),
    ),
    "sendgrid.list_single_sends": _Route(
        "GET",
        "/marketing/singlesends",
        "list",
        "single_sends",
        src="result",
        query=("page_size", "page_token"),
    ),
    "sendgrid.create_single_send": _Route(
        "POST",
        "/marketing/singlesends",
        "item",
        "single_send",
        body=("name", "categories", "send_at", "send_to", "email_config"),
        required=("name",),
    ),
    "sendgrid.get_single_send": _Route(
        "GET", "/marketing/singlesends/{single_send_id}", "item", "single_send"
    ),
    "sendgrid.update_single_send": _Route(
        "PATCH",
        "/marketing/singlesends/{single_send_id}",
        "item",
        "single_send",
        body=("name", "categories", "send_at", "send_to", "email_config"),
        required=("name",),
    ),
    "sendgrid.duplicate_single_send": _Route(
        "POST",
        "/marketing/singlesends/{single_send_id}",
        "item",
        "single_send",
        body=("name",),
    ),
    "sendgrid.delete_single_send": _Route(
        "DELETE", "/marketing/singlesends/{single_send_id}", "delete", ""
    ),
    "sendgrid.delete_single_sends": _Route(
        "DELETE",
        "/marketing/singlesends",
        "delete",
        "",
        query=("ids",),
        required=("ids",),
    ),
    "sendgrid.schedule_single_send": _Route(
        "PUT",
        "/marketing/singlesends/{single_send_id}/schedule",
        "item",
        "schedule",
        body=("send_at",),
        required=("send_at",),
    ),
    "sendgrid.unschedule_single_send": _Route(
        "DELETE", "/marketing/singlesends/{single_send_id}/schedule", "item", "schedule"
    ),
    "sendgrid.list_single_send_categories": _Route(
        "GET",
        "/marketing/singlesends/categories",
        "list",
        "categories",
        src="categories",
    ),
    "sendgrid.search_single_sends": _Route(
        "POST",
        "/marketing/singlesends/search",
        "list",
        "single_sends",
        src="result",
        query=("page_size", "page_token"),
        body=("name", "status", "categories"),
    ),
    "sendgrid.send_test_marketing_email": _Route(
        "POST",
        "/marketing/test/send_email",
        "action",
        "sent",
        body=(
            "template_id",
            "version_id_override",
            "sender_id",
            "custom_unsubscribe_url",
            "suppression_group_id",
            "emails",
            "from_address",
        ),
        required=("template_id", "emails"),
    ),
    "sendgrid.list_automation_stats": _Route(
        "GET",
        "/marketing/stats/automations",
        "list",
        "automations",
        src="results",
        query=("automation_ids", "page_size", "page_token"),
    ),
    "sendgrid.get_automation_stats": _Route(
        "GET",
        "/marketing/stats/automations/{automation_id}",
        "list",
        "stats",
        src="results",
        query=(
            "group_by",
            "step_ids",
            "aggregated_by",
            "start_date",
            "end_date",
            "timezone",
            "page_size",
            "page_token",
        ),
    ),
    "sendgrid.list_automation_link_stats": _Route(
        "GET",
        "/marketing/stats/automations/{automation_id}/links",
        "list",
        "links",
        src="results",
        query=("group_by", "step_ids", "page_size", "page_token"),
        extra=("total_clicks",),
    ),
    "sendgrid.export_automation_stats": _Route(
        "GET",
        "/marketing/stats/automations/export",
        "text",
        "csv",
        query=("ids", "timezone"),
    ),
    "sendgrid.list_single_send_stats": _Route(
        "GET",
        "/marketing/stats/singlesends",
        "list",
        "single_sends",
        src="results",
        query=("singlesend_ids", "page_size", "page_token"),
    ),
    "sendgrid.get_single_send_stats": _Route(
        "GET",
        "/marketing/stats/singlesends/{single_send_id}",
        "list",
        "stats",
        src="results",
        query=(
            "aggregated_by",
            "start_date",
            "end_date",
            "timezone",
            "page_size",
            "page_token",
            "group_by",
        ),
    ),
    "sendgrid.list_single_send_link_stats": _Route(
        "GET",
        "/marketing/stats/singlesends/{single_send_id}/links",
        "list",
        "links",
        src="results",
        query=("page_size", "page_token", "group_by", "ab_variation_id", "ab_phase_id"),
        extra=("total_clicks",),
    ),
    "sendgrid.export_single_send_stats": _Route(
        "GET",
        "/marketing/stats/singlesends/export",
        "text",
        "csv",
        query=("ids", "timezone"),
    ),
    "sendgrid.list_browser_stats": _Route(
        "GET",
        "/browsers/stats",
        "list",
        "stats",
        query=("browsers", "aggregated_by", "start_date", "end_date"),
        required=("start_date",),
        obo=True,
    ),
    "sendgrid.list_categories": _Route(
        "GET",
        "/categories",
        "list",
        "categories",
        query=("limit", "category", "offset"),
        obo=True,
    ),
    "sendgrid.list_category_stats": _Route(
        "GET",
        "/categories/stats",
        "list",
        "stats",
        query=("start_date", "end_date", "categories", "aggregated_by"),
        required=("start_date", "categories"),
        obo=True,
    ),
    "sendgrid.get_category_stat_sums": _Route(
        "GET",
        "/categories/stats/sums",
        "item",
        "stats",
        query=(
            "sort_by_metric",
            "sort_by_direction",
            "start_date",
            "end_date",
            "limit",
            "offset",
            "aggregated_by",
        ),
        required=("start_date",),
        obo=True,
    ),
    "sendgrid.list_client_stats": _Route(
        "GET",
        "/clients/stats",
        "list",
        "stats",
        query=("start_date", "end_date", "aggregated_by"),
        required=("start_date",),
        obo=True,
    ),
    "sendgrid.list_client_type_stats": _Route(
        "GET",
        "/clients/{client_type}/stats",
        "list",
        "stats",
        query=("start_date", "end_date", "aggregated_by"),
        required=("start_date",),
        obo=True,
    ),
    "sendgrid.list_device_stats": _Route(
        "GET",
        "/devices/stats",
        "list",
        "stats",
        query=("aggregated_by", "start_date", "end_date"),
        required=("start_date",),
        obo=True,
    ),
    "sendgrid.list_geo_stats": _Route(
        "GET",
        "/geo/stats",
        "list",
        "stats",
        query=("country", "aggregated_by", "start_date", "end_date"),
        required=("start_date",),
        obo=True,
    ),
    "sendgrid.list_mailbox_provider_stats": _Route(
        "GET",
        "/mailbox_providers/stats",
        "list",
        "stats",
        query=("mailbox_providers", "aggregated_by", "start_date", "end_date"),
        required=("start_date",),
        obo=True,
    ),
    "sendgrid.list_engagement_quality_scores": _Route(
        "GET",
        "/engagementquality/scores",
        "list",
        "scores",
        src="result",
        query=("from", "to"),
        required=("from", "to"),
        obo=True,
    ),
    "sendgrid.list_subuser_engagement_quality_scores": _Route(
        "GET",
        "/engagementquality/subusers/scores",
        "list",
        "scores",
        src="result",
        query=("limit", "date", "after_key"),
        required=("date",),
        obo=True,
    ),
    "sendgrid.list_parse_stats": _Route(
        "GET",
        "/user/webhooks/parse/stats",
        "list",
        "stats",
        query=("limit", "offset", "aggregated_by", "start_date", "end_date"),
        required=("start_date",),
        obo=True,
    ),
    "sendgrid.list_partner_settings": _Route(
        "GET",
        "/partner_settings",
        "list",
        "partner_settings",
        src="result",
        query=("limit", "offset"),
        obo=True,
    ),
    "sendgrid.list_scopes": _Route(
        "GET", "/scopes", "list", "scopes", src="scopes", obo=True
    ),
    "sendgrid.erase_recipient_data": _Route(
        "POST",
        "/recipients/erasejob",
        "item",
        "job",
        body=("email_addresses",),
        required=("email_addresses",),
        obo=True,
    ),
    "sendgrid.list_sso_integrations": _Route(
        "GET", "/sso/integrations", "list", "integrations", query=("si",)
    ),
    "sendgrid.create_sso_integration": _Route(
        "POST",
        "/sso/integrations",
        "item",
        "integration",
        body=(
            "name",
            "enabled",
            "signin_url",
            "signout_url",
            "entity_id",
            "completed_integration",
        ),
        required=("name", "enabled", "signin_url", "signout_url", "entity_id"),
    ),
    "sendgrid.get_sso_integration": _Route(
        "GET",
        "/sso/integrations/{sso_integration_id}",
        "item",
        "integration",
        query=("si",),
    ),
    "sendgrid.update_sso_integration": _Route(
        "PATCH",
        "/sso/integrations/{sso_integration_id}",
        "item",
        "integration",
        query=("si",),
        body=(
            "name",
            "enabled",
            "signin_url",
            "signout_url",
            "entity_id",
            "completed_integration",
        ),
        required=("name", "enabled", "signin_url", "signout_url", "entity_id"),
    ),
    "sendgrid.delete_sso_integration": _Route(
        "DELETE", "/sso/integrations/{sso_integration_id}", "delete", ""
    ),
    "sendgrid.list_sso_integration_certificates": _Route(
        "GET",
        "/sso/integrations/{sso_integration_id}/certificates",
        "list",
        "certificates",
    ),
    "sendgrid.create_sso_certificate": _Route(
        "POST",
        "/sso/certificates",
        "item",
        "certificate",
        body=("public_certificate", "enabled", "sso_integration_id"),
        required=("public_certificate", "sso_integration_id"),
        rename=(("sso_integration_id", "integration_id"),),
    ),
    "sendgrid.get_sso_certificate": _Route(
        "GET", "/sso/certificates/{cert_id}", "item", "certificate"
    ),
    "sendgrid.update_sso_certificate": _Route(
        "PATCH",
        "/sso/certificates/{cert_id}",
        "item",
        "certificate",
        body=("public_certificate", "enabled", "sso_integration_id"),
        rename=(("sso_integration_id", "integration_id"),),
    ),
    "sendgrid.delete_sso_certificate": _Route(
        "DELETE", "/sso/certificates/{cert_id}", "item", "certificate"
    ),
    "sendgrid.create_sso_teammate": _Route(
        "POST",
        "/sso/teammates",
        "item",
        "teammate",
        body=(
            "email",
            "first_name",
            "last_name",
            "is_admin",
            "persona",
            "scopes",
            "has_restricted_subuser_access",
            "subuser_access",
        ),
        required=("email", "first_name", "last_name"),
    ),
    "sendgrid.update_sso_teammate": _Route(
        "PATCH",
        "/sso/teammates/{username}",
        "item",
        "teammate",
        body=(
            "first_name",
            "last_name",
            "is_admin",
            "persona",
            "scopes",
            "has_restricted_subuser_access",
            "subuser_access",
        ),
        required=("first_name", "last_name"),
    ),
    "sendgrid.list_subusers": _Route(
        "GET",
        "/subusers",
        "list",
        "subusers",
        query=("username", "limit", "region", "include_region", "offset"),
    ),
    "sendgrid.create_subuser": _Route(
        "POST",
        "/subusers",
        "item",
        "subuser",
        body=("username", "email", "password", "ips", "region", "include_region"),
        required=("username", "email", "password", "ips"),
    ),
    "sendgrid.update_subuser": _Route(
        "PATCH", "/subusers/{subuser_name}", "action", "updated", body=("disabled",)
    ),
    "sendgrid.delete_subuser": _Route(
        "DELETE", "/subusers/{subuser_name}", "delete", ""
    ),
    "sendgrid.update_subuser_website_access": _Route(
        "PATCH",
        "/subusers/{subuser_name}/website_access",
        "action",
        "updated",
        body=("disabled",),
    ),
    "sendgrid.get_subuser_credits": _Route(
        "GET", "/subusers/{subuser_name}/credits", "item", "credits"
    ),
    "sendgrid.update_subuser_credits": _Route(
        "PUT",
        "/subusers/{subuser_name}/credits",
        "item",
        "credits",
        body=("type", "reset_frequency", "total"),
        required=("type",),
    ),
    "sendgrid.update_subuser_remaining_credits": _Route(
        "PATCH",
        "/subusers/{subuser_name}/credits/remaining",
        "item",
        "credits",
        body=("allocation_update",),
        required=("allocation_update",),
    ),
    "sendgrid.update_subuser_ips": _Route(
        "PUT",
        "/subusers/{subuser_name}/ips",
        "item",
        "subuser",
        raw="ips",
        required=("ips",),
    ),
    "sendgrid.get_subuser_monthly_stats": _Route(
        "GET",
        "/subusers/{subuser_name}/stats/monthly",
        "item",
        "stats",
        query=("date", "sort_by_metric", "sort_by_direction", "limit", "offset"),
        required=("date",),
    ),
    "sendgrid.list_subuser_reputations": _Route(
        "GET", "/subusers/reputations", "list", "reputations", query=("usernames",)
    ),
    "sendgrid.list_subuser_stats": _Route(
        "GET",
        "/subusers/stats",
        "list",
        "stats",
        query=(
            "limit",
            "offset",
            "aggregated_by",
            "subusers",
            "start_date",
            "end_date",
        ),
        required=("subusers", "start_date"),
    ),
    "sendgrid.list_subusers_monthly_stats": _Route(
        "GET",
        "/subusers/stats/monthly",
        "item",
        "stats",
        query=(
            "date",
            "subuser",
            "sort_by_metric",
            "sort_by_direction",
            "limit",
            "offset",
        ),
        required=("date",),
    ),
    "sendgrid.get_subuser_stat_sums": _Route(
        "GET",
        "/subusers/stats/sums",
        "item",
        "stats",
        query=(
            "sort_by_direction",
            "start_date",
            "end_date",
            "limit",
            "offset",
            "aggregated_by",
            "sort_by_metric",
        ),
        required=("start_date",),
    ),
    "sendgrid.list_unsubscribe_groups": _Route(
        "GET", "/asm/groups", "list", "groups", query=("id",), obo=True
    ),
    "sendgrid.create_unsubscribe_group": _Route(
        "POST",
        "/asm/groups",
        "item",
        "group",
        body=("name", "description", "is_default"),
        obo=True,
    ),
    "sendgrid.get_unsubscribe_group": _Route(
        "GET", "/asm/groups/{group_id}", "item", "group", obo=True
    ),
    "sendgrid.update_unsubscribe_group": _Route(
        "PATCH",
        "/asm/groups/{group_id}",
        "item",
        "group",
        body=("name", "description", "is_default"),
        obo=True,
    ),
    "sendgrid.delete_unsubscribe_group": _Route(
        "DELETE", "/asm/groups/{group_id}", "delete", "", obo=True
    ),
    "sendgrid.list_group_suppressions": _Route(
        "GET", "/asm/groups/{group_id}/suppressions", "list", "emails", obo=True
    ),
    "sendgrid.add_group_suppressions": _Route(
        "POST",
        "/asm/groups/{group_id}/suppressions",
        "item",
        "suppressions",
        body=("recipient_emails",),
        required=("recipient_emails",),
        obo=True,
    ),
    "sendgrid.search_group_suppressions": _Route(
        "POST",
        "/asm/groups/{group_id}/suppressions/search",
        "list",
        "emails",
        body=("recipient_emails",),
        required=("recipient_emails",),
        obo=True,
    ),
    "sendgrid.delete_group_suppression": _Route(
        "DELETE", "/asm/groups/{group_id}/suppressions/{email}", "delete", "", obo=True
    ),
    "sendgrid.list_all_group_suppressions": _Route(
        "GET", "/asm/suppressions", "list", "suppressions", obo=True
    ),
    "sendgrid.get_email_group_suppressions": _Route(
        "GET",
        "/asm/suppressions/{email}",
        "list",
        "suppressions",
        src="suppressions",
        obo=True,
    ),
    "sendgrid.add_global_suppressions": _Route(
        "POST",
        "/asm/suppressions/global",
        "item",
        "suppressions",
        body=("recipient_emails",),
        required=("recipient_emails",),
        obo=True,
    ),
    "sendgrid.get_global_suppression": _Route(
        "GET", "/asm/suppressions/global/{email}", "item", "suppression", obo=True
    ),
    "sendgrid.delete_global_suppression": _Route(
        "DELETE", "/asm/suppressions/global/{email}", "delete", "", obo=True
    ),
    "sendgrid.list_global_unsubscribes": _Route(
        "GET",
        "/suppression/unsubscribes",
        "list",
        "unsubscribes",
        query=("start_time", "end_time", "limit", "offset", "email"),
        obo=True,
    ),
    "sendgrid.list_blocks": _Route(
        "GET",
        "/suppression/blocks",
        "list",
        "blocks",
        query=("start_time", "end_time", "limit", "offset", "email"),
        obo=True,
    ),
    "sendgrid.get_block": _Route(
        "GET", "/suppression/blocks/{email}", "list", "blocks", obo=True
    ),
    "sendgrid.delete_blocks": _Route(
        "DELETE",
        "/suppression/blocks",
        "delete",
        "",
        body=("delete_all", "emails"),
        obo=True,
    ),
    "sendgrid.delete_block": _Route(
        "DELETE", "/suppression/blocks/{email}", "delete", "", obo=True
    ),
    "sendgrid.list_bounces": _Route(
        "GET",
        "/suppression/bounces",
        "list",
        "bounces",
        query=("start_time", "end_time", "limit", "offset", "email"),
        obo=True,
    ),
    "sendgrid.get_bounce": _Route(
        "GET", "/suppression/bounces/{email}", "list", "bounces", obo=True
    ),
    "sendgrid.delete_bounces": _Route(
        "DELETE",
        "/suppression/bounces",
        "delete",
        "",
        body=("delete_all", "emails"),
        obo=True,
    ),
    "sendgrid.delete_bounce": _Route(
        "DELETE", "/suppression/bounces/{email}", "delete", "", obo=True
    ),
    "sendgrid.list_bounce_classifications": _Route(
        "GET",
        "/suppression/bounces/classifications",
        "list",
        "classifications",
        src="result",
        query=("start_date", "end_date"),
        obo=True,
    ),
    "sendgrid.get_bounce_classification": _Route(
        "GET",
        "/suppression/bounces/classifications/{classification}",
        "list",
        "stats",
        src="result",
        query=("start_date", "end_date"),
        obo=True,
    ),
    "sendgrid.list_invalid_emails": _Route(
        "GET",
        "/suppression/invalid_emails",
        "list",
        "invalid_emails",
        query=("start_time", "end_time", "limit", "offset", "email"),
        obo=True,
    ),
    "sendgrid.get_invalid_email": _Route(
        "GET", "/suppression/invalid_emails/{email}", "list", "invalid_emails", obo=True
    ),
    "sendgrid.delete_invalid_emails": _Route(
        "DELETE",
        "/suppression/invalid_emails",
        "delete",
        "",
        body=("delete_all", "emails"),
        obo=True,
    ),
    "sendgrid.delete_invalid_email": _Route(
        "DELETE", "/suppression/invalid_emails/{email}", "delete", "", obo=True
    ),
    "sendgrid.list_spam_reports": _Route(
        "GET",
        "/suppression/spam_reports",
        "list",
        "spam_reports",
        query=("start_time", "end_time", "limit", "offset", "email"),
        obo=True,
    ),
    "sendgrid.get_spam_report": _Route(
        "GET", "/suppression/spam_reports/{email}", "list", "spam_reports", obo=True
    ),
    "sendgrid.delete_spam_reports": _Route(
        "DELETE",
        "/suppression/spam_reports",
        "delete",
        "",
        body=("delete_all", "emails"),
        obo=True,
    ),
    "sendgrid.delete_spam_report": _Route(
        "DELETE", "/suppression/spam_reports/{email}", "delete", "", obo=True
    ),
    "sendgrid.list_teammates": _Route(
        "GET",
        "/teammates",
        "list",
        "teammates",
        src="result",
        query=("limit", "offset"),
        obo=True,
    ),
    "sendgrid.invite_teammate": _Route(
        "POST",
        "/teammates",
        "item",
        "invite",
        body=("email", "scopes", "is_admin"),
        required=("email", "scopes", "is_admin"),
        obo=True,
    ),
    "sendgrid.get_teammate": _Route(
        "GET", "/teammates/{username}", "item", "teammate", obo=True
    ),
    "sendgrid.update_teammate": _Route(
        "PATCH",
        "/teammates/{username}",
        "item",
        "teammate",
        body=("scopes", "is_admin"),
        required=("scopes", "is_admin"),
        obo=True,
    ),
    "sendgrid.delete_teammate": _Route(
        "DELETE", "/teammates/{username}", "delete", "", obo=True
    ),
    "sendgrid.list_teammate_subuser_access": _Route(
        "GET",
        "/teammates/{username}/subuser_access",
        "list",
        "subuser_access",
        src="subuser_access",
        query=("after_subuser_id", "limit", "username_filter"),
        rename=(("username_filter", "username"),),
        extra=("has_restricted_subuser_access",),
    ),
    "sendgrid.list_pending_teammates": _Route(
        "GET", "/teammates/pending", "list", "pending_teammates", src="result", obo=True
    ),
    "sendgrid.delete_pending_teammate": _Route(
        "DELETE", "/teammates/pending/{token}", "delete", "", obo=True
    ),
    "sendgrid.resend_teammate_invite": _Route(
        "POST", "/teammates/pending/{token}/resend", "item", "invite", obo=True
    ),
    "sendgrid.create_template": _Route(
        "POST",
        "/templates",
        "item",
        "template",
        body=("name", "generation"),
        required=("name",),
        obo=True,
    ),
    "sendgrid.duplicate_template": _Route(
        "POST", "/templates/{template_id}", "item", "template", body=("name",), obo=True
    ),
    "sendgrid.update_template": _Route(
        "PATCH",
        "/templates/{template_id}",
        "item",
        "template",
        body=("name",),
        obo=True,
    ),
    "sendgrid.delete_template": _Route(
        "DELETE", "/templates/{template_id}", "delete", "", obo=True
    ),
    "sendgrid.create_template_version": _Route(
        "POST",
        "/templates/{template_id}/versions",
        "item",
        "version",
        body=(
            "active",
            "name",
            "html_content",
            "plain_content",
            "generate_plain_content",
            "subject",
            "editor",
            "test_data",
        ),
        required=("name", "subject"),
        obo=True,
    ),
    "sendgrid.get_template_version": _Route(
        "GET",
        "/templates/{template_id}/versions/{version_id}",
        "item",
        "version",
        obo=True,
    ),
    "sendgrid.update_template_version": _Route(
        "PATCH",
        "/templates/{template_id}/versions/{version_id}",
        "item",
        "version",
        body=(
            "active",
            "name",
            "html_content",
            "plain_content",
            "generate_plain_content",
            "subject",
            "editor",
            "test_data",
        ),
        required=("name", "subject"),
        obo=True,
    ),
    "sendgrid.delete_template_version": _Route(
        "DELETE",
        "/templates/{template_id}/versions/{version_id}",
        "delete",
        "",
        obo=True,
    ),
    "sendgrid.activate_template_version": _Route(
        "POST",
        "/templates/{template_id}/versions/{version_id}/activate",
        "item",
        "version",
        obo=True,
    ),
    "sendgrid.list_tracking_settings": _Route(
        "GET", "/tracking_settings", "list", "tracking_settings", src="result", obo=True
    ),
    "sendgrid.get_click_tracking_setting": _Route(
        "GET", "/tracking_settings/click", "item", "setting", obo=True
    ),
    "sendgrid.update_click_tracking_setting": _Route(
        "PATCH",
        "/tracking_settings/click",
        "item",
        "setting",
        body=("enabled",),
        obo=True,
    ),
    "sendgrid.get_google_analytics_setting": _Route(
        "GET", "/tracking_settings/google_analytics", "item", "setting", obo=True
    ),
    "sendgrid.update_google_analytics_setting": _Route(
        "PATCH",
        "/tracking_settings/google_analytics",
        "item",
        "setting",
        body=(
            "enabled",
            "utm_campaign",
            "utm_content",
            "utm_medium",
            "utm_source",
            "utm_term",
        ),
        obo=True,
    ),
    "sendgrid.get_open_tracking_setting": _Route(
        "GET", "/tracking_settings/open", "item", "setting", obo=True
    ),
    "sendgrid.update_open_tracking_setting": _Route(
        "PATCH",
        "/tracking_settings/open",
        "item",
        "setting",
        body=("enabled",),
        obo=True,
    ),
    "sendgrid.get_subscription_tracking_setting": _Route(
        "GET", "/tracking_settings/subscription", "item", "setting", obo=True
    ),
    "sendgrid.update_subscription_tracking_setting": _Route(
        "PATCH",
        "/tracking_settings/subscription",
        "item",
        "setting",
        body=("enabled", "html_content", "landing", "plain_content", "replace", "url"),
        obo=True,
    ),
    "sendgrid.get_account": _Route("GET", "/user/account", "item", "account", obo=True),
    "sendgrid.get_credits": _Route("GET", "/user/credits", "item", "credits", obo=True),
    "sendgrid.get_user_email": _Route("GET", "/user/email", "item", "email", obo=True),
    "sendgrid.update_user_email": _Route(
        "PUT", "/user/email", "item", "email", body=("email",), obo=True
    ),
    "sendgrid.get_user_profile": _Route(
        "GET", "/user/profile", "item", "profile", obo=True
    ),
    "sendgrid.update_user_profile": _Route(
        "PATCH",
        "/user/profile",
        "item",
        "profile",
        body=(
            "address",
            "address2",
            "city",
            "company",
            "country",
            "first_name",
            "last_name",
            "phone",
            "state",
            "website",
            "zip",
        ),
        obo=True,
    ),
    "sendgrid.get_username": _Route(
        "GET", "/user/username", "item", "username", obo=True
    ),
    "sendgrid.update_username": _Route(
        "PUT", "/user/username", "item", "username", body=("username",), obo=True
    ),
    # Drop oauth_client_secret: Event Webhook OAuth client secret.
    "sendgrid.list_event_webhooks": _Route(
        "GET",
        "/user/webhooks/event/settings/all",
        "list",
        "webhooks",
        src="webhooks",
        query=("include",),
        extra=("max_allowed",),
        scrub=("oauth_client_secret",),
        obo=True,
    ),
    # Drop oauth_client_secret: Event Webhook OAuth client secret.
    "sendgrid.create_event_webhook": _Route(
        "POST",
        "/user/webhooks/event/settings",
        "item",
        "webhook",
        body=(
            "enabled",
            "url",
            "group_resubscribe",
            "delivered",
            "group_unsubscribe",
            "spam_report",
            "bounce",
            "deferred",
            "unsubscribe",
            "processed",
            "open",
            "click",
            "dropped",
            "friendly_name",
            "oauth_client_id",
            "oauth_client_secret",
            "oauth_token_url",
        ),
        required=("url",),
        scrub=("oauth_client_secret",),
        obo=True,
    ),
    # Drop oauth_client_secret: Event Webhook OAuth client secret.
    "sendgrid.get_event_webhook": _Route(
        "GET",
        "/user/webhooks/event/settings/{webhook_id}",
        "item",
        "webhook",
        query=("include",),
        scrub=("oauth_client_secret",),
        obo=True,
    ),
    # Drop oauth_client_secret: Event Webhook OAuth client secret.
    "sendgrid.update_event_webhook": _Route(
        "PATCH",
        "/user/webhooks/event/settings/{webhook_id}",
        "item",
        "webhook",
        query=("include",),
        body=(
            "enabled",
            "url",
            "group_resubscribe",
            "delivered",
            "group_unsubscribe",
            "spam_report",
            "bounce",
            "deferred",
            "unsubscribe",
            "processed",
            "open",
            "click",
            "dropped",
            "friendly_name",
            "oauth_client_id",
            "oauth_client_secret",
            "oauth_token_url",
        ),
        required=("url",),
        scrub=("oauth_client_secret",),
        obo=True,
    ),
    "sendgrid.delete_event_webhook": _Route(
        "DELETE", "/user/webhooks/event/settings/{webhook_id}", "delete", "", obo=True
    ),
    "sendgrid.get_signed_event_webhook": _Route(
        "GET",
        "/user/webhooks/event/settings/signed/{webhook_id}",
        "item",
        "signature",
        obo=True,
    ),
    "sendgrid.update_signed_event_webhook": _Route(
        "PATCH",
        "/user/webhooks/event/settings/signed/{webhook_id}",
        "item",
        "signature",
        body=("enabled",),
        required=("enabled",),
        obo=True,
    ),
    "sendgrid.test_event_webhook": _Route(
        "POST",
        "/user/webhooks/event/test",
        "action",
        "sent",
        body=(
            "webhook_id",
            "url",
            "oauth_client_id",
            "oauth_client_secret",
            "oauth_token_url",
        ),
        required=("url",),
        rename=(("webhook_id", "id"),),
        obo=True,
    ),
    "sendgrid.list_parse_settings": _Route(
        "GET",
        "/user/webhooks/parse/settings",
        "list",
        "parse_settings",
        src="result",
        obo=True,
    ),
    "sendgrid.create_parse_setting": _Route(
        "POST",
        "/user/webhooks/parse/settings",
        "item",
        "parse_setting",
        body=("url", "hostname", "spam_check", "send_raw"),
        obo=True,
    ),
    "sendgrid.get_parse_setting": _Route(
        "GET",
        "/user/webhooks/parse/settings/{hostname}",
        "item",
        "parse_setting",
        obo=True,
    ),
    "sendgrid.update_parse_setting": _Route(
        "PATCH",
        "/user/webhooks/parse/settings/{hostname}",
        "item",
        "parse_setting",
        body=("url", "new_hostname", "spam_check", "send_raw"),
        rename=(("new_hostname", "hostname"),),
        obo=True,
    ),
    "sendgrid.delete_parse_setting": _Route(
        "DELETE", "/user/webhooks/parse/settings/{hostname}", "delete", "", obo=True
    ),
    # Drop client_secret: security policy OAuth client secret.
    "sendgrid.list_webhook_security_policies": _Route(
        "GET",
        "/user/webhooks/security/policies",
        "list",
        "policies",
        src="policies",
        scrub=("client_secret",),
        obo=True,
    ),
    # Drop client_secret: security policy OAuth client secret.
    "sendgrid.create_webhook_security_policy": _Route(
        "POST",
        "/user/webhooks/security/policies",
        "unwrap",
        "policy",
        src="policy",
        body=("name", "oauth", "signature"),
        scrub=("client_secret",),
        obo=True,
    ),
    # Drop client_secret: security policy OAuth client secret.
    "sendgrid.get_webhook_security_policy": _Route(
        "GET",
        "/user/webhooks/security/policies/{policy_id}",
        "unwrap",
        "policy",
        src="policy",
        scrub=("client_secret",),
        obo=True,
    ),
    # Drop client_secret: security policy OAuth client secret.
    "sendgrid.update_webhook_security_policy": _Route(
        "PATCH",
        "/user/webhooks/security/policies/{policy_id}",
        "unwrap",
        "policy",
        src="policy",
        body=("name", "oauth", "signature"),
        scrub=("client_secret",),
        obo=True,
    ),
    "sendgrid.delete_webhook_security_policy": _Route(
        "DELETE",
        "/user/webhooks/security/policies/{policy_id}",
        "item",
        "policy",
        query=("force",),
        obo=True,
    ),
}
