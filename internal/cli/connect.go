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
	if eps, err = a.runningOnly(ctx, h, eps); err != nil {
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
	exe, err := a.Executable()
	if err != nil {
		return 0, fmt.Errorf("finding the sat binary for Claude Code to run: %w", err)
	}
	for _, name := range slices.Sorted(maps.Keys(eps)) {
		if err := a.addToClaudeCode(ctx, h, exe, name, eps[name]); err != nil {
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

// claudeCodeServer is a sat's entry in Claude Code's MCP config. Claude
// Code runs HeadersHelper in a shell each time it connects and sends the
// headers it prints, so the bearer token is in neither the config nor any
// command line.
type claudeCodeServer struct {
	Type          string `json:"type"`
	URL           string `json:"url"`
	HeadersHelper string `json:"headersHelper"`
}

// runningOnly drops the sats in eps whose container is not running, saying
// which it skipped.
func (a *App) runningOnly(ctx context.Context, h home.Home, eps Endpoints) (Endpoints, error) {
	states, err := a.states(ctx, h)
	if err != nil {
		return nil, fmt.Errorf("cannot tell which sats are running: %w", err)
	}
	running := Endpoints{}
	for _, name := range slices.Sorted(maps.Keys(eps)) {
		state, ok := states[name]
		if !ok {
			state = "stopped"
		}
		if !strings.HasPrefix(state, "running") {
			a.logf("skipping %s: it is %s; start it with: sat up %s\n", name, state, name)
			continue
		}
		running[name] = eps[name]
	}
	if len(running) == 0 {
		return nil, errors.New("none of these sats are running; run: sat up")
	}
	return running, nil
}

// addToClaudeCode registers the sat in Claude Code's user scope, replacing
// any earlier registration whose port may differ. exe is the sat binary
// Claude Code runs as `sat token <name>` to get the bearer token.
func (a *App) addToClaudeCode(ctx context.Context, h home.Home, exe, sat string, ep Endpoint) error {
	if err := a.removeFromClaudeCode(ctx, sat); err != nil {
		return err
	}
	cfg, err := json.Marshal(claudeCodeServer{
		Type:          "http",
		URL:           ep.URL(),
		HeadersHelper: home.Env + "=" + shellQuote(h.Root) + " " + shellQuote(exe) + " token " + shellQuote(sat),
	})
	if err != nil {
		return err
	}
	_, err = a.Runner.Run(ctx, "", "claude", "mcp", "add-json", "--scope", "user", mcpServerName(sat), string(cfg))
	return err
}

// shellQuote quotes s as one word for a POSIX shell.
func shellQuote(s string) string {
	return "'" + strings.ReplaceAll(s, "'", `'\''`) + "'"
}

// token prints the Authorization header of a started sat as a JSON object,
// which is what Claude Code expects from a headersHelper.
func (a *App) token(_ context.Context, args []string) (int, error) {
	fs := a.flagSet("token", "<name>")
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
	eps, err := a.startedEndpoints(h, pos)
	if err != nil {
		return 0, err
	}
	out, err := json.Marshal(map[string]string{"Authorization": "Bearer " + eps[pos[0]].Token})
	if err != nil {
		return 0, err
	}
	a.println(string(out))
	return ExitOK, nil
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
