#!/usr/bin/env python3
"""Regenerate the Python protobuf bindings in constellation_connector/generated/.

Usage:
    python scripts/generate_protos.py

Reads connector.proto from the repository's proto/ directory and
discovery.proto from sdk/python/proto/. Needs grpcio-tools.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PKG_ROOT.parent.parent
OUT_DIR = PKG_ROOT / "constellation_connector" / "generated"

SOURCES = {
    "constellation/connector/v1/connector.proto": REPO_ROOT / "proto" / "connector" / "v1" / "connector.proto",
    "constellation/discovery/v1/discovery.proto": PKG_ROOT / "proto" / "constellation" / "discovery" / "v1" / "discovery.proto",
}


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        include = Path(tmp)
        for name, source in SOURCES.items():
            (include / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, include / name)

        cmd = [
            sys.executable,
            "-m",
            "grpc_tools.protoc",
            f"-I{include}",
            f"--python_out={OUT_DIR}",
            f"--grpc_python_out={OUT_DIR}",
        ] + [str(include / name) for name in SOURCES]
        print(" ".join(cmd))
        result = subprocess.run(cmd)
        if result.returncode != 0:
            return result.returncode

    for name in SOURCES:
        path = OUT_DIR
        for part in Path(name).parts[:-1]:
            path = path / part
            init = path / "__init__.py"
            if not init.exists():
                init.write_text("")
    return 0


if __name__ == "__main__":
    sys.exit(main())
