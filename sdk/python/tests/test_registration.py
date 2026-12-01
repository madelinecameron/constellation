from unittest.mock import MagicMock, patch

from constellation_connector.registration import start_registration


class TestStartRegistration:
    @patch("constellation_connector.registration.grpc.insecure_channel")
    @patch("constellation_connector.registration.discovery_pb2_grpc.DiscoveryServiceStub")
    def test_registers_and_returns_cancel(self, mock_stub_cls, mock_channel):
        mock_client = MagicMock()
        mock_stub_cls.return_value = mock_client
        mock_client.Register.return_value = MagicMock(
            lease_id="lease-1", ttl_seconds=30
        )

        cancel = start_registration(
            discovery_addr="localhost:50052",
            service_name="test-svc",
            service_addr="host:50051",
            tags={"provider": "test"},
            ttl_seconds=30,
        )

        mock_client.Register.assert_called_once()
        assert callable(cancel)

        # Cancel should deregister
        cancel()
        mock_client.Deregister.assert_called_once()

    @patch("constellation_connector.registration.grpc.insecure_channel")
    @patch("constellation_connector.registration.discovery_pb2_grpc.DiscoveryServiceStub")
    def test_registration_failure_returns_noop(self, mock_stub_cls, mock_channel):
        mock_client = MagicMock()
        mock_stub_cls.return_value = mock_client
        mock_client.Register.side_effect = Exception("connection refused")

        cancel = start_registration(
            discovery_addr="localhost:50052",
            service_name="test-svc",
            service_addr="host:50051",
            tags={},
        )

        # Should return a no-op function that doesn't raise
        assert callable(cancel)
        cancel()  # Should not raise
