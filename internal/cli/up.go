package cli

import (
	"archive/tar"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"os"
	"path"
	"slices"
	"strings"
	"text/tabwriter"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/satruntime"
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

	eps, err := loadEndpoints(h)
	if err != nil {
		return 0, err
	}
	for name := range eps {
		if !slices.Contains(all, name) {
			delete(eps, name)
		}
	}
	for _, m := range sats {
		if err := eps.assign(m.Name); err != nil {
			return 0, err
		}
	}
	file, err := Compose(sats, ComposeOptions{Project: a.project(h), Home: h, Endpoints: eps})
	if err != nil {
		return 0, err
	}
	if err := eps.save(h); err != nil {
		return 0, err
	}
	if err := writeRunFile(h, h.ComposePath(), file); err != nil {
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
		unhealthy, err := a.start(ctx, h, ready, creds)
		if err != nil {
			return 0, err
		}
		tw := tabwriter.NewWriter(a.Stdout, 0, 4, 2, ' ', 0)
		for _, name := range ready {
			if slices.Contains(unhealthy, name) {
				problems = append(problems, satProblem{name, errors.New("did not become healthy and was stopped")})
				continue
			}
			_, _ = fmt.Fprintf(tw, "%s\t%s\n", name, eps[name].URL())
		}
		_ = tw.Flush()
		if len(unhealthy) < len(ready) {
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
		store, err := credstore.For(h, m.Name)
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

// start creates the containers of names afresh, copies in their
// credentials, starts them and waits until they are healthy. It stops the
// sats that do not become healthy and returns them. Old containers are
// removed rather than recreated, so the runtime rereads sat.yaml and the
// credentials, and their credentials volumes go with them: Compose would
// hand a recreated container the old volume, which down --volumes then
// leaves behind.
func (a *App) start(ctx context.Context, h home.Home, names []string, creds map[string][]byte) ([]string, error) {
	if err := a.stop(ctx, h, names...); err != nil {
		return nil, err
	}
	if _, err := a.compose(ctx, h, append([]string{"create", "--pull", "never"}, names...)...); err != nil {
		return nil, err
	}
	for _, name := range names {
		data, ok := creds[name]
		if !ok {
			continue
		}
		if err := a.copyCredentials(ctx, h, name, data); err != nil {
			return nil, fmt.Errorf("%s: copying credentials: %w", name, err)
		}
	}
	_, err := a.compose(ctx, h, append([]string{"start", "--wait", "--wait-timeout", waitTimeout}, names...)...)
	if err == nil {
		return nil, nil
	}
	unhealthy := a.reportUnhealthy(ctx, h, names)
	if len(unhealthy) == 0 {
		return nil, err
	}
	if _, err := a.compose(ctx, h, append([]string{"stop", "--timeout", "10"}, unhealthy...)...); err != nil {
		a.logf("stopping %s: %v\n", strings.Join(unhealthy, ", "), err)
	}
	return unhealthy, nil
}

// copyCredentials writes data into the stopped container of sat at
// credentials.DefaultPath, readable only by the runtime's user.
func (a *App) copyCredentials(ctx context.Context, h home.Home, sat string, data []byte) error {
	out, err := a.compose(ctx, h, "ps", "--all", "--quiet", sat)
	if err != nil {
		return err
	}
	container := strings.TrimSpace(string(out))
	if container == "" || strings.ContainsAny(container, "\n-") {
		return fmt.Errorf("docker compose ps printed %q, not one container ID", container)
	}
	archive, err := credentialsArchive(data)
	if err != nil {
		return err
	}
	_, err = a.Runner.RunInput(ctx, bytes.NewReader(archive), "", "docker", "cp", "-", container+":"+path.Dir(credentials.DefaultPath)+"/")
	return err
}

// credentialsArchive is a tar of the credentials file owned by the
// runtime's user with mode 0400, so docker cp needs no chown and the
// runtime's check that the connector cannot read it passes.
func credentialsArchive(data []byte) ([]byte, error) {
	var buf bytes.Buffer
	tw := tar.NewWriter(&buf)
	if err := tw.WriteHeader(&tar.Header{
		Typeflag: tar.TypeReg,
		Name:     path.Base(credentials.DefaultPath),
		Mode:     0o400,
		Uid:      satruntime.RuntimeUID,
		Gid:      satruntime.RuntimeUID,
		Size:     int64(len(data)),
	}); err != nil {
		return nil, err
	}
	if _, err := tw.Write(data); err != nil {
		return nil, err
	}
	if err := tw.Close(); err != nil {
		return nil, err
	}
	return buf.Bytes(), nil
}

// reportUnhealthy prints the state and last log lines of each sat in names
// that is not running and healthy, and returns those sats.
func (a *App) reportUnhealthy(ctx context.Context, h home.Home, names []string) []string {
	out, err := a.compose(ctx, h, append([]string{"ps", "--all", "--format", "{{.Service}}\t{{.State}}\t{{.Health}}"}, names...)...)
	if err != nil {
		a.logf("listing containers: %v\n", err)
		return nil
	}
	var unhealthy []string
	for line := range strings.Lines(string(out)) {
		fields := strings.Split(strings.TrimSuffix(line, "\n"), "\t")
		if len(fields) != 3 || (fields[1] == "running" && fields[2] == "healthy") {
			continue
		}
		sat, state := fields[0], fields[1]
		if fields[2] != "" {
			state += " (" + fields[2] + ")"
		}
		unhealthy = append(unhealthy, sat)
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
	return unhealthy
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

// stop removes the containers of names, or of every sat, and the volumes
// holding their credentials.
func (a *App) stop(ctx context.Context, h home.Home, names ...string) error {
	args := []string{"down", "--volumes", "--timeout", "10"}
	if len(names) == 0 {
		args = append(args, "--remove-orphans")
	}
	_, err := a.compose(ctx, h, append(args, names...)...)
	return err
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
				return 0, err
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

func (a *App) credentialsState(ctx context.Context, h home.Home, m *manifest.Manifest) (string, error) {
	if len(m.Credentials) == 0 {
		return "not needed", nil
	}
	store, err := credstore.For(h, m.Name)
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
