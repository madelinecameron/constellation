package cli

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"net"
	"os/exec"
	"strconv"
	"strings"
	"time"
)

// Runner runs an external command in dir and returns its standard output.
// Tests replace it so they need neither Docker nor Python.
type Runner interface {
	Run(ctx context.Context, dir, name string, args ...string) ([]byte, error)
	// RunInput is Run with input as the command's standard input.
	RunInput(ctx context.Context, input io.Reader, dir, name string, args ...string) ([]byte, error)
}

// ExecRunner runs commands with os/exec.
type ExecRunner struct{}

func (r ExecRunner) Run(ctx context.Context, dir, name string, args ...string) ([]byte, error) {
	return r.RunInput(ctx, nil, dir, name, args...)
}

func (ExecRunner) RunInput(ctx context.Context, input io.Reader, dir, name string, args ...string) ([]byte, error) {
	cmd := exec.CommandContext(ctx, name, args...)
	cmd.Dir = dir
	cmd.Stdin = input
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

// connectorPort is the port the connector listens on inside sat and
// connector images.
const connectorPort = "50051"

// checkImage rejects image references docker would read as a flag.
func checkImage(image string) error {
	if image == "" || strings.HasPrefix(image, "-") {
		return fmt.Errorf("%q is not an image reference", image)
	}
	return nil
}

// printCapabilitiesFromImage runs the connector in image with no network and
// returns its --print-capabilities output.
func printCapabilitiesFromImage(ctx context.Context, r Runner, image string) ([]byte, error) {
	if err := checkImage(image); err != nil {
		return nil, err
	}
	return r.Run(ctx, "", "docker", "run", "--rm", "--network", "none", "--entrypoint", "python", image, "main.py", "--print-capabilities")
}

// startConnector runs the connector in image in the background, publishes
// its gRPC port on a random localhost port and returns that address. stop
// removes the container. The container keeps network access so the
// connector can reach its upstream API. It is named so it can be removed
// even when docker run is cancelled after creating it.
func startConnector(ctx context.Context, r Runner, image string) (addr string, stop func(), err error) {
	if err := checkImage(image); err != nil {
		return "", nil, err
	}
	suffix := make([]byte, 8)
	if _, err := rand.Read(suffix); err != nil {
		return "", nil, err
	}
	name := "sat-verify-" + hex.EncodeToString(suffix)
	stop = func() {
		stopCtx, cancel := context.WithTimeout(context.WithoutCancel(ctx), 30*time.Second)
		defer cancel()
		_, _ = r.Run(stopCtx, "", "docker", "rm", "--force", name)
	}
	out, err := r.Run(ctx, "", "docker", "run", "--detach", "--rm", "--name", name,
		"--read-only", "--tmpfs", "/tmp", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
		"--user", connectorUser, "--memory", defaultMemory, "--pids-limit", strconv.Itoa(defaultPidsLimit),
		"--env", "PORT="+connectorPort, "--env", "BIND_HOST=0.0.0.0",
		"--publish", "127.0.0.1::"+connectorPort,
		"--entrypoint", "python", image, "main.py")
	if err != nil {
		stop()
		return "", nil, err
	}
	if strings.TrimSpace(string(out)) == "" {
		stop()
		return "", nil, errors.New("docker run printed no container ID")
	}
	out, err = r.Run(ctx, "", "docker", "port", name, connectorPort+"/tcp")
	if err != nil {
		stop()
		return "", nil, err
	}
	addr, err = publishedAddr(string(out))
	if err != nil {
		stop()
		return "", nil, err
	}
	return addr, stop, nil
}

// publishedAddr picks the IPv4 loopback mapping from `docker port` output.
func publishedAddr(out string) (string, error) {
	for _, line := range strings.Split(strings.TrimSpace(out), "\n") {
		host, port, err := net.SplitHostPort(strings.TrimSpace(line))
		if err == nil && host == "127.0.0.1" && port != "" {
			return net.JoinHostPort(host, port), nil
		}
	}
	return "", fmt.Errorf("docker port printed no 127.0.0.1 mapping: %q", strings.TrimSpace(out))
}
