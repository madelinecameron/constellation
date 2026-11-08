#!/usr/bin/env python3
"""Regenerate Python protobuf bindings from the sibling clawband proto tree.

Usage:
    python scripts/generate_protos.py

Expects the clawband repo to be checked out as a sibling directory:
    <parent>/clawband/proto/clawband/<service>/v1/*.proto
    <parent>/connector-python/  (this repo)

Writes to clawband_connector/generated/.
"""

import os
import subprocess
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent.parent
REPO_PARENT = PKG_ROOT.parent
DEFAULT_PROTO_ROOT = REPO_PARENT / "clawband" / "proto"
PROTO_ROOT = Path(os.environ.get("CLAWBAND_PROTO_ROOT", DEFAULT_PROTO_ROOT))
OUT_DIR = PKG_ROOT / "clawband_connector" / "generated"

PROTOS = [
    "clawband/connector/v1/connector.proto",
    "clawband/discovery/v1/discovery.proto",
]


def main() -> int:
    if not PROTO_ROOT.exists():
        print(f"error: proto root not found: {PROTO_ROOT}", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "-m",
        "grpc_tools.protoc",
        f"-I{PROTO_ROOT}",
        f"--python_out={OUT_DIR}",
        f"--grpc_python_out={OUT_DIR}",
    ] + [str(PROTO_ROOT / p) for p in PROTOS]

    print(" ".join(cmd))
    result = subprocess.run(cmd)
    if result.returncode != 0:
        return result.returncode

    # Ensure __init__.py files exist on every package path.
    for proto in PROTOS:
        parts = Path(proto).parts[:-1]
        path = OUT_DIR
        for part in parts:
            path = path / part
            init = path / "__init__.py"
            if not init.exists():
                init.write_text("")
    root_init = OUT_DIR / "__init__.py"
    if not root_init.exists():
        root_init.write_text("")

    print("Proto generation complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
