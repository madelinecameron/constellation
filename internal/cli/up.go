package cli

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"os"
	"slices"
	"strings"
	"text/tabwriter"

	"go.yaml.in/yaml/v3"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// defaultProject is the Compose project the sats of the default home run
// in.
const defaultProject = "constellation"

// waitTimeout is how many seconds sat up waits for its sats to become
// healthy.
const waitTimeout = "120"

// project names the Compose project h's sats run in: defaultProject for
// the default home, and a name derived from the path of any other, so the
// sats of two homes never share containers.
func (a *App) project(h home.Home) string {
	def, err := home.Resolve(func(k string) string {
		if k == home.Env {
			return ""
		}
		return a.Getenv(k)
	})
	if err == nil && def.Root == h.Root {
		return defaultProject
	}
	return hashedName(h)
}

// hashedName is constellation-<hash of h's root>, a name no other sat
// home shares.
func hashedName(h home.Home) string {
	sum := sha256.Sum256([]byte(h.Root))
	return defaultProject + "-" + hex.EncodeToString(sum[:4])
}

// compose runs docker compose on h's generated compose file.
func (a *App) compose(ctx context.Context, h home.Home, args ...string) ([]byte, error) {
	return a.Runner.Run(ctx, "", "docker", append([]string{"compose", "--project-name", a.project(h), "--file", h.ComposePath()}, args...)...)
}

// satProblem is why one sat could not be started.
type satProblem struct {
	sat string
	err error
}

func (a *App) up(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("up", "[name...]")
	names, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	all, err := h.Sats()
	if err != nil {
		return 0, err
	}
	if len(all) == 0 {
		return 0, fmt.Errorf("there are no sats in %s; create one with: sat init <connector>", h.SatsDir())
	}
	targets := slices.Compact(slices.Sorted(slices.Values(names)))
	if len(targets) == 0 {
		targets = all
	}

	var problems []satProblem
	loaded := map[string]*manifest.Manifest{}
	var sats []*manifest.Manifest
	for _, name := range all {
		m, err := loadSat(h, name)
		if err != nil {
			if slices.Contains(targets, name) {
				if removed, rerr := a.removeContainers(ctx, h, name); rerr != nil {
					a.logf("%s: removing its old container: %v\n", name, rerr)
				} else if removed {
					err = fmt.Errorf("%w; its old container was stopped, since it no longer matches sat.yaml", err)
				}
				problems = append(problems, satProblem{name, err})
			}
			continue
		}
		loaded[name] = m
		sats = append(sats, m)
	}
	for _, name := range targets {
		if !slices.Contains(all, name) {
			_, err := loadSat(h, name)
			problems = append(problems, satProblem{name, err})
		}
	}

	eps, err := a.allocateEndpoints(ctx, h, all, sats, targets)
	if err != nil {
		return 0, err
	}

	var ready []string
	creds := map[string][]byte{}
	for _, name := range targets {
		m, ok := loaded[name]
		if !ok {
			continue
		}
		data, err := a.prepare(ctx, h, m)
		if err != nil {
			problems = append(problems, satProblem{name, err})
			continue
		}
		ready = append(ready, name)
		if data != nil {
			creds[name] = data
		}
	}

	if len(ready) > 0 {
		started, failed := a.start(ctx, h, ready, creds)
		problems = append(problems, failed...)
		tw := tabwriter.NewWriter(a.Stdout, 0, 4, 2, ' ', 0)
		for _, name := range started {
			_, _ = fmt.Fprintf(tw, "%s\t%s\n", name, eps[name].URL())
		}
		_ = tw.Flush()
		if len(started) > 0 {
			a.logln("connect Claude Code to them with: sat connect claude-code")
		}
	}
	for _, p := range problems {
		a.logf("%s: %v\n", p.sat, p.err)
	}
	if len(problems) > 0 {
		return 0, fmt.Errorf("%d of %d sats did not start", len(problems), len(targets))
	}
	return ExitOK, nil
}

// allocateEndpoints gives every loaded sat a port and token, moves a target
// sat whose port another process now holds to a free one, and writes
// endpoints.json and the compose file. It holds the endpoints lock
// throughout, so two sat up runs never hand out the same port.
func (a *App) allocateEndpoints(ctx context.Context, h home.Home, all []string, sats []*manifest.Manifest, targets []string) (Endpoints, error) {
	unlock, err := lockEndpoints(h)
	if err != nil {
		return nil, err
	}
	defer unlock()
	eps, err := loadEndpoints(h)
	if err != nil {
		return nil, err
	}
	for name := range eps {
		if !slices.Contains(all, name) {
			delete(eps, name)
		}
	}
	var states map[string]string
	for _, m := range sats {
		ep, ok := eps[m.Name]
		if !ok || !slices.Contains(targets, m.Name) || portFree(ep.Port) {
			continue
		}
		if states == nil {
			if states, err = a.states(ctx, h); err != nil {
				return nil, fmt.Errorf("port %d of %s is in use and docker cannot say by what: %w", ep.Port, m.Name, err)
			}
		}
		if strings.HasPrefix(states[m.Name], "running") {
			continue
		}
		if err := eps.move(m.Name); err != nil {
			return nil, err
		}
		a.logf("%s: port %d is taken by another process, so it moves to port %d; run sat connect again for clients that use it\n", m.Name, ep.Port, eps[m.Name].Port)
	}
	for _, m := range sats {
		if err := eps.assign(m.Name); err != nil {
			return nil, err
		}
	}
	file, err := Compose(sats, ComposeOptions{Project: a.project(h), Home: h, Endpoints: eps})
	if err != nil {
		return nil, err
	}
	if err := eps.save(h); err != nil {
		return nil, err
	}
	if err := writeRunFile(h, h.ComposePath(), file); err != nil {
		return nil, err
	}
	return eps, nil
}

// prepare checks that m can start: its lock matches it, its credentials are
// stored if it needs any, and its connector image exists, building it if
// not. It returns the credentials file to copy into the container, or nil
// if m needs none.
func (a *App) prepare(ctx context.Context, h home.Home, m *manifest.Manifest) ([]byte, error) {
	lock, err := manifest.LoadLock(h.LockPath(m.Name))
	if errors.Is(err, os.ErrNotExist) {
		return nil, fmt.Errorf("%s has no sat.lock; run: sat edit %s", h.SatDir(m.Name), m.Name)
	}
	if err != nil {
		return nil, fmt.Errorf("%w; run: sat edit %s", err, m.Name)
	}
	if err := lock.Check(m); err != nil {
		return nil, fmt.Errorf("sat.yaml changed since it was locked (%w); run: sat edit %s", err, m.Name)
	}
	var data []byte
	if len(m.Credentials) > 0 {
		store, err := credstore.For(h, a.Keyring, m.Name)
		if err != nil {
			return nil, err
		}
		f, err := store.Get(ctx, m.Name)
		if errors.Is(err, credstore.ErrNotFound) {
			return nil, fmt.Errorf("no credentials are stored; run: sat auth %s", m.Name)
		}
		if err != nil {
			return nil, err
		}
		if data, err = f.Marshal(); err != nil {
			return nil, err
		}
	}
	if _, err := a.ensureConnectorImage(ctx, connectorRef{Svc: m.Connector.Svc, Name: m.Connector.Name}, false); err != nil {
		return nil, err
	}
	return data, nil
}

// start starts each sat in names on its own, so one that fails leaves the
// others running. Each sat's old container is removed rather than
// recreated, so the runtime rereads sat.yaml and the credentials; then a
// new one is created and started, its credentials are written into it and
// sat up waits until it is healthy. A sat that fails any step is removed
// again, so no container is left holding credentials. start returns the
// sats that started and why the others did not.
func (a *App) start(ctx context.Context, h home.Home, names []string, creds map[string][]byte) ([]string, []satProblem) {
	var launched []string
	var problems []satProblem
	fail := func(name string, err error) {
		problems = append(problems, satProblem{name, err})
		if err := a.stop(ctx, h, name); err != nil {
			a.logf("%s: removing its container: %v\n", name, err)
		}
	}
	for _, name := range names {
		if err := a.launch(ctx, h, name, creds[name]); err != nil {
			fail(name, err)
			continue
		}
		launched = append(launched, name)
	}
	var started []string
	for _, name := range launched {
		if _, err := a.compose(ctx, h, "start", "--wait", "--wait-timeout", waitTimeout, name); err != nil {
			a.reportUnhealthy(ctx, h, []string{name})
			fail(name, fmt.Errorf("did not become healthy and was removed: %w", err))
			continue
		}
		started = append(started, name)
	}
	return started, problems
}

// launch replaces the container of sat with a new, started one and writes
// data into it as its credentials, unless data is nil.
func (a *App) launch(ctx context.Context, h home.Home, sat string, data []byte) error {
	if err := a.stop(ctx, h, sat); err != nil {
		return err
	}
	if _, err := a.compose(ctx, h, "create", "--pull", "never", sat); err != nil {
		return err
	}
	if _, err := a.compose(ctx, h, "start", sat); err != nil {
		return err
	}
	if data != nil {
		if err := a.writeCredentials(ctx, h, sat, data); err != nil {
			return fmt.Errorf("writing credentials: %w", err)
		}
	}
	return nil
}

// writeCredentials streams data into the running container of sat, where
// sat-runtime write-credentials, run as the runtime's user, puts it on the
// container's tmpfs at credentials.DefaultPath with mode 0400.
func (a *App) writeCredentials(ctx context.Context, h home.Home, sat string, data []byte) error {
	out, err := a.compose(ctx, h, "ps", "--all", "--quiet", sat)
	if err != nil {
		return err
	}
	container := strings.TrimSpace(string(out))
	if container == "" || strings.ContainsAny(container, "\n-") {
		return fmt.Errorf("docker compose ps printed %q, not one container ID", container)
	}
	user := fmt.Sprintf("%d:%d", credentials.RuntimeUID, credentials.RuntimeUID)
	_, err = a.Runner.RunInput(ctx, bytes.NewReader(data), "", "docker", "exec", "--interactive", "--user", user, container, "/usr/local/bin/sat-runtime", "write-credentials")
	if err != nil && strings.Contains(err.Error(), "usage: sat-runtime") {
		return fmt.Errorf("%w; the connector image is older than sat; rebuild it with: sat edit %s --rebuild", err, sat)
	}
	return err
}

// reportUnhealthy prints the state and last log lines of each sat in names
// that is not running and healthy.
func (a *App) reportUnhealthy(ctx context.Context, h home.Home, names []string) {
	out, err := a.compose(ctx, h, append([]string{"ps", "--all", "--format", "{{.Service}}\t{{.State}}\t{{.Health}}"}, names...)...)
	if err != nil {
		a.logf("listing containers: %v\n", err)
		return
	}
	for line := range strings.Lines(string(out)) {
		fields := strings.Split(strings.TrimSuffix(line, "\n"), "\t")
		if len(fields) != 3 || (fields[1] == "running" && fields[2] == "healthy") {
			continue
		}
		sat, state := fields[0], fields[1]
		if fields[2] != "" {
			state += " (" + fields[2] + ")"
		}
		logs, err := a.compose(ctx, h, "logs", "--no-color", "--no-log-prefix", "--tail", "10", sat)
		if err != nil {
			a.logf("%s is %s; reading its logs: %v\n", sat, state, err)
			continue
		}
		a.logf("%s is %s. Its last log lines:\n%s\n", sat, state, strings.TrimRight(string(logs), "\n"))
		if strings.Contains(string(logs), "sat.lock") {
			a.logf("if its connector changed, relock it with: sat edit %s\n", sat)
		}
	}
}

func (a *App) down(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("down", "[name...]")
	names, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	if _, err := os.Stat(h.ComposePath()); errors.Is(err, os.ErrNotExist) {
		a.logln("no sats have been started")
		return ExitOK, nil
	}
	eps, err := loadEndpoints(h)
	if err != nil {
		return 0, err
	}
	for _, name := range names {
		if _, ok := eps[name]; !ok {
			return 0, fmt.Errorf("%s has not been started", name)
		}
	}
	return ExitOK, a.stop(ctx, h, names...)
}

// stop removes the containers of names, or of every sat, with their
// anonymous volumes. A named sat that is not in the compose file, such as
// one whose sat.yaml stopped loading after it was started, is removed by
// its Compose labels instead, since docker compose down would not know it.
func (a *App) stop(ctx context.Context, h home.Home, names ...string) error {
	args := []string{"down", "--volumes", "--timeout", "10"}
	if len(names) == 0 {
		_, err := a.compose(ctx, h, append(args, "--remove-orphans")...)
		return err
	}
	services := composeServices(h)
	var inFile []string
	for _, name := range names {
		if services[name] {
			inFile = append(inFile, name)
		} else if _, err := a.removeContainers(ctx, h, name); err != nil {
			return err
		}
	}
	if len(inFile) == 0 {
		return nil
	}
	_, err := a.compose(ctx, h, append(args, inFile...)...)
	return err
}

// composeServices is the set of services in h's compose file, empty when
// there is none.
func composeServices(h home.Home) map[string]bool {
	var f struct {
		Services map[string]any `yaml:"services"`
	}
	data, err := os.ReadFile(h.ComposePath())
	if err != nil || yaml.Unmarshal(data, &f) != nil {
		return map[string]bool{}
	}
	services := map[string]bool{}
	for name := range f.Services {
		services[name] = true
	}
	return services
}

// removeContainers force-removes the containers of h's project labelled as
// sat's service, with their anonymous volumes, and reports whether there
// were any.
func (a *App) removeContainers(ctx context.Context, h home.Home, sat string) (bool, error) {
	out, err := a.Runner.Run(ctx, "", "docker", "ps", "--all", "--quiet",
		"--filter", "label=com.docker.compose.project="+a.project(h),
		"--filter", "label=com.docker.compose.service="+sat)
	if err != nil {
		return false, err
	}
	ids := strings.Fields(string(out))
	if len(ids) == 0 {
		return false, nil
	}
	_, err = a.Runner.Run(ctx, "", "docker", append([]string{"rm", "--force", "--volumes"}, ids...)...)
	return err == nil, err
}

func (a *App) ls(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("ls", "")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 0 {
		return 0, usageError(fs, "expected no arguments")
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	names, err := h.Sats()
	if err != nil {
		return 0, err
	}
	if len(names) == 0 {
		a.logf("there are no sats in %s; create one with: sat init <connector>\n", h.SatsDir())
		return ExitOK, nil
	}
	eps, err := loadEndpoints(h)
	if err != nil {
		return 0, err
	}
	states, err := a.states(ctx, h)
	if err != nil {
		a.logf("cannot tell which sats are running: %v\n", err)
	}

	tw := tabwriter.NewWriter(a.Stdout, 0, 4, 2, ' ', 0)
	_, _ = fmt.Fprintln(tw, "NAME\tCONNECTOR\tCREDENTIALS\tSTATE\tURL")
	for _, name := range names {
		connector, creds := "-", "-"
		if m, err := loadSat(h, name); err != nil {
			a.logf("%s: %v\n", name, err)
		} else {
			connector = strings.TrimPrefix(m.Connector.Name, "connector-")
			if creds, err = a.credentialsState(ctx, h, m); err != nil {
				a.logf("%s: checking its credentials: %v\n", name, err)
				creds = "error: " + shortReason(err)
			}
		}
		state := "stopped"
		if states == nil {
			state = "unknown"
		} else if s, ok := states[name]; ok {
			state = s
		}
		url := "-"
		if ep, ok := eps[name]; ok {
			url = ep.URL()
		}
		_, _ = fmt.Fprintf(tw, "%s\t%s\t%s\t%s\t%s\n", name, connector, creds, state, url)
	}
	return ExitOK, tw.Flush()
}

// shortReason is the first line of err, cut to fit a table column.
func shortReason(err error) string {
	const width = 40
	msg, _, _ := strings.Cut(err.Error(), "\n")
	if r := []rune(msg); len(r) > width {
		msg = string(r[:width-1]) + "…"
	}
	return msg
}

func (a *App) credentialsState(ctx context.Context, h home.Home, m *manifest.Manifest) (string, error) {
	if len(m.Credentials) == 0 {
		return "not needed", nil
	}
	store, err := credstore.For(h, a.Keyring, m.Name)
	if err != nil {
		return "", err
	}
	_, err = store.Get(ctx, m.Name)
	switch {
	case errors.Is(err, credstore.ErrNotFound):
		return "missing", nil
	case err != nil:
		return "", err
	}
	return "stored", nil
}

// states maps the name of each sat that has a container to its state and
// health, e.g. "running (healthy)".
func (a *App) states(ctx context.Context, h home.Home) (map[string]string, error) {
	out, err := a.Runner.Run(ctx, "", "docker", "ps", "--all",
		"--filter", "label=com.docker.compose.project="+a.project(h),
		"--format", `{{.Label "com.docker.compose.service"}}`+"\t{{.State}}\t{{.Status}}")
	if err != nil {
		return nil, err
	}
	states := map[string]string{}
	for line := range strings.Lines(string(out)) {
		fields := strings.Split(strings.TrimSuffix(line, "\n"), "\t")
		if len(fields) != 3 {
			continue
		}
		state := fields[1]
		for _, health := range []string{"healthy", "unhealthy", "health: starting"} {
			if strings.HasSuffix(fields[2], "("+health+")") {
				state += " (" + strings.TrimPrefix(health, "health: ") + ")"
			}
		}
		states[fields[0]] = state
	}
	return states, nil
}
