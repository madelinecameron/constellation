"""Tests for the Pushover adapter."""

from unittest.mock import MagicMock

import pytest
import requests
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, PushoverAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> PushoverAdapter:
    adapter = PushoverAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "atoken", "user_key": "ukey"}


# ---- send_message ----------------------------------------------------------


class TestSendMessage:
    def test_minimal(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "abc-123"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.send_message",
            {"message": "hi", "confirm": True},
            _credentials(),
        )
        assert result == {"request": "abc-123"}

        kwargs = session.request.call_args.kwargs
        body = kwargs["data"]
        assert body["token"] == "atoken"
        assert body["user"] == "ukey"
        assert body["message"] == "hi"
        # None-valued fields must be stripped
        assert "title" not in body
        assert "priority" not in body

    def test_emergency_priority_adds_retry_expire(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": 1,
                        "request": "r1",
                        "receipt": "rcpt-xyz",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.send_message",
            {"message": "PAGE", "priority": 2, "confirm": True},
            _credentials(),
        )
        assert result["receipt"] == "rcpt-xyz"

        body = session.request.call_args.kwargs["data"]
        assert body["priority"] == 2
        assert body["retry"] == 60
        assert body["expire"] == 3600

    def test_per_call_user_overrides_credential(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "r"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pushover.send_message",
            {"message": "hi", "user": "other-user", "confirm": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"]
        assert body["user"] == "other-user"

    def test_html_boolean_serialised_as_one(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "r"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pushover.send_message",
            {"message": "<b>hi</b>", "html": True, "confirm": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"]
        assert body["html"] == 1

    def test_missing_message(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.send_message", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.send_message",
                {"message": "hi", "confirm": True},
                {"user_key": "u"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_user_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.send_message",
                {"message": "hi", "confirm": True},
                {"access_token": "t"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_confirm_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.send_message", {"message": "hi"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_confirm_false_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.send_message",
                {"message": "hi", "confirm": False},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_invalid_token_in_body(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "status": 0,
                        "errors": ["application token is invalid"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.send_message",
                {"message": "hi", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN

    def test_input_error_body_is_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={"status": 0, "errors": ["user key is invalid"]},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.send_message",
                {"message": "hi", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "user key is invalid" in exc.value.message

    def test_status_zero_on_http_200_is_upstream_error(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"status": 0, "errors": ["user is not registered"]},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.send_message",
                {"message": "hi", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_ttl_zero_rejected_by_schema(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "pushover.send_message"
        )
        assert cap["parameter_schema"]["properties"]["ttl"]["minimum"] == 1


# ---- send_glance -----------------------------------------------------------


class TestSendGlance:
    def test_sends_glance(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "g1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.send_glance",
            {"title": "CI", "text": "OK", "count": 3},
            _credentials(),
        )
        assert result == {"request": "g1"}
        body = session.request.call_args.kwargs["data"]
        assert body["title"] == "CI"
        assert body["count"] == 3


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_probes_validate_user_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "devices": ["phone"]})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "pushover.validate_user"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == (
            "POST",
            f"{API_BASE}/1/users/validate.json",
        )

    def test_verify_401_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"status": 0, "errors": ["unauthorized"]})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_unknown_user_key_fails(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "status": 0,
                        "user": "invalid",
                        "errors": ["user key is invalid"],
                    },
                )
            ]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "pushover.validate_user"
        )
        assert not cap.get("destructive")


# ---- validate_user ---------------------------------------------------------


class TestValidateUser:
    def test_valid_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": 1,
                        "request": "v1",
                        "devices": ["iphone", "watch"],
                        "licenses": ["iOS"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("pushover.validate_user", {}, _credentials())
        assert result["valid"] is True
        assert result["devices"] == ["iphone", "watch"]

    def test_invalid_user_does_not_raise(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={
                        "status": 0,
                        "errors": ["user identifier is not a valid user"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("pushover.validate_user", {}, _credentials())
        assert result["valid"] is False
        assert "user identifier is not a valid user" in result["errors"]

    def test_invalid_token_raises(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={"status": 0, "errors": ["application token is invalid"]},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.validate_user", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


# ---- list_sounds -----------------------------------------------------------


class TestListSounds:
    def test_returns_sound_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": 1,
                        "sounds": {"pushover": "Pushover (default)", "bike": "Bike"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("pushover.list_sounds", {}, _credentials())
        ids = [s["id"] for s in result["sounds"]]
        assert "pushover" in ids
        assert "bike" in ids
        args = session.request.call_args
        assert args.args[1] == f"{API_BASE}/1/sounds.json"
        assert args.kwargs["params"] == {"token": "atoken"}


# ---- get_receipt -----------------------------------------------------------


class TestGetReceipt:
    def test_returns_state(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": 1,
                        "acknowledged": 1,
                        "acknowledged_at": 1700000000,
                        "acknowledged_by": "uid",
                        "expired": 0,
                        "expires_at": 1700003600,
                        "called_back": 0,
                        "last_delivered_at": 1700000300,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.get_receipt", {"receipt": "rcpt-1"}, _credentials()
        )
        assert result["acknowledged"] is True
        assert result["expired"] is False
        assert result["receipt"] == "rcpt-1"

    def test_missing_receipt(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.get_receipt", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- cancel_emergency ------------------------------------------------------


class TestCancelEmergency:
    def test_cancels(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "c1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.cancel_emergency", {"receipt": "rcpt-1"}, _credentials()
        )
        assert result["cancelled"] is True
        assert result["receipt"] == "rcpt-1"

    def test_missing_receipt(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.cancel_emergency", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- unknown capability ----------------------------------------------------


def test_unknown_capability():
    adapter = _adapter_with(fake_session([]))
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("pushover.nope", {}, _credentials())
    assert exc.value.code == BAD_REQUEST


# ---- send_message extras ----------------------------------------------------


class TestSendMessageExtras:
    def test_monospace_serialised_as_one(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "r"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pushover.send_message",
            {"message": "a  b", "monospace": True, "confirm": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"]
        assert body["monospace"] == 1
        assert "html" not in body

    def test_html_and_monospace_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.send_message",
                {"message": "x", "html": True, "monospace": True, "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_tags_sent_with_emergency(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "r", "receipt": "x"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pushover.send_message",
            {"message": "PAGE", "priority": 2, "tags": "db,prod", "confirm": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"]
        assert body["tags"] == "db,prod"

    def test_tags_ignored_without_emergency(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "r"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pushover.send_message",
            {"message": "hi", "tags": "db", "confirm": True},
            _credentials(),
        )
        assert "tags" not in session.request.call_args.kwargs["data"]


# ---- get_app_limits ---------------------------------------------------------


class TestGetAppLimits:
    def test_returns_limits(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": 1,
                        "limit": 10000,
                        "remaining": 7496,
                        "reset": 1393653600,
                        "request": "l1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("pushover.get_app_limits", {}, _credentials())
        assert result == {
            "limit": 10000,
            "remaining": 7496,
            "reset": 1393653600,
            "request": "l1",
        }
        args = session.request.call_args
        assert args.args[0] == "GET"
        assert args.args[1] == f"{API_BASE}/1/apps/limits.json"
        assert args.kwargs["params"] == {"token": "atoken"}

    def test_invalid_token(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={"status": 0, "errors": ["application token is invalid"]},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.get_app_limits", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


# ---- receipts ---------------------------------------------------------------


class TestReceiptPaths:
    def test_get_receipt_path(self):
        session = fake_session([FakeResponse(200, json_body={"status": 1})])
        adapter = _adapter_with(session)
        adapter.execute("pushover.get_receipt", {"receipt": "rABC123"}, _credentials())
        args = session.request.call_args
        assert args.args[0] == "GET"
        assert args.args[1] == f"{API_BASE}/1/receipts/rABC123.json"
        assert args.kwargs["params"] == {"token": "atoken"}

    def test_receipt_with_path_chars_rejected(self):
        adapter = _adapter_with(fake_session([]))
        for cap in ("pushover.get_receipt", "pushover.cancel_emergency"):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap, {"receipt": "../groups"}, _credentials())
            assert exc.value.code == BAD_REQUEST


class TestCancelEmergencyByTag:
    def test_cancels_by_tag(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "canceled": 3, "request": "t1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.cancel_emergency_by_tag",
            {"tag": "db outage", "confirm": True},
            _credentials(),
        )
        assert result == {"tag": "db outage", "cancelled_count": 3, "request": "t1"}
        args = session.request.call_args
        assert args.args[0] == "POST"
        assert args.args[1] == f"{API_BASE}/1/receipts/cancel_by_tag/db%20outage.json"
        assert args.kwargs["data"] == {"token": "atoken"}

    def test_slash_in_tag_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"status": 1})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.cancel_emergency_by_tag",
            {"tag": "../x", "confirm": True},
            _credentials(),
        )
        assert result["cancelled_count"] is None
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/1/receipts/cancel_by_tag/..%2Fx.json"

    def test_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.cancel_emergency_by_tag", {"tag": "db"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_tag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.cancel_emergency_by_tag", {"confirm": True}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


def test_write_capabilities_flagged_destructive():
    from capabilities import CAPABILITIES

    flags = {c["capability_id"]: c.get("destructive", False) for c in CAPABILITIES}
    for cap in ("pushover.send_glance", "pushover.cancel_emergency"):
        assert flags[cap] is True
    for cap in ("pushover.list_sounds", "pushover.get_receipt"):
        assert flags[cap] is False


# ---- groups -----------------------------------------------------------------

GROUP = "gznej3rKEVAvPUxu9vvNnqpmZpokzF"


class TestListGroups:
    def test_lists_groups(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": 1,
                        "request": "q",
                        "groups": [{"group": GROUP, "name": "Ops", "extra": 1}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("pushover.list_groups", {}, _credentials())
        assert result == {"groups": [{"group": GROUP, "name": "Ops"}]}
        args = session.request.call_args
        assert args.args[0] == "GET"
        assert args.args[1] == f"{API_BASE}/1/groups.json"
        assert args.kwargs["params"] == {"token": "atoken"}


class TestGetGroup:
    def test_returns_members(self):
        users = [{"user": "u1", "device": None, "memo": "", "disabled": False}]
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": 1,
                        "request": "q",
                        "name": "Ops",
                        "users": users,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("pushover.get_group", {"group": GROUP}, _credentials())
        assert result == {"group": GROUP, "name": "Ops", "users": users}
        args = session.request.call_args
        assert args.args[1] == f"{API_BASE}/1/groups/{GROUP}.json"
        assert args.kwargs["params"] == {"token": "atoken"}

    def test_rejects_path_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.get_group", {"group": "../x"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_bad_group_maps_http_400(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={"status": 0, "errors": ["group not found"]},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.get_group", {"group": GROUP}, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == "pushover: group not found"


class TestCreateGroup:
    def test_creates(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "c", "group": GROUP})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.create_group", {"name": "Ops", "confirm": True}, _credentials()
        )
        assert result == {"group": GROUP, "name": "Ops", "request": "c"}
        args = session.request.call_args
        assert args.args[0] == "POST"
        assert args.args[1] == f"{API_BASE}/1/groups.json"
        assert args.kwargs["data"] == {"token": "atoken", "name": "Ops"}

    def test_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.create_group", {"name": "Ops"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.create_group", {"confirm": True}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestRenameGroup:
    def test_renames(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "r"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.rename_group",
            {"group": GROUP, "name": "On-call", "confirm": True},
            _credentials(),
        )
        assert result == {"group": GROUP, "name": "On-call", "request": "r"}
        args = session.request.call_args
        assert args.args[1] == f"{API_BASE}/1/groups/{GROUP}/rename.json"
        assert args.kwargs["data"] == {"token": "atoken", "name": "On-call"}


class TestGroupMembers:
    @pytest.mark.parametrize(
        "cap,action",
        [
            ("pushover.add_group_user", "add_user"),
            ("pushover.remove_group_user", "remove_user"),
            ("pushover.disable_group_user", "disable_user"),
            ("pushover.enable_group_user", "enable_user"),
        ],
    )
    def test_member_actions(self, cap, action):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "m"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            cap,
            {"group": GROUP, "user": "u1", "device": "phone", "confirm": True},
            _credentials(),
        )
        assert result == {
            "group": GROUP,
            "user": "u1",
            "device": "phone",
            "request": "m",
        }
        args = session.request.call_args
        assert args.args[0] == "POST"
        assert args.args[1] == f"{API_BASE}/1/groups/{GROUP}/{action}.json"
        assert args.kwargs["data"] == {
            "token": "atoken",
            "user": "u1",
            "device": "phone",
        }

    def test_add_sends_memo_and_omits_blank_device(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "request": "m"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pushover.add_group_user",
            {"group": GROUP, "user": "u1", "memo": "Alice", "confirm": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["data"]
        assert body == {"token": "atoken", "user": "u1", "memo": "Alice"}

    def test_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.remove_group_user",
                {"group": GROUP, "user": "u1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_user(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.add_group_user",
                {"group": GROUP, "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- licensing --------------------------------------------------------------


class TestLicenses:
    def test_get_credits(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "credits": 5, "request": "l"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("pushover.get_license_credits", {}, _credentials())
        assert result == {"credits": 5, "request": "l"}
        args = session.request.call_args
        assert args.args[0] == "GET"
        assert args.args[1] == f"{API_BASE}/1/licenses.json"
        assert args.kwargs["params"] == {"token": "atoken"}

    def test_assign_by_email(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": 1, "credits": 4, "request": "a"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.assign_license",
            {"email": "a@example.com", "os": "iOS", "confirm": True},
            _credentials(),
        )
        assert result == {"credits": 4, "request": "a"}
        args = session.request.call_args
        assert args.args[0] == "POST"
        assert args.args[1] == f"{API_BASE}/1/licenses/assign.json"
        assert args.kwargs["data"] == {
            "token": "atoken",
            "email": "a@example.com",
            "os": "iOS",
        }

    def test_assign_does_not_fall_back_to_credential_user(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.assign_license", {"confirm": True}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_assign_rejects_user_and_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.assign_license",
                {"user": "u", "email": "a@example.com", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_assign_rejects_unknown_os(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.assign_license",
                {"user": "u", "os": "Windows", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_assign_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pushover.assign_license", {"user": "u"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_assign_error_object_is_flattened(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={"status": 0, "errors": {"credits": "none remaining"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.assign_license",
                {"user": "u", "confirm": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == "pushover: credits: none remaining"
        assert exc.value.retryable is False


@pytest.mark.parametrize(
    "first,code",
    [
        (FakeResponse(503, text="busy"), UPSTREAM_ERROR),
        (FakeResponse(429, text="slow down"), RATE_LIMITED),
    ],
)
def test_assign_license_is_never_retryable(first, code):
    session = fake_session([first, FakeResponse(200, json_body={"status": 1})])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(
            "pushover.assign_license", {"user": "u", "confirm": True}, _credentials()
        )
    assert exc.value.code == code
    assert exc.value.retryable is False
    assert "pushover.get_license_credits" in exc.value.message
    assert session.request.call_count == 1


def test_assign_license_timeout_is_not_retryable():
    session = MagicMock(spec=["request"])
    session.request.side_effect = requests.Timeout("read timed out")
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(
            "pushover.assign_license", {"user": "u", "confirm": True}, _credentials()
        )
    assert exc.value.code == UPSTREAM_ERROR
    assert exc.value.retryable is False
    assert session.request.call_count == 1


@pytest.mark.parametrize(
    "cap,params",
    [
        ("pushover.list_sounds", {}),
        ("pushover.get_app_limits", {}),
        ("pushover.get_receipt", {"receipt": "r1"}),
        ("pushover.list_groups", {}),
        ("pushover.get_group", {"group": "g1"}),
        ("pushover.get_license_credits", {}),
    ],
)
def test_network_error_does_not_leak_app_token(cap, params):
    session = MagicMock(spec=["request"])
    session.request.side_effect = requests.ConnectionError(
        "Max retries exceeded with url: /1/x.json?token=atoken"
    )
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(cap, params, _credentials())
    assert exc.value.code == UPSTREAM_ERROR
    assert exc.value.retryable is True
    assert "atoken" not in exc.value.message
    assert "atoken" not in str(exc.value)


# ---- subscriptions ----------------------------------------------------------


class TestMigrateSubscription:
    def test_migrates_default_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": 1,
                        "subscribed_user_key": "skey",
                        "request": "s",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "pushover.migrate_subscription",
            {"subscription": "abc123", "sound": "bike", "confirm": True},
            _credentials(),
        )
        assert result == {"subscribed_user_key": "skey", "request": "s"}
        args = session.request.call_args
        assert args.args[0] == "POST"
        assert args.args[1] == f"{API_BASE}/1/subscriptions/migrate.json"
        assert args.kwargs["data"] == {
            "token": "atoken",
            "subscription": "abc123",
            "user": "ukey",
            "sound": "bike",
        }

    def test_requires_subscription(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.migrate_subscription", {"confirm": True}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pushover.migrate_subscription", {"subscription": "abc"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


def test_every_capability_has_a_handler_and_scope_option():
    from capabilities import CAPABILITIES, _SCOPE_OPTIONS

    adapter = _adapter_with(fake_session([]))
    scoped = {c for opt in _SCOPE_OPTIONS for c in opt["capabilities"]}
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        assert cid in scoped
        assert cap["required_scopes"][0] in {o["scope"] for o in _SCOPE_OPTIONS}
        try:
            adapter.execute(cid, {}, {})
        except ExecutionError as e:
            assert "unknown capability" not in str(e)
