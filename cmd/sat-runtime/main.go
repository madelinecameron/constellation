// Command sat-runtime is a sat container's entrypoint. It runs the
// connector named by SAT_CONNECTOR_CMD and serves its declared capabilities
// over MCP.
package main

import (
	"context"
	"log/slog"
	"os"
	"os/signal"
	"syscall"

	"github.com/clawband/constellation/internal/satruntime"
)

func main() {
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
