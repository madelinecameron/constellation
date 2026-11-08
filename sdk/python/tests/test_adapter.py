"""Tests for the Adapter base class and probe_verify()."""

import requests

from clawband_connector.adapter import (
    Adapter,
    DESTRUCTIVE_PROBE,
    NETWORK_ERROR,
    NO_VERIFY_METHOD,
    destructive_capability_ids,
    probe_verify,
)
from clawband_connector.errors import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)


class _RecordingAdapter:
    """Adapter that records execute() calls and returns/raises as configured."""

    def __init__(self, behavior=None):
        # behavior: callable(capability, params, credentials) -> result or raise
        self.behavior = behavior or (lambda c, p, cr: {"ok": True})
        self.calls = []

    def execute(self, capability, params, credentials):
        self.calls.append((capability, params, credentials))
        return self.behavior(capability, params, credentials)


class TestProbeVerify:
    def test_runs_named_capability_once(self):
        adapter = _RecordingAdapter()
        result = probe_verify(adapter, "a.get_me", {"access_token": "tok"})
        assert result == {
            "verified": True,
            "upstream_error": "",
            "verified_capability_id": "a.get_me",
            "error_code": "",
        }
        assert adapter.calls == [("a.get_me", {}, {"access_token": "tok"})]

    def test_passes_params(self):
        adapter = _RecordingAdapter()
        probe_verify(adapter, "a.list", {}, params={"limit": 1})
        assert adapter.calls == [("a.list", {"limit": 1}, {})]

    def test_check_rejects_result(self):
        adapter = _RecordingAdapter(lambda c, p, cr: {"valid": False})
        result = probe_verify(
            adapter,
            "a.validate",
            {},
            check=lambda r: None if r["valid"] else "user key not valid",
        )
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert result["upstream_error"] == "user key not valid"

    def test_check_accepts_result(self):
        adapter = _RecordingAdapter(lambda c, p, cr: {"valid": True})
        result = probe_verify(
            adapter, "a.validate", {}, check=lambda r: None if r["valid"] else "no"
        )
        assert result["verified"] is True

    def test_bad_request_fails_without_trying_anything_else(self):
        def boom(c, p, cr):
            raise ExecutionError(BAD_REQUEST, "missing id")

        adapter = _RecordingAdapter(boom)
        result = probe_verify(adapter, "a.get_me", {})
        assert result["verified"] is False
        assert result["error_code"] == UPSTREAM_ERROR
        assert len(adapter.calls) == 1

    def test_refuses_destructive_capability(self):
        adapter = _RecordingAdapter()
        token = destructive_capability_ids.set(frozenset({"a.delete_all"}))
        try:
            result = probe_verify(adapter, "a.delete_all", {})
        finally:
            destructive_capability_ids.reset(token)
        assert result["verified"] is False
        assert result["error_code"] == DESTRUCTIVE_PROBE
        assert adapter.calls == []


class TestErrorMapping:
    def test_invalid_token_maps_to_invalid_token(self):
        def boom(c, p, cr):
            raise ExecutionError(INVALID_TOKEN, "bad creds")

        result = probe_verify(_RecordingAdapter(boom), "a", {})
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert result["upstream_error"] == "bad creds"
        assert result["verified_capability_id"] == "a"

    def test_rate_limited_maps_to_rate_limited(self):
        def boom(c, p, cr):
            raise ExecutionError(RATE_LIMITED, "slow down")

        result = probe_verify(_RecordingAdapter(boom), "a", {})
        assert result["error_code"] == RATE_LIMITED

    def test_upstream_error_maps_to_upstream_error(self):
        def boom(c, p, cr):
            raise ExecutionError(UPSTREAM_ERROR, "500 explosion")

        result = probe_verify(_RecordingAdapter(boom), "a", {})
        assert result["error_code"] == UPSTREAM_ERROR

    def test_other_execution_error_maps_to_upstream_error(self):
        def boom(c, p, cr):
            raise ExecutionError(BAD_REQUEST, "weird payload")

        result = probe_verify(_RecordingAdapter(boom), "a", {})
        # Non-auth, non-rate-limit errors mean upstream rejected us.
        assert result["error_code"] == UPSTREAM_ERROR

    def test_network_error_maps_to_network_error(self):
        def boom(c, p, cr):
            raise requests.ConnectionError("dns fail")

        result = probe_verify(_RecordingAdapter(boom), "a", {})
        assert result["verified"] is False
        assert result["error_code"] == NETWORK_ERROR
        assert "dns fail" in result["upstream_error"]

    def test_timeout_maps_to_network_error(self):
        def boom(c, p, cr):
            raise requests.Timeout("too slow")

        result = probe_verify(_RecordingAdapter(boom), "a", {})
        assert result["error_code"] == NETWORK_ERROR

    def test_unexpected_exception_maps_to_upstream_error(self):
        def boom(c, p, cr):
            raise RuntimeError("???")

        result = probe_verify(_RecordingAdapter(boom), "a", {})
        assert result["error_code"] == UPSTREAM_ERROR
        assert "???" in result["upstream_error"]


class TestAdapterBaseClass:
    def test_base_verify_returns_no_verify_method(self):
        class MyAdapter(Adapter):
            def execute(self, capability, params, credentials):
                raise AssertionError("verify must not call execute")

        result = MyAdapter().verify({"access_token": "tok"})
        assert result["verified"] is False
        assert result["error_code"] == NO_VERIFY_METHOD

    def test_subclass_can_override_verify(self):
        class CustomAdapter(Adapter):
            def execute(self, capability, params, credentials):
                return {}

            def verify(self, credentials):
                return probe_verify(self, "custom.get_me", credentials)

        result = CustomAdapter().verify({})
        assert result["verified_capability_id"] == "custom.get_me"
