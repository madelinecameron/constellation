package satruntime

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/connectortest"
)

var fakeConnectorBin, satRuntimeBin string

func TestMain(m *testing.M) {
	dir, err := os.MkdirTemp("", "fakeconnector")
	if err != nil {
		panic(err)
	}
	fakeConnectorBin = filepath.Join(dir, "fakeconnector")
	satRuntimeBin = filepath.Join(dir, "sat-runtime")
	for bin, pkg := range map[string]string{fakeConnectorBin: "./testdata/fakeconnector", satRuntimeBin: "../../cmd/sat-runtime"} {
		build := exec.Command("go", "build", "-o", bin, pkg)
		build.Stderr = os.Stderr
		if err := build.Run(); err != nil {
			panic(fmt.Sprintf("building %s: %v", pkg, err))
		}
	}
	code := m.Run()
	_ = os.RemoveAll(dir)
	os.Exit(code)
}

const processManifest = `name: demo
version: 0.1.0
connector:
  svc: svc-demo
  name: connector-demo
  provider: demo
  image: example.com/connector-demo:1
capabilities:
  - name: demo.list_items
    effect: read
`

const testBearer = "fake-bearer-0123456789abcdef01234567"

func freePort(t *testing.T) string {
	t.Helper()
	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = lis.Close() }()
	return strconv.Itoa(lis.Addr().(*net.TCPAddr).Port)
}

// startRun runs the runtime against the fake connector binary with extra
// environment for it. It returns once the MCP listener is open.
func startRun(t *testing.T, reap bool, env ...string) (chan<- os.Signal, <-chan error, string, *syncBuffer) {
	t.Helper()
	decls := []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.", `{"type":"object","properties":{"query":{"type":"string"}}}`),
	}
	files := writeSat(t, processManifest, decls, time.Time{})
	port := freePort(t)
	logs := &syncBuffer{}
	listening := make(chan string, 1)
	cfg := Config{
		ManifestPath:     files.manifest,
		LockPath:         files.lock,
		CredentialsPath:  files.credentials,
		ConnectorCmd:     []string{fakeConnectorBin},
		ConnectorEnv:     append(childEnv(os.Environ()), append([]string{"PORT=" + port}, env...)...),
		ConnectorAddr:    "127.0.0.1:" + port,
		ListenAddr:       "127.0.0.1:0",
		AuthToken:        testBearer,
		EgressUnenforced: true,
		DialTimeout:      10 * time.Second,
		ShutdownTimeout:  5 * time.Second,
		Logger:           slog.New(slog.NewJSONHandler(logs, nil)),
		ConnectorOutput:  io.Discard,
		Reap:             reap,
		Listening:        func(a net.Addr) { listening <- a.String() },
	}
	if reap {
		cfg.ConnectorOutput = os.Stderr
	}
	signals := make(chan os.Signal, 1)
	done := make(chan error, 1)
	go func() { done <- Run(t.Context(), cfg, signals) }()
	select {
	case addr := <-listening:
		return signals, done, addr, logs
	case err := <-done:
		t.Fatalf("Run returned before listening: %v", err)
	case <-time.After(10 * time.Second):
		t.Fatal("Run did not start listening")
	}
	return nil, nil, "", nil
}

func waitReady(t *testing.T, addr string, done <-chan error) {
	t.Helper()
	deadline := time.Now().Add(10 * time.Second)
	for time.Now().Before(deadline) {
		select {
		case err := <-done:
			t.Fatalf("Run returned before ready: %v", err)
		default:
		}
		if status(t, "http://"+addr+"/readyz") == http.StatusOK {
			return
		}
		time.Sleep(20 * time.Millisecond)
	}
	t.Fatal("runtime never became ready")
}

func status(t *testing.T, url string) int {
	t.Helper()
	resp, err := http.Get(url)
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	return resp.StatusCode
}

func waitDone(t *testing.T, done <-chan error) error {
	t.Helper()
	select {
	case err := <-done:
		return err
	case <-time.After(15 * time.Second):
		t.Fatal("Run did not return")
		return nil
	}
}

func TestRunForwardsSignal(t *testing.T) {
	for _, tt := range []struct {
		sig  os.Signal
		reap bool
	}{{syscall.SIGTERM, false}, {syscall.SIGINT, false}, {syscall.SIGTERM, true}} {
		sig := tt.sig
		t.Run(fmt.Sprintf("%s/reap=%v", sig, tt.reap), func(t *testing.T) {
			signalFile := filepath.Join(t.TempDir(), "signal")
			signals, done, addr, _ := startRun(t, tt.reap, "FAKE_SIGNAL_FILE="+signalFile)
			waitReady(t, addr, done)
			if got := status(t, "http://"+addr+"/healthz"); got != http.StatusOK {
				t.Errorf("/healthz = %d", got)
			}
			if !tt.reap {
				if err := healthcheckCommand(addr); err != nil {
					t.Errorf("sat-runtime healthcheck: %v", err)
				}
			}
			signals <- sig
			if err := waitDone(t, done); err != nil {
				t.Fatalf("Run = %v, want a clean shutdown", err)
			}
			got, err := os.ReadFile(signalFile)
			if err != nil {
				t.Fatal(err)
			}
			if string(got) != sig.String() {
				t.Errorf("connector received %q, want %q", got, sig)
			}
		})
	}
}

func TestRunExitsWhenConnectorExits(t *testing.T) {
	_, done, addr, _ := startRun(t, false, "FAKE_EXIT_AFTER=1s")
	waitReady(t, addr, done)
	err := waitDone(t, done)
	if !errors.Is(err, ErrConnectorExited) || !strings.Contains(err.Error(), "exit status 3") {
		t.Fatalf("Run = %v, want ErrConnectorExited with status 3", err)
	}
}

func TestRunConnectorEnvironment(t *testing.T) {
	t.Setenv("SAT_AUTH_TOKEN", "runtime-only")
	t.Setenv("GOOGLE_CLIENT_ID", "passed-through")
	envFile := filepath.Join(t.TempDir(), "env")
	signals, done, addr, _ := startRun(t, false, "FAKE_ENV_FILE="+envFile)
	waitReady(t, addr, done)
	signals <- syscall.SIGTERM
	if err := waitDone(t, done); err != nil {
		t.Fatal(err)
	}
	data, err := os.ReadFile(envFile)
	if err != nil {
		t.Fatal(err)
	}
	env := string(data)
	if strings.Contains(env, "SAT_AUTH_TOKEN") {
		t.Error("connector received SAT_AUTH_TOKEN")
	}
	if !strings.Contains(env, "GOOGLE_CLIENT_ID=passed-through") {
		t.Error("connector did not receive GOOGLE_CLIENT_ID")
	}
}

func TestRunFailsStartupCheck(t *testing.T) {
	decls := []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.", `{"type":"object","properties":{"other":{"type":"string"}}}`),
	}
	files := writeSat(t, processManifest, decls, time.Time{})
	port := freePort(t)
	signalFile := filepath.Join(t.TempDir(), "signal")
	cfg := Config{
		ManifestPath:     files.manifest,
		LockPath:         files.lock,
		ConnectorCmd:     []string{fakeConnectorBin},
		ConnectorEnv:     append(childEnv(os.Environ()), "PORT="+port, "FAKE_SIGNAL_FILE="+signalFile),
		ConnectorAddr:    "127.0.0.1:" + port,
		ListenAddr:       "127.0.0.1:0",
		AuthToken:        testBearer,
		EgressUnenforced: true,
		DialTimeout:      10 * time.Second,
		ShutdownTimeout:  5 * time.Second,
		Logger:           slog.New(slog.DiscardHandler),
		ConnectorOutput:  io.Discard,
	}
	err := Run(t.Context(), cfg, make(chan os.Signal))
	if err == nil || !strings.Contains(err.Error(), "the schema changed since sat.lock for demo.list_items") {
		t.Fatalf("Run = %v, want a schema hash mismatch", err)
	}
	if got, _ := os.ReadFile(signalFile); string(got) != syscall.SIGTERM.String() {
		t.Errorf("connector received %q, want it stopped with SIGTERM", got)
	}
}

func TestRunNotReadyUntilConnectorServes(t *testing.T) {
	files := writeSat(t, processManifest, []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.", `{}`),
	}, time.Time{})
	listening := make(chan string, 1)
	cfg := Config{
		ManifestPath:     files.manifest,
		LockPath:         files.lock,
		ConnectorCmd:     []string{"sleep", "30"},
		ConnectorEnv:     os.Environ(),
		ConnectorAddr:    "127.0.0.1:" + freePort(t),
		ListenAddr:       "127.0.0.1:0",
		AuthToken:        testBearer,
		EgressUnenforced: true,
		DialTimeout:      10 * time.Second,
		ShutdownTimeout:  5 * time.Second,
		Logger:           slog.New(slog.DiscardHandler),
		ConnectorOutput:  io.Discard,
		Listening:        func(a net.Addr) { listening <- a.String() },
	}
	signals := make(chan os.Signal, 1)
	done := make(chan error, 1)
	go func() { done <- Run(t.Context(), cfg, signals) }()
	addr := <-listening
	if got := status(t, "http://"+addr+"/healthz"); got != http.StatusOK {
		t.Errorf("/healthz = %d, want 200", got)
	}
	if got := status(t, "http://"+addr+"/readyz"); got != http.StatusServiceUnavailable {
		t.Errorf("/readyz = %d, want 503", got)
	}
	if err := healthcheckCommand(addr); err == nil {
		t.Error("sat-runtime healthcheck passed before the connector served")
	}
	req, _ := http.NewRequest(http.MethodPost, "http://"+addr+"/mcp", strings.NewReader(`{}`))
	req.Header.Set("Authorization", "Bearer "+testBearer)
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusServiceUnavailable {
		t.Errorf("/mcp = %d, want 503", resp.StatusCode)
	}
	signals <- syscall.SIGTERM
	if err := waitDone(t, done); err != nil {
		t.Errorf("Run = %v", err)
	}
}

func TestConfigFromEnv(t *testing.T) {
	env := map[string]string{
		EnvConnectorCmd:  "python  main.py --flag",
		EnvConnectorAddr: "127.0.0.1:50051",
		"PORT":           "50051",
	}
	env[EnvAuthToken] = testBearer
	cfg, err := ConfigFromEnv(func(k string) string { return env[k] }, []string{"SAT_AUTH_TOKEN=" + testBearer, "PATH=/bin", "HOME=/root", "SAT_LOCK=/l"})
	if err != nil {
		t.Fatal(err)
	}
	if strings.Join(cfg.ConnectorCmd, "|") != "python|main.py|--flag" {
		t.Errorf("ConnectorCmd = %q", cfg.ConnectorCmd)
	}
	if cfg.ManifestPath != DefaultManifestPath || cfg.LockPath != DefaultLockPath || cfg.ListenAddr != DefaultListenAddr {
		t.Errorf("defaults not applied: %+v", cfg)
	}
	if strings.Join(cfg.ConnectorEnv, "|") != "PATH=/bin|HOME=/tmp" {
		t.Errorf("ConnectorEnv = %q, want SAT_ variables dropped and HOME=/tmp", cfg.ConnectorEnv)
	}

	if _, err := ConfigFromEnv(func(string) string { return "" }, nil); err == nil ||
		!strings.Contains(err.Error(), EnvConnectorCmd) || !strings.Contains(err.Error(), EnvConnectorAddr) {
		t.Errorf("err = %v, want both required variables named", err)
	}

	if cfg.MaxRequestBytes != DefaultMaxRequest {
		t.Errorf("MaxRequestBytes = %d, want %d", cfg.MaxRequestBytes, DefaultMaxRequest)
	}
	env[EnvMaxRequest] = "2048"
	if cfg, err := ConfigFromEnv(func(k string) string { return env[k] }, nil); err != nil || cfg.MaxRequestBytes != 2048 {
		t.Errorf("MaxRequestBytes = %d, %v; want 2048", cfg.MaxRequestBytes, err)
	}
	env[EnvMaxRequest] = "-1"
	if _, err := ConfigFromEnv(func(k string) string { return env[k] }, nil); err == nil || !strings.Contains(err.Error(), EnvMaxRequest) {
		t.Errorf("err = %v, want %s rejected", err, EnvMaxRequest)
	}
	delete(env, EnvMaxRequest)

	env[EnvApprovalTimeout], env[EnvMaxSessions] = "90s", "8"
	if cfg, err := ConfigFromEnv(func(k string) string { return env[k] }, nil); err != nil || cfg.ApprovalTimeout != 90*time.Second || cfg.MaxSessions != 8 {
		t.Errorf("ApprovalTimeout = %s, MaxSessions = %d, %v; want 90s, 8", cfg.ApprovalTimeout, cfg.MaxSessions, err)
	}
	env[EnvMaxPendingApprovals] = "2"
	if cfg, err := ConfigFromEnv(func(k string) string { return env[k] }, nil); err != nil || cfg.MaxPendingApprovals != 2 {
		t.Errorf("MaxPendingApprovals = %d, %v; want 2", cfg.MaxPendingApprovals, err)
	}
	for _, bad := range [][2]string{{EnvApprovalTimeout, "5"}, {EnvApprovalTimeout, "-1m"}, {EnvMaxSessions, "0"}, {EnvMaxSessions, "many"}, {EnvMaxPendingApprovals, "0"}, {EnvMaxPendingApprovals, "x"}} {
		env[EnvApprovalTimeout], env[EnvMaxSessions], env[EnvMaxPendingApprovals] = "", "", ""
		env[bad[0]] = bad[1]
		if _, err := ConfigFromEnv(func(k string) string { return env[k] }, nil); err == nil || !strings.Contains(err.Error(), bad[0]) {
			t.Errorf("%s=%s: err = %v, want it rejected", bad[0], bad[1], err)
		}
	}
}

func TestConnectorAddr(t *testing.T) {
	tests := []struct {
		addr, bindHost, port string
		want                 string
		err                  string
	}{
		{addr: "127.0.0.1:50051", want: "127.0.0.1:50051"},
		{addr: "127.0.0.1:50051", bindHost: "127.0.0.1", port: "50051", want: "127.0.0.1:50051"},
		{addr: "127.0.0.1:50051", bindHost: "0.0.0.0", port: "50051", want: "127.0.0.1:50051"},
		{bindHost: "127.0.0.1", port: "6000", want: "127.0.0.1:6000"},
		{port: "6000", want: "127.0.0.1:6000"},
		{bindHost: "0.0.0.0", port: "6000", want: "127.0.0.1:6000"},
		{bindHost: "::", port: "6000", want: "[::1]:6000"},
		{addr: "127.0.0.1:50051", bindHost: "127.0.0.1", port: "6000", err: "SAT_CONNECTOR_ADDR=127.0.0.1:6000"},
		{addr: "127.0.0.1:50051", bindHost: "10.0.0.5", port: "50051", err: "BIND_HOST 10.0.0.5"},
		{addr: "localhost", err: "SAT_CONNECTOR_ADDR"},
		{err: "SAT_CONNECTOR_ADDR or PORT must be set"},
	}
	for _, tt := range tests {
		got, err := connectorAddr(tt.addr, tt.bindHost, tt.port)
		switch {
		case tt.err != "" && (err == nil || !strings.Contains(err.Error(), tt.err)):
			t.Errorf("connectorAddr(%q, %q, %q) error = %v, want %q", tt.addr, tt.bindHost, tt.port, err, tt.err)
		case tt.err == "" && (err != nil || got != tt.want):
			t.Errorf("connectorAddr(%q, %q, %q) = %q, %v; want %q", tt.addr, tt.bindHost, tt.port, got, err, tt.want)
		}
	}
}

func TestRunContextCanceled(t *testing.T) {
	ctx, cancel := context.WithCancel(t.Context())
	cancel()
	files := writeSat(t, processManifest, []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.", `{}`),
	}, time.Time{})
	cfg := Config{
		ManifestPath:     files.manifest,
		LockPath:         files.lock,
		ConnectorCmd:     []string{"sleep", "30"},
		ConnectorAddr:    "127.0.0.1:" + freePort(t),
		ListenAddr:       "127.0.0.1:0",
		AuthToken:        testBearer,
		EgressUnenforced: true,
		Logger:           slog.New(slog.DiscardHandler),
	}
	if err := Run(ctx, cfg, nil); !errors.Is(err, context.Canceled) {
		t.Errorf("Run = %v, want context.Canceled", err)
	}
}

// healthcheckCommand runs `sat-runtime healthcheck` against addr.
func healthcheckCommand(addr string) error {
	cmd := exec.Command(satRuntimeBin, "healthcheck")
	cmd.Env = append(os.Environ(), EnvListenAddr+"="+addr)
	out, err := cmd.CombinedOutput()
	if err != nil {
		return fmt.Errorf("%w: %s", err, out)
	}
	return nil
}

func TestReadyURL(t *testing.T) {
	for addr, want := range map[string]string{
		":8080":          "http://127.0.0.1:8080/readyz",
		"0.0.0.0:8080":   "http://127.0.0.1:8080/readyz",
		"[::]:8080":      "http://[::1]:8080/readyz",
		"10.0.0.5:9000":  "http://10.0.0.5:9000/readyz",
		"localhost:8080": "http://localhost:8080/readyz",
	} {
		if got, err := readyURL(addr); err != nil || got != want {
			t.Errorf("readyURL(%q) = %q, %v; want %q", addr, got, err, want)
		}
	}
	if _, err := readyURL("8080"); err == nil {
		t.Error("readyURL(8080) succeeded")
	}
}

func TestHealthcheckCommandUsage(t *testing.T) {
	err := exec.Command(satRuntimeBin, "bogus").Run()
	var exit *exec.ExitError
	if !errors.As(err, &exit) || exit.ExitCode() != 2 {
		t.Errorf("sat-runtime bogus = %v, want exit status 2", err)
	}
}

func TestConfigFromEnvRequiresAuthToken(t *testing.T) {
	env := map[string]string{EnvConnectorCmd: "python main.py", "PORT": "50051"}
	getenv := func(k string) string { return env[k] }
	if _, err := ConfigFromEnv(getenv, nil); err == nil || !strings.Contains(err.Error(), EnvAuthToken) {
		t.Errorf("err = %v, want %s required", err, EnvAuthToken)
	}
	env[EnvAllowUnauthenticated] = "true"
	if _, err := ConfigFromEnv(getenv, nil); err == nil || !strings.Contains(err.Error(), EnvAllowUnauthenticated) {
		t.Errorf("err = %v, want %s=true rejected", err, EnvAllowUnauthenticated)
	}
	env[EnvAllowUnauthenticated] = "1"
	cfg, err := ConfigFromEnv(getenv, nil)
	if err != nil || !cfg.AllowUnauthenticated {
		t.Errorf("cfg = %+v, %v; want unauthenticated allowed", cfg, err)
	}
}

func TestShortAuthTokenRejected(t *testing.T) {
	short := strings.Repeat("a", MinAuthTokenLen-1)
	env := map[string]string{EnvConnectorCmd: "python main.py", "PORT": "50051", EnvAuthToken: short}
	getenv := func(k string) string { return env[k] }
	if _, err := ConfigFromEnv(getenv, nil); err == nil || !strings.Contains(err.Error(), EnvAuthToken) {
		t.Errorf("ConfigFromEnv err = %v, want a %d-character %s rejected", err, len(short), EnvAuthToken)
	}
	env[EnvAuthToken] += "a"
	if _, err := ConfigFromEnv(getenv, nil); err != nil {
		t.Errorf("ConfigFromEnv err = %v, want a %d-character %s accepted", err, MinAuthTokenLen, EnvAuthToken)
	}

	cfg := Config{AuthToken: short, ConnectorCmd: []string{"sleep", "30"}, Logger: slog.New(slog.DiscardHandler)}
	if err := Run(t.Context(), cfg, nil); err == nil || !strings.Contains(err.Error(), EnvAuthToken) {
		t.Errorf("Run = %v, want a %d-character %s rejected", err, len(short), EnvAuthToken)
	}
}

func TestRunRequiresAuthToken(t *testing.T) {
	files := writeSat(t, processManifest, []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.", `{}`),
	}, time.Time{})
	logs := &syncBuffer{}
	cfg := Config{
		ManifestPath:     files.manifest,
		LockPath:         files.lock,
		ConnectorCmd:     []string{"sleep", "30"},
		ConnectorAddr:    "127.0.0.1:" + freePort(t),
		ListenAddr:       "127.0.0.1:0",
		EgressUnenforced: true,
		Logger:           slog.New(slog.NewJSONHandler(logs, nil)),
	}
	if err := Run(t.Context(), cfg, nil); err == nil || !strings.Contains(err.Error(), EnvAuthToken) {
		t.Fatalf("Run = %v, want %s required", err, EnvAuthToken)
	}

	ctx, cancel := context.WithCancel(t.Context())
	cancel()
	cfg.AllowUnauthenticated = true
	if err := Run(ctx, cfg, nil); !errors.Is(err, context.Canceled) {
		t.Fatalf("Run = %v, want it to start", err)
	}
	if recs := logs.records(t, "serving /mcp without authentication"); len(recs) != 1 || recs[0]["level"] != "WARN" {
		t.Errorf("records = %v, want one WARN", recs)
	}
}

func TestRunWarnsWhenNotRoot(t *testing.T) {
	if os.Geteuid() == 0 {
		t.Skip("running as root")
	}
	signals, done, addr, logs := startRun(t, false)
	waitReady(t, addr, done)
	signals <- syscall.SIGTERM
	if err := waitDone(t, done); err != nil {
		t.Fatal(err)
	}
	for _, msg := range []string{
		"runtime is not root, so the connector runs as the same user and can read the credentials file",
		"egress is not enforced: the connector can reach any host",
	} {
		if recs := logs.records(t, msg); len(recs) != 1 || recs[0]["level"] != "WARN" {
			t.Errorf("records for %q = %v, want one WARN", msg, recs)
		}
	}
}

func TestRunRefusesUnenforcedEgressWhenNotRoot(t *testing.T) {
	if os.Geteuid() == 0 {
		t.Skip("running as root")
	}
	files := writeSat(t, processManifest, []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.", `{}`),
	}, time.Time{})
	pidFile := filepath.Join(t.TempDir(), "started")
	cfg := Config{
		ManifestPath:  files.manifest,
		LockPath:      files.lock,
		ConnectorCmd:  []string{"sh", "-c", `echo $$ > "$0"`, pidFile},
		ConnectorAddr: "127.0.0.1:" + freePort(t),
		ListenAddr:    "127.0.0.1:0",
		AuthToken:     testBearer,
		Logger:        slog.New(slog.DiscardHandler),
	}
	if err := Run(t.Context(), cfg, nil); err == nil || !strings.Contains(err.Error(), EnvEgressUnenforced) {
		t.Errorf("Run = %v, want it refused without %s", err, EnvEgressUnenforced)
	}
	if _, err := os.Stat(pidFile); err == nil {
		t.Error("connector started")
	}
}

func TestConfigFromEnvEgressAllowPrivate(t *testing.T) {
	env := map[string]string{EnvConnectorCmd: "python main.py", "PORT": "50051", EnvAuthToken: testBearer}
	getenv := func(k string) string { return env[k] }
	if cfg, err := ConfigFromEnv(getenv, nil); err != nil || cfg.EgressAllowPrivate {
		t.Errorf("cfg = %+v, %v; want private addresses refused by default", cfg, err)
	}
	env[EnvEgressAllowPrivate] = "yes"
	if _, err := ConfigFromEnv(getenv, nil); err == nil || !strings.Contains(err.Error(), EnvEgressAllowPrivate) {
		t.Errorf("err = %v, want %s=yes rejected", err, EnvEgressAllowPrivate)
	}
	env[EnvEgressAllowPrivate] = "1"
	if cfg, err := ConfigFromEnv(getenv, nil); err != nil || !cfg.EgressAllowPrivate {
		t.Errorf("cfg = %+v, %v; want private addresses allowed", cfg, err)
	}
}

func TestConfigFromEnvEgressUnenforced(t *testing.T) {
	env := map[string]string{EnvConnectorCmd: "python main.py", "PORT": "50051", EnvAuthToken: testBearer}
	getenv := func(k string) string { return env[k] }
	if cfg, err := ConfigFromEnv(getenv, nil); err != nil || cfg.EgressUnenforced {
		t.Errorf("cfg = %+v, %v; want egress enforced by default", cfg, err)
	}
	env[EnvEgressUnenforced] = "true"
	if _, err := ConfigFromEnv(getenv, nil); err == nil || !strings.Contains(err.Error(), EnvEgressUnenforced) {
		t.Errorf("err = %v, want %s=true rejected", err, EnvEgressUnenforced)
	}
	env[EnvEgressUnenforced] = "1"
	if cfg, err := ConfigFromEnv(getenv, nil); err != nil || !cfg.EgressUnenforced {
		t.Errorf("cfg = %+v, %v; want egress unenforced", cfg, err)
	}
}
