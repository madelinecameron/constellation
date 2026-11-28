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
	fs := a.flagSet("rm", "<name> [--yes] [--keep-credentials]")
	yes := fs.Bool("yes", false, "do not ask for confirmation")
	keep := fs.Bool("keep-credentials", false, "remove the sat but leave its credentials where they are saved, e.g. when Vault is unreachable")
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
		ok, err := a.confirmRemove(h, name, *keep)
		if err != nil {
			return 0, err
		}
		if !ok {
			a.logln("nothing was removed")
			return ExitOK, nil
		}
	}

	if *keep {
		a.logf("leaving %s's credentials %s\n", name, a.credentialsWhere(h, name))
	} else if err := a.deleteCredentials(ctx, h, name); err != nil {
		return 0, err
	}

	unlock, err := lockEndpoints(h)
	if err != nil {
		return 0, err
	}
	defer unlock()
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
	if err := os.RemoveAll(h.SatDir(name)); err != nil {
		return 0, err
	}
	if err := a.removeFromClaudeCode(ctx, name); err != nil {
		a.logf("could not remove %s from Claude Code: %v\n", mcpServerName(name), err)
	}
	a.logf("removed %s\n", name)
	return ExitOK, nil
}

// deleteCredentials deletes the sat's credentials before anything else is
// removed, so a store that cannot be reached stops sat rm while the sat is
// still whole.
func (a *App) deleteCredentials(ctx context.Context, h home.Home, name string) error {
	store, err := credstore.For(h, a.Keyring, name)
	if err == nil {
		err = store.Delete(ctx, name)
	}
	if err != nil {
		return fmt.Errorf("deleting %s's credentials: %w\nnothing was removed; fix access to the credential store and run sat rm again, or remove the sat and leave its credentials with: sat rm %s --keep-credentials", name, err, name)
	}
	return nil
}

// credentialsWhere says where the sat's credentials are saved and how to
// delete them later, for sat rm --keep-credentials.
func (a *App) credentialsWhere(h home.Home, name string) string {
	store, err := credstore.For(h, a.Keyring, name)
	if err != nil {
		return "in " + h.CredentialsDir()
	}
	loc, err := store.Location(name)
	if err != nil {
		return "in " + h.CredentialsDir()
	}
	return "in " + loc + "; delete them later with: " + store.DeleteCommand(name)
}

var errConfirmNeedsTerminal = errors.New("sat rm asks for confirmation and needs an interactive terminal; pass --yes to remove without asking")

func (a *App) confirmRemove(h home.Home, name string, keepCredentials bool) (bool, error) {
	if a.Prompter == nil {
		return false, errConfirmNeedsTerminal
	}
	what := "This stops it and deletes " + h.SatDir(name) + " and its credentials."
	if keepCredentials {
		what = "This stops it and deletes " + h.SatDir(name) + ", leaving its credentials."
	}
	ok, err := a.Prompter.Confirm("Remove "+name+"?", what, false)
	if errors.Is(err, errNotTerminal) {
		return false, errConfirmNeedsTerminal
	}
	return ok, err
}
