import threading
import logging
import grpc
from .generated.constellation.discovery.v1 import discovery_pb2, discovery_pb2_grpc

log = logging.getLogger(__name__)


def start_registration(
    discovery_addr, service_name, service_addr, tags, ttl_seconds=30
):
    """Register with the discovery service and begin heartbeating.
    Always returns a callable cancel function (no-op on failure)."""

    def noop():
        pass

    try:
        channel = grpc.insecure_channel(discovery_addr)
        client = discovery_pb2_grpc.DiscoveryServiceStub(channel)
        resp = client.Register(
            discovery_pb2.RegisterRequest(
                name=service_name,
                address=service_addr,
                tags=tags,
                ttl_seconds=ttl_seconds,
            )
        )
    except Exception as e:
        log.warning("service registration failed: %s", e)
        return noop

    lease_id = resp.lease_id
    interval = resp.ttl_seconds / 2
    stop_event = threading.Event()

    def heartbeat_loop():
        while not stop_event.wait(interval):
            try:
                client.Heartbeat(discovery_pb2.HeartbeatRequest(lease_id=lease_id))
            except Exception as e:
                log.warning("heartbeat failed: %s", e)

    thread = threading.Thread(target=heartbeat_loop, daemon=True)
    thread.start()

    def cancel():
        stop_event.set()
        try:
            client.Deregister(discovery_pb2.DeregisterRequest(lease_id=lease_id))
        except Exception:
            pass
        channel.close()

    return cancel
