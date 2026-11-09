package cli

import (
	"bytes"
	"context"
	"fmt"
	"os/exec"
	"strings"
)

// Runner runs an external command in dir and returns its standard output.
// Tests replace it so they need neither Docker nor Python.
type Runner interface {
	Run(ctx context.Context, dir, name string, args ...string) ([]byte, error)
}

// ExecRunner runs commands with os/exec.
type ExecRunner struct{}

func (ExecRunner) Run(ctx context.Context, dir, name string, args ...string) ([]byte, error) {
	cmd := exec.CommandContext(ctx, name, args...)
	cmd.Dir = dir
	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	if err := cmd.Run(); err != nil {
		if msg := strings.TrimSpace(stderr.String()); msg != "" {
			return nil, fmt.Errorf("%s %s: %w: %s", name, strings.Join(args, " "), err, lastLines(msg, 5))
		}
		return nil, fmt.Errorf("%s %s: %w", name, strings.Join(args, " "), err)
	}
	return stdout.Bytes(), nil
}

func lastLines(s string, n int) string {
	lines := strings.Split(s, "\n")
	if len(lines) > n {
		lines = lines[len(lines)-n:]
	}
	return strings.Join(lines, "\n")
}

// printCapabilitiesFromImage runs the connector in image with no network and
// returns its --print-capabilities output.
func printCapabilitiesFromImage(ctx context.Context, r Runner, image string) ([]byte, error) {
	return r.Run(ctx, "", "docker", "run", "--rm", "--network", "none", "--entrypoint", "python", image, "main.py", "--print-capabilities")
}

// printCapabilitiesFromDir runs the connector source in dir with python and
// returns its --print-capabilities output.
func printCapabilitiesFromDir(ctx context.Context, r Runner, python, dir string) ([]byte, error) {
	return r.Run(ctx, dir, python, "main.py", "--print-capabilities")
}
