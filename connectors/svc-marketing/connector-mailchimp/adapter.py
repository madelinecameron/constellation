"""Mailchimp Marketing API connector adapter — pure business logic, no gRPC/proto."""

import hashlib
import string
from dataclasses import dataclass
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    probe_verify,
)


def _email_hash(email: str) -> str:
    return hashlib.md5(email.strip().lower().encode("utf-8")).hexdigest()


def _seg(value) -> str:
    raw = str(value)
    if raw in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path identifier: {raw!r}")
    return quote(raw, safe="")


def _query_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def _filters(params: dict, names: tuple[str, ...]) -> dict:
    return {
        name: _query_value(params[name])
        for name in names
        if params.get(name) is not None
    }


def _picked(params: dict, names: tuple[str, ...]) -> dict:
    return {name: params[name] for name in names if params.get(name) is not None}


_AUDIENCE_LIST_FILTERS = (
    "before_date_created",
    "since_date_created",
    "before_campaign_last_sent",
    "since_campaign_last_sent",
    "email",
    "sort_field",
    "sort_dir",
    "has_ecommerce_store",
    "include_total_contacts",
)
_MEMBER_LIST_FILTERS = (
    "email_type",
    "since_timestamp_opt",
    "before_timestamp_opt",
    "since_last_changed",
    "before_last_changed",
    "unique_email_id",
    "vip_only",
    "interest_category_id",
    "interest_ids",
    "interest_match",
    "sort_field",
    "sort_dir",
    "since_last_campaign",
    "unsubscribed_since",
)
_RESEND_SHORTCUT_FLAGS = (
    "include_resend_shortcut_eligibility",
    "include_resend_shortcut_usage",
)
_CAMPAIGN_LIST_FILTERS = (
    "type",
    "before_send_time",
    "since_send_time",
    "before_create_time",
    "since_create_time",
    "folder_id",
    "member_id",
    "sort_field",
    "sort_dir",
) + _RESEND_SHORTCUT_FLAGS
_TEMPLATE_LIST_FILTERS = (
    "created_by",
    "since_date_created",
    "before_date_created",
    "category",
    "folder_id",
    "content_type",
    "sort_field",
    "sort_dir",
)
_SEGMENT_INCLUDES = (
    "include_cleaned",
    "include_transactional",
    "include_unsubscribed",
)
_SEGMENT_LIST_FILTERS = (
    "since_created_at",
    "before_created_at",
    "since_updated_at",
    "before_updated_at",
    "exclude_type",
) + _SEGMENT_INCLUDES
_AUTOMATION_LIST_FILTERS = (
    "before_create_time",
    "since_create_time",
    "before_start_time",
    "since_start_time",
    "status",
)
_REPORT_LIST_FILTERS = ("before_send_time", "since_send_time")
_MEMBER_UPSERT_FIELDS = (
    "email_type",
    "interests",
    "language",
    "vip",
    "location",
    "marketing_permissions",
    "ip_signup",
    "timestamp_signup",
    "ip_opt",
    "timestamp_opt",
)
_CAMPAIGN_SETTING_FIELDS = ("folder_id", "to_name", "template_id")
_CAMPAIGN_EXTRA_FIELDS = (
    "tracking",
    "rss_opts",
    "variate_settings",
    "social_card",
    "content_type",
)


def _path_fields(template: str) -> list[str]:
    return [f for _, f, _, _ in string.Formatter().parse(template) if f]


def _fill_path(template: str, params: dict) -> tuple[str, dict]:
    values = {}
    ids = {}
    for field in _path_fields(template):
        source = "email" if field == "subscriber_hash" else field
        value = params.get(source)
        if value is None or value == "":
            raise ExecutionError(BAD_REQUEST, f"{source} is required")
        ids[source] = value
        raw = _email_hash(str(value)) if field == "subscriber_hash" else value
        values[field] = _seg(raw)
    return template.format(**values), ids


class MailchimpAdapter:
    def __init__(self, http_factory=None):
        # HTTPClient is bound per-request because the data center (base URL)
        # is derived from the credential. Tests may inject a factory that
        # returns a pre-configured HTTPClient.
        self._http_factory = http_factory or (
            lambda base_url: HTTPClient(base_url=base_url)
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "mailchimp.get_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "mailchimp.list_audiences": self._list_audiences,
            "mailchimp.get_audience": self._get_audience,
            "mailchimp.list_members": self._list_members,
            "mailchimp.get_member": self._get_member,
            "mailchimp.add_or_update_member": self._add_or_update_member,
            "mailchimp.archive_member": self._archive_member,
            "mailchimp.list_campaigns": self._list_campaigns,
            "mailchimp.get_campaign": self._get_campaign,
            "mailchimp.create_campaign": self._create_campaign,
            "mailchimp.send_campaign": self._send_campaign,
            "mailchimp.schedule_campaign": self._schedule_campaign,
            "mailchimp.unschedule_campaign": self._unschedule_campaign,
            "mailchimp.delete_campaign": self._delete_campaign,
            "mailchimp.list_templates": self._list_templates,
            "mailchimp.get_template": self._get_template,
            "mailchimp.list_segments": self._list_segments,
            "mailchimp.get_segment": self._get_segment,
            "mailchimp.list_segment_members": self._list_segment_members,
            "mailchimp.list_automations": self._list_automations,
            "mailchimp.get_automation": self._get_automation,
            "mailchimp.list_member_tags": self._list_member_tags,
            "mailchimp.update_member_tags": self._update_member_tags,
            "mailchimp.get_report": self._get_report,
            "mailchimp.list_reports": self._list_reports,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = ROUTES.get(capability)
        if route:
            return self._run_route(route, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def _run_route(self, route: "_Route", params: dict, credentials: dict) -> dict:
        path, ids = _fill_path(route.path, params)
        missing = [f for f in route.required if params.get(f) in (None, "", [])]
        if missing:
            raise ExecutionError(BAD_REQUEST, f"{', '.join(missing)} is required")

        query = {}
        if route.shape == "list" and route.paged:
            query["count"] = params.get("count", 25)
            query["offset"] = params.get("offset", 0)
        for name in route.query:
            if params.get(name) is not None:
                query[name] = _query_value(params[name])

        renames = dict(route.rename)
        body = {
            renames.get(name, name): params[name]
            for name in route.body
            if params.get(name) is not None
        }
        send_body = route.method in ("POST", "PUT", "PATCH")
        data = self._request_json(
            route.method,
            path,
            credentials,
            params=query or None,
            json_body=body if send_body else None,
        )

        if route.shape == "list":
            return {
                route.key: data.get(route.key, []),
                "total_items": data.get("total_items", 0),
            }
        if route.shape == "cursor":
            return {
                route.key: data.get(route.key, []),
                "next_cursor": data.get("next_cursor"),
            }
        if route.shape == "delete":
            return {"deleted": True, **ids}
        if route.shape == "action":
            return {route.key: True, **ids}
        return {route.key: data}

    def _base_url(self, credentials: dict) -> str:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(INVALID_TOKEN, "api_key is required")
        if "-" in api_key:
            dc = api_key.rsplit("-", 1)[-1]
        else:
            dc = credentials.get("dc")
        if not dc:
            raise ExecutionError(
                BAD_REQUEST,
                "could not derive data center: API key missing '-<dc>' suffix and no 'dc' credential",
            )
        return f"https://{dc}.api.mailchimp.com/3.0"

    def _http(self, credentials: dict) -> tuple[HTTPClient, tuple[str, str]]:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(INVALID_TOKEN, "api_key is required")
        return self._http_factory(self._base_url(credentials)), ("anystring", api_key)

    def _request_json(
        self,
        method: str,
        path: str,
        credentials: dict,
        params: dict | None = None,
        json_body: dict | None = None,
    ) -> dict:
        http, auth = self._http(credentials)
        resp = http.request(
            method,
            path,
            auth=auth,
            params=params,
            json=json_body,
            headers={"Content-Type": "application/json"},
        )
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # ── Audiences (lists) ────────────────────────────────────────────

    def _list_audiences(self, params: dict, credentials: dict) -> dict:
        count = params.get("count", 25)
        offset = params.get("offset", 0)
        data = self._request_json(
            "GET",
            "/lists",
            credentials,
            params={
                "count": count,
                "offset": offset,
                "fields": "lists.id,lists.name,lists.stats,lists.date_created,lists.list_rating,total_items",
                **_filters(params, _AUDIENCE_LIST_FILTERS),
            },
        )
        return {
            "audiences": data.get("lists", []),
            "total_items": data.get("total_items", 0),
        }

    def _get_audience(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        if not list_id:
            raise ExecutionError(BAD_REQUEST, "list_id is required")
        data = self._request_json(
            "GET",
            f"/lists/{_seg(list_id)}",
            credentials,
            params=_filters(params, ("include_total_contacts",)) or None,
        )
        return {"audience": data}

    # ── Members ──────────────────────────────────────────────────────

    def _list_members(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        if not list_id:
            raise ExecutionError(BAD_REQUEST, "list_id is required")
        query = {
            "count": params.get("count", 25),
            "offset": params.get("offset", 0),
        }
        status = params.get("status")
        if status:
            query["status"] = status
        query.update(_filters(params, _MEMBER_LIST_FILTERS))
        data = self._request_json(
            "GET", f"/lists/{_seg(list_id)}/members", credentials, params=query
        )
        return {
            "members": data.get("members", []),
            "total_items": data.get("total_items", 0),
        }

    def _get_member(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        email = params.get("email")
        if not list_id or not email:
            raise ExecutionError(BAD_REQUEST, "list_id and email are required")
        h = _email_hash(email)
        data = self._request_json(
            "GET", f"/lists/{_seg(list_id)}/members/{h}", credentials
        )
        return {"member": data}

    def _add_or_update_member(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        email = params.get("email")
        if not list_id or not email:
            raise ExecutionError(BAD_REQUEST, "list_id and email are required")
        status = params.get("status", "subscribed")
        body = {
            "email_address": email,
            "status_if_new": status,
            "status": status,
        }
        merge_fields = params.get("merge_fields")
        if merge_fields:
            body["merge_fields"] = merge_fields
        tags = params.get("tags")
        if tags is not None:
            body["tags"] = tags
        body.update(_picked(params, _MEMBER_UPSERT_FIELDS))
        h = _email_hash(email)
        data = self._request_json(
            "PUT",
            f"/lists/{_seg(list_id)}/members/{h}",
            credentials,
            params=_filters(params, ("skip_merge_validation",)) or None,
            json_body=body,
        )
        return {"member": data}

    def _archive_member(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        email = params.get("email")
        if not list_id or not email:
            raise ExecutionError(BAD_REQUEST, "list_id and email are required")
        h = _email_hash(email)
        self._request_json("DELETE", f"/lists/{_seg(list_id)}/members/{h}", credentials)
        return {"archived": True, "email": email, "list_id": list_id}

    # ── Campaigns ────────────────────────────────────────────────────

    def _list_campaigns(self, params: dict, credentials: dict) -> dict:
        query = {
            "count": params.get("count", 25),
            "offset": params.get("offset", 0),
        }
        status = params.get("status")
        if status:
            query["status"] = status
        list_id = params.get("list_id")
        if list_id:
            query["list_id"] = list_id
        query.update(_filters(params, _CAMPAIGN_LIST_FILTERS))
        data = self._request_json("GET", "/campaigns", credentials, params=query)
        return {
            "campaigns": data.get("campaigns", []),
            "total_items": data.get("total_items", 0),
        }

    def _get_campaign(self, params: dict, credentials: dict) -> dict:
        campaign_id = params.get("campaign_id")
        if not campaign_id:
            raise ExecutionError(BAD_REQUEST, "campaign_id is required")
        data = self._request_json(
            "GET",
            f"/campaigns/{_seg(campaign_id)}",
            credentials,
            params=_filters(params, _RESEND_SHORTCUT_FLAGS) or None,
        )
        return {"campaign": data}

    def _create_campaign(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        subject_line = params.get("subject_line")
        from_name = params.get("from_name")
        reply_to = params.get("reply_to")
        if not list_id or not subject_line or not from_name or not reply_to:
            raise ExecutionError(
                BAD_REQUEST,
                "list_id, subject_line, from_name, and reply_to are required",
            )
        body = {
            "type": params.get("type", "regular"),
            "recipients": {"list_id": list_id},
            "settings": {
                "subject_line": subject_line,
                "from_name": from_name,
                "reply_to": reply_to,
                "title": params.get("title", subject_line),
            },
        }
        preview_text = params.get("preview_text")
        if preview_text:
            body["settings"]["preview_text"] = preview_text
        body["settings"].update(_picked(params, _CAMPAIGN_SETTING_FIELDS))
        if params.get("segment_opts") is not None:
            body["recipients"]["segment_opts"] = params["segment_opts"]
        body.update(_picked(params, _CAMPAIGN_EXTRA_FIELDS))
        data = self._request_json("POST", "/campaigns", credentials, json_body=body)
        return {"campaign": data}

    def _send_campaign(self, params: dict, credentials: dict) -> dict:
        campaign_id = params.get("campaign_id")
        if not campaign_id:
            raise ExecutionError(BAD_REQUEST, "campaign_id is required")
        self._request_json(
            "POST", f"/campaigns/{_seg(campaign_id)}/actions/send", credentials
        )
        return {"sent": True, "campaign_id": campaign_id}

    def _schedule_campaign(self, params: dict, credentials: dict) -> dict:
        campaign_id = params.get("campaign_id")
        schedule_time = params.get("schedule_time")
        if not campaign_id or not schedule_time:
            raise ExecutionError(
                BAD_REQUEST, "campaign_id and schedule_time are required"
            )
        self._request_json(
            "POST",
            f"/campaigns/{_seg(campaign_id)}/actions/schedule",
            credentials,
            json_body={
                "schedule_time": schedule_time,
                **_picked(params, ("timewarp", "batch_delivery")),
            },
        )
        return {
            "scheduled": True,
            "campaign_id": campaign_id,
            "schedule_time": schedule_time,
        }

    def _unschedule_campaign(self, params: dict, credentials: dict) -> dict:
        campaign_id = params.get("campaign_id")
        if not campaign_id:
            raise ExecutionError(BAD_REQUEST, "campaign_id is required")
        self._request_json(
            "POST", f"/campaigns/{_seg(campaign_id)}/actions/unschedule", credentials
        )
        return {"unscheduled": True, "campaign_id": campaign_id}

    def _delete_campaign(self, params: dict, credentials: dict) -> dict:
        campaign_id = params.get("campaign_id")
        if not campaign_id:
            raise ExecutionError(BAD_REQUEST, "campaign_id is required")
        self._request_json("DELETE", f"/campaigns/{_seg(campaign_id)}", credentials)
        return {"deleted": True, "campaign_id": campaign_id}

    # ── Templates ────────────────────────────────────────────────────

    def _list_templates(self, params: dict, credentials: dict) -> dict:
        query: dict = {
            "count": params.get("count", 25),
            "offset": params.get("offset", 0),
        }
        if params.get("type"):
            query["type"] = params["type"]
        query.update(_filters(params, _TEMPLATE_LIST_FILTERS))
        data = self._request_json("GET", "/templates", credentials, params=query)
        return {
            "templates": data.get("templates", []),
            "total_items": data.get("total_items", 0),
        }

    def _get_template(self, params: dict, credentials: dict) -> dict:
        template_id = params.get("template_id")
        if not template_id:
            raise ExecutionError(BAD_REQUEST, "template_id is required")
        data = self._request_json("GET", f"/templates/{_seg(template_id)}", credentials)
        return {"template": data}

    # ── Segments ─────────────────────────────────────────────────────

    def _list_segments(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        if not list_id:
            raise ExecutionError(BAD_REQUEST, "list_id is required")
        query: dict = {
            "count": params.get("count", 25),
            "offset": params.get("offset", 0),
        }
        if params.get("type"):
            query["type"] = params["type"]
        query.update(_filters(params, _SEGMENT_LIST_FILTERS))
        data = self._request_json(
            "GET", f"/lists/{_seg(list_id)}/segments", credentials, params=query
        )
        return {
            "segments": data.get("segments", []),
            "total_items": data.get("total_items", 0),
        }

    def _get_segment(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        segment_id = params.get("segment_id")
        if not list_id or not segment_id:
            raise ExecutionError(BAD_REQUEST, "list_id and segment_id are required")
        data = self._request_json(
            "GET",
            f"/lists/{_seg(list_id)}/segments/{_seg(segment_id)}",
            credentials,
            params=_filters(params, _SEGMENT_INCLUDES) or None,
        )
        return {"segment": data}

    def _list_segment_members(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        segment_id = params.get("segment_id")
        if not list_id or not segment_id:
            raise ExecutionError(BAD_REQUEST, "list_id and segment_id are required")
        query = {
            "count": params.get("count", 25),
            "offset": params.get("offset", 0),
            **_filters(params, _SEGMENT_INCLUDES),
        }
        data = self._request_json(
            "GET",
            f"/lists/{_seg(list_id)}/segments/{_seg(segment_id)}/members",
            credentials,
            params=query,
        )
        return {
            "members": data.get("members", []),
            "total_items": data.get("total_items", 0),
        }

    # ── Automations ──────────────────────────────────────────────────

    def _list_automations(self, params: dict, credentials: dict) -> dict:
        query = {
            "count": params.get("count", 25),
            "offset": params.get("offset", 0),
            **_filters(params, _AUTOMATION_LIST_FILTERS),
        }
        data = self._request_json("GET", "/automations", credentials, params=query)
        return {
            "automations": data.get("automations", []),
            "total_items": data.get("total_items", 0),
        }

    def _get_automation(self, params: dict, credentials: dict) -> dict:
        workflow_id = params.get("workflow_id")
        if not workflow_id:
            raise ExecutionError(BAD_REQUEST, "workflow_id is required")
        data = self._request_json(
            "GET", f"/automations/{_seg(workflow_id)}", credentials
        )
        return {"automation": data}

    # ── Member tags ──────────────────────────────────────────────────

    def _list_member_tags(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        email = params.get("email")
        if not list_id or not email:
            raise ExecutionError(BAD_REQUEST, "list_id and email are required")
        h = _email_hash(email)
        data = self._request_json(
            "GET",
            f"/lists/{_seg(list_id)}/members/{h}/tags",
            credentials,
            params=_filters(params, ("count", "offset")) or None,
        )
        return {
            "tags": data.get("tags", []),
            "total_items": data.get("total_items", 0),
        }

    def _update_member_tags(self, params: dict, credentials: dict) -> dict:
        list_id = params.get("list_id")
        email = params.get("email")
        tags = params.get("tags")
        if not list_id or not email:
            raise ExecutionError(BAD_REQUEST, "list_id and email are required")
        if not isinstance(tags, list) or not tags:
            raise ExecutionError(BAD_REQUEST, "tags must be a non-empty array")
        h = _email_hash(email)
        self._request_json(
            "POST",
            f"/lists/{_seg(list_id)}/members/{h}/tags",
            credentials,
            json_body={"tags": tags, **_picked(params, ("is_syncing",))},
        )
        return {"updated": True, "email": email, "list_id": list_id}

    # ── Reports ──────────────────────────────────────────────────────

    def _get_report(self, params: dict, credentials: dict) -> dict:
        campaign_id = params.get("campaign_id")
        if not campaign_id:
            raise ExecutionError(BAD_REQUEST, "campaign_id is required")
        data = self._request_json("GET", f"/reports/{_seg(campaign_id)}", credentials)
        return {"report": data}

    def _list_reports(self, params: dict, credentials: dict) -> dict:
        query: dict = {
            "count": params.get("count", 25),
            "offset": params.get("offset", 0),
        }
        if params.get("type"):
            query["type"] = params["type"]
        query.update(_filters(params, _REPORT_LIST_FILTERS))
        data = self._request_json("GET", "/reports", credentials, params=query)
        return {
            "reports": data.get("reports", []),
            "total_items": data.get("total_items", 0),
        }


# ── Declarative routes ───────────────────────────────────────────────
#
# Each route maps a capability to one Marketing API call. Path placeholders
# are filled from params and URL-quoted; ``{subscriber_hash}`` is derived from
# the ``email`` param. Only the listed query and body params are forwarded.


@dataclass(frozen=True)
class _Route:
    method: str
    path: str
    shape: str
    key: str = ""
    query: tuple[str, ...] = ()
    body: tuple[str, ...] = ()
    required: tuple[str, ...] = ()
    rename: tuple[tuple[str, str], ...] = ()
    paged: bool = True


def _list(path, key, query=(), paged=True):
    return _Route("GET", path, "list", key, query=tuple(query), paged=paged)


def _cursor_list(path, key, query=()):
    return _Route("GET", path, "cursor", key, query=tuple(query), paged=False)


def _get(path, key, query=(), required=()):
    return _Route(
        "GET", path, "item", key, query=tuple(query), required=tuple(required)
    )


def _write(method, path, key, body=(), required=(), rename=(), query=()):
    return _Route(
        method,
        path,
        "item",
        key,
        query=tuple(query),
        body=tuple(body),
        required=tuple(required),
        rename=tuple(rename),
    )


def _post(path, key, body=(), required=(), rename=(), query=()):
    return _write("POST", path, key, body, required, rename, query)


def _patch(path, key, body=(), required=(), rename=(), query=()):
    return _write("PATCH", path, key, body, required, rename, query)


def _put(path, key, body=(), required=(), rename=(), query=()):
    return _write("PUT", path, key, body, required, rename, query)


def _delete(path):
    return _Route("DELETE", path, "delete")


def _action(path, key, body=(), required=(), rename=(), method="POST"):
    return _Route(
        method,
        path,
        "action",
        key,
        body=tuple(body),
        required=tuple(required),
        rename=tuple(rename),
    )


_EMAIL_ADDRESS = (("email", "email_address"),)
_SORT = ("sort_field", "sort_dir")
_FILE_FILTERS = ("created_by", "since_created_at", "before_created_at")

_LIST = "/lists/{list_id}"
_MEMBER = _LIST + "/members/{subscriber_hash}"
_CATEGORY = _LIST + "/interest-categories/{interest_category_id}"
_SEGMENT = _LIST + "/segments/{segment_id}"
_SURVEY = _LIST + "/surveys/{survey_id}"
_CAMPAIGN = "/campaigns/{campaign_id}"
_AUTOMATION = "/automations/{workflow_id}"
_AUTOMATION_EMAIL = _AUTOMATION + "/emails/{workflow_email_id}"
_REPORT = "/reports/{campaign_id}"
_SURVEY_REPORT = "/reporting/surveys/{survey_id}"
_STORE = "/ecommerce/stores/{store_id}"
_CART = _STORE + "/carts/{cart_id}"
_ORDER = _STORE + "/orders/{order_id}"
_PRODUCT = _STORE + "/products/{product_id}"
_PROMO_RULE = _STORE + "/promo-rules/{promo_rule_id}"
_LANDING_PAGE = "/landing-pages/{page_id}"
_CONTACTS = "/audiences/{audience_id}/contacts"
_CONTACT = _CONTACTS + "/{contact_id}"
_SMS_CAMPAIGN = "/sms-campaigns/{sms_campaign_id}"
_CONTACT_WRITE_QUERY = ("merge_field_validation_mode", "data_mode")
_CONTACT_FIELDS = (
    "language",
    "email_channel",
    "sms_channel",
    "merge_fields",
    "tags",
)
_SMS_CAMPAIGN_FIELDS = ("name", "folder_id", "segments", "excluded_segments")

_AUDIENCE_FIELDS = (
    "name",
    "contact",
    "permission_reminder",
    "use_archive_bar",
    "campaign_defaults",
    "notify_on_subscribe",
    "notify_on_unsubscribe",
    "email_type_option",
    "double_optin",
    "marketing_permissions",
)
_MEMBER_FIELDS = (
    "email_type",
    "status",
    "merge_fields",
    "interests",
    "language",
    "vip",
    "location",
    "marketing_permissions",
    "ip_signup",
    "timestamp_signup",
    "ip_opt",
    "timestamp_opt",
)
_MERGE_FIELD_FIELDS = (
    "name",
    "tag",
    "required",
    "default_value",
    "public",
    "display_order",
    "options",
    "help_text",
)
_CAMPAIGN_FIELDS = (
    "settings",
    "recipients",
    "variate_settings",
    "tracking",
    "rss_opts",
    "social_card",
)
_LANDING_PAGE_FIELDS = (
    "name",
    "title",
    "description",
    "store_id",
    "list_id",
    "tracking",
)
_STORE_FIELDS = (
    "name",
    "currency_code",
    "platform",
    "domain",
    "is_syncing",
    "email_address",
    "money_format",
    "primary_locale",
    "timezone",
    "phone",
    "address",
)
_CUSTOMER_FIELDS = (
    "email_address",
    "opt_in_status",
    "company",
    "first_name",
    "last_name",
    "address",
)
_CART_FIELDS = (
    "customer",
    "currency_code",
    "order_total",
    "lines",
    "campaign_id",
    "checkout_url",
    "tax_total",
)
_LINE_FIELDS = ("product_id", "product_variant_id", "quantity", "price")
_ORDER_FIELDS = (
    "customer",
    "currency_code",
    "order_total",
    "lines",
    "campaign_id",
    "cart_id",
    "landing_site",
    "order_url",
    "financial_status",
    "fulfillment_status",
    "discount_total",
    "tax_total",
    "shipping_total",
    "tracking_code",
    "processed_at_foreign",
    "cancelled_at_foreign",
    "updated_at_foreign",
    "shipping_address",
    "billing_address",
    "promos",
    "outreach",
    "tracking_number",
    "tracking_carrier",
    "tracking_url",
)
_PRODUCT_FIELDS = (
    "title",
    "variants",
    "handle",
    "url",
    "description",
    "type",
    "vendor",
    "image_url",
    "images",
    "published_at_foreign",
)
_VARIANT_FIELDS = (
    "title",
    "url",
    "sku",
    "price",
    "inventory_quantity",
    "image_url",
    "backorders",
    "visibility",
)
_PROMO_RULE_FIELDS = (
    "description",
    "amount",
    "type",
    "target",
    "title",
    "starts_at",
    "ends_at",
    "enabled",
    "created_at_foreign",
    "updated_at_foreign",
)
_PROMO_CODE_FIELDS = (
    "code",
    "redemption_url",
    "usage_count",
    "enabled",
    "created_at_foreign",
    "updated_at_foreign",
)

ROUTES: dict[str, _Route] = {
    # Account
    "mailchimp.ping": _get("/ping", "health"),
    "mailchimp.get_account": _get("/", "account"),
    "mailchimp.list_activity_feed": _list(
        "/activity-feed/chimp-chatter", "chimp_chatter"
    ),
    "mailchimp.list_authorized_apps": _list("/authorized-apps", "apps"),
    "mailchimp.get_authorized_app": _get("/authorized-apps/{app_id}", "app"),
    "mailchimp.list_account_exports": _list("/account-exports", "exports"),
    "mailchimp.get_account_export": _get("/account-exports/{export_id}", "export"),
    "mailchimp.create_account_export": _post(
        "/account-exports",
        "export",
        body=("include_stages", "since_timestamp"),
        required=("include_stages",),
    ),
    "mailchimp.list_connected_sites": _list("/connected-sites", "sites"),
    "mailchimp.get_connected_site": _get(
        "/connected-sites/{connected_site_id}", "site"
    ),
    "mailchimp.create_connected_site": _post(
        "/connected-sites",
        "site",
        body=("foreign_id", "domain"),
        required=("foreign_id", "domain"),
    ),
    "mailchimp.delete_connected_site": _delete("/connected-sites/{connected_site_id}"),
    "mailchimp.verify_connected_site": _action(
        "/connected-sites/{connected_site_id}/actions/verify-script-installation",
        "verified",
    ),
    "mailchimp.enable_connected_site_pixel": _action(
        "/connected-sites/{connected_site_id}/actions/enable-pixel", "pixel_enabled"
    ),
    "mailchimp.disable_connected_site_pixel": _action(
        "/connected-sites/{connected_site_id}/actions/disable-pixel", "pixel_disabled"
    ),
    "mailchimp.list_verified_domains": _list(
        "/verified-domains", "domains", paged=False
    ),
    "mailchimp.get_verified_domain": _get("/verified-domains/{domain_name}", "domain"),
    "mailchimp.create_verified_domain": _post(
        "/verified-domains",
        "domain",
        body=("verification_email",),
        required=("verification_email",),
    ),
    "mailchimp.delete_verified_domain": _delete("/verified-domains/{domain_name}"),
    "mailchimp.verify_domain": _post(
        "/verified-domains/{domain_name}/actions/verify",
        "domain",
        body=("code",),
        required=("code",),
    ),
    "mailchimp.list_batch_webhooks": _list("/batch-webhooks", "webhooks"),
    "mailchimp.get_batch_webhook": _get(
        "/batch-webhooks/{batch_webhook_id}", "webhook"
    ),
    "mailchimp.create_batch_webhook": _post(
        "/batch-webhooks", "webhook", body=("url", "enabled"), required=("url",)
    ),
    "mailchimp.update_batch_webhook": _patch(
        "/batch-webhooks/{batch_webhook_id}", "webhook", body=("url", "enabled")
    ),
    "mailchimp.delete_batch_webhook": _delete("/batch-webhooks/{batch_webhook_id}"),
    "mailchimp.list_batches": _list("/batches", "batches"),
    "mailchimp.get_batch": _get("/batches/{batch_id}", "batch"),
    "mailchimp.delete_batch": _delete("/batches/{batch_id}"),
    "mailchimp.list_facebook_ads": _list("/facebook-ads", "facebook_ads", _SORT),
    "mailchimp.get_facebook_ad": _get("/facebook-ads/{outreach_id}", "facebook_ad"),
    # Audiences
    "mailchimp.create_audience": _post(
        "/lists",
        "audience",
        body=_AUDIENCE_FIELDS,
        required=(
            "name",
            "contact",
            "permission_reminder",
            "campaign_defaults",
            "email_type_option",
        ),
    ),
    "mailchimp.update_audience": _patch(_LIST, "audience", body=_AUDIENCE_FIELDS),
    "mailchimp.delete_audience": _delete(_LIST),
    "mailchimp.batch_subscribe_members": _post(
        _LIST,
        "result",
        body=("members", "update_existing", "sync_tags"),
        required=("members",),
        query=("skip_merge_validation", "skip_duplicate_check"),
    ),
    "mailchimp.list_audience_abuse_reports": _list(
        _LIST + "/abuse-reports", "abuse_reports"
    ),
    "mailchimp.get_audience_abuse_report": _get(
        _LIST + "/abuse-reports/{report_id}", "abuse_report"
    ),
    "mailchimp.list_audience_activity": _list(
        _LIST + "/activity", "activity", ("count", "offset"), paged=False
    ),
    "mailchimp.list_audience_clients": _list(
        _LIST + "/clients", "clients", paged=False
    ),
    "mailchimp.list_audience_growth_history": _list(
        _LIST + "/growth-history", "history", _SORT
    ),
    "mailchimp.get_audience_growth_month": _get(
        _LIST + "/growth-history/{month}", "growth"
    ),
    "mailchimp.list_audience_locations": _list(
        _LIST + "/locations", "locations", paged=False
    ),
    "mailchimp.search_audience_tags": _list(
        _LIST + "/tag-search", "tags", ("name",), paged=False
    ),
    "mailchimp.list_interest_categories": _list(
        _LIST + "/interest-categories", "categories", ("type",) + _SORT
    ),
    "mailchimp.get_interest_category": _get(_CATEGORY, "category"),
    "mailchimp.create_interest_category": _post(
        _LIST + "/interest-categories",
        "category",
        body=("title", "type", "display_order"),
        required=("title", "type"),
    ),
    "mailchimp.update_interest_category": _patch(
        _CATEGORY, "category", body=("title", "type", "display_order")
    ),
    "mailchimp.delete_interest_category": _delete(_CATEGORY),
    "mailchimp.list_interests": _list(_CATEGORY + "/interests", "interests"),
    "mailchimp.get_interest": _get(_CATEGORY + "/interests/{interest_id}", "interest"),
    "mailchimp.create_interest": _post(
        _CATEGORY + "/interests",
        "interest",
        body=("name", "display_order"),
        required=("name",),
    ),
    "mailchimp.update_interest": _patch(
        _CATEGORY + "/interests/{interest_id}",
        "interest",
        body=("name", "display_order"),
    ),
    "mailchimp.delete_interest": _delete(_CATEGORY + "/interests/{interest_id}"),
    "mailchimp.list_merge_fields": _list(
        _LIST + "/merge-fields", "merge_fields", ("type", "required")
    ),
    "mailchimp.get_merge_field": _get(
        _LIST + "/merge-fields/{merge_id}", "merge_field"
    ),
    "mailchimp.create_merge_field": _post(
        _LIST + "/merge-fields",
        "merge_field",
        body=_MERGE_FIELD_FIELDS + ("type",),
        required=("name", "type"),
    ),
    "mailchimp.update_merge_field": _patch(
        _LIST + "/merge-fields/{merge_id}", "merge_field", body=_MERGE_FIELD_FIELDS
    ),
    "mailchimp.delete_merge_field": _delete(_LIST + "/merge-fields/{merge_id}"),
    "mailchimp.list_audience_webhooks": _list(
        _LIST + "/webhooks", "webhooks", paged=False
    ),
    "mailchimp.get_audience_webhook": _get(_LIST + "/webhooks/{webhook_id}", "webhook"),
    "mailchimp.create_audience_webhook": _post(
        _LIST + "/webhooks",
        "webhook",
        body=("url", "events", "sources"),
        required=("url",),
    ),
    "mailchimp.update_audience_webhook": _patch(
        _LIST + "/webhooks/{webhook_id}", "webhook", body=("url", "events", "sources")
    ),
    "mailchimp.delete_audience_webhook": _delete(_LIST + "/webhooks/{webhook_id}"),
    "mailchimp.list_signup_forms": _list(
        _LIST + "/signup-forms", "signup_forms", paged=False
    ),
    "mailchimp.update_signup_form": _post(
        _LIST + "/signup-forms", "signup_form", body=("header", "contents", "styles")
    ),
    "mailchimp.list_audience_surveys": _list(
        _LIST + "/surveys", "surveys", paged=False
    ),
    "mailchimp.get_audience_survey": _get(_SURVEY, "survey"),
    "mailchimp.publish_survey": _post(_SURVEY + "/actions/publish", "survey"),
    "mailchimp.unpublish_survey": _post(_SURVEY + "/actions/unpublish", "survey"),
    "mailchimp.create_survey_campaign": _post(
        _SURVEY + "/actions/create-email", "campaign"
    ),
    "mailchimp.create_audience_survey": _post(
        _LIST + "/surveys", "survey", body=("title", "sections")
    ),
    "mailchimp.update_audience_survey": _patch(
        _SURVEY, "survey", body=("title", "is_piped_to_inbox", "sections")
    ),
    "mailchimp.delete_audience_survey": _delete(_SURVEY),
    "mailchimp.replicate_audience_survey": _post(
        _SURVEY + "/actions/replicate",
        "survey",
        body=("title", "target_list_id"),
        rename=(("target_list_id", "list_id"),),
    ),
    # Contacts
    "mailchimp.list_contact_audiences": _list("/audiences", "audiences"),
    "mailchimp.get_contact_audience": _get("/audiences/{audience_id}", "audience"),
    "mailchimp.list_contacts": _cursor_list(
        _CONTACTS,
        "contacts",
        (
            "count",
            "cursor",
            "created_before",
            "created_since",
            "updated_before",
            "updated_since",
        )
        + _SORT,
    ),
    "mailchimp.get_contact": _get(_CONTACT, "contact"),
    "mailchimp.create_contact": _post(
        _CONTACTS,
        "contact",
        body=_CONTACT_FIELDS + ("update_existing",),
        query=_CONTACT_WRITE_QUERY,
    ),
    "mailchimp.update_contact": _patch(
        _CONTACT, "contact", body=_CONTACT_FIELDS, query=_CONTACT_WRITE_QUERY
    ),
    "mailchimp.archive_contact": _action(_CONTACT + "/actions/archive", "archived"),
    "mailchimp.forget_contact": _action(_CONTACT + "/actions/forget", "forgotten"),
    # Members
    "mailchimp.add_member": _post(
        _LIST + "/members",
        "member",
        body=("email",) + _MEMBER_FIELDS + ("tags",),
        required=("email", "status"),
        rename=_EMAIL_ADDRESS,
        query=("skip_merge_validation",),
    ),
    "mailchimp.update_member": _patch(
        _MEMBER,
        "member",
        body=("new_email",) + _MEMBER_FIELDS,
        rename=(("new_email", "email_address"),),
        query=("skip_merge_validation",),
    ),
    "mailchimp.delete_member_permanently": _action(
        _MEMBER + "/actions/delete-permanent", "deleted"
    ),
    "mailchimp.list_member_activity": _list(
        _MEMBER + "/activity", "activity", ("action",), paged=False
    ),
    "mailchimp.list_member_activity_feed": _list(
        _MEMBER + "/activity-feed", "activity", ("activity_filters",)
    ),
    "mailchimp.list_member_events": _list(_MEMBER + "/events", "events"),
    "mailchimp.add_member_event": _action(
        _MEMBER + "/events",
        "created",
        body=("name", "properties", "is_syncing", "occurred_at"),
        required=("name",),
    ),
    "mailchimp.list_member_goals": _list(_MEMBER + "/goals", "goals", paged=False),
    "mailchimp.list_member_notes": _list(_MEMBER + "/notes", "notes", _SORT),
    "mailchimp.get_member_note": _get(_MEMBER + "/notes/{note_id}", "note"),
    "mailchimp.create_member_note": _post(
        _MEMBER + "/notes", "note", body=("note",), required=("note",)
    ),
    "mailchimp.update_member_note": _patch(
        _MEMBER + "/notes/{note_id}", "note", body=("note",), required=("note",)
    ),
    "mailchimp.delete_member_note": _delete(_MEMBER + "/notes/{note_id}"),
    "mailchimp.search_members": _get(
        "/search-members",
        "results",
        query=("query", "list_id"),
        required=("query", "list_id"),
    ),
    # Segments
    "mailchimp.create_segment": _post(
        _LIST + "/segments",
        "segment",
        body=("name", "static_segment", "options"),
        required=("name",),
    ),
    "mailchimp.update_segment": _patch(
        _SEGMENT, "segment", body=("name", "static_segment", "options")
    ),
    "mailchimp.delete_segment": _delete(_SEGMENT),
    "mailchimp.batch_update_segment_members": _post(
        _SEGMENT, "result", body=("members_to_add", "members_to_remove")
    ),
    "mailchimp.add_segment_member": _post(
        _SEGMENT + "/members",
        "member",
        body=("email",),
        required=("email",),
        rename=_EMAIL_ADDRESS,
    ),
    "mailchimp.remove_segment_member": _delete(_SEGMENT + "/members/{subscriber_hash}"),
    # Campaigns
    "mailchimp.update_campaign": _patch(
        _CAMPAIGN, "campaign", body=_CAMPAIGN_FIELDS, required=("settings",)
    ),
    "mailchimp.cancel_campaign_send": _action(
        _CAMPAIGN + "/actions/cancel-send", "cancelled"
    ),
    "mailchimp.replicate_campaign": _post(_CAMPAIGN + "/actions/replicate", "campaign"),
    "mailchimp.send_test_email": _action(
        _CAMPAIGN + "/actions/test",
        "sent",
        body=("test_emails", "send_type"),
        required=("test_emails", "send_type"),
    ),
    "mailchimp.pause_rss_campaign": _action(_CAMPAIGN + "/actions/pause", "paused"),
    "mailchimp.resume_rss_campaign": _action(_CAMPAIGN + "/actions/resume", "resumed"),
    "mailchimp.resend_campaign": _post(
        _CAMPAIGN + "/actions/create-resend", "campaign", body=("shortcut_type",)
    ),
    "mailchimp.get_campaign_content": _get(_CAMPAIGN + "/content", "content"),
    "mailchimp.set_campaign_content": _put(
        _CAMPAIGN + "/content",
        "content",
        body=("plain_text", "html", "url", "template", "archive", "variate_contents"),
    ),
    "mailchimp.get_campaign_send_checklist": _get(
        _CAMPAIGN + "/send-checklist", "checklist"
    ),
    "mailchimp.list_campaign_feedback": _list(
        _CAMPAIGN + "/feedback", "feedback", paged=False
    ),
    "mailchimp.get_campaign_feedback": _get(
        _CAMPAIGN + "/feedback/{feedback_id}", "feedback"
    ),
    "mailchimp.add_campaign_feedback": _post(
        _CAMPAIGN + "/feedback",
        "feedback",
        body=("message", "block_id", "is_complete"),
        required=("message",),
    ),
    "mailchimp.update_campaign_feedback": _patch(
        _CAMPAIGN + "/feedback/{feedback_id}",
        "feedback",
        body=("message", "block_id", "is_complete"),
    ),
    "mailchimp.delete_campaign_feedback": _delete(
        _CAMPAIGN + "/feedback/{feedback_id}"
    ),
    "mailchimp.search_campaigns": _get(
        "/search-campaigns", "results", query=("query",), required=("query",)
    ),
    "mailchimp.list_campaign_folders": _list("/campaign-folders", "folders"),
    "mailchimp.get_campaign_folder": _get("/campaign-folders/{folder_id}", "folder"),
    "mailchimp.create_campaign_folder": _post(
        "/campaign-folders", "folder", body=("name",), required=("name",)
    ),
    "mailchimp.update_campaign_folder": _patch(
        "/campaign-folders/{folder_id}", "folder", body=("name",), required=("name",)
    ),
    "mailchimp.delete_campaign_folder": _delete("/campaign-folders/{folder_id}"),
    # SMS campaigns
    "mailchimp.list_sms_campaigns": _list("/sms-campaigns", "sms_campaigns"),
    "mailchimp.get_sms_campaign": _get(_SMS_CAMPAIGN, "sms_campaign"),
    "mailchimp.create_sms_campaign": _post(
        "/sms-campaigns",
        "sms_campaign",
        body=("list_id",) + _SMS_CAMPAIGN_FIELDS,
        required=("name",),
    ),
    "mailchimp.update_sms_campaign": _patch(
        _SMS_CAMPAIGN, "sms_campaign", body=_SMS_CAMPAIGN_FIELDS
    ),
    "mailchimp.delete_sms_campaign": _delete(_SMS_CAMPAIGN),
    "mailchimp.get_sms_campaign_content": _get(_SMS_CAMPAIGN + "/content", "content"),
    "mailchimp.set_sms_campaign_content": _put(
        _SMS_CAMPAIGN + "/content",
        "content",
        body=("message_body", "media"),
        required=("message_body",),
    ),
    "mailchimp.send_sms_campaign": _action(_SMS_CAMPAIGN + "/actions/send", "sent"),
    "mailchimp.schedule_sms_campaign": _action(
        _SMS_CAMPAIGN + "/actions/schedule",
        "scheduled",
        body=("schedule_time",),
        required=("schedule_time",),
    ),
    "mailchimp.cancel_sms_campaign": _action(
        _SMS_CAMPAIGN + "/actions/cancel-send", "cancelled"
    ),
    # Templates
    "mailchimp.create_template": _post(
        "/templates",
        "template",
        body=("name", "html", "folder_id"),
        required=("name", "html"),
    ),
    "mailchimp.update_template": _patch(
        "/templates/{template_id}", "template", body=("name", "html", "folder_id")
    ),
    "mailchimp.delete_template": _delete("/templates/{template_id}"),
    "mailchimp.get_template_default_content": _get(
        "/templates/{template_id}/default-content", "content"
    ),
    "mailchimp.list_template_folders": _list("/template-folders", "folders"),
    "mailchimp.get_template_folder": _get("/template-folders/{folder_id}", "folder"),
    "mailchimp.create_template_folder": _post(
        "/template-folders", "folder", body=("name",), required=("name",)
    ),
    "mailchimp.update_template_folder": _patch(
        "/template-folders/{folder_id}", "folder", body=("name",), required=("name",)
    ),
    "mailchimp.delete_template_folder": _delete("/template-folders/{folder_id}"),
    # Automations
    "mailchimp.create_automation": _post(
        "/automations",
        "automation",
        body=("recipients", "trigger_settings", "settings"),
        required=("recipients", "trigger_settings"),
    ),
    "mailchimp.pause_automation": _action(
        _AUTOMATION + "/actions/pause-all-emails", "paused"
    ),
    "mailchimp.start_automation": _action(
        _AUTOMATION + "/actions/start-all-emails", "started"
    ),
    "mailchimp.archive_automation": _action(
        _AUTOMATION + "/actions/archive", "archived"
    ),
    "mailchimp.list_automation_emails": _list(
        _AUTOMATION + "/emails", "emails", paged=False
    ),
    "mailchimp.get_automation_email": _get(_AUTOMATION_EMAIL, "email"),
    "mailchimp.update_automation_email": _patch(
        _AUTOMATION_EMAIL, "email", body=("settings", "delay")
    ),
    "mailchimp.delete_automation_email": _delete(_AUTOMATION_EMAIL),
    "mailchimp.pause_automation_email": _action(
        _AUTOMATION_EMAIL + "/actions/pause", "paused"
    ),
    "mailchimp.start_automation_email": _action(
        _AUTOMATION_EMAIL + "/actions/start", "started"
    ),
    "mailchimp.list_automation_queue": _list(
        _AUTOMATION_EMAIL + "/queue", "queue", paged=False
    ),
    "mailchimp.get_automation_queue_member": _get(
        _AUTOMATION_EMAIL + "/queue/{subscriber_hash}", "member"
    ),
    "mailchimp.add_automation_queue_member": _post(
        _AUTOMATION_EMAIL + "/queue",
        "member",
        body=("email",),
        required=("email",),
        rename=_EMAIL_ADDRESS,
    ),
    "mailchimp.list_automation_removed_members": _list(
        _AUTOMATION + "/removed-subscribers", "subscribers", paged=False
    ),
    "mailchimp.get_automation_removed_member": _get(
        _AUTOMATION + "/removed-subscribers/{subscriber_hash}", "member"
    ),
    "mailchimp.remove_automation_member": _post(
        _AUTOMATION + "/removed-subscribers",
        "member",
        body=("email",),
        required=("email",),
        rename=_EMAIL_ADDRESS,
    ),
    "mailchimp.trigger_journey_step": _action(
        "/customer-journeys/journeys/{journey_id}/steps/{step_id}/actions/trigger",
        "triggered",
        body=("email",),
        required=("email",),
        rename=_EMAIL_ADDRESS,
    ),
    # Reports
    "mailchimp.list_report_abuse_reports": _list(
        _REPORT + "/abuse-reports", "abuse_reports", paged=False
    ),
    "mailchimp.get_report_abuse_report": _get(
        _REPORT + "/abuse-reports/{report_id}", "abuse_report"
    ),
    "mailchimp.list_report_advice": _list(_REPORT + "/advice", "advice", paged=False),
    "mailchimp.list_report_click_details": _list(
        _REPORT + "/click-details", "urls_clicked", _SORT
    ),
    "mailchimp.get_report_click_detail": _get(
        _REPORT + "/click-details/{link_id}", "click_detail"
    ),
    "mailchimp.list_report_click_members": _list(
        _REPORT + "/click-details/{link_id}/members", "members"
    ),
    "mailchimp.get_report_click_member": _get(
        _REPORT + "/click-details/{link_id}/members/{subscriber_hash}", "member"
    ),
    "mailchimp.get_report_domain_performance": _list(
        _REPORT + "/domain-performance", "domains", paged=False
    ),
    "mailchimp.list_report_product_activity": _list(
        _REPORT + "/ecommerce-product-activity", "products", ("sort_field",)
    ),
    "mailchimp.get_report_eepurl": _get(_REPORT + "/eepurl", "eepurl"),
    "mailchimp.list_report_email_activity": _list(
        _REPORT + "/email-activity", "emails", ("since",)
    ),
    "mailchimp.get_report_member_email_activity": _get(
        _REPORT + "/email-activity/{subscriber_hash}", "activity", query=("since",)
    ),
    "mailchimp.list_report_locations": _list(_REPORT + "/locations", "locations"),
    "mailchimp.list_report_open_details": _list(
        _REPORT + "/open-details", "members", ("since",) + _SORT
    ),
    "mailchimp.get_report_open_member": _get(
        _REPORT + "/open-details/{subscriber_hash}", "member"
    ),
    "mailchimp.list_report_sent_to": _list(_REPORT + "/sent-to", "sent_to"),
    "mailchimp.get_report_sent_to_member": _get(
        _REPORT + "/sent-to/{subscriber_hash}", "member"
    ),
    "mailchimp.list_report_sub_reports": _list(
        _REPORT + "/sub-reports", "reports", paged=False
    ),
    "mailchimp.list_report_unsubscribes": _list(
        _REPORT + "/unsubscribed", "unsubscribes"
    ),
    "mailchimp.get_report_unsubscribed_member": _get(
        _REPORT + "/unsubscribed/{subscriber_hash}", "member"
    ),
    "mailchimp.list_landing_page_reports": _list(
        "/reporting/landing-pages", "landing_pages"
    ),
    "mailchimp.get_landing_page_report": _get(
        "/reporting/landing-pages/{outreach_id}", "report"
    ),
    "mailchimp.list_facebook_ad_reports": _list(
        "/reporting/facebook-ads", "facebook_ads", _SORT
    ),
    "mailchimp.get_facebook_ad_report": _get(
        "/reporting/facebook-ads/{outreach_id}", "report"
    ),
    "mailchimp.list_facebook_ad_product_activity": _list(
        "/reporting/facebook-ads/{outreach_id}/ecommerce-product-activity",
        "products",
        ("sort_field",),
    ),
    "mailchimp.list_survey_reports": _list("/reporting/surveys", "surveys"),
    "mailchimp.get_survey_report": _get(_SURVEY_REPORT, "report"),
    "mailchimp.list_survey_question_reports": _list(
        _SURVEY_REPORT + "/questions", "questions", paged=False
    ),
    "mailchimp.get_survey_question_report": _get(
        _SURVEY_REPORT + "/questions/{question_id}", "question"
    ),
    "mailchimp.list_survey_question_answers": _list(
        _SURVEY_REPORT + "/questions/{question_id}/answers",
        "answers",
        ("respondent_familiarity_is",),
        paged=False,
    ),
    "mailchimp.list_survey_responses": _list(
        _SURVEY_REPORT + "/responses",
        "responses",
        ("answered_question", "chose_answer", "respondent_familiarity_is"),
        paged=False,
    ),
    "mailchimp.get_survey_response": _get(
        _SURVEY_REPORT + "/responses/{response_id}", "response"
    ),
    # Landing pages
    "mailchimp.list_landing_pages": _list(
        "/landing-pages", "landing_pages", ("count",) + _SORT, paged=False
    ),
    "mailchimp.get_landing_page": _get(_LANDING_PAGE, "landing_page"),
    "mailchimp.create_landing_page": _post(
        "/landing-pages",
        "landing_page",
        body=_LANDING_PAGE_FIELDS + ("type", "template_id"),
        query=("use_default_list",),
    ),
    "mailchimp.update_landing_page": _patch(
        _LANDING_PAGE, "landing_page", body=_LANDING_PAGE_FIELDS
    ),
    "mailchimp.delete_landing_page": _delete(_LANDING_PAGE),
    "mailchimp.publish_landing_page": _action(
        _LANDING_PAGE + "/actions/publish", "published"
    ),
    "mailchimp.unpublish_landing_page": _action(
        _LANDING_PAGE + "/actions/unpublish", "unpublished"
    ),
    "mailchimp.get_landing_page_content": _get(_LANDING_PAGE + "/content", "content"),
    # File manager
    "mailchimp.list_files": _list(
        "/file-manager/files", "files", ("type",) + _FILE_FILTERS + _SORT
    ),
    "mailchimp.get_file": _get("/file-manager/files/{file_id}", "file"),
    "mailchimp.upload_file": _post(
        "/file-manager/files",
        "file",
        body=("name", "file_data", "folder_id"),
        required=("name", "file_data"),
    ),
    "mailchimp.update_file": _patch(
        "/file-manager/files/{file_id}", "file", body=("name", "folder_id")
    ),
    "mailchimp.delete_file": _delete("/file-manager/files/{file_id}"),
    "mailchimp.list_file_folders": _list(
        "/file-manager/folders", "folders", _FILE_FILTERS
    ),
    "mailchimp.get_file_folder": _get("/file-manager/folders/{folder_id}", "folder"),
    "mailchimp.create_file_folder": _post(
        "/file-manager/folders", "folder", body=("name",), required=("name",)
    ),
    "mailchimp.update_file_folder": _patch(
        "/file-manager/folders/{folder_id}",
        "folder",
        body=("name",),
        required=("name",),
    ),
    "mailchimp.delete_file_folder": _delete("/file-manager/folders/{folder_id}"),
    "mailchimp.list_folder_files": _list(
        "/file-manager/folders/{folder_id}/files",
        "files",
        ("type",) + _FILE_FILTERS + _SORT,
    ),
    # E-commerce
    "mailchimp.list_all_orders": _list(
        "/ecommerce/orders",
        "orders",
        ("campaign_id", "outreach_id", "customer_id", "has_outreach"),
    ),
    "mailchimp.list_stores": _list("/ecommerce/stores", "stores"),
    "mailchimp.get_store": _get(_STORE, "store"),
    "mailchimp.create_store": _post(
        "/ecommerce/stores",
        "store",
        body=("id", "list_id") + _STORE_FIELDS,
        required=("id", "list_id", "name", "currency_code"),
    ),
    "mailchimp.update_store": _patch(_STORE, "store", body=_STORE_FIELDS),
    "mailchimp.delete_store": _delete(_STORE),
    "mailchimp.list_carts": _list(_STORE + "/carts", "carts"),
    "mailchimp.get_cart": _get(_CART, "cart"),
    "mailchimp.create_cart": _post(
        _STORE + "/carts",
        "cart",
        body=("id",) + _CART_FIELDS,
        required=("id", "customer", "currency_code", "order_total", "lines"),
    ),
    "mailchimp.update_cart": _patch(_CART, "cart", body=_CART_FIELDS),
    "mailchimp.delete_cart": _delete(_CART),
    "mailchimp.list_cart_lines": _list(_CART + "/lines", "lines"),
    "mailchimp.get_cart_line": _get(_CART + "/lines/{line_id}", "line"),
    "mailchimp.add_cart_line": _post(
        _CART + "/lines",
        "line",
        body=("id",) + _LINE_FIELDS,
        required=("id",) + _LINE_FIELDS,
    ),
    "mailchimp.update_cart_line": _patch(
        _CART + "/lines/{line_id}", "line", body=_LINE_FIELDS
    ),
    "mailchimp.delete_cart_line": _delete(_CART + "/lines/{line_id}"),
    "mailchimp.list_customers": _list(
        _STORE + "/customers", "customers", ("email_address",)
    ),
    "mailchimp.get_customer": _get(_STORE + "/customers/{customer_id}", "customer"),
    "mailchimp.create_customer": _post(
        _STORE + "/customers",
        "customer",
        body=("id",) + _CUSTOMER_FIELDS + ("sms_phone_number",),
        required=("id", "email_address", "opt_in_status"),
    ),
    "mailchimp.upsert_customer": _put(
        _STORE + "/customers/{customer_id}",
        "customer",
        body=("id",) + _CUSTOMER_FIELDS + ("sms_phone_number",),
        required=("id", "email_address", "opt_in_status"),
    ),
    "mailchimp.update_customer": _patch(
        _STORE + "/customers/{customer_id}",
        "customer",
        body=tuple(f for f in _CUSTOMER_FIELDS if f != "email_address"),
    ),
    "mailchimp.delete_customer": _delete(_STORE + "/customers/{customer_id}"),
    "mailchimp.list_orders": _list(
        _STORE + "/orders",
        "orders",
        ("customer_id", "has_outreach", "campaign_id", "outreach_id"),
    ),
    "mailchimp.get_order": _get(_ORDER, "order"),
    "mailchimp.create_order": _post(
        _STORE + "/orders",
        "order",
        body=("id",) + _ORDER_FIELDS,
        required=("id", "customer", "currency_code", "order_total", "lines"),
    ),
    "mailchimp.upsert_order": _put(
        _ORDER, "order", body=("id",) + _ORDER_FIELDS, required=("id",)
    ),
    "mailchimp.update_order": _patch(_ORDER, "order", body=_ORDER_FIELDS),
    "mailchimp.delete_order": _delete(_ORDER),
    "mailchimp.list_order_lines": _list(_ORDER + "/lines", "lines"),
    "mailchimp.get_order_line": _get(_ORDER + "/lines/{line_id}", "line"),
    "mailchimp.add_order_line": _post(
        _ORDER + "/lines",
        "line",
        body=("id", "discount") + _LINE_FIELDS + ("product",),
        required=("id",) + _LINE_FIELDS,
    ),
    "mailchimp.update_order_line": _patch(
        _ORDER + "/lines/{line_id}", "line", body=_LINE_FIELDS + ("discount",)
    ),
    "mailchimp.delete_order_line": _delete(_ORDER + "/lines/{line_id}"),
    "mailchimp.list_products": _list(_STORE + "/products", "products"),
    "mailchimp.get_product": _get(_PRODUCT, "product"),
    "mailchimp.create_product": _post(
        _STORE + "/products",
        "product",
        body=("id",) + _PRODUCT_FIELDS,
        required=("id", "title", "variants"),
    ),
    "mailchimp.upsert_product": _put(
        _PRODUCT, "product", body=("id",) + _PRODUCT_FIELDS, required=("id",)
    ),
    "mailchimp.update_product": _patch(_PRODUCT, "product", body=_PRODUCT_FIELDS),
    "mailchimp.delete_product": _delete(_PRODUCT),
    "mailchimp.list_product_variants": _list(_PRODUCT + "/variants", "variants"),
    "mailchimp.get_product_variant": _get(
        _PRODUCT + "/variants/{variant_id}", "variant"
    ),
    "mailchimp.create_product_variant": _post(
        _PRODUCT + "/variants",
        "variant",
        body=("id",) + _VARIANT_FIELDS,
        required=("id", "title"),
    ),
    "mailchimp.upsert_product_variant": _put(
        _PRODUCT + "/variants/{variant_id}",
        "variant",
        body=("id",) + _VARIANT_FIELDS,
        required=("id", "title"),
    ),
    "mailchimp.update_product_variant": _patch(
        _PRODUCT + "/variants/{variant_id}", "variant", body=_VARIANT_FIELDS
    ),
    "mailchimp.delete_product_variant": _delete(_PRODUCT + "/variants/{variant_id}"),
    "mailchimp.list_product_images": _list(_PRODUCT + "/images", "images"),
    "mailchimp.get_product_image": _get(_PRODUCT + "/images/{image_id}", "image"),
    "mailchimp.add_product_image": _post(
        _PRODUCT + "/images",
        "image",
        body=("id", "url", "variant_ids"),
        required=("id", "url"),
    ),
    "mailchimp.update_product_image": _patch(
        _PRODUCT + "/images/{image_id}", "image", body=("url", "variant_ids")
    ),
    "mailchimp.delete_product_image": _delete(_PRODUCT + "/images/{image_id}"),
    "mailchimp.list_promo_rules": _list(_STORE + "/promo-rules", "promo_rules"),
    "mailchimp.get_promo_rule": _get(_PROMO_RULE, "promo_rule"),
    "mailchimp.create_promo_rule": _post(
        _STORE + "/promo-rules",
        "promo_rule",
        body=("id",) + _PROMO_RULE_FIELDS,
        required=("id", "description", "amount", "type", "target"),
    ),
    "mailchimp.update_promo_rule": _patch(
        _PROMO_RULE, "promo_rule", body=_PROMO_RULE_FIELDS
    ),
    "mailchimp.delete_promo_rule": _delete(_PROMO_RULE),
    "mailchimp.list_promo_codes": _list(_PROMO_RULE + "/promo-codes", "promo_codes"),
    "mailchimp.get_promo_code": _get(
        _PROMO_RULE + "/promo-codes/{promo_code_id}", "promo_code"
    ),
    "mailchimp.create_promo_code": _post(
        _PROMO_RULE + "/promo-codes",
        "promo_code",
        body=("id",) + _PROMO_CODE_FIELDS,
        required=("id", "code", "redemption_url"),
    ),
    "mailchimp.update_promo_code": _patch(
        _PROMO_RULE + "/promo-codes/{promo_code_id}",
        "promo_code",
        body=_PROMO_CODE_FIELDS,
    ),
    "mailchimp.delete_promo_code": _delete(
        _PROMO_RULE + "/promo-codes/{promo_code_id}"
    ),
}
