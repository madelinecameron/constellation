import os
import socket
import sys
import logging

import grpc
from concurrent import futures
from google.protobuf import json_format
from grpc_health.v1 import health as health_module
from grpc_health.v1 import health_pb2, health_pb2_grpc

from .servicer import ConnectorServicer
from .registration import start_registration
from .generated.constellation.connector.v1 import connector_pb2, connector_pb2_grpc

log = logging.getLogger(__name__)

PRINT_CAPABILITIES_FLAG = "--print-capabilities"


def print_capabilities(adapter, capabilities, scope_roles=None):
    """Write the GetCapabilitiesResponse as protobuf JSON to stdout.
    Returns the process exit code."""
    try:
        response = ConnectorServicer(
            adapter, capabilities, scope_roles
        ).GetCapabilities(connector_pb2.GetCapabilitiesRequest(), None)
        output = json_format.MessageToJson(response)
    except Exception as e:  # noqa: BLE001 — any build failure must exit non-zero
        print(f"print-capabilities: {e}", file=sys.stderr)
        return 1
    print(output)
    return 0


def serve(
    adapter,
    capabilities,
    service_name=None,
    tags=None,
    ttl_seconds=30,
    argv=None,
    scope_roles=None,
):
    """Start a connector gRPC server with health check and service discovery.
    Reads PORT, BIND_HOST (default all interfaces) and DISCOVERY_ADDR from
    environment variables.

    With --print-capabilities in argv (default sys.argv), prints the
    capabilities as JSON and exits instead of serving.

    scope_roles is the connector's SCOPE_ROLES list, sent with the
    capabilities so x-scope annotations name declared roles."""
    if argv is None:
        argv = sys.argv[1:]
    if PRINT_CAPABILITIES_FLAG in argv:
        sys.exit(print_capabilities(adapter, capabilities, scope_roles))

    logging.basicConfig(level=logging.INFO)
    port = os.environ.get("PORT", "50051")
    host = os.environ.get("BIND_HOST") or "::"
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"

    def cancel():
        pass

    # Service discovery registration
    discovery_addr = os.environ.get("DISCOVERY_ADDR")
    if discovery_addr and service_name:
        hostname = socket.gethostname()
        cancel = start_registration(
            discovery_addr=discovery_addr,
            service_name=service_name,
            service_addr=f"{hostname}:{port}",
            tags=tags or {},
            ttl_seconds=ttl_seconds,
        )

    # gRPC server
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    connector_pb2_grpc.add_ConnectorServiceServicer_to_server(
        ConnectorServicer(adapter, capabilities, scope_roles), server
    )

    health = health_module.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health, server)
    health.set("", health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port(f"{host}:{port}")
    server.start()
    log.info("%s listening on %s:%s", service_name or "connector", host, port)

    try:
        server.wait_for_termination()
    finally:
        cancel()
