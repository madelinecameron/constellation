package cli

import (
	"context"
	"os"
	"testing"
	"time"

	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// TestDockerLockMatchesGetCapabilities builds the github connector image if
// it is missing, locks a reference sat from the image's
// --print-capabilities output, then starts the connector and checks the
// hashes of what it serves over gRPC, which is what the runtime checks,
// against the lock.
func TestDockerLockMatchesGetCapabilities(t *testing.T) {
	skipWithoutDocker(t)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Minute)
	defer cancel()
	r := ExecRunner{}
	app := New()
	app.Getenv = func(string) string { return "" }
	dockerTestImage, err := app.ensureConnectorImage(ctx, connectorRef{Svc: "svc-developer-tools", Name: "connector-github"}, false)
	if err != nil {
		t.Fatal(err)
	}
	if dockerTestImage != connectorImage("github") {
		t.Fatalf("image = %s", dockerTestImage)
	}

	m, err := manifest.Load("../../sats/github-issues/sat.yaml")
	if err != nil {
		t.Fatal(err)
	}
	printed, err := printCapabilitiesFromImage(ctx, r, dockerTestImage)
	if err != nil {
		t.Fatal(err)
	}
	offline, err := parseCapabilities(printed)
	if err != nil {
		t.Fatal(err)
	}
	lock, err := buildLock(m, offline)
	if err != nil {
		t.Fatal(err)
	}

	addr, stop, err := startConnector(ctx, r, dockerTestImage)
	if err != nil {
		t.Fatal(err)
	}
	defer stop()
	client, err := connectorclient.Dial(ctx, addr)
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = client.Close() }()
	served, err := client.GetCapabilities(ctx)
	if err != nil {
		t.Fatal(err)
	}
	if len(served) != len(offline) {
		t.Fatalf("served %d capabilities, printed %d", len(served), len(offline))
	}
	for _, d := range served {
		if p := offline[d.GetCapabilityId()]; p.GetParameterSchemaJson() != d.GetParameterSchemaJson() {
			t.Errorf("%s: printed schema differs from served schema", d.GetCapabilityId())
		}
		locked, ok := lock.SchemaSHA256(d.GetCapabilityId())
		if !ok {
			continue
		}
		hash, err := manifest.CapabilityHash(d)
		if err != nil {
			t.Fatal(err)
		}
		if hash != locked {
			t.Errorf("%s: served schema hashes to %s, lock has %s", d.GetCapabilityId(), hash, locked)
		}
	}
}

func skipWithoutDocker(t *testing.T) {
	t.Helper()
	if os.Getenv("SAT_DOCKER_TESTS") == "" {
		t.Skip("set SAT_DOCKER_TESTS=1 to run tests that use Docker")
	}
}
