"""Tests for the Vultr adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import _ROUTES, API_BASE, VultrAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> VultrAdapter:
    adapter = VultrAdapter()
    bound = session
    adapter._http_factory = lambda session=None, **kwargs: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0, **kwargs
    )
    return adapter


def _credentials() -> dict:
    return {"api_token": "VULTRTESTTOKEN1234567890ABCDEF012345"}


def _last_call(session):
    return session.request.call_args


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_uses_bearer_auth_header(self):
        session = fake_session([FakeResponse(200, json_body={"account": {}})])
        adapter = _adapter_with(session)
        adapter.execute("vultr.get_account", {}, _credentials())
        headers = _last_call(session).kwargs["headers"]
        assert headers["Authorization"] == (
            "Bearer VULTRTESTTOKEN1234567890ABCDEF012345"
        )
        assert headers["Content-Type"] == "application/json"

    def test_missing_token_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.get_account", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_401_maps_invalid_token(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.get_account", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_500_after_retries_maps_upstream(self):
        session = fake_session([FakeResponse(500, text="boom")] * 4)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.get_account", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_post_is_not_retried(self):
        session = fake_session([FakeResponse(500, text="boom")] * 4)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.create_bare_metal",
                {"region": "ewr", "plan": "vbm-4c-32gb"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_get_is_retried(self):
        session = fake_session(
            [FakeResponse(500, text="boom"), FakeResponse(200, json_body={})]
        )
        adapter = _adapter_with(session)
        adapter.execute("vultr.get_account", {}, _credentials())
        assert session.request.call_count == 2

    def test_non_json_response_maps_upstream(self):
        session = fake_session([FakeResponse(200, text="<html/>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.get_account", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR


# ---- account & verify ------------------------------------------------------


class TestAccount:
    def test_get_account_returns_account(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "account": {
                            "name": "Mads",
                            "email": "m@example.com",
                            "balance": -5.32,
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("vultr.get_account", {}, _credentials())
        assert out["account"]["email"] == "m@example.com"

    def test_verify_valid_token_returns_verified(self):
        session = fake_session(
            [FakeResponse(200, json_body={"account": {"email": "x@y.z"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is True
        assert out["error_code"] == ""
        assert out["verified_capability_id"] == "vultr.get_account"
        assert session.request.call_count == 1
        call = _last_call(session)
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/account"

    def test_verify_invalid_token_returns_not_verified(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert out["verified_capability_id"] == "vultr.get_account"
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "vultr.get_account")
        assert not cap.get("destructive")


# ---- instances -------------------------------------------------------------


class TestInstances:
    def test_list_instances_uses_cursor_query(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "instances": [{"id": "i1", "label": "web"}],
                        "meta": {"links": {"next": "cur2"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.list_instances",
            {"per_page": 50, "cursor": "cur1", "region": "ewr"},
            _credentials(),
        )
        assert out["instances"][0]["id"] == "i1"
        assert out["meta"]["links"]["next"] == "cur2"
        params = _last_call(session).kwargs["params"]
        assert params == {"per_page": 50, "cursor": "cur1", "region": "ewr"}
        assert _last_call(session).args[0] == "GET"

    def test_get_instance_requires_id(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.get_instance", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_instance_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"instance": {"id": "abc"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_instance", {"instance_id": "abc"}, _credentials()
        )
        assert out["instance"]["id"] == "abc"
        assert _last_call(session).args[1].endswith("/instances/abc")

    def test_create_instance_requires_region_and_plan(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.create_instance", {"region": "ewr"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_instance_scrubs_default_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "instance": {
                            "id": "i1",
                            "label": "web",
                            "default_password": "ShouldNotLeak!",
                            "main_ip": "1.2.3.4",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.create_instance",
            {"region": "ewr", "plan": "vc2-1c-1gb", "os_id": 387},
            _credentials(),
        )
        assert "default_password" not in out["instance"]
        assert out["instance"]["main_ip"] == "1.2.3.4"
        body = _last_call(session).kwargs["json"]
        assert body == {"region": "ewr", "plan": "vc2-1c-1gb", "os_id": 387}

    def test_delete_instance_happy_path(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.delete_instance",
            {"instance_id": "i1"},
            _credentials(),
        )
        assert out == {}
        assert _last_call(session).args[0] == "DELETE"

    def test_start_instance_posts_to_action_path(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute("vultr.start_instance", {"instance_id": "i1"}, _credentials())
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/instances/i1/start")

    def test_halt_instance_posts_to_halt(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute("vultr.halt_instance", {"instance_id": "i1"}, _credentials())
        assert _last_call(session).args[1].endswith("/instances/i1/halt")

    def test_reboot_instance_posts_to_reboot(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute("vultr.reboot_instance", {"instance_id": "i1"}, _credentials())
        assert _last_call(session).args[1].endswith("/instances/i1/reboot")

    def test_reinstall_scrubs_default_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "instance": {
                            "id": "i1",
                            "default_password": "leaked",
                            "status": "active",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.reinstall_instance",
            {"instance_id": "i1", "hostname": "newbox"},
            _credentials(),
        )
        assert "default_password" not in out["instance"]
        assert out["instance"]["status"] == "active"
        body = _last_call(session).kwargs["json"]
        assert body == {"hostname": "newbox"}

    def test_resize_instance_patches_with_plan(self):
        session = fake_session(
            [FakeResponse(200, json_body={"instance": {"id": "i1"}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "vultr.resize_instance",
            {"instance_id": "i1", "plan": "vc2-2c-4gb"},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/instances/i1")
        assert call.kwargs["json"] == {"plan": "vc2-2c-4gb"}


# ---- catalog ---------------------------------------------------------------


class TestCatalog:
    def test_list_regions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"regions": [{"id": "ewr", "city": "New Jersey"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("vultr.list_regions", {}, _credentials())
        assert out["regions"][0]["id"] == "ewr"

    def test_list_plans_with_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body={"plans": [{"id": "vc2-1c-1gb"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute("vultr.list_plans", {"type": "vc2"}, _credentials())
        assert _last_call(session).kwargs["params"] == {"type": "vc2"}

    def test_list_os(self):
        session = fake_session(
            [FakeResponse(200, json_body={"os": [{"id": 387, "name": "Ubuntu"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("vultr.list_os", {}, _credentials())
        assert out["os"][0]["name"] == "Ubuntu"


# ---- snapshots & ssh keys --------------------------------------------------


class TestSnapshotsAndSshKeys:
    def test_create_snapshot_requires_instance(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.create_snapshot", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_ssh_key_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.create_ssh_key", {"name": "x"}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- block storage ---------------------------------------------------------


class TestBlocks:
    def test_create_block_requires_region_and_size(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.create_block", {"region": "ewr"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_attach_block_posts_to_attach_path(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "vultr.attach_block",
            {"block_id": "b1", "instance_id": "i1", "live": True},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[1].endswith("/blocks/b1/attach")
        assert call.kwargs["json"] == {"instance_id": "i1", "live": True}


# ---- dns -------------------------------------------------------------------


class TestDNS:
    def test_list_records_requires_domain(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.list_dns_records", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_dns_record_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.create_dns_record",
                {"domain": "example.com", "name": "www"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_dns_record_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"record": {"id": "r1"}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.create_dns_record",
            {
                "domain": "example.com",
                "name": "www",
                "type": "A",
                "data": "1.2.3.4",
                "ttl": 600,
            },
            _credentials(),
        )
        assert out["record"]["id"] == "r1"
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/domains/example.com/records")
        # The domain should NOT appear in the request body.
        assert call.kwargs["json"] == {
            "name": "www",
            "type": "A",
            "data": "1.2.3.4",
            "ttl": 600,
        }

    def test_delete_dns_record_uses_delete_verb(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "vultr.delete_dns_record",
            {"domain": "example.com", "record_id": "r1"},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/domains/example.com/records/r1")


# ---- object storage --------------------------------------------------------


class TestObjectStorage:
    def test_list_scrubs_s3_keys(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "object_storages": [
                            {
                                "id": "o1",
                                "label": "bucket-host",
                                "s3_hostname": "ewr1.vultrobjects.com",
                                "s3_access_key": "AKIASECRET",
                                "s3_secret_key": "SUPER_SECRET",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("vultr.list_object_storage", {}, _credentials())
        item = out["object_storages"][0]
        assert "s3_access_key" not in item
        assert "s3_secret_key" not in item
        assert item["s3_hostname"] == "ewr1.vultrobjects.com"

    def test_get_scrubs_s3_keys(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "object_storage": {
                            "id": "o1",
                            "label": "bucket-host",
                            "s3_hostname": "ewr1.vultrobjects.com",
                            "s3_access_key": "AKIASECRET",
                            "s3_secret_key": "SUPER_SECRET",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("vultr.get_object_storage", {"id": "o1"}, _credentials())
        item = out["object_storage"]
        assert "s3_access_key" not in item
        assert "s3_secret_key" not in item
        assert item["s3_hostname"] == "ewr1.vultrobjects.com"


# ---- kubernetes ------------------------------------------------------------


class TestKubernetes:
    def test_create_requires_region_version_pools(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.create_kubernetes_cluster",
                {"region": "ewr", "version": "v1.30.0+1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"vke_cluster": {"id": "c1"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.create_kubernetes_cluster",
            {
                "region": "ewr",
                "version": "v1.30.0+1",
                "node_pools": [
                    {
                        "node_quantity": 2,
                        "plan": "vc2-1c-2gb",
                        "label": "default",
                    }
                ],
            },
            _credentials(),
        )
        assert out["vke_cluster"]["id"] == "c1"

    def test_delete_uses_linked_resources_path(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "vultr.delete_kubernetes_cluster",
            {
                "cluster_id": "c1",
                "delete_linked_resources": True,
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith(
            "/kubernetes/clusters/c1/delete-with-linked-resources"
        )

    def test_delete_uses_plain_path_by_default(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "vultr.delete_kubernetes_cluster",
            {"cluster_id": "c1"},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[1].endswith("/kubernetes/clusters/c1")
        assert not call.args[1].endswith("delete-with-linked-resources")


# ---- routed capabilities ---------------------------------------------------

# (capability, params, method, path, query, json body, response keys)
ROUTE_CASES = [
    (
        "vultr.get_account_bandwidth",
        {},
        "GET",
        "/account/bandwidth",
        None,
        None,
        ("bandwidth",),
    ),
    (
        "vultr.list_billing_history",
        {"per_page": 7},
        "GET",
        "/billing/history",
        {"per_page": 7},
        None,
        ("billing_history", "meta"),
    ),
    (
        "vultr.list_invoices",
        {"per_page": 7},
        "GET",
        "/billing/invoices",
        {"per_page": 7},
        None,
        ("billing_invoices", "meta"),
    ),
    (
        "vultr.get_invoice",
        {"invoice_id": 123},
        "GET",
        "/billing/invoices/123",
        None,
        None,
        ("billing_invoice",),
    ),
    (
        "vultr.list_invoice_items",
        {"invoice_id": 123, "per_page": 7},
        "GET",
        "/billing/invoices/123/items",
        {"per_page": 7},
        None,
        ("invoice_items", "meta"),
    ),
    (
        "vultr.list_pending_charges",
        {},
        "GET",
        "/billing/pending-charges",
        None,
        None,
        ("pending_charges",),
    ),
    (
        "vultr.list_applications",
        {"type": "all"},
        "GET",
        "/applications",
        {"type": "all"},
        None,
        ("applications", "meta"),
    ),
    (
        "vultr.list_marketplace_app_variables",
        {"image_id": "image-1"},
        "GET",
        "/marketplace/apps/image-1/variables",
        None,
        None,
        ("variables",),
    ),
    (
        "vultr.get_region_availability",
        {"region_id": "region-1", "type": "all"},
        "GET",
        "/regions/region-1/availability",
        {"type": "all"},
        None,
        ("available_plans",),
    ),
    (
        "vultr.list_bare_metal_plans",
        {"per_page": 7},
        "GET",
        "/plans-metal",
        {"per_page": 7},
        None,
        ("plans_metal", "meta"),
    ),
    (
        "vultr.list_public_isos",
        {"per_page": 7},
        "GET",
        "/iso-public",
        {"per_page": 7},
        None,
        ("public_isos", "meta"),
    ),
    (
        "vultr.list_backups",
        {"instance_id": "instance-1"},
        "GET",
        "/backups",
        {"instance_id": "instance-1"},
        None,
        ("backups", "meta"),
    ),
    (
        "vultr.get_backup",
        {"backup_id": "backup-1"},
        "GET",
        "/backups/backup-1",
        None,
        None,
        ("backup",),
    ),
    (
        "vultr.list_kubernetes_versions",
        {},
        "GET",
        "/kubernetes/versions",
        None,
        None,
        ("versions",),
    ),
    (
        "vultr.list_subaccounts",
        {"per_page": 7},
        "GET",
        "/subaccounts",
        {"per_page": 7},
        None,
        ("subaccounts", "meta"),
    ),
    (
        "vultr.create_subaccount",
        {"email": "val-email", "subaccount_name": "val-subaccount_name"},
        "POST",
        "/subaccounts",
        None,
        {"email": "val-email", "subaccount_name": "val-subaccount_name"},
        ("subaccount",),
    ),
    (
        "vultr.list_logs",
        {
            "start_time": "val-start_time",
            "end_time": "val-end_time",
            "log_level": "all",
        },
        "GET",
        "/logs",
        {
            "start_time": "val-start_time",
            "end_time": "val-end_time",
            "log_level": "all",
        },
        None,
        ("logs", "meta"),
    ),
    (
        "vultr.update_instance",
        {"instance_id": "instance-1", "label": "val-label"},
        "PATCH",
        "/instances/instance-1",
        None,
        {"label": "val-label"},
        ("instance",),
    ),
    (
        "vultr.start_instances",
        {"instance_ids": ["x1"]},
        "POST",
        "/instances/start",
        None,
        {"instance_ids": ["x1"]},
        (),
    ),
    (
        "vultr.halt_instances",
        {"instance_ids": ["x1"]},
        "POST",
        "/instances/halt",
        None,
        {"instance_ids": ["x1"]},
        (),
    ),
    (
        "vultr.reboot_instances",
        {"instance_ids": ["x1"]},
        "POST",
        "/instances/reboot",
        None,
        {"instance_ids": ["x1"]},
        (),
    ),
    (
        "vultr.restore_instance",
        {"instance_id": "instance-1", "backup_id": "backup-1"},
        "POST",
        "/instances/instance-1/restore",
        None,
        {"backup_id": "backup-1"},
        ("status",),
    ),
    (
        "vultr.get_instance_bandwidth",
        {"instance_id": "instance-1"},
        "GET",
        "/instances/instance-1/bandwidth",
        None,
        None,
        ("bandwidth",),
    ),
    (
        "vultr.list_instance_neighbors",
        {"instance_id": "instance-1"},
        "GET",
        "/instances/instance-1/neighbors",
        None,
        None,
        ("neighbors",),
    ),
    (
        "vultr.list_instance_vpcs",
        {"instance_id": "instance-1", "per_page": 7},
        "GET",
        "/instances/instance-1/vpcs",
        {"per_page": 7},
        None,
        ("vpcs", "meta"),
    ),
    (
        "vultr.attach_instance_vpc",
        {"instance_id": "instance-1", "vpc_id": "vpc-1"},
        "POST",
        "/instances/instance-1/vpcs/attach",
        None,
        {"vpc_id": "vpc-1"},
        (),
    ),
    (
        "vultr.detach_instance_vpc",
        {"instance_id": "instance-1", "vpc_id": "vpc-1"},
        "POST",
        "/instances/instance-1/vpcs/detach",
        None,
        {"vpc_id": "vpc-1"},
        (),
    ),
    (
        "vultr.get_instance_iso_status",
        {"instance_id": "instance-1"},
        "GET",
        "/instances/instance-1/iso",
        None,
        None,
        ("iso_status",),
    ),
    (
        "vultr.attach_instance_iso",
        {"instance_id": "instance-1", "iso_id": "iso-1"},
        "POST",
        "/instances/instance-1/iso/attach",
        None,
        {"iso_id": "iso-1"},
        ("iso_status",),
    ),
    (
        "vultr.detach_instance_iso",
        {"instance_id": "instance-1"},
        "POST",
        "/instances/instance-1/iso/detach",
        None,
        None,
        ("iso_status",),
    ),
    (
        "vultr.get_instance_backup_schedule",
        {"instance_id": "instance-1"},
        "GET",
        "/instances/instance-1/backup-schedule",
        None,
        None,
        ("backup_schedule",),
    ),
    (
        "vultr.set_instance_backup_schedule",
        {"instance_id": "instance-1", "type": "daily", "hour": 7},
        "POST",
        "/instances/instance-1/backup-schedule",
        None,
        {"type": "daily", "hour": 7},
        (),
    ),
    (
        "vultr.list_instance_ipv4",
        {"instance_id": "instance-1", "public_network": True},
        "GET",
        "/instances/instance-1/ipv4",
        {"public_network": True},
        None,
        ("ipv4s", "meta"),
    ),
    (
        "vultr.create_instance_ipv4",
        {"instance_id": "instance-1", "reboot": True},
        "POST",
        "/instances/instance-1/ipv4",
        None,
        {"reboot": True},
        ("ipv4",),
    ),
    (
        "vultr.delete_instance_ipv4",
        {"instance_id": "instance-1", "ipv4": "10.0.0.5"},
        "DELETE",
        "/instances/instance-1/ipv4/10.0.0.5",
        None,
        None,
        (),
    ),
    (
        "vultr.list_instance_ipv6",
        {"instance_id": "instance-1", "per_page": 7},
        "GET",
        "/instances/instance-1/ipv6",
        {"per_page": 7},
        None,
        ("ipv6s", "meta"),
    ),
    (
        "vultr.list_instance_reverse_ipv6",
        {"instance_id": "instance-1"},
        "GET",
        "/instances/instance-1/ipv6/reverse",
        None,
        None,
        ("reverse_ipv6s",),
    ),
    (
        "vultr.create_instance_reverse_ipv6",
        {"instance_id": "instance-1", "ip": "val-ip", "reverse": "val-reverse"},
        "POST",
        "/instances/instance-1/ipv6/reverse",
        None,
        {"ip": "val-ip", "reverse": "val-reverse"},
        (),
    ),
    (
        "vultr.delete_instance_reverse_ipv6",
        {"instance_id": "instance-1", "ipv6": "2001:db8::1"},
        "DELETE",
        "/instances/instance-1/ipv6/reverse/2001%3Adb8%3A%3A1",
        None,
        None,
        (),
    ),
    (
        "vultr.create_instance_reverse_ipv4",
        {"instance_id": "instance-1", "ip": "val-ip", "reverse": "val-reverse"},
        "POST",
        "/instances/instance-1/ipv4/reverse",
        None,
        {"ip": "val-ip", "reverse": "val-reverse"},
        (),
    ),
    (
        "vultr.set_instance_default_reverse_ipv4",
        {"instance_id": "instance-1", "ip": "val-ip"},
        "POST",
        "/instances/instance-1/ipv4/reverse/default",
        None,
        {"ip": "val-ip"},
        (),
    ),
    (
        "vultr.get_instance_user_data",
        {"instance_id": "instance-1"},
        "GET",
        "/instances/instance-1/user-data",
        None,
        None,
        ("user_data",),
    ),
    (
        "vultr.list_instance_upgrades",
        {"instance_id": "instance-1", "type": "all"},
        "GET",
        "/instances/instance-1/upgrades",
        {"type": "all"},
        None,
        ("upgrades",),
    ),
    (
        "vultr.list_bare_metals",
        {"per_page": 7},
        "GET",
        "/bare-metals",
        {"per_page": 7},
        None,
        ("bare_metals", "meta"),
    ),
    (
        "vultr.get_bare_metal",
        {"baremetal_id": "baremetal-1"},
        "GET",
        "/bare-metals/baremetal-1",
        None,
        None,
        ("bare_metal",),
    ),
    (
        "vultr.create_bare_metal",
        {"region": "val-region", "plan": "val-plan", "os_id": 7},
        "POST",
        "/bare-metals",
        None,
        {"region": "val-region", "plan": "val-plan", "os_id": 7},
        ("bare_metal",),
    ),
    (
        "vultr.update_bare_metal",
        {"baremetal_id": "baremetal-1", "os_id": 7},
        "PATCH",
        "/bare-metals/baremetal-1",
        None,
        {"os_id": 7},
        ("bare_metal",),
    ),
    (
        "vultr.delete_bare_metal",
        {"baremetal_id": "baremetal-1"},
        "DELETE",
        "/bare-metals/baremetal-1",
        None,
        None,
        (),
    ),
    (
        "vultr.get_bare_metal_bandwidth",
        {"baremetal_id": "baremetal-1"},
        "GET",
        "/bare-metals/baremetal-1/bandwidth",
        None,
        None,
        ("bandwidth",),
    ),
    (
        "vultr.get_bare_metal_user_data",
        {"baremetal_id": "baremetal-1"},
        "GET",
        "/bare-metals/baremetal-1/user-data",
        None,
        None,
        ("user_data",),
    ),
    (
        "vultr.list_bare_metal_ipv4",
        {"baremetal_id": "baremetal-1", "per_page": 7},
        "GET",
        "/bare-metals/baremetal-1/ipv4",
        {"per_page": 7},
        None,
        ("ipv4s", "meta"),
    ),
    (
        "vultr.list_bare_metal_ipv6",
        {"baremetal_id": "baremetal-1", "per_page": 7},
        "GET",
        "/bare-metals/baremetal-1/ipv6",
        {"per_page": 7},
        None,
        ("ipv6s", "meta"),
    ),
    (
        "vultr.start_bare_metal",
        {"baremetal_id": "baremetal-1"},
        "POST",
        "/bare-metals/baremetal-1/start",
        None,
        None,
        (),
    ),
    (
        "vultr.halt_bare_metal",
        {"baremetal_id": "baremetal-1"},
        "POST",
        "/bare-metals/baremetal-1/halt",
        None,
        None,
        (),
    ),
    (
        "vultr.reboot_bare_metal",
        {"baremetal_id": "baremetal-1"},
        "POST",
        "/bare-metals/baremetal-1/reboot",
        None,
        None,
        (),
    ),
    (
        "vultr.reinstall_bare_metal",
        {"baremetal_id": "baremetal-1", "hostname": "val-hostname"},
        "POST",
        "/bare-metals/baremetal-1/reinstall",
        None,
        {"hostname": "val-hostname"},
        ("bare_metal",),
    ),
    (
        "vultr.start_bare_metals",
        {"baremetal_ids": ["x1"]},
        "POST",
        "/bare-metals/start",
        None,
        {"baremetal_ids": ["x1"]},
        (),
    ),
    (
        "vultr.halt_bare_metals",
        {"baremetal_ids": ["x1"]},
        "POST",
        "/bare-metals/halt",
        None,
        {"baremetal_ids": ["x1"]},
        (),
    ),
    (
        "vultr.reboot_bare_metals",
        {"baremetal_ids": ["x1"]},
        "POST",
        "/bare-metals/reboot",
        None,
        {"baremetal_ids": ["x1"]},
        (),
    ),
    (
        "vultr.list_bare_metal_upgrades",
        {"baremetal_id": "baremetal-1", "type": "all"},
        "GET",
        "/bare-metals/baremetal-1/upgrades",
        {"type": "all"},
        None,
        ("upgrades",),
    ),
    (
        "vultr.list_bare_metal_vpcs",
        {"baremetal_id": "baremetal-1", "per_page": 7},
        "GET",
        "/bare-metals/baremetal-1/vpcs",
        {"per_page": 7},
        None,
        ("vpcs", "meta"),
    ),
    (
        "vultr.attach_bare_metal_vpc",
        {"baremetal_id": "baremetal-1", "vpc_id": "vpc-1"},
        "POST",
        "/bare-metals/baremetal-1/vpcs/attach",
        None,
        {"vpc_id": "vpc-1"},
        (),
    ),
    (
        "vultr.detach_bare_metal_vpc",
        {"baremetal_id": "baremetal-1", "vpc_id": "vpc-1"},
        "POST",
        "/bare-metals/baremetal-1/vpcs/detach",
        None,
        {"vpc_id": "vpc-1"},
        (),
    ),
    (
        "vultr.get_block",
        {"block_id": "block-1"},
        "GET",
        "/blocks/block-1",
        None,
        None,
        ("block",),
    ),
    (
        "vultr.update_block",
        {"block_id": "block-1", "size_gb": 7},
        "PATCH",
        "/blocks/block-1",
        None,
        {"size_gb": 7},
        (),
    ),
    (
        "vultr.delete_block",
        {"block_id": "block-1"},
        "DELETE",
        "/blocks/block-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_block_snapshots",
        {"per_page": 7},
        "GET",
        "/blocks/snapshots",
        {"per_page": 7},
        None,
        ("snapshots", "meta"),
    ),
    (
        "vultr.get_block_snapshot",
        {"block_snapshot_id": "block_snapshot-1"},
        "GET",
        "/blocks/snapshots/block_snapshot-1",
        None,
        None,
        ("snapshot",),
    ),
    (
        "vultr.create_block_snapshot",
        {"block_id": "block-1", "description": "val-description"},
        "POST",
        "/blocks/snapshots",
        None,
        {"block_id": "block-1", "description": "val-description"},
        ("snapshot",),
    ),
    (
        "vultr.update_block_snapshot",
        {"block_snapshot_id": "block_snapshot-1", "description": "val-description"},
        "PUT",
        "/blocks/snapshots/block_snapshot-1",
        None,
        {"description": "val-description"},
        (),
    ),
    (
        "vultr.delete_block_snapshot",
        {"block_snapshot_id": "block_snapshot-1"},
        "DELETE",
        "/blocks/snapshots/block_snapshot-1",
        None,
        None,
        (),
    ),
    (
        "vultr.get_snapshot",
        {"snapshot_id": "snapshot-1"},
        "GET",
        "/snapshots/snapshot-1",
        None,
        None,
        ("snapshot",),
    ),
    (
        "vultr.update_snapshot",
        {"snapshot_id": "snapshot-1", "description": "val-description"},
        "PUT",
        "/snapshots/snapshot-1",
        None,
        {"description": "val-description"},
        (),
    ),
    (
        "vultr.create_snapshot_from_url",
        {"url": "val-url", "description": "val-description"},
        "POST",
        "/snapshots/create-from-url",
        None,
        {"url": "val-url", "description": "val-description"},
        ("snapshot",),
    ),
    (
        "vultr.get_ssh_key",
        {"ssh_key_id": "ssh_key-1"},
        "GET",
        "/ssh-keys/ssh_key-1",
        None,
        None,
        ("ssh_key",),
    ),
    (
        "vultr.update_ssh_key",
        {"ssh_key_id": "ssh_key-1", "name": "val-name"},
        "PATCH",
        "/ssh-keys/ssh_key-1",
        None,
        {"name": "val-name"},
        (),
    ),
    (
        "vultr.list_startup_scripts",
        {"per_page": 7},
        "GET",
        "/startup-scripts",
        {"per_page": 7},
        None,
        ("startup_scripts", "meta"),
    ),
    (
        "vultr.get_startup_script",
        {"startup_script_id": "startup_script-1"},
        "GET",
        "/startup-scripts/startup_script-1",
        None,
        None,
        ("startup_script",),
    ),
    (
        "vultr.create_startup_script",
        {"name": "val-name", "script": "val-script", "type": "boot"},
        "POST",
        "/startup-scripts",
        None,
        {"name": "val-name", "script": "val-script", "type": "boot"},
        ("startup_script",),
    ),
    (
        "vultr.update_startup_script",
        {"startup_script_id": "startup_script-1", "name": "val-name"},
        "PATCH",
        "/startup-scripts/startup_script-1",
        None,
        {"name": "val-name"},
        (),
    ),
    (
        "vultr.delete_startup_script",
        {"startup_script_id": "startup_script-1"},
        "DELETE",
        "/startup-scripts/startup_script-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_isos",
        {"per_page": 7},
        "GET",
        "/iso",
        {"per_page": 7},
        None,
        ("isos", "meta"),
    ),
    ("vultr.get_iso", {"iso_id": "iso-1"}, "GET", "/iso/iso-1", None, None, ("iso",)),
    (
        "vultr.create_iso",
        {"url": "val-url"},
        "POST",
        "/iso",
        None,
        {"url": "val-url"},
        ("iso",),
    ),
    ("vultr.delete_iso", {"iso_id": "iso-1"}, "DELETE", "/iso/iso-1", None, None, ()),
    (
        "vultr.list_firewall_groups",
        {"per_page": 7},
        "GET",
        "/firewalls",
        {"per_page": 7},
        None,
        ("firewall_groups", "meta"),
    ),
    (
        "vultr.get_firewall_group",
        {"firewall_group_id": "firewall_group-1"},
        "GET",
        "/firewalls/firewall_group-1",
        None,
        None,
        ("firewall_group",),
    ),
    (
        "vultr.create_firewall_group",
        {"description": "val-description"},
        "POST",
        "/firewalls",
        None,
        {"description": "val-description"},
        ("firewall_group",),
    ),
    (
        "vultr.update_firewall_group",
        {"firewall_group_id": "firewall_group-1", "description": "val-description"},
        "PUT",
        "/firewalls/firewall_group-1",
        None,
        {"description": "val-description"},
        (),
    ),
    (
        "vultr.delete_firewall_group",
        {"firewall_group_id": "firewall_group-1"},
        "DELETE",
        "/firewalls/firewall_group-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_firewall_rules",
        {"firewall_group_id": "firewall_group-1", "per_page": 7},
        "GET",
        "/firewalls/firewall_group-1/rules",
        {"per_page": 7},
        None,
        ("firewall_rules", "meta"),
    ),
    (
        "vultr.get_firewall_rule",
        {"firewall_group_id": "firewall_group-1", "firewall_rule_id": 4},
        "GET",
        "/firewalls/firewall_group-1/rules/4",
        None,
        None,
        ("firewall_rule",),
    ),
    (
        "vultr.create_firewall_rule",
        {
            "firewall_group_id": "firewall_group-1",
            "ip_type": "v4",
            "protocol": "icmp",
            "subnet": "val-subnet",
            "subnet_size": 7,
            "port": "val-port",
        },
        "POST",
        "/firewalls/firewall_group-1/rules",
        None,
        {
            "ip_type": "v4",
            "protocol": "icmp",
            "subnet": "val-subnet",
            "subnet_size": 7,
            "port": "val-port",
        },
        ("firewall_rule",),
    ),
    (
        "vultr.delete_firewall_rule",
        {"firewall_group_id": "firewall_group-1", "firewall_rule_id": 4},
        "DELETE",
        "/firewalls/firewall_group-1/rules/4",
        None,
        None,
        (),
    ),
    (
        "vultr.list_reserved_ips",
        {"per_page": 7},
        "GET",
        "/reserved-ips",
        {"per_page": 7},
        None,
        ("reserved_ips", "meta"),
    ),
    (
        "vultr.get_reserved_ip",
        {"reserved_ip_id": "reserved_ip-1"},
        "GET",
        "/reserved-ips/reserved_ip-1",
        None,
        None,
        ("reserved_ip",),
    ),
    (
        "vultr.create_reserved_ip",
        {"region": "val-region", "ip_type": "v4", "label": "val-label"},
        "POST",
        "/reserved-ips",
        None,
        {"region": "val-region", "ip_type": "v4", "label": "val-label"},
        ("reserved_ip",),
    ),
    (
        "vultr.update_reserved_ip",
        {"reserved_ip_id": "reserved_ip-1", "label": "val-label"},
        "PATCH",
        "/reserved-ips/reserved_ip-1",
        None,
        {"label": "val-label"},
        ("reserved_ip",),
    ),
    (
        "vultr.delete_reserved_ip",
        {"reserved_ip_id": "reserved_ip-1"},
        "DELETE",
        "/reserved-ips/reserved_ip-1",
        None,
        None,
        (),
    ),
    (
        "vultr.convert_reserved_ip",
        {"ip_address": "val-ip_address", "label": "val-label"},
        "POST",
        "/reserved-ips/convert",
        None,
        {"ip_address": "val-ip_address", "label": "val-label"},
        ("reserved_ip",),
    ),
    (
        "vultr.attach_reserved_ip",
        {"reserved_ip_id": "reserved_ip-1", "instance_id": "instance-1"},
        "POST",
        "/reserved-ips/reserved_ip-1/attach",
        None,
        {"instance_id": "instance-1"},
        (),
    ),
    (
        "vultr.detach_reserved_ip",
        {"reserved_ip_id": "reserved_ip-1"},
        "POST",
        "/reserved-ips/reserved_ip-1/detach",
        None,
        None,
        (),
    ),
    (
        "vultr.list_vpcs",
        {"per_page": 7},
        "GET",
        "/vpcs",
        {"per_page": 7},
        None,
        ("vpcs", "meta"),
    ),
    ("vultr.get_vpc", {"vpc_id": "vpc-1"}, "GET", "/vpcs/vpc-1", None, None, ("vpc",)),
    (
        "vultr.create_vpc",
        {"region": "val-region", "description": "val-description"},
        "POST",
        "/vpcs",
        None,
        {"region": "val-region", "description": "val-description"},
        ("vpc",),
    ),
    (
        "vultr.update_vpc",
        {"vpc_id": "vpc-1", "description": "val-description"},
        "PUT",
        "/vpcs/vpc-1",
        None,
        {"description": "val-description"},
        (),
    ),
    ("vultr.delete_vpc", {"vpc_id": "vpc-1"}, "DELETE", "/vpcs/vpc-1", None, None, ()),
    (
        "vultr.list_vpc_attachments",
        {"vpc_id": "vpc-1", "per_page": 7},
        "GET",
        "/vpcs/vpc-1/attachments",
        {"per_page": 7},
        None,
        ("attachments", "meta"),
    ),
    (
        "vultr.list_load_balancers",
        {"per_page": 7},
        "GET",
        "/load-balancers",
        {"per_page": 7},
        None,
        ("load_balancers", "meta"),
    ),
    (
        "vultr.get_load_balancer",
        {"load_balancer_id": "load_balancer-1"},
        "GET",
        "/load-balancers/load_balancer-1",
        None,
        None,
        ("load_balancer",),
    ),
    (
        "vultr.create_load_balancer",
        {"region": "val-region", "label": "val-label"},
        "POST",
        "/load-balancers",
        None,
        {"region": "val-region", "label": "val-label"},
        ("load_balancer",),
    ),
    (
        "vultr.update_load_balancer",
        {"load_balancer_id": "load_balancer-1", "label": "val-label"},
        "PATCH",
        "/load-balancers/load_balancer-1",
        None,
        {"label": "val-label"},
        (),
    ),
    (
        "vultr.delete_load_balancer",
        {"load_balancer_id": "load_balancer-1"},
        "DELETE",
        "/load-balancers/load_balancer-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_load_balancer_forwarding_rules",
        {"load_balancer_id": "load_balancer-1", "per_page": 7},
        "GET",
        "/load-balancers/load_balancer-1/forwarding-rules",
        {"per_page": 7},
        None,
        ("forwarding_rules", "meta"),
    ),
    (
        "vultr.get_load_balancer_forwarding_rule",
        {
            "load_balancer_id": "load_balancer-1",
            "forwarding_rule_id": "forwarding_rule-1",
        },
        "GET",
        "/load-balancers/load_balancer-1/forwarding-rules/forwarding_rule-1",
        None,
        None,
        ("forwarding_rule",),
    ),
    (
        "vultr.create_load_balancer_forwarding_rule",
        {
            "load_balancer_id": "load_balancer-1",
            "frontend_protocol": "http",
            "frontend_port": 7,
            "backend_protocol": "http",
            "backend_port": 7,
        },
        "POST",
        "/load-balancers/load_balancer-1/forwarding-rules",
        None,
        {
            "frontend_protocol": "http",
            "frontend_port": 7,
            "backend_protocol": "http",
            "backend_port": 7,
        },
        (),
    ),
    (
        "vultr.delete_load_balancer_forwarding_rule",
        {
            "load_balancer_id": "load_balancer-1",
            "forwarding_rule_id": "forwarding_rule-1",
        },
        "DELETE",
        "/load-balancers/load_balancer-1/forwarding-rules/forwarding_rule-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_load_balancer_firewall_rules",
        {"load_balancer_id": "load_balancer-1", "per_page": 7},
        "GET",
        "/load-balancers/load_balancer-1/firewall-rules",
        {"per_page": 7},
        None,
        ("firewall_rules", "meta"),
    ),
    (
        "vultr.get_load_balancer_firewall_rule",
        {
            "load_balancer_id": "load_balancer-1",
            "lb_firewall_rule_id": "lb_firewall_rule-1",
        },
        "GET",
        "/load-balancers/load_balancer-1/firewall-rules/lb_firewall_rule-1",
        None,
        None,
        ("firewall_rule",),
    ),
    (
        "vultr.create_load_balancer_firewall_rules",
        {"load_balancer_id": "load_balancer-1", "firewall_rules": ["x1"]},
        "POST",
        "/load-balancers/load_balancer-1/firewall-rules",
        None,
        {"firewall_rules": ["x1"]},
        (),
    ),
    (
        "vultr.delete_load_balancer_firewall_rule",
        {
            "load_balancer_id": "load_balancer-1",
            "lb_firewall_rule_id": "lb_firewall_rule-1",
        },
        "DELETE",
        "/load-balancers/load_balancer-1/firewall-rules/lb_firewall_rule-1",
        None,
        None,
        (),
    ),
    (
        "vultr.delete_load_balancer_ssl",
        {"load_balancer_id": "load_balancer-1"},
        "DELETE",
        "/load-balancers/load_balancer-1/ssl",
        None,
        None,
        (),
    ),
    (
        "vultr.delete_load_balancer_auto_ssl",
        {"load_balancer_id": "load_balancer-1"},
        "DELETE",
        "/load-balancers/load_balancer-1/auto_ssl",
        None,
        None,
        (),
    ),
    (
        "vultr.get_dns_domain",
        {"domain": "example.com"},
        "GET",
        "/domains/example.com",
        None,
        None,
        ("domain",),
    ),
    (
        "vultr.update_dns_domain",
        {"domain": "example.com", "dns_sec": "enabled"},
        "PUT",
        "/domains/example.com",
        None,
        {"dns_sec": "enabled"},
        (),
    ),
    (
        "vultr.delete_dns_domain",
        {"domain": "example.com"},
        "DELETE",
        "/domains/example.com",
        None,
        None,
        (),
    ),
    (
        "vultr.get_dns_soa",
        {"domain": "example.com"},
        "GET",
        "/domains/example.com/soa",
        None,
        None,
        ("dns_soa",),
    ),
    (
        "vultr.update_dns_soa",
        {"domain": "example.com", "nsprimary": "val-nsprimary"},
        "PATCH",
        "/domains/example.com/soa",
        None,
        {"nsprimary": "val-nsprimary"},
        (),
    ),
    (
        "vultr.get_dns_dnssec",
        {"domain": "example.com"},
        "GET",
        "/domains/example.com/dnssec",
        None,
        None,
        ("dns_sec",),
    ),
    (
        "vultr.get_dns_record",
        {"domain": "example.com", "record_id": "record-1"},
        "GET",
        "/domains/example.com/records/record-1",
        None,
        None,
        ("record",),
    ),
    (
        "vultr.get_kubernetes_cluster",
        {"cluster_id": "c1"},
        "GET",
        "/kubernetes/clusters/c1",
        None,
        None,
        ("vke_cluster",),
    ),
    (
        "vultr.update_kubernetes_cluster",
        {"cluster_id": "c1", "label": "val-label"},
        "PUT",
        "/kubernetes/clusters/c1",
        None,
        {"label": "val-label"},
        (),
    ),
    (
        "vultr.list_kubernetes_cluster_upgrades",
        {"cluster_id": "c1"},
        "GET",
        "/kubernetes/clusters/c1/available-upgrades",
        None,
        None,
        ("available_upgrades",),
    ),
    (
        "vultr.list_kubernetes_cluster_resources",
        {"cluster_id": "c1"},
        "GET",
        "/kubernetes/clusters/c1/resources",
        None,
        None,
        ("resources",),
    ),
    (
        "vultr.upgrade_kubernetes_cluster",
        {"cluster_id": "c1", "upgrade_version": "val-upgrade_version"},
        "POST",
        "/kubernetes/clusters/c1/upgrades",
        None,
        {"upgrade_version": "val-upgrade_version"},
        (),
    ),
    (
        "vultr.list_kubernetes_node_pools",
        {"cluster_id": "c1", "per_page": 7},
        "GET",
        "/kubernetes/clusters/c1/node-pools",
        {"per_page": 7},
        None,
        ("node_pools", "meta"),
    ),
    (
        "vultr.get_kubernetes_node_pool",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1"},
        "GET",
        "/kubernetes/clusters/c1/node-pools/node_pool-1",
        None,
        None,
        ("node_pool",),
    ),
    (
        "vultr.create_kubernetes_node_pool",
        {
            "cluster_id": "c1",
            "node_quantity": 7,
            "label": "val-label",
            "plan": "val-plan",
            "tag": "val-tag",
        },
        "POST",
        "/kubernetes/clusters/c1/node-pools",
        None,
        {
            "node_quantity": 7,
            "label": "val-label",
            "plan": "val-plan",
            "tag": "val-tag",
        },
        ("node_pool",),
    ),
    (
        "vultr.update_kubernetes_node_pool",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1", "node_quantity": 7},
        "PATCH",
        "/kubernetes/clusters/c1/node-pools/node_pool-1",
        None,
        {"node_quantity": 7},
        ("node_pool",),
    ),
    (
        "vultr.delete_kubernetes_node_pool",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1"},
        "DELETE",
        "/kubernetes/clusters/c1/node-pools/node_pool-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_kubernetes_nodes",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1", "per_page": 7},
        "GET",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/nodes",
        {"per_page": 7},
        None,
        ("worker_nodes", "meta"),
    ),
    (
        "vultr.delete_kubernetes_node",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1", "node_id": "node-1"},
        "DELETE",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/nodes/node-1",
        None,
        None,
        (),
    ),
    (
        "vultr.recycle_kubernetes_node",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1", "node_id": "node-1"},
        "POST",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/nodes/node-1/recycle",
        None,
        None,
        (),
    ),
    (
        "vultr.list_kubernetes_node_pool_labels",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1"},
        "GET",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/labels",
        None,
        None,
        ("labels",),
    ),
    (
        "vultr.get_kubernetes_node_pool_label",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1", "label_id": "label-1"},
        "GET",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/labels/label-1",
        None,
        None,
        ("label",),
    ),
    (
        "vultr.create_kubernetes_node_pool_label",
        {
            "cluster_id": "c1",
            "node_pool_id": "node_pool-1",
            "key": "val-key",
            "value": "val-value",
        },
        "POST",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/labels",
        None,
        {"key": "val-key", "value": "val-value"},
        ("label",),
    ),
    (
        "vultr.delete_kubernetes_node_pool_label",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1", "label_id": "label-1"},
        "DELETE",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/labels/label-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_kubernetes_node_pool_taints",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1"},
        "GET",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/taints",
        None,
        None,
        ("taints",),
    ),
    (
        "vultr.get_kubernetes_node_pool_taint",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1", "taint_id": "taint-1"},
        "GET",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/taints/taint-1",
        None,
        None,
        ("taint",),
    ),
    (
        "vultr.create_kubernetes_node_pool_taint",
        {
            "cluster_id": "c1",
            "node_pool_id": "node_pool-1",
            "key": "val-key",
            "value": "val-value",
            "effect": "NoSchedule",
        },
        "POST",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/taints",
        None,
        {"key": "val-key", "value": "val-value", "effect": "NoSchedule"},
        ("taint",),
    ),
    (
        "vultr.delete_kubernetes_node_pool_taint",
        {"cluster_id": "c1", "node_pool_id": "node_pool-1", "taint_id": "taint-1"},
        "DELETE",
        "/kubernetes/clusters/c1/node-pools/node_pool-1/taints/taint-1",
        None,
        None,
        (),
    ),
    (
        "vultr.create_object_storage",
        {"cluster_id": "c1", "tier_id": 7},
        "POST",
        "/object-storage",
        None,
        {"cluster_id": "c1", "tier_id": 7},
        ("object_storage",),
    ),
    (
        "vultr.update_object_storage",
        {"object_storage_id": "object_storage-1", "label": "val-label"},
        "PUT",
        "/object-storage/object_storage-1",
        None,
        {"label": "val-label"},
        (),
    ),
    (
        "vultr.delete_object_storage",
        {"object_storage_id": "object_storage-1"},
        "DELETE",
        "/object-storage/object_storage-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_object_storage_clusters",
        {"per_page": 7},
        "GET",
        "/object-storage/clusters",
        {"per_page": 7},
        None,
        ("clusters", "meta"),
    ),
    (
        "vultr.list_object_storage_tiers",
        {},
        "GET",
        "/object-storage/tiers",
        None,
        None,
        ("tiers",),
    ),
    (
        "vultr.list_object_storage_cluster_tiers",
        {"cluster_id": "c1"},
        "GET",
        "/object-storage/clusters/c1/tiers",
        None,
        None,
        ("tiers",),
    ),
    (
        "vultr.regenerate_object_storage_keys",
        {"object_storage_id": "object_storage-1"},
        "POST",
        "/object-storage/object_storage-1/regenerate-keys",
        None,
        None,
        ("s3_credentials",),
    ),
    (
        "vultr.list_object_storage_buckets",
        {"object_storage_id": "object_storage-1"},
        "GET",
        "/object-storage/object_storage-1/bucket",
        None,
        None,
        ("buckets",),
    ),
    (
        "vultr.create_object_storage_bucket",
        {
            "object_storage_id": "object_storage-1",
            "name": "val-name",
            "enable_bucket_versioning": True,
        },
        "POST",
        "/object-storage/object_storage-1/bucket",
        None,
        {"name": "val-name", "enable_bucket_versioning": True},
        (),
    ),
    (
        "vultr.delete_object_storage_bucket",
        {"object_storage_id": "object_storage-1", "bucket_name": "my-bucket"},
        "DELETE",
        "/object-storage/object_storage-1/bucket/my-bucket",
        None,
        None,
        (),
    ),
]

ROUTE_CASES += [
    (
        "vultr.list_database_plans",
        {"engine": "mysql"},
        "GET",
        "/databases/plans",
        {"engine": "mysql"},
        None,
        ("plans", "meta"),
    ),
    (
        "vultr.list_databases",
        {"label": "val-label"},
        "GET",
        "/databases",
        {"label": "val-label"},
        None,
        ("databases", "meta"),
    ),
    (
        "vultr.create_database",
        {
            "database_engine": "mysql",
            "database_engine_version": "val-database_engine_version",
            "region": "val-region",
            "plan": "val-plan",
            "label": "val-label",
            "tag": "val-tag",
        },
        "POST",
        "/databases",
        None,
        {
            "database_engine": "mysql",
            "database_engine_version": "val-database_engine_version",
            "region": "val-region",
            "plan": "val-plan",
            "label": "val-label",
            "tag": "val-tag",
        },
        ("database",),
    ),
    (
        "vultr.get_database",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1",
        None,
        None,
        ("database",),
    ),
    (
        "vultr.update_database",
        {"database_id": "database-1", "region": "val-region"},
        "PUT",
        "/databases/database-1",
        None,
        {"region": "val-region"},
        ("database",),
    ),
    (
        "vultr.delete_database",
        {"database_id": "database-1"},
        "DELETE",
        "/databases/database-1",
        None,
        None,
        (),
    ),
    (
        "vultr.get_database_usage",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/usage",
        None,
        None,
        ("usage",),
    ),
    (
        "vultr.list_database_users",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/users",
        None,
        None,
        ("users", "meta"),
    ),
    (
        "vultr.create_database_user",
        {
            "database_id": "database-1",
            "username": "username-1",
            "password": "val-password",
        },
        "POST",
        "/databases/database-1/users",
        None,
        {"username": "username-1", "password": "val-password"},
        ("user",),
    ),
    (
        "vultr.get_database_user",
        {"database_id": "database-1", "username": "username-1"},
        "GET",
        "/databases/database-1/users/username-1",
        None,
        None,
        ("user",),
    ),
    (
        "vultr.update_database_user",
        {
            "database_id": "database-1",
            "username": "username-1",
            "password": "val-password",
        },
        "PUT",
        "/databases/database-1/users/username-1",
        None,
        {"password": "val-password"},
        ("user",),
    ),
    (
        "vultr.delete_database_user",
        {"database_id": "database-1", "username": "username-1"},
        "DELETE",
        "/databases/database-1/users/username-1",
        None,
        None,
        (),
    ),
    (
        "vultr.update_database_user_acl",
        {
            "database_id": "database-1",
            "username": "username-1",
            "acl_categories": ["x1"],
        },
        "PUT",
        "/databases/database-1/users/username-1/access-control",
        None,
        {"acl_categories": ["x1"]},
        ("user",),
    ),
    (
        "vultr.list_database_dbs",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/dbs",
        None,
        None,
        ("dbs", "meta"),
    ),
    (
        "vultr.create_database_db",
        {"database_id": "database-1", "name": "val-name"},
        "POST",
        "/databases/database-1/dbs",
        None,
        {"name": "val-name"},
        ("db",),
    ),
    (
        "vultr.get_database_db",
        {"database_id": "database-1", "db_name": "db-1"},
        "GET",
        "/databases/database-1/dbs/db-1",
        None,
        None,
        ("db",),
    ),
    (
        "vultr.delete_database_db",
        {"database_id": "database-1", "db_name": "db-1"},
        "DELETE",
        "/databases/database-1/dbs/db-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_database_topics",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/topics",
        None,
        None,
        ("topics", "meta"),
    ),
    (
        "vultr.create_database_topic",
        {
            "database_id": "database-1",
            "name": "val-name",
            "partitions": 7,
            "replication": 7,
            "retention_hours": 7,
            "retention_bytes": 7,
        },
        "POST",
        "/databases/database-1/topics",
        None,
        {
            "name": "val-name",
            "partitions": 7,
            "replication": 7,
            "retention_hours": 7,
            "retention_bytes": 7,
        },
        ("topic",),
    ),
    (
        "vultr.get_database_topic",
        {"database_id": "database-1", "topic_name": "topic-1"},
        "GET",
        "/databases/database-1/topics/topic-1",
        None,
        None,
        ("topic",),
    ),
    (
        "vultr.update_database_topic",
        {
            "database_id": "database-1",
            "topic_name": "topic-1",
            "partitions": 7,
            "replication": 7,
            "retention_hours": 7,
            "retention_bytes": 7,
        },
        "PUT",
        "/databases/database-1/topics/topic-1",
        None,
        {"partitions": 7, "replication": 7, "retention_hours": 7, "retention_bytes": 7},
        ("topic",),
    ),
    (
        "vultr.delete_database_topic",
        {"database_id": "database-1", "topic_name": "topic-1"},
        "DELETE",
        "/databases/database-1/topics/topic-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_database_quotas",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/quotas",
        None,
        None,
        ("quotas", "meta"),
    ),
    (
        "vultr.create_database_quota",
        {
            "database_id": "database-1",
            "client_id": "client-1",
            "user": "val-user",
            "consumer_byte_rate": 7,
            "producer_byte_rate": 7,
            "request_percentage": 7,
        },
        "POST",
        "/databases/database-1/quotas",
        None,
        {
            "client_id": "client-1",
            "user": "val-user",
            "consumer_byte_rate": 7,
            "producer_byte_rate": 7,
            "request_percentage": 7,
        },
        ("quota",),
    ),
    (
        "vultr.get_database_quota",
        {
            "database_id": "database-1",
            "client_id": "client-1",
            "username": "username-1",
        },
        "GET",
        "/databases/database-1/quotas/client-1/username-1",
        None,
        None,
        ("quota",),
    ),
    (
        "vultr.update_database_quota",
        {
            "database_id": "database-1",
            "client_id": "client-1",
            "username": "username-1",
            "consumer_byte_rate": 7,
        },
        "PUT",
        "/databases/database-1/quotas/client-1/username-1",
        None,
        {"consumer_byte_rate": 7},
        ("quota",),
    ),
    (
        "vultr.delete_database_quota",
        {
            "database_id": "database-1",
            "client_id": "client-1",
            "username": "username-1",
        },
        "DELETE",
        "/databases/database-1/quotas/client-1/username-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_database_maintenance_updates",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/maintenance",
        None,
        None,
        ("available_updates",),
    ),
    (
        "vultr.start_database_maintenance",
        {"database_id": "database-1"},
        "POST",
        "/databases/database-1/maintenance",
        None,
        None,
        ("message",),
    ),
    (
        "vultr.list_database_available_connectors",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/available-connectors",
        None,
        None,
        ("available_connectors",),
    ),
    (
        "vultr.get_database_connector_schema",
        {"database_id": "database-1", "connector_class": "val-connector_class"},
        "GET",
        "/databases/database-1/available-connectors/val-connector_class/configuration",
        None,
        None,
        ("configuration_schema",),
    ),
    (
        "vultr.list_database_connectors",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/connectors",
        None,
        None,
        ("connectors", "meta"),
    ),
    (
        "vultr.create_database_connector",
        {
            "database_id": "database-1",
            "name": "val-name",
            "class": "val-class",
            "topics": "val-topics",
            "config": {"k": "v"},
        },
        "POST",
        "/databases/database-1/connectors",
        None,
        {
            "name": "val-name",
            "class": "val-class",
            "topics": "val-topics",
            "config": {"k": "v"},
        },
        ("connector",),
    ),
    (
        "vultr.get_database_connector",
        {"database_id": "database-1", "connector_name": "connector-1"},
        "GET",
        "/databases/database-1/connectors/connector-1",
        None,
        None,
        ("connector",),
    ),
    (
        "vultr.update_database_connector",
        {
            "database_id": "database-1",
            "connector_name": "connector-1",
            "topics": "val-topics",
        },
        "PUT",
        "/databases/database-1/connectors/connector-1",
        None,
        {"topics": "val-topics"},
        ("connector",),
    ),
    (
        "vultr.delete_database_connector",
        {"database_id": "database-1", "connector_name": "connector-1"},
        "DELETE",
        "/databases/database-1/connectors/connector-1",
        None,
        None,
        (),
    ),
    (
        "vultr.get_database_connector_status",
        {"database_id": "database-1", "connector_name": "connector-1"},
        "GET",
        "/databases/database-1/connectors/connector-1/status",
        None,
        None,
        ("connector_status",),
    ),
    (
        "vultr.restart_database_connector",
        {"database_id": "database-1", "connector_name": "connector-1"},
        "POST",
        "/databases/database-1/connectors/connector-1/restart",
        None,
        None,
        (),
    ),
    (
        "vultr.pause_database_connector",
        {"database_id": "database-1", "connector_name": "connector-1"},
        "POST",
        "/databases/database-1/connectors/connector-1/pause",
        None,
        None,
        (),
    ),
    (
        "vultr.resume_database_connector",
        {"database_id": "database-1", "connector_name": "connector-1"},
        "POST",
        "/databases/database-1/connectors/connector-1/resume",
        None,
        None,
        (),
    ),
    (
        "vultr.restart_database_connector_task",
        {"database_id": "database-1", "connector_name": "connector-1", "task_id": 7},
        "POST",
        "/databases/database-1/connectors/connector-1/tasks/7/restart",
        None,
        None,
        (),
    ),
    (
        "vultr.list_database_alerts",
        {"database_id": "database-1", "period": "day"},
        "POST",
        "/databases/database-1/alerts",
        None,
        {"period": "day"},
        ("alerts",),
    ),
    (
        "vultr.get_database_migration",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/migration",
        None,
        None,
        ("migration",),
    ),
    (
        "vultr.start_database_migration",
        {
            "database_id": "database-1",
            "host": "val-host",
            "port": 7,
            "username": "username-1",
            "password": "val-password",
            "ssl": True,
            "database": "val-database",
        },
        "POST",
        "/databases/database-1/migration",
        None,
        {
            "host": "val-host",
            "port": 7,
            "username": "username-1",
            "password": "val-password",
            "database": "val-database",
            "ssl": True,
        },
        ("migration",),
    ),
    (
        "vultr.detach_database_migration",
        {"database_id": "database-1"},
        "DELETE",
        "/databases/database-1/migration",
        None,
        None,
        (),
    ),
    (
        "vultr.create_database_read_replica",
        {"database_id": "database-1", "region": "val-region", "label": "val-label"},
        "POST",
        "/databases/database-1/read-replica",
        None,
        {"region": "val-region", "label": "val-label"},
        ("database",),
    ),
    (
        "vultr.promote_database_read_replica",
        {"database_id": "database-1"},
        "POST",
        "/databases/database-1/promote-read-replica",
        None,
        None,
        (),
    ),
    (
        "vultr.get_database_backups",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/backups",
        None,
        None,
        ("latest_backup", "oldest_backup"),
    ),
    (
        "vultr.restore_database_backup",
        {"database_id": "database-1", "label": "val-label", "type": "latest_backup"},
        "POST",
        "/databases/database-1/restore",
        None,
        {"label": "val-label", "type": "latest_backup"},
        ("database",),
    ),
    (
        "vultr.fork_database",
        {
            "database_id": "database-1",
            "label": "val-label",
            "region": "val-region",
            "plan": "val-plan",
            "type": "latest_backup",
        },
        "POST",
        "/databases/database-1/fork",
        None,
        {
            "label": "val-label",
            "region": "val-region",
            "plan": "val-plan",
            "type": "latest_backup",
        },
        ("database",),
    ),
    (
        "vultr.list_database_connection_pools",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/connection-pools",
        None,
        None,
        ("connections", "connection_pools", "meta"),
    ),
    (
        "vultr.create_database_connection_pool",
        {
            "database_id": "database-1",
            "name": "val-name",
            "database": "val-database",
            "username": "username-1",
            "mode": "session",
            "size": 7,
        },
        "POST",
        "/databases/database-1/connection-pools",
        None,
        {
            "name": "val-name",
            "database": "val-database",
            "username": "username-1",
            "mode": "session",
            "size": 7,
        },
        ("connection_pool",),
    ),
    (
        "vultr.get_database_connection_pool",
        {"database_id": "database-1", "pool_name": "pool-1"},
        "GET",
        "/databases/database-1/connection-pools/pool-1",
        None,
        None,
        ("connection_pool",),
    ),
    (
        "vultr.update_database_connection_pool",
        {
            "database_id": "database-1",
            "pool_name": "pool-1",
            "database": "val-database",
        },
        "PUT",
        "/databases/database-1/connection-pools/pool-1",
        None,
        {"database": "val-database"},
        ("connection_pool",),
    ),
    (
        "vultr.delete_database_connection_pool",
        {"database_id": "database-1", "pool_name": "pool-1"},
        "DELETE",
        "/databases/database-1/connection-pools/pool-1",
        None,
        None,
        (),
    ),
    (
        "vultr.get_database_advanced_options",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/advanced-options",
        None,
        None,
        ("configured_options", "available_options"),
    ),
    (
        "vultr.update_database_advanced_options",
        {"database_id": "database-1", "options": {"k": "v"}},
        "PUT",
        "/databases/database-1/advanced-options",
        None,
        {"k": "v"},
        ("configured_options", "available_options"),
    ),
    (
        "vultr.get_database_kafka_rest_options",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/advanced-options/kafka-rest",
        None,
        None,
        ("configured_options", "available_options"),
    ),
    (
        "vultr.update_database_kafka_rest_options",
        {"database_id": "database-1", "options": {"k": "v"}},
        "PUT",
        "/databases/database-1/advanced-options/kafka-rest",
        None,
        {"k": "v"},
        ("configured_options", "available_options"),
    ),
    (
        "vultr.get_database_schema_registry_options",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/advanced-options/schema-registry",
        None,
        None,
        ("configured_options", "available_options"),
    ),
    (
        "vultr.update_database_schema_registry_options",
        {"database_id": "database-1", "options": {"k": "v"}},
        "PUT",
        "/databases/database-1/advanced-options/schema-registry",
        None,
        {"k": "v"},
        ("configured_options", "available_options"),
    ),
    (
        "vultr.get_database_kafka_connect_options",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/advanced-options/kafka-connect",
        None,
        None,
        ("configured_options", "available_options"),
    ),
    (
        "vultr.update_database_kafka_connect_options",
        {"database_id": "database-1", "options": {"k": "v"}},
        "PUT",
        "/databases/database-1/advanced-options/kafka-connect",
        None,
        {"k": "v"},
        ("configured_options", "available_options"),
    ),
    (
        "vultr.list_database_versions",
        {"database_id": "database-1"},
        "GET",
        "/databases/database-1/version-upgrade",
        None,
        None,
        ("available_versions",),
    ),
    (
        "vultr.start_database_version_upgrade",
        {"database_id": "database-1", "version": "val-version"},
        "POST",
        "/databases/database-1/version-upgrade",
        None,
        {"version": "val-version"},
        ("message",),
    ),
]

ROUTE_CASES += [
    (
        "vultr.list_vpc_nat_gateways",
        {"vpc_id": "vpc-1", "per_page": 7},
        "GET",
        "/vpcs/vpc-1/nat-gateway",
        {"per_page": 7},
        None,
        ("nat_gateways", "meta"),
    ),
    (
        "vultr.create_vpc_nat_gateway",
        {"vpc_id": "vpc-1", "label": "val-label"},
        "POST",
        "/vpcs/vpc-1/nat-gateway",
        None,
        {"label": "val-label"},
        ("nat_gateway",),
    ),
    (
        "vultr.get_vpc_nat_gateway",
        {"vpc_id": "vpc-1", "nat_gateway_id": "nat_gateway-1"},
        "GET",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1",
        None,
        None,
        ("nat_gateway",),
    ),
    (
        "vultr.update_vpc_nat_gateway",
        {"vpc_id": "vpc-1", "nat_gateway_id": "nat_gateway-1", "label": "val-label"},
        "PUT",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1",
        None,
        {"label": "val-label"},
        ("nat_gateway",),
    ),
    (
        "vultr.delete_vpc_nat_gateway",
        {"vpc_id": "vpc-1", "nat_gateway_id": "nat_gateway-1"},
        "DELETE",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_nat_gateway_firewall_rules",
        {"vpc_id": "vpc-1", "nat_gateway_id": "nat_gateway-1", "per_page": 7},
        "GET",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/firewall-rules",
        {"per_page": 7},
        None,
        ("firewall_rules", "meta"),
    ),
    (
        "vultr.create_nat_gateway_firewall_rule",
        {
            "vpc_id": "vpc-1",
            "nat_gateway_id": "nat_gateway-1",
            "protocol": "tcp",
            "port": "val-port",
            "subnet": "val-subnet",
            "subnet_size": 7,
            "notes": "val-notes",
        },
        "POST",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/firewall-rules",
        None,
        {
            "protocol": "tcp",
            "port": "val-port",
            "subnet": "val-subnet",
            "subnet_size": 7,
            "notes": "val-notes",
        },
        ("firewall_rule",),
    ),
    (
        "vultr.get_nat_gateway_firewall_rule",
        {
            "vpc_id": "vpc-1",
            "nat_gateway_id": "nat_gateway-1",
            "nat_rule_id": "nat_rule-1",
        },
        "GET",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/firewall-rules/nat_rule-1",
        None,
        None,
        ("firewall_rule",),
    ),
    (
        "vultr.update_nat_gateway_firewall_rule",
        {
            "vpc_id": "vpc-1",
            "nat_gateway_id": "nat_gateway-1",
            "nat_rule_id": "nat_rule-1",
            "notes": "val-notes",
        },
        "PUT",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/firewall-rules/nat_rule-1",
        None,
        {"notes": "val-notes"},
        ("firewall_rule",),
    ),
    (
        "vultr.delete_nat_gateway_firewall_rule",
        {
            "vpc_id": "vpc-1",
            "nat_gateway_id": "nat_gateway-1",
            "nat_rule_id": "nat_rule-1",
        },
        "DELETE",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/firewall-rules/nat_rule-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_nat_gateway_port_forwarding_rules",
        {"vpc_id": "vpc-1", "nat_gateway_id": "nat_gateway-1", "per_page": 7},
        "GET",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/port-forwarding-rules",
        {"per_page": 7},
        None,
        ("port_forwarding_rules", "meta"),
    ),
    (
        "vultr.create_nat_gateway_port_forwarding_rule",
        {
            "vpc_id": "vpc-1",
            "nat_gateway_id": "nat_gateway-1",
            "name": "val-name",
            "internal_ip": "val-internal_ip",
            "protocol": "tcp",
            "external_port": 7,
            "internal_port": 7,
            "description": "val-description",
        },
        "POST",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/port-forwarding-rules",
        None,
        {
            "name": "val-name",
            "description": "val-description",
            "internal_ip": "val-internal_ip",
            "protocol": "tcp",
            "external_port": 7,
            "internal_port": 7,
        },
        ("port_forwarding_rule",),
    ),
    (
        "vultr.get_nat_gateway_port_forwarding_rule",
        {
            "vpc_id": "vpc-1",
            "nat_gateway_id": "nat_gateway-1",
            "nat_rule_id": "nat_rule-1",
        },
        "GET",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/port-forwarding-rules/nat_rule-1",
        None,
        None,
        ("port_forwarding_rule",),
    ),
    (
        "vultr.update_nat_gateway_port_forwarding_rule",
        {
            "vpc_id": "vpc-1",
            "nat_gateway_id": "nat_gateway-1",
            "nat_rule_id": "nat_rule-1",
            "name": "val-name",
        },
        "PUT",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/port-forwarding-rules/nat_rule-1",
        None,
        {"name": "val-name"},
        ("port_forwarding_rule",),
    ),
    (
        "vultr.delete_nat_gateway_port_forwarding_rule",
        {
            "vpc_id": "vpc-1",
            "nat_gateway_id": "nat_gateway-1",
            "nat_rule_id": "nat_rule-1",
        },
        "DELETE",
        "/vpcs/vpc-1/nat-gateway/nat_gateway-1/global/port-forwarding-rules/nat_rule-1",
        None,
        None,
        (),
    ),
]

ROUTE_CASES += [
    (
        "vultr.list_cdn_pull_zones",
        {},
        "GET",
        "/cdns/pull-zones",
        None,
        None,
        ("pull_zones", "meta"),
    ),
    (
        "vultr.create_cdn_pull_zone",
        {
            "label": "val-label",
            "origin_scheme": "http",
            "origin_domain": "val-origin_domain",
            "vanity_domain": "val-vanity_domain",
        },
        "POST",
        "/cdns/pull-zones",
        None,
        {
            "label": "val-label",
            "vanity_domain": "val-vanity_domain",
            "origin_scheme": "http",
            "origin_domain": "val-origin_domain",
        },
        ("pull_zone",),
    ),
    (
        "vultr.get_cdn_pull_zone",
        {"pull_zone_id": "pull_zone-1"},
        "GET",
        "/cdns/pull-zones/pull_zone-1",
        None,
        None,
        ("pull_zone",),
    ),
    (
        "vultr.update_cdn_pull_zone",
        {"pull_zone_id": "pull_zone-1", "label": "val-label"},
        "PUT",
        "/cdns/pull-zones/pull_zone-1",
        None,
        {"label": "val-label"},
        ("pull_zone",),
    ),
    (
        "vultr.delete_cdn_pull_zone",
        {"pull_zone_id": "pull_zone-1"},
        "DELETE",
        "/cdns/pull-zones/pull_zone-1",
        None,
        None,
        (),
    ),
    (
        "vultr.purge_cdn_pull_zone",
        {"pull_zone_id": "pull_zone-1"},
        "GET",
        "/cdns/pull-zones/pull_zone-1/purge",
        None,
        None,
        (),
    ),
    (
        "vultr.list_cdn_push_zones",
        {},
        "GET",
        "/cdns/push-zones",
        None,
        None,
        ("push_zones", "meta"),
    ),
    (
        "vultr.create_cdn_push_zone",
        {"label": "val-label", "vanity_domain": "val-vanity_domain"},
        "POST",
        "/cdns/push-zones",
        None,
        {"label": "val-label", "vanity_domain": "val-vanity_domain"},
        ("push_zone",),
    ),
    (
        "vultr.get_cdn_push_zone",
        {"push_zone_id": "push_zone-1"},
        "GET",
        "/cdns/push-zones/push_zone-1",
        None,
        None,
        ("push_zone",),
    ),
    (
        "vultr.update_cdn_push_zone",
        {"push_zone_id": "push_zone-1", "label": "val-label"},
        "PUT",
        "/cdns/push-zones/push_zone-1",
        None,
        {"label": "val-label"},
        ("push_zone",),
    ),
    (
        "vultr.delete_cdn_push_zone",
        {"push_zone_id": "push_zone-1"},
        "DELETE",
        "/cdns/push-zones/push_zone-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_cdn_push_zone_files",
        {"push_zone_id": "push_zone-1"},
        "GET",
        "/cdns/push-zones/push_zone-1/files",
        None,
        None,
        ("files", "count", "total_size"),
    ),
    (
        "vultr.get_cdn_push_zone_file",
        {"push_zone_id": "push_zone-1", "file_name": "file-1"},
        "GET",
        "/cdns/push-zones/push_zone-1/files/file-1",
        None,
        None,
        ("file",),
    ),
    (
        "vultr.delete_cdn_push_zone_file",
        {"push_zone_id": "push_zone-1", "file_name": "file-1"},
        "DELETE",
        "/cdns/push-zones/push_zone-1/files/file-1",
        None,
        None,
        (),
    ),
]

ROUTE_CASES += [
    (
        "vultr.list_registries",
        {"per_page": 7},
        "GET",
        "/registries",
        {"per_page": 7},
        None,
        ("registries", "meta"),
    ),
    (
        "vultr.create_registry",
        {
            "name": "val-name",
            "public": True,
            "region": "val-region",
            "plan": "start_up",
        },
        "POST",
        "/registry",
        None,
        {
            "name": "val-name",
            "public": True,
            "region": "val-region",
            "plan": "start_up",
        },
        ("registry",),
    ),
    (
        "vultr.get_registry",
        {"registry_id": "registry-1"},
        "GET",
        "/registry/registry-1",
        None,
        None,
        ("registry",),
    ),
    (
        "vultr.update_registry",
        {"registry_id": "registry-1", "public": True},
        "PUT",
        "/registry/registry-1",
        None,
        {"public": True},
        ("registry",),
    ),
    (
        "vultr.delete_registry",
        {"registry_id": "registry-1"},
        "DELETE",
        "/registry/registry-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_registry_repositories",
        {"registry_id": "registry-1", "per_page": 7},
        "GET",
        "/registry/registry-1/repositories",
        {"per_page": 7},
        None,
        ("repositories", "meta"),
    ),
    (
        "vultr.get_registry_repository",
        {"registry_id": "registry-1", "image_name": "image-1"},
        "GET",
        "/registry/registry-1/repository/image-1",
        None,
        None,
        ("repository",),
    ),
    (
        "vultr.update_registry_repository",
        {
            "registry_id": "registry-1",
            "image_name": "image-1",
            "description": "val-description",
        },
        "PUT",
        "/registry/registry-1/repository/image-1",
        None,
        {"description": "val-description"},
        ("repository",),
    ),
    (
        "vultr.delete_registry_repository",
        {"registry_id": "registry-1", "image_name": "image-1"},
        "DELETE",
        "/registry/registry-1/repository/image-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_registry_artifacts",
        {"registry_id": "registry-1", "image_name": "image-1", "per_page": 7},
        "GET",
        "/registry/registry-1/repository/image-1/artifacts",
        {"per_page": 7},
        None,
        ("artifacts", "meta"),
    ),
    (
        "vultr.get_registry_artifact",
        {"registry_id": "registry-1", "image_name": "image-1", "digest": "val-digest"},
        "GET",
        "/registry/registry-1/repository/image-1/artifact/val-digest",
        None,
        None,
        ("artifact",),
    ),
    (
        "vultr.delete_registry_artifact",
        {"registry_id": "registry-1", "image_name": "image-1", "digest": "val-digest"},
        "DELETE",
        "/registry/registry-1/repository/image-1/artifact/val-digest",
        None,
        None,
        (),
    ),
    (
        "vultr.list_registry_replications",
        {"registry_id": "registry-1", "per_page": 7},
        "GET",
        "/registry/registry-1/replications",
        {"per_page": 7},
        None,
        ("replications", "meta"),
    ),
    (
        "vultr.create_registry_replication",
        {"registry_id": "registry-1", "region": "val-region"},
        "POST",
        "/registry/registry-1/replication",
        None,
        {"region": "val-region"},
        ("replication",),
    ),
    (
        "vultr.get_registry_replication",
        {"registry_id": "registry-1", "replication_region": "val-replication_region"},
        "GET",
        "/registry/registry-1/replication/val-replication_region",
        None,
        None,
        ("replication",),
    ),
    (
        "vultr.delete_registry_replication",
        {"registry_id": "registry-1", "replication_region": "val-replication_region"},
        "DELETE",
        "/registry/registry-1/replication/val-replication_region",
        None,
        None,
        (),
    ),
    (
        "vultr.update_registry_retention_schedule",
        {"registry_id": "registry-1", "cron": "val-cron"},
        "PUT",
        "/registry/registry-1/retention/schedule",
        None,
        {"cron": "val-cron"},
        ("schedule",),
    ),
    (
        "vultr.execute_registry_retention",
        {"registry_id": "registry-1", "dry_run": True},
        "POST",
        "/registry/registry-1/retention/executions",
        None,
        {"dry_run": True},
        ("execution",),
    ),
    (
        "vultr.list_registry_retention_rules",
        {"registry_id": "registry-1", "per_page": 7},
        "GET",
        "/registry/registry-1/retention/rules",
        {"per_page": 7},
        None,
        ("retention_rules", "meta"),
    ),
    (
        "vultr.create_registry_retention_rule",
        {"registry_id": "registry-1", "rule_type": "val-rule_type", "count": 7},
        "POST",
        "/registry/registry-1/retention/rules",
        None,
        {"rule_type": "val-rule_type", "count": 7},
        ("retention_rule",),
    ),
    (
        "vultr.get_registry_retention_rule",
        {"registry_id": "registry-1", "retention_rule_id": 7},
        "GET",
        "/registry/registry-1/retention/rules/7",
        None,
        None,
        ("retention_rule",),
    ),
    (
        "vultr.update_registry_retention_rule",
        {"registry_id": "registry-1", "retention_rule_id": 7, "disabled": True},
        "PUT",
        "/registry/registry-1/retention/rules/7",
        None,
        {"disabled": True},
        ("retention_rule",),
    ),
    (
        "vultr.delete_registry_retention_rule",
        {"registry_id": "registry-1", "retention_rule_id": 7},
        "DELETE",
        "/registry/registry-1/retention/rules/7",
        None,
        None,
        (),
    ),
    (
        "vultr.list_registry_robots",
        {"registry_id": "registry-1", "per_page": 7},
        "GET",
        "/registry/registry-1/robots",
        {"per_page": 7},
        None,
        ("robots", "meta"),
    ),
    (
        "vultr.get_registry_robot",
        {"registry_id": "registry-1", "robot_name": "robot-1"},
        "GET",
        "/registry/registry-1/robot/robot-1",
        None,
        None,
        ("robot",),
    ),
    (
        "vultr.update_registry_robot",
        {
            "registry_id": "registry-1",
            "robot_name": "robot-1",
            "description": "val-description",
        },
        "PUT",
        "/registry/registry-1/robot/robot-1",
        None,
        {"description": "val-description"},
        ("robot",),
    ),
    (
        "vultr.delete_registry_robot",
        {"registry_id": "registry-1", "robot_name": "robot-1"},
        "DELETE",
        "/registry/registry-1/robot/robot-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_registry_regions",
        {"per_page": 7},
        "GET",
        "/registry/region/list",
        {"per_page": 7},
        None,
        ("regions", "meta"),
    ),
    (
        "vultr.list_registry_plans",
        {},
        "GET",
        "/registry/plan/list",
        None,
        None,
        ("plans",),
    ),
]

ROUTE_CASES += [
    (
        "vultr.list_vfs",
        {"per_page": 7},
        "GET",
        "/vfs",
        {"per_page": 7},
        None,
        ("vfs", "meta"),
    ),
    (
        "vultr.create_vfs",
        {
            "region": "val-region",
            "label": "val-label",
            "storage_size": {"k": "v"},
            "disk_type": "nvme",
        },
        "POST",
        "/vfs",
        None,
        {
            "region": "val-region",
            "label": "val-label",
            "storage_size": {"k": "v"},
            "disk_type": "nvme",
        },
        ("vfs",),
    ),
    ("vultr.get_vfs", {"vfs_id": "vfs-1"}, "GET", "/vfs/vfs-1", None, None, ("vfs",)),
    (
        "vultr.update_vfs",
        {"vfs_id": "vfs-1", "label": "val-label"},
        "PUT",
        "/vfs/vfs-1",
        None,
        {"label": "val-label"},
        ("vfs",),
    ),
    ("vultr.delete_vfs", {"vfs_id": "vfs-1"}, "DELETE", "/vfs/vfs-1", None, None, ()),
    (
        "vultr.list_vfs_attachments",
        {"vfs_id": "vfs-1"},
        "GET",
        "/vfs/vfs-1/attachments",
        None,
        None,
        ("attachments",),
    ),
    (
        "vultr.attach_vfs",
        {"vfs_id": "vfs-1", "target_id": "target-1"},
        "PUT",
        "/vfs/vfs-1/attachments/target-1",
        None,
        None,
        ("attachment",),
    ),
    (
        "vultr.get_vfs_attachment",
        {"vfs_id": "vfs-1", "target_id": "target-1"},
        "GET",
        "/vfs/vfs-1/attachments/target-1",
        None,
        None,
        ("attachment",),
    ),
    (
        "vultr.detach_vfs",
        {"vfs_id": "vfs-1", "target_id": "target-1"},
        "DELETE",
        "/vfs/vfs-1/attachments/target-1",
        None,
        None,
        (),
    ),
]

ROUTE_CASES += [
    ("vultr.list_inference", {}, "GET", "/inference", None, None, ("subscriptions",)),
    (
        "vultr.create_inference",
        {"label": "val-label"},
        "POST",
        "/inference",
        None,
        {"label": "val-label"},
        ("subscription",),
    ),
    (
        "vultr.get_inference",
        {"inference_id": "inference-1"},
        "GET",
        "/inference/inference-1",
        None,
        None,
        ("subscription",),
    ),
    (
        "vultr.update_inference",
        {"inference_id": "inference-1", "label": "val-label"},
        "PATCH",
        "/inference/inference-1",
        None,
        {"label": "val-label"},
        ("subscription",),
    ),
    (
        "vultr.delete_inference",
        {"inference_id": "inference-1"},
        "DELETE",
        "/inference/inference-1",
        None,
        None,
        (),
    ),
    (
        "vultr.get_inference_usage",
        {"inference_id": "inference-1"},
        "GET",
        "/inference/inference-1/usage",
        None,
        None,
        ("usage",),
    ),
]

ROUTE_CASES += [
    (
        "vultr.list_users",
        {"per_page": 7},
        "GET",
        "/users",
        {"per_page": 7},
        None,
        ("users", "meta"),
    ),
    (
        "vultr.create_user",
        {"email": "val-email", "name": "val-name", "password": "val-password"},
        "POST",
        "/users",
        None,
        {"email": "val-email", "name": "val-name", "password": "val-password"},
        ("user",),
    ),
    (
        "vultr.get_user",
        {"user_id": "user-1"},
        "GET",
        "/users/user-1",
        None,
        None,
        ("user",),
    ),
    (
        "vultr.update_user",
        {"user_id": "user-1", "email": "val-email"},
        "PATCH",
        "/users/user-1",
        None,
        {"email": "val-email"},
        (),
    ),
    (
        "vultr.delete_user",
        {"user_id": "user-1"},
        "DELETE",
        "/users/user-1",
        None,
        None,
        (),
    ),
]

ROUTE_CASES += [
    (
        "vultr.list_organizations",
        {"per_page": 7},
        "GET",
        "/organizations",
        {"per_page": 7},
        None,
        ("orgs", "meta"),
    ),
    (
        "vultr.create_organization",
        {"name": "val-name", "type": "Personal/Team"},
        "POST",
        "/organizations",
        None,
        {"name": "val-name", "type": "Personal/Team"},
        ("organization",),
    ),
    (
        "vultr.get_organization",
        {"organization_id": "organization-1"},
        "GET",
        "/organizations/organization-1",
        None,
        None,
        ("organization",),
    ),
    (
        "vultr.update_organization",
        {"organization_id": "organization-1", "name": "val-name"},
        "PUT",
        "/organizations/organization-1",
        None,
        {"name": "val-name"},
        ("organization",),
    ),
    (
        "vultr.delete_organization",
        {"organization_id": "organization-1"},
        "DELETE",
        "/organizations/organization-1",
        None,
        None,
        (),
    ),
    (
        "vultr.restore_organization",
        {"organization_id": "organization-1"},
        "PATCH",
        "/organizations/organization-1/restore",
        None,
        None,
        (),
    ),
    (
        "vultr.remove_organization_user",
        {"organization_id": "organization-1", "user_id": "user-1"},
        "DELETE",
        "/organizations/organization-1/user/user-1",
        None,
        None,
        (),
    ),
    (
        "vultr.suspend_organization_user",
        {"organization_id": "organization-1", "user_id": "user-1"},
        "PUT",
        "/organizations/organization-1/user/user-1/suspend",
        None,
        None,
        (),
    ),
    (
        "vultr.unsuspend_organization_user",
        {"organization_id": "organization-1", "user_id": "user-1"},
        "PUT",
        "/organizations/organization-1/user/user-1/unsuspend",
        None,
        None,
        (),
    ),
    (
        "vultr.list_organization_suspended_users",
        {"organization_id": "organization-1", "per_page": 7},
        "GET",
        "/organizations/organization-1/suspended-users",
        {"per_page": 7},
        None,
        ("users", "meta"),
    ),
    (
        "vultr.list_invitations",
        {"per_page": 7},
        "GET",
        "/invitation",
        {"per_page": 7},
        None,
        ("invites", "meta"),
    ),
    (
        "vultr.create_invitation",
        {"email_invited": "val-email_invited", "permissions": {"k": "v"}},
        "POST",
        "/invitation",
        None,
        {"email_invited": "val-email_invited", "permissions": {"k": "v"}},
        ("invitation",),
    ),
    (
        "vultr.get_invitation",
        {"invitation_id": "invitation-1"},
        "GET",
        "/invitation/invitation-1",
        None,
        None,
        ("invitation",),
    ),
    (
        "vultr.resend_invitation",
        {"invitation_id": "invitation-1"},
        "POST",
        "/invitation/invitation-1/resend",
        None,
        None,
        ("invitation",),
    ),
    (
        "vultr.list_groups",
        {"per_page": 7},
        "GET",
        "/groups",
        {"per_page": 7},
        None,
        ("groups", "meta"),
    ),
    (
        "vultr.create_group",
        {"display_name": "display-1", "description": "val-description"},
        "POST",
        "/groups",
        None,
        {"display_name": "display-1", "description": "val-description"},
        ("group",),
    ),
    (
        "vultr.get_group",
        {"group_id": "group-1"},
        "GET",
        "/groups/group-1",
        None,
        None,
        ("group",),
    ),
    (
        "vultr.update_group",
        {"group_id": "group-1", "display_name": "display-1"},
        "PUT",
        "/groups/group-1",
        None,
        {"display_name": "display-1"},
        ("group",),
    ),
    (
        "vultr.delete_group",
        {"group_id": "group-1"},
        "DELETE",
        "/groups/group-1",
        None,
        None,
        (),
    ),
    (
        "vultr.add_group_member",
        {"group_id": "group-1", "user_id": "user-1", "display_name": "display-1"},
        "POST",
        "/groups/group-1/members",
        None,
        {"user_id": "user-1", "display_name": "display-1"},
        (),
    ),
    (
        "vultr.remove_group_member",
        {"group_id": "group-1", "user_id": "user-1"},
        "DELETE",
        "/groups/group-1/members/user-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_group_policies",
        {"group_id": "group-1"},
        "GET",
        "/groups/group-1/policies",
        None,
        None,
        ("policies", "meta"),
    ),
    (
        "vultr.list_group_roles",
        {"group_id": "group-1"},
        "GET",
        "/groups/group-1/roles",
        None,
        None,
        ("roles", "meta"),
    ),
    (
        "vultr.list_roles",
        {"per_page": 7},
        "GET",
        "/roles",
        {"per_page": 7},
        None,
        ("roles", "meta"),
    ),
    (
        "vultr.create_role",
        {"name": "val-name", "description": "val-description"},
        "POST",
        "/roles",
        None,
        {"name": "val-name", "description": "val-description"},
        ("role",),
    ),
    (
        "vultr.get_role",
        {"role_id": "role-1"},
        "GET",
        "/roles/role-1",
        None,
        None,
        ("role",),
    ),
    (
        "vultr.update_role",
        {"role_id": "role-1", "name": "val-name"},
        "PUT",
        "/roles/role-1",
        None,
        {"name": "val-name"},
        ("role",),
    ),
    (
        "vultr.delete_role",
        {"role_id": "role-1"},
        "DELETE",
        "/roles/role-1",
        None,
        None,
        (),
    ),
    (
        "vultr.restore_role",
        {"role_id": "role-1"},
        "PATCH",
        "/roles/role-1/restore",
        None,
        None,
        ("role",),
    ),
    (
        "vultr.list_policies",
        {"per_page": 7},
        "GET",
        "/policies",
        {"per_page": 7},
        None,
        ("policies", "meta"),
    ),
    (
        "vultr.create_policy",
        {
            "name": "val-name",
            "policy_document": {"k": "v"},
            "description": "val-description",
        },
        "POST",
        "/policies",
        None,
        {
            "name": "val-name",
            "description": "val-description",
            "policy_document": {"k": "v"},
        },
        ("policy",),
    ),
    (
        "vultr.get_policy",
        {"policy_id": "policy-1"},
        "GET",
        "/policies/policy-1",
        None,
        None,
        ("policy",),
    ),
    (
        "vultr.update_policy",
        {"policy_id": "policy-1", "name": "val-name"},
        "PUT",
        "/policies/policy-1",
        None,
        {"name": "val-name"},
        ("policy",),
    ),
    (
        "vultr.delete_policy",
        {"policy_id": "policy-1"},
        "DELETE",
        "/policies/policy-1",
        None,
        None,
        (),
    ),
    (
        "vultr.restore_policy",
        {"policy_id": "policy-1"},
        "PATCH",
        "/policies/policy-1/restore",
        None,
        None,
        ("policy",),
    ),
    (
        "vultr.list_role_policies",
        {"role_id": "role-1", "per_page": 7},
        "GET",
        "/roles/role-1/policies",
        {"per_page": 7},
        None,
        ("policies", "meta"),
    ),
    (
        "vultr.attach_role_policy",
        {"role_id": "role-1", "policy_id": "policy-1"},
        "POST",
        "/roles/role-1/policies",
        None,
        {"policy_id": "policy-1"},
        ("attachment",),
    ),
    (
        "vultr.detach_role_policy",
        {"role_id": "role-1", "policy_id": "policy-1"},
        "DELETE",
        "/roles/role-1/policies/policy-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_role_users",
        {"role_id": "role-1", "per_page": 7},
        "GET",
        "/roles/role-1/users",
        {"per_page": 7},
        None,
        ("assignments", "meta"),
    ),
    (
        "vultr.attach_role_user",
        {"role_id": "role-1", "user_id": "user-1"},
        "POST",
        "/roles/role-1/users/user-1",
        None,
        None,
        ("assignment",),
    ),
    (
        "vultr.detach_role_user",
        {"role_id": "role-1", "user_id": "user-1"},
        "DELETE",
        "/roles/role-1/users/user-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_role_groups",
        {"role_id": "role-1", "per_page": 7},
        "GET",
        "/roles/role-1/groups",
        {"per_page": 7},
        None,
        ("assignments", "meta"),
    ),
    (
        "vultr.attach_role_group",
        {"role_id": "role-1", "group_id": "group-1"},
        "POST",
        "/roles/role-1/groups/group-1",
        None,
        None,
        ("assignment",),
    ),
    (
        "vultr.detach_role_group",
        {"role_id": "role-1", "group_id": "group-1"},
        "DELETE",
        "/roles/role-1/groups/group-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_policy_users",
        {"policy_id": "policy-1", "per_page": 7},
        "GET",
        "/policies/policy-1/users",
        {"per_page": 7},
        None,
        ("users", "meta"),
    ),
    (
        "vultr.attach_policy_user",
        {"policy_id": "policy-1", "user_id": "user-1"},
        "POST",
        "/policies/policy-1/users/user-1",
        None,
        None,
        (),
    ),
    (
        "vultr.detach_policy_user",
        {"policy_id": "policy-1", "user_id": "user-1"},
        "DELETE",
        "/policies/policy-1/users/user-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_policy_groups",
        {"policy_id": "policy-1", "per_page": 7},
        "GET",
        "/policies/policy-1/groups",
        {"per_page": 7},
        None,
        ("groups", "meta"),
    ),
    (
        "vultr.attach_policy_group",
        {"policy_id": "policy-1", "group_id": "group-1"},
        "POST",
        "/policies/policy-1/groups/group-1",
        None,
        None,
        (),
    ),
    (
        "vultr.detach_policy_group",
        {"policy_id": "policy-1", "group_id": "group-1"},
        "DELETE",
        "/policies/policy-1/groups/group-1",
        None,
        None,
        (),
    ),
    (
        "vultr.list_role_trusts",
        {"per_page": 7},
        "GET",
        "/role-trusts",
        {"per_page": 7},
        None,
        ("role_trusts", "meta"),
    ),
    (
        "vultr.create_role_trust",
        {
            "role_id": "role-1",
            "trust_type": "TemporaryAssumption",
            "trusted_user_id": "trusted_user-1",
        },
        "POST",
        "/role-trusts",
        None,
        {
            "role_id": "role-1",
            "trusted_user_id": "trusted_user-1",
            "trust_type": "TemporaryAssumption",
        },
        ("role_trust",),
    ),
    (
        "vultr.get_role_trust",
        {"role_trust_id": "role_trust-1"},
        "GET",
        "/role-trusts/role_trust-1",
        None,
        None,
        ("role_trust",),
    ),
    (
        "vultr.update_role_trust",
        {
            "role_trust_id": "role_trust-1",
            "role_id": "role-1",
            "valid_until": "2026-12-31T23:59:59Z",
        },
        "PUT",
        "/role-trusts/role_trust-1",
        None,
        {"valid_until": "2026-12-31T23:59:59Z"},
        ("role_trust",),
    ),
    (
        "vultr.delete_role_trust",
        {"role_trust_id": "role_trust-1"},
        "DELETE",
        "/role-trusts/role_trust-1",
        None,
        None,
        (),
    ),
    (
        "vultr.restore_role_trust",
        {"role_trust_id": "role_trust-1"},
        "PATCH",
        "/role-trusts/role_trust-1/restore",
        None,
        None,
        ("role_trust",),
    ),
    (
        "vultr.list_role_trusts_by_role",
        {"role_id": "role-1"},
        "GET",
        "/role-trusts/by-role/role-1",
        None,
        None,
        ("role_trusts", "meta"),
    ),
    (
        "vultr.list_assumable_role_trusts",
        {"user_id": "user-1"},
        "GET",
        "/role-trusts/assumable/user-1",
        None,
        None,
        ("assumable_roles", "meta"),
    ),
    (
        "vultr.list_role_sessions",
        {"user_id": "user-1"},
        "GET",
        "/assumed-roles/users/user-1/sessions",
        None,
        None,
        ("sessions", "meta"),
    ),
    (
        "vultr.list_user_groups",
        {"user_id": "user-1", "per_page": 7},
        "GET",
        "/users/user-1/groups",
        {"per_page": 7},
        None,
        ("groups", "meta"),
    ),
    (
        "vultr.list_user_roles",
        {"user_id": "user-1", "per_page": 7},
        "GET",
        "/users/user-1/roles",
        {"per_page": 7},
        None,
        ("roles", "meta"),
    ),
    (
        "vultr.list_user_policies",
        {"user_id": "user-1", "per_page": 7},
        "GET",
        "/users/user-1/policies",
        {"per_page": 7},
        None,
        ("policies", "meta"),
    ),
    (
        "vultr.list_my_groups",
        {"per_page": 7},
        "GET",
        "/users/me/groups",
        {"per_page": 7},
        None,
        ("groups", "meta"),
    ),
    (
        "vultr.list_my_roles",
        {"per_page": 7},
        "GET",
        "/users/me/roles",
        {"per_page": 7},
        None,
        ("roles", "meta"),
    ),
    (
        "vultr.list_my_policies",
        {"per_page": 7},
        "GET",
        "/users/me/policies",
        {"per_page": 7},
        None,
        ("policies", "meta"),
    ),
]

ROUTE_CASES += [
    (
        "vultr.list_oidc_providers",
        {},
        "GET",
        "/oidc/provider",
        None,
        None,
        ("providers",),
    ),
    (
        "vultr.create_oidc_provider",
        {"name": "val-name"},
        "POST",
        "/oidc/provider",
        None,
        {"name": "val-name"},
        ("provider",),
    ),
    (
        "vultr.get_oidc_provider",
        {"oidc_provider_id": "oidc_provider-1"},
        "GET",
        "/oidc/provider/oidc_provider-1",
        None,
        None,
        ("provider",),
    ),
    (
        "vultr.delete_oidc_provider",
        {"oidc_provider_id": "oidc_provider-1"},
        "DELETE",
        "/oidc/provider/oidc_provider-1",
        None,
        None,
        (),
    ),
    (
        "vultr.get_oidc_configuration",
        {"oidc_provider_id": "oidc_provider-1"},
        "GET",
        "/oidc/oidc_provider-1/.well-known/openid-configuration",
        None,
        None,
        ("configuration",),
    ),
    ("vultr.list_oidc_issuers", {}, "GET", "/oidc/issuer", None, None, ("issuers",)),
    (
        "vultr.create_oidc_issuer",
        {"issuer": {"k": "v"}},
        "POST",
        "/oidc/issuer",
        None,
        {"issuer": {"k": "v"}},
        ("issuer",),
    ),
    (
        "vultr.get_oidc_issuer",
        {"oidc_issuer_id": "oidc_issuer-1"},
        "GET",
        "/oidc/issuer/oidc_issuer-1",
        None,
        None,
        ("issuer",),
    ),
    (
        "vultr.delete_oidc_issuer",
        {"oidc_issuer_id": "oidc_issuer-1"},
        "DELETE",
        "/oidc/issuer/oidc_issuer-1",
        None,
        None,
        (),
    ),
]


class TestRoutedCapabilities:
    @pytest.mark.parametrize(
        "capability,params,method,path,query,body,out_keys",
        ROUTE_CASES,
        ids=[c[0] for c in ROUTE_CASES],
    )
    def test_request_and_response_shape(
        self, capability, params, method, path, query, body, out_keys
    ):
        upstream = {key: {"id": f"{key}-value"} for key in out_keys}
        upstream["unrelated"] = "dropped"
        session = fake_session([FakeResponse(200, json_body=upstream)])
        adapter = _adapter_with(session)
        out = adapter.execute(capability, params, _credentials())
        call = _last_call(session)
        assert call.args[0] == method
        assert call.args[1] == API_BASE + path
        assert call.kwargs.get("params") == query
        assert call.kwargs.get("json") == body
        assert out == {key: upstream[key] for key in out_keys}

    def test_every_route_has_a_case(self):
        assert {c[0] for c in ROUTE_CASES} == set(_ROUTES)

    def test_missing_path_param_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.get_backup", {}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_missing_query_param_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.list_logs",
                {"start_time": "2026-01-01T00:00:00Z"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize("bad", ["..", ".", ""])
    def test_dot_segments_rejected(self, bad):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("vultr.get_backup", {"backup_id": bad}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_slashes_in_ids_are_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"backup": {}})])
        adapter = _adapter_with(session)
        adapter.execute("vultr.get_backup", {"backup_id": "../account"}, _credentials())
        assert _last_call(session).args[1] == API_BASE + "/backups/..%2Faccount"

    def test_existing_handlers_escape_ids(self):
        session = fake_session([FakeResponse(200, json_body={"instance": {}})])
        adapter = _adapter_with(session)
        adapter.execute("vultr.get_instance", {"instance_id": "a/b"}, _credentials())
        assert _last_call(session).args[1] == API_BASE + "/instances/a%2Fb"


class TestRoutedInstances:
    def test_bulk_halt_returns_empty_on_204(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.halt_instances", {"instance_ids": ["i1", "i2"]}, _credentials()
        )
        assert out == {}
        call = _last_call(session)
        assert call.args[1] == API_BASE + "/instances/halt"
        assert call.kwargs["json"] == {"instance_ids": ["i1", "i2"]}

    def test_update_instance_drops_default_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"instance": {"id": "i1", "default_password": "leak"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.update_instance", {"instance_id": "i1", "os_id": 387}, _credentials()
        )
        assert out["instance"] == {"id": "i1"}
        assert _last_call(session).kwargs["json"] == {"os_id": 387}


class TestRoutedBareMetal:
    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "vultr.create_bare_metal",
                {"region": "ewr", "plan": "vbm-4c-32gb", "os_id": 387},
            ),
            ("vultr.update_bare_metal", {"baremetal_id": "b1", "os_id": 387}),
            ("vultr.reinstall_bare_metal", {"baremetal_id": "b1"}),
        ],
    )
    def test_default_password_dropped(self, capability, params):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"bare_metal": {"id": "b1", "default_password": "leak"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(capability, params, _credentials())
        assert out["bare_metal"] == {"id": "b1"}

    def test_create_requires_region_and_plan(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.create_bare_metal", {"region": "ewr"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestRoutedStorage:
    def test_block_snapshot_accepts_unwrapped_payload(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "bs1", "block_id": "b1"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_block_snapshot", {"block_snapshot_id": "bs1"}, _credentials()
        )
        assert out == {"snapshot": {"id": "bs1", "block_id": "b1"}}

    def test_block_snapshot_accepts_wrapped_payload(self):
        session = fake_session(
            [FakeResponse(200, json_body={"snapshot": {"id": "bs1"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.create_block_snapshot", {"block_id": "b1"}, _credentials()
        )
        assert out == {"snapshot": {"id": "bs1"}}
        assert _last_call(session).kwargs["json"] == {"block_id": "b1"}

    def test_create_block_passes_new_optional_fields(self):
        session = fake_session([FakeResponse(200, json_body={"block": {"id": "b1"}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "vultr.create_block",
            {"region": "ewr", "size_gb": 50, "snapshot_id": "bs1", "bootable": True},
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == {
            "region": "ewr",
            "size_gb": 50,
            "snapshot_id": "bs1",
            "bootable": True,
        }


class TestRoutedNetworking:
    def test_create_firewall_rule_requires_subnet(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.create_firewall_rule",
                {"firewall_group_id": "f1", "ip_type": "v4", "protocol": "tcp"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_vpc_returns_empty_on_204(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute("vultr.delete_vpc", {"vpc_id": "v1"}, _credentials())
        assert out == {}
        assert _last_call(session).args[0] == "DELETE"


class TestRoutedDNS:
    def test_domain_is_escaped_in_path(self):
        session = fake_session([FakeResponse(200, json_body={"dns_soa": {}})])
        adapter = _adapter_with(session)
        adapter.execute("vultr.get_dns_soa", {"domain": "a/b.com"}, _credentials())
        assert _last_call(session).args[1] == API_BASE + "/domains/a%2Fb.com/soa"


class TestRoutedKubernetes:
    def test_node_pool_requires_cluster(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.get_kubernetes_node_pool",
                {"node_pool_id": "np1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestRoutedObjectStorage:
    @pytest.mark.parametrize(
        "capability,params,key",
        [
            ("vultr.create_object_storage", {"cluster_id": 2}, "object_storage"),
            (
                "vultr.regenerate_object_storage_keys",
                {"object_storage_id": "o1"},
                "s3_credentials",
            ),
        ],
    )
    def test_s3_keys_dropped(self, capability, params, key):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        key: {
                            "s3_hostname": "ewr1.vultrobjects.com",
                            "s3_access_key": "AKIASECRET",
                            "s3_secret_key": "SUPER_SECRET",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(capability, params, _credentials())
        assert out[key] == {"s3_hostname": "ewr1.vultrobjects.com"}


class TestRoutedDatabases:
    def test_cluster_credentials_dropped(self):
        cluster = {
            "id": "db1",
            "host": "db1.vultrdb.com",
            "password": "ADMINPASS",
            "access_key": "-----BEGIN PRIVATE KEY-----",
            "access_cert": "-----BEGIN CERTIFICATE-----",
            "ferretdb_credentials": {"host": "f.vultrdb.com", "password": "FERRET"},
        }
        session = fake_session(
            [FakeResponse(200, json_body={"databases": [cluster], "meta": {}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("vultr.list_databases", {}, _credentials())
        assert out["databases"] == [
            {
                "id": "db1",
                "host": "db1.vultrdb.com",
                "ferretdb_credentials": {"host": "f.vultrdb.com"},
            }
        ]

    def test_read_replica_credentials_dropped(self):
        replica = {
            "id": "r1",
            "password": "REPLICAPASS",
            "access_key": "K",
            "access_cert": "C",
            "ferretdb_credentials": {"host": "rf.vultrdb.com", "password": "RF"},
        }
        cluster = {"id": "d1", "password": "ADMINPASS", "read_replicas": [replica]}
        session = fake_session([FakeResponse(200, json_body={"database": cluster})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_database", {"database_id": "d1"}, _credentials()
        )
        assert out == {
            "database": {
                "id": "d1",
                "read_replicas": [
                    {"id": "r1", "ferretdb_credentials": {"host": "rf.vultrdb.com"}}
                ],
            }
        }

    def test_user_password_dropped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"user": {"username": "app", "password": "GENERATED"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.create_database_user",
            {"database_id": "db1", "username": "app"},
            _credentials(),
        )
        assert out == {"user": {"username": "app"}}
        assert _last_call(session).kwargs["json"] == {"username": "app"}

    def test_migration_source_password_dropped(self):
        migration = {
            "status": "running",
            "credentials": {"host": "src.example.com", "password": "SRCPASS"},
        }
        session = fake_session([FakeResponse(200, json_body={"migration": migration})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_database_migration", {"database_id": "db1"}, _credentials()
        )
        assert out["migration"] == {
            "status": "running",
            "credentials": {"host": "src.example.com"},
        }

    def test_quota_path_has_client_and_user(self):
        session = fake_session([FakeResponse(200, json_body={"quota": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "vultr.get_database_quota",
            {"database_id": "db1", "client_id": "c/1", "username": "u1"},
            _credentials(),
        )
        assert _last_call(session).args[1] == (
            API_BASE + "/databases/db1/quotas/c%2F1/u1"
        )

    def test_advanced_options_sent_as_whole_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"configured_options": {"jit": True}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.update_database_advanced_options",
            {"database_id": "db1", "options": {"jit": True, "deadlock_timeout": 5}},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "PUT"
        assert call.args[1] == API_BASE + "/databases/db1/advanced-options"
        assert call.kwargs["json"] == {"jit": True, "deadlock_timeout": 5}
        assert out == {"configured_options": {"jit": True}, "available_options": None}

    def test_advanced_options_require_options(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.update_database_kafka_rest_options",
                {"database_id": "db1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_alerts_use_post_with_period(self):
        session = fake_session([FakeResponse(200, json_body={"alerts": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "vultr.list_database_alerts",
            {"database_id": "db1", "period": "day"},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.args[1] == API_BASE + "/databases/db1/alerts"
        assert call.kwargs["json"] == {"period": "day"}


class TestRoutedNatGateways:
    def test_port_forwarding_rule_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"port_forwarding_rule": {"id": "r1"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.update_nat_gateway_port_forwarding_rule",
            {
                "vpc_id": "v1",
                "nat_gateway_id": "g1",
                "nat_rule_id": "r1",
                "enabled": False,
            },
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "PUT"
        assert call.args[1] == (
            API_BASE + "/vpcs/v1/nat-gateway/g1/global/port-forwarding-rules/r1"
        )
        assert call.kwargs["json"] == {"enabled": False}
        assert out == {"port_forwarding_rule": {"id": "r1"}}


class TestRoutedCDN:
    def test_zone_private_key_dropped(self):
        zone = {"id": "z1", "ssl_cert": "CERT", "ssl_cert_key": "PRIVATEKEY"}
        session = fake_session([FakeResponse(200, json_body={"pull_zone": zone})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_cdn_pull_zone", {"pull_zone_id": "z1"}, _credentials()
        )
        assert out == {"pull_zone": {"id": "z1", "ssl_cert": "CERT"}}

    def test_purge_hits_purge_path(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.purge_cdn_pull_zone", {"pull_zone_id": "z1"}, _credentials()
        )
        call = _last_call(session)
        assert call.args[0] == "GET"
        assert call.args[1] == API_BASE + "/cdns/pull-zones/z1/purge"
        assert out == {}

    def test_push_zone_file_unwrapped(self):
        session = fake_session(
            [FakeResponse(200, json_body={"name": "a.css", "size": 10})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_cdn_push_zone_file",
            {"push_zone_id": "z1", "file_name": "a.css"},
            _credentials(),
        )
        assert _last_call(session).args[1] == (
            API_BASE + "/cdns/push-zones/z1/files/a.css"
        )
        assert out == {"file": {"name": "a.css", "size": 10}}


class TestRoutedRegistry:
    def test_root_password_dropped_from_unwrapped_registry(self):
        registry = {
            "id": "r1",
            "name": "acme",
            "root_user": {"username": "root", "password": "ROOTPASS"},
        }
        session = fake_session([FakeResponse(200, json_body=registry)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_registry", {"registry_id": "r1"}, _credentials()
        )
        assert out == {
            "registry": {"id": "r1", "name": "acme", "root_user": {"username": "root"}}
        }

    def test_robot_secret_dropped(self):
        robots = [{"name": "robot$ci", "secret": "ROBOTSECRET"}]
        session = fake_session(
            [FakeResponse(200, json_body={"robots": robots, "meta": {}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.list_registry_robots", {"registry_id": "r1"}, _credentials()
        )
        assert out["robots"] == [{"name": "robot$ci"}]

    def test_artifact_path_escapes_digest(self):
        session = fake_session([FakeResponse(200, json_body={"digest": "sha256:ab"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_registry_artifact",
            {"registry_id": "r1", "image_name": "web", "digest": "sha256:ab"},
            _credentials(),
        )
        assert _last_call(session).args[1] == (
            API_BASE + "/registry/r1/repository/web/artifact/sha256%3Aab"
        )
        assert out == {"artifact": {"digest": "sha256:ab"}}


class TestRoutedVFS:
    def test_create_sends_size_object(self):
        session = fake_session([FakeResponse(201, json_body={"id": "f1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.create_vfs",
            {"region": "ewr", "label": "share", "storage_size": {"gb": 40}},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "POST"
        assert call.args[1] == API_BASE + "/vfs"
        assert call.kwargs["json"] == {
            "region": "ewr",
            "label": "share",
            "storage_size": {"gb": 40},
        }
        assert out == {"vfs": {"id": "f1"}}

    def test_attach_uses_put_on_target(self):
        session = fake_session([FakeResponse(200, json_body={"state": "ATTACHED"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.attach_vfs", {"vfs_id": "f1", "target_id": "i1"}, _credentials()
        )
        call = _last_call(session)
        assert call.args[0] == "PUT"
        assert call.args[1] == API_BASE + "/vfs/f1/attachments/i1"
        assert out == {"attachment": {"state": "ATTACHED"}}


class TestRoutedInference:
    @pytest.mark.parametrize(
        "capability,params,key,upstream",
        [
            (
                "vultr.list_inference",
                {},
                "subscriptions",
                [{"id": "s1", "api_key": "INFERENCEKEY"}],
            ),
            (
                "vultr.create_inference",
                {"label": "bot"},
                "subscription",
                {"id": "s1", "api_key": "INFERENCEKEY"},
            ),
        ],
    )
    def test_api_key_dropped(self, capability, params, key, upstream):
        session = fake_session([FakeResponse(200, json_body={key: upstream})])
        adapter = _adapter_with(session)
        out = adapter.execute(capability, params, _credentials())
        assert "INFERENCEKEY" not in repr(out)
        assert out[key] in ([{"id": "s1"}], {"id": "s1"})


class TestRoutedUsers:
    def test_api_key_dropped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"user": {"id": "u1", "api_key": "USERAPIKEY"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("vultr.get_user", {"user_id": "u1"}, _credentials())
        assert out == {"user": {"id": "u1"}}

    def test_update_is_patch_with_acls(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.update_user",
            {"user_id": "u1", "acls": ["billing"]},
            _credentials(),
        )
        call = _last_call(session)
        assert call.args[0] == "PATCH"
        assert call.args[1] == API_BASE + "/users/u1"
        assert call.kwargs["json"] == {"acls": ["billing"]}
        assert out == {}


class TestRoutedIAM:
    def test_session_tokens_dropped(self):
        sessions = [{"role_id": "r1", "session_token": "LIVETOKEN"}]
        session = fake_session(
            [FakeResponse(200, json_body={"sessions": sessions, "meta": {}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.list_role_sessions", {"user_id": "u1"}, _credentials()
        )
        assert _last_call(session).args[1] == (
            API_BASE + "/assumed-roles/users/u1/sessions"
        )
        assert out["sessions"] == [{"role_id": "r1"}]

    def test_create_group_accepts_unwrapped_payload(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "g1", "display_name": "ops"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.create_group", {"display_name": "ops"}, _credentials()
        )
        assert _last_call(session).kwargs["json"] == {"display_name": "ops"}
        assert out == {"group": {"id": "g1", "display_name": "ops"}}

    def test_group_roles_read_capitalised_key(self):
        body = {"Group": {"id": "g1"}, "Roles": [{"id": "r1"}], "meta": {"total": 1}}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.list_group_roles", {"group_id": "g1"}, _credentials()
        )
        assert out == {"roles": [{"id": "r1"}], "meta": {"total": 1}}

    def test_create_role_trust_needs_only_role(self):
        session = fake_session([FakeResponse(201, json_body={"id": "t1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.create_role_trust",
            {"role_id": "r1", "trusted_group_id": "g1"},
            _credentials(),
        )
        assert _last_call(session).kwargs["json"] == {
            "role_id": "r1",
            "trusted_group_id": "g1",
        }
        assert out == {"role_trust": {"id": "t1"}}

    def test_update_organization_requires_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "vultr.update_organization",
                {"organization_id": "o1", "type": "Personal/Team"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_me_paths_do_not_take_user_id(self):
        session = fake_session([FakeResponse(200, json_body={"roles": {}})])
        adapter = _adapter_with(session)
        adapter.execute("vultr.list_my_roles", {"user_id": "x"}, _credentials())
        assert _last_call(session).args[1] == API_BASE + "/users/me/roles"


class TestRoutedOIDC:
    def test_discovery_document_returned_whole(self):
        doc = {"issuer": "https://api.vultr.com/v2/oidc/p1", "jwks_uri": "j"}
        session = fake_session([FakeResponse(200, json_body=doc)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "vultr.get_oidc_configuration", {"oidc_provider_id": "p1"}, _credentials()
        )
        assert _last_call(session).args[1] == (
            API_BASE + "/oidc/p1/.well-known/openid-configuration"
        )
        assert out == {"configuration": doc}

    def test_create_issuer_wraps_issuer_object(self):
        session = fake_session([FakeResponse(201, json_body={"issuer": {"id": "i1"}})])
        adapter = _adapter_with(session)
        issuer = {"uri": "https://token.actions.githubusercontent.com", "kty": "RSA"}
        out = adapter.execute(
            "vultr.create_oidc_issuer", {"issuer": issuer}, _credentials()
        )
        assert _last_call(session).kwargs["json"] == {"issuer": issuer}
        assert out == {"issuer": {"id": "i1"}}


_DESTRUCTIVE_OVERRIDES = {
    "vultr.list_database_alerts": False,
    "vultr.purge_cdn_pull_zone": True,
}


class TestCapabilityDeclarations:
    def test_ids_unique_and_implemented(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        adapter = _adapter_with(fake_session([]))
        for cid in ids:
            try:
                adapter.execute(cid, {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message

    def test_enum_sources_exist(self):
        known = {c["capability_id"] for c in CAPABILITIES}

        def walk(node):
            if isinstance(node, dict):
                target = node.get("x-enum-from")
                if target is not None:
                    assert target in known, target
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])

    def test_mutating_routes_are_not_reads(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cid, route in _ROUTES.items():
            expected = _DESTRUCTIVE_OVERRIDES.get(cid, route.method != "GET")
            assert (caps[cid]["effect"] != "read") is expected, cid

    def test_parameter_descriptions_are_short_ui_copy(self):
        def walk(node):
            if isinstance(node, dict):
                text = node.get("description")
                if isinstance(text, str):
                    assert len(text) <= 100, text
                    assert "\u2014" not in text and "\u2013" not in text, text
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])

    def test_route_params_are_declared(self):
        import re

        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cid, route in _ROUTES.items():
            schema = caps[cid]["parameter_schema"]
            required = set(schema.get("required", []))
            for name in re.findall(r"\{(\w+)\}", route.path) + list(route.required):
                assert name in schema["properties"], (cid, name)
                assert name in required, (cid, name)
            for name in route.query + route.body:
                assert name in schema["properties"], (cid, name)
