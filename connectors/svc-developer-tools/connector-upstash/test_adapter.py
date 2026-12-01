"""Tests for the Upstash adapter."""

import base64

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, UpstashAdapter


def _adapter_with(session) -> UpstashAdapter:
    adapter = UpstashAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"email": "user@example.com", "api_key": "upstash-mgmt-key-1234567890"}


def _last_call_kwargs(session) -> dict:
    return session.request.call_args.kwargs


def _last_call_args(session) -> tuple:
    return session.request.call_args.args


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_sets_basic_auth_header(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("upstash.list_teams", {}, _credentials())
        headers = _last_call_kwargs(session)["headers"]
        expected = base64.b64encode(
            b"user@example.com:upstash-mgmt-key-1234567890"
        ).decode("ascii")
        assert headers["Authorization"] == f"Basic {expected}"

    def test_missing_email_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("upstash.list_teams", {}, {"api_key": "x"})
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_key_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("upstash.list_teams", {}, {"email": "u@example.com"})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("upstash.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_body_shape_unauthorized_maps_invalid_token(self):
        session = fake_session([FakeResponse(200, json_body={"error": "Unauthorized"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("upstash.list_teams", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_body_shape_other_error_maps_upstream(self):
        session = fake_session(
            [FakeResponse(200, json_body={"error": "region not available"})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("upstash.list_teams", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_http_401_maps_invalid_token(self):
        session = fake_session([FakeResponse(401, text="nope")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("upstash.list_teams", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


# ---- redis databases ------------------------------------------------------


class TestDatabases:
    def test_list_scrubs_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "database_id": "abc",
                            "database_name": "cache",
                            "password": "SECRET",
                            "rest_token": "REST",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("upstash.list_databases", {}, _credentials())
        db = out["databases"][0]
        assert db["database_id"] == "abc"
        assert "password" not in db
        assert "rest_token" not in db

    def test_get_database_requires_id(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("upstash.get_database", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_database_scrubs_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "database_id": "abc",
                        "password": "SECRET",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "upstash.get_database", {"database_id": "abc"}, _credentials()
        )
        assert "password" not in out["database"]

    def test_create_database_posts_required_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "database_id": "new",
                        "password": "REVEALED",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "upstash.create_database",
            {
                "name": "cache",
                "platform": "aws",
                "primary_region": "us-east-1",
                "read_regions": ["us-west-1"],
            },
            _credentials(),
        )
        assert _last_call_args(session)[0] == "POST"
        assert _last_call_args(session)[1] == f"{API_BASE}/redis/database"
        assert _last_call_kwargs(session)["json"] == {
            "database_name": "cache",
            "platform": "aws",
            "primary_region": "us-east-1",
            "read_regions": ["us-west-1"],
        }
        # Password is preserved on create (one-shot reveal).
        assert out["database"]["password"] == "REVEALED"

    @pytest.mark.parametrize("missing", ["platform", "primary_region"])
    def test_create_database_requires_platform_and_region(self, missing):
        params = {"name": "g", "platform": "aws", "primary_region": "us-east-1"}
        del params[missing]
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("upstash.create_database", params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_database_requires_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.create_database",
                {"platform": "aws", "primary_region": "us-east-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_database_happy_path(self):
        session = fake_session([FakeResponse(200, json_body=None)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "upstash.delete_database",
            {"database_id": "abc"},
            _credentials(),
        )
        assert out == {"deleted": True, "database_id": "abc"}
        assert _last_call_args(session)[0] == "DELETE"

    def test_reset_password_reveals_new_password(self):
        session = fake_session(
            [FakeResponse(200, json_body={"database_id": "abc", "password": "NEW"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "upstash.reset_database_password",
            {"database_id": "abc"},
            _credentials(),
        )
        assert out["database"]["password"] == "NEW"

    def test_rename_database_requires_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.rename_database",
                {"database_id": "abc"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_move_to_team_requires_both_ids(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.move_to_team", {"database_id": "abc"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


# ---- vector ---------------------------------------------------------------


class TestVector:
    def test_list_scrubs_tokens(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "v1",
                            "name": "idx",
                            "token": "SECRET",
                            "read_only_token": "RO",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("upstash.list_vector_indexes", {}, _credentials())
        assert "token" not in out["indexes"][0]
        assert "read_only_token" not in out["indexes"][0]

    def test_create_reveals_tokens(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "v1",
                        "token": "REVEALED",
                        "endpoint": "https://x",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "upstash.create_vector_index",
            {
                "name": "idx",
                "region": "us-east-1",
                "similarity_function": "COSINE",
                "dimension_count": 384,
            },
            _credentials(),
        )
        assert out["index"]["token"] == "REVEALED"
        assert out["index"]["endpoint"] == "https://x"

    def test_create_requires_dimension(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.create_vector_index",
                {
                    "name": "x",
                    "region": "us-east-1",
                    "similarity_function": "COSINE",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- account --------------------------------------------------------------


class TestAccount:
    def test_list_teams(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"team_id": "t", "team_name": "Eng"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("upstash.list_teams", {}, _credentials())
        assert out["teams"][0]["team_id"] == "t"


# ---- verify ---------------------------------------------------------------


class TestVerify:
    def test_verify_valid_token(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"team_id": "t", "team_name": "Eng"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is True
        assert out["error_code"] == ""
        assert out["upstream_error"] == ""
        assert out["verified_capability_id"] == "upstash.list_teams"
        assert _last_call_args(session)[0] == "GET"
        assert _last_call_args(session)[1] == f"{API_BASE}/teams"
        assert session.request.call_count == 1

    def test_verify_invalid_token(self):
        session = fake_session([FakeResponse(401, text="nope")])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert out["verified_capability_id"] == "upstash.list_teams"
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "upstash.list_teams"
        )
        assert not cap.get("destructive")

    def test_removed_capabilities_are_unknown(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        for capability in (
            "upstash.get_account",
            "upstash.list_kafka_clusters",
            "upstash.list_qstash_schedules",
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(capability, {}, _credentials())
            assert "unknown capability" in exc.value.message


# ---- expanded management API coverage --------------------------------------

_CALLS = [
    # (capability, params, response body, method, path, json body, query, expected output)
    (
        "upstash.enable_tls",
        {"database_id": "db1"},
        {"database_id": "db1", "tls": True, "password": "SECRET"},
        "POST",
        "/redis/enable-tls/db1",
        None,
        None,
        {"database": {"database_id": "db1", "tls": True}},
    ),
    (
        "upstash.enable_auto_upgrade",
        {"database_id": "db1"},
        "OK",
        "POST",
        "/redis/enable-autoupgrade/db1",
        None,
        None,
        {"auto_upgrade": True, "database_id": "db1"},
    ),
    (
        "upstash.disable_auto_upgrade",
        {"database_id": "db1"},
        "OK",
        "POST",
        "/redis/disable-autoupgrade/db1",
        None,
        None,
        {"auto_upgrade": False, "database_id": "db1"},
    ),
    (
        "upstash.change_database_plan",
        {"database_id": "db1", "plan_name": "fixed_1gb", "auto_upgrade": True},
        "OK",
        "POST",
        "/redis/db1/change-plan",
        {"plan_name": "fixed_1gb", "auto_upgrade": True, "database_id": "db1"},
        None,
        {"updated": True, "database_id": "db1", "plan_name": "fixed_1gb"},
    ),
    (
        "upstash.update_database_budget",
        {"database_id": "db1", "budget": 50},
        "OK",
        "PATCH",
        "/redis/update-budget/db1",
        {"budget": 50},
        None,
        {"updated": True, "database_id": "db1", "budget": 50},
    ),
    (
        "upstash.update_database_regions",
        {"database_id": "db1", "read_regions": ["eu-west-1"]},
        "OK",
        "POST",
        "/redis/update-regions/db1",
        {"read_regions": ["eu-west-1"]},
        None,
        {"updated": True, "database_id": "db1", "read_regions": ["eu-west-1"]},
    ),
    (
        "upstash.get_database_stats",
        {"database_id": "db1", "period": "7d"},
        {"throughput": []},
        "GET",
        "/redis/stats/db1",
        None,
        {"period": "7d"},
        {"stats": {"throughput": []}},
    ),
    (
        "upstash.get_database_traffic",
        {"database_id": "db1", "period": "1d"},
        {"routes": []},
        "GET",
        "/redis/traffic/db1",
        None,
        {"period": "1d"},
        {"traffic": {"routes": []}},
    ),
    (
        "upstash.get_database_insights",
        {"database_id": "db1", "period": "3h", "by": "region"},
        {"metrics": {}},
        "GET",
        "/redis/insights/db1",
        None,
        {"period": "3h", "by": "region"},
        {"insights": {"metrics": {}}},
    ),
    (
        "upstash.list_database_backups",
        {"database_id": "db1"},
        [{"backup_id": "b1", "name": "nightly"}],
        "GET",
        "/redis/list-backup/db1",
        None,
        None,
        {"backups": [{"backup_id": "b1", "name": "nightly"}]},
    ),
    (
        "upstash.create_database_backup",
        {"database_id": "db1", "name": "pre-migration"},
        "OK",
        "POST",
        "/redis/create-backup/db1",
        {"name": "pre-migration"},
        None,
        {"created": True, "database_id": "db1", "name": "pre-migration"},
    ),
    (
        "upstash.delete_database_backup",
        {"database_id": "db1", "backup_id": "b1"},
        "OK",
        "DELETE",
        "/redis/delete-backup/db1/b1",
        None,
        None,
        {"deleted": True, "database_id": "db1", "backup_id": "b1"},
    ),
    (
        "upstash.restore_database_backup",
        {"database_id": "db1", "backup_id": "b1"},
        "OK",
        "POST",
        "/redis/restore-backup/db1",
        {"backup_id": "b1"},
        None,
        {"restored": True, "database_id": "db1", "backup_id": "b1"},
    ),
    (
        "upstash.enable_daily_backup",
        {"database_id": "db1"},
        "OK",
        "PATCH",
        "/redis/enable-dailybackup/db1",
        None,
        None,
        {"daily_backup": True, "database_id": "db1"},
    ),
    (
        "upstash.disable_daily_backup",
        {"database_id": "db1"},
        "OK",
        "PATCH",
        "/redis/disable-dailybackup/db1",
        None,
        None,
        {"daily_backup": False, "database_id": "db1"},
    ),
    (
        "upstash.analyze_database_backup",
        {"database_id": "db1", "backup_id": "b1"},
        {"analysis_state": "pending"},
        "POST",
        "/redis/backup-analysis/db1/b1",
        None,
        None,
        {"analysis": {"analysis_state": "pending"}},
    ),
    (
        "upstash.get_database_backup_analysis",
        {"database_id": "db1", "backup_id": "b1"},
        {"analysis_state": "completed", "report": {"keys": 10}},
        "GET",
        "/redis/backup-analysis/db1/b1",
        None,
        None,
        {"analysis": {"analysis_state": "completed", "report": {"keys": 10}}},
    ),
    (
        "upstash.create_team",
        {"team_name": "Eng"},
        {"team_id": "t1", "team_name": "Eng"},
        "POST",
        "/team",
        {"team_name": "Eng", "copy_cc": False},
        None,
        {"team": {"team_id": "t1", "team_name": "Eng"}},
    ),
    (
        "upstash.delete_team",
        {"team_id": "t1"},
        "OK",
        "DELETE",
        "/team/t1",
        None,
        None,
        {"deleted": True, "team_id": "t1"},
    ),
    (
        "upstash.list_team_members",
        {"team_id": "t1"},
        [{"member_email": "a@example.com", "member_role": "owner"}],
        "GET",
        "/teams/t1",
        None,
        None,
        {"members": [{"member_email": "a@example.com", "member_role": "owner"}]},
    ),
    (
        "upstash.add_team_member",
        {"team_id": "t1", "member_email": "b@example.com", "member_role": "dev"},
        {"team_id": "t1", "member_email": "b@example.com", "member_role": "dev"},
        "POST",
        "/teams/member",
        {"team_id": "t1", "member_email": "b@example.com", "member_role": "dev"},
        None,
        {
            "member": {
                "team_id": "t1",
                "member_email": "b@example.com",
                "member_role": "dev",
            }
        },
    ),
    (
        "upstash.remove_team_member",
        {"team_id": "t1", "member_email": "b@example.com"},
        "OK",
        "DELETE",
        "/teams/member",
        {"team_id": "t1", "member_email": "b@example.com"},
        None,
        {"removed": True, "team_id": "t1", "member_email": "b@example.com"},
    ),
    (
        "upstash.list_audit_logs",
        {},
        [{"log_id": "l1", "action": "create_database"}],
        "GET",
        "/auditlogs",
        None,
        None,
        {"audit_logs": [{"log_id": "l1", "action": "create_database"}]},
    ),
    (
        "upstash.rename_vector_index",
        {"index_id": "v1", "name": "docs"},
        "OK",
        "POST",
        "/vector/index/v1/rename",
        {"name": "docs"},
        None,
        {"renamed": True, "index_id": "v1", "name": "docs"},
    ),
    (
        "upstash.reset_vector_index_password",
        {"index_id": "v1"},
        "OK",
        "POST",
        "/vector/index/v1/reset-password",
        None,
        None,
        {"reset": True, "index_id": "v1"},
    ),
    (
        "upstash.set_vector_index_plan",
        {"index_id": "v1", "target_plan": "fixed"},
        "OK",
        "POST",
        "/vector/index/v1/setplan",
        {"target_plan": "fixed"},
        None,
        {"updated": True, "index_id": "v1", "target_plan": "fixed"},
    ),
    (
        "upstash.transfer_vector_index",
        {"index_id": "v1", "team_id": "t1"},
        "OK",
        "POST",
        "/vector/index/v1/transfer",
        {"target_account": "t1"},
        None,
        {"transferred": True, "index_id": "v1", "team_id": "t1"},
    ),
    (
        "upstash.get_vector_stats",
        {},
        {"storage": 10},
        "GET",
        "/vector/index/stats",
        None,
        None,
        {"stats": {"storage": 10}},
    ),
    (
        "upstash.get_vector_index_stats",
        {"index_id": "v1", "period": "1d"},
        {"vector_count": 5},
        "GET",
        "/vector/index/v1/stats",
        None,
        {"period": "1d"},
        {"stats": {"vector_count": 5}},
    ),
    (
        "upstash.list_search_indexes",
        {},
        [{"id": "s1", "name": "docs", "token": "SECRET", "read_only_token": "RO"}],
        "GET",
        "/search",
        None,
        None,
        {"indexes": [{"id": "s1", "name": "docs"}]},
    ),
    (
        "upstash.get_search_index",
        {"index_id": "s1"},
        {"id": "s1", "token": "SECRET", "read_only_token": "RO", "region": "eu-west-1"},
        "GET",
        "/search/s1",
        None,
        None,
        {"index": {"id": "s1", "region": "eu-west-1"}},
    ),
    (
        "upstash.create_search_index",
        {"name": "docs", "region": "us-central1", "type": "payg"},
        {"id": "s1", "token": "REVEALED"},
        "POST",
        "/search",
        {"name": "docs", "region": "us-central1", "type": "payg"},
        None,
        {"index": {"id": "s1", "token": "REVEALED"}},
    ),
    (
        "upstash.delete_search_index",
        {"index_id": "s1"},
        "OK",
        "DELETE",
        "/search/s1",
        None,
        None,
        {"deleted": True, "index_id": "s1"},
    ),
    (
        "upstash.rename_search_index",
        {"index_id": "s1", "name": "kb"},
        "OK",
        "POST",
        "/search/s1/rename",
        {"name": "kb"},
        None,
        {"renamed": True, "index_id": "s1", "name": "kb"},
    ),
    (
        "upstash.reset_search_index_password",
        {"index_id": "s1"},
        "OK",
        "POST",
        "/search/s1/reset-password",
        None,
        None,
        {"reset": True, "index_id": "s1"},
    ),
    (
        "upstash.transfer_search_index",
        {"index_id": "s1", "team_id": "t1"},
        "OK",
        "POST",
        "/search/s1/transfer",
        {"target_account": "t1"},
        None,
        {"transferred": True, "index_id": "s1", "team_id": "t1"},
    ),
    (
        "upstash.get_search_stats",
        {},
        {"billing": 1},
        "GET",
        "/search/stats",
        None,
        None,
        {"stats": {"billing": 1}},
    ),
    (
        "upstash.get_search_index_stats",
        {"index_id": "s1", "period": "30d"},
        {"days": []},
        "GET",
        "/search/s1/stats",
        None,
        {"period": "30d"},
        {"stats": {"days": []}},
    ),
    (
        "upstash.list_qstash_users",
        {},
        [{"id": "q1", "region": "eu-central-1", "token": "SECRET"}],
        "GET",
        "/qstash/users",
        None,
        None,
        {"qstash_users": [{"id": "q1", "region": "eu-central-1"}]},
    ),
    (
        "upstash.get_qstash_user",
        {"qstash_id": "q1"},
        {
            "id": "q1",
            "token": "SECRET",
            "read_only_token": "RO",
            "max_retries": 3,
        },
        "GET",
        "/qstash/user/q1",
        None,
        None,
        {"qstash_user": {"id": "q1", "max_retries": 3}},
    ),
    (
        "upstash.rotate_qstash_token",
        {"qstash_id": "q1"},
        {"id": "q1", "token": "NEW"},
        "POST",
        "/qstash/rotate-token/q1",
        None,
        None,
        {"qstash_user": {"id": "q1", "token": "NEW"}},
    ),
    (
        "upstash.set_qstash_plan",
        {"qstash_id": "q1", "plan_name": "qstash_fixed_1m"},
        "OK",
        "POST",
        "/qstash/set-plan/q1",
        {"plan_name": "qstash_fixed_1m"},
        None,
        {"updated": True, "qstash_id": "q1", "plan_name": "qstash_fixed_1m"},
    ),
    (
        "upstash.get_qstash_stats",
        {"qstash_id": "q1", "period": "7d"},
        {"total_monthly_billing": 2},
        "GET",
        "/qstash/stats/q1",
        None,
        {"period": "7d"},
        {"stats": {"total_monthly_billing": 2}},
    ),
    (
        "upstash.list_qstash_ipv4",
        {},
        ["1.2.3.4", "5.6.7.8"],
        "GET",
        "/qstash/ipv4",
        None,
        None,
        {"addresses": ["1.2.3.4", "5.6.7.8"]},
    ),
    (
        "upstash.move_qstash_to_team",
        {"qstash_id": "q1", "team_id": "t1"},
        "OK",
        "POST",
        "/qstash/move-to-team",
        {"qstash_id": "q1", "target_team_id": "t1"},
        None,
        {"moved": True, "qstash_id": "q1", "team_id": "t1"},
    ),
    (
        "upstash.update_qstash_budget",
        {"qstash_id": "q1", "budget": 100},
        "OK",
        "PATCH",
        "/qstash/update-budget/q1",
        {"budget": 100},
        None,
        {"updated": True, "qstash_id": "q1", "budget": 100},
    ),
    (
        "upstash.enable_qstash_prod_pack",
        {"qstash_id": "q1"},
        "OK",
        "POST",
        "/qstash/enable-prodpack/q1",
        None,
        None,
        {"prod_pack_enabled": True, "qstash_id": "q1"},
    ),
    (
        "upstash.disable_qstash_prod_pack",
        {"qstash_id": "q1"},
        "OK",
        "POST",
        "/qstash/disable-prodpack/q1",
        None,
        None,
        {"prod_pack_enabled": False, "qstash_id": "q1"},
    ),
]


class TestExpandedCoverage:
    @pytest.mark.parametrize(
        "capability,params,body,method,path,json_body,query,expected",
        _CALLS,
        ids=[c[0] for c in _CALLS],
    )
    def test_request_and_shaping(
        self, capability, params, body, method, path, json_body, query, expected
    ):
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(capability, params, _credentials())
        args = _last_call_args(session)
        kwargs = _last_call_kwargs(session)
        assert args[0] == method
        assert args[1] == f"{API_BASE}{path}"
        assert kwargs.get("json") == json_body
        assert kwargs.get("params") == query
        assert out == expected

    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            session = fake_session([FakeResponse(200, json_body={})])
            adapter = _adapter_with(session)
            try:
                adapter.execute(cap["capability_id"], {}, _credentials())
            except ExecutionError as e:
                assert "unknown capability" not in e.message

    def test_path_segment_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "upstash.list_database_backups",
            {"database_id": "../teams?x=1"},
            _credentials(),
        )
        assert _last_call_args(session)[1] == (
            f"{API_BASE}/redis/list-backup/..%2Fteams%3Fx%3D1"
        )

    @pytest.mark.parametrize(
        "capability,params,path",
        [
            (
                "upstash.delete_database",
                {"database_id": "../../team/t1"},
                "/redis/database/..%2F..%2Fteam%2Ft1",
            ),
            (
                "upstash.delete_vector_index",
                {"index_id": "v1?x=1#y"},
                "/vector/index/v1%3Fx%3D1%23y",
            ),
            (
                "upstash.reset_database_password",
                {"database_id": "a/b"},
                "/redis/reset-password/a%2Fb",
            ),
        ],
    )
    def test_destructive_path_segments_are_escaped(self, capability, params, path):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(capability, params, _credentials())
        assert _last_call_args(session)[1] == f"{API_BASE}{path}"

    @pytest.mark.parametrize("budget", [1, 19, 10001, -1])
    def test_qstash_budget_out_of_range_rejected(self, budget):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.update_qstash_budget",
                {"qstash_id": "q1", "budget": budget},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("budget", [0, 20, 10000])
    def test_qstash_budget_boundaries_accepted(self, budget):
        session = fake_session([FakeResponse(200, json_body="OK")])
        adapter = _adapter_with(session)
        adapter.execute(
            "upstash.update_qstash_budget",
            {"qstash_id": "q1", "budget": budget},
            _credentials(),
        )
        assert _last_call_kwargs(session)["json"] == {"budget": budget}

    def test_delete_database_dot_segment_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.delete_database", {"database_id": "."}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_dot_segment_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.delete_search_index", {"index_id": ".."}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_restore_backup_requires_backup_id(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.restore_database_backup",
                {"database_id": "db1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_regions_requires_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.update_database_regions",
                {"database_id": "db1", "read_regions": "eu-west-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_team_member_requires_role(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.add_team_member",
                {"team_id": "t1", "member_email": "b@example.com"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_body_shape_error_on_new_endpoint(self):
        session = fake_session(
            [FakeResponse(200, json_body={"error": "database not found"})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "upstash.enable_daily_backup", {"database_id": "x"}, _credentials()
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_create_database_sends_database_name_and_plan(self):
        session = fake_session([FakeResponse(200, json_body={"database_id": "n"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "upstash.create_database",
            {
                "name": "cache",
                "platform": "aws",
                "primary_region": "us-east-1",
                "plan": "payg",
                "budget": 30,
            },
            _credentials(),
        )
        body = _last_call_kwargs(session)["json"]
        assert body["database_name"] == "cache"
        assert body["platform"] == "aws"
        assert body["plan"] == "payg"
        assert body["budget"] == 30
        assert "name" not in body

    def test_list_vector_indexes_uses_index_path(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("upstash.list_vector_indexes", {}, _credentials())
        assert _last_call_args(session)[1] == f"{API_BASE}/vector/index"

    def test_create_vector_index_passes_index_type(self):
        session = fake_session([FakeResponse(200, json_body={"id": "v"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "upstash.create_vector_index",
            {
                "name": "h",
                "region": "us-east-1",
                "similarity_function": "COSINE",
                "dimension_count": 384,
                "index_type": "HYBRID",
                "sparse_embedding_model": "BM25",
            },
            _credentials(),
        )
        body = _last_call_kwargs(session)["json"]
        assert body["index_type"] == "HYBRID"
        assert body["sparse_embedding_model"] == "BM25"
