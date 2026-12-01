package cli

import (
	"context"
	"fmt"
	"strings"
	"text/tabwriter"
)

func (a *App) connectors(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("connectors", "[<search>]")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) > 1 {
		return 0, usageError(fs, "expected at most one search term")
	}
	repo, err := a.repo()
	if err != nil {
		return 0, err
	}
	all, err := listConnectors(repo)
	if err != nil {
		return 0, err
	}
	refs := all
	if len(pos) == 1 {
		refs = matchConnectors(refs, pos[0])
		if len(refs) == 0 {
			return 0, fmt.Errorf("no connector matches %q; run sat connectors to list them all", pos[0])
		}
	}
	w := tabwriter.NewWriter(a.Stdout, 0, 0, 2, ' ', 0)
	_, _ = fmt.Fprintln(w, "CONNECTOR\tCATEGORY")
	for _, r := range refs {
		_, _ = fmt.Fprintf(w, "%s\t%s\n", r.displayName(all), r.category())
	}
	if err := w.Flush(); err != nil {
		return 0, err
	}
	if len(pos) == 0 {
		a.logf("\nCreate a sat with: sat init <connector>\n")
	}
	return ExitOK, nil
}

// category is the connector's service group, e.g. "cloud-storage".
func (c connectorRef) category() string { return strings.TrimPrefix(c.Svc, "svc-") }

// qualifiedName is the connector's name preceded by its category.
func (c connectorRef) qualifiedName() string { return c.category() + "/" + c.Short() }

// displayName is the name sat init accepts for c: its short name, or its
// qualified name when another connector in refs has the same short name.
func (c connectorRef) displayName(refs []connectorRef) string {
	for _, r := range refs {
		if r.Name == c.Name && r.Svc != c.Svc {
			return c.qualifiedName()
		}
	}
	return c.Short()
}

// matchConnectors returns the connectors whose name or category contains
// term, ignoring case.
func matchConnectors(refs []connectorRef, term string) []connectorRef {
	term = strings.ToLower(term)
	var out []connectorRef
	for _, r := range refs {
		if strings.Contains(r.Short(), term) || strings.Contains(r.category(), term) {
			out = append(out, r)
		}
	}
	return out
}

// pickConnector asks which connector to create a sat on.
func (a *App) pickConnector(refs []connectorRef) (connectorRef, error) {
	options := make([]choice, len(refs))
	for i, r := range refs {
		options[i] = choice{Label: fmt.Sprintf("%s (%s)", r.Short(), r.category()), Value: r.qualifiedName()}
	}
	picked, err := a.Prompter.Select("Connector", "Type to filter by name or category", options, "")
	if err != nil {
		return connectorRef{}, err
	}
	return findConnector(refs, picked)
}
