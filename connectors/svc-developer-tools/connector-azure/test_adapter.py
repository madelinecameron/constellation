"""Tests for the Azure adapter. Mocks at the HTTPClient session layer."""

import json

import pytest
from unittest.mock import patch
from adapter import AzureAdapter
from constellation_connector import (
    ExecutionError,
    INVALID_TOKEN,
    RATE_LIMITED,
    BAD_REQUEST,
    NOT_FOUND,
)


CREDS = {"access_token": "test-bearer-token"}


class MockResponse:
    def __init__(self, status_code, json_data=None, headers=None):
        self.status_code = status_code
        self._json = json_data or {}
        self.content = b"content" if json_data else b""
        self.text = json.dumps(json_data) if json_data else ""
        self.headers = headers or {}

    def json(self):
        return self._json


def _make_adapter() -> AzureAdapter:
    a = AzureAdapter()
    # Disable backoff so retried-error tests don't sleep.
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# --- Identity / Verify ---


class TestGetTenant:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_tenants(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "tenantId": "tenant-1",
                        "displayName": "Acme",
                        "defaultDomain": "acme.onmicrosoft.com",
                        "tenantCategory": "Home",
                    }
                ]
            },
        )

        result = self.adapter.execute("azure.get_tenant", {}, CREDS)

        assert result["tenants"][0]["tenant_id"] == "tenant-1"
        assert result["tenants"][0]["default_domain"] == "acme.onmicrosoft.com"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/tenants")
        assert kwargs["params"]["api-version"] == "2020-01-01"

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.get_tenant", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_runs_get_tenant_once(self, mock_request):
        mock_request.return_value = MockResponse(200, {"value": []})

        result = self.adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "azure.get_tenant"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://management.azure.com/tenants"

    @patch("adapter.requests.Session.request")
    def test_verify_401_does_not_fall_back(self, mock_request):
        mock_request.return_value = MockResponse(401)

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "azure.get_tenant")
        assert not cap.get("destructive")


# --- Subscriptions ---


class TestListSubscriptions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_subscriptions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "subscriptionId": "sub-123",
                        "displayName": "Production",
                        "state": "Enabled",
                        "tenantId": "tenant-abc",
                    },
                    {
                        "subscriptionId": "sub-456",
                        "displayName": "Development",
                        "state": "Enabled",
                        "tenantId": "tenant-abc",
                    },
                ],
            },
        )

        result = self.adapter.execute("azure.subscriptions.list", {}, CREDS)

        assert len(result["subscriptions"]) == 2
        assert result["subscriptions"][0]["subscription_id"] == "sub-123"
        assert result["subscriptions"][0]["display_name"] == "Production"
        assert result["subscriptions"][1]["display_name"] == "Development"


# --- Resource Groups ---


class TestListResourceGroups:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_resource_groups(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "/subscriptions/sub-123/resourceGroups/rg-prod",
                        "name": "rg-prod",
                        "location": "eastus",
                        "properties": {"provisioningState": "Succeeded"},
                        "tags": {"env": "production"},
                    },
                ],
            },
        )

        result = self.adapter.execute(
            "azure.resource_groups.list",
            {"subscription_id": "sub-123"},
            CREDS,
        )

        assert len(result["resource_groups"]) == 1
        assert result["resource_groups"][0]["name"] == "rg-prod"
        assert result["resource_groups"][0]["location"] == "eastus"
        assert result["resource_groups"][0]["tags"]["env"] == "production"

    def test_missing_subscription_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.resource_groups.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_passes_filter_and_top(self, mock_request):
        mock_request.return_value = MockResponse(200, {"value": []})

        self.adapter.execute(
            "azure.resource_groups.list",
            {"subscription_id": "sub-123", "filter": "tagName eq 'env'", "top": 10},
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["$filter"] == "tagName eq 'env'"
        assert kwargs["params"]["$top"] == 10


class TestGetResourceGroup:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_resource_group(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "/subscriptions/sub-123/resourceGroups/rg-prod",
                "name": "rg-prod",
                "location": "eastus",
                "properties": {"provisioningState": "Succeeded"},
                "tags": {},
            },
        )

        result = self.adapter.execute(
            "azure.resource_groups.get",
            {"subscription_id": "sub-123", "name": "rg-prod"},
            CREDS,
        )

        assert result["resource_group"]["name"] == "rg-prod"

    def test_missing_subscription_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.resource_groups.get", {"name": "rg"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.resource_groups.get", {"subscription_id": "sub-123"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# --- Virtual Machines ---


class TestListVirtualMachines:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_vms(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/vm-web",
                        "name": "vm-web",
                        "location": "eastus",
                        "properties": {
                            "hardwareProfile": {"vmSize": "Standard_B2s"},
                            "osProfile": {"computerName": "vm-web"},
                            "provisioningState": "Succeeded",
                        },
                        "tags": {"role": "web"},
                    },
                ],
            },
        )

        result = self.adapter.execute(
            "azure.virtual_machines.list",
            {"subscription_id": "sub-123", "resource_group": "rg-prod"},
            CREDS,
        )

        assert len(result["virtual_machines"]) == 1
        assert result["virtual_machines"][0]["name"] == "vm-web"
        assert result["virtual_machines"][0]["vm_size"] == "Standard_B2s"

    @patch("adapter.requests.Session.request")
    def test_list_across_subscription(self, mock_request):
        mock_request.return_value = MockResponse(200, {"value": []})

        self.adapter.execute(
            "azure.virtual_machines.list",
            {"subscription_id": "sub-123"},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert "/resourceGroups/" not in args[1]

    def test_missing_subscription_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.virtual_machines.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetVirtualMachine:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_vm_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/vm-web",
                "name": "vm-web",
                "location": "eastus",
                "properties": {
                    "hardwareProfile": {"vmSize": "Standard_B2s"},
                    "osProfile": {
                        "computerName": "vm-web",
                        "adminUsername": "azureuser",
                    },
                    "storageProfile": {
                        "imageReference": {
                            "publisher": "Canonical",
                            "offer": "0001-com-ubuntu-server-jammy",
                            "sku": "22_04-lts",
                            "version": "latest",
                        },
                    },
                    "instanceView": {
                        "statuses": [
                            {
                                "code": "ProvisioningState/succeeded",
                                "displayStatus": "Provisioning succeeded",
                                "level": "Info",
                            },
                            {
                                "code": "PowerState/running",
                                "displayStatus": "VM running",
                                "level": "Info",
                            },
                        ],
                    },
                    "provisioningState": "Succeeded",
                },
                "tags": {"role": "web"},
            },
        )

        result = self.adapter.execute(
            "azure.virtual_machines.get",
            {
                "subscription_id": "sub-123",
                "resource_group": "rg-prod",
                "vm_name": "vm-web",
            },
            CREDS,
        )

        vm = result["virtual_machine"]
        assert vm["name"] == "vm-web"
        assert vm["vm_size"] == "Standard_B2s"
        assert vm["admin_username"] == "azureuser"
        assert vm["image"]["publisher"] == "Canonical"
        assert len(vm["statuses"]) == 2
        assert vm["statuses"][1]["code"] == "PowerState/running"

    def test_missing_params(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.virtual_machines.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.virtual_machines.get", {"subscription_id": "sub-123"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.virtual_machines.get",
                {"subscription_id": "sub-123", "resource_group": "rg"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestStartVirtualMachine:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_start_accepted(self, mock_request):
        mock_request.return_value = MockResponse(202)

        result = self.adapter.execute(
            "azure.virtual_machines.start",
            {
                "subscription_id": "sub-123",
                "resource_group": "rg-prod",
                "vm_name": "vm-web",
            },
            CREDS,
        )

        assert result["status"] == "accepted"

    def test_missing_vm_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.virtual_machines.start",
                {"subscription_id": "sub-123", "resource_group": "rg-prod"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDeallocateVirtualMachine:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deallocate_accepted(self, mock_request):
        mock_request.return_value = MockResponse(202)

        result = self.adapter.execute(
            "azure.virtual_machines.deallocate",
            {
                "subscription_id": "sub-123",
                "resource_group": "rg-prod",
                "vm_name": "vm-web",
            },
            CREDS,
        )

        assert result["status"] == "accepted"


# --- Storage Accounts ---


class TestListStorageAccounts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_storage_accounts(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Storage/storageAccounts/stprod01",
                        "name": "stprod01",
                        "location": "eastus",
                        "kind": "StorageV2",
                        "sku": {"name": "Standard_LRS"},
                        "properties": {
                            "provisioningState": "Succeeded",
                            "creationTime": "2026-01-01T00:00:00Z",
                            "primaryEndpoints": {
                                "blob": "https://stprod01.blob.core.windows.net/",
                            },
                        },
                        "tags": {},
                    },
                ],
            },
        )

        result = self.adapter.execute(
            "azure.storage_accounts.list",
            {"subscription_id": "sub-123"},
            CREDS,
        )

        assert len(result["storage_accounts"]) == 1
        assert result["storage_accounts"][0]["name"] == "stprod01"
        assert result["storage_accounts"][0]["kind"] == "StorageV2"
        assert result["storage_accounts"][0]["sku"] == "Standard_LRS"

    def test_missing_subscription_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.storage_accounts.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Function Apps ---


class TestListFunctionApps:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_function_apps_only(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Web/sites/func-api",
                        "name": "func-api",
                        "location": "eastus",
                        "kind": "functionapp",
                        "properties": {
                            "kind": "functionapp",
                            "state": "Running",
                            "defaultHostName": "func-api.azurewebsites.net",
                            "functionAppConfig": {"runtime": {"name": "python"}},
                        },
                        "tags": {},
                    },
                    {
                        "id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Web/sites/webapp",
                        "name": "webapp",
                        "location": "eastus",
                        "kind": "app",
                        "properties": {
                            "kind": "app",
                            "state": "Running",
                            "defaultHostName": "webapp.azurewebsites.net",
                        },
                        "tags": {},
                    },
                ],
            },
        )

        result = self.adapter.execute(
            "azure.function_apps.list",
            {"subscription_id": "sub-123"},
            CREDS,
        )

        assert len(result["function_apps"]) == 1
        assert result["function_apps"][0]["name"] == "func-api"
        assert result["function_apps"][0]["kind"] == "functionapp"

    def test_missing_subscription_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.function_apps.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Key Vault ---


class TestListKeyVaults:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_key_vaults(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.KeyVault/vaults/kv-prod",
                        "name": "kv-prod",
                        "location": "eastus",
                        "properties": {
                            "vaultUri": "https://kv-prod.vault.azure.net/",
                            "sku": {"name": "standard"},
                            "tenantId": "tenant-abc",
                            "enableSoftDelete": True,
                            "enablePurgeProtection": True,
                        },
                        "tags": {},
                    },
                ],
            },
        )

        result = self.adapter.execute(
            "azure.key_vault.list_vaults",
            {"subscription_id": "sub-123"},
            CREDS,
        )

        assert len(result["key_vaults"]) == 1
        assert result["key_vaults"][0]["name"] == "kv-prod"
        assert (
            result["key_vaults"][0]["vault_uri"] == "https://kv-prod.vault.azure.net/"
        )
        assert result["key_vaults"][0]["soft_delete_enabled"] is True

    def test_missing_subscription_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.key_vault.list_vaults", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Monitor Alerts ---


class TestListAlerts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_alerts(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "/subscriptions/sub-123/providers/Microsoft.AlertsManagement/alerts/alert-1",
                        "name": "alert-1",
                        "properties": {
                            "essentials": {
                                "severity": "Sev1",
                                "alertState": "New",
                                "monitorCondition": "Fired",
                                "targetResource": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/vm-web",
                                "targetResourceType": "Microsoft.Compute/virtualMachines",
                                "signalType": "Metric",
                                "startDateTime": "2026-01-15T10:00:00Z",
                                "description": "High CPU usage on vm-web",
                            },
                        },
                    },
                ],
            },
        )

        result = self.adapter.execute(
            "azure.monitor.list_alerts",
            {"subscription_id": "sub-123"},
            CREDS,
        )

        assert len(result["alerts"]) == 1
        assert result["alerts"][0]["severity"] == "Sev1"
        assert result["alerts"][0]["alert_state"] == "New"
        assert result["alerts"][0]["description"] == "High CPU usage on vm-web"

    @patch("adapter.requests.Session.request")
    def test_passes_filter_params(self, mock_request):
        mock_request.return_value = MockResponse(200, {"value": []})

        self.adapter.execute(
            "azure.monitor.list_alerts",
            {
                "subscription_id": "sub-123",
                "severity": "Sev1",
                "alert_state": "New",
                "time_range": "1d",
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["severity"] == "Sev1"
        assert kwargs["params"]["alertState"] == "New"
        assert kwargs["params"]["timeRange"] == "1d"

    def test_missing_subscription_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.monitor.list_alerts", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Error Handling ---


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.subscriptions.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(403)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.subscriptions.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.subscriptions.list", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.subscriptions.list", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_400_raises_bad_request(self, mock_request):
        mock_request.return_value = MockResponse(
            400, {"error": {"message": "Invalid filter"}}
        )

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.subscriptions.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_500_raises_upstream_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.subscriptions.list", {}, CREDS)
        assert exc.value.retryable is True


# --- VM lifecycle (restart / power_off) ---


class TestVMLifecycleExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_restart_accepted(self, mock_request):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.virtual_machines.restart",
            {
                "subscription_id": "s",
                "resource_group": "rg",
                "vm_name": "vm-1",
            },
            CREDS,
        )
        assert result["status"] == "accepted"
        args, _ = mock_request.call_args
        assert args[1].endswith("/virtualMachines/vm-1/restart")

    @patch("adapter.requests.Session.request")
    def test_power_off_accepted(self, mock_request):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.virtual_machines.power_off",
            {
                "subscription_id": "s",
                "resource_group": "rg",
                "vm_name": "vm-1",
            },
            CREDS,
        )
        assert result["status"] == "accepted"
        args, _ = mock_request.call_args
        assert args[1].endswith("/virtualMachines/vm-1/powerOff")

    def test_restart_missing_vm_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.virtual_machines.restart",
                {"subscription_id": "s", "resource_group": "rg"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Resources (generic) ---


class TestListResources:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_resources(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "/subscriptions/s/...",
                        "name": "res-1",
                        "type": "Microsoft.Storage/storageAccounts",
                        "location": "eastus",
                        "tags": {"env": "prod"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.resources.list", {"subscription_id": "s"}, CREDS
        )
        assert result["resources"][0]["name"] == "res-1"

    def test_requires_subscription(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.resources.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Storage extras ---


class TestStorageExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_keys(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "keys": [
                    {
                        "keyName": "key1",
                        "value": "deadbeef",
                        "permissions": "FULL",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.storage_accounts.list_keys",
            {
                "subscription_id": "s",
                "resource_group": "rg",
                "account_name": "acc1",
            },
            CREDS,
        )
        assert result["keys"][0]["key_name"] == "key1"
        args, _ = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/listKeys")

    def test_list_keys_missing_account(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.storage_accounts.list_keys",
                {"subscription_id": "s", "resource_group": "rg"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_containers(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "id-1",
                        "name": "container-1",
                        "properties": {"publicAccess": "None"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.storage.list_containers",
            {
                "subscription_id": "s",
                "resource_group": "rg",
                "account_name": "acc1",
            },
            CREDS,
        )
        assert result["containers"][0]["name"] == "container-1"


# --- Function/Web Apps extras ---


class TestAppLifecycle:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_function_app_restart(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.function_apps.restart",
            {
                "subscription_id": "s",
                "resource_group": "rg",
                "name": "fn",
            },
            CREDS,
        )
        assert result["status"] == "accepted"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/fn/restart")

    @patch("adapter.requests.Session.request")
    def test_list_web_apps_excludes_functionapps(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "web-1",
                        "kind": "app",
                        "properties": {"state": "Running"},
                    },
                    {
                        "name": "fn-1",
                        "kind": "functionapp",
                        "properties": {"state": "Running"},
                    },
                ]
            },
        )
        result = self.adapter.execute(
            "azure.web_apps.list", {"subscription_id": "s"}, CREDS
        )
        names = [a["name"] for a in result["web_apps"]]
        assert names == ["web-1"]

    @patch("adapter.requests.Session.request")
    def test_web_app_start(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.web_apps.start",
            {
                "subscription_id": "s",
                "resource_group": "rg",
                "name": "web-1",
            },
            CREDS,
        )
        assert result["status"] == "accepted"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/web-1/start")

    @patch("adapter.requests.Session.request")
    def test_web_app_stop(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.web_apps.stop",
            {
                "subscription_id": "s",
                "resource_group": "rg",
                "name": "web-1",
            },
            CREDS,
        )
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_web_app_restart(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.web_apps.restart",
            {
                "subscription_id": "s",
                "resource_group": "rg",
                "name": "web-1",
            },
            CREDS,
        )
        assert result["status"] == "accepted"

    def test_web_app_start_missing_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.web_apps.start",
                {"subscription_id": "s", "resource_group": "rg"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Key Vault data plane ---


class TestKeyVaultDataPlane:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_secrets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "https://v.vault.azure.net/secrets/db",
                        "attributes": {"enabled": True},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.list_secrets",
            {"vault_uri": "https://v.vault.azure.net"},
            CREDS,
        )
        assert len(result["secrets"]) == 1
        args, _ = mock_request.call_args
        assert args[1].startswith("https://v.vault.azure.net/secrets")

    @patch("adapter.requests.Session.request")
    def test_get_secret(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "https://v.vault.azure.net/secrets/db/abc",
                "value": "s3cret",
                "attributes": {"enabled": True},
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.get_secret",
            {"vault_uri": "https://v.vault.azure.net", "secret_name": "db"},
            CREDS,
        )
        assert result["secret"]["value"] == "s3cret"

    def test_get_secret_missing_args(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.key_vault.get_secret",
                {"vault_uri": "https://v.vault.azure.net"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Monitor extras ---


class TestMonitorExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_metrics(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"timespan": "PT1H", "interval": "PT1M", "value": [{"name": "CPU"}]},
        )
        result = self.adapter.execute(
            "azure.monitor.list_metrics",
            {
                "resource_uri": "subscriptions/s/resourceGroups/rg/providers/X/Y/z",
                "metricnames": "Percentage CPU",
            },
            CREDS,
        )
        assert result["timespan"] == "PT1H"
        assert result["value"][0]["name"] == "CPU"

    def test_list_metrics_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.monitor.list_metrics", {"resource_uri": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_activity_log(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "eventTimestamp": "2026-01-01T00:00:00Z",
                        "operationName": {"localizedValue": "Restart VM"},
                        "status": {"localizedValue": "Succeeded"},
                        "caller": "alice@x",
                        "resourceId": "/subs/s/...",
                        "level": "Informational",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.monitor.list_activity_log", {"subscription_id": "s"}, CREDS
        )
        assert result["events"][0]["operation_name"] == "Restart VM"


# --- RBAC ---


class TestRBAC:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_role_assignments(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "/subs/s/.../ra-1",
                        "name": "ra-1",
                        "properties": {
                            "scope": "/subs/s",
                            "roleDefinitionId": "rd-1",
                            "principalId": "p-1",
                            "principalType": "User",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.rbac.list_role_assignments", {"scope": "/subscriptions/s"}, CREDS
        )
        assert result["role_assignments"][0]["principal_id"] == "p-1"

    @patch("adapter.requests.Session.request")
    def test_create_role_assignment(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "id": "/subs/s/.../ra-new",
                "name": "ra-new",
                "properties": {
                    "scope": "/subs/s",
                    "roleDefinitionId": "rd-1",
                    "principalId": "p-1",
                },
            },
        )
        result = self.adapter.execute(
            "azure.rbac.create_role_assignment",
            {
                "scope": "/subscriptions/s",
                "role_definition_id": "rd-1",
                "principal_id": "p-1",
            },
            CREDS,
        )
        assert result["role_assignment"]["principal_id"] == "p-1"

    def test_create_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.rbac.create_role_assignment",
                {"scope": "/s"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_role_assignment(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.rbac.delete_role_assignment",
            {
                "role_assignment_id": "/subscriptions/s/providers/Microsoft.Authorization/roleAssignments/ra-1",
            },
            CREDS,
        )
        assert result["status"] == "deleted"


class TestKeyVaultHostValidation:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "vault_uri",
        [
            "https://evil.example.com",
            "http://v.vault.azure.net",
            "https://v.vault.azure.net.evil.com",
            "https://v.vault.azure.net/secrets?x=1",
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_rejects_non_vault_hosts(self, mock_request, vault_uri):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.key_vault.list_secrets", {"vault_uri": vault_uri}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()


# --- Capability catalog ---


class TestCapabilityCatalog:
    def test_param_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"]["properties"].items():
                desc = prop.get("description", "")
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc

    def test_key_vault_crypto_destructive_flags(self):
        from capabilities import CAPABILITIES

        flags = {c["capability_id"]: bool(c.get("destructive")) for c in CAPABILITIES}
        for op in ("sign", "decrypt", "unwrap_key"):
            assert flags[f"azure.key_vault.{op}"], op
        for op in ("encrypt", "verify", "wrap_key"):
            assert not flags[f"azure.key_vault.{op}"], op

    def test_every_capability_is_in_a_scope_option(self):
        from capabilities import CAPABILITIES

        options = next(
            c for c in CAPABILITIES if c["capability_id"] == "azure.subscriptions.list"
        )["scope_options"]
        listed = {cid for o in options for cid in o["capabilities"]}
        assert listed == {c["capability_id"] for c in CAPABILITIES}

    def test_enum_from_targets_exist_and_handlers_registered(self):
        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}
        assert len(ids) == len(CAPABILITIES)
        for cap in CAPABILITIES:
            for prop in cap["parameter_schema"]["properties"].values():
                if "x-enum-from" in prop:
                    assert prop["x-enum-from"] in ids
        adapter = _make_adapter()
        for cid in ids:
            with patch("adapter.requests.Session.request") as m:
                m.return_value = MockResponse(200, {"value": []})
                try:
                    adapter.execute(cid, {}, CREDS)
                except ExecutionError as e:
                    assert "unknown capability" not in e.message


def _req(mock_request):
    args, kwargs = mock_request.call_args
    return args[0], args[1], kwargs


SUB = "/subscriptions/sub-1"
RG = SUB + "/resourceGroups/rg-1"


# --- Resource Manager core ---


class TestResourceManager:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_subscription(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "subscriptionId": "sub-1",
                "displayName": "Prod",
                "state": "Enabled",
                "subscriptionPolicies": {"spendingLimit": "Off", "quotaId": "PAYG"},
            },
        )
        result = self.adapter.execute(
            "azure.subscriptions.get", {"subscription_id": "sub-1"}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert method == "GET" and url.endswith(SUB)
        assert kwargs["params"]["api-version"] == "2022-12-01"
        assert result["subscription"]["spending_limit"] == "Off"

    def test_rejects_path_traversal_in_segment(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.subscriptions.get", {"subscription_id": "../tenants"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_locations(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "eastus",
                        "displayName": "East US",
                        "metadata": {
                            "regionType": "Physical",
                            "pairedRegion": [{"name": "westus"}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.subscriptions.list_locations", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/locations")
        assert result["locations"][0]["paired_regions"] == ["westus"]

    @patch("adapter.requests.Session.request")
    def test_create_resource_group(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "id": SUB + "/resourceGroups/rg-new",
                "name": "rg-new",
                "location": "eastus",
                "properties": {"provisioningState": "Succeeded"},
            },
        )
        result = self.adapter.execute(
            "azure.resource_groups.create",
            {
                "subscription_id": "sub-1",
                "name": "rg-new",
                "location": "eastus",
                "tags": {"env": "dev"},
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith(SUB + "/resourcegroups/rg-new")
        assert kwargs["json"] == {"location": "eastus", "tags": {"env": "dev"}}
        assert result["resource_group"]["provisioning_state"] == "Succeeded"

    def test_create_resource_group_requires_location(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.resource_groups.create",
                {"subscription_id": "sub-1", "name": "rg"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_resource_group_tags(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "rg-1", "tags": {"a": "b"}}
        )
        result = self.adapter.execute(
            "azure.resource_groups.update_tags",
            {"subscription_id": "sub-1", "name": "rg-1", "tags": {"a": "b"}},
            CREDS,
        )
        method, _, kwargs = _req(mock_request)
        assert method == "PATCH" and kwargs["json"] == {"tags": {"a": "b"}}
        assert result["resource_group"]["tags"] == {"a": "b"}

    @patch("adapter.requests.Session.request")
    def test_delete_resource_group(self, mock_request):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.resource_groups.delete",
            {
                "subscription_id": "sub-1",
                "name": "rg-1",
                "force_deletion_types": "Microsoft.Compute/virtualMachines",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "DELETE" and url.endswith(SUB + "/resourcegroups/rg-1")
        assert (
            kwargs["params"]["forceDeletionTypes"]
            == "Microsoft.Compute/virtualMachines"
        )
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_get_resource(self, mock_request):
        rid = RG + "/providers/Microsoft.Web/sites/app"
        mock_request.return_value = MockResponse(
            200,
            {
                "id": rid,
                "name": "app",
                "kind": "app",
                "properties": {"state": "Running"},
            },
        )
        result = self.adapter.execute(
            "azure.resources.get",
            {"resource_id": rid, "api_version": "2023-12-01"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(rid)
        assert kwargs["params"]["api-version"] == "2023-12-01"
        assert result["resource"]["properties"]["state"] == "Running"

    @patch("adapter.requests.Session.request")
    def test_resource_graph_list_resources(self, mock_request):
        sub = "00000000-0000-0000-0000-000000000001"
        mock_request.return_value = MockResponse(
            200,
            {
                "totalRecords": 3,
                "count": 1,
                "$skipToken": "tok2",
                "data": [
                    {
                        "id": RG + "/providers/Microsoft.Compute/virtualMachines/vm",
                        "name": "vm",
                        "type": "microsoft.compute/virtualmachines",
                        "location": "eastus",
                        "resourceGroup": "rg-1",
                        "subscriptionId": sub,
                        "kind": "",
                        "sku": None,
                        "tags": {"env": "prod"},
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "azure.resource_graph.list_resources",
            {
                "subscription_ids": [sub],
                "resource_type": "Microsoft.Compute/virtualMachines",
                "name_contains": "o'b",
                "tag_name": "env",
                "tag_value": "prod",
                "top": 50,
                "skip_token": "tok1",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST"
        assert url.endswith("/providers/Microsoft.ResourceGraph/resources")
        assert kwargs["params"]["api-version"] == "2022-10-01"
        body = kwargs["json"]
        assert body["subscriptions"] == [sub]
        assert body["options"] == {
            "resultFormat": "objectArray",
            "$top": 50,
            "$skipToken": "tok1",
        }
        assert body["query"] == (
            "Resources"
            " | where type =~ 'Microsoft.Compute/virtualMachines'"
            " | where name contains 'o\\'b'"
            " | where tags['env'] =~ 'prod'"
            " | project id, name, type, location, resourceGroup, subscriptionId,"
            " kind, sku, tags | order by id asc"
        )
        assert result["resources"][0]["resource_group"] == "rg-1"
        assert result["resources"][0]["kind"] is None
        assert result["total_records"] == 3
        assert result["skip_token"] == "tok2"

    @pytest.mark.parametrize(
        "params",
        [
            {"resource_type": "x' or 1==1"},
            {"subscription_ids": ["not-a-guid"]},
            {"tag_value": "prod"},
            {"name_contains": "a\nb"},
        ],
    )
    def test_resource_graph_validation(self, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.resource_graph.list_resources", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_resource_drops_credentials(self, mock_request):
        rid = RG + "/providers/Microsoft.Sql/servers/s1/auditingSettings/default"
        mock_request.return_value = MockResponse(
            200,
            {
                "id": rid,
                "properties": {
                    "state": "Enabled",
                    "storageAccountAccessKey": "STORAGEKEY==",
                    "ipsec": {"SharedKey": "PSK123", "mode": "x"},
                    "items": [{"connectionString": "cs", "name": "n"}],
                },
            },
        )
        result = self.adapter.execute(
            "azure.resources.get",
            {"resource_id": rid, "api_version": "2021-11-01"},
            CREDS,
        )
        props = result["resource"]["properties"]
        assert props == {
            "state": "Enabled",
            "ipsec": {"mode": "x"},
            "items": [{"name": "n"}],
        }
        assert "STORAGEKEY" not in json.dumps(result)

    @pytest.mark.parametrize(
        "resource_id",
        ["/tenants/x", "/subscriptions/s/../../x", "/subscriptions/s?x=1", "https://x"],
    )
    def test_get_resource_rejects_bad_ids(self, resource_id):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.resources.get",
                {"resource_id": resource_id, "api_version": "2023-12-01"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_resource_rejects_bad_api_version(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.resources.get",
                {"resource_id": SUB, "api_version": "latest&x=1"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_get_and_update_tags(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"properties": {"tags": {"env": "prod"}}}
        )
        result = self.adapter.execute("azure.tags.get", {"scope": RG}, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.Resources/tags/default")
        assert result["tags"] == {"env": "prod"}

        self.adapter.execute(
            "azure.tags.update",
            {"scope": RG, "tags": {"env": "prod"}, "operation": "Replace"},
            CREDS,
        )
        method, _, kwargs = _req(mock_request)
        assert method == "PATCH"
        assert kwargs["json"] == {
            "operation": "Replace",
            "properties": {"tags": {"env": "prod"}},
        }

    def test_update_tags_rejects_unknown_operation(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.tags.update",
                {"scope": RG, "tags": {}, "operation": "Nuke"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_providers(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "namespace": "Microsoft.Compute",
                        "registrationState": "Registered",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.providers.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert result["providers"][0]["registration_state"] == "Registered"

        mock_request.return_value = MockResponse(
            200,
            {
                "namespace": "Microsoft.Compute",
                "resourceTypes": [
                    {"resourceType": "virtualMachines", "apiVersions": ["2024-03-01"]}
                ],
            },
        )
        result = self.adapter.execute(
            "azure.providers.get",
            {"subscription_id": "sub-1", "namespace": "Microsoft.Compute"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Compute")
        assert result["provider"]["resource_types"][0]["api_versions"] == ["2024-03-01"]

    @pytest.mark.parametrize("action", ["register", "unregister"])
    @patch("adapter.requests.Session.request")
    def test_provider_registration(self, mock_request, action):
        mock_request.return_value = MockResponse(
            200, {"namespace": "Microsoft.App", "registrationState": "Registering"}
        )
        result = self.adapter.execute(
            f"azure.providers.{action}",
            {"subscription_id": "sub-1", "namespace": "Microsoft.App"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "POST" and url.endswith(f"/providers/Microsoft.App/{action}")
        assert result["provider"]["registration_state"] == "Registering"


class TestDeployments:
    def setup_method(self):
        self.adapter = _make_adapter()
        self.base = {"subscription_id": "sub-1", "resource_group": "rg-1"}
        self.path = RG + "/providers/Microsoft.Resources/deployments"

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "d1",
                        "properties": {
                            "provisioningState": "Failed",
                            "error": {"message": "quota"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.deployments.list", {**self.base, "top": 5}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(self.path) and kwargs["params"]["$top"] == 5
        assert result["deployments"][0]["error"] == "quota"

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "d1",
                "properties": {
                    "outputs": {"url": {"value": "x"}},
                    "outputResources": [{"id": "/r/1"}],
                },
            },
        )
        result = self.adapter.execute(
            "azure.deployments.get", {**self.base, "deployment_name": "d1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(self.path + "/d1")
        assert result["deployment"]["output_resources"] == ["/r/1"]

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"name": "d1", "properties": {"provisioningState": "Accepted"}}
        )
        template = {"resources": []}
        result = self.adapter.execute(
            "azure.deployments.create",
            {
                **self.base,
                "deployment_name": "d1",
                "template": template,
                "parameters": {"p": {"value": 1}},
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith(self.path + "/d1")
        assert kwargs["json"]["properties"] == {
            "mode": "Incremental",
            "template": template,
            "parameters": {"p": {"value": 1}},
        }
        assert result["deployment"]["provisioning_state"] == "Accepted"

    @pytest.mark.parametrize(
        "extra",
        [
            {},
            {"template": {"a": 1}, "template_uri": "https://x/t.json"},
            {"template_uri": "http://x/t.json"},
            {"template": {"a": 1}, "mode": "Nuke"},
        ],
    )
    def test_create_rejects_bad_template_args(self, extra):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.deployments.create",
                {**self.base, "deployment_name": "d1", **extra},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_validate_with_template_uri(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "provisioningState": "Succeeded",
                    "validatedResources": [{"id": "/r/1"}],
                }
            },
        )
        result = self.adapter.execute(
            "azure.deployments.validate",
            {
                **self.base,
                "deployment_name": "d1",
                "template_uri": "https://example.com/t.json",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST" and url.endswith("/d1/validate")
        assert kwargs["json"]["properties"]["templateLink"] == {
            "uri": "https://example.com/t.json"
        }
        assert result["validated_resources"] == ["/r/1"]

    @patch("adapter.requests.Session.request")
    def test_cancel_delete_and_operations(self, mock_request):
        mock_request.return_value = MockResponse(204)
        args = {**self.base, "deployment_name": "d1"}
        assert (
            self.adapter.execute("azure.deployments.cancel", args, CREDS)["status"]
            == "cancelled"
        )
        method, url, _ = _req(mock_request)
        assert method == "POST" and url.endswith("/d1/cancel")

        mock_request.return_value = MockResponse(202)
        self.adapter.execute("azure.deployments.delete", args, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith(self.path + "/d1")

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "operationId": "op1",
                        "properties": {
                            "provisioningState": "Failed",
                            "statusMessage": {"error": {"message": "boom"}},
                            "targetResource": {"id": "/r/1"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.deployments.list_operations", args, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith("/d1/operations")
        assert result["operations"][0]["status_message"] == "boom"


class TestGovernance:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_locks(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "l1", "properties": {"level": "ReadOnly"}}]}
        )
        result = self.adapter.execute(
            "azure.locks.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Authorization/locks")
        assert kwargs["params"]["api-version"] == "2020-05-01"
        assert result["locks"][0]["level"] == "ReadOnly"

        mock_request.return_value = MockResponse(
            200, {"name": "l2", "properties": {"level": "CanNotDelete"}}
        )
        result = self.adapter.execute(
            "azure.locks.create",
            {
                "subscription_id": "sub-1",
                "resource_group": "rg-1",
                "lock_name": "l2",
                "level": "CanNotDelete",
                "notes": "prod",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith(
            RG + "/providers/Microsoft.Authorization/locks/l2"
        )
        assert kwargs["json"] == {
            "properties": {"level": "CanNotDelete", "notes": "prod"}
        }
        assert result["lock"]["level"] == "CanNotDelete"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.locks.delete", {"subscription_id": "sub-1", "lock_name": "l2"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith("/locks/l2")

    def test_lock_level_validated(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.locks.create",
                {"subscription_id": "sub-1", "lock_name": "l", "level": "Off"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_policy(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "pa1",
                        "properties": {
                            "displayName": "Allowed locations",
                            "enforcementMode": "Default",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.policy.list_assignments", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            SUB + "/providers/Microsoft.Authorization/policyAssignments"
        )
        assert result["policy_assignments"][0]["display_name"] == "Allowed locations"

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "pd1", "properties": {"policyType": "BuiltIn"}}]}
        )
        result = self.adapter.execute(
            "azure.policy.list_definitions",
            {"subscription_id": "sub-1", "filter": "policyType eq 'BuiltIn'"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith("/policyDefinitions")
        assert kwargs["params"]["$filter"] == "policyType eq 'BuiltIn'"
        assert result["policy_definitions"][0]["policy_type"] == "BuiltIn"

        mock_request.return_value = MockResponse(
            200,
            {"value": [{"resourceId": "/r/1", "complianceState": "NonCompliant"}]},
        )
        result = self.adapter.execute(
            "azure.policy.list_states",
            {"subscription_id": "sub-1", "resource_group": "rg-1", "top": 10},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST"
        assert url.endswith(
            RG + "/providers/Microsoft.PolicyInsights/policyStates/latest/queryResults"
        )
        assert kwargs["params"]["api-version"] == "2019-10-01"
        assert result["policy_states"][0]["compliance_state"] == "NonCompliant"

    @patch("adapter.requests.Session.request")
    def test_management_groups(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "mg1", "properties": {"displayName": "Root"}}]}
        )
        result = self.adapter.execute("azure.management_groups.list", {}, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith("/providers/Microsoft.Management/managementGroups")
        assert result["management_groups"][0]["display_name"] == "Root"

        mock_request.return_value = MockResponse(
            200,
            {
                "name": "mg1",
                "properties": {
                    "children": [{"name": "sub-1", "type": "subscriptions"}]
                },
            },
        )
        result = self.adapter.execute(
            "azure.management_groups.get",
            {"group_id": "mg1", "expand_children": True},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith("/managementGroups/mg1")
        assert kwargs["params"]["$expand"] == "children"
        assert result["management_group"]["children"][0]["name"] == "sub-1"

    @patch("adapter.requests.Session.request")
    def test_role_definitions(self, mock_request):
        rd = {
            "id": SUB + "/providers/Microsoft.Authorization/roleDefinitions/rd-1",
            "name": "rd-1",
            "properties": {
                "roleName": "Reader",
                "type": "BuiltInRole",
                "permissions": [{"actions": ["*/read"]}],
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [rd]})
        result = self.adapter.execute(
            "azure.rbac.list_role_definitions", {"scope": SUB}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Authorization/roleDefinitions")
        assert result["role_definitions"][0]["permissions"][0]["actions"] == ["*/read"]

        mock_request.return_value = MockResponse(200, rd)
        result = self.adapter.execute(
            "azure.rbac.get_role_definition", {"role_definition_id": rd["id"]}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(rd["id"])
        assert result["role_definition"]["role_name"] == "Reader"

    def test_get_role_definition_rejects_other_ids(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.rbac.get_role_definition", {"role_definition_id": SUB}, CREDS
            )


# --- Compute ---


VM_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "vm_name": "vm-1"}
VM_PATH = RG + "/providers/Microsoft.Compute/virtualMachines/vm-1"
VMSS_ARGS = {
    "subscription_id": "sub-1",
    "resource_group": "rg-1",
    "scale_set_name": "ss",
}
VMSS_PATH = RG + "/providers/Microsoft.Compute/virtualMachineScaleSets/ss"


class TestComputeVirtualMachines:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.virtual_machines.delete", {**VM_ARGS, "force_deletion": True}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert method == "DELETE" and url.endswith(VM_PATH)
        assert kwargs["params"]["forceDeletion"] == "true"
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_update_tags_and_resize(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "vm-1",
                "properties": {"hardwareProfile": {"vmSize": "Standard_B2s"}},
            },
        )
        self.adapter.execute(
            "azure.virtual_machines.update_tags", {**VM_ARGS, "tags": {"a": "b"}}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PATCH" and url.endswith(VM_PATH)
        assert kwargs["json"] == {"tags": {"a": "b"}}

        result = self.adapter.execute(
            "azure.virtual_machines.resize",
            {**VM_ARGS, "vm_size": "Standard_B2s"},
            CREDS,
        )
        _, _, kwargs = _req(mock_request)
        assert kwargs["json"] == {
            "properties": {"hardwareProfile": {"vmSize": "Standard_B2s"}}
        }
        assert result["virtual_machine"]["vm_size"] == "Standard_B2s"

    def test_resize_requires_size(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute("azure.virtual_machines.resize", VM_ARGS, CREDS)

    @patch("adapter.requests.Session.request")
    def test_redeploy(self, mock_request):
        mock_request.return_value = MockResponse(202)
        self.adapter.execute("azure.virtual_machines.redeploy", VM_ARGS, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "POST" and url.endswith(VM_PATH + "/redeploy")

    @patch("adapter.requests.Session.request")
    def test_instance_view(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "computerName": "vm-1",
                "statuses": [
                    {"code": "ProvisioningState/succeeded"},
                    {"code": "PowerState/running", "displayStatus": "VM running"},
                ],
            },
        )
        result = self.adapter.execute(
            "azure.virtual_machines.get_instance_view", VM_ARGS, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(VM_PATH + "/instanceView")
        assert result["instance_view"]["power_state"] == "running"

    @patch("adapter.requests.Session.request")
    def test_sizes(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "Standard_B1s", "numberOfCores": 1}]}
        )
        result = self.adapter.execute(
            "azure.virtual_machines.list_available_sizes", VM_ARGS, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(VM_PATH + "/vmSizes")
        assert result["sizes"][0]["number_of_cores"] == 1

        self.adapter.execute(
            "azure.compute.list_vm_sizes",
            {"subscription_id": "sub-1", "location": "eastus"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            SUB + "/providers/Microsoft.Compute/locations/eastus/vmSizes"
        )

    @patch("adapter.requests.Session.request")
    def test_usage(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": {
                            "value": "cores",
                            "localizedValue": "Total Regional vCPUs",
                        },
                        "currentValue": 4,
                        "limit": 10,
                        "unit": "Count",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.compute.list_usage",
            {"subscription_id": "sub-1", "location": "eastus"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url.endswith("/locations/eastus/usages")
        assert result["usage"][0] == {
            "name": "cores",
            "display_name": "Total Regional vCPUs",
            "current_value": 4,
            "limit": 10,
            "unit": "Count",
        }

    @patch("adapter.requests.Session.request")
    def test_skus_filtered(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "resourceType": "virtualMachines",
                        "name": "Standard_B1s",
                        "restrictions": [{"reasonCode": "NotAvailableForSubscription"}],
                    },
                    {"resourceType": "disks", "name": "Premium_LRS"},
                ]
            },
        )
        result = self.adapter.execute(
            "azure.compute.list_skus",
            {
                "subscription_id": "sub-1",
                "location": "eastus",
                "resource_type": "virtualMachines",
            },
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Compute/skus")
        assert kwargs["params"]["$filter"] == "location eq 'eastus'"
        assert kwargs["params"]["api-version"] == "2021-07-01"
        assert [s["name"] for s in result["skus"]] == ["Standard_B1s"]
        assert result["skus"][0]["restrictions"] == ["NotAvailableForSubscription"]

    def test_skus_reject_quote_in_location(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.compute.list_skus",
                {"subscription_id": "sub-1", "location": "x' or '1"},
                CREDS,
            )


class TestComputeScaleSets:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_get_instances(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "ss", "sku": {"name": "Standard_B1s", "capacity": 3}}]},
        )
        result = self.adapter.execute(
            "azure.vm_scale_sets.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            SUB + "/providers/Microsoft.Compute/virtualMachineScaleSets"
        )
        assert result["vm_scale_sets"][0]["capacity"] == 3

        mock_request.return_value = MockResponse(
            200, {"name": "ss", "sku": {"capacity": 2}}
        )
        result = self.adapter.execute("azure.vm_scale_sets.get", VMSS_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(VMSS_PATH)
        assert result["vm_scale_set"]["capacity"] == 2

        mock_request.return_value = MockResponse(
            200, {"value": [{"instanceId": "0", "name": "ss_0"}]}
        )
        result = self.adapter.execute(
            "azure.vm_scale_sets.list_instances", VMSS_ARGS, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(VMSS_PATH + "/virtualMachines")
        assert result["instances"][0]["instance_id"] == "0"

    @pytest.mark.parametrize(
        "cap,action",
        [
            ("start", "start"),
            ("power_off", "powerOff"),
            ("restart", "restart"),
            ("deallocate", "deallocate"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_lifecycle(self, mock_request, cap, action):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            f"azure.vm_scale_sets.{cap}", {**VMSS_ARGS, "instance_ids": [0, "1"]}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST" and url.endswith(f"{VMSS_PATH}/{action}")
        assert kwargs["json"] == {"instanceIds": ["0", "1"]}
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_lifecycle_all_instances_sends_no_body(self, mock_request):
        mock_request.return_value = MockResponse(202)
        self.adapter.execute("azure.vm_scale_sets.restart", VMSS_ARGS, CREDS)
        _, _, kwargs = _req(mock_request)
        assert "json" not in kwargs

    @patch("adapter.requests.Session.request")
    def test_scale_and_delete(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "ss", "sku": {"capacity": 5}}
        )
        result = self.adapter.execute(
            "azure.vm_scale_sets.scale", {**VMSS_ARGS, "capacity": 5}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PATCH" and url.endswith(VMSS_PATH)
        assert kwargs["json"] == {"sku": {"capacity": 5}}
        assert result["vm_scale_set"]["capacity"] == 5

        mock_request.return_value = MockResponse(202)
        self.adapter.execute("azure.vm_scale_sets.delete", VMSS_ARGS, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith(VMSS_PATH)

    @pytest.mark.parametrize("capacity", [-1, "3", True, None])
    def test_scale_validates_capacity(self, capacity):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.vm_scale_sets.scale", {**VMSS_ARGS, "capacity": capacity}, CREDS
            )


class TestComputeStorage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_disks(self, mock_request):
        disk = {
            "name": "d1",
            "managedBy": "/vm/1",
            "sku": {"name": "Premium_LRS"},
            "properties": {"diskSizeGB": 64, "diskState": "Attached"},
        }
        mock_request.return_value = MockResponse(200, {"value": [disk]})
        result = self.adapter.execute(
            "azure.disks.list",
            {"subscription_id": "sub-1", "resource_group": "rg-1"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.Compute/disks")
        assert kwargs["params"]["api-version"] == "2023-10-02"
        assert result["disks"][0]["disk_size_gb"] == 64

        args = {"subscription_id": "sub-1", "resource_group": "rg-1", "disk_name": "d1"}
        mock_request.return_value = MockResponse(200, disk)
        result = self.adapter.execute("azure.disks.get", args, CREDS)
        assert result["disk"]["managed_by"] == "/vm/1"

        self.adapter.execute(
            "azure.disks.update",
            {**args, "disk_size_gb": 128, "sku": "Premium_LRS"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PATCH" and url.endswith("/disks/d1")
        assert kwargs["json"] == {
            "properties": {"diskSizeGB": 128},
            "sku": {"name": "Premium_LRS"},
        }

        mock_request.return_value = MockResponse(202)
        self.adapter.execute("azure.disks.delete", args, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith("/disks/d1")

    def test_disk_update_requires_a_change(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.disks.update",
                {"subscription_id": "s", "resource_group": "rg", "disk_name": "d"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_snapshots(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "s1", "properties": {"incremental": True}}]}
        )
        result = self.adapter.execute(
            "azure.snapshots.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Compute/snapshots")
        assert result["snapshots"][0]["incremental"] is True

        disk_id = RG + "/providers/Microsoft.Compute/disks/d1"
        mock_request.return_value = MockResponse(
            201,
            {
                "name": "s2",
                "properties": {"creationData": {"sourceResourceId": disk_id}},
            },
        )
        result = self.adapter.execute(
            "azure.snapshots.create",
            {
                "subscription_id": "sub-1",
                "resource_group": "rg-1",
                "snapshot_name": "s2",
                "source_disk_id": disk_id,
                "location": "eastus",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith("/snapshots/s2")
        assert kwargs["json"]["properties"] == {
            "creationData": {"createOption": "Copy", "sourceResourceId": disk_id},
            "incremental": True,
        }
        assert result["snapshot"]["source_resource_id"] == disk_id

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.snapshots.delete",
            {
                "subscription_id": "sub-1",
                "resource_group": "rg-1",
                "snapshot_name": "s2",
            },
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith("/snapshots/s2")

    @patch("adapter.requests.Session.request")
    def test_images_and_availability_sets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "img",
                        "properties": {
                            "storageProfile": {"osDisk": {"osType": "Linux"}}
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.images.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Compute/images")
        assert result["images"][0]["os_type"] == "Linux"

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "as1",
                        "properties": {
                            "platformFaultDomainCount": 2,
                            "virtualMachines": [{"id": "/vm/1"}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.availability_sets.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Compute/availabilitySets")
        assert result["availability_sets"][0]["virtual_machine_ids"] == ["/vm/1"]
        assert result["availability_sets"][0]["fault_domain_count"] == 2


# --- Network ---


class TestNetwork:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_virtual_networks(self, mock_request):
        vnet = {
            "name": "vnet-1",
            "properties": {
                "addressSpace": {"addressPrefixes": ["10.0.0.0/16"]},
                "subnets": [
                    {
                        "name": "default",
                        "properties": {
                            "addressPrefix": "10.0.0.0/24",
                            "networkSecurityGroup": {"id": "/nsg/1"},
                        },
                    }
                ],
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [vnet]})
        result = self.adapter.execute(
            "azure.virtual_networks.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Network/virtualNetworks")
        assert kwargs["params"]["api-version"] == "2024-01-01"
        assert result["virtual_networks"][0]["subnet_names"] == ["default"]
        assert result["virtual_networks"][0]["address_prefixes"] == ["10.0.0.0/16"]

        args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "vnet_name": "vnet-1",
        }
        mock_request.return_value = MockResponse(200, vnet)
        result = self.adapter.execute("azure.virtual_networks.get", args, CREDS)
        assert result["virtual_network"]["subnets"][0]["network_security_group_id"] == (
            "/nsg/1"
        )

        mock_request.return_value = MockResponse(
            200, {"value": vnet["properties"]["subnets"]}
        )
        result = self.adapter.execute("azure.subnets.list", args, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith("/virtualNetworks/vnet-1/subnets")
        assert result["subnets"][0]["address_prefix"] == "10.0.0.0/24"

    @patch("adapter.requests.Session.request")
    def test_nsgs(self, mock_request):
        rule = {
            "name": "allow-https",
            "properties": {
                "priority": 100,
                "direction": "Inbound",
                "access": "Allow",
                "protocol": "Tcp",
                "sourceAddressPrefix": "*",
                "destinationPortRanges": ["443", "8443"],
            },
        }
        nsg = {"name": "nsg-1", "properties": {"securityRules": [rule]}}
        mock_request.return_value = MockResponse(200, {"value": [nsg]})
        result = self.adapter.execute(
            "azure.network_security_groups.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert result["network_security_groups"][0]["rule_count"] == 1

        args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "nsg_name": "nsg-1",
        }
        mock_request.return_value = MockResponse(200, nsg)
        result = self.adapter.execute("azure.network_security_groups.get", args, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(
            RG + "/providers/Microsoft.Network/networkSecurityGroups/nsg-1"
        )
        shaped = result["network_security_group"]["security_rules"][0]
        assert shaped["source_address_prefixes"] == ["*"]
        assert shaped["destination_port_ranges"] == ["443", "8443"]

    @patch("adapter.requests.Session.request")
    def test_create_and_delete_nsg_rule(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"name": "r1", "properties": {"priority": 200}}
        )
        args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "nsg_name": "nsg-1",
        }
        result = self.adapter.execute(
            "azure.network_security_groups.create_rule",
            {
                **args,
                "rule_name": "r1",
                "priority": 200,
                "direction": "Inbound",
                "access": "Allow",
                "protocol": "Tcp",
                "source_address_prefixes": ["10.0.0.0/8", "192.168.0.0/16"],
                "destination_port_ranges": ["443"],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith(
            "/networkSecurityGroups/nsg-1/securityRules/r1"
        )
        props = kwargs["json"]["properties"]
        assert props["sourceAddressPrefixes"] == ["10.0.0.0/8", "192.168.0.0/16"]
        assert props["destinationPortRange"] == "443"
        assert props["sourcePortRange"] == "*"
        assert result["security_rule"]["priority"] == 200

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.network_security_groups.delete_rule",
            {**args, "rule_name": "r1"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith("/securityRules/r1")

    @pytest.mark.parametrize(
        "override",
        [{"priority": 50}, {"direction": "Sideways"}, {"protocol": "Gre"}],
    )
    def test_create_nsg_rule_validation(self, override):
        args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "nsg_name": "nsg-1",
            "rule_name": "r1",
            "priority": 200,
            "direction": "Inbound",
            "access": "Allow",
            "protocol": "Tcp",
            **override,
        }
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.network_security_groups.create_rule", args, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_public_ips_nics_lbs_routes(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "pip", "properties": {"ipAddress": "20.1.2.3"}}]},
        )
        result = self.adapter.execute(
            "azure.public_ips.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith("/providers/Microsoft.Network/publicIPAddresses")
        assert result["public_ips"][0]["ip_address"] == "20.1.2.3"

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "nic",
                        "properties": {
                            "virtualMachine": {"id": "/vm/1"},
                            "ipConfigurations": [
                                {
                                    "properties": {
                                        "privateIPAddress": "10.0.0.4",
                                        "subnet": {"id": "/subnet/1"},
                                    }
                                }
                            ],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.network_interfaces.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith("/providers/Microsoft.Network/networkInterfaces")
        nic = result["network_interfaces"][0]
        assert nic["private_ip_addresses"] == ["10.0.0.4"]
        assert nic["virtual_machine_id"] == "/vm/1"
        assert nic["public_ip_ids"] == []

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "lb",
                        "properties": {"backendAddressPools": [{"name": "pool"}]},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.load_balancers.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith("/providers/Microsoft.Network/loadBalancers")
        assert result["load_balancers"][0]["backend_pools"] == ["pool"]

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "rt",
                        "properties": {
                            "routes": [
                                {
                                    "name": "r",
                                    "properties": {
                                        "addressPrefix": "0.0.0.0/0",
                                        "nextHopType": "VirtualAppliance",
                                    },
                                }
                            ]
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.route_tables.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith("/providers/Microsoft.Network/routeTables")
        assert (
            result["route_tables"][0]["routes"][0]["next_hop_type"]
            == "VirtualAppliance"
        )


class TestDns:
    def setup_method(self):
        self.adapter = _make_adapter()
        self.zone = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "zone_name": "example.com",
        }
        self.zone_path = RG + "/providers/Microsoft.Network/dnsZones/example.com"

    @patch("adapter.requests.Session.request")
    def test_zones(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "example.com",
                        "properties": {"nameServers": ["ns1-01.azure-dns.com."]},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.dns.list_zones", {"subscription_id": "sub-1", "top": 5}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Network/dnsZones")
        assert kwargs["params"]["api-version"] == "2018-05-01"
        assert kwargs["params"]["$top"] == 5
        assert result["dns_zones"][0]["name_servers"] == ["ns1-01.azure-dns.com."]

    @patch("adapter.requests.Session.request")
    def test_list_record_sets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "www",
                        "type": "Microsoft.Network/dnszones/A",
                        "properties": {
                            "TTL": 300,
                            "ARecords": [{"ipv4Address": "1.2.3.4"}],
                        },
                    },
                    {
                        "name": "@",
                        "type": "Microsoft.Network/dnszones/MX",
                        "properties": {
                            "MXRecords": [
                                {"preference": 10, "exchange": "mx.example.com"}
                            ]
                        },
                    },
                ]
            },
        )
        result = self.adapter.execute("azure.dns.list_record_sets", self.zone, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(self.zone_path + "/recordsets")
        assert result["record_sets"][0] == {
            "id": None,
            "name": "www",
            "type": "A",
            "fqdn": None,
            "ttl": 300,
            "values": ["1.2.3.4"],
        }
        assert result["record_sets"][1]["values"] == ["10 mx.example.com"]

        self.adapter.execute(
            "azure.dns.list_record_sets", {**self.zone, "record_type": "TXT"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(self.zone_path + "/TXT")

    @pytest.mark.parametrize(
        "record_type,values,expected",
        [
            ("A", ["1.2.3.4"], {"ARecords": [{"ipv4Address": "1.2.3.4"}]}),
            ("CNAME", ["x.example.net"], {"CNAMERecord": {"cname": "x.example.net"}}),
            ("TXT", ["v=spf1 -all"], {"TXTRecords": [{"value": ["v=spf1 -all"]}]}),
            (
                "MX",
                ["10 mx.example.com"],
                {"MXRecords": [{"preference": 10, "exchange": "mx.example.com"}]},
            ),
            (
                "SRV",
                ["10 5 443 sip.example.com"],
                {
                    "SRVRecords": [
                        {
                            "priority": 10,
                            "weight": 5,
                            "port": 443,
                            "target": "sip.example.com",
                        }
                    ]
                },
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_upsert_record_set(self, mock_request, record_type, values, expected):
        mock_request.return_value = MockResponse(
            200, {"name": "www", "type": f"x/{record_type}", "properties": {"TTL": 60}}
        )
        result = self.adapter.execute(
            "azure.dns.upsert_record_set",
            {
                **self.zone,
                "record_type": record_type,
                "record_name": "www",
                "values": values,
                "ttl": 60,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith(f"{self.zone_path}/{record_type}/www")
        assert kwargs["json"] == {"properties": {"TTL": 60, **expected}}
        assert result["record_set"]["type"] == record_type

    @pytest.mark.parametrize(
        "record_type,values",
        [("CNAME", ["a", "b"]), ("MX", ["mx.example.com"]), ("SOA", ["x"]), ("A", [])],
    )
    def test_upsert_record_set_rejects_bad_input(self, record_type, values):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.dns.upsert_record_set",
                {
                    **self.zone,
                    "record_type": record_type,
                    "record_name": "www",
                    "values": values,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_record_set_and_private_zones(self, mock_request):
        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.dns.delete_record_set",
            {**self.zone, "record_type": "A", "record_name": "@"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith(self.zone_path + "/A/@")

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {"name": "privatelink.blob.core.windows.net", "properties": {}}
                ]
            },
        )
        result = self.adapter.execute(
            "azure.private_dns.list_zones", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Network/privateDnsZones")
        assert kwargs["params"]["api-version"] == "2024-06-01"
        assert result["private_dns_zones"][0]["name"].startswith("privatelink")


# --- Storage ---


SA_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "account_name": "acct"}
SA_PATH = RG + "/providers/Microsoft.Storage/storageAccounts/acct"


class TestStorageAccountManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "acct",
                "kind": "StorageV2",
                "properties": {
                    "minimumTlsVersion": "TLS1_2",
                    "allowBlobPublicAccess": False,
                },
            },
        )
        result = self.adapter.execute("azure.storage_accounts.get", SA_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(SA_PATH)
        assert result["storage_account"]["minimum_tls_version"] == "TLS1_2"

    @patch("adapter.requests.Session.request")
    def test_create_async_and_sync(self, mock_request):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.storage_accounts.create", {**SA_ARGS, "location": "eastus"}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith(SA_PATH)
        assert kwargs["json"]["sku"] == {"name": "Standard_LRS"}
        assert kwargs["json"]["properties"]["supportsHttpsTrafficOnly"] is True
        assert kwargs["json"]["properties"]["allowBlobPublicAccess"] is False
        assert result["status"] == "accepted"

        mock_request.return_value = MockResponse(
            200, {"name": "acct", "sku": {"name": "Standard_GRS"}}
        )
        result = self.adapter.execute(
            "azure.storage_accounts.create",
            {
                **SA_ARGS,
                "location": "eastus",
                "sku": "Standard_GRS",
                "access_tier": "Cool",
            },
            CREDS,
        )
        _, _, kwargs = _req(mock_request)
        assert kwargs["json"]["properties"]["accessTier"] == "Cool"
        assert result["storage_account"]["sku"] == "Standard_GRS"

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(200)
        self.adapter.execute("azure.storage_accounts.delete", SA_ARGS, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith(SA_PATH)

    @patch("adapter.requests.Session.request")
    def test_regenerate_key_scrubs_values(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"keys": [{"keyName": "key1", "value": "SECRET==", "permissions": "FULL"}]},
        )
        result = self.adapter.execute(
            "azure.storage_accounts.regenerate_key",
            {**SA_ARGS, "key_name": "key1"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST" and url.endswith(SA_PATH + "/regenerateKey")
        assert kwargs["json"] == {"keyName": "key1"}
        assert "SECRET==" not in json.dumps(result)
        assert result["keys"][0]["key_name"] == "key1"

    def test_regenerate_key_validates_name(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.storage_accounts.regenerate_key",
                {**SA_ARGS, "key_name": "kerb1"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_check_name(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"nameAvailable": False, "reason": "AlreadyExists"}
        )
        result = self.adapter.execute(
            "azure.storage_accounts.check_name",
            {"subscription_id": "sub-1", "name": "acct"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST"
        assert url.endswith(SUB + "/providers/Microsoft.Storage/checkNameAvailability")
        assert kwargs["json"]["name"] == "acct"
        assert result == {
            "name_available": False,
            "reason": "AlreadyExists",
            "message": None,
        }

    @patch("adapter.requests.Session.request")
    def test_containers(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"name": "logs", "properties": {"publicAccess": "None"}}
        )
        result = self.adapter.execute(
            "azure.storage.create_container",
            {**SA_ARGS, "container_name": "logs"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(SA_PATH + "/blobServices/default/containers/logs")
        assert kwargs["json"] == {"properties": {"publicAccess": "None"}}
        assert result["container"]["public_access"] == "None"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.storage.delete_container",
            {**SA_ARGS, "container_name": "logs"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith("/containers/logs")

    def test_container_public_access_validated(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.storage.create_container",
                {**SA_ARGS, "container_name": "x", "public_access": "Everyone"},
                CREDS,
            )

    @pytest.mark.parametrize(
        "cap,service,key",
        [
            ("list_file_shares", "fileServices/default/shares", "file_shares"),
            ("list_queues", "queueServices/default/queues", "queues"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_list_children(self, mock_request, cap, service, key):
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"id": "x", "name": "item", "properties": {"shareQuota": 5}}]},
        )
        result = self.adapter.execute(
            f"azure.storage.{cap}", {**SA_ARGS, "max_page_size": 10}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(f"{SA_PATH}/{service}")
        assert kwargs["params"]["$maxpagesize"] == 10
        assert result[key][0]["name"] == "item"

    @patch("adapter.requests.Session.request")
    def test_list_tables_follows_next_link(self, mock_request):
        next_link = (
            "https://management.azure.com"
            + SA_PATH
            + "/tableServices/default/tables?NextTableName=t2"
        )
        mock_request.side_effect = [
            MockResponse(
                200,
                {
                    "value": [{"name": "t1", "properties": {"tableName": "t1"}}],
                    "nextLink": next_link,
                },
            ),
            MockResponse(
                200, {"value": [{"name": "t2", "properties": {"tableName": "t2"}}]}
            ),
        ]
        result = self.adapter.execute(
            "azure.storage.list_tables", {**SA_ARGS, "max_page_size": 10}, CREDS
        )
        first_kwargs = mock_request.call_args_list[0][1]
        assert first_kwargs["params"] == {"api-version": "2023-05-01"}
        assert [t["table_name"] for t in result["tables"]] == ["t1", "t2"]


# --- App Service ---


SITE_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "name": "app"}
SITE_PATH = RG + "/providers/Microsoft.Web/sites/app"


class TestAppService:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize("cap", ["azure.web_apps.get", "azure.function_apps.get"])
    @patch("adapter.requests.Session.request")
    def test_get_site(self, mock_request, cap):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "app",
                "kind": "app,linux",
                "properties": {
                    "state": "Running",
                    "hostNames": ["app.azurewebsites.net"],
                },
            },
        )
        result = self.adapter.execute(cap, SITE_ARGS, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SITE_PATH)
        assert kwargs["params"]["api-version"] == "2023-12-01"
        assert result["site"]["host_names"] == ["app.azurewebsites.net"]

    @patch("adapter.requests.Session.request")
    def test_get_config(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"properties": {"linuxFxVersion": "PYTHON|3.12", "alwaysOn": True}}
        )
        result = self.adapter.execute("azure.web_apps.get_config", SITE_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(SITE_PATH + "/config/web")
        assert result["config"]["linux_fx_version"] == "PYTHON|3.12"

    @patch("adapter.requests.Session.request")
    def test_list_app_settings_returns_names_only(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"properties": {"DB_URL": "postgres://u:pw@h/db", "MODE": "prod"}}
        )
        result = self.adapter.execute(
            "azure.web_apps.list_app_settings", SITE_ARGS, CREDS
        )
        method, url, _ = _req(mock_request)
        assert method == "POST" and url.endswith(SITE_PATH + "/config/appsettings/list")
        assert result == {"setting_names": ["DB_URL", "MODE"]}

    @patch("adapter.requests.Session.request")
    def test_update_app_settings_merges(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, {"properties": {"A": "1", "B": "2", "OLD": "x"}}),
            MockResponse(200, {"properties": {"A": "1", "B": "3", "C": "4"}}),
        ]
        result = self.adapter.execute(
            "azure.web_apps.update_app_settings",
            {**SITE_ARGS, "set": {"B": "3", "C": 4}, "remove": ["OLD"]},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith(SITE_PATH + "/config/appsettings")
        assert kwargs["json"] == {"properties": {"A": "1", "B": "3", "C": "4"}}
        assert result == {"status": "updated", "setting_names": ["A", "B", "C"]}

    def test_update_app_settings_requires_change(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute("azure.web_apps.update_app_settings", SITE_ARGS, CREDS)

    @patch("adapter.requests.Session.request")
    def test_slots_and_swap(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "app/staging", "properties": {"state": "Running"}}]},
        )
        result = self.adapter.execute("azure.web_apps.list_slots", SITE_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(SITE_PATH + "/slots")
        assert result["slots"][0]["state"] == "Running"

        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.web_apps.swap_slot", {**SITE_ARGS, "slot": "staging"}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST" and url.endswith(SITE_PATH + "/slots/staging/slotsswap")
        assert kwargs["json"] == {"targetSlot": "production", "preserveVnet": True}
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_list_deployments(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "abc",
                        "properties": {"status": 4, "active": True, "author": "ci"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.web_apps.list_deployments", SITE_ARGS, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SITE_PATH + "/deployments")
        assert result["deployments"][0]["active"] is True

    @patch("adapter.requests.Session.request")
    def test_plans(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "plan",
                        "sku": {"name": "P1v3", "tier": "PremiumV3", "capacity": 2},
                        "properties": {"numberOfSites": 3},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.app_service_plans.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Web/serverfarms")
        assert result["app_service_plans"][0]["number_of_sites"] == 3

    @pytest.mark.parametrize(
        "cap,action",
        [
            ("start", "start"),
            ("stop", "stop"),
            ("sync_triggers", "syncfunctiontriggers"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_function_app_actions(self, mock_request, cap, action):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(f"azure.function_apps.{cap}", SITE_ARGS, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "POST" and url.endswith(f"{SITE_PATH}/{action}")
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_list_functions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "app/HttpHello",
                        "properties": {
                            "language": "python",
                            "config": {
                                "bindings": [
                                    {"type": "httpTrigger"},
                                    {"type": "http"},
                                ]
                            },
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.function_apps.list_functions", SITE_ARGS, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SITE_PATH + "/functions")
        assert result["functions"][0]["name"] == "HttpHello"
        assert result["functions"][0]["trigger_types"] == ["httpTrigger"]


# --- Key Vault ---


VAULT = "https://v.vault.azure.net"


class TestKeyVaultManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_vault(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "v",
                "properties": {
                    "vaultUri": VAULT + "/",
                    "enableRbacAuthorization": True,
                    "accessPolicies": [{}, {}],
                },
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.get_vault",
            {"subscription_id": "sub-1", "resource_group": "rg-1", "vault_name": "v"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.KeyVault/vaults/v")
        assert kwargs["params"]["api-version"] == "2023-07-01"
        assert result["key_vault"]["rbac_authorization_enabled"] is True
        assert result["key_vault"]["access_policy_count"] == 2

    @patch("adapter.requests.Session.request")
    def test_list_deleted_vaults(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {"name": "old", "properties": {"scheduledPurgeDate": "2026-12-01"}}
                ]
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.list_deleted_vaults", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.KeyVault/deletedVaults")
        assert result["deleted_vaults"][0]["scheduled_purge_date"] == "2026-12-01"


class TestKeyVaultSecrets:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_set_secret_scrubs_value(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": VAULT + "/secrets/db/v2",
                "value": "hunter2",
                "attributes": {"enabled": True, "exp": 1900000000},
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.set_secret",
            {
                "vault_uri": VAULT,
                "secret_name": "db",
                "value": "hunter2",
                "content_type": "text/plain",
                "expires": 1900000000,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url == VAULT + "/secrets/db"
        assert kwargs["params"]["api-version"] == "7.4"
        assert kwargs["json"] == {
            "value": "hunter2",
            "contentType": "text/plain",
            "attributes": {"exp": 1900000000},
        }
        assert "hunter2" not in json.dumps(result)
        assert result["secret"]["expires"] == 1900000000

    def test_set_secret_requires_value(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.key_vault.set_secret",
                {"vault_uri": VAULT, "secret_name": "db"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_update_secret(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": VAULT + "/secrets/db/v1",
                "value": "x",
                "attributes": {"enabled": False},
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.update_secret",
            {
                "vault_uri": VAULT,
                "secret_name": "db",
                "version": "v1",
                "enabled": False,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PATCH" and url == VAULT + "/secrets/db/v1"
        assert kwargs["json"] == {"attributes": {"enabled": False}}
        assert result["secret"]["enabled"] is False
        assert "value" not in json.dumps(result)

    def test_update_secret_requires_change(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.key_vault.update_secret",
                {"vault_uri": VAULT, "secret_name": "db", "version": "v1"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_delete_and_deleted_lifecycle(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": VAULT + "/secrets/db",
                "value": "leak",
                "recoveryId": VAULT + "/deletedsecrets/db",
                "scheduledPurgeDate": 1800000000,
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.delete_secret",
            {"vault_uri": VAULT, "secret_name": "db"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url == VAULT + "/secrets/db"
        assert "leak" not in json.dumps(result)
        assert result["deleted_secret"]["recovery_id"].endswith("/deletedsecrets/db")

        mock_request.return_value = MockResponse(
            200, {"value": [{"id": VAULT + "/secrets/db", "deletedDate": 1}]}
        )
        result = self.adapter.execute(
            "azure.key_vault.list_deleted_secrets",
            {"vault_uri": VAULT, "maxresults": 50},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url == VAULT + "/deletedsecrets"
        assert kwargs["params"]["maxresults"] == 25
        assert result["deleted_secrets"][0]["deleted_date"] == 1

        mock_request.return_value = MockResponse(
            200, {"id": VAULT + "/secrets/db", "value": "x"}
        )
        self.adapter.execute(
            "azure.key_vault.recover_deleted_secret",
            {"vault_uri": VAULT, "secret_name": "db"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "POST" and url == VAULT + "/deletedsecrets/db/recover"

        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.key_vault.purge_deleted_secret",
            {"vault_uri": VAULT, "secret_name": "db"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url == VAULT + "/deletedsecrets/db"
        assert result["status"] == "purged"

    @patch("adapter.requests.Session.request")
    def test_list_versions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {"id": VAULT + "/secrets/db/v1", "attributes": {"enabled": True}}
                ]
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.list_secret_versions",
            {"vault_uri": VAULT, "secret_name": "db"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url == VAULT + "/secrets/db/versions"
        assert result["versions"][0]["enabled"] is True

    def test_secret_name_cannot_traverse(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.key_vault.delete_secret",
                {"vault_uri": VAULT, "secret_name": "../keys/k"},
                CREDS,
            )


class TestKeyVaultKeysAndCertificates:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_keys_strip_private_material(self, mock_request):
        key = {
            "key": {
                "kid": VAULT + "/keys/k/1",
                "kty": "RSA",
                "key_ops": ["sign"],
                "n": "modulus",
                "e": "AQAB",
                "d": "PRIVATE",
            },
            "attributes": {"enabled": True},
        }
        mock_request.return_value = MockResponse(
            200, {"value": [{"kid": VAULT + "/keys/k"}]}
        )
        result = self.adapter.execute(
            "azure.key_vault.list_keys", {"vault_uri": VAULT}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url == VAULT + "/keys"
        assert result["keys"][0]["kid"] == VAULT + "/keys/k"

        mock_request.return_value = MockResponse(200, key)
        result = self.adapter.execute(
            "azure.key_vault.get_key",
            {"vault_uri": VAULT, "key_name": "k", "version": "1"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url == VAULT + "/keys/k/1"
        assert result["key"]["public_key"] == {"n": "modulus", "e": "AQAB"}
        assert "PRIVATE" not in json.dumps(result)

    @patch("adapter.requests.Session.request")
    def test_certificates(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": VAULT + "/certificates/web",
                        "x5t": "thumb",
                        "attributes": {"exp": 9},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.list_certificates", {"vault_uri": VAULT}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url == VAULT + "/certificates"
        assert result["certificates"][0]["thumbprint"] == "thumb"
        assert result["certificates"][0]["expires"] == 9

        mock_request.return_value = MockResponse(
            200,
            {
                "id": VAULT + "/certificates/web/1",
                "cer": "MIIB",
                "policy": {
                    "x509_props": {"subject": "CN=web"},
                    "issuer": {"name": "Self"},
                },
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.get_certificate",
            {"vault_uri": VAULT, "certificate_name": "web"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url == VAULT + "/certificates/web"
        assert result["certificate"]["subject"] == "CN=web"
        assert result["certificate"]["cer"] == "MIIB"


# --- Monitor ---


class TestMonitorAlertsAndRules:
    def setup_method(self):
        self.adapter = _make_adapter()
        self.alert_path = SUB + "/providers/Microsoft.AlertsManagement/alerts/a-1"

    @patch("adapter.requests.Session.request")
    def test_get_and_change_alert(self, mock_request):
        alert = {
            "id": self.alert_path,
            "name": "a-1",
            "properties": {
                "essentials": {"alertState": "Acknowledged", "severity": "Sev1"}
            },
        }
        mock_request.return_value = MockResponse(200, alert)
        result = self.adapter.execute(
            "azure.monitor.get_alert",
            {"subscription_id": "sub-1", "alert_id": "a-1"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(self.alert_path)
        assert result["alert"]["severity"] == "Sev1"

        result = self.adapter.execute(
            "azure.monitor.change_alert_state",
            {
                "subscription_id": "sub-1",
                "alert_id": "a-1",
                "new_state": "Acknowledged",
                "comment": "on it",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST" and url.endswith(self.alert_path + "/changestate")
        assert kwargs["params"]["newState"] == "Acknowledged"
        assert kwargs["json"] == {"comments": "on it"}
        assert result["alert"]["alert_state"] == "Acknowledged"

    def test_change_alert_state_validated(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.monitor.change_alert_state",
                {"subscription_id": "sub-1", "alert_id": "a-1", "new_state": "Snoozed"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_metric_definitions(self, mock_request):
        rid = RG + "/providers/Microsoft.Compute/virtualMachines/vm-1"
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": {"value": "Percentage CPU"},
                        "unit": "Percent",
                        "dimensions": [{"value": "VMName"}],
                        "metricAvailabilities": [{"timeGrain": "PT1M"}],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.monitor.list_metric_definitions", {"resource_uri": rid}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(rid + "/providers/Microsoft.Insights/metricDefinitions")
        d = result["metric_definitions"][0]
        assert d["name"] == "Percentage CPU" and d["time_grains"] == ["PT1M"]

    @patch("adapter.requests.Session.request")
    def test_action_groups(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "oncall",
                        "properties": {
                            "groupShortName": "oncall",
                            "emailReceivers": [{}, {}],
                            "smsReceivers": [],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.monitor.list_action_groups", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Insights/actionGroups")
        assert kwargs["params"]["api-version"] == "2023-01-01"
        assert result["action_groups"][0]["receiver_counts"] == {"emailReceivers": 2}

    @pytest.mark.parametrize(
        "cap,provider,key,version",
        [
            (
                "list_metric_alert_rules",
                "metricAlerts",
                "metric_alert_rules",
                "2018-03-01",
            ),
            (
                "list_log_alert_rules",
                "scheduledQueryRules",
                "log_alert_rules",
                "2023-12-01",
            ),
            (
                "list_activity_log_alert_rules",
                "activityLogAlerts",
                "activity_log_alert_rules",
                "2020-10-01",
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_rule_lists(self, mock_request, cap, provider, key, version):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {"name": "r", "properties": {"enabled": True, "scopes": [SUB]}}
                ]
            },
        )
        result = self.adapter.execute(
            f"azure.monitor.{cap}",
            {"subscription_id": "sub-1", "resource_group": "rg-1"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(f"{RG}/providers/Microsoft.Insights/{provider}")
        assert kwargs["params"]["api-version"] == version
        assert result[key][0]["enabled"] is True
        assert result[key][0]["scopes"] == [SUB]

    @patch("adapter.requests.Session.request")
    def test_diagnostic_settings(self, mock_request):
        rid = RG + "/providers/Microsoft.KeyVault/vaults/v"
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "to-law",
                        "properties": {
                            "workspaceId": "/law/1",
                            "logs": [
                                {"categoryGroup": "audit", "enabled": True},
                                {"category": "x", "enabled": False},
                            ],
                            "metrics": [{"category": "AllMetrics", "enabled": True}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.monitor.list_diagnostic_settings", {"resource_uri": rid}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(rid + "/providers/Microsoft.Insights/diagnosticSettings")
        assert kwargs["params"]["api-version"] == "2021-05-01-preview"
        s = result["diagnostic_settings"][0]
        assert s["log_categories"] == ["audit"]
        assert s["metric_categories"] == ["AllMetrics"]

    @patch("adapter.requests.Session.request")
    def test_log_workspaces(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "law",
                        "properties": {"customerId": "guid", "retentionInDays": 30},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.log_analytics.list_workspaces", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.OperationalInsights/workspaces")
        assert result["workspaces"][0]["retention_in_days"] == 30


# --- Cost Management ---


class TestCostManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_query(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "columns": [
                        {"name": "Cost"},
                        {"name": "ServiceName"},
                        {"name": "Currency"},
                    ],
                    "rows": [[12.5, "Storage", "USD"]],
                }
            },
        )
        result = self.adapter.execute(
            "azure.cost.query", {"scope": SUB, "group_by": "ServiceName"}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST"
        assert url.endswith(SUB + "/providers/Microsoft.CostManagement/query")
        assert kwargs["params"]["api-version"] == "2023-11-01"
        assert kwargs["json"] == {
            "type": "ActualCost",
            "timeframe": "MonthToDate",
            "dataset": {
                "granularity": "None",
                "aggregation": {"totalCost": {"name": "Cost", "function": "Sum"}},
                "grouping": [{"type": "Dimension", "name": "ServiceName"}],
            },
        }
        assert result["rows"] == [
            {"Cost": 12.5, "ServiceName": "Storage", "Currency": "USD"}
        ]

    @patch("adapter.requests.Session.request")
    def test_forecast_custom_period(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"properties": {"columns": [], "rows": []}}
        )
        self.adapter.execute(
            "azure.cost.forecast",
            {
                "scope": RG,
                "from_date": "2026-11-01",
                "to_date": "2026-11-30",
                "cost_type": "Usage",
            },
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.CostManagement/forecast")
        body = kwargs["json"]
        assert body["timeframe"] == "Custom"
        assert body["timePeriod"] == {"from": "2026-11-01", "to": "2026-11-30"}
        assert body["dataset"]["granularity"] == "Daily"
        assert body["dataset"]["aggregation"]["totalCost"]["name"] == "PreTaxCost"

    @pytest.mark.parametrize(
        "params",
        [
            {"scope": "/providers/Microsoft.Management/managementGroups/mg"},
            {"scope": SUB, "timeframe": "Custom"},
            {"scope": SUB, "cost_type": "Invoice"},
            {"scope": SUB, "granularity": "Hourly"},
        ],
    )
    def test_query_validation(self, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.cost.query", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "extra",
        [{"timeframe": "MonthToDate"}, {"granularity": "None"}, {"to_date": None}],
    )
    def test_forecast_validation(self, extra):
        params = {"scope": SUB, "from_date": "2026-11-01", "to_date": "2026-11-30"}
        params.update(extra)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("azure.cost.forecast", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_budgets(self, mock_request):
        budget = {
            "name": "monthly",
            "properties": {
                "amount": 500,
                "timeGrain": "Monthly",
                "currentSpend": {"amount": 120.4, "unit": "USD"},
                "notifications": {
                    "a": {"threshold": 100},
                    "b": {"threshold": 80},
                },
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [budget]})
        result = self.adapter.execute("azure.cost.list_budgets", {"scope": SUB}, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Consumption/budgets")
        assert kwargs["params"]["api-version"] == "2023-05-01"
        assert result["budgets"][0]["current_spend"] == 120.4
        assert result["budgets"][0]["notification_thresholds"] == [80, 100]

        mock_request.return_value = MockResponse(200, budget)
        result = self.adapter.execute(
            "azure.cost.get_budget", {"scope": SUB, "budget_name": "monthly"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith("/budgets/monthly")

        result = self.adapter.execute(
            "azure.cost.create_budget",
            {
                "scope": SUB,
                "budget_name": "monthly",
                "amount": 500,
                "start_date": "2026-11-01",
                "contact_emails": ["ops@example.com"],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith("/budgets/monthly")
        props = kwargs["json"]["properties"]
        assert props["amount"] == 500 and props["timeGrain"] == "Monthly"
        assert sorted(n["threshold"] for n in props["notifications"].values()) == [
            80,
            100,
        ]
        assert result["budget"]["amount"] == 500

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.cost.delete_budget", {"scope": SUB, "budget_name": "monthly"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith("/budgets/monthly")

    @pytest.mark.parametrize(
        "extra",
        [
            {"amount": 0},
            {"amount": True},
            {"amount": 10, "time_grain": "Weekly"},
            {"amount": 10, "thresholds": [50]},
        ],
    )
    def test_create_budget_validation(self, extra):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.cost.create_budget",
                {"scope": SUB, "budget_name": "b", "start_date": "2026-11-01", **extra},
                CREDS,
            )


# --- Containers ---


AKS_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "cluster_name": "aks"}
AKS_PATH = RG + "/providers/Microsoft.ContainerService/managedClusters/aks"


class TestAks:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_and_get(self, mock_request):
        cluster = {
            "name": "aks",
            "properties": {
                "kubernetesVersion": "1.30",
                "powerState": {"code": "Running"},
                "agentPoolProfiles": [{"name": "system", "count": 3, "mode": "System"}],
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [cluster]})
        result = self.adapter.execute(
            "azure.aks.list_clusters", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(
            SUB + "/providers/Microsoft.ContainerService/managedClusters"
        )
        assert kwargs["params"]["api-version"] == "2024-05-01"
        assert result["clusters"][0]["power_state"] == "Running"

        mock_request.return_value = MockResponse(200, cluster)
        result = self.adapter.execute("azure.aks.get_cluster", AKS_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(AKS_PATH)
        assert result["cluster"]["agent_pools"][0]["count"] == 3

    @pytest.mark.parametrize(
        "cap,action", [("start_cluster", "start"), ("stop_cluster", "stop")]
    )
    @patch("adapter.requests.Session.request")
    def test_start_stop(self, mock_request, cap, action):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(f"azure.aks.{cap}", AKS_ARGS, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "POST" and url.endswith(f"{AKS_PATH}/{action}")
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_agent_pools_and_scale(self, mock_request):
        pool = {
            "name": "user",
            "properties": {
                "count": 2,
                "vmSize": "Standard_D4s_v5",
                "mode": "User",
                "provisioningState": "Succeeded",
                "powerState": {"code": "Running"},
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [pool]})
        result = self.adapter.execute("azure.aks.list_agent_pools", AKS_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(AKS_PATH + "/agentPools")
        assert result["agent_pools"][0]["vm_size"] == "Standard_D4s_v5"

        scaled = {"name": "user", "properties": {**pool["properties"], "count": 5}}
        mock_request.side_effect = [MockResponse(200, pool), MockResponse(200, scaled)]
        result = self.adapter.execute(
            "azure.aks.scale_agent_pool",
            {**AKS_ARGS, "pool_name": "user", "count": 5},
            CREDS,
        )
        first, second = mock_request.call_args_list[-2:]
        assert first.args[0] == "GET"
        assert second.args[0] == "PUT" and second.args[1].endswith("/agentPools/user")
        sent = second.kwargs["json"]["properties"]
        assert sent["count"] == 5 and "provisioningState" not in sent
        assert result["agent_pool"]["count"] == 5

    @patch("adapter.requests.Session.request")
    def test_scale_refuses_autoscaled_pool(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "user", "properties": {"count": 2, "enableAutoScaling": True}}
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.aks.scale_agent_pool",
                {**AKS_ARGS, "pool_name": "user", "count": 5},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert mock_request.call_count == 1

    @patch("adapter.requests.Session.request")
    def test_upgrade_profile(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "controlPlaneProfile": {
                        "kubernetesVersion": "1.29",
                        "upgrades": [{"kubernetesVersion": "1.30", "isPreview": False}],
                    },
                    "agentPoolProfiles": [
                        {"name": "system", "upgrades": [{"kubernetesVersion": "1.30"}]}
                    ],
                }
            },
        )
        result = self.adapter.execute("azure.aks.get_upgrade_profile", AKS_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(AKS_PATH + "/upgradeProfiles/default")
        assert result["control_plane"]["upgrades"][0]["kubernetes_version"] == "1.30"
        assert result["agent_pools"][0]["upgrades"] == ["1.30"]


ACI_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "group_name": "cg"}
ACI_PATH = RG + "/providers/Microsoft.ContainerInstance/containerGroups/cg"


class TestContainerInstances:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_and_get(self, mock_request):
        group = {
            "name": "cg",
            "properties": {
                "osType": "Linux",
                "ipAddress": {"ip": "20.0.0.1"},
                "containers": [
                    {
                        "name": "web",
                        "properties": {
                            "image": "nginx",
                            "environmentVariables": [{"name": "TOKEN", "value": "abc"}],
                            "resources": {"requests": {"cpu": 1, "memoryInGB": 1.5}},
                            "instanceView": {
                                "restartCount": 2,
                                "currentState": {"state": "Running"},
                            },
                        },
                    }
                ],
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [group]})
        result = self.adapter.execute(
            "azure.container_instances.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            SUB + "/providers/Microsoft.ContainerInstance/containerGroups"
        )
        assert result["container_groups"][0]["ip_address"] == "20.0.0.1"
        assert "abc" not in json.dumps(result)

        mock_request.return_value = MockResponse(200, group)
        result = self.adapter.execute("azure.container_instances.get", ACI_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(ACI_PATH)
        container = result["container_group"]["containers"][0]
        assert container["restart_count"] == 2 and container["memory_gb"] == 1.5

    @pytest.mark.parametrize("action", ["start", "stop", "restart"])
    @patch("adapter.requests.Session.request")
    def test_actions(self, mock_request, action):
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(f"azure.container_instances.{action}", ACI_ARGS, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "POST" and url.endswith(f"{ACI_PATH}/{action}")

    @patch("adapter.requests.Session.request")
    def test_delete_and_logs(self, mock_request):
        mock_request.return_value = MockResponse(200)
        self.adapter.execute("azure.container_instances.delete", ACI_ARGS, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith(ACI_PATH)

        mock_request.return_value = MockResponse(200, {"content": "line1\nline2\n"})
        result = self.adapter.execute(
            "azure.container_instances.get_logs",
            {**ACI_ARGS, "container_name": "web", "tail": 50, "timestamps": True},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(ACI_PATH + "/containers/web/logs")
        assert kwargs["params"]["tail"] == 50
        assert kwargs["params"]["timestamps"] == "true"
        assert result["content"] == "line1\nline2\n"


class TestRegistriesAndContainerApps:
    def setup_method(self):
        self.adapter = _make_adapter()
        self.app_args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "app_name": "api",
        }
        self.app_path = RG + "/providers/Microsoft.App/containerApps/api"

    @patch("adapter.requests.Session.request")
    def test_registries(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "acr",
                        "sku": {"name": "Basic"},
                        "properties": {"loginServer": "acr.azurecr.io"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.container_registry.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.ContainerRegistry/registries")
        assert kwargs["params"]["api-version"] == "2023-07-01"
        assert result["registries"][0]["login_server"] == "acr.azurecr.io"

    @patch("adapter.requests.Session.request")
    def test_container_apps(self, mock_request):
        app = {
            "name": "api",
            "properties": {
                "runningStatus": "Running",
                "configuration": {"ingress": {"fqdn": "api.x.azurecontainerapps.io"}},
                "template": {
                    "containers": [{"name": "api", "image": "acr.azurecr.io/api:1"}]
                },
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [app]})
        result = self.adapter.execute(
            "azure.container_apps.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.App/containerApps")
        assert kwargs["params"]["api-version"] == "2024-03-01"
        assert result["container_apps"][0]["fqdn"] == "api.x.azurecontainerapps.io"

        mock_request.return_value = MockResponse(200, app)
        result = self.adapter.execute("azure.container_apps.get", self.app_args, CREDS)
        assert result["container_app"]["containers"][0]["image"].endswith("api:1")

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "api--rev1",
                        "properties": {"active": True, "trafficWeight": 100},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.container_apps.list_revisions", self.app_args, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(self.app_path + "/revisions")
        assert result["revisions"][0]["traffic_weight"] == 100

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "env", "properties": {"defaultDomain": "x.io"}}]}
        )
        result = self.adapter.execute(
            "azure.container_apps.list_environments",
            {"subscription_id": "sub-1"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.App/managedEnvironments")
        assert result["environments"][0]["default_domain"] == "x.io"

    @pytest.mark.parametrize("action", ["start", "stop"])
    @patch("adapter.requests.Session.request")
    def test_container_app_actions(self, mock_request, action):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            f"azure.container_apps.{action}", self.app_args, CREDS
        )
        method, url, _ = _req(mock_request)
        assert method == "POST" and url.endswith(f"{self.app_path}/{action}")
        assert result["status"] == "accepted"


# --- Databases ---


SQL_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "server_name": "sql1"}
SQL_PATH = RG + "/providers/Microsoft.Sql/servers/sql1"


class TestSql:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_servers_and_databases(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "sql1",
                        "properties": {
                            "fullyQualifiedDomainName": "sql1.database.windows.net"
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.sql.list_servers", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Sql/servers")
        assert kwargs["params"]["api-version"] == "2021-11-01"
        assert result["servers"][0]["fqdn"] == "sql1.database.windows.net"

        db = {
            "name": "app",
            "sku": {"name": "GP_S_Gen5_1"},
            "properties": {"status": "Online"},
        }
        mock_request.return_value = MockResponse(200, {"value": [db]})
        result = self.adapter.execute("azure.sql.list_databases", SQL_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(SQL_PATH + "/databases")
        assert result["databases"][0]["status"] == "Online"

        mock_request.return_value = MockResponse(200, db)
        result = self.adapter.execute(
            "azure.sql.get_database", {**SQL_ARGS, "database_name": "app"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SQL_PATH + "/databases/app")
        assert result["database"]["sku"] == "GP_S_Gen5_1"

    @patch("adapter.requests.Session.request")
    def test_firewall_rules(self, mock_request):
        rule = {
            "name": "office",
            "properties": {
                "startIpAddress": "203.0.113.1",
                "endIpAddress": "203.0.113.9",
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [rule]})
        result = self.adapter.execute("azure.sql.list_firewall_rules", SQL_ARGS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(SQL_PATH + "/firewallRules")
        assert result["firewall_rules"][0]["end_ip_address"] == "203.0.113.9"

        mock_request.return_value = MockResponse(200, rule)
        self.adapter.execute(
            "azure.sql.create_firewall_rule",
            {
                **SQL_ARGS,
                "rule_name": "office",
                "start_ip_address": "203.0.113.1",
                "end_ip_address": "203.0.113.9",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT" and url.endswith(SQL_PATH + "/firewallRules/office")
        assert kwargs["json"] == {
            "properties": {
                "startIpAddress": "203.0.113.1",
                "endIpAddress": "203.0.113.9",
            }
        }

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.sql.delete_firewall_rule", {**SQL_ARGS, "rule_name": "office"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert method == "DELETE" and url.endswith("/firewallRules/office")

    @pytest.mark.parametrize(
        "start,end",
        [("10.0.0.9", "10.0.0.1"), ("not-an-ip", "10.0.0.1"), ("::1", "::2")],
    )
    def test_firewall_rule_validation(self, start, end):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.sql.create_firewall_rule",
                {
                    **SQL_ARGS,
                    "rule_name": "r",
                    "start_ip_address": start,
                    "end_ip_address": end,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestOtherDatabases:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_cosmos(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "cos",
                        "kind": "GlobalDocumentDB",
                        "properties": {
                            "documentEndpoint": "https://cos.documents.azure.com:443/",
                            "consistencyPolicy": {"defaultConsistencyLevel": "Session"},
                            "writeLocations": [{"locationName": "East US"}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.cosmos_db.list_accounts", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.DocumentDB/databaseAccounts")
        assert kwargs["params"]["api-version"] == "2024-05-15"
        account = result["accounts"][0]
        assert account["default_consistency_level"] == "Session"
        assert account["write_locations"] == ["East US"]

    @pytest.mark.parametrize(
        "engine,provider,version",
        [
            ("postgresql", "Microsoft.DBforPostgreSQL", "2022-12-01"),
            ("mysql", "Microsoft.DBforMySQL", "2023-12-30"),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_flexible_servers(self, mock_request, engine, provider, version):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "db1",
                        "sku": {"name": "Standard_B1ms"},
                        "properties": {"state": "Ready", "version": "16"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            f"azure.{engine}.list_servers", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(f"{SUB}/providers/{provider}/flexibleServers")
        assert kwargs["params"]["api-version"] == version
        assert result["servers"][0]["state"] == "Ready"

        args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "server_name": "db1",
        }
        for action in ("start", "stop", "restart"):
            mock_request.return_value = MockResponse(202)
            result = self.adapter.execute(
                f"azure.{engine}.{action}_server", args, CREDS
            )
            method, url, _ = _req(mock_request)
            assert method == "POST"
            assert url.endswith(
                f"{RG}/providers/{provider}/flexibleServers/db1/{action}"
            )
            assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_redis(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "cache",
                        "properties": {
                            "hostName": "cache.redis.cache.windows.net",
                            "sslPort": 6380,
                            "sku": {"name": "Basic", "family": "C", "capacity": 0},
                            "accessKeys": {"primaryKey": "SECRET"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.redis.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Cache/redis")
        assert result["caches"][0]["ssl_port"] == 6380
        assert "SECRET" not in json.dumps(result)


# --- Advisor, health and security ---


class TestAdvisorHealthSecurity:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_advisor(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "rec",
                        "properties": {
                            "category": "Cost",
                            "impact": "High",
                            "shortDescription": {
                                "problem": "Idle VM",
                                "solution": "Resize",
                            },
                            "extendedProperties": {"annualSavingsAmount": "420"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.advisor.list_recommendations",
            {"subscription_id": "sub-1", "category": "Cost"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Advisor/recommendations")
        assert kwargs["params"]["$filter"] == "Category eq 'Cost'"
        rec = result["recommendations"][0]
        assert rec["problem"] == "Idle VM" and rec["annual_savings"] == "420"

    def test_advisor_category_validated(self):
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.advisor.list_recommendations",
                {"subscription_id": "sub-1", "category": "Cost' or '1"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_resource_health(self, mock_request):
        status = {
            "id": "x",
            "properties": {"availabilityState": "Available", "occuredTime": "t"},
        }
        mock_request.return_value = MockResponse(200, {"value": [status]})
        result = self.adapter.execute(
            "azure.resource_health.list_statuses",
            {"subscription_id": "sub-1", "resource_group": "rg-1"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(
            RG + "/providers/Microsoft.ResourceHealth/availabilityStatuses"
        )
        assert kwargs["params"]["api-version"] == "2022-10-01"
        assert result["statuses"][0]["occurred_time"] == "t"

        rid = RG + "/providers/Microsoft.Compute/virtualMachines/vm-1"
        mock_request.return_value = MockResponse(200, status)
        result = self.adapter.execute(
            "azure.resource_health.get_status", {"resource_uri": rid}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            rid + "/providers/Microsoft.ResourceHealth/availabilityStatuses/current"
        )
        assert result["status"]["availability_state"] == "Available"

    @patch("adapter.requests.Session.request")
    def test_service_health(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "TRK-1",
                        "properties": {
                            "eventType": "ServiceIssue",
                            "status": "Active",
                            "impact": [{"impactedService": "Virtual Machines"}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.service_health.list_events",
            {"subscription_id": "sub-1", "filter": "eventType eq 'ServiceIssue'"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.ResourceHealth/events")
        assert kwargs["params"]["$filter"] == "eventType eq 'ServiceIssue'"
        assert result["events"][0]["services"] == ["Virtual Machines"]
        assert result["events"][0]["tracking_id"] == "TRK-1"

    @patch("adapter.requests.Session.request")
    def test_security(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "al",
                        "properties": {
                            "alertDisplayName": "Suspicious login",
                            "severity": "High",
                            "resourceIdentifiers": [{"azureResourceId": "/vm/1"}, {}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.security.list_alerts", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Security/alerts")
        assert kwargs["params"]["api-version"] == "2022-01-01"
        assert result["alerts"][0]["resource_ids"] == ["/vm/1"]

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "ascScore",
                        "properties": {
                            "score": {"current": 30, "max": 58, "percentage": 0.52}
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.security.list_secure_scores", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Security/secureScores")
        assert result["secure_scores"][0]["percentage"] == 0.52

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "as1",
                        "properties": {
                            "displayName": "MFA should be enabled",
                            "status": {"code": "Unhealthy"},
                            "resourceDetails": {"Id": "/subscriptions/sub-1"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.security.list_assessments", {"scope": SUB}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Security/assessments")
        assert kwargs["params"]["api-version"] == "2021-06-01"
        assert result["assessments"][0]["status"] == "Unhealthy"


# --- Resource Manager (moves, templates, policy, identities) ---


class TestMovesAndTemplates:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_move_and_validate(self, mock_request):
        mock_request.return_value = MockResponse(202)
        args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "resource_ids": [RG + "/providers/Microsoft.Compute/disks/d1"],
            "target_resource_group_id": "/subscriptions/sub-2/resourceGroups/rg-2",
        }
        result = self.adapter.execute("azure.resources.move", args, CREDS)
        method, url, kwargs = _req(mock_request)
        assert method == "POST"
        assert url.endswith(RG + "/moveResources")
        assert kwargs["json"]["targetResourceGroup"] == (
            "/subscriptions/sub-2/resourceGroups/rg-2"
        )
        assert kwargs["json"]["resources"] == args["resource_ids"]
        assert result["status"] == "accepted"

        self.adapter.execute("azure.resources.validate_move", args, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(RG + "/validateMoveResources")

    @patch("adapter.requests.Session.request")
    def test_move_rejects_non_group_target(self, mock_request):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.resources.move",
                {
                    "subscription_id": "sub-1",
                    "resource_group": "rg-1",
                    "resource_ids": [RG + "/providers/Microsoft.Compute/disks/d1"],
                    "target_resource_group_id": "/subscriptions/sub-2",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_export_template(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"template": {"resources": [{"type": "x"}]}}
        )
        result = self.adapter.execute(
            "azure.resource_groups.export_template",
            {"subscription_id": "sub-1", "name": "rg-1", "include_comments": True},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST"
        assert url.endswith("/subscriptions/sub-1/resourcegroups/rg-1/exportTemplate")
        assert kwargs["json"] == {"resources": ["*"], "options": "IncludeComments"}
        assert result["template"]["resources"][0]["type"] == "x"

        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.resource_groups.export_template",
            {"subscription_id": "sub-1", "name": "rg-1"},
            CREDS,
        )
        assert result["status"] == "accepted"


class TestPolicyExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_assignment_crud(self, mock_request):
        pa = {
            "id": SUB + "/providers/Microsoft.Authorization/policyAssignments/pa1",
            "name": "pa1",
            "identity": {"type": "SystemAssigned", "principalId": "p1"},
            "properties": {"policyDefinitionId": "/providers/x", "parameters": {}},
        }
        mock_request.return_value = MockResponse(201, pa)
        result = self.adapter.execute(
            "azure.policy.create_assignment",
            {
                "scope": SUB,
                "assignment_name": "pa1",
                "policy_definition_id": "/providers/Microsoft.Authorization/"
                "policyDefinitions/abc",
                "parameters": {"effect": "Audit"},
                "assign_identity": True,
                "location": "eastus",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(
            SUB + "/providers/Microsoft.Authorization/policyAssignments/pa1"
        )
        assert kwargs["params"]["api-version"] == "2023-04-01"
        body = kwargs["json"]
        assert body["properties"]["parameters"] == {"effect": {"value": "Audit"}}
        assert body["identity"] == {"type": "SystemAssigned"}
        assert result["policy_assignment"]["principal_id"] == "p1"

        mock_request.return_value = MockResponse(200, pa)
        result = self.adapter.execute(
            "azure.policy.get_assignment",
            {"scope": SUB, "assignment_name": "pa1"},
            CREDS,
        )
        assert result["policy_assignment"]["identity_type"] == "SystemAssigned"

        mock_request.return_value = MockResponse(200, pa)
        result = self.adapter.execute(
            "azure.policy.delete_assignment",
            {"scope": SUB, "assignment_name": "pa1"},
            CREDS,
        )
        method, _, _ = _req(mock_request)
        assert method == "DELETE"
        assert result["status"] == "deleted"

    @patch("adapter.requests.Session.request")
    def test_identity_requires_location(self, mock_request):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.policy.create_assignment",
                {
                    "scope": SUB,
                    "assignment_name": "pa1",
                    "policy_definition_id": "/providers/Microsoft.Authorization/"
                    "policyDefinitions/abc",
                    "assign_identity": True,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_definitions_and_exemptions(self, mock_request):
        did = "/providers/Microsoft.Authorization/policyDefinitions/abc"
        mock_request.return_value = MockResponse(
            200,
            {
                "id": did,
                "name": "abc",
                "properties": {"displayName": "Allowed locations", "policyRule": {}},
            },
        )
        result = self.adapter.execute(
            "azure.policy.get_definition", {"definition_id": did}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(did)
        assert result["policy_definition"]["display_name"] == "Allowed locations"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.policy.get_definition",
                {"definition_id": RG + "/providers/Microsoft.Compute/disks/d"},
                CREDS,
            )

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "set1",
                        "properties": {"policyDefinitions": [{}, {}]},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.policy.list_set_definitions", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            SUB + "/providers/Microsoft.Authorization/policySetDefinitions"
        )
        assert result["policy_set_definitions"][0]["policy_count"] == 2

        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "ex1", "properties": {"exemptionCategory": "Waiver"}}]},
        )
        result = self.adapter.execute(
            "azure.policy.list_exemptions", {"scope": RG}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.Authorization/policyExemptions")
        assert kwargs["params"]["api-version"] == "2022-07-01-preview"
        assert result["policy_exemptions"][0]["exemption_category"] == "Waiver"

    @patch("adapter.requests.Session.request")
    def test_evaluation_and_summary(self, mock_request):
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.policy.trigger_evaluation", {"subscription_id": "sub-1"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert method == "POST"
        assert url.endswith(
            SUB + "/providers/Microsoft.PolicyInsights/policyStates/latest"
            "/triggerEvaluation"
        )
        assert result["status"] == "accepted"

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "results": {"nonCompliantResources": 4},
                        "policyAssignments": [
                            {
                                "policyAssignmentId": "pa",
                                "results": {"nonCompliantResources": 3},
                            }
                        ],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.policy.summarize_states",
            {"subscription_id": "sub-1", "resource_group": "rg-1"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            RG + "/providers/Microsoft.PolicyInsights/policyStates/latest/summarize"
        )
        assert result["summary"]["non_compliant_resources"] == 4
        assert result["summary"]["assignments"][0]["non_compliant_resources"] == 3

    @patch("adapter.requests.Session.request")
    def test_management_group_subscriptions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "sub-1",
                        "properties": {"displayName": "Prod", "state": "Active"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.management_groups.list_subscriptions", {"group_id": "mg1"}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            "/providers/Microsoft.Management/managementGroups/mg1/subscriptions"
        )
        assert result["subscriptions"][0]["subscription_id"] == "sub-1"


ID_PATH = RG + "/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id1"
ID_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "identity_name": "id1"}


class TestManagedIdentities:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_identity_crud(self, mock_request):
        ident = {
            "name": "id1",
            "properties": {"principalId": "p", "clientId": "c", "tenantId": "t"},
        }
        mock_request.return_value = MockResponse(200, {"value": [ident]})
        result = self.adapter.execute(
            "azure.managed_identities.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(
            SUB + "/providers/Microsoft.ManagedIdentity/userAssignedIdentities"
        )
        assert kwargs["params"]["api-version"] == "2023-01-31"
        assert result["identities"][0]["client_id"] == "c"

        mock_request.return_value = MockResponse(201, ident)
        result = self.adapter.execute(
            "azure.managed_identities.create",
            {**ID_ARGS, "location": "eastus", "tags": {"env": "dev"}},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(ID_PATH)
        assert kwargs["json"] == {"location": "eastus", "tags": {"env": "dev"}}
        assert result["identity"]["principal_id"] == "p"

        mock_request.return_value = MockResponse(200, ident)
        result = self.adapter.execute("azure.managed_identities.get", ID_ARGS, CREDS)
        assert result["identity"]["tenant_id"] == "t"

        mock_request.return_value = MockResponse(200)
        result = self.adapter.execute("azure.managed_identities.delete", ID_ARGS, CREDS)
        method, url, _ = _req(mock_request)
        assert method == "DELETE"
        assert result["status"] == "deleted"

    @patch("adapter.requests.Session.request")
    def test_federated_credentials(self, mock_request):
        fc = {
            "name": "gh",
            "properties": {
                "issuer": "https://token.actions.githubusercontent.com",
                "subject": "repo:o/r:ref:refs/heads/main",
                "audiences": ["api://AzureADTokenExchange"],
            },
        }
        mock_request.return_value = MockResponse(200, fc)
        result = self.adapter.execute(
            "azure.managed_identities.create_federated_credential",
            {
                **ID_ARGS,
                "credential_name": "gh",
                "issuer": "https://token.actions.githubusercontent.com",
                "subject": "repo:o/r:ref:refs/heads/main",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(ID_PATH + "/federatedIdentityCredentials/gh")
        assert kwargs["json"]["properties"]["audiences"] == [
            "api://AzureADTokenExchange"
        ]
        assert result["federated_credential"]["subject"].startswith("repo:")

        mock_request.return_value = MockResponse(200, {"value": [fc]})
        result = self.adapter.execute(
            "azure.managed_identities.list_federated_credentials", ID_ARGS, CREDS
        )
        assert result["federated_credentials"][0]["name"] == "gh"

        mock_request.return_value = MockResponse(200)
        result = self.adapter.execute(
            "azure.managed_identities.delete_federated_credential",
            {**ID_ARGS, "credential_name": "gh"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.managed_identities.create_federated_credential",
                {
                    **ID_ARGS,
                    "credential_name": "gh",
                    "issuer": "http://x",
                    "subject": "s",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Compute (create, run commands, galleries, placement) ---

VM1_PATH = RG + "/providers/Microsoft.Compute/virtualMachines/vm-1"
VM1_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "vm_name": "vm-1"}
NIC_ID = RG + "/providers/Microsoft.Network/networkInterfaces/nic-1"


class TestComputeCreateAndRunCommands:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_vm_with_ssh_key(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "name": "vm-1",
                "properties": {
                    "hardwareProfile": {"vmSize": "Standard_B2s"},
                    "provisioningState": "Creating",
                },
            },
        )
        result = self.adapter.execute(
            "azure.virtual_machines.create",
            {
                **VM1_ARGS,
                "location": "eastus",
                "vm_size": "Standard_B2s",
                "network_interface_id": NIC_ID,
                "image_publisher": "Canonical",
                "image_offer": "ubuntu-24_04-lts",
                "image_sku": "server",
                "admin_username": "azureuser",
                "ssh_public_key": "ssh-ed25519 AAAA",
                "zone": "1",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(VM1_PATH)
        props = kwargs["json"]["properties"]
        assert props["storageProfile"]["imageReference"]["version"] == "latest"
        linux = props["osProfile"]["linuxConfiguration"]
        assert linux["disablePasswordAuthentication"] is True
        assert linux["ssh"]["publicKeys"][0]["path"] == (
            "/home/azureuser/.ssh/authorized_keys"
        )
        assert props["networkProfile"]["networkInterfaces"][0]["id"] == NIC_ID
        assert kwargs["json"]["zones"] == ["1"]
        assert result["virtual_machine"]["vm_size"] == "Standard_B2s"

    @patch("adapter.requests.Session.request")
    def test_create_vm_requires_credential_and_image(self, mock_request):
        base = {
            **VM1_ARGS,
            "location": "eastus",
            "vm_size": "Standard_B2s",
            "network_interface_id": NIC_ID,
            "admin_username": "u",
        }
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.virtual_machines.create",
                {**base, "image_id": RG + "/providers/Microsoft.Compute/images/i"},
                CREDS,
            )
        assert "ssh_public_key" in exc.value.message
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.virtual_machines.create",
                {**base, "admin_password": "x"},
                CREDS,
            )
        assert "image" in exc.value.message
        mock_request.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_create_vm_scrubs_password(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"name": "vm-1", "properties": {"osProfile": {"adminPassword": "pw"}}},
        )
        result = self.adapter.execute(
            "azure.virtual_machines.create",
            {
                **VM1_ARGS,
                "location": "eastus",
                "vm_size": "Standard_B2s",
                "network_interface_id": NIC_ID,
                "image_id": RG + "/providers/Microsoft.Compute/images/i",
                "admin_username": "u",
                "admin_password": "pw",
            },
            CREDS,
        )
        _, _, kwargs = _req(mock_request)
        assert kwargs["json"]["properties"]["osProfile"]["adminPassword"] == "pw"
        assert "pw" not in json.dumps(result)

    @patch("adapter.requests.Session.request")
    def test_vm_actions(self, mock_request):
        mock_request.return_value = MockResponse(202)
        for cid, action in (
            ("azure.virtual_machines.generalize", "generalize"),
            ("azure.virtual_machines.reapply", "reapply"),
        ):
            result = self.adapter.execute(cid, VM1_ARGS, CREDS)
            method, url, _ = _req(mock_request)
            assert method == "POST"
            assert url.endswith(f"{VM1_PATH}/{action}")
            assert result["status"] == "accepted"
        self.adapter.execute(
            "azure.virtual_machines.reimage", {**VM1_ARGS, "temp_disk": True}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(VM1_PATH + "/reimage")
        assert kwargs["json"] == {"tempDisk": True}

    @patch("adapter.requests.Session.request")
    def test_run_commands(self, mock_request):
        rc = {
            "name": "diag",
            "properties": {
                "instanceView": {
                    "executionState": "Succeeded",
                    "exitCode": 0,
                    "output": "hello",
                }
            },
        }
        mock_request.return_value = MockResponse(201, rc)
        result = self.adapter.execute(
            "azure.virtual_machines.create_run_command",
            {
                **VM1_ARGS,
                "command_name": "diag",
                "location": "eastus",
                "script": "echo hello",
                "parameters": {"A": 1},
                "timeout_in_seconds": 60,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(VM1_PATH + "/runCommands/diag")
        props = kwargs["json"]["properties"]
        assert props["source"] == {"script": "echo hello"}
        assert props["parameters"] == [{"name": "A", "value": "1"}]
        assert props["timeoutInSeconds"] == 60

        mock_request.return_value = MockResponse(200, rc)
        result = self.adapter.execute(
            "azure.virtual_machines.get_run_command",
            {**VM1_ARGS, "command_name": "diag"},
            CREDS,
        )
        _, _, kwargs = _req(mock_request)
        assert kwargs["params"]["$expand"] == "instanceView"
        assert result["run_command"]["output"] == "hello"
        assert result["run_command"]["exit_code"] == 0

        mock_request.return_value = MockResponse(200, {"value": [rc]})
        result = self.adapter.execute(
            "azure.virtual_machines.list_run_commands", VM1_ARGS, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(VM1_PATH + "/runCommands")
        assert result["run_commands"][0]["execution_state"] == "Succeeded"

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.virtual_machines.delete_run_command",
            {**VM1_ARGS, "command_name": "diag"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.virtual_machines.create_run_command",
                {
                    **VM1_ARGS,
                    "command_name": "diag",
                    "location": "eastus",
                    "script": "x",
                    "command_id": "RunShellScript",
                },
                CREDS,
            )


class TestComputeScaleSetsDisksGalleries:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_scale_set_instance_actions(self, mock_request):
        mock_request.return_value = MockResponse(202)
        args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "scale_set_name": "ss1",
            "instance_ids": [0, "1"],
        }
        path = RG + "/providers/Microsoft.Compute/virtualMachineScaleSets/ss1"
        for cid, action in (
            ("azure.vm_scale_sets.reimage", "reimage"),
            ("azure.vm_scale_sets.delete_instances", "delete"),
            ("azure.vm_scale_sets.upgrade_instances", "manualupgrade"),
        ):
            self.adapter.execute(cid, args, CREDS)
            method, url, kwargs = _req(mock_request)
            assert method == "POST"
            assert url.endswith(f"{path}/{action}")
            assert kwargs["json"] == {"instanceIds": ["0", "1"]}
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.vm_scale_sets.delete_instances",
                {**args, "instance_ids": []},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_create_disk(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "d1", "properties": {"diskSizeGB": 64}}
        )
        result = self.adapter.execute(
            "azure.disks.create",
            {
                "subscription_id": "sub-1",
                "resource_group": "rg-1",
                "disk_name": "d1",
                "location": "eastus",
                "disk_size_gb": 64,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(RG + "/providers/Microsoft.Compute/disks/d1")
        assert kwargs["json"]["properties"]["creationData"] == {"createOption": "Empty"}
        assert kwargs["json"]["sku"] == {"name": "StandardSSD_LRS"}
        assert result["disk"]["disk_size_gb"] == 64

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.disks.create",
                {
                    "subscription_id": "sub-1",
                    "resource_group": "rg-1",
                    "disk_name": "d1",
                    "location": "eastus",
                },
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_galleries(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {"name": "g1", "properties": {"identifier": {"uniqueName": "u"}}}
                ]
            },
        )
        result = self.adapter.execute(
            "azure.galleries.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Compute/galleries")
        assert kwargs["params"]["api-version"] == "2023-07-03"
        assert result["galleries"][0]["unique_name"] == "u"

        g_args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "gallery_name": "g1",
        }
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "img", "properties": {"osType": "Linux"}}]},
        )
        result = self.adapter.execute("azure.galleries.list_images", g_args, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.Compute/galleries/g1/images")
        assert result["images"][0]["os_type"] == "Linux"

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "1.0.0",
                        "properties": {
                            "publishingProfile": {
                                "targetRegions": [{"name": "East US"}]
                            }
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.galleries.list_image_versions",
            {**g_args, "image_name": "img"},
            CREDS,
        )
        _, url, _ = _req(mock_request)
        assert url.endswith("/galleries/g1/images/img/versions")
        assert result["versions"][0]["target_regions"] == ["East US"]

    @patch("adapter.requests.Session.request")
    def test_placement_and_keys(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "x",
                        "properties": {
                            "hosts": [{"id": "/h1"}],
                            "virtualMachines": [{"id": "/vm1"}],
                            "publicKey": "ssh-rsa AAA",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.dedicated_host_groups.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SUB + "/providers/Microsoft.Compute/hostGroups"
        )
        assert result["host_groups"][0]["host_ids"] == ["/h1"]

        result = self.adapter.execute(
            "azure.proximity_placement_groups.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SUB + "/providers/Microsoft.Compute/proximityPlacementGroups"
        )
        assert result["proximity_placement_groups"][0]["virtual_machine_ids"] == [
            "/vm1"
        ]

        result = self.adapter.execute(
            "azure.ssh_public_keys.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SUB + "/providers/Microsoft.Compute/sshPublicKeys"
        )
        assert result["ssh_public_keys"][0]["public_key"] == "ssh-rsa AAA"


# --- Network (writes, gateways, private DNS) ---

NET = RG + "/providers/Microsoft.Network"
RG_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1"}


class TestNetworkWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_vnet_checks_absence(self, mock_request):
        created = {
            "name": "v1",
            "properties": {"addressSpace": {"addressPrefixes": ["10.0.0.0/16"]}},
        }
        mock_request.side_effect = [MockResponse(404), MockResponse(201, created)]
        result = self.adapter.execute(
            "azure.virtual_networks.create",
            {
                **RG_ARGS,
                "vnet_name": "v1",
                "location": "eastus",
                "address_prefixes": ["10.0.0.0/16"],
            },
            CREDS,
        )
        get_call, put_call = mock_request.call_args_list
        assert get_call[0][0] == "GET"
        assert put_call[0][0] == "PUT"
        assert put_call[0][1].endswith(NET + "/virtualNetworks/v1")
        assert put_call[1]["json"]["properties"]["addressSpace"] == {
            "addressPrefixes": ["10.0.0.0/16"]
        }
        assert result["virtual_network"]["address_prefixes"] == ["10.0.0.0/16"]

        mock_request.side_effect = [MockResponse(200, created)]
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.virtual_networks.create",
                {
                    **RG_ARGS,
                    "vnet_name": "v1",
                    "location": "eastus",
                    "address_prefixes": ["10.0.0.0/16"],
                },
                CREDS,
            )
        assert "already exists" in exc.value.message

    @patch("adapter.requests.Session.request")
    def test_subnets(self, mock_request):
        subnet = {
            "name": "s1",
            "properties": {
                "addressPrefix": "10.0.1.0/24",
                "serviceEndpoints": [{"service": "Microsoft.Storage"}],
                "delegations": [{"properties": {"serviceName": "Microsoft.Web/x"}}],
            },
        }
        mock_request.return_value = MockResponse(200, subnet)
        args = {**RG_ARGS, "vnet_name": "v1", "subnet_name": "s1"}
        result = self.adapter.execute(
            "azure.subnets.create",
            {
                **args,
                "address_prefix": "10.0.1.0/24",
                "network_security_group_id": NET + "/networkSecurityGroups/n1",
                "service_endpoints": ["Microsoft.Storage"],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(NET + "/virtualNetworks/v1/subnets/s1")
        props = kwargs["json"]["properties"]
        assert props["networkSecurityGroup"] == {
            "id": NET + "/networkSecurityGroups/n1"
        }
        assert props["serviceEndpoints"] == [{"service": "Microsoft.Storage"}]
        assert result["subnet"]["address_prefix"] == "10.0.1.0/24"

        result = self.adapter.execute("azure.subnets.get", args, CREDS)
        assert result["subnet"]["service_endpoints"] == ["Microsoft.Storage"]
        assert result["subnet"]["delegations"] == ["Microsoft.Web/x"]

        mock_request.return_value = MockResponse(202)
        self.adapter.execute("azure.subnets.delete", args, CREDS)
        assert _req(mock_request)[0] == "DELETE"
        self.adapter.execute("azure.virtual_networks.delete", args, CREDS)
        assert _req(mock_request)[1].endswith(NET + "/virtualNetworks/v1")

    @patch("adapter.requests.Session.request")
    def test_subnet_update_keeps_existing_settings(self, mock_request):
        nsg = {"id": NET + "/networkSecurityGroups/n1"}
        existing = {
            "name": "s1",
            "properties": {
                "addressPrefixes": ["10.0.1.0/24"],
                "networkSecurityGroup": nsg,
                "routeTable": {"id": NET + "/routeTables/r1"},
            },
        }
        mock_request.side_effect = [
            MockResponse(200, existing),
            MockResponse(200, existing),
        ]
        self.adapter.execute(
            "azure.subnets.create",
            {
                **RG_ARGS,
                "vnet_name": "v1",
                "subnet_name": "s1",
                "address_prefix": "10.0.1.0/24",
                "service_endpoints": ["Microsoft.Storage"],
            },
            CREDS,
        )
        get_call, put_call = mock_request.call_args_list
        assert get_call[0][0] == "GET"
        assert put_call[0][0] == "PUT"
        props = put_call[1]["json"]["properties"]
        assert props["networkSecurityGroup"] == nsg
        assert props["routeTable"] == {"id": NET + "/routeTables/r1"}
        assert props["serviceEndpoints"] == [{"service": "Microsoft.Storage"}]
        assert props["addressPrefix"] == "10.0.1.0/24"
        assert "addressPrefixes" not in props

    @patch("adapter.requests.Session.request")
    def test_subnet_create_when_absent(self, mock_request):
        mock_request.side_effect = [
            MockResponse(404),
            MockResponse(201, {"name": "s2", "properties": {}}),
        ]
        self.adapter.execute(
            "azure.subnets.create",
            {
                **RG_ARGS,
                "vnet_name": "v1",
                "subnet_name": "s2",
                "address_prefix": "10.0.2.0/24",
            },
            CREDS,
        )
        put_call = mock_request.call_args_list[1]
        assert put_call[1]["json"] == {"properties": {"addressPrefix": "10.0.2.0/24"}}

    @patch("adapter.requests.Session.request")
    def test_peerings(self, mock_request):
        remote = "/subscriptions/sub-2/resourceGroups/r/providers/Microsoft.Network/virtualNetworks/v2"
        peering = {
            "name": "p1",
            "properties": {
                "remoteVirtualNetwork": {"id": remote},
                "peeringState": "Initiated",
            },
        }
        mock_request.return_value = MockResponse(200, peering)
        result = self.adapter.execute(
            "azure.virtual_networks.create_peering",
            {
                **RG_ARGS,
                "vnet_name": "v1",
                "peering_name": "p1",
                "remote_vnet_id": remote,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert url.endswith(NET + "/virtualNetworks/v1/virtualNetworkPeerings/p1")
        assert kwargs["json"]["properties"]["allowVirtualNetworkAccess"] is True
        assert kwargs["json"]["properties"]["useRemoteGateways"] is False
        assert result["peering"]["peering_state"] == "Initiated"

        mock_request.return_value = MockResponse(200, {"value": [peering]})
        result = self.adapter.execute(
            "azure.virtual_networks.list_peerings",
            {**RG_ARGS, "vnet_name": "v1"},
            CREDS,
        )
        assert result["peerings"][0]["remote_virtual_network_id"] == remote

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.virtual_networks.delete_peering",
            {**RG_ARGS, "vnet_name": "v1", "peering_name": "p1"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_public_ip_and_nic(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"name": "ip1", "sku": {"name": "Standard"}, "properties": {}}
        )
        result = self.adapter.execute(
            "azure.public_ips.create",
            {**RG_ARGS, "ip_name": "ip1", "location": "eastus", "dns_label": "app"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(NET + "/publicIPAddresses/ip1")
        assert kwargs["json"]["sku"] == {"name": "Standard", "tier": "Regional"}
        assert kwargs["json"]["properties"]["dnsSettings"] == {"domainNameLabel": "app"}
        assert result["public_ip"]["sku"] == "Standard"

        nic = {
            "name": "nic1",
            "properties": {
                "ipConfigurations": [
                    {
                        "properties": {
                            "privateIPAddress": "10.0.1.5",
                            "subnet": {"id": "/s"},
                        }
                    }
                ]
            },
        }
        mock_request.return_value = MockResponse(200, nic)
        result = self.adapter.execute(
            "azure.network_interfaces.create",
            {
                **RG_ARGS,
                "nic_name": "nic1",
                "location": "eastus",
                "subnet_id": NET + "/virtualNetworks/v1/subnets/s1",
                "private_ip_address": "10.0.1.5",
                "public_ip_id": NET + "/publicIPAddresses/ip1",
            },
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(NET + "/networkInterfaces/nic1")
        ip = kwargs["json"]["properties"]["ipConfigurations"][0]["properties"]
        assert ip["privateIPAllocationMethod"] == "Static"
        assert ip["publicIPAddress"] == {"id": NET + "/publicIPAddresses/ip1"}
        assert result["network_interface"]["private_ip_addresses"] == ["10.0.1.5"]

        result = self.adapter.execute(
            "azure.network_interfaces.get", {**RG_ARGS, "nic_name": "nic1"}, CREDS
        )
        assert result["network_interface"]["subnet_ids"] == ["/s"]

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.network_interfaces.create",
                {
                    **RG_ARGS,
                    "nic_name": "nic1",
                    "location": "eastus",
                    "subnet_id": NET + "/virtualNetworks/v1/subnets/s1",
                    "private_ip_address": "not-an-ip",
                },
                CREDS,
            )

        mock_request.return_value = MockResponse(202)
        for cid, args, suffix in (
            ("azure.public_ips.delete", {"ip_name": "ip1"}, "/publicIPAddresses/ip1"),
            (
                "azure.network_interfaces.delete",
                {"nic_name": "nic1"},
                "/networkInterfaces/nic1",
            ),
            (
                "azure.network_security_groups.delete",
                {"nsg_name": "n1"},
                "/networkSecurityGroups/n1",
            ),
            (
                "azure.route_tables.delete",
                {"route_table_name": "rt1"},
                "/routeTables/rt1",
            ),
        ):
            self.adapter.execute(cid, {**RG_ARGS, **args}, CREDS)
            method, url, _ = _req(mock_request)
            assert method == "DELETE"
            assert url.endswith(NET + suffix)

    @patch("adapter.requests.Session.request")
    def test_nsg_and_route_table_create(self, mock_request):
        mock_request.side_effect = [
            MockResponse(404),
            MockResponse(201, {"name": "n1", "location": "eastus"}),
        ]
        result = self.adapter.execute(
            "azure.network_security_groups.create",
            {**RG_ARGS, "nsg_name": "n1", "location": "eastus"},
            CREDS,
        )
        assert mock_request.call_args_list[1][1]["json"] == {"location": "eastus"}
        assert result["network_security_group"]["name"] == "n1"

        mock_request.side_effect = [
            MockResponse(404),
            MockResponse(201, {"name": "rt1"}),
        ]
        self.adapter.execute(
            "azure.route_tables.create",
            {
                **RG_ARGS,
                "route_table_name": "rt1",
                "location": "eastus",
                "disable_bgp_route_propagation": True,
            },
            CREDS,
        )
        body = mock_request.call_args_list[-1][1]["json"]
        assert body["properties"] == {"disableBgpRoutePropagation": True}

        mock_request.side_effect = None
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "default",
                "properties": {
                    "addressPrefix": "0.0.0.0/0",
                    "nextHopType": "VirtualAppliance",
                    "nextHopIpAddress": "10.0.0.4",
                },
            },
        )
        result = self.adapter.execute(
            "azure.route_tables.create_route",
            {
                **RG_ARGS,
                "route_table_name": "rt1",
                "route_name": "default",
                "address_prefix": "0.0.0.0/0",
                "next_hop_type": "VirtualAppliance",
                "next_hop_ip_address": "10.0.0.4",
            },
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(NET + "/routeTables/rt1/routes/default")
        assert kwargs["json"]["properties"]["nextHopIpAddress"] == "10.0.0.4"
        assert result["route"]["next_hop_type"] == "VirtualAppliance"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.route_tables.create_route",
                {
                    **RG_ARGS,
                    "route_table_name": "rt1",
                    "route_name": "default",
                    "address_prefix": "0.0.0.0/0",
                    "next_hop_type": "VirtualAppliance",
                },
                CREDS,
            )

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.route_tables.delete_route",
            {**RG_ARGS, "route_table_name": "rt1", "route_name": "default"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"


class TestNetworkGatewaysAndInventory:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_load_balancer_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "lb1",
                "sku": {"name": "Standard"},
                "properties": {
                    "frontendIPConfigurations": [
                        {"name": "fe", "properties": {"privateIPAddress": "10.0.0.9"}}
                    ],
                    "backendAddressPools": [
                        {
                            "name": "be",
                            "properties": {"backendIPConfigurations": [{}, {}]},
                        }
                    ],
                    "loadBalancingRules": [
                        {
                            "name": "r",
                            "properties": {"frontendPort": 80, "backendPort": 8080},
                        }
                    ],
                    "probes": [{"name": "p", "properties": {"port": 8080}}],
                },
            },
        )
        result = self.adapter.execute(
            "azure.load_balancers.get", {**RG_ARGS, "lb_name": "lb1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(NET + "/loadBalancers/lb1")
        lb = result["load_balancer"]
        assert lb["frontend_ip_configurations"][0]["private_ip_address"] == "10.0.0.9"
        assert lb["backend_pools"][0]["member_count"] == 2
        assert lb["rules"][0]["backend_port"] == 8080
        assert lb["probes"][0]["port"] == 8080

    @patch("adapter.requests.Session.request")
    def test_app_gateways(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "agw",
                        "properties": {
                            "sku": {"name": "WAF_v2", "capacity": 2},
                            "operationalState": "Running",
                            "httpListeners": [{"name": "l1"}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.application_gateways.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SUB + "/providers/Microsoft.Network/applicationGateways"
        )
        assert result["application_gateways"][0]["operational_state"] == "Running"
        assert result["application_gateways"][0]["listeners"] == ["l1"]

        mock_request.return_value = MockResponse(202)
        for cid, action in (
            ("azure.application_gateways.start", "start"),
            ("azure.application_gateways.stop", "stop"),
        ):
            result = self.adapter.execute(
                cid, {**RG_ARGS, "gateway_name": "agw"}, CREDS
            )
            method, url, _ = _req(mock_request)
            assert method == "POST"
            assert url.endswith(NET + f"/applicationGateways/agw/{action}")
            assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_inventory_lists(self, mock_request):
        item = {
            "name": "x",
            "sku": {"name": "Standard"},
            "properties": {
                "subnet": {"id": "/s"},
                "privateLinkServiceConnections": [
                    {
                        "name": "c",
                        "properties": {
                            "privateLinkServiceId": "/target",
                            "groupIds": ["blob"],
                            "privateLinkServiceConnectionState": {"status": "Approved"},
                        },
                    }
                ],
                "ipConfigurations": [{"properties": {"privateIPAddress": "10.0.0.4"}}],
                "publicIpAddresses": [{"id": "/pip"}],
                "dnsName": "bst.bastion.azure.com",
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [item]})
        cases = (
            ("azure.private_endpoints.list", "privateEndpoints", "private_endpoints"),
            ("azure.firewalls.list", "azureFirewalls", "firewalls"),
            ("azure.nat_gateways.list", "natGateways", "nat_gateways"),
            ("azure.bastion_hosts.list", "bastionHosts", "bastion_hosts"),
            ("azure.network_watchers.list", "networkWatchers", "network_watchers"),
        )
        results = {}
        for cid, segment, key in cases:
            result = self.adapter.execute(cid, {"subscription_id": "sub-1"}, CREDS)
            assert _req(mock_request)[1].endswith(
                SUB + f"/providers/Microsoft.Network/{segment}"
            )
            results[key] = result[key][0]
        conn = results["private_endpoints"]["connections"][0]
        assert conn == {
            "name": "c",
            "target_id": "/target",
            "group_ids": ["blob"],
            "status": "Approved",
        }
        assert results["firewalls"]["private_ip_addresses"] == ["10.0.0.4"]
        assert results["nat_gateways"]["public_ip_ids"] == ["/pip"]
        assert results["bastion_hosts"]["dns_name"] == "bst.bastion.azure.com"


class TestDnsZonesAndPrivateDns:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_public_zone_lifecycle(self, mock_request):
        zone = {
            "name": "example.com",
            "properties": {"nameServers": ["ns1-01.azure-dns.com."]},
        }
        mock_request.return_value = MockResponse(201, zone)
        args = {**RG_ARGS, "zone_name": "example.com"}
        result = self.adapter.execute("azure.dns.create_zone", args, CREDS)
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(NET + "/dnsZones/example.com")
        assert kwargs["headers"]["If-None-Match"] == "*"
        assert kwargs["json"]["location"] == "global"
        assert kwargs["params"]["api-version"] == "2018-05-01"
        assert result["dns_zone"]["name_servers"] == ["ns1-01.azure-dns.com."]

        mock_request.return_value = MockResponse(200, zone)
        result = self.adapter.execute("azure.dns.get_zone", args, CREDS)
        assert result["dns_zone"]["name"] == "example.com"

        mock_request.return_value = MockResponse(202)
        self.adapter.execute("azure.dns.delete_zone", args, CREDS)
        assert _req(mock_request)[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_private_record_sets(self, mock_request):
        rs = {
            "name": "db",
            "type": "Microsoft.Network/privateDnsZones/A",
            "properties": {
                "ttl": 300,
                "fqdn": "db.corp.internal.",
                "aRecords": [{"ipv4Address": "10.0.0.5"}],
            },
        }
        args = {**RG_ARGS, "zone_name": "corp.internal"}
        mock_request.return_value = MockResponse(200, {"value": [rs]})
        result = self.adapter.execute("azure.private_dns.list_record_sets", args, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith(NET + "/privateDnsZones/corp.internal/ALL")
        assert kwargs["params"]["api-version"] == "2024-06-01"
        assert result["record_sets"][0] == {
            "id": None,
            "name": "db",
            "type": "A",
            "fqdn": "db.corp.internal.",
            "ttl": 300,
            "values": ["10.0.0.5"],
        }

        mock_request.return_value = MockResponse(200, rs)
        result = self.adapter.execute(
            "azure.private_dns.upsert_record_set",
            {
                **args,
                "record_type": "A",
                "record_name": "db",
                "values": ["10.0.0.5"],
                "ttl": 300,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith("/privateDnsZones/corp.internal/A/db")
        assert kwargs["json"]["properties"] == {
            "aRecords": [{"ipv4Address": "10.0.0.5"}],
            "ttl": 300,
        }
        assert result["record_set"]["values"] == ["10.0.0.5"]

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.private_dns.delete_record_set",
            {**args, "record_type": "A", "record_name": "db"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.private_dns.delete_record_set",
                {**args, "record_type": "SOA", "record_name": "@"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_private_zone_and_links(self, mock_request):
        args = {**RG_ARGS, "zone_name": "corp.internal"}
        mock_request.return_value = MockResponse(201, {"name": "corp.internal"})
        result = self.adapter.execute("azure.private_dns.create_zone", args, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith(NET + "/privateDnsZones/corp.internal")
        assert kwargs["headers"]["If-None-Match"] == "*"
        assert result["private_dns_zone"]["name"] == "corp.internal"

        vnet = NET + "/virtualNetworks/v1"
        link = {
            "name": "l1",
            "properties": {
                "virtualNetwork": {"id": vnet},
                "registrationEnabled": True,
                "virtualNetworkLinkState": "Completed",
            },
        }
        mock_request.return_value = MockResponse(200, link)
        result = self.adapter.execute(
            "azure.private_dns.create_virtual_network_link",
            {
                **args,
                "link_name": "l1",
                "virtual_network_id": vnet,
                "registration_enabled": True,
            },
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith("/privateDnsZones/corp.internal/virtualNetworkLinks/l1")
        assert kwargs["json"]["properties"]["registrationEnabled"] is True
        assert result["virtual_network_link"]["link_state"] == "Completed"

        mock_request.return_value = MockResponse(200, {"value": [link]})
        result = self.adapter.execute(
            "azure.private_dns.list_virtual_network_links", args, CREDS
        )
        assert result["virtual_network_links"][0]["virtual_network_id"] == vnet

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.private_dns.delete_virtual_network_link",
            {**args, "link_name": "l1"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"
        self.adapter.execute("azure.private_dns.delete_zone", args, CREDS)
        assert _req(mock_request)[1].endswith(NET + "/privateDnsZones/corp.internal")


# --- Storage (account update, shares, queues, tables, policies) ---

SA1_PATH = RG + "/providers/Microsoft.Storage/storageAccounts/sa1"
SA1_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "account_name": "sa1"}


class TestStorageWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_update_account(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "sa1", "properties": {"minimumTlsVersion": "TLS1_2"}}
        )
        result = self.adapter.execute(
            "azure.storage_accounts.update",
            {
                **SA1_ARGS,
                "minimum_tls_version": "TLS1_2",
                "allow_shared_key_access": False,
                "sku": "Standard_ZRS",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PATCH"
        assert url.endswith(SA1_PATH)
        assert kwargs["json"] == {
            "properties": {
                "allowSharedKeyAccess": False,
                "minimumTlsVersion": "TLS1_2",
            },
            "sku": {"name": "Standard_ZRS"},
        }
        assert result["storage_account"]["minimum_tls_version"] == "TLS1_2"

        with pytest.raises(ExecutionError):
            self.adapter.execute("azure.storage_accounts.update", SA1_ARGS, CREDS)
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.storage_accounts.update",
                {**SA1_ARGS, "access_tier": "Archive"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_shares_queues_tables(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "s1", "properties": {"shareQuota": 100}}
        )
        result = self.adapter.execute(
            "azure.storage.create_file_share",
            {**SA1_ARGS, "share_name": "s1", "quota_gb": 100, "protocol": "SMB"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(SA1_PATH + "/fileServices/default/shares/s1")
        assert kwargs["json"] == {
            "properties": {"shareQuota": 100, "enabledProtocols": "SMB"}
        }
        assert result["file_share"]["quota_gb"] == 100

        mock_request.return_value = MockResponse(200, {"name": "q1"})
        result = self.adapter.execute(
            "azure.storage.create_queue", {**SA1_ARGS, "queue_name": "q1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SA1_PATH + "/queueServices/default/queues/q1"
        )
        assert result["queue"]["name"] == "q1"

        mock_request.return_value = MockResponse(
            200, {"name": "t1", "properties": {"tableName": "Orders"}}
        )
        result = self.adapter.execute(
            "azure.storage.create_table", {**SA1_ARGS, "table_name": "Orders"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SA1_PATH + "/tableServices/default/tables/Orders"
        )
        assert result["table"]["table_name"] == "Orders"
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.storage.create_table", {**SA1_ARGS, "table_name": "a-b"}, CREDS
            )

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.storage.delete_file_share",
            {**SA1_ARGS, "share_name": "s1", "include_snapshots": True},
            CREDS,
        )
        method, _, kwargs = _req(mock_request)
        assert method == "DELETE"
        assert kwargs["params"]["$include"] == "snapshots"
        self.adapter.execute(
            "azure.storage.delete_queue", {**SA1_ARGS, "queue_name": "q1"}, CREDS
        )
        assert _req(mock_request)[1].endswith("/queues/q1")
        self.adapter.execute(
            "azure.storage.delete_table", {**SA1_ARGS, "table_name": "Orders"}, CREDS
        )
        assert _req(mock_request)[1].endswith("/tables/Orders")

    @patch("adapter.requests.Session.request")
    def test_blob_service_properties(self, mock_request):
        current = {
            "id": SA1_PATH + "/blobServices/default",
            "properties": {
                "cors": {"corsRules": [{}]},
                "deleteRetentionPolicy": {"enabled": False},
            },
        }
        updated = {
            "properties": {
                "cors": {"corsRules": [{}]},
                "deleteRetentionPolicy": {"enabled": True, "days": 14},
                "isVersioningEnabled": True,
            }
        }
        mock_request.side_effect = [
            MockResponse(200, current),
            MockResponse(200, updated),
        ]
        result = self.adapter.execute(
            "azure.storage.update_blob_service_properties",
            {**SA1_ARGS, "blob_soft_delete_days": 14, "versioning_enabled": True},
            CREDS,
        )
        put = mock_request.call_args_list[1]
        assert put[0][0] == "PUT"
        assert put[0][1].endswith(SA1_PATH + "/blobServices/default")
        assert put[1]["json"]["properties"]["cors"] == {"corsRules": [{}]}
        assert put[1]["json"]["properties"]["deleteRetentionPolicy"] == {
            "enabled": True,
            "days": 14,
        }
        assert result["blob_service"]["blob_soft_delete_days"] == 14
        assert result["blob_service"]["versioning_enabled"] is True

        mock_request.side_effect = None
        mock_request.return_value = MockResponse(200, current)
        result = self.adapter.execute(
            "azure.storage.get_blob_service_properties", SA1_ARGS, CREDS
        )
        assert result["blob_service"]["cors_rules"] == 1
        assert result["blob_service"]["blob_soft_delete_enabled"] is False

    @patch("adapter.requests.Session.request")
    def test_lifecycle_policy(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "policy": {
                        "rules": [
                            {
                                "name": "archive",
                                "enabled": True,
                                "type": "Lifecycle",
                                "definition": {
                                    "filters": {"blobTypes": ["blockBlob"]},
                                    "actions": {"baseBlob": {}},
                                },
                            }
                        ]
                    }
                }
            },
        )
        result = self.adapter.execute(
            "azure.storage.get_lifecycle_policy", SA1_ARGS, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SA1_PATH + "/managementPolicies/default")
        assert kwargs["params"]["api-version"] == "2023-05-01"
        rule = result["lifecycle_policy"]["rules"][0]
        assert rule["name"] == "archive"
        assert rule["filters"] == {"blobTypes": ["blockBlob"]}

        mock_request.return_value = MockResponse(200)
        self.adapter.execute("azure.storage.delete_lifecycle_policy", SA1_ARGS, CREDS)
        assert _req(mock_request)[0] == "DELETE"


# --- Key Vault (vault management, keys, crypto, certificates) ---

KV = "https://kv1.vault.azure.net"
KV_PATH = RG + "/providers/Microsoft.KeyVault/vaults/kv1"
KV_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "vault_name": "kv1"}


class TestKeyVaultVaultManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_vault(self, mock_request):
        vault = {
            "name": "kv1",
            "properties": {
                "vaultUri": KV + "/",
                "enableRbacAuthorization": True,
                "sku": {"name": "standard"},
            },
        }
        mock_request.side_effect = [MockResponse(404), MockResponse(200, vault)]
        result = self.adapter.execute(
            "azure.key_vault.create_vault",
            {**KV_ARGS, "location": "eastus", "tenant_id": "t1"},
            CREDS,
        )
        put = mock_request.call_args_list[1]
        assert put[0][0] == "PUT"
        assert put[0][1].endswith(KV_PATH)
        props = put[1]["json"]["properties"]
        assert props["tenantId"] == "t1"
        assert props["sku"] == {"family": "A", "name": "standard"}
        assert props["enableRbacAuthorization"] is True
        assert props["softDeleteRetentionInDays"] == 90
        assert result["key_vault"]["vault_uri"] == KV + "/"

        mock_request.side_effect = [MockResponse(200, vault)]
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.key_vault.create_vault",
                {**KV_ARGS, "location": "eastus", "tenant_id": "t1"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_update_delete_purge(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "kv1", "properties": {"publicNetworkAccess": "Disabled"}}
        )
        result = self.adapter.execute(
            "azure.key_vault.update_vault",
            {**KV_ARGS, "public_network_access": "Disabled", "purge_protection": True},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PATCH"
        assert kwargs["json"] == {
            "properties": {
                "enablePurgeProtection": True,
                "publicNetworkAccess": "Disabled",
            }
        }
        assert result["key_vault"]["public_network_access"] == "Disabled"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute("azure.key_vault.delete_vault", KV_ARGS, CREDS)
        assert _req(mock_request)[0] == "DELETE"

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.key_vault.purge_deleted_vault",
            {"subscription_id": "sub-1", "location": "eastus", "vault_name": "kv1"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert method == "POST"
        assert url.endswith(
            SUB
            + "/providers/Microsoft.KeyVault/locations/eastus/deletedVaults/kv1/purge"
        )

    @patch("adapter.requests.Session.request")
    def test_access_policy(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "accessPolicies": [
                        {"objectId": "o1", "permissions": {"secrets": ["get"]}}
                    ]
                }
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.update_access_policy",
            {
                **KV_ARGS,
                "operation": "add",
                "tenant_id": "t1",
                "object_id": "o1",
                "secrets_permissions": ["get", "list"],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(KV_PATH + "/accessPolicies/add")
        policy = kwargs["json"]["properties"]["accessPolicies"][0]
        assert policy["permissions"] == {
            "keys": [],
            "secrets": ["get", "list"],
            "certificates": [],
        }
        assert result["access_policies"][0]["object_id"] == "o1"

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.key_vault.update_access_policy",
                {
                    **KV_ARGS,
                    "operation": "add",
                    "tenant_id": "t1",
                    "object_id": "o1",
                    "secrets_permissions": ["steal"],
                },
                CREDS,
            )
        assert "steal" in exc.value.message


class TestKeyVaultKeys:
    def setup_method(self):
        self.adapter = _make_adapter()

    KEY = {
        "key": {
            "kid": KV + "/keys/k1/v2",
            "kty": "RSA",
            "n": "abc",
            "e": "AQAB",
            "d": "PRIVATE",
            "key_ops": ["sign"],
        },
        "attributes": {"enabled": True},
    }

    @patch("adapter.requests.Session.request")
    def test_create_rotate_update_delete(self, mock_request):
        mock_request.return_value = MockResponse(200, self.KEY)
        result = self.adapter.execute(
            "azure.key_vault.create_key",
            {
                "vault_uri": KV,
                "key_name": "k1",
                "key_size": 3072,
                "key_ops": ["sign", "verify"],
                "enabled": True,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST"
        assert url == KV + "/keys/k1/create"
        assert kwargs["params"]["api-version"] == "7.4"
        assert kwargs["json"] == {
            "kty": "RSA",
            "key_ops": ["sign", "verify"],
            "attributes": {"enabled": True},
            "key_size": 3072,
        }
        assert "PRIVATE" not in json.dumps(result)
        assert result["key"]["public_key"] == {"n": "abc", "e": "AQAB"}

        self.adapter.execute(
            "azure.key_vault.rotate_key", {"vault_uri": KV, "key_name": "k1"}, CREDS
        )
        assert _req(mock_request)[1] == KV + "/keys/k1/rotate"

        self.adapter.execute(
            "azure.key_vault.update_key",
            {"vault_uri": KV, "key_name": "k1", "version": "v2", "enabled": False},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PATCH"
        assert url == KV + "/keys/k1/v2"
        assert kwargs["json"] == {"attributes": {"enabled": False}}

        mock_request.return_value = MockResponse(
            200, {**self.KEY, "recoveryId": KV + "/deletedkeys/k1"}
        )
        result = self.adapter.execute(
            "azure.key_vault.delete_key", {"vault_uri": KV, "key_name": "k1"}, CREDS
        )
        assert _req(mock_request)[0] == "DELETE"
        assert result["deleted_key"]["recovery_id"] == KV + "/deletedkeys/k1"
        assert "PRIVATE" not in json.dumps(result)

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.key_vault.create_key",
                {"vault_uri": KV, "key_name": "k1", "key_type": "oct"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_versions_and_deleted(self, mock_request):
        mock_request.return_value = MockResponse(200, {"value": [self.KEY]})
        result = self.adapter.execute(
            "azure.key_vault.list_key_versions",
            {"vault_uri": KV, "key_name": "k1", "maxresults": 5},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url == KV + "/keys/k1/versions"
        assert kwargs["params"]["maxresults"] == 5
        assert result["versions"][0]["kid"] == KV + "/keys/k1/v2"

        result = self.adapter.execute(
            "azure.key_vault.list_deleted_keys", {"vault_uri": KV}, CREDS
        )
        assert _req(mock_request)[1] == KV + "/deletedkeys"
        assert len(result["deleted_keys"]) == 1

        mock_request.return_value = MockResponse(200, self.KEY)
        self.adapter.execute(
            "azure.key_vault.recover_deleted_key",
            {"vault_uri": KV, "key_name": "k1"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert (method, url) == ("POST", KV + "/deletedkeys/k1/recover")

        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.key_vault.purge_deleted_key",
            {"vault_uri": KV, "key_name": "k1"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert (method, url) == ("DELETE", KV + "/deletedkeys/k1")
        assert result["status"] == "purged"

    @patch("adapter.requests.Session.request")
    def test_crypto_resolves_latest_version(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, self.KEY),
            MockResponse(200, {"kid": KV + "/keys/k1/v2", "value": "c2lnbmVk"}),
        ]
        result = self.adapter.execute(
            "azure.key_vault.sign",
            {"vault_uri": KV, "key_name": "k1", "algorithm": "RS256", "digest": "ZGln"},
            CREDS,
        )
        get_call, post_call = mock_request.call_args_list
        assert get_call[0] == ("GET", KV + "/keys/k1")
        assert post_call[0] == ("POST", KV + "/keys/k1/v2/sign")
        assert post_call[1]["json"] == {"alg": "RS256", "value": "ZGln"}
        assert result == {"kid": KV + "/keys/k1/v2", "signature": "c2lnbmVk"}

    @patch("adapter.requests.Session.request")
    def test_crypto_operations(self, mock_request):
        base = {"vault_uri": KV, "key_name": "k1", "version": "v2"}
        mock_request.return_value = MockResponse(200, {"kid": "k", "value": "b3V0"})
        cases = (
            (
                "azure.key_vault.encrypt",
                {"algorithm": "RSA-OAEP", "plaintext": "aGk"},
                "encrypt",
                {"alg": "RSA-OAEP", "value": "aGk"},
                ("ciphertext", "b3V0"),
            ),
            (
                "azure.key_vault.decrypt",
                {"algorithm": "RSA-OAEP-256", "ciphertext": "Y3Q"},
                "decrypt",
                {"alg": "RSA-OAEP-256", "value": "Y3Q"},
                ("plaintext", "b3V0"),
            ),
            (
                "azure.key_vault.wrap_key",
                {"algorithm": "RSA-OAEP", "key": "a2V5"},
                "wrapkey",
                {"alg": "RSA-OAEP", "value": "a2V5"},
                ("wrapped_key", "b3V0"),
            ),
            (
                "azure.key_vault.unwrap_key",
                {"algorithm": "RSA-OAEP-256", "wrapped_key": "d3Jw"},
                "unwrapkey",
                {"alg": "RSA-OAEP-256", "value": "d3Jw"},
                ("key", "b3V0"),
            ),
        )
        for cid, extra, op, body, (key, value) in cases:
            result = self.adapter.execute(cid, {**base, **extra}, CREDS)
            method, url, kwargs = _req(mock_request)
            assert (method, url) == ("POST", KV + f"/keys/k1/v2/{op}")
            assert kwargs["json"] == body
            assert result[key] == value

        mock_request.return_value = MockResponse(200, {"value": True})
        result = self.adapter.execute(
            "azure.key_vault.verify",
            {**base, "algorithm": "ES256", "digest": "ZA", "signature": "c2ln"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url == KV + "/keys/k1/v2/verify"
        assert kwargs["json"] == {"alg": "ES256", "digest": "ZA", "value": "c2ln"}
        assert result == {"valid": True}

    @patch("adapter.requests.Session.request")
    def test_crypto_validates_input(self, mock_request):
        base = {"vault_uri": KV, "key_name": "k1", "version": "v2"}
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.key_vault.encrypt",
                {**base, "algorithm": "A256GCM", "plaintext": "aGk"},
                CREDS,
            )
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.key_vault.encrypt",
                {**base, "algorithm": "RSA-OAEP", "plaintext": "not base64!"},
                CREDS,
            )
        mock_request.assert_not_called()


class TestKeyVaultCertificateLifecycle:
    def setup_method(self):
        self.adapter = _make_adapter()

    CERT = {
        "id": KV + "/certificates/c1/v1",
        "x5t": "thumb",
        "attributes": {"enabled": True},
        "policy": {"x509_props": {"subject": "CN=app"}},
    }

    @patch("adapter.requests.Session.request")
    def test_create_and_operation(self, mock_request):
        op = {
            "id": KV + "/certificates/c1/pending",
            "status": "inProgress",
            "issuer": {"name": "Self"},
            "csr": "MIIC",
        }
        mock_request.return_value = MockResponse(202, op)
        result = self.adapter.execute(
            "azure.key_vault.create_certificate",
            {
                "vault_uri": KV,
                "certificate_name": "c1",
                "subject": "CN=app.example.com",
                "dns_names": ["app.example.com"],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url) == ("POST", KV + "/certificates/c1/create")
        policy = kwargs["json"]["policy"]
        assert policy["issuer"] == {"name": "Self"}
        assert policy["x509_props"]["sans"] == {"dns_names": ["app.example.com"]}
        assert policy["key_props"]["key_size"] == 2048
        assert result["operation"]["status"] == "inProgress"
        assert result["operation"]["csr"] == "MIIC"

        mock_request.return_value = MockResponse(200, op)
        result = self.adapter.execute(
            "azure.key_vault.get_certificate_operation",
            {"vault_uri": KV, "certificate_name": "c1"},
            CREDS,
        )
        assert _req(mock_request)[1] == KV + "/certificates/c1/pending"
        assert result["operation"]["status"] == "inProgress"
        assert result["operation"]["issuer"] == "Self"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.key_vault.create_certificate",
                {"vault_uri": KV, "certificate_name": "c1", "subject": "app"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_policy_versions_delete_recover_purge(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "issuer": {"name": "Self"},
                "x509_props": {"subject": "CN=app", "validity_months": 12},
                "key_props": {"kty": "RSA", "key_size": 2048},
                "lifetime_actions": [
                    {
                        "action": {"action_type": "AutoRenew"},
                        "trigger": {"days_before_expiry": 30},
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "azure.key_vault.get_certificate_policy",
            {"vault_uri": KV, "certificate_name": "c1"},
            CREDS,
        )
        assert _req(mock_request)[1] == KV + "/certificates/c1/policy"
        assert result["policy"]["lifetime_actions"][0] == {
            "action": "AutoRenew",
            "days_before_expiry": 30,
            "lifetime_percentage": None,
        }

        mock_request.return_value = MockResponse(200, {"value": [self.CERT]})
        result = self.adapter.execute(
            "azure.key_vault.list_certificate_versions",
            {"vault_uri": KV, "certificate_name": "c1"},
            CREDS,
        )
        assert _req(mock_request)[1] == KV + "/certificates/c1/versions"
        assert result["versions"][0]["thumbprint"] == "thumb"

        result = self.adapter.execute(
            "azure.key_vault.list_deleted_certificates", {"vault_uri": KV}, CREDS
        )
        assert _req(mock_request)[1] == KV + "/deletedcertificates"
        assert len(result["deleted_certificates"]) == 1

        mock_request.return_value = MockResponse(
            200, {**self.CERT, "recoveryId": KV + "/deletedcertificates/c1"}
        )
        result = self.adapter.execute(
            "azure.key_vault.delete_certificate",
            {"vault_uri": KV, "certificate_name": "c1"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"
        assert result["deleted_certificate"]["recovery_id"].endswith("/c1")

        self.adapter.execute(
            "azure.key_vault.recover_deleted_certificate",
            {"vault_uri": KV, "certificate_name": "c1"},
            CREDS,
        )
        assert _req(mock_request)[1] == KV + "/deletedcertificates/c1/recover"

        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.key_vault.purge_deleted_certificate",
            {"vault_uri": KV, "certificate_name": "c1"},
            CREDS,
        )
        assert _req(mock_request)[:2] == ("DELETE", KV + "/deletedcertificates/c1")
        assert result["status"] == "purged"


# --- Monitor (rule, action group and diagnostic writes; inventory) ---

INSIGHTS = RG + "/providers/Microsoft.Insights"
VM_URI = RG + "/providers/Microsoft.Compute/virtualMachines/vm-1"


class TestMonitorWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_action_group(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "ops",
                "properties": {
                    "groupShortName": "ops",
                    "emailReceivers": [{"emailAddress": "a@x.io"}],
                    "webhookReceivers": [
                        {"serviceUri": "https://h.example/x?sig=SECRET"}
                    ],
                },
            },
        )
        result = self.adapter.execute(
            "azure.monitor.create_action_group",
            {
                **RG_ARGS,
                "group_name": "ops",
                "short_name": "ops",
                "emails": ["a@x.io"],
                "webhook_urls": ["https://h.example/x?sig=SECRET"],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(INSIGHTS + "/actionGroups/ops")
        assert kwargs["params"]["api-version"] == "2023-01-01"
        props = kwargs["json"]["properties"]
        assert props["emailReceivers"][0]["emailAddress"] == "a@x.io"
        assert props["webhookReceivers"][0]["name"] == "webhook1"
        assert result["action_group"]["email_receivers"] == ["a@x.io"]
        assert result["action_group"]["webhook_receiver_count"] == 1
        assert "SECRET" not in json.dumps(result)

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.monitor.create_action_group",
                {**RG_ARGS, "group_name": "ops", "short_name": "ops", "emails": ["no"]},
                CREDS,
            )

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.monitor.delete_action_group", {**RG_ARGS, "group_name": "ops"}, CREDS
        )
        assert _req(mock_request)[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_metric_alert_rule(self, mock_request):
        ag = INSIGHTS + "/actionGroups/ops"
        mock_request.return_value = MockResponse(
            200, {"name": "cpu", "properties": {"severity": 2, "enabled": True}}
        )
        result = self.adapter.execute(
            "azure.monitor.create_metric_alert_rule",
            {
                **RG_ARGS,
                "rule_name": "cpu",
                "resource_uri": VM_URI,
                "metric_name": "Percentage CPU",
                "operator": "GreaterThan",
                "threshold": 90,
                "action_group_ids": [ag],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(INSIGHTS + "/metricAlerts/cpu")
        assert kwargs["params"]["api-version"] == "2018-03-01"
        props = kwargs["json"]["properties"]
        assert props["scopes"] == [VM_URI]
        assert props["criteria"]["allOf"][0]["threshold"] == 90
        assert props["criteria"]["allOf"][0]["timeAggregation"] == "Average"
        assert props["actions"] == [{"actionGroupId": ag}]
        assert props["windowSize"] == "PT15M"
        assert result["metric_alert_rule"]["severity"] == 2

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.monitor.create_metric_alert_rule",
                {
                    **RG_ARGS,
                    "rule_name": "cpu",
                    "resource_uri": VM_URI,
                    "metric_name": "Percentage CPU",
                    "operator": "GreaterThan",
                    "threshold": 90,
                    "window_size": "15 minutes",
                },
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_enable_and_delete_rules(self, mock_request):
        cases = (
            ("metric_alert_rule", "metricAlerts", "2018-03-01"),
            ("log_alert_rule", "scheduledQueryRules", "2023-12-01"),
            ("activity_log_alert_rule", "activityLogAlerts", "2020-10-01"),
        )
        for kind, segment, version in cases:
            mock_request.return_value = MockResponse(
                200, {"name": "r1", "properties": {"enabled": False}}
            )
            result = self.adapter.execute(
                f"azure.monitor.set_{kind}_enabled",
                {**RG_ARGS, "rule_name": "r1", "enabled": False},
                CREDS,
            )
            method, url, kwargs = _req(mock_request)
            assert method == "PATCH"
            assert url.endswith(f"{INSIGHTS}/{segment}/r1")
            assert kwargs["params"]["api-version"] == version
            assert kwargs["json"] == {"properties": {"enabled": False}}
            assert result["rule"]["enabled"] is False

            mock_request.return_value = MockResponse(200)
            result = self.adapter.execute(
                f"azure.monitor.delete_{kind}", {**RG_ARGS, "rule_name": "r1"}, CREDS
            )
            assert _req(mock_request)[0] == "DELETE"
            assert result["status"] == "deleted"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.monitor.set_metric_alert_rule_enabled",
                {**RG_ARGS, "rule_name": "r1", "enabled": "yes"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_diagnostic_settings(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "AuditEvent",
                        "properties": {
                            "categoryType": "Logs",
                            "categoryGroups": ["audit", "allLogs"],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.monitor.list_diagnostic_categories", {"resource_uri": VM_URI}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(
            VM_URI + "/providers/Microsoft.Insights/diagnosticSettingsCategories"
        )
        assert result["categories"][0]["category_groups"] == ["audit", "allLogs"]

        ws = RG + "/providers/Microsoft.OperationalInsights/workspaces/w1"
        mock_request.return_value = MockResponse(
            200, {"name": "toLA", "properties": {"workspaceId": ws}}
        )
        result = self.adapter.execute(
            "azure.monitor.create_diagnostic_setting",
            {"resource_uri": VM_URI, "setting_name": "toLA", "workspace_id": ws},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(
            VM_URI + "/providers/Microsoft.Insights/diagnosticSettings/toLA"
        )
        assert kwargs["json"]["properties"] == {
            "workspaceId": ws,
            "logs": [{"categoryGroup": "allLogs", "enabled": True}],
            "metrics": [{"category": "AllMetrics", "enabled": True}],
        }
        assert result["diagnostic_setting"]["workspace_id"] == ws

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.monitor.create_diagnostic_setting",
                {"resource_uri": VM_URI, "setting_name": "x"},
                CREDS,
            )

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.monitor.delete_diagnostic_setting",
            {"resource_uri": VM_URI, "setting_name": "toLA"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"


class TestMonitorInventory:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_autoscale_and_dcrs(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "as1",
                        "properties": {
                            "enabled": True,
                            "profiles": [
                                {
                                    "name": "default",
                                    "capacity": {"minimum": "1", "maximum": "5"},
                                    "rules": [{}, {}],
                                }
                            ],
                            "dataFlows": [{"streams": ["Microsoft-Syslog"]}],
                            "destinations": {
                                "logAnalytics": [{"workspaceResourceId": "/ws"}]
                            },
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.monitor.list_autoscale_settings", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Insights/autoscalesettings")
        assert kwargs["params"]["api-version"] == "2022-10-01"
        assert result["autoscale_settings"][0]["profiles"][0]["rule_count"] == 2

        result = self.adapter.execute(
            "azure.monitor.list_data_collection_rules",
            {"subscription_id": "sub-1"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Insights/dataCollectionRules")
        assert kwargs["params"]["api-version"] == "2022-06-01"
        assert result["data_collection_rules"][0]["streams"] == ["Microsoft-Syslog"]
        assert result["data_collection_rules"][0]["workspace_ids"] == ["/ws"]

    @patch("adapter.requests.Session.request")
    def test_app_insights_scrubs_keys(self, mock_request):
        component = {
            "name": "ai1",
            "kind": "web",
            "properties": {
                "AppId": "app-1",
                "InstrumentationKey": "IKEY",
                "ConnectionString": "InstrumentationKey=IKEY;IngestionEndpoint=x",
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [component]})
        result = self.adapter.execute(
            "azure.app_insights.list_components", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Insights/components")
        assert kwargs["params"]["api-version"] == "2020-02-02"
        assert result["components"][0]["app_id"] == "app-1"
        assert "IKEY" not in json.dumps(result)

        mock_request.return_value = MockResponse(200, component)
        result = self.adapter.execute(
            "azure.app_insights.get_component",
            {**RG_ARGS, "component_name": "ai1"},
            CREDS,
        )
        assert _req(mock_request)[1].endswith(INSIGHTS + "/components/ai1")
        assert "IKEY" not in json.dumps(result)

    @patch("adapter.requests.Session.request")
    def test_log_analytics_workspace(self, mock_request):
        ws = {
            "name": "w1",
            "properties": {"customerId": "cid", "retentionInDays": 60},
        }
        mock_request.return_value = MockResponse(200, ws)
        args = {**RG_ARGS, "workspace_name": "w1"}
        result = self.adapter.execute(
            "azure.log_analytics.create_workspace",
            {
                **args,
                "location": "eastus",
                "retention_in_days": 60,
                "daily_quota_gb": 5,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(
            RG + "/providers/Microsoft.OperationalInsights/workspaces/w1"
        )
        assert kwargs["json"]["properties"] == {
            "sku": {"name": "PerGB2018"},
            "retentionInDays": 60,
            "workspaceCapping": {"dailyQuotaGb": 5},
        }
        assert result["workspace"]["retention_in_days"] == 60

        result = self.adapter.execute("azure.log_analytics.get_workspace", args, CREDS)
        assert result["workspace"]["customer_id"] == "cid"

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.log_analytics.delete_workspace", {**args, "force": True}, CREDS
        )
        method, _, kwargs = _req(mock_request)
        assert method == "DELETE"
        assert kwargs["params"]["force"] == "true"


# --- App Service (config, slots, host names, certificates, static sites) ---

APP1_PATH = RG + "/providers/Microsoft.Web/sites/app1"
APP1_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "name": "app1"}


class TestAppServiceExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_update_site_and_config(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "app1", "properties": {"httpsOnly": True}}
        )
        result = self.adapter.execute(
            "azure.web_apps.update", {**APP1_ARGS, "https_only": True}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert (method, kwargs["json"]) == (
            "PATCH",
            {"properties": {"httpsOnly": True}},
        )
        assert url.endswith(APP1_PATH)
        assert result["site"]["https_only"] is True

        mock_request.side_effect = [
            MockResponse(200, {}),
            MockResponse(
                200, {"properties": {"alwaysOn": True, "minTlsVersion": "1.2"}}
            ),
        ]
        result = self.adapter.execute(
            "azure.web_apps.update_config",
            {**APP1_ARGS, "always_on": True, "min_tls_version": "1.2"},
            CREDS,
        )
        patch_call, get_call = mock_request.call_args_list[-2:]
        assert patch_call[0] == (
            "PATCH",
            "https://management.azure.com" + APP1_PATH + "/config/web",
        )
        assert patch_call[1]["json"] == {
            "properties": {"alwaysOn": True, "minTlsVersion": "1.2"}
        }
        assert get_call[0][0] == "GET"
        assert result["config"]["always_on"] is True

        mock_request.side_effect = None
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.web_apps.update_config",
                {**APP1_ARGS, "ftps_state": "Open"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_connection_strings_and_logs_scrubbed(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "db": {"value": "Server=x;Password=SECRET", "type": "SQLAzure"}
                }
            },
        )
        result = self.adapter.execute(
            "azure.web_apps.list_connection_strings", APP1_ARGS, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith(APP1_PATH + "/config/connectionstrings/list")) == (
            "POST",
            True,
        )
        assert result["connection_strings"] == [{"name": "db", "type": "SQLAzure"}]
        assert "SECRET" not in json.dumps(result)

        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "applicationLogs": {
                        "fileSystem": {"level": "Warning"},
                        "azureBlobStorage": {
                            "level": "Off",
                            "sasUrl": "https://x?sig=SAS",
                        },
                    },
                    "httpLogs": {"fileSystem": {"enabled": True, "retentionInDays": 3}},
                }
            },
        )
        result = self.adapter.execute(
            "azure.web_apps.get_logs_config", APP1_ARGS, CREDS
        )
        assert _req(mock_request)[1].endswith(APP1_PATH + "/config/logs")
        assert result["logs_config"]["application_file_level"] == "Warning"
        assert result["logs_config"]["http_file_retention_days"] == 3
        assert "SAS" not in json.dumps(result)

    @patch("adapter.requests.Session.request")
    def test_slot_actions(self, mock_request):
        mock_request.return_value = MockResponse(200)
        for cid, action in (
            ("azure.web_apps.start_slot", "start"),
            ("azure.web_apps.stop_slot", "stop"),
            ("azure.web_apps.restart_slot", "restart"),
        ):
            result = self.adapter.execute(cid, {**APP1_ARGS, "slot": "staging"}, CREDS)
            method, url, _ = _req(mock_request)
            assert method == "POST"
            assert url.endswith(f"{APP1_PATH}/slots/staging/{action}")
            assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_hostnames(self, mock_request):
        binding = {
            "name": "app1/www.example.com",
            "properties": {"hostNameType": "Verified", "sslState": "SniEnabled"},
        }
        mock_request.return_value = MockResponse(200, binding)
        result = self.adapter.execute(
            "azure.web_apps.add_hostname",
            {**APP1_ARGS, "hostname": "www.example.com"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(APP1_PATH + "/hostNameBindings/www.example.com")
        assert kwargs["json"]["properties"]["siteName"] == "app1"
        assert result["hostname"]["name"] == "www.example.com"

        mock_request.return_value = MockResponse(200, {"value": [binding]})
        result = self.adapter.execute("azure.web_apps.list_hostnames", APP1_ARGS, CREDS)
        assert result["hostnames"][0]["ssl_state"] == "SniEnabled"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.web_apps.delete_hostname",
            {**APP1_ARGS, "hostname": "www.example.com"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.web_apps.add_hostname",
                {**APP1_ARGS, "hostname": "bad host"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_certificates_scrubbed(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "c1",
                        "properties": {
                            "thumbprint": "T",
                            "pfxBlob": "PFXDATA",
                            "password": "PW",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.app_service.list_certificates", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SUB + "/providers/Microsoft.Web/certificates"
        )
        assert result["certificates"][0]["thumbprint"] == "T"
        dumped = json.dumps(result)
        assert "PFXDATA" not in dumped and "PW" not in dumped

    @patch("adapter.requests.Session.request")
    def test_static_web_apps(self, mock_request):
        site = {
            "name": "swa1",
            "sku": {"name": "Free"},
            "properties": {
                "defaultHostname": "x.azurestaticapps.net",
                "repositoryToken": "ghp_SECRET",
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [site]})
        result = self.adapter.execute(
            "azure.static_web_apps.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Web/staticSites")
        assert kwargs["params"]["api-version"] == "2023-12-01"
        assert result["static_sites"][0]["default_hostname"] == "x.azurestaticapps.net"

        args = {
            "subscription_id": "sub-1",
            "resource_group": "rg-1",
            "site_name": "swa1",
        }
        mock_request.return_value = MockResponse(200, site)
        result = self.adapter.execute("azure.static_web_apps.get", args, CREDS)
        assert "ghp_SECRET" not in json.dumps(result)

        mock_request.return_value = MockResponse(
            200,
            {"value": [{"properties": {"buildId": "default", "status": "Ready"}}]},
        )
        result = self.adapter.execute("azure.static_web_apps.list_builds", args, CREDS)
        assert _req(mock_request)[1].endswith("/staticSites/swa1/builds")
        assert result["builds"][0]["status"] == "Ready"

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "properties": {
                            "domainName": "www.example.com",
                            "status": "Ready",
                            "validationToken": "TOKEN",
                        }
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.static_web_apps.list_custom_domains", args, CREDS
        )
        assert _req(mock_request)[1].endswith("/staticSites/swa1/customDomains")
        assert result["custom_domains"][0]["domain_name"] == "www.example.com"
        assert "TOKEN" not in json.dumps(result)


# --- Containers (AKS upgrades and pools, registries, revisions, jobs) ---

AKS1_PATH = RG + "/providers/Microsoft.ContainerService/managedClusters/k1"
AKS1_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "cluster_name": "k1"}


class TestAksUpgradesAndPools:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_upgrade_cluster(self, mock_request):
        current = {
            "name": "k1",
            "location": "eastus",
            "sku": {"tier": "Free"},
            "identity": {"type": "SystemAssigned"},
            "properties": {
                "kubernetesVersion": "1.29.7",
                "provisioningState": "Succeeded",
                "fqdn": "k1.hcp",
                "agentPoolProfiles": [{"name": "sys", "orchestratorVersion": "1.29.7"}],
            },
        }
        mock_request.side_effect = [
            MockResponse(200, current),
            MockResponse(
                200, {**current, "properties": {"kubernetesVersion": "1.30.4"}}
            ),
        ]
        result = self.adapter.execute(
            "azure.aks.upgrade_cluster",
            {**AKS1_ARGS, "kubernetes_version": "1.30.4"},
            CREDS,
        )
        put = mock_request.call_args_list[1]
        assert put[0][0] == "PUT"
        assert put[0][1].endswith(AKS1_PATH)
        body = put[1]["json"]
        assert body["properties"]["kubernetesVersion"] == "1.30.4"
        assert (
            body["properties"]["agentPoolProfiles"][0]["orchestratorVersion"]
            == "1.30.4"
        )
        assert "provisioningState" not in body["properties"]
        assert "fqdn" not in body["properties"]
        assert body["identity"] == {"type": "SystemAssigned"}
        assert result["cluster"]["kubernetes_version"] == "1.30.4"

        mock_request.side_effect = [
            MockResponse(200, current),
            MockResponse(200, current),
        ]
        self.adapter.execute(
            "azure.aks.upgrade_cluster",
            {**AKS1_ARGS, "kubernetes_version": "1.30", "control_plane_only": True},
            CREDS,
        )
        body = mock_request.call_args_list[-1][1]["json"]
        assert "agentPoolProfiles" not in body["properties"]

        mock_request.side_effect = None
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.aks.upgrade_cluster",
                {**AKS1_ARGS, "kubernetes_version": "latest"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_agent_pools(self, mock_request):
        pool = {"name": "np1", "properties": {"count": 2, "vmSize": "Standard_D4s_v5"}}
        mock_request.return_value = MockResponse(200, pool)
        result = self.adapter.execute(
            "azure.aks.create_agent_pool",
            {
                **AKS1_ARGS,
                "pool_name": "np1",
                "vm_size": "Standard_D4s_v5",
                "enable_auto_scaling": True,
                "min_count": 1,
                "max_count": 4,
                "node_taints": ["gpu=true:NoSchedule"],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(AKS1_PATH + "/agentPools/np1")
        props = kwargs["json"]["properties"]
        assert props["enableAutoScaling"] is True
        assert (props["minCount"], props["maxCount"], props["count"]) == (1, 4, 1)
        assert props["nodeTaints"] == ["gpu=true:NoSchedule"]
        assert result["agent_pool"]["vm_size"] == "Standard_D4s_v5"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.aks.create_agent_pool",
                {
                    **AKS1_ARGS,
                    "pool_name": "np1",
                    "vm_size": "x",
                    "enable_auto_scaling": True,
                    "min_count": 5,
                    "max_count": 1,
                },
                CREDS,
            )

        mock_request.side_effect = [
            MockResponse(
                200,
                {
                    "name": "np1",
                    "properties": {
                        "orchestratorVersion": "1.29",
                        "nodeImageVersion": "x",
                    },
                },
            ),
            MockResponse(200, pool),
        ]
        self.adapter.execute(
            "azure.aks.upgrade_agent_pool",
            {**AKS1_ARGS, "pool_name": "np1", "kubernetes_version": "1.30.4"},
            CREDS,
        )
        body = mock_request.call_args_list[-1][1]["json"]
        assert body == {"properties": {"orchestratorVersion": "1.30.4"}}

        mock_request.side_effect = None
        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.aks.delete_agent_pool", {**AKS1_ARGS, "pool_name": "np1"}, CREDS
        )
        assert _req(mock_request)[0] == "DELETE"
        assert result["status"] == "accepted"


class TestRegistriesRevisionsJobs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_registry_reads(self, mock_request):
        acr = RG + "/providers/Microsoft.ContainerRegistry/registries/r1"
        args = {**RG_ARGS, "registry_name": "r1"}
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "r1",
                "sku": {"name": "Premium"},
                "properties": {
                    "loginServer": "r1.azurecr.io",
                    "policies": {"retentionPolicy": {"days": 7, "status": "enabled"}},
                },
            },
        )
        result = self.adapter.execute("azure.container_registry.get", args, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith(acr)
        assert kwargs["params"]["api-version"] == "2023-07-01"
        assert result["registry"]["retention_days"] == 7

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "westus",
                        "properties": {
                            "status": {"displayStatus": "Ready"},
                            "actions": ["push"],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.container_registry.list_replications", args, CREDS
        )
        assert _req(mock_request)[1].endswith(acr + "/replications")
        assert result["replications"][0]["status"] == "Ready"
        result = self.adapter.execute(
            "azure.container_registry.list_webhooks", args, CREDS
        )
        assert _req(mock_request)[1].endswith(acr + "/webhooks")
        assert result["webhooks"][0]["actions"] == ["push"]

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "Size", "currentValue": 5, "limit": 10}]}
        )
        result = self.adapter.execute("azure.container_registry.get_usage", args, CREDS)
        assert _req(mock_request)[1].endswith(acr + "/listUsages")
        assert result["usage"][0] == {
            "name": "Size",
            "current_value": 5,
            "limit": 10,
            "unit": None,
        }

    @patch("adapter.requests.Session.request")
    def test_revision_actions(self, mock_request):
        mock_request.return_value = MockResponse(200)
        app = RG + "/providers/Microsoft.App/containerApps/ca1"
        for cid, action in (
            ("azure.container_apps.activate_revision", "activate"),
            ("azure.container_apps.deactivate_revision", "deactivate"),
            ("azure.container_apps.restart_revision", "restart"),
        ):
            result = self.adapter.execute(
                cid, {**RG_ARGS, "app_name": "ca1", "revision_name": "ca1--abc"}, CREDS
            )
            method, url, _ = _req(mock_request)
            assert method == "POST"
            assert url.endswith(f"{app}/revisions/ca1--abc/{action}")
            assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_jobs(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "nightly",
                        "properties": {
                            "configuration": {
                                "triggerType": "Schedule",
                                "scheduleTriggerConfig": {
                                    "cronExpression": "0 2 * * *"
                                },
                            },
                            "status": "Succeeded",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.container_apps.list_jobs", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(SUB + "/providers/Microsoft.App/jobs")
        assert result["jobs"][0]["cron_expression"] == "0 2 * * *"

        args = {**RG_ARGS, "job_name": "nightly"}
        result = self.adapter.execute(
            "azure.container_apps.list_job_executions", args, CREDS
        )
        assert _req(mock_request)[1].endswith("/jobs/nightly/executions")
        assert result["executions"][0]["status"] == "Succeeded"

        mock_request.return_value = MockResponse(
            202, {"name": "nightly-abc", "id": "/exec/1"}
        )
        result = self.adapter.execute("azure.container_apps.start_job", args, CREDS)
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/jobs/nightly/start")) == ("POST", True)
        assert result["status"] == "accepted"


# --- Databases (SQL writes, flexible server rules, Cosmos, Redis) ---

SQL1_PATH = RG + "/providers/Microsoft.Sql/servers/s1"
SQL1_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1", "server_name": "s1"}


class TestDatabaseWrites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_sql_database_lifecycle(self, mock_request):
        db = {"name": "app", "sku": {"name": "S0"}, "properties": {"status": "Online"}}
        mock_request.return_value = MockResponse(200, db)
        args = {**SQL1_ARGS, "database_name": "app"}
        result = self.adapter.execute(
            "azure.sql.create_database",
            {**args, "location": "eastus", "sku": "S0", "max_size_gb": 2},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(SQL1_PATH + "/databases/app")
        assert kwargs["json"] == {
            "location": "eastus",
            "sku": {"name": "S0"},
            "properties": {"maxSizeBytes": 2 * 1024**3},
        }
        assert result["database"]["status"] == "Online"

        pool = SQL1_PATH + "/elasticPools/p1"
        self.adapter.execute(
            "azure.sql.create_database",
            {**args, "location": "eastus", "elastic_pool_id": pool},
            CREDS,
        )
        body = _req(mock_request)[2]["json"]
        assert "sku" not in body
        assert body["properties"]["elasticPoolId"] == pool

        self.adapter.execute("azure.sql.update_database", {**args, "sku": "S3"}, CREDS)
        method, _, kwargs = _req(mock_request)
        assert (method, kwargs["json"]) == ("PATCH", {"sku": {"name": "S3"}})

        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute("azure.sql.delete_database", args, CREDS)
        assert _req(mock_request)[0] == "DELETE"
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_sql_pools_and_instances(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "p1",
                        "sku": {"name": "StandardPool", "capacity": 100},
                        "properties": {"state": "Ready", "vCores": 4},
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.sql.list_elastic_pools", SQL1_ARGS, CREDS)
        assert _req(mock_request)[1].endswith(SQL1_PATH + "/elasticPools")
        assert result["elastic_pools"][0]["capacity"] == 100

        result = self.adapter.execute(
            "azure.sql.list_managed_instances", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SUB + "/providers/Microsoft.Sql/managedInstances"
        )
        assert result["managed_instances"][0]["v_cores"] == 4

    @patch("adapter.requests.Session.request")
    def test_flexible_server_rules(self, mock_request):
        for engine, provider, version in (
            ("postgresql", "Microsoft.DBforPostgreSQL", "2022-12-01"),
            ("mysql", "Microsoft.DBforMySQL", "2023-12-30"),
        ):
            base = RG + f"/providers/{provider}/flexibleServers/f1"
            args = {**RG_ARGS, "server_name": "f1"}
            mock_request.return_value = MockResponse(
                200,
                {"value": [{"name": "appdb", "properties": {"charset": "UTF8"}}]},
            )
            result = self.adapter.execute(f"azure.{engine}.list_databases", args, CREDS)
            _, url, kwargs = _req(mock_request)
            assert url.endswith(base + "/databases")
            assert kwargs["params"]["api-version"] == version
            assert result["databases"][0]["charset"] == "UTF8"

            rule = {
                "name": "office",
                "properties": {
                    "startIpAddress": "203.0.113.1",
                    "endIpAddress": "203.0.113.9",
                },
            }
            mock_request.return_value = MockResponse(200, {"value": [rule]})
            result = self.adapter.execute(
                f"azure.{engine}.list_firewall_rules", args, CREDS
            )
            assert _req(mock_request)[1].endswith(base + "/firewallRules")
            assert result["firewall_rules"][0]["end_ip_address"] == "203.0.113.9"

            mock_request.return_value = MockResponse(200, rule)
            result = self.adapter.execute(
                f"azure.{engine}.create_firewall_rule",
                {
                    **args,
                    "rule_name": "office",
                    "start_ip_address": "203.0.113.1",
                    "end_ip_address": "203.0.113.9",
                },
                CREDS,
            )
            method, url, kwargs = _req(mock_request)
            assert method == "PUT"
            assert url.endswith(base + "/firewallRules/office")
            assert kwargs["json"]["properties"]["startIpAddress"] == "203.0.113.1"
            assert result["firewall_rule"]["start_ip_address"] == "203.0.113.1"

            with pytest.raises(ExecutionError):
                self.adapter.execute(
                    f"azure.{engine}.create_firewall_rule",
                    {
                        **args,
                        "rule_name": "office",
                        "start_ip_address": "203.0.113.9",
                        "end_ip_address": "203.0.113.1",
                    },
                    CREDS,
                )

            mock_request.return_value = MockResponse(202)
            self.adapter.execute(
                f"azure.{engine}.delete_firewall_rule",
                {**args, "rule_name": "office"},
                CREDS,
            )
            assert _req(mock_request)[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_cosmos(self, mock_request):
        acct = RG + "/providers/Microsoft.DocumentDB/databaseAccounts/c1"
        args = {**RG_ARGS, "account_name": "c1"}
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "c1",
                "properties": {
                    "locations": [{"locationName": "East US", "failoverPriority": 0}],
                    "ipRules": [{"ipAddressOrRange": "203.0.113.0/24"}],
                    "disableLocalAuth": True,
                },
            },
        )
        result = self.adapter.execute("azure.cosmos_db.get_account", args, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith(acct)
        assert kwargs["params"]["api-version"] == "2024-05-15"
        assert result["account"]["locations"][0]["name"] == "East US"
        assert result["account"]["ip_rules"] == ["203.0.113.0/24"]
        assert result["account"]["disable_local_auth"] is True

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {"name": "db1", "properties": {"options": {"throughput": 400}}}
                ]
            },
        )
        result = self.adapter.execute("azure.cosmos_db.list_sql_databases", args, CREDS)
        assert _req(mock_request)[1].endswith(acct + "/sqlDatabases")
        assert result["databases"][0]["throughput"] == 400

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "orders",
                        "properties": {
                            "resource": {"partitionKey": {"paths": ["/customerId"]}}
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.cosmos_db.list_sql_containers",
            {**args, "database_name": "db1"},
            CREDS,
        )
        assert _req(mock_request)[1].endswith(acct + "/sqlDatabases/db1/containers")
        assert result["containers"][0]["partition_key_paths"] == ["/customerId"]

    @patch("adapter.requests.Session.request")
    def test_redis(self, mock_request):
        cache = RG + "/providers/Microsoft.Cache/redis/r1"
        args = {**RG_ARGS, "cache_name": "r1"}
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "r1",
                "properties": {
                    "hostName": "r1.redis.cache.windows.net",
                    "sku": {"name": "Premium"},
                    "accessKeys": {"primaryKey": "SECRETKEY"},
                },
            },
        )
        result = self.adapter.execute("azure.redis.get", args, CREDS)
        assert _req(mock_request)[1].endswith(cache)
        assert result["cache"]["host_name"] == "r1.redis.cache.windows.net"
        assert "SECRETKEY" not in json.dumps(result)

        mock_request.return_value = MockResponse(200, {"message": "Reboot started"})
        result = self.adapter.execute(
            "azure.redis.reboot", {**args, "reboot_type": "PrimaryNode"}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(cache + "/forceReboot")) == ("POST", True)
        assert kwargs["json"] == {"rebootType": "PrimaryNode"}
        assert result["message"] == "Reboot started"


# --- Cost exports and usage, Defender actions, Advisor suppressions ---


class TestCostSecurityAdvisorExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_cost_exports(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "daily",
                        "properties": {
                            "schedule": {"status": "Active", "recurrence": "Daily"},
                            "deliveryInfo": {
                                "destination": {"resourceId": "/sa", "container": "c"}
                            },
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.cost.list_exports", {"scope": SUB}, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.CostManagement/exports")
        assert kwargs["params"]["api-version"] == "2023-11-01"
        assert result["exports"][0]["recurrence"] == "Daily"
        assert result["exports"][0]["destination_container"] == "c"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.cost.run_export", {"scope": SUB, "export_name": "daily"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/exports/daily/run")) == ("POST", True)

    @patch("adapter.requests.Session.request")
    def test_usage_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "kind": "legacy",
                        "properties": {
                            "date": "2026-10-01",
                            "resourceId": "/vm",
                            "meterCategory": "Virtual Machines",
                            "costInBillingCurrency": 1.5,
                            "billingCurrencyCode": "USD",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.cost.list_usage_details",
            {"scope": RG, "metric": "amortizedcost", "top": 5},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.Consumption/usageDetails")
        assert kwargs["params"]["metric"] == "amortizedcost"
        assert kwargs["params"]["$top"] == 5
        assert kwargs["params"]["api-version"] == "2023-05-01"
        row = result["usage_details"][0]
        assert (row["cost"], row["currency"]) == (1.5, "USD")
        assert result["kind"] == "legacy"

    @patch("adapter.requests.Session.request")
    def test_security_alert_state(self, mock_request):
        alert = SUB + "/providers/Microsoft.Security/locations/centralus/alerts/a1"
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "azure.security.update_alert_state",
            {"alert_id": alert, "state": "Dismissed"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "POST"
        assert url.endswith(alert + "/dismiss")
        assert kwargs["params"]["api-version"] == "2022-01-01"
        assert result["state"] == "Dismissed"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.security.update_alert_state",
                {
                    "alert_id": RG + "/providers/Microsoft.Compute/disks/d",
                    "state": "Resolved",
                },
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_security_pricings(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {"name": "VirtualMachines", "properties": {"pricingTier": "Free"}}
                ]
            },
        )
        result = self.adapter.execute(
            "azure.security.list_pricings", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Security/pricings")
        assert kwargs["params"]["api-version"] == "2024-01-01"
        assert result["pricings"][0]["pricing_tier"] == "Free"

        mock_request.return_value = MockResponse(
            200,
            {
                "name": "VirtualMachines",
                "properties": {"pricingTier": "Standard", "subPlan": "P1"},
            },
        )
        result = self.adapter.execute(
            "azure.security.update_pricing",
            {
                "subscription_id": "sub-1",
                "pricing_name": "VirtualMachines",
                "pricing_tier": "Standard",
                "sub_plan": "P1",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith("/pricings/VirtualMachines")
        assert kwargs["json"] == {
            "properties": {"pricingTier": "Standard", "subPlan": "P1"}
        }
        assert result["pricing"]["sub_plan"] == "P1"

    @patch("adapter.requests.Session.request")
    def test_advisor_suppressions(self, mock_request):
        rec = (
            RG + "/providers/Microsoft.Compute/virtualMachines/vm-1"
            "/providers/Microsoft.Advisor/recommendations/r1"
        )
        mock_request.return_value = MockResponse(
            200, {"name": "later", "properties": {"ttl": "7.00:00:00"}}
        )
        result = self.adapter.execute(
            "azure.advisor.suppress_recommendation",
            {"recommendation_id": rec, "suppression_name": "later", "days": 7},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(rec + "/suppressions/later")
        assert kwargs["json"] == {"properties": {"ttl": "7.00:00:00"}}
        assert result["suppression"]["ttl"] == "7.00:00:00"

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "later", "properties": {"ttl": "7.00:00:00"}}]}
        )
        result = self.adapter.execute(
            "azure.advisor.list_suppressions", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SUB + "/providers/Microsoft.Advisor/suppressions"
        )
        assert result["suppressions"][0]["name"] == "later"

        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "azure.advisor.delete_suppression",
            {"recommendation_id": rec, "suppression_name": "later"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.advisor.suppress_recommendation",
                {"recommendation_id": RG, "suppression_name": "x"},
                CREDS,
            )


# --- Messaging (Event Hubs, Service Bus, Event Grid) ---

MSG_NS = {"subscription_id": "sub-1", "resource_group": "rg-1", "namespace_name": "ns1"}
MSG_EH = RG + "/providers/Microsoft.EventHub/namespaces/ns1"
MSG_SB = RG + "/providers/Microsoft.ServiceBus/namespaces/ns1"


class TestMessaging:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_event_hub_namespaces(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "ns1",
                        "sku": {"name": "Standard", "capacity": 2},
                        "properties": {"kafkaEnabled": True, "status": "Active"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.event_hubs.list_namespaces", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.EventHub/namespaces")
        assert kwargs["params"]["api-version"] == "2024-01-01"
        ns = result["namespaces"][0]
        assert (ns["sku"], ns["capacity"], ns["kafka_enabled"]) == ("Standard", 2, True)

        mock_request.return_value = MockResponse(200, {"name": "ns1"})
        result = self.adapter.execute("azure.event_hubs.get_namespace", MSG_NS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(MSG_EH)
        assert result["namespace"]["name"] == "ns1"

    @patch("adapter.requests.Session.request")
    def test_event_hubs_crud(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "h1", "properties": {"partitionCount": 4}}]},
        )
        result = self.adapter.execute("azure.event_hubs.list_hubs", MSG_NS, CREDS)
        _, url, _ = _req(mock_request)
        assert url.endswith(MSG_EH + "/eventhubs")
        assert result["event_hubs"][0]["partition_count"] == 4

        mock_request.return_value = MockResponse(
            200, {"name": "h1", "properties": {"messageRetentionInDays": 3}}
        )
        result = self.adapter.execute(
            "azure.event_hubs.create_hub",
            {**MSG_NS, "hub_name": "h1", "partition_count": 4, "retention_days": 3},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(MSG_EH + "/eventhubs/h1")) == ("PUT", True)
        assert kwargs["json"] == {
            "properties": {"partitionCount": 4, "messageRetentionInDays": 3}
        }
        assert result["event_hub"]["retention_days"] == 3

        mock_request.return_value = MockResponse(200)
        result = self.adapter.execute(
            "azure.event_hubs.delete_hub", {**MSG_NS, "hub_name": "h1"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/eventhubs/h1")) == ("DELETE", True)
        assert result["status"] == "deleted"

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.event_hubs.delete_hub", {**MSG_NS, "hub_name": "../x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_consumer_groups(self, mock_request):
        args = {**MSG_NS, "hub_name": "h1"}
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "$Default", "properties": {}}]}
        )
        result = self.adapter.execute(
            "azure.event_hubs.list_consumer_groups", args, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(MSG_EH + "/eventhubs/h1/consumergroups")
        assert result["consumer_groups"][0]["name"] == "$Default"

        mock_request.return_value = MockResponse(
            200, {"name": "cg", "properties": {"userMetadata": "etl"}}
        )
        result = self.adapter.execute(
            "azure.event_hubs.create_consumer_group",
            {**args, "consumer_group_name": "cg", "user_metadata": "etl"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith("/consumergroups/cg")) == ("PUT", True)
        assert kwargs["json"] == {"properties": {"userMetadata": "etl"}}
        assert result["consumer_group"]["user_metadata"] == "etl"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.event_hubs.delete_consumer_group",
            {**args, "consumer_group_name": "cg"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/consumergroups/cg")) == ("DELETE", True)

    @patch("adapter.requests.Session.request")
    def test_service_bus_namespaces_and_queues(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "ns1", "sku": {"name": "Premium"}}]}
        )
        result = self.adapter.execute(
            "azure.service_bus.list_namespaces",
            {"subscription_id": "sub-1", "resource_group": "rg-1"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.ServiceBus/namespaces")
        assert kwargs["params"]["api-version"] == "2021-11-01"
        assert result["namespaces"][0]["sku"] == "Premium"

        mock_request.return_value = MockResponse(200, {"name": "ns1"})
        self.adapter.execute("azure.service_bus.get_namespace", MSG_NS, CREDS)
        assert _req(mock_request)[1].endswith(MSG_SB)

        queue = {
            "name": "q1",
            "properties": {
                "messageCount": 7,
                "countDetails": {"activeMessageCount": 5, "deadLetterMessageCount": 2},
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [queue]})
        result = self.adapter.execute("azure.service_bus.list_queues", MSG_NS, CREDS)
        assert _req(mock_request)[1].endswith(MSG_SB + "/queues")
        assert result["queues"][0]["dead_letter_messages"] == 2

        mock_request.return_value = MockResponse(200, queue)
        result = self.adapter.execute(
            "azure.service_bus.get_queue", {**MSG_NS, "queue_name": "q1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(MSG_SB + "/queues/q1")
        assert result["queue"]["active_messages"] == 5

        mock_request.return_value = MockResponse(200, queue)
        self.adapter.execute(
            "azure.service_bus.create_queue",
            {
                **MSG_NS,
                "queue_name": "q1",
                "max_size_mb": 1024,
                "lock_duration": "PT1M",
                "max_delivery_count": 5,
                "requires_session": False,
                "dead_letter_on_expiration": True,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith("/queues/q1")) == ("PUT", True)
        assert kwargs["json"]["properties"] == {
            "maxSizeInMegabytes": 1024,
            "lockDuration": "PT1M",
            "maxDeliveryCount": 5,
            "requiresSession": False,
            "deadLetteringOnMessageExpiration": True,
        }

        mock_request.return_value = MockResponse(200)
        result = self.adapter.execute(
            "azure.service_bus.delete_queue", {**MSG_NS, "queue_name": "q1"}, CREDS
        )
        assert _req(mock_request)[0] == "DELETE"
        assert result["queue_name"] == "q1"

    @patch("adapter.requests.Session.request")
    def test_service_bus_topics_and_subscriptions(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "t1", "properties": {"subscriptionCount": 2}}]}
        )
        result = self.adapter.execute("azure.service_bus.list_topics", MSG_NS, CREDS)
        assert _req(mock_request)[1].endswith(MSG_SB + "/topics")
        assert result["topics"][0]["subscription_count"] == 2

        mock_request.return_value = MockResponse(200, {"name": "t1"})
        self.adapter.execute(
            "azure.service_bus.create_topic",
            {**MSG_NS, "topic_name": "t1", "default_message_ttl": "P14D"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith("/topics/t1")) == ("PUT", True)
        assert kwargs["json"] == {"properties": {"defaultMessageTimeToLive": "P14D"}}

        topic = {**MSG_NS, "topic_name": "t1"}
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "s1", "properties": {"messageCount": 3}}]}
        )
        result = self.adapter.execute(
            "azure.service_bus.list_subscriptions", topic, CREDS
        )
        assert _req(mock_request)[1].endswith("/topics/t1/subscriptions")
        assert result["subscriptions"][0]["message_count"] == 3

        mock_request.return_value = MockResponse(200, {"name": "s1"})
        self.adapter.execute(
            "azure.service_bus.create_subscription",
            {**topic, "subscription_name": "s1", "forward_to": "q1"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith("/topics/t1/subscriptions/s1")) == ("PUT", True)
        assert kwargs["json"] == {"properties": {"forwardTo": "q1"}}

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.service_bus.delete_subscription",
            {**topic, "subscription_name": "s1"},
            CREDS,
        )
        assert _req(mock_request)[0] == "DELETE"
        self.adapter.execute("azure.service_bus.delete_topic", topic, CREDS)
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/topics/t1")) == ("DELETE", True)

    @patch("adapter.requests.Session.request")
    def test_event_grid(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "t", "properties": {"endpoint": "https://t.eg"}}]},
        )
        result = self.adapter.execute(
            "azure.event_grid.list_topics", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.EventGrid/topics")
        assert kwargs["params"]["api-version"] == "2022-06-15"
        assert result["topics"][0]["endpoint"] == "https://t.eg"

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "st", "properties": {"topicType": "Blob"}}]}
        )
        result = self.adapter.execute(
            "azure.event_grid.list_system_topics", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith("/Microsoft.EventGrid/systemTopics")
        assert result["system_topics"][0]["topic_type"] == "Blob"

        mock_request.return_value = MockResponse(200, {"value": []})
        result = self.adapter.execute(
            "azure.event_grid.list_domains", {"subscription_id": "sub-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith("/Microsoft.EventGrid/domains")
        assert result["domains"] == []

        source = RG + "/providers/Microsoft.Storage/storageAccounts/sa"
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "es1",
                        "properties": {
                            "destination": {
                                "endpointType": "WebHook",
                                "properties": {"endpointBaseUrl": "https://h.example"},
                            },
                            "filter": {"includedEventTypes": ["BlobCreated"]},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.event_grid.list_event_subscriptions", {"source_id": source}, CREDS
        )
        _, url, _ = _req(mock_request)
        assert url.endswith(
            source + "/providers/Microsoft.EventGrid/eventSubscriptions"
        )
        es = result["event_subscriptions"][0]
        assert (es["destination_type"], es["endpoint_base_url"]) == (
            "WebHook",
            "https://h.example",
        )

        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.event_grid.delete_event_subscription",
            {"source_id": source, "event_subscription_name": "es1"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/eventSubscriptions/es1")) == ("DELETE", True)
        assert result["status"] == "accepted"


# --- Integration (Logic Apps, Data Factory, API Management) ---

INT_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1"}
INT_LOGIC = RG + "/providers/Microsoft.Logic/workflows/wf"
INT_ADF = RG + "/providers/Microsoft.DataFactory/factories/df"
INT_APIM = RG + "/providers/Microsoft.ApiManagement/service/apim"


class TestIntegration:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_logic_workflows(self, mock_request):
        wf = {
            "name": "wf",
            "properties": {
                "state": "Enabled",
                "definition": {
                    "triggers": {"manual": {}},
                    "actions": {
                        "Call": {"inputs": {"headers": {"Authorization": "Bearer x"}}}
                    },
                },
            },
        }
        mock_request.return_value = MockResponse(200, {"value": [wf]})
        result = self.adapter.execute(
            "azure.logic_apps.list_workflows",
            {"subscription_id": "sub-1", "top": 5},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Logic/workflows")
        assert kwargs["params"] == {"api-version": "2019-05-01", "$top": 5}
        w = result["workflows"][0]
        assert (w["state"], w["trigger_names"], w["action_names"]) == (
            "Enabled",
            ["manual"],
            ["Call"],
        )
        assert "Bearer x" not in json.dumps(result)

        mock_request.return_value = MockResponse(200, wf)
        result = self.adapter.execute(
            "azure.logic_apps.get_workflow", {**INT_ARGS, "workflow_name": "wf"}, CREDS
        )
        assert _req(mock_request)[1].endswith(INT_LOGIC)
        assert result["workflow"]["name"] == "wf"

        mock_request.return_value = MockResponse(200)
        for cap, action in (
            ("disable_workflow", "disable"),
            ("enable_workflow", "enable"),
        ):
            result = self.adapter.execute(
                f"azure.logic_apps.{cap}", {**INT_ARGS, "workflow_name": "wf"}, CREDS
            )
            method, url, _ = _req(mock_request)
            assert method == "POST"
            assert url.endswith(INT_LOGIC + "/" + action)
            assert result["status"] == action + "d"

    @patch("adapter.requests.Session.request")
    def test_logic_runs_and_triggers(self, mock_request):
        args = {**INT_ARGS, "workflow_name": "wf"}
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "r1",
                        "properties": {
                            "status": "Failed",
                            "trigger": {"name": "manual"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.logic_apps.list_runs", {**args, "status": "Failed", "top": 10}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(INT_LOGIC + "/runs")
        assert kwargs["params"]["$filter"] == "status eq 'Failed'"
        assert result["runs"][0]["trigger_name"] == "manual"

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.logic_apps.list_runs", {**args, "status": "x' or 1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

        mock_request.return_value = MockResponse(
            200,
            {
                "name": "r1",
                "properties": {"status": "Failed", "error": {"message": "boom"}},
            },
        )
        result = self.adapter.execute(
            "azure.logic_apps.get_run", {**args, "run_name": "r1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(INT_LOGIC + "/runs/r1")
        assert result["run"]["error_message"] == "boom"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.logic_apps.cancel_run", {**args, "run_name": "r1"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/runs/r1/cancel")) == ("POST", True)

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "daily",
                        "properties": {
                            "state": "Enabled",
                            "recurrence": {"frequency": "Day", "interval": 1},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.logic_apps.list_triggers", args, CREDS)
        assert _req(mock_request)[1].endswith(INT_LOGIC + "/triggers")
        assert result["triggers"][0]["recurrence_frequency"] == "Day"

        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.logic_apps.run_trigger", {**args, "trigger_name": "daily"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/triggers/daily/run")) == ("POST", True)
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_data_factory_pipelines_and_runs(self, mock_request):
        args = {**INT_ARGS, "factory_name": "df"}
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "df", "properties": {"version": "2018-06-01"}}]}
        )
        result = self.adapter.execute(
            "azure.data_factory.list_factories", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.DataFactory/factories")
        assert kwargs["params"]["api-version"] == "2018-06-01"
        assert result["factories"][0]["version"] == "2018-06-01"

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "copy",
                        "properties": {
                            "parameters": {"day": {"type": "String"}},
                            "activities": [{}, {}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.data_factory.list_pipelines", args, CREDS)
        assert _req(mock_request)[1].endswith(INT_ADF + "/pipelines")
        p = result["pipelines"][0]
        assert (p["parameters"], p["activity_count"]) == (["day"], 2)

        mock_request.return_value = MockResponse(200, {"runId": "run-1"})
        result = self.adapter.execute(
            "azure.data_factory.create_pipeline_run",
            {**args, "pipeline_name": "copy", "parameters": {"day": "2026-10-01"}},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(INT_ADF + "/pipelines/copy/createRun")) == (
            "POST",
            True,
        )
        assert kwargs["json"] == {"day": "2026-10-01"}
        assert result["run_id"] == "run-1"

        run = {
            "runId": "run-1",
            "status": "InProgress",
            "invokedBy": {"name": "Manual"},
        }
        mock_request.return_value = MockResponse(200, run)
        result = self.adapter.execute(
            "azure.data_factory.get_pipeline_run", {**args, "run_id": "run-1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(INT_ADF + "/pipelineruns/run-1")
        assert result["run"]["invoked_by"] == "Manual"

        mock_request.return_value = MockResponse(
            200, {"value": [run], "continuationToken": "next"}
        )
        result = self.adapter.execute(
            "azure.data_factory.query_pipeline_runs",
            {
                **args,
                "last_updated_after": "2026-10-01T00:00Z",
                "last_updated_before": "2026-10-02T00:00Z",
                "pipeline_name": "copy",
                "status": "Failed",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(INT_ADF + "/queryPipelineRuns")) == ("POST", True)
        assert kwargs["json"]["filters"] == [
            {"operand": "PipelineName", "operator": "Equals", "values": ["copy"]},
            {"operand": "Status", "operator": "Equals", "values": ["Failed"]},
        ]
        assert result["continuation_token"] == "next"
        assert result["runs"][0]["status"] == "InProgress"

        with pytest.raises(ExecutionError):
            self.adapter.execute("azure.data_factory.query_pipeline_runs", args, CREDS)

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.data_factory.cancel_pipeline_run",
            {**args, "run_id": "run-1", "recursive": True},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith("/pipelineruns/run-1/cancel")) == ("POST", True)
        assert kwargs["params"]["isRecursive"] == "true"

    @patch("adapter.requests.Session.request")
    def test_data_factory_triggers(self, mock_request):
        args = {**INT_ARGS, "factory_name": "df"}
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "nightly",
                        "properties": {
                            "type": "ScheduleTrigger",
                            "runtimeState": "Started",
                            "pipelines": [
                                {"pipelineReference": {"referenceName": "copy"}}
                            ],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.data_factory.list_triggers", args, CREDS)
        assert _req(mock_request)[1].endswith(INT_ADF + "/triggers")
        assert result["triggers"][0]["pipelines"] == ["copy"]

        mock_request.return_value = MockResponse(200)
        for action in ("start", "stop"):
            self.adapter.execute(
                f"azure.data_factory.{action}_trigger",
                {**args, "trigger_name": "nightly"},
                CREDS,
            )
            method, url, _ = _req(mock_request)
            assert (method, url.endswith(f"/triggers/nightly/{action}")) == (
                "POST",
                True,
            )

    @patch("adapter.requests.Session.request")
    def test_api_management(self, mock_request):
        args = {**INT_ARGS, "service_name": "apim"}
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "apim",
                        "sku": {"name": "Developer", "capacity": 1},
                        "properties": {"gatewayUrl": "https://apim.azure-api.net"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.api_management.list_services", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.ApiManagement/service")
        assert kwargs["params"]["api-version"] == "2022-08-01"
        assert result["services"][0]["gateway_url"] == "https://apim.azure-api.net"

        mock_request.return_value = MockResponse(200, {"name": "apim"})
        self.adapter.execute("azure.api_management.get_service", args, CREDS)
        assert _req(mock_request)[1].endswith(INT_APIM)

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "echo", "properties": {"path": "echo"}}]}
        )
        result = self.adapter.execute(
            "azure.api_management.list_apis", {**args, "top": 3}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(INT_APIM + "/apis")
        assert kwargs["params"]["$top"] == 3
        assert result["apis"][0]["path"] == "echo"

        mock_request.return_value = MockResponse(200, {"name": "echo"})
        self.adapter.execute(
            "azure.api_management.get_api", {**args, "api_id": "echo"}, CREDS
        )
        assert _req(mock_request)[1].endswith(INT_APIM + "/apis/echo")

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "get",
                        "properties": {"method": "GET", "urlTemplate": "/x"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.api_management.list_operations", {**args, "api_id": "echo"}, CREDS
        )
        assert _req(mock_request)[1].endswith("/apis/echo/operations")
        assert result["operations"][0]["url_template"] == "/x"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.api_management.delete_api",
            {**args, "api_id": "echo", "delete_revisions": True},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(INT_APIM + "/apis/echo")) == ("DELETE", True)
        assert kwargs["headers"]["If-Match"] == "*"
        assert kwargs["params"]["deleteRevisions"] == "true"

    @patch("adapter.requests.Session.request")
    def test_api_management_children_drop_secrets(self, mock_request):
        args = {**INT_ARGS, "service_name": "apim"}
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "starter", "properties": {"state": "published"}}]},
        )
        result = self.adapter.execute("azure.api_management.list_products", args, CREDS)
        assert _req(mock_request)[1].endswith(INT_APIM + "/products")
        assert result["products"][0]["state"] == "published"

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "s1",
                        "properties": {
                            "state": "active",
                            "primaryKey": "pk-secret",
                            "secondaryKey": "sk-secret",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.api_management.list_subscriptions", args, CREDS
        )
        assert _req(mock_request)[1].endswith(INT_APIM + "/subscriptions")
        assert result["subscriptions"][0]["state"] == "active"
        assert "secret" not in json.dumps(result)

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "b1",
                        "properties": {
                            "url": "https://api.example",
                            "credentials": {"header": {"x-key": ["hidden-secret"]}},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.api_management.list_backends", args, CREDS)
        assert _req(mock_request)[1].endswith(INT_APIM + "/backends")
        assert result["backends"][0]["url"] == "https://api.example"
        assert "secret" not in json.dumps(result)


# --- Operations (Automation, Backup, CDN and Front Door, analytics) ---

OPS_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1"}
OPS_AA = RG + "/providers/Microsoft.Automation/automationAccounts/aa"
OPS_RSV = RG + "/providers/Microsoft.RecoveryServices/vaults/v1"
OPS_ITEM = OPS_RSV + "/backupFabrics/Azure/protectionContainers/c1/protectedItems/vm;x"
OPS_CDN = RG + "/providers/Microsoft.Cdn/profiles/p1"


class TestOperations:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_automation_accounts_and_runbooks(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "aa", "properties": {"sku": {"name": "Basic"}}}]}
        )
        result = self.adapter.execute(
            "azure.automation.list_accounts", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Automation/automationAccounts")
        assert kwargs["params"]["api-version"] == "2023-11-01"
        assert result["accounts"][0]["sku"] == "Basic"

        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "rb", "properties": {"runbookType": "PowerShell"}}]},
        )
        result = self.adapter.execute(
            "azure.automation.list_runbooks", {**OPS_ARGS, "account_name": "aa"}, CREDS
        )
        assert _req(mock_request)[1].endswith(OPS_AA + "/runbooks")
        assert result["runbooks"][0]["runbook_type"] == "PowerShell"

    @patch("adapter.requests.Session.request")
    def test_automation_jobs(self, mock_request):
        args = {**OPS_ARGS, "account_name": "aa"}
        mock_request.return_value = MockResponse(
            201,
            {
                "name": "job-1",
                "properties": {"status": "New", "runbook": {"name": "rb"}},
            },
        )
        result = self.adapter.execute(
            "azure.automation.start_runbook",
            {
                **args,
                "runbook_name": "rb",
                "parameters": {"count": 3},
                "run_on": "hybrid",
                "job_name": "job-1",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(OPS_AA + "/jobs/job-1")) == ("PUT", True)
        assert kwargs["json"] == {
            "properties": {
                "runbook": {"name": "rb"},
                "parameters": {"count": "3"},
                "runOn": "hybrid",
            }
        }
        assert result["job"]["runbook"] == "rb"

        mock_request.return_value = MockResponse(200)
        result = self.adapter.execute(
            "azure.automation.start_runbook", {**args, "runbook_name": "rb"}, CREDS
        )
        generated = _req(mock_request)[1].rsplit("/", 1)[1]
        assert len(generated) == 36
        assert result["job"]["name"] == generated

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "job-1", "properties": {"status": "Failed"}}]}
        )
        result = self.adapter.execute(
            "azure.automation.list_jobs", {**args, "runbook_name": "o'neil"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(OPS_AA + "/jobs")
        assert kwargs["params"]["$filter"] == "properties/runbook/name eq 'o''neil'"
        assert result["jobs"][0]["status"] == "Failed"

        mock_request.return_value = MockResponse(
            200, {"name": "job-1", "properties": {"exception": "boom"}}
        )
        result = self.adapter.execute(
            "azure.automation.get_job", {**args, "job_name": "job-1"}, CREDS
        )
        assert result["job"]["exception"] == "boom"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.automation.stop_job", {**args, "job_name": "job-1"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/jobs/job-1/stop")) == ("POST", True)

        mock_request.return_value = MockResponse(
            200,
            {"value": [{"properties": {"streamType": "Output", "summary": "done"}}]},
        )
        result = self.adapter.execute(
            "azure.automation.list_job_streams",
            {**args, "job_name": "job-1", "stream_type": "Output"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith("/jobs/job-1/streams")
        assert kwargs["params"]["$filter"] == "properties/streamType eq 'Output'"
        assert result["streams"][0]["summary"] == "done"

    @patch("adapter.requests.Session.request")
    def test_backup_vaults_and_items(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "v1", "sku": {"name": "RS0"}}]}
        )
        result = self.adapter.execute(
            "azure.backup.list_vaults", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.RecoveryServices/vaults")
        assert kwargs["params"]["api-version"] == "2024-04-01"
        assert result["vaults"][0]["sku"] == "RS0"

        args = {**OPS_ARGS, "vault_name": "v1"}
        mock_request.return_value = MockResponse(200, {"name": "v1"})
        self.adapter.execute("azure.backup.get_vault", args, CREDS)
        assert _req(mock_request)[1].endswith(OPS_RSV)

        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "daily", "properties": {"protectedItemsCount": 4}}]},
        )
        result = self.adapter.execute(
            "azure.backup.list_policies",
            {**args, "backup_management_type": "AzureIaasVM"},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(OPS_RSV + "/backupPolicies")
        assert kwargs["params"]["$filter"] == "backupManagementType eq 'AzureIaasVM'"
        assert result["policies"][0]["protected_items_count"] == 4

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": OPS_ITEM,
                        "properties": {
                            "friendlyName": "vm1",
                            "lastBackupStatus": "Healthy",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.backup.list_protected_items", args, CREDS)
        assert _req(mock_request)[1].endswith(OPS_RSV + "/backupProtectedItems")
        assert result["protected_items"][0]["last_backup_status"] == "Healthy"

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.backup.list_policies",
                {**args, "backup_management_type": "x' or '1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_backup_points_trigger_and_jobs(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "rp1",
                        "properties": {
                            "recoveryPointTime": "2026-10-01T00:00:00Z",
                            "recoveryPointTierDetails": [{"type": "InstantRP"}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.backup.list_recovery_points", {"protected_item_id": OPS_ITEM}, CREDS
        )
        assert _req(mock_request)[1].endswith(OPS_ITEM + "/recoveryPoints")
        assert result["recovery_points"][0]["tier_type"] == "InstantRP"

        mock_request.return_value = MockResponse(202)
        result = self.adapter.execute(
            "azure.backup.trigger_backup",
            {"protected_item_id": OPS_ITEM, "expiry_time": "2026-12-01T00:00:00Z"},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(OPS_ITEM + "/backup")) == ("POST", True)
        assert kwargs["json"] == {
            "properties": {
                "objectType": "IaasVMBackupRequest",
                "recoveryPointExpiryTimeInUTC": "2026-12-01T00:00:00Z",
            }
        }
        assert result["status"] == "accepted"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.backup.trigger_backup", {"protected_item_id": OPS_RSV}, CREDS
            )

        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "j1", "properties": {"operation": "Backup"}}]},
        )
        result = self.adapter.execute(
            "azure.backup.list_jobs",
            {
                **OPS_ARGS,
                "vault_name": "v1",
                "status": "Failed",
                "backup_management_type": "AzureIaasVM",
            },
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(OPS_RSV + "/backupJobs")
        assert kwargs["params"]["$filter"] == (
            "backupManagementType eq 'AzureIaasVM' and status eq 'Failed'"
        )
        assert result["jobs"][0]["operation"] == "Backup"

    @patch("adapter.requests.Session.request")
    def test_cdn_and_front_door(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "p1", "sku": {"name": "Standard_AzureFrontDoor"}}]},
        )
        result = self.adapter.execute(
            "azure.cdn.list_profiles", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Cdn/profiles")
        assert kwargs["params"]["api-version"] == "2024-02-01"
        assert result["profiles"][0]["sku"] == "Standard_AzureFrontDoor"

        args = {**OPS_ARGS, "profile_name": "p1"}
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "e1", "properties": {"hostName": "e1.azureedge.net"}}]},
        )
        result = self.adapter.execute("azure.cdn.list_endpoints", args, CREDS)
        assert _req(mock_request)[1].endswith(OPS_CDN + "/endpoints")
        assert result["endpoints"][0]["host_name"] == "e1.azureedge.net"

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.cdn.purge_endpoint",
            {**args, "endpoint_name": "e1", "content_paths": ["/*"]},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(OPS_CDN + "/endpoints/e1/purge")) == ("POST", True)
        assert kwargs["json"] == {"contentPaths": ["/*"]}

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.cdn.purge_endpoint",
                {**args, "endpoint_name": "e1", "content_paths": ["img/*"]},
                CREDS,
            )

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "fd", "properties": {"enabledState": "Enabled"}}]}
        )
        result = self.adapter.execute("azure.cdn.list_afd_endpoints", args, CREDS)
        assert _req(mock_request)[1].endswith(OPS_CDN + "/afdEndpoints")
        assert result["endpoints"][0]["enabled_state"] == "Enabled"

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.cdn.purge_afd_endpoint",
            {
                **args,
                "endpoint_name": "fd",
                "content_paths": ["/index.html"],
                "domains": ["www.example.com"],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert url.endswith(OPS_CDN + "/afdEndpoints/fd/purge")
        assert kwargs["json"]["domains"] == ["www.example.com"]

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "www",
                        "properties": {
                            "hostName": "www.example.com",
                            "validationProperties": {"validationToken": "tok-secret"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.cdn.list_custom_domains", args, CREDS)
        assert _req(mock_request)[1].endswith(OPS_CDN + "/customDomains")
        assert result["custom_domains"][0]["host_name"] == "www.example.com"
        assert "tok-secret" not in json.dumps(result)

    @patch("adapter.requests.Session.request")
    def test_analytics_workspaces(self, mock_request):
        cases = (
            (
                "azure.synapse.list_workspaces",
                "Microsoft.Synapse/workspaces",
                "2021-06-01",
            ),
            (
                "azure.databricks.list_workspaces",
                "Microsoft.Databricks/workspaces",
                "2024-05-01",
            ),
            (
                "azure.batch.list_accounts",
                "Microsoft.Batch/batchAccounts",
                "2024-02-01",
            ),
            (
                "azure.machine_learning.list_workspaces",
                "Microsoft.MachineLearningServices/workspaces",
                "2024-04-01",
            ),
        )
        for cap, provider, version in cases:
            mock_request.return_value = MockResponse(200, {"value": [{"name": "w"}]})
            result = self.adapter.execute(cap, {"subscription_id": "sub-1"}, CREDS)
            _, url, kwargs = _req(mock_request)
            assert url.endswith(SUB + "/providers/" + provider)
            assert kwargs["params"]["api-version"] == version
            assert next(iter(result.values()))[0]["name"] == "w"

    @patch("adapter.requests.Session.request")
    def test_analytics_children(self, mock_request):
        ws = {**OPS_ARGS, "workspace_name": "syn"}
        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "dw", "properties": {"status": "Online"}}]}
        )
        result = self.adapter.execute("azure.synapse.list_sql_pools", ws, CREDS)
        assert _req(mock_request)[1].endswith(
            RG + "/providers/Microsoft.Synapse/workspaces/syn/sqlPools"
        )
        assert result["sql_pools"][0]["status"] == "Online"

        mock_request.return_value = MockResponse(202)
        for action in ("pause", "resume"):
            self.adapter.execute(
                f"azure.synapse.{action}_sql_pool", {**ws, "sql_pool_name": "dw"}, CREDS
            )
            method, url, _ = _req(mock_request)
            assert (method, url.endswith(f"/sqlPools/dw/{action}")) == ("POST", True)

        mock_request.return_value = MockResponse(
            200,
            {"value": [{"name": "pool", "properties": {"currentDedicatedNodes": 3}}]},
        )
        result = self.adapter.execute(
            "azure.batch.list_pools", {**OPS_ARGS, "account_name": "ba"}, CREDS
        )
        assert _req(mock_request)[1].endswith("/batchAccounts/ba/pools")
        assert result["pools"][0]["current_dedicated_nodes"] == 3

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "cpu",
                        "properties": {
                            "computeType": "AmlCompute",
                            "properties": {"vmSize": "STANDARD_DS3_V2"},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.machine_learning.list_computes",
            {**OPS_ARGS, "workspace_name": "ml"},
            CREDS,
        )
        assert _req(mock_request)[1].endswith("/workspaces/ml/computes")
        assert result["computes"][0]["vm_size"] == "STANDARD_DS3_V2"


# --- RBAC custom roles and PIM, log and activity alert rules, cost exports ---


class TestIdentityAlertsCostExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_custom_roles(self, mock_request):
        guid = "11111111-2222-3333-4444-555555555555"
        mock_request.return_value = MockResponse(
            201,
            {
                "id": SUB
                + "/providers/Microsoft.Authorization/roleDefinitions/"
                + guid,
                "name": guid,
                "properties": {"roleName": "VM Operator", "type": "CustomRole"},
            },
        )
        result = self.adapter.execute(
            "azure.rbac.create_role_definition",
            {
                "role_name": "VM Operator",
                "assignable_scopes": [SUB],
                "actions": ["Microsoft.Compute/virtualMachines/start/action"],
                "role_definition_name": guid,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(
            SUB + "/providers/Microsoft.Authorization/roleDefinitions/" + guid
        )
        assert kwargs["params"]["api-version"] == "2022-04-01"
        props = kwargs["json"]["properties"]
        assert props["type"] == "CustomRole"
        assert props["assignableScopes"] == [SUB]
        assert props["permissions"][0]["actions"] == [
            "Microsoft.Compute/virtualMachines/start/action"
        ]
        assert result["role_definition"]["role_name"] == "VM Operator"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.rbac.create_role_definition",
                {
                    "role_name": "x",
                    "assignable_scopes": [SUB],
                    "role_definition_name": "no",
                },
                CREDS,
            )

        mock_request.return_value = MockResponse(200)
        role_id = SUB + "/providers/Microsoft.Authorization/roleDefinitions/" + guid
        self.adapter.execute(
            "azure.rbac.delete_role_definition", {"role_definition_id": role_id}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith(role_id)) == ("DELETE", True)

    @patch("adapter.requests.Session.request")
    def test_deny_assignments_and_pim(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "id": "d1",
                        "properties": {
                            "denyAssignmentName": "managed-app",
                            "permissions": [{"actions": ["*/write"]}],
                            "principals": [{"id": "everyone"}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.rbac.list_deny_assignments", {"scope": SUB}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            SUB + "/providers/Microsoft.Authorization/denyAssignments"
        )
        d = result["deny_assignments"][0]
        assert (d["name"], d["actions"], d["principals"]) == (
            "managed-app",
            ["*/write"],
            ["everyone"],
        )

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "e1",
                        "properties": {"principalId": "me", "status": "Provisioned"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.rbac.list_eligible_roles", {"scope": SUB, "mine_only": True}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(
            "/providers/Microsoft.Authorization/roleEligibilityScheduleInstances"
        )
        assert kwargs["params"] == {
            "api-version": "2020-10-01",
            "$filter": "asTarget()",
        }
        assert result["eligible_roles"][0]["principal_id"] == "me"

        mock_request.return_value = MockResponse(200, {"value": []})
        result = self.adapter.execute(
            "azure.rbac.list_active_role_schedules", {"scope": SUB}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith("/roleAssignmentScheduleInstances")
        assert "$filter" not in kwargs["params"]
        assert result["active_roles"] == []

    @patch("adapter.requests.Session.request")
    def test_activate_eligible_role(self, mock_request):
        role = SUB + "/providers/Microsoft.Authorization/roleDefinitions/r1"
        mock_request.return_value = MockResponse(
            201, {"id": "req", "name": "n", "properties": {"status": "Provisioned"}}
        )
        result = self.adapter.execute(
            "azure.rbac.activate_eligible_role",
            {
                "scope": SUB,
                "role_definition_id": role,
                "principal_id": "me",
                "justification": "incident 42",
                "duration": "PT2H",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert "/roleAssignmentScheduleRequests/" in url
        props = kwargs["json"]["properties"]
        assert props["requestType"] == "SelfActivate"
        assert props["scheduleInfo"]["expiration"] == {
            "type": "AfterDuration",
            "duration": "PT2H",
        }
        assert result["request"]["status"] == "Provisioned"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.rbac.activate_eligible_role",
                {
                    "scope": SUB,
                    "role_definition_id": role,
                    "principal_id": "me",
                    "justification": "x",
                    "duration": "P30D",
                },
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_create_log_alert_rule(self, mock_request):
        ws = RG + "/providers/Microsoft.OperationalInsights/workspaces/w"
        ag = RG + "/providers/Microsoft.Insights/actionGroups/ops"
        mock_request.return_value = MockResponse(
            200, {"name": "errors", "properties": {"severity": 1, "enabled": True}}
        )
        result = self.adapter.execute(
            "azure.monitor.create_log_alert_rule",
            {
                "subscription_id": "sub-1",
                "resource_group": "rg-1",
                "rule_name": "errors",
                "location": "eastus",
                "scope_resource_id": ws,
                "query": "AppExceptions",
                "threshold": 10,
                "severity": 1,
                "action_group_ids": [ag],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(
            RG + "/providers/Microsoft.Insights/scheduledQueryRules/errors"
        )
        assert kwargs["params"]["api-version"] == "2023-12-01"
        body = kwargs["json"]
        assert (body["kind"], body["location"]) == ("LogAlert", "eastus")
        crit = body["properties"]["criteria"]["allOf"][0]
        assert (crit["query"], crit["threshold"], crit["operator"]) == (
            "AppExceptions",
            10,
            "GreaterThan",
        )
        assert body["properties"]["actions"]["actionGroups"] == [ag]
        assert result["log_alert_rule"]["severity"] == 1

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.monitor.create_log_alert_rule",
                {
                    "subscription_id": "sub-1",
                    "resource_group": "rg-1",
                    "rule_name": "errors",
                    "location": "eastus",
                    "scope_resource_id": ws,
                    "query": "AppExceptions",
                    "window_size": "1h",
                },
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_create_activity_log_alert_rule(self, mock_request):
        ag = RG + "/providers/Microsoft.Insights/actionGroups/ops"
        mock_request.return_value = MockResponse(
            200, {"name": "vm-deletes", "properties": {"enabled": True}}
        )
        result = self.adapter.execute(
            "azure.monitor.create_activity_log_alert_rule",
            {
                "subscription_id": "sub-1",
                "resource_group": "rg-1",
                "rule_name": "vm-deletes",
                "scope": SUB,
                "category": "Administrative",
                "operation_name": "Microsoft.Compute/virtualMachines/delete",
                "action_group_ids": [ag],
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert url.endswith(
            RG + "/providers/Microsoft.Insights/activityLogAlerts/vm-deletes"
        )
        assert kwargs["params"]["api-version"] == "2020-10-01"
        body = kwargs["json"]
        assert body["location"] == "Global"
        assert body["properties"]["condition"]["allOf"] == [
            {"field": "category", "equals": "Administrative"},
            {
                "field": "operationName",
                "equals": "Microsoft.Compute/virtualMachines/delete",
            },
        ]
        assert body["properties"]["actions"]["actionGroups"] == [{"actionGroupId": ag}]
        assert (
            result["activity_log_alert_rule"]["conditions"][0]["equals"]
            == "Administrative"
        )

    @patch("adapter.requests.Session.request")
    def test_cost_export_create_delete(self, mock_request):
        sa = RG + "/providers/Microsoft.Storage/storageAccounts/sa"
        mock_request.return_value = MockResponse(
            201,
            {
                "name": "daily",
                "properties": {
                    "schedule": {"recurrence": "Daily", "status": "Active"},
                    "deliveryInfo": {"destination": {"container": "costs"}},
                },
            },
        )
        result = self.adapter.execute(
            "azure.cost.create_export",
            {
                "scope": SUB,
                "export_name": "daily",
                "from_date": "2026-11-01T00:00:00Z",
                "to_date": "2027-11-01T00:00:00Z",
                "storage_account_id": sa,
                "container": "costs",
                "root_folder_path": "exports",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (
            method,
            url.endswith(SUB + "/providers/Microsoft.CostManagement/exports/daily"),
        ) == (
            "PUT",
            True,
        )
        props = kwargs["json"]["properties"]
        assert props["deliveryInfo"]["destination"] == {
            "resourceId": sa,
            "container": "costs",
            "rootFolderPath": "exports",
        }
        assert props["schedule"]["recurrencePeriod"]["from"] == "2026-11-01T00:00:00Z"
        assert props["definition"] == {"type": "ActualCost", "timeframe": "MonthToDate"}
        assert result["export"]["destination_container"] == "costs"

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.cost.delete_export", {"scope": SUB, "export_name": "daily"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/exports/daily")) == ("DELETE", True)

    @patch("adapter.requests.Session.request")
    def test_reservations_and_savings_plans(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "o1",
                        "properties": {
                            "displayName": "VM RI",
                            "term": "P1Y",
                            "reservations": [{"id": "/r/1"}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.cost.list_reservation_orders", {}, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith("/providers/Microsoft.Capacity/reservationOrders")
        assert kwargs["params"]["api-version"] == "2022-11-01"
        o = result["reservation_orders"][0]
        assert (o["term"], o["reservation_ids"]) == ("P1Y", ["/r/1"])

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "s1",
                        "sku": {"name": "Compute_Savings_Plan"},
                        "properties": {"term": "P3Y"},
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.cost.list_savings_plan_orders", {}, CREDS)
        assert _req(mock_request)[1].endswith(
            "/providers/Microsoft.BillingBenefits/savingsPlanOrders"
        )
        assert result["savings_plan_orders"][0]["sku"] == "Compute_Savings_Plan"


# --- Disk encryption, capacity, galleries, VPN gateways, network policies ---

CN_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1"}


class TestComputeNetworkExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_compute_lists(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "des",
                        "properties": {
                            "encryptionType": "EncryptionAtRestWithCustomerKey",
                            "activeKey": {
                                "keyUrl": "https://kv.vault.azure.net/keys/k/1"
                            },
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.disk_encryption_sets.list", {"subscription_id": "sub-1"}, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(SUB + "/providers/Microsoft.Compute/diskEncryptionSets")
        assert kwargs["params"]["api-version"] == "2023-10-02"
        assert result["disk_encryption_sets"][0]["key_url"].endswith("/keys/k/1")

        mock_request.return_value = MockResponse(
            200, {"value": [{"name": "crg", "zones": ["1"]}]}
        )
        result = self.adapter.execute(
            "azure.capacity_reservation_groups.list", CN_ARGS, CREDS
        )
        assert _req(mock_request)[1].endswith(
            RG + "/providers/Microsoft.Compute/capacityReservationGroups"
        )
        assert result["capacity_reservation_groups"][0]["zones"] == ["1"]

    @patch("adapter.requests.Session.request")
    def test_update_vmss(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"name": "ss", "sku": {"name": "Standard_D4s_v5"}, "properties": {}},
        )
        result = self.adapter.execute(
            "azure.vm_scale_sets.update",
            {
                **CN_ARGS,
                "scale_set_name": "ss",
                "sku_name": "Standard_D4s_v5",
                "upgrade_mode": "Rolling",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PATCH"
        assert url.endswith(
            RG + "/providers/Microsoft.Compute/virtualMachineScaleSets/ss"
        )
        assert kwargs["json"] == {
            "sku": {"name": "Standard_D4s_v5"},
            "properties": {"upgradePolicy": {"mode": "Rolling"}},
        }
        assert result["scale_set"]["sku"] == "Standard_D4s_v5"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.vm_scale_sets.update", {**CN_ARGS, "scale_set_name": "ss"}, CREDS
            )

    @patch("adapter.requests.Session.request")
    def test_create_image_version(self, mock_request):
        vm = RG + "/providers/Microsoft.Compute/virtualMachines/golden"
        mock_request.return_value = MockResponse(
            201,
            {"name": "1.0.0", "properties": {"storageProfile": {"source": {"id": vm}}}},
        )
        result = self.adapter.execute(
            "azure.galleries.create_image_version",
            {
                **CN_ARGS,
                "gallery_name": "g",
                "image_name": "ubuntu",
                "version_name": "1.0.0",
                "location": "eastus",
                "source_id": vm,
                "target_regions": ["eastus", "westus"],
                "replica_count": 2,
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith("/galleries/g/images/ubuntu/versions/1.0.0")
        assert kwargs["params"]["api-version"] == "2023-07-03"
        body = kwargs["json"]
        assert body["properties"]["storageProfile"]["source"] == {"id": vm}
        assert body["properties"]["publishingProfile"]["targetRegions"][1] == {
            "name": "westus",
            "regionalReplicaCount": 2,
        }
        assert result["image_version"]["source_id"] == vm

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.galleries.create_image_version",
                {
                    **CN_ARGS,
                    "gallery_name": "g",
                    "image_name": "ubuntu",
                    "version_name": "latest",
                    "location": "eastus",
                    "source_id": vm,
                },
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_vnet_gateways_and_connections(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "gw",
                        "properties": {"gatewayType": "Vpn", "sku": {"name": "VpnGw1"}},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.virtual_network_gateways.list", CN_ARGS, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(RG + "/providers/Microsoft.Network/virtualNetworkGateways")
        assert kwargs["params"]["api-version"] == "2024-01-01"
        assert result["gateways"][0]["sku"] == "VpnGw1"

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.virtual_network_gateways.reset",
            {**CN_ARGS, "gateway_name": "gw"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/virtualNetworkGateways/gw/reset")) == (
            "POST",
            True,
        )

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "s2s",
                        "properties": {
                            "connectionStatus": "Connected",
                            "sharedKey": "psk-secret",
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.virtual_network_gateways.list_connections", CN_ARGS, CREDS
        )
        assert _req(mock_request)[1].endswith(
            RG + "/providers/Microsoft.Network/connections"
        )
        assert result["connections"][0]["connection_status"] == "Connected"
        assert "psk-secret" not in json.dumps(result)

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.virtual_network_gateways.list",
                {"subscription_id": "sub-1"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_network_security_lists(self, mock_request):
        cases = (
            ("azure.express_route_circuits.list", "expressRouteCircuits", "circuits"),
            ("azure.firewall_policies.list", "firewallPolicies", "firewall_policies"),
            (
                "azure.waf_policies.list",
                "ApplicationGatewayWebApplicationFirewallPolicies",
                "waf_policies",
            ),
            (
                "azure.ddos_protection_plans.list",
                "ddosProtectionPlans",
                "ddos_protection_plans",
            ),
            (
                "azure.private_link_services.list",
                "privateLinkServices",
                "private_link_services",
            ),
        )
        for cap, collection, key in cases:
            mock_request.return_value = MockResponse(200, {"value": [{"name": "x"}]})
            result = self.adapter.execute(cap, {"subscription_id": "sub-1"}, CREDS)
            assert _req(mock_request)[1].endswith(
                SUB + "/providers/Microsoft.Network/" + collection
            )
            assert result[key][0]["name"] == "x"

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "er",
                        "properties": {
                            "serviceKey": "skey-secret",
                            "serviceProviderProperties": {"bandwidthInMbps": 1000},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.express_route_circuits.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert result["circuits"][0]["bandwidth_mbps"] == 1000
        assert "skey-secret" not in json.dumps(result)

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "waf",
                        "properties": {
                            "policySettings": {"mode": "Prevention"},
                            "customRules": [{}, {}],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.waf_policies.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert result["waf_policies"][0]["custom_rule_count"] == 2

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "pls",
                        "properties": {
                            "alias": "pls.guid.eastus.azure.privatelinkservice",
                            "privateEndpointConnections": [
                                {
                                    "id": "c1",
                                    "properties": {
                                        "privateLinkServiceConnectionState": {
                                            "status": "Pending"
                                        }
                                    },
                                }
                            ],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.private_link_services.list", {"subscription_id": "sub-1"}, CREDS
        )
        assert result["private_link_services"][0]["connections"] == [
            {"id": "c1", "status": "Pending"}
        ]


# --- App Service plans and slots, ACR tasks, AKS maintenance, container writes ---

AC_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1"}
AC_SITE = RG + "/providers/Microsoft.Web/sites/app"
AC_ACR = RG + "/providers/Microsoft.ContainerRegistry/registries/acr"


class TestAppServiceContainerExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_app_service_plan_get_and_scale(self, mock_request):
        plan = {
            "name": "plan",
            "location": "eastus",
            "kind": "linux",
            "sku": {"name": "B1", "tier": "Basic", "capacity": 1, "family": "B"},
            "properties": {"reserved": True, "numberOfSites": 2},
        }
        mock_request.return_value = MockResponse(200, plan)
        result = self.adapter.execute(
            "azure.app_service_plans.get", {**AC_ARGS, "plan_name": "plan"}, CREDS
        )
        assert _req(mock_request)[1].endswith(
            RG + "/providers/Microsoft.Web/serverfarms/plan"
        )
        assert result["app_service_plan"]["number_of_sites"] == 2

        scaled = {**plan, "sku": {"name": "P1v3", "capacity": 3}}
        mock_request.side_effect = [MockResponse(200, plan), MockResponse(200, scaled)]
        result = self.adapter.execute(
            "azure.app_service_plans.scale",
            {**AC_ARGS, "plan_name": "plan", "sku_name": "P1v3", "capacity": 3},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert kwargs["json"]["sku"] == {"name": "P1v3", "capacity": 3}
        assert kwargs["json"]["properties"] == {"reserved": True}
        assert kwargs["json"]["location"] == "eastus"
        assert result["app_service_plan"]["sku"] == "P1v3"

    @patch("adapter.requests.Session.request")
    def test_web_app_delete_and_slots(self, mock_request):
        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.web_apps.delete",
            {**AC_ARGS, "name": "app", "delete_empty_plan": False},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(AC_SITE)) == ("DELETE", True)
        assert kwargs["params"]["deleteEmptyServerFarm"] == "false"

        site = {
            "id": AC_SITE,
            "location": "eastus",
            "properties": {"serverFarmId": "/plan"},
        }
        mock_request.side_effect = [
            MockResponse(404),
            MockResponse(200, site),
            MockResponse(200, {"name": "app/staging"}),
        ]
        result = self.adapter.execute(
            "azure.web_apps.create_slot",
            {**AC_ARGS, "name": "app", "slot": "staging", "clone_settings": True},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(AC_SITE + "/slots/staging")) == ("PUT", True)
        assert kwargs["json"] == {
            "location": "eastus",
            "properties": {
                "serverFarmId": "/plan",
                "cloneInfo": {"sourceWebAppId": AC_SITE},
            },
        }
        assert result["slot"]["name"] == "app/staging"

        mock_request.side_effect = [MockResponse(200, {"name": "app/staging"})]
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.web_apps.create_slot",
                {**AC_ARGS, "name": "app", "slot": "staging"},
                CREDS,
            )
        assert "already exists" in str(exc.value)

        mock_request.side_effect = None
        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.web_apps.delete_slot",
            {**AC_ARGS, "name": "app", "slot": "staging"},
            CREDS,
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith("/slots/staging")) == ("DELETE", True)

    @patch("adapter.requests.Session.request")
    def test_acr_tasks_and_runs(self, mock_request):
        args = {**AC_ARGS, "registry_name": "acr"}
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "build",
                        "properties": {
                            "status": "Enabled",
                            "trigger": {"sourceTriggers": [{}], "timerTriggers": []},
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.container_registry.list_tasks", args, CREDS
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(AC_ACR + "/tasks")
        assert kwargs["params"]["api-version"] == "2019-06-01-preview"
        assert result["tasks"][0]["trigger_types"] == ["sourceTriggers"]

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "properties": {
                            "runId": "ca1",
                            "status": "Succeeded",
                            "outputImages": [{"repository": "api", "tag": "1.0"}],
                        }
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.container_registry.list_runs",
            {**args, "status": "Succeeded", "top": 5},
            CREDS,
        )
        _, url, kwargs = _req(mock_request)
        assert url.endswith(AC_ACR + "/runs")
        assert kwargs["params"]["$filter"] == "Status eq 'Succeeded'"
        assert result["runs"][0]["output_images"] == ["api:1.0"]

        mock_request.return_value = MockResponse(
            200, {"properties": {"runId": "ca2", "status": "Queued"}}
        )
        result = self.adapter.execute(
            "azure.container_registry.run_task", {**args, "task_name": "build"}, CREDS
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(AC_ACR + "/scheduleRun")) == ("POST", True)
        assert kwargs["json"] == {
            "type": "TaskRunRequest",
            "taskId": AC_ACR + "/tasks/build",
        }
        assert result["run_id"] == "ca2"

    @patch("adapter.requests.Session.request")
    def test_aks_maintenance(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "default",
                        "properties": {"timeInWeek": [{"day": "Sunday"}]},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "azure.aks.list_maintenance_configurations",
            {**AC_ARGS, "cluster_name": "aks"},
            CREDS,
        )
        assert _req(mock_request)[1].endswith(
            "/managedClusters/aks/maintenanceConfigurations"
        )
        assert (
            result["maintenance_configurations"][0]["time_in_week"][0]["day"]
            == "Sunday"
        )

    @patch("adapter.requests.Session.request")
    def test_container_app_update(self, mock_request):
        app = {
            "name": "api",
            "properties": {
                "template": {
                    "containers": [
                        {"name": "api", "image": "acr.io/api:1"},
                        {"name": "sidecar", "image": "acr.io/sc:1"},
                    ],
                    "scale": {"minReplicas": 0, "maxReplicas": 3},
                }
            },
        }
        mock_request.side_effect = [MockResponse(200, app), MockResponse(202)]
        result = self.adapter.execute(
            "azure.container_apps.update",
            {**AC_ARGS, "app_name": "api", "image": "acr.io/api:2", "max_replicas": 5},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith("/Microsoft.App/containerApps/api")) == (
            "PATCH",
            True,
        )
        template = kwargs["json"]["properties"]["template"]
        assert template["containers"][0]["image"] == "acr.io/api:2"
        assert template["containers"][1]["image"] == "acr.io/sc:1"
        assert template["scale"] == {"minReplicas": 0, "maxReplicas": 5}
        assert result["max_replicas"] == 5

        mock_request.side_effect = [MockResponse(200, app)]
        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.container_apps.update",
                {**AC_ARGS, "app_name": "api", "image": "x", "container_name": "nope"},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_container_instance_create(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "name": "demo",
                "properties": {
                    "osType": "Linux",
                    "containers": [{"name": "demo", "properties": {"image": "nginx"}}],
                },
            },
        )
        result = self.adapter.execute(
            "azure.container_instances.create",
            {
                **AC_ARGS,
                "group_name": "demo",
                "location": "eastus",
                "image": "nginx",
                "ports": [80],
                "public_ip": True,
                "dns_name_label": "demo-x",
                "environment": {"MODE": "prod"},
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(
            RG + "/providers/Microsoft.ContainerInstance/containerGroups/demo"
        )
        props = kwargs["json"]["properties"]
        container = props["containers"][0]["properties"]
        assert container["ports"] == [{"port": 80}]
        assert container["environmentVariables"] == [{"name": "MODE", "value": "prod"}]
        assert props["ipAddress"] == {
            "type": "Public",
            "ports": [{"protocol": "TCP", "port": 80}],
            "dnsNameLabel": "demo-x",
        }
        assert result["container_group"]["containers"][0]["image"] == "nginx"

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.container_instances.create",
                {
                    **AC_ARGS,
                    "group_name": "d",
                    "location": "eastus",
                    "image": "x",
                    "ports": [0],
                },
                CREDS,
            )


# --- SQL HA and security, Cosmos throughput, Redis, flexible server writes ---

DB_ARGS = {"subscription_id": "sub-1", "resource_group": "rg-1"}
DB_SQL = RG + "/providers/Microsoft.Sql/servers/sql1"
DB_COSMOS = RG + "/providers/Microsoft.DocumentDB/databaseAccounts/cos"
DB_REDIS = RG + "/providers/Microsoft.Cache/redis/cache"


class TestDatabaseExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_sql_failover_groups(self, mock_request):
        args = {**DB_ARGS, "server_name": "sql1"}
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "fg",
                        "properties": {
                            "replicationRole": "Primary",
                            "partnerServers": [
                                {"id": "/s2", "replicationRole": "Secondary"}
                            ],
                        },
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.sql.list_failover_groups", args, CREDS)
        assert _req(mock_request)[1].endswith(DB_SQL + "/failoverGroups")
        fg = result["failover_groups"][0]
        assert fg["replication_role"] == "Primary"
        assert fg["partner_servers"] == [{"id": "/s2", "role": "Secondary"}]

        mock_request.return_value = MockResponse(202)
        self.adapter.execute(
            "azure.sql.failover_group", {**args, "failover_group_name": "fg"}, CREDS
        )
        method, url, _ = _req(mock_request)
        assert (method, url.endswith(DB_SQL + "/failoverGroups/fg/failover")) == (
            "POST",
            True,
        )

        result = self.adapter.execute(
            "azure.sql.failover_group",
            {**args, "failover_group_name": "fg", "allow_data_loss": True},
            CREDS,
        )
        assert _req(mock_request)[1].endswith("/fg/forceFailoverAllowDataLoss")
        assert result["status"] == "accepted"

    @patch("adapter.requests.Session.request")
    def test_sql_security_reads(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"properties": {"state": "Enabled"}}
        )
        result = self.adapter.execute(
            "azure.sql.get_transparent_data_encryption",
            {**DB_ARGS, "server_name": "sql1", "database_name": "db"},
            CREDS,
        )
        assert _req(mock_request)[1].endswith(
            DB_SQL + "/databases/db/transparentDataEncryption/current"
        )
        assert result["state"] == "Enabled"

        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "state": "Enabled",
                    "retentionDays": 90,
                    "storageAccountAccessKey": "key-secret",
                }
            },
        )
        result = self.adapter.execute(
            "azure.sql.get_auditing_settings", {**DB_ARGS, "server_name": "sql1"}, CREDS
        )
        assert _req(mock_request)[1].endswith(DB_SQL + "/auditingSettings/default")
        assert result["auditing"]["retention_days"] == 90
        assert "key-secret" not in json.dumps(result)

    @patch("adapter.requests.Session.request")
    def test_cosmos_throughput(self, mock_request):
        args = {**DB_ARGS, "account_name": "cos", "database_name": "app"}
        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "resource": {"throughput": 400, "minimumThroughput": "400"}
                }
            },
        )
        result = self.adapter.execute("azure.cosmos_db.get_throughput", args, CREDS)
        _, url, kwargs = _req(mock_request)
        assert url.endswith(DB_COSMOS + "/sqlDatabases/app/throughputSettings/default")
        assert kwargs["params"]["api-version"] == "2024-05-15"
        assert result["throughput"]["throughput"] == 400

        mock_request.return_value = MockResponse(
            200,
            {
                "properties": {
                    "resource": {"autoscaleSettings": {"maxThroughput": 4000}}
                }
            },
        )
        result = self.adapter.execute(
            "azure.cosmos_db.update_throughput",
            {**args, "container_name": "orders", "autoscale_max_throughput": 4000},
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert method == "PUT"
        assert url.endswith(
            "/sqlDatabases/app/containers/orders/throughputSettings/default"
        )
        assert kwargs["json"] == {
            "properties": {"resource": {"autoscaleSettings": {"maxThroughput": 4000}}}
        }
        assert result["throughput"]["autoscale_max_throughput"] == 4000

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.cosmos_db.update_throughput",
                {**args, "throughput": 400, "autoscale_max_throughput": 4000},
                CREDS,
            )

    @patch("adapter.requests.Session.request")
    def test_redis_update_and_rules(self, mock_request):
        args = {**DB_ARGS, "cache_name": "cache"}
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "cache",
                "properties": {
                    "sku": {"name": "Standard", "family": "C", "capacity": 2},
                    "accessKeys": {"primaryKey": "redis-secret"},
                },
            },
        )
        result = self.adapter.execute(
            "azure.redis.update",
            {
                **args,
                "sku_name": "Standard",
                "family": "C",
                "capacity": 2,
                "minimum_tls_version": "1.2",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith(DB_REDIS)) == ("PATCH", True)
        assert kwargs["json"] == {
            "properties": {
                "sku": {"name": "Standard", "family": "C", "capacity": 2},
                "minimumTlsVersion": "1.2",
            }
        }
        assert result["cache"]["capacity"] == 2
        assert "redis-secret" not in json.dumps(result)

        with pytest.raises(ExecutionError):
            self.adapter.execute("azure.redis.update", {**args, "capacity": 1}, CREDS)

        mock_request.return_value = MockResponse(
            200,
            {
                "value": [
                    {
                        "name": "office",
                        "properties": {"startIP": "1.2.3.4", "endIP": "1.2.3.4"},
                    }
                ]
            },
        )
        result = self.adapter.execute("azure.redis.list_firewall_rules", args, CREDS)
        assert _req(mock_request)[1].endswith(DB_REDIS + "/firewallRules")
        assert result["firewall_rules"][0]["start_ip_address"] == "1.2.3.4"

        mock_request.return_value = MockResponse(
            200,
            {
                "name": "office",
                "properties": {"startIP": "1.2.3.4", "endIP": "1.2.3.9"},
            },
        )
        self.adapter.execute(
            "azure.redis.create_firewall_rule",
            {
                **args,
                "rule_name": "office",
                "start_ip_address": "1.2.3.4",
                "end_ip_address": "1.2.3.9",
            },
            CREDS,
        )
        method, url, kwargs = _req(mock_request)
        assert (method, url.endswith("/firewallRules/office")) == ("PUT", True)
        assert kwargs["json"] == {
            "properties": {"startIP": "1.2.3.4", "endIP": "1.2.3.9"}
        }

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "azure.redis.create_firewall_rule",
                {
                    **args,
                    "rule_name": "office",
                    "start_ip_address": "1.2.3.9",
                    "end_ip_address": "1.2.3.4",
                },
                CREDS,
            )

        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "azure.redis.delete_firewall_rule", {**args, "rule_name": "office"}, CREDS
        )
        assert _req(mock_request)[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_flexible_server_create_and_update(self, mock_request):
        for eng, provider, version, mode in (
            ("postgresql", "Microsoft.DBforPostgreSQL", "2022-12-01", "Create"),
            ("mysql", "Microsoft.DBforMySQL", "2023-12-30", "Default"),
        ):
            server = {
                "name": "db1",
                "sku": {"name": "Standard_B1ms", "tier": "Burstable"},
                "properties": {
                    "administratorLoginPassword": "pw-secret",
                    "state": "Ready",
                },
            }
            mock_request.side_effect = [MockResponse(404), MockResponse(200, server)]
            result = self.adapter.execute(
                f"azure.{eng}.create_server",
                {
                    **DB_ARGS,
                    "server_name": "db1",
                    "location": "eastus",
                    "sku_name": "Standard_B1ms",
                    "tier": "Burstable",
                    "administrator_login": "admin1",
                    "administrator_password": "pw-secret",
                    "storage_size_gb": 32,
                },
                CREDS,
            )
            method, url, kwargs = _req(mock_request)
            assert method == "PUT"
            assert url.endswith(RG + f"/providers/{provider}/flexibleServers/db1")
            assert kwargs["params"]["api-version"] == version
            props = kwargs["json"]["properties"]
            assert props["createMode"] == mode
            assert props["storage"] == {"storageSizeGB": 32}
            assert result["server"]["state"] == "Ready"
            assert "pw-secret" not in json.dumps(result)

            mock_request.side_effect = None
            mock_request.return_value = MockResponse(202)
            result = self.adapter.execute(
                f"azure.{eng}.update_server",
                {
                    **DB_ARGS,
                    "server_name": "db1",
                    "sku_name": "Standard_D2ds_v4",
                    "tier": "GeneralPurpose",
                    "backup_retention_days": 14,
                },
                CREDS,
            )
            method, _, kwargs = _req(mock_request)
            assert method == "PATCH"
            assert kwargs["json"] == {
                "sku": {"name": "Standard_D2ds_v4", "tier": "GeneralPurpose"},
                "properties": {"backup": {"backupRetentionDays": 14}},
            }
            assert result["status"] == "accepted"

        mock_request.side_effect = [MockResponse(200, {"name": "db1"})]
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.postgresql.create_server",
                {
                    **DB_ARGS,
                    "server_name": "db1",
                    "location": "eastus",
                    "sku_name": "Standard_B1ms",
                    "tier": "Burstable",
                    "administrator_login": "a",
                    "administrator_password": "p",
                },
                CREDS,
            )
        assert "already exists" in str(exc.value)


class TestPagination:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_key_vault_list_follows_next_link(self, mock_request):
        next_link = "https://v.vault.azure.net:443/keys?api-version=7.4&$skiptoken=abc"
        mock_request.side_effect = [
            MockResponse(
                200, {"value": [{"kid": VAULT + "/keys/a"}], "nextLink": next_link}
            ),
            MockResponse(
                200, {"value": [{"kid": VAULT + "/keys/b"}], "nextLink": None}
            ),
        ]
        result = self.adapter.execute(
            "azure.key_vault.list_keys", {"vault_uri": VAULT}, CREDS
        )
        assert [k["kid"] for k in result["keys"]] == [
            VAULT + "/keys/a",
            VAULT + "/keys/b",
        ]
        method, url, kwargs = _req(mock_request)
        assert method == "GET"
        assert url == next_link
        assert kwargs["headers"]["Authorization"] == "Bearer test-bearer-token"
        assert "truncated" not in result

    @patch("adapter.requests.Session.request")
    def test_arm_list_follows_next_link(self, mock_request):
        path = SUB + "/providers/Microsoft.Authorization/roleDefinitions"
        next_link = "https://management.azure.com" + path + "?$skiptoken=1"
        mock_request.side_effect = [
            MockResponse(200, {"value": [{"id": "r1"}], "nextLink": next_link}),
            MockResponse(200, {"value": [{"id": "r2"}]}),
        ]
        result = self.adapter.execute(
            "azure.rbac.list_role_definitions", {"scope": SUB}, CREDS
        )
        assert [r["id"] for r in result["role_definitions"]] == ["r1", "r2"]
        assert mock_request.call_count == 2
        assert mock_request.call_args_list[1][0][1] == next_link

    @patch("adapter.requests.Session.request")
    def test_next_link_on_other_host_is_rejected(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"value": [{"kid": "k"}], "nextLink": "https://evil.example.com/keys"},
        )
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "azure.key_vault.list_keys", {"vault_uri": VAULT}, CREDS
            )
        assert "unexpected host" in str(exc.value)
        assert mock_request.call_count == 1

    @patch("adapter.requests.Session.request")
    def test_limit_stops_paging(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "value": [{"id": "a"}, {"id": "b"}],
                "nextLink": "https://management.azure.com/next",
            },
        )
        result = self.adapter.execute(
            "azure.resources.list", {"subscription_id": "sub-1", "top": 2}, CREDS
        )
        assert len(result["resources"]) == 2
        assert mock_request.call_count == 1
        assert "truncated" not in result

    @patch("adapter.MAX_LIST_ITEMS", 3)
    @patch("adapter.requests.Session.request")
    def test_item_cap_marks_result_truncated(self, mock_request):
        page = {
            "value": [{"id": "a"}, {"id": "b"}],
            "nextLink": "https://management.azure.com/next",
        }
        mock_request.side_effect = [MockResponse(200, page), MockResponse(200, page)]
        result = self.adapter.execute(
            "azure.rbac.list_role_definitions", {"scope": SUB}, CREDS
        )
        assert len(result["role_definitions"]) == 3
        assert result["truncated"] is True


class TestPathTraversal:
    def setup_method(self):
        self.adapter = _make_adapter()

    ESCAPE = "/../../../../subscriptions/other/resourceGroups/rg2"

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "azure.virtual_machines.deallocate",
                {
                    "subscription_id": "sub-1",
                    "resource_group": "rg",
                    "vm_name": "vm" + ESCAPE + "/providers/Microsoft.Compute/x/vm",
                },
            ),
            (
                "azure.virtual_machines.deallocate",
                {
                    "subscription_id": "sub-1" + ESCAPE,
                    "resource_group": "rg",
                    "vm_name": "vm",
                },
            ),
            (
                "azure.storage_accounts.list_keys",
                {
                    "subscription_id": "sub-1",
                    "resource_group": "..",
                    "account_name": "acct",
                },
            ),
            ("azure.resource_groups.list", {"subscription_id": ".."}),
            (
                "azure.web_apps.stop",
                {"subscription_id": "sub-1", "resource_group": "rg", "name": "a/.."},
            ),
            (
                "azure.rbac.delete_role_assignment",
                {"role_assignment_id": "/subscriptions/s/../../providers/x/ra-1"},
            ),
            (
                "azure.monitor.list_metrics",
                {"resource_uri": "/subscriptions/s/../other", "metricnames": "cpu"},
            ),
            (
                "azure.key_vault.get_secret",
                {"vault_uri": "https://v.vault.azure.net", "secret_name": "../keys/k"},
            ),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_traversal_rejected(self, mock_request, capability, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()
