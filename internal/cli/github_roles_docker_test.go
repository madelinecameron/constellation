package cli

import (
	"bytes"
	"context"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// TestDockerGitHubReadOnlyLimitedToAccounts runs sat init on the real
// GitHub connector image, read only and limited to two accounts, and checks
// that every tool it keeps is pinned to them or marked unscoped.
func TestDockerGitHubReadOnlyLimitedToAccounts(t *testing.T) {
	skipWithoutDocker(t)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Minute)
	defer cancel()
	repo, err := filepath.Abs("../..")
	if err != nil {
		t.Fatal(err)
	}
	h := home.Home{Root: t.TempDir()}
	env := map[string]string{home.Env: h.Root, repoEnv: repo}
	var stderr bytes.Buffer
	p := &scriptedPrompter{t: t, answers: map[string]any{
		"Access":               string(accessRead),
		"Limit GitHub account": "madelinecameron, 6rhinos",
		"Limit Repository":     "",
	}}
	app := New()
	app.Stdout, app.Stderr = &stderr, &stderr
	app.Getenv = func(k string) string { return env[k] }
	app.Prompter = p
	app.Keyring = nil
	if code := app.Run(ctx, []string{"init", "github"}); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, stderr.String())
	}
	m, err := manifest.Load(h.ManifestPath("github"))
	if err != nil {
		t.Fatal(err)
	}
	out, err := printCapabilitiesFromImage(ctx, ExecRunner{}, m.Connector.Image)
	if err != nil {
		t.Fatal(err)
	}
	decls, _, err := parseConnector(out)
	if err != nil {
		t.Fatal(err)
	}

	accounts := []any{"madelinecameron", "6rhinos"}
	unscoped := 0
	for _, c := range m.Capabilities {
		d := decls[c.Name]
		if c.Effect != manifest.EffectRead {
			t.Errorf("%s: effect %s in a read-only sat", c.Name, c.Effect)
		}
		if d.GetUnscoped() {
			unscoped++
			continue
		}
		pinned := false
		for arg, role := range roleArguments(d) {
			if role != "account" {
				continue
			}
			leaf, _ := c.Pins[arg].(map[string]any)
			if !reflect.DeepEqual(leaf["inFold"], accounts) {
				t.Errorf("%s: %s pin = %v", c.Name, arg, c.Pins[arg])
			}
			pinned = true
		}
		if !pinned {
			t.Errorf("%s is kept but neither unscoped nor pinned to an account", c.Name)
		}
	}

	for _, tt := range []struct {
		capability, arg, present string
	}{
		{"github.list_repos", "org", "anyOf"},
		{"github.list_repos", "username", "anyOf"},
		{"github.get_repo", "owner", "required"},
		{"github.list_followers", "username", ""},
	} {
		c, ok := m.Capability(tt.capability)
		if !ok {
			t.Errorf("%s was left out", tt.capability)
			continue
		}
		want := map[string]any{"inFold": accounts}
		if tt.present != "" {
			want["present"] = tt.present
		}
		if !reflect.DeepEqual(c.Pins[tt.arg], want) {
			t.Errorf("%s %s pin = %v, want %v", tt.capability, tt.arg, c.Pins[tt.arg], want)
		}
	}
	if _, ok := m.Capability("github.get_rate_limit"); !ok {
		t.Error("github.get_rate_limit was left out")
	}
	for _, name := range []string{"github.search_issues", "github.list_my_issues"} {
		if _, ok := m.Capability(name); ok {
			t.Errorf("%s was kept", name)
		}
	}

	log := stderr.String()
	start := strings.Index(log, "\nLeft out ")
	if start < 0 {
		t.Fatalf("no left-out list in:\n%s", log)
	}
	listed := strings.SplitN(log[start+1:], "\n\n", 2)[0]
	for _, name := range []string{"github.search_issues", "github.list_my_issues"} {
		if !strings.Contains(listed, name) {
			t.Errorf("left-out list lacks %s", name)
		}
	}
	t.Logf("kept %d tools (%d unscoped); %s", len(m.Capabilities), unscoped, strings.SplitN(listed, ".", 2)[0])
}
