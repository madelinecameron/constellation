#!/bin/bash
# Connector verification script
# Run after a polecat completes connector work to validate compliance.
# Usage: verify_connector.sh <connector-dir>
# Exit 0 = pass, Exit 1 = fail

set -e
DIR="${1:-.}"
ERRORS=0

echo "🔍 Verifying connector at $DIR"

# 1. Check for shared package usage (must not reimplement shell)
echo ""
echo "=== Checking shared package usage ==="

# Python connectors
if ls "$DIR"/*.py >/dev/null 2>&1 || ls "$DIR"/**/*.py >/dev/null 2>&1; then
    echo "  Language: Python"

    # Must import from clawband_connector
    if grep -rq "from clawband_connector import\|import clawband_connector" "$DIR"; then
        echo "  ✓ Uses clawband_connector package"
    else
        echo "  ✗ FAIL: Does not import from clawband_connector"
        ERRORS=$((ERRORS + 1))
    fi

    # Must NOT implement own gRPC server
    if grep -rq "grpc.server\|add_insecure_port\|grpc_health\|ServiceServicer" "$DIR" --include="*.py" | grep -v "test_\|_test\.\|node_modules\|\.pyc" 2>/dev/null; then
        # Check if it's in non-test, non-package files
        GRPC_FILES=$(grep -rl "grpc.server\|add_insecure_port\|ServiceServicer" "$DIR" --include="*.py" | grep -v "test_\|_test\.\|venv\|site-packages" || true)
        if [ -n "$GRPC_FILES" ]; then
            echo "  ✗ FAIL: Reimplements gRPC server in: $GRPC_FILES"
            ERRORS=$((ERRORS + 1))
        fi
    else
        echo "  ✓ No gRPC reimplementation detected"
    fi

    # Must use serve() from package
    if grep -rq "from clawband_connector import serve\|clawband_connector.serve" "$DIR"; then
        echo "  ✓ Uses serve() from shared package"
    else
        echo "  ⚠ WARNING: Does not use serve() — may be using custom entry point"
    fi

    # requirements.txt must reference GitHub URL
    REQ_FILE=$(find "$DIR" -name "requirements.txt" -maxdepth 2 | head -1)
    if [ -n "$REQ_FILE" ]; then
        if grep -q "github.com/clawband/connector-python" "$REQ_FILE"; then
            echo "  ✓ requirements.txt uses GitHub URL"
        elif grep -q "clawband-connector" "$REQ_FILE"; then
            echo "  ✗ FAIL: requirements.txt uses PyPI name instead of GitHub URL"
            ERRORS=$((ERRORS + 1))
        fi
    fi
fi

# Go connectors
if ls "$DIR"/*.go >/dev/null 2>&1 || ls "$DIR"/**/*.go >/dev/null 2>&1; then
    echo "  Language: Go"

    # Must import connector-golang
    if grep -rq "github.com/clawband/connector-golang" "$DIR" --include="*.go"; then
        echo "  ✓ Uses connector-golang package"
    else
        echo "  ✗ FAIL: Does not import from connector-golang"
        ERRORS=$((ERRORS + 1))
    fi

    # Must NOT have old pkg/adapter references
    if grep -rq "github.com/clawband/pkg/" "$DIR" --include="*.go"; then
        echo "  ✗ FAIL: Uses deprecated github.com/clawband/pkg/ imports"
        ERRORS=$((ERRORS + 1))
    else
        echo "  ✓ No deprecated pkg/ imports"
    fi

    # Must use clawband/clawband for proto, not clawband/proto
    if grep -rq '"github.com/clawband/proto' "$DIR" --include="*.go" | grep -v "clawband/clawband/proto\|clawband/clawband/gen" 2>/dev/null; then
        echo "  ✗ FAIL: Uses old github.com/clawband/proto import path"
        ERRORS=$((ERRORS + 1))
    fi
fi

# JavaScript connectors
if ls "$DIR"/*.js >/dev/null 2>&1 || ls "$DIR"/**/*.js >/dev/null 2>&1; then
    echo "  Language: JavaScript"

    if grep -rq "@clawband/connector\|clawband/connector-js" "$DIR" --include="*.js" --include="package.json"; then
        echo "  ✓ Uses @clawband/connector package"
    else
        echo "  ✗ FAIL: Does not use @clawband/connector"
        ERRORS=$((ERRORS + 1))
    fi

    # Must NOT implement own gRPC server
    if grep -rq "new grpc.Server\|grpc.ServerCredentials" "$DIR" --include="*.js" | grep -v "node_modules\|test\|spec" 2>/dev/null; then
        echo "  ✗ FAIL: Reimplements gRPC server"
        ERRORS=$((ERRORS + 1))
    else
        echo "  ✓ No gRPC reimplementation detected"
    fi

    # package.json must reference GitHub
    PKG_FILE=$(find "$DIR" -name "package.json" -maxdepth 2 -not -path "*/node_modules/*" | head -1)
    if [ -n "$PKG_FILE" ]; then
        if grep -q "github:clawband/connector-js\|clawband/connector-js" "$PKG_FILE"; then
            echo "  ✓ package.json uses GitHub reference"
        elif grep -q "@clawband/connector" "$PKG_FILE"; then
            echo "  ✗ FAIL: package.json uses npm registry instead of GitHub URL"
            ERRORS=$((ERRORS + 1))
        fi
    fi
fi

# 2. Check structure
echo ""
echo "=== Checking project structure ==="

# Must have a Dockerfile
DOCKERFILE=$(find "$DIR" -name "Dockerfile" -maxdepth 2 | head -1)
if [ -n "$DOCKERFILE" ]; then
    echo "  ✓ Dockerfile exists"
else
    echo "  ✗ FAIL: No Dockerfile found"
    ERRORS=$((ERRORS + 1))
fi

# Must have tests
TEST_FILES=$(find "$DIR" -name "test_*" -o -name "*_test.*" -o -name "*.test.*" -o -name "*.spec.*" | grep -v node_modules | head -5)
if [ -n "$TEST_FILES" ]; then
    echo "  ✓ Test files found"
else
    echo "  ✗ FAIL: No test files found"
    ERRORS=$((ERRORS + 1))
fi

# 3. Check for proto/gRPC leakage into adapter
echo ""
echo "=== Checking adapter purity ==="

ADAPTER_DIR=$(find "$DIR" -type d -name "adapter" -maxdepth 3 | head -1)
if [ -n "$ADAPTER_DIR" ]; then
    if grep -rq "import.*protobuf\|import.*proto\|import.*grpc\|from.*grpc\|from.*proto\|from.*_pb2" "$ADAPTER_DIR" --include="*.py" --include="*.go" --include="*.js" 2>/dev/null; then
        echo "  ✗ FAIL: Adapter imports protobuf/gRPC (must be pure business logic)"
        ERRORS=$((ERRORS + 1))
    else
        echo "  ✓ Adapter has no proto/gRPC imports"
    fi
else
    # Python connectors may use adapter.py instead of adapter/
    ADAPTER_FILE=$(find "$DIR" -name "adapter.py" -maxdepth 2 | head -1)
    if [ -n "$ADAPTER_FILE" ]; then
        if grep -q "import.*protobuf\|import.*_pb2\|import.*grpc\|from.*grpc\|from.*protobuf\|from.*_pb2" "$ADAPTER_FILE"; then
            echo "  ✗ FAIL: adapter.py imports protobuf/gRPC"
            ERRORS=$((ERRORS + 1))
        else
            echo "  ✓ adapter.py has no proto/gRPC imports"
        fi
    fi
fi

# Summary
echo ""
echo "=== Result ==="
if [ $ERRORS -eq 0 ]; then
    echo "✅ PASS — connector is compliant"
    exit 0
else
    echo "❌ FAIL — $ERRORS error(s) found"
    exit 1
fi
