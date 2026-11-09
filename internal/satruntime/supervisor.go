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
// reach it only through the runtime, with env and both output streams sent
// to out.
func startChild(argv, env []string, out io.Writer) (*supervisor, error) {
	if len(argv) == 0 {
		return nil, errors.New("connector command is empty")
	}
	cmd := exec.Command(argv[0], argv[1:]...)
	cmd.Env = env
	cmd.Stdout = out
	cmd.Stderr = out
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	if err := cmd.Start(); err != nil {
		return nil, fmt.Errorf("starting connector: %w", err)
	}
	s := &supervisor{cmd: cmd, done: make(chan struct{})}
	go func() {
		s.err = cmd.Wait()
		close(s.done)
	}()
	return s, nil
}

// Done is closed when the child has exited.
func (s *supervisor) Done() <-chan struct{} { return s.done }

// Err is the child's exit error once Done is closed.
func (s *supervisor) Err() error { return s.err }

func (s *supervisor) pid() int { return s.cmd.Process.Pid }

// stop sends sig to the child and kills it if it has not exited after
// grace.
func (s *supervisor) stop(sig os.Signal, grace time.Duration) error {
	if err := s.cmd.Process.Signal(sig); err != nil && !errors.Is(err, os.ErrProcessDone) {
		return err
	}
	select {
	case <-s.done:
		return nil
	case <-time.After(grace):
		_ = s.cmd.Process.Kill()
		<-s.done
		return fmt.Errorf("connector did not exit within %s of %v and was killed", grace, sig)
	}
}

// childEnv drops the runtime's own SAT_ variables, which include the MCP
// bearer token, from environ.
func childEnv(environ []string) []string {
	out := make([]string, 0, len(environ))
	for _, kv := range environ {
		if !strings.HasPrefix(kv, "SAT_") {
			out = append(out, kv)
		}
	}
	return out
}
