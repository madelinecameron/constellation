package cli

import (
	"net"
	"strconv"
	"strings"
	"testing"
	"time"
)

func TestLockEndpointsIsExclusive(t *testing.T) {
	ta := newTestApp(t)
	unlock, err := lockEndpoints(ta.home)
	if err != nil {
		t.Fatal(err)
	}
	acquired := make(chan func())
	go func() {
		second, err := lockEndpoints(ta.home)
		if err != nil {
			t.Error(err)
			close(acquired)
			return
		}
		acquired <- second
	}()
	select {
	case <-acquired:
		t.Fatal("a second lock was taken while the first was held")
	case <-time.After(200 * time.Millisecond):
	}
	unlock()
	select {
	case second := <-acquired:
		if second != nil {
			second()
		}
	case <-time.After(5 * time.Second):
		t.Fatal("the second lock was not taken after the first was released")
	}
}

// holdPort listens on a free port from firstPort up and returns it.
func holdPort(t *testing.T) int {
	t.Helper()
	for port := firstPort + 500; port < firstPort+1500; port++ {
		l, err := net.Listen("tcp", net.JoinHostPort("127.0.0.1", strconv.Itoa(port)))
		if err == nil {
			t.Cleanup(func() { _ = l.Close() })
			return port
		}
	}
	t.Fatal("no port to hold")
	return 0
}

func TestUpMovesASatOffATakenPort(t *testing.T) {
	for _, tt := range []struct {
		name, state string
		moves       bool
	}{
		{"taken by another process", "", true},
		{"held by the sat itself", "demo\trunning\tUp 2 minutes (healthy)\n", false},
	} {
		t.Run(tt.name, func(t *testing.T) {
			ta := newTestApp(t)
			ta.addLockedSat(t, demoSat)
			ta.storeCredentials(t, "demo")
			ta.answerDocker()
			ta.runner.answers["docker ps --all --filter label=com.docker.compose.project="+ta.project(ta.home)] = func(call) ([]byte, error) {
				return []byte(tt.state), nil
			}
			held := holdPort(t)
			ta.saveEndpoints(t, Endpoints{"demo": {Port: held, Token: bearerFixture}})
			if code := ta.run("up"); code != ExitOK {
				t.Fatalf("exit = %d: %s", code, ta.stderr)
			}
			eps, err := loadEndpoints(ta.home)
			if err != nil {
				t.Fatal(err)
			}
			if eps["demo"].Token != bearerFixture {
				t.Error("the token changed")
			}
			moved := eps["demo"].Port != held
			if moved != tt.moves {
				t.Fatalf("port %d -> %d, want moved = %v", held, eps["demo"].Port, tt.moves)
			}
			if said := strings.Contains(ta.stderr.String(), "run sat connect again"); said != tt.moves {
				t.Errorf("stderr = %s", ta.stderr)
			}
		})
	}
}
