package cli

import (
	"cmp"
	"context"
	"errors"
	"strings"

	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/policy"
)

func (a *App) inspect(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("inspect", "<name>")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 1 {
		return 0, usageError(fs, "expected one sat name")
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	m, err := loadSat(h, pos[0])
	if err != nil {
		return 0, err
	}
	p, err := policy.Compile(m)
	if err != nil {
		return 0, err
	}
	store, err := credstore.For(h, a.Keyring, m.Name)
	if err != nil {
		return 0, err
	}
	stored := "stored"
	if _, err := store.Get(ctx, m.Name); errors.Is(err, credstore.ErrNotFound) {
		stored = "not stored; run: sat auth " + m.Name
	} else if err != nil {
		return 0, err
	}

	a.printf("name:        %s %s\n", m.Name, m.Version)
	if m.Description != "" {
		a.printf("description: %s\n", strings.Join(strings.Fields(m.Description), " "))
	}
	a.printf("connector:   %s/%s (%s)\n", m.Connector.Svc, m.Connector.Name, m.Connector.Provider)
	a.printf("directory:   %s\n", h.SatDir(m.Name))
	a.println("capabilities:")
	for _, c := range m.Capabilities {
		a.printf("  %s %s\n", c.Name, describeCapability(c))
	}
	if len(m.Credentials) == 0 {
		a.println("credentials: none")
	} else {
		a.printf("credentials: %s\n", stored)
		for _, c := range m.Credentials {
			line := "  " + string(c.Kind) + " " + c.Provider
			if len(c.Scopes) > 0 {
				line += " (" + strings.Join(c.Scopes, " ") + ")"
			}
			a.println(line)
		}
	}
	if len(m.Egress) == 0 {
		a.println("egress:      none")
	} else {
		a.printf("egress:      %s\n", strings.Join(m.Egress, ", "))
	}
	if l := m.Limits; l != (manifest.Limits{}) {
		a.printf("limits:      %d calls/min, memory %s, cpu %s\n", l.RatePerMinute, cmp.Or(l.Memory, "default"), cmp.Or(l.CPU, "default"))
	}
	a.printf("\npolicy:\n%s\n", p.Cedar())
	return ExitOK, nil
}
