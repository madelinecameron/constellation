"""Tests for the LastPass Enterprise Admin API adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_URL, LastPassAdapter, _LastPassHTTPClient
from capabilities import CAPABILITIES


CREDS = {"access_token": "test-provhash", "company_id": "12345"}


def _adapter_with(session) -> LastPassAdapter:
    adapter = LastPassAdapter()
    adapter._http = _LastPassHTTPClient(
        base_url=API_URL, session=session, backoff_base=0, backoff_max=0
    )
    return adapter


def _last_payload(session) -> dict:
    return session.request.call_args.kwargs["json"]


class TestGetUsers:
    def test_returns_users(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "OK",
                        "Users": {
                            "101": {
                                "username": "alice@example.com",
                                "fullname": "Alice Smith",
                                "created": "2025-01-01",
                                "last_login": "2026-03-28",
                                "disabled": False,
                                "admin": True,
                                "neverloggedin": False,
                                "groups": ["Engineering"],
                            },
                            "102": {
                                "username": "bob@example.com",
                                "fullname": "Bob Jones",
                                "created": "2025-06-15",
                                "last_login": "",
                                "disabled": False,
                                "admin": False,
                                "neverloggedin": True,
                                "groups": [],
                            },
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_users", {}, CREDS)

        assert result["total"] == 2
        assert any(u["username"] == "alice@example.com" for u in result["items"])
        assert any(u["username"] == "bob@example.com" for u in result["items"])

        payload = _last_payload(session)
        assert payload["cmd"] == "getuserdata"
        assert payload["cid"] == "12345"
        assert payload["provhash"] == "test-provhash"

    def test_max_results_caps_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "OK",
                        "Users": {
                            str(i): {"username": f"u{i}@x.com"} for i in range(5)
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_users", {"max_results": 2}, CREDS)

        assert result["total"] == 2
        assert result["total_available"] == 5
        assert result["truncated"] is True

    def test_filter_by_username(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "OK",
                        "Users": {
                            "101": {
                                "username": "alice@example.com",
                                "fullname": "Alice",
                            },
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute("lastpass.get_users", {"username": "alice@example.com"}, CREDS)

        payload = _last_payload(session)
        assert payload["data"]["username"] == "alice@example.com"


class TestAddUser:
    def test_provisions_user(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.add_user",
            {
                "username": "new@example.com",
                "fullname": "New User",
            },
            CREDS,
        )

        assert result["provisioned"] is True
        assert result["username"] == "new@example.com"
        payload = _last_payload(session)
        assert payload["cmd"] == "batchadd"
        assert payload["data"][0]["username"] == "new@example.com"

    def test_missing_username_raises(self):
        adapter = LastPassAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.add_user", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDeleteUser:
    def test_deletes_user(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.delete_user",
            {"username": "old@example.com", "action": 1},
            CREDS,
        )

        assert result["deleted"] is True
        assert result["action"] == 1

    def test_missing_username_raises(self):
        adapter = LastPassAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.delete_user", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetGroups:
    def test_returns_groups(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total": 1,
                        "count": 1,
                        "Users": {"101": {"username": "alice@example.com"}},
                        "Groups": {
                            "Engineering": ["alice@example.com"],
                            "Sales": [],
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_groups", {}, CREDS)

        payload = _last_payload(session)
        assert payload["cmd"] == "getuserdata"
        assert "data" not in payload
        assert result["total"] == 2
        assert result["items"] == [
            {
                "group_id": "Engineering",
                "name": "Engineering",
                "user_count": 1,
                "users": ["alice@example.com"],
            },
            {"group_id": "Sales", "name": "Sales", "user_count": 0, "users": []},
        ]

    def test_no_groups(self):
        session = fake_session([FakeResponse(200, json_body={"Users": {}})])
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_groups", {}, CREDS)

        assert result["items"] == []


class TestGroupMembership:
    def test_add_user_to_group(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.add_user_to_group",
            {
                "username": "alice@example.com",
                "group": "Engineering",
            },
            CREDS,
        )

        assert result["added"] is True
        payload = _last_payload(session)
        assert payload["cmd"] == "batchchangegrp"
        assert payload["data"][0]["add"] == ["Engineering"]

    def test_remove_user_from_group(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.remove_user_from_group",
            {
                "username": "alice@example.com",
                "group": "Engineering",
            },
            CREDS,
        )

        assert result["removed"] is True
        payload = _last_payload(session)
        assert payload["cmd"] == "batchchangegrp"
        assert payload["data"] == [
            {"username": "alice@example.com", "del": ["Engineering"]}
        ]

    def test_add_missing_params_raises(self):
        adapter = LastPassAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "lastpass.add_user_to_group",
                {"username": "a@b.com"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestResetPassword:
    def test_resets_password(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.reset_password",
            {"username": "alice@example.com"},
            CREDS,
        )

        assert result["reset"] is True
        payload = _last_payload(session)
        assert payload["cmd"] == "resetpassword"


class TestDisableMfa:
    def test_disables_mfa(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.disable_mfa",
            {"username": "alice@example.com"},
            CREDS,
        )

        assert result["mfa_disabled"] is True


class TestGetActivity:
    def test_returns_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "OK",
                        "data": {
                            "1": {
                                "Time": "2026-03-28 10:00:00",
                                "Username": "alice@example.com",
                                "IP_Address": "192.168.1.1",
                                "Action": "Login",
                                "Data": "",
                            },
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_activity", {}, CREDS)

        assert result["total"] == 1
        assert result["items"][0]["action"] == "Login"

    def test_date_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": "OK", "data": {}})]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "lastpass.get_activity",
            {"from_date": "2026-03-01", "to_date": "2026-03-28"},
            CREDS,
        )

        payload = _last_payload(session)
        assert payload["data"]["from"] == "2026-03-01"
        assert payload["data"]["to"] == "2026-03-28"


class TestGetSharedFolders:
    def test_returns_folders(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "OK",
                        "SharedFolders": {
                            "1": {
                                "sharedfoldername": "Team Passwords",
                                "score": 85,
                                "users": [{"username": "alice@example.com"}],
                            },
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_shared_folders", {}, CREDS)

        assert result["total"] == 1
        assert result["items"][0]["name"] == "Team Passwords"


class TestPaginationAndFilters:
    def test_get_users_page_params(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total": 3,
                        "count": 1,
                        "Users": {"101": {"username": "a@example.com"}},
                        "Groups": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.get_users", {"page_size": 1, "page_index": 2}, CREDS
        )

        payload = _last_payload(session)
        assert payload["data"] == {"pagesize": 1, "pageindex": 2}
        assert result["upstream_total"] == 3
        assert result["items"][0]["username"] == "a@example.com"

    def test_add_user_attribs(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        adapter.execute(
            "lastpass.add_user",
            {"username": "n@example.com", "attribs": {"Department": "Finance"}},
            CREDS,
        )

        payload = _last_payload(session)
        assert payload["data"][0]["attribs"] == {"Department": "Finance"}

    def test_activity_search_and_next(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "OK",
                        "next": "1437126711000000",
                        "data": {
                            "Event1": {
                                "Time": "2015-07-17 09:51:51",
                                "Username": "j.user@example.com",
                                "IP_Address": "10.16.21.21",
                                "Action": "Failed Login Attempt",
                                "Data": "",
                            }
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_activity", {"search": "login"}, CREDS)

        payload = _last_payload(session)
        assert payload["cmd"] == "reporting"
        assert payload["data"]["search"] == "login"
        assert result["next"] == "1437126711000000"
        assert result["next_to_date"] == "2015-07-17 09:51:51"
        assert result["items"][0]["event_id"] == "Event1"

    @pytest.mark.parametrize(
        "next_value,expected",
        [
            (1437126711, "2015-07-17 09:51:51"),
            ("1437126711000", "2015-07-17 09:51:51"),
            (None, None),
            ("", None),
        ],
    )
    def test_activity_next_to_date(self, next_value, expected):
        body = {"status": "OK", "data": {}}
        if next_value is not None:
            body["next"] = next_value
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_activity", {}, CREDS)

        assert result["next_to_date"] == expected

    def test_activity_next_page_sends_to_bound(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": "OK", "data": {}})]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "lastpass.get_activity",
            {"from_date": "2015-07-17 09:45:00", "to_date": "2015-07-17 09:51:51"},
            CREDS,
        )

        payload = _last_payload(session)
        assert payload["data"] == {
            "from": "2015-07-17 09:45:00",
            "to": "2015-07-17 09:51:51",
        }

    def test_page_index_without_page_size_raises(self):
        session = fake_session([])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.get_users", {"page_index": 3}, CREDS)

        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_shared_folders_top_level_map(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "101": {
                            "sharedfoldername": "ThisSFName",
                            "score": 99,
                            "users": [{"username": "joe@example.com"}],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_shared_folders", {}, CREDS)

        payload = _last_payload(session)
        assert payload["cmd"] == "getsfdata"
        assert payload["data"] == "all"
        assert result["items"] == [
            {
                "folder_id": "101",
                "name": "ThisSFName",
                "score": 99,
                "users": [{"username": "joe@example.com"}],
            }
        ]


class TestGetDetailedSharedFolders:
    BODY = {
        "101": {
            "sharedfoldername": "ThisSFName",
            "score": 99,
            "users": [
                {
                    "username": "joe@example.com",
                    "readonly": True,
                    "give": False,
                    "can_administer": True,
                    "sites": ["aaa.com", "bbb.com"],
                }
            ],
        }
    }

    def test_returns_folders_with_permissions(self):
        session = fake_session([FakeResponse(200, json_body=self.BODY)])
        adapter = _adapter_with(session)

        result = adapter.execute("lastpass.get_detailed_shared_folders", {}, CREDS)

        payload = _last_payload(session)
        assert payload["cmd"] == "getdetailedsfdata"
        assert payload["data"] == "all"
        folder = result["items"][0]
        assert folder["folder_id"] == "101"
        assert folder["name"] == "ThisSFName"
        assert folder["users"] == [
            {
                "username": "joe@example.com",
                "readonly": True,
                "can_share": False,
                "can_administer": True,
                "sites": ["aaa.com", "bbb.com"],
            }
        ]

    def test_page_params(self):
        session = fake_session([FakeResponse(200, json_body=self.BODY)])
        adapter = _adapter_with(session)

        adapter.execute(
            "lastpass.get_detailed_shared_folders",
            {"page_size": 50, "page_index": 1},
            CREDS,
        )

        payload = _last_payload(session)
        assert payload["data"] == {"data": "all", "pagesize": 50, "pageindex": 1}


class TestUserLifecycle:
    @pytest.mark.parametrize(
        "capability,cmd,flag",
        [
            ("lastpass.reinvite_user", "reinviteuser", "reinvited"),
            (
                "lastpass.require_password_change",
                "requiremasterpasswordchange",
                "password_change_required",
            ),
            (
                "lastpass.destroy_user_sessions",
                "destroyusersessions",
                "sessions_destroyed",
            ),
        ],
    )
    def test_single_user_commands(self, capability, cmd, flag):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(capability, {"username": "alice@example.com"}, CREDS)

        payload = _last_payload(session)
        assert payload["cmd"] == cmd
        assert payload["data"] == {"username": "alice@example.com"}
        assert result == {flag: True, "username": "alice@example.com"}

    @pytest.mark.parametrize(
        "capability,cmd,flag",
        [
            ("lastpass.disable_user", "disableuser", "disabled"),
            ("lastpass.enable_user", "enableuser", "enabled"),
        ],
    )
    def test_enable_disable_send_username_list(self, capability, cmd, flag):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(capability, {"username": "alice@example.com"}, CREDS)

        payload = _last_payload(session)
        assert payload["cmd"] == cmd
        assert payload["data"] == ["alice@example.com"]
        assert result == {flag: True, "username": "alice@example.com"}

    @pytest.mark.parametrize(
        "capability",
        [
            "lastpass.update_user",
            "lastpass.reinvite_user",
            "lastpass.disable_user",
            "lastpass.enable_user",
            "lastpass.update_user_email",
            "lastpass.require_password_change",
            "lastpass.destroy_user_sessions",
        ],
    )
    def test_missing_username_raises(self, capability):
        adapter = LastPassAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_user(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.update_user",
            {
                "username": "alice@example.com",
                "fullname": "Alice Jones",
                "attribs": {"Department": "Sales"},
            },
            CREDS,
        )

        payload = _last_payload(session)
        assert payload["cmd"] == "updateuser"
        assert payload["data"] == {
            "username": "alice@example.com",
            "fullname": "Alice Jones",
            "attribs": {"Department": "Sales"},
        }
        assert result == {"updated": True, "username": "alice@example.com"}

    def test_update_user_without_changes_raises(self):
        adapter = LastPassAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "lastpass.update_user", {"username": "alice@example.com"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_user_email(self):
        session = fake_session([FakeResponse(200, json_body={"status": "OK"})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "lastpass.update_user_email",
            {"username": "alice@example.com", "new_email": "alice@new.example.com"},
            CREDS,
        )

        payload = _last_payload(session)
        assert payload["cmd"] == "updateemail"
        assert payload["data"] == {
            "oldemail": "alice@example.com",
            "newemail": "alice@new.example.com",
        }
        assert result["new_email"] == "alice@new.example.com"

    def test_update_user_email_missing_new_email_raises(self):
        adapter = LastPassAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "lastpass.update_user_email", {"username": "alice@example.com"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_fail_status_maps_to_upstream_error(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"status": "FAIL", "error": ["User not found"]}
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "lastpass.disable_user", {"username": "ghost@example.com"}, CREDS
            )
        assert exc.value.code == UPSTREAM_ERROR


class TestErrorHandling:
    def test_401_raises_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.get_users", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_429_retries_then_raises(self):
        session = fake_session(
            [
                FakeResponse(429, json_body={}),
                FakeResponse(429, json_body={}),
                FakeResponse(429, json_body={}),
                FakeResponse(429, json_body={}),
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.get_users", {}, CREDS)
        # HTTPClient retries 429 then raises RATE_LIMITED
        from constellation_connector import RATE_LIMITED

        assert exc.value.code == RATE_LIMITED

    def test_500_raises_upstream(self):
        session = fake_session(
            [
                FakeResponse(500, json_body={}),
                FakeResponse(500, json_body={}),
                FakeResponse(500, json_body={}),
                FakeResponse(500, json_body={}),
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.get_users", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    def test_api_fail_status(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"status": "FAIL", "error": ["Invalid command"]},
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.get_users", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    def test_auth_error_in_body(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "FAIL",
                        "error": ["Authorization failed: invalid hash"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.get_users", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_missing_credentials(self):
        adapter = LastPassAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.get_users", {}, {"access_token": ""})
        assert exc.value.code == INVALID_TOKEN

    def test_unknown_capability(self):
        adapter = LastPassAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("lastpass.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_requests_one_user_row(self):
        session = fake_session([FakeResponse(200, json_body={"Users": {}})])
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "lastpass.get_users"
        assert session.request.call_count == 1
        assert session.request.call_args.args == ("POST", API_URL)
        assert _last_payload(session) == {
            "cid": "12345",
            "provhash": "test-provhash",
            "cmd": "getuserdata",
            "data": {"pagesize": 1, "pageindex": 0},
        }

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_bad_hash_in_body_is_invalid_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"status": "FAIL", "error": ["Authorization Error"]},
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "lastpass.get_users"
        )
        assert not cap.get("destructive", False)
