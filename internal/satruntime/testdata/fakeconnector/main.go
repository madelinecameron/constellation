// Command fakeconnector serves the connector contract on 127.0.0.1:$PORT
// for the runtime's process tests.
//
//	FAKE_EXIT_AFTER  exit with status 3 after this duration
//	FAKE_SIGNAL_FILE write the name of the first SIGTERM or SIGINT here, then exit 0
//	FAKE_ENV_FILE    write the environment here at startup
//	FAKE_READ_FILE   print the process's identity and HOME to stderr and
//	                 whether it can read this file
//	FAKE_DIAL        comma-separated host:port addresses to dial over TCP,
//	                 printing each result to stderr
//	FAKE_LOOKUP      comma-separated name@server/network lookups to make
//	                 with the given resolver, printing each result to stderr
//	FAKE_CAPS        print the process's capabilities and whether it can
//	                 ptrace its parent to stderr
package main

import (
	"context"
	"fmt"
	"net"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"time"

	"github.com/madelinecameron/constellation/internal/connectortest"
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
	if os.Getenv("FAKE_CAPS") != "" {
		status, _ := os.ReadFile("/proc/self/status")
		for line := range strings.Lines(string(status)) {
			if strings.HasPrefix(line, "Cap") || strings.HasPrefix(line, "NoNewPrivs") {
				fmt.Fprintf(os.Stderr, "status %s", line)
			}
		}
		fmt.Fprintf(os.Stderr, "ptrace parent: %v\n", syscall.PtraceAttach(os.Getppid()))
		_, err := os.ReadFile(fmt.Sprintf("/proc/%d/environ", os.Getppid()))
		fmt.Fprintf(os.Stderr, "read parent environ: %v\n", err)
	}
	if lookups := os.Getenv("FAKE_LOOKUP"); lookups != "" {
		for _, l := range strings.Split(lookups, ",") {
			name, via, _ := strings.Cut(l, "@")
			server, network, _ := strings.Cut(via, "/")
			r := &net.Resolver{PreferGo: true, Dial: func(ctx context.Context, _, _ string) (net.Conn, error) {
				return (&net.Dialer{}).DialContext(ctx, network, server)
			}}
			ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
			addrs, err := r.LookupNetIP(ctx, "ip", name)
			cancel()
			result := fmt.Sprint(addrs)
			if err != nil {
				result = err.Error()
			}
			fmt.Fprintf(os.Stderr, "lookup %s: %s\n", l, result)
		}
	}
	if addrs := os.Getenv("FAKE_DIAL"); addrs != "" {
		for _, addr := range strings.Split(addrs, ",") {
			result := "ok"
			conn, err := net.DialTimeout("tcp", addr, 5*time.Second)
			if err != nil {
				result = err.Error()
			} else {
				_ = conn.Close()
			}
			fmt.Fprintf(os.Stderr, "dial %s: %s\n", addr, result)
		}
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
