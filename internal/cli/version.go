package cli

import (
	"context"
	"runtime/debug"

	"github.com/madelinecameron/constellation/internal/manifest"
)

// Version is set at build time with -ldflags "-X <package>.Version=…".
var Version = ""

func buildVersion() string {
	if Version != "" {
		return Version
	}
	if info, ok := debug.ReadBuildInfo(); ok && info.Main.Version != "" && info.Main.Version != "(devel)" {
		return info.Main.Version
	}
	return "dev"
}

func (a *App) version(_ context.Context, args []string) (int, error) {
	fs := a.flagSet("version", "")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 0 {
		return 0, usageError(fs, "version takes no arguments")
	}
	a.printf("sat %s (lockfile version %d)\n", buildVersion(), manifest.LockfileVersion)
	return ExitOK, nil
}
