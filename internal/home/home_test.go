package home

import (
	"os"
	"path/filepath"
	"slices"
	"testing"
)

func env(vars map[string]string) func(string) string {
	return func(k string) string { return vars[k] }
}

func TestResolve(t *testing.T) {
	tests := []struct {
		name string
		vars map[string]string
		want string
	}{
		{"override", map[string]string{Env: "/srv/c", "XDG_CONFIG_HOME": "/x", "HOME": "/h"}, "/srv/c"},
		{"xdg", map[string]string{"XDG_CONFIG_HOME": "/x", "HOME": "/h"}, "/x/constellation"},
		{"relative xdg ignored", map[string]string{"XDG_CONFIG_HOME": "x", "HOME": "/h"}, "/h/.config/constellation"},
		{"home", map[string]string{"HOME": "/h"}, "/h/.config/constellation"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			h, err := Resolve(env(tt.vars))
			if err != nil {
				t.Fatal(err)
			}
			if h.Root != tt.want {
				t.Fatalf("root = %s, want %s", h.Root, tt.want)
			}
		})
	}
}

func TestResolveMakesOverrideAbsolute(t *testing.T) {
	h, err := Resolve(env(map[string]string{Env: "rel"}))
	if err != nil {
		t.Fatal(err)
	}
	wd, _ := os.Getwd()
	if h.Root != filepath.Join(wd, "rel") {
		t.Fatalf("root = %s", h.Root)
	}
}

func TestPaths(t *testing.T) {
	h := Home{Root: "/r"}
	for got, want := range map[string]string{
		h.ManifestPath("gh"): "/r/sats/gh/sat.yaml",
		h.LockPath("gh"):     "/r/sats/gh/sat.lock",
		h.CredentialsDir():   "/r/credentials",
		h.ComposePath():      "/r/run/docker-compose.yaml",
		h.EndpointsPath():    "/r/run/endpoints.json",
	} {
		if got != want {
			t.Errorf("got %s, want %s", got, want)
		}
	}
}

func TestSats(t *testing.T) {
	h := Home{Root: t.TempDir()}
	if names, err := h.Sats(); err != nil || names != nil {
		t.Fatalf("empty home: %v, %v", names, err)
	}
	for _, name := range []string{"b-sat", "a-sat", "no-manifest", "Bad"} {
		if err := os.MkdirAll(h.SatDir(name), 0o755); err != nil {
			t.Fatal(err)
		}
		if name != "no-manifest" {
			if err := os.WriteFile(h.ManifestPath(name), nil, 0o644); err != nil {
				t.Fatal(err)
			}
		}
	}
	names, err := h.Sats()
	if err != nil {
		t.Fatal(err)
	}
	if !slices.Equal(names, []string{"a-sat", "b-sat"}) {
		t.Fatalf("sats = %v", names)
	}
}

func TestValidateName(t *testing.T) {
	for _, ok := range []string{"github", "gh-issues", "a", "a1"} {
		if err := ValidateName(ok); err != nil {
			t.Errorf("%s: %v", ok, err)
		}
	}
	for _, bad := range []string{"", "1gh", "-gh", "gh-", "GH", "g_h", "../x", "a/b"} {
		if err := ValidateName(bad); err == nil {
			t.Errorf("%q accepted", bad)
		}
	}
}
