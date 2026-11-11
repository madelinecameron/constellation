package cli

import (
	"context"
	"os"
	"path/filepath"
	"testing"
	"time"

	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/manifest"
)

const dockerTestImage = "constellation/sat-github-issues:verify"

// TestDockerLockMatchesGetCapabilities locks a reference sat from a real
// image, then starts the connector and checks the hashes of what it serves
// over gRPC, which is what the runtime checks, against the lock.
func TestDockerLockMatchesGetCapabilities(t *testing.T) {
	if os.Getenv("SAT_DOCKER_TESTS") == "" {
		t.Skip("set SAT_DOCKER_TESTS=1 to run tests that use Docker")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Minute)
	defer cancel()
	r := ExecRunner{}
	if _, err := r.Run(ctx, "", "docker", "image", "inspect", dockerTestImage); err != nil {
		t.Skipf("%s is not present: %v", dockerTestImage, err)
	}

	src, err := os.ReadFile("../../sats/github-issues/sat.yaml")
	if err != nil {
		t.Fatal(err)
	}
	dir := satDir(t, string(src))
	app := New()
	if code := app.Run(ctx, []string{"lock", dir, "--image", dockerTestImage}); code != ExitOK {
		t.Fatalf("lock exit = %d", code)
	}
	if code := app.Run(ctx, []string{"lock", dir, "--image", dockerTestImage, "--check"}); code != ExitOK {
		t.Fatalf("lock --check exit = %d", code)
	}
	lock, err := manifest.LoadLock(filepath.Join(dir, "sat.lock"))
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
		hash, err := manifest.SchemaHash([]byte(d.GetParameterSchemaJson()))
		if err != nil {
			t.Fatal(err)
		}
		if hash != locked {
			t.Errorf("%s: served schema hashes to %s, lock has %s", d.GetCapabilityId(), hash, locked)
		}
	}
}
