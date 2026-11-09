package satruntime

import (
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"golang.org/x/sys/unix"
)

// TestReapOrphans makes the test process a child subreaper so the
// connector's orphans are reparented to it, as they would be to PID 1.
func TestReapOrphans(t *testing.T) {
	if err := unix.Prctl(unix.PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0); err != nil {
		t.Skipf("cannot become a subreaper: %v", err)
	}
	pidFile := filepath.Join(t.TempDir(), "orphan")
	child, err := startChild([]string{"sh", "-c", `(sleep 0.1 & echo $! > "$1"); exec sleep 30`, "sh", pidFile}, os.Environ(), os.Stderr, true, nil)
	if err != nil {
		t.Fatal(err)
	}

	var orphan int
	deadline := time.Now().Add(5 * time.Second)
	for orphan == 0 && time.Now().Before(deadline) {
		data, _ := os.ReadFile(pidFile)
		orphan, _ = strconv.Atoi(strings.TrimSpace(string(data)))
		time.Sleep(10 * time.Millisecond)
	}
	if orphan == 0 {
		t.Fatal("orphan never started")
	}
	for time.Now().Before(deadline) {
		if _, err := os.Stat("/proc/" + strconv.Itoa(orphan)); os.IsNotExist(err) {
			break
		}
		time.Sleep(20 * time.Millisecond)
	}
	if _, err := os.Stat("/proc/" + strconv.Itoa(orphan)); err == nil {
		t.Errorf("orphan %d was not reaped", orphan)
	}

	select {
	case <-child.Done():
		t.Fatalf("connector exited early: %v", child.Err())
	default:
	}
	if err := child.stop(syscall.SIGTERM, 5*time.Second); err != nil {
		t.Fatal(err)
	}
	if err := child.Err(); err == nil || err.Error() != "signal: terminated" {
		t.Errorf("connector exit = %v, want signal: terminated", err)
	}
}

func TestReapConnectorExitStatus(t *testing.T) {
	child, err := startChild([]string{"sh", "-c", "exit 3"}, os.Environ(), os.Stderr, true, nil)
	if err != nil {
		t.Fatal(err)
	}
	select {
	case <-child.Done():
	case <-time.After(5 * time.Second):
		t.Fatal("connector exit not observed")
	}
	if err := child.Err(); err == nil || err.Error() != "exit status 3" {
		t.Errorf("connector exit = %v, want exit status 3", err)
	}
}

// The connector may start helpers of its own; stopping it must stop them
// too rather than leave them running after the runtime exits.
func TestStopSignalsProcessGroup(t *testing.T) {
	pidFile := filepath.Join(t.TempDir(), "helper")
	child, err := startChild([]string{"sh", "-c", `sleep 30 & echo $! > "$1"; wait`, "sh", pidFile}, os.Environ(), os.Stderr, false, nil)
	if err != nil {
		t.Fatal(err)
	}
	var helper int
	deadline := time.Now().Add(5 * time.Second)
	for helper == 0 && time.Now().Before(deadline) {
		data, _ := os.ReadFile(pidFile)
		helper, _ = strconv.Atoi(strings.TrimSpace(string(data)))
		time.Sleep(10 * time.Millisecond)
	}
	if helper == 0 {
		t.Fatal("helper never started")
	}
	if err := child.stop(syscall.SIGTERM, 5*time.Second); err != nil {
		t.Fatal(err)
	}
	for time.Now().Before(deadline) {
		if !running(helper) {
			return
		}
		time.Sleep(20 * time.Millisecond)
	}
	_ = syscall.Kill(helper, syscall.SIGKILL)
	t.Errorf("helper %d outlived the connector", helper)
}

// running reports whether pid exists and is not a zombie. An orphan may
// stay a zombie until whichever process adopted it reaps it.
func running(pid int) bool {
	data, err := os.ReadFile("/proc/" + strconv.Itoa(pid) + "/stat")
	if err != nil {
		return false
	}
	_, rest, _ := strings.Cut(string(data), ") ")
	return !strings.HasPrefix(rest, "Z")
}
