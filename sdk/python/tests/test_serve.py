import json
import os
import subprocess
import sys
from unittest.mock import patch, MagicMock

import pytest


class TestServe:
    @patch("constellation_connector.serve.grpc.server")
    @patch("constellation_connector.serve.health_module.HealthServicer")
    @patch("constellation_connector.serve.start_registration")
    @patch(
        "constellation_connector.serve.connector_pb2_grpc.add_ConnectorServiceServicer_to_server"
    )
    @patch("constellation_connector.serve.health_pb2_grpc.add_HealthServicer_to_server")
    def test_starts_server_on_default_port(
        self,
        mock_add_health,
        mock_add_connector,
        mock_reg,
        mock_health_cls,
        mock_grpc_server,
    ):
        from constellation_connector.serve import serve

        mock_server = MagicMock()
        mock_grpc_server.return_value = mock_server
        # Make wait_for_termination return immediately
        mock_server.wait_for_termination.return_value = None

        adapter = MagicMock()
        caps = [{"capability_id": "test.op", "provider": "test"}]

        env = {"PORT": "9999"}
        with patch.dict(os.environ, env, clear=False):
            # Remove DISCOVERY_ADDR to skip registration
            os.environ.pop("DISCOVERY_ADDR", None)
            os.environ.pop("BIND_HOST", None)
            serve(adapter, caps)

        mock_server.add_insecure_port.assert_called_once_with("[::]:9999")
        mock_server.start.assert_called_once()
        mock_add_connector.assert_called_once()

    @pytest.mark.parametrize(
        "bind_host, address",
        [
            ("127.0.0.1", "127.0.0.1:9999"),
            ("::1", "[::1]:9999"),
            ("[::1]", "[::1]:9999"),
            ("localhost", "localhost:9999"),
            ("", "[::]:9999"),
        ],
    )
    @patch("constellation_connector.serve.grpc.server")
    @patch("constellation_connector.serve.health_module.HealthServicer")
    @patch("constellation_connector.serve.start_registration")
    @patch(
        "constellation_connector.serve.connector_pb2_grpc.add_ConnectorServiceServicer_to_server"
    )
    @patch("constellation_connector.serve.health_pb2_grpc.add_HealthServicer_to_server")
    def test_binds_to_bind_host(
        self,
        mock_add_health,
        mock_add_connector,
        mock_reg,
        mock_health_cls,
        mock_grpc_server,
        bind_host,
        address,
    ):
        from constellation_connector.serve import serve

        mock_server = MagicMock()
        mock_grpc_server.return_value = mock_server
        mock_server.wait_for_termination.return_value = None

        env = {"PORT": "9999", "BIND_HOST": bind_host}
        with patch.dict(os.environ, env, clear=False):
            os.environ.pop("DISCOVERY_ADDR", None)
            serve(MagicMock(), [{"capability_id": "test.op", "provider": "test"}])

        mock_server.add_insecure_port.assert_called_once_with(address)

    @patch("constellation_connector.serve.grpc.server")
    @patch("constellation_connector.serve.health_module.HealthServicer")
    @patch("constellation_connector.serve.start_registration")
    @patch(
        "constellation_connector.serve.connector_pb2_grpc.add_ConnectorServiceServicer_to_server"
    )
    @patch("constellation_connector.serve.health_pb2_grpc.add_HealthServicer_to_server")
    def test_registers_with_discovery_when_configured(
        self,
        mock_add_health,
        mock_add_connector,
        mock_reg,
        mock_health_cls,
        mock_grpc_server,
    ):
        from constellation_connector.serve import serve

        mock_server = MagicMock()
        mock_grpc_server.return_value = mock_server
        mock_server.wait_for_termination.return_value = None
        mock_reg.return_value = MagicMock()

        adapter = MagicMock()
        caps = [{"capability_id": "test.op", "provider": "test"}]

        env = {"PORT": "50051", "DISCOVERY_ADDR": "localhost:50052"}
        with patch.dict(os.environ, env, clear=False):
            serve(adapter, caps, service_name="test-svc", tags={"v": "1"})

        mock_reg.assert_called_once()
        call_kwargs = mock_reg.call_args
        assert call_kwargs[1]["service_name"] == "test-svc"
        assert call_kwargs[1]["discovery_addr"] == "localhost:50052"


class TestPrintCapabilities:
    CAPS = [
        {
            "capability_id": "test.op",
            "provider": "test",
            "description": "Do a thing",
            "parameter_schema": {"type": "object"},
            "required_scopes": ["read"],
            "scope_options": [{"scope": "read", "label": "Read", "default": True}],
        }
    ]
    ROLES = [{"name": "account", "label": "Account"}]

    @patch("constellation_connector.serve.grpc.server")
    @patch("constellation_connector.serve.start_registration")
    @patch("constellation_connector.serve.socket.gethostname")
    def test_prints_capabilities_and_exits_zero(
        self, mock_hostname, mock_reg, mock_grpc_server, capsys
    ):
        from constellation_connector.serve import serve
        from constellation_connector.servicer import ConnectorServicer
        from constellation_connector.generated.constellation.connector.v1 import connector_pb2
        from google.protobuf import json_format

        adapter = MagicMock()
        env = {"DISCOVERY_ADDR": "localhost:50052"}
        with patch.dict(os.environ, env, clear=False):
            with pytest.raises(SystemExit) as exc:
                serve(
                    adapter,
                    self.CAPS,
                    service_name="test-svc",
                    argv=["--print-capabilities"],
                    scope_roles=self.ROLES,
                )

        assert exc.value.code == 0
        out = capsys.readouterr().out
        printed = json_format.Parse(out, connector_pb2.GetCapabilitiesResponse())
        expected = ConnectorServicer(adapter, self.CAPS, self.ROLES).GetCapabilities(
            connector_pb2.GetCapabilitiesRequest(), None
        )
        assert printed == expected
        assert printed.scope_roles[0].name == "account"
        assert printed.capabilities[0].capability_id == "test.op"
        assert printed.capabilities[0].scope_options[0].default is True

        mock_grpc_server.assert_not_called()
        mock_reg.assert_not_called()
        mock_hostname.assert_not_called()
        assert adapter.mock_calls == []

    @patch("constellation_connector.serve.grpc.server")
    def test_reads_flag_from_sys_argv(self, mock_grpc_server, capsys):
        from constellation_connector.serve import serve

        with patch.object(sys, "argv", ["connector", "--print-capabilities"]):
            with pytest.raises(SystemExit) as exc:
                serve(MagicMock(), self.CAPS)

        assert exc.value.code == 0
        assert (
            json.loads(capsys.readouterr().out)["capabilities"][0]["capabilityId"]
            == "test.op"
        )
        mock_grpc_server.assert_not_called()

    @patch("constellation_connector.serve.grpc.server")
    @patch("constellation_connector.serve.start_registration")
    def test_build_failure_exits_nonzero(self, mock_reg, mock_grpc_server, capsys):
        from constellation_connector.serve import serve

        caps = [
            {
                "capability_id": "test.op",
                "provider": "test",
                "parameter_schema": {"x-enum-from": "test.missing"},
            }
        ]
        with pytest.raises(SystemExit) as exc:
            serve(MagicMock(), caps, argv=["--print-capabilities"])

        assert exc.value.code != 0
        captured = capsys.readouterr()
        assert captured.out == ""
        assert "test.missing" in captured.err
        mock_grpc_server.assert_not_called()
        mock_reg.assert_not_called()

    @patch("constellation_connector.serve.grpc.server")
    def test_missing_required_field_exits_nonzero(self, mock_grpc_server, capsys):
        from constellation_connector.serve import serve

        with pytest.raises(SystemExit) as exc:
            serve(MagicMock(), [{"provider": "test"}], argv=["--print-capabilities"])

        assert exc.value.code == 1
        assert "capability_id" in capsys.readouterr().err
        mock_grpc_server.assert_not_called()


CONNECTOR_SCRIPT = """
import socket
import sys

def no_network(*args, **kwargs):
    raise AssertionError("network access attempted")

socket.socket.connect = no_network
socket.socket.bind = no_network
socket.create_connection = no_network

from constellation_connector import serve

caps = [{"capability_id": "test.op", "provider": "test", "parameter_schema": %s}]
serve(object(), caps, service_name="test-svc")
print("serve returned", file=sys.stderr)
sys.exit(42)
"""


class TestPrintCapabilitiesProcess:
    def _run(self, tmp_path, parameter_schema):
        script = tmp_path / "connector.py"
        script.write_text(CONNECTOR_SCRIPT % parameter_schema)
        env = dict(os.environ, DISCOVERY_ADDR="127.0.0.1:1", PORT="1")
        return subprocess.run(
            [sys.executable, str(script), "--print-capabilities"],
            capture_output=True,
            text=True,
            env=env,
            timeout=30,
        )

    def test_exits_zero_with_json_and_no_network(self, tmp_path):
        result = self._run(tmp_path, '{"type": "object"}')

        assert result.returncode == 0, result.stderr
        assert result.stderr == ""
        body = json.loads(result.stdout)
        assert body["capabilities"][0]["capabilityId"] == "test.op"

    def test_build_failure_exits_nonzero_with_stderr(self, tmp_path):
        result = self._run(tmp_path, '{"x-enum-from": "test.missing"}')

        assert result.returncode == 1
        assert result.stdout == ""
        assert "test.missing" in result.stderr
