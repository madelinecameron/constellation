package cli

import (
	"context"
	"errors"
	"fmt"
	"os"

	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/home"
)

func (a *App) rm(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("rm", "<name> [--yes]")
	yes := fs.Bool("yes", false, "do not ask for confirmation")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 1 {
		return 0, usageError(fs, "expected one sat name")
	}
	name := pos[0]
	if err := home.ValidateName(name); err != nil {
		return 0, err
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	if _, err := os.Stat(h.SatDir(name)); err != nil {
		return 0, fmt.Errorf("no sat named %s in %s", name, h.SatsDir())
	}
	if !*yes {
		ok, err := a.confirmRemove(h, name)
		if err != nil {
			return 0, err
		}
		if !ok {
			a.logln("nothing was removed")
			return ExitOK, nil
		}
	}

	eps, err := loadEndpoints(h)
	if err != nil {
		return 0, err
	}
	if _, started := eps[name]; started {
		if _, err := os.Stat(h.ComposePath()); err == nil {
			if err := a.stop(ctx, h, name); err != nil {
				return 0, fmt.Errorf("stopping %s: %w", name, err)
			}
		}
		delete(eps, name)
		if err := eps.save(h); err != nil {
			return 0, err
		}
	}
	store, err := credstore.For(h, name)
	if err != nil {
		return 0, err
	}
	if err := store.Delete(ctx, name); err != nil {
		return 0, err
	}
	if err := os.RemoveAll(h.SatDir(name)); err != nil {
		return 0, err
	}
	if err := a.removeFromClaudeCode(ctx, name); err != nil {
		a.logf("could not remove %s from Claude Code: %v\n", mcpServerName(name), err)
	}
	a.logf("removed %s\n", name)
	return ExitOK, nil
}

var errConfirmNeedsTerminal = errors.New("sat rm asks for confirmation and needs an interactive terminal; pass --yes to remove without asking")

func (a *App) confirmRemove(h home.Home, name string) (bool, error) {
	if a.Prompter == nil {
		return false, errConfirmNeedsTerminal
	}
	ok, err := a.Prompter.Confirm("Remove "+name+"?",
		"This stops it and deletes "+h.SatDir(name)+" and its credentials.", false)
	if errors.Is(err, errNotTerminal) {
		return false, errConfirmNeedsTerminal
	}
	return ok, err
}
