"""Tests for the MongoDB Atlas adapter."""

import gzip

import pytest
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, ATLAS_ACCEPT, MongoDBAtlasAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> MongoDBAtlasAdapter:
    adapter = MongoDBAtlasAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE,
        session=bound,
        backoff_base=0,
        backoff_max=0,
        default_headers={
            "Accept": ATLAS_ACCEPT,
            "Content-Type": "application/json",
        },
    )
    return adapter


def _credentials() -> dict:
    return {
        "public_key": "abcdefgh",
        "private_key": "11111111-2222-3333-4444-555555555555",
    }


def _last_call(session):
    return session.request.call_args


def _last_method_url(session):
    args = session.request.call_args.args
    return args[0], args[1]


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_sends_versioned_accept_header(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute("mongodb_atlas.list_organizations", {}, _credentials())
        headers = _last_call(session).kwargs["headers"]
        assert headers["Accept"] == "application/vnd.atlas.2023-01-01+json"

    def test_attaches_digest_auth(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute("mongodb_atlas.list_organizations", {}, _credentials())
        auth = _last_call(session).kwargs["auth"]
        # HTTPDigestAuth stashes the username/password on the instance.
        assert auth.username == "abcdefgh"

    def test_missing_credentials_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mongodb_atlas.list_organizations", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_missing_private_key_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mongodb_atlas.list_organizations", {}, {"public_key": "abcdefgh"}
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mongodb_atlas.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_401_maps_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"detail": "bad key"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mongodb_atlas.list_organizations", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_5xx_maps_upstream_error(self):
        session = fake_session([FakeResponse(500, text="boom") for _ in range(8)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mongodb_atlas.list_organizations", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_204_returns_empty(self):
        session = fake_session(
            [FakeResponse(204, content=b"", headers={"Content-Length": "0"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.delete_cluster",
            {
                "group_id": "g1",
                "cluster_name": "c1",
            },
            _credentials(),
        )
        assert out["deleted"] is True


# ---- organizations / projects ---------------------------------------------


_G = {"group_id": "g1"}
_CL = {"group_id": "g1", "cluster_name": "c1"}
_LEGACY_VERSIONS = [
    ("list_organizations", {}, "2023-01-01"),
    ("list_projects", {}, "2023-01-01"),
    ("get_project", _G, "2023-01-01"),
    ("create_project", {"name": "p", "org_id": "o1"}, "2023-01-01"),
    ("list_clusters", _G, "2024-08-05"),
    ("get_cluster", _CL, "2024-08-05"),
    (
        "create_cluster",
        {**_G, "name": "c1", "cluster_type": "REPLICASET", "replication_specs": []},
        "2024-10-23",
    ),
    ("update_cluster", {**_CL, "patch": {"paused": False}}, "2024-10-23"),
    ("delete_cluster", _CL, "2023-02-01"),
    ("pause_cluster", _CL, "2024-10-23"),
    ("resume_cluster", _CL, "2024-10-23"),
    ("list_database_users", _G, "2023-01-01"),
    (
        "create_database_user",
        {**_G, "username": "u", "database_name": "admin", "roles": []},
        "2023-01-01",
    ),
    (
        "update_database_user",
        {**_G, "username": "u", "database_name": "admin", "patch": {}},
        "2023-01-01",
    ),
    (
        "delete_database_user",
        {**_G, "username": "u", "database_name": "admin"},
        "2023-01-01",
    ),
    ("list_ip_access_list", _G, "2023-01-01"),
    ("add_ip_access_entry", {**_G, "entries": []}, "2023-01-01"),
    ("remove_ip_access_entry", {**_G, "entry_value": "1.2.3.4"}, "2023-01-01"),
    ("list_backups", _CL, "2023-01-01"),
    (
        "take_snapshot",
        {**_CL, "description": "d", "retention_in_days": 1},
        "2023-01-01",
    ),
    (
        "restore_snapshot",
        {**_CL, "delivery_type": "download", "snapshot_id": "s1"},
        "2023-01-01",
    ),
    ("list_alerts", _G, "2023-01-01"),
    ("acknowledge_alert", {**_G, "alert_id": "a1"}, "2024-05-30"),
    (
        "list_search_indexes",
        {**_CL, "database_name": "db", "collection_name": "col"},
        "2024-05-30",
    ),
    (
        "create_search_index",
        {
            **_CL,
            "name": "i",
            "database": "db",
            "collection_name": "col",
            "definition": {},
        },
        "2024-05-30",
    ),
    ("delete_search_index", {**_CL, "index_id": "i1"}, "2024-05-30"),
    ("get_org_invoices", {"org_id": "o1"}, "2023-01-01"),
    ("get_authenticated_user", {}, "2023-01-01"),
]


class TestLegacyVersions:
    @pytest.mark.parametrize(
        "capability,params,version",
        _LEGACY_VERSIONS,
        ids=[r[0] for r in _LEGACY_VERSIONS],
    )
    def test_pins_published_version(self, capability, params, version):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(f"mongodb_atlas.{capability}", params, _credentials())
        accept = _last_call(session).kwargs["headers"]["Accept"]
        assert accept == f"application/vnd.atlas.{version}+json"


class TestOrgsAndProjects:
    def test_list_organizations_passes_paging(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "o1"}], "totalCount": 1})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.list_organizations",
            {"page_num": 2, "items_per_page": 25},
            _credentials(),
        )
        method, url = _last_method_url(session)
        params = _last_call(session).kwargs["params"]
        assert method == "GET"
        assert url.endswith("/orgs")
        assert params == {"pageNum": 2, "itemsPerPage": 25}
        assert out["results"][0]["id"] == "o1"
        assert out["totalCount"] == 1

    def test_list_projects_hits_groups(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "g1", "name": "P1"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute("mongodb_atlas.list_projects", {}, _credentials())
        _, url = _last_method_url(session)
        assert url.endswith("/groups")

    def test_get_project_requires_group_id(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mongodb_atlas.get_project", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_project_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "g1", "name": "P1"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.get_project", {"group_id": "g1"}, _credentials()
        )
        _, url = _last_method_url(session)
        assert url.endswith("/groups/g1")
        assert out["project"]["id"] == "g1"

    def test_create_project_camel_cases_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "g2", "name": "New"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.create_project",
            {
                "name": "New",
                "org_id": "o1",
                "with_default_alerts_settings": False,
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body == {
            "name": "New",
            "orgId": "o1",
            "withDefaultAlertsSettings": False,
        }


# ---- clusters -------------------------------------------------------------


class TestClusters:
    def test_list_clusters_drops_connection_strings(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {
                                "name": "c1",
                                "connectionStrings": {
                                    "standardSrv": "mongodb+srv://user:pw@host"
                                },
                            }
                        ],
                        "totalCount": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.list_clusters", {"group_id": "g1"}, _credentials()
        )
        assert "connectionStrings" not in out["results"][0]
        assert out["results"][0]["name"] == "c1"

    def test_get_cluster_drops_connection_strings(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "c1",
                        "connectionStrings": {"standard": "mongodb://x"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.get_cluster",
            {"group_id": "g1", "cluster_name": "c1"},
            _credentials(),
        )
        assert "connectionStrings" not in out["cluster"]

    def test_create_cluster_translates_replication_specs(self):
        session = fake_session(
            [FakeResponse(200, json_body={"name": "c1", "stateName": "CREATING"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.create_cluster",
            {
                "group_id": "g1",
                "name": "c1",
                "cluster_type": "REPLICASET",
                "mongo_db_major_version": "7.0",
                "backup_enabled": True,
                "replication_specs": [
                    {
                        "zone_name": "Z1",
                        "region_configs": [
                            {
                                "provider_name": "AWS",
                                "region_name": "US_EAST_1",
                                "priority": 7,
                                "electable_specs": {
                                    "instance_size": "M10",
                                    "node_count": 3,
                                    "disk_size_gb": 10,
                                },
                            }
                        ],
                    }
                ],
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body["name"] == "c1"
        assert body["clusterType"] == "REPLICASET"
        assert body["mongoDBMajorVersion"] == "7.0"
        spec = body["replicationSpecs"][0]
        assert spec["zoneName"] == "Z1"
        rc = spec["regionConfigs"][0]
        assert rc["providerName"] == "AWS"
        assert rc["regionName"] == "US_EAST_1"
        assert rc["priority"] == 7
        assert rc["electableSpecs"] == {
            "instanceSize": "M10",
            "nodeCount": 3,
            "diskSizeGB": 10,
        }

    def test_update_cluster_patch_must_be_object(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mongodb_atlas.update_cluster",
                {
                    "group_id": "g1",
                    "cluster_name": "c1",
                    "patch": "not an object",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_pause_cluster_sends_paused_true(self):
        session = fake_session(
            [FakeResponse(200, json_body={"name": "c1", "paused": True})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.pause_cluster",
            {"group_id": "g1", "cluster_name": "c1"},
            _credentials(),
        )
        method, url = _last_method_url(session)
        assert method == "PATCH"
        assert url.endswith("/groups/g1/clusters/c1")
        assert _last_call(session).kwargs["json"] == {"paused": True}

    def test_resume_cluster_sends_paused_false(self):
        session = fake_session(
            [FakeResponse(200, json_body={"name": "c1", "paused": False})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.resume_cluster",
            {"group_id": "g1", "cluster_name": "c1"},
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == {"paused": False}


# ---- database users -------------------------------------------------------


class TestDatabaseUsers:
    def test_list_drops_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {"username": "u", "password": "leaked", "roles": []}
                        ],
                        "totalCount": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.list_database_users",
            {"group_id": "g1"},
            _credentials(),
        )
        assert "password" not in out["results"][0]

    def test_create_translates_roles_and_drops_password_from_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"username": "u", "password": "echo", "roles": []},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.create_database_user",
            {
                "group_id": "g1",
                "username": "u",
                "database_name": "admin",
                "password": "s3cret",
                "roles": [
                    {
                        "database_name": "myapp",
                        "collection_name": "events",
                        "role_name": "readWrite",
                    }
                ],
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body["username"] == "u"
        assert body["databaseName"] == "admin"
        assert body["password"] == "s3cret"
        assert body["roles"] == [
            {
                "databaseName": "myapp",
                "collectionName": "events",
                "roleName": "readWrite",
            }
        ]
        assert "password" not in out["user"]

    def test_update_uses_database_and_username_in_path(self):
        session = fake_session([FakeResponse(200, json_body={"username": "u"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.update_database_user",
            {
                "group_id": "g1",
                "database_name": "admin",
                "username": "u",
                "patch": {"password": "rotated"},
            },
            _credentials(),
        )
        method, url = _last_method_url(session)
        assert method == "PATCH"
        assert url.endswith("/groups/g1/databaseUsers/admin/u")


# ---- IP access list -------------------------------------------------------


class TestIPAccessList:
    def test_list_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"ipAddress": "1.2.3.4"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.list_ip_access_list",
            {"group_id": "g1"},
            _credentials(),
        )
        _, url = _last_method_url(session)
        assert url.endswith("/groups/g1/accessList")

    def test_add_translates_entries(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"ipAddress": "1.2.3.4"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.add_ip_access_entry",
            {
                "group_id": "g1",
                "entries": [
                    {
                        "ip_address": "1.2.3.4",
                        "comment": "vpn",
                        "delete_after_date": "2026-12-31T00:00:00Z",
                    }
                ],
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body == [
            {
                "ipAddress": "1.2.3.4",
                "comment": "vpn",
                "deleteAfterDate": "2026-12-31T00:00:00Z",
            }
        ]


# ---- backups --------------------------------------------------------------


class TestBackups:
    def test_list_backups_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "s1"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.list_backups",
            {"group_id": "g1", "cluster_name": "c1"},
            _credentials(),
        )
        _, url = _last_method_url(session)
        assert url.endswith("/groups/g1/clusters/c1/backup/snapshots")

    def test_take_snapshot_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "s1", "status": "PENDING"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.take_snapshot",
            {
                "group_id": "g1",
                "cluster_name": "c1",
                "description": "pre-deploy",
                "retention_in_days": 7,
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body == {"description": "pre-deploy", "retentionInDays": 7}

    def test_restore_snapshot_drops_delivery_url(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "r1",
                        "deliveryUrl": "https://atlas/download/secret",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.restore_snapshot",
            {
                "group_id": "g1",
                "cluster_name": "c1",
                "delivery_type": "automated",
                "snapshot_id": "s1",
                "target_cluster_name": "c2",
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body["deliveryType"] == "automated"
        assert body["snapshotId"] == "s1"
        assert body["targetClusterName"] == "c2"
        assert "deliveryUrl" not in out["restore_job"]


# ---- alerts ---------------------------------------------------------------


class TestAlerts:
    def test_list_alerts_status_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "a1"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.list_alerts",
            {"group_id": "g1", "status": "OPEN"},
            _credentials(),
        )
        params = _last_call(session).kwargs["params"]
        assert params == {"status": "OPEN"}

    def test_acknowledge_alert_translates_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "a1", "acknowledgedUntil": "x"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.acknowledge_alert",
            {
                "group_id": "g1",
                "alert_id": "a1",
                "acknowledged_until": "2026-12-31T00:00:00Z",
                "acknowledgement_comment": "rolling deploy",
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body == {
            "acknowledgedUntil": "2026-12-31T00:00:00Z",
            "acknowledgementComment": "rolling deploy",
        }


# ---- atlas search ---------------------------------------------------------


class TestSearchIndexes:
    def test_list_search_indexes_path(self):
        session = fake_session([FakeResponse(200, json_body=[{"indexID": "i1"}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.list_search_indexes",
            {
                "group_id": "g1",
                "cluster_name": "c1",
                "database_name": "myapp",
                "collection_name": "events",
            },
            _credentials(),
        )
        _, url = _last_method_url(session)
        assert url.endswith("/groups/g1/clusters/c1/search/indexes/myapp/events")
        assert out["results"][0]["indexID"] == "i1"

    def test_create_search_index_body(self):
        session = fake_session([FakeResponse(200, json_body={"indexID": "i1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.create_search_index",
            {
                "group_id": "g1",
                "cluster_name": "c1",
                "name": "default",
                "database": "myapp",
                "collection_name": "events",
                "type": "search",
                "definition": {"mappings": {"dynamic": True}},
            },
            _credentials(),
        )
        body = _last_call(session).kwargs["json"]
        assert body == {
            "name": "default",
            "database": "myapp",
            "collectionName": "events",
            "definition": {"mappings": {"dynamic": True}},
            "type": "search",
        }


# ---- invoices / identity --------------------------------------------------


class TestInvoicesAndIdentity:
    def test_get_org_invoices_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "inv1"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.get_org_invoices",
            {"org_id": "o1", "status_names": ["PAID"]},
            _credentials(),
        )
        method, url = _last_method_url(session)
        assert method == "GET"
        assert url.endswith("/orgs/o1/invoices")
        params = _last_call(session).kwargs["params"]
        assert params == {"statusNames": ["PAID"]}

    def test_get_authenticated_user_probes_orgs(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "o1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.get_authenticated_user", {}, _credentials()
        )
        _, url = _last_method_url(session)
        assert url.endswith("/orgs")
        params = _last_call(session).kwargs["params"]
        assert params == {"itemsPerPage": 1, "pageNum": 1}
        assert out["results"][0]["id"] == "o1"


# ---- verify ---------------------------------------------------------------


class TestVerify:
    def test_verify_returns_results(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [{"id": "o1", "name": "Acme"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out == {
            "verified": True,
            "upstream_error": "",
            "verified_capability_id": "mongodb_atlas.list_organizations",
            "error_code": "",
        }
        assert session.request.call_count == 1
        call = _last_call(session)
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/orgs")
        assert call.kwargs["params"] == {"itemsPerPage": 1, "pageNum": 1}

    def test_verify_401_maps_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "mongodb_atlas.list_organizations"
        )
        assert not cap.get("destructive")

    def test_verify_missing_credentials_is_not_verified(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        out = adapter.verify({})
        assert out["verified"] is False
        assert out["error_code"] == UPSTREAM_ERROR
        session.request.assert_not_called()


# ---- capability coverage --------------------------------------------------


class TestCapabilityCoverage:
    def test_every_capability_id_is_dispatched(self):
        from capabilities import CAPABILITIES

        adapter = MongoDBAtlasAdapter()
        ids = {c["capability_id"] for c in CAPABILITIES}
        for cid in ids:
            with pytest.raises(ExecutionError):
                # Empty params either dispatch and raise BAD_REQUEST for missing
                # required params, or for caps with no required params the call
                # would normally hit the network. We bypass that by checking
                # only that the dispatcher does not return "unknown capability".
                try:
                    adapter.execute(cid, {}, {})
                except ExecutionError as e:
                    assert "unknown capability" not in str(e), cid
                    raise

    def test_required_keys_are_declared(self):
        from capabilities import CAPABILITIES

        def missing(schema, path):
            if not isinstance(schema, dict):
                return []
            props = schema.get("properties") or {}
            out = [f"{path}.{r}" for r in schema.get("required", []) if r not in props]
            for name, sub in props.items():
                out += missing(sub, f"{path}.{name}")
            return out + missing(schema.get("items"), f"{path}[]")

        gaps = [
            gap
            for c in CAPABILITIES
            for gap in missing(c["parameter_schema"], c["capability_id"])
        ]
        assert gaps == []


# ---- request routing for the extended surface -----------------------------

_GC = {"group_id": "g1", "cluster_name": "c1"}

# (capability, params, method, path, query, json body, api version)
ROUTES = [
    # organizations
    ("get_organization", {"org_id": "o1"}, "GET", "/orgs/o1", None, None, "2023-01-01"),
    (
        "update_organization",
        {"org_id": "o1", "name": "Acme", "skip_default_alerts_settings": True},
        "PATCH",
        "/orgs/o1",
        None,
        {"name": "Acme", "skipDefaultAlertsSettings": True},
        "2023-01-01",
    ),
    (
        "delete_organization",
        {"org_id": "o1"},
        "DELETE",
        "/orgs/o1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_organization_projects",
        {"org_id": "o1", "name": "prod", "page_num": 2},
        "GET",
        "/orgs/o1/groups",
        {"pageNum": 2, "name": "prod"},
        None,
        "2023-01-01",
    ),
    (
        "get_organization_settings",
        {"org_id": "o1"},
        "GET",
        "/orgs/o1/settings",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_organization_settings",
        {
            "org_id": "o1",
            "multi_factor_auth_required": True,
            "security_contact": "s@x.io",
        },
        "PATCH",
        "/orgs/o1/settings",
        None,
        {"multiFactorAuthRequired": True, "securityContact": "s@x.io"},
        "2023-01-01",
    ),
    # projects
    (
        "update_project",
        {"group_id": "g1", "name": "P2", "tags": [{"key": "env", "value": "prod"}]},
        "PATCH",
        "/groups/g1",
        None,
        {"name": "P2", "tags": [{"key": "env", "value": "prod"}]},
        "2023-01-01",
    ),
    (
        "delete_project",
        {"group_id": "g1"},
        "DELETE",
        "/groups/g1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_project_by_name",
        {"name": "my proj"},
        "GET",
        "/groups/byName/my%20proj",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_project_limits",
        {"group_id": "g1"},
        "GET",
        "/groups/g1/limits",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_project_limit",
        {"group_id": "g1", "limit_name": "atlas.project.deployment.clusters"},
        "GET",
        "/groups/g1/limits/atlas.project.deployment.clusters",
        None,
        None,
        "2023-01-01",
    ),
    (
        "set_project_limit",
        {
            "group_id": "g1",
            "limit_name": "atlas.project.deployment.clusters",
            "value": 40,
        },
        "PATCH",
        "/groups/g1/limits/atlas.project.deployment.clusters",
        None,
        {"value": 40},
        "2023-01-01",
    ),
    (
        "delete_project_limit",
        {"group_id": "g1", "limit_name": "atlas.project.deployment.clusters"},
        "DELETE",
        "/groups/g1/limits/atlas.project.deployment.clusters",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_project_ip_addresses",
        {"group_id": "g1"},
        "GET",
        "/groups/g1/ipAddresses",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_mongodb_versions",
        {"group_id": "g1", "cloud_provider": "AWS", "instance_size": "M10"},
        "GET",
        "/groups/g1/mongoDBVersions",
        {"cloudProvider": "AWS", "instanceSize": "M10"},
        None,
        "2023-01-01",
    ),
    # cloud users
    (
        "list_org_users",
        {"org_id": "o1", "username": "a@x.io", "org_membership_status": "ACTIVE"},
        "GET",
        "/orgs/o1/users",
        {"username": "a@x.io", "orgMembershipStatus": "ACTIVE"},
        None,
        "2025-02-19",
    ),
    (
        "get_org_user",
        {"org_id": "o1", "user_id": "u1"},
        "GET",
        "/orgs/o1/users/u1",
        None,
        None,
        "2025-02-19",
    ),
    (
        "update_org_user",
        {"org_id": "o1", "user_id": "u1", "team_ids": ["t1"]},
        "PATCH",
        "/orgs/o1/users/u1",
        None,
        {"teamIds": ["t1"]},
        "2025-02-19",
    ),
    (
        "remove_org_user",
        {"org_id": "o1", "user_id": "u1"},
        "DELETE",
        "/orgs/o1/users/u1",
        None,
        None,
        "2025-02-19",
    ),
    (
        "add_org_user_role",
        {"org_id": "o1", "user_id": "u1", "org_role": "ORG_READ_ONLY"},
        "POST",
        "/orgs/o1/users/u1:addRole",
        None,
        {"orgRole": "ORG_READ_ONLY"},
        "2025-02-19",
    ),
    (
        "remove_org_user_role",
        {"org_id": "o1", "user_id": "u1", "org_role": "ORG_READ_ONLY"},
        "POST",
        "/orgs/o1/users/u1:removeRole",
        None,
        {"orgRole": "ORG_READ_ONLY"},
        "2025-02-19",
    ),
    (
        "list_project_users",
        {"group_id": "g1", "flatten_teams": True, "include_org_users": False},
        "GET",
        "/groups/g1/users",
        {"flattenTeams": True, "includeOrgUsers": False},
        None,
        "2025-02-19",
    ),
    (
        "get_project_user",
        {"group_id": "g1", "user_id": "u1"},
        "GET",
        "/groups/g1/users/u1",
        None,
        None,
        "2025-02-19",
    ),
    (
        "add_project_user",
        {"group_id": "g1", "username": "a@x.io", "roles": ["GROUP_READ_ONLY"]},
        "POST",
        "/groups/g1/users",
        None,
        {"username": "a@x.io", "roles": ["GROUP_READ_ONLY"]},
        "2025-02-19",
    ),
    (
        "remove_project_user",
        {"group_id": "g1", "user_id": "u1"},
        "DELETE",
        "/groups/g1/users/u1",
        None,
        None,
        "2025-02-19",
    ),
    (
        "add_project_user_role",
        {"group_id": "g1", "user_id": "u1", "group_role": "GROUP_OWNER"},
        "POST",
        "/groups/g1/users/u1:addRole",
        None,
        {"groupRole": "GROUP_OWNER"},
        "2025-02-19",
    ),
    (
        "remove_project_user_role",
        {"group_id": "g1", "user_id": "u1", "group_role": "GROUP_OWNER"},
        "POST",
        "/groups/g1/users/u1:removeRole",
        None,
        {"groupRole": "GROUP_OWNER"},
        "2025-02-19",
    ),
    (
        "list_team_users",
        {"org_id": "o1", "team_id": "t1", "items_per_page": 10},
        "GET",
        "/orgs/o1/teams/t1/users",
        {"itemsPerPage": 10},
        None,
        "2025-02-19",
    ),
    (
        "add_team_user",
        {"org_id": "o1", "team_id": "t1", "user_id": "u1"},
        "POST",
        "/orgs/o1/teams/t1:addUser",
        None,
        {"id": "u1"},
        "2025-02-19",
    ),
    (
        "remove_team_user",
        {"org_id": "o1", "team_id": "t1", "user_id": "u1"},
        "POST",
        "/orgs/o1/teams/t1:removeUser",
        None,
        {"id": "u1"},
        "2025-02-19",
    ),
    # teams
    ("list_teams", {"org_id": "o1"}, "GET", "/orgs/o1/teams", None, None, "2023-01-01"),
    (
        "get_team",
        {"org_id": "o1", "team_id": "t1"},
        "GET",
        "/orgs/o1/teams/t1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_team_by_name",
        {"org_id": "o1", "team_name": "db/admins"},
        "GET",
        "/orgs/o1/teams/byName/db%2Fadmins",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_team",
        {"org_id": "o1", "name": "Ops", "usernames": ["a@x.io"]},
        "POST",
        "/orgs/o1/teams",
        None,
        {"name": "Ops", "usernames": ["a@x.io"]},
        "2023-01-01",
    ),
    (
        "rename_team",
        {"org_id": "o1", "team_id": "t1", "name": "SRE"},
        "PATCH",
        "/orgs/o1/teams/t1",
        None,
        {"name": "SRE"},
        "2023-01-01",
    ),
    (
        "delete_team",
        {"org_id": "o1", "team_id": "t1"},
        "DELETE",
        "/orgs/o1/teams/t1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_project_teams",
        {"group_id": "g1"},
        "GET",
        "/groups/g1/teams",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_project_team",
        {"group_id": "g1", "team_id": "t1"},
        "GET",
        "/groups/g1/teams/t1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "add_project_teams",
        {
            "group_id": "g1",
            "teams": [{"team_id": "t1", "role_names": ["GROUP_READ_ONLY"]}],
        },
        "POST",
        "/groups/g1/teams",
        None,
        [{"teamId": "t1", "roleNames": ["GROUP_READ_ONLY"]}],
        "2023-01-01",
    ),
    (
        "update_project_team_roles",
        {"group_id": "g1", "team_id": "t1", "role_names": ["GROUP_OWNER"]},
        "PATCH",
        "/groups/g1/teams/t1",
        None,
        {"teamId": "t1", "roleNames": ["GROUP_OWNER"]},
        "2023-01-01",
    ),
    (
        "remove_project_team",
        {"group_id": "g1", "team_id": "t1"},
        "DELETE",
        "/groups/g1/teams/t1",
        None,
        None,
        "2023-01-01",
    ),
    # database access
    (
        "get_database_user",
        {"group_id": "g1", "database_name": "$external", "username": "CN=app"},
        "GET",
        "/groups/g1/databaseUsers/%24external/CN%3Dapp",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_custom_db_roles",
        {"group_id": "g1"},
        "GET",
        "/groups/g1/customDBRoles/roles",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_custom_db_role",
        {"group_id": "g1", "role_name": "reader"},
        "GET",
        "/groups/g1/customDBRoles/roles/reader",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_custom_db_role",
        {
            "group_id": "g1",
            "role_name": "reader",
            "actions": [
                {"action": "FIND", "resources": [{"db": "app", "collection": ""}]}
            ],
            "inherited_roles": [{"db": "admin", "role": "read"}],
        },
        "POST",
        "/groups/g1/customDBRoles/roles",
        None,
        {
            "roleName": "reader",
            "actions": [
                {"action": "FIND", "resources": [{"db": "app", "collection": ""}]}
            ],
            "inheritedRoles": [{"db": "admin", "role": "read"}],
        },
        "2023-01-01",
    ),
    (
        "update_custom_db_role",
        {
            "group_id": "g1",
            "role_name": "reader",
            "inherited_roles": [{"db": "admin", "role": "read"}],
        },
        "PATCH",
        "/groups/g1/customDBRoles/roles/reader",
        None,
        {"inheritedRoles": [{"db": "admin", "role": "read"}]},
        "2023-01-01",
    ),
    (
        "delete_custom_db_role",
        {"group_id": "g1", "role_name": "reader"},
        "DELETE",
        "/groups/g1/customDBRoles/roles/reader",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_ip_access_entry",
        {"group_id": "g1", "entry_value": "10.0.0.0/16"},
        "GET",
        "/groups/g1/accessList/10.0.0.0%2F16",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_ip_access_entry_status",
        {"group_id": "g1", "entry_value": "1.2.3.4"},
        "GET",
        "/groups/g1/accessList/1.2.3.4/status",
        None,
        None,
        "2023-01-01",
    ),
    # alerts
    (
        "get_alert",
        {"group_id": "g1", "alert_id": "a1"},
        "GET",
        "/groups/g1/alerts/a1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_alerts_for_config",
        {"group_id": "g1", "alert_config_id": "ac1"},
        "GET",
        "/groups/g1/alertConfigs/ac1/alerts",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_alert_configs",
        {"group_id": "g1"},
        "GET",
        "/groups/g1/alertConfigs",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_alert_config",
        {
            "group_id": "g1",
            "alert_config": {"eventTypeName": "HOST_DOWN", "notifications": []},
        },
        "POST",
        "/groups/g1/alertConfigs",
        None,
        {"eventTypeName": "HOST_DOWN", "notifications": []},
        "2023-01-01",
    ),
    (
        "update_alert_config",
        {
            "group_id": "g1",
            "alert_config_id": "ac1",
            "alert_config": {"eventTypeName": "HOST_DOWN", "notifications": []},
        },
        "PUT",
        "/groups/g1/alertConfigs/ac1",
        None,
        {"eventTypeName": "HOST_DOWN", "notifications": []},
        "2023-01-01",
    ),
    (
        "toggle_alert_config",
        {"group_id": "g1", "alert_config_id": "ac1", "enabled": False},
        "PATCH",
        "/groups/g1/alertConfigs/ac1",
        None,
        {"enabled": False},
        "2023-01-01",
    ),
    (
        "delete_alert_config",
        {"group_id": "g1", "alert_config_id": "ac1"},
        "DELETE",
        "/groups/g1/alertConfigs/ac1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_alert_configs_for_alert",
        {"group_id": "g1", "alert_id": "a1"},
        "GET",
        "/groups/g1/alerts/a1/alertConfigs",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_alert_matcher_field_names",
        {},
        "GET",
        "/alertConfigs/matchers/fieldNames",
        None,
        None,
        "2023-01-01",
    ),
    # events
    (
        "list_project_events",
        {
            "group_id": "g1",
            "event_type": ["CLUSTER_READY"],
            "min_date": "2026-01-01T00:00:00Z",
        },
        "GET",
        "/groups/g1/events",
        {"eventType": ["CLUSTER_READY"], "minDate": "2026-01-01T00:00:00Z"},
        None,
        "2023-01-01",
    ),
    (
        "get_project_event",
        {"group_id": "g1", "event_id": "e1", "include_raw": True},
        "GET",
        "/groups/g1/events/e1",
        {"includeRaw": True},
        None,
        "2023-01-01",
    ),
    (
        "list_org_events",
        {"org_id": "o1", "max_date": "2026-02-01T00:00:00Z"},
        "GET",
        "/orgs/o1/events",
        {"maxDate": "2026-02-01T00:00:00Z"},
        None,
        "2023-01-01",
    ),
    (
        "get_org_event",
        {"org_id": "o1", "event_id": "e1"},
        "GET",
        "/orgs/o1/events/e1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_event_types",
        {"items_per_page": 500},
        "GET",
        "/eventTypes",
        {"itemsPerPage": 500},
        None,
        "2023-01-01",
    ),
    # cluster operations
    ("list_all_clusters", {}, "GET", "/clusters", None, None, "2023-01-01"),
    (
        "list_cloud_provider_regions",
        {"group_id": "g1", "providers": ["AWS"], "tier": "M10"},
        "GET",
        "/groups/g1/clusters/provider/regions",
        {"providers": ["AWS"], "tier": "M10"},
        None,
        "2023-01-01",
    ),
    (
        "get_cluster_status",
        _GC,
        "GET",
        "/groups/g1/clusters/c1/status",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_cluster_advanced_config",
        _GC,
        "GET",
        "/groups/g1/clusters/c1/processArgs",
        None,
        None,
        "2024-08-05",
    ),
    (
        "update_cluster_advanced_config",
        {**_GC, "patch": {"oplogSizeMB": 2048}},
        "PATCH",
        "/groups/g1/clusters/c1/processArgs",
        None,
        {"oplogSizeMB": 2048},
        "2024-08-05",
    ),
    (
        "restart_cluster_primaries",
        _GC,
        "POST",
        "/groups/g1/clusters/c1/restartPrimaries",
        None,
        None,
        "2023-02-01",
    ),
    (
        "upgrade_shared_cluster",
        {
            "group_id": "g1",
            "cluster": {"name": "c1", "providerSettings": {"instanceSizeName": "M10"}},
        },
        "POST",
        "/groups/g1/clusters/tenantUpgrade",
        None,
        {"name": "c1", "providerSettings": {"instanceSizeName": "M10"}},
        "2023-01-01",
    ),
    (
        "pin_feature_compatibility_version",
        {**_GC, "expiration_date": "2026-12-01T00:00:00Z"},
        "POST",
        "/groups/g1/clusters/c1:pinFeatureCompatibilityVersion",
        None,
        {"expirationDate": "2026-12-01T00:00:00Z"},
        "2024-05-30",
    ),
    (
        "unpin_feature_compatibility_version",
        _GC,
        "POST",
        "/groups/g1/clusters/c1:unpinFeatureCompatibilityVersion",
        None,
        None,
        "2024-05-30",
    ),
    (
        "grant_mongodb_employee_access",
        {
            **_GC,
            "grant_type": "CLUSTER_DATABASE_LOGS",
            "expiration_time": "2026-12-01T00:00:00Z",
        },
        "POST",
        "/groups/g1/clusters/c1:grantMongoDBEmployeeAccess",
        None,
        {
            "grantType": "CLUSTER_DATABASE_LOGS",
            "expirationTime": "2026-12-01T00:00:00Z",
        },
        "2024-08-05",
    ),
    (
        "revoke_mongodb_employee_access",
        _GC,
        "POST",
        "/groups/g1/clusters/c1:revokeMongoDBEmployeeAccess",
        None,
        None,
        "2024-08-05",
    ),
    (
        "load_sample_dataset",
        _GC,
        "POST",
        "/groups/g1/sampleDatasetLoad/c1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_sample_dataset_load",
        {"group_id": "g1", "sample_dataset_id": "s1"},
        "GET",
        "/groups/g1/sampleDatasetLoad/s1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_rolling_index",
        {
            **_GC,
            "db": "app",
            "collection": "users",
            "keys": [{"email": "1"}],
            "options": {"unique": True},
        },
        "POST",
        "/groups/g1/clusters/c1/index",
        None,
        {
            "db": "app",
            "collection": "users",
            "keys": [{"email": "1"}],
            "options": {"unique": True},
        },
        "2023-01-01",
    ),
    (
        "start_outage_simulation",
        {
            **_GC,
            "outage_filters": [
                {"cloud_provider": "AWS", "region_name": "US_EAST_1", "type": "REGION"}
            ],
        },
        "POST",
        "/groups/g1/clusters/c1/outageSimulation",
        None,
        {
            "outageFilters": [
                {"cloudProvider": "AWS", "regionName": "US_EAST_1", "type": "REGION"}
            ]
        },
        "2023-01-01",
    ),
    (
        "get_outage_simulation",
        _GC,
        "GET",
        "/groups/g1/clusters/c1/outageSimulation",
        None,
        None,
        "2023-01-01",
    ),
    (
        "end_outage_simulation",
        _GC,
        "DELETE",
        "/groups/g1/clusters/c1/outageSimulation",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_aws_custom_dns",
        {"group_id": "g1"},
        "GET",
        "/groups/g1/awsCustomDNS",
        None,
        None,
        "2023-01-01",
    ),
    (
        "set_aws_custom_dns",
        {"group_id": "g1", "enabled": True},
        "PATCH",
        "/groups/g1/awsCustomDNS",
        None,
        {"enabled": True},
        "2023-01-01",
    ),
    # flex clusters
    (
        "list_flex_clusters",
        {"group_id": "g1"},
        "GET",
        "/groups/g1/flexClusters",
        None,
        None,
        "2024-11-13",
    ),
    (
        "get_flex_cluster",
        {"group_id": "g1", "name": "f1"},
        "GET",
        "/groups/g1/flexClusters/f1",
        None,
        None,
        "2024-11-13",
    ),
    (
        "create_flex_cluster",
        {
            "group_id": "g1",
            "name": "f1",
            "backing_provider_name": "AWS",
            "region_name": "US_EAST_1",
            "termination_protection_enabled": True,
        },
        "POST",
        "/groups/g1/flexClusters",
        None,
        {
            "name": "f1",
            "providerSettings": {
                "backingProviderName": "AWS",
                "regionName": "US_EAST_1",
            },
            "terminationProtectionEnabled": True,
        },
        "2024-11-13",
    ),
    (
        "update_flex_cluster",
        {"group_id": "g1", "name": "f1", "tags": [{"key": "team", "value": "core"}]},
        "PATCH",
        "/groups/g1/flexClusters/f1",
        None,
        {"tags": [{"key": "team", "value": "core"}]},
        "2024-11-13",
    ),
    (
        "delete_flex_cluster",
        {"group_id": "g1", "name": "f1"},
        "DELETE",
        "/groups/g1/flexClusters/f1",
        None,
        None,
        "2024-11-13",
    ),
    (
        "upgrade_flex_cluster",
        {"group_id": "g1", "cluster": {"name": "f1", "clusterType": "REPLICASET"}},
        "POST",
        "/groups/g1/flexClusters:tenantUpgrade",
        None,
        {"name": "f1", "clusterType": "REPLICASET"},
        "2024-11-13",
    ),
    # atlas search
    (
        "list_cluster_search_indexes",
        _GC,
        "GET",
        "/groups/g1/clusters/c1/search/indexes",
        None,
        None,
        "2024-05-30",
    ),
    (
        "get_search_index",
        {**_GC, "index_id": "i1"},
        "GET",
        "/groups/g1/clusters/c1/search/indexes/i1",
        None,
        None,
        "2024-05-30",
    ),
    (
        "update_search_index",
        {**_GC, "index_id": "i1", "definition": {"mappings": {"dynamic": False}}},
        "PATCH",
        "/groups/g1/clusters/c1/search/indexes/i1",
        None,
        {"definition": {"mappings": {"dynamic": False}}},
        "2024-05-30",
    ),
    (
        "get_search_index_by_name",
        {
            **_GC,
            "database_name": "app",
            "collection_name": "docs",
            "index_name": "default",
        },
        "GET",
        "/groups/g1/clusters/c1/search/indexes/app/docs/default",
        None,
        None,
        "2024-05-30",
    ),
    (
        "update_search_index_by_name",
        {
            **_GC,
            "database_name": "app",
            "collection_name": "docs",
            "index_name": "default",
            "definition": {"mappings": {"dynamic": True}},
        },
        "PATCH",
        "/groups/g1/clusters/c1/search/indexes/app/docs/default",
        None,
        {"definition": {"mappings": {"dynamic": True}}},
        "2024-05-30",
    ),
    (
        "delete_search_index_by_name",
        {
            **_GC,
            "database_name": "app",
            "collection_name": "docs",
            "index_name": "default",
        },
        "DELETE",
        "/groups/g1/clusters/c1/search/indexes/app/docs/default",
        None,
        None,
        "2024-05-30",
    ),
    (
        "get_search_deployment",
        _GC,
        "GET",
        "/groups/g1/clusters/c1/search/deployment",
        None,
        None,
        "2025-03-12",
    ),
    (
        "create_search_deployment",
        {**_GC, "specs": [{"instance_size": "S20_HIGHCPU_NVME", "node_count": 2}]},
        "POST",
        "/groups/g1/clusters/c1/search/deployment",
        None,
        {"specs": [{"instanceSize": "S20_HIGHCPU_NVME", "nodeCount": 2}]},
        "2024-05-30",
    ),
    (
        "update_search_deployment",
        {**_GC, "specs": [{"instance_size": "S30_HIGHCPU_NVME", "node_count": 3}]},
        "PATCH",
        "/groups/g1/clusters/c1/search/deployment",
        None,
        {"specs": [{"instanceSize": "S30_HIGHCPU_NVME", "nodeCount": 3}]},
        "2024-05-30",
    ),
    (
        "delete_search_deployment",
        _GC,
        "DELETE",
        "/groups/g1/clusters/c1/search/deployment",
        None,
        None,
        "2024-05-30",
    ),
    # billing
    (
        "get_invoice",
        {"org_id": "o1", "invoice_id": "inv1"},
        "GET",
        "/orgs/o1/invoices/inv1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_pending_invoices",
        {"org_id": "o1"},
        "GET",
        "/orgs/o1/invoices/pending",
        None,
        None,
        "2023-01-01",
    ),
    (
        "search_invoice_line_items",
        {
            "org_id": "o1",
            "invoice_id": "inv1",
            "sort_field": "TOTAL_PRICE_CENTS",
            "page_num": 1,
        },
        "GET",
        "/orgs/o1/invoices/inv1/lineItems:search",
        {"pageNum": 1},
        {"sortField": "TOTAL_PRICE_CENTS"},
        "2024-08-05",
    ),
    (
        "get_cost_explorer_usage",
        {"org_id": "o1", "token": "tok"},
        "GET",
        "/orgs/o1/billing/costExplorer/usage/tok",
        None,
        None,
        "2023-01-01",
    ),
    ("list_skus", {}, "GET", "/skus", None, None, "2025-03-12"),
    (
        "get_sku",
        {"sku_id": "ATLAS_AWS_INSTANCE_M10"},
        "GET",
        "/skus/ATLAS_AWS_INSTANCE_M10",
        None,
        None,
        "2025-03-12",
    ),
    # platform
    ("get_system_status", {}, "GET", "", None, None, "2023-01-01"),
    (
        "list_control_plane_ip_addresses",
        {},
        "GET",
        "/unauth/controlPlaneIPAddresses",
        None,
        None,
        "2023-11-15",
    ),
    (
        "list_backup_private_endpoints",
        {"group_id": "gi1", "cloud_provider": "cp1", "page_num": 2},
        "GET",
        "/groups/gi1/backup/cp1/privateEndpoints",
        {"pageNum": 2},
        None,
        "2024-11-13",
    ),
    (
        "create_backup_private_endpoint",
        {"group_id": "gi1", "cloud_provider": "cp1", "region_name": "region_name-v"},
        "POST",
        "/groups/gi1/backup/cp1/privateEndpoints",
        None,
        {"cloudProvider": "cp1", "regionName": "region_name-v"},
        "2024-11-13",
    ),
    (
        "get_backup_private_endpoint",
        {"group_id": "gi1", "cloud_provider": "cp1", "endpoint_id": "ei1"},
        "GET",
        "/groups/gi1/backup/cp1/privateEndpoints/ei1",
        None,
        None,
        "2024-11-13",
    ),
    (
        "delete_backup_private_endpoint",
        {"group_id": "gi1", "cloud_provider": "cp1", "endpoint_id": "ei1"},
        "DELETE",
        "/groups/gi1/backup/cp1/privateEndpoints/ei1",
        None,
        None,
        "2024-11-13",
    ),
    (
        "list_backup_export_buckets",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/backup/exportBuckets",
        {"pageNum": 2},
        None,
        "2024-05-30",
    ),
    (
        "create_backup_export_bucket",
        {
            "group_id": "gi1",
            "cloud_provider": "GCP",
            "bucket_name": "bucket_name-v",
            "iam_role_id": "iam_role_id-v",
            "role_id": "role_id-v",
            "service_url": "service_url-v",
            "require_private_networking": True,
        },
        "POST",
        "/groups/gi1/backup/exportBuckets",
        None,
        {
            "cloudProvider": "GCP",
            "bucketName": "bucket_name-v",
            "iamRoleId": "iam_role_id-v",
            "roleId": "role_id-v",
            "serviceUrl": "service_url-v",
            "requirePrivateNetworking": True,
        },
        "2024-05-30",
    ),
    (
        "get_backup_export_bucket",
        {"group_id": "gi1", "export_bucket_id": "ebi1"},
        "GET",
        "/groups/gi1/backup/exportBuckets/ebi1",
        None,
        None,
        "2024-05-30",
    ),
    (
        "update_backup_export_bucket",
        {
            "group_id": "gi1",
            "export_bucket_id": "ebi1",
            "require_private_networking": True,
        },
        "PATCH",
        "/groups/gi1/backup/exportBuckets/ebi1",
        None,
        {"requirePrivateNetworking": True},
        "2024-05-30",
    ),
    (
        "delete_backup_export_bucket",
        {"group_id": "gi1", "export_bucket_id": "ebi1"},
        "DELETE",
        "/groups/gi1/backup/exportBuckets/ebi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_backup_compliance_policy",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/backupCompliancePolicy",
        None,
        None,
        "2023-10-01",
    ),
    (
        "update_backup_compliance_policy",
        {
            "group_id": "gi1",
            "authorized_email": "authorized_email-v",
            "authorized_user_first_name": "authorized_user_first_name-v",
            "authorized_user_last_name": "authorized_user_last_name-v",
            "copy_protection_enabled": True,
            "encryption_at_rest_enabled": True,
            "pit_enabled": True,
            "restore_window_days": 5,
            "on_demand_policy_item": {"extra": 1},
            "scheduled_policy_items": [{"k": "v"}],
            "overwrite_backup_policies": True,
        },
        "PUT",
        "/groups/gi1/backupCompliancePolicy",
        {"overwriteBackupPolicies": True},
        {
            "authorizedEmail": "authorized_email-v",
            "authorizedUserFirstName": "authorized_user_first_name-v",
            "authorizedUserLastName": "authorized_user_last_name-v",
            "copyProtectionEnabled": True,
            "encryptionAtRestEnabled": True,
            "pitEnabled": True,
            "restoreWindowDays": 5,
            "onDemandPolicyItem": {"extra": 1},
            "scheduledPolicyItems": [{"k": "v"}],
        },
        "2023-10-01",
    ),
    (
        "disable_backup_compliance_policy",
        {"group_id": "gi1"},
        "DELETE",
        "/groups/gi1/backupCompliancePolicy",
        None,
        None,
        "2024-11-13",
    ),
    (
        "list_backup_exports",
        {"group_id": "gi1", "cluster_name": "cn1", "page_num": 2},
        "GET",
        "/groups/gi1/clusters/cn1/backup/exports",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "create_backup_export",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "snapshot_id": "snapshot_id-v",
            "export_bucket_id": "export_bucket_id-v",
            "custom_data": [{"k": "v"}],
        },
        "POST",
        "/groups/gi1/clusters/cn1/backup/exports",
        None,
        {
            "snapshotId": "snapshot_id-v",
            "exportBucketId": "export_bucket_id-v",
            "customData": [{"k": "v"}],
        },
        "2023-01-01",
    ),
    (
        "get_backup_export",
        {"group_id": "gi1", "cluster_name": "cn1", "export_id": "ei1"},
        "GET",
        "/groups/gi1/clusters/cn1/backup/exports/ei1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_restore_jobs",
        {"group_id": "gi1", "cluster_name": "cn1", "page_num": 2},
        "GET",
        "/groups/gi1/clusters/cn1/backup/restoreJobs",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "get_restore_job",
        {"group_id": "gi1", "cluster_name": "cn1", "restore_job_id": "rji1"},
        "GET",
        "/groups/gi1/clusters/cn1/backup/restoreJobs/rji1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "cancel_restore_job",
        {"group_id": "gi1", "cluster_name": "cn1", "restore_job_id": "rji1"},
        "DELETE",
        "/groups/gi1/clusters/cn1/backup/restoreJobs/rji1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_backup_schedule",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "GET",
        "/groups/gi1/clusters/cn1/backup/schedule",
        None,
        None,
        "2024-08-05",
    ),
    (
        "update_backup_schedule",
        {"group_id": "gi1", "cluster_name": "cn1", "schedule": {"extra": 1}},
        "PATCH",
        "/groups/gi1/clusters/cn1/backup/schedule",
        None,
        {"extra": 1},
        "2024-08-05",
    ),
    (
        "delete_backup_schedule",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "DELETE",
        "/groups/gi1/clusters/cn1/backup/schedule",
        None,
        None,
        "2024-08-05",
    ),
    (
        "get_snapshot",
        {"group_id": "gi1", "cluster_name": "cn1", "snapshot_id": "si1"},
        "GET",
        "/groups/gi1/clusters/cn1/backup/snapshots/si1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_snapshot_retention",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "snapshot_id": "si1",
            "retention_unit": "YEARS",
            "retention_value": 5,
        },
        "PATCH",
        "/groups/gi1/clusters/cn1/backup/snapshots/si1",
        None,
        {"retentionUnit": "YEARS", "retentionValue": 5},
        "2023-01-01",
    ),
    (
        "delete_snapshot",
        {"group_id": "gi1", "cluster_name": "cn1", "snapshot_id": "si1"},
        "DELETE",
        "/groups/gi1/clusters/cn1/backup/snapshots/si1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_snapshot_databases",
        {"group_id": "gi1", "cluster_name": "cn1", "snapshot_id": "si1", "page_num": 2},
        "GET",
        "/groups/gi1/clusters/cn1/backup/snapshots/si1/databases",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_snapshot_database",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "snapshot_id": "si1",
            "database_name": "dn1",
        },
        "GET",
        "/groups/gi1/clusters/cn1/backup/snapshots/si1/databases/dn1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_snapshot_collections",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "snapshot_id": "si1",
            "database_name": "dn1",
            "page_num": 2,
        },
        "GET",
        "/groups/gi1/clusters/cn1/backup/snapshots/si1/databases/dn1/collections",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_snapshot_collection",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "snapshot_id": "si1",
            "database_name": "dn1",
            "collection_name": "cn1",
        },
        "GET",
        "/groups/gi1/clusters/cn1/backup/snapshots/si1/databases/dn1/collections/cn1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_sharded_cluster_snapshots",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "GET",
        "/groups/gi1/clusters/cn1/backup/snapshots/shardedClusters",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_sharded_cluster_snapshot",
        {"group_id": "gi1", "cluster_name": "cn1", "snapshot_id": "si1"},
        "GET",
        "/groups/gi1/clusters/cn1/backup/snapshots/shardedCluster/si1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "delete_sharded_cluster_snapshot",
        {"group_id": "gi1", "cluster_name": "cn1", "snapshot_id": "si1"},
        "DELETE",
        "/groups/gi1/clusters/cn1/backup/snapshots/shardedCluster/si1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_collection_restore_jobs",
        {"group_id": "gi1", "cluster_name": "cn1", "page_num": 2},
        "GET",
        "/groups/gi1/clusters/cn1/collectionRestoreJobs",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "create_collection_restore_job",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "target_group_id": "target_group_id-v",
            "target_cluster_name": "target_cluster_name-v",
            "index_strategy": "ALL_EXCEPT_TTL",
            "write_strategy": "OVERWRITE_EXISTING",
            "snapshot_id": "snapshot_id-v",
            "point_in_time_utc_seconds": 5,
            "oplog_ts": 5,
            "oplog_inc": 5,
            "collections": [{"k": "v"}],
            "databases": [{"k": "v"}],
            "collection_suffix": "collection_suffix-v",
            "database_suffix": "database_suffix-v",
        },
        "POST",
        "/groups/gi1/clusters/cn1/collectionRestoreJobs",
        None,
        {
            "targetGroupId": "target_group_id-v",
            "targetClusterName": "target_cluster_name-v",
            "indexStrategy": "ALL_EXCEPT_TTL",
            "writeStrategy": "OVERWRITE_EXISTING",
            "snapshotId": "snapshot_id-v",
            "pointInTimeUtcSeconds": 5,
            "oplogTs": 5,
            "oplogInc": 5,
            "collections": [{"k": "v"}],
            "databases": [{"k": "v"}],
            "collectionSuffix": "collection_suffix-v",
            "databaseSuffix": "database_suffix-v",
        },
        "2025-03-12",
    ),
    (
        "get_collection_restore_job",
        {"group_id": "gi1", "cluster_name": "cn1", "job_id": "ji1"},
        "GET",
        "/groups/gi1/clusters/cn1/collectionRestoreJobs/ji1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_collection_restore_job_collections",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "job_id": "ji1",
            "state": "FAILED",
            "source_namespace": "source_namespace-v",
            "target_namespace": "target_namespace-v",
            "page_num": 2,
        },
        "GET",
        "/groups/gi1/clusters/cn1/collectionRestoreJobs/ji1/collections",
        {
            "pageNum": 2,
            "state": "FAILED",
            "sourceNamespace": "source_namespace-v",
            "targetNamespace": "target_namespace-v",
        },
        None,
        "2025-03-12",
    ),
    (
        "get_collection_restore_job_collection",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "job_id": "ji1",
            "source_namespace": "sn1",
        },
        "GET",
        "/groups/gi1/clusters/cn1/collectionRestoreJobs/ji1/collections/sn1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_flex_snapshots",
        {"group_id": "gi1", "name": "n1", "page_num": 2},
        "GET",
        "/groups/gi1/flexClusters/n1/backup/snapshots",
        {"pageNum": 2},
        None,
        "2024-11-13",
    ),
    (
        "get_flex_snapshot",
        {"group_id": "gi1", "name": "n1", "snapshot_id": "si1"},
        "GET",
        "/groups/gi1/flexClusters/n1/backup/snapshots/si1",
        None,
        None,
        "2024-11-13",
    ),
    (
        "download_flex_snapshot",
        {"group_id": "gi1", "name": "n1", "snapshot_id": "snapshot_id-v"},
        "POST",
        "/groups/gi1/flexClusters/n1/backup/download",
        None,
        {"snapshotId": "snapshot_id-v"},
        "2024-11-13",
    ),
    (
        "list_flex_restore_jobs",
        {"group_id": "gi1", "name": "n1", "page_num": 2},
        "GET",
        "/groups/gi1/flexClusters/n1/backup/restoreJobs",
        {"pageNum": 2},
        None,
        "2024-11-13",
    ),
    (
        "create_flex_restore_job",
        {
            "group_id": "gi1",
            "name": "n1",
            "snapshot_id": "snapshot_id-v",
            "target_deployment_item_name": "target_deployment_item_name-v",
            "target_project_id": "target_project_id-v",
        },
        "POST",
        "/groups/gi1/flexClusters/n1/backup/restoreJobs",
        None,
        {
            "snapshotId": "snapshot_id-v",
            "targetDeploymentItemName": "target_deployment_item_name-v",
            "targetProjectId": "target_project_id-v",
        },
        "2024-11-13",
    ),
    (
        "get_flex_restore_job",
        {"group_id": "gi1", "name": "n1", "restore_job_id": "rji1"},
        "GET",
        "/groups/gi1/flexClusters/n1/backup/restoreJobs/rji1",
        None,
        None,
        "2024-11-13",
    ),
    (
        "list_processes",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/processes",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "get_process",
        {"group_id": "gi1", "process_id": "pi1"},
        "GET",
        "/groups/gi1/processes/pi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_process_measurements",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        "GET",
        "/groups/gi1/processes/pi1/measurements",
        {
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "m": ["a", "b"],
        },
        None,
        "2023-01-01",
    ),
    (
        "list_process_databases",
        {"group_id": "gi1", "process_id": "pi1", "page_num": 2},
        "GET",
        "/groups/gi1/processes/pi1/databases",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "get_process_database",
        {"group_id": "gi1", "process_id": "pi1", "database_name": "dn1"},
        "GET",
        "/groups/gi1/processes/pi1/databases/dn1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_process_database_measurements",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "database_name": "dn1",
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        "GET",
        "/groups/gi1/processes/pi1/databases/dn1/measurements",
        {
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "m": ["a", "b"],
        },
        None,
        "2023-01-01",
    ),
    (
        "list_process_disks",
        {"group_id": "gi1", "process_id": "pi1", "page_num": 2},
        "GET",
        "/groups/gi1/processes/pi1/disks",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "get_process_disk",
        {"group_id": "gi1", "process_id": "pi1", "partition_name": "pn1"},
        "GET",
        "/groups/gi1/processes/pi1/disks/pn1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_process_disk_measurements",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "partition_name": "pn1",
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        "GET",
        "/groups/gi1/processes/pi1/disks/pn1/measurements",
        {
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "m": ["a", "b"],
        },
        None,
        "2023-01-01",
    ),
    (
        "list_search_metric_types",
        {"group_id": "gi1", "process_id": "pi1"},
        "GET",
        "/groups/gi1/hosts/pi1/fts/metrics",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_search_metrics",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        "GET",
        "/groups/gi1/hosts/pi1/fts/metrics/measurements",
        {
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        None,
        "2023-01-01",
    ),
    (
        "list_search_namespace_index_metrics",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "database_name": "dn1",
            "collection_name": "cn1",
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        "GET",
        "/groups/gi1/hosts/pi1/fts/metrics/indexes/dn1/cn1/measurements",
        {
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        None,
        "2023-01-01",
    ),
    (
        "get_search_index_metrics",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "database_name": "dn1",
            "collection_name": "cn1",
            "index_name": "in1",
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        "GET",
        "/groups/gi1/hosts/pi1/fts/metrics/indexes/dn1/cn1/in1/measurements",
        {
            "granularity": "granularity-v",
            "period": "period-v",
            "start": "start-v",
            "end": "end-v",
            "metrics": ["a", "b"],
        },
        None,
        "2023-01-01",
    ),
    (
        "get_cluster_access_history",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "auth_result": True,
            "start": 5,
            "end": 5,
            "ip_address": "ip_address-v",
            "n_logs": 5,
        },
        "GET",
        "/groups/gi1/dbAccessHistory/clusters/cn1",
        {
            "authResult": True,
            "start": 5,
            "end": 5,
            "ipAddress": "ip_address-v",
            "nLogs": 5,
        },
        None,
        "2023-01-01",
    ),
    (
        "get_process_access_history",
        {
            "group_id": "gi1",
            "hostname": "h1",
            "auth_result": True,
            "start": 5,
            "end": 5,
            "ip_address": "ip_address-v",
            "n_logs": 5,
        },
        "GET",
        "/groups/gi1/dbAccessHistory/processes/h1",
        {
            "authResult": True,
            "start": 5,
            "end": 5,
            "ipAddress": "ip_address-v",
            "nLogs": 5,
        },
        None,
        "2023-01-01",
    ),
    (
        "get_project_activity_feed",
        {
            "group_id": "gi1",
            "event_types": ["a", "b"],
            "min_date": "min_date-v",
            "max_date": "max_date-v",
            "cluster_names": ["a", "b"],
        },
        "GET",
        "/groups/gi1/activityFeed",
        {
            "eventType": ["a", "b"],
            "minDate": "min_date-v",
            "maxDate": "max_date-v",
            "clusterName": ["a", "b"],
        },
        None,
        "2025-03-12",
    ),
    (
        "get_org_activity_feed",
        {
            "org_id": "oi1",
            "event_types": ["a", "b"],
            "min_date": "min_date-v",
            "max_date": "max_date-v",
        },
        "GET",
        "/orgs/oi1/activityFeed",
        {"eventType": ["a", "b"], "minDate": "min_date-v", "maxDate": "max_date-v"},
        None,
        "2025-03-12",
    ),
    (
        "list_collection_metric_names",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/collStats/metrics",
        None,
        None,
        "2023-11-15",
    ),
    (
        "get_cluster_ranked_namespaces",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "cluster_view": "cv1",
            "start": "start-v",
            "end": "end-v",
            "period": "period-v",
        },
        "GET",
        "/groups/gi1/clusters/cn1/cv1/collStats/namespaces",
        {"start": "start-v", "end": "end-v", "period": "period-v"},
        None,
        "2023-11-15",
    ),
    (
        "get_cluster_collection_latency",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "cluster_view": "cv1",
            "database_name": "dn1",
            "collection_name": "cn1",
            "metrics": ["a", "b"],
            "start": "start-v",
            "end": "end-v",
            "period": "period-v",
        },
        "GET",
        "/groups/gi1/clusters/cn1/cv1/dn1/cn1/collStats/measurements",
        {
            "metrics": ["a", "b"],
            "start": "start-v",
            "end": "end-v",
            "period": "period-v",
        },
        None,
        "2023-11-15",
    ),
    (
        "get_process_ranked_namespaces",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "start": "start-v",
            "end": "end-v",
            "period": "period-v",
        },
        "GET",
        "/groups/gi1/processes/pi1/collStats/namespaces",
        {"start": "start-v", "end": "end-v", "period": "period-v"},
        None,
        "2023-11-15",
    ),
    (
        "get_process_collection_latency",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "database_name": "dn1",
            "collection_name": "cn1",
            "metrics": ["a", "b"],
            "start": "start-v",
            "end": "end-v",
            "period": "period-v",
        },
        "GET",
        "/groups/gi1/processes/pi1/dn1/cn1/collStats/measurements",
        {
            "metrics": ["a", "b"],
            "start": "start-v",
            "end": "end-v",
            "period": "period-v",
        },
        None,
        "2023-11-15",
    ),
    (
        "list_pinned_namespaces",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "GET",
        "/groups/gi1/clusters/cn1/collStats/pinned",
        None,
        None,
        "2023-11-15",
    ),
    (
        "pin_namespaces",
        {"group_id": "gi1", "cluster_name": "cn1", "namespaces": ["a", "b"]},
        "PUT",
        "/groups/gi1/clusters/cn1/collStats/pinned",
        None,
        {"namespaces": ["a", "b"]},
        "2023-11-15",
    ),
    (
        "add_pinned_namespaces",
        {"group_id": "gi1", "cluster_name": "cn1", "namespaces": ["a", "b"]},
        "PATCH",
        "/groups/gi1/clusters/cn1/collStats/pinned",
        None,
        {"namespaces": ["a", "b"]},
        "2023-11-15",
    ),
    (
        "unpin_namespaces",
        {"group_id": "gi1", "cluster_name": "cn1", "namespaces": ["a", "b"]},
        "PATCH",
        "/groups/gi1/clusters/cn1/collStats/unpin",
        None,
        {"namespaces": ["a", "b"]},
        "2023-11-15",
    ),
    (
        "list_drop_index_suggestions",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "GET",
        "/groups/gi1/clusters/cn1/performanceAdvisor/dropIndexSuggestions",
        None,
        None,
        "2024-08-05",
    ),
    (
        "get_schema_advice",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "GET",
        "/groups/gi1/clusters/cn1/performanceAdvisor/schemaAdvice",
        None,
        None,
        "2024-08-05",
    ),
    (
        "list_cluster_suggested_indexes",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "process_ids": ["a", "b"],
            "namespaces": ["a", "b"],
            "since": 5,
            "until": 5,
        },
        "GET",
        "/groups/gi1/clusters/cn1/performanceAdvisor/suggestedIndexes",
        {"processIds": ["a", "b"], "namespaces": ["a", "b"], "since": 5, "until": 5},
        None,
        "2024-08-05",
    ),
    (
        "list_slow_query_namespaces",
        {"group_id": "gi1", "process_id": "pi1", "duration": 5, "since": 5},
        "GET",
        "/groups/gi1/processes/pi1/performanceAdvisor/namespaces",
        {"duration": 5, "since": 5},
        None,
        "2023-01-01",
    ),
    (
        "list_slow_queries",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "duration": 5,
            "namespaces": ["a", "b"],
            "n_logs": 5,
            "since": 5,
            "include_metrics": True,
            "include_replica_state": True,
            "include_op_type": True,
        },
        "GET",
        "/groups/gi1/processes/pi1/performanceAdvisor/slowQueryLogs",
        {
            "duration": 5,
            "namespaces": ["a", "b"],
            "nLogs": 5,
            "since": 5,
            "includeMetrics": True,
            "includeReplicaState": True,
            "includeOpType": True,
        },
        None,
        "2023-01-01",
    ),
    (
        "list_process_suggested_indexes",
        {
            "group_id": "gi1",
            "process_id": "pi1",
            "duration": 5,
            "namespaces": ["a", "b"],
            "n_examples": 5,
            "n_indexes": 5,
            "since": 5,
            "page_num": 2,
        },
        "GET",
        "/groups/gi1/processes/pi1/performanceAdvisor/suggestedIndexes",
        {
            "pageNum": 2,
            "duration": 5,
            "namespaces": ["a", "b"],
            "nExamples": 5,
            "nIndexes": 5,
            "since": 5,
        },
        None,
        "2023-01-01",
    ),
    (
        "get_managed_slow_ms",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/managedSlowMs",
        None,
        None,
        "2023-01-01",
    ),
    (
        "enable_managed_slow_ms",
        {"group_id": "gi1"},
        "POST",
        "/groups/gi1/managedSlowMs/enable",
        None,
        None,
        "2023-01-01",
    ),
    (
        "disable_managed_slow_ms",
        {"group_id": "gi1"},
        "DELETE",
        "/groups/gi1/managedSlowMs/disable",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_query_shape_summaries",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "since": 5,
            "until": 5,
            "process_ids": ["a", "b"],
            "namespaces": ["a", "b"],
            "commands": ["a", "b"],
            "n_summaries": 5,
            "series": ["a", "b"],
            "query_shape_hashes": ["a", "b"],
        },
        "GET",
        "/groups/gi1/clusters/cn1/queryShapeInsights/summaries",
        {
            "since": 5,
            "until": 5,
            "processIds": ["a", "b"],
            "namespaces": ["a", "b"],
            "commands": ["a", "b"],
            "nSummaries": 5,
            "series": ["a", "b"],
            "queryShapeHashes": ["a", "b"],
        },
        None,
        "2025-03-12",
    ),
    (
        "get_query_shape_details",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "query_shape_hash": "qsh1",
            "since": 5,
            "until": 5,
            "process_ids": ["a", "b"],
        },
        "GET",
        "/groups/gi1/clusters/cn1/queryShapeInsights/qsh1/details",
        {"since": 5, "until": 5, "processIds": ["a", "b"]},
        None,
        "2025-03-12",
    ),
    (
        "list_query_shapes",
        {"group_id": "gi1", "cluster_name": "cn1", "status": "REJECTED", "page_num": 2},
        "GET",
        "/groups/gi1/clusters/cn1/queryShapes",
        {"pageNum": 2, "status": "REJECTED"},
        None,
        "2025-03-12",
    ),
    (
        "get_query_shape",
        {"group_id": "gi1", "cluster_name": "cn1", "query_shape_hash": "qsh1"},
        "GET",
        "/groups/gi1/clusters/cn1/queryShapes/qsh1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "set_query_shape_status",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "query_shape_hash": "qsh1",
            "status": "UNREJECTED",
        },
        "PATCH",
        "/groups/gi1/clusters/cn1/queryShapes/qsh1",
        None,
        {"status": "UNREJECTED"},
        "2025-03-12",
    ),
    (
        "get_cluster_adaptive_settings",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "GET",
        "/groups/gi1/clusters/cn1/adaptiveSettings",
        None,
        None,
        "2025-03-12",
    ),
    (
        "update_cluster_adaptive_settings",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "adaptive_settings_overrides": {"extra": 1},
        },
        "PATCH",
        "/groups/gi1/clusters/cn1/adaptiveSettings",
        None,
        {"adaptiveSettingsOverrides": {"extra": 1}},
        "2025-03-12",
    ),
    (
        "list_overload_simulations",
        {"group_id": "gi1", "cluster_name": "cn1", "page_num": 2},
        "GET",
        "/groups/gi1/clusters/cn1/overloadSimulations",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "create_overload_simulation",
        {"group_id": "gi1", "cluster_name": "cn1", "duration_seconds": 5},
        "POST",
        "/groups/gi1/clusters/cn1/overloadSimulations",
        None,
        {"durationSeconds": 5},
        "2025-03-12",
    ),
    (
        "get_overload_simulation",
        {"group_id": "gi1", "cluster_name": "cn1", "simulation_id": "si1"},
        "GET",
        "/groups/gi1/clusters/cn1/overloadSimulations/si1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "delete_overload_simulation",
        {"group_id": "gi1", "cluster_name": "cn1", "simulation_id": "si1"},
        "DELETE",
        "/groups/gi1/clusters/cn1/overloadSimulations/si1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "get_global_writes",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "GET",
        "/groups/gi1/clusters/cn1/globalWrites",
        None,
        None,
        "2024-08-05",
    ),
    (
        "add_custom_zone_mappings",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "custom_zone_mappings": [{"k": "v"}],
        },
        "POST",
        "/groups/gi1/clusters/cn1/globalWrites/customZoneMapping",
        None,
        {"customZoneMappings": [{"k": "v"}]},
        "2024-08-05",
    ),
    (
        "delete_custom_zone_mappings",
        {"group_id": "gi1", "cluster_name": "cn1"},
        "DELETE",
        "/groups/gi1/clusters/cn1/globalWrites/customZoneMapping",
        None,
        None,
        "2024-08-05",
    ),
    (
        "create_managed_namespace",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "db": "db-v",
            "collection": "collection-v",
            "custom_shard_key": "custom_shard_key-v",
            "is_custom_shard_key_hashed": True,
            "is_shard_key_unique": True,
            "num_initial_chunks": 5,
            "presplit_hashed_zones": True,
        },
        "POST",
        "/groups/gi1/clusters/cn1/globalWrites/managedNamespaces",
        None,
        {
            "db": "db-v",
            "collection": "collection-v",
            "customShardKey": "custom_shard_key-v",
            "isCustomShardKeyHashed": True,
            "isShardKeyUnique": True,
            "numInitialChunks": 5,
            "presplitHashedZones": True,
        },
        "2024-08-05",
    ),
    (
        "delete_managed_namespace",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "db": "db-v",
            "collection": "collection-v",
        },
        "DELETE",
        "/groups/gi1/clusters/cn1/globalWrites/managedNamespaces",
        {"db": "db-v", "collection": "collection-v"},
        None,
        "2024-08-05",
    ),
    (
        "list_online_archives",
        {"group_id": "gi1", "cluster_name": "cn1", "page_num": 2},
        "GET",
        "/groups/gi1/clusters/cn1/onlineArchives",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "create_online_archive",
        {
            "group_id": "gi1",
            "cluster_name": "cn1",
            "db_name": "db_name-v",
            "coll_name": "coll_name-v",
            "collection_type": "TIMESERIES",
            "partition_fields": [{"k": "v"}],
            "data_process_region": {"extra": 1},
            "criteria": {"extra": 1},
            "data_expiration_rule": {"extra": 1},
            "schedule": {"extra": 1},
            "paused": True,
        },
        "POST",
        "/groups/gi1/clusters/cn1/onlineArchives",
        None,
        {
            "dbName": "db_name-v",
            "collName": "coll_name-v",
            "collectionType": "TIMESERIES",
            "partitionFields": [{"k": "v"}],
            "dataProcessRegion": {"extra": 1},
            "criteria": {"extra": 1},
            "dataExpirationRule": {"extra": 1},
            "schedule": {"extra": 1},
            "paused": True,
        },
        "2023-01-01",
    ),
    (
        "get_online_archive",
        {"group_id": "gi1", "cluster_name": "cn1", "archive_id": "ai1"},
        "GET",
        "/groups/gi1/clusters/cn1/onlineArchives/ai1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_online_archive",
        {"group_id": "gi1", "cluster_name": "cn1", "archive_id": "ai1", "paused": True},
        "PATCH",
        "/groups/gi1/clusters/cn1/onlineArchives/ai1",
        None,
        {"paused": True},
        "2023-01-01",
    ),
    (
        "delete_online_archive",
        {"group_id": "gi1", "cluster_name": "cn1", "archive_id": "ai1"},
        "DELETE",
        "/groups/gi1/clusters/cn1/onlineArchives/ai1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_federated_databases",
        {"group_id": "gi1", "type": "ONLINE_ARCHIVE"},
        "GET",
        "/groups/gi1/dataFederation",
        {"type": "ONLINE_ARCHIVE"},
        None,
        "2023-01-01",
    ),
    (
        "create_federated_database",
        {
            "group_id": "gi1",
            "name": "name-v",
            "storage": {"extra": 1},
            "data_process_region": {"extra": 1},
            "cloud_provider_config": {"extra": 1},
            "skip_role_validation": True,
        },
        "POST",
        "/groups/gi1/dataFederation",
        {"skipRoleValidation": True},
        {
            "name": "name-v",
            "storage": {"extra": 1},
            "dataProcessRegion": {"extra": 1},
            "cloudProviderConfig": {"extra": 1},
        },
        "2023-01-01",
    ),
    (
        "get_federated_database",
        {"group_id": "gi1", "tenant_name": "tn1"},
        "GET",
        "/groups/gi1/dataFederation/tn1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_federated_database",
        {
            "group_id": "gi1",
            "tenant_name": "tn1",
            "name": "name-v",
            "storage": {"extra": 1},
            "data_process_region": {"extra": 1},
            "cloud_provider_config": {"extra": 1},
            "skip_role_validation": True,
        },
        "PATCH",
        "/groups/gi1/dataFederation/tn1",
        {"skipRoleValidation": True},
        {
            "name": "name-v",
            "storage": {"extra": 1},
            "dataProcessRegion": {"extra": 1},
            "cloudProviderConfig": {"extra": 1},
        },
        "2023-01-01",
    ),
    (
        "delete_federated_database",
        {"group_id": "gi1", "tenant_name": "tn1"},
        "DELETE",
        "/groups/gi1/dataFederation/tn1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_federated_database_limits",
        {"group_id": "gi1", "tenant_name": "tn1"},
        "GET",
        "/groups/gi1/dataFederation/tn1/limits",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_federated_database_limit",
        {"group_id": "gi1", "tenant_name": "tn1", "limit_name": "ln1"},
        "GET",
        "/groups/gi1/dataFederation/tn1/limits/ln1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "set_federated_database_limit",
        {
            "group_id": "gi1",
            "tenant_name": "tn1",
            "limit_name": "ln1",
            "value": 5,
            "overrun_policy": "BLOCK_AND_KILL",
        },
        "PATCH",
        "/groups/gi1/dataFederation/tn1/limits/ln1",
        None,
        {"value": 5, "overrunPolicy": "BLOCK_AND_KILL"},
        "2023-01-01",
    ),
    (
        "delete_federated_database_limit",
        {"group_id": "gi1", "tenant_name": "tn1", "limit_name": "ln1"},
        "DELETE",
        "/groups/gi1/dataFederation/tn1/limits/ln1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_federated_private_endpoints",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/privateNetworkSettings/endpointIds",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "create_federated_private_endpoint",
        {
            "group_id": "gi1",
            "endpoint_id": "endpoint_id-v",
            "provider": "AZURE",
            "region": "region-v",
            "comment": "comment-v",
            "customer_endpoint_dns_name": "customer_endpoint_dns_name-v",
            "customer_endpoint_ip_address": "customer_endpoint_ip_address-v",
            "azure_link_id": "azure_link_id-v",
        },
        "POST",
        "/groups/gi1/privateNetworkSettings/endpointIds",
        None,
        {
            "endpointId": "endpoint_id-v",
            "provider": "AZURE",
            "region": "region-v",
            "comment": "comment-v",
            "customerEndpointDNSName": "customer_endpoint_dns_name-v",
            "customerEndpointIPAddress": "customer_endpoint_ip_address-v",
            "azureLinkId": "azure_link_id-v",
        },
        "2023-01-01",
    ),
    (
        "get_federated_private_endpoint",
        {"group_id": "gi1", "endpoint_id": "ei1"},
        "GET",
        "/groups/gi1/privateNetworkSettings/endpointIds/ei1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "delete_federated_private_endpoint",
        {"group_id": "gi1", "endpoint_id": "ei1"},
        "DELETE",
        "/groups/gi1/privateNetworkSettings/endpointIds/ei1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_network_containers",
        {"group_id": "gi1", "provider_name": "GCP", "page_num": 2},
        "GET",
        "/groups/gi1/containers",
        {"pageNum": 2, "providerName": "GCP"},
        None,
        "2023-01-01",
    ),
    (
        "list_all_network_containers",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/containers/all",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "create_network_container",
        {"group_id": "gi1", "container": {"providerName": "x", "extra": 1}},
        "POST",
        "/groups/gi1/containers",
        None,
        {"providerName": "x", "extra": 1},
        "2023-01-01",
    ),
    (
        "get_network_container",
        {"group_id": "gi1", "container_id": "ci1"},
        "GET",
        "/groups/gi1/containers/ci1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_network_container",
        {
            "group_id": "gi1",
            "container_id": "ci1",
            "container": {"providerName": "x", "extra": 1},
        },
        "PATCH",
        "/groups/gi1/containers/ci1",
        None,
        {"providerName": "x", "extra": 1},
        "2023-01-01",
    ),
    (
        "delete_network_container",
        {"group_id": "gi1", "container_id": "ci1"},
        "DELETE",
        "/groups/gi1/containers/ci1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_network_peers",
        {"group_id": "gi1", "provider_name": "GCP", "page_num": 2},
        "GET",
        "/groups/gi1/peers",
        {"pageNum": 2, "providerName": "GCP"},
        None,
        "2023-01-01",
    ),
    (
        "create_network_peer",
        {"group_id": "gi1", "peer": {"providerName": "x", "extra": 1}},
        "POST",
        "/groups/gi1/peers",
        None,
        {"providerName": "x", "extra": 1},
        "2023-01-01",
    ),
    (
        "get_network_peer",
        {"group_id": "gi1", "peer_id": "pi1"},
        "GET",
        "/groups/gi1/peers/pi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_network_peer",
        {
            "group_id": "gi1",
            "peer_id": "pi1",
            "peer": {"providerName": "x", "extra": 1},
        },
        "PATCH",
        "/groups/gi1/peers/pi1",
        None,
        {"providerName": "x", "extra": 1},
        "2023-01-01",
    ),
    (
        "delete_network_peer",
        {"group_id": "gi1", "peer_id": "pi1"},
        "DELETE",
        "/groups/gi1/peers/pi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_private_endpoint_services",
        {"group_id": "gi1", "cloud_provider": "cp1"},
        "GET",
        "/groups/gi1/privateEndpoint/cp1/endpointService",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_private_endpoint_service",
        {
            "group_id": "gi1",
            "provider_name": "GCP",
            "region": "region-v",
            "port_mapping_enabled": True,
            "supported_remote_regions": ["a", "b"],
        },
        "POST",
        "/groups/gi1/privateEndpoint/endpointService",
        None,
        {
            "providerName": "GCP",
            "region": "region-v",
            "portMappingEnabled": True,
            "supportedRemoteRegions": ["a", "b"],
        },
        "2023-01-01",
    ),
    (
        "get_private_endpoint_service",
        {"group_id": "gi1", "cloud_provider": "cp1", "endpoint_service_id": "esi1"},
        "GET",
        "/groups/gi1/privateEndpoint/cp1/endpointService/esi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_private_endpoint_service",
        {
            "group_id": "gi1",
            "endpoint_service_id": "esi1",
            "cloud_provider": "AWS",
            "supported_remote_regions": ["a", "b"],
        },
        "PATCH",
        "/groups/gi1/privateEndpoint/endpointService/esi1",
        None,
        {"cloudProvider": "AWS", "supportedRemoteRegions": ["a", "b"]},
        "2023-01-01",
    ),
    (
        "delete_private_endpoint_service",
        {"group_id": "gi1", "cloud_provider": "cp1", "endpoint_service_id": "esi1"},
        "DELETE",
        "/groups/gi1/privateEndpoint/cp1/endpointService/esi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_private_endpoint",
        {
            "group_id": "gi1",
            "cloud_provider": "cp1",
            "endpoint_service_id": "esi1",
            "endpoint": {"extra": 1},
        },
        "POST",
        "/groups/gi1/privateEndpoint/cp1/endpointService/esi1/endpoint",
        None,
        {"extra": 1},
        "2023-01-01",
    ),
    (
        "get_private_endpoint",
        {
            "group_id": "gi1",
            "cloud_provider": "cp1",
            "endpoint_service_id": "esi1",
            "endpoint_id": "ei1",
        },
        "GET",
        "/groups/gi1/privateEndpoint/cp1/endpointService/esi1/endpoint/ei1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "delete_private_endpoint",
        {
            "group_id": "gi1",
            "cloud_provider": "cp1",
            "endpoint_service_id": "esi1",
            "endpoint_id": "ei1",
        },
        "DELETE",
        "/groups/gi1/privateEndpoint/cp1/endpointService/esi1/endpoint/ei1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_private_endpoint_regional_mode",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/privateEndpoint/regionalMode",
        None,
        None,
        "2023-01-01",
    ),
    (
        "set_private_endpoint_regional_mode",
        {"group_id": "gi1", "enabled": True},
        "PATCH",
        "/groups/gi1/privateEndpoint/regionalMode",
        None,
        {"enabled": True},
        "2023-01-01",
    ),
    (
        "get_audit_config",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/auditLog",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_audit_config",
        {"group_id": "gi1", "enabled": True},
        "PATCH",
        "/groups/gi1/auditLog",
        None,
        {"enabled": True},
        "2023-01-01",
    ),
    (
        "list_cloud_provider_access_roles",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/cloudProviderAccess",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_cloud_provider_access_role",
        {
            "group_id": "gi1",
            "provider_name": "GCP",
            "atlas_azure_app_id": "atlas_azure_app_id-v",
            "service_principal_id": "service_principal_id-v",
            "tenant_id": "tenant_id-v",
        },
        "POST",
        "/groups/gi1/cloudProviderAccess",
        None,
        {
            "providerName": "GCP",
            "atlasAzureAppId": "atlas_azure_app_id-v",
            "servicePrincipalId": "service_principal_id-v",
            "tenantId": "tenant_id-v",
        },
        "2023-01-01",
    ),
    (
        "get_cloud_provider_access_role",
        {"group_id": "gi1", "role_id": "ri1"},
        "GET",
        "/groups/gi1/cloudProviderAccess/ri1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "authorize_cloud_provider_access_role",
        {
            "group_id": "gi1",
            "role_id": "ri1",
            "provider_name": "GCP",
            "iam_assumed_role_arn": "iam_assumed_role_arn-v",
            "atlas_azure_app_id": "atlas_azure_app_id-v",
            "service_principal_id": "service_principal_id-v",
            "tenant_id": "tenant_id-v",
        },
        "PATCH",
        "/groups/gi1/cloudProviderAccess/ri1",
        None,
        {
            "providerName": "GCP",
            "iamAssumedRoleArn": "iam_assumed_role_arn-v",
            "atlasAzureAppId": "atlas_azure_app_id-v",
            "servicePrincipalId": "service_principal_id-v",
            "tenantId": "tenant_id-v",
        },
        "2023-01-01",
    ),
    (
        "deauthorize_cloud_provider_access_role",
        {"group_id": "gi1", "cloud_provider": "cp1", "role_id": "ri1"},
        "DELETE",
        "/groups/gi1/cloudProviderAccess/cp1/ri1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_encryption_at_rest",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/encryptionAtRest",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_encryption_at_rest",
        {"group_id": "gi1", "enabled_for_search_nodes": True},
        "PATCH",
        "/groups/gi1/encryptionAtRest",
        None,
        {"enabledForSearchNodes": True},
        "2023-01-01",
    ),
    (
        "list_encryption_private_endpoints",
        {"group_id": "gi1", "cloud_provider": "cp1", "page_num": 2},
        "GET",
        "/groups/gi1/encryptionAtRest/cp1/privateEndpoints",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "create_encryption_private_endpoint",
        {"group_id": "gi1", "cloud_provider": "cp1", "region_name": "region_name-v"},
        "POST",
        "/groups/gi1/encryptionAtRest/cp1/privateEndpoints",
        None,
        {"regionName": "region_name-v"},
        "2023-01-01",
    ),
    (
        "get_encryption_private_endpoint",
        {"group_id": "gi1", "cloud_provider": "cp1", "endpoint_id": "ei1"},
        "GET",
        "/groups/gi1/encryptionAtRest/cp1/privateEndpoints/ei1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "delete_encryption_private_endpoint",
        {"group_id": "gi1", "cloud_provider": "cp1", "endpoint_id": "ei1"},
        "DELETE",
        "/groups/gi1/encryptionAtRest/cp1/privateEndpoints/ei1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_user_security",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/userSecurity",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_user_security",
        {"group_id": "gi1", "customer_x509": {"cas": "pem"}},
        "PATCH",
        "/groups/gi1/userSecurity",
        None,
        {"customerX509": {"cas": "pem"}},
        "2023-01-01",
    ),
    (
        "verify_ldap_configuration",
        {
            "group_id": "gi1",
            "hostname": "hostname-v",
            "port": 5,
            "bind_username": "bind_username-v",
            "bind_password": "bind_password-v",
            "ca_certificate": "ca_certificate-v",
            "authz_query_template": "authz_query_template-v",
        },
        "POST",
        "/groups/gi1/userSecurity/ldap/verify",
        None,
        {
            "hostname": "hostname-v",
            "port": 5,
            "bindUsername": "bind_username-v",
            "bindPassword": "bind_password-v",
            "caCertificate": "ca_certificate-v",
            "authzQueryTemplate": "authz_query_template-v",
        },
        "2023-01-01",
    ),
    (
        "get_ldap_verification",
        {"group_id": "gi1", "request_id": "ri1"},
        "GET",
        "/groups/gi1/userSecurity/ldap/verify/ri1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "delete_ldap_user_dn_mapping",
        {"group_id": "gi1"},
        "DELETE",
        "/groups/gi1/userSecurity/ldap/userToDNMapping",
        None,
        None,
        "2023-01-01",
    ),
    (
        "disable_customer_x509",
        {"group_id": "gi1"},
        "DELETE",
        "/groups/gi1/userSecurity/customerX509",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_database_user_certs",
        {"group_id": "gi1", "username": "u1", "page_num": 2},
        "GET",
        "/groups/gi1/databaseUsers/u1/certs",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "list_integrations",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/integrations",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "get_integration",
        {"group_id": "gi1", "integration_type": "it1"},
        "GET",
        "/groups/gi1/integrations/it1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_integration",
        {"group_id": "gi1", "integration_type": "it1", "integration": {"extra": 1}},
        "POST",
        "/groups/gi1/integrations/it1",
        None,
        {"extra": 1},
        "2023-01-01",
    ),
    (
        "update_integration",
        {"group_id": "gi1", "integration_type": "it1", "integration": {"extra": 1}},
        "PUT",
        "/groups/gi1/integrations/it1",
        None,
        {"extra": 1},
        "2023-01-01",
    ),
    (
        "delete_integration",
        {"group_id": "gi1", "integration_type": "it1"},
        "DELETE",
        "/groups/gi1/integrations/it1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_log_integrations",
        {"group_id": "gi1", "integration_type": "integration_type-v", "page_num": 2},
        "GET",
        "/groups/gi1/logIntegrations",
        {"pageNum": 2, "integrationType": "integration_type-v"},
        None,
        "2025-03-12",
    ),
    (
        "create_log_integration",
        {"group_id": "gi1", "integration": {"type": "x", "extra": 1}},
        "POST",
        "/groups/gi1/logIntegrations",
        None,
        {"type": "x", "extra": 1},
        "2025-03-12",
    ),
    (
        "get_log_integration",
        {"group_id": "gi1", "integration_id": "ii1"},
        "GET",
        "/groups/gi1/logIntegrations/ii1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "update_log_integration",
        {
            "group_id": "gi1",
            "integration_id": "ii1",
            "integration": {"type": "x", "extra": 1},
        },
        "PUT",
        "/groups/gi1/logIntegrations/ii1",
        None,
        {"type": "x", "extra": 1},
        "2025-03-12",
    ),
    (
        "delete_log_integration",
        {"group_id": "gi1", "integration_id": "ii1"},
        "DELETE",
        "/groups/gi1/logIntegrations/ii1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_org_log_integrations",
        {"org_id": "oi1", "page_num": 2},
        "GET",
        "/orgs/oi1/logIntegrations",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "create_org_log_integration",
        {"org_id": "oi1", "integration": {"type": "x", "extra": 1}},
        "POST",
        "/orgs/oi1/logIntegrations",
        None,
        {"type": "x", "extra": 1},
        "2025-03-12",
    ),
    (
        "get_org_log_integration",
        {"org_id": "oi1", "integration_id": "ii1"},
        "GET",
        "/orgs/oi1/logIntegrations/ii1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "update_org_log_integration",
        {
            "org_id": "oi1",
            "integration_id": "ii1",
            "integration": {"type": "x", "extra": 1},
        },
        "PUT",
        "/orgs/oi1/logIntegrations/ii1",
        None,
        {"type": "x", "extra": 1},
        "2025-03-12",
    ),
    (
        "delete_org_log_integration",
        {"org_id": "oi1", "integration_id": "ii1"},
        "DELETE",
        "/orgs/oi1/logIntegrations/ii1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_metric_integrations",
        {
            "group_id": "gi1",
            "integration_type": "OTEL",
            "provider_type": "NEW_RELIC",
            "page_num": 2,
        },
        "GET",
        "/groups/gi1/metricIntegrations",
        {"pageNum": 2, "integrationType": "OTEL", "providerType": "NEW_RELIC"},
        None,
        "2025-03-12",
    ),
    (
        "create_metric_integration",
        {"group_id": "gi1", "integration": {"integrationType": "x", "extra": 1}},
        "POST",
        "/groups/gi1/metricIntegrations",
        None,
        {"integrationType": "x", "extra": 1},
        "2025-03-12",
    ),
    (
        "get_metric_integration",
        {"group_id": "gi1", "integration_id": "ii1"},
        "GET",
        "/groups/gi1/metricIntegrations/ii1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "update_metric_integration",
        {
            "group_id": "gi1",
            "integration_id": "ii1",
            "integration": {"integrationType": "x", "extra": 1},
        },
        "PUT",
        "/groups/gi1/metricIntegrations/ii1",
        None,
        {"integrationType": "x", "extra": 1},
        "2025-03-12",
    ),
    (
        "delete_metric_integration",
        {"group_id": "gi1", "integration_id": "ii1"},
        "DELETE",
        "/groups/gi1/metricIntegrations/ii1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "get_maintenance_window",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/maintenanceWindow",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_maintenance_window",
        {"group_id": "gi1", "day_of_week": 1},
        "PATCH",
        "/groups/gi1/maintenanceWindow",
        None,
        {"dayOfWeek": 1},
        "2023-01-01",
    ),
    (
        "reset_maintenance_window",
        {"group_id": "gi1"},
        "DELETE",
        "/groups/gi1/maintenanceWindow",
        None,
        None,
        "2023-01-01",
    ),
    (
        "toggle_maintenance_auto_defer",
        {"group_id": "gi1"},
        "POST",
        "/groups/gi1/maintenanceWindow/autoDefer",
        None,
        None,
        "2023-01-01",
    ),
    (
        "defer_maintenance",
        {"group_id": "gi1"},
        "POST",
        "/groups/gi1/maintenanceWindow/defer",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_org_maintenance_settings",
        {"org_id": "oi1"},
        "GET",
        "/orgs/oi1/maintenanceSettings",
        None,
        None,
        "2025-03-12",
    ),
    (
        "update_org_maintenance_settings",
        {"org_id": "oi1", "wave_assignment_mode": "ENV_TAG_MAPPING"},
        "PATCH",
        "/orgs/oi1/maintenanceSettings",
        None,
        {"waveAssignmentMode": "ENV_TAG_MAPPING"},
        "2025-03-12",
    ),
    (
        "reset_org_maintenance_settings",
        {"org_id": "oi1"},
        "POST",
        "/orgs/oi1/maintenanceSettings:reset",
        None,
        None,
        "2025-03-12",
    ),
    (
        "get_org_delegation_settings",
        {"org_id": "oi1"},
        "GET",
        "/orgs/oi1/delegationSettings",
        None,
        None,
        "2025-03-12",
    ),
    (
        "update_org_delegation_settings",
        {"org_id": "oi1", "delegated_mcp_access": "READ_ONLY"},
        "PATCH",
        "/orgs/oi1/delegationSettings",
        None,
        {"delegatedMcpAccess": "READ_ONLY"},
        "2025-03-12",
    ),
    (
        "get_project_settings",
        {"group_id": "gi1"},
        "GET",
        "/groups/gi1/settings",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_project_settings",
        {"group_id": "gi1", "is_data_explorer_enabled": False},
        "PATCH",
        "/groups/gi1/settings",
        None,
        {"isDataExplorerEnabled": False},
        "2023-01-01",
    ),
    (
        "migrate_project",
        {"group_id": "gi1", "destination_org_id": "destination_org_id-v"},
        "POST",
        "/groups/gi1:migrate",
        None,
        {"destinationOrgId": "destination_org_id-v"},
        "2024-05-30",
    ),
    (
        "list_migration_available_projects",
        {"org_id": "oi1"},
        "GET",
        "/orgs/oi1/liveMigrations/availableProjects",
        None,
        None,
        "2023-01-01",
    ),
    (
        "delete_migration_link_token",
        {"org_id": "oi1"},
        "DELETE",
        "/orgs/oi1/liveMigrations/linkTokens",
        None,
        None,
        "2023-01-01",
    ),
    (
        "validate_live_migration",
        {
            "group_id": "gi1",
            "source": {"clusterName": "x", "groupId": "x", "extra": 1},
            "destination": {"clusterName": "x", "groupId": "x", "extra": 1},
            "migration_hosts": ["a", "b"],
            "drop_enabled": True,
            "sharding": {"extra": 1},
        },
        "POST",
        "/groups/gi1/liveMigrations/validate",
        None,
        {
            "source": {"clusterName": "x", "groupId": "x", "extra": 1},
            "destination": {"clusterName": "x", "groupId": "x", "extra": 1},
            "migrationHosts": ["a", "b"],
            "dropEnabled": True,
            "sharding": {"extra": 1},
        },
        "2024-05-30",
    ),
    (
        "get_live_migration_validation",
        {"group_id": "gi1", "validation_id": "vi1"},
        "GET",
        "/groups/gi1/liveMigrations/validate/vi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_live_migration",
        {
            "group_id": "gi1",
            "source": {"clusterName": "x", "groupId": "x", "extra": 1},
            "destination": {"clusterName": "x", "groupId": "x", "extra": 1},
            "migration_hosts": ["a", "b"],
            "drop_enabled": True,
            "sharding": {"extra": 1},
        },
        "POST",
        "/groups/gi1/liveMigrations",
        None,
        {
            "source": {"clusterName": "x", "groupId": "x", "extra": 1},
            "destination": {"clusterName": "x", "groupId": "x", "extra": 1},
            "migrationHosts": ["a", "b"],
            "dropEnabled": True,
            "sharding": {"extra": 1},
        },
        "2024-05-30",
    ),
    (
        "get_live_migration",
        {"group_id": "gi1", "live_migration_id": "lmi1"},
        "GET",
        "/groups/gi1/liveMigrations/lmi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "cutover_live_migration",
        {"group_id": "gi1", "live_migration_id": "lmi1"},
        "PUT",
        "/groups/gi1/liveMigrations/lmi1/cutover",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_org_api_keys",
        {"org_id": "oi1", "page_num": 2},
        "GET",
        "/orgs/oi1/apiKeys",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "create_org_api_key",
        {"org_id": "oi1", "description": "description-v", "roles": ["ORG_READ_ONLY"]},
        "POST",
        "/orgs/oi1/apiKeys",
        None,
        {"desc": "description-v", "roles": ["ORG_READ_ONLY"]},
        "2023-01-01",
    ),
    (
        "get_org_api_key",
        {"org_id": "oi1", "api_user_id": "aui1"},
        "GET",
        "/orgs/oi1/apiKeys/aui1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_org_api_key",
        {"org_id": "oi1", "api_user_id": "aui1", "description": "ci"},
        "PATCH",
        "/orgs/oi1/apiKeys/aui1",
        None,
        {"desc": "ci"},
        "2023-01-01",
    ),
    (
        "delete_org_api_key",
        {"org_id": "oi1", "api_user_id": "aui1"},
        "DELETE",
        "/orgs/oi1/apiKeys/aui1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_api_key_access_list",
        {"org_id": "oi1", "api_user_id": "aui1", "page_num": 2},
        "GET",
        "/orgs/oi1/apiKeys/aui1/accessList",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "add_api_key_access_entries",
        {
            "org_id": "oi1",
            "api_user_id": "aui1",
            "entries": [{"ip_address": "10.0.0.1"}, {"cidr_block": "10.1.0.0/16"}],
        },
        "POST",
        "/orgs/oi1/apiKeys/aui1/accessList",
        None,
        [{"ipAddress": "10.0.0.1"}, {"cidrBlock": "10.1.0.0/16"}],
        "2023-01-01",
    ),
    (
        "get_api_key_access_entry",
        {"org_id": "oi1", "api_user_id": "aui1", "ip_address": "ia1"},
        "GET",
        "/orgs/oi1/apiKeys/aui1/accessList/ia1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "delete_api_key_access_entry",
        {"org_id": "oi1", "api_user_id": "aui1", "ip_address": "ia1"},
        "DELETE",
        "/orgs/oi1/apiKeys/aui1/accessList/ia1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_project_api_keys",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/apiKeys",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "create_project_api_key",
        {"group_id": "gi1", "description": "description-v", "roles": ["a", "b"]},
        "POST",
        "/groups/gi1/apiKeys",
        None,
        {"desc": "description-v", "roles": ["a", "b"]},
        "2023-01-01",
    ),
    (
        "assign_project_api_key",
        {
            "group_id": "gi1",
            "api_user_id": "aui1",
            "org_id": "org_id-v",
            "roles": ["a", "b"],
        },
        "POST",
        "/groups/gi1/apiKeys/aui1",
        None,
        [{"roles": ["a", "b"]}],
        "2023-01-01",
    ),
    (
        "update_project_api_key_roles",
        {"group_id": "gi1", "api_user_id": "aui1", "roles": ["GROUP_READ_ONLY"]},
        "PATCH",
        "/groups/gi1/apiKeys/aui1",
        None,
        {"roles": ["GROUP_READ_ONLY"]},
        "2023-01-01",
    ),
    (
        "remove_project_api_key",
        {"group_id": "gi1", "api_user_id": "aui1"},
        "DELETE",
        "/groups/gi1/apiKeys/aui1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_org_service_accounts",
        {"org_id": "oi1", "include_system_managed": True, "page_num": 2},
        "GET",
        "/orgs/oi1/serviceAccounts",
        {"pageNum": 2, "includeSystemManaged": True},
        None,
        "2024-08-05",
    ),
    (
        "create_org_service_account",
        {
            "org_id": "oi1",
            "name": "name-v",
            "description": "description-v",
            "roles": ["ORG_READ_ONLY"],
            "secret_expires_after_hours": 8,
            "without_initial_secret": True,
        },
        "POST",
        "/orgs/oi1/serviceAccounts",
        None,
        {
            "name": "name-v",
            "description": "description-v",
            "roles": ["ORG_READ_ONLY"],
            "secretExpiresAfterHours": 8,
            "withoutInitialSecret": True,
        },
        "2024-08-05",
    ),
    (
        "get_org_service_account",
        {"org_id": "oi1", "client_id": "ci1"},
        "GET",
        "/orgs/oi1/serviceAccounts/ci1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "update_org_service_account",
        {"org_id": "oi1", "client_id": "ci1", "name": "ci"},
        "PATCH",
        "/orgs/oi1/serviceAccounts/ci1",
        None,
        {"name": "ci"},
        "2024-08-05",
    ),
    (
        "delete_org_service_account",
        {"org_id": "oi1", "client_id": "ci1"},
        "DELETE",
        "/orgs/oi1/serviceAccounts/ci1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "list_org_service_account_access_list",
        {"org_id": "oi1", "client_id": "ci1", "page_num": 2},
        "GET",
        "/orgs/oi1/serviceAccounts/ci1/accessList",
        {"pageNum": 2},
        None,
        "2024-08-05",
    ),
    (
        "add_org_service_account_access_entries",
        {
            "org_id": "oi1",
            "client_id": "ci1",
            "entries": [{"ip_address": "10.0.0.1"}, {"cidr_block": "10.1.0.0/16"}],
        },
        "POST",
        "/orgs/oi1/serviceAccounts/ci1/accessList",
        None,
        [{"ipAddress": "10.0.0.1"}, {"cidrBlock": "10.1.0.0/16"}],
        "2024-08-05",
    ),
    (
        "delete_org_service_account_access_entry",
        {"org_id": "oi1", "client_id": "ci1", "ip_address": "ia1"},
        "DELETE",
        "/orgs/oi1/serviceAccounts/ci1/accessList/ia1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "create_org_service_account_secret",
        {"org_id": "oi1", "client_id": "ci1", "secret_expires_after_hours": 8},
        "POST",
        "/orgs/oi1/serviceAccounts/ci1/secrets",
        None,
        {"secretExpiresAfterHours": 8},
        "2024-08-05",
    ),
    (
        "delete_org_service_account_secret",
        {"org_id": "oi1", "client_id": "ci1", "secret_id": "si1"},
        "DELETE",
        "/orgs/oi1/serviceAccounts/ci1/secrets/si1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "list_org_service_account_projects",
        {"org_id": "oi1", "client_id": "ci1", "page_num": 2},
        "GET",
        "/orgs/oi1/serviceAccounts/ci1/groups",
        {"pageNum": 2},
        None,
        "2024-08-05",
    ),
    (
        "list_project_service_accounts",
        {"group_id": "gi1", "include_system_managed": True, "page_num": 2},
        "GET",
        "/groups/gi1/serviceAccounts",
        {"pageNum": 2, "includeSystemManaged": True},
        None,
        "2024-08-05",
    ),
    (
        "create_project_service_account",
        {
            "group_id": "gi1",
            "name": "name-v",
            "description": "description-v",
            "roles": ["a", "b"],
            "secret_expires_after_hours": 8,
            "without_initial_secret": True,
        },
        "POST",
        "/groups/gi1/serviceAccounts",
        None,
        {
            "name": "name-v",
            "description": "description-v",
            "roles": ["a", "b"],
            "secretExpiresAfterHours": 8,
            "withoutInitialSecret": True,
        },
        "2024-08-05",
    ),
    (
        "get_project_service_account",
        {"group_id": "gi1", "client_id": "ci1"},
        "GET",
        "/groups/gi1/serviceAccounts/ci1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "update_project_service_account",
        {"group_id": "gi1", "client_id": "ci1", "name": "ci"},
        "PATCH",
        "/groups/gi1/serviceAccounts/ci1",
        None,
        {"name": "ci"},
        "2024-08-05",
    ),
    (
        "delete_project_service_account",
        {"group_id": "gi1", "client_id": "ci1"},
        "DELETE",
        "/groups/gi1/serviceAccounts/ci1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "list_project_service_account_access_list",
        {"group_id": "gi1", "client_id": "ci1", "page_num": 2},
        "GET",
        "/groups/gi1/serviceAccounts/ci1/accessList",
        {"pageNum": 2},
        None,
        "2024-08-05",
    ),
    (
        "add_project_service_account_access_entries",
        {
            "group_id": "gi1",
            "client_id": "ci1",
            "entries": [{"ip_address": "10.0.0.1"}, {"cidr_block": "10.1.0.0/16"}],
        },
        "POST",
        "/groups/gi1/serviceAccounts/ci1/accessList",
        None,
        [{"ipAddress": "10.0.0.1"}, {"cidrBlock": "10.1.0.0/16"}],
        "2024-08-05",
    ),
    (
        "delete_project_service_account_access_entry",
        {"group_id": "gi1", "client_id": "ci1", "ip_address": "ia1"},
        "DELETE",
        "/groups/gi1/serviceAccounts/ci1/accessList/ia1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "create_project_service_account_secret",
        {"group_id": "gi1", "client_id": "ci1", "secret_expires_after_hours": 8},
        "POST",
        "/groups/gi1/serviceAccounts/ci1/secrets",
        None,
        {"secretExpiresAfterHours": 8},
        "2024-08-05",
    ),
    (
        "delete_project_service_account_secret",
        {"group_id": "gi1", "client_id": "ci1", "secret_id": "si1"},
        "DELETE",
        "/groups/gi1/serviceAccounts/ci1/secrets/si1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "assign_project_service_account",
        {
            "group_id": "gi1",
            "client_id": "ci1",
            "org_id": "org_id-v",
            "roles": ["a", "b"],
        },
        "POST",
        "/groups/gi1/serviceAccounts/ci1:invite",
        None,
        {"roles": ["a", "b"]},
        "2024-08-05",
    ),
    (
        "list_invoice_reports",
        {"org_id": "oi1", "invoice_id": "ii1", "page_num": 2},
        "GET",
        "/orgs/oi1/invoices/ii1/reports",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "create_invoice_report",
        {
            "org_id": "oi1",
            "invoice_id": "ii1",
            "report_type": "FOCUS",
            "report_format": "CSV",
            "format_spec_version": "format_spec_version-v",
        },
        "POST",
        "/orgs/oi1/invoices/ii1/reports",
        None,
        {
            "reportType": "FOCUS",
            "reportFormat": "CSV",
            "formatSpecVersion": "format_spec_version-v",
        },
        "2025-03-12",
    ),
    (
        "get_invoice_report",
        {"org_id": "oi1", "invoice_id": "ii1", "report_id": "ri1"},
        "GET",
        "/orgs/oi1/invoices/ii1/reports/ri1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "get_associated_invoices",
        {"org_id": "oi1", "month": 5, "year": 2000, "include_linked_orgs": True},
        "GET",
        "/orgs/oi1/associatedInvoices",
        {"month": 5, "year": 2000, "includeLinkedOrgs": True},
        None,
        "2025-03-12",
    ),
    (
        "list_resource_policies",
        {"org_id": "oi1"},
        "GET",
        "/orgs/oi1/resourcePolicies",
        None,
        None,
        "2024-08-05",
    ),
    (
        "create_resource_policy",
        {
            "org_id": "oi1",
            "name": "name-v",
            "description": "description-v",
            "policies": [{"k": "v"}],
        },
        "POST",
        "/orgs/oi1/resourcePolicies",
        None,
        {"name": "name-v", "description": "description-v", "policies": [{"k": "v"}]},
        "2024-08-05",
    ),
    (
        "validate_resource_policy",
        {
            "org_id": "oi1",
            "name": "name-v",
            "description": "description-v",
            "policies": [{"k": "v"}],
        },
        "POST",
        "/orgs/oi1/resourcePolicies:validate",
        None,
        {"name": "name-v", "description": "description-v", "policies": [{"k": "v"}]},
        "2024-08-05",
    ),
    (
        "get_resource_policy",
        {"org_id": "oi1", "resource_policy_id": "rpi1"},
        "GET",
        "/orgs/oi1/resourcePolicies/rpi1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "update_resource_policy",
        {"org_id": "oi1", "resource_policy_id": "rpi1", "name": "p"},
        "PATCH",
        "/orgs/oi1/resourcePolicies/rpi1",
        None,
        {"name": "p"},
        "2024-08-05",
    ),
    (
        "delete_resource_policy",
        {"org_id": "oi1", "resource_policy_id": "rpi1"},
        "DELETE",
        "/orgs/oi1/resourcePolicies/rpi1",
        None,
        None,
        "2024-08-05",
    ),
    (
        "list_non_compliant_resources",
        {"org_id": "oi1"},
        "GET",
        "/orgs/oi1/nonCompliantResources",
        None,
        None,
        "2024-08-05",
    ),
    (
        "list_rate_limits",
        {
            "group_id": "group_id-v",
            "org_id": "org_id-v",
            "user_id": "user_id-v",
            "ip_address": "ip_address-v",
            "name": "name-v",
            "endpoint_path": "endpoint_path-v",
            "page_num": 2,
        },
        "GET",
        "/rateLimits",
        {
            "pageNum": 2,
            "groupId": "group_id-v",
            "orgId": "org_id-v",
            "userId": "user_id-v",
            "ipAddress": "ip_address-v",
            "name": "name-v",
            "endpointPath": "endpoint_path-v",
        },
        None,
        "2025-03-12",
    ),
    (
        "get_rate_limit",
        {
            "endpoint_set_id": "esi1",
            "group_id": "group_id-v",
            "org_id": "org_id-v",
            "user_id": "user_id-v",
            "ip_address": "ip_address-v",
        },
        "GET",
        "/rateLimits/esi1",
        {
            "groupId": "group_id-v",
            "orgId": "org_id-v",
            "userId": "user_id-v",
            "ipAddress": "ip_address-v",
        },
        None,
        "2025-03-12",
    ),
    (
        "list_stream_workspaces",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/streams",
        {"pageNum": 2},
        None,
        "2023-02-01",
    ),
    (
        "get_stream_workspace",
        {"group_id": "gi1", "workspace_name": "wn1", "include_connections": True},
        "GET",
        "/groups/gi1/streams/wn1",
        {"includeConnections": True},
        None,
        "2023-02-01",
    ),
    (
        "create_stream_workspace",
        {
            "group_id": "gi1",
            "name": "name-v",
            "data_process_region": {"cloudProvider": "x", "region": "x", "extra": 1},
            "stream_config": {"extra": 1},
            "failover_regions": [{"k": "v"}],
            "sample_connections": {"extra": 1},
        },
        "POST",
        "/groups/gi1/streams",
        None,
        {
            "name": "name-v",
            "dataProcessRegion": {"cloudProvider": "x", "region": "x", "extra": 1},
            "streamConfig": {"extra": 1},
            "failoverRegions": [{"k": "v"}],
            "sampleConnections": {"extra": 1},
        },
        "2023-02-01",
    ),
    (
        "create_sample_stream_workspace",
        {
            "group_id": "gi1",
            "name": "name-v",
            "data_process_region": {"cloudProvider": "x", "region": "x", "extra": 1},
            "stream_config": {"extra": 1},
        },
        "POST",
        "/groups/gi1/streams:withSampleConnections",
        None,
        {
            "name": "name-v",
            "dataProcessRegion": {"cloudProvider": "x", "region": "x", "extra": 1},
            "streamConfig": {"extra": 1},
        },
        "2024-08-05",
    ),
    (
        "update_stream_workspace",
        {"group_id": "gi1", "workspace_name": "wn1", "region": "VIRGINIA_USA"},
        "PATCH",
        "/groups/gi1/streams/wn1",
        None,
        {"region": "VIRGINIA_USA"},
        "2023-02-01",
    ),
    (
        "delete_stream_workspace",
        {"group_id": "gi1", "workspace_name": "wn1"},
        "DELETE",
        "/groups/gi1/streams/wn1",
        None,
        None,
        "2023-02-01",
    ),
    (
        "list_stream_connections",
        {"group_id": "gi1", "workspace_name": "wn1", "page_num": 2},
        "GET",
        "/groups/gi1/streams/wn1/connections",
        {"pageNum": 2},
        None,
        "2023-02-01",
    ),
    (
        "get_stream_connection",
        {"group_id": "gi1", "workspace_name": "wn1", "connection_name": "cn1"},
        "GET",
        "/groups/gi1/streams/wn1/connections/cn1",
        None,
        None,
        "2023-02-01",
    ),
    (
        "create_stream_connection",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "connection": {"type": "x", "extra": 1},
        },
        "POST",
        "/groups/gi1/streams/wn1/connections",
        None,
        {"type": "x", "extra": 1},
        "2023-02-01",
    ),
    (
        "update_stream_connection",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "connection_name": "cn1",
            "connection": {"type": "x", "extra": 1},
        },
        "PATCH",
        "/groups/gi1/streams/wn1/connections/cn1",
        None,
        {"type": "x", "extra": 1},
        "2023-02-01",
    ),
    (
        "delete_stream_connection",
        {"group_id": "gi1", "workspace_name": "wn1", "connection_name": "cn1"},
        "DELETE",
        "/groups/gi1/streams/wn1/connections/cn1",
        None,
        None,
        "2023-02-01",
    ),
    (
        "list_stream_failover_connections",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "connection_name": "cn1",
            "page_num": 2,
        },
        "GET",
        "/groups/gi1/streams/wn1/connections/cn1/failoverConnections",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_stream_failover_connection",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "connection_name": "cn1",
            "failover_connection_id": "fci1",
        },
        "GET",
        "/groups/gi1/streams/wn1/connections/cn1/failoverConnections/fci1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "create_stream_failover_connection",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "connection_name": "cn1",
            "connection": {"type": "x", "extra": 1},
        },
        "POST",
        "/groups/gi1/streams/wn1/connections/cn1/failoverConnections",
        None,
        {"type": "x", "extra": 1},
        "2025-03-12",
    ),
    (
        "update_stream_failover_connection",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "connection_name": "cn1",
            "failover_connection_id": "fci1",
            "connection": {"type": "x", "extra": 1},
        },
        "PATCH",
        "/groups/gi1/streams/wn1/connections/cn1/failoverConnections/fci1",
        None,
        {"type": "x", "extra": 1},
        "2025-03-12",
    ),
    (
        "delete_stream_failover_connection",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "connection_name": "cn1",
            "failover_connection_id": "fci1",
        },
        "DELETE",
        "/groups/gi1/streams/wn1/connections/cn1/failoverConnections/fci1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_stream_processors",
        {"group_id": "gi1", "workspace_name": "wn1", "page_num": 2},
        "GET",
        "/groups/gi1/streams/wn1/processors",
        {"pageNum": 2},
        None,
        "2024-05-30",
    ),
    (
        "get_stream_processor",
        {"group_id": "gi1", "workspace_name": "wn1", "processor_name": "pn1"},
        "GET",
        "/groups/gi1/streams/wn1/processor/pn1",
        None,
        None,
        "2024-05-30",
    ),
    (
        "create_stream_processor",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "name": "name-v",
            "pipeline": [{"k": "v"}],
            "options": {"extra": 1},
            "tier": "SP50",
            "failover_enabled": True,
        },
        "POST",
        "/groups/gi1/streams/wn1/processor",
        None,
        {
            "name": "name-v",
            "pipeline": [{"k": "v"}],
            "options": {"extra": 1},
            "tier": "SP50",
            "failoverEnabled": True,
        },
        "2024-05-30",
    ),
    (
        "update_stream_processor",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "processor_name": "pn1",
            "tier": "SP10",
        },
        "PATCH",
        "/groups/gi1/streams/wn1/processor/pn1",
        None,
        {"tier": "SP10"},
        "2024-05-30",
    ),
    (
        "delete_stream_processor",
        {"group_id": "gi1", "workspace_name": "wn1", "processor_name": "pn1"},
        "DELETE",
        "/groups/gi1/streams/wn1/processor/pn1",
        None,
        None,
        "2024-05-30",
    ),
    (
        "start_stream_processor",
        {"group_id": "gi1", "workspace_name": "wn1", "processor_name": "pn1"},
        "POST",
        "/groups/gi1/streams/wn1/processor/pn1:start",
        None,
        None,
        "2024-05-30",
    ),
    (
        "start_stream_processor_with_options",
        {
            "group_id": "gi1",
            "workspace_name": "wn1",
            "processor_name": "pn1",
            "tier": "SP50",
            "start_at_operation_time": "start_at_operation_time-v",
            "resume_from_checkpoint": True,
            "autoscaling": {"extra": 1},
            "failover": {"extra": 1},
        },
        "POST",
        "/groups/gi1/streams/wn1/processor/pn1:startWith",
        None,
        {
            "tier": "SP50",
            "startAtOperationTime": "start_at_operation_time-v",
            "resumeFromCheckpoint": True,
            "autoscaling": {"extra": 1},
            "failover": {"extra": 1},
        },
        "2025-03-12",
    ),
    (
        "stop_stream_processor",
        {"group_id": "gi1", "workspace_name": "wn1", "processor_name": "pn1"},
        "POST",
        "/groups/gi1/streams/wn1/processor/pn1:stop",
        None,
        None,
        "2024-05-30",
    ),
    (
        "get_stream_account_details",
        {"group_id": "gi1", "cloud_provider": "gcp", "region_name": "region_name-v"},
        "GET",
        "/groups/gi1/streams/accountDetails",
        {"cloudProvider": "gcp", "regionName": "region_name-v"},
        None,
        "2024-11-13",
    ),
    (
        "list_stream_private_link_connections",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/streams/privateLinkConnections",
        {"pageNum": 2},
        None,
        "2023-02-01",
    ),
    (
        "get_stream_private_link_connection",
        {"group_id": "gi1", "connection_id": "ci1"},
        "GET",
        "/groups/gi1/streams/privateLinkConnections/ci1",
        None,
        None,
        "2023-02-01",
    ),
    (
        "create_stream_private_link_connection",
        {
            "group_id": "gi1",
            "provider": "AWS",
            "vendor": "MSK",
            "arn": "arn:aws:kafka:x",
        },
        "POST",
        "/groups/gi1/streams/privateLinkConnections",
        None,
        {"provider": "AWS", "vendor": "MSK", "arn": "arn:aws:kafka:x"},
        "2023-02-01",
    ),
    (
        "update_stream_private_link_connection",
        {"group_id": "gi1", "connection_id": "ci1", "dns_domain": "dns_domain-v"},
        "PATCH",
        "/groups/gi1/streams/privateLinkConnections/ci1",
        None,
        {"dnsDomain": "dns_domain-v"},
        "2025-03-12",
    ),
    (
        "delete_stream_private_link_connection",
        {"group_id": "gi1", "connection_id": "ci1"},
        "DELETE",
        "/groups/gi1/streams/privateLinkConnections/ci1",
        None,
        None,
        "2023-02-01",
    ),
    (
        "list_stream_vpc_peering_connections",
        {
            "group_id": "gi1",
            "requester_account_id": "requester_account_id-v",
            "page_num": 2,
        },
        "GET",
        "/groups/gi1/streams/vpcPeeringConnections",
        {"pageNum": 2, "requesterAccountId": "requester_account_id-v"},
        None,
        "2023-02-01",
    ),
    (
        "list_active_stream_vpc_peering_connections",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/streams/activeVpcPeeringConnections",
        {"pageNum": 2},
        None,
        "2024-11-13",
    ),
    (
        "accept_stream_vpc_peering_connection",
        {
            "group_id": "gi1",
            "peering_id": "pi1",
            "requester_account_id": "requester_account_id-v",
            "requester_vpc_id": "requester_vpc_id-v",
        },
        "POST",
        "/groups/gi1/streams/vpcPeeringConnections/pi1:accept",
        None,
        {
            "requesterAccountId": "requester_account_id-v",
            "requesterVpcId": "requester_vpc_id-v",
        },
        "2023-02-01",
    ),
    (
        "reject_stream_vpc_peering_connection",
        {"group_id": "gi1", "peering_id": "pi1"},
        "POST",
        "/groups/gi1/streams/vpcPeeringConnections/pi1:reject",
        None,
        None,
        "2023-02-01",
    ),
    (
        "delete_stream_vpc_peering_connection",
        {"group_id": "gi1", "peering_id": "pi1"},
        "DELETE",
        "/groups/gi1/streams/vpcPeeringConnections/pi1",
        None,
        None,
        "2023-02-01",
    ),
    (
        "list_stream_workspace_private_endpoints",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/streamsWorkspacePrivateEndpoints",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_stream_workspace_private_endpoint",
        {"group_id": "gi1", "endpoint_id": "ei1"},
        "GET",
        "/groups/gi1/streamsWorkspacePrivateEndpoints/ei1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "create_stream_workspace_private_endpoint",
        {
            "group_id": "gi1",
            "endpoint_id": "endpoint_id-v",
            "region": "region-v",
            "customer_dns_name": "customer_dns_name-v",
        },
        "POST",
        "/groups/gi1/streamsWorkspacePrivateEndpoints",
        None,
        {
            "id": "endpoint_id-v",
            "region": "region-v",
            "customerDnsName": "customer_dns_name-v",
        },
        "2025-03-12",
    ),
    (
        "delete_stream_workspace_private_endpoint",
        {"group_id": "gi1", "endpoint_id": "ei1"},
        "DELETE",
        "/groups/gi1/streamsWorkspacePrivateEndpoints/ei1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "get_org_federation_settings",
        {"org_id": "oi1"},
        "GET",
        "/orgs/oi1/federationSettings",
        None,
        None,
        "2023-01-01",
    ),
    (
        "delete_federation_settings",
        {"federation_settings_id": "fsi1"},
        "DELETE",
        "/federationSettings/fsi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_federation_org_configs",
        {"federation_settings_id": "fsi1", "page_num": 2},
        "GET",
        "/federationSettings/fsi1/connectedOrgConfigs",
        {"pageNum": 2},
        None,
        "2023-01-01",
    ),
    (
        "get_federation_org_config",
        {"federation_settings_id": "fsi1", "org_id": "oi1"},
        "GET",
        "/federationSettings/fsi1/connectedOrgConfigs/oi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "update_federation_org_config",
        {
            "federation_settings_id": "fsi1",
            "org_id": "oi1",
            "domain_restriction_enabled": True,
            "domain_allow_list": ["example.com"],
        },
        "PATCH",
        "/federationSettings/fsi1/connectedOrgConfigs/oi1",
        None,
        {"domainRestrictionEnabled": True, "domainAllowList": ["example.com"]},
        "2023-01-01",
    ),
    (
        "remove_federation_org_config",
        {"federation_settings_id": "fsi1", "org_id": "oi1"},
        "DELETE",
        "/federationSettings/fsi1/connectedOrgConfigs/oi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_federation_role_mappings",
        {"federation_settings_id": "fsi1", "org_id": "oi1"},
        "GET",
        "/federationSettings/fsi1/connectedOrgConfigs/oi1/roleMappings",
        None,
        None,
        "2023-01-01",
    ),
    (
        "get_federation_role_mapping",
        {"federation_settings_id": "fsi1", "org_id": "oi1", "role_mapping_id": "rmi1"},
        "GET",
        "/federationSettings/fsi1/connectedOrgConfigs/oi1/roleMappings/rmi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_federation_role_mapping",
        {
            "federation_settings_id": "fsi1",
            "org_id": "oi1",
            "external_group_name": "external_group_name-v",
            "role_assignments": [{"k": "v"}],
        },
        "POST",
        "/federationSettings/fsi1/connectedOrgConfigs/oi1/roleMappings",
        None,
        {"externalGroupName": "external_group_name-v", "roleAssignments": [{"k": "v"}]},
        "2023-01-01",
    ),
    (
        "update_federation_role_mapping",
        {
            "federation_settings_id": "fsi1",
            "org_id": "oi1",
            "role_mapping_id": "rmi1",
            "external_group_name": "external_group_name-v",
            "role_assignments": [{"k": "v"}],
        },
        "PUT",
        "/federationSettings/fsi1/connectedOrgConfigs/oi1/roleMappings/rmi1",
        None,
        {"externalGroupName": "external_group_name-v", "roleAssignments": [{"k": "v"}]},
        "2023-01-01",
    ),
    (
        "delete_federation_role_mapping",
        {"federation_settings_id": "fsi1", "org_id": "oi1", "role_mapping_id": "rmi1"},
        "DELETE",
        "/federationSettings/fsi1/connectedOrgConfigs/oi1/roleMappings/rmi1",
        None,
        None,
        "2023-01-01",
    ),
    (
        "list_identity_providers",
        {
            "federation_settings_id": "fsi1",
            "protocol": ["SAML"],
            "idp_type": ["WORKFORCE"],
            "page_num": 2,
        },
        "GET",
        "/federationSettings/fsi1/identityProviders",
        {"pageNum": 2, "protocol": ["SAML"], "idpType": ["WORKFORCE"]},
        None,
        "2023-01-01",
    ),
    (
        "get_identity_provider",
        {"federation_settings_id": "fsi1", "identity_provider_id": "ipi1"},
        "GET",
        "/federationSettings/fsi1/identityProviders/ipi1",
        None,
        None,
        "2023-11-15",
    ),
    (
        "get_identity_provider_metadata",
        {"federation_settings_id": "fsi1", "identity_provider_id": "ipi1"},
        "GET",
        "/federationSettings/fsi1/identityProviders/ipi1/metadata.xml",
        None,
        None,
        "2023-01-01",
    ),
    (
        "create_identity_provider",
        {
            "federation_settings_id": "fsi1",
            "identity_provider": {"protocol": "x", "idpType": "x", "extra": 1},
        },
        "POST",
        "/federationSettings/fsi1/identityProviders",
        None,
        {"protocol": "x", "idpType": "x", "extra": 1},
        "2023-11-15",
    ),
    (
        "update_identity_provider",
        {
            "federation_settings_id": "fsi1",
            "identity_provider_id": "ipi1",
            "identity_provider": {"extra": 1},
        },
        "PATCH",
        "/federationSettings/fsi1/identityProviders/ipi1",
        None,
        {"extra": 1},
        "2023-11-15",
    ),
    (
        "delete_identity_provider",
        {"federation_settings_id": "fsi1", "identity_provider_id": "ipi1"},
        "DELETE",
        "/federationSettings/fsi1/identityProviders/ipi1",
        None,
        None,
        "2023-11-15",
    ),
    (
        "revoke_identity_provider_jwks",
        {"federation_settings_id": "fsi1", "identity_provider_id": "ipi1"},
        "DELETE",
        "/federationSettings/fsi1/identityProviders/ipi1/jwks",
        None,
        None,
        "2023-11-15",
    ),
    (
        "list_project_mcp_configs",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/mcpConfigs",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_project_mcp_config",
        {"group_id": "gi1", "mcp_config_id": "mci1"},
        "GET",
        "/groups/gi1/mcpConfigs/mci1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "create_project_mcp_config",
        {
            "group_id": "gi1",
            "mcp_config_name": "mcp_config_name-v",
            "roles": ["a", "b"],
            "ip_access_list": [{"k": "v"}],
        },
        "POST",
        "/groups/gi1/mcpConfigs",
        None,
        {
            "mcpConfigName": "mcp_config_name-v",
            "roles": ["a", "b"],
            "ipAccessList": [{"k": "v"}],
        },
        "2025-03-12",
    ),
    (
        "update_project_mcp_config",
        {"group_id": "gi1", "mcp_config_id": "mci1", "mcp_config_name": "ops"},
        "PATCH",
        "/groups/gi1/mcpConfigs/mci1",
        None,
        {"mcpConfigName": "ops"},
        "2025-03-12",
    ),
    (
        "delete_project_mcp_config",
        {"group_id": "gi1", "mcp_config_id": "mci1", "cascading": True},
        "DELETE",
        "/groups/gi1/mcpConfigs/mci1",
        {"cascading": True},
        None,
        "2025-03-12",
    ),
    (
        "list_project_mcp_config_secrets",
        {"group_id": "gi1", "mcp_config_id": "mci1", "page_num": 2},
        "GET",
        "/groups/gi1/mcpConfigs/mci1/secrets",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_project_mcp_config_secret",
        {"group_id": "gi1", "mcp_config_id": "mci1", "secret_id": "si1"},
        "GET",
        "/groups/gi1/mcpConfigs/mci1/secrets/si1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "create_project_mcp_config_secret",
        {"group_id": "gi1", "mcp_config_id": "mci1", "secret_expires_after_hours": 5},
        "POST",
        "/groups/gi1/mcpConfigs/mci1/secrets",
        None,
        {"secretExpiresAfterHours": 5},
        "2025-03-12",
    ),
    (
        "delete_project_mcp_config_secret",
        {"group_id": "gi1", "mcp_config_id": "mci1", "secret_id": "si1"},
        "DELETE",
        "/groups/gi1/mcpConfigs/mci1/secrets/si1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_org_mcp_configs",
        {"org_id": "oi1", "page_num": 2},
        "GET",
        "/orgs/oi1/mcpConfigs",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_org_mcp_config",
        {"org_id": "oi1", "mcp_config_id": "mci1"},
        "GET",
        "/orgs/oi1/mcpConfigs/mci1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "create_org_mcp_config",
        {
            "org_id": "oi1",
            "mcp_config_name": "mcp_config_name-v",
            "roles": ["ORG_READ_ONLY"],
            "ip_access_list": [{"k": "v"}],
        },
        "POST",
        "/orgs/oi1/mcpConfigs",
        None,
        {
            "mcpConfigName": "mcp_config_name-v",
            "roles": ["ORG_READ_ONLY"],
            "ipAccessList": [{"k": "v"}],
        },
        "2025-03-12",
    ),
    (
        "update_org_mcp_config",
        {"org_id": "oi1", "mcp_config_id": "mci1", "mcp_config_name": "ops"},
        "PATCH",
        "/orgs/oi1/mcpConfigs/mci1",
        None,
        {"mcpConfigName": "ops"},
        "2025-03-12",
    ),
    (
        "delete_org_mcp_config",
        {"org_id": "oi1", "mcp_config_id": "mci1", "cascading": True},
        "DELETE",
        "/orgs/oi1/mcpConfigs/mci1",
        {"cascading": True},
        None,
        "2025-03-12",
    ),
    (
        "list_org_mcp_config_secrets",
        {"org_id": "oi1", "mcp_config_id": "mci1", "page_num": 2},
        "GET",
        "/orgs/oi1/mcpConfigs/mci1/secrets",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_org_mcp_config_secret",
        {"org_id": "oi1", "mcp_config_id": "mci1", "secret_id": "si1"},
        "GET",
        "/orgs/oi1/mcpConfigs/mci1/secrets/si1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "create_org_mcp_config_secret",
        {"org_id": "oi1", "mcp_config_id": "mci1", "secret_expires_after_hours": 5},
        "POST",
        "/orgs/oi1/mcpConfigs/mci1/secrets",
        None,
        {"secretExpiresAfterHours": 5},
        "2025-03-12",
    ),
    (
        "delete_org_mcp_config_secret",
        {"org_id": "oi1", "mcp_config_id": "mci1", "secret_id": "si1"},
        "DELETE",
        "/orgs/oi1/mcpConfigs/mci1/secrets/si1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_project_ai_model_api_keys",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/aiModelApiKeys",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_project_ai_model_api_key",
        {"group_id": "gi1", "api_key_id": "aki1"},
        "GET",
        "/groups/gi1/aiModelApiKeys/aki1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "create_project_ai_model_api_key",
        {"group_id": "gi1", "name": "name-v", "cloud": "ANY", "geography": "ANY"},
        "POST",
        "/groups/gi1/aiModelApiKeys",
        None,
        {"name": "name-v", "cloud": "ANY", "geography": "ANY"},
        "2025-03-12",
    ),
    (
        "update_project_ai_model_api_key",
        {"group_id": "gi1", "api_key_id": "aki1", "name": "name-v"},
        "PATCH",
        "/groups/gi1/aiModelApiKeys/aki1",
        None,
        {"name": "name-v"},
        "2025-03-12",
    ),
    (
        "delete_project_ai_model_api_key",
        {"group_id": "gi1", "api_key_id": "aki1"},
        "DELETE",
        "/groups/gi1/aiModelApiKeys/aki1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_org_ai_model_api_keys",
        {"org_id": "oi1", "page_num": 2},
        "GET",
        "/orgs/oi1/aiModelApiKeys",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_org_ai_model_api_key",
        {"org_id": "oi1", "api_key_id": "aki1"},
        "GET",
        "/orgs/oi1/aiModelApiKeys/aki1",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_project_ai_model_rate_limits",
        {"group_id": "gi1", "page_num": 2},
        "GET",
        "/groups/gi1/aiModelApiRateLimits",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "reset_project_ai_model_rate_limits",
        {"group_id": "gi1"},
        "POST",
        "/groups/gi1/aiModelApiRateLimits:reset",
        None,
        None,
        "2025-03-12",
    ),
    (
        "get_project_ai_model_rate_limit",
        {
            "group_id": "gi1",
            "cloud": "c1",
            "geography": "g1",
            "model_group_name": "mgn1",
        },
        "GET",
        "/groups/gi1/aiModelApiClouds/c1/geographies/g1/modelGroupNames/mgn1/rateLimits",
        None,
        None,
        "2025-03-12",
    ),
    (
        "update_project_ai_model_rate_limit",
        {
            "group_id": "gi1",
            "cloud": "c1",
            "geography": "g1",
            "model_group_name": "mgn1",
            "requests_per_minute_limit": 5,
            "tokens_per_minute_limit": 5,
        },
        "PATCH",
        "/groups/gi1/aiModelApiClouds/c1/geographies/g1/modelGroupNames/mgn1/rateLimits",
        None,
        {"requestsPerMinuteLimit": 5, "tokensPerMinuteLimit": 5},
        "2025-03-12",
    ),
    (
        "reset_project_ai_model_rate_limit",
        {
            "group_id": "gi1",
            "cloud": "c1",
            "geography": "g1",
            "model_group_name": "mgn1",
        },
        "POST",
        "/groups/gi1/aiModelApiClouds/c1/geographies/g1/modelGroupNames/mgn1/rateLimits:reset",
        None,
        None,
        "2025-03-12",
    ),
    (
        "list_org_ai_model_rate_limits",
        {"org_id": "oi1", "page_num": 2},
        "GET",
        "/orgs/oi1/aiModelApiRateLimits",
        {"pageNum": 2},
        None,
        "2025-03-12",
    ),
    (
        "get_org_ai_model_rate_limit",
        {"org_id": "oi1", "cloud": "c1", "geography": "g1", "model_group_name": "mgn1"},
        "GET",
        "/orgs/oi1/aiModelApiClouds/c1/geographies/g1/modelGroupNames/mgn1/rateLimits",
        None,
        None,
        "2025-03-12",
    ),
]


class TestRoutes:
    @pytest.mark.parametrize(
        "capability,params,method,path,query,body,version",
        ROUTES,
        ids=[r[0] for r in ROUTES],
    )
    def test_route(self, capability, params, method, path, query, body, version):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(f"mongodb_atlas.{capability}", params, _credentials())
        call = _last_call(session)
        assert call.args[0] == method
        assert call.args[1] == f"{API_BASE}{path}"
        assert call.kwargs.get("params") == query
        assert call.kwargs.get("json") == body
        assert (
            call.kwargs["headers"]["Accept"] == f"application/vnd.atlas.{version}+json"
        )

    def test_every_new_capability_has_a_route(self):
        from capabilities import CAPABILITIES

        routed = {r[0] for r in ROUTES}
        special = {
            "create_organization",
            "create_org_user",
            "get_alert_config",
            "create_cost_explorer_query",
            "download_cluster_log",
            "get_invoice_csv",
        }
        ids = {c["capability_id"].split(".", 1)[1] for c in CAPABILITIES}
        original = {
            "list_organizations",
            "list_projects",
            "get_project",
            "create_project",
            "list_clusters",
            "get_cluster",
            "create_cluster",
            "update_cluster",
            "delete_cluster",
            "pause_cluster",
            "resume_cluster",
            "list_database_users",
            "create_database_user",
            "update_database_user",
            "delete_database_user",
            "list_ip_access_list",
            "add_ip_access_entry",
            "remove_ip_access_entry",
            "list_backups",
            "take_snapshot",
            "restore_snapshot",
            "list_alerts",
            "acknowledge_alert",
            "list_search_indexes",
            "create_search_index",
            "delete_search_index",
            "get_org_invoices",
            "get_authenticated_user",
        }
        assert ids - original - routed - special == set()


class TestExtendedShaping:
    def test_create_organization_scrubs_new_key_material(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "organization": {"id": "o2"},
                        "apiKey": {"publicKey": "pub", "privateKey": "secret"},
                        "serviceAccount": {
                            "clientId": "mdb_sa_id",
                            "secrets": [{"id": "s1", "secret": "mdb_sa_sk_x"}],
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.create_organization",
            {"name": "New Org", "org_owner_id": "u1"},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/orgs"
        assert call.kwargs["json"] == {"name": "New Org", "orgOwnerId": "u1"}
        org = out["organization"]
        assert org["apiKey"] == {"publicKey": "pub"}
        assert org["serviceAccount"]["secrets"] == [{"id": "s1"}]
        assert org["serviceAccount"]["clientId"] == "mdb_sa_id"

    def test_create_org_user_builds_roles(self):
        session = fake_session([FakeResponse(201, json_body={"id": "u1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.create_org_user",
            {
                "org_id": "o1",
                "username": "a@x.io",
                "org_roles": ["ORG_MEMBER"],
                "group_role_assignments": [
                    {"group_id": "g1", "group_roles": ["GROUP_READ_ONLY"]}
                ],
                "team_ids": ["t1"],
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/orgs/o1/users"
        assert call.kwargs["json"] == {
            "username": "a@x.io",
            "roles": {
                "orgRoles": ["ORG_MEMBER"],
                "groupRoleAssignments": [
                    {"groupId": "g1", "groupRoles": ["GROUP_READ_ONLY"]}
                ],
            },
            "teamIds": ["t1"],
        }
        assert out["user"]["id"] == "u1"

    def test_alert_config_notification_secrets_are_dropped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "ac1",
                        "eventTypeName": "HOST_DOWN",
                        "notifications": [
                            {
                                "typeName": "PAGER_DUTY",
                                "serviceKey": "pd-key",
                                "delayMin": 0,
                            },
                            {
                                "typeName": "WEBHOOK",
                                "webhookUrl": "https://hooks/x?token=1",
                                "webhookSecret": "s",
                            },
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.get_alert_config",
            {"group_id": "g1", "alert_config_id": "ac1"},
            _credentials(),
        )
        _, url = _last_method_url(session)
        assert url.endswith("/groups/g1/alertConfigs/ac1")
        assert out["alert_config"]["notifications"] == [
            {"typeName": "PAGER_DUTY", "delayMin": 0},
            {"typeName": "WEBHOOK"},
        ]

    def test_list_alert_configs_drops_secrets_per_item(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {"id": "ac1", "notifications": [{"apiToken": "slack"}]}
                        ],
                        "totalCount": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.list_alert_configs", {"group_id": "g1"}, _credentials()
        )
        assert out["results"][0]["notifications"] == [{}]
        assert out["totalCount"] == 1

    def test_create_cost_explorer_query_returns_token(self):
        session = fake_session([FakeResponse(202, json_body={"token": "tok"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.create_cost_explorer_query",
            {
                "org_id": "o1",
                "start_date": "2026-01-01",
                "end_date": "2026-03-01",
                "group_by": "projects",
                "projects": ["g1"],
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/orgs/o1/billing/costExplorer/usage")
        assert call.kwargs["json"] == {
            "startDate": "2026-01-01",
            "endDate": "2026-03-01",
            "groupBy": "projects",
            "projects": ["g1"],
        }
        assert out == {"token": "tok"}

    def test_flex_responses_drop_connection_strings(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {"name": "f1", "connectionStrings": {"standardSrv": "x"}}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.list_flex_clusters", {"group_id": "g1"}, _credentials()
        )
        assert out["results"] == [{"name": "f1"}]

    def test_get_database_user_drops_password(self):
        session = fake_session(
            [FakeResponse(200, json_body={"username": "u", "password": "p"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.get_database_user",
            {"group_id": "g1", "database_name": "admin", "username": "u"},
            _credentials(),
        )
        assert out["user"] == {"username": "u"}

    def test_list_endpoints_returning_arrays_are_wrapped(self):
        session = fake_session([FakeResponse(200, json_body=[{"roleName": "r"}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "mongodb_atlas.list_custom_db_roles", {"group_id": "g1"}, _credentials()
        )
        assert out == {"results": [{"roleName": "r"}]}

    def test_path_segments_cannot_escape(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.get_team",
            {"org_id": "../../evil", "team_id": "t1?x=1"},
            _credentials(),
        )
        _, url = _last_method_url(session)
        assert url == f"{API_BASE}/orgs/..%2F..%2Fevil/teams/t1%3Fx%3D1"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("delete_cluster", {"group_id": "g1", "cluster_name": ".."}),
            ("delete_cluster", {"group_id": "..", "cluster_name": "c1"}),
            ("delete_organization", {"org_id": "."}),
        ],
    )
    def test_dot_segments_are_rejected(self, capability, params):
        _assert_rejected(capability, params)

    def test_existing_lists_accept_paging(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.list_alerts",
            {"group_id": "g1", "status": "TRACKING", "page_num": 3},
            _credentials(),
        )
        assert _last_call(session).kwargs["params"] == {
            "pageNum": 3,
            "status": "TRACKING",
        }

    def test_list_organizations_name_filter(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mongodb_atlas.list_organizations", {"name": "Acme"}, _credentials()
        )
        assert _last_call(session).kwargs["params"] == {"name": "Acme"}


class TestExtendedValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("update_organization_settings", {"org_id": "o1"}),
            ("update_project", {"group_id": "g1"}),
            ("update_org_user", {"org_id": "o1", "user_id": "u1"}),
            ("update_custom_db_role", {"group_id": "g1", "role_name": "r"}),
            ("update_flex_cluster", {"group_id": "g1", "name": "f1"}),
            ("toggle_alert_config", {"group_id": "g1", "alert_config_id": "a"}),
            ("set_aws_custom_dns", {"group_id": "g1", "enabled": "yes"}),
            ("create_alert_config", {"group_id": "g1", "alert_config": "nope"}),
            ("update_cluster_advanced_config", {**_GC, "patch": []}),
            ("upgrade_shared_cluster", {"group_id": "g1", "cluster": {}}),
            ("add_project_teams", {"group_id": "g1", "teams": "t1"}),
            ("create_rolling_index", {**_GC, "db": "a", "collection": "b", "keys": {}}),
            ("start_outage_simulation", {**_GC, "outage_filters": "AWS"}),
            ("create_search_deployment", {**_GC, "specs": {}}),
            ("update_project", {"group_id": "g1", "tags": [{"key": "k"}]}),
            ("create_org_user", {"org_id": "o1", "username": "a", "org_roles": "X"}),
            (
                "create_org_user",
                {
                    "org_id": "o1",
                    "username": "a",
                    "org_roles": [],
                    "group_role_assignments": ["g1"],
                },
            ),
            ("create_custom_db_role", {**_G, "role_name": "r", "actions": ["FIND"]}),
            (
                "create_custom_db_role",
                {
                    **_G,
                    "role_name": "r",
                    "actions": [{"action": "FIND", "resources": ["db"]}],
                },
            ),
            (
                "update_custom_db_role",
                {**_G, "role_name": "r", "inherited_roles": ["read"]},
            ),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(f"mongodb_atlas.{capability}", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


def _run(capability, params, response):
    session = fake_session([response])
    adapter = _adapter_with(session)
    out = adapter.execute(f"mongodb_atlas.{capability}", params, _credentials())
    return out, _last_call(session)


def _assert_rejected(capability, params):
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(f"mongodb_atlas.{capability}", params, _credentials())
    assert exc.value.code == BAD_REQUEST
    session.request.assert_not_called()


class TestOperationsShaping:
    def test_list_restore_jobs_strip_download_urls(self):
        job = {
            "id": "r1",
            "deliveryType": "download",
            "deliveryUrl": ["https://restore/secret"],
            "privateDownloadDeliveryUrls": [{"deliveryUrl": "https://pl/secret"}],
            "components": [
                {"replicaSetName": "rs0", "downloadUrl": "https://shard/secret"}
            ],
        }
        out, call = _run(
            "list_restore_jobs",
            {"group_id": "g1", "cluster_name": "c1"},
            FakeResponse(200, json_body={"results": [job], "totalCount": 1}),
        )
        assert call.args[1] == f"{API_BASE}/groups/g1/clusters/c1/backup/restoreJobs"
        assert out == {
            "results": [
                {
                    "id": "r1",
                    "deliveryType": "download",
                    "components": [{"replicaSetName": "rs0"}],
                }
            ],
            "totalCount": 1,
        }

    def test_get_restore_job_strips_delivery_url(self):
        out, call = _run(
            "get_restore_job",
            {"group_id": "g1", "cluster_name": "c1", "restore_job_id": "r1"},
            FakeResponse(
                200, json_body={"id": "r1", "deliveryUrl": ["https://restore/secret"]}
            ),
        )
        assert call.args[0] == "GET"
        assert out == {"restore_job": {"id": "r1"}}

    def test_download_flex_snapshot_strips_snapshot_url(self):
        out, call = _run(
            "download_flex_snapshot",
            {"group_id": "g1", "name": "f1", "snapshot_id": "s1"},
            FakeResponse(
                200,
                json_body={
                    "id": "r1",
                    "deliveryType": "DOWNLOAD",
                    "snapshotUrl": "https://flex/secret",
                },
            ),
        )
        assert call.args[0] == "POST"
        assert call.kwargs["json"] == {"snapshotId": "s1"}
        assert out == {"download": {"id": "r1", "deliveryType": "DOWNLOAD"}}

    def test_flex_restore_jobs_strip_snapshot_url(self):
        job = {"id": "r1", "snapshotUrl": "https://flex/secret"}
        listed, _ = _run(
            "list_flex_restore_jobs",
            {"group_id": "g1", "name": "f1"},
            FakeResponse(200, json_body={"results": [job], "totalCount": 1}),
        )
        got, _ = _run(
            "get_flex_restore_job",
            {"group_id": "g1", "name": "f1", "restore_job_id": "r1"},
            FakeResponse(200, json_body=job),
        )
        assert listed["results"] == [{"id": "r1"}]
        assert got == {"restore_job": {"id": "r1"}}

    def test_delete_returns_confirmation(self):
        out, call = _run(
            "delete_backup_export_bucket",
            {"group_id": "g1", "export_bucket_id": "b1"},
            FakeResponse(204),
        )
        assert call.args[0] == "DELETE"
        assert out == {"deleted": True, "export_bucket_id": "b1"}

    def test_process_id_is_encoded(self):
        _, call = _run(
            "get_process",
            {"group_id": "g1", "process_id": "host-00.mongodb.net:27017"},
            FakeResponse(200, json_body={}),
        )
        assert (
            call.args[1]
            == f"{API_BASE}/groups/g1/processes/host-00.mongodb.net%3A27017"
        )

    def test_array_list_is_wrapped(self):
        out, call = _run(
            "list_federated_databases",
            {"group_id": "g1", "type": "USER"},
            FakeResponse(200, json_body=[{"name": "fdb"}]),
        )
        assert call.kwargs["params"] == {"type": "USER"}
        assert out == {"results": [{"name": "fdb"}]}

    def test_integrations_strip_service_keys(self):
        out, call = _run(
            "create_integration",
            {
                "group_id": "g1",
                "integration_type": "DATADOG",
                "integration": {"type": "DATADOG", "apiKey": "dd", "region": "US"},
            },
            FakeResponse(
                200,
                json_body={
                    "results": [{"type": "DATADOG", "apiKey": "dd", "region": "US"}]
                },
            ),
        )
        assert call.args[1] == f"{API_BASE}/groups/g1/integrations/DATADOG"
        assert out["results"] == [{"type": "DATADOG", "region": "US"}]

    def test_get_integration_strips_webhook_secrets(self):
        out, _ = _run(
            "get_integration",
            {"group_id": "g1", "integration_type": "WEBHOOK"},
            FakeResponse(
                200, json_body={"type": "WEBHOOK", "url": "https://h", "secret": "s"}
            ),
        )
        assert out == {"integration": {"type": "WEBHOOK"}}

    def test_log_integration_strips_tokens_and_headers(self):
        out, _ = _run(
            "get_log_integration",
            {"group_id": "g1", "integration_id": "li1"},
            FakeResponse(
                200,
                json_body={
                    "id": "li1",
                    "type": "SPLUNK_LOG_EXPORT",
                    "hecToken": "t",
                    "headers": [{"name": "Authorization", "value": "Bearer x"}],
                },
            ),
        )
        assert out == {"integration": {"id": "li1", "type": "SPLUNK_LOG_EXPORT"}}

    def test_metric_integration_strips_oauth_secret(self):
        out, _ = _run(
            "get_metric_integration",
            {"group_id": "g1", "integration_id": "mi1"},
            FakeResponse(
                200,
                json_body={
                    "id": "mi1",
                    "headers": [{"name": "api-key", "value": "k"}],
                    "oauth": {"clientId": "c", "clientSecret": "s"},
                },
            ),
        )
        assert out == {"integration": {"id": "mi1", "oauth": {"clientId": "c"}}}

    def test_encryption_at_rest_strips_kms_credentials(self):
        out, _ = _run(
            "get_encryption_at_rest",
            {"group_id": "g1"},
            FakeResponse(
                200,
                json_body={
                    "awsKms": {"enabled": True, "secretAccessKey": "a"},
                    "azureKeyVault": {"enabled": False, "secret": "b"},
                    "googleCloudKms": {"enabled": False, "serviceAccountKey": "c"},
                },
            ),
        )
        assert out == {
            "encryption_at_rest": {
                "awsKms": {"enabled": True},
                "azureKeyVault": {"enabled": False},
                "googleCloudKms": {"enabled": False},
            }
        }

    def test_ldap_verify_sends_password_and_strips_echo(self):
        out, call = _run(
            "verify_ldap_configuration",
            {
                "group_id": "g1",
                "hostname": "ldap.example.com",
                "port": 636,
                "bind_username": "cn=atlas",
                "bind_password": "pw",
            },
            FakeResponse(
                200,
                json_body={
                    "requestId": "r1",
                    "request": {"hostname": "ldap.example.com", "bindPassword": "pw"},
                },
            ),
        )
        assert call.kwargs["json"]["bindPassword"] == "pw"
        assert out == {
            "verification": {
                "requestId": "r1",
                "request": {"hostname": "ldap.example.com"},
            }
        }

    def test_user_security_strips_bind_password(self):
        out, _ = _run(
            "get_user_security",
            {"group_id": "g1"},
            FakeResponse(
                200, json_body={"ldap": {"hostname": "h", "bindPassword": "pw"}}
            ),
        )
        assert out == {"user_security": {"ldap": {"hostname": "h"}}}

    def test_create_org_api_key_strips_private_key(self):
        out, call = _run(
            "create_org_api_key",
            {"org_id": "o1", "description": "ci", "roles": ["ORG_READ_ONLY"]},
            FakeResponse(
                200, json_body={"id": "k1", "publicKey": "pub", "privateKey": "secret"}
            ),
        )
        assert call.kwargs["json"] == {"desc": "ci", "roles": ["ORG_READ_ONLY"]}
        assert out == {"api_key": {"id": "k1", "publicKey": "pub"}}

    def test_list_project_api_keys_strips_private_keys(self):
        out, _ = _run(
            "list_project_api_keys",
            {"group_id": "g1"},
            FakeResponse(
                200,
                json_body={
                    "results": [{"id": "k1", "privateKey": "****"}],
                    "totalCount": 1,
                },
            ),
        )
        assert out == {"results": [{"id": "k1"}], "totalCount": 1}

    def test_create_service_account_strips_secret_values(self):
        out, _ = _run(
            "create_org_service_account",
            {
                "org_id": "o1",
                "name": "ci",
                "description": "deploys",
                "roles": ["ORG_MEMBER"],
            },
            FakeResponse(
                201,
                json_body={
                    "clientId": "mdb_sa_id_1",
                    "secrets": [
                        {"id": "s1", "secret": "mdb_sa_sk_x", "maskedSecretValue": "x"}
                    ],
                },
            ),
        )
        assert out == {
            "service_account": {
                "clientId": "mdb_sa_id_1",
                "secrets": [{"id": "s1", "maskedSecretValue": "x"}],
            }
        }

    def test_create_service_account_secret_strips_secret(self):
        out, call = _run(
            "create_project_service_account_secret",
            {
                "group_id": "g1",
                "client_id": "mdb_sa_id_1",
                "secret_expires_after_hours": 24,
            },
            FakeResponse(201, json_body={"id": "s2", "secret": "mdb_sa_sk_y"}),
        )
        assert call.kwargs["json"] == {"secretExpiresAfterHours": 24}
        assert out == {"secret": {"id": "s2"}}

    def test_cidr_segment_is_encoded(self):
        _, call = _run(
            "delete_api_key_access_entry",
            {"org_id": "o1", "api_user_id": "k1", "ip_address": "10.0.0.0/24"},
            FakeResponse(204),
        )
        assert call.args[1] == f"{API_BASE}/orgs/o1/apiKeys/k1/accessList/10.0.0.0%2F24"

    def test_assign_project_api_key_wraps_roles(self):
        out, call = _run(
            "assign_project_api_key",
            {"group_id": "g1", "api_user_id": "k1", "roles": ["GROUP_READ_ONLY"]},
            FakeResponse(204),
        )
        assert call.kwargs["json"] == [{"roles": ["GROUP_READ_ONLY"]}]
        assert out == {"assigned": True, "api_user_id": "k1"}


class TestBackupValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "update_backup_compliance_policy",
                {
                    "group_id": "g1",
                    "authorized_email": "a@x.io",
                    "authorized_user_first_name": "A",
                    "authorized_user_last_name": "B",
                    "scheduled_policy_items": {},
                },
            ),
            (
                "update_snapshot_retention",
                {**_GC, "snapshot_id": "s1", "retention_unit": "DAYS"},
            ),
            ("update_backup_schedule", {**_GC, "schedule": []}),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


class TestMonitoringValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("get_process_measurements", {"group_id": "g1", "process_id": "h:1"}),
            ("set_query_shape_status", {**_GC, "query_shape_hash": "q"}),
            ("update_online_archive", {**_GC, "archive_id": "a1"}),
            (
                "create_online_archive",
                {**_GC, "db_name": "d", "coll_name": "c", "criteria": "DATE"},
            ),
            ("pin_namespaces", {**_GC, "namespaces": "db.c"}),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


class TestNetworkValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("create_network_peer", {"group_id": "g1", "peer": "AWS"}),
            ("create_network_container", {"group_id": "g1", "container": {}}),
            ("list_network_containers", {"group_id": "g1"}),
            (
                "create_federated_database",
                {"group_id": "g1", "name": "f", "storage": []},
            ),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


class TestSecurityValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("update_audit_config", {"group_id": "g1"}),
            ("create_log_integration", {"group_id": "g1", "integration": {}}),
            (
                "create_integration",
                {"group_id": "g1", "integration_type": "SLACK", "integration": "x"},
            ),
            ("update_encryption_at_rest", {"group_id": "g1", "aws_kms": "on"}),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


class TestSettingsValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("update_project_settings", {"group_id": "g1"}),
            ("migrate_project", {"group_id": "g1"}),
            ("update_maintenance_window", {"group_id": "g1"}),
            (
                "create_live_migration",
                {
                    "group_id": "g1",
                    "source": {},
                    "destination": {},
                    "migration_hosts": "h",
                    "drop_enabled": False,
                },
            ),
            (
                "create_resource_policy",
                {"org_id": "o1", "name": "p", "policies": "forbid"},
            ),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


class TestAccessKeyValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "add_api_key_access_entries",
                {"org_id": "o1", "api_user_id": "k", "entries": "1.2.3.4"},
            ),
            ("create_org_api_key", {"org_id": "o1", "description": "ci"}),
            ("update_org_service_account", {"org_id": "o1", "client_id": "c"}),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


def test_new_writes_are_destructive_and_reads_are_not():
    from capabilities import CAPABILITIES

    by_id = {c["capability_id"].split(".", 1)[1]: c for c in CAPABILITIES}
    for read in ("list_processes", "get_snapshot", "list_slow_queries"):
        assert not by_id[read].get("destructive"), read
    for write in (
        "delete_snapshot",
        "create_org_api_key",
        "cutover_live_migration",
        "set_query_shape_status",
    ):
        assert by_id[write].get("destructive") is True, write


class TestStreamsShaping:
    def test_stream_connection_strips_kafka_and_registry_secrets(self):
        out, call = _run(
            "create_stream_connection",
            {
                "group_id": "g1",
                "workspace_name": "ws1",
                "connection": {
                    "name": "kafka1",
                    "type": "Kafka",
                    "authentication": {"mechanism": "PLAIN", "password": "p"},
                },
            },
            FakeResponse(
                200,
                json_body={
                    "name": "kafka1",
                    "type": "Kafka",
                    "authentication": {
                        "mechanism": "PLAIN",
                        "username": "u",
                        "password": "p",
                        "clientSecret": "c",
                        "sslKey": "k",
                        "sslKeyPassword": "kp",
                    },
                    "schemaRegistryAuthentication": {"username": "u", "password": "r"},
                    "headers": {"Authorization": "Bearer t"},
                },
            ),
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/groups/g1/streams/ws1/connections"
        assert call.kwargs["json"]["authentication"]["password"] == "p"
        assert out == {
            "connection": {
                "name": "kafka1",
                "type": "Kafka",
                "authentication": {"mechanism": "PLAIN", "username": "u"},
                "schemaRegistryAuthentication": {"username": "u"},
            }
        }

    def test_stream_workspace_list_strips_connection_secrets(self):
        out, call = _run(
            "list_stream_workspaces",
            {"group_id": "g1"},
            FakeResponse(
                200,
                json_body={
                    "results": [
                        {
                            "name": "ws1",
                            "connections": [
                                {"name": "h", "type": "Https", "headers": {"k": "v"}}
                            ],
                        }
                    ],
                    "totalCount": 1,
                },
            ),
        )
        assert call.args[1] == f"{API_BASE}/groups/g1/streams"
        assert out == {
            "results": [
                {"name": "ws1", "connections": [{"name": "h", "type": "Https"}]}
            ],
            "totalCount": 1,
        }

    def test_stream_processor_name_is_encoded(self):
        out, call = _run(
            "start_stream_processor",
            {"group_id": "g1", "workspace_name": "ws 1", "processor_name": "p/1"},
            FakeResponse(200, json_body={}),
        )
        assert (
            call.args[1] == f"{API_BASE}/groups/g1/streams/ws%201/processor/p%2F1:start"
        )
        assert out == {"started": True, "processor_name": "p/1"}


class TestStreamsValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("create_stream_workspace", {"group_id": "g1", "name": "ws"}),
            (
                "create_stream_workspace",
                {"group_id": "g1", "name": "ws", "data_process_region": "AWS"},
            ),
            ("update_stream_workspace", {"group_id": "g1", "workspace_name": "ws"}),
            (
                "create_stream_connection",
                {"group_id": "g1", "workspace_name": "ws", "connection": {"name": "c"}},
            ),
            (
                "create_stream_processor",
                {"group_id": "g1", "workspace_name": "ws", "name": "p", "pipeline": {}},
            ),
            ("list_stream_vpc_peering_connections", {"group_id": "g1"}),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


def test_streams_destructive_flags():
    from capabilities import CAPABILITIES

    by_id = {c["capability_id"].split(".", 1)[1]: c for c in CAPABILITIES}
    for read in ("list_stream_workspaces",):
        assert not by_id[read].get("destructive"), read
    for write in ("start_stream_processor", "accept_stream_vpc_peering_connection"):
        assert by_id[write].get("destructive") is True, write


class TestFederatedAuthShaping:
    def test_identity_provider_metadata_returns_xml_text(self):
        out, call = _run(
            "get_identity_provider_metadata",
            {"federation_settings_id": "f1", "identity_provider_id": "i1"},
            FakeResponse(200, text="<EntityDescriptor/>"),
        )
        assert (
            call.args[1]
            == f"{API_BASE}/federationSettings/f1/identityProviders/i1/metadata.xml"
        )
        assert out == {"metadata": {"raw": "<EntityDescriptor/>"}}

    def test_list_identity_providers_sends_filters(self):
        _, call = _run(
            "list_identity_providers",
            {
                "federation_settings_id": "f1",
                "protocol": ["OIDC"],
                "idp_type": ["WORKLOAD"],
            },
            FakeResponse(200, json_body={"results": []}),
        )
        assert call.kwargs["params"] == {"protocol": ["OIDC"], "idpType": ["WORKLOAD"]}


class TestFederatedAuthValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "create_federation_role_mapping",
                {
                    "federation_settings_id": "f1",
                    "org_id": "o1",
                    "external_group_name": "g",
                },
            ),
            (
                "create_identity_provider",
                {
                    "federation_settings_id": "f1",
                    "identity_provider": {"protocol": "OIDC"},
                },
            ),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


def test_federated_auth_destructive_flags():
    from capabilities import CAPABILITIES

    by_id = {c["capability_id"].split(".", 1)[1]: c for c in CAPABILITIES}
    for read in ("get_identity_provider_metadata",):
        assert not by_id[read].get("destructive"), read
    for write in ("revoke_identity_provider_jwks",):
        assert by_id[write].get("destructive") is True, write


class TestMcpConfigShaping:
    def test_mcp_config_secret_list_strips_values(self):
        out, _ = _run(
            "list_org_mcp_config_secrets",
            {"org_id": "o1", "mcp_config_id": "m1"},
            FakeResponse(
                200,
                json_body={
                    "results": [{"id": "s1", "secret": "x", "maskedSecretValue": "x*"}],
                    "totalCount": 1,
                },
            ),
        )
        assert out == {
            "results": [{"id": "s1", "maskedSecretValue": "x*"}],
            "totalCount": 1,
        }


class TestMcpConfigValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("create_org_mcp_config", {"org_id": "o1", "mcp_config_name": "m"}),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


def test_mcp_config_destructive_flags():
    from capabilities import CAPABILITIES

    by_id = {c["capability_id"].split(".", 1)[1]: c for c in CAPABILITIES}
    for read in ("list_org_mcp_config_secrets",):
        assert not by_id[read].get("destructive"), read
    for write in ("create_project_mcp_config_secret",):
        assert by_id[write].get("destructive") is True, write


class TestAiModelShaping:
    def test_ai_model_api_key_create_strips_secret(self):
        out, call = _run(
            "create_project_ai_model_api_key",
            {"group_id": "g1", "name": "k", "cloud": "ANY", "geography": "ANY"},
            FakeResponse(
                201,
                json_body={
                    "apiKeyId": "a1",
                    "name": "k",
                    "secret": "full-secret",
                    "maskedSecret": "fu****",
                },
            ),
        )
        assert call.kwargs["json"] == {"name": "k", "cloud": "ANY", "geography": "ANY"}
        assert out == {
            "api_key": {"apiKeyId": "a1", "name": "k", "maskedSecret": "fu****"}
        }


class TestAiModelValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "update_project_ai_model_rate_limit",
                {
                    "group_id": "g1",
                    "cloud": "ANY",
                    "geography": "ANY",
                    "model_group_name": "embedding",
                    "requests_per_minute_limit": 10,
                },
            ),
        ],
    )
    def test_bad_input_raises_before_network(self, capability, params):
        _assert_rejected(capability, params)


def test_ai_model_destructive_flags():
    from capabilities import CAPABILITIES

    by_id = {c["capability_id"].split(".", 1)[1]: c for c in CAPABILITIES}
    for read in ("get_org_ai_model_rate_limit",):
        assert not by_id[read].get("destructive"), read
    for write in ("reset_project_ai_model_rate_limits",):
        assert by_id[write].get("destructive") is True, write


class TestDownloads:
    def test_cluster_log_is_gunzipped(self):
        out, call = _run(
            "download_cluster_log",
            {
                "group_id": "g1",
                "host_name": "c0-shard-00-00.abc.mongodb.net",
                "log_name": "mongodb",
                "start_date": 1700000000,
                "end_date": 1700003600,
            },
            FakeResponse(200, content=gzip.compress(b"line one\nline two\n")),
        )
        assert call.args[0] == "GET"
        assert call.args[1] == (
            f"{API_BASE}/groups/g1/clusters/c0-shard-00-00.abc.mongodb.net"
            "/logs/mongodb.gz"
        )
        assert call.kwargs["params"] == {
            "startDate": 1700000000,
            "endDate": 1700003600,
        }
        assert (
            call.kwargs["headers"]["Accept"] == "application/vnd.atlas.2023-02-01+gzip"
        )
        assert out == {
            "log": "line one\nline two\n",
            "truncated": False,
            "size_bytes": 18,
        }

    def test_cluster_log_reads_every_gzip_member(self):
        body = gzip.compress(b"first\n") + gzip.compress(b"second\n")
        out, _ = _run(
            "download_cluster_log",
            {"group_id": "g1", "host_name": "h1", "log_name": "mongos"},
            FakeResponse(200, content=body),
        )
        assert out["log"] == "first\nsecond\n"

    def test_cluster_log_keeps_tail_on_line_boundary(self):
        lines = b"".join(b"%07d\n" % i for i in range(200_000))
        out, _ = _run(
            "download_cluster_log",
            {"group_id": "g1", "host_name": "h1", "log_name": "mongodb"},
            FakeResponse(200, content=gzip.compress(lines)),
        )
        assert out["truncated"] is True
        assert out["size_bytes"] == len(lines)
        assert len(out["log"]) <= 1_000_000
        assert out["log"].endswith("0199999\n")
        assert out["log"].split("\n")[0].isdigit()
        assert len(out["log"].split("\n")[0]) == 7

    def test_cluster_log_rejects_bad_gzip(self):
        session = fake_session([FakeResponse(200, content=b"\x1f\x8bnot gzip")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mongodb_atlas.download_cluster_log",
                {"group_id": "g1", "host_name": "h1", "log_name": "mongodb"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_cluster_log_rejects_unknown_log_name(self):
        _assert_rejected(
            "download_cluster_log",
            {"group_id": "g1", "host_name": "h1", "log_name": "../../orgs"},
        )

    def test_invoice_csv_returns_text(self):
        out, call = _run(
            "get_invoice_csv",
            {"org_id": "o1", "invoice_id": "inv1"},
            FakeResponse(200, text="Invoice Number,inv1,\nDate,Amount\n"),
        )
        assert call.args[1] == f"{API_BASE}/orgs/o1/invoices/inv1/csv"
        assert (
            call.kwargs["headers"]["Accept"] == "application/vnd.atlas.2023-01-01+csv"
        )
        assert out == {
            "csv": "Invoice Number,inv1,\nDate,Amount\n",
            "truncated": False,
            "size_bytes": 33,
        }
