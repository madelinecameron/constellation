package cli

import (
	"context"

	"github.com/madelinecameron/constellation/internal/policy"
)

func (a *App) policy(_ context.Context, args []string) (int, error) {
	fs := a.flagSet("policy", "<sat-dir>")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 1 {
		return 0, usageError(fs, "expected one sat directory")
	}
	m, _, err := loadManifest(pos[0])
	if err != nil {
		return 0, err
	}
	p, err := policy.Compile(m)
	if err != nil {
		return 0, err
	}
	a.println(p.Cedar())
	return ExitOK, nil
}
