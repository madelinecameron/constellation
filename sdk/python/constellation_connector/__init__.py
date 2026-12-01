import os
import sys

# Add the generated directory to sys.path so that protobuf imports
# (e.g. "from constellation.connector.v1 import connector_pb2") resolve correctly.
_generated_dir = os.path.join(os.path.dirname(__file__), "generated")
if _generated_dir not in sys.path:
    sys.path.insert(0, _generated_dir)

from .adapter import (
    Adapter,
    DESTRUCTIVE_PROBE,
    NETWORK_ERROR,
    NO_VERIFY_METHOD,
    probe_verify,
)
from .errors import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from .http import HTTPClient, path_segment
from .oauth import OAuth2Client, OAuth2Token, from_credentials
from . import annotations, scrub
from .serve import serve

__all__ = [
    # annotations
    "annotations",
    # adapter
    "Adapter",
    "probe_verify",
    "DESTRUCTIVE_PROBE",
    "NETWORK_ERROR",
    "NO_VERIFY_METHOD",
    # errors
    "ExecutionError",
    "UPSTREAM_ERROR",
    "INVALID_TOKEN",
    "RATE_LIMITED",
    "BAD_REQUEST",
    "NOT_FOUND",
    # http
    "HTTPClient",
    "path_segment",
    # oauth
    "OAuth2Client",
    "OAuth2Token",
    "from_credentials",
    # scrub
    "scrub",
    # serve
    "serve",
]
