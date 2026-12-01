// Package cli implements the sat command.
package cli

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
	"strings"

	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// Exit codes.
const (
	ExitOK    = 0
	ExitError = 2
)

// App is the sat command with its dependencies.
type App struct {
	Stdout io.Writer
	Stderr io.Writer
	Runner Runner
	// ReadSecret reads one secret value, showing it only masked.
	ReadSecret func(prompt string) (string, error)
	// OpenBrowser opens a URL. Failures are reported but not fatal.
	OpenBrowser func(url string) error
	Getenv      func(string) string
	// Prompter asks sat init's questions. Nil means there is no terminal.
	Prompter Prompter
	// HTTPClient is used for OAuth token requests. Nil uses the oauth
	// package's default.
	HTTPClient *http.Client
	// Executable returns the path of the running sat binary.
	Executable func() (string, error)
	// Keyring is the system keychain new credentials are saved to. Nil
	// saves them to files.
	Keyring credstore.Keyring
}

// New returns an App wired to the process's stdio, environment and real
// commands.
func New() *App {
	return &App{
		Stdout:      os.Stdout,
		Stderr:      os.Stderr,
		Runner:      ExecRunner{},
		ReadSecret:  terminalSecretReader(os.Stdin, os.Stderr),
		OpenBrowser: openBrowser,
		Getenv:      os.Getenv,
		Prompter:    huhPrompter{},
		Executable:  os.Executable,
		Keyring:     credstore.SystemKeyring{},
	}
}

type command struct {
	name    string
	summary string
	run     func(a *App, ctx context.Context, args []string) (int, error)
}

func commands() []command {
	return []command{
		{"connectors", "list the connectors a sat can be created on", (*App).connectors},
		{"init", "create a sat on a connector by picking its capabilities", (*App).initSat},
		{"edit", "change a sat's capabilities, pins, credentials or egress", (*App).edit},
		{"auth", "obtain, verify and save a sat's credentials", (*App).auth},
		{"up", "start every sat, or the named ones", (*App).up},
		{"down", "stop every sat, or the named ones", (*App).down},
		{"ls", "list sats with their credentials, state and URL", (*App).ls},
		{"connect", "register started sats with Claude Code, or print their MCP config", (*App).connect},
		{"inspect", "print a sat's manifest summary and compiled Cedar policy", (*App).inspect},
		{"rm", "stop a sat and delete it and its credentials", (*App).rm},
		{"version", "print the sat version", (*App).version},
	}
}

// hiddenCommands are left out of the usage, since only other programs run
// them.
func hiddenCommands() []command {
	return []command{
		{"token", "print a started sat's Authorization header as JSON, for Claude Code's headersHelper", (*App).token},
	}
}

// errUsage marks an error whose message is a usage problem already explained.
var errUsage = errors.New("usage")

// Run runs the sat command with args (without the program name) and returns
// the process exit code.
func (a *App) Run(ctx context.Context, args []string) int {
	if len(args) == 0 || args[0] == "-h" || args[0] == "--help" || args[0] == "help" {
		a.usage()
		if len(args) == 0 {
			return ExitError
		}
		return ExitOK
	}
	for _, c := range append(commands(), hiddenCommands()...) {
		if c.name != args[0] {
			continue
		}
		code, err := c.run(a, ctx, args[1:])
		switch {
		case errors.Is(err, flag.ErrHelp):
			return ExitOK
		case errors.Is(err, errUsage):
			return ExitError
		case err != nil:
			a.logf("sat %s: %v\n", c.name, err)
			return ExitError
		}
		return code
	}
	a.logf("sat: unknown command %q\n", args[0])
	a.usage()
	return ExitError
}

func (a *App) usage() {
	a.logln("Usage: sat <command> [arguments]")
	a.logln()
	a.logln("Commands:")
	for _, c := range commands() {
		a.logf("  %-11s %s\n", c.name, c.summary)
	}
	a.logln()
	a.logln("Run 'sat <command> --help' for a command's flags.")
}

func (a *App) printf(format string, args ...any) { _, _ = fmt.Fprintf(a.Stdout, format, args...) }

func (a *App) println(args ...any) { _, _ = fmt.Fprintln(a.Stdout, args...) }

func (a *App) logf(format string, args ...any) { _, _ = fmt.Fprintf(a.Stderr, format, args...) }

func (a *App) logln(args ...any) { _, _ = fmt.Fprintln(a.Stderr, args...) }

func (a *App) flagSet(name, usage string) *flag.FlagSet {
	fs := flag.NewFlagSet("sat "+name, flag.ContinueOnError)
	fs.SetOutput(a.Stderr)
	fs.Usage = func() {
		a.logf("Usage: sat %s %s\n", name, usage)
		printFlags(fs)
	}
	return fs
}

// printFlags lists fs's flags with two dashes, the way sat's usage and docs
// spell them.
func printFlags(fs *flag.FlagSet) {
	first := true
	fs.VisitAll(func(f *flag.Flag) {
		if first {
			_, _ = fmt.Fprint(fs.Output(), "\nFlags:\n")
			first = false
		}
		arg, usage := flag.UnquoteUsage(f)
		line := "  --" + f.Name
		if arg != "" {
			line += " " + arg
		}
		_, _ = fmt.Fprintf(fs.Output(), "%s\n        %s\n", line, usage)
	})
}

// parse parses flags that may appear before, between or after positional
// arguments and returns the positional arguments.
func parse(fs *flag.FlagSet, args []string) ([]string, error) {
	var positional []string
	for {
		if err := fs.Parse(args); err != nil {
			if errors.Is(err, flag.ErrHelp) {
				return nil, err
			}
			return nil, errUsage
		}
		args = fs.Args()
		if len(args) == 0 {
			return positional, nil
		}
		positional = append(positional, args[0])
		args = args[1:]
	}
}

func usageError(fs *flag.FlagSet, format string, args ...any) error {
	_, _ = fmt.Fprintf(fs.Output(), format+"\n", args...)
	fs.Usage()
	return errUsage
}

// stringList is a repeatable string flag.
type stringList []string

func (s *stringList) String() string { return strings.Join(*s, ",") }

func (s *stringList) Set(v string) error {
	*s = append(*s, v)
	return nil
}

func (a *App) home() (home.Home, error) {
	return home.Resolve(a.Getenv)
}

// loadSat loads the manifest of the sat called name in h.
func loadSat(h home.Home, name string) (*manifest.Manifest, error) {
	if err := home.ValidateName(name); err != nil {
		return nil, err
	}
	path := h.ManifestPath(name)
	m, err := manifest.Load(path)
	if errors.Is(err, os.ErrNotExist) {
		return nil, fmt.Errorf("no sat named %s in %s; create one with: sat init <connector> --name %s", name, h.SatsDir(), name)
	}
	if err != nil {
		return nil, err
	}
	if m.Name != name {
		return nil, fmt.Errorf("%s names the sat %s; it must be %s, the name of its directory", path, m.Name, name)
	}
	return m, nil
}
