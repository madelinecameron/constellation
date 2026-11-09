package cli

import (
	"context"
	"encoding/json"
	"strings"
)

func (a *App) diff(_ context.Context, args []string) (int, error) {
	fs := a.flagSet("diff", "<old-sat.yaml> <new-sat.yaml> [--json]")
	asJSON := fs.Bool("json", false, "print the changes as JSON")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 2 {
		return 0, usageError(fs, "expected an old and a new sat.yaml")
	}
	old, _, err := loadManifest(pos[0])
	if err != nil {
		return 0, err
	}
	new, _, err := loadManifest(pos[1])
	if err != nil {
		return 0, err
	}
	changes := Diff(old, new)
	widens := Widening(changes)

	if *asJSON {
		if changes == nil {
			changes = []Change{}
		}
		enc := json.NewEncoder(a.Stdout)
		enc.SetEscapeHTML(false)
		enc.SetIndent("", "  ")
		if err := enc.Encode(struct {
			Widens  bool     `json:"widens"`
			Changes []Change `json:"changes"`
		}{widens, changes}); err != nil {
			return 0, err
		}
	} else {
		writeChanges(a, changes)
	}
	if widens {
		return ExitFindings, nil
	}
	return ExitOK, nil
}

func writeChanges(a *App, changes []Change) {
	if len(changes) == 0 {
		a.println("no changes")
		return
	}
	counts := map[Class]int{}
	for _, c := range changes {
		counts[c.Class]++
		a.printf("%-8s %s: %s\n", strings.ToUpper(string(c.Class)), c.Path, c.Message)
	}
	a.printf("\n%d widening, %d narrowing, %d neutral\n", counts[Widens], counts[Narrows], counts[Neutral])
}
