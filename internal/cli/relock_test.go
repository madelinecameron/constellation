package cli

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/manifest"
)

// TestRelockReferenceSats rewrites the sat.lock of every sat committed
// under sats/ from the connector images already built. It runs only with
// SAT_RELOCK=1; use make relock.
func TestRelockReferenceSats(t *testing.T) {
	if os.Getenv("SAT_RELOCK") != "1" {
		t.Skip("set SAT_RELOCK=1, or run make relock")
	}
	out, err := exec.Command("git", "ls-files", "--full-name", "../../sats/*/sat.yaml").Output()
	if err != nil {
		t.Fatal(err)
	}
	for _, rel := range strings.Fields(string(out)) {
		path := filepath.Join("../..", rel)
		dir := filepath.Dir(path)
		m, err := manifest.Load(path)
		if err != nil {
			t.Fatalf("%s: %v", path, err)
		}
		image := connectorImage(m.Connector.Name)
		caps, err := exec.Command("docker", "run", "--rm", "--network", "none", "--entrypoint", "python", image, "main.py", "--print-capabilities").Output()
		if err != nil {
			t.Fatalf("%s: %s: %v", dir, image, err)
		}
		decls, err := parseCapabilities(caps)
		if err != nil {
			t.Fatalf("%s: %v", dir, err)
		}
		l, err := buildLock(m, decls)
		if err != nil {
			t.Fatalf("%s: %v", dir, err)
		}
		if err := manifest.WriteLock(filepath.Join(dir, "sat.lock"), l); err != nil {
			t.Fatal(err)
		}
		t.Logf("relocked %s", dir)
	}
}
