package cli

import (
	"context"
	"encoding/hex"
	"errors"
	"os"
	"slices"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// addLockedSat adds the sat and a lock that matches it.
func (ta *testApp) addLockedSat(t *testing.T, yaml string) string {
	t.Helper()
	name := ta.addSat(t, yaml)
	m := parseManifest(t, yaml)
	sum, err := m.SHA256()
	if err != nil {
		t.Fatal(err)
	}
	l := &manifest.Lock{LockfileVersion: manifest.LockfileVersion, ManifestSHA256: sum}
	for _, c := range m.Capabilities {
		l.Capabilities = append(l.Capabilities, manifest.LockedCapability{Name: c.Name, SchemaSHA256: strings.Repeat("0", 64)})
	}
	if err := manifest.WriteLock(ta.home.LockPath(name), l); err != nil {
		t.Fatal(err)
	}
	return name
}

func (ta *testApp) storeCredentials(t *testing.T, sat string) {
	t.Helper()
	store, err := credstore.For(ta.home, ta.Keyring, sat)
	if err != nil {
		t.Fatal(err)
	}
	f := &credentials.File{Version: credentials.Version, Provider: "demo", Kind: manifest.CredentialAPIKey, Credentials: map[string]string{"access_token": "secret-value"}}
	if err := store.Put(context.Background(), sat, f); err != nil {
		t.Fatal(err)
	}
}

// composePrefix is how every docker compose command on ta's home starts.
func (ta *testApp) composePrefix() string {
	return "docker compose --project-name " + ta.project(ta.home) + " --file " + ta.home.ComposePath()
}

// answerDocker makes every docker command sat up runs succeed, with demo's
// container ID abc123.
func (ta *testApp) answerDocker() {
	ok := func(call) ([]byte, error) { return nil, nil }
	ta.runner.answers["docker image inspect"] = ok
	ta.runner.answers[ta.composePrefix()+" down"] = ok
	ta.runner.answers[ta.composePrefix()+" create"] = ok
	ta.runner.answers[ta.composePrefix()+" ps --all --quiet"] = func(call) ([]byte, error) { return []byte("abc123\n"), nil }
	ta.runner.answers["docker exec"] = ok
	ta.runner.answers[ta.composePrefix()+" start"] = ok
}

func (ta *testApp) commands() []string {
	var out []string
	for _, c := range ta.runner.calls {
		out = append(out, strings.TrimPrefix(c.String(), ta.composePrefix()+" "))
	}
	return out
}

func TestUp(t *testing.T) {
	ta := newTestApp(t)
	name := ta.addLockedSat(t, demoSat)
	ta.storeCredentials(t, name)
	ta.answerDocker()
	if code := ta.run("up"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}

	want := []string{
		"docker image inspect --format {{.Id}} constellation/sat-base:dev",
		"docker image inspect --format {{.Id}} constellation/connector-demo:dev",
		"down --volumes --timeout 10 demo",
		"create --pull never demo",
		"start demo",
		"ps --all --quiet demo",
		"docker exec --interactive --user 10001:10001 abc123 /usr/local/bin/sat-runtime write-credentials",
		"start --wait --wait-timeout 120 demo",
	}
	if got := ta.commands(); !slices.Equal(got, want) {
		t.Errorf("commands:\n%s\nwant:\n%s", strings.Join(got, "\n"), strings.Join(want, "\n"))
	}
	checkCredentialsInput(t, ta.runner.calls[6].input)

	eps, err := loadEndpoints(ta.home)
	if err != nil {
		t.Fatal(err)
	}
	ep := eps[name]
	if ep.Port < firstPort {
		t.Errorf("port = %d", ep.Port)
	}
	if b, err := hex.DecodeString(ep.Token); err != nil || len(b) != 32 {
		t.Errorf("token = %q", ep.Token)
	}
	if !strings.Contains(ta.stdout.String(), ep.URL()) {
		t.Errorf("stdout lacks %s: %s", ep.URL(), ta.stdout)
	}
	for _, path := range []string{ta.home.ComposePath(), ta.home.EndpointsPath()} {
		info, err := os.Stat(path)
		if err != nil {
			t.Fatal(err)
		}
		if info.Mode().Perm() != 0o600 {
			t.Errorf("%s mode = %v, want 0600", path, info.Mode().Perm())
		}
	}
	file, err := os.ReadFile(ta.home.ComposePath())
	if err != nil {
		t.Fatal(err)
	}
	for _, want := range []string{"SAT_AUTH_TOKEN: " + ep.Token, "source: " + ta.home.SatDir(name), "target: /sat", "name: " + ta.project(ta.home)} {
		if !strings.Contains(string(file), want) {
			t.Errorf("compose file lacks %q:\n%s", want, file)
		}
	}

	ta.runner.calls = nil
	if code := ta.run("up"); code != ExitOK {
		t.Fatalf("second up: exit = %d: %s", code, ta.stderr)
	}
	again, err := loadEndpoints(ta.home)
	if err != nil {
		t.Fatal(err)
	}
	if again[name] != ep {
		t.Errorf("endpoint changed from %+v to %+v", ep, again[name])
	}
}

func checkCredentialsInput(t *testing.T, data []byte) {
	t.Helper()
	f, err := credentials.Parse(data)
	if err != nil {
		t.Fatal(err)
	}
	if f.Credentials["access_token"] != "secret-value" {
		t.Errorf("credentials = %v", f.Credentials)
	}
}

func TestUpWithoutCredentialsNeedsNoCopy(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, strings.Replace(demoSat, "credentials:\n  - kind: api_key\n    provider: demo\n", "", 1))
	ta.answerDocker()
	if code := ta.run("up", "demo"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if ta.runner.ran("docker exec") {
		t.Error("copied credentials for a sat that declares none")
	}
}

func TestUpAssignsDistinctPorts(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ta.addLockedSat(t, strings.Replace(demoSat, "name: demo", "name: other", 1))
	ta.storeCredentials(t, "demo")
	ta.storeCredentials(t, "other")
	ta.answerDocker()
	if code := ta.run("up"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	eps, err := loadEndpoints(ta.home)
	if err != nil {
		t.Fatal(err)
	}
	if eps["demo"].Port == eps["other"].Port || eps["demo"].Token == eps["other"].Token {
		t.Errorf("endpoints = %+v", eps)
	}
}

func TestUpRefusesSatsThatCannotStart(t *testing.T) {
	for name, tt := range map[string]struct {
		setup func(t *testing.T, ta *testApp)
		want  string
	}{
		"no credentials": {
			func(t *testing.T, ta *testApp) { ta.addLockedSat(t, demoSat) },
			"demo: no credentials are stored; run: sat auth demo",
		},
		"no lock": {
			func(t *testing.T, ta *testApp) { ta.addSat(t, demoSat); ta.storeCredentials(t, "demo") },
			"has no sat.lock; run: sat edit demo",
		},
		"changed manifest": {
			func(t *testing.T, ta *testApp) {
				ta.addLockedSat(t, demoSat)
				ta.addSat(t, strings.Replace(demoSat, "version: 0.1.0", "version: 0.2.0", 1))
				ta.storeCredentials(t, "demo")
			},
			"sat.yaml changed since it was locked",
		},
		"unknown sat": {
			func(t *testing.T, ta *testApp) { ta.addLockedSat(t, demoSat); ta.storeCredentials(t, "demo") },
			"no sat named nope",
		},
	} {
		t.Run(name, func(t *testing.T) {
			ta := newTestApp(t)
			tt.setup(t, ta)
			ta.answerDocker()
			args := []string{"up"}
			if name == "unknown sat" {
				args = append(args, "nope")
			}
			if code := ta.run(args...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
			if !strings.Contains(ta.stderr.String(), tt.want) {
				t.Errorf("stderr lacks %q:\n%s", tt.want, ta.stderr)
			}
			if ta.runner.ran(ta.composePrefix() + " create") {
				t.Error("created containers")
			}
		})
	}
}

func TestUpNoSats(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("up"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "sat init") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func TestUpReportsUnhealthySat(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ta.storeCredentials(t, "demo")
	ta.answerDocker()
	ta.runner.answers[ta.composePrefix()+" start --wait"] = func(call) ([]byte, error) {
		return nil, errors.New("container is unhealthy")
	}
	ta.runner.answers[ta.composePrefix()+" ps --all --format"] = func(call) ([]byte, error) {
		return []byte("demo\trestarting\tstarting\n"), nil
	}
	ta.runner.answers[ta.composePrefix()+" logs"] = func(call) ([]byte, error) {
		return []byte(`{"msg":"sat runtime stopped","error":"connector does not match sat.lock"}` + "\n"), nil
	}
	if code := ta.run("up"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	for _, want := range []string{
		"demo is restarting (starting)",
		"connector does not match sat.lock",
		"relock it with: sat edit demo",
		"demo: did not become healthy and was removed",
	} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
	if got := ta.commands(); got[len(got)-1] != "down --volumes --timeout 10 demo" {
		t.Errorf("did not remove the unhealthy sat; commands:\n%s", strings.Join(got, "\n"))
	}
	if strings.Contains(ta.stdout.String(), "http://") {
		t.Errorf("printed a URL for an unhealthy sat: %s", ta.stdout)
	}
}

func TestUpStartsEachSatOnItsOwn(t *testing.T) {
	for _, failing := range []string{"create", "start demo", "docker exec", "start --wait"} {
		t.Run(failing, func(t *testing.T) {
			ta := newTestApp(t)
			ta.addLockedSat(t, demoSat)
			ta.addLockedSat(t, strings.Replace(demoSat, "name: demo", "name: other", 1))
			ta.storeCredentials(t, "demo")
			ta.storeCredentials(t, "other")
			ta.answerDocker()
			ta.runner.answers[ta.composePrefix()+" ps --all --format"] = func(call) ([]byte, error) { return nil, nil }
			prefix := ta.composePrefix() + " " + failing
			if strings.HasPrefix(failing, "docker ") {
				prefix = failing
			}
			ta.runner.answers[prefix] = func(c call) ([]byte, error) {
				if slices.Contains(c.args, "demo") || slices.Contains(c.args, "abc123") {
					return nil, errors.New("boom")
				}
				return nil, nil
			}
			ta.runner.answers[ta.composePrefix()+" ps --all --quiet"] = func(c call) ([]byte, error) {
				return []byte(map[bool]string{true: "abc123\n", false: "def456\n"}[slices.Contains(c.args, "demo")]), nil
			}
			if code := ta.run("up"); code != ExitError {
				t.Fatalf("exit = %d: %s", code, ta.stderr)
			}
			if !strings.Contains(ta.stderr.String(), "demo: ") || !strings.Contains(ta.stderr.String(), "1 of 2 sats did not start") {
				t.Errorf("stderr = %s", ta.stderr)
			}
			if strings.Contains(ta.stdout.String(), "demo ") || !strings.Contains(ta.stdout.String(), "other ") {
				t.Errorf("stdout = %s", ta.stdout)
			}
			got := ta.commands()
			if !slices.Contains(got, "start --wait --wait-timeout 120 other") {
				t.Errorf("other was not started; commands:\n%s", strings.Join(got, "\n"))
			}
			downs := 0
			for _, c := range got {
				if c == "down --volumes --timeout 10 demo" {
					downs++
				}
			}
			if downs != 2 {
				t.Errorf("demo was taken down %d times, want before and after the failure; commands:\n%s", downs, strings.Join(got, "\n"))
			}
			if slices.Contains(got, "down --volumes --timeout 10 other") && slices.Index(got, "down --volumes --timeout 10 other") > slices.Index(got, "create --pull never other") {
				t.Errorf("other was taken down after it was created; commands:\n%s", strings.Join(got, "\n"))
			}
		})
	}
}

// addBrokenSat adds a sat named broken whose sat.yaml does not parse, and
// makes docker list one old container for it.
func (ta *testApp) addBrokenSat(t *testing.T) {
	t.Helper()
	if err := os.MkdirAll(ta.home.SatDir("broken"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ta.home.ManifestPath("broken"), []byte("name: [\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	ta.runner.answers["docker ps --all --quiet --filter label=com.docker.compose.project="+ta.project(ta.home)+" --filter label=com.docker.compose.service=broken"] = func(call) ([]byte, error) {
		return []byte("old123\n"), nil
	}
	ta.runner.answers["docker rm --force --volumes old123"] = func(call) ([]byte, error) { return nil, nil }
}

func TestUpStopsTheOldContainerOfASatThatNoLongerLoads(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ta.storeCredentials(t, "demo")
	ta.addBrokenSat(t)
	ta.answerDocker()
	if code := ta.run("up"); code != ExitError {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if !ta.runner.ran("docker rm --force --volumes old123") {
		t.Errorf("old container left running; commands:\n%s", strings.Join(ta.commands(), "\n"))
	}
	if !strings.Contains(ta.stderr.String(), "broken: ") || !strings.Contains(ta.stderr.String(), "its old container was stopped") {
		t.Errorf("stderr = %s", ta.stderr)
	}
	if !strings.Contains(ta.stdout.String(), "demo ") {
		t.Errorf("demo did not start: %s", ta.stdout)
	}
}

func TestDownRemovesASatMissingFromTheComposeFile(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ta.storeCredentials(t, "demo")
	ta.answerDocker()
	if code := ta.run("up"); code != ExitOK {
		t.Fatalf("up: exit = %d: %s", code, ta.stderr)
	}
	eps, err := loadEndpoints(ta.home)
	if err != nil {
		t.Fatal(err)
	}
	eps["broken"] = Endpoint{Port: 20100, Token: bearerFixture}
	ta.saveEndpoints(t, eps)
	ta.addBrokenSat(t)
	ta.runner.calls = nil
	if code := ta.run("down", "broken"); code != ExitOK {
		t.Fatalf("down broken: exit = %d: %s", code, ta.stderr)
	}
	if got := ta.commands(); len(got) != 2 || got[1] != "docker rm --force --volumes old123" {
		t.Errorf("commands:\n%s", strings.Join(got, "\n"))
	}
}

func TestDown(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("down"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if !strings.Contains(ta.stderr.String(), "no sats have been started") {
		t.Errorf("stderr = %s", ta.stderr)
	}

	ta.addLockedSat(t, demoSat)
	ta.storeCredentials(t, "demo")
	ta.answerDocker()
	if code := ta.run("up"); code != ExitOK {
		t.Fatalf("up: exit = %d: %s", code, ta.stderr)
	}
	ta.runner.calls = nil
	if code := ta.run("down", "other"); code != ExitError {
		t.Fatalf("down other: exit = %d", code)
	}
	if code := ta.run("down", "demo"); code != ExitOK {
		t.Fatalf("down demo: exit = %d: %s", code, ta.stderr)
	}
	if code := ta.run("down"); code != ExitOK {
		t.Fatalf("down: exit = %d: %s", code, ta.stderr)
	}
	for _, want := range []string{"down --volumes --timeout 10 demo", "down --volumes --timeout 10 --remove-orphans"} {
		if !ta.runner.ran(ta.composePrefix() + " " + want) {
			t.Errorf("did not run %s", want)
		}
	}
}

func TestLs(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ta.addLockedSat(t, strings.Replace(demoSat, "name: demo", "name: other", 1))
	ta.storeCredentials(t, "demo")
	if err := (Endpoints{"demo": {Port: 8081, Token: "t"}}).save(ta.home); err != nil {
		t.Fatal(err)
	}
	ta.runner.answers["docker ps --all --filter label=com.docker.compose.project="+ta.project(ta.home)] = func(call) ([]byte, error) {
		return []byte("demo\trunning\tUp 2 minutes (healthy)\n"), nil
	}
	if code := ta.run("ls"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	want := "NAME   CONNECTOR  CREDENTIALS  STATE              URL\n" +
		"demo   demo       stored       running (healthy)  http://127.0.0.1:8081/mcp\n" +
		"other  demo       missing      stopped            -\n"
	if ta.stdout.String() != want {
		t.Errorf("ls:\n%s\nwant:\n%s", ta.stdout, want)
	}
}

func TestLsShowsACredentialErrorPerSat(t *testing.T) {
	fakeVaultBinFailing(t, "kv get")
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ta.addLockedSat(t, strings.Replace(demoSat, "name: demo", "name: other", 1))
	ta.refToVault(t, "demo")
	ta.runner.answers["docker ps --all --filter label=com.docker.compose.project="+ta.project(ta.home)] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("ls"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	out := ta.stdout.String()
	if !strings.Contains(out, "demo   demo       error: vault kv get") || !strings.Contains(out, "other  demo       missing") {
		t.Errorf("ls:\n%s", out)
	}
	if !strings.Contains(ta.stderr.String(), "demo: checking its credentials:") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func TestProject(t *testing.T) {
	ta := newTestApp(t)
	if p := ta.project(ta.home); !strings.HasPrefix(p, "constellation-") {
		t.Errorf("project of a custom home = %s", p)
	}
	ta.env = map[string]string{"XDG_CONFIG_HOME": "/xdg"}
	h, err := ta.App.home()
	if err != nil {
		t.Fatal(err)
	}
	if p := ta.project(h); p != "constellation" {
		t.Errorf("project of the default home = %s", p)
	}
}
