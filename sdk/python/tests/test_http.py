from unittest.mock import MagicMock

import pytest
import requests

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    path_segment,
)
from constellation_connector.testing import FakeResponse, fake_session


def _client(session, **kw):
    kw.setdefault("backoff_base", 0.0)
    kw.setdefault("backoff_max", 0.0)
    return HTTPClient(base_url="https://api.example.com", session=session, **kw)


class TestSuccess:
    def test_2xx_returns_response(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        c = _client(session)
        resp = c.get("/users/me")
        assert resp.status_code == 200
        assert resp.json() == {"ok": True}

    def test_get_json_unwraps(self):
        session = fake_session([FakeResponse(200, json_body={"x": 1})])
        c = _client(session)
        assert c.get_json("/x") == {"x": 1}

    def test_path_starting_with_http_is_absolute(self):
        session = fake_session([FakeResponse(200, json_body={})])
        c = _client(session)
        c.get("https://other.example.com/foo")
        method, url = session.request.call_args.args
        assert url == "https://other.example.com/foo"

    def test_default_headers_merged(self):
        session = fake_session([FakeResponse(200, json_body={})])
        c = _client(session, default_headers={"X-Default": "1"})
        c.get("/x", headers={"X-Override": "2"})
        sent = session.request.call_args.kwargs["headers"]
        assert sent["X-Default"] == "1"
        assert sent["X-Override"] == "2"


class TestErrorMapping:
    @pytest.mark.parametrize(
        "status,expected_code",
        [
            (401, INVALID_TOKEN),
            (403, INVALID_TOKEN),
            (404, NOT_FOUND),
            (400, BAD_REQUEST),
        ],
    )
    def test_4xx(self, status, expected_code):
        session = fake_session([FakeResponse(status, text="oops")])
        c = _client(session, max_retries=0)
        with pytest.raises(ExecutionError) as exc:
            c.get("/x")
        assert exc.value.code == expected_code

    def test_429_raises_rate_limited_after_retries(self):
        session = fake_session([FakeResponse(429)] * 4)
        c = _client(session, max_retries=3)
        with pytest.raises(ExecutionError) as exc:
            c.get("/x")
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True
        assert session.request.call_count == 4

    def test_5xx_raises_upstream_after_retries(self):
        session = fake_session([FakeResponse(503)] * 4)
        c = _client(session, max_retries=3)
        with pytest.raises(ExecutionError) as exc:
            c.get("/x")
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_network_error_raises_upstream(self):
        session = MagicMock()
        session.request.side_effect = requests.ConnectionError("boom")
        c = _client(session, max_retries=2)
        with pytest.raises(ExecutionError) as exc:
            c.get("/x")
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True
        assert session.request.call_count == 3


class TestRetry:
    def test_recovers_after_transient_5xx(self):
        session = fake_session(
            [
                FakeResponse(503),
                FakeResponse(503),
                FakeResponse(200, json_body={"ok": 1}),
            ]
        )
        c = _client(session, max_retries=3)
        assert c.get_json("/x") == {"ok": 1}

    def test_recovers_after_429(self):
        session = fake_session(
            [FakeResponse(429), FakeResponse(200, json_body={"ok": 1})]
        )
        c = _client(session, max_retries=3)
        assert c.get_json("/x") == {"ok": 1}

    def test_retry_after_seconds_is_honored(self, monkeypatch):
        slept = []
        monkeypatch.setattr(
            "constellation_connector.http.time.sleep", lambda s: slept.append(s)
        )
        session = fake_session(
            [
                FakeResponse(429, headers={"Retry-After": "2"}),
                FakeResponse(200, json_body={}),
            ]
        )
        c = HTTPClient(
            base_url="https://api.example.com",
            session=session,
            max_retries=3,
            backoff_base=0.1,
            backoff_max=10.0,
        )
        c.get("/x")
        assert slept == [2.0]

    def test_retry_after_caps_at_backoff_max(self, monkeypatch):
        slept = []
        monkeypatch.setattr(
            "constellation_connector.http.time.sleep", lambda s: slept.append(s)
        )
        session = fake_session(
            [
                FakeResponse(429, headers={"Retry-After": "9999"}),
                FakeResponse(200, json_body={}),
            ]
        )
        c = HTTPClient(
            base_url="https://api.example.com",
            session=session,
            max_retries=3,
            backoff_base=0.1,
            backoff_max=5.0,
        )
        c.get("/x")
        assert slept == [5.0]

    def test_4xx_other_than_429_is_not_retried(self):
        session = fake_session([FakeResponse(400, text="bad")])
        c = _client(session, max_retries=3)
        with pytest.raises(ExecutionError):
            c.get("/x")
        assert session.request.call_count == 1


class TestExtraOkStatuses:
    def test_308_normally_raises(self):
        session = fake_session([FakeResponse(308)])
        c = _client(session, max_retries=0)
        with pytest.raises(ExecutionError) as exc:
            c.get("/x")
        # 308 doesn't match 2xx/4xx/5xx/429 so it hits the generic upstream branch.
        assert exc.value.code == UPSTREAM_ERROR

    def test_308_accepted_when_listed(self):
        session = fake_session([FakeResponse(308, headers={"Range": "bytes=0-999"})])
        c = _client(session)
        resp = c.request("PUT", "/x", extra_ok_statuses=[308])
        assert resp.status_code == 308
        assert resp.headers["Range"] == "bytes=0-999"

    def test_extra_ok_not_retried(self):
        # Without extra_ok, a 308 would fall into the generic upstream branch
        # (non-retryable). With extra_ok it's success on the first attempt.
        session = fake_session([FakeResponse(308)])
        c = _client(session, max_retries=3)
        resp = c.request("PUT", "/x", extra_ok_statuses={308})
        assert resp.status_code == 308
        assert session.request.call_count == 1

    def test_extra_ok_doesnt_swallow_errors(self):
        # 401 is still an auth error even when 308 is whitelisted.
        session = fake_session([FakeResponse(401, text="bad")])
        c = _client(session, max_retries=0)
        with pytest.raises(ExecutionError) as exc:
            c.request("PUT", "/x", extra_ok_statuses={308})
        assert exc.value.code == INVALID_TOKEN


class TestPathSegment:
    def test_escapes_separators(self):
        assert path_segment("7/../../evil?x=1#y") == "7%2F..%2F..%2Fevil%3Fx%3D1%23y"

    def test_passes_plain_ids(self):
        assert path_segment(42) == "42"
        assert path_segment("abc-DEF_1.2") == "abc-DEF_1.2"

    @pytest.mark.parametrize("value", ["", ".", ".."])
    def test_rejects_dot_segments(self, value):
        with pytest.raises(ExecutionError) as exc:
            path_segment(value)
        assert exc.value.code == BAD_REQUEST
