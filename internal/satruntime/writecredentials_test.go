package satruntime

import (
	"errors"
	"io"
	"log/slog"
	"net"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"testing"
	"time"
)

func TestWriteCredentials(t *testing.T) {
	files := writeSat(t, demoManifest, demoCapabilities(), time.Time{})
	data, err := os.ReadFile(files.credentials)
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(t.TempDir(), "sat-credentials")

	if err := WriteCredentials(strings.NewReader("{not json"), path); err == nil {
		t.Fatal("WriteCredentials accepted a file that does not parse")
	}
	if _, err := os.Stat(path); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("a rejected file was written: %v", err)
	}

	for range 2 {
		if err := WriteCredentials(strings.NewReader(string(data)), path); err != nil {
			t.Fatal(err)
		}
	}
	info, err := os.Stat(path)
	if err != nil {
		t.Fatal(err)
	}
	if info.Mode().Perm() != 0o400 {
		t.Errorf("mode = %o, want 0400", info.Mode().Perm())
	}
	got, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	if string(got) != string(data) {
		t.Error("written file differs from the input")
	}
	entries, _ := os.ReadDir(filepath.Dir(path))
	if len(entries) != 1 {
		t.Errorf("directory holds %d entries, want only the credentials file", len(entries))
	}
}

func credentialsWaitConfig(t *testing.T, files satFiles, wait time.Duration, listening func(net.Addr)) Config {
	return Config{
		ManifestPath:     files.manifest,
		LockPath:         files.lock,
		CredentialsPath:  files.credentials,
		CredentialsWait:  wait,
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
		Listening:        listening,
	}
}

func TestRunWaitsForCredentials(t *testing.T) {
	files := writeSat(t, demoManifest, demoCapabilities(), time.Time{})
	data, err := os.ReadFile(files.credentials)
	if err != nil {
		t.Fatal(err)
	}
	if err := os.Remove(files.credentials); err != nil {
		t.Fatal(err)
	}
	listening := make(chan struct{}, 1)
	cfg := credentialsWaitConfig(t, files, 10*time.Second, func(net.Addr) { listening <- struct{}{} })
	signals := make(chan os.Signal, 1)
	done := make(chan error, 1)
	go func() { done <- Run(t.Context(), cfg, signals) }()

	select {
	case <-listening:
		t.Fatal("runtime started before its credentials were written")
	case err := <-done:
		t.Fatalf("Run returned before its credentials were written: %v", err)
	case <-time.After(500 * time.Millisecond):
	}
	if err := WriteCredentials(strings.NewReader(string(data)), files.credentials); err != nil {
		t.Fatal(err)
	}
	select {
	case <-listening:
	case err := <-done:
		t.Fatalf("Run returned instead of starting: %v", err)
	case <-time.After(10 * time.Second):
		t.Fatal("runtime did not start after its credentials were written")
	}
	signals <- syscall.SIGTERM
	if err := <-done; err != nil {
		t.Fatalf("Run = %v after SIGTERM", err)
	}
}

func TestRunGivesUpWaitingForCredentials(t *testing.T) {
	files := writeSat(t, demoManifest, demoCapabilities(), time.Time{})
	if err := os.Remove(files.credentials); err != nil {
		t.Fatal(err)
	}
	cfg := credentialsWaitConfig(t, files, 300*time.Millisecond, nil)
	err := Run(t.Context(), cfg, make(chan os.Signal))
	if !errors.Is(err, errCredentialsMissing) || !strings.Contains(err.Error(), "sat up") {
		t.Fatalf("Run = %v, want it to give up waiting for the credentials file", err)
	}
}
