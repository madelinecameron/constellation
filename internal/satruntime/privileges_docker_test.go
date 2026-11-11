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

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/connectortest"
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
	ctx, cancel := context.WithTimeout(t.Context(), 3*time.Minute)
	defer cancel()
	name := startPrivsepContainer(ctx, t, privsep{mode: "0400"})
	waitContainerReady(ctx, t, name)

	logs, _ := dockerCmd(ctx, "logs", name)
	want := fmt.Sprintf("identity uid=%d gid=%d groups=[] home=/tmp read=open /s/sat-credentials: permission denied", ConnectorUID, ConnectorUID)
	if !strings.Contains(logs, want) {
		t.Errorf("connector identity not %q:\n%s", want, logs)
	}
	top, err := dockerCmd(ctx, "top", name, "-o", "pid,ruid,euid,suid,egid,args")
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
	if out, err := dockerCmd(ctx, "stop", "-t", "10", name); err != nil {
		t.Fatalf("docker stop: %v\n%s", err, out)
	}
	if code, _ := dockerCmd(ctx, "inspect", "-f", "{{.State.ExitCode}}", name); strings.TrimSpace(code) != "0" {
		logs, _ := dockerCmd(ctx, "logs", name)
		t.Errorf("exit code %s after SIGTERM, want 0:\n%s", code, logs)
	}
}

// TestDockerHealthcheckDropsRoot checks that `sat-runtime healthcheck`,
// which docker exec starts as the container's user, root, runs as
// RuntimeUID. The healthcheck is pointed at a listener that never answers,
// so it lives long enough for docker top to see it.
func TestDockerHealthcheckDropsRoot(t *testing.T) {
	ctx, cancel := context.WithTimeout(t.Context(), 3*time.Minute)
	defer cancel()
	name := startPrivsepContainer(ctx, t, privsep{mode: "0400"})
	waitContainerReady(ctx, t, name)

	const silent = "127.0.0.1:8099"
	listener := `import socket
s = socket.create_server(("127.0.0.1", 8099))
held = []
while True:
    held.append(s.accept())
`
	if out, err := dockerCmd(ctx, "exec", "-d", name, "python", "-c", listener); err != nil {
		t.Fatalf("starting listener: %v\n%s", err, out)
	}
	deadline := time.Now().Add(30 * time.Second)
	for {
		if out, err := dockerCmd(ctx, "exec", "-d", "-e", "SAT_LISTEN_ADDR="+silent, name, "/t/sat-runtime", "healthcheck"); err != nil {
			t.Fatalf("docker exec: %v\n%s", err, out)
		}
		time.Sleep(500 * time.Millisecond)
		top, err := dockerCmd(ctx, "top", name, "-o", "pid,ruid,euid,suid,rgid,egid,sgid,args")
		if err != nil {
			t.Fatalf("docker top: %v\n%s", err, top)
		}
		for line := range strings.Lines(top) {
			if !strings.Contains(line, "/t/sat-runtime healthcheck") {
				continue
			}
			ids := strings.Join(strings.Fields(line)[1:7], " ")
			if want := strings.TrimSpace(strings.Repeat(fmt.Sprintf("%d ", RuntimeUID), 6)); ids != want {
				t.Errorf("healthcheck ruid euid suid rgid egid sgid = %q, want %q\n%s", ids, want, top)
			}
			return
		}
		if time.Now().After(deadline) {
			t.Fatalf("never saw the healthcheck running:\n%s", top)
		}
	}
}

// TestDockerRefusesCredentialsTheConnectorCanRead checks that a runtime
// started as root will not run a connector that could read the credentials
// file itself.
func TestDockerRefusesCredentialsTheConnectorCanRead(t *testing.T) {
	ctx, cancel := context.WithTimeout(t.Context(), 3*time.Minute)
	defer cancel()
	name := startPrivsepContainer(ctx, t, privsep{mode: "0444"})

	if out, err := dockerCmd(ctx, "wait", name); err != nil || strings.TrimSpace(out) == "0" {
		logs, _ := dockerCmd(ctx, "logs", name)
		t.Fatalf("runtime exited with %s (%v), want a failure:\n%s", out, err, logs)
	}
	logs, _ := dockerCmd(ctx, "logs", name)
	if !strings.Contains(logs, "readable by the connector") {
		t.Errorf("logs do not say the connector can read the credentials:\n%s", logs)
	}
	if strings.Contains(logs, "identity uid=") {
		t.Errorf("connector started:\n%s", logs)
	}
}

// TestDockerImageHasNoSetuidFiles checks that a connector in a container
// run without no-new-privileges finds no setuid or setgid program to
// regain privileges through.
func TestDockerImageHasNoSetuidFiles(t *testing.T) {
	ctx, cancel := context.WithTimeout(t.Context(), time.Minute)
	defer cancel()
	image := dockerTestImage(ctx, t)
	out, err := dockerCmd(ctx, "run", "--rm", "--name", fmt.Sprintf("privsep-%d", time.Now().UnixNano()),
		"--entrypoint", "find", image, "/", "-xdev", "-perm", "/6000", "-type", "f")
	if err != nil {
		t.Fatalf("find: %v\n%s", err, out)
	}
	if out != "" {
		t.Errorf("setuid or setgid files in %s:\n%s", image, out)
	}
}

// waitContainerReady waits until the runtime in container name reports ready.
func waitContainerReady(ctx context.Context, t *testing.T, name string) {
	t.Helper()
	deadline := time.Now().Add(60 * time.Second)
	for {
		if _, err := dockerCmd(ctx, "exec", name, "/t/sat-runtime", "healthcheck"); err == nil {
			return
		}
		if time.Now().After(deadline) {
			logs, _ := dockerCmd(ctx, "logs", name)
			t.Fatalf("runtime never became ready:\n%s", logs)
		}
		time.Sleep(250 * time.Millisecond)
	}
}

func dockerCmd(ctx context.Context, args ...string) (string, error) {
	out, err := exec.CommandContext(ctx, "docker", args...).CombinedOutput()
	return string(out), err
}

// dockerTestImage returns the sat base image to test, skipping t unless
// Docker tests are enabled and the image is present.
func dockerTestImage(ctx context.Context, t *testing.T) string {
	t.Helper()
	if os.Getenv("SAT_DOCKER_TESTS") == "" {
		t.Skip("set SAT_DOCKER_TESTS=1 to run tests that use Docker")
	}
	image := os.Getenv("SAT_TEST_BASE_IMAGE")
	if image == "" {
		image = "constellation/sat-base:dev"
	}
	if out, err := dockerCmd(ctx, "image", "inspect", image); err != nil {
		t.Skipf("%s is not present: %s", image, out)
	}
	return image
}

// satCaps are the capabilities sat compose gives a sat container.
var satCaps = []string{"SETUID", "SETGID", "SETPCAP", "NET_ADMIN"}

// privsep is how startPrivsepContainer starts a container.
type privsep struct {
	// mode is the credentials file's mode.
	mode string
	// egress is the manifest's egress hosts.
	egress []string
	// caps replaces satCaps when not nil.
	caps []string
	// args are extra docker run arguments, such as -e or --network.
	args []string
	// newPrivileges starts the container without no-new-privileges.
	newPrivileges bool
}

// startPrivsepContainer starts the runtime as root in a container locked
// down the way sat compose does it, with a credentials file owned by
// RuntimeUID with p.mode, and returns the container's name.
func startPrivsepContainer(ctx context.Context, t *testing.T, p privsep) string {
	t.Helper()
	image := dockerTestImage(ctx, t)

	bin := t.TempDir()
	for name, pkg := range map[string]string{"sat-runtime": "../../cmd/sat-runtime", "fakeconnector": "./testdata/fakeconnector"} {
		build := exec.CommandContext(ctx, "go", "build", "-o", filepath.Join(bin, name), pkg)
		build.Env = append(os.Environ(), "CGO_ENABLED=0")
		if out, err := build.CombinedOutput(); err != nil {
			t.Fatalf("building %s: %v\n%s", pkg, err, out)
		}
	}
	yaml := credentialedManifest
	if len(p.egress) > 0 {
		yaml += "egress: [" + strings.Join(p.egress, ", ") + "]\n"
	}
	files := writeSat(t, yaml, []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.", `{"type":"object","properties":{"query":{"type":"string"}}}`),
	}, time.Now().Add(time.Hour))
	dir := filepath.Dir(files.manifest)
	for _, d := range []string{bin, dir} {
		if err := os.Chmod(d, 0o755); err != nil {
			t.Fatal(err)
		}
	}
	if out, err := dockerCmd(ctx, "run", "--rm", "--user", "0", "-v", dir+":/s", "--entrypoint", "sh", image,
		"-c", fmt.Sprintf("chown %d:%d /s/sat-credentials && chmod %s /s/sat-credentials", RuntimeUID, RuntimeUID, p.mode)); err != nil {
		t.Fatalf("chown credentials: %v\n%s", err, out)
	}

	caps := p.caps
	if caps == nil {
		caps = satCaps
	}
	name := fmt.Sprintf("privsep-%d", time.Now().UnixNano())
	args := []string{"run", "-d", "--name", name, "--user", "0", "--cap-drop", "ALL"}
	for _, c := range caps {
		args = append(args, "--cap-add", c)
	}
	if !p.newPrivileges {
		args = append(args, "--security-opt", "no-new-privileges:true")
	}
	args = append(args,
		"--read-only",
		"-v", bin+":/t:ro", "-v", dir+":/s:ro",
		"-e", "SAT_MANIFEST=/s/sat.yaml", "-e", "SAT_LOCK=/s/sat.lock",
		"-e", "SAT_CREDENTIALS_FILE=/s/sat-credentials", "-e", "SAT_CONNECTOR_CMD=/t/fakeconnector",
		"-e", "SAT_AUTH_TOKEN="+testBearer, "-e", "FAKE_READ_FILE=/s/sat-credentials")
	args = append(append(args, p.args...), "--entrypoint", "/t/sat-runtime", image)
	out, err := dockerCmd(ctx, args...)
	if err != nil {
		t.Fatalf("docker run: %v\n%s", err, out)
	}
	t.Cleanup(func() { _, _ = exec.Command("docker", "rm", "--force", name).CombinedOutput() })
	return name
}
