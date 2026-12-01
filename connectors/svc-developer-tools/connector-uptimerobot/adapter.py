"""UptimeRobot adapter — pure business logic for the v2 and v3 APIs.

v2 quirks (see specs/connectors/uptimerobot.md):
- Every endpoint is POST with `application/x-www-form-urlencoded` body.
- Auth is the `api_key` form field, not an Authorization header.
- `format=json` is required or the API replies with XML.
- Responses wrap payloads in `{stat: "ok"|"fail", ...}`. Adapter unwraps and
  maps `stat: "fail"` to INVALID_TOKEN (key issues) or UPSTREAM_ERROR.
- IDs are integers, not strings.
- `custom_http_headers` is sent as a JSON-encoded string inside the form.

v3 quirks:
- REST + JSON under `/v3`, same API key sent as `Authorization: Bearer`.
- Errors use HTTP status codes, so HTTPClient's mapping applies directly.
- Lists paginate with a `nextLink` URL; the adapter returns only its
  `cursor` query value as `next_cursor` and never follows the link host.
"""

from __future__ import annotations

import json
import re
from typing import Any, Optional
from urllib.parse import parse_qs, quote, urlparse

import requests
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

BASE_URL = "https://api.uptimerobot.com"
V3_PREFIX = "/v3"

_NUMERIC_ID_RE = re.compile(r"^\d+$")
_INCIDENT_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")

_GET_MONITORS_FIELDS = (
    "monitors",
    "types",
    "statuses",
    "search",
    "custom_uptime_ratios",
    "custom_down_durations",
    "custom_uptime_ranges",
    "all_time_uptime_ratio",
    "all_time_uptime_durations",
    "logs",
    "logs_start_date",
    "logs_end_date",
    "log_types",
    "logs_limit",
    "response_times",
    "response_times_limit",
    "response_times_average",
    "response_times_start_date",
    "response_times_end_date",
    "alert_contacts",
    "mwindows",
    "ssl",
    "custom_http_headers",
    "custom_http_statuses",
    "timezone",
    "offset",
    "limit",
)

# http_password and custom_http_headers are left out: they carry the
# monitored site's credentials.
_MONITOR_OUTPUT_FIELDS = (
    "id",
    "friendly_name",
    "url",
    "type",
    "sub_type",
    "keyword_type",
    "keyword_case_type",
    "keyword_value",
    "http_username",
    "port",
    "status",
    "interval",
    "timeout",
    "create_datetime",
    "monitor_group",
    "is_group_main",
    "all_time_uptime_ratio",
    "all_time_uptime_durations",
    "custom_uptime_ratio",
    "custom_uptime_ranges",
    "custom_down_durations",
    "average_response_time",
    "ssl",
    "alert_contacts",
    "mwindows",
    "custom_http_statuses",
    "logs",
    "response_times",
)

_MONITOR_WRITE_FIELDS = (
    "sub_type",
    "port",
    "keyword_type",
    "keyword_case_type",
    "keyword_value",
    "interval",
    "timeout",
    "http_username",
    "http_password",
    "http_auth_type",
    "http_method",
    "post_type",
    "post_value",
    "post_content_type",
    "alert_contacts",
    "mwindows",
    "custom_http_headers",
    "custom_http_statuses",
    "ignore_ssl_errors",
    "disable_domain_expire_notifications",
)

# v3 monitor params shared by create and update, snake_case -> camelCase.
_V3_MONITOR_FIELDS = {
    "url": "url",
    "timeout": "timeout",
    "port": "port",
    "keyword_type": "keywordType",
    "keyword_case_type": "keywordCaseType",
    "keyword_value": "keywordValue",
    "grace_period": "gracePeriod",
    "http_method_type": "httpMethodType",
    "auth_type": "authType",
    "http_username": "httpUsername",
    "http_password": "httpPassword",
    "post_value_type": "postValueType",
    "post_value_data": "postValueData",
    "custom_http_headers": "customHttpHeaders",
    "success_http_response_codes": "successHttpResponseCodes",
    "check_ssl_errors": "checkSSLErrors",
    "ssl_expiration_reminder": "sslExpirationReminder",
    "domain_expiration_reminder": "domainExpirationReminder",
    "follow_redirections": "followRedirections",
    "assigned_alert_contacts": "assignedAlertContacts",
    "tag_names": "tagNames",
    "maintenance_windows_ids": "maintenanceWindowsIds",
    "region_data": "regionData",
    "response_time_threshold": "responseTimeThreshold",
    "group_id": "groupId",
    "custom_fields": "customFields",
    "config": "config",
}

_V3_MONITOR_REQUIRED = {
    "HTTP": ("url", "timeout"),
    "KEYWORD": (
        "url",
        "timeout",
        "keyword_type",
        "keyword_case_type",
        "keyword_value",
    ),
    "PING": ("url", "timeout"),
    "PORT": ("url", "port", "timeout"),
    "HEARTBEAT": (),
    "DNS": ("url", "config"),
    "API": ("url", "timeout", "config"),
    "UDP": ("url", "port", "timeout", "config"),
    "VISUAL_COMPARISON": ("url", "config"),
    "DEPENDENCY": ("url", "timeout", "config"),
}

# apiKey is the monitor-specific API key; httpPassword and
# customHttpHeaders carry the monitored site's credentials.
_MONITOR_SECRET_FIELDS = ("apiKey", "httpPassword", "customHttpHeaders")

_V3_PSP_FIELDS = {
    "friendly_name": "friendlyName",
    "monitor_ids": "monitorIds",
    "tag_ids": "tagIds",
    "auto_add_monitors": "autoAddMonitors",
    "password": "password",
    "custom_domain": "customDomain",
    "hide_url_links": "hideUrlLinks",
    "no_index": "noIndex",
    "ga_code": "gaCode",
    "sort": "sort",
    "status": "status",
    "subscription": "subscription",
    "share_analytics_consent": "shareAnalyticsConsent",
    "homepage_link": "homepageLink",
    "show_cookie_bar": "showCookieBar",
    "use_small_cookie_consent_modal": "useSmallCookieConsentModal",
    "custom_settings": "customSettings",
}

_V3_M_WINDOW_FIELDS = {
    "name": "name",
    "interval": "interval",
    "date": "date",
    "time": "time",
    "duration": "duration",
    "days": "days",
    "monitor_ids": "monitorIds",
}

_INTEGRATION_COMMON_FIELDS = (
    "friendly_name",
    "enable_notifications_for",
    "ssl_expiration_reminder",
)

_INTEGRATION_DATA_KEYS = {
    "friendly_name": "friendlyName",
    "enable_notifications_for": "enableNotificationsFor",
    "ssl_expiration_reminder": "sslExpirationReminder",
    "webhook_url": "webhookURL",
    "custom_value": "customValue",
    "url_to_notify": "urlToNotify",
    "post_value": "postValue",
    "send_as_query_string": "sendAsQueryString",
    "send_as_json": "sendAsJSON",
    "send_as_post_parameters": "sendAsPostParameters",
    "custom_headers": "customHeaders",
    "hook_url": "hookURL",
    "integration_key": "integrationKey",
    "location": "location",
    "auto_resolve": "autoResolve",
    "room_url": "roomURL",
    "custom_message": "customMessage",
    "access_token": "accessToken",
    "user_key": "userKey",
    "priority": "priority",
}

# Per type: (fields the type accepts, fields required on create).
_INTEGRATION_TYPES = {
    "Slack": (("webhook_url", "custom_value"), ("webhook_url", "custom_value")),
    "Telegram": ((), ()),
    "MSTeams": (("webhook_url",), ("webhook_url",)),
    "Webhook": (
        (
            "url_to_notify",
            "post_value",
            "send_as_query_string",
            "send_as_json",
            "send_as_post_parameters",
            "custom_headers",
        ),
        ("url_to_notify", "post_value"),
    ),
    "Zapier": (("hook_url",), ("hook_url",)),
    "Pagerduty": (
        ("integration_key", "location", "auto_resolve"),
        ("integration_key",),
    ),
    "GoogleChat": (("room_url", "custom_message"), ("room_url", "custom_message")),
    "Discord": (("webhook_url", "custom_value"), ("webhook_url", "custom_value")),
    "Splunk": (("url_to_notify",), ("url_to_notify",)),
    "PushBullet": (("access_token",), ("access_token",)),
    "Pushover": (("user_key", "priority"), ("user_key",)),
    "Mattermost": (("webhook_url", "custom_value"), ("webhook_url", "custom_value")),
}

# These types store a third-party credential in the value fields: the
# PagerDuty routing key, the Pushbullet token, or a webhook URL that lets
# its holder post to the target.
_INTEGRATION_SECRET_VALUE_TYPES = {
    "pagerduty",
    "pushbullet",
    "slack",
    "discord",
    "mattermost",
    "msteams",
    "googlechat",
    "zapier",
    "splunk",
}
# v2 alert contact types whose value is such a credential: 8=Pushbullet,
# 9=Zapier, 14=Slack, 15=Discord, 20=Microsoft Teams.
_V2_SECRET_VALUE_TYPES = {"8", "9", "14", "15", "20"}
# httpPassword and customHeaders are the webhook target's credentials.
_CONTACT_SECRET_FIELDS = ("httpPassword", "customHeaders")
_INTEGRATION_VALUE_FIELDS = (
    "value",
    "customValue",
    "customValue2",
    "customValue3",
    "customValue4",
)

# Errors whose code/message indicates the credential itself is bad.
# UptimeRobot returns these as HTTP 200 with stat=fail.
_API_KEY_ERROR_TYPES = {"invalid_parameter", "not_found"}
_API_KEY_ERROR_HINTS = (
    "api_key",
    "api key",
    "apikey",
    "monitor-specific api key",
)


class UptimeRobotAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = HTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "uptimerobot.get_account_details", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Account
            "uptimerobot.get_account_details": self._get_account_details,
            "uptimerobot.get_user": self._get_user,
            # Monitors
            "uptimerobot.get_monitors": self._get_monitors,
            "uptimerobot.get_monitor": self._get_monitor,
            "uptimerobot.get_monitors_v3": self._get_monitors_v3,
            "uptimerobot.new_monitor_v3": self._new_monitor_v3,
            "uptimerobot.edit_monitor_v3": self._edit_monitor_v3,
            "uptimerobot.new_monitor": self._new_monitor,
            "uptimerobot.edit_monitor": self._edit_monitor,
            "uptimerobot.delete_monitor": self._delete_monitor,
            "uptimerobot.reset_monitor": self._reset_monitor,
            "uptimerobot.pause_monitor": self._pause_monitor,
            "uptimerobot.start_monitor": self._start_monitor,
            "uptimerobot.bulk_pause_monitors": self._bulk_pause_monitors,
            "uptimerobot.bulk_start_monitors": self._bulk_start_monitors,
            "uptimerobot.bulk_edit_monitors": self._bulk_edit_monitors,
            # Monitor stats and dependencies
            "uptimerobot.get_uptime_stats": self._get_uptime_stats,
            "uptimerobot.get_monitor_uptime_stats": self._get_monitor_uptime_stats,
            "uptimerobot.get_monitor_response_times": self._get_monitor_response_times,
            "uptimerobot.get_monitor_response_times_by_region": (
                self._get_monitor_response_times_by_region
            ),
            "uptimerobot.get_dependency_status": self._get_dependency_status,
            "uptimerobot.get_dependency_incidents": self._get_dependency_incidents,
            # Storm protection
            "uptimerobot.get_storm_protection": self._get_storm_protection,
            "uptimerobot.edit_storm_protection": self._edit_storm_protection,
            # Monitor groups
            "uptimerobot.get_monitor_groups": self._get_monitor_groups,
            "uptimerobot.get_monitor_group": self._get_monitor_group,
            "uptimerobot.new_monitor_group": self._new_monitor_group,
            "uptimerobot.edit_monitor_group": self._edit_monitor_group,
            "uptimerobot.delete_monitor_group": self._delete_monitor_group,
            # Tags
            "uptimerobot.get_tags": self._get_tags,
            "uptimerobot.delete_tag": self._delete_tag,
            # Incidents
            "uptimerobot.get_incidents": self._get_incidents,
            "uptimerobot.get_incident": self._get_incident,
            "uptimerobot.get_incident_comments": self._get_incident_comments,
            "uptimerobot.new_incident_comment": self._new_incident_comment,
            "uptimerobot.edit_incident_comment": self._edit_incident_comment,
            "uptimerobot.delete_incident_comment": self._delete_incident_comment,
            "uptimerobot.get_incident_activity_log": self._get_incident_activity_log,
            "uptimerobot.get_incident_alerts": self._get_incident_alerts,
            # Alert contacts
            "uptimerobot.get_alert_contacts": self._get_alert_contacts,
            "uptimerobot.get_alert_contact": self._get_alert_contact,
            "uptimerobot.get_all_alert_contacts": self._get_all_alert_contacts,
            "uptimerobot.new_alert_contact": self._new_alert_contact,
            "uptimerobot.edit_alert_contact": self._edit_alert_contact,
            "uptimerobot.edit_alert_contact_v3": self._edit_alert_contact_v3,
            "uptimerobot.delete_alert_contact": self._delete_alert_contact,
            # Integrations
            "uptimerobot.get_integrations": self._get_integrations,
            "uptimerobot.get_integration": self._get_integration,
            "uptimerobot.new_integration": self._new_integration,
            "uptimerobot.edit_integration": self._edit_integration,
            "uptimerobot.delete_integration": self._delete_integration,
            # Maintenance windows
            "uptimerobot.get_m_windows": self._get_m_windows,
            "uptimerobot.get_m_window": self._get_m_window,
            "uptimerobot.new_m_window": self._new_m_window,
            "uptimerobot.edit_m_window": self._edit_m_window,
            "uptimerobot.new_m_window_v3": self._new_m_window_v3,
            "uptimerobot.edit_m_window_v3": self._edit_m_window_v3,
            "uptimerobot.delete_m_window": self._delete_m_window,
            # Public status pages
            "uptimerobot.get_psps": self._get_psps,
            "uptimerobot.get_psp": self._get_psp,
            "uptimerobot.new_psp": self._new_psp,
            "uptimerobot.edit_psp": self._edit_psp,
            "uptimerobot.new_psp_v3": self._new_psp_v3,
            "uptimerobot.edit_psp_v3": self._edit_psp_v3,
            "uptimerobot.delete_psp": self._delete_psp,
            # Status page announcements
            "uptimerobot.get_announcements": self._get_announcements,
            "uptimerobot.get_announcement": self._get_announcement,
            "uptimerobot.new_announcement": self._new_announcement,
            "uptimerobot.edit_announcement": self._edit_announcement,
            "uptimerobot.delete_announcement": self._delete_announcement,
            "uptimerobot.pin_announcement": self._pin_announcement,
            "uptimerobot.unpin_announcement": self._unpin_announcement,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

        return handler(params, credentials)

    # --- HTTP plumbing ----------------------------------------------------

    def _post(self, path: str, credentials: dict, fields: dict) -> dict:
        """POST form-encoded body and unwrap UptimeRobot's stat envelope."""
        api_key = credentials.get("api_key")
        if not api_key:
            raise ExecutionError(INVALID_TOKEN, "missing api_key credential")

        body: dict[str, Any] = {"api_key": api_key, "format": "json"}
        for key, value in fields.items():
            if value is None:
                continue
            if isinstance(value, bool):
                body[key] = "1" if value else "0"
            elif isinstance(value, (dict, list)):
                # custom_http_headers is the canonical case — UptimeRobot
                # expects a JSON-encoded string inside the form field.
                body[key] = json.dumps(value)
            else:
                body[key] = value

        resp = self.http.post(
            path,
            data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        try:
            payload = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON response from UptimeRobot: {e}"
            ) from e

        stat = payload.get("stat")
        if stat == "ok":
            return payload

        error = payload.get("error") or {}
        message = (
            error.get("message") if isinstance(error, dict) else str(error)
        ) or "uptimerobot request failed"
        error_type = (error.get("type", "") if isinstance(error, dict) else "").lower()

        if error_type in _API_KEY_ERROR_TYPES and any(
            hint in message.lower() for hint in _API_KEY_ERROR_HINTS
        ):
            raise ExecutionError(INVALID_TOKEN, message)
        raise ExecutionError(UPSTREAM_ERROR, message)

    def _v3(
        self,
        method: str,
        path: str,
        credentials: dict,
        query: Optional[dict] = None,
        body: Optional[dict] = None,
    ) -> Any:
        """Call a v3 JSON endpoint with the API key as a bearer token."""
        api_key = credentials.get("api_key")
        if not api_key:
            raise ExecutionError(INVALID_TOKEN, "missing api_key credential")

        kwargs: dict[str, Any] = {
            "headers": {
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
            }
        }
        if query:
            cleaned = {}
            for key, value in query.items():
                if value is None:
                    continue
                if isinstance(value, bool):
                    value = "true" if value else "false"
                cleaned[key] = value
            if cleaned:
                kwargs["params"] = cleaned
        if body is not None:
            kwargs["json"] = {k: v for k, v in body.items() if v is not None}

        resp = self.http.request(method, f"{V3_PREFIX}{path}", **kwargs)
        if not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON response from UptimeRobot: {e}"
            ) from e

    def _v3_list(
        self, path: str, key: str, credentials: dict, query: Optional[dict] = None
    ) -> dict:
        payload = self._v3("GET", path, credentials, query=query)
        if isinstance(payload, list):
            return {key: payload, "next_cursor": None}
        return {key: payload.get("data") or [], "next_cursor": _next_cursor(payload)}

    # --- Account ----------------------------------------------------------

    def _get_account_details(self, params: dict, credentials: dict) -> dict:
        payload = self._post("/v2/getAccountDetails", credentials, {})
        account = payload.get("account") or {}
        return {
            "account": {
                "email": account.get("email"),
                "user_id": account.get("user_id"),
                "firstname": account.get("firstname"),
                "sms_credits": account.get("sms_credits"),
                "monitor_limit": account.get("monitor_limit"),
                "monitor_interval": account.get("monitor_interval"),
                "up_monitors": account.get("up_monitors"),
                "down_monitors": account.get("down_monitors"),
                "paused_monitors": account.get("paused_monitors"),
                "registered_at": account.get("registered_at"),
                "payment_processor": account.get("payment_processor"),
                "payment_period": account.get("payment_period"),
            }
        }

    def _get_user(self, params: dict, credentials: dict) -> dict:
        return {"user": self._v3("GET", "/user/me", credentials)}

    # --- Monitors ---------------------------------------------------------

    def _get_monitors(self, params: dict, credentials: dict) -> dict:
        fields = {name: params.get(name) for name in _GET_MONITORS_FIELDS}
        payload = self._post("/v2/getMonitors", credentials, fields)
        monitors = [
            {name: m.get(name) for name in _MONITOR_OUTPUT_FIELDS}
            for m in payload.get("monitors") or []
        ]
        return {
            "monitors": monitors,
            "pagination": payload.get("pagination"),
        }

    def _new_monitor(self, params: dict, credentials: dict) -> dict:
        for field in ("friendly_name", "url", "type"):
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        fields = {
            "friendly_name": params["friendly_name"],
            "url": params["url"],
            "type": params["type"],
            **{name: params.get(name) for name in _MONITOR_WRITE_FIELDS},
        }
        payload = self._post("/v2/newMonitor", credentials, fields)
        monitor = payload.get("monitor") or {}
        return {"monitor": {"id": monitor.get("id"), "status": monitor.get("status")}}

    def _edit_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_id = params.get("id")
        if monitor_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        fields = {
            "id": monitor_id,
            "friendly_name": params.get("friendly_name"),
            "url": params.get("url"),
            "status": params.get("status"),
            **{name: params.get(name) for name in _MONITOR_WRITE_FIELDS},
        }
        payload = self._post("/v2/editMonitor", credentials, fields)
        monitor = payload.get("monitor") or {}
        return {"monitor": {"id": monitor.get("id")}}

    def _delete_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_id = params.get("id")
        if monitor_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        payload = self._post("/v2/deleteMonitor", credentials, {"id": monitor_id})
        monitor = payload.get("monitor") or {}
        return {"monitor": {"id": monitor.get("id")}}

    def _reset_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_id = params.get("id")
        if monitor_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        payload = self._post("/v2/resetMonitor", credentials, {"id": monitor_id})
        monitor = payload.get("monitor") or {}
        return {"monitor": {"id": monitor.get("id")}}

    # --- Alert contacts ---------------------------------------------------

    def _get_alert_contacts(self, params: dict, credentials: dict) -> dict:
        fields = {
            "alert_contacts": params.get("alert_contacts"),
            "offset": params.get("offset"),
            "limit": params.get("limit"),
        }
        payload = self._post("/v2/getAlertContacts", credentials, fields)
        contacts = [
            _scrub_v2_contact(
                {
                    "id": c.get("id"),
                    "friendly_name": c.get("friendly_name"),
                    "type": c.get("type"),
                    "status": c.get("status"),
                    "value": c.get("value"),
                }
            )
            for c in payload.get("alert_contacts") or []
        ]
        return {
            "alert_contacts": contacts,
            "pagination": payload.get("pagination"),
        }

    def _new_alert_contact(self, params: dict, credentials: dict) -> dict:
        for field in ("type", "value", "friendly_name"):
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        payload = self._post(
            "/v2/newAlertContact",
            credentials,
            {
                "type": params["type"],
                "value": params["value"],
                "friendly_name": params["friendly_name"],
            },
        )
        contact = payload.get("alertcontact") or {}
        return {
            "alert_contact": {
                "id": contact.get("id"),
                "status": contact.get("status"),
            }
        }

    def _edit_alert_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = params.get("id")
        if contact_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        fields = {
            "id": contact_id,
            "friendly_name": params.get("friendly_name"),
            "value": params.get("value"),
        }
        payload = self._post("/v2/editAlertContact", credentials, fields)
        contact = payload.get("alertcontact") or payload.get("alert_contact") or {}
        return {"alert_contact": {"id": contact.get("id")}}

    def _get_alert_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = _path_id(params, "id")
        payload = self._v3("GET", f"/alert-contacts/{contact_id}", credentials)
        return {"alert_contact": _scrub_contact(payload)}

    def _edit_alert_contact_v3(self, params: dict, credentials: dict) -> dict:
        contact_id = _path_id(params, "id")
        body = {
            "friendlyName": params.get("friendly_name"),
            "enableNotificationsFor": params.get("enable_notifications_for"),
            "sslExpirationReminder": params.get("ssl_expiration_reminder"),
            "isActive": params.get("is_active"),
        }
        if all(v is None for v in body.values()):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to change is required"
            )
        payload = self._v3(
            "PATCH", f"/alert-contacts/{contact_id}", credentials, body=body
        )
        return {"alert_contact": _scrub_contact(payload)}

    def _get_all_alert_contacts(self, params: dict, credentials: dict) -> dict:
        payload = self._v3("GET", "/user/all-alert-contacts", credentials)
        entries = payload if isinstance(payload, list) else []
        return {
            "alert_contacts": [
                {
                    **entry,
                    "alertContacts": [
                        _scrub_contact(c) for c in entry.get("alertContacts") or []
                    ],
                }
                if isinstance(entry, dict)
                else entry
                for entry in entries
            ]
        }

    def _delete_alert_contact(self, params: dict, credentials: dict) -> dict:
        contact_id = params.get("id")
        if contact_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        payload = self._post("/v2/deleteAlertContact", credentials, {"id": contact_id})
        contact = payload.get("alertcontact") or {}
        return {"alert_contact": {"id": contact.get("id")}}

    # --- Maintenance windows ----------------------------------------------

    def _get_m_windows(self, params: dict, credentials: dict) -> dict:
        fields = {
            "mwindows": params.get("mwindows"),
            "offset": params.get("offset"),
            "limit": params.get("limit"),
        }
        payload = self._post("/v2/getMWindows", credentials, fields)
        windows = [
            {
                "id": w.get("id"),
                "user": w.get("user"),
                "type": w.get("type"),
                "friendly_name": w.get("friendly_name"),
                "start_time": w.get("start_time"),
                "duration": w.get("duration"),
                "value": w.get("value"),
                "status": w.get("status"),
            }
            for w in payload.get("mwindows") or []
        ]
        return {
            "mwindows": windows,
            "pagination": payload.get("pagination"),
        }

    def _get_m_window(self, params: dict, credentials: dict) -> dict:
        window_id = _path_id(params, "id")
        payload = self._v3("GET", f"/maintenance-windows/{window_id}", credentials)
        return {"mwindow": payload}

    def _new_m_window(self, params: dict, credentials: dict) -> dict:
        for field in ("friendly_name", "type", "start_time", "duration"):
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        # `value` is required by upstream for weekly/monthly windows but is
        # ignored for type=1 (once) and type=2 (daily). Don't gate on it here.
        fields = {
            "friendly_name": params["friendly_name"],
            "type": params["type"],
            "value": params.get("value"),
            "start_time": params["start_time"],
            "duration": params["duration"],
        }
        payload = self._post("/v2/newMWindow", credentials, fields)
        window = payload.get("mwindow") or {}
        return {"mwindow": {"id": window.get("id"), "status": window.get("status")}}

    def _new_m_window_v3(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "interval", "date", "time", "duration"):
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        body = {
            **_camel(params, _V3_M_WINDOW_FIELDS),
            "autoAddMonitors": params.get("auto_add_monitors"),
        }
        payload = self._v3("POST", "/maintenance-windows", credentials, body=body)
        return {"mwindow": payload}

    def _edit_m_window_v3(self, params: dict, credentials: dict) -> dict:
        window_id = _path_id(params, "id")
        body = {
            **_camel(params, _V3_M_WINDOW_FIELDS),
            "status": params.get("status"),
        }
        if all(v is None for v in body.values()):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to change is required"
            )
        payload = self._v3(
            "PATCH", f"/maintenance-windows/{window_id}", credentials, body=body
        )
        return {"mwindow": payload}

    def _edit_m_window(self, params: dict, credentials: dict) -> dict:
        window_id = params.get("id")
        if window_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        fields = {
            "id": window_id,
            "friendly_name": params.get("friendly_name"),
            "value": params.get("value"),
            "start_time": params.get("start_time"),
            "duration": params.get("duration"),
            "status": params.get("status"),
        }
        payload = self._post("/v2/editMWindow", credentials, fields)
        window = payload.get("mwindow") or {}
        return {"mwindow": {"id": window.get("id")}}

    def _delete_m_window(self, params: dict, credentials: dict) -> dict:
        window_id = params.get("id")
        if window_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        payload = self._post("/v2/deleteMWindow", credentials, {"id": window_id})
        window = payload.get("mwindow") or {}
        return {"mwindow": {"id": window.get("id")}}

    # --- Public Status Pages ---------------------------------------------

    def _get_psps(self, params: dict, credentials: dict) -> dict:
        fields = {
            "psps": params.get("psps"),
            "offset": params.get("offset"),
            "limit": params.get("limit"),
        }
        payload = self._post("/v2/getPSPs", credentials, fields)
        psps = [
            {
                "id": p.get("id"),
                "friendly_name": p.get("friendly_name"),
                "monitors": p.get("monitors"),
                "custom_domain": p.get("custom_domain"),
                "standard_url": p.get("standard_url"),
                "status": p.get("status"),
                "sort": p.get("sort"),
                "hide_url_links": p.get("hide_url_links"),
            }
            for p in payload.get("psps") or []
        ]
        return {
            "psps": psps,
            "pagination": payload.get("pagination"),
        }

    def _new_psp(self, params: dict, credentials: dict) -> dict:
        for field in ("type", "friendly_name", "monitors"):
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        fields = {
            "type": params["type"],
            "friendly_name": params["friendly_name"],
            "monitors": params["monitors"],
            "custom_domain": params.get("custom_domain"),
            "password": params.get("password"),
            "sort": params.get("sort"),
            "hide_url_links": params.get("hide_url_links"),
            "status": params.get("status"),
        }
        payload = self._post("/v2/newPSP", credentials, fields)
        psp = payload.get("psp") or {}
        return {"psp": {"id": psp.get("id"), "status": psp.get("status")}}

    def _edit_psp(self, params: dict, credentials: dict) -> dict:
        psp_id = params.get("id")
        if psp_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        fields = {
            "id": psp_id,
            "type": params.get("type"),
            "friendly_name": params.get("friendly_name"),
            "monitors": params.get("monitors"),
            "custom_domain": params.get("custom_domain"),
            "password": params.get("password"),
            "sort": params.get("sort"),
            "hide_url_links": params.get("hide_url_links"),
            "status": params.get("status"),
        }
        payload = self._post("/v2/editPSP", credentials, fields)
        psp = payload.get("psp") or {}
        return {"psp": {"id": psp.get("id")}}

    def _get_psp(self, params: dict, credentials: dict) -> dict:
        psp_id = _path_id(params, "id")
        return {"psp": self._v3("GET", f"/psps/{psp_id}", credentials)}

    def _new_psp_v3(self, params: dict, credentials: dict) -> dict:
        if params.get("friendly_name") in (None, ""):
            raise ExecutionError(BAD_REQUEST, "friendly_name is required")
        body = _camel(params, _V3_PSP_FIELDS)
        return {"psp": self._v3("POST", "/psps", credentials, body=body)}

    def _edit_psp_v3(self, params: dict, credentials: dict) -> dict:
        psp_id = _path_id(params, "id")
        body = {
            **_camel(params, _V3_PSP_FIELDS),
            "pinnedAnnouncementId": params.get("pinned_announcement_id"),
        }
        if all(v is None for v in body.values()):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to change is required"
            )
        return {"psp": self._v3("PATCH", f"/psps/{psp_id}", credentials, body=body)}

    def _delete_psp(self, params: dict, credentials: dict) -> dict:
        psp_id = params.get("id")
        if psp_id in (None, ""):
            raise ExecutionError(BAD_REQUEST, "id is required")
        payload = self._post("/v2/deletePSP", credentials, {"id": psp_id})
        psp = payload.get("psp") or {}
        return {"psp": {"id": psp.get("id")}}

    # --- Monitors (v3) ----------------------------------------------------

    def _get_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_id = _path_id(params, "id")
        payload = self._v3("GET", f"/monitors/{monitor_id}", credentials)
        return {"monitor": scrub.drop(payload, _MONITOR_SECRET_FIELDS)}

    def _get_monitors_v3(self, params: dict, credentials: dict) -> dict:
        query = {
            "name": params.get("name"),
            "url": params.get("url"),
            "status": _csv(params.get("status")),
            "tags": _csv(params.get("tags")),
            "groupId": params.get("group_id"),
            "customField": params.get("custom_field"),
            "limit": params.get("limit"),
            "cursor": params.get("cursor"),
        }
        result = self._v3_list("/monitors", "monitors", credentials, query)
        result["monitors"] = [
            scrub.drop(m, _MONITOR_SECRET_FIELDS) for m in result["monitors"]
        ]
        return result

    def _new_monitor_v3(self, params: dict, credentials: dict) -> dict:
        for field in ("friendly_name", "type", "interval"):
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        monitor_type = params["type"]
        if monitor_type not in _V3_MONITOR_REQUIRED:
            raise ExecutionError(BAD_REQUEST, f"unsupported type: {monitor_type}")
        for field in _V3_MONITOR_REQUIRED[monitor_type]:
            if params.get(field) in (None, ""):
                raise ExecutionError(
                    BAD_REQUEST, f"{field} is required for {monitor_type} monitors"
                )
        body = {
            "friendlyName": params["friendly_name"],
            "type": monitor_type,
            "interval": params["interval"],
            **_camel(params, _V3_MONITOR_FIELDS),
        }
        payload = self._v3("POST", "/monitors", credentials, body=body)
        return {"monitor": scrub.drop(payload, _MONITOR_SECRET_FIELDS)}

    def _edit_monitor_v3(self, params: dict, credentials: dict) -> dict:
        monitor_id = _path_id(params, "id")
        body = {
            "friendlyName": params.get("friendly_name"),
            "type": params.get("type"),
            "interval": params.get("interval"),
            "portAlertCondition": params.get("port_alert_condition"),
            **_camel(params, _V3_MONITOR_FIELDS),
        }
        if all(v is None for v in body.values()):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to change is required"
            )
        payload = self._v3("PATCH", f"/monitors/{monitor_id}", credentials, body=body)
        return {"monitor": scrub.drop(payload, _MONITOR_SECRET_FIELDS)}

    def _pause_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_id = _path_id(params, "id")
        payload = self._v3(
            "POST", f"/monitors/{monitor_id}/pause", credentials, body={}
        )
        return {"monitor": scrub.drop(payload, _MONITOR_SECRET_FIELDS)}

    def _start_monitor(self, params: dict, credentials: dict) -> dict:
        monitor_id = _path_id(params, "id")
        payload = self._v3(
            "POST", f"/monitors/{monitor_id}/start", credentials, body={}
        )
        return {"monitor": scrub.drop(payload, _MONITOR_SECRET_FIELDS)}

    def _bulk_body(self, params: dict) -> dict:
        if params.get("group_id") is None and params.get("tag_id") is None:
            raise ExecutionError(BAD_REQUEST, "group_id or tag_id is required")
        return {"groupId": params.get("group_id"), "tagId": params.get("tag_id")}

    def _bulk_pause_monitors(self, params: dict, credentials: dict) -> dict:
        body = self._bulk_body(params)
        return self._v3("POST", "/monitors/bulk/pause", credentials, body=body)

    def _bulk_start_monitors(self, params: dict, credentials: dict) -> dict:
        body = self._bulk_body(params)
        return self._v3("POST", "/monitors/bulk/start", credentials, body=body)

    def _bulk_edit_monitors(self, params: dict, credentials: dict) -> dict:
        target = self._bulk_body(params)
        settings = {
            "interval": params.get("interval"),
            "timeout": params.get("timeout"),
            "gracePeriod": params.get("grace_period"),
            "checkSSLErrors": params.get("check_ssl_errors"),
            "domainExpirationReminder": params.get("domain_expiration_reminder"),
            "sslExpirationReminder": params.get("ssl_expiration_reminder"),
            "responseTimeThreshold": params.get("response_time_threshold"),
            "regionalData": params.get("region_data"),
            "customFields": params.get("custom_fields"),
        }
        if all(v is None for v in settings.values()):
            raise ExecutionError(
                BAD_REQUEST, "at least one setting to change is required"
            )
        return self._v3(
            "POST", "/monitors/bulk/update", credentials, body={**target, **settings}
        )

    # --- Monitor stats and dependencies -----------------------------------

    def _get_uptime_stats(self, params: dict, credentials: dict) -> dict:
        time_frame = params.get("time_frame")
        if not time_frame:
            raise ExecutionError(BAD_REQUEST, "time_frame is required")
        if time_frame == "CUSTOM" and (
            params.get("start") is None or params.get("end") is None
        ):
            raise ExecutionError(
                BAD_REQUEST, "start and end are required when time_frame is CUSTOM"
            )
        query = {
            "timeFrame": time_frame,
            "start": params.get("start"),
            "end": params.get("end"),
            "logLimit": params.get("log_limit"),
        }
        payload = self._v3("GET", "/monitors/uptime-stats", credentials, query=query)
        return {"stats": payload}

    def _get_monitor_uptime_stats(self, params: dict, credentials: dict) -> dict:
        monitor_id = _path_id(params, "id")
        query = {"from": params.get("from"), "to": params.get("to")}
        payload = self._v3(
            "GET", f"/monitors/{monitor_id}/stats/uptime", credentials, query=query
        )
        return {"stats": payload}

    def _get_monitor_response_times(self, params: dict, credentials: dict) -> dict:
        monitor_id = _path_id(params, "id")
        query = {
            "from": params.get("from"),
            "to": params.get("to"),
            "includeTimeSeries": params.get("include_time_series"),
            "region": params.get("region"),
        }
        payload = self._v3(
            "GET",
            f"/monitors/{monitor_id}/stats/response-time",
            credentials,
            query=query,
        )
        return {"stats": payload}

    def _get_monitor_response_times_by_region(
        self, params: dict, credentials: dict
    ) -> dict:
        monitor_id = _path_id(params, "id")
        query = {
            "from": params.get("from"),
            "to": params.get("to"),
            "includeTimeSeries": params.get("include_time_series"),
        }
        payload = self._v3(
            "GET",
            f"/monitors/{monitor_id}/stats/response-time/all",
            credentials,
            query=query,
        )
        return {"stats": payload}

    def _get_dependency_status(self, params: dict, credentials: dict) -> dict:
        monitor_id = _path_id(params, "id")
        payload = self._v3(
            "GET", f"/monitors/{monitor_id}/dependency/status", credentials
        )
        return {"dependency": payload}

    def _get_dependency_incidents(self, params: dict, credentials: dict) -> dict:
        monitor_id = _path_id(params, "id")
        return self._v3_list(
            f"/monitors/{monitor_id}/dependency/incidents", "incidents", credentials
        )

    # --- Storm protection -------------------------------------------------

    def _get_storm_protection(self, params: dict, credentials: dict) -> dict:
        payload = self._v3("GET", "/monitors/storm-protection", credentials)
        return {"storm_protection": payload}

    def _edit_storm_protection(self, params: dict, credentials: dict) -> dict:
        body = {
            "isEnabled": params.get("is_enabled"),
            "thresholdType": params.get("threshold_type"),
            "thresholdValue": params.get("threshold_value"),
            "windowMinutes": params.get("window_minutes"),
        }
        if params.get("group_pooling") is not None:
            body["config"] = {"groupPooling": params["group_pooling"]}
        if all(v is None for v in body.values()):
            raise ExecutionError(
                BAD_REQUEST, "at least one setting to change is required"
            )
        payload = self._v3(
            "PATCH", "/monitors/storm-protection", credentials, body=body
        )
        return {"storm_protection": payload}

    # --- Monitor groups ---------------------------------------------------

    def _get_monitor_groups(self, params: dict, credentials: dict) -> dict:
        query = {"limit": params.get("limit"), "cursor": params.get("cursor")}
        return self._v3_list("/monitor-groups", "monitor_groups", credentials, query)

    def _get_monitor_group(self, params: dict, credentials: dict) -> dict:
        group_id = _path_id(params, "id")
        payload = self._v3("GET", f"/monitor-groups/{group_id}", credentials)
        return {"monitor_group": payload}

    def _new_monitor_group(self, params: dict, credentials: dict) -> dict:
        if params.get("name") in (None, ""):
            raise ExecutionError(BAD_REQUEST, "name is required")
        body = {
            "name": params["name"],
            "monitorIds": params.get("monitor_ids"),
            "groupIds": params.get("group_ids"),
        }
        payload = self._v3("POST", "/monitor-groups", credentials, body=body)
        return {"monitor_group": payload}

    def _edit_monitor_group(self, params: dict, credentials: dict) -> dict:
        group_id = _path_id(params, "id")
        if params.get("name") in (None, ""):
            raise ExecutionError(BAD_REQUEST, "name is required")
        payload = self._v3(
            "PATCH",
            f"/monitor-groups/{group_id}",
            credentials,
            body={"name": params["name"]},
        )
        return {"monitor_group": payload}

    def _delete_monitor_group(self, params: dict, credentials: dict) -> dict:
        group_id = _path_id(params, "id")
        query = {"monitorsNewGroupId": params.get("monitors_new_group_id")}
        self._v3("DELETE", f"/monitor-groups/{group_id}", credentials, query=query)
        return {"monitor_group": {"id": int(group_id), "deleted": True}}

    # --- Tags -------------------------------------------------------------

    def _get_tags(self, params: dict, credentials: dict) -> dict:
        query = {"limit": params.get("limit"), "cursor": params.get("cursor")}
        payload = self._v3("GET", "/tags", credentials, query=query)
        return {
            "tags": payload.get("data") or [],
            "next_cursor": payload.get("nextCursorId"),
        }

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        tag_id = _path_id(params, "id")
        self._v3("DELETE", f"/tags/{tag_id}", credentials)
        return {"tag": {"id": int(tag_id), "deleted": True}}

    # --- Incidents --------------------------------------------------------

    def _get_incidents(self, params: dict, credentials: dict) -> dict:
        query = {
            "cursor": params.get("cursor"),
            "monitor_id": params.get("monitor_id"),
            "monitor_name": params.get("monitor_name"),
            "started_after": params.get("started_after"),
            "started_before": params.get("started_before"),
            "status": params.get("status"),
        }
        return self._v3_list("/incidents", "incidents", credentials, query)

    def _get_incident(self, params: dict, credentials: dict) -> dict:
        incident_id = _incident_id(params)
        return {"incident": self._v3("GET", f"/incidents/{incident_id}", credentials)}

    def _get_incident_comments(self, params: dict, credentials: dict) -> dict:
        incident_id = _incident_id(params)
        query = {"cursor": params.get("cursor"), "limit": params.get("limit")}
        return self._v3_list(
            f"/incidents/{incident_id}/comments", "comments", credentials, query
        )

    def _comment_body(self, params: dict) -> dict:
        if params.get("content") in (None, ""):
            raise ExecutionError(BAD_REQUEST, "content is required")
        return {
            "content": params["content"],
            "publishOnStatusPage": params.get("publish_on_status_page"),
        }

    def _new_incident_comment(self, params: dict, credentials: dict) -> dict:
        incident_id = _incident_id(params)
        payload = self._v3(
            "POST",
            f"/incidents/{incident_id}/comments",
            credentials,
            body=self._comment_body(params),
        )
        return {"comment": payload}

    def _edit_incident_comment(self, params: dict, credentials: dict) -> dict:
        incident_id = _incident_id(params)
        comment_id = _path_id(params, "comment_id")
        payload = self._v3(
            "PATCH",
            f"/incidents/{incident_id}/comments/{comment_id}",
            credentials,
            body=self._comment_body(params),
        )
        return {"comment": payload}

    def _delete_incident_comment(self, params: dict, credentials: dict) -> dict:
        incident_id = _incident_id(params)
        comment_id = _path_id(params, "comment_id")
        self._v3(
            "DELETE", f"/incidents/{incident_id}/comments/{comment_id}", credentials
        )
        return {"comment": {"id": int(comment_id), "deleted": True}}

    def _get_incident_activity_log(self, params: dict, credentials: dict) -> dict:
        incident_id = _incident_id(params)
        query = {"cursor": params.get("cursor"), "limit": params.get("limit")}
        return self._v3_list(
            f"/incidents/{incident_id}/activity-log", "entries", credentials, query
        )

    def _get_incident_alerts(self, params: dict, credentials: dict) -> dict:
        incident_id = _incident_id(params)
        query = {"cursor": params.get("cursor"), "limit": params.get("limit")}
        return self._v3_list(
            f"/incidents/{incident_id}/alerts", "alerts", credentials, query
        )

    # --- Integrations -----------------------------------------------------

    def _get_integrations(self, params: dict, credentials: dict) -> dict:
        query = {
            "limit": params.get("limit"),
            "cursor": params.get("cursor"),
            "includeOrgMembers": params.get("include_org_members"),
        }
        result = self._v3_list("/integrations", "integrations", credentials, query)
        result["integrations"] = [_scrub_contact(i) for i in result["integrations"]]
        return result

    def _get_integration(self, params: dict, credentials: dict) -> dict:
        integration_id = _path_id(params, "id")
        payload = self._v3("GET", f"/integrations/{integration_id}", credentials)
        return {"integration": _scrub_contact(payload)}

    def _integration_body(self, params: dict, creating: bool) -> dict:
        integration_type = params.get("type")
        if integration_type in (None, ""):
            raise ExecutionError(BAD_REQUEST, "type is required")
        if integration_type not in _INTEGRATION_TYPES:
            raise ExecutionError(BAD_REQUEST, f"unsupported type: {integration_type}")
        allowed, required = _INTEGRATION_TYPES[integration_type]
        if creating:
            for field in required:
                if params.get(field) is None:
                    raise ExecutionError(
                        BAD_REQUEST,
                        f"{field} is required for {integration_type} integrations",
                    )
        fields = _INTEGRATION_COMMON_FIELDS + allowed
        data = {
            _INTEGRATION_DATA_KEYS[f]: params[f]
            for f in fields
            if params.get(f) is not None
        }
        if not creating and not data:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to change is required"
            )
        return {"type": integration_type, "data": data}

    def _new_integration(self, params: dict, credentials: dict) -> dict:
        body = self._integration_body(params, creating=True)
        payload = self._v3("POST", "/integrations", credentials, body=body)
        return {"integration": _scrub_contact(payload, body["type"])}

    def _edit_integration(self, params: dict, credentials: dict) -> dict:
        integration_id = _path_id(params, "id")
        body = self._integration_body(params, creating=False)
        payload = self._v3(
            "PATCH", f"/integrations/{integration_id}", credentials, body=body
        )
        return {"integration": _scrub_contact(payload, body["type"])}

    def _delete_integration(self, params: dict, credentials: dict) -> dict:
        integration_id = _path_id(params, "id")
        self._v3("DELETE", f"/integrations/{integration_id}", credentials)
        return {"integration": {"id": int(integration_id), "deleted": True}}

    # --- Status page announcements ----------------------------------------

    def _announcement_path(self, params: dict, with_id: bool = True) -> str:
        psp_id = _path_id(params, "psp_id")
        path = f"/psps/{psp_id}/announcements"
        if with_id:
            path += f"/{_path_id(params, 'id')}"
        return path

    def _announcement_body(self, params: dict) -> dict:
        return {
            "title": params.get("title"),
            "content": params.get("content"),
            "status": params.get("status"),
            "type": params.get("type"),
            "startDate": params.get("start_date"),
            "endDate": params.get("end_date"),
        }

    def _get_announcements(self, params: dict, credentials: dict) -> dict:
        query = {
            "limit": params.get("limit"),
            "status": params.get("status"),
            "cursor": params.get("cursor"),
        }
        return self._v3_list(
            self._announcement_path(params, with_id=False),
            "announcements",
            credentials,
            query,
        )

    def _get_announcement(self, params: dict, credentials: dict) -> dict:
        payload = self._v3("GET", self._announcement_path(params), credentials)
        return {"announcement": payload}

    def _new_announcement(self, params: dict, credentials: dict) -> dict:
        path = self._announcement_path(params, with_id=False)
        for field in ("title", "content"):
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")
        payload = self._v3(
            "POST", path, credentials, body=self._announcement_body(params)
        )
        return {"announcement": payload}

    def _edit_announcement(self, params: dict, credentials: dict) -> dict:
        path = self._announcement_path(params)
        body = self._announcement_body(params)
        if all(v is None for v in body.values()):
            raise ExecutionError(
                BAD_REQUEST, "at least one field to change is required"
            )
        payload = self._v3("PATCH", path, credentials, body=body)
        return {"announcement": payload}

    def _delete_announcement(self, params: dict, credentials: dict) -> dict:
        path = self._announcement_path(params)
        self._v3("DELETE", path, credentials)
        return {"announcement": {"id": int(params["id"]), "deleted": True}}

    def _pin_announcement(self, params: dict, credentials: dict) -> dict:
        path = self._announcement_path(params) + "/pin"
        payload = self._v3("POST", path, credentials, body={})
        return {"announcement": payload}

    def _unpin_announcement(self, params: dict, credentials: dict) -> dict:
        path = self._announcement_path(params) + "/unpin"
        payload = self._v3("POST", path, credentials, body={})
        return {"announcement": payload}


def _path_id(params: dict, field: str) -> str:
    """Return a numeric id param as a path-safe string."""
    value = params.get(field)
    if value is None or value == "" or isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{field} is required")
    text = str(value)
    if not _NUMERIC_ID_RE.match(text):
        raise ExecutionError(BAD_REQUEST, f"{field} must be a numeric id")
    return str(int(text))


def _incident_id(params: dict) -> str:
    value = params.get("id")
    if value is None or value == "" or isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, "id is required")
    text = str(value)
    if not _INCIDENT_ID_RE.match(text):
        raise ExecutionError(BAD_REQUEST, "id must be an incident id")
    return quote(text, safe="")


def _next_cursor(payload: Any) -> Optional[str]:
    """Pull the `cursor` query value out of a v3 `nextLink` URL."""
    if not isinstance(payload, dict):
        return None
    link = payload.get("nextLink")
    if not link:
        return None
    values = parse_qs(urlparse(link).query).get("cursor")
    return values[0] if values else None


def _camel(params: dict, mapping: dict) -> dict:
    """Map snake_case params to their v3 camelCase keys, skipping unset ones."""
    return {
        upstream: params[name]
        for name, upstream in mapping.items()
        if params.get(name) is not None
    }


def _csv(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value) or None
    return str(value)


def _scrub_contact(payload: Any, requested_type: Optional[str] = None) -> Any:
    """Drop credentials from a v3 alert contact or integration."""
    if not isinstance(payload, dict):
        return payload
    keys = list(_CONTACT_SECRET_FIELDS)
    kinds = {str(t).lower() for t in (requested_type, payload.get("type")) if t}
    if kinds & _INTEGRATION_SECRET_VALUE_TYPES:
        keys.extend(_INTEGRATION_VALUE_FIELDS)
    return scrub.drop(payload, keys)


def _scrub_v2_contact(contact: dict) -> dict:
    if str(contact.get("type")) in _V2_SECRET_VALUE_TYPES:
        return scrub.drop(contact, ["value"])
    return contact
