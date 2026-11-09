// Command fakeconnector serves the connector contract on 127.0.0.1:$PORT
// for the runtime's process tests.
//
//	FAKE_EXIT_AFTER  exit with status 3 after this duration
//	FAKE_SIGNAL_FILE write the name of the first SIGTERM or SIGINT here, then exit 0
//	FAKE_ENV_FILE    write the environment here at startup
//	FAKE_READ_FILE   print the process's identity and HOME to stderr and
//	                 whether it can read this file
package main

import (
	"fmt"
	"net"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"time"

	"github.com/clawband/constellation/internal/connectortest"
)

func main() {
	if path := os.Getenv("FAKE_ENV_FILE"); path != "" {
		if err := os.WriteFile(path, []byte(strings.Join(os.Environ(), "\n")), 0o600); err != nil {
			panic(err)
		}
	}
	if path := os.Getenv("FAKE_READ_FILE"); path != "" {
		groups, _ := os.Getgroups()
		_, err := os.ReadFile(path)
		fmt.Fprintf(os.Stderr, "identity uid=%d gid=%d groups=%v home=%s read=%v\n", os.Getuid(), os.Getgid(), groups, os.Getenv("HOME"), err)
	}
	lis, err := net.Listen("tcp", "127.0.0.1:"+os.Getenv("PORT"))
	if err != nil {
		panic(err)
	}
	connectortest.Serve(lis, connectortest.NewServer(
		connectortest.Capability("demo.list_items", "List items.", `{"type":"object","properties":{"query":{"type":"string"}}}`),
		connectortest.Capability("demo.send_message", "Send a message.", `{"type":"object","properties":{"to":{"type":"string"}}}`),
	))

	signals := make(chan os.Signal, 1)
	signal.Notify(signals, syscall.SIGTERM, syscall.SIGINT)
	var exitAfter <-chan time.Time
	if d, err := time.ParseDuration(os.Getenv("FAKE_EXIT_AFTER")); err == nil {
		exitAfter = time.After(d)
	}
	select {
	case sig := <-signals:
		if path := os.Getenv("FAKE_SIGNAL_FILE"); path != "" {
			_ = os.WriteFile(path, []byte(sig.String()), 0o600)
		}
		os.Exit(0)
	case <-exitAfter:
		os.Exit(3)
	}
}
