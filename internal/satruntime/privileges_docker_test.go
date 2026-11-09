package satruntime

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"

	connectorv1 "github.com/clawband/constellation/gen/connector/v1"
	"github.com/clawband/constellation/internal/connectortest"
)

const credentialedManifest = processManifest + `credentials:
  - kind: oauth2
    provider: gmail
    scopes: [https://www.googleapis.com/auth/gmail.modify]
`

// TestDockerPrivilegeSeparation runs the runtime as root in a container
// locked down the way sat compose does it, and checks that the connector
// runs as ConnectorUID without access to the credentials file while the
// runtime serves as RuntimeUID. The runtime is PID 1: an init such as
// docker run --init has no CAP_KILL and could not signal it once it has
// dropped root.
func TestDockerPrivilegeSeparation(t *testing.T) {
	if os.Getenv("SAT_DOCKER_TESTS") == "" {
		t.Skip("set SAT_DOCKER_TESTS=1 to run tests that use Docker")
	}
	image := os.Getenv("SAT_TEST_BASE_IMAGE")
	if image == "" {
		image = "constellation/sat-base:dev"
	}
	ctx, cancel := context.WithTimeout(t.Context(), 3*time.Minute)
	defer cancel()
	docker := func(args ...string) (string, error) {
		out, err := exec.CommandContext(ctx, "docker", args...).CombinedOutput()
		return string(out), err
	}
	if out, err := docker("image", "inspect", image); err != nil {
		t.Skipf("%s is not present: %s", image, out)
	}

	bin := t.TempDir()
	for name, pkg := range map[string]string{"sat-runtime": "../../cmd/sat-runtime", "fakeconnector": "./testdata/fakeconnector"} {
		build := exec.CommandContext(ctx, "go", "build", "-o", filepath.Join(bin, name), pkg)
		build.Env = append(os.Environ(), "CGO_ENABLED=0")
		if out, err := build.CombinedOutput(); err != nil {
			t.Fatalf("building %s: %v\n%s", pkg, err, out)
		}
	}
	files := writeSat(t, credentialedManifest, []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.", `{"type":"object","properties":{"query":{"type":"string"}}}`),
	}, time.Now().Add(time.Hour))
	dir := filepath.Dir(files.manifest)
	for _, d := range []string{bin, dir} {
		if err := os.Chmod(d, 0o755); err != nil {
			t.Fatal(err)
		}
	}
	if out, err := docker("run", "--rm", "--user", "0", "-v", dir+":/s", "--entrypoint", "sh", image,
		"-c", fmt.Sprintf("chown %d:%d /s/sat-credentials && chmod 0400 /s/sat-credentials", RuntimeUID, RuntimeUID)); err != nil {
		t.Fatalf("chown credentials: %v\n%s", err, out)
	}

	name := fmt.Sprintf("review-privsep-%d", time.Now().UnixNano())
	out, err := docker("run", "-d", "--name", name,
		"--user", "0", "--cap-drop", "ALL", "--cap-add", "SETUID", "--cap-add", "SETGID",
		"--security-opt", "no-new-privileges:true", "--read-only",
		"-v", bin+":/t:ro", "-v", dir+":/s:ro",
		"-e", "SAT_MANIFEST=/s/sat.yaml", "-e", "SAT_LOCK=/s/sat.lock",
		"-e", "SAT_CREDENTIALS_FILE=/s/sat-credentials", "-e", "SAT_CONNECTOR_CMD=/t/fakeconnector",
		"-e", "SAT_AUTH_TOKEN=fake-bearer", "-e", "FAKE_READ_FILE=/s/sat-credentials",
		"--entrypoint", "/t/sat-runtime", image)
	if err != nil {
		t.Fatalf("docker run: %v\n%s", err, out)
	}
	t.Cleanup(func() { _, _ = exec.Command("docker", "rm", "--force", name).CombinedOutput() })

	deadline := time.Now().Add(60 * time.Second)
	for {
		if _, err := docker("exec", name, "/t/sat-runtime", "healthcheck"); err == nil {
			break
		}
		if time.Now().After(deadline) {
			logs, _ := docker("logs", name)
			t.Fatalf("runtime never became ready:\n%s", logs)
		}
		time.Sleep(250 * time.Millisecond)
	}

	logs, _ := docker("logs", name)
	want := fmt.Sprintf("identity uid=%d gid=%d groups=[] read=open /s/sat-credentials: permission denied", ConnectorUID, ConnectorUID)
	if !strings.Contains(logs, want) {
		t.Errorf("connector identity not %q:\n%s", want, logs)
	}
	top, err := docker("top", name, "-o", "pid,ruid,euid,suid,egid,args")
	if err != nil {
		t.Fatalf("docker top: %v\n%s", err, top)
	}
	var runtime string
	for line := range strings.Lines(top) {
		if strings.Contains(line, "/t/sat-runtime") && !strings.Contains(line, "healthcheck") {
			runtime = strings.Join(strings.Fields(line)[1:5], " ")
		}
	}
	if wantIDs := fmt.Sprintf("%d %d %d %d", ConnectorUID, RuntimeUID, RuntimeUID, RuntimeUID); runtime != wantIDs {
		t.Errorf("runtime ruid euid suid egid = %q, want %q\n%s", runtime, wantIDs, top)
	}

	// The runtime must still be able to signal the connector it no longer
	// shares a user with.
	if out, err := docker("stop", "-t", "10", name); err != nil {
		t.Fatalf("docker stop: %v\n%s", err, out)
	}
	if code, _ := docker("inspect", "-f", "{{.State.ExitCode}}", name); strings.TrimSpace(code) != "0" {
		logs, _ := docker("logs", name)
		t.Errorf("exit code %s after SIGTERM, want 0:\n%s", code, logs)
	}
}
