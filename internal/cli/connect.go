package cli

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"slices"
	"strings"

	"github.com/madelinecameron/constellation/internal/home"
)

// mcpServerName is the name a sat is registered under in an agent.
func mcpServerName(sat string) string { return "sat-" + sat }

type mcpServer struct {
	Type    string            `json:"type"`
	URL     string            `json:"url"`
	Headers map[string]string `json:"headers"`
}

func (a *App) connect(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("connect", "claude-code [name...] | --json [name...]")
	asJSON := fs.Bool("json", false, `print an {"mcpServers": ...} config for other MCP clients instead`)
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	names := pos
	if !*asJSON {
		if len(pos) == 0 || pos[0] != "claude-code" {
			return 0, usageError(fs, "expected claude-code or --json")
		}
		names = pos[1:]
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	eps, err := a.startedEndpoints(h, names)
	if err != nil {
		return 0, err
	}

	if *asJSON {
		servers := map[string]mcpServer{}
		for name, ep := range eps {
			servers[mcpServerName(name)] = mcpServer{
				Type:    "http",
				URL:     ep.URL(),
				Headers: map[string]string{"Authorization": "Bearer " + ep.Token},
			}
		}
		out, err := json.MarshalIndent(map[string]any{"mcpServers": servers}, "", "  ")
		if err != nil {
			return 0, err
		}
		a.println(string(out))
		return ExitOK, nil
	}
	for _, name := range slices.Sorted(maps.Keys(eps)) {
		if err := a.addToClaudeCode(ctx, name, eps[name]); err != nil {
			return 0, err
		}
		a.logf("added %s to Claude Code as %s\n", name, mcpServerName(name))
	}
	return ExitOK, nil
}

// startedEndpoints returns the endpoints of names, or of every sat sat up
// has given one.
func (a *App) startedEndpoints(h home.Home, names []string) (Endpoints, error) {
	all, err := loadEndpoints(h)
	if err != nil {
		return nil, err
	}
	if len(names) == 0 {
		if len(all) == 0 {
			return nil, errors.New("no sats have been started; run: sat up")
		}
		return all, nil
	}
	eps := Endpoints{}
	for _, name := range names {
		if err := home.ValidateName(name); err != nil {
			return nil, err
		}
		ep, ok := all[name]
		if !ok {
			return nil, fmt.Errorf("%s has not been started; run: sat up %s", name, name)
		}
		eps[name] = ep
	}
	return eps, nil
}

// addToClaudeCode registers the sat in Claude Code's user scope, replacing
// any earlier registration whose port or token may differ.
func (a *App) addToClaudeCode(ctx context.Context, sat string, ep Endpoint) error {
	if err := a.removeFromClaudeCode(ctx, sat); err != nil {
		return err
	}
	_, err := a.Runner.Run(ctx, "", "claude", "mcp", "add", "--transport", "http", "--scope", "user",
		mcpServerName(sat), ep.URL(), "--header", "Authorization: Bearer "+ep.Token)
	if err != nil {
		return errors.New(strings.ReplaceAll(err.Error(), ep.Token, "<token>"))
	}
	return nil
}

// removeFromClaudeCode unregisters the sat from Claude Code's user scope.
// A sat that is not registered is not an error.
func (a *App) removeFromClaudeCode(ctx context.Context, sat string) error {
	_, err := a.Runner.Run(ctx, "", "claude", "mcp", "remove", "--scope", "user", mcpServerName(sat))
	if err != nil && !strings.Contains(err.Error(), "No MCP server named") {
		return err
	}
	return nil
}
