// Command sat-runtime is a sat container's entrypoint. It runs the
// connector named by SAT_CONNECTOR_CMD and serves its declared capabilities
// over MCP. `sat-runtime healthcheck` exits 0 when a runtime listening on
// SAT_LISTEN_ADDR is ready and 1 otherwise; started as root, it first drops
// to the runtime's user. `sat-runtime write-credentials`, run as the
// runtime's user, writes the credentials file from standard input; sat up
// runs it with docker exec once the container has started.
package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/satruntime"
)

func main() {
	switch {
	case len(os.Args) == 1:
		run()
	case len(os.Args) == 2 && os.Args[1] == "healthcheck":
		healthcheck()
	case len(os.Args) == 2 && os.Args[1] == "write-credentials":
		writeCredentials()
	default:
		fmt.Fprintln(os.Stderr, "usage: sat-runtime [healthcheck | write-credentials]")
		os.Exit(2)
	}
}

func run() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	cfg, err := satruntime.ConfigFromEnv(os.Getenv, os.Environ())
	if err != nil {
		log.Error("invalid configuration", slog.String("error", err.Error()))
		os.Exit(2)
	}
	cfg.Logger = log

	signals := make(chan os.Signal, 1)
	signal.Notify(signals, syscall.SIGTERM, syscall.SIGINT)
	if err := satruntime.Run(context.Background(), cfg, signals); err != nil {
		log.Error("sat runtime stopped", slog.String("error", err.Error()))
		os.Exit(1)
	}
}

func healthcheck() {
	if err := satruntime.DropRoot(); err != nil {
		fmt.Fprintln(os.Stderr, "not ready:", err)
		os.Exit(1)
	}
	addr := os.Getenv(satruntime.EnvListenAddr)
	if addr == "" {
		addr = satruntime.DefaultListenAddr
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	if err := satruntime.Healthcheck(ctx, addr); err != nil {
		fmt.Fprintln(os.Stderr, "not ready:", err)
		os.Exit(1)
	}
}

func writeCredentials() {
	if uid := os.Geteuid(); uid != satruntime.RuntimeUID {
		fmt.Fprintf(os.Stderr, "write-credentials must run as uid %d, not %d\n", satruntime.RuntimeUID, uid)
		os.Exit(2)
	}
	path := os.Getenv(credentials.PathEnv)
	if path == "" {
		path = credentials.DefaultPath
	}
	if err := satruntime.WriteCredentials(os.Stdin, path); err != nil {
		fmt.Fprintln(os.Stderr, "writing the credentials file:", err)
		os.Exit(1)
	}
}
