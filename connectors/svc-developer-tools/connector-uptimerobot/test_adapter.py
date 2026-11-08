"""Tests for the UptimeRobot adapter. Mocks requests.Session.request."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from adapter import UptimeRobotAdapter
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    ExecutionError,
)


CREDS = {"api_key": "u123456-abcdef"}


class MockResponse:
    def __init__(self, status_code, json_data=None, headers=None):
        self.status_code = status_code
        self._json = json_data if json_data is not None else {}
        self.content = json.dumps(json_data).encode() if json_data else b""
        self.text = json.dumps(json_data) if json_data else ""
        self.headers = headers or {}

    def json(self):
        return self._json


def _make_adapter() -> UptimeRobotAdapter:
    a = UptimeRobotAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


def _form_field(call_kwargs, field):
    return call_kwargs["data"][field]


# --- Plumbing -----------------------------------------------------------


class TestRequestPlumbing:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_sends_form_encoded_with_api_key_and_format(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "account": {"email": "u@example.com"}}
        )

        self.adapter.execute("uptimerobot.get_account_details", {}, CREDS)

        _, kwargs = mock_request.call_args
        assert kwargs["data"]["api_key"] == "u123456-abcdef"
        assert kwargs["data"]["format"] == "json"
        assert kwargs["headers"]["Content-Type"] == "application/x-www-form-urlencoded"

    def test_missing_api_key_raises_invalid_token(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_account_details", {}, {})
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_stat_fail_with_api_key_error_maps_to_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "fail",
                "error": {
                    "type": "invalid_parameter",
                    "message": "api_key is invalid",
                },
            },
        )

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_account_details", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_stat_fail_generic_maps_to_upstream(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "fail",
                "error": {
                    "type": "invalid_parameter",
                    "message": "type is required",
                },
            },
        )

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_account_details", {}, CREDS)
        # type=invalid_parameter without api_key hint stays UPSTREAM_ERROR.
        assert exc.value.code != INVALID_TOKEN


# --- Account -----------------------------------------------------------


class TestGetAccountDetails:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_account(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "ok",
                "account": {
                    "email": "u@example.com",
                    "monitor_limit": 50,
                    "monitor_interval": 5,
                    "up_monitors": 3,
                    "down_monitors": 0,
                    "paused_monitors": 1,
                },
            },
        )

        result = self.adapter.execute("uptimerobot.get_account_details", {}, CREDS)

        assert result["account"]["email"] == "u@example.com"
        assert result["account"]["monitor_limit"] == 50


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_gets_account_details_once(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "account": {"email": "u@example.com"}}
        )
        result = self.adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "uptimerobot.get_account_details"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == "https://api.uptimerobot.com/v2/getAccountDetails"

    @patch("adapter.requests.Session.request")
    def test_verify_401_has_no_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401, {"stat": "fail"})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "uptimerobot.get_account_details"
        )
        assert not cap.get("destructive")


# --- Monitors ----------------------------------------------------------


class TestGetMonitors:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_monitors(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "ok",
                "monitors": [
                    {
                        "id": 777215,
                        "friendly_name": "Site",
                        "url": "https://example.com",
                        "type": 1,
                        "status": 2,
                        "interval": 300,
                        "create_datetime": 1700000000,
                        "http_password": "hunter2",
                        "custom_http_headers": {"Authorization": "Bearer x"},
                    },
                ],
                "pagination": {"offset": 0, "limit": 50, "total": 1},
            },
        )

        result = self.adapter.execute("uptimerobot.get_monitors", {"limit": 10}, CREDS)

        assert len(result["monitors"]) == 1
        assert result["monitors"][0]["friendly_name"] == "Site"
        assert "http_password" not in result["monitors"][0]
        assert "custom_http_headers" not in result["monitors"][0]
        assert result["pagination"]["total"] == 1

        _, kwargs = mock_request.call_args
        assert _form_field(kwargs, "limit") == 10

    @patch("adapter.requests.Session.request")
    def test_passes_filters(self, mock_request):
        mock_request.return_value = MockResponse(200, {"stat": "ok", "monitors": []})

        self.adapter.execute(
            "uptimerobot.get_monitors",
            {
                "statuses": "2,9",
                "search": "api",
                "logs": 1,
                "logs_limit": 5,
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert _form_field(kwargs, "statuses") == "2,9"
        assert _form_field(kwargs, "search") == "api"
        # bool/int both get string-coerced by requests; the value must be int
        # or the special bool-to-string handling.
        assert _form_field(kwargs, "logs") == 1
        assert _form_field(kwargs, "logs_limit") == 5


class TestNewMonitor:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_monitor(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"stat": "ok", "monitor": {"id": 777216, "status": 1}},
        )

        result = self.adapter.execute(
            "uptimerobot.new_monitor",
            {
                "friendly_name": "API",
                "url": "https://api.example.com/healthz",
                "type": 1,
                "interval": 300,
                "custom_http_headers": {"X-Probe": "uptimerobot"},
            },
            CREDS,
        )

        assert result["monitor"]["id"] == 777216

        _, kwargs = mock_request.call_args
        # custom_http_headers must be JSON-encoded string in the form body.
        assert (
            _form_field(kwargs, "custom_http_headers") == '{"X-Probe": "uptimerobot"}'
        )

    def test_missing_friendly_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_monitor",
                {"url": "https://example.com", "type": 1},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_url(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_monitor",
                {"friendly_name": "x", "type": 1},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestEditMonitor:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_pauses_monitor(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "monitor": {"id": 777215}}
        )

        self.adapter.execute(
            "uptimerobot.edit_monitor",
            {"id": 777215, "status": 0},
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert _form_field(kwargs, "id") == 777215
        assert _form_field(kwargs, "status") == 0

    def test_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.edit_monitor", {"friendly_name": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteMonitor:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_with_confirm(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "monitor": {"id": 777215}}
        )

        result = self.adapter.execute(
            "uptimerobot.delete_monitor",
            {"id": 777215},
            CREDS,
        )
        assert result["monitor"]["id"] == 777215


class TestResetMonitor:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_resets_with_confirm(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "monitor": {"id": 777215}}
        )

        self.adapter.execute(
            "uptimerobot.reset_monitor",
            {"id": 777215},
            CREDS,
        )


# --- Alert contacts ----------------------------------------------------


class TestAlertContacts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "ok",
                "alert_contacts": [
                    {
                        "id": "0993765",
                        "friendly_name": "Ops",
                        "type": 2,
                        "status": 2,
                        "value": "ops@example.com",
                    }
                ],
            },
        )

        result = self.adapter.execute("uptimerobot.get_alert_contacts", {}, CREDS)
        assert len(result["alert_contacts"]) == 1
        assert result["alert_contacts"][0]["friendly_name"] == "Ops"
        assert result["alert_contacts"][0]["value"] == "ops@example.com"

    @patch("adapter.requests.Session.request")
    def test_list_drops_webhook_url_values(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "ok",
                "alert_contacts": [
                    {
                        "id": "0993766",
                        "friendly_name": "Slack",
                        "type": 14,
                        "status": 2,
                        "value": "https://hooks.slack.com/services/T/B/x",
                    }
                ],
            },
        )

        result = self.adapter.execute("uptimerobot.get_alert_contacts", {}, CREDS)

        assert result["alert_contacts"] == [
            {"id": "0993766", "friendly_name": "Slack", "type": 14, "status": 2}
        ]

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"stat": "ok", "alertcontact": {"id": "0993765", "status": 0}},
        )

        result = self.adapter.execute(
            "uptimerobot.new_alert_contact",
            {
                "type": 2,
                "value": "ops@example.com",
                "friendly_name": "Ops",
            },
            CREDS,
        )

        assert result["alert_contact"]["id"] == "0993765"

    def test_create_requires_value(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_alert_contact",
                {"type": 2, "friendly_name": "Ops"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Maintenance windows -----------------------------------------------


class TestMaintenanceWindows:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "ok",
                "mwindows": [
                    {
                        "id": 42,
                        "friendly_name": "Sunday deploy",
                        "type": 3,
                        "start_time": "0200",
                        "duration": 60,
                        "value": "7",
                        "status": 1,
                    }
                ],
            },
        )

        result = self.adapter.execute("uptimerobot.get_m_windows", {}, CREDS)
        assert len(result["mwindows"]) == 1

    @patch("adapter.requests.Session.request")
    def test_create_weekly(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "mwindow": {"id": 42, "status": 1}}
        )

        result = self.adapter.execute(
            "uptimerobot.new_m_window",
            {
                "friendly_name": "Sunday deploy",
                "type": 3,
                "value": "7",
                "start_time": 200,
                "duration": 60,
            },
            CREDS,
        )
        assert result["mwindow"]["id"] == 42

    def test_create_requires_duration(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_m_window",
                {"friendly_name": "x", "type": 1, "start_time": 100},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- PSPs --------------------------------------------------------------


class TestPSPs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "ok",
                "psps": [
                    {
                        "id": 8,
                        "friendly_name": "Public",
                        "monitors": [777215],
                        "standard_url": "https://stats.uptimerobot.com/abc",
                        "status": 1,
                    }
                ],
            },
        )

        result = self.adapter.execute("uptimerobot.get_psps", {}, CREDS)
        assert len(result["psps"]) == 1
        assert result["psps"][0]["standard_url"].startswith("https://")

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "psp": {"id": 9, "status": 1}}
        )

        result = self.adapter.execute(
            "uptimerobot.new_psp",
            {"type": 1, "friendly_name": "Public", "monitors": "0"},
            CREDS,
        )

        assert result["psp"]["id"] == 9

    def test_create_requires_monitors(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_psp",
                {"type": 1, "friendly_name": "Public"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Error mapping -----------------------------------------------------


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_account_details", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_429_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_account_details", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_404_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_account_details", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_500_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_account_details", {}, CREDS)
        assert exc.value.retryable is True


# --- v2 additions ------------------------------------------------------


class TestGetMonitorsExtended:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_passes_extra_flags_and_drops_http_password(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "stat": "ok",
                "monitors": [
                    {
                        "id": 1,
                        "friendly_name": "Site",
                        "http_username": "probe",
                        "http_password": "hunter2",
                        "custom_uptime_ratio": "99.9-100",
                        "ssl": {"brand": "LE"},
                    }
                ],
            },
        )

        result = self.adapter.execute(
            "uptimerobot.get_monitors",
            {
                "custom_uptime_ratios": "7-30",
                "all_time_uptime_ratio": 1,
                "ssl": 1,
                "log_types": "1-2",
                "response_times_average": 30,
            },
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[1].endswith("/v2/getMonitors")
        assert _form_field(kwargs, "custom_uptime_ratios") == "7-30"
        assert _form_field(kwargs, "all_time_uptime_ratio") == 1
        assert _form_field(kwargs, "ssl") == 1
        assert _form_field(kwargs, "log_types") == "1-2"
        assert _form_field(kwargs, "response_times_average") == 30
        monitor = result["monitors"][0]
        assert monitor["custom_uptime_ratio"] == "99.9-100"
        assert monitor["ssl"] == {"brand": "LE"}
        assert monitor["http_username"] == "probe"
        assert "http_password" not in monitor


class TestMonitorWriteExtended:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_new_monitor_sends_http_method_and_post_value(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "monitor": {"id": 5, "status": 1}}
        )

        self.adapter.execute(
            "uptimerobot.new_monitor",
            {
                "friendly_name": "API",
                "url": "https://api.example.com",
                "type": 1,
                "http_method": 3,
                "post_type": 2,
                "post_content_type": 1,
                "post_value": {"ping": True},
                "disable_domain_expire_notifications": 1,
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert _form_field(kwargs, "http_method") == 3
        assert _form_field(kwargs, "post_type") == 2
        assert _form_field(kwargs, "post_content_type") == 1
        assert _form_field(kwargs, "post_value") == '{"ping": true}'
        assert _form_field(kwargs, "disable_domain_expire_notifications") == 1

    @patch("adapter.requests.Session.request")
    def test_edit_monitor_sends_keyword_and_mwindows(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "monitor": {"id": 5}}
        )

        self.adapter.execute(
            "uptimerobot.edit_monitor",
            {
                "id": 5,
                "keyword_type": 1,
                "keyword_value": "ok",
                "keyword_case_type": 1,
                "mwindows": "3-4",
            },
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[1].endswith("/v2/editMonitor")
        assert _form_field(kwargs, "keyword_value") == "ok"
        assert _form_field(kwargs, "keyword_case_type") == 1
        assert _form_field(kwargs, "mwindows") == "3-4"
        assert "type" not in kwargs["data"]


class TestEditAlertContact:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_edit(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"stat": "ok", "alertcontact": {"id": "0993765"}}
        )

        result = self.adapter.execute(
            "uptimerobot.edit_alert_contact",
            {"id": "0993765", "friendly_name": "Ops hook"},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/v2/editAlertContact")
        assert _form_field(kwargs, "id") == "0993765"
        assert _form_field(kwargs, "friendly_name") == "Ops hook"
        assert "value" not in kwargs["data"]
        assert result == {"alert_contact": {"id": "0993765"}}

    def test_requires_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.edit_alert_contact", {"friendly_name": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestEditPSP:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_edit(self, mock_request):
        mock_request.return_value = MockResponse(200, {"stat": "ok", "psp": {"id": 9}})

        result = self.adapter.execute(
            "uptimerobot.edit_psp",
            {"id": 9, "friendly_name": "Public", "monitors": "1-2", "sort": 3},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[1].endswith("/v2/editPSP")
        assert _form_field(kwargs, "monitors") == "1-2"
        assert _form_field(kwargs, "sort") == 3
        assert result == {"psp": {"id": 9}}


# --- v3 plumbing -------------------------------------------------------


def _v3_call(mock_request):
    args, kwargs = mock_request.call_args
    return args[0], args[1], kwargs


class TestV3Plumbing:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_sends_bearer_and_no_form_key(self, mock_request):
        mock_request.return_value = MockResponse(200, {"email": "u@example.com"})

        result = self.adapter.execute("uptimerobot.get_user", {}, CREDS)

        method, url, kwargs = _v3_call(mock_request)
        assert method == "GET"
        assert url == "https://api.uptimerobot.com/v3/user/me"
        assert kwargs["headers"]["Authorization"] == "Bearer u123456-abcdef"
        assert "data" not in kwargs
        assert result == {"user": {"email": "u@example.com"}}

    def test_missing_api_key(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_user", {}, {})
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_maps_to_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404, {"message": "not found"})
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_monitor", {"id": 1}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_rejects_non_numeric_path_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_monitor", {"id": "1/../x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_rejects_bool_path_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_psp", {"id": True}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_rejects_incident_id_with_slash(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.get_incident", {"id": "1/comments"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_next_cursor_extracted_from_next_link(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [{"id": 1, "name": "Prod"}],
                "nextLink": "https://evil.example/v3/monitor-groups?cursor=1&limit=1",
            },
        )

        result = self.adapter.execute(
            "uptimerobot.get_monitor_groups", {"limit": 1}, CREDS
        )

        assert result == {
            "monitor_groups": [{"id": 1, "name": "Prod"}],
            "next_cursor": "1",
        }
        assert mock_request.call_count == 1
        _, url, kwargs = _v3_call(mock_request)
        assert url == "https://api.uptimerobot.com/v3/monitor-groups"
        assert kwargs["params"] == {"limit": 1}


# --- v3 monitors -------------------------------------------------------


class TestV3Monitors:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_monitor_scrubs_keys(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 7,
                "friendlyName": "API",
                "apiKey": "m7-secret",
                "httpPassword": "hunter2",
                "customHttpHeaders": {"X-Api-Key": "k"},
                "heartbeatUrl": None,
            },
        )

        result = self.adapter.execute("uptimerobot.get_monitor", {"id": 7}, CREDS)

        method, url, _ = _v3_call(mock_request)
        assert (method, url) == ("GET", "https://api.uptimerobot.com/v3/monitors/7")
        assert result["monitor"]["friendlyName"] == "API"
        assert "apiKey" not in result["monitor"]
        assert "httpPassword" not in result["monitor"]
        assert "customHttpHeaders" not in result["monitor"]

    @patch("adapter.requests.Session.request")
    def test_pause_and_start(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 7, "status": "PAUSED"})

        result = self.adapter.execute("uptimerobot.pause_monitor", {"id": 7}, CREDS)
        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "POST",
            "https://api.uptimerobot.com/v3/monitors/7/pause",
        )
        assert kwargs["json"] == {}
        assert result["monitor"]["status"] == "PAUSED"

        self.adapter.execute("uptimerobot.start_monitor", {"id": 7}, CREDS)
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/7/start")

    @patch("adapter.requests.Session.request")
    def test_bulk_pause(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"results": [], "totalSuccess": 2, "totalError": 0}
        )

        result = self.adapter.execute(
            "uptimerobot.bulk_pause_monitors", {"group_id": 0}, CREDS
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "POST",
            "https://api.uptimerobot.com/v3/monitors/bulk/pause",
        )
        assert kwargs["json"] == {"groupId": 0}
        assert result["totalSuccess"] == 2

    @patch("adapter.requests.Session.request")
    def test_bulk_start(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"results": [], "totalSuccess": 1, "totalError": 0}
        )

        self.adapter.execute("uptimerobot.bulk_start_monitors", {"tag_id": 4}, CREDS)

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/bulk/start")
        assert kwargs["json"] == {"tagId": 4}

    def test_bulk_requires_target(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.bulk_pause_monitors", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_bulk_edit_maps_fields(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"results": [], "totalSuccess": 3, "totalError": 0}
        )

        self.adapter.execute(
            "uptimerobot.bulk_edit_monitors",
            {"tag_id": 4, "interval": 60, "check_ssl_errors": False},
            CREDS,
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/bulk/update")
        assert kwargs["json"] == {"tagId": 4, "interval": 60, "checkSSLErrors": False}

    def test_bulk_edit_requires_a_setting(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.bulk_edit_monitors", {"group_id": 1}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestV3Stats:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_uptime_stats(self, mock_request):
        mock_request.return_value = MockResponse(200, {"overallUptime": 99.9})

        result = self.adapter.execute(
            "uptimerobot.get_uptime_stats",
            {"time_frame": "CUSTOM", "start": 100, "end": 200, "log_limit": 5},
            CREDS,
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/uptime-stats")
        assert kwargs["params"] == {
            "timeFrame": "CUSTOM",
            "start": 100,
            "end": 200,
            "logLimit": 5,
        }
        assert result == {"stats": {"overallUptime": 99.9}}

    def test_uptime_stats_custom_needs_range(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.get_uptime_stats", {"time_frame": "CUSTOM"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_monitor_uptime_stats(self, mock_request):
        mock_request.return_value = MockResponse(200, {"uptime": 100})

        self.adapter.execute(
            "uptimerobot.get_monitor_uptime_stats",
            {"id": 7, "from": "2026-01-01T00:00:00Z"},
            CREDS,
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/7/stats/uptime")
        assert kwargs["params"] == {"from": "2026-01-01T00:00:00Z"}

    @patch("adapter.requests.Session.request")
    def test_response_times_bool_query(self, mock_request):
        mock_request.return_value = MockResponse(200, {"summary": {"avg": 120}})

        result = self.adapter.execute(
            "uptimerobot.get_monitor_response_times",
            {"id": 7, "include_time_series": True, "region": "eu"},
            CREDS,
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/7/stats/response-time")
        assert kwargs["params"] == {"includeTimeSeries": "true", "region": "eu"}
        assert result["stats"]["summary"]["avg"] == 120

    @patch("adapter.requests.Session.request")
    def test_response_times_by_region(self, mock_request):
        mock_request.return_value = MockResponse(200, {"eu": {"summary": {}}})

        self.adapter.execute(
            "uptimerobot.get_monitor_response_times_by_region",
            {"id": 7, "include_time_series": False},
            CREDS,
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/7/stats/response-time/all")
        assert kwargs["params"] == {"includeTimeSeries": "false"}

    @patch("adapter.requests.Session.request")
    def test_dependency_status_and_incidents(self, mock_request):
        mock_request.return_value = MockResponse(200, {"currentState": "UP"})
        result = self.adapter.execute(
            "uptimerobot.get_dependency_status", {"id": 7}, CREDS
        )
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/7/dependency/status")
        assert result == {"dependency": {"currentState": "UP"}}

        mock_request.return_value = MockResponse(200, {"data": [{"id": "x"}]})
        result = self.adapter.execute(
            "uptimerobot.get_dependency_incidents", {"id": 7}, CREDS
        )
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/7/dependency/incidents")
        assert result == {"incidents": [{"id": "x"}], "next_cursor": None}


class TestStormProtection:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, {"isEnabled": True})
        result = self.adapter.execute("uptimerobot.get_storm_protection", {}, CREDS)
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/monitors/storm-protection")
        assert result == {"storm_protection": {"isEnabled": True}}

    @patch("adapter.requests.Session.request")
    def test_edit(self, mock_request):
        mock_request.return_value = MockResponse(200, {"isEnabled": False})

        self.adapter.execute(
            "uptimerobot.edit_storm_protection",
            {"is_enabled": False, "window_minutes": 5, "group_pooling": True},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v3/monitors/storm-protection")
        assert kwargs["json"] == {
            "isEnabled": False,
            "windowMinutes": 5,
            "config": {"groupPooling": True},
        }

    def test_edit_requires_a_setting(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.edit_storm_protection", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMonitorGroups:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 3, "name": "Prod"})
        result = self.adapter.execute("uptimerobot.get_monitor_group", {"id": 3}, CREDS)
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/monitor-groups/3")
        assert result == {"monitor_group": {"id": 3, "name": "Prod"}}

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 3, "name": "Prod"})

        self.adapter.execute(
            "uptimerobot.new_monitor_group",
            {"name": "Prod", "monitor_ids": [1, 2]},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "POST",
            "https://api.uptimerobot.com/v3/monitor-groups",
        )
        assert kwargs["json"] == {"name": "Prod", "monitorIds": [1, 2]}

    def test_create_requires_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.new_monitor_group", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_rename(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 3, "name": "Live"})

        self.adapter.execute(
            "uptimerobot.edit_monitor_group", {"id": 3, "name": "Live"}, CREDS
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "PATCH",
            "https://api.uptimerobot.com/v3/monitor-groups/3",
        )
        assert kwargs["json"] == {"name": "Live"}

    @patch("adapter.requests.Session.request")
    def test_delete_moves_monitors(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "uptimerobot.delete_monitor_group",
            {"id": 3, "monitors_new_group_id": 5},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "DELETE",
            "https://api.uptimerobot.com/v3/monitor-groups/3",
        )
        assert kwargs["params"] == {"monitorsNewGroupId": 5}
        assert result == {"monitor_group": {"id": 3, "deleted": True}}


class TestTags:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_uses_next_cursor_id(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": 4, "name": "prod"}], "nextCursorId": 4}
        )

        result = self.adapter.execute("uptimerobot.get_tags", {"limit": 1}, CREDS)

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/tags")
        assert kwargs["params"] == {"limit": 1}
        assert result == {"tags": [{"id": 4, "name": "prod"}], "next_cursor": 4}

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute("uptimerobot.delete_tag", {"id": 4}, CREDS)
        method, url, _ = _v3_call(mock_request)
        assert (method, url) == ("DELETE", "https://api.uptimerobot.com/v3/tags/4")
        assert result == {"tag": {"id": 4, "deleted": True}}


# --- Incidents ---------------------------------------------------------


class TestIncidents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_with_filters(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [{"id": "123", "reason": "Timeout"}],
                "nextLink": "https://api.uptimerobot.com/v3/incidents?cursor=123",
            },
        )

        result = self.adapter.execute(
            "uptimerobot.get_incidents",
            {"monitor_id": 7, "status": "open"},
            CREDS,
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/incidents")
        assert kwargs["params"] == {"monitor_id": 7, "status": "open"}
        assert result["incidents"][0]["id"] == "123"
        assert result["next_cursor"] == "123"

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "123", "cause": 1})
        result = self.adapter.execute("uptimerobot.get_incident", {"id": "123"}, CREDS)
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/incidents/123")
        assert result == {"incident": {"id": "123", "cause": 1}}

    @patch("adapter.requests.Session.request")
    def test_list_comments(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": 9, "comment": "Looking"}], "nextLink": None}
        )

        result = self.adapter.execute(
            "uptimerobot.get_incident_comments", {"id": "123", "limit": 10}, CREDS
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/incidents/123/comments")
        assert kwargs["params"] == {"limit": 10}
        assert result == {
            "comments": [{"id": 9, "comment": "Looking"}],
            "next_cursor": None,
        }

    @patch("adapter.requests.Session.request")
    def test_new_comment(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 9, "comment": "Fixed"})

        result = self.adapter.execute(
            "uptimerobot.new_incident_comment",
            {"id": "123", "content": "Fixed", "publish_on_status_page": True},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "POST",
            "https://api.uptimerobot.com/v3/incidents/123/comments",
        )
        assert kwargs["json"] == {"content": "Fixed", "publishOnStatusPage": True}
        assert result["comment"]["id"] == 9

    def test_new_comment_requires_content(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_incident_comment", {"id": "123"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_edit_comment(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 9, "comment": "Done"})

        self.adapter.execute(
            "uptimerobot.edit_incident_comment",
            {"id": "123", "comment_id": 9, "content": "Done"},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "PATCH",
            "https://api.uptimerobot.com/v3/incidents/123/comments/9",
        )
        assert kwargs["json"] == {"content": "Done"}

    @patch("adapter.requests.Session.request")
    def test_delete_comment(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "uptimerobot.delete_incident_comment",
            {"id": "123", "comment_id": 9},
            CREDS,
        )

        method, url, _ = _v3_call(mock_request)
        assert (method, url) == (
            "DELETE",
            "https://api.uptimerobot.com/v3/incidents/123/comments/9",
        )
        assert result == {"comment": {"id": 9, "deleted": True}}

    @patch("adapter.requests.Session.request")
    def test_activity_log(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [{"type": "STATUS_UPDATE"}],
                "nextLink": "https://api.uptimerobot.com/v3/incidents/123/activity-log?cursor=abc_1",
            },
        )

        result = self.adapter.execute(
            "uptimerobot.get_incident_activity_log", {"id": "123"}, CREDS
        )

        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/incidents/123/activity-log")
        assert result == {
            "entries": [{"type": "STATUS_UPDATE"}],
            "next_cursor": "abc_1",
        }

    @patch("adapter.requests.Session.request")
    def test_alerts(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"status": "SUCCESS"}], "nextLink": None}
        )

        result = self.adapter.execute(
            "uptimerobot.get_incident_alerts", {"id": "123", "cursor": "x1"}, CREDS
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/incidents/123/alerts")
        assert kwargs["params"] == {"cursor": "x1"}
        assert result["alerts"] == [{"status": "SUCCESS"}]


# --- Alert contacts and integrations (v3) ------------------------------


class TestV3AlertContactsAndIntegrations:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_alert_contact_scrubs_password(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 993765,
                "friendlyName": "Hook",
                "httpPassword": "pw",
                "customHeaders": {"Authorization": "Bearer x"},
            },
        )

        result = self.adapter.execute(
            "uptimerobot.get_alert_contact", {"id": "0993765"}, CREDS
        )

        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/alert-contacts/993765")
        assert result == {"alert_contact": {"id": 993765, "friendlyName": "Hook"}}

    @patch("adapter.requests.Session.request")
    def test_get_alert_contact_drops_webhook_url(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"id": 11, "type": "Slack", "value": "https://hooks.slack.com/x"},
        )

        result = self.adapter.execute(
            "uptimerobot.get_alert_contact", {"id": 11}, CREDS
        )

        assert result == {"alert_contact": {"id": 11, "type": "Slack"}}

    @patch("adapter.requests.Session.request")
    def test_get_all_alert_contacts_scrubs_nested(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "user": {"id": 1},
                    "alertContacts": [
                        {
                            "id": 5,
                            "type": "Webhook",
                            "value": "https://hooks.example.com",
                            "httpPassword": "pw",
                            "customHeaders": {"X-Auth": "t"},
                        },
                        {"id": 6, "type": "Discord", "value": "https://discord/x"},
                    ],
                }
            ],
        )

        result = self.adapter.execute("uptimerobot.get_all_alert_contacts", {}, CREDS)

        assert result["alert_contacts"][0]["alertContacts"] == [
            {"id": 5, "type": "Webhook", "value": "https://hooks.example.com"},
            {"id": 6, "type": "Discord"},
        ]

    @patch("adapter.requests.Session.request")
    def test_get_all_alert_contacts(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"user": {"id": 1}, "alertContacts": []}]
        )

        result = self.adapter.execute("uptimerobot.get_all_alert_contacts", {}, CREDS)

        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/user/all-alert-contacts")
        assert result == {"alert_contacts": [{"user": {"id": 1}, "alertContacts": []}]}

    @patch("adapter.requests.Session.request")
    def test_list_integrations_scrubs_headers(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [
                    {
                        "id": 11,
                        "type": "Webhook",
                        "value": "https://hooks.example.com",
                        "customHeaders": {"Authorization": "Bearer x"},
                    },
                    {
                        "id": 12,
                        "type": "Slack",
                        "value": "https://hooks.slack.com/services/T/B/x",
                        "customValue": "hi",
                    },
                ],
                "nextLink": None,
            },
        )

        result = self.adapter.execute(
            "uptimerobot.get_integrations", {"include_org_members": True}, CREDS
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/integrations")
        assert kwargs["params"] == {"includeOrgMembers": "true"}
        assert result["integrations"] == [
            {"id": 11, "type": "Webhook", "value": "https://hooks.example.com"},
            {"id": 12, "type": "Slack"},
        ]

    @patch("adapter.requests.Session.request")
    def test_get_integration_scrubs_headers(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": 11, "customHeaders": {"X-Token": "t"}}
        )
        result = self.adapter.execute("uptimerobot.get_integration", {"id": 11}, CREDS)
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/integrations/11")
        assert result == {"integration": {"id": 11}}

    @patch("adapter.requests.Session.request")
    def test_delete_integration(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "uptimerobot.delete_integration", {"id": 11}, CREDS
        )
        method, url, _ = _v3_call(mock_request)
        assert (method, url) == (
            "DELETE",
            "https://api.uptimerobot.com/v3/integrations/11",
        )
        assert result == {"integration": {"id": 11, "deleted": True}}


# --- Maintenance windows and status pages (v3) -------------------------


class TestV3WindowsAndPSPs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_m_window(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 42, "interval": "weekly"})
        result = self.adapter.execute("uptimerobot.get_m_window", {"id": 42}, CREDS)
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/maintenance-windows/42")
        assert result == {"mwindow": {"id": 42, "interval": "weekly"}}

    @patch("adapter.requests.Session.request")
    def test_get_psp(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": 9, "friendlyName": "Public"}
        )
        result = self.adapter.execute("uptimerobot.get_psp", {"id": 9}, CREDS)
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/psps/9")
        assert result["psp"]["friendlyName"] == "Public"


class TestAnnouncements:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": 5, "title": "Upgrade"}], "nextLink": None}
        )

        result = self.adapter.execute(
            "uptimerobot.get_announcements",
            {"psp_id": 9, "status": "PUBLISHED"},
            CREDS,
        )

        _, url, kwargs = _v3_call(mock_request)
        assert url.endswith("/v3/psps/9/announcements")
        assert kwargs["params"] == {"status": "PUBLISHED"}
        assert result["announcements"][0]["title"] == "Upgrade"

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 5})
        result = self.adapter.execute(
            "uptimerobot.get_announcement", {"psp_id": 9, "id": 5}, CREDS
        )
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/psps/9/announcements/5")
        assert result == {"announcement": {"id": 5}}

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 5, "status": "Published"})

        self.adapter.execute(
            "uptimerobot.new_announcement",
            {
                "psp_id": 9,
                "title": "Upgrade",
                "content": "DB upgrade tonight",
                "type": "Maintenance",
                "start_date": "2026-11-01T22:00:00Z",
            },
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "POST",
            "https://api.uptimerobot.com/v3/psps/9/announcements",
        )
        assert kwargs["json"] == {
            "title": "Upgrade",
            "content": "DB upgrade tonight",
            "type": "Maintenance",
            "startDate": "2026-11-01T22:00:00Z",
        }

    def test_create_requires_title(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_announcement",
                {"psp_id": 9, "content": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_edit(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 5, "status": "Archived"})

        self.adapter.execute(
            "uptimerobot.edit_announcement",
            {"psp_id": 9, "id": 5, "status": "Archived"},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "PATCH",
            "https://api.uptimerobot.com/v3/psps/9/announcements/5",
        )
        assert kwargs["json"] == {"status": "Archived"}

    def test_edit_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.edit_announcement", {"psp_id": 9, "id": 5}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "uptimerobot.delete_announcement", {"psp_id": 9, "id": 5}, CREDS
        )
        method, url, _ = _v3_call(mock_request)
        assert (method, url) == (
            "DELETE",
            "https://api.uptimerobot.com/v3/psps/9/announcements/5",
        )
        assert result == {"announcement": {"id": 5, "deleted": True}}

    @patch("adapter.requests.Session.request")
    def test_pin_and_unpin(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 5})

        self.adapter.execute(
            "uptimerobot.pin_announcement", {"psp_id": 9, "id": 5}, CREDS
        )
        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "POST",
            "https://api.uptimerobot.com/v3/psps/9/announcements/5/pin",
        )
        assert kwargs["json"] == {}

        self.adapter.execute(
            "uptimerobot.unpin_announcement", {"psp_id": 9, "id": 5}, CREDS
        )
        _, url, _ = _v3_call(mock_request)
        assert url.endswith("/v3/psps/9/announcements/5/unpin")

    def test_requires_psp_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.get_announcements", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Capability declarations -------------------------------------------


# --- v3 monitor search, create, update ---------------------------------


class TestV3MonitorWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_search_monitors_filters_and_scrubs(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [{"id": 1, "friendlyName": "API", "apiKey": "m1-secret"}],
                "nextLink": "https://api.uptimerobot.com/v3/monitors?cursor=77",
            },
        )

        result = self.adapter.execute(
            "uptimerobot.get_monitors_v3",
            {
                "name": "api",
                "status": ["UP", "DOWN"],
                "tags": ["prod", "eu"],
                "group_id": 3,
                "custom_field": ["env:prod", "team:core"],
                "limit": 10,
            },
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == ("GET", "https://api.uptimerobot.com/v3/monitors")
        assert kwargs["params"] == {
            "name": "api",
            "status": "UP,DOWN",
            "tags": "prod,eu",
            "groupId": 3,
            "customField": ["env:prod", "team:core"],
            "limit": 10,
        }
        assert result == {
            "monitors": [{"id": 1, "friendlyName": "API"}],
            "next_cursor": "77",
        }

    @patch("adapter.requests.Session.request")
    def test_new_dns_monitor(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": 5, "type": "DNS", "httpPassword": "pw"}
        )
        config = {"dnsRecords": {"A": ["1.2.3.4"]}}

        result = self.adapter.execute(
            "uptimerobot.new_monitor_v3",
            {
                "friendly_name": "DNS",
                "type": "DNS",
                "interval": 300,
                "url": "8.8.8.8",
                "config": config,
                "tag_names": ["prod"],
                "group_id": 2,
                "region_data": {"REGION": ["eu"], "MANUAL_SELECTED": True},
                "assigned_alert_contacts": [
                    {"alertContactId": 7, "threshold": 0, "recurrence": 0}
                ],
            },
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == ("POST", "https://api.uptimerobot.com/v3/monitors")
        assert kwargs["json"] == {
            "friendlyName": "DNS",
            "type": "DNS",
            "interval": 300,
            "url": "8.8.8.8",
            "config": config,
            "tagNames": ["prod"],
            "groupId": 2,
            "regionData": {"REGION": ["eu"], "MANUAL_SELECTED": True},
            "assignedAlertContacts": [
                {"alertContactId": 7, "threshold": 0, "recurrence": 0}
            ],
        }
        assert result == {"monitor": {"id": 5, "type": "DNS"}}

    @patch("adapter.requests.Session.request")
    def test_new_heartbeat_monitor_needs_no_url(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 6, "url": "hb-url"})

        self.adapter.execute(
            "uptimerobot.new_monitor_v3",
            {
                "friendly_name": "Cron",
                "type": "HEARTBEAT",
                "interval": 3600,
                "grace_period": 120,
            },
            CREDS,
        )

        _, _, kwargs = _v3_call(mock_request)
        assert kwargs["json"] == {
            "friendlyName": "Cron",
            "type": "HEARTBEAT",
            "interval": 3600,
            "gracePeriod": 120,
        }

    def test_new_monitor_checks_type_fields(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_monitor_v3",
                {"friendly_name": "API", "type": "API", "interval": 60, "url": "u"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "timeout" in exc.value.message

    def test_new_monitor_rejects_unknown_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_monitor_v3",
                {"friendly_name": "X", "type": "SMTP", "interval": 60},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_edit_monitor_v3(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": 5, "apiKey": "m5-secret", "portAlertCondition": "OPEN"}
        )

        result = self.adapter.execute(
            "uptimerobot.edit_monitor_v3",
            {
                "id": 5,
                "port_alert_condition": "OPEN",
                "custom_fields": {"env": "prod"},
                "check_ssl_errors": False,
            },
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "PATCH",
            "https://api.uptimerobot.com/v3/monitors/5",
        )
        assert kwargs["json"] == {
            "portAlertCondition": "OPEN",
            "customFields": {"env": "prod"},
            "checkSSLErrors": False,
        }
        assert result == {"monitor": {"id": 5, "portAlertCondition": "OPEN"}}

    def test_edit_monitor_v3_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.edit_monitor_v3", {"id": 5}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_edit_monitor_v3_rejects_path_injection(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.edit_monitor_v3",
                {"id": "5/../reset", "interval": 60},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_bulk_edit_region_and_custom_fields(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"results": [], "totalSuccess": 1, "totalError": 0}
        )

        self.adapter.execute(
            "uptimerobot.bulk_edit_monitors",
            {
                "group_id": 0,
                "region_data": {"REGION": ["na"]},
                "custom_fields": {"team": "core"},
            },
            CREDS,
        )

        _, _, kwargs = _v3_call(mock_request)
        assert kwargs["json"] == {
            "groupId": 0,
            "regionalData": {"REGION": ["na"]},
            "customFields": {"team": "core"},
        }


# --- v3 alert contact and integration writes ----------------------------


class TestV3AlertWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_edit_alert_contact_v3(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 993765,
                "status": "paused",
                "httpPassword": "pw",
                "customHeaders": {"X-Auth": "t"},
            },
        )

        result = self.adapter.execute(
            "uptimerobot.edit_alert_contact_v3",
            {"id": "0993765", "is_active": False, "ssl_expiration_reminder": True},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "PATCH",
            "https://api.uptimerobot.com/v3/alert-contacts/993765",
        )
        assert kwargs["json"] == {"sslExpirationReminder": True, "isActive": False}
        assert result == {"alert_contact": {"id": 993765, "status": "paused"}}

    def test_edit_alert_contact_v3_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.edit_alert_contact_v3", {"id": 1}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_new_webhook_integration(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "id": 11,
                "type": "Webhook",
                "value": "https://hooks.example.com",
                "customHeaders": {"Authorization": "Bearer x"},
            },
        )

        result = self.adapter.execute(
            "uptimerobot.new_integration",
            {
                "type": "Webhook",
                "friendly_name": "Hook",
                "enable_notifications_for": "Down",
                "url_to_notify": "https://hooks.example.com",
                "post_value": "{}",
                "send_as_json": True,
                "custom_headers": {"Authorization": "Bearer x"},
                "access_token": "ignored-for-webhooks",
            },
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "POST",
            "https://api.uptimerobot.com/v3/integrations",
        )
        assert kwargs["json"] == {
            "type": "Webhook",
            "data": {
                "friendlyName": "Hook",
                "enableNotificationsFor": "Down",
                "urlToNotify": "https://hooks.example.com",
                "postValue": "{}",
                "sendAsJSON": True,
                "customHeaders": {"Authorization": "Bearer x"},
            },
        }
        assert result == {
            "integration": {
                "id": 11,
                "type": "Webhook",
                "value": "https://hooks.example.com",
            }
        }

    @patch("adapter.requests.Session.request")
    def test_new_pushbullet_integration_scrubs_token(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": 12, "type": "PushBullet", "value": "o.secret"}
        )

        result = self.adapter.execute(
            "uptimerobot.new_integration",
            {"type": "PushBullet", "access_token": "o.secret"},
            CREDS,
        )

        _, _, kwargs = _v3_call(mock_request)
        assert kwargs["json"] == {
            "type": "PushBullet",
            "data": {"accessToken": "o.secret"},
        }
        assert result == {"integration": {"id": 12, "type": "PushBullet"}}

    def test_new_integration_checks_type_fields(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_integration", {"type": "Slack"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "webhook_url" in exc.value.message

    def test_new_integration_rejects_unknown_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.new_integration", {"type": "Fax"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_edit_pagerduty_integration(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": 13, "type": "Pagerduty", "value": "routing-key"}
        )

        result = self.adapter.execute(
            "uptimerobot.edit_integration",
            {"id": 13, "type": "Pagerduty", "auto_resolve": True},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "PATCH",
            "https://api.uptimerobot.com/v3/integrations/13",
        )
        assert kwargs["json"] == {
            "type": "Pagerduty",
            "data": {"autoResolve": True},
        }
        assert result == {"integration": {"id": 13, "type": "Pagerduty"}}

    @patch("adapter.requests.Session.request")
    def test_edit_integration_scrubs_by_response_type(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": 13, "type": "Pagerduty", "value": "routing-key"}
        )

        result = self.adapter.execute(
            "uptimerobot.edit_integration",
            {"id": 13, "type": "Pushover", "user_key": "u"},
            CREDS,
        )

        assert result == {"integration": {"id": 13, "type": "Pagerduty"}}

    def test_edit_integration_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.edit_integration", {"id": 13, "type": "Zapier"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- v3 maintenance window and status page writes -----------------------


class TestV3WindowAndPSPWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_new_m_window_v3(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 42, "name": "Deploy"})

        result = self.adapter.execute(
            "uptimerobot.new_m_window_v3",
            {
                "name": "Deploy",
                "interval": "weekly",
                "date": "2026-11-02",
                "time": "02:00:00",
                "duration": 30,
                "days": [1, 3],
                "monitor_ids": [1, 2],
                "auto_add_monitors": False,
            },
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "POST",
            "https://api.uptimerobot.com/v3/maintenance-windows",
        )
        assert kwargs["json"] == {
            "name": "Deploy",
            "interval": "weekly",
            "date": "2026-11-02",
            "time": "02:00:00",
            "duration": 30,
            "days": [1, 3],
            "monitorIds": [1, 2],
            "autoAddMonitors": False,
        }
        assert result == {"mwindow": {"id": 42, "name": "Deploy"}}

    def test_new_m_window_v3_requires_schedule(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "uptimerobot.new_m_window_v3",
                {"name": "Deploy", "interval": "once"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_edit_m_window_v3(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 42, "status": "paused"})

        self.adapter.execute(
            "uptimerobot.edit_m_window_v3",
            {"id": 42, "status": "paused", "monitor_ids": [3]},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == (
            "PATCH",
            "https://api.uptimerobot.com/v3/maintenance-windows/42",
        )
        assert kwargs["json"] == {"monitorIds": [3], "status": "paused"}

    def test_edit_m_window_v3_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.edit_m_window_v3", {"id": 42}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_new_psp_v3(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": 9, "friendlyName": "Public", "isPasswordSet": False}
        )
        settings = {"page": {"theme": "Dark"}, "features": {"showBars": True}}

        result = self.adapter.execute(
            "uptimerobot.new_psp_v3",
            {
                "friendly_name": "Public",
                "tag_ids": [4],
                "no_index": True,
                "status": "ENABLED",
                "custom_settings": settings,
            },
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == ("POST", "https://api.uptimerobot.com/v3/psps")
        assert kwargs["json"] == {
            "friendlyName": "Public",
            "tagIds": [4],
            "noIndex": True,
            "status": "ENABLED",
            "customSettings": settings,
        }
        assert result["psp"]["id"] == 9

    def test_new_psp_v3_requires_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.new_psp_v3", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_edit_psp_v3(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 9})

        self.adapter.execute(
            "uptimerobot.edit_psp_v3",
            {"id": 9, "pinned_announcement_id": 3, "subscription": True},
            CREDS,
        )

        method, url, kwargs = _v3_call(mock_request)
        assert (method, url) == ("PATCH", "https://api.uptimerobot.com/v3/psps/9")
        assert kwargs["json"] == {"subscription": True, "pinnedAnnouncementId": 3}

    def test_edit_psp_v3_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("uptimerobot.edit_psp_v3", {"id": 9}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler_and_scope(self):
        from capabilities import CAPABILITIES

        adapter = _make_adapter()
        scoped = {}
        for option in CAPABILITIES[0]["scope_options"]:
            for cap_id in option["capabilities"]:
                scoped[cap_id] = option["scope"]
        for cap in CAPABILITIES:
            cap_id = cap["capability_id"]
            assert scoped.get(cap_id) == cap["required_scopes"][0], cap_id
            with patch("adapter.requests.Session.request") as mock_request:
                mock_request.return_value = MockResponse(200, {"stat": "ok"})
                try:
                    adapter.execute(cap_id, {}, CREDS)
                except ExecutionError as e:
                    assert "unknown capability" not in e.message, cap_id

    def test_alert_contact_id_accepts_resolver_strings(self):
        import re

        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            if cap["capability_id"] not in (
                "uptimerobot.get_alert_contact",
                "uptimerobot.edit_alert_contact",
                "uptimerobot.edit_alert_contact_v3",
                "uptimerobot.delete_alert_contact",
            ):
                continue
            prop = cap["parameter_schema"]["properties"]["id"]
            assert "string" in prop["type"], cap["capability_id"]
            assert re.match(prop["pattern"], "0993765"), cap["capability_id"]

    def test_mutating_capabilities_are_destructive(self):
        from capabilities import CAPABILITIES

        read_prefixes = ("uptimerobot.get_",)
        for cap in CAPABILITIES:
            is_read = cap["capability_id"].startswith(read_prefixes)
            assert bool(cap.get("destructive")) is not is_read, cap["capability_id"]
