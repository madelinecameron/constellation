package satruntime

import (
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"strings"
	"syscall"
	"time"
)

// supervisor runs the connector as a child process.
type supervisor struct {
	cmd  *exec.Cmd
	done chan struct{}
	err  error
}

// startChild starts argv in its own process group, so a terminal's signals
// reach it only through the runtime, with env, both output streams sent to
// out and, if cred is not nil, cred's identity.
//
// With reap set the supervisor waits for any child rather than only argv,
// which a PID 1 must do: orphaned descendants of the connector are
// reparented to it and stay zombies unless it reaps them.
func startChild(argv, env []string, out io.Writer, reap bool, cred *syscall.Credential) (*supervisor, error) {
	if len(argv) == 0 {
		return nil, errors.New("connector command is empty")
	}
	cmd := exec.Command(argv[0], argv[1:]...)
	cmd.Env = env
	cmd.Stdout = out
	cmd.Stderr = out
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true, Credential: cred}
	if err := cmd.Start(); err != nil {
		return nil, fmt.Errorf("starting connector: %w", err)
	}
	s := &supervisor{cmd: cmd, done: make(chan struct{})}
	if reap {
		go s.reapAll()
		return s, nil
	}
	go func() {
		s.err = cmd.Wait()
		close(s.done)
	}()
	return s, nil
}

// reapAll waits for every child of the process until the connector exits.
// It replaces cmd.Wait, which would race it for the connector's status, so
// out must not need copying and should be an *os.File. It also reaps any
// other process this one starts, so the runtime must start none.
func (s *supervisor) reapAll() {
	defer close(s.done)
	pid := s.cmd.Process.Pid
	for {
		var ws syscall.WaitStatus
		got, err := syscall.Wait4(-1, &ws, 0, nil)
		switch {
		case errors.Is(err, syscall.EINTR):
			continue
		case err != nil:
			s.err = fmt.Errorf("waiting for connector: %w", err)
			return
		case got == pid:
			s.err = waitStatusError(ws)
			return
		}
	}
}

func waitStatusError(ws syscall.WaitStatus) error {
	switch {
	case ws.Exited() && ws.ExitStatus() == 0:
		return nil
	case ws.Exited():
		return fmt.Errorf("exit status %d", ws.ExitStatus())
	case ws.Signaled():
		return fmt.Errorf("signal: %v", ws.Signal())
	default:
		return fmt.Errorf("wait status %#x", uint32(ws))
	}
}

// Done is closed when the child has exited.
func (s *supervisor) Done() <-chan struct{} { return s.done }

// Err is the child's exit error once Done is closed.
func (s *supervisor) Err() error { return s.err }

func (s *supervisor) pid() int { return s.cmd.Process.Pid }

// stop sends sig to the child's process group and kills the group if the
// child has not exited after grace.
func (s *supervisor) stop(sig os.Signal, grace time.Duration) error {
	if err := s.signalGroup(sig); err != nil {
		return err
	}
	select {
	case <-s.done:
		return nil
	case <-time.After(grace):
		_ = s.signalGroup(syscall.SIGKILL)
		<-s.done
		return fmt.Errorf("connector did not exit within %s of %v and was killed", grace, sig)
	}
}

// signalGroup signals every process in the child's group, which the child
// leads since it was started with Setpgid.
func (s *supervisor) signalGroup(sig os.Signal) error {
	num, ok := sig.(syscall.Signal)
	if !ok {
		return fmt.Errorf("cannot send %v to a process group", sig)
	}
	if err := syscall.Kill(-s.cmd.Process.Pid, num); err != nil && !errors.Is(err, syscall.ESRCH) {
		return err
	}
	return nil
}

// childEnv drops the runtime's own SAT_ variables, which include the MCP
// bearer token, from environ and sets HOME to /tmp, the one directory a
// read-only sat container lets the connector write to.
func childEnv(environ []string) []string {
	out := make([]string, 0, len(environ)+1)
	for _, kv := range environ {
		if !strings.HasPrefix(kv, "SAT_") && !strings.HasPrefix(kv, "HOME=") {
			out = append(out, kv)
		}
	}
	return append(out, "HOME=/tmp")
}
